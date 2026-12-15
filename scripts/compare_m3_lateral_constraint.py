"""Same selected surface, centered versus free geometry only; no track rerun."""
import sys,json,copy
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_urban_lateral import axes
from autonomy.m3_urban_surface import route_rear
from autonomy.route import Route
from autonomy.types import Point
from evaluate_m3_urban_lateral import stats
root=Path(sys.argv[1]);out=Path(sys.argv[2]);read=lambda p:[json.loads(l) for l in p.read_text().splitlines()]
plan=json.loads((root/'plan.json').read_text());d=json.loads(Path(plan['route_file']).read_text());route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in d['route']])
inputs={r['frame']:r for r in read(out/'surface-inputs.jsonl')};base={r['frame']:r for r in read(root/'temporal-analysis/baseline.jsonl')};evaluation={r['frame']:r for r in json.loads((out/'evaluation.json').read_text())};rows=[]
for state in read(out/'observations.jsonl'):
 if not state['current_rear']:continue
 groups=inputs[state['frame']]['groups'];chosen=[min(g,key=lambda x:(-(int(x['rear'])+int(x['side'])),x['score'])) for g in groups if g]
 p=copy.deepcopy(min(chosen,key=lambda x:(-(int(x['rear'])+int(x['side'])),x['score'])))
 if not p['side']:
  donor=next((o for o in chosen if o['side']),None)
  if donor:
   v=axes(p['heading'])[1];dv=axes(donor['heading'])[1];anchor=np.array(donor['anchor']);p.update(side=True,b=float(v@anchor)+donor['b']-float(dv@anchor),sign=donor['sign'])
 center,reason=route_rear(route,p['heading'],p['a'],p['b'],p['sign'],np.array(p['anchor']))
 gap=None;width=None
 if center:
  width=2*p['sign']*(p['b']-float(np.array(center['world_xy_m'])@axes(p['heading'])[1])) if p['side'] else None
  if width is not None and not 0<width<=2.2:reason='SIDE_ROUTE_WIDTH_ASSUMPTION_CONFLICT'
  else:gap=center['route_s_m']-base[state['frame']]['front_s']
 e=evaluation[state['frame']];rows.append(dict(frame=state['frame'],centered_gap=gap,centered_reason=reason,centered_width=width,free_gap=state['estimate']['gap'],reference=e['reference_gap'],centered_error=gap-e['reference_gap'] if gap is not None else None,free_error=e['gap_error']))
(out/'constraint-comparison.json').write_text(json.dumps(rows,indent=2))
paired=[r for r in rows if r['centered_error'] is not None]
s=dict(rear_updates=len(rows),centered_available=len(paired),same_surface_centered=stats([r['centered_error'] for r in paired]),same_surface_free=stats([r['free_error'] for r in paired]),note='same current surface selection only; does not compare motion models or redo whole replay')
(out/'constraint-summary.json').write_text(json.dumps(s,indent=2));print(json.dumps(s,indent=2))
