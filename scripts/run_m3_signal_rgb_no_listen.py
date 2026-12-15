"""One stationary 20-tick isolation; RGB exists without listen or image consumption."""
import json,sys,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_signal_adapter import SignalShadowAdapter
from autonomy.adapters.m3_signal_prepare_smoke import normalize_json_structure
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now

def write(path,value):
 path.write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')

def runtime_window(adapter,record):
 adapter.command_signal('RED')
 for index in range(20):
  clock,g,i,raw=adapter.advance_sensors()
  adapter.safe()
  pair=g is not None and i is not None and raw['gnss']['sensor_frame']==raw['imu']['sensor_frame']==clock.frame
  row=dict(iteration=index+1,frame=clock.frame,timestamp_s=clock.timestamp_s,
      gnss=raw['gnss'],imu=raw['imu'],same_frame_pair=pair,
      collector_violation=raw['collector_violation'],tick=adapter.tick_timings[-1],
      follow=adapter.follow_events[-1],rgb_actor_count=int(adapter.camera is not None),
      rgb_callback_count=adapter.rgb_callbacks,rgb_listen_calls=adapter.rgb_listen_calls)
  record(row)
  if not pair or raw['collector_violation'] or adapter.camera is None or adapter.rgb_callbacks!=0 or adapter.rgb_listen_calls!=0:
   raise RuntimeError('Isolation sensor contract failed')
  if adapter.events():raise RuntimeError('Collision')

def main():
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
 a=SignalShadowAdapter(out,enable_rgb=True,listen_rgb=False);rows=[];before=None
 result=dict(run_id=out.name,status='FAIL',started_at=now(),actual_attempts=1,errors=[],rgb_enabled=True,rgb_listen_enabled=False)
 with (out/'runtime.jsonl').open('x',encoding='utf-8') as log:
  def record(row):
   rows.append(row);log.write(json.dumps(row,allow_nan=False)+'\n');log.flush()
  try:
   before=SessionObserver().snapshot('localhost');write(out/'preflight.json',before);validate_snapshot(before)
   if before['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed delta')
   a.connect();candidates=a.inspect_target();write(out/'candidates.json',candidates)
   target=json.loads(Path('results/m3/m3signal-20260928-shadow-01/selected-target.json').read_text())
   matches=[t for t in candidates if t['signal_id']==28]
   match=len(matches)==1 and normalize_json_structure(matches[0])==normalize_json_structure(target)
   result['static_target_preflight']=dict(candidate_count=len(matches),semantic_match=match,actor_id=28,road=target['road'],lane=target['lane'])
   if not match:raise RuntimeError('Static target changed')
   cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=target['route'])
   write(out/'scenario.json',dict(config=cfg,runtime_ticks=20,signal='RED',stationary=True,enable_rgb=True,listen_rgb=False))
   a.setup_signal(target)
   result['environment']=a.prepare(cfg);result['prepare_returned']=True
   result['owned_actor_ids']=[a._vehicle.id,*[s.id for s in a._sensors]]
   result['settling_count']=len(a.tick_timings)
   result['rgb_before_runtime']=a.rgb_telemetry()
   write(out/'prepare-metadata.json',result)
   if result['rgb_before_runtime']['parent_id']!=a._vehicle.id or result['rgb_before_runtime']['listening']:raise RuntimeError('RGB attachment/listen mismatch')
   write(out/'prepare-snapshot.json',SessionObserver().snapshot('localhost'))
   runtime_window(a,record)
   result['runtime_complete']=True
  except Exception:result['errors'].append(traceback.format_exc())
  finally:
   try:
    if a._vehicle is not None:a.safe()
    result['drain_pending_frames']=a.finish_camera()
   except Exception:result['errors'].append(traceback.format_exc())
   result['signal_group_saved']=[dict(id=s.id,state=str(state),frozen=f,red=r,yellow=y,green=g) for s,state,f,r,y,g in a.signal_saved]
   try:result['cleanup']=a.close()
   except Exception:
    result['cleanup']=dict(ok=False,signal_restore_errors=[])
    result['errors'].append(traceback.format_exc())
   for name,value in (('follow-view.json',a.follow_events),('tick-timings.json',a.tick_timings)):
    try:write(out/name,value)
    except Exception:result['errors'].append(traceback.format_exc())
   result['runtime_count']=len(rows)
   result['rgb_listen_calls']=a.rgb_listen_calls;result['rgb_callbacks']=a.rgb_callbacks
   try:
    post=SessionObserver().snapshot('localhost');write(out/'post.json',post)
    result['restoration']=compare_snapshots(before,post)
    # End-of-run verification only; no extra calls in the runtime tick path.
    result['signal_group_restored']=[dict(id=s.id,state=str(s.get_state()),frozen=s.is_frozen(),red=s.get_red_time(),yellow=s.get_yellow_time(),green=s.get_green_time()) for s,*_ in a.signal_saved]
    result['signal_restoration_ok']=result['signal_group_restored']==result['signal_group_saved']
   except Exception:result['errors'].append(traceback.format_exc())
   if (result.get('runtime_complete') and result.get('settling_count')==20 and result['cleanup']['ok']
       and not result['cleanup']['signal_restore_errors'] and result.get('restoration',{}).get('ok')
       and result.get('signal_restoration_ok') and not result['errors']):
    result['status']='PASS_PENDING_SERVER_EXIT'
   result['finished_at']=now();write(out/'result.json',result)
 print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_PENDING_SERVER_EXIT' else 1

if __name__=='__main__':sys.exit(main())
