"""Only saved resume08/12 evidence; no CARLA, worker launch or model imports."""
from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):return [json.loads(x) for x in p.read_text(encoding='utf-8-sig').splitlines()]

summary={}
for label,run in [('08','m4sr-20261013-brake-only-08'),('12','m4sr-20261013-town02-brake-only-12')]:
    raw=ROOT/'results/m4'/run
    messages=rows(raw/'worker/requests.jsonl')
    summary[label]={'run_id':run,'ready':messages[0],
        'requests':[{k:r[k] for k in ('kind','request_id','operation','worker_elapsed_s','parent_elapsed_s','warmup_iterations') if k in r}
                    | {'stamp':r.get('origin',{}).get('stamp')} for r in messages if r['kind']=='RESULT'],
        'cleanup':read(raw/'worker/cleanup.json'),
        'invocation':read(raw/'worker/invocation.json'),
        'callbacks':read(raw/'sensors/callback-summary.json'),
        'front_frames':[{'clock':r['clock'],'producer_status':r.get('producer',{}).get('status'),
            'error':r.get('producer',{}).get('error')} for r in rows(raw/'sensors/front-observations.jsonl')]}
raw=ROOT/'results/m4'/summary['12']['run_id']
life=rows(raw/'lifecycle-stages.jsonl');slife=rows(raw/'sensors/lifecycle-stages.jsonl')
initial=read(raw/'world-before-full-identity.json');restored=read(raw/'world-restoration.json')
initial_ids={a['id'] for a in initial['actors']}
new_ids=sorted(set(restored['final_actor_readback']['actor_ids'])-initial_ids)
assert new_ids==[116]
assert not any(restored['remaining_actors'].values())
assert summary['12']['cleanup']['forced_kill'] and summary['12']['cleanup']['exit_code']==-9
assert summary['12']['requests']==[]
assert summary['12']['invocation']['response_timeout_s']==2.
assert summary['08']['ready']['metadata']==summary['12']['ready']['metadata']
assert summary['08']['ready']['environment']==summary['12']['ready']['environment']
callback=summary['12']['callbacks']['rgb']['last']
first_cleanup=slife[0]
summary['12']['timeline']={
    'worker_spawn_utc':None,'ready_utc':None,
    'worker_stderr_verbatim':(raw/'worker/worker-stderr.log').read_text(),
    'live_request_frame':callback['frame'],
    'live_request_id':{'value':1,'basis':'RECONSTRUCTED_FROM_SEQUENTIAL_CODE_AND_NO_WARMUP; NOT_LOGGED'},
    'rgb_callback_last':callback,
    'serialize_send_receive_inference_response_timestamps':None,
    'timeout_utc':None,'kill_utc':None,
    'first_sensor_cleanup':first_cleanup,
    'callback_to_first_cleanup_s':(first_cleanup['monotonic_ns']-callback['monotonic_ns'])/1e9,
    'duration_scope':'Aggregate callback to cleanup; NOT isolated inference duration',
    'later_worker_close_idempotent_calls':[r for r in slife+life if 'ScenarioDetectorProcess' in r['stage'] or r['stage']=='PROJECT_WORKER_CLOSE']}
summary['12']['actors']={
    'initial_count':len(initial_ids),'world_id':initial['world_id'],
    'initial_friction_actors':[a for a in initial['actors'] if a['type_id']=='static.trigger.friction'],
    'intermediate':restored['cleanup_progress'],
    'final':restored['final_actor_readback'],'new_ids':new_ids,
    'actor116_type':'UNKNOWN_NOT_RECORDED','actor116_creator':'UNKNOWN_NOT_RECORDED',
    'actor116_owner':'UNKNOWN_NOT_RECORDED','hypothesis':'LIKELY official default ChangeRoadFriction; no direct ID evidence'}
tree=ET.parse(raw/'scenario.xosc')
assert not tree.findall('.//EnvironmentAction')
summary['xosc']={'explicit_environment_actions':0,'official_parser_default_friction':1.0,
    'official_commit':'94ff3b8af752bad2b9d464ad5105868906aa34c0',
    'code_path':'OpenScenario._create_environment_behavior -> get_friction_from_env_action(default 1.0) -> ChangeRoadFriction.update -> World.spawn_actor; returned handle ignored; no pool registration; AtomicBehavior.terminate only logs; Provider.cleanup deletes only pool actors'}
before=read(OUT/'before.json')
manifest=read(raw/'source-manifest.json')['files']
source_names=['src/autonomy/adapters/scenario_detector_process.py','scripts/scenario_detector_worker.py',
              'src/autonomy/adapters/scenario_runtime.py','src/autonomy/adapters/scenario_lifecycle.py']
summary['historical_source_matches_before']={n:before['files'][n]==manifest[n] for n in source_names}
assert all(summary['historical_source_matches_before'].values())
summary['classification']={
    'timeout_root_cause':'UNKNOWN; cold first inference LIKELY hypothesis only; individual timing absent',
    'ready_semantics':'CONFIRMED model loaded/CUDA sync, no predict yet; not first-inference readiness',
    'worker_exit':'CONFIRMED parent immediate kill on failure; cooperative shutdown never attempted in this branch',
    'worker_inference_state_at_kill':'UNKNOWN; timeout alone cannot prove a hung CUDA kernel',
    'actor116_identity':'UNKNOWN; code-level unmanaged friction spawn CONFIRMED; historical mapping LIKELY only'}
with (OUT/'saved-evidence-analysis.json').open('x',encoding='utf8') as f:json.dump(summary,f,ensure_ascii=False,indent=2)
print(json.dumps({'sources_match':summary['historical_source_matches_before'],
    'callback_to_cleanup_s':summary['12']['timeline']['callback_to_first_cleanup_s'],
    'initial_count':len(initial_ids),'new_ids':new_ids,'resume08_requests':summary['08']['requests']},ensure_ascii=False,indent=2))
