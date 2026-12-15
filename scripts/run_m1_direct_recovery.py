"""One direct 20 km/h trial, with explicit capture/offset/interruption evidence."""
import argparse
import json
import math
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver, validate_snapshot, compare_snapshots, now
from autonomy.capture_evidence import validate_png


def save(path, value):
    temporary = path.with_name(path.name + '.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')
    temporary.replace(path)


def check_evidence(output, stored, capture):
    samples = [json.loads(line) for line in (output/'run/samples.jsonl').read_text(encoding='utf-8').splitlines()]
    if not samples or len(samples) != stored['sample_count']:
        raise ValueError('Missing or inconsistent sample log')
    if any(not math.isfinite(s['speed_mps']) for s in samples):
        raise ValueError('Invalid sample speed')
    proof = {'sample_count': len(samples), 'image_count': 0, 'image_bytes': 0,
             'matched_drive_frames': 0, 'capture': capture}
    if not capture:
        return proof
    folder = output/'run/frames'
    images = stored['images']
    names = [item['file'] for item in images]
    if (not names or len(names) != len(set(names))
            or any(Path(name).name != name or '/' in name or '\\' in name for name in names)
            or set(names) != {p.name for p in folder.glob('*.png')}):
        raise ValueError('Capture inventory missing, duplicated or inconsistent')
    frames = {s['frame']: s['simulation_seconds'] for s in samples}
    for item in images:
        path = folder/item['file']
        validate_png(path)
        proof['image_bytes'] += path.stat().st_size
        if item['frame'] in frames:
            if abs(item['simulation_seconds'] - frames[item['frame']]) > 1e-6:
                raise ValueError('Image timestamp differs from sample frame')
            proof['matched_drive_frames'] += 1
    proof['image_count'] = len(images)
    if proof['matched_drive_frames'] == 0 or proof['image_bytes'] > 200*1024**2:
        raise ValueError('No driving image or capture budget exceeded')
    return proof


def execute(host, output, *, capture=False, offset=0, kind='recovery', observer=None, runner=None):
    output = Path(output)
    if not host.strip():
        raise ValueError('Explicit host required')
    if (type(capture) is not bool or kind not in ('recovery', 'normal', 'offset', 'manual-interrupt')
            or offset not in (0, -.5, .5) or (kind == 'offset' and offset == 0)
            or (kind != 'offset' and offset != 0)):
        raise ValueError('Invalid trial kind, capture or offset')
    output.mkdir(parents=True, exist_ok=False)
    observer = observer if observer is not None else SessionObserver()
    record = dict(scope='DIRECT_PATH_RECOVERY_NOT_N1' if kind == 'recovery' else 'M1_FINAL_DIRECT_TRIAL',
                  kind=kind, run_id=output.name, status='FAIL', host=host,
                  speed_kmh=20, offset_m=offset, capture=capture, started_at=now(),
                  drive_attempts=0, last_successful_stage='output_created', errors=[])
    stage = 'config'
    try:
        config = json.loads((ROOT / 'config/m1_route.json').read_text(encoding='utf-8'))
        if (config['map'] != 'Town02' or config['map_route_verified'] is not True
                or config['dt'] != .05 or config['initial_speed_mps'] != 0
                or abs(config['cruise_speed_mps'] - 20/3.6) > 1e-12):
            raise ValueError('Recovery requires the existing 20 km/h Town02 configuration')
        record['last_successful_stage'] = stage
        stage = 'town02_preparation'
        record['before'] = observer.snapshot(host, prepare_town02=True)
        validate_snapshot(record['before'])
        save(output / 'before.json', record['before'])
        record['last_successful_stage'] = stage
        stage = 'drive'
        if runner is None:
            from autonomy.runner import run
            runner = run
        record['drive_attempts'] = 1
        save(output / 'started.json', record)
        result = runner(config, output / 'run', host, 20/3.6, offset, None, capture)
        record['run_status'] = result['status']
        stage = 'run_result'
        stored = json.loads((output / 'run/result.json').read_text(encoding='utf-8'))
        if stored != result:
            raise ValueError('Saved run result differs from returned result')
        record['evaluation'] = stored.get('evaluation')
        record['cleanup'] = stored.get('cleanup')
        record['collisions'] = stored.get('collisions')
        if (stored['errors'] or stored['collisions'] or stored['cleanup']['ok'] is not True
                or stored['cleanup']['collision_query_ok'] is not True
                or stored['environment']['collision_listening'] is not True
                or stored['collision_sensor_proof']['status'] != 'PASS'
                or stored['sample_count'] <= 0 or stored['capture'] is not capture
                or stored['offset_m'] != offset or stored['cruise_speed_mps'] != 20/3.6):
            raise ValueError('Run evaluation, evidence or cleanup failed')
        if kind == 'manual-interrupt':
            if (stored['status'] != 'INTERRUPTED' or stored['interruption']['stage'] != 'run'
                    or stored['planned_interrupt_step'] is not None or 'brake_error' in stored):
                raise ValueError('Actual in-run Ctrl+C with successful brake/cleanup required')
            record['interrupt_check'] = 'PASS'
            record['brake_evidence'] = 'Existing runner finally called emergency_brake without recorded error; physical stop not measured'
        elif stored['status'] != 'PASS' or stored['evaluation']['pass'] is not True:
            raise ValueError('Normal/offset driving evaluation failed')
        record['last_successful_stage'] = stage
        stage = 'capture_and_log_evidence'
        try:
            record['evidence'] = check_evidence(output, stored, capture)
            record['evidence']['status'] = 'PASS'
            record['last_successful_stage'] = stage
        except (Exception, KeyboardInterrupt) as exc:
            record['evidence'] = {'status': 'FAIL'}
            record['errors'].append(dict(stage=stage, type=type(exc).__name__,
                                         message=str(exc), traceback=traceback.format_exc()))
        # Read-only postcheck still runs after evidence failure. It cannot erase
        # that failure or turn the outer trial into PASS.
        stage = 'restoration'
        record['restoration'] = {'status': 'FAIL', 'ok': False}
        record['after'] = observer.snapshot(host)
        record['restoration'] = compare_snapshots(record['before'], record['after'])
        record['restoration']['status'] = 'PASS' if record['restoration']['ok'] is True else 'FAIL'
        if record['restoration']['ok'] is not True:
            raise ValueError('Town02 restoration mismatch')
        record['last_successful_stage'] = stage
        if not record['errors']:
            record['status'] = 'PASS'
    except (Exception, KeyboardInterrupt) as exc:
        record['errors'].append(dict(stage=stage, type=type(exc).__name__,
                                     message=str(exc), traceback=traceback.format_exc()))
    finally:
        record['observation_events'] = observer.events
        record['finished_at'] = now()
        try:
            save(output / 'recovery-result.json', record)
        except Exception as exc:
            record['status'] = 'FAIL'
            record['errors'].append(dict(stage='recovery_save', type=type(exc).__name__, message=str(exc)))
            print(json.dumps(record, allow_nan=False), file=sys.stderr)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--capture', choices=('true', 'false'), default='false')
    parser.add_argument('--offset', type=float, choices=(0, -.5, .5), default=0)
    parser.add_argument('--kind', choices=('recovery', 'normal', 'offset', 'manual-interrupt'), default='recovery')
    args = parser.parse_args()
    try:
        result = execute(args.host, args.output, capture=args.capture == 'true', offset=args.offset, kind=args.kind)
    except Exception as exc:
        print(f'Recovery blocked: {type(exc).__name__}: {exc}', file=sys.stderr)
        return 1
    print(json.dumps(result, allow_nan=False))
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
