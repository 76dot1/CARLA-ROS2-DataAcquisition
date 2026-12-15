"""Post-estimation evaluation/collection receipt, never an estimator input."""
import json,math,sys,statistics,time
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.route import Route
from autonomy.types import Point
from autonomy.m3_raw import SensorMount
from autonomy.m3_radar_camera import _rotation
from autonomy.m3_urban_measurement import unique_projection

def readlines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def stats(v):
 return dict(n=len(v),min=min(v),max=max(v),mean=statistics.mean(v)) if v else dict(n=0)
def errors(v):
 return dict(**stats(v),mae=statistics.mean(map(abs,v)),rmse=math.sqrt(statistics.mean(x*x for x in v)),max_abs=max(map(abs,v))) if v else dict(n=0)
def episodes(rows,predicate):
 out=[];current=[]
 for r in rows:
  if predicate(r):current.append(r)
  elif current:out.append(current);current=[]
 if current:out.append(current)
 return [dict(first_frame=g[0]['frame'],last_frame=g[-1]['frame'],first_time=g[0]['time'],last_time=g[-1]['time'],samples=len(g),sample_span_s=g[-1]['time']-g[0]['time'],nominal_covered_s=.1*len(g)) for g in out]
def run(root):
 root=Path(root);out=root/'temporal-analysis';plan=json.loads((root/'plan.json').read_text());d=json.loads(Path(plan['route_file']).read_text());route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in d['route']])
 folder=root/'temporal';ticks=readlines(folder/'ticks.jsonl');byframe={t['frame']:t for t in ticks};actors=json.loads((folder/'actors.json').read_text());baseline=readlines(out/'baseline.jsonl');track=readlines(out/'tracking.jsonl');detections=readlines(root/'analysis/samples.jsonl')
 def reference(tick):
  values={}
  for name,sign in (('ego',1),('lead',-1)):
   pose=tick['evaluation_only'][name];box=actors[name+'_bbox'];local=list(box['location']);local[0]+=sign*box['extent'][0]
   mat=_rotation(SensorMount((0,0,0),tuple(pose['rotation_carla_deg'])));delta=[sum(mat[i][j]*local[j] for j in range(3)) for i in range(3)]
   w=Point(pose['position'][0]+delta[0],pose['position'][1]-delta[1],pose['position'][2]+delta[2]);values[name]=unique_projection(route,w)[0]
  return values['lead']-values['ego']
 evaluations=[]
 for r in track:
  o=r['output'];tick=byframe[r['frame']];ref=reference(tick)
  evaluations.append(dict(frame=r['frame'],time=o['state_time'],direction=r['direction'],state=o['state'],gap_m=o['gap_m'],reference_6dof_gap_m=ref,
   error_m=o['gap_m']-ref if o['gap_m'] is not None else None,lateral_m=tick['evaluation_only']['lead']['lateral_offset'],phase=tick['motion_phase']))
 (out/'evaluation-6dof.json').write_text(json.dumps(evaluations,indent=2,allow_nan=False))
 collection={}
 for direction in ('front','left'):
  shutdown=json.loads((folder/direction/'shutdown.json').read_text());inv=readlines(folder/direction/'images/inventory.jsonl');pack=readlines(folder/direction/'packets.jsonl')
  expected={shutdown['arm_frame']+n for n in plan['selected_offsets']};saved={x['frame'] for x in inv};rad={p['stamp']['frame']:p for p in pack if p['kind']=='radar'}
  collection[direction]=dict(callbacks=shutdown['callbacks'],image_count=len(inv),missing_scheduled=sorted(expected-saved),extra_startup=sorted(saved-expected),
   same_frame_radar_pose=sum(f in rad and f in byframe and byframe[f]['sensor_estimate']['ego'] is not None and byframe[f]['sensor_estimate']['ego']['stamp']['valid'] for f in expected),
   source_spacing_frames=stats([b['frame']-a['frame'] for a,b in zip([x for x in inv if x['frame'] in expected],[x for x in inv if x['frame'] in expected][1:])]),
   raw_integrity=shutdown['raw_integrity']['passed'],shutdown_ok=shutdown['ok'])
 directions={}
 for direction in ('front','left'):
  rr=[r for r in evaluations if r['direction']==direction];bb=[r for r in baseline if r['direction']==direction]
  incomplete=0;attempts=0;reasons=Counter();baseline_rear=0;side=0;candidates=0
  for r in bb:
   seen=set();has=False
   for c in r['candidates']:
    candidates+=1;o=c['observation'];reasons[o['reason']]+=1;has|=o['gap_m'] is not None
    key=tuple(c['point_ids'])
    if key in seen:continue
    seen.add(key);attempts+=len(o['models']);incomplete+=sum(not m['optimizer_success'] for m in o['models'])
   baseline_rear+=has
  measured=[r for r in rr if r['state']=='MEASURED_REAR'];predicted=[r for r in rr if r['state']=='PREDICTED']
  directions[direction]=dict(states=dict(Counter(r['state'] for r in rr)),baseline_rear_source_count=baseline_rear,candidates=candidates,
   measured_errors=errors([r['error_m'] for r in measured]),predicted_errors=errors([r['error_m'] for r in predicted]),
   measured_lateral_under_025=errors([r['error_m'] for r in measured if abs(r['lateral_m'])<=.25]),
   measured_lateral_over_025=errors([r['error_m'] for r in measured if abs(r['lateral_m'])>.25]),
   missing_rear_episodes=episodes(rr,lambda r:r['state']!='MEASURED_REAR'),
   measured_episodes=episodes(rr,lambda r:r['state']=='MEASURED_REAR'),
   optimizer_attempts=attempts,optimizer_incomplete=incomplete,reasons=dict(reasons),raw_to_surface_s=stats([r['raw_to_surface_s'] for r in bb]))
 scenes=[]
 for f in sorted({r['frame'] for r in evaluations}):
  pair=[r for r in evaluations if r['frame']==f];measured=[r for r in pair if r['state']=='MEASURED_REAR']
  scenes.append(dict(frame=f,time=pair[0]['time'],measured_directions=[r['direction'] for r in measured],both_gap_difference_m=abs(measured[0]['gap_m']-measured[1]['gap_m']) if len(measured)==2 else None))
 (out/'scenes.json').write_text(json.dumps(scenes,indent=2))
 combined_missing=episodes(scenes,lambda r:not r['measured_directions'])
 first=ticks[30]['time'];timeline=[]
 for phase in ('INITIAL_HOLD','MOVE','FINAL_HOLD'):
  tt=[t for t in ticks if t['motion_phase']==phase]
  timeline.append(dict(phase=phase,ticks=len(tt),start_s=tt[0]['time']-first,end_s=tt[-1]['time']-first,lead_s_start=tt[0]['evaluation_only']['lead']['route_s'],lead_s_end=tt[-1]['evaluation_only']['lead']['route_s']))
 exit_receipt=json.loads(Path(str(root)+'-server/server-observation.json').read_text(encoding='utf-8-sig'));close=json.loads(Path(str(root)+'-checks/server-close.json').read_text(encoding='utf-8-sig'));result=json.loads((root/'result.json').read_text())
 report=dict(run=root.name,actual_sessions=1,observation_sources=200,images=400,startup_images=2,collection=collection,timeline=timeline,
  lead_progress=stats([t['evaluation_only']['lead']['route_s'] for t in ticks]),lead_speed=stats([t['evaluation_only']['lead']['speed'] for t in ticks]),
  lead_lateral=stats([t['evaluation_only']['lead']['lateral_offset'] for t in ticks]),ego_speed=stats([t['evaluation_only']['ego']['speed'] for t in ticks]),
  directions=directions,scenes_with_rear=sum(bool(s['measured_directions']) for s in scenes),scenes_both_rear=sum(len(s['measured_directions'])==2 for s in scenes),
  both_direction_gap_difference=stats([s['both_gap_difference_m'] for s in scenes if s['both_gap_difference_m'] is not None]),combined_missing_episodes=combined_missing,
  inference_s=stats([r['detector']['diagnostics']['processing_duration_s'] for r in detections]),
  inference_total_s=sum(r['detector']['diagnostics']['processing_duration_s'] for r in detections),
  per_image_association_png_io_split='NOT_RECORDED by reused static analyzer; do not equate inference timing to whole pipeline',
  server_exit_code=exit_receipt['ExitCode'],ports=close['ports'],restoration=result['restoration'],cleanup_ok=result['setups'][0]['cleanup']['ok'],
  bytes_total=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()),budget_bytes=plan['budget_bytes'],
  control_valid=False,velocity=None,gt_reference='full recorded rotation/local bbox centers projected to route; bounding box not mesh/closest-body distance',
  interpretation='Separate per-sensor causal tracks; no cross-camera persistent identity or support fusion; numerical correspondence remains provisional')
 (out/'assessment.json').write_text(json.dumps(report,indent=2,allow_nan=False))
 print(json.dumps({k:v for k,v in report.items() if k not in ('directions','restoration','collection')},indent=2))
if __name__=='__main__':run(sys.argv[1])
