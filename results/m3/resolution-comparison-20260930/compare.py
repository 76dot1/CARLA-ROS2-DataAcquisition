import os,sys,json,time,hashlib,statistics,inspect,traceback,resource
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,'src')
from replay_helpers import configs,downstream
from autonomy.m3_raw import FrontRgbPacket
from autonomy.m3_vehicle_detection import CandidatePolicy,DetectorMetadata,detect_candidates
from autonomy.m3_rfdetr import RFDetrVehicleBackend
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source,Stamp
C=Path(__file__).parent;resolution=int(sys.argv[1]);assert resolution in (384,512)
out=C/(str(resolution)+'-complete');out.mkdir(exist_ok=False)
plan=json.loads((C/'plan.json').read_text());assert resolution in plan['resolutions']
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
def audit(event,args):
 if event=='socket.connect':raise RuntimeError('NETWORK_FORBIDDEN')
sys.addaudithook(audit)
result=dict(status='FAIL',resolution=resolution,actual_carla=0,inference_calls=0)
def save(name,value):
 with (out/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False)
def stats(v):
 s=sorted(v)
 def p(x):
  q=(len(s)-1)*x;i=int(q);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(q-i)
 return dict(n=len(s),mean_ms=statistics.mean(v),p50_ms=p(.5),p95_ms=p(.95),max_ms=max(v))
try:
 import numpy as np,torch,importlib.metadata
 from PIL import Image,ImageDraw
 from rfdetr import RFDETRNano
 from rfdetr.assets.coco_classes import COCO_CLASSES
 assert importlib.metadata.version('rfdetr')=='1.10.1'
 wp=Path(plan['weights']);assert hashlib.sha256(wp.read_bytes()).hexdigest()==plan['weight_sha256']
 result['environment']=dict(torch=torch.__version__,rfdetr=importlib.metadata.version('rfdetr'),gpu=torch.cuda.get_device_name(0),weights_sha256=plan['weight_sha256'])
 # Capture installed implementation before loading/inference.
 package=Path(inspect.getfile(RFDETRNano)).parent
 paths=[Path(inspect.getfile(RFDETRNano.predict)),package/'inference.py',package/'models/backbone/dinov2.py',package/'models/backbone/dinov2_with_windowed_attn.py']
 source={}
 for p in paths:
  if p.exists():
   ls=p.read_text().splitlines();hits=set()
   for i,l in enumerate(ls):
    if any(x in l for x in ['interpolate_pos_encoding','F.interpolate','target_sizes','resize(', 'shape =','block_size']):hits.update(range(max(0,i-3),min(len(ls),i+14)))
   source[str(p)]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),lines={str(i+1):ls[i] for i in sorted(hits)})
 save('installed-source.json',source)
 start=time.perf_counter();model=RFDETRNano(pretrain_weights=str(wp),device='cuda',resolution=384);cpu=time.perf_counter()-start
 start=time.perf_counter();model.model.model.to('cuda').eval();torch.cuda.synchronize();result['load']=dict(cpu_s=cpu,transfer_s=time.perf_counter()-start,config=model.model_config.model_dump(mode='json'))
 assert {p.dtype for p in model.model.model.parameters()}=={torch.float32}
 shape_records=[];post_records=[]
 def pre(module,args):
  x=args[0];x=x.tensors if hasattr(x,'tensors') else x
  assert list(x.shape)==[1,3,resolution,resolution];assert x.dtype==torch.float32
  shape_records.append(list(x.shape))
 def post(module,args,kwargs):
  sizes=kwargs['target_sizes'].detach().cpu().tolist();assert sizes==[[720,1280]];post_records.append(sizes)
 model.model.model.register_forward_pre_hook(pre);model.model.postprocess.register_forward_pre_hook(post,with_kwargs=True)
 def predict(image):
  array=np.frombuffer(image.pixels,dtype=np.uint8).reshape(720,1280,3).copy()
  with torch.inference_mode():r=model.predict(array,threshold=.05,shape=(resolution,resolution),include_source_image=False)
  torch.cuda.synchronize();result['inference_calls']+=1;return r
 backend=RFDetrVehicleBackend(predict,DetectorMetadata('rfdetr',f'RFDETRNano-{resolution}-fp32-eager','cuda:0','1.10.1',plan['weight_sha256']),COCO_CLASSES)
 policy=CandidatePolicy('B3B4-collection-0.05-NOT-production',tuple((n,'VEHICLE') for n in ('car','motorcycle','bus','truck')),.05,'RGB',3686400,300)
 inputs=[]
 for x in plan['images']:
  raw=Path(x['rgb'].replace(chr(92),'/')).read_bytes();assert hashlib.sha256(raw).hexdigest()==x['sha256'];cfg=configs(x)[0];stamp=Stamp(Source.SENSOR,x['timestamp'],x['frame'],True)
  inputs.append((x,FrontRgbPacket(cfg.sensor_id,cfg.reference,stamp,0.,1280,720,90.,'BGRA8',raw),cfg))
 def infer(item):
  x,p,cfg=item;torch.cuda.synchronize();t=time.perf_counter();d=detect_candidates(p,cfg,backend,policy,clock=SimulationClock(x['timestamp'],x['frame']));torch.cuda.synchronize();elapsed=1000*(time.perf_counter()-t);assert d.status=='SUCCESS',d.failure_reason
  return d,elapsed
 first,ms=infer(inputs[0]);result['first_inference_ms']=ms
 warm=[]
 for i in range(10):warm.append(infer(inputs[0])[1])
 result['warmup']=stats(warm)
 accuracy=[];io=[]
 for item in inputs:
  x,p,cfg=item;d,ms=infer(item);t=time.perf_counter();b=downstream(x,d);bms=1000*(time.perf_counter()-t)
  record=dict(id=x['id'],group=x['group'],frame=x['frame'],detection=asdict(d),downstream=b,A_ms=ms,B_ms=bms)
  accuracy.append(record);t=time.perf_counter();save(x['id']+'.json',record)
  im=Image.frombytes('RGBA',(1280,720),p.payload,'raw','BGRA').convert('RGB');draw=ImageDraw.Draw(im)
  for q in d.candidates:
   if q.confidence>=.1:draw.rectangle(q.bbox_xyxy_px,outline='orange',width=1)
  if b:
   box=b['selection']['bbox']
   if box:draw.rectangle(box,outline='lime',width=3)
   for q in b['association']['points']:
    if q['pixel_uv']:
     u,v=q['pixel_uv'];draw.ellipse((u-1,v-1,u+1,v+1),fill='cyan' if q['candidate_indices'] else 'magenta')
  draw.text((8,8),f"{x['id']} input={resolution} (same source)",fill='white');im.save(out/(x['id']+'-overlay.png'));io.append(1000*(time.perf_counter()-t))
 result['accuracy_records']=len(accuracy);result['file_png_write_ms']=stats(io)
 torch.cuda.reset_peak_memory_stats();A=[];B=[];repeat_hashes=[]
 for i in range(60):
  item=inputs[i%len(inputs)];d,ms=infer(item);A.append(ms);t=time.perf_counter();b=downstream(item[0],d)
  if b:B.append(1000*(time.perf_counter()-t))
  repeat_hashes.append(dict(id=item[0]['id'],raw_sha256=hashlib.sha256(json.dumps([asdict(z) for z in d.raw_detections],sort_keys=True).encode()).hexdigest(),selection=b['selection'] if b else None))
 save('repeats.json',repeat_hashes);result['A']=stats(A);result['B']=stats(B);result['memory']=dict(gpu_peak_allocated=torch.cuda.max_memory_allocated(),gpu_peak_reserved=torch.cuda.max_memory_reserved(),cpu_process_maxrss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,cpu_current_status=[l for l in Path('/proc/self/status').read_text().splitlines() if l.startswith(('VmRSS:','VmHWM:'))]);result['forward_shapes']=list({tuple(x) for x in shape_records});result['forward_calls']=len(shape_records);result['post_target_sizes']=post_records[0];result['status']='PASS'
except Exception:result['error']=traceback.format_exc()
finally:
 save('result.json',result);print(json.dumps(result,indent=2));sys.exit(result['status']!='PASS')
