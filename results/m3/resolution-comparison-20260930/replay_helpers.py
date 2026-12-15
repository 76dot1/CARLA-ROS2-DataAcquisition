import json,dataclasses,typing,types,enum
from autonomy.m3_raw import FrontSensorConfig,FrontRadarPacket,RadarDetection
from autonomy.m3_radar_startup import RadarVelocityValidity
from autonomy.m3_radar_camera import RadarCameraShadow
from autonomy.m3_sensor_lead import SensorLeadFrame,LeadCandidate,LeadPoint,select_lead
from autonomy.sensor_contract import MeasurementOrigin,SimulationClock
from autonomy.types import Source,Stamp,EgoState,Point
from autonomy.route import Route

def decode(t,v):
 if v is None:return None
 origin=typing.get_origin(t);args=typing.get_args(t)
 if origin in (types.UnionType,typing.Union):
  for a in args:
   if a is type(None):continue
   try:return decode(a,v)
   except (TypeError,ValueError,KeyError):pass
  raise ValueError(str(t))
 if origin is tuple:return tuple(decode(args[0] if len(args)==2 and args[1] is Ellipsis else args[i],x) for i,x in enumerate(v))
 if isinstance(t,type) and issubclass(t,enum.Enum):return t(v)
 if dataclasses.is_dataclass(t):
  hints=typing.get_type_hints(t);return t(**{k:decode(hints[k],x) for k,x in v.items()})
 return v

def configs(item):
 return sorted([decode(FrontSensorConfig,x) for x in item['config']],key=lambda x:0 if x.sensor_type=='sensor.camera.rgb' else 1)

def downstream(item,detection):
 if item['scope']!='FULL_SELECTOR':return None
 camera,radar=configs(item);ctx=item['context'];f=item['frame'];ts=item['timestamp']
 if item['group']=='core':
  a=ctx['association'];valid=decode(RadarVelocityValidity,a['radar_velocity_validity']);points=[RadarDetection(**x['raw']) for x in a['points']];ego=decode(EgoState,ctx['sensor_ego']);route=Route([Point(**x) for x in ctx['selector_trace']['route']['points']]);corners=ctx['context']['ego_corners'];lane=ctx['selector_trace']['settings']['lane_half_width_m'];session=ctx['session']
 else:
  valid=decode(RadarVelocityValidity,ctx['validity']);points=[RadarDetection(**x) for x in ctx['radar']['detections']];ego=decode(EgoState,ctx['ego']);route=Route([Point(x['x_m'],x['y_m'],x['z_m']) for x in ctx['route']]);corners=ctx['corners'];lane=2.;session=valid.generation.session_reference
 packet=FrontRadarPacket(radar.sensor_id,radar.reference,valid.stamp,0.,tuple(points))
 engine=RadarCameraShadow(session,camera,radar);a=engine._associate(detection,(packet,valid))
 sf=SensorLeadFrame(MeasurementOrigin(camera.sensor_id,detection.origin.stamp),MeasurementOrigin(radar.sensor_id,valid.stamp),tuple(LeadCandidate(x['raw_detection_index'],'VEHICLE',x['confidence'],tuple(x['bbox_xyxy_px'])) for x in a['candidates']),tuple(LeadPoint(tuple(x['radar_local_xyz_m']),x['raw']['velocity_mps'],tuple(x['candidate_indices']),x['status']=='AMBIGUOUS') for x in a['points']),valid.startup_eligible,a['reason'])
 trace={};selected=select_lead(sf,ego,route,radar.mounting,corners,lane_half_width_m=lane,clock=SimulationClock(ts+.05,f+1),max_age_s=3.2,minimum_support=6,trace=trace)
 return dict(association=a,selection=dataclasses.asdict(selected),trace=trace)
