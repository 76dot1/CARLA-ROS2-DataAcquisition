import json,sys,math
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.route import Route
from autonomy.types import Point
D=json.loads(Path('config/m3_urban_town02_candidate.json').read_text());R=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in D['route']]);P=json.loads(Path('config/m3_urban_sensor_candidate.json').read_text())['body_prior'];print('prior',P)
for s in (72,74,76,78,80,82,84,86):
 q=R.at(s);a=R.at(s-.05);b=R.at(s+.05);h=math.atan2(b.y_m-a.y_m,b.x_m-a.x_m);dist=[]
 for x in (-P['rear_m'],P['front_m']):
  for y in (-P['half_width_m'],P['half_width_m']):
   v=Point(q.x_m+math.cos(h)*x-math.sin(h)*y,q.y_m+math.sin(h)*x+math.cos(h)*y,0)
   dist.append(min(R.project(v,i).distance for i in range(len(R.points))))
 print(s,h,max(dist))
import carla
for name in ('set_path','set_desired_speed','auto_lane_change','set_synchronous_mode'):
 print(name,getattr(carla.TrafficManager,name).__doc__)
