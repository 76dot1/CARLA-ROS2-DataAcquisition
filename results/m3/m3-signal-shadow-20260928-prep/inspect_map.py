import sys,json
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot
import carla
out=Path('results/m3/m3-signal-shadow-20260928-prep')
b=SessionObserver().snapshot('localhost');(out/'fresh.json').write_text(json.dumps(b,indent=2))
validate_snapshot(b,expected_map=b['map'])
if b['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed delta')
if b['map']!='Town02':SessionObserver().snapshot('localhost',prepare_town02=True)
b=SessionObserver().snapshot('localhost');validate_snapshot(b);(out/'town02.json').write_text(json.dumps(b,indent=2))
c=carla.Client('localhost',2000);c.set_timeout(20);w=c.get_world();rows=[]
for a in w.get_actors().filter('traffic.traffic_light*'):
 t=a.get_transform(); stops=a.get_stop_waypoints();boxes=a.get_light_boxes()
 rows.append(dict(id=a.id,transform=str(t),stops=[dict(road=p.road_id,lane=p.lane_id,s=p.s,pose=str(p.transform),junction=p.is_junction) for p in stops],boxes=[str(b) for b in boxes]))
(out/'signals-static.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows[:5],indent=2));print('count',len(rows))
