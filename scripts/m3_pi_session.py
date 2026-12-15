"""Small path/gate adapter for the existing straight PI pilot, never a controller."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import sys
import threading
import _thread
import time
import traceback
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.pi_trial_io import write_json_new
from autonomy.m3_pi_metrics import evaluate_folder


def read(path):
    return json.loads(Path(path).read_text('utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def load_session(path):
    s = read(path)
    lane = s['Scope'] == 'AUTHORIZED_LANE_RADAR_STATIC'
    if s['Scope'] not in ('AUTHORIZED_PI_PILOT','AUTHORIZED_LANE_RADAR_STATIC') or Path(s['Root']).resolve() != ROOT:
        raise ValueError('SESSION_ROOT_SCOPE')
    if (not re.fullmatch(r'm3lane-[a-z0-9-]+' if lane else r'm3pi-[a-z0-9-]+', s['RunId'])
            or s['Policy'] not in (('lane_radar_static',) if lane else ('baseline', 'candidate', 'candidate2', 'candidate3', 'candidate4'))):
        raise ValueError('SESSION_ID_POLICY')
    for key, suffix in (('Raw', ''), ('Checks', '-checks'), ('Server', '-server')):
        if Path(s[key]).resolve() != ROOT / 'results/m3' / (s['RunId'] + suffix):
            raise ValueError('SESSION_PATH_' + key)
    if not s['UserReady'] or Path(s['SourceManifest']).parent != Path(path).resolve().parent:
        raise ValueError('SESSION_AUTHORIZATION_MANIFEST')
    return s


def verify_sources(s):
    changes = [p for p, h in read(s['SourceManifest']).items() if sha(ROOT / p) != h]
    if changes:
        raise ValueError('SOURCE_CHANGED ' + ', '.join(changes))


def preparation_gate(s):
    """Consume this attempt's caller AND child result, not a historical PASS."""
    checks = Path(s['Checks']); folder = checks / 'preparation-invocation'
    outer = read(checks / 'preparation-exit.json')
    if outer['ExitCode'] != 0:
        raise ValueError('PREPARATION_EXIT')
    gate = read(folder / 'gate.json'); result = read(folder / 'preparation/passive-ready.json')
    invocation = read(folder / 'invocation.json'); receipt = read(Path(s['Server']) / 'server-started.json')
    supervisor = read(checks / 'supervisor-start.json')
    if outer['ExitCode'] != 0 or read(folder / 'observer-exit.json')['ExitCode'] != 0:
        raise ValueError('PREPARATION_EXIT')
    if (gate['Status'] != 'PREPARATION_GATE_PASS' or gate['AllowRpcProbe'] is not True
            or gate['ExitCode'] != 0 or gate['ObserverExitCode'] != 0
            or gate['Scope'] != 'LIVE_OS_OBSERVATION_ONLY' or gate['RpcStatus'] != 'NOT_VERIFIED'):
        raise ValueError('PREPARATION_GATE')
    if (result['Status'] != 'SERVER_PROCESS_READY_FOR_RPC_PROBE' or result['ExitCode'] != 0
            or result['Scope'] != gate['Scope'] or result['Last'] != gate['Last']
            or Path(gate['ResultPath']) != folder / 'preparation/passive-ready.json'):
        raise ValueError('PREPARATION_RESULT')
    last = gate['Last']
    if (last['ApprovedServerPid'] != receipt['ServerPid'] or last['ExpectedExecutable'] != receipt['Plan']['Executable']
            or last['ExpectedCreatedUTC'] != receipt['CreatedAt'] or last['ReadyForRpcProbe'] is not True
            or last['PortStatus'] != 'PORT_LISTEN_CONFIRMED' or not 240 <= last['AgeSeconds'] < 300
            or supervisor['RunId'] != s['RunId'] or Path(receipt['Plan']['Stdout']).parent != Path(s['Server'])):
        raise ValueError('PREPARATION_IDENTITY')
    args = invocation['Arguments']
    for key, expected in (('-ReceiptPath', Path(s['Server']) / 'server-started.json'),
                          ('-SupervisorReceiptPath', checks / 'supervisor-start.json'),
                          ('-BeforePath', checks / 'os-before-launch.json'),
                          ('-OutputDirectory', folder / 'preparation')):
        if Path(args[args.index(key) + 1]) != expected:
            raise ValueError('PREPARATION_ARGUMENT_' + key)
    if args[:2] != ['-NoProfile', '-File'] or Path(args[2]) != ROOT / 'scripts/observe_m3_pi_preparation.ps1':
        raise ValueError('PREPARATION_CALL_FORMAT')
    if invocation['CallerSha256'] != sha(ROOT / 'scripts/invoke_m3_pi_preparation.ps1'):
        raise ValueError('PREPARATION_CALLER_HASH')
    return gate


def precheck(s):
    verify_sources(s); preparation_gate(s)
    if s['Scope'] == 'AUTHORIZED_LANE_RADAR_STATIC':
        entry = runpy.run_path(str(ROOT/'scripts/run_m3_lane_radar_static.py'))
        r = dict(RunId=s['RunId'],status='BLOCKED_PRECHECK',spawn_calls=0,tick_calls=0)
        try:
            r.update(entry['prepare_map'](entry['load_inputs']()[0]));r['status']='PASS_MAP_ACTORS_ONLY'
        except BaseException:
            r['error']=traceback.format_exc()
        write_json_new(Path(s['Checks'])/'server-precheck.json',r)
        print(json.dumps(r,indent=2));return 0 if r['status']=='PASS_MAP_ACTORS_ONLY' else 1
    from autonomy.adapters.m1_session_adapter import SessionObserver, validate_snapshot
    from autonomy.adapters.pi_straight_map import validate_geometry
    out = Path(s['Checks']); observers = []
    r = dict(RunId=s['RunId'], status='BLOCKED_PRECHECK', started=now(),
             connection=dict(host='127.0.0.1', port=2000, timeout_s=30), spawn_calls=0, tick_calls=0)
    write_json_new(out / 'live-precheck-started.json', r)
    code = 1
    try:
        observer = SessionObserver(); observers.append(observer)
        initial = observer.snapshot('127.0.0.1', port=2000, rpc_timeout_s=30)
        r['initial'] = initial; validate_snapshot(initial, expected_map=initial['map'])
        if initial['settings']['fixed_delta_seconds'] is not None:
            raise ValueError('INITIAL_DT')
        if initial['map'] != 'Town02':
            observer = SessionObserver(); observers.append(observer)
            prepared = observer.snapshot('127.0.0.1', prepare_town02=True, port=2000, rpc_timeout_s=30)
        else:
            prepared = initial
        validate_snapshot(prepared); r['prepared'] = prepared
        import carla
        client = carla.Client('127.0.0.1', 2000); client.set_timeout(30)
        world = client.get_world(); road_map = world.get_map(); actors = world.get_actors()
        if actors.filter('vehicle.*') or actors.filter('walker.*') or actors.filter('sensor.*'):
            raise ValueError('UNEXPECTED_ACTORS')
        stops = []; lights = []
        for light in actors.filter('traffic.traffic_light*'):
            for w in light.get_stop_waypoints():
                stops.append(w); lights.append(dict(actor_id=light.id, road=w.road_id, lane=w.lane_id, section=w.section_id, s=w.s))
        if any((w.road_id, w.lane_id) == (12, -1) for w in stops):
            raise ValueError('LIVE_SIGNAL_ON_TEST_LANE')
        doc = read(ROOT / 'config/m3_pi_straight_route.json')
        r['geometry'] = validate_geometry(road_map, doc, carla.Location, road_map.to_opendrive(), stops)
        r['stop_waypoints'] = lights; r['status'] = 'PASS_MAP_ACTORS_ONLY'; code = 0
    except BaseException as ex:
        r.update(error=repr(ex), traceback=traceback.format_exc())
    finally:
        r['observers'] = [dict(events=o.events, connection=getattr(o, 'connection', None)) for o in observers]
        r['finished'] = now(); write_json_new(out / 'server-precheck.json', r)
    print(json.dumps(r, indent=2)); return code


def runner_arguments(s):
    if s['Scope'] == 'AUTHORIZED_LANE_RADAR_STATIC':
        return [str(ROOT/'scripts/run_m3_lane_radar_static.py'),'--output',s['Raw'],'--actual-authorized']
    return [str(ROOT / 'scripts/run_m3_pi_straight.py'), '--config',
            str(ROOT / f"config/m3_pi_straight_{s['Policy']}.json"), '--output', s['Raw'],
            '--actual-authorized', '--host', '127.0.0.1', '--port', '2000', '--connect-timeout', '30']


def admit_run(s):
    verify_sources(s); preparation_gate(s)
    pre = read(Path(s['Checks']) / 'server-precheck.json')
    if pre['RunId'] != s['RunId'] or pre['status'] != 'PASS_MAP_ACTORS_ONLY':
        raise ValueError('LIVE_PRECHECK_FAILED')
    show = read(Path(s['Checks']) / 'server-window-show.json')
    server = read(Path(s['Server']) / 'server-started.json')
    if show['ServerPid'] != server['ServerPid'] or not any(w['Visible'] and not w['Minimized'] for w in show['Windows']):
        raise ValueError('OWNED_SCREEN_NOT_VISIBLE')
    if s['Policy'] in ('candidate', 'candidate2', 'candidate3', 'candidate4'):
        gate = read(s['BaselineGate'])
        if gate['status'] != 'BASELINE_VALID_FOR_COMPARISON' or gate['SourceManifest'] != read(s['SourceManifest']):
            raise ValueError('BASELINE_GATE_FAILED')
    if Path(s['Raw']).exists():
        raise FileExistsError('RAW_ALREADY_EXISTS')


def claim_budget(s, kind):
    directory = Path(s['SourceManifest']).parent
    used = list(directory.glob(kind + '-attempt-*.json'))
    if len(used) >= (1 if s['Scope']=='AUTHORIZED_LANE_RADAR_STATIC' else 4):
        raise ValueError('ATTEMPT_BUDGET_EXHAUSTED')
    write_json_new(directory / f'{kind}-attempt-{len(used)+1}.json', dict(RunId=s['RunId'], UTC=now()))


def run_once(s, run=runpy.run_path):
    admit_run(s); claim_budget(s, 'runner')
    out = Path(s['Checks']); r = dict(RunId=s['RunId'], argv=runner_arguments(s), pid=os.getpid(),
                                     started=now(), runner_invoked=1, watchdog_fired=False)
    write_json_new(out / 'actual-started.json', r)
    def interrupt():
        r['watchdog_fired'] = True; _thread.interrupt_main()
    timer = threading.Timer(300, interrupt); timer.daemon = True; start = time.monotonic(); code = 1
    try:
        sys.argv = r['argv']; timer.start(); run(sys.argv[0], run_name='__main__'); code = 0
    except SystemExit as ex:
        code = ex.code if isinstance(ex.code, int) else 1
    except BaseException as ex:
        r.update(error=repr(ex), traceback=traceback.format_exc()); traceback.print_exc()
    finally:
        timer.cancel(); r.update(exit_code=code, wall_s=time.monotonic()-start, finished=now())
        write_json_new(out / 'runner-receipt.json', r)
    return code


def completion_gate(s, metrics, result, runner, lifecycle):
    reasons = []
    if metrics['conditions'] != 'VALID': reasons.append('DATA_INVALID')
    if metrics['driving'] != 'PASS_PENDING_SERVER_EXIT': reasons.append('DRIVING_FAILED')
    if runner.get('exit_code') != 0 or runner.get('watchdog_fired') or runner.get('RunId') != s['RunId']:
        reasons.append('RUNNER_EXIT_FAILED')
    if lifecycle.get('Status') != 'SERVER_EXIT_PASS' or lifecycle.get('RunId') != s['RunId']:
        reasons.append('SERVER_EXIT_FAILED')
    initial = result.get('controller_initial', {})
    if initial.get('integral') != 0 or initial.get('previous_target', 'MISSING') is not None:
        reasons.append('CONTROLLER_RESET')
    if not result.get('initial_state'): reasons.append('INITIAL_STATE_MISSING')
    n = result.get('command_attempts', 0)
    if n <= 0 or n != result.get('command_returns') or n != result.get('completed_cycles'):
        reasons.append('COMMAND_COUNTS')
    for stage in ('pre', 'adapter', 'post'):
        if result.get('connection', {}).get(stage, {}).get('status') != 'RETURNED': reasons.append('CONNECTION_' + stage)
    return dict(RunId=s['RunId'], status=('BASELINE_VALID_FOR_COMPARISON' if s['Policy']=='baseline' else 'CANDIDATE_FUNCTIONAL_PASS')
                if not reasons else 'ATTEMPT_GATE_FAILED', reasons=reasons)


def assess(s):
    verify_sources(s); checks = Path(s['Checks'])
    metrics, result = evaluate_folder(s['Raw'], read(ROOT / 'config/m3_pi_straight_criteria.json'))
    write_json_new(checks / 'metrics.json', metrics)
    gate = completion_gate(s, metrics, result, read(checks / 'runner-receipt.json'), read(checks / 'lifecycle.json'))
    gate['SourceManifest'] = read(s['SourceManifest']); write_json_new(checks / 'completion-gate.json', gate)
    print(json.dumps(dict(status=gate['status'], reasons=gate['reasons'], performance=metrics['performance'])))
    return 0 if not gate['reasons'] else 1


def main():
    p = argparse.ArgumentParser(); p.add_argument('action', choices=('precheck','run','assess'))
    p.add_argument('--session', required=True); a = p.parse_args(); s = load_session(a.session)
    os.chdir(ROOT)
    return {'precheck': precheck, 'run': run_once, 'assess': assess}[a.action](s)


if __name__ == '__main__':
    sys.exit(main())
