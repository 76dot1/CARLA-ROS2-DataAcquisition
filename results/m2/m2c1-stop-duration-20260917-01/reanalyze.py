"""Read retry01 only; write a separate assessment, never synthesize a sample."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m2_closed_loop import evaluate_m2
from autonomy.validation_semantics import StopDuration

def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines()]

folder=ROOT/'results/m2/m2c1-20260917-N0-retry01'
cycles=lines(folder/'run/control-cycles.jsonl')
samples=lines(folder/'run/samples.jsonl')
timer=StopDuration()
for row in cycles:
    ego=row['localization']['ego'];progress=row['control']['route']
    if row['localization']['status']=='READY' and ego:
        timer.update(ego['stamp']['timestamp_s'],ego['stamp']['frame'],
            ego['speed_mps']<=.2 and abs(progress['remaining_m'])<=1
            and progress['endpoint_distance_m']<=1)
    else:timer.reset()
evaluation=evaluate_m2(samples)
assert timer.summary()['status']=='FAIL'
assert evaluation['gt_stop']['status']=='FAIL'
assert timer.samples==20 and evaluation['gt_stop']['consecutive_stop_samples']==20
assert .949999 < timer.duration_s < .950001
assert not evaluation['checks']['endpoint_stop']
before=read(Path(__file__).parent/'before.json')
changed=[p for p,h in before['protected'].items()
    if not Path(p).is_file() or hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
assert not changed,changed
report=dict(analysis_status='PASS',run_under_new_criterion='FAIL',failure_kind='STOP_DURATION_BELOW_1S',
    original_runtime_status=read(folder/'result.json')['status'],
    original_assessment_status=read(folder/'retry-assessment.json')['status'],
    sensor_stop=timer.summary(),gt_stop=evaluation['gt_stop'],evaluation=evaluation,
    last_sensor_frame=cycles[-1]['localization']['ego']['stamp']['frame'],
    last_gt_frame=samples[-1]['frame'],extra_samples_fabricated=0,actual_runs=0,
    minimum_additional_time_s=1.-timer.duration_s,
    next_cycle_note='At least one further valid observed cycle is needed; its state is unknown.',
    protected_hashes_verified=len(before['protected']))
target=Path(__file__).parent/'retry01-stop-reassessment.json'
target.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
assert read(target)==report
print(json.dumps(report,ensure_ascii=False,indent=2))
