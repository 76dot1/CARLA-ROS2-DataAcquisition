"""Exactly one stationary/moving RGB Shadow, no signal-controlled motion."""
import sys,json,time,math,traceback,hashlib
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_signal_adapter import SignalShadowAdapter
from autonomy.adapters.m3_signal_prepare_smoke import normalize_json_structure
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.m3_signal import stop_line_distance
from autonomy.m3_signal_shadow import sensor_roi,phase_at,roi_pixels
from autonomy.m3_raw import RgbSpec
from autonomy.m3_raw_writer import png_from_bgra
from autonomy.route import Route
from autonomy.controller import Controller,endpoint_target
from autonomy.types import Point,MotionTarget,Behavior

def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False),encoding='utf-8')
def main():
 out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);(out/'selected').mkdir()
 result=dict(run_id=out.name,status='BLOCKED',actual_attempts=0,started_at=now(),errors=[],gt_decision_input=0)
 adapter=SignalShadowAdapter(out);rows=[];inventory=[]
 before=SessionObserver().snapshot('localhost');write(out/'preflight.json',before);validate_snapshot(before)
 if before['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed delta')
 try:
  adapter.connect();candidates=adapter.inspect_target();write(out/'candidates.json',candidates)
  expected=json.loads(Path('results/m3/m3signal-20260928-shadow-01/selected-target.json').read_text())
  matches=[t for t in candidates if t['signal_id']==28]
  if len(matches)!=1 or normalize_json_structure(matches[0])!=normalize_json_structure(expected):raise RuntimeError('Static target changed')
  target=matches[0];write(out/'selected-target.json',target)
  cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=target['route'])
  # Existing route gate keeps full 8m stop-boundary exclusion; no bypass.
  write(out/'scenario.json',dict(config=cfg,stationary_seconds_per_state=3,transition_ticks=5,moving_seconds=4,moving_target_mps=2,stop_seconds_max=5))
  adapter.setup_signal(target);result['actual_attempts']=1
  result['environment']=adapter.prepare(cfg);write(out/'prepare-snapshot.json',SessionObserver().snapshot('localhost'))
  route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in cfg['route']]);ctrl=Controller(result['environment']['wheelbase_m'],result['environment']['max_steer_rad'])
  stop=target['stop_world'];reference_route=Route([route.points[0],Point(stop[0],-stop[1],stop[2])]);last_command=None;ready=False;stop_hold=0
  for cycle in range(360):
   schedule=phase_at(cycle) if cycle<260 else dict(phase='STOP',command='GREEN',transition=False,subset='stop')
   if schedule['command']!=last_command:adapter.command_signal(schedule['command']);last_command=schedule['command']
   clock,g,i,raw=adapter.advance_sensors();estimate=adapter.provider.update(g,i,clock)
   if raw['collector_violation']:raise RuntimeError('GNSS/IMU collector violation')
   im=adapter.image(clock.frame)
   if estimate.status!='READY':
    adapter.safe()
    if ready or estimate.status!='INITIALIZING':raise RuntimeError('Localization '+estimate.status)
    continue
   ready=True;ego=estimate.ego;projection=route.project(ego.position)
   # Static signed stop distance along this straight validated route, sensor front bumper.
   distance=stop_line_distance(reference_route,reference_route.length,ego,adapter.front_bumper)
   roi=sensor_roi(target['lamp_world_points'],ego,RgbSpec(1280,720,90),im['frame'],im['timestamp'])
   assembly_start=time.monotonic();pixels=roi_pixels(im['raw'],1280,roi);assembled=time.monotonic()
   truth=adapter.gt()
   if distance<6:raise RuntimeError('Fixed stop-boundary safety margin')
   if adapter.events():raise RuntimeError('Collision')
   if schedule['phase']=='B':
    motion=endpoint_target(MotionTarget(route.at(projection.s+4+.3*ego.speed_mps),2.,False,Behavior.CRUISE,('signal_shadow_fixed_motion',),ego.stamp),route.length-projection.s)
    adapter.apply_control(ctrl.step(ego,motion))
   else:adapter.safe()
   row=dict(cycle=cycle,frame=clock.frame,timestamp=clock.timestamp_s,**schedule,
       evaluator_actual_label=adapter.evaluator_label(),ego=asdict(ego),stop_line_distance_m=distance,
       roi=roi,roi_valid=roi is not None,roi_area=len(pixels),roi_pixels_rgb=pixels,
       arrival_monotonic=im['arrival'],assembly_start_monotonic=assembly_start,observation_created_monotonic=assembled,evaluation_monotonic=time.monotonic(),
       camera_frame=im['frame'],camera_timestamp_s=im['timestamp'],simulation_age_s=clock.timestamp_s-im['timestamp'],
       gt_speed_mps=truth.speed_mps,sensor_speed_mps=ego.speed_mps)
   rows.append(row)
   if cycle in (15,35,55,75,95,115,135,155,175,185,215,255):
    p=out/'selected'/f'{clock.frame:08d}.png';p.write_bytes(png_from_bgra(im['raw'],1280,720));inventory.append(dict(path=str(p.relative_to(out)),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
   if schedule['phase']=='STOP':
    stop_hold=stop_hold+1 if ego.speed_mps<=.2 and truth.speed_mps<=.2 else 0
    if stop_hold>=21:break
  if stop_hold<21:raise RuntimeError('Safe stop not achieved')
  result.update(status='COLLECTED_PENDING_AUDIT',stop_hold_s=(stop_hold-1)*.05,collision=0)
 except Exception as ex:result['errors'].append(traceback.format_exc());result['status']='FAIL' if result['actual_attempts'] else 'BLOCKED'
 finally:
  try:
   if adapter._vehicle is not None:adapter.safe()
   result['drain_pending_frames']=adapter.finish_camera()
  except Exception as ex:result['errors'].append('drain: '+str(ex))
  result['cleanup']=adapter.close()
  write(out/'follow-view.json',adapter.follow_events);write(out/'tick-timings.json',adapter.tick_timings)
  result['signal_group_saved']=[dict(id=a.id,state=str(s),frozen=f,red=r,yellow=y,green=g) for a,s,f,r,y,g in adapter.signal_saved]
  write(out/'rows.json',rows);write(out/'inventory.json',inventory)
  try:
   post=SessionObserver().snapshot('localhost');write(out/'post.json',post);result['restoration']=compare_snapshots(before,post)
  except Exception as ex:result['errors'].append('post: '+str(ex))
  result['finished_at']=now();write(out/'result.json',result)
 print(json.dumps(result,indent=2));return 0 if result['status']=='COLLECTED_PENDING_AUDIT' else 1
if __name__=='__main__':sys.exit(main())
