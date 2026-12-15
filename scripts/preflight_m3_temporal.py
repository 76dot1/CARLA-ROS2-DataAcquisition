"""Local geometry and installed value types only; never Client RPC."""
import json,math,sys
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.route import Route
from autonomy.types import Point
from autonomy.m3_raw import SensorMount,RgbSpec
from autonomy.m3_radar_camera import radar_to_camera,project_camera
from autonomy.adapters.m3_urban_route import validate_urban_route
import carla
p=json.loads(Path('config/m3_urban_temporal_candidate.json').read_text());d=json.loads(Path(p['route_file']).read_text())
r=Route([Point(x['x_m'],x['y_m'],x['z_m']) for x in d['route']]);body=p['body_prior'];ego=p['setups'][0]['ego']
m=carla.Map('Town02',Path('D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr').read_text())
validation=validate_urban_route(m,d);rows=[]
for j in range(141):
 s=72+j*.1;q=r.at(s);a=r.at(s-.05);b=r.at(s+.05);yaw=math.atan2(b.y_m-a.y_m,b.x_m-a.x_m)
 world=[Point(q.x_m+math.cos(yaw)*x-math.sin(yaw)*y,q.y_m+math.sin(yaw)*x+math.cos(yaw)*y,z)
        for x in (-body['rear_m'],body['front_m']) for y in (-body['half_width_m'],body['half_width_m']) for z in (0,body['height_m'])]
 lateral=max(min(r.project(v,k).distance for k in range(len(r.points))) for v in world)
 streams={};c=math.cos(ego['yaw_rad']);sn=math.sin(ego['yaw_rad'])
 points=[(c*(v.x_m-ego['x_m'])+sn*(v.y_m-ego['y_m']),sn*(v.x_m-ego['x_m'])-c*(v.y_m-ego['y_m']),v.z_m) for v in world]
 for name,cfg in p['sensors'].items():
  cm=SensorMount((1.5,0,2),(0,cfg['yaw_deg'],0));rm=SensorMount((body['front_m']+.1,0,.8),(0,cfg['yaw_deg'],0));origin=SensorMount((0,0,0),(0,0,0))
  pixels=[project_camera(radar_to_camera(v,origin,cm),RgbSpec(1280,720,90)) for v in points]
  angles=[math.degrees(math.atan2(t[1],t[0])) for t in (radar_to_camera(v,origin,rm) for v in points)]
  streams[name]=dict(full_rgb=all(v and 0<=v[0]<1280 and 0<=v[1]<720 for v in pixels),radar_azimuth_range=[min(angles),max(angles)],
    radar_horizontal_intersects=min(angles)<=cfg['radar_fov']/2 and max(angles)>=-cfg['radar_fov']/2)
 rows.append(dict(s=s,heading=yaw,body_max_lateral=lateral,streams=streams))
report=dict(route_validation=validation,rows=rows,max_body_lateral=max(x['body_max_lateral'] for x in rows),
 no_common_horizontal=sum(not any(v['full_rgb'] and v['radar_horizontal_intersects'] for v in x['streams'].values()) for x in rows),
 raw_budget_bytes=402*1280*720*4,total_budget_bytes=p['budget_bytes'],
 braking=dict(trigger_s=84,supervisor_s=86,remaining_center_distance=2,nominal_speed=1,hard_speed_bound=2,
 note='brake1 physical response not guaranteed; progress86/collision/body corridor abort. Ideal d=v²/(2*2)=1m at2m/s plus0.1m tick; not actual measured deceleration'),
 tm_units_source='CARLA0.9.16 MotionPlanStage.cpp GetVehicleTargetVelocity /3.6f',
 scope='static box/horizontal coverage, not actual support guarantee; one world.tick owner')
assert report['max_body_lateral']<1.85 and report['no_common_horizontal']==0
Path(sys.argv[1]).write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!='rows'}))
