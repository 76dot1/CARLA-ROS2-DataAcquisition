from pathlib import Path
import json,csv,sys,math,hashlib
from collections import Counter
sys.path[:0]=['src','scripts']
from autonomy.m3_gap import QUANTILES,estimate_gap,longitudinal_clearances
from autonomy.m3_raw import SensorMount
from autonomy.m3_single_lead import iou
from analyze_m3_gap import errors,distribution,gt_longitudinal_gap
run=Path('results/m3/m3b4d-20260923-single-lead-gap-02');out=Path('results/m3/m3b4d-corrected-20260923/analysis');out.mkdir(exist_ok=False)
j=lambda n:json.loads((run/n).read_text());lines=lambda n:[json.loads(x) for x in (run/n).read_text().splitlines()]
gt={x['frame']:x for x in j('gt-projection.json')};associations=lines('radar-camera-association.jsonl');detections=lines('detections.jsonl');result=j('result.json')
assert len(associations)==len(detections)>0
config=j('front/config.json');radar=next(x for x in config['sensors'] if x['kind']=='radar');mount=SensorMount(tuple(radar['mounting']['translation_m']),tuple(radar['mounting']['rotation_deg']))
rows=[];points=[];checks=[];frames=[]
for a in associations:
 f=a['camera_frame'];g=gt[f];assert f==a['radar_frame']==g['frame'] and a['camera_timestamp_s']==a['radar_timestamp_s']==g['timestamp_s']
 # CARLA get_forward_vector components are float32. Original GT used them directly.
 # Report both computations; normalization-only difference is bounded from ||u||.
 norm=math.sqrt(sum(x*x for x in g['ego_forward']));normalized=gt_longitudinal_gap(g['ego_world_corners'],g['lead_world_corners'],g['ego_forward'])
 canonical=g['longitudinal_gt_gap_m'];expected=normalized*norm
 assert math.isclose(expected,canonical,rel_tol=0,abs_tol=1e-9)
 checks.append(dict(frame=f,canonical_gt_m=canonical,normalized_gt_m=normalized,forward_norm=norm,difference_m=normalized-canonical))
 best=max(a['candidates'],key=lambda c:iou(c['bbox_xyxy_px'],g['bbox'])) if a['candidates'] and g['bbox'] else None
 best_iou=iou(best['bbox_xyxy_px'],g['bbox']) if best else 0
 hits=[p for p in a['points'] if best and best_iou>0 and best['raw_detection_index'] in p['candidate_indices']]
 clearance=longitudinal_clearances([p['radar_local_xyz_m'] for p in hits],mount,config['bounding_box_corners'])
 frames.append(dict(frame=f,timestamp_s=g['timestamp_s'],gt_gap_m=canonical,ego_gt_speed_mps=g['ego_gt_speed_mps'],lead_gt_speed_mps=g['lead_gt_speed_mps'],best_iou=best_iou,support=len(hits),unique=sum(p['status']=='UNIQUE' for p in hits)))
 for p,c in zip(hits,clearance):points.append(dict(frame=f,clearance_m=c,membership=p['status'],raw_depth_m=p['raw']['depth_m'],raw_radial_velocity_mps=p['raw']['velocity_mps'],velocity_eligibility=a['radar_velocity_validity']))
 for name in QUANTILES:
  e=estimate_gap([p['radar_local_xyz_m'] for p in hits],mount,config['bounding_box_corners'],estimator=name,camera_frame=f,radar_frame=a['radar_frame'],ambiguity_present=any(p['status']=='AMBIGUOUS' for p in hits))
  error=e.gap_m-canonical if e.gap_valid else None
  rows.append(dict(frame=f,timestamp_s=g['timestamp_s'],estimator=name,gap_valid=e.gap_valid,gap_m=e.gap_m,gt_gap_m=canonical,error_m=error,abs_error_m=abs(error) if error is not None else None,support=len(hits),ambiguity_present=e.ambiguity_present))
comparisons=[]
for name in QUANTILES:
 seq=[x for x in rows if x['estimator']==name and x['gap_valid']]
 jumps=[dict(from_frame=a['frame'],to_frame=b['frame'],estimated_change_m=abs(b['gap_m']-a['gap_m']),gt_change_m=abs(b['gt_gap_m']-a['gt_gap_m']),error_change_m=abs(b['error_m']-a['error_m'])) for a,b in zip(seq,seq[1:])]
 bins=[]
 for lo,hi in [(0,20),(20,25),(25,30),(30,None)]:
  subset=[x for x in seq if lo<=x['gt_gap_m'] and (hi is None or x['gt_gap_m']<hi)]
  if subset:bins.append(dict(lower_m=lo,upper_m=hi,**errors([(x['gap_m'],x['gt_gap_m']) for x in subset])))
 comparisons.append(dict(estimator=name,valid_frames=len(seq),**errors([(x['gap_m'],x['gt_gap_m']) for x in seq]),distance_bins=bins,jump=distribution([x['estimated_change_m'] for x in jumps]),error_jump=distribution([x['error_change_m'] for x in jumps]),largest_changes=sorted(jumps,key=lambda x:x['estimated_change_m'],reverse=True)[:3]))
start=result['run']['shadow_start'];window_gt=[g for g in gt.values() if start['frame']<=g['frame']<=result['run'].get('shadow_end',{'frame':max(gt)})['frame']]
summary=dict(verdict='PENDING_SERVER_AND_FINAL_REVIEW',runtime=result['run']['status'],reason=result['run'].get('abort_reason'),partial_only=result['run']['status']!='COMPLETED_WINDOW',processed_frames=len(frames),same_frame_gt=len(frames),same_frame_association=len(associations),initial_setup_gap_m=j('lead-initial.json')['bumper_gap_m'],observation_first_gap_m=window_gt[0]['longitudinal_gt_gap_m'],observation_last_gap_m=window_gt[-1]['longitudinal_gt_gap_m'],observation_duration_s=window_gt[-1]['timestamp_s']-window_gt[0]['timestamp_s'],ego_speed=distribution([g['ego_gt_speed_mps'] for g in window_gt]),lead_speed=distribution([g['lead_gt_speed_mps'] for g in window_gt]),gt_gap=distribution([g['longitudinal_gt_gap_m'] for g in window_gt]),comparisons=comparisons,point_count=len(points),point_count_per_frame=distribution([f['support'] for f in frames]),point_membership=dict(Counter(p['membership'] for p in points)),raw_radial_velocity=distribution([p['raw_radial_velocity_mps'] for p in points]),velocity_eligibility_examples=[points[0]['velocity_eligibility'],points[-1]['velocity_eligibility']],gt_numeric_normalization_max_difference_m=max(abs(c['difference_m']) for c in checks),recommended_temporary_estimator=None,selection_status='AWAITING_REVIEW_OF_COMPLETED_DATA',actual_attempts=1)
for name,records in [('frames.csv',frames),('estimator-errors.csv',rows),('associated-points.csv',points),('gt-normalization-check.csv',checks),('gt-time-series.csv',[dict(frame=g['frame'],timestamp_s=g['timestamp_s'],ego_speed=g['ego_gt_speed_mps'],lead_speed=g['lead_gt_speed_mps'],gt_gap_m=g['longitudinal_gt_gap_m']) for g in window_gt])]:
 with (out/name).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
(out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
print(json.dumps(summary,indent=2))
