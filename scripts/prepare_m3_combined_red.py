"""Local Map / recorded-plant feasibility; no Client, RPC, model or actors."""
import json,math,hashlib,sys
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_signal_route import canonical_signal_target
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.m3_combined_red import load_red,validate_perception_route,body_audit
from autonomy.m3_signal_control import SignalControl
from autonomy.controller import Controller
from autonomy.route import Route
from autonomy.types import Point,EgoState,Stamp,Source,Signal,TrafficSignalObservation,LeadVehicleObservation
from autonomy.m3_signal_control import SignalSample
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.sensor_contract import SimulationClock,MeasurementOrigin
from autonomy.m3_signal_shadow import sensor_roi,camera_points
from autonomy.m3_raw import RgbSpec

OUT=Path('results/m3/combined-red-offline-20260930')

def main():
 import carla
 xodr=Path('D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr')
 m=carla.Map('Town02-local',xodr.read_text())
 cfg=json.loads(Path('config/m3_combined_road15_scenario.json').read_text())
 cfg.update(mode='ROAD15_RED',road_id=15,lane_id=1,lead_fast_mps=1.,lead_slow_mps=.2,
  slow_duration_s=16.,pre_red_min_s=12.5,pre_red_budget_s=13.25,lead_front_max_m=10.5,body_road_margin_m=.25,
  braking_reserve_m=.25,lead_rear_min_m=-11.8,perception_route_file='config/m3_combined_red_perception_route.json')
 cfg.pop('lead_motion_mps');cfg.pop('lead_motion_s')
 # Separate scenario, preserve the proven GREEN files byte-for-byte.
 write_json(Path('config/m3_combined_red_scenario.json'),cfg)
 cfg=load_red('config/m3_combined_red_scenario.json')
 ego=json.loads(Path(cfg['route_file']).read_text());target=json.loads(Path(cfg['target_file']).read_text())
 points=ego['route'];tail=[];s=points[-1]['s']-1
 while s>1:tail.append(dict(road_id=15,lane_id=1,s=s));s-=1
 tail.append(dict(road_id=15,lane_id=1,s=1.))
 tail=canonical_signal_target(m,dict(route=tail))['route']
 payload=dict(route=points+tail,scope='PERCEPTION_ONLY; ego control route unchanged')
 write_json(Path(cfg['perception_route_file']),payload)
 payload=json.loads(Path(cfg['perception_route_file']).read_text())
 stop=NS(road_id=15,lane_id=1,s=target['stop_xodr_s'],transform=carla.Transform(carla.Location(*target['stop_world'])))
 gate=validate_perception_route(m,carla.Location,payload,points,[stop],target)
 from autonomy.adapters.m3_signal_control_adapter import validate_registered_approach
 ego_gate=validate_registered_approach(m,points,carla.Location,[stop],target)
 initial=json.loads(Path('results/m3/m3combined-20260930-lead-signal-02/lead-initial.json').read_text())
 origin=initial['lead_transform']['location_m'];yaw=math.radians(initial['lead_transform']['rotation_deg'][1]);cx,sy=math.cos(yaw),math.sin(yaw)
 corners=initial['lead_world_corners'];axis=target['route'][0]['yaw_rad']
 # Preserve actual constant-velocity heading, not a center-only body check.
 audits=[]
 for j in range(0,340):
  travel=j*.05
  moved=[[x+travel*cx,y+travel*sy,z] for x,y,z in corners]
  try: audit=body_audit(m,carla.Location,moved,target,cfg)
  except RuntimeError:break
  audits.append(dict(travel_m=travel,**audit))
 if not audits:raise AssertionError('No body corridor')
 fast=13.25;slow=16.;maxtravel=fast+slow*.2+.25
 if maxtravel>audits[-1]['travel_m']:raise AssertionError('Braking envelope outside approved body corridor')
 records=[json.loads(s) for s in Path('results/m3/m3signal-20260929-control-01/control.jsonl').read_text().splitlines()]
 start=next(r for r in records if r['phase']=='APPROACH');red_end=next(r['time'] for r in records if r['time']>start['time'] and r.get('signal') and r['signal']['state']=='green')-start['time']
 base=[r for r in records if start['time']<=r['time']<=start['time']+17.]
 route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in points]);results=[];timeline=[]
 for slow_speed in (.1,.2,.3):
  trace=[]
  for delay in (0.,1.,2.):
   control=SignalControl(route,Controller(),target,2.439901828765869,lead_enabled=True);rows=[]
   for r in base:
    t=r['time']-start['time']+delay;stamp=Stamp(Source.SENSOR,t+100,int(round(t/.05))+2000,True)
    pos=r['ego']['position'];e=EgoState(Point(**pos),r['ego']['speed_mps'],r['ego']['yaw_rad'],stamp)
    travel=13.+slow_speed*min(t,16.);front=-initial['lead_stop_margin_m']+travel;gap=r['current_distance_m']+front-4.89238
    obs=LeadVehicleObservation(True,True,gap,(slow_speed if t<16 else 0)-e.speed_mps,stamp)
    sel=LeadSelection(obs,ObservationEvidence((MeasurementOrigin('camera',stamp),MeasurementOrigin('radar',stamp)),True),0,(1,1,2,2),{})
    sample=SignalSample(TrafficSignalObservation(True,Signal.RED,r['current_distance_m'],stamp),stamp,(1,1,2,2),{},0,None)
    _,row=control.step(e,sample,SimulationClock(stamp.timestamp_s,stamp.frame),lead_selection=sel)
    caps=row['constraint_caps'];dominant=caps['signal_effective_cap_mps']<min(caps['lead_effective_cap_mps'],caps['endpoint_effective_cap_mps'])
    roi=sensor_roi(target['lamp_world_points'],e,RgbSpec(1280,720,90),stamp.frame,stamp.timestamp_s)
    rows.append(dict(recorded_target_mps=r['target']['speed_mps'],red_relative_s=t,d_m=r['current_distance_m'],lead_front_m=front,lead_rear_m=front-4.89238,gap_m=gap,
     road_end_margin_approx_m=11.7158635-front,ego_speed_mps=e.speed_mps,caps=caps,target=row['target']['speed_mps'],signal_dominant=dominant,
     lead_moving=t<16,roi=roi))
   moving=[x for x in rows if x['signal_dominant'] and x['lead_moving'] and x['ego_speed_mps']>.2]
   stops=[x for x in rows if x['signal_dominant'] and x['ego_speed_mps']<=.2 and x['d_m']<3]
   trace.append(dict(delay_s=delay,dominant_deceleration_start_s=moving[0]['red_relative_s'] if moving else None,
    dominant_moving_duration_s=len(moving)*.05,stop_start_s=stops[0]['red_relative_s'] if stops else None,
    stop_before_lead_end_s=16-stops[0]['red_relative_s'] if stops else None,
    max_target_difference_vs_recorded_mps=max(abs(x['target']-x['recorded_target_mps']) for x in rows),
    continuous_hold_complete_s=next((rows[i]['red_relative_s'] for i in range(20,len(rows)) if all(v['ego_speed_mps']<=.2 and v['signal_dominant'] for v in rows[i-20:i+1])),None)))
   if slow_speed==.2 and delay==0:timeline=rows
  results.append(dict(slow_mps=slow_speed,front_at_end_nominal_m=-initial['lead_stop_margin_m']+13+slow_speed*16,
   braking_envelope_travel_m=13.25+slow_speed*16+.25,traces=trace))
 report=dict(scope='local carla.Map + actual recorded ego trajectory counterfactual, NOT vehicle dynamics validation',
  xodr_sha256=hashlib.sha256(xodr.read_bytes()).hexdigest(),client_rpc=0,ego_gate=ego_gate,perception_gate=gate,
  body_envelope_last=audits[-1],body_min_lane_margin_m=min(x['min_lane_margin_m'] for x in audits),
  planned_worst_travel_m=maxtravel,initial_lead=initial,recorded_red_window_s=red_end,
  speed_candidates=results,selected_slow_mps=.2,timeline=timeline)
 # Bounded sensitivity, not an identified vehicle model. Low-speed loss is an assumption.
 sensitivity=[];vision=[]
 for fast_time,fast_speed,slow_speed,extra_delay in [(13.,.954,.2,0.),(12.5,.95,.15,2.)]:
  control=SignalControl(route,Controller(),target,2.439901828765869,lead_enabled=True);checks=[]
  for r in base:
   t=r['time']-start['time']+extra_delay;stamp=Stamp(Source.SENSOR,100+t,int(round(t/.05))+2000,True)
   e=EgoState(Point(**r['ego']['position']),r['ego']['speed_mps'],r['ego']['yaw_rad'],stamp)
   travel=fast_time*fast_speed+slow_speed*min(t,16.);front=-initial['lead_stop_margin_m']+travel;gap=r['current_distance_m']+front-4.89238
   obs=LeadVehicleObservation(True,True,gap,(slow_speed if t<16 else 0)-e.speed_mps,stamp)
   sel=LeadSelection(obs,ObservationEvidence((MeasurementOrigin('camera',stamp),MeasurementOrigin('radar',stamp)),True),0,(1,1,2,2),{})
   sample=SignalSample(TrafficSignalObservation(True,Signal.RED,r['current_distance_m'],stamp),stamp,(1,1,2,2),{},0,None)
   _,row=control.step(e,sample,SimulationClock(stamp.timestamp_s,stamp.frame),lead_selection=sel);caps=row['constraint_caps']
   dominant=caps['signal_effective_cap_mps']<min(caps['lead_effective_cap_mps'],caps['endpoint_effective_cap_mps'])
   checks.append(dict(t=t,dominant=dominant,moving=t<16,ego_speed=e.speed_mps,target_difference=row['target']['speed_mps']-r['target']['speed_mps']))
   if extra_delay==0:
    moved=[[x+travel*cx,y+travel*sy,z] for x,y,z in corners]
    camera=camera_points(moved,e);lamp=camera_points(target['lamp_world_points'],e)
    camera_world=[e.position.x_m+1.5*math.cos(e.yaw_rad),-e.position.y_m-1.5*math.sin(e.yaw_rad),e.position.z_m+2.]
    # Ray intersection against the translated oriented body box (static cuboid approximation).
    local=lambda q:((q[0]-origin[0]-travel*cx)*cx+(q[1]-origin[1]-travel*sy)*sy,-(q[0]-origin[0]-travel*cx)*sy+(q[1]-origin[1]-travel*sy)*cx,q[2])
    native=[local(q) for q in moved];lo=[min(q[i] for q in native) for i in range(3)];hi=[max(q[i] for q in native) for i in range(3)]
    def intersects(end):
     a=local(camera_world);b=local(end);near,far=0.,1.
     for i in range(3):
      d=b[i]-a[i]
      if abs(d)<1e-12:
       if not lo[i]<=a[i]<=hi[i]:return False
      else:
       u,v=sorted(((lo[i]-a[i])/d,(hi[i]-a[i])/d));near=max(near,u);far=min(far,v)
       if near>far:return False
     return True
    from autonomy.m3_signal import projected_roi
    vision.append(dict(t=t,vehicle_roi=projected_roi(camera,RgbSpec(1280,720,90)),lamp_roi=projected_roi(lamp,RgbSpec(1280,720,90)),
      lamp_vertex_rays_occluded=sum(intersects(q) for q in target['lamp_world_points']),
      lead_camera_azimuth_max_deg=max(abs(math.degrees(math.atan2(q[1],q[0]))) for q in camera)))
  active=[x for x in checks if x['dominant'] and x['moving'] and x['ego_speed']>.2]
  sensitivity.append(dict(fast_duration_s=fast_time,fast_actual_assumption_mps=fast_speed,slow_actual_assumption_mps=slow_speed,ego_delay_s=extra_delay,
   dominant_moving_deceleration_start_s=active[0]['t'] if active else None,duration_s=len(active)*.05,
   max_target_difference_mps=max(abs(x['target_difference']) for x in checks),
   caveat='recorded trajectory held fixed; nonzero target difference invalidates exact trajectory prediction'))
 report['sensitivity']=sensitivity
 report['vision_geometry']=dict(frames=len(vision),vehicle_roi_available=sum(x['vehicle_roi'] is not None for x in vision),
  lamp_roi_available=sum(x['lamp_roi'] is not None for x in vision),max_occluded_vertex_rays=max(x['lamp_vertex_rays_occluded'] for x in vision),
  max_vehicle_azimuth_deg=max(x['lead_camera_azimuth_max_deg'] for x in vision),scope='geometric visibility only; no detector/support/HSV performance claim')
 write_json(OUT/'feasibility.json',report)
 print(json.dumps({k:v for k,v in report.items() if k in ['body_envelope_last','body_min_lane_margin_m','planned_worst_travel_m','recorded_red_window_s','speed_candidates']},indent=2))
if __name__=='__main__':main()
