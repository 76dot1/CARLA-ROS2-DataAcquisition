"""Derive this one run's verdicts. No RPC/inference/raw edits."""
from pathlib import Path
import json,collections,math,hashlib
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
RUN='m4sr-20261013-town02-brake-only-12';RAW=ROOT/'results/m4'/RUN;CHECKS=RAW.with_name(RUN+'-checks')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines()]
life=lines(RAW/'lifecycle-stages.jsonl');slife=lines(RAW/'sensors/lifecycle-stages.jsonl')
rows=lines(RAW/'sensors/actuation-evaluation.jsonl');prep=[x for x in rows if x['event']=='ACTOR_PREPARATION']
apps=[x for x in rows if x['event']=='APPLICATION'];controls=[x for x in rows if x['event']=='ACTUAL_CONTROL_READBACK']
stable=next(x for x in prep if x['clock']['frame']==prep[-1]['stable_since_frame'])
boundaries=[x for x in life if x['stage'] in ['WORLD_A_INITIAL_RPC','WORLD_B_SR_INITIALIZED','WORLD_C_EGO_LEAD_CREATED','WORLD_D_AFTER_CLEANUP','WORLD_E_AFTER_RESTORE']]
restore=read(RAW/'world-restoration.json');initial=read(RAW/'world-before-full-identity.json')
initial_ids={x['id'] for x in initial['actors']};final_ids=set(restore['final_actor_readback']['actor_ids'])
new_ids=sorted(final_ids-initial_ids)
callback=read(RAW/'sensors/callback-summary.json');front=lines(RAW/'sensors/front-observations.jsonl')
result=read(RAW/'result.json');worker=read(RAW/'worker/cleanup.json')
maps=read(RAW/'map-api-calls.json');server=read(CHECKS/'lifecycle.json')
starts=collections.Counter(x['stage'] for x in life+slife if x['state']=='STARTED')
assert len(boundaries)==5 and {x['world_id'] for x in boundaries}=={initial['world_id']}
assert {x['map_raw'] for x in boundaries}=={'Carla/Maps/Town02'}
assert maps['attempts']==[] and maps['forwarded_map_calls']==0 and restore['map_load_calls']==0
assert prep[-1]['ready'] and prep[-1]['clock']['timestamp_s']-stable['clock']['timestamp_s']>=1
assert prep[-1]['clock']['timestamp_s']-prep[0]['clock']['timestamp_s']<=2
assert all(x['command']['throttle']==0 and x['command']['brake']==1 and x['api_returned'] for x in apps)
assert all(x['throttle']==0 and x['brake']==1 for x in controls)
assert all(not x['normal_sensor_control'] for x in rows if x['event']=='CYCLE_COMPLETE')
assert restore['ok'] and restore['settings'] and restore['weather'] and restore['position_error_m']==restore['angle_error_deg']==0
assert not any(restore['remaining_actors'].values())
assert all(v['count']==2 for v in callback.values())
assert server['ServerSuccess'] and server['ServerExitCode']==0 and server['PortsReleased'] and server['ProcessesReleased']
assert read(OUT/'restored-readback.json')['Status']=='RESTORED_READBACK_PASS'
assert read(OUT/'applied-readback.json')['Status']=='APPLIED_READBACK_PASS'
actuator_sensor_ids=read(RAW/'sensors/sensor-ownership.json')
owned_ids={actuator_sensor_ids['ego_id'],113,114,115,*[s['id'] for s in actuator_sensor_ids['sensors']]}
assert not owned_ids.intersection(final_ids)
summary={
 'run_id':RUN,'overall':'NOT_PASSED','normal_follow':'NOT_RUN','server_starts':1,'retries':0,
 'same_world':{'status':'PASS','boundaries':boundaries,'map_api':maps},
 'actor_preparation':{'status':'PASS','elapsed_simulation_s':prep[-1]['clock']['timestamp_s']-prep[0]['clock']['timestamp_s'],
 'continuous_stable_s':prep[-1]['clock']['timestamp_s']-stable['clock']['timestamp_s'],
 'first_clock':prep[0]['clock'],'stable_start':stable['clock'],'ready_clock':prep[-1]['clock'],'sample_count':len(prep),
 'ready_3d_speed_mps':{a:prep[-1]['gap'][a+'_gt_speed_mps'] for a in ['ego','lead']},
 'maximum_horizontal_displacement_m':{a:max(math.dist(x['gap'][a+'_transform']['location_m'][:2],prep[0]['gap'][a+'_transform']['location_m'][:2]) for x in prep) for a in ['ego','lead']}},
 'sensors':{'callback_status':'PASS_LIMITED_TWO_FRAMES','callbacks':callback,'radar_points':[len(x['radar_raw']['detections']) for x in front],
 'readiness':'FAIL','reason':'DETECTOR:BACKEND_TIMEOUT','four_origin_readiness':'NOT_VERIFIED_NO_FINAL_READINESS_RECEIPT',
 'inference_completed':0,'response_timeout_s':read(RAW/'worker/invocation.json')['response_timeout_s'],
 'worker_requests':lines(RAW/'worker/requests.jsonl'),'saved_warmup':read(RAW/'warmup-policy.json'),
 'limitation':'Backend READY means loaded model, not a completed first live inference; cold-start cause is a hypothesis, not established.'},
 'actuation':{'status':'PASS_BRAKE_ONLY','positive_throttle_applications':0,'full_brake_boundary_api_returns':len(apps),
 'creation_full_brake_returns':starts['CREATION_EGO_FULL_BRAKE'],'actual_control_readbacks':len(controls),'normal_core_calls':0},
 'cleanup':{'project_sensors':read(RAW/'sensors/cleanup.json'),'worker':worker,
 'worker_normal_exit':'FAIL','worker_terminated':not worker['alive'],
 'intermediate':restore['cleanup_progress'],'final_categories':restore['remaining_actors'],
 'declared_owned_ids':sorted(owned_ids),'declared_owned_actors_removed':'PASS',
 'final_new_actor_ids':new_ids,'all_new_actor_absence':'FAIL' if new_ids else 'PASS',
 'additional_actor_type_and_owner':'NOT_RECORDED; official ChangeRoadFriction spawning static.trigger.friction is a source-based hypothesis only.',
 'duplicate_lifecycle_starts':{k:v for k,v in starts.items() if v>1}},
 'world_restore':{'settings_weather_view':'PASS','same_map_no_reload':True,'receipt':restore,
 'entire_environment_restoration':'NOT_VERIFIED_ADDITIONAL_ACTOR_ID_116'},
 'execution':server,'runtime_errors':result['errors'],
 'windows':{'apply':read(OUT/'admin-apply-result.json'),'restore':read(OUT/'admin-restore-result.json'),
 'apply_readback':'PASS','restore_readback':'PASS','parent_exit_fields':read(OUT/'execution-closed.json')},
 'crash':{'server_exit':0,'observed_new_server_crash':False,'windows_events':read(CHECKS/'windows-application-events.json'),
 'wer_dump_inventory':read(CHECKS/'dump-inventory.json'),'historical_root_cause':'OPEN'},
 'next':'Offline analysis of first live inference timeout and extra Actor116 ownership; preserve criteria, no further execution.'}
with (OUT/'actual-assessment.json').open('x',encoding='utf8') as f:json.dump(summary,f,ensure_ascii=False,indent=2)
manifest={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for folder in [RAW,CHECKS,RAW.with_name(RUN+'-server')] for p in folder.rglob('*') if p.is_file()}
with (OUT/'actual-source-evidence-hashes.json').open('x',encoding='utf8') as f:json.dump(manifest,f,indent=2)
print(json.dumps({'overall':summary['overall'],'world':initial['world_id'],'preparation':summary['actor_preparation'],
 'callbacks':{k:v['count'] for k,v in callback.items()},'readiness':'FAIL','new_actor_ids':new_ids,
 'settings_weather_view':'PASS','server_exit':server['ServerExitCode'],'windows_restore':'PASS','evidence_files':len(manifest)},ensure_ascii=False,indent=2))
