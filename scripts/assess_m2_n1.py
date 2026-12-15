"""Offline audit only. Never imports CARLA or changes the completed raw run."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from autonomy.m2_closed_loop import evaluate_m2,localization_metrics
from autonomy.validation_semantics import StopDuration,compare_records
from analyze_m2_c1_semantics import measurement_paths
from run_m1_direct_recovery import check_evidence
from evidence_scope import audit_protection
from autonomy.shadow_profiles import specification
from autonomy.final_capture import audit_final_capture

def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def lines(path):return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines()]

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--audit',type=Path,required=True)
parser.add_argument('--run-id',required=True)
parser.add_argument('--seed',type=int,required=True)
args=parser.parse_args()
audit=args.audit
run_id=args.run_id
requested=0
folder=ROOT/'results/m2'/run_id
top,run,metrics,after,collector=[read(folder/name) for name in
    ('result.json','run/result.json','localization-metrics.json','after.json','sensors/collector.json')]
cycles=lines(folder/'run/control-cycles.jsonl');rows=lines(folder/'sensors/shadow.jsonl')
samples=lines(folder/'run/samples.jsonl')
timer=StopDuration();first_pass_frame=None
for row in cycles:
    ego=row['localization']['ego'];route=row['control']['route']
    if row['localization']['status']=='READY' and ego:
        timer.update(ego['stamp']['timestamp_s'],ego['stamp']['frame'],
            ego['speed_mps']<=.2 and abs(route['remaining_m'])<=1 and route['endpoint_distance_m']<=1)
    else:timer.reset()
    if timer.passed() and first_pass_frame is None:first_pass_frame=row['simulation_frame']
evaluation=evaluate_m2(samples)
recomputed=localization_metrics(rows,collector,top['cleanup'],top['restoration'],run['status']=='COMPLETED',profile='N1',seed=args.seed)
metric_diff=compare_records(metrics,recomputed,numeric_paths=measurement_paths(metrics))
evaluation_diff=compare_records(top['evaluation'],evaluation,numeric_paths=measurement_paths(top['evaluation']))
evidence=check_evidence(folder,run,True)
pngs=list((folder/'run/frames').glob('*.png'));image_bytes=sum(p.stat().st_size for p in pngs)
last_frame=cycles[-1]['simulation_frame'];last_progress=cycles[-1]['control']['route']
final_capture=audit_final_capture(folder/'run/frames',run['images'],run['capture_ledger'],last_frame=last_frame)
ready=[r for r in cycles if r['localization']['status']=='READY']
initial=[r for r in cycles if r['localization']['status']=='INITIALIZING']
preserved=read(audit/'before.json')
protected=preserved['protected']
# Immutable evidence and mutable development records retain their original hashes.
execution=read(audit/'execution-baseline.json')
scope=audit_protection(ROOT,protected,execution['all_code'])
changed=scope['evidence_changed']
code_changed=scope['execution_changed']
checks=dict(runtime_pass=top['status']=='FIRST_RUN_PASS' and run['status']=='COMPLETED',
    one_attempt=top['drive_attempts']==1,errors_empty=not top['errors'] and not run['errors'],
    sensor_duration=timer.duration_s>=1.0 and timer.passed(),
    gt_duration=evaluation['gt_stop']['stop_hold_duration_s']>=1.0 and evaluation['gt_stop']['status']=='PASS',
    stop_fields_consistent=not compare_records(timer.summary(),run['sensor_stop'])
        and not compare_records(run['sensor_stop'],top['sensor_stop'])
        and not compare_records(evaluation['gt_stop'],run['gt_stop'])
        and not compare_records(run['gt_stop'],top['gt_stop']),
    first_eligible_sensor_cycle_terminates=first_pass_frame==last_frame,
    initializing_braked=bool(initial) and all(r['control']['input_ego'] is None
        and r['control']['command']['throttle']==0 and r['control']['command']['brake']==1 for r in initial),
    sensor_control=bool(ready) and all(r['control']['applied'] and r['control']['input_origin']=='SENSOR'
        and r['control']['input_stamp_source']=='derived' and r['control']['input_ego']==r['localization']['ego']
        and r['control']['input_ego']['stamp']['frame']==r['simulation_frame'] for r in ready),
    invalid_zero=metrics['invalid_count']==0,localization_gate=top['localization_gate']['overall'],
    independent_control_log=not compare_records([r['control'] for r in cycles],[r['control'] for r in rows]),
    progress=last_progress['progress_m']>89 and last_progress['segment']>40,
    sensor_termination=run['sensor_finish'] and not run['supervisor_intervention'],
    driving=evaluation['pass'],collision_zero=not run['collisions'],
    numeric_recalculation=not metric_diff and not evaluation_diff,
    evidence=top['evidence']['status']=='PASS' and evidence['image_count']==len(pngs),
    png_inventory=sorted(p.name for p in pngs)==sorted(i['file'] for i in run['images'])
        and len({i['file'] for i in run['images']})==len(run['images']),
    budget=image_bytes<=200*1024**2,
    no_post_termination_frames=all(i['frame']<=last_frame for i in run['images']),
    final_capture_consistent=(run['final_capture_bytes']==top['final_capture_bytes']==final_capture['final_capture_bytes']
        and run['final_capture_file_count']==top['final_capture_file_count']==final_capture['final_capture_file_count']
        and run['final_capture']==top['final_capture']==final_capture),
    cleanup=top['cleanup']['ok'] and top['cleanup']['actors_absent'],
    restoration=top['restoration']['ok'],actors_absent=not any(after['actors'].values()),
    final_environment=after['map']=='Town02' and after['settings']['synchronous_mode'] is False
        and after['settings']['no_rendering_mode'] is False and after['settings']['fixed_delta_seconds'] is None,
    originals_preserved=not changed,execution_code_unchanged=not code_changed)
reference=ROOT/'results/m2/m2c1-20260917-N0-retry02'
settings=read(folder/'sensors/sensor-settings.json');reference_settings=read(reference/'sensors/sensor-settings.json')
def stable_settings(value):
    return {**value,'sensors':[{k:v for k,v in sensor.items() if k!='sensor_id'} for sensor in value['sensors']]}
sensor_ids={s['kind']:str(s['sensor_id']) for s in settings['sensors']}
planned_noise=specification('N1',args.seed)
fresh_checks=dict(condition=top['condition']=={**read(reference/'result.json')['condition'],'offset_m':requested,'profile':'N1','seed':args.seed},
    code_hashes=top['hashes']==execution['runtime'],
    sensor_settings=settings['noise_spec']==planned_noise and all(
        all(sensor['attributes'].get(k)==v for k,v in planned_noise['raw'][sensor['kind']].items()) for sensor in settings['sensors'])
        and settings['georeference']==reference_settings['georeference'] and all(sensor['mounting']=='identity' for sensor in settings['sensors']),
    first_cycle_initializing=cycles[0]['step']==0 and cycles[0]['localization']['status']=='INITIALIZING'
        and cycles[0]['control']['route'] is None and cycles[0]['sensor_stop']['consecutive_stop_samples']==0,
    initial_projection=bool(ready) and ready[0]['control']['route']['segment']==0 and abs(ready[0]['control']['route']['progress_m'])<.1,
    initial_stop_timer=bool(ready) and ready[0]['sensor_stop']['consecutive_stop_samples']==0,
    current_sensor_ids=all(bool(r.get(k)) and str(r[k]['sensor_id'])==sensor_ids[k] for r in cycles for k in ('gnss','imu')),
    callbacks_stopped=not top['cleanup']['errors'] and all(top['cleanup'].get('destroy_'+sensor_ids[k]) is True for k in sensor_ids),
    collector_drained=collector['unconsumed_callback_count']==0 and collector['pending_frames']==[])
checks.update({'fresh_'+k:v for k,v in fresh_checks.items()})
checks.update(offset_zero=run['environment']['offset_m']==0,noise_metadata=top['noise_spec']==planned_noise)
report=dict(run_id=folder.name,status='RETRY_PASS' if all(checks.values()) else 'FAIL',
    failure_kind=None if all(checks.values()) else 'POSTRUN_VALIDATION_FAILED',
    checks=checks,failed_checks=[k for k,v in checks.items() if not v],
    checkpoint=execution['checkpoint'],raw_runtime_status=top['status'],
    condition=top['condition'],sensor_stop=timer.summary(),gt_stop=evaluation['gt_stop'],
    termination=dict(frame=last_frame,cycle=len(cycles),step=cycles[-1]['step'],
        progress_m=last_progress['progress_m'],segment=last_progress['segment'],first_eligible_frame=first_pass_frame),
    localization=metrics,driving=evaluation,initialization_from_arming_s=top['initialization_from_arming_s'],
    control=dict(initializing=len(initial),ready=len(ready),gt_fallback_count=0 if checks['sensor_control'] else None),
    evidence=dict(**evidence,inventory_count=len(run['images']),max_image_frame=max(i['frame'] for i in run['images']),
        post_termination_frame_count=sum(i['frame']>last_frame for i in run['images']),
        final_drain_bytes=image_bytes-run['capture_bytes'],
        capture_call_note='Drive breaks at sensor termination. Existing finalizer calls save_images once to drain already received queue; no total-call-zero claim.'),
    final_capture=final_capture,cleanup=top['cleanup'],restoration=top['restoration'],after=after,
    numeric_comparison=dict(abs_tol=1e-15,rel_tol=1e-14,metric_differences=metric_diff,evaluation_differences=evaluation_diff),
    protection_scope=scope,changed_originals=changed,changed_code=code_changed,actual_drive_attempts=1,repeated_validation='INDIVIDUAL_RUN_ASSESSMENT',fresh_state_checks=fresh_checks)
parsed=[]
for p in folder.rglob('*.json'):read(p);parsed.append(str(p.relative_to(folder)))
report['parsed_json_files']=parsed
target=audit/(run_id+'-assessment.json')
with target.open('x',encoding='utf-8') as stream:
    stream.write(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False))
assert read(target)==report
print(json.dumps(report,ensure_ascii=False,indent=2))
raise SystemExit(0 if report['status']=='RETRY_PASS' else 1)
