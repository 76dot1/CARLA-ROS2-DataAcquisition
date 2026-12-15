"""Single authorized static Town04 preparation, same calls as curve_survey."""
import json
from pathlib import Path
import sys
sys.path.insert(0, 'src')
import carla
from autonomy.adapters.m1_session_adapter import SessionObserver, validate_snapshot, now
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.adapters.route_map_validation import validate_route_map

out = Path('results/curve/curve-20260921-canonical-preflight-audit')
host = sys.argv[1]
first = SessionObserver().snapshot(host)
write_json(out/'fresh.json', first)
validate_snapshot(first, expected_map=first['map'])
if first['settings']['fixed_delta_seconds'] is not None:
    raise ValueError('Unexpected fresh baseline; no repair')
client = carla.Client(host, 2000); client.set_timeout(60)
world = client.get_world()
load = dict(started_at=now(), load_count=0, previous_map=first['map'])
if first['map'] != 'Town04':
    load['load_count'] = 1
    write_json(out/'map-load.json', load)
    world = client.load_world('Town04')
load['finished_at'] = now()
write_json(out/'map-load.json', load)
after = SessionObserver().snapshot(host)
write_json(out/'town04.json', after)
validate_snapshot(after, expected_map='Town04')
if after['settings']['fixed_delta_seconds'] is not None:
    raise ValueError('Unexpected Town04 baseline; no repair')
config = json.loads(Path('results/curve/curve-20260921-Town04-survey/selected-route.json').read_text())
road = world.get_map()
stops = []
for signal in world.get_actors().filter('traffic.traffic_light*'):
    stops.extend(signal.get_stop_waypoints())
report = validate_route_map(road, config['route'], carla.Location, stops)
write_json(out/'live-static-preflight.json', report)
print(json.dumps(dict(status='PASS', fresh=first, prepared=after, static_route=report['status']), indent=2))
