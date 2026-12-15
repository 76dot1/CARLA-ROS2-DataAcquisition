"""Evaluator-only ORACLE_WIDTH_DIAGNOSTIC. Never imported by runtime.

Reconstruct exactly the already-selected current surface; change only width.
No fitting, tracking replay, inference, image segmentation, or GT selection.
"""
import copy,json,math,sys,time
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_urban_lateral import axes,projection
from autonomy.m3_radar_camera import _rotation
from autonomy.m3_raw import SensorMount
from autonomy.route import Route
from autonomy.types import Point
from evaluate_m3_urban_lateral import stats

def selected_surface(groups,state):
 if not state['current_rear']:return None
 # Match stored chosen identities before reconstructing the existing priority.
 allowed={(s['sensor'],s['candidate'],s['model']) for s in state['used']}
 chosen=[o for g in groups for o in g if (o['identity']['sensor_id'],o['candidate'],o['model']) in allowed]
 if not chosen:raise ValueError('STORED_SELECTION_MISSING')
 p=copy.deepcopy(min(chosen,key=lambda x:(-(int(x['rear'])+int(x['side'])),x['score'])))
 if not p['side']:
  donor=next((o for o in chosen if o['side']),None)
  if donor:
   v=axes(p['heading'])[1];dv=axes(donor['heading'])[1];anchor=np.array(donor['anchor'])
   p.update(side=True,b=float(v@anchor)+donor['b']-float(dv@anchor),sign=donor['sign'])
 if not p['rear'] or not p['side']:return None
 return p

def center_with_width(surface,width):
 if not surface['rear'] or not surface['side']:raise ValueError('CURRENT_TWO_FACES_REQUIRED')
 if not math.isfinite(width) or width<=0:raise ValueError('INVALID_EVALUATION_WIDTH')
 u,v=axes(surface['heading'])
 return u*surface['a']+v*(surface['b']-surface['sign']*width/2)

def lines(p):return [json.loads(x) for x in p.read_text().splitlines()]
def run(root,baseline,destination):
 root,baseline,out=map(Path,(root,baseline,destination));out.mkdir(parents=True,exist_ok=False)
 states=lines(baseline/'observations.jsonl');inputs={r['frame']:r for r in lines(baseline/'surface-inputs.jsonl')}
 ev={r['frame']:r for r in json.loads((baseline/'evaluation.json').read_text())}
 plan=json.loads((root/'plan.json').read_text());doc=json.loads(Path(plan['route_file']).read_text());route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in doc['route']])
 actors=json.loads((root/'temporal/actors.json').read_text());width=2*actors['lead_bbox']['extent'][1]
 ticks={r['frame']:r for r in lines(root/'temporal/ticks.jsonl')};fronts={r['frame']:r['front_s'] for r in lines(root/'temporal-analysis/baseline.jsonl')}
 rows=[];compute=0;io=0
 for state in states:
  start=time.perf_counter();frame=state['frame'];p=selected_surface(inputs[frame]['groups'],state)
  r=dict(frame=frame,state=state['state'],status='NOT_EVALUATED_CURRENT_TWO_FACES_MISSING',control_valid=False,diagnostic='ORACLE_WIDTH_DIAGNOSTIC',gt_width_used=False)
  if p is not None and state['estimate'] is not None:
   old=state['estimate'];reconstructed=center_with_width(p,old['width'])
   if np.linalg.norm(reconstructed-old['xy'])>1e-7 or abs(p['heading']-old['heading'])>1e-9:raise ValueError('FIXED_SELECTED_SURFACE_RECONSTRUCTION_MISMATCH')
   xy=center_with_width(p,width);s,l=projection(route,xy);e=ev[frame]
   pose=ticks[frame]['evaluation_only']['lead'];box=actors['lead_bbox'];local=np.array(box['location']);local[0]-=box['extent'][0]
   m=np.array(_rotation(SensorMount((0,0,0),tuple(pose['rotation_carla_deg']))));delta=m@local
   truth=np.array([pose['position'][0]+delta[0],pose['position'][1]-delta[1]])
   u,v=axes(p['heading']);r.update(status='EVALUATED',gt_width_used=True,oracle_width_m=width,original_width_m=old['width'],
    selected=dict(sensor=p['identity']['sensor_id'],candidate=p['candidate'],model=p['model'],point_ids=p['point_ids'],heading=p['heading'],a=p['a'],b=p['b'],sign=p['sign']),
    original_xy=old['xy'],oracle_xy=xy.tolist(),reference_rear_xy=truth.tolist(),original_gap_error=e['gap_error'],oracle_gap_error=s-fronts[frame]-e['reference_gap'],
    original_lateral_error=e['lateral_error'],oracle_lateral_error=l-e['reference_rear_lateral'],heading_error_deg_unchanged=e['heading_error_deg'],
    oracle_gap=s-fronts[frame],oracle_lateral=l,
    residual_at_true_rear_plane=float(u@truth-p['a']),residual_at_true_side_plane=float(v@truth+p['sign']*width/2-p['b']))
  compute+=time.perf_counter()-start;rows.append(r)
 start=time.perf_counter();(out/'records.json').write_text(json.dumps(rows,indent=2,allow_nan=False));io+=time.perf_counter()-start
 evaluated=[r for r in rows if r['status']=='EVALUATED'];summary=dict(diagnostic='ORACLE_WIDTH_DIAGNOSTIC',gt_input='EVALUATOR_WIDTH_AND_REFERENCE_ONLY; sensor-only baseline unchanged',
  total=len(rows),evaluated=len(evaluated),not_evaluated=len(rows)-len(evaluated),oracle_width_m=width,metrics={},cases=[r for r in rows if r['frame'] in (1513,1757)],
  automatic_image_observation='NOT_RUN_PENDING_DIAGNOSTIC_DECISION',compute_s=compute,records_write_s=io)
 for key in ('gap','lateral'):
  before=[r['original_'+key+'_error'] for r in evaluated];after=[r['oracle_'+key+'_error'] for r in evaluated]
  summary['metrics'][key]=dict(baseline=stats(before),oracle=stats(after),improved=sum(abs(b)<abs(a)-1e-9 for a,b in zip(before,after)),worsened=sum(abs(b)>abs(a)+1e-9 for a,b in zip(before,after)),unchanged=sum(abs(abs(b)-abs(a))<=1e-9 for a,b in zip(before,after)))
 (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False));print(json.dumps(summary,indent=2))
if __name__=='__main__':run(*sys.argv[1:])
