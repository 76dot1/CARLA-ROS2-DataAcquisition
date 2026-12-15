"""One declared M1 run, foreground Ctrl+C, read-only session postcheck."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import shutil
import subprocess
import sys
import traceback
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver, compare_snapshots, validate_snapshot, now

GIB = 1024**3
MAX_IMAGE_BYTES = 200*1024**2


def parse_server_created_at(value, label='CreatedAt'):
    """Compare Windows round-trip times without losing their seventh fractional digit."""
    pattern = (r'([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2})'
               r'(?:\.([0-9]{1,7}))?(Z|[+-][0-9]{2}:[0-9]{2})')
    match = re.fullmatch(pattern, value) if isinstance(value, str) else None
    if match is None:
        raise ValueError(f'Invalid {label}: expected timezone and at most 7 fractional digits')
    seconds, fraction, offset = match.groups()
    if offset != 'Z' and (int(offset[1:3]) > 23 or int(offset[4:6]) > 59):
        raise ValueError(f'Invalid {label}: timezone offset outside range')
    try:
        whole = datetime.fromisoformat(seconds + ('+00:00' if offset == 'Z' else offset))
        utc_seconds = whole.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError(f'Invalid {label}: calendar/time outside range') from exc
    return utc_seconds, int((fraction or '').ljust(7, '0'))


def check_server(path, current=None):
    """Validate supplied Windows evidence; never execute a Windows program."""
    raw = Path(path).read_bytes()
    receipt = json.loads(raw.decode('utf-8-sig'))
    pid = receipt['ServerPid']
    if type(pid) is not int or pid <= 0 or receipt['State'] != 'STARTED_MAP_NOT_VERIFIED':
        raise ValueError('Invalid server start receipt')
    plan = receipt['Plan']
    if plan['Arguments'][0] != '/Game/Carla/Maps/Town02' or plan['CanStart'] is not True:
        raise ValueError('Receipt is not for the dedicated Town02 server')
    receipt_created = parse_server_created_at(receipt['CreatedAt'], 'receipt.CreatedAt')
    if current is None:
        raise ValueError('Windows supervisor evidence required')
    current_created = parse_server_created_at(current['CreatedAt'], 'current.CreatedAt')
    if (current['Pid'] != pid or set(current['Owners']) != {pid}
            or current['Path'].casefold() != plan['Executable'].casefold()
            or current_created != receipt_created):
        raise ValueError('Server PID/path/creation-time/port mismatch')
    return {'receipt_sha256': hashlib.sha256(raw).hexdigest(), 'process': current, 'observed_at': now()}


def check_precheck(path, server_record, run_id, output, host, kind, speed, offset):
    raw = Path(path).read_bytes()
    evidence = json.loads(raw.decode('utf-8-sig'))
    if (not re.fullmatch(r'[0-9a-f]{32}', run_id or '')
            or evidence['schema_version'] != 1 or evidence['status'] != 'PASS'
            or evidence['run_id'] != run_id or kind != 'normal'
            or evidence['kind'] != kind or evidence['host'] != host
            or evidence['speed_kmh'] != speed or evidence['offset_m'] != offset
            or Path(evidence['worker_output']).resolve() != output.resolve()):
        raise ValueError('Windows precheck binding mismatch')
    ownership = check_server(server_record, evidence['server']['process'])
    if ownership['receipt_sha256'] != evidence['server']['receipt_sha256']:
        raise ValueError('Server receipt changed since Windows precheck')
    if evidence['hashes'] != hashes():
        raise ValueError('Code changed since Windows precheck')
    return dict(ownership, run_id=run_id, precheck_sha256=hashlib.sha256(raw).hexdigest())


def hashes(root=ROOT):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('src', 'config', 'scripts', 'tests')
            for p in sorted((root / folder).rglob('*'))
            if p.is_file() and p.suffix in ('.py', '.json', '.ps1')}


def save(path, data):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(data, indent=2, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def validate_request(config, kind, speed, offset):
    if kind not in ('normal', 'offset', 'manual-interrupt'):
        raise ValueError('Invalid trial kind')
    if not all(math.isfinite(v) for v in (speed, offset)) or speed != 20:
        raise ValueError('Final trial requires finite 20 km/h')
    if (kind == 'offset' and offset not in (-.5, .5)) or (kind != 'offset' and offset != 0):
        raise ValueError('Invalid offset for trial kind')
    if (config['map_route_verified'] is not True or config['map'] != 'Town02'
            or config['dt'] != .05 or config['initial_speed_mps'] != 0
            or not math.isfinite(config['cruise_speed_mps'])
            or abs(config['cruise_speed_mps'] - 20/3.6) > 1e-12
            or len(config['route']) < 2):
        raise ValueError('Unverified M1 configuration')
    for p in config['route']:
        if not all(math.isfinite(p[k]) for k in ('x_m', 'y_m', 'z_m', 'yaw_rad', 'lane_width_m')):
            raise ValueError('Invalid route numbers')


def check_space(output):
    # Production session runs in the existing WSL environment with output on C:.
    if not output.resolve().is_relative_to(Path('/mnt/c')):
        raise ValueError('Session output must be on /mnt/c in WSL')
    free = {p: shutil.disk_usage(p).free for p in ('/mnt/c', '/mnt/d', '/')}
    if free['/mnt/c'] < 22*GIB or free['/mnt/d'] < 25*GIB or free['/'] < 2*GIB:
        raise ValueError('C/D/WSL free-space reserve not met')
    return free


def check_run(result, kind):
    if result['errors'] or result['collisions'] or result['cleanup']['ok'] is not True:
        raise ValueError('Run or cleanup failed')
    if (result['cleanup']['collision_query_ok'] is not True
            or result['environment']['collision_listening'] is not True
            or result['collision_sensor_proof']['status'] != 'PASS'
            or result['sample_count'] <= 0):
        raise ValueError('Missing sensor/sample evidence')
    if kind == 'manual-interrupt':
        if (result['status'] != 'INTERRUPTED' or result['interruption']['stage'] != 'run'
                or result['planned_interrupt_step'] is not None):
            raise ValueError('Actual in-run manual interruption not demonstrated')
        return 'PASS'
    if result['status'] != 'PASS' or result['evaluation']['pass'] is not True:
        raise ValueError('Normal/offset trial did not pass')
    return 'NOT_APPLICABLE'


def execute(output, host, kind, speed=20, offset=0, *, observer=None, runner=None,
            space_check=check_space, hash_fn=hashes, config=None,
            server_record=None, server_check=None, precheck=None, run_id=None):
    output = Path(output)
    config = config if config is not None else json.loads((ROOT/'config/m1_route.json').read_text(encoding='utf-8'))
    validate_request(config, kind, speed, offset)
    if not host.strip() or output.exists():
        raise ValueError('Host required and output must not exist')
    free = space_check(output)
    ownership = (server_check(server_record) if server_check is not None else
                 check_precheck(precheck, server_record, run_id, output, host, kind, speed, offset))
    output.mkdir(parents=True, exist_ok=False)
    observer = observer if observer is not None else SessionObserver()
    record = {'scope': 'WSL_WORKER', 'overall_status': 'PENDING_WINDOWS_POSTCHECK',
              'run_id': ownership.get('run_id'), 'precheck_sha256': ownership.get('precheck_sha256'),
              'worker_output': str(output.resolve()), 'status': 'FAIL', 'kind': kind, 'host': host, 'started_at': now(),
              'speed_kmh': speed, 'offset_m': offset, 'capture': True,
              'end_policy': 'keep-open', 'server_state': 'NOT_CHECKED',
              'errors': [], 'drive_attempts': 0, 'free_before': free, 'server_before': ownership}
    stage = 'before_hashes'
    try:
        record['hashes_before'] = hash_fn()
        record['git'] = {}
        for key, args in (('HEAD', ['rev-parse', 'HEAD']), ('dirty', ['status', '--short'])):
            p = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, timeout=5)
            record['git'][key] = p.stdout.strip() if p.returncode == 0 else 'UNAVAILABLE'
        stage = 'before_snapshot'
        record['before'] = observer.snapshot(host, prepare_town02=True)
        validate_snapshot(record['before'])
        save(output/'session-before.json', record)
        if runner is None:
            from autonomy.runner import run
            runner = run
        stage = 'drive'
        record['drive_attempts'] = 1
        save(output/'session-started.json', record)
        result = runner(config, output/'run', host, speed/3.6, offset, None, True)
        record['run_status'] = result['status']
        stage = 'saved_result'
        raw = (output/'run/result.json').read_bytes()
        stored = json.loads(raw)
        if stored != result:
            raise ValueError('Saved result differs from returned result')
        record['run_result_sha256'] = hashlib.sha256(raw).hexdigest()
        stage = 'run_checks'
        expected_hashes = {k: v for k, v in record['hashes_before'].items()
                           if k.startswith(('src/', 'config/')) and k.endswith(('.py', '.json'))}
        if ({k.replace('\\', '/'): v for k, v in stored['hashes'].items()} != expected_hashes
                or stored['capture'] is not True or stored['offset_m'] != offset
                or stored['cruise_speed_mps'] != speed/3.6):
            raise ValueError('Run source hashes or declared conditions mismatch')
        record['interrupt_check'] = check_run(stored, kind)
        record['image_bytes'] = sum(p.stat().st_size for p in (output/'run/frames').glob('*.png'))
        if record['image_bytes'] > MAX_IMAGE_BYTES or record['image_bytes'] == 0:
            raise ValueError('Capture missing or budget exceeded')
        stage = 'after_snapshot'
        record['after'] = observer.snapshot(host)
        record['restoration'] = compare_snapshots(record['before'], record['after'])
        if record['restoration']['ok'] is not True:
            raise ValueError('Session restoration mismatch')
        record['server_state'] = 'TOWN02_OBSERVED_PENDING_WINDOWS_POSTCHECK'
        stage = 'after_hashes'
        record['hashes_after'] = hash_fn()
        if record['hashes_before'] != record['hashes_after']:
            raise ValueError('Code/configuration changed during trial')
        stage = 'after_space'
        record['free_after'] = space_check(output)
        record['status'] = 'PASS'
    except (Exception, KeyboardInterrupt) as exc:
        record['errors'].append({'stage': stage, 'type': type(exc).__name__,
                                 'message': str(exc), 'traceback': traceback.format_exc()})
    finally:
        record['observation_events'] = observer.events
        record['finished_at'] = now()
        try:
            save(output/'session-result.json', record)
        except Exception as exc:
            record['status'] = 'FAIL'
            record['errors'].append({'stage': 'session_save', 'message': str(exc)})
            print(f'Session save failed: {exc}', file=sys.stderr)
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--kind', choices=('normal',), required=True)
    parser.add_argument('--windows-before', type=Path, required=True)
    parser.add_argument('--run-id', required=True)
    parser.add_argument('--server-record', type=Path, required=True)
    parser.add_argument('--speed-kmh', type=float, default=20)
    parser.add_argument('--offset', type=float, default=0)
    args = parser.parse_args(argv)
    try:
        result = execute(args.output, args.host, args.kind, args.speed_kmh, args.offset,
                         server_record=args.server_record, precheck=args.windows_before, run_id=args.run_id)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, allow_nan=False))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
