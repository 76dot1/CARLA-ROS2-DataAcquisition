import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot
from autonomy.adapters.m2_shadow_adapter import write_json
folder=Path(__file__).parent
o=SessionObserver()
s=o.snapshot('172.29.80.1')
s['server_pid']=29156
write_json(folder/'fresh-server.json',s)
validate_snapshot(s,expected_map=s['map'])
assert s['settings']['fixed_delta_seconds'] is None
if s['map']!='Town02':
    loaded=o.snapshot('172.29.80.1',prepare_town02=True)
    write_json(folder/'explicit-town02-load.json',dict(snapshot=loaded,events=o.events))
s=SessionObserver().snapshot('172.29.80.1')
s['server_pid']=29156
write_json(folder/'independent-town02.json',s)
validate_snapshot(s)
assert s['settings']['fixed_delta_seconds'] is None
print(s)


