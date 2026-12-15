import sys,json,hashlib,types,typing,enum,dataclasses,collections
from pathlib import Path
sys.path.insert(0,'src')
from autonomy.m3_raw import FrontSensorConfig,FrontRadarPacket,RadarDetection
from autonomy.m3_radar_startup import RadarVelocityValidity
from autonomy.m3_vehicle_detection import VehicleShadowResult
from autonomy.m3_radar_camera import RadarCameraShadow
from autonomy.m3_sensor_lead import SensorLeadFrame,LeadCandidate,LeadPoint,select_lead
from autonomy.sensor_contract import MeasurementOrigin,SimulationClock
from autonomy.types import Stamp,Source,EgoState,Point
from autonomy.route import Route
from PIL import Image,ImageDraw
C=Path(__file__).parent;R=C.parent/'m3combined-20260930-red-moving-lead-diagnostic-02'
canon=lambda x:json.loads(json.dumps(x,allow_nan=False))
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
allrows=[];receipts=[]
for file in sorted((R/'lead-loss').glob('*.json')):
 d=json.loads(file.read_text());f=d['source_frame'];raw=file.with_suffix('.bgra').read_bytes()
 receipt=dict(frame=f,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),metadata_bytes=file.stat().st_size)
 receipts.append(receipt)
 configs=[decode(FrontSensorConfig,v) for v in d['context']['front_configs']]
 detection=decode(VehicleShadowResult,d['detector']['detection'])
 a=d['association'];validity=decode(RadarVelocityValidity,a['radar_velocity_validity'])
 # Original raw values restored in original radar_detection_index order. Arrival time is not used by _associate.
 packet=FrontRadarPacket(a['radar_sensor_id'],a['radar_config_reference'],validity.stamp,0.,tuple(RadarDetection(**p['raw']) for p in a['points']))
 engine=RadarCameraShadow(d['session'],*configs)
 filters=[];engine.candidate_trace_sink=lambda _,rows:filters.extend(rows)
 rebuilt=engine._associate(detection,(packet,validity))
 base={k:v for k,v in a.items() if not k.startswith('detector_age_')}
 assert canon(rebuilt)==base,('association',f)
 assert canon(filters)==d['association_filter_trace'],('filters',f)
 sf=SensorLeadFrame(MeasurementOrigin(a['camera_sensor_id'],Stamp(Source.SENSOR,a['camera_timestamp_s'],f,True)),MeasurementOrigin(packet.sensor_id,packet.stamp),tuple(LeadCandidate(c['raw_detection_index'],'VEHICLE',c['confidence'],tuple(c['bbox_xyxy_px'])) for c in rebuilt['candidates']),tuple(LeadPoint(tuple(p['radar_local_xyz_m']),p['raw']['velocity_mps'],tuple(p['candidate_indices']),p['status']=='AMBIGUOUS') for p in rebuilt['points']),d['selector_input']['velocity_eligible'])
 assert canon(dataclasses.asdict(sf))==d['selector_input']
 ego=decode(EgoState,d['sensor_ego']);route=Route([Point(**p) for p in d['selector_trace']['route']['points']]);settings=d['selector_trace']['settings'];trace={}
 age=d['selection']['diagnostics'].get('measurement_age_s',.05000000074505806)
 clock=SimulationClock(sf.camera.stamp.timestamp_s+age,f+round(age/.05))
 chosen=select_lead(sf,ego,route,configs[1].mounting,d['context']['ego_corners'],lane_half_width_m=settings['lane_half_width_m'],clock=clock,max_age_s=settings['max_age_s'],minimum_support=settings['minimum_support'],trace=trace)
 assert canon(dataclasses.asdict(chosen))==d['selection'],('selector',f)
 assert canon(trace)==d['selector_trace'],('trace',f)
 summary=dict(frame=f,raw_count=len(detection.raw_detections),vehicle_count=len(detection.candidates),association_count=len(a['candidates']),radar_count=len(a['points']),stages=dict(collections.Counter(x['stage'] for x in trace['candidates'])),candidates=trace['candidates'],detector_diagnostics=dataclasses.asdict(detection.diagnostics),raw_detections=dataclasses.asdict(detection)['raw_detections'],replay='EXACT_MATCH',route_hash=trace['route']['sha256'],control_route_hash=d['context']['control_route']['sha256'],control_route_length=d['context']['control_route']['length_m'])
 allrows.append(summary)
 if f in (11694,11696):
  im=Image.frombytes('RGBA',(d['rgb']['width'],d['rgb']['height']),raw,'raw','BGRA').convert('RGB');im.save(C/f'{f}-original.png')
  draw=ImageDraw.Draw(im)
  for c in trace['candidates']:
   b=c['candidate'];color='lime' if c['stage']=='SELECTED' else 'orange';draw.rectangle(b['bbox'],outline=color,width=2);draw.text((b['bbox'][0],b['bbox'][1]-12),f"{b['index']} {b['confidence']:.3f} n={c['support']['count']}",fill=color)
  for p in a['points']:
   if p['pixel_uv']:
    x,y=p['pixel_uv'];draw.ellipse((x-2,y-2,x+2,y+2),fill='cyan' if p['candidate_indices'] else 'magenta')
  draw.text((12,12),f'SOURCE {f} / own-frame boxes + radar; cyan=in bbox, magenta=outside',fill='white');im.save(C/f'{f}-overlay.png')
  im.crop((540,330,740,500)).resize((800,680)).save(C/f'{f}-detail.png')
(C/'bundle-analysis.json').write_text(json.dumps(dict(receipts=receipts,frames=allrows,replay_clock='source + recorded measurement_age for valid; failed uses recorded control-source 0.050000000745s; no new inference',gt_input=False),indent=2))
for x in allrows:print(x['frame'],x['raw_count'],x['vehicle_count'],x['association_count'],x['radar_count'],x['stages'],x['replay'])

