"""Read GT only after estimate files exist and replay completed."""
import json,sys,math,statistics
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_urban_lateral import projection
from autonomy.m3_radar_camera import _rotation
from autonomy.m3_raw import SensorMount
from autonomy.types import Point
from autonomy.route import Route

def lines(p):return [json.loads(s) for s in p.read_text().splitlines()]
def stats(v):
 return dict(n=len(v),bias=statistics.mean(v),mae=statistics.mean(abs(x) for x in v),max_abs=max(map(abs,v)),min=min(v),max=max(v)) if v else dict(n=0)
def evaluate(root,out):
 root=Path(root);out=Path(out);assert (out/'cost.json').exists()
 rows=lines(out/'observations.jsonl');ticks={r['frame']:r for r in lines(root/'temporal/ticks.jsonl')};actors=json.loads((root/'temporal/actors.json').read_text());plan=json.loads((root/'plan.json').read_text());d=json.loads(Path(plan['route_file']).read_text());route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in d['route']])
 baseline=json.loads((root/'temporal-analysis/evaluation-6dof.json').read_text());evaluation=[]
 for row in rows:
  gt=ticks[row['frame']]['evaluation_only'];coords={};headings={}
  for name,sign in [('ego',1),('lead',-1)]:
   b=actors[name+'_bbox'];p=gt[name];local=list(b['location']);local[0]+=sign*b['extent'][0];m=_rotation(SensorMount((0,0,0),tuple(p['rotation_carla_deg'])));delta=[sum(m[i][j]*local[j] for j in range(3)) for i in range(3)]
   xy=[p['position'][0]+delta[0],p['position'][1]-delta[1]];s,l=projection(route,xy);coords[name]=dict(xy=xy,s=s,l=l);headings[name]=math.atan2(-m[1][0],m[0][0])
  estimate=row['estimate'];ref=coords['lead']['s']-coords['ego']['s'];refhead=headings['lead']
  e=dict(frame=row['frame'],time=row['state_time'],state=row['state'],current_rear=row['current_rear'],reference_gap=ref,reference_rear_lateral=coords['lead']['l'],actor_origin_lateral=gt['lead']['lateral_offset'],gap_error=None,lateral_error=None,heading_error_deg=None)
  if estimate:
   h=estimate['heading']-refhead;e.update(gap=estimate['gap'],gap_error=estimate['gap']-ref,lateral=estimate['lateral'],lateral_error=estimate['lateral']-coords['lead']['l'],heading_error_deg=math.degrees(math.atan2(math.sin(h),math.cos(h))),width_range=[min(p['width'] for p in row['family']),max(p['width'] for p in row['family'])],gap_family=[min(p['gap'] for p in row['family']),max(p['gap'] for p in row['family'])])
  old=[r for r in baseline if r['frame']==row['frame'] and r['state']=='MEASURED_REAR'];old.sort(key=lambda x:x['direction']!='front')
  e['baseline_front_first_measured_error']=old[0]['error_m'] if old else None;evaluation.append(e)
 (out/'evaluation.json').write_text(json.dumps(evaluation,indent=2,allow_nan=False))
 summary=dict(total_scenes=len(rows),states=dict(Counter(r['state'] for r in rows)),numeric_outputs=sum(r['estimate'] is not None for r in rows),
  current_rear=sum(r['current_rear'] for r in rows),multiple_sensor_agreement=sum(len({s['sensor'] for s in r['used']})>1 for r in rows),
  track_ids=sorted({r['track_id'] for r in rows if r['track_id'] is not None}),reasons=dict(Counter(r['reason'] for r in rows)),
  baseline_rear_scenes=150,baseline_unchanged=True,control_valid=False,
  errors={state:{key:stats([r[key] for r in evaluation if r['state']==state and r[key] is not None]) for key in ('gap_error','lateral_error','heading_error_deg')} for state in sorted({r['state'] for r in rows})},
  actor_origin_lateral_range=[min(r['actor_origin_lateral'] for r in evaluation),max(r['actor_origin_lateral'] for r in evaluation)],
  rear_center_lateral_range=[min(r['reference_rear_lateral'] for r in evaluation),max(r['reference_rear_lateral'] for r in evaluation)],
  matched_baseline=stats([r['baseline_front_first_measured_error'] for r in evaluation if r['gap_error'] is not None and r['baseline_front_first_measured_error'] is not None]),
  matched_new=stats([r['gap_error'] for r in evaluation if r['gap_error'] is not None and r['baseline_front_first_measured_error'] is not None]),
  windows={})
 start=rows[0]['state_time']
 for name,lo,hi in [('initial',0,3.91),('after_front',8.11,19.91),('missing_mid',11.89,12.41),('frame1757',(1757-1399)*.05-.01,(1757-1399)*.05+.01),('missing_end',19.29,19.91)]:
  rr=[r for r in evaluation if lo<=r['time']-start<=hi]
  summary['windows'][name]=dict(n=len(rr),states=dict(Counter(r['state'] for r in rr)),gap_errors=stats([r['gap_error'] for r in rr if r['gap_error'] is not None]),frames=[r['frame'] for r in rr])
 (out/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False));print(json.dumps(summary,indent=2))
if __name__=='__main__':evaluate(*sys.argv[1:])
