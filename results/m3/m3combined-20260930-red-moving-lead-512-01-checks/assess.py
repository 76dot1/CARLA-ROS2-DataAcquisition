from pathlib import Path
import json,math,statistics,hashlib,collections,sys
from types import SimpleNamespace as NS
sys.path.insert(0,'src')
from autonomy.m3_radar_camera import _rotation
from autonomy.m3_single_lead import project_bbox,iou
C=Path(__file__).parent;R=C.parent/'m3combined-20260930-red-moving-lead-512-01'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
r=read(R/'result.json');rows=[json.loads(x) for x in (R/'control.jsonl').read_text().splitlines()];by={x['frame']:x for x in rows};lead=read(R/'sensor-lead-observations.json');d=read(R/'detector-shutdown.json');cfg=read(R/'front/config.json');camera=next(x['config'] for x in cfg['sensors'] if x['config']['sensor_type']=='sensor.camera.rgb');mount=NS(**camera['mounting'])
def stats(xs):
 s=sorted(xs)
 if not s:return None
 def p(q):
  k=(len(s)-1)*q;i=int(k);return s[i]+(s[min(i+1,len(s)-1)]-s[i])*(k-i)
 return dict(n=len(s),min=min(s),max=max(s),mean=statistics.mean(s),p50=p(.5),p95=p(.95))
def errors(xs):
 return dict(n=len(xs),bias=statistics.mean(xs),mae=statistics.mean(abs(x) for x in xs),rmse=(statistics.mean(x*x for x in xs))**.5,p95_abs=stats([abs(x) for x in xs])['p95'],max_abs=max(abs(x) for x in xs))
comparisons=[]
for x in lead:
 f=x['camera_frame']
 if f not in by:continue
 row=by[f];assert abs(row['time']-x['timestamp_s'])<1e-9 and x['radar_frame']==f
 g=row['evaluator_only'];e=g['ego_transform'];re=_rotation(NS(rotation_deg=e['rotation_deg']));rc=_rotation(mount);rot=[[sum(re[i][k]*rc[k][j] for k in range(3)) for j in range(3)] for i in range(3)];pos=[e['location_m'][i]+sum(re[i][j]*mount.translation_m[j] for j in range(3)) for i in range(3)];inv=[[rot[j][i] for j in range(3)]+[-sum(rot[j][i]*pos[j] for j in range(3))] for i in range(3)]+[[0,0,0,1]]
 gt=project_bbox(g['lead_world_corners'],inv,1280,720,90.);o=x['observation']
 comparisons.append(dict(frame=f,timestamp=x['timestamp_s'],candidate=x['candidate_index'],bbox=x['bbox'],gt_bbox=gt['bbox'],iou=iou(x['bbox'],gt['bbox']),confidence=x['diagnostics']['confidence'],support=x['diagnostics']['supporting_point_count'],gap=o['gap_m'],gt_gap=g['longitudinal_gt_gap_m'],gap_error=o['gap_m']-g['longitudinal_gt_gap_m'],relative_speed=o['relative_speed_mps'],gt_relative_speed=g['gt_longitudinal_relative_speed_mps'],relative_speed_error=o['relative_speed_mps']-g['gt_longitudinal_relative_speed_mps']))
(C/'same-source-evaluation.json').write_text(json.dumps(comparisons,indent=2))
qualified=[x for x in r['deceleration_segments'] if x['qualified']]
stop_rows=[x for x in rows if x['normal_red_stop']];first_stop=stop_rows[0]
starts=[]
for i,x in enumerate(rows):
 if x['control_mode']=='NORMAL' and x['ego']['speed_mps']<=.2 and x['evaluator_only']['ego_gt_speed_mps']<=.2 and x['normal_red_stop']:starts.append(x)
assessment=dict(status='LIMITED ACTUAL PASS',run_id=R.name,actual_runs=1,model=r['model'],commands={k:r[k] for k in ['command_call_attempts','command_call_returns','completed_control_cycles','safety_cycle_calls']},modes=dict(collections.Counter(x['control_mode'] for x in rows)),phase_edges=r['phase_edges'],elapsed_s=r['elapsed_s'],qualified_deceleration=qualified,dominant_moving_cycles=r['dominant_moving_cycles'],first_normal_stop_start=dict(frame=first_stop['frame'],time=first_stop['time'],margin=first_stop['ego_line_margin_m']),first_red_hold_event=next(x for x in r['events'] if x['name']=='RED_HOLD'),normal_stop_hold_s=rows[-1]['time']-first_stop['time'],final_both_stop_hold_s=rows[-1]['time']-r['phase_edges'][-1]['consume_time'],lead_age=stats([x['lead_age_s'] for x in rows if x['lead_age_s'] is not None]),signal_age=stats([x['source_age_s'] for x in rows if x['source_age_s'] is not None]),freshness_errors=[x['frame'] for x in rows if x.get('lead_error') or x.get('abort')],gap=stats([x['evaluator_only']['longitudinal_gt_gap_m'] for x in rows]),final_gt_gap=rows[-1]['evaluator_only']['longitudinal_gt_gap_m'],ego_line_margin=stats([x['ego_line_margin_m'] for x in rows]),ego_endpoint_remaining=stats([x['endpoint_remaining_m'] for x in rows]),lead_min_xodr_s= min(x['evaluator_only']['lead_body_audit']['min_s'] for x in rows),lead_max_front_m=max(x['evaluator_only']['lead_body_audit']['front_m'] for x in rows),support=stats([x['diagnostics']['supporting_point_count'] for x in lead]),observations=len(lead),exists=sum(x['observation']['exists'] for x in lead),same_source_evaluation_n=len(comparisons),gt_bbox_method='evaluation-only rigid camera mount from same-frame ego transform + stored GT lead vertices; geometric bbox, not occlusion truth',iou=stats([x['iou'] for x in comparisons]),iou_counts={str(t):sum(x['iou']>=t for x in comparisons) for t in [.3,.5,.7]},gap_error=errors([x['gap_error'] for x in comparisons]),relative_speed_error=errors([x['relative_speed_error'] for x in comparisons]),worst_gap=max(comparisons,key=lambda x:abs(x['gap_error'])),worst_iou=min(comparisons,key=lambda x:x['iou']),max_adjacent_gap=max(abs(a['gap']-b['gap']) for a,b in zip(comparisons,comparisons[1:])),detector=d,callbacks=r['callbacks'],loss_evidence=r['lead_loss_evidence'],cleanup=r['cleanup'],restoration=r['restoration'],post=read(R/'post.json'),server=read(C.parent/(R.name+'-server')/'server-observation.json'),server_close=read(C/'server-close.json'),raw_bytes=sum(p.stat().st_size for p in R.rglob('*') if p.is_file()))
assert r['status']=='PASS_PENDING_SERVER_EXIT' and assessment['server']['ExitCode']==0 and not assessment['server_close']['ports']
assert all(r[k] for k in ['lead_crossed_on_green','red_stop','signal_dominant_moving','normal_final_stop']) and r['cleanup']['ok'] and r['restoration']['ok']
manifest=read(C/'source-manifest.json');assessment['source_changes']=[p for p,h in manifest.items() if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=h]
# Separate initialization absence from meaningful freshness violations, and
# count only continuous normal stops (the first low-speed sample can rebound).
assessment['startup_missing_lead_frames']=[x['frame'] for x in rows if x.get('lead_error')=='MISSING_LEAD_OBSERVATION' and x['control_mode']=='STARTUP']
assessment['freshness_errors']=[x['frame'] for x in rows if (x.get('lead_error') and x['lead_error']!='MISSING_LEAD_OBSERVATION') or x.get('abort')]
segments=[];active=[]
for row in rows:
 if row['normal_red_stop']:active.append(row)
 elif active:segments.append(active);active=[]
if active:segments.append(active)
assessment['normal_stop_segments']=[dict(start_frame=z[0]['frame'],end_frame=z[-1]['frame'],start_time=z[0]['time'],end_time=z[-1]['time'],duration_s=z[-1]['time']-z[0]['time'],samples=len(z)) for z in segments]
assessment['normal_stop_hold_s']=assessment['normal_stop_segments'][-1]['duration_s']
assessment['first_normal_stop_start']=assessment['normal_stop_segments'][-1]
assessment['final_speed']=dict(sensor=rows[-1]['ego']['speed_mps'],gt=rows[-1]['evaluator_only']['ego_gt_speed_mps'])
assessment['normal_approach_m']=rows[-1]['progress_m']-next(x for x in rows if x['control_mode']=='NORMAL')['progress_m']
(C/'assessment.json').write_text(json.dumps(assessment,indent=2,ensure_ascii=False),encoding='utf8')
print(json.dumps({k:v for k,v in assessment.items() if k not in ['detector','model','cleanup','restoration','post','server','qualified_deceleration']},indent=2))
