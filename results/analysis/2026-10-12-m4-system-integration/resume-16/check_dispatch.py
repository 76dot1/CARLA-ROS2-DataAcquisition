import json,copy
from pathlib import Path
from autonomy.adapters.scenario_runtime import validate_approval
a=json.loads(Path(__file__).with_name('approval-pending-diagnostics.json').read_text())
try:validate_approval(a)
except ValueError as e:assert 'diagnostics_ready' in str(e)
else:raise AssertionError('Unprepared dispatch accepted')
a['diagnostics_ready']=True  # In-memory validator input only; no ready approval file.
assert validate_approval(a)==a
for k,v in [('run_id','m4sr-20261013-town02-brake-only-10'),('scope','FOLLOW'),('initial_map_profile','Legacy'),('max_server_starts',2),('max_positive_throttle_applications',1),('normal_driving_authorized',True)]:
    b=copy.deepcopy(a);b[k]=v
    if k=='run_id':b['observation_confirmation_waiver']['run_id']=v
    try:validate_approval(b)
    except ValueError:pass
    else:raise AssertionError(k)
print('PASS fresh resume16 validation + unprepared/old Run/unsafe scope rejection; no CARLA import or launch.')
