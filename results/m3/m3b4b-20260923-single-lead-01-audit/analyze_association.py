from pathlib import Path
import json,hashlib,math,csv,statistics,datetime,sys
from collections import Counter
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_single_lead import iou
from PIL import Image,ImageDraw
run=ROOT/'results/m3/m3b4b-20260923-single-lead-01';out=Path(__file__).parent
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
rows=lambda p:[json.loads(s) for s in p.read_text().splitlines()]
def dist(seq):
 a=sorted(seq)
 if not a:return dict(n=0,min=None,mean=None,p50=None,p95=None,max=None)
 def q(t):
  x=(len(a)-1)*t;i=int(x);return a[i]+(a[min(i+1,len(a)-1)]-a[i])*(x-i)
 return dict(n=len(a),min=min(a),mean=statistics.mean(a),p50=q(.5),p95=q(.95),max=max(a))
manifest=[dict(path=p.relative_to(run).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(run.rglob('*')) if p.is_file()]
(out/'run-original-manifest.json').write_text(json.dumps(manifest,indent=2))
assoc=rows(run/'radar-camera-association.jsonl');det={r['camera_frame']:r for r in rows(run/'detections.jsonl')};runtime=load(run/'result.json')
frame_rows=[];candidate_rows=[];point_rows=[];lead_points=[];all_points=[];cs=Counter();ps=Counter()
for a in assoc:
 f=a['camera_frame'];d=det[f];assert a['radar_frame']==f and a['camera_timestamp_s']==a['radar_timestamp_s']
 assert a['status']=='SUCCESS';actual_indices={c['raw_detection_index'] for c in d['candidates'] if c['confidence']>=.1};assert actual_indices=={c['raw_detection_index'] for c in a['candidates']}
 gt=d['gt'];scored=[(iou(c['bbox_xyxy_px'],gt['bbox']),c) for c in a['candidates']] if gt['bbox'] else []
 best=max(scored,key=lambda x:x[0]) if scored else None
 bestid=best[1]['raw_detection_index'] if best and best[0]>0 else None
 for c in a['candidates']:
  hits=[p for p in a['points'] if c['raw_detection_index'] in p['candidate_indices']]
  unique=sum(p['status']=='UNIQUE' for p in hits);amb=sum(p['status']=='AMBIGUOUS' for p in hits)
  status='ASSOCIATED' if unique else 'AMBIGUOUS' if amb else 'NO_RADAR_EVIDENCE';cs[status]+=1
  candidate_rows.append(dict(frame=f,index=c['raw_detection_index'],confidence=c['confidence'],status=status,point_count=len(hits),unique_points=unique,ambiguous_points=amb,gt_iou=iou(c['bbox_xyxy_px'],gt['bbox']) if gt['bbox'] else None,is_gt_best=c['raw_detection_index']==bestid))
 hits=[p for p in a['points'] if bestid is not None and bestid in p['candidate_indices']]
 eligible=a['radar_velocity_validity']['startup_eligible']
 for p in a['points']:
  ps[p['status']]+=1;all_points.append(p)
  if bestid is not None and bestid in p['candidate_indices']:
   lead_points.append(p)
   point_rows.append(dict(frame=f,timestamp_s=a['camera_timestamp_s'],best_candidate_index=bestid,gt_iou=best[0],radar_detection_index=p['radar_detection_index'],status=p['status'],raw_depth_m=p['raw']['depth_m'],forward_depth_m=p['radar_local_xyz_m'][0],azimuth_rad=p['raw']['azimuth_rad'],altitude_rad=p['raw']['altitude_rad'],raw_radial_velocity_mps=p['raw']['velocity_mps'],startup_velocity_eligible=eligible))
 frame_rows.append(dict(frame=f,timestamp_s=a['camera_timestamp_s'],visible=gt['visibility']=='VISIBLE',camera_candidates=len(a['candidates']),radar_points=len(a['points']),projected_in_image=sum(p['status'] in ('UNIQUE','AMBIGUOUS','UNMATCHED') for p in a['points']),candidates_with_points=sum(any(c['raw_detection_index'] in p['candidate_indices'] for p in a['points']) for c in a['candidates']),gt_best_candidate=bestid,gt_best_iou=best[0] if best else None,gt_best_point_count=len(hits),gt_best_unique_points=sum(p['status']=='UNIQUE' for p in hits),gt_best_ambiguous_points=sum(p['status']=='AMBIGUOUS' for p in hits)))
for name,rs in [('frame-metrics.csv',frame_rows),('candidate-metrics.csv',candidate_rows),('lead-candidate-points.csv',point_rows)]:
 with (out/name).open('w',newline='',encoding='utf-8') as stream:
  if rs:w=csv.DictWriter(stream,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
visible=[r for r in frame_rows if r['visible']];matched=[r for r in visible if r['gt_best_candidate'] is not None];supported=[r for r in matched if r['gt_best_point_count']>0]
server=load(ROOT/'results/m3/m3b4b-20260923-single-lead-01-server/server-observation.json');post=load(run/'independent-post.json')
summary=dict(at=datetime.datetime.now().astimezone().isoformat(),run_id=run.name,checkpoint='85c79796380bb689a85e595e5d1d99f2b9ae2ba9',runtime_status=runtime['status'],actual_runs=1,processed_camera_frames=len(det),same_frame_radar_available=len(assoc),missing_radar_frames=0,camera_candidates_total=sum(r['camera_candidates'] for r in frame_rows),camera_candidates_per_frame=dist(r['camera_candidates'] for r in frame_rows),projected_radar_points_per_frame=dist(r['projected_in_image'] for r in frame_rows),candidate_status=dict(cs),point_status=dict(ps),candidates_with_points_per_frame=dist(r['candidates_with_points'] for r in frame_rows),gt_visible_frames=len(visible),gt_best_positive_iou_frames=len(matched),gt_best_iou=dist(r['gt_best_iou'] for r in matched),gt_best_radar_evidence_frames=len(supported),gt_best_radar_evidence_ratio=len(supported)/len(matched) if matched else None,gt_best_unique_evidence_frames=sum(r['gt_best_unique_points']>0 for r in supported),gt_best_ambiguous_evidence_frames=sum(r['gt_best_ambiguous_points']>0 for r in supported),gt_best_point_count_all_frames=dist(r['gt_best_point_count'] for r in matched),gt_best_point_count_supported_frames=dist(r['gt_best_point_count'] for r in supported),lead_point_status=dict(Counter(p['status'] for p in lead_points)),lead_raw_depth_m=dist(p['raw']['depth_m'] for p in lead_points),lead_forward_depth_m=dist(p['radar_local_xyz_m'][0] for p in lead_points),lead_azimuth_rad=dist(p['raw']['azimuth_rad'] for p in lead_points),lead_altitude_rad=dist(p['raw']['altitude_rad'] for p in lead_points),lead_raw_radial_velocity_mps=dist(p['raw']['velocity_mps'] for p in lead_points),lead_velocity_eligibility=dict(Counter(str(p['startup_velocity_eligible']) for p in point_rows)),temporal_evidence=dict(first=supported[0]['timestamp_s'] if supported else None,last=supported[-1]['timestamp_s'] if supported else None,first_frame=supported[0]['frame'] if supported else None,last_frame=supported[-1]['frame'] if supported else None),diagnostic_iou={str(t):dict(matched_frames=sum(r['gt_best_iou']>=t for r in matched),radar_supported_frames=sum(r['gt_best_iou']>=t for r in supported)) for t in (.3,.5,.7)},original_file_count=len(manifest),original_bytes=sum(r['bytes'] for r in manifest),initial_gap_m=runtime['lead_initial']['bumper_gap_m'],states=runtime['states'],server_exit=server['ExitCode'],post_settings=post['settings'],post_actors=post['actors'])
checks=dict(runtime=all(runtime['checks'].values()) and not runtime['errors'],same_frame=len(assoc)==len(det)>0,repeat_gt_matched_evidence=len(supported)>1,post_actor0=not any(post['actors'].values()),post_async=not post['settings']['synchronous_mode'] and post['settings']['fixed_delta_seconds'] is None and not post['settings']['no_rendering_mode'],server_exit0=server['ExitCode']==0,budget_with_analysis_pending=summary['original_bytes']<209715200)
summary.update(checks=checks,verdict='PASS' if all(checks.values()) else 'FAIL')
(out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False))
# Add actual measured projections to the same five preselected originals.
overlay_folder=out/'association-overlays';overlay_folder.mkdir(exist_ok=False)
byframe={r['camera_frame']:r for r in assoc};overlay_inventory=[]
for entry in load(run/'overlays/inventory.json'):
 frame=entry['frame'];a=byframe.get(frame);d=det.get(frame)
 image=Image.open(run/'overlays'/entry['file']).convert('RGB');draw=ImageDraw.Draw(image)
 if a:
  for c in a['candidates']:draw.rectangle(c['bbox_xyxy_px'],outline='orange',width=1)
  for p in a['points']:
   uv=p['pixel_uv']
   if uv and 0<=uv[0]<1280 and 0<=uv[1]<720:
    color={'UNIQUE':'lime','AMBIGUOUS':'magenta','UNMATCHED':'gray'}.get(p['status'],'gray');x,y=uv
    draw.ellipse((x-2,y-2,x+2,y+2),fill=color)
 if d and d['gt']['bbox']:draw.rectangle(d['gt']['bbox'],outline='cyan',width=2)
 draw.rectangle((0,0,1280,53),fill='black')
 draw.text((10,8),f'B4B frame {frame} | cyan GT; orange candidate >=0.10; background yellow raw >=0.05',fill='white')
 draw.text((10,30),'Radar: lime UNIQUE; magenta AMBIGUOUS; gray UNMATCHED | same-frame, no GT association input',fill='white')
 path=overlay_folder/f'{frame:08d}.png';image.save(path)
 overlay_inventory.append(dict(frame=frame,path=path.relative_to(out).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size))
 if frame==load(run/'overlays/inventory.json')[2]['frame']:
  # Clearly marked image enlargement, no geometry adjustment/reprojection.
  crop=image.crop((540,325,740,465)).resize((1000,700),Image.Resampling.NEAREST)
  ImageDraw.Draw(crop).text((8,8),f'5x pixel enlargement; frame {frame}; same colors',fill='white',stroke_fill='black',stroke_width=1)
  crop.save(overlay_folder/'middle-frame-detail.png')
(out/'overlay-inventory.json').write_text(json.dumps(overlay_inventory,indent=2))
assert all(hashlib.sha256((run/r['path']).read_bytes()).hexdigest()==r['sha256'] for r in manifest)
print(json.dumps(summary,indent=2))
