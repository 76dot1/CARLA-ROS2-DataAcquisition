"""One authorized live precheck; no spawn/tick or connection retry."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,os,sys,traceback
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot
from autonomy.adapters.pi_straight_map import validate_geometry
from autonomy.pi_trial_io import write_json_new
policy=sys.argv[1];assert policy in ('baseline','candidate')
out=ROOT/f'results/m3/m3pi-20261011-straight-{policy}-02-checks'
for p,h in json.loads((HERE/'source-manifest-before.json').read_text('utf-8')).items():
 if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h:raise RuntimeError('SOURCE_CHANGED '+p)
assert json.loads((out/'preparation/passive-ready.json').read_text('utf-8-sig'))['Status']=='SERVER_PROCESS_READY_FOR_RPC_PROBE'
write_json_new(out/'live-precheck-started.json',dict(utc=datetime.now(timezone.utc).isoformat(),pid=os.getpid(),host='127.0.0.1',port=2000,timeout_s=30,max_attempts=1))
r=dict(status='BLOCKED_PRECHECK',connection=dict(host='127.0.0.1',port=2000,timeout_s=30),observers=[],spawn_calls=0,tick_calls=0,signal_mutations=0)
code=1
try:
 observer=SessionObserver();r['observers'].append(observer)
 initial=observer.snapshot('127.0.0.1',port=2000,rpc_timeout_s=30)
 validate_snapshot(initial,expected_map=initial['map']);assert initial['settings']['fixed_delta_seconds'] is None
 r['initial']=initial
 if initial['map']!='Town02':
  observer=SessionObserver();r['observers'].append(observer)
  prepared=observer.snapshot('127.0.0.1',prepare_town02=True,port=2000,rpc_timeout_s=30)
 else:prepared=initial
 validate_snapshot(prepared);r['prepared']=prepared
 import carla
 client=carla.Client('127.0.0.1',2000);client.set_timeout(30)
 r['geometry_client']=dict(host='127.0.0.1',port=2000,applied_timeout_s=30)
 world=client.get_world();road_map=world.get_map();actors=world.get_actors();stops=[];lights=[]
 if actors.filter('vehicle.*') or actors.filter('walker.*') or actors.filter('sensor.*'):raise RuntimeError('UNEXPECTED_ACTORS')
 for light in actors.filter('traffic.traffic_light*'):
  for w in light.get_stop_waypoints():
   stops.append(w);lights.append(dict(actor_id=light.id,road=w.road_id,lane=w.lane_id,section=w.section_id,s=w.s))
 if any((w.road_id,w.lane_id)==(12,-1) for w in stops):raise RuntimeError('LIVE_SIGNAL_ON_TEST_LANE')
 doc=json.loads((ROOT/'config/m3_pi_straight_route.json').read_text('utf-8'))
 r['geometry']=validate_geometry(road_map,doc,carla.Location,road_map.to_opendrive(),stops);r['stop_waypoints']=lights
 r.update(status='PASS_MAP_ACTORS_ONLY',remaining_gate='Owned vehicle physics/body, sensor READY, controller reset and initial state checked by unchanged runner before first positive throttle')
 code=0
except BaseException as ex:r.update(error=type(ex).__name__+': '+str(ex),traceback=traceback.format_exc())
finally:
 r['observers']=[dict(events=o.events,connection=getattr(o,'connection',None)) for o in r['observers']]
 r['finished_utc']=datetime.now(timezone.utc).isoformat();write_json_new(out/'server-precheck.json',r)
 print(json.dumps(r,indent=2))
sys.exit(code)
