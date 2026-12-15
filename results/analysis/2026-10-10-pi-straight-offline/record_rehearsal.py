"""Persist two SYNTHETIC fixtures to check runner -> writer -> evaluator CLI."""
from pathlib import Path
import json,runpy,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
import carla
def reject(*a,**k):raise AssertionError('CLIENT_FORBIDDEN_OFFLINE')
carla.Client=reject
from pi_straight_support import runner,Adapter,Observer
from autonomy.pi_trial_io import write_json_new
out=HERE/'synthetic-rehearsal';out.mkdir(exist_ok=False)
receipts=[]
for name in ('baseline','candidate'):
    result=runner.execute(out/name,ROOT/f'config/m3_pi_straight_{name}.json',
        adapter_factory=Adapter,observer_factory=Observer,display=None)
    assert result['status']=='OFFLINE_SYNTHETIC_COMPLETE',result['errors']
    receipts.append(dict(policy=name,status=result['status'],scope=result['scope'],rows=result['completed_cycles']))
sys.argv=['run_m3_pi_straight.py','--config',str(ROOT/'config/m3_pi_straight_baseline.json')]
runpy.run_path(str(ROOT/'scripts/run_m3_pi_straight.py'),run_name='__main__')
sys.argv=['evaluate_m3_pi_straight.py',str(out/'baseline'),str(out/'candidate'),str(out/'assessment.json')]
runpy.run_path(str(ROOT/'scripts/evaluate_m3_pi_straight.py'),run_name='__main__')
a=json.loads((out/'assessment.json').read_text('utf-8'))
assert a['candidate']['performance']=='FAIL' # synthetic speed 19.8 never reaches 20
assert a['comparison']['status']=='FAIL'
write_json_new(out/'receipt.json',dict(status='COMPLETE_VERIFIED_OFFLINE_WIRING',fixtures=receipts,
    speed_source='EXPLICIT_SYNTHETIC_PRESET_NO_VEHICLE_DYNAMICS',expected_nonreach_failure=True,
    client_calls=0,actual_runs=0))
print(json.dumps(receipts))
