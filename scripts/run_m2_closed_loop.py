"""ONE N0/N1 sensor-only drive. No retries, server manager or automatic extension."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver, validate_snapshot, compare_snapshots, now
from autonomy.adapters.m2_control_adapter import M2ControlAdapter
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.m2_entry import assess_entry, load_frozen
from autonomy.m2_closed_loop import drive, localization_metrics
from autonomy.shadow_robustness import check_gates
from autonomy.shadow_profiles import specification
from autonomy.runner import diagnostic_proof, DIAGNOSTIC_PATH
from run_m1_direct_recovery import check_evidence
from autonomy.capture_evidence import defer_capture_interrupt
from autonomy.final_capture import finalize_capture



def persist_top_result(output, record):
    """Bounded atomic failure persistence; never repeats the CARLA trial."""
    try:
        with defer_capture_interrupt():
            write_json(output/'result.json',record)
    except (Exception,KeyboardInterrupt) as exc:
        record['status']='FAIL'
        record['errors'].append(dict(stage='result_save',type=type(exc).__name__,message=str(exc)))
        try:
            # A single bounded retry saves the FAILURE, never turns it into PASS.
            with defer_capture_interrupt():
                write_json(output/'result.json',record)
        except (Exception,KeyboardInterrupt) as last:
            record['errors'].append(dict(stage='result_save_unrecoverable',
                                        type=type(last).__name__,message=str(last)))
            print(json.dumps(record,allow_nan=False),file=sys.stderr)


def execute(host, output, *, offset=0, profile='N0', seed=2042, observer=None, factory=None, driver=None):
    if type(seed) is not int or not 0 <= seed <= 2147483647:
        raise ValueError('Noise seed must be a non-negative signed 32-bit integer')
    if profile not in ('N0', 'N1') or (profile == 'N1' and offset != 0):
        raise ValueError('N0 or first N1 normal offset=0 trial required')
    if type(offset) not in (int, float) or offset not in (0, -.5, .5):
        raise ValueError('M2 N0 spawn offset must be 0 or +/-0.5 m')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    record=dict(run_id=output.name,kind=('M2-C4 FIRST SENSOR CLOSED LOOP N1' if profile=='N1'
                else 'M2-C1 FIRST SENSOR CLOSED LOOP N0'),status='FAIL',
                errors=[],drive_attempts=0,started_at=now(),host=host,port=2000,
                repeated_validation='NOT_RUN',sensor_control=True,
                control_origin='GNSS/IMU SENSOR -> DERIVED EgoState; no GT fallback')
    observer=observer or SessionObserver();adapter=None;before=None;result=None;rows=[]
    stage='entry_evidence'
    def error(where,exc):
        record['errors'].append(dict(stage=where,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
    try:
        frozen_path=ROOT/'config/m2_entry_gates_v1.json';frozen=load_frozen(frozen_path)
        assessment=assess_entry(frozen_path,ROOT/f'results/m2/m2b2-holdout-{profile}-analysis/metrics.json',profile=profile)
        record['entry']=asdict(assessment)
        if not assessment.passed:raise ValueError(f'Entry evidence blocked: {assessment.reasons}')
        scope=json.loads((ROOT/'config/m2_c0_scope.json').read_text(encoding='utf-8'))
        route_path=ROOT/'config/m1_route.json'
        if hashlib.sha256(route_path.read_bytes()).hexdigest()!=scope['route_file_sha256']:
            raise ValueError('Known route changed')
        config=json.loads(route_path.read_text(encoding='utf-8'))
        if config['map']!='Town02' or config['dt']!=.05 or abs(config['cruise_speed_mps']-20/3.6)>1e-12:
            raise ValueError('Operating condition mismatch')
        record['collision_proof']=diagnostic_proof(DIAGNOSTIC_PATH,'Town02')
        record['condition']=dict(map='Town02',speed_kmh=20,offset_m=offset,capture=True,profile=profile,
            seed=seed,dt=.05,sensor_tick=0,speed_estimator='2D',route_sha256=scope['route_file_sha256'])
        record['noise_spec']=specification(profile,seed)
        record['hashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('src','scripts','config') for p in sorted((ROOT/folder).rglob('*'))
            if p.is_file() and p.suffix in ('.py','.json')}
        record['last_successful_stage']=stage
        stage='town02_preparation'
        before=observer.snapshot(host,prepare_town02=True)
        write_json(output/'before.json',before)
        validate_snapshot(before)
        if before['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected baseline delta')
        record['last_successful_stage']=stage
        stage='sensor_drive'
        adapter=(factory or (lambda folder: M2ControlAdapter(folder,profile=profile,seed=seed)))(output/'sensors')
        adapter.connect(host)
        record['drive_attempts']=1
        write_json(output/'started.json',record)
        result,rows=(driver or drive)(adapter,config,output/'run',assessment,frozen_path,offset=offset)
        record['run_status']=result['status']
        record['sensor_stop']=result.get('sensor_stop')
        record['gt_stop']=result.get('gt_stop')
        record['last_successful_stage']='drive_returned'
    except (Exception,KeyboardInterrupt) as exc:
        error(stage,exc)
    finally:
        # Independently guarded finalization: even a post-processing interrupt
        # reaches the top-level result writer. No drive retry is possible here.
        try:
            # Cleanup/restoration are independent from drive/evidence outcome.
            if adapter is not None:
                try:adapter.emergency_brake()
                except (Exception,KeyboardInterrupt) as exc:error('emergency_brake',exc)
                try:
                    record['cleanup']=adapter.close()
                    if result is not None:
                        result['cleanup']=record['cleanup']
                        result['collisions']=record['cleanup'].get('collisions',result['collisions'])
                        adapter.save_images(output/'run/frames',result['images'])
                    if record['cleanup'].get('ok') is not True:raise ValueError('Cleanup failed')
                except (Exception,KeyboardInterrupt) as exc:error('cleanup_or_final_capture',exc)
                if result is not None:
                    try:
                        # Historical capture_bytes remains the last cycle scan.
                        # This counter is frozen only AFTER close and final drain.
                        final=finalize_capture(adapter,output/'run/frames',result,
                            last_frame=rows[-1]['simulation_frame'] if rows else None)
                        record['final_capture']=final
                    except (Exception,KeyboardInterrupt) as exc:
                        record['final_capture']={'status':'FAIL'}
                        error('final_capture_accounting',exc)
                    for key in ('final_capture_bytes','final_capture_file_count'):
                        if key in result:record[key]=result[key]
            if before is not None:
                try:
                    after=observer.snapshot(host)
                    write_json(output/'after.json',after)
                    record['restoration']=compare_snapshots(before,after)
                    if record['restoration']['ok'] is not True:raise ValueError('Restoration mismatch')
                except (Exception,KeyboardInterrupt) as exc:error('restoration',exc)
            if result is not None:
                try:
                    write_json(output/'run/result.json',result)
                    record['evidence']=dict(status='PASS',**check_evidence(output,result,True))
                except (Exception,KeyboardInterrupt) as exc:
                    record['evidence']={'status':'FAIL'};error('evidence',exc)
                try:
                    collector=json.loads((output/'sensors/collector.json').read_text())
                    metrics=localization_metrics(rows,collector,record.get('cleanup',{}),
                        record.get('restoration',{}),result['status']=='COMPLETED',profile=profile,seed=seed)
                    write_json(output/'localization-metrics.json',metrics)
                    record['localization_gate']=check_gates(metrics,frozen)
                    record['evaluation']=result.get('evaluation')
                    record['initialization_from_arming_s']=result.get('initialization_from_arming_s')
                    record['invalid_count']=metrics['invalid_count']
                    record['control_cycles']=len(rows)
                    record['sensor_controller_calls']=sum(r['localization']['status']=='READY' for r in rows)
                    record['control_provenance_ok']=bool(record['sensor_controller_calls']) and all(
                        r['control']['input_origin']=='SENSOR' and r['control']['input_stamp_source']=='derived'
                        and r['control']['input_ego']==r['localization']['ego']
                        for r in rows if r['localization']['status']=='READY')
                    if result['status']=='ABORTED':record['status']='ABORTED'
                    elif (result['status']=='COMPLETED' and result['sensor_finish']
                          and result.get('sensor_stop',{}).get('status')=='PASS'
                          and result.get('gt_stop',{}).get('status')=='PASS'
                          and not result['errors'] and not result['collisions'] and not record['errors']
                          and result['evaluation']['pass'] and record['localization_gate']['overall']
                          and record['control_provenance_ok']):record['status']='FIRST_RUN_PASS'
                except (Exception,KeyboardInterrupt) as exc:error('postrun_metrics',exc)
        except (Exception,KeyboardInterrupt) as exc:
            error('finalization',exc)
            record['status']='FAIL'
        finally:
            record['observation_events']=observer.events
            record['finished_at']=now()
            if record['errors']:record['status']='FAIL'
            persist_top_result(output,record)
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host',required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--profile',choices=('N0','N1'),default='N0',help='Existing B2 profile; N1 normal offset=0 only')
    p.add_argument('--seed',type=int,default=2042,help='GNSS and IMU noise seed; default preserves C4')
    p.add_argument('--offset',type=float,choices=(0,-.5,.5),default=0,
                   help='Spawn displacement along the fixed Route normal, in metres')
    a=p.parse_args()
    r=execute(a.host,a.output,offset=a.offset,profile=a.profile,seed=a.seed)
    print(json.dumps(r,allow_nan=False),flush=True)
    return 0 if r['status']=='FIRST_RUN_PASS' else 1


if __name__=='__main__':raise SystemExit(main())
