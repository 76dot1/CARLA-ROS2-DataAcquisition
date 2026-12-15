"""Derive resume08 evidence only; no CARLA imports, commands or raw rewrites."""
from pathlib import Path
import collections
import hashlib
import json
import math
import zlib

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
RUN='m4sr-20261013-brake-only-08'
RAW=ROOT/'results/m4'/RUN
CHECKS=RAW.with_name(RUN+'-checks')
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines()]

rows=lines(RAW/'sensors/actuation-evaluation.jsonl')
prep=[r for r in rows if r['event']=='ACTOR_PREPARATION']
apply=[r for r in rows if r['event']=='APPLICATION']
controls=[r for r in rows if r['event']=='ACTUAL_CONTROL_READBACK']
life=lines(RAW/'lifecycle-stages.jsonl')
sensorlife=lines(RAW/'sensors/lifecycle-stages.jsonl')
front=lines(RAW/'sensors/front-observations.jsonl')
worker=lines(RAW/'worker/requests.jsonl')
starts=collections.Counter(r['stage'] for r in life+sensorlife if r['state']=='STARTED')
stable=next(r for r in prep if r['clock']['frame']==prep[-1]['stable_since_frame'])
cb=read(RAW/'sensors/callback-summary.json')
sensor=read(RAW/'sensors/sensor-readiness.json')
restore=read(RAW/'world-restoration.json')
runtime=read(CHECKS/'supervisor-result.json')
creation=next(r for r in life if r['stage']=='EGO_SPAWN_RETURN')
lead_birth=next(r for r in life if r['stage']=='SR_ACTOR_BATCH_FIRST_OBSERVATION')
def compact(r):
    gap=r['gap'];ret={'clock':r['clock']}
    for a in ('ego','lead'):
        v=gap[a+'_gt_velocity_world_mps']
        ret[a]={'position_m':gap[a+'_transform']['location_m'],'velocity_world_mps':v,
                'speed_3d_mps':math.sqrt(sum(x*x for x in v)),
                'horizontal_speed_mps':math.hypot(*v[:2]),'vertical_speed_mps':v[2]}
    return ret
actual=[r for r in worker if r.get('operation')=='detect']
assert len(actual)==1 and actual[0]['status']=='SUCCESS'
assert actual[0]['origin']['stamp']==front[-1]['rgb_stamp']
bgra=zlib.decompress((RAW/'sensors'/front[-1]['rgb_raw_file']).read_bytes())
assert hashlib.sha256(bgra).hexdigest()==front[-1]['rgb_sha256']
rgb=bytearray(len(bgra)//4*3)
for target,source in enumerate((2,1,0)):rgb[target::3]=bgra[source::4]
assert actual[0]['payload_sha256']==hashlib.sha256(rgb).hexdigest()
assert all(r['command']['throttle']==0 and r['command']['brake']==1 and r['api_returned'] for r in apply)
assert all(r['throttle']==0 and r['brake']==1 for r in controls)
assert all(len(sensor['ego_estimate']['origins'])==4 for _ in [0])
assert all(v['count']==2 for v in cb.values())
assert prep[-1]['ready'] and prep[-1]['clock']['timestamp_s']-stable['clock']['timestamp_s']>=1.-1e-7
assert not any(restore['remaining_actors'].values()) and not restore['ok']
assert not any(r['normal_sensor_control'] for r in rows if r['event']=='CYCLE_COMPLETE')
result={'run_id':RUN,'scope':'DERIVED_POSTRUN_ASSESSMENT; raw runtime result absent after native exit, not reconstructed',
 'overall':'NOT_PASSED','normal_follow':'NOT_RUN','server_starts':1,'retries':0,
 'actor_preparation':{'status':'PASS','frames':len(prep),'first':compact(prep[0]),'stable_start':compact(stable),
    'ready':compact(prep[-1]),'elapsed_simulation_s':prep[-1]['clock']['timestamp_s']-prep[0]['clock']['timestamp_s'],
    'continuous_stable_s':prep[-1]['clock']['timestamp_s']-stable['clock']['timestamp_s'],
    'ego_spawn_return':creation,'lead_first_batch_observation':lead_birth,
    'creation_time_limit':'Observed spawn-return/batch-return frame; no invented engine-internal birth timestamp',
    'maximum_horizontal_displacement_m':{a:max(math.dist(r['gap'][a+'_transform']['location_m'][:2],prep[0]['gap'][a+'_transform']['location_m'][:2]) for r in prep) for a in ('ego','lead')}},
 'sensors':{'status':'PASS_LIMITED_TWO_FRAMES','callbacks':cb,'expected_frames':[55117,55118],
    'origin_contract':'PASS_FOUR_ORIGINS','localization_collector':read(RAW/'sensors/localization/collector.json'),
    'radar_points':[len(r['radar_raw']['detections']) for r in front],
    'live_inference':{'count':len(actual),'status':actual[0]['status'],'origin':actual[0]['origin'],
        'worker_elapsed_s':actual[0]['worker_elapsed_s'],'parent_elapsed_s':actual[0]['parent_elapsed_s'],
        'input_sha_matches_saved_bgra_after_existing_rgb_channel_conversion':True,'candidate_count':len(front[-1]['producer']['detection']['candidates'])},
    'stored_warmup_separate':{'iterations':10,'request_id':1},
    'lead_selection':front[-1]['producer']['selection'],'normal_control':'NOT_RUN'},
 'actuation':{'status':'PASS_BRAKE_ONLY','positive_throttle_applications':0,'boundary_full_brake_returns':len(apply),
    'creation_full_brake_returns':starts['CREATION_EGO_FULL_BRAKE'],'actual_control_readbacks':len(controls),
    'normal_core_calls':0,'collisions':max(len(r['gt']['collisions']) for r in rows if r['event']=='DECISION')},
 'cleanup':{'project_sensors':read(RAW/'sensors/cleanup.json'),'worker':read(RAW/'worker/cleanup.json'),
    'immediate_ego_readback':[r for r in life if r['stage']=='SR_PROVIDER_EGO_REMOVAL_READBACK'],
    'immediate_actor_cleanup':'NOT_VERIFIED_EGO_135_REMAINED',
    'final_actor_absence':'PASS_PRE_MAP_RESTORE_READBACK','remaining_actors':restore['remaining_actors'],
    'stage_start_counts':dict(starts),'duplicate_start_stages':{k:v for k,v in starts.items() if v>1}},
 'world_restore':{'status':'NOT_VERIFIED','receipt':restore,'external':read(CHECKS/'world-restoration-external.json'),
    'initial_map':read(RAW/'world-before.json')['map'],'settings_weather_readback':'NOT_RUN'},
 'execution':runtime,'crash':read(OUT/'unreal-crash/exception-summary.json'),
 'windows_restore':read(OUT/'restored-readback.json')['Status'],
 'next':'No further actual execution. Review map restore native crash and immediate Actor readback warning; normal FOLLOW remains unapproved.'}
(OUT/'actual-assessment.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps({'overall':result['overall'],'prep_s':result['actor_preparation']['elapsed_simulation_s'],
 'sensor_callbacks':{k:v['count'] for k,v in cb.items()},'live_inference':len(actual),'positive_throttle':0,
 'brake_api_returns':len(apply)+starts['CREATION_EGO_FULL_BRAKE'],
 'duplicate_stage_starts':result['cleanup']['duplicate_start_stages'],
 'world_restore':'NOT_VERIFIED','windows':result['windows_restore']},indent=2))
