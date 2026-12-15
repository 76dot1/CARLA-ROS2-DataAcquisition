import json,sys,math
from pathlib import Path
sys.path.insert(0,'src')
import carla
from autonomy.adapters.m1_session_adapter import SessionObserver
p=Path('results/curve/curve-20260921-Town04-N0-01')
cfg=json.loads(Path('results/curve/curve-20260921-Town04-survey/selected-route.json').read_text())
c=carla.Client('172.29.80.1',2000);c.set_timeout(10);w=c.get_world();m=w.get_map()
checks=[]
for idx,q in enumerate(cfg['route']):
 loc=carla.Location(x=q['x_m'],y=-q['y_m'],z=q['z_m'])
 a=m.get_waypoint(loc,project_to_road=False)
 item=dict(index=idx,requested=q,found=a is not None)
 if a is not None:
  t=a.transform;item.update(road_id=a.road_id,lane_id=a.lane_id,is_junction=a.is_junction,lane_width=a.lane_width,s=a.s,distance_m=t.location.distance(loc),location=dict(x=t.location.x,y=t.location.y,z=t.location.z))
  item['checks']=dict(nonjunction=not a.is_junction,road=a.road_id==q['road_id'],lane=a.lane_id==q['lane_id'],distance=t.location.distance(loc)<=.15,width=abs(a.lane_width-q['lane_width_m'])<=.05)
 item['pass']=a is not None and all(item['checks'].values())
 checks.append(item)
out=dict(scope='read-only map query after prepare failure; no retry',checks=checks,failed=[x['index'] for x in checks if not x['pass']],post=SessionObserver().snapshot('172.29.80.1'))
(p/'map-mismatch-diagnosis.json').write_text(json.dumps(out,indent=2))
print(json.dumps(dict(failed=out['failed'],first_failure=next((x for x in checks if not x['pass']),None),post=out['post'])))
