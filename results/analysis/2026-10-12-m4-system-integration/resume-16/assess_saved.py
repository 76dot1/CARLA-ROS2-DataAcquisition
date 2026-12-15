"""Assess only saved resume16 evidence; no CARLA import, connection or mutation."""
import hashlib
import json
from pathlib import Path

ROOT = Path.cwd()
OUT = Path(__file__).parent
RUN = 'm4sr-20261013-town02-brake-only-16'
RAW = ROOT / 'results/m4' / RUN
CHECKS = RAW.with_name(RUN + '-checks')
SERVER = RAW.with_name(RUN + '-server')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def rows(path):
    return [json.loads(line) for line in path.read_text(encoding='utf8').splitlines()]


def save(name, value):
    with (OUT / name).open('x', encoding='utf8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)


def select(items, stage, state, **values):
    return [x for x in items if x['stage'] == stage and x['state'] == state
            and all(x.get(k) == v for k, v in values.items())]


def one(items, stage, state, **values):
    chosen = select(items, stage, state, **values)
    assert len(chosen) == 1, (stage, state, len(chosen))
    return chosen[0]


def duration(items, stage, **values):
    start = one(items, stage, 'STARTED', **values)
    end = one(items, stage, 'RETURNED', **values)
    assert start['pid'] == end['pid']
    return (end['monotonic_ns'] - start['monotonic_ns']) / 1e9


life = rows(RAW / 'lifecycle-stages.jsonl')
parent = rows(RAW / 'worker/parent-stages.jsonl')
worker = rows(RAW / 'worker/worker-stages.jsonl')
act = rows(RAW / 'sensors/actuation-evaluation.jsonl')
result = read(RAW / 'result.json')
rest = read(RAW / 'world-restoration.json')
initial = read(RAW / 'world-before-full-identity.json')
supervisor = read(CHECKS / 'supervisor-result.json')
closed = read(OUT / 'execution-closed.json')
restored = read(OUT / 'restored-readback.json')
spawn = one(life, 'WORLD_SPAWN_ACTOR', 'RETURNED', type_id='static.trigger.friction')
registered = one(life, 'PROJECT_FRICTION', 'REGISTERED')
actor_id = spawn['actor_id']
manager_start = one(life, 'SR_MANAGER_PROVIDER_CLEANUP', 'STARTED')
manager_return = one(life, 'SR_MANAGER_PROVIDER_CLEANUP', 'RETURNED')
destroy_start = one(life, 'PROJECT_FRICTION', 'DESTROY_STARTED', actor_id=actor_id)
destroy_return = one(life, 'PROJECT_FRICTION', 'DESTROY_RETURNED', actor_id=actor_id)
final_readback = one(life, 'RESTORE_FINAL_ACTOR_READBACK', 'RETURNED')
pool = one(life, 'SR_PROVIDER_POOL_BEFORE_CLEANUP', 'OBSERVED')
initial_actors = {x['id']: x['type_id'] for x in initial['actors']}
final_actors = {x['id']: x['type_id'] for x in rest['final_actor_readback']['actors']}
assert registered['session_id'] == RUN
assert registered['actor_id'] == actor_id and registered['type_id'] == spawn['type_id']
assert registered['world_id'] == spawn['world_id'] == initial['world_id']
assert registered['callsite'] == spawn['callsite']
assert registered['callsite']['class'] == 'ChangeRoadFriction'
assert registered['callsite']['function'] == 'update'
assert actor_id not in initial_actors
assert actor_id not in spawn['provider_pool_ids_at_return']
assert actor_id not in [x['id'] for x in pool['actors']]
ordered = [spawn, registered, manager_start, manager_return,
           destroy_start, destroy_return, final_readback]
assert len({x['pid'] for x in ordered}) == 1
assert all(a['monotonic_ns'] < b['monotonic_ns'] for a, b in zip(ordered, ordered[1:]))
assert destroy_return['returned'] is True
assert not any(x['stage'] == 'PROJECT_FRICTION' and x['state'] in
               ('REGISTRATION_BLOCKED', 'CLEANUP_FAILED') for x in life)
assert initial_actors == final_actors and actor_id not in final_actors
assert rest['all_new_actor_cleanup']['status'] == 'PASS'
assert not rest['all_new_actor_cleanup']['remaining_new_actors']
assert all(not ids for ids in result['remaining_actors'].values())

applications = [x for x in act if x['event'] == 'APPLICATION']
controls = [x for x in act if x['event'] == 'ACTUAL_CONTROL_READBACK']
decisions = [x for x in act if x['event'] == 'DECISION']
assert applications and controls
assert all(x['command']['throttle'] == 0 and x['command']['brake'] == 1
           and x['api_returned'] for x in applications)
assert all(x['throttle'] == 0 and x['brake'] == 1 for x in controls)
assert all(not x['supervisor_reasons'] and not x['gt']['collisions'] for x in decisions)
assert not any(x.get('normal_sensor_follow') for x in act)
prep = [x for x in act if x['event'] == 'ACTOR_PREPARATION']
ready = next(x for x in prep if x['ready'])
stable = next(x for x in prep if x['clock']['frame'] == ready['stable_since_frame'])
stable_samples = [x for x in prep if x['clock']['frame'] >= stable['clock']['frame']]
elapsed = ready['clock']['timestamp_s'] - prep[0]['clock']['timestamp_s']
hold = ready['clock']['timestamp_s'] - stable['clock']['timestamp_s']
assert elapsed <= 2 and hold >= 1
assert all(x['gap'][name] <= .2 for x in stable_samples
           for name in ['ego_gt_speed_mps', 'lead_gt_speed_mps'])

requests = rows(RAW / 'worker/requests.jsonl')
live = [x for x in requests if x['kind'] == 'RESULT']
assert len(live) == 1 and live[0]['operation'] == 'detect' and live[0]['status'] == 'SUCCESS'
deadline = one(parent, 'REQUEST_DEADLINE', 'STARTED')
validated = one(parent, 'RESULT', 'VALIDATED')
assert validated['parent_elapsed_s'] <= 2
assert validated['monotonic_ns'] / 1e9 < deadline['deadline_monotonic_s']
assert not any(x['stage'] in ('WORKER_KILL', 'REQUEST_FAILED') for x in parent)
assert result['worker_cleanup']['exit_code'] == 0
assert result['worker_cleanup']['cooperative_eof_requested']
assert not result['worker_cleanup']['forced_kill'] and not result['worker_cleanup']['errors']
assert result['sensor_diagnostic']['status'] == 'PASS'
assert len(result['sensor_diagnostic']['ego_estimate']['origins']) == 4
callbacks = read(RAW / 'sensors/callback-summary.json')
assert all(x['count'] == 2 for x in callbacks.values())
front = rows(RAW / 'sensors/front-observations.jsonl')

worlds = [x for x in life if x['stage'] in (
    'WORLD_A_INITIAL_RPC', 'WORLD_B_SR_INITIALIZED', 'WORLD_C_EGO_LEAD_CREATED',
    'WORLD_D_AFTER_CLEANUP', 'WORLD_E_AFTER_RESTORE') and x['state'] == 'OBSERVED']
assert len(worlds) == 5 and len({x['world_id'] for x in worlds}) == 1
assert all(x['map_raw'] == initial['map_raw'] == 'Carla/Maps/Town02' for x in worlds)
map_calls = read(RAW / 'map-api-calls.json')
assert not map_calls['attempts'] and map_calls['forwarded_map_calls'] == 0
assert rest['map_load_calls'] == 0
assert rest['ok'] and rest['settings'] and rest['weather'] and rest['map']
assert rest['position_error_m'] == rest['angle_error_deg'] == 0
assert result['scope'] == 'BRAKE_ONLY' and result['actual_driving'] == 'NOT_RUN'
assert not result['errors'] and result['official_runner_return']
assert supervisor['server_identity_matched'] and supervisor['server_exit_code'] == 0
assert supervisor['runner_exit_code'] == supervisor['supervisor_exit_code'] == 0
assert not supervisor['errors'] and not supervisor['forced_termination']
assert not supervisor['after']['processes'] and not supervisor['after']['ports']
assert closed['ApplyExit'] == closed['SessionExit'] == closed['RestoreExit'] == 0
assert closed['Failure'] is None
assert restored['Status'] == 'RESTORED_READBACK_PASS'
assert all(x['Matches'] for x in restored['Rules']) and not restored['WERPresent']

analysis = {
    'run_id': RUN, 'status': 'PASS', 'scope': 'LIMITED_BRAKE_ONLY_ACTUAL_DIAGNOSIS',
    'raw_result_status_preserved': result['status'],
    'normal_follow': 'NOT_RUN', 'm4_complete': False,
    'server_starts': 1, 'auto_retry_count': 0,
    'friction': {'status': 'PASS', 'spawn': spawn, 'registration': registered,
        'initial_actor_member': False, 'provider_member_at_spawn': False,
        'provider_member_before_cleanup': False, 'provider_before_cleanup': pool,
        'ordered_timeline': ordered,
        'destroy_attempt_count': len(select(life, 'PROJECT_FRICTION', 'DESTROY_STARTED', actor_id=actor_id)),
        'destroy_returned': True, 'present_in_final_world': False,
        'identity_limit': 'Actual returned handle in this run; no hardcoded ID or cross-run identity inference.'},
    'actors': {'status': 'PASS', 'initial_count': len(initial_actors), 'final_count': len(final_actors),
        'remaining_new_count': len(set(final_actors) - set(initial_actors)),
        'missing_initial_count': len(set(initial_actors) - set(final_actors)),
        'initial_id_and_type_set_preserved': initial_actors == final_actors,
        'vehicle_walker_sensor_final': result['remaining_actors'],
        'intermediate_status': rest['cleanup_progress']['status'],
        'intermediate_actor_count': len(rest['cleanup_progress']['actors']),
        'intermediate_friction_present': actor_id in rest['cleanup_progress']['actor_ids'],
        'automatic_unknown_actor_destroy': False},
    'preparation': {'status': 'PASS', 'elapsed_sim_s': elapsed, 'stable_hold_sim_s': hold,
        'start_frame': prep[0]['clock']['frame'], 'stable_since_frame': stable['clock']['frame'],
        'ready_frame': ready['clock']['frame'],
        'stable_max_ego_speed_mps': max(x['gap']['ego_gt_speed_mps'] for x in stable_samples),
        'stable_max_lead_speed_mps': max(x['gap']['lead_gt_speed_mps'] for x in stable_samples)},
    'sensors': {'status': 'PASS', 'callbacks': callbacks, 'origins_count': 4,
        'front_readiness': result['sensor_diagnostic']['sensors']['front_status'],
        'radar_points_by_front_record': [len(x['radar_raw']['detections']) for x in front],
        'scope_limit': 'Existing callbacks/frame/time/source/origin/front readiness; not every raw physical value or FOLLOW perception performance.'},
    'inference': {'status': 'PASS', 'request_id': live[0]['request_id'],
        'frame': live[0]['origin']['stamp']['frame'], 'parent_elapsed_s': validated['parent_elapsed_s'],
        'timeout_s': deadline['timeout_s'],
        'same_process_durations_s': {s: duration(worker, s, request_id=live[0]['request_id'])
                                     for s in ['MODEL_PREDICT', 'INFERENCE']},
        'warmup': read(RAW / 'warmup-policy.json'), 'worker_cleanup': result['worker_cleanup'],
        'timing_limit': 'Same-process monotonic duration including instrumentation, not pure GPU time.'},
    'actuation': {'status': 'PASS', 'full_brake_application_count': len(applications),
        'actual_control_readback_count': len(controls), 'positive_throttle_count': 0,
        'normal_follow': 'NOT_RUN', 'collision_events': 0, 'supervisor_veto_events': 0},
    'world': {'status': 'PASS', 'boundaries': worlds, 'map_api_calls': map_calls,
        'restoration_map_load_calls': rest['map_load_calls'], 'settings': rest['settings'],
        'weather': rest['weather'], 'view_position_error_m': rest['position_error_m'],
        'view_angle_error_deg': rest['angle_error_deg'], 'final_rpc_readback': 'PASS'},
    'server': {'status': 'PASS', 'supervisor': supervisor,
        'events': read(CHECKS / 'windows-application-events.json'),
        'dumps': read(CHECKS / 'dump-inventory.json')},
    'windows': {'status': 'PASS', 'execution': closed, 'independent_readback': restored},
    'historical_status': 'Resume06/08/12/14 NOT_PASSED unchanged; previous live RGB timeout and Unreal root causes OPEN.',
    'next_one': 'Propose one stationary-lead sensor FOLLOW trial under new approval; do not execute automatically.'}
save('actual-assessment.json', analysis)
manifest = {str(p.relative_to(ROOT)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest()
            for directory in (RAW, CHECKS, SERVER) for p in directory.rglob('*') if p.is_file()}
save('actual-evidence-sha256.json', manifest)
print(json.dumps({k: analysis[k] for k in ['status', 'preparation', 'inference', 'actors', 'actuation']}, ensure_ascii=False, indent=2))
print('Evidence files:', len(manifest))
