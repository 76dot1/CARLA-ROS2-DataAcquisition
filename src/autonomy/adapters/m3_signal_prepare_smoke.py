"""Prepare-only diagnostic adapter; base prepare unchanged, no perception sensors."""
import json,time
from datetime import datetime
from .m3_signal_adapter import SignalShadowAdapter
from .m1_adapter import CarlaAdapter

def normalize_json_structure(value):
 """Normalize JSON sequence containers only; preserve every key and scalar."""
 if isinstance(value, (tuple, list)):
  return [normalize_json_structure(v) for v in value]
 if isinstance(value, dict):
  return {k: normalize_json_structure(v) for k, v in value.items()}
 return value

class PrepareSmokeAdapter(SignalShadowAdapter):
 def __init__(self,folder):
  super().__init__(folder);self.log=(folder/'rpc.jsonl').open('x',encoding='utf-8');self.seq=0;self.iteration=0;self.group=[]
 def record(self,operation,state,**data):
  self.seq+=1;self.log.write(json.dumps(dict(seq=self.seq,kst=datetime.now().astimezone().isoformat(),monotonic_ns=time.monotonic_ns(),iteration=self.iteration,operation=operation,state=state,**data))+'\n');self.log.flush()
 def call(self,name,fn,describe=lambda v:None):
  self.record(name,'BEGIN');start=time.monotonic_ns()
  try:
   result=fn();self.record(name,'SUCCESS',elapsed_ns=time.monotonic_ns()-start,result=describe(result));return result
  except Exception as ex:
   self.record(name,'EXCEPTION',elapsed_ns=time.monotonic_ns()-start,error=str(ex));raise
 def setup_signal(self,target):
  self.signal=self.call('target.get_actor',lambda:self._world.get_actor(target['signal_id']),lambda a:a.id)
  group=self.call('get_group_traffic_lights',self.signal.get_group_traffic_lights,lambda a:[x.id for x in a]);self.group=[a.id for a in group]
  for a in group:
   vals=[self.call(f'{a.id}.{method}',getattr(a,method),lambda v:str(v)) for method in ('get_state','is_frozen','get_red_time','get_yellow_time','get_green_time')]
   self.signal_saved.append((a,*vals));self.call(f'{a.id}.freeze(True)',lambda a=a:a.freeze(True))
 def prepare(self,config,offset=0,capture=False):
  self.record('base.prepare','BEGIN')
  try:
   result=CarlaAdapter.prepare(self,config,offset,False)
   self.record('base.prepare','SUCCESS',metadata=result);return result
  except Exception as ex:self.record('base.prepare','EXCEPTION',error=str(ex));raise
 def _request_tick(self):
  frame,timing=self.pacer.request(lambda:self.call('world.tick',lambda:self._world.tick(10),lambda v:v))
  self.record('pacer','SUCCESS',timing=timing);return frame
 def tick(self):
  self.iteration+=1;frame=self._request_tick()
  snapshot=self.call('world.get_snapshot',self._world.get_snapshot,lambda s:dict(frame=s.frame,delta_seconds=s.timestamp.delta_seconds))
  if snapshot.frame!=frame or (self._snapshot is not None and frame!=self._snapshot.frame+1):raise RuntimeError('Frame discontinuity')
  if abs(snapshot.timestamp.delta_seconds-.05)>1e-5:raise RuntimeError('Timestep changed')
  self._snapshot=snapshot
  # Isolation A: omit only the settling follow-view block; baseline/close unchanged.
  self.record('FOLLOW_VIEW_SKIPPED','SUCCESS',frame=frame)
  return frame
 def follow_view(self):
  if self._vehicle is None:return
  c=self._carla;t=self.call('ego.get_transform',self._vehicle.get_transform,lambda t:str(t));f=self.call('ego.forward_vector',t.get_forward_vector,lambda f:str(f))
  spectator=self.call('world.get_spectator',self._world.get_spectator,lambda a:a.id)
  self.call('spectator.set_transform',lambda:spectator.set_transform(c.Transform(c.Location(x=t.location.x-8*f.x,y=t.location.y-8*f.y,z=t.location.z+4),c.Rotation(pitch=-18,yaw=t.rotation.yaw))))
