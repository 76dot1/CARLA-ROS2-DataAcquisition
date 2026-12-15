"""Stage-one saved-candidate diagnostic; never loads a model or simulator."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.types import Point
from autonomy.route import Route
from autonomy.m3_urban_measurement import world_point
from autonomy.m3_urban_points import body_cells,select_candidate
from autonomy.m3_urban_pose_search import search


def main(source,out,extend=None):
    source,out=Path(source),Path(out);out.mkdir(parents=True,exist_ok=False)
    policy_path=Path('config/m3_urban_point_selection.json');policy=json.loads(policy_path.read_text())
    budget=json.loads(Path('config/m3_urban_pose_search.json').read_text())
    oldplan=json.loads((source/'plan.json').read_text());raw=Path(oldplan['source'])
    original_plan=json.loads((raw/'plan.json').read_text());route_path=Path(original_plan['route_file'])
    assert hashlib.sha256(route_path.read_bytes()).hexdigest()==oldplan['route_sha256']
    doc=json.loads(route_path.read_text());route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in doc['route']])
    cells=body_cells(route,policy)
    with (out/'plan.json').open('x') as f:json.dump(dict(policy=policy,budget=budget,prior_plan=oldplan,
        interpretation='WITNESS SEARCH ONLY; all old outer bounds retained; no new selector approval'),f,indent=2)
    rows=[json.loads(s) for s in (source/'replay.jsonl').read_text().splitlines()]
    selected=[r for r in rows if ([r['setup'],r['frame'],r['direction']] in budget['stage1']) != bool(extend)]
    assert len(selected)==(16 if extend else 4)
    records=json.loads((Path(extend)/'records.json').read_text()) if extend else []
    for row in selected:
        ticks=[json.loads(s) for s in (raw/row['setup']/'ticks.jsonl').read_text().splitlines()]
        tick=next(t for t in ticks if t['frame']==row['frame']);ego=tick['sensor_estimate']['ego']
        e=NS(position=Point(**ego['position']),yaw_rad=ego['yaw_rad']);front=world_point(e,(policy['ego_front_m'],0,0))
        # Cache only identical point sets and identical old geometric hypotheses.
        cache={};candidates=[]
        for c in row['candidates']:
            key=json.dumps(dict(points=c['world_points'],measurement=c['measurement']),sort_keys=True)
            reused=key in cache
            if not reused:cache[key]=search(route,c,policy,budget,cells,front_world=front)
            result=cache[key]
            # Evaluation is attached after the sensor-only computation.
            iv=result['numerical_range_m'];ref=row['reference_gap_m']
            candidates.append(dict(index=c['index'],bbox=c['candidate']['bbox_xyxy_px'],
                identity=c['measurement']['identity'],point_ids=[p['id'] for p in c['world_points']],
                original_reason=c['measurement']['reason'],search=result,reused_identical_geometry=reused,
                evaluation=dict(reference_m=ref,inside_sampled_range=iv[0]<=ref<=iv[1] if iv else None,
                    iou=c['evaluation']['iou'],limit='yaw-only approximate GT; finite grid not a coverage guarantee')))
        record=dict(setup=row['setup'],frame=row['frame'],direction=row['direction'],candidates=candidates,
                    old_selection=row['selection'],new_selection='UNRESOLVED_NONCERTIFIED_SEARCH',
                    unique_geometric_computations=len(cache))
        records.append(record)
        with (out/f"{row['setup']}-{row['frame']}-{row['direction']}.json").open('x') as f:json.dump(record,f,indent=2,allow_nan=False)
        print(row['setup'],[(c['index'],c['search']['numerical_range_m'],c['search']['feasible_poses']) for c in candidates],flush=True)
    # Apply the UNCHANGED strict selector only as a numerical what-if. Official
    # measurement eligibility stays false because sampled ranges are not bounds.
    for r in records:
        original=next(row for row in rows if (row['setup'],row['frame'],row['direction'])==(r['setup'],r['frame'],r['direction']))
        hypothetical=copy.deepcopy(original['candidates'])
        for candidate,result in zip(hypothetical,r['candidates']):
            iv=result['search']['numerical_plus_ego_outer_m']
            if iv:
                m=candidate['measurement'];m['gap_interval_m']=iv
                m['valid']=iv[0]>0 and iv[1]-iv[0]<=policy['max_interval_width_m']
                m['reason']='NUMERICAL_WHAT_IF_ONLY' if m['valid'] else 'INTERVAL_TOO_WIDE'
        r['numerical_what_if_selection']=select_candidate(hypothetical)
    table=['|source/candidate|A outer|B common-cell disk diagnostic|C direct sampled range|C width|feasible/evaluated|unvisited lattice|reference|time s|',
           '|---|---|---|---|---|---|---|---|---|']
    def fmt(v):return '/'.join(f'{x:.3f}' for x in v) if v else '-'
    for r in records:
        for c in r['candidates']:
            s=c['search'];iv=s['numerical_range_m']
            table.append(f"|{r['setup']}{r['frame']}/{r['direction']}/{c['index']}|{fmt(s['original_interval_m'])}|{fmt(s['common_cell_disk_range_m'])}|{fmt(iv)}|{iv[1]-iv[0]:.3f}|{s['feasible_poses']}/{s['evaluations']}|{s.get('remaining_grid_known',0)} + continuum/subsets|{c['evaluation']['reference_m']:.3f}|{s['elapsed_s']:.4f}|" if iv else
                         f"|{r['setup']}{r['frame']}/{r['direction']}/{c['index']}|-|-|-|-|0/{s['evaluations']}|continuum/subsets unresolved|{c['evaluation']['reference_m']:.3f}|{s['elapsed_s']:.4f}|")
    (out/'TABLE.md').write_text('\n'.join(table)+'\n',encoding='utf-8')
    with (out/'records.json').open('x') as f:json.dump(records,f,indent=2,allow_nan=False)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('out');p.add_argument('--extend');a=p.parse_args();main(a.source,a.out,a.extend)
