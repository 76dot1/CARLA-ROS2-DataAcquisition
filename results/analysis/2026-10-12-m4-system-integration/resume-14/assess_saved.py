"""Read-only assessment of the completed resume14 run; no CARLA imports."""
import hashlib
import json
from pathlib import Path

ROOT = Path.cwd()
OUT = Path(__file__).parent
RUN = 'm4sr-20261013-town02-brake-only-14'
RAW = ROOT / 'results/m4' / RUN
CHECKS = RAW.with_name(RUN + '-checks')
SERVER = RAW.with_name(RUN + '-server')
def read(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))
def rows(p):
    return [json.loads(line) for line in p.read_text(encoding='utf8').splitlines()]
def save(name, value):
    with (OUT / name).open('x', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
def one(items, stage, state, **values):
    selected = [x for x in items if x['stage'] == stage and x['state'] == state
                and all(x.get(k) == v for k, v in values.items())]
    assert len(selected) == 1, (stage, state, len(selected))
    return selected[0]
def duration(items, stage, **values):
    start = one(items, stage, 'STARTED', **values)
    end = one(items, stage, 'RETURNED', **values)
    assert start['pid'] == end['pid']
    return (end['monotonic_ns'] - start['monotonic_ns']) / 1e9

parent = rows(RAW/'worker/parent-stages.jsonl')
worker = rows(RAW/'worker/worker-stages.jsonl')
life = rows(RAW/'lifecycle-stages.jsonl')
act = rows(RAW/'sensors/actuation-evaluation.jsonl')
result = read(RAW/'result.json')
rest = read(RAW/'world-restoration.json')
supervisor = read(CHECKS/'supervisor-result.json')
complete = read(OUT/'execution-closed.json')
requests = rows(RAW/'worker/requests.jsonl')
actual = [r for r in requests if r['kind'] == 'RESULT']
assert len(actual) == 1 and actual[0]['request_id'] == 1
assert actual[0]['operation'] == 'detect' and actual[0]['status'] == 'SUCCESS'
deadline = one(parent, 'REQUEST_DEADLINE', 'STARTED')
validated = one(parent, 'RESULT', 'VALIDATED')
assert validated['monotonic_ns']/1e9 < deadline['deadline_monotonic_s']
assert not any(x['stage'] in ('WORKER_KILL', 'REQUEST_FAILED') for x in parent)
assert result['sensor_diagnostic']['status'] == 'PASS'
applications = [x for x in act if x['event'] == 'APPLICATION']
controls = [x for x in act if x['event'] == 'ACTUAL_CONTROL_READBACK']
assert all(x['command']['throttle'] == 0 and x['command']['brake'] == 1
           and x['api_returned'] for x in applications)
prep = [x for x in act if x['event'] == 'ACTOR_PREPARATION']
ready = next(x for x in prep if x['ready'])
stable = next(x for x in prep if x['clock']['frame'] == ready['stable_since_frame'])
worlds = [x for x in life if x['stage'] in (
    'WORLD_A_INITIAL_RPC','WORLD_B_SR_INITIALIZED','WORLD_C_EGO_LEAD_CREATED',
    'WORLD_D_AFTER_CLEANUP','WORLD_E_AFTER_RESTORE') and x['state'] == 'OBSERVED']
assert len(worlds) == 5 and len({x['world_id'] for x in worlds}) == 1
spawn = one(life, 'WORLD_SPAWN_ACTOR','RETURNED',type_id='static.trigger.friction')
pool = one(life, 'SR_PROVIDER_POOL_BEFORE_CLEANUP','OBSERVED')
assert spawn['actor_id'] not in spawn['provider_pool_ids_at_return']
assert spawn['actor_id'] not in [x['id'] for x in pool['actors']]
assert rest['all_new_actor_cleanup']['remaining_new_actors'] == [
    {'id':spawn['actor_id'], 'type_id':spawn['type_id']}]
assert rest['ok'] and rest['settings'] and rest['weather'] and rest['map']
assert rest['position_error_m'] == rest['angle_error_deg'] == 0
assert complete['ApplyExit'] == complete['RestoreExit'] == 0
assert read(OUT/'restored-readback.json')['Status'] == 'RESTORED_READBACK_PASS'
assert supervisor['server_exit_code'] == 0 and not supervisor['forced_termination']
front = rows(RAW/'sensors/front-observations.jsonl')
analysis = {
    'run_id': RUN, 'status': 'NOT_PASSED', 'diagnosis': {
        'first_live_timeout': 'NOT_REPRODUCED; previous timeout cause remains UNKNOWN',
        'last_confirmed_stage': 'RESULT_VALIDATED_AND_SENSOR_READINESS_PASS',
        'new_residual_cause': 'CONFIRMED_THIS_RUN_ONLY: ChangeRoadFriction.update direct spawn missing provider registration/teardown',
        'historical_resume12_actor116_identity': 'UNKNOWN; identical number across runs is not identity evidence'},
    'inference': {
        'request_id': 1, 'frame': actual[0]['origin']['stamp']['frame'],
        'parent_pid': parent[0]['pid'], 'worker_pid': worker[0]['pid'],
        'parent_elapsed_s': validated['parent_elapsed_s'],
        'deadline_timeout_s': deadline['timeout_s'],
        'remaining_at_validated_log_s': deadline['deadline_monotonic_s']-validated['monotonic_ns']/1e9,
        'same_process_durations_s': {s:duration(worker,s,**({'request_id':1} if s not in ('MODEL_IMPORTS','MODEL_LOAD') else {}))
            for s in ['MODEL_IMPORTS','MODEL_LOAD','RGB_ARRAY','MODEL_PREDICT','CUDA_SYNCHRONIZE','INFERENCE']},
        'ready_to_request_parent_s': (one(parent,'REQUEST_PREPARE','STARTED')['monotonic_ns']-one(parent,'MODEL_READY','RECEIVED')['monotonic_ns'])/1e9,
        'write_completed_from_deadline_start_s': one(parent,'REQUEST_WRITE','RETURNED')['monotonic_ns']/1e9-deadline['start_monotonic_s'],
        'timing_caveat': 'Durations use only same-process monotonic. UTC orders separate processes. Includes logging overhead, not pure GPU kernel time.',
        'warmup': read(RAW/'warmup-policy.json'),
        'worker_cleanup': result['worker_cleanup'],
        'parent_timeline': parent, 'worker_timeline': worker},
    'actors': {'friction_spawn':spawn, 'provider_before_cleanup':pool,
        'manager_cleanup': [x for x in life if x['stage']=='SR_MANAGER_PROVIDER_CLEANUP'],
        'action_terminate': 'No direct per-action terminate sidecar. Manager cleanup return plus pinned official terminate path; do not invent an action timestamp.',
        'initial_count':len(read(RAW/'world-before-full-identity.json')['actors']),
        'final_count':len(rest['final_actor_readback']['actors']),
        'remaining_new':rest['all_new_actor_cleanup'],
        'vehicle_walker_sensor_final':result['remaining_actors'],
        'intermediate_status':rest['cleanup_progress']['status'],
        'automatic_destroy':False},
    'preparation': {'ready':ready['ready'],
        'elapsed_sim_s': ready['clock']['timestamp_s']-prep[0]['clock']['timestamp_s'],
        'continuous_stable_sim_s':ready['clock']['timestamp_s']-stable['clock']['timestamp_s'],
        'start_frame':prep[0]['clock']['frame'],'ready_frame':ready['clock']['frame'],
        'stable_since_frame':stable['clock']['frame']},
    'sensors': {'readiness':result['sensor_diagnostic']['status'],
        'callbacks':read(RAW/'sensors/callback-summary.json'),
        'radar_points':[len(x['radar_raw']['detections']) for x in front],
        'limit':'Existing callback/origin/front-producer contract only; no normal FOLLOW or validation of every raw IMU/Radar physical value.'},
    'actuation': {'api_returned_fullbrake_count':len(applications),
        'actual_control_readbacks':len(controls), 'positive_throttle_count':0,
        'normal_follow':'NOT_RUN'},
    'world': {'boundaries':worlds,'map_api_calls':read(RAW/'map-api-calls.json'),
        'restore_map_load_calls':rest['map_load_calls'],
        'settings':rest['settings'],'weather':rest['weather'],
        'view_position_error_m':rest['position_error_m'], 'view_angle_error_deg':rest['angle_error_deg'],
        'all_actor_restoration':'FAIL'},
    'server':supervisor, 'windows': {'execution':complete,
        'restoration':read(OUT/'restored-readback.json'),
        'events':read(CHECKS/'windows-application-events.json'),
        'dumps':read(CHECKS/'dump-inventory.json')},
    'next_one_change':'Under new instruction: scenario_runtime.PacedWorld.spawn_actor and cleanup_manager_once ownership registration/one-time teardown for the verified ChangeRoadFriction handle, without official SR edits or broad type/ID deletion.'}
save('actual-assessment.json',analysis)
manifest={str(p.relative_to(ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest()
          for folder in (RAW,CHECKS,SERVER) for p in folder.rglob('*') if p.is_file()}
save('actual-evidence-sha256.json',manifest)
print(json.dumps({k:analysis[k] for k in ['diagnosis','preparation','actuation']},ensure_ascii=False,indent=2))
print('saved evidence files',len(manifest))
