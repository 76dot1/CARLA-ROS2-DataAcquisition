"""Survey or run ONE Town04 curve. No launcher/retry/tuning in this entrypoint."""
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
from autonomy.adapters.m2_control_adapter import M2ControlAdapter
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.adapters.curve_survey import survey
from autonomy.curve_smoke import metrics,assess,eligible
from autonomy.m2_closed_loop import drive,localization_metrics
from autonomy.m2_entry import assess_entry
from autonomy.final_capture import finalize_capture
from run_m1_direct_recovery import check_evidence
from run_m2_closed_loop import persist_top_result


def run(host,config_path,output):
    output.mkdir(parents=True,exist_ok=False)
    record=dict(run_id=output.name,kind='CURVE ROUTE SMOKE; M2 COMPLETE unchanged',
                status='CURVE SMOKE BLOCKED',errors=[],drive_attempts=0,started_at=now())
    before=None;adapter=None;result=None;rows=[]
    try:
        config=json.loads(config_path.read_text())
        if config['map']!='Town04' or config['dt']!=.05 or config['cruise_speed_mps']!=20/3.6 or not eligible(config['route']):
            raise ValueError('Curve scope/config mismatch')
        frozen=ROOT/'config/m2_entry_gates_v1.json'
        entry=assess_entry(frozen,ROOT/'results/m2/m2b2-holdout-N0-analysis/metrics.json')
        record.update(route_config_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest(),entry=asdict(entry),
                      route=config['selection'],profile='N0',seed=2042)
        if not entry.passed:raise ValueError('N0 Entry evidence blocked')
        before=SessionObserver().snapshot(host);write_json(output/'before.json',before)
        validate_snapshot(before,expected_map='Town04')
        if before['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected delta')
        record['preflight']='PASS'
        adapter=M2ControlAdapter(output/'sensors',profile='N0',seed=2042);adapter.connect(host)
        record.update(drive_attempts=1,status='CURVE SMOKE FAIL');write_json(output/'started.json',record)
        result,rows=drive(adapter,config,output/'run',entry,frozen,expected_map='Town04')
        record['runtime_status']=result['status']
    except (Exception,KeyboardInterrupt) as exc:
        record['errors'].append(dict(type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
    finally:
        if adapter is not None:
            try:adapter.emergency_brake()
            except Exception as exc:record['errors'].append(dict(stage='brake',message=str(exc)))
            try:record['cleanup']=adapter.close()
            except (Exception,KeyboardInterrupt) as exc:record['errors'].append(dict(stage='cleanup',message=str(exc)))
        if result is not None:
            try:
                result['cleanup']=record.get('cleanup',{});result['collisions']=result['cleanup'].get('collisions',result['collisions'])
                adapter.save_images(output/'run/frames',result['images'])
                record['final_capture']=finalize_capture(adapter,output/'run/frames',result,
                    last_frame=rows[-1]['simulation_frame'] if rows else None)
            except (Exception,KeyboardInterrupt) as exc:record['errors'].append(dict(stage='final_capture',message=str(exc)))
            # Persist even if evidence inspection fails.
            try:write_json(output/'run/result.json',result)
            except (Exception,KeyboardInterrupt) as exc:record['errors'].append(dict(stage='run_result',message=str(exc)))
        if before is not None:
            try:
                after=SessionObserver().snapshot(host);write_json(output/'after.json',after)
                record['restoration']=compare_snapshots(before,after,expected_map='Town04')
            except (Exception,KeyboardInterrupt) as exc:record['errors'].append(dict(stage='restoration',message=str(exc)))
        if result is not None:
            try:
                record['evidence']=dict(status='PASS',**check_evidence(output,result,True))
                samples=[json.loads(s) for s in (output/'run/samples.jsonl').read_text().splitlines()]
                record['metrics']=metrics(samples,rows)
                record['assessment']=assess(result,rows,record['metrics'],record.get('cleanup',{}),
                    record.get('restoration',{}),record.get('evidence',{}),record.get('final_capture',{}))
                record['status']=record['assessment']['status']
                record['sensor_stop']=result['sensor_stop'];record['gt_stop']=result['gt_stop']
                collector=json.loads((output/'sensors/collector.json').read_text())
                record['localization']=localization_metrics(rows,collector,record.get('cleanup',{}),
                    record.get('restoration',{}),result['status']=='COMPLETED')
                record['legacy_straight_evaluation']=result.get('evaluation')
            except (Exception,KeyboardInterrupt) as exc:record['errors'].append(dict(stage='assessment',message=str(exc)))
        if record['errors'] and record['drive_attempts']:record['status']='CURVE SMOKE FAIL'
        record['finished_at']=now();persist_top_result(output,record)
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('survey','run'));p.add_argument('--host',required=True)
    p.add_argument('--output',required=True,type=Path);p.add_argument('--route',type=Path)
    a=p.parse_args()
    if a.mode=='survey':print(json.dumps(survey(a.host,a.output)),flush=True)
    else:
        r=run(a.host,a.route,a.output);print(json.dumps(r),flush=True)
        raise SystemExit(0 if r['status']=='CURVE SMOKE PASS' else 1)
