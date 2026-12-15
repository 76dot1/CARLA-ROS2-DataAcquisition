import sys,json
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot
folder=Path(__file__).parent
observer=SessionObserver()
try:
 first=observer.snapshot('172.29.80.1')
 (folder/'first-independent-snapshot.json').write_text(json.dumps(first,indent=2))
 validate_snapshot(first,expected_map=first['map'])
 assert first['settings']['fixed_delta_seconds'] is None
 before=observer.snapshot('172.29.80.1',prepare_town02=True) if first['map']!='Town02' else first
 validate_snapshot(before)
 assert before['settings']['fixed_delta_seconds'] is None
 (folder/'town02-baseline.json').write_text(json.dumps(before,indent=2))
 print('Town02 async/null/rendered actor0 PASS')
finally:(folder/'baseline-events.json').write_text(json.dumps(observer.events,indent=2))
