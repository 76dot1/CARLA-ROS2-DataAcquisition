"""Single B2B raw bring-up. No server startup/retry/detector or association."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.adapters.m3_front_adapter import M3FrontAdapter
from autonomy.m2_entry import assess_entry,load_frozen
from autonomy.m2_closed_loop import drive,localization_metrics
from autonomy.shadow_robustness import check_gates
from autonomy.shadow_metrics import distribution
from autonomy.m3_raw_writer import TOTAL_BUDGET,RAW_BYTES
from autonomy.runner import diagnostic_proof,DIAGNOSTIC_PATH


def baseline(snapshot, expected_map='Town02'):
    validate_snapshot(snapshot,expected_map=expected_map)
    if snapshot['settings']['fixed_delta_seconds'] is not None:
        raise ValueError('Unexpected baseline fixed delta')


def front_assessment(adapter):
    shutdown=json.loads((adapter.front_folder/'shutdown.json').read_text())
    if shutdown.get('final') is None:
        ingress=shutdown.get('summary') or {}
        collector=shutdown.get('collector') or {}
        partial=shutdown.get('partial') or {}
        written=dict(count=len(adapter.writer.ledger),bytes=adapter.writer.bytes) if adapter.writer else None
        return dict(summary_kind='PARTIAL',passed=False,primary_failure=ingress.get('failure'),
            failure_context=ingress.get('failure_context'),
            packets_received=ingress.get('counts',{}).get('received',0),
            packets_accepted=sum(v['accepted'] for v in collector.get('streams',{}).values()),
            pairs_completed=collector.get('paired_frames',0),ingress=ingress,
            callbacks=shutdown.get('callbacks'),callback_active=shutdown.get('callback_active'),
            remaining_callback_events=shutdown.get('remaining_callback_events'),collector=collector,
            evidence=partial.get('evidence'),evidence_written_so_far=written,
            final_summary_available=False,errors=shutdown.get('errors',[]))
    packets=[json.loads(line) for line in (adapter.front_folder/'packets.jsonl').read_text().splitlines()]
    callbacks=[json.loads(line) for line in (adapter.front_folder/'callbacks.jsonl').read_text().splitlines()]
    collector=shutdown['collector']; ingress=shutdown['summary']; final=shutdown['final']
    streams=collector['streams']; final_frame=ingress['final_clock']['frame']
    raw_audit=adapter.writer.audit(final_frame)
    windows=final['evidence']
    received=shutdown['callbacks']
    checks=dict(rgb_actor=any(s.sensor_type=='sensor.camera.rgb' for s in adapter.front._config.values()),
        radar_actor=any(s.sensor_type=='sensor.other.radar' for s in adapter.front._config.values()),
        mount_review=json.loads((adapter.front_folder/'mount-review.json').read_text())['passed'] is True,
        rgb_received=streams['rgb']['accepted']>0,radar_received=streams['radar']['accepted']>0,
        source_preserved=all(p['stamp']['source']=='sensor' for p in packets),
        original_stamp=all(p['stamp']['frame']==p['timing']['frame'] and p['stamp']['timestamp_s']==p['timing']['measurement_timestamp_s'] for p in packets),
        no_rejection=not collector['rejections'],no_ingress_failure=ingress['failure'] is None,
        bounded=ingress['peak_packets']<=32 and ingress['peak_bytes']<=96*1024**2,
        callback_accounting=sum(received.values())==len(callbacks)==ingress['counts'].get('received',0),
        packet_accounting=ingress['counts'].get('enqueued',0)==len(packets)==collector['received'],
        callback_quiescent=shutdown['callback_active']==0 and ingress['active_callbacks']==0,
        drained=ingress['state']=='FINISHED' and ingress['queued_packets']==0 and not shutdown['errors'],
        selected_complete=windows['selection_complete'] and windows['selected_image_count']==22,
        writer_accounting=windows['accounting_match'] and windows['written_raw_bytes']==raw_audit['live_final_bytes'],
        raw_integrity=raw_audit['passed'],no_stray=all(p['stamp']['frame']<=final_frame for p in packets))
    rgb_frames={p['stamp']['frame'] for p in packets if p['kind']=='rgb'}
    radar_frames={p['stamp']['frame'] for p in packets if p['kind']=='radar'}
    expected=range(adapter.arm_frame+1,final_frame+1)
    return dict(summary_kind='FINAL',checks=checks,passed=all(checks.values()),raw_audit=raw_audit,
        callbacks=received,accepted={k:v['accepted'] for k,v in streams.items()},
        pairs=collector['paired_frames'],pair_ratio_rgb=collector['paired_frames']/len(rgb_frames) if rgb_frames else None,
        streams=streams,ingress=ingress,in_flight_peak=shutdown['in_flight_peak'],
        simulation_frames_total=len(adapter.ticks),armed_frame=adapter.arm_frame,final_frame=final_frame,
        not_received_rgb_frames=[f for f in expected if f not in rgb_frames],
        not_received_radar_frames=[f for f in expected if f not in radar_frames],
        queue_wait_s=distribution((p['consumed_monotonic_ns']-p['enqueue_monotonic_ns'])/1e9 for p in packets),
        frame_lag={k:distribution(p['timing']['frame_lag'] for p in packets if p['kind']==k) for k in streams},
        actual_timing_tolerance='NOT_YET_DEFINED',pair_ratio_is_hard_gate=False,
        radar_raw_file='front/packets.jsonl (kind=radar, all named raw detection fields)',
        radar_buffer_encoding='named decoded measurements; no point association or target identity')


def classify_failures(record, result):
    """Preserve earliest pipeline failure; assessment/cleanup errors are secondary."""
    front=record.get('front') or {}
    context=front.get('failure_context') or {}
    run_errors=(result or {}).get('errors',[])
    primary=None
    if front.get('primary_failure'):
        primary=dict(reason=front['primary_failure'],stage=context.get('stage','sensor_pipeline'),
                     frame=context.get('frame'),diagnostic=context.get('diagnostic'))
    elif run_errors:
        first=run_errors[0]
        primary=dict(reason=first.get('message'),stage=first.get('stage'),frame=None)
    elif record['errors']:
        first=record['errors'][0]
        primary=dict(reason=first.get('message'),stage=first.get('stage'),frame=None)
    secondary=[e for e in run_errors+record['errors'] if primary is None or e.get('message')!=primary['reason']]
    secondary += [dict(stage='sensor_finalization',message=e) for e in front.get('errors',[])]
    record.update(primary_failure=primary,secondary_failures=secondary)
    record['lifecycle']=dict(sensor_pipeline_finalization=record.get('cleanup',{}).get('sensor_pipeline_finalization_ok'),
        carla_actor_cleanup=record.get('cleanup',{}).get('actors_absent'),
        world_restoration=record.get('restoration',{}).get('ok'),server_lifecycle='EXTERNAL_SUPERVISOR_REQUIRED')


def execute(host,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    record=dict(run_id=output.name,status='FAIL',errors=[],started_at=now(),drive_attempts=0,
        actual_driving='NOT_RUN',perception='NOT_IMPLEMENTED',condition=dict(map='Town02',profile='N0',seed=2042,
        speed_kmh=20,offset_m=0,dt_s=.05,front_sensor_tick_s=0,front_shadow_only=True,chase_capture=False),
        planned_raw_frames=22,planned_raw_bytes=22*RAW_BYTES,budget_bytes=TOTAL_BUDGET)
    observer=SessionObserver();adapter=None;before=None;result=None;rows=[]
    def error(stage,exc):
        record['errors'].append(dict(stage=stage,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
    try:
        gate_path=ROOT/'config/m2_entry_gates_v1.json'
        assessment=assess_entry(gate_path,ROOT/'results/m2/m2b2-holdout-N0-analysis/metrics.json',profile='N0')
        if not assessment.passed:raise ValueError('Frozen N0 entry evidence failed')
        record['entry']=asdict(assessment)
        record['collision_proof']=diagnostic_proof(DIAGNOSTIC_PATH,'Town02')
        config=json.loads((ROOT/'config/m1_route.json').read_text())
        scope=json.loads((ROOT/'config/m2_c0_scope.json').read_text())
        if hashlib.sha256((ROOT/'config/m1_route.json').read_bytes()).hexdigest()!=scope['route_file_sha256']:
            raise ValueError('Known route hash mismatch')
        before=observer.snapshot(host);write_json(output/'preflight.json',before);baseline(before)
        record['source_hashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('src','scripts','config') for p in (ROOT/folder).rglob('*') if p.suffix in ('.py','.json')}
        adapter=M3FrontAdapter(output/'sensors',output/'front');adapter.connect(host)
        record['drive_attempts']=1
        write_json(output/'started.json',record)
        result,rows=drive(adapter,config,output/'run',assessment,gate_path)
        record['actual_driving']='RUN' if rows else 'NOT_RUN'
        record['run_status']=result['status']
    except (Exception,KeyboardInterrupt) as exc:error('preflight_or_drive',exc)
    finally:
        if adapter is not None:
            try:adapter.emergency_brake()
            except (Exception,KeyboardInterrupt) as exc:error('brake',exc)
            try:record['cleanup']=adapter.close()
            except (Exception,KeyboardInterrupt) as exc:error('cleanup',exc)
        if before is not None:
            try:
                after=observer.snapshot(host);write_json(output/'independent-post.json',after);baseline(after)
                record['restoration']=compare_snapshots(before,after)
            except (Exception,KeyboardInterrupt) as exc:error('post',exc)
        if result is not None:
            try:
                (output/'run').mkdir(exist_ok=True)
                write_json(output/'run/result.json',result)
            except (Exception,KeyboardInterrupt) as exc:error('run_result_persistence',exc)
            try:
                record['front']=front_assessment(adapter)
                if record['front']['summary_kind']=='PARTIAL':
                    record['checks']=dict(front=False)
                    record['sensor_control_cycles']=sum(r['localization']['status']=='READY' for r in rows)
                    record['driving']=result.get('evaluation')
                    record['collisions']=result.get('collisions')
                else:
                    collector=json.loads((output/'sensors/collector.json').read_text())
                    metrics=localization_metrics(rows,collector,record.get('cleanup',{}),record.get('restoration',{}),result['status']=='COMPLETED')
                    write_json(output/'localization-metrics.json',metrics)
                    record['localization_gate']=check_gates(metrics,load_frozen(ROOT/'config/m2_entry_gates_v1.json'))
                    record['driving']=result.get('evaluation')
                    record['sensor_stop']=result['sensor_stop'];record['gt_stop']=result['gt_stop']
                    record['sensor_control_cycles']=sum(r['localization']['status']=='READY' for r in rows)
                    record['control_provenance']=bool(record['sensor_control_cycles']) and all(
                        r['control']['input_origin']=='SENSOR' and r['control']['input_ego']==r['localization']['ego']
                        for r in rows if r['localization']['status']=='READY')
                    record['collisions']=result['collisions']
                    record['checks']=dict(front=record['front']['passed'],control=record['control_provenance'],
                        driving=result['status']=='COMPLETED' and result['sensor_finish'] and result['evaluation']['pass'],
                        localization=record['localization_gate']['overall'],collision=not result['collisions'],
                        sensor_stop=result['sensor_stop']['status']=='PASS',gt_stop=result['gt_stop']['status']=='PASS',
                        cleanup=record.get('cleanup',{}).get('ok') is True,restoration=record.get('restoration',{}).get('ok') is True)
                    if not record['errors'] and all(record['checks'].values()):record['status']='RUNTIME_PASS_PENDING_SERVER_EXIT'
            except (Exception,KeyboardInterrupt) as exc:error('assessment',exc)
        if adapter is not None and 'front' not in record:
            try:record['front']=front_assessment(adapter)
            except (Exception,KeyboardInterrupt) as exc:
                error('partial_assessment',exc)
                if adapter.front is not None:
                    state=adapter.front.summary()
                    record['front']=dict(summary_kind='PARTIAL',passed=False,
                        primary_failure=state['failure'],failure_context=state['failure_context'],ingress=state)
        classify_failures(record,result)
        record['finished_at']=now();record['observer_events']=observer.events
        record['evidence_bytes_before_result']=sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
        if record['errors'] or record['evidence_bytes_before_result']>TOTAL_BUDGET:record['status']='FAIL'
        if not rows and record['status']!='RUNTIME_PASS_PENDING_SERVER_EXIT':record['status']='BLOCKED'
        write_json(output/'result.json',record)
        json.loads((output/'result.json').read_text())
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=execute(a.host,a.output)
    print(json.dumps(dict(status=r['status'],run_id=r['run_id'],errors=r['errors'])),flush=True)
    raise SystemExit(0 if r['status']=='RUNTIME_PASS_PENDING_SERVER_EXIT' else 1)
