"""Saved-source baseline then causal correspondence, followed by separate GT eval."""
import json,sys,time,hashlib
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_urban_surface import rebuild,fit
from autonomy.m3_urban_temporal import SurfaceTrack
from autonomy.m3_urban_measurement import world_point,unique_projection
from autonomy.route import Route
from autonomy.types import Point
from analyze_m3_urban_static import config
from replay_m3_urban_points import reference_gap

def run(root):
 root=Path(root);out=root/'temporal-analysis';out.mkdir(exist_ok=False)
 plan=json.loads((root/'plan.json').read_text());rp=Path(plan['route_file']);doc=json.loads(rp.read_text());sha=hashlib.sha256(rp.read_bytes()).hexdigest()
 route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in doc['route']]);folder=root/'temporal'
 ticks={t['frame']:t for t in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines())};cfgs=json.loads((folder/'sensor-configs.json').read_text())
 packets={d:{p['stamp']['frame']:p for p in map(json.loads,(folder/d/'packets.jsonl').read_text().splitlines()) if p['kind']=='radar'} for d in ('front','left')}
 rows=[];io=0;started=time.perf_counter()
 with (out/'baseline.jsonl').open('x') as f:
  for row in map(json.loads,(root/'analysis/samples.jsonl').read_text().splitlines()):
   if row.get('phase')!='OBSERVATION':continue
   frame=row['frame'];direction=row['direction'];tick=ticks[frame];ego=tick['sensor_estimate']['ego'];cam,rad=cfgs[direction];packet=packets[direction].get(frame)
   identity=dict(coordinate_frame='project_world_y_left',route_sha256=sha,sensor_id=rad['sensor_id'],camera_id=cam['sensor_id'],frame=frame,time=row['time'],source='sensor',
    valid=bool(ego and ego['stamp']['valid'] and packet and ego['stamp']['frame']==frame and ego['stamp']['timestamp_s']==row['time'] and row['detector']['origin']['stamp']['frame']==frame))
   candidates=[];cost=0;cache={};front=None
   if identity['valid']:
    e=NS(position=Point(**ego['position']),yaw_rad=ego['yaw_rad']);front=unique_projection(route,world_point(e,(plan['body_prior']['front_m'],0,0)))[0]
    for c in row['candidates']:
     if not c['candidate']['valid'] or c['candidate']['category']!='VEHICLE' or c['candidate']['confidence']<.10:continue
     begin=time.perf_counter();ps,origin=rebuild(c['support'],packet,e,config(rad).mounting,identity);key=tuple(p['id'] for p in ps)
     if key not in cache:cache[key]=fit(ps,origin,route,front,identity)
     cost+=time.perf_counter()-begin;candidates.append(dict(candidate=c['candidate'],point_ids=list(key),observation=cache[key]))
   result=dict(frame=frame,time=row['time'],direction=direction,identity=identity,candidates=candidates,raw_to_surface_s=cost,front_s=front)
   begin=time.perf_counter();f.write(json.dumps(result,allow_nan=False)+'\n');f.flush();io+=time.perf_counter()-begin;rows.append(result)
 tracks={d:SurfaceTrack(plan['tracker_policy']) for d in ('front','left')};outputs=[]
 with (out/'tracking.jsonl').open('x') as f:
  for row in sorted(rows,key=lambda r:(r['time'],r['direction'])):
   begin=time.perf_counter();v=tracks[row['direction']].update(row['time'],row['candidates']);elapsed=time.perf_counter()-begin
   record=dict(frame=row['frame'],direction=row['direction'],output=v,correspondence_s=elapsed);f.write(json.dumps(record,allow_nan=False)+'\n');outputs.append(record)
 # Estimation files now closed/durable. GT never enters fitting or correspondence.
 actors=json.loads((folder/'actors.json').read_text());evaluation=[]
 for r in outputs:
  tick=ticks[r['frame']];ref=reference_gap(route,tick,actors);o=r['output'];gap=o['gap_m']
  evaluation.append(dict(frame=r['frame'],direction=r['direction'],time=o['state_time'],state=o['state'],gap_m=gap,reference_gap_m=ref,
   error_m=gap-ref if gap is not None else None,lead_lateral_m=tick['evaluation_only']['lead']['lateral_offset'],
   phase=tick['motion_phase'],gt_limit='yaw-only projected rear-center approximation; full pitch/roll recorded separately, not used here'))
 (out/'evaluation.json').write_text(json.dumps(evaluation,indent=2,allow_nan=False))
 (out/'cost.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-started,raw_to_surface_s=sum(r['raw_to_surface_s'] for r in rows),baseline_json_s=io,correspondence_s=sum(r['correspondence_s'] for r in outputs),model_inference_separate=True),indent=2))
 print('TEMPORAL_REPLAY_COMPLETE',len(rows),flush=True)

if __name__=='__main__':run(sys.argv[1])
