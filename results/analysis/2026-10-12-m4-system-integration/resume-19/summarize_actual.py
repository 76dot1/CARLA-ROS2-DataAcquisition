"""Read-only reduction of this one actual run; no inference or CARLA import."""
import collections,hashlib,json
from pathlib import Path
ROOT=Path.cwd();HERE=Path(__file__).resolve().parent
run='m4sr-20261013-town02-follow-19';raw=ROOT/'results/m4'/run;checks=raw.with_name(run+'-checks')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):return [json.loads(l) for l in p.read_text(encoding='utf-8-sig').splitlines()]
def save(n,v):
    with (HERE/n).open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
a=rows(raw/'sensors/actuation-evaluation.jsonl');c=rows(raw/'sensors/commands.jsonl')
f=rows(raw/'sensors/front-observations.jsonl');life=rows(raw/'lifecycle-stages.jsonl')
requests=[x for x in a if x.get('event')=='APPLICATION' and x['reason'].startswith('NORMAL_SENSOR_')]
confirm=[x for x in a if x.get('event')=='CONTROL_CONFIRMED']
normal=[x for x in confirm if x['reason'].startswith('NORMAL_SENSOR_')]
cycles=[x for x in a if x.get('event')=='CYCLE_COMPLETE' and x.get('normal_sensor_control')]
terminal=next(x for x in a if x.get('event')=='TERMINAL_SAFETY_READBACK')
assert len(requests)==len(normal)>0
for x in normal:
    assert x['readback_clock']['frame']==x['request_clock']['frame']+1 and x['matched']
    # In chronological evidence, confirmation of previous request precedes the next one.
    following=[y for y in requests if y['clock']['frame']==x['readback_clock']['frame']]
    if following:assert a.index(x)<a.index(following[0])
gtpeak=max(cycles,key=lambda x:x['evaluation']['gt_speed_mps'])
sensorpeak=max(cycles,key=lambda x:x['evaluation']['sensor_speed_mps'])
prep=[x for x in a if x.get('event')=='ACTOR_PREPARATION'];ready=next(x for x in prep if x['ready'])
front=[]
for x in f[-3:]:
    p=x['producer'];d=p.get('detection',{});association=p.get('association',{})
    front.append(dict(clock=x['clock'],producer_status=p.get('status'),detection_status=d.get('status'),
        vehicle_confidences=[v['confidence'] for v in d.get('candidates',[])],
        association_threshold=association.get('input_confidence_threshold'),
        associated_candidates=len(association.get('candidates',[])),radar_points=len(x['radar_raw']['detections']),
        selection=p.get('selection')))
q=rows(raw/'worker/requests.jsonl');inf=[x for x in q if 'parent_elapsed_s' in x]
rest=read(raw/'world-restoration.json');initial=read(raw/'world-before-full-identity.json')
finalinventory=rest['final_actor_readback']
normal_command_rows=[x for x in c if x.get('application',{}).get('normal_sensor_control')]
assert all(x['detail']['ego_estimate']['status']=='READY' and len(x['detail']['ego_estimate']['origins'])==4 for x in normal_command_rows)
summary=dict(run_id=run,scope='ONE_ACTUAL_FOLLOW_TRIAL',preflight='PASS',server_starts=1,follow_attempts=1,
    status=read(raw/'final-result.json')['status'],normal_follow='NOT_PASSED',
    control=dict(requests=len(requests),confirmed=len(normal),positive_throttle=sum(x['command']['throttle']>0 for x in requests),
        command_reason_counts=dict(collections.Counter(x['reason'] for x in requests)),
        first_request=normal[0]['request_clock'],first_readback=normal[0]['readback_clock'],
        last_request=normal[-1]['request_clock'],last_readback=normal[-1]['readback_clock'],
        mismatches=0,all_confirmed_before_next_request=True,
        max_absolute_difference={k:max(abs(x['actual'][k]-x['expected'][k]) for x in normal) for k in ('throttle','brake','steer')},
        terminal_brake=confirm[-1],actual_mismatch_abort_test='NOT_EXERCISED'),
    clock=dict(boundaries=[x for x in life if x['stage'].startswith(('WORLD_A_','WORLD_B_','WORLD_C_','WORLD_D_','WORLD_E_')) and 'world_id' in x],
        actor_ready=ready['clock'],actor_preparation_s=ready['clock']['timestamp_s']-prep[0]['clock']['timestamp_s'],
        follow=read(raw/'sensors/follow-termination.json'),
        follow_18s_expiry_actual='NOT_EXERCISED; sensor abort at 3.2s',
        legacy_xosc_early_end='NOT_OBSERVED; 18s not reached; three hold conditions parser verified offline'),
    performance=dict(initial_gap_m=next(x['gt_gap_m'] for x in a if x.get('event')=='INITIAL_GAP_CHECK'),
        gt_peak_kmh=gtpeak['evaluation']['gt_speed_mps']*3.6,gt_peak_clock=gtpeak['clock'],gt_peak_command=gtpeak['final_command'],
        sensor_peak_kmh=sensorpeak['evaluation']['sensor_speed_mps']*3.6,sensor_peak_clock=sensorpeak['clock'],
        maximum_observed_progress_m=terminal['gt']['sample']['progress_m'],normal_last_progress_m=cycles[-1]['evaluation']['gt_progress_m'],
        minimum_observed_gap_m=min([x['evaluation']['gap_m'] for x in cycles]+[terminal['gt']['gap']['longitudinal_gt_gap_m']]),
        last_normal_gap_m=cycles[-1]['evaluation']['gap_m'],terminal_gap_m=terminal['gt']['gap']['longitudinal_gt_gap_m'],
        terminal_gt_speed_mps=terminal['gt']['sample']['speed_mps'],terminal_sensor_speed='NOT_OBSERVED_AFTER_BRAKING',
        normal_stop_hold_s=read(raw/'result.json')['pending_evaluation']['hold']['duration_s'],
        collision_events=sum(len(x.get('gt',{}).get('collisions',[])) for x in a),
        gt_safety_interventions=read(raw/'result.json')['pending_evaluation']['supervisor_interventions']),
    sensors=dict(callbacks=read(raw/'sensors/callback-summary.json'),localization=read(raw/'sensors/localization/collector.json'),
        successful_inferences=len(inf),first_inference_s=inf[0]['parent_elapsed_s'],max_inference_s=max(x['parent_elapsed_s'] for x in inf),
        final_inference_s=inf[-1]['parent_elapsed_s'],last_front_observations=front,
        first_ready_clock=normal[0]['request_clock'],normal_valid_sensor_commands=len(normal_command_rows),
        timeout='NOT_OBSERVED',stale_invalid='NOT_OBSERVED; final selection is valid absence, not stale/timeout'),
    cleanup=dict(worker=read(raw/'worker/cleanup.json'),sensor=read(raw/'sensors/cleanup.json')['sensors'],
        friction=[x for x in life if 'FRICTION' in x['stage']],initial_actor_count=len(initial['actors']),
        final_actor_readback=finalinventory,world_ok=rest['ok'],settings=rest['settings'],weather=rest['weather'],
        view_position_error_m=rest['position_error_m'],view_angle_error_deg=rest['angle_error_deg'],
        map_calls=read(raw/'map-api-calls.json'),restore_map_load_calls=rest['map_load_calls'],
        supervisor=read(checks/'supervisor-result.json'),windows_restore=read(HERE/'restored-readback.json'),
        execution=read(HERE/'execution-closed.json')),
    remaining='No new run. Analyze saved frame114218→114220 recognition/association and lead-loss safety boundary offline; do not relax thresholds.')
summary['analysis_correction']='First derived assessment counted only NORMAL_SENSOR_FOLLOW (24), omitting 40 valid-lead CRUISE commands. Final normal count is 64; raw records and verdict unchanged.'
save('actual-assessment-final.json',summary)
paths=[p for folder in (raw,checks,raw.with_name(run+'-server')) for p in folder.rglob('*') if p.is_file()]
save('actual-evidence-final-sha256.json',{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths})
print(json.dumps({k:v for k,v in summary.items() if k in ('status','performance')},indent=2))
print('commands',len(requests),'inferences',len(inf),'first',inf[0]['parent_elapsed_s'],'evidence files',len(paths))
