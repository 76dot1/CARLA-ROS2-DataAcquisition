"""Offline reanalysis; preserves trial, legacy assessment and historical replay."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.evaluation import evaluate
from autonomy.m2_closed_loop import localization_metrics
from autonomy.validation_semantics import ABS_TOL, REL_TOL, StopDuration, compare_records
import replay_m2_c1

# Only aggregate physical measurements; raw frames, timestamps and state labels
# never enter this allowance. This changes no vehicle-performance threshold.
MEASUREMENTS = frozenset(('mean', 'min', 'max', 'rmse', 'p95', 'mae', 'bias',
    'max_abs', 'ready_ratio', 'initialization_s', 'longest_invalid_s',
    'steady_longest_invalid_s', 'cruise_speed_mae_mps', 'cross_track_rmse_m',
    'cross_track_max_m', 'min_lane_margin_m', 'peak_speed_mps', 'final_speed_mps',
    'remaining_m', 'endpoint_distance_m', 'simulation_seconds'))


def measurement_paths(value, path=()):
    if isinstance(value, dict):
        return set().union(*(measurement_paths(v, path+(k,)) for k,v in value.items()))
    return {path} if type(value) is float and path[-1] in MEASUREMENTS else set()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def stop_window(samples, *, sensor=False):
    timer = StopDuration()
    maximum_frame = None
    for row in samples:
        if sensor:
            progress = row['control']['route']
            timestamp,frame = row['simulation_time_s'],row['simulation_frame']
            satisfied = bool(progress and progress['stopped'])
        else:
            timestamp,frame = row['simulation_seconds'],row['frame']
            satisfied = (row['speed_mps'] <= .2 and abs(row['remaining_m']) <= 1
                         and row['endpoint_distance_m'] <= 1)
        timer.update(timestamp, frame, satisfied)
        maximum_frame = frame
    return dict(**timer.summary(),last_frame=maximum_frame)


def analyze(folder, output):
    folder,output = Path(folder).resolve(),Path(output).resolve()
    if folder == output or folder in output.parents:
        raise ValueError('Output must be outside original evidence')
    output.mkdir(parents=True,exist_ok=False)
    top,run,metric = (read(folder/p) for p in ('result.json','run/result.json','localization-metrics.json'))
    assessment = read(folder/'retry-assessment.json')
    rows,cycles,samples = (lines(folder/p) for p in ('sensors/shadow.jsonl','run/control-cycles.jsonl','run/samples.jsonl'))
    stored = dict(localization=metric,driving=top['evaluation'])
    recalculated = dict(localization=localization_metrics(rows,read(folder/'sensors/collector.json'),
        top['cleanup'],top['restoration'],run['status']=='COMPLETED'),driving=evaluate(samples,20/3.6,0))
    numeric_differences = compare_records(stored,recalculated,numeric_paths=measurement_paths(stored))
    # These comparisons are EXACT: no numeric allowlist for recorded commands.
    controls_equal = not compare_records([r['control'] for r in rows],[r['control'] for r in cycles])
    assessment_differences = []
    for field,original in [('localization',metric),('driving',top['evaluation']),
                           ('cleanup',top['cleanup']),('restoration',top['restoration'])]:
        assessment_differences += compare_records(original,assessment[field])
    expected_status = assessment['raw_runtime_status']==top['status'] and assessment['status']=='FAIL'
    expected_kind = assessment['failure_kind']=='POSTRUN_VERIFICATION_INCOMPLETE'
    legacy = replay_m2_c1.execute(folder,output/'legacy-replay')
    replay_cycles = lines(output/'legacy-replay/run/control-cycles.jsonl')
    last = cycles[-1]
    sensor_stop,gt_stop = stop_window(cycles,sensor=True),stop_window(samples)
    timing_equal = [r['simulation_frame'] for r in cycles]==[r['simulation_frame'] for r in replay_cycles]
    recorded_progress = [r['control']['route']['progress_m'] if r['control']['route'] else None for r in cycles]
    replay_progress = [r['control']['route']['progress_m'] if r['control']['route'] else None for r in replay_cycles]
    # Local projection subtracts world coordinates of order 100 m: tiny progress
    # inherits their absolute rounding, not just ULPs of the small difference.
    progress_differences = compare_records(recorded_progress,replay_progress,
        numeric_paths={(i,) for i,v in enumerate(recorded_progress) if type(v) is float},abs_tol=1e-13)
    assessment_termination_equal = (assessment['termination']['frame']==last['simulation_frame']
        and assessment['termination']['cycle']==len(cycles))
    checks = dict(numeric_comparison=not numeric_differences,
        recorded_sensor_control_exact=controls_equal,legacy_replay=legacy['pass'],
        frame_sequence_exact=timing_equal,progress_recomputed_close=not progress_differences,
        historical_assessment_fields_exact=not assessment_differences,
        historical_status_and_failure_kind_exact=expected_status and expected_kind,
        termination_frame_exact=assessment_termination_equal and replay_cycles[-1]['simulation_frame']==last['simulation_frame'])
    report = dict(status='PASS' if all(checks.values()) else 'FAIL',
        scope='OFFLINE VALIDATION SEMANTICS; does not upgrade historical trial',
        numeric_tolerance=dict(abs_tol=ABS_TOL,rel_tol=REL_TOL,allowed_paths=[list(p) for p in sorted(measurement_paths(stored))]),
        checks=checks,numeric_differences=numeric_differences,assessment_differences=assessment_differences,
        progress_comparison=dict(abs_tol_m=1e-13,rel_tol=REL_TOL,differences=progress_differences,
            maximum_difference_m=max(abs(a-b) for a,b in zip(recorded_progress,replay_progress) if a is not None)),
        original_runtime_status=top['status'],original_assessment_status=assessment['status'],
        original_failure_kind=assessment['failure_kind'],sensor_stop=sensor_stop,gt_stop=gt_stop,
        raw_sensor_max_frame=max(r['sensor_frame'] for r in lines(folder/'sensors/raw-sensors.jsonl')),
        recorded_termination_frame=last['simulation_frame'],legacy_replay=legacy,
        elapsed_one_second_proven=sensor_stop['elapsed_time_pass'] and gt_stop['elapsed_time_pass'],
        actual_rerun='NOT_RUN',carla_connections=0,
        raw_hashes={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest()
                    for p in folder.rglob('*') if p.is_file()})
    (output/'semantics-result.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();result=analyze(args.input,args.output)
    print(json.dumps({k:v for k,v in result.items() if k not in ('raw_hashes','legacy_replay','numeric_tolerance')},ensure_ascii=False))
    raise SystemExit(0 if result['status']=='PASS' else 1)
