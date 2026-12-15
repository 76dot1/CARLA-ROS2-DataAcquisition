import copy, hashlib, json, sys
from pathlib import Path
from unittest.mock import patch
sys.path[:0] = ['src', 'scripts']
import replay_m2_c1 as replay
import run_m2_closed_loop as cli
import autonomy.m2_closed_loop as core
base = Path('results/m2/m2c1-recovery-20260917-03')
reference_base = Path('results/m2/m2c1-recovery-20260917-02')
json_value = lambda value: json.loads(json.dumps(value, allow_nan=False))
source = Path('results/m2/m2c1-20260917-N0-01')
read = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
reference = read(reference_base/'replay-baseline/replay-result.json')
reference_cycles = [json.loads(l) for l in (reference_base/'replay-baseline/run/control-cycles.jsonl').read_text().splitlines()]
original_gt = core.gt_sample
capture_frames = []
hint_changes = []
def perturbed_gt(*args, **kwargs):
    sample = original_gt(*args, **kwargs)
    # Retain all evaluation values; move only evaluator's NEXT search hint back
    # one adjacent segment. This stays inside Route's local search window.
    old = sample['segment']
    sample['segment'] = max(0, old-1)
    if old != sample['segment']: hint_changes.append([old, sample['segment']])
    return sample

def capture_probe(self, *args):
    capture_frames.append(self.clock_value.frame)
    # Offline observer only: no PNG generation / camera / actuator.
with patch.object(core, 'gt_sample', side_effect=perturbed_gt), patch.object(replay.RecordedAdapter, 'save_images', capture_probe):
    changed = replay.execute(source, base/'replay-gt-hint-probe')
assert changed['pass'], changed
cycles = [json.loads(l) for l in (base/'replay-gt-hint-probe/run/control-cycles.jsonl').read_text().splitlines()]
assert hint_changes
assert len(cycles) == len(reference_cycles) == 426
assert [r['control'] for r in cycles] == [r['control'] for r in reference_cycles]
assert json_value(changed['last_sensor_progress']) == reference['last_sensor_progress']
assert changed['sensor_stop_ticks'] == reference['sensor_stop_ticks'] == 20
assert capture_frames == [r['simulation_frame'] for r in cycles]
original_rows = [json.loads(l) for l in (source/'sensors/shadow.jsonl').read_text().splitlines()]
assert len(original_rows) == 881
assert len(capture_frames) < len(original_rows)
assert capture_frames[-1] == cycles[-1]['simulation_frame'] == 6643
assert cycles[-1]['control']['route']['target']['speed_mps'] == 0
# Read-only evidence accounting: actual historical files through the replay
# termination frame. No claim about a newly executed camera/cleanup session.
original_run = read(source/'run/result.json')
progress = [r['control']['route']['progress_m'] for r in cycles if r['control']['route']]
assert max(progress) > 89.7 and progress[-1] > 89.7
assert changed['replay_status'] == 'COMPLETED' and changed['sensor_finish']
assert all(r['control']['route']['stopped'] for r in cycles[-20:])
inventory = original_run['images']
assert len({i['file'] for i in inventory}) == len(inventory)
prefix = [i for i in inventory if i['frame'] <= capture_frames[-1]]
assert prefix
prefix_bytes = sum((source/'run/frames'/i['file']).stat().st_size for i in prefix)
budget = 200*1024**2
assert 0 < prefix_bytes <= budget
from autonomy.adapters.m1_session_adapter import compare_snapshots
restoration = compare_snapshots(read(source/'before.json'),read(source/'after.json'))
assert original_run['cleanup']['ok'] and original_run['cleanup']['actors_absent']
assert restoration['ok']
assert original_run['status'] == 'FAIL' and original_run['errors']
report = dict(status='PASS', scope='OFFLINE RAW REPLAY PROBES; no CARLA connection, physics or PNG creation',
    original_status=read(source/'run/result.json')['status'], actual_retry='NOT_RUN',
    errors=[], gt_hint_changes=len(hint_changes), gt_hint_policy='next evaluator hint minus one adjacent segment; supervision unchanged',
    sensor_control_trace_identical=True, sensor_termination_identical=True,
    original_cycles=len(original_rows), replay_cycles=len(cycles),
    capture_calls=len(capture_frames), last_capture_frame=capture_frames[-1],
    post_termination_capture_calls=0, original_later_cycles_not_consumed=len(original_rows)-len(cycles),
    last_sensor_progress=changed['last_sensor_progress'],
    replay_status=changed['replay_status'], failure_kind=None,
    recorded_original=dict(status=original_run['status'],errors=original_run['errors'],
        failure_kinds=[e['type'] for e in original_run['errors']]),
    evidence_budget=dict(scope='historical PNG prefix through termination frame; not a new capture',
        image_count=len(prefix),bytes=prefix_bytes,budget_bytes=budget,status='PASS'),
    cleanup=dict(scope='recorded original run, no new actors',result=original_run['cleanup']),
    restoration=dict(scope='offline comparison of original before/after snapshots',result=restoration),
    limitation='Capture callback count verified offline; live camera draining and physical stopping remain NOT_RUN.')
cli.persist_top_result(base/'replay-gt-hint-probe', report)
assert read(base/'replay-gt-hint-probe/result.json') == json_value(report)
saved=read(base/'replay-gt-hint-probe/result.json')
assert saved['status']=='PASS' and saved['failure_kind'] is None
assert saved['recorded_original']==json_value(report['recorded_original'])
# Ensure serialization-aware equality does not hide semantic changes.
for field, replacement in [('status','FAIL'),('failure_kind','KeyboardInterrupt')]:
    different=copy.deepcopy(report);different[field]=replacement
    assert json_value(different)!=saved
for reasons in [('endpoint_limit','m2_fixed_cruise_dry_run'),
                ('m2_fixed_cruise_dry_run',),('m2_fixed_cruise_dry_run','different')]:
    different=copy.deepcopy(report)
    different['last_sensor_progress']['target']['reasons']=reasons
    assert json_value(different)!=saved
assert report['original_status'] == 'FAIL'
print(json.dumps(report, ensure_ascii=False))
