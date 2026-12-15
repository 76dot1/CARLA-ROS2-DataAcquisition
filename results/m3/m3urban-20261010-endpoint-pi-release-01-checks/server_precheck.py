"""Approved server precheck: load empty Town02 if needed, no spawn or tick."""
from pathlib import Path
import json,sys,os
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot
from autonomy.adapters.m3_urban_ego import UrbanEgoAdapter
def read(p):return json.loads(p.read_text('utf-8'))
observer=SessionObserver();initial=observer.snapshot('localhost');validate_snapshot(initial,expected_map=initial['map'])
assert initial['settings']['fixed_delta_seconds'] is None
prepared=observer.snapshot('localhost',prepare_town02=True) if initial['map']!='Town02' else initial
validate_snapshot(prepared)
folder=HERE/'binding-precheck';folder.mkdir(exist_ok=False)
plan=read(ROOT/'config/m3_urban_ego_endpoint_pi_release.json')
a=UrbanEgoAdapter(folder,read(ROOT/plan['route_file']),read(ROOT/plan['signal_reference'])['signals'],read(ROOT/plan['policy_file']))
try:a.connect();binding=a.register_static_target()
finally:a.finish_observer()
result=dict(status='PASS',initial=initial,prepared=prepared,binding=binding,events=observer.events,spawn_calls=0,tick_calls=0,signal_mutations=0)
with (HERE/'server-precheck.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print(json.dumps(dict(status='PASS',initial_map=initial['map'],map=prepared['map'],version=prepared['server_version'],actors=prepared['actors'],binding=binding['bindings']),indent=2))
