"""M2-B stationary capture or ONE existing M1 GT-controlled shadow run."""
import argparse
import csv
import json
import hashlib
from pathlib import Path
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.adapters.m2_shadow_adapter import M2ShadowAdapter,write_json
from autonomy.shadow_metrics import summarize
from autonomy.route import Route
from autonomy.types import Point


def execute(host,output,phase,*,profile='N0',seed=42,offset=0,dataset='calibration',gate_freeze=None):
    from autonomy.shadow_profiles import specification
    spec=specification(profile,seed)
    freeze_hash=None
    if offset not in (0,.5,-.5) or dataset not in ('calibration','holdout'):raise ValueError('Invalid experiment condition')
    if dataset=='holdout':
        if gate_freeze is None:raise ValueError('Holdout requires a previously frozen gate file')
        frozen=json.loads(gate_freeze.read_text(encoding='utf-8'))
        if frozen.get('status')!='FROZEN' or seed in frozen['calibration_seeds'] or seed not in frozen['holdout_seeds']:
            raise ValueError('Gate not frozen or seed not independently assigned')
        freeze_hash=hashlib.sha256(gate_freeze.read_bytes()).hexdigest()
    output.mkdir(parents=True,exist_ok=False)
    record=dict(kind='M2-B '+phase.upper(),status='FAIL',control_source='M1 GROUND_TRUTH',
                sensor_control=False,performance_gate='NOT_SET',errors=[],last_successful_stage='output_created',
                started_at=now(),profile=spec,dataset=dataset,offset_m=offset,gate_freeze_sha256=freeze_hash)
    adapter=None;before=None;stage='prepare'
    observer=SessionObserver()
    try:
        before=observer.snapshot(host,prepare_town02=True)
        validate_snapshot(before)
        if before['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected baseline timestep')
        write_json(output/'before.json',before)
        config=json.loads((ROOT/'config/m1_route.json').read_text())
        record['last_successful_stage']='town02_prepared'
        stage=phase
        if phase=='stationary':
            adapter=M2ShadowAdapter(output/'sensors',profile=profile,seed=seed)
            adapter.connect(host)
            record['environment']=adapter.prepare(config,offset,False)
            # Existing prepare holds brake. No route-control command is issued.
            for _ in range(100):
                adapter.tick()
                time.sleep(.05)
            record['capture_frames_requested']=100
        else:
            from autonomy.runner import run
            from run_m1_direct_recovery import execute as direct_execute
            def factory():
                nonlocal adapter
                adapter=M2ShadowAdapter(output/'sensors',profile=profile,seed=seed)
                return adapter
            def shadow_run(*args):
                return run(*args,adapter_factory=factory)
            trial=direct_execute(host,output/'gt_trial',capture=True,offset=offset,kind='offset' if offset else 'normal',runner=shadow_run)
            record['gt_trial']=trial
            if trial['status']!='PASS':raise RuntimeError('Existing M1 GT trial failed; no automatic retry')
        record['last_successful_stage']=phase
    except (Exception,KeyboardInterrupt) as exc:
        record['errors'].append(dict(stage=stage,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
    finally:
        if adapter is not None:
            try:
                if adapter._vehicle is not None:adapter.emergency_brake()
                if adapter._vehicle is not None or adapter._sensors or adapter._original_settings is not None and phase=='stationary':
                    record['cleanup']=adapter.close()
                elif 'gt_trial' in record:record['cleanup']=record['gt_trial'].get('cleanup')
                record['shadow_errors']=adapter.shadow_errors
            except Exception as exc:record['errors'].append(dict(stage='cleanup',type=type(exc).__name__,message=str(exc)))
        if before is not None:
            try:
                after=observer.snapshot(host)
                write_json(output/'after.json',after)
                record['restoration']=compare_snapshots(before,after)
            except Exception as exc:record['errors'].append(dict(stage='restoration',type=type(exc).__name__,message=str(exc)))
        try:
            folder=output/'sensors'
            rows=[json.loads(s) for s in (folder/'shadow.jsonl').read_text().splitlines()]
            raw=[json.loads(s) for s in (folder/'raw-sensors.jsonl').read_text().splitlines()]
            collector=json.loads((folder/'collector.json').read_text())
            route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in config['route']])
            summary,speeds=summarize(rows,raw,route,collector,stationary=phase=='stationary')
            write_json(output/'shadow-summary.json',summary)
            if speeds:
                with (output/'speed-2d-3d.csv').open('w',newline='') as stream:
                    writer=csv.DictWriter(stream,fieldnames=list(speeds[0]));writer.writeheader();writer.writerows(speeds)
            record['contract_status']=summary['contract_status']
            if (not record['errors'] and not record.get('shadow_errors') and record.get('cleanup',{}).get('ok') is True
                    and record.get('restoration',{}).get('ok') is True and summary['contract_status']=='PASS'):
                record['status']='COMPLETED'
                record['last_successful_stage']='evidence_and_restoration'
        except Exception as exc:record['errors'].append(dict(stage='analysis',type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
        if gate_freeze is not None and hashlib.sha256(gate_freeze.read_bytes()).hexdigest()!=freeze_hash:
            record['status']='FAIL'
            record['errors'].append(dict(stage='gate_integrity',message='Frozen gates changed during holdout'))
        record['finished_at']=now()
        write_json(output/'result.json',record)
    return record


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--phase',choices=('stationary','shadow'),required=True)
    parser.add_argument('--profile',choices=('N0','N1','N2'),default='N0')
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--offset',type=float,choices=(0,.5,-.5),default=0)
    parser.add_argument('--dataset',choices=('calibration','holdout'),default='calibration')
    parser.add_argument('--gate-freeze',type=Path)
    args=parser.parse_args()
    result=execute(args.host,args.output,args.phase,profile=args.profile,seed=args.seed,offset=args.offset,dataset=args.dataset,gate_freeze=args.gate_freeze)
    print(json.dumps(result,allow_nan=False))
    return 0 if result['status']=='COMPLETED' else 1


if __name__=='__main__':raise SystemExit(main())
