"""One stationary ego / predefined low-speed TM lead collection; no observer control."""
import math
from dataclasses import asdict
from .m3_urban_static import UrbanStaticAdapter
from ..m3_split_collection import PairCapture
from ..route import Route
from ..types import Point
from .m2_shadow_adapter import write_json

class UrbanTemporalAdapter(UrbanStaticAdapter):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.tm=None;self.moving=False;self.motion_started=False;self.braked=False
  self.route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in self.document['route']])
 def create_pair(self,folder,configs,clock):
  return PairCapture(folder,configs,clock,selected_offsets=range(31,431,2),max_images=201,metadata_budget=16*1024**2)
 def prepare(self):
  env=super().prepare();c=self._carla
  self.tm=self._client.get_trafficmanager(8000);self.tm.set_synchronous_mode(True);self.tm.set_random_device_seed(2042)
  self.tm.auto_lane_change(self.lead,False)
  self.tm.random_left_lanechange_percentage(self.lead,0);self.tm.random_right_lanechange_percentage(self.lead,0)
  sensor=self._world.spawn_actor(self._world.get_blueprint_library().find('sensor.other.collision'),c.Transform(),attach_to=self.lead)
  self._sensors.append(sensor);sensor.listen(lambda e:self._events.put(dict(frame=e.frame,owner='lead',other_actor_id=e.other_actor.id)))
  write_json(self.output/'temporal-actors.json',dict(ego=self._vehicle.id,lead=self.lead.id,lead_collision=sensor.id,tm_port=8000,ego_autopilot=False))
  return env
 def motion(self,index,lead_progress):
  if index>=70 and not self.motion_started:
   self.lead.apply_control(self._carla.VehicleControl());self.lead.set_autopilot(True,8000)
   self.tm.set_path(self.lead,[self._carla.Location(x=p['x_m'],y=-p['y_m'],z=p['z_m']) for p in self.plan['lead_path']])
   self.tm.set_desired_speed(self.lead,3.6);self.moving=True;self.motion_started=True
  if self.moving and (index>=310 or lead_progress>=84.):
   self.lead.set_autopilot(False,8000);self.lead.apply_control(self._carla.VehicleControl(brake=1));self.moving=False;self.braked=True
  return 'STARTUP' if index<30 else 'MOVE' if self.moving else 'FINAL_HOLD' if self.braked else 'INITIAL_HOLD'
 def project(self,x,y):
  return min((self.route.project(Point(x,y,0),i) for i in range(len(self.route.points))),key=lambda p:p.distance)
 def sample(self,index):
  clock,g,i,raw=self.advance_sensors();estimate=self.provider.update(g,i,clock);self.emergency_brake()
  if self.events():raise RuntimeError('COLLISION')
  if raw['collector_violation']:raise RuntimeError('GNSS_IMU_COLLECTOR_VIOLATION')
  def record(actor):
   snap=self._snapshot.find(actor.id);t=snap.get_transform();v=snap.get_velocity();w=snap.get_angular_velocity()
   xyz=[t.location.x,-t.location.y,t.location.z];proj=self.project(*xyz[:2]);vertices=[[p.x,-p.y,p.z] for p in actor.bounding_box.get_world_vertices(t)]
   distances=[self.project(*p[:2]).distance for p in vertices]
   if max(distances)>1.85:raise RuntimeError('WHOLE_BODY_CORRIDOR')
   if actor is self.lead and (proj.s<71.5 or proj.s>86):raise RuntimeError('LEAD_PROGRESS_LIMIT')
   if actor is self._vehicle and abs(proj.s-self.setup['route_s'])>.25:raise RuntimeError('EGO_MOVED')
   return dict(id=actor.id,position=xyz,yaw_rad=-math.radians(t.rotation.yaw),rotation_carla_deg=[t.rotation.pitch,t.rotation.yaw,t.rotation.roll],
     velocity=[v.x,-v.y,v.z],angular_velocity_carla=[w.x,w.y,w.z],speed=math.sqrt(v.x*v.x+v.y*v.y+v.z*v.z),vertices=vertices,
     route_s=proj.s,lateral_offset=proj.lateral,body_max_lateral=max(distances))
  gt=dict(ego=record(self._vehicle),lead=record(self.lead));phase=self.motion(index,gt['lead']['route_s'])
  if not self.moving:self.lead.apply_control(self._carla.VehicleControl(brake=1))
  if gt['lead']['speed']>2:raise RuntimeError('NPC_SPEED_BOUND')
  return dict(index=index,phase='STARTUP' if index<30 else 'OBSERVATION',motion_phase=phase,frame=clock.frame,time=clock.timestamp_s,
      sensor_estimate=asdict(estimate),evaluation_only=gt,tick=self.timing[-1],npc_request_mps=1. if self.moving else 0.,ego_brake=True)
 def close(self):
  errors=[]
  if self.lead is not None:
   try:self.lead.set_autopilot(False,8000);self.lead.apply_control(self._carla.VehicleControl(brake=1))
   except Exception as exc:errors.append(str(exc))
  if self.tm is not None:
   try:self.tm.set_synchronous_mode(False)
   except Exception as exc:errors.append(str(exc))
  result=super().close();result['tm_cleanup_errors']=errors;result['ok']=result['ok'] and not errors
  return result
