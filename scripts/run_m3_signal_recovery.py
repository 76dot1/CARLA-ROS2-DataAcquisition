"""One fresh-session stationary RGB recovery, no driving/Behavior/detector."""
import argparse,json,sys,time,traceback,hashlib
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_signal_recovery import SignalRecoveryAdapter
from autonomy.adapters.m3_signal_prepare_smoke import normalize_json_structure
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.m3_signal_collection import SignalFrameHistory
from autonomy.m3_signal_shadow import sensor_roi,phase_at,roi_pixels
from autonomy.m3_raw import RgbSpec
from autonomy.m3_raw_writer import png_from_bgra

BUDGET=200*1024*1024

def write(path,value):
 path.write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')

def load_target(path):
 return json.loads(Path(path).read_text(encoding='utf-8'))

def static_geometry(target):
 # Actor IDs are session-local. All static fields remain exact, without tolerance.
 return normalize_json_structure({k:v for k,v in target.items() if k!='signal_id'})

def collect(adapter,target,out,result):
 history=SignalFrameHistory();rows=[];inventory=[];byte_count=0;first=None
 def save_image(name,raw,width,height):
  nonlocal byte_count
  data=png_from_bgra(raw,width,height)
  if byte_count+len(data)>BUDGET:raise RuntimeError('Evidence budget exceeded')
  path=out/'selected'/name
  with path.open('xb') as f:f.write(data)
  byte_count+=len(data)
  inventory.append(dict(path=str(path.relative_to(out)),bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
 with (out/'frames.jsonl').open('x',encoding='utf-8') as log:
  def drain():
   nonlocal first
   for image in adapter.ready_images():
    meta=history.join(image)
    if first is None:
     first=dict(frame=image['frame'],timestamp=image['timestamp'],arrival_monotonic=image['arrival'])
     result['first_rgb']=first
    ego=meta['ego'];roi=None if ego is None else sensor_roi(target['lamp_world_points'],ego,RgbSpec(1280,720,90),image['frame'],image['timestamp'])
    pixels=roi_pixels(image['raw'],1280,roi)
    row={k:v for k,v in meta.items() if k!='ego'}
    row.update(ego=None if ego is None else asdict(ego),roi=roi,roi_valid=roi is not None,
               roi_pixels_rgb=pixels,camera_frame=image['frame'],camera_timestamp=image['timestamp'],
               arrival_monotonic=image['arrival'],joined_monotonic=time.monotonic())
    log.write(json.dumps(row,allow_nan=False)+'\n');log.flush();rows.append(row)
    if meta['phase']=='A' and meta['offset'] in (15,35,55):
     save_image(f"{image['frame']:08d}.png",image['raw'],1280,720)
     if roi is not None:
      x0,y0,x1,y1=roi
      crop=b''.join(image['raw'][4*(y*1280+x0):4*(y*1280+x1)] for y in range(y0,y1))
      save_image(f"{image['frame']:08d}-roi.png",crop,x1-x0,y1-y0)
  def step(schedule,offset):
   clock,g,i,raw=adapter.advance_sensors();adapter.safe()
   estimate=adapter.provider.update(g,i,clock)
   if raw['collector_violation']:raise RuntimeError('GNSS_IMU_COLLECTOR_FAILURE')
   if estimate.status not in ('INITIALIZING','READY'):raise RuntimeError('Localization '+estimate.status)
   if adapter.events():raise RuntimeError('Collision')
   history.add(clock.frame,clock.timestamp_s,**schedule,offset=offset,
               evaluator_actual_label=adapter.evaluator_label(),ego=estimate.ego if estimate.status=='READY' else None,
               localization_status=estimate.status,tick=adapter.tick_timings[-1])
   drain()
  try:
   adapter.command_signal('RED')
   for index in range(40):
    step(dict(phase='ACQUISITION',command='RED',transition=True,subset='excluded'),index)
    result['acquisition_ticks']=index+1
    if first is not None:break
   if first is None:raise RuntimeError('FIRST_RGB_NOT_RECEIVED')
   for index in range(180):
    schedule=phase_at(index)
    if index%60==0:adapter.command_signal(schedule['command'])
    step(schedule,index%60);result['color_ticks']=index+1
   # Bounded wall-time drain with no extra simulation advance. Preserve original frames.
   deadline=time.monotonic()+1.
   while time.monotonic()<deadline:
    drain()
    if all(f in history.seen for f,m in history.frames.items() if m['phase']=='A'):break
    time.sleep(.01)
   adapter.camera.stop();drain()
  finally:
   write(out/'inventory.json',inventory)
   result['final_capture_bytes']=byte_count;result['final_capture_file_count']=len(inventory)
   result['image_count']=len(rows)
   result['color_counts']={color:sum(r['phase']=='A' and r['command']==color for r in rows) for color in ('RED','YELLOW','GREEN')}
   result['valid_roi_counts']={color:sum(r['phase']=='A' and r['command']==color and r['roi_valid'] for r in rows) for color in ('RED','YELLOW','GREEN')}
   result['evaluator_label_matches']=all(r['command']==r['evaluator_actual_label'] for r in rows if r['phase']=='A')
   result['evicted_without_rgb']=history.evicted_without_rgb

def main(argv=None):
 parser=argparse.ArgumentParser();parser.add_argument('output');parser.add_argument('--target',required=True);parser.add_argument('--rhi-evidence',required=True)
 args=parser.parse_args(argv);out=Path(args.output);out.mkdir(parents=True,exist_ok=False);(out/'selected').mkdir()
 a=SignalRecoveryAdapter(out);before=None
 result=dict(run_id=out.name,status='FAIL',started_at=now(),errors=[],actual_attempts=1,gt_decision_input=0)
 try:
  rhi=json.loads(Path(args.rhi_evidence).read_text(encoding='utf-8-sig'))
  result['rhi']=rhi
  result['rhi_evidence_policy']='RECORD_ONLY'
  target=load_target(args.target);write(out/'expected-static-target.json',target)
  before=SessionObserver().snapshot('localhost');write(out/'preflight.json',before);validate_snapshot(before)
  if before['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed delta')
  a.connect()
  # Validate the frozen JSON input before signal mutation; do not substitute a fresh route.
  write(out/'runtime-route-addresses.json',a.route_diagnostics(target))
  result['route_preflight']=a.preflight_route(target);write(out/'runtime-route-preflight.json',result['route_preflight'])
  candidates=a.inspect_target();write(out/'candidates.json',candidates)
  matches=[t for t in candidates if static_geometry(t)==static_geometry(target)]
  if len(matches)!=1:raise RuntimeError('Static target mismatch')
  target=dict(target,signal_id=matches[0]['signal_id']);write(out/'selected-target.json',target)
  result['static_target_match']=True
  cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=target['route'])
  write(out/'scenario.json',dict(config=cfg,acquisition_limit_ticks=40,color_ticks_each=60,transition_ticks=5,stationary=True,rgb=True,listen=True,renderer_requested=rhi.get('renderer_requested'),renderer_observed=rhi.get('renderer_observed'),rhi_evidence_policy='RECORD_ONLY',phase_b=False))
  a.setup_signal(target)
  write(out/'signal-baseline.json',dict(group_ids=a.group_ids,global_signals=[r for _,r in a.all_signal_saved]))
  result['environment']=a.prepare(cfg);result['prepare_returned']=True
  result['rgb']=a.rgb_telemetry();result['owned_actor_ids']=[a._vehicle.id,*[s.id for s in a._sensors]]
  write(out/'prepare-metadata.json',result)
  collect(a,target,out,result)
  result['collection_complete']=True
 except Exception:result['errors'].append(traceback.format_exc())
 finally:
  try:
   if a._vehicle is not None:a.safe()
   result['drain_pending_frames']=a.finish_camera()
  except Exception:result['errors'].append(traceback.format_exc())
  try:result['cleanup']=a.close()
  except Exception:result['errors'].append(traceback.format_exc())
  try:
   post=SessionObserver().snapshot('localhost');write(out/'post.json',post)
   result['restoration']=compare_snapshots(before,post);result['global_signal_restoration']=a.verify_signals()
  except Exception:result['errors'].append(traceback.format_exc())
  result['rgb_callbacks']=a.rgb_callbacks;result['rgb_listen_calls']=a.rgb_listen_calls
  write(out/'tick-timings.json',a.tick_timings);write(out/'follow-view.json',a.follow_events)
  if (result.get('collection_complete') and all(result.get('color_counts',{}).get(c,0)>0 for c in ('RED','YELLOW','GREEN'))
      and result.get('evaluator_label_matches') and result.get('cleanup',{}).get('ok')
      and not result['cleanup'].get('signal_restore_errors') and result.get('restoration',{}).get('ok')
      and result.get('global_signal_restoration',{}).get('ok') and not result['errors']):
   result['status']='COLLECTED_PENDING_SERVER_EXIT_AND_ROI_AUDIT'
  result['finished_at']=now();write(out/'result.json',result)
 print(json.dumps(result,indent=2));return 0 if result['status'].startswith('COLLECTED') else 1

if __name__=='__main__':sys.exit(main())
