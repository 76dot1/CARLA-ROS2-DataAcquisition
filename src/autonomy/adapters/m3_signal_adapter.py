"""One signal Shadow adapter. CARLA objects remain here; evaluator labels separate."""
import math,queue,time
from dataclasses import asdict
from .m2_control_adapter import M2ControlAdapter
from .m1_adapter import CarlaAdapter,listening
from ..m3_tick_pacing import TickPacer

class SignalShadowAdapter(M2ControlAdapter):
 def __init__(self,folder,*,enable_rgb=True,listen_rgb=True):
  # Runner owns the existing root; ControlTap exclusively creates its sensors child.
  super().__init__(folder/'sensors');self.rgb=queue.Queue(maxsize=16) if listen_rgb else None;self.pacer=TickPacer();self.camera=None;self.signal=None;self.signal_saved=[];self.rgb_error=None
  self.listen_rgb=listen_rgb;self.rgb_listen_calls=0;self.rgb_callbacks=0
  self.follow_events=[];self.tick_timings=[];self.enable_rgb=enable_rgb
 def _request_tick(self):
  frame,timing=self.pacer.request(lambda:self._world.tick(10))
  self.tick_timings.append(dict(frame=frame,**timing));return frame
 def follow_view(self):
  # Operational mitigation for signal runs only, including settling and Phase A/B.
  # Base prepare's initial spectator save and close restoration remain unchanged.
  self.follow_events.append(dict(operation='FOLLOW_VIEW_SKIPPED',frame=self._snapshot.frame,
                                monotonic_ns=time.monotonic_ns()))
 def inspect_target(self):
  candidates=[]
  for a in self._world.get_actors().filter('traffic.traffic_light*'):
   stops=a.get_stop_waypoints();boxes=a.get_light_boxes()
   if len(stops)!=1 or len(boxes)!=1:continue
   stop=stops[0];prev=stop.previous(22.)
   if len(prev)!=1:continue
   start=prev[0];chain=[start]
   for _ in range(8):
    nxt=chain[-1].next(1.)
    if len(nxt)!=1:break
    chain.append(nxt[0])
   if len(chain)!=9 or any(p.is_junction or (p.road_id,p.lane_id)!=(stop.road_id,stop.lane_id) for p in chain):continue
   if abs((chain[-1].transform.rotation.yaw-start.transform.rotation.yaw+180)%360-180)>2:continue
   points=[dict(x_m=p.transform.location.x,y_m=-p.transform.location.y,z_m=p.transform.location.z,
       yaw_rad=-math.radians(p.transform.rotation.yaw),road_id=p.road_id,lane_id=p.lane_id,s=p.s,lane_width_m=p.lane_width) for p in chain]
   verts=boxes[0].get_world_vertices(self._carla.Transform())
   candidates.append(dict(signal_id=a.id,road=stop.road_id,lane=stop.lane_id,stop_world=[stop.transform.location.x,stop.transform.location.y,stop.transform.location.z],
     stop_xodr_s=stop.s,signal_transform=str(a.get_transform()),lamp_world_points=[(v.x,v.y,v.z) for v in verts],route=points))
  # Prefer inspected long straight road5, otherwise deterministic lowest-id valid route.
  candidates.sort(key=lambda p:(p['road']!=5,p['signal_id']))
  if not candidates:raise RuntimeError('No simple single-lamp approach')
  return candidates
 def setup_signal(self,target):
  self.signal=self._world.get_actor(target['signal_id'])
  for a in self.signal.get_group_traffic_lights():
   self.signal_saved.append((a,a.get_state(),a.is_frozen(),a.get_red_time(),a.get_yellow_time(),a.get_green_time()))
   a.freeze(True)
 def command_signal(self,state):self.signal.set_state(getattr(self._carla.TrafficLightState,state.title()))
 def evaluator_label(self):return str(self.signal.get_state()).split('.')[-1].upper()
 def prepare(self,config,offset=0,capture=False):
  env=super().prepare(config,offset,False)
  self.front_bumper=self._vehicle.bounding_box.location.x+self._vehicle.bounding_box.extent.x
  if not self.enable_rgb:return env
  bp=self._world.get_blueprint_library().find('sensor.camera.rgb')
  for k,v in dict(image_size_x='1280',image_size_y='720',fov='90',sensor_tick='0',lens_k='0',lens_kcube='0').items():bp.set_attribute(k,v)
  c=self._carla;self.camera=self._world.spawn_actor(bp,c.Transform(c.Location(x=1.5,z=2)),attach_to=self._vehicle);self._sensors.append(self.camera)
  if not self.listen_rgb:return env
  def callback(im):
   self.rgb_callbacks+=1
   try:self.rgb.put_nowait(dict(frame=im.frame,timestamp=im.timestamp,arrival=time.monotonic(),raw=bytes(im.raw_data)))
   except Exception as ex:self.rgb_error=str(ex) or type(ex).__name__
  self.rgb_listen_calls+=1;self.camera.listen(callback)
  return env
 def rgb_telemetry(self):
  # Resolve binding values before publishing evidence; failures propagate normally.
  camera=self.camera
  alive=camera.is_alive
  attributes=dict(camera.attributes)
  if not all(isinstance(k,str) and isinstance(v,str) for k,v in attributes.items()):
   raise TypeError('RGB attributes must be string pairs')
  parent=camera.parent
  return dict(actor_id=int(camera.id),parent_id=None if parent is None else int(parent.id),
      alive=bool(alive() if callable(alive) else alive),listening=listening(camera),
      listen_calls=int(self.rgb_listen_calls),callbacks=int(self.rgb_callbacks),attributes=attributes)
 def image(self,frame):
  if not self.listen_rgb:raise RuntimeError('RGB listening disabled')
  deadline=time.monotonic()+2
  while time.monotonic()<deadline:
   if self.rgb_error:raise RuntimeError(self.rgb_error)
   im=self.rgb.get(timeout=max(.001,deadline-time.monotonic()))
   if im['frame']==frame:return im
   if im['frame']>frame:raise RuntimeError('RGB frame mismatch')
  raise RuntimeError('RGB timeout')
 def safe(self):self._vehicle.apply_control(self._carla.VehicleControl(throttle=0,brake=1,steer=0))
 def gt(self):return CarlaAdapter.read_ego(self)
 def finish_camera(self):
  if not self.listen_rgb:return []
  if self.camera is not None:self.camera.stop()
  pending=[]
  while not self.rgb.empty():pending.append(self.rgb.get_nowait()['frame'])
  return pending
 def close(self):
  errors=[]
  for a,state,frozen,r,y,g in self.signal_saved:
   try:
    a.set_red_time(r);a.set_yellow_time(y);a.set_green_time(g);a.set_state(state);a.freeze(frozen)
   except Exception as ex:errors.append(str(ex))
  result=super().close();result['signal_restore_errors']=errors
  return result
