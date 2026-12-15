import sys,json,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot
from autonomy.adapters.m2_shadow_adapter import write_json
from run_m3_detector_shadow import execute,environment_preflight
folder=Path(__file__).parent
host='172.29.80.1'
server_pid=json.loads((ROOT/'results/m3/m3d2-20260923-stopped-lead-03-server/server-started.json').read_text(encoding='utf-8-sig'))['ServerPid']
run=ROOT/'results/m3/m3d2-20260923-stopped-lead-03'
assert not run.exists()
try:
    env=environment_preflight();write_json(folder/'environment-preflight.json',env)
    assert env['passed']
    o=SessionObserver();s=o.snapshot(host);s['server_pid']=server_pid
    write_json(folder/'fresh-snapshot.json',s)
    validate_snapshot(s,expected_map=s['map']);assert s['settings']['fixed_delta_seconds'] is None
    if s['map']!='Town02':
        loaded=o.snapshot(host,prepare_town02=True)
        write_json(folder/'explicit-town02.json',dict(snapshot=loaded,events=o.events))
    s=SessionObserver().snapshot(host);s['server_pid']=server_pid
    write_json(folder/'independent-town02.json',s)
    validate_snapshot(s);assert s['settings']['fixed_delta_seconds'] is None
    r=execute(host,run,Path('/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth'),association=True,gap_shadow=True,sensor_lead_shadow=True,follow_control=True,initial_gap_m=10.,observation_s=18.,stopped_lead=True)
    print(json.dumps(dict(status=r['status'],checks=r.get('checks'),errors=r['errors'],association=r.get('association'))),flush=True)
    raise SystemExit(0 if r['status']=='RUNTIME_PASS_PENDING_SERVER_EXIT' else 1)
except Exception as exc:
    write_json(folder/'outer-failure.json',dict(error=str(exc),traceback=traceback.format_exc()))
    raise
