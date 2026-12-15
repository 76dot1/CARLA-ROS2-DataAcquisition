"""Existing empty-Town02 preparation, then read-only live geometry. No spawn/tick."""
from pathlib import Path
import json, os, sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];os.chdir(ROOT);sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot
from autonomy.adapters.pi_straight_map import validate_geometry
from autonomy.pi_trial_io import write_json_new
policy=sys.argv[1];assert policy in ('baseline','candidate')
out=ROOT/f'results/m3/m3pi-20261010-straight-{policy}-01-checks'
observer=SessionObserver();initial=observer.snapshot('localhost');validate_snapshot(initial,expected_map=initial['map'])
assert initial['settings']['fixed_delta_seconds'] is None
prepared=observer.snapshot('localhost',prepare_town02=True) if initial['map']!='Town02' else initial
validate_snapshot(prepared)
import carla
client=carla.Client('localhost',2000);client.set_timeout(10)
world=client.get_world();road_map=world.get_map();actors=world.get_actors();stops=[];lights=[]
for light in actors.filter('traffic.traffic_light*'):
 for w in light.get_stop_waypoints():
  stops.append(w);lights.append(dict(actor_id=light.id,road=w.road_id,lane=w.lane_id,section=w.section_id,s=w.s))
if any((w.road_id,w.lane_id)==(12,-1) for w in stops):raise RuntimeError('LIVE_SIGNAL_ON_TEST_LANE')
doc=json.loads((ROOT/'config/m3_pi_straight_route.json').read_text('utf-8'))
geometry=validate_geometry(road_map,doc,carla.Location,road_map.to_opendrive(),stops)
record=dict(status='PASS_MAP_ACTORS_ONLY',initial=initial,prepared=prepared,geometry=geometry,stop_waypoints=lights,
 events=observer.events,spawn_calls=0,tick_calls=0,signal_mutations=0,
 remaining_gate='Owned vehicle physics/bbox, sensor READY, controller reset, initial state and command path checked inside unchanged runner before first positive throttle')
write_json_new(out/'server-precheck.json',record)
print(json.dumps(dict(status=record['status'],initial_map=initial['map'],map=prepared['map'],geometry=geometry),indent=2))
