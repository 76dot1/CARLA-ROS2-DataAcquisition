"""Stationary recovery only: global freeze ownership and nonblocking RGB reads."""
import queue
from .m3_signal_adapter import SignalShadowAdapter
from .m2_control_adapter import M2ControlAdapter
from .m3_signal_route import canonical_signal_target,validate_signal_route,route_address_diagnostics


class SignalRecoveryAdapter(SignalShadowAdapter):
 def __init__(self,folder):
  super().__init__(folder)
  self.all_signal_saved=[];self.global_freeze_requested=False;self.group_ids=[]

 def connect(self,*args,**kwargs):
  super().connect(*args,**kwargs)
  # Base M1 caches this only inside prepare; recovery validates BEFORE mutation.
  self._road_map=self._world.get_map()

 def inspect_target(self):
  return [canonical_signal_target(self._road_map,t) for t in super().inspect_target()]

 def route_diagnostics(self,target):
  return route_address_diagnostics(self._road_map,target['route'])

 def preflight_route(self,target):
  stops=[w for a in self._world.get_actors().filter('traffic.traffic_light*') for w in a.get_stop_waypoints()]
  return validate_signal_route(self._road_map,target,self._carla.Location,stops)

 @staticmethod
 def signal_record(actor):
  return dict(id=int(actor.id),state=str(actor.get_state()),frozen=bool(actor.is_frozen()),
              red=float(actor.get_red_time()),yellow=float(actor.get_yellow_time()),green=float(actor.get_green_time()))

 def setup_signal(self,target):
  self.signal=self._world.get_actor(target['signal_id'])
  self.group_ids=[int(a.id) for a in self.signal.get_group_traffic_lights()]
  # CARLA 0.9.16 TrafficLight::Freeze calls FreezeAllTrafficLights.
  # Query every baseline BEFORE the first global mutation.
  for actor in self._world.get_actors().filter('traffic.traffic_light*'):
   self.all_signal_saved.append((actor,self.signal_record(actor)))
  flags={r['frozen'] for _,r in self.all_signal_saved}
  if len(flags)!=1:raise RuntimeError('Mixed global frozen baseline cannot be restored by FreezeAllTrafficLights')
  self.global_freeze_requested=True
  self.signal.freeze(True)

 def ready_images(self):
  if self.rgb_error:raise RuntimeError('RGB_CALLBACK_QUEUE_FAILURE: '+self.rgb_error)
  images=[]
  while True:
   try:images.append(self.rgb.get_nowait())
   except queue.Empty:return images

 def close(self):
  errors=[]
  if self.global_freeze_requested:
   for actor,r in self.all_signal_saved:
    try:
     actor.set_red_time(r['red']);actor.set_yellow_time(r['yellow']);actor.set_green_time(r['green'])
     actor.set_state(getattr(self._carla.TrafficLightState,r['state'].split('.')[-1]))
    except Exception as ex:errors.append(str(ex))
   try:self.signal.freeze(self.all_signal_saved[0][1]['frozen'])
   except Exception as ex:errors.append(str(ex))
  result=M2ControlAdapter.close(self)
  result['signal_restore_errors']=errors
  return result

 def verify_signals(self):
  current=[self.signal_record(a) for a,_ in self.all_signal_saved]
  return dict(saved=[r for _,r in self.all_signal_saved],post=current,
              ok=current==[r for _,r in self.all_signal_saved])
