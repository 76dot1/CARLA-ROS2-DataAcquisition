"""Saved-data contract and historical FAIL preservation checks only."""
from pathlib import Path
import hashlib,json,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=read(ROOT/'config/m3_urban_ego_only.json');endpoint=read(ROOT/'config/m3_urban_ego_endpoint.json')
diff={k:dict(b_stop=base.get(k,'ABSENT'),endpoint=endpoint.get(k,'ABSENT'))
 for k in base.keys()|endpoint.keys() if base.get(k)!=endpoint.get(k)}
assert set(diff)=={'termination_mode','endpoint_position_tolerance_m'}
old=read(ROOT/'results/resume/2026-10-10-endpoint-offline/before.json')['files']
prior={n:dict(expected=h,actual=sha(ROOT/n)) for n,h in old.items()
 if n.startswith('results/m3/m3urban-20261002-ego-only-01') or n in
 ['tests/test_m3_urban_boundary.py','tests/test_m3_urban_ego.py','tests/test_m3_urban.py']}
assert len(prior)==10 and all(x['expected']==x['actual'] for x in prior.values())
failure=read(ROOT/'results/m3/m3urban-20261002-ego-only-01/result.json')
assert failure['status']=='FAIL'
suite=read(HERE/'endpoint-72/result.json');same=read(HERE/'same-29/result.json')
endpoint_ids=[n for n in suite['passed_ids'] if n.startswith('test_m3_urban_endpoint.')]
assert len(endpoint_ids)==22
record=dict(status='PASS',mode_config_delta=diff,existing_baseline_default='baseline',
 production_changes=0,historical_FAIL_status=failure['status'],historical_fail_and_test_hashes=prior,
 same_29_ids=same['same_29_ids'],former_12_errors=same['old_error_12'],endpoint_tests_passed=endpoint_ids,
 unique_suite_size=72,duplicate_counting='same-29 is a subset of endpoint-72; not 101 unique tests',
 carla_actual_this_task=0,previous_actual_verdicts='PRESERVED_NOT_REEVALUATED',
 current_rpc_issue='PREVIOUS_STRAIGHT_PRECHECK_BLOCKED; NOT_TESTED_OR_AUTHORIZED_HERE')
with (HERE/'contract-review.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2)
print(json.dumps({k:v for k,v in record.items() if k not in ('endpoint_tests_passed','former_12_errors','historical_fail_and_test_hashes')},indent=2))
