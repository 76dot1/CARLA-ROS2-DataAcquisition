"""Saved detector/point replay only. No inference, CARLA imports or RPC."""
import argparse
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.types import Point
from autonomy.route import Route
from autonomy.m3_urban_measurement import world_point,unique_projection
from autonomy.m3_urban_points import body_cells,measure_points,select_candidate
from analyze_m3_urban_static import surface
from analyze_m3_urban_static import config,IDENTITY
from autonomy.m3_raw import RadarDetection
from autonomy.m3_radar_camera import polar_to_local,radar_to_camera


def write_json(path,value):
    with Path(path).open('x',encoding='utf-8') as f:
        json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def reference_gap(route,tick,actors):
    """Evaluation ONLY: projected rear bumper center - ego front center.

    Actual stored yaw/position and actor bbox, not nominal setup gap. Missing
    pitch/roll means approximate reference, with no claimed error bound.
    """
    gt=tick['evaluation_only']
    values={}
    for name,sign in [('ego',1),('lead',-1)]:
        pose=gt[name];box=actors[name+'_bbox']
        e=NS(position=Point(*pose['position']),yaw_rad=pose['yaw_rad'])
        point=world_point(e,(box['location'][0]+sign*box['extent'][0],box['location'][1],box['location'][2]))
        values[name]=unique_projection(route,point)[0]
    return values['lead']-values['ego']


def replay(root,out,policy_path):
    root,out=Path(root),Path(out);out.mkdir(parents=True,exist_ok=False)
    policy=json.loads(Path(policy_path).read_text());plan=json.loads((root/'plan.json').read_text())
    rp=Path(plan['route_file']);route_sha=hashlib.sha256(rp.read_bytes()).hexdigest()
    doc=json.loads(rp.read_text());route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in doc['route']]);cells=body_cells(route,policy)
    rows=[json.loads(s) for s in (root/'analysis/samples.jsonl').read_text().splitlines()]
    chosen=[r for r in rows if r.get('phase')=='OBSERVATION'];startup=[r for r in rows if r.get('phase')!='OBSERVATION']
    assert len(chosen)==20 and len(startup)==10
    write_json(out/'plan.json',dict(policy=policy,route_sha256=route_sha,
        source=str(root),source_detector_sha256=hashlib.sha256((root/'analysis/samples.jsonl').read_bytes()).hexdigest(),
        fixed_samples=[{k:r[k] for k in ('setup','direction','frame','time')} for r in chosen],
        startup_excluded=[{k:r[k] for k in ('setup','direction','frame')} for r in startup],
        frames=10,images=20,setups=5,actual=0,inference=0))
    results=[]
    for row in chosen:
        folder=root/row['setup'];actors=json.loads((folder/'actors.json').read_text())
        ticks={t['frame']:t for t in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines())};tick=ticks[row['frame']]
        ego=tick['sensor_estimate']['ego'];e=NS(position=Point(**ego['position']),yaw_rad=ego['yaw_rad'])
        sensor_cfg=json.loads((folder/'sensor-configs.json').read_text())[row['direction']]
        cam,rad=sensor_cfg
        rad_config=config(rad)
        radar_rows=[p for p in map(json.loads,(folder/row['direction']/'packets.jsonl').read_text().splitlines())
                    if p['kind']=='radar' and p['stamp']['frame']==row['frame']]
        assert len(radar_rows)==1
        packet=radar_rows[0]
        assert packet['stamp']['timestamp_s']==row['time']
        stamp=ego['stamp'];origin=row['detector']['origin'];cstamp=origin['stamp']
        identity=dict(coordinate_frame='project_world_y_left',route_sha256=route_sha,
            sensor_id=rad['sensor_id'],camera_id=cam['sensor_id'],setup=row['setup'],direction=row['direction'],
            source=stamp['source'],frame=stamp['frame'],time=stamp['timestamp_s'],
            camera_frame=cstamp['frame'],camera_time=cstamp['timestamp_s'],
            valid=stamp['valid'] and cstamp['valid'] and row['radar_same_frame'] and origin['sensor_id']==cam['sensor_id'])
        # Completeness check: every saved eligible detector candidate has support.
        eligible=[c for c in row['detector']['candidates'] if c['category']=='VEHICLE' and c['confidence']>=.10 and c['valid']]
        assert {c['raw_detection_index'] for c in eligible}=={c['candidate']['raw_detection_index'] for c in row['candidates']}
        evaluated=[]
        for candidate in row['candidates']:
            points=[]
            for p in candidate['support']:
                assert p['raw']==packet['detections'][p['index']]
                rebuilt=radar_to_camera(polar_to_local(RadarDetection(**p['raw'])),rad_config.mounting,IDENTITY)
                assert all(abs(a-b)<1e-10 for a,b in zip(rebuilt,p['ego_point'])), 'SENSOR_EXTRINSIC_MISMATCH'
                w=world_point(e,p['ego_point']);points.append(dict(id=p['index'],world=[w.x_m,w.y_m,w.z_m]))
            baseline=surface([p['ego_point'] for p in candidate['support']],ego,route,plan['body_prior'])
            assert baseline==candidate['measurement'], 'BASELINE_CHANGED'
            measurement=measure_points(route,points,world_point(e,(policy['ego_front_m'],0,0)),identity,policy,cells)
            inside={p['point_id'] for p in measurement['projections'] if p['reason'] is None}
            corridor_only=surface([p['ego_point'] for p in candidate['support'] if p['index'] in inside],ego,route,plan['body_prior'])
            evaluated.append(dict(index=candidate['candidate']['raw_detection_index'],candidate=candidate['candidate'],
                baseline=baseline,corridor_only=corridor_only,world_points=points,measurement=measurement))
        selection=select_candidate(evaluated)
        # Add evaluation after sensor-only calculations AND selection are fixed.
        ref=reference_gap(route,tick,actors)
        for c,original in zip(evaluated,row['candidates']):
            interval=c['measurement']['gap_interval_m']
            c['evaluation']=dict(iou=original['evaluation_iou'],reference_gap_m=ref,
                contains_reference=interval[0]<=ref<=interval[1] if interval else None,
                lower_exceeds_reference=interval[0]>ref if interval else None,
                lower_conservatism_m=ref-interval[0] if interval else None)
        gtbest=max(evaluated,key=lambda c:c['evaluation']['iou'] or 0,default=None)
        selected=next((c for c in evaluated if c['index']==selection['candidate']),None)
        results.append(dict(setup=row['setup'],direction=row['direction'],frame=row['frame'],time=row['time'],
            selection=selection,candidates=evaluated,reference_gap_m=ref,evaluator_best_index=gtbest['index'] if gtbest else None,
            selected_evaluation=selected['evaluation'] if selected else None))
    with (out/'replay.jsonl').open('x',encoding='utf-8') as f:
        for r in results:f.write(json.dumps(r,allow_nan=False)+'\n')
    counts=Counter(r['selection']['status'] for r in results)
    measurements=[c for r in results for c in r['candidates']]
    intervals=[c for c in measurements if c['measurement']['gap_interval_m']]
    summary=dict(samples=20,independent_setups=5,same_frame_scenes=10,selection_counts=counts,
        eligible_candidates=len(measurements),measurement_reasons=Counter(c['measurement']['reason'] for c in measurements),
        valid_intervals=sum(c['measurement']['valid'] for c in measurements),
        computed_outer_intervals=len(intervals),
        outer_interval_reference_contains=sum(c['evaluation']['contains_reference'] for c in intervals),
        outer_interval_lower_exceeds=sum(c['evaluation']['lower_exceeds_reference'] for c in intervals),
        outer_width_range_m=[min(c['measurement']['interval_width_m'] for c in intervals),max(c['measurement']['interval_width_m'] for c in intervals)] if intervals else None,
        lower_conservatism_range_m=[min(c['evaluation']['lower_conservatism_m'] for c in intervals),max(c['evaluation']['lower_conservatism_m'] for c in intervals)] if intervals else None,
        baseline_reasons=Counter(c['baseline']['reason'] for c in measurements),
        corridor_only_reasons=Counter(c['corridor_only']['reason'] for c in measurements),
        valid_reference_misses=[(r['setup'],r['direction'],r['frame'],c['index']) for r in results for c in r['candidates'] if c['measurement']['valid'] and not c['evaluation']['contains_reference']],
        selected_reference_misses=[(r['setup'],r['direction'],r['frame']) for r in results if r['selected_evaluation'] and not r['selected_evaluation']['contains_reference']],
        actual=0,inference=0,reference_limit='yaw/position bbox-center projection; pitch/roll error NOT_QUANTIFIED')
    write_json(out/'summary.json',summary)
    with (out/'all-candidates.csv').open('x',encoding='utf-8',newline='') as f:
        writer=csv.writer(f);writer.writerow(['setup','frame','direction','candidate','selection','raw_support','adopted_support','removed_ids_and_reasons','baseline_reason','baseline_interval','surface','interval','width','reference','contains','new_valid','new_reason'])
        for r in results:
            for c in r['candidates']:
                m=c['measurement'];writer.writerow([r['setup'],r['frame'],r['direction'],c['index'],r['selection']['status'],m['raw_support'],len(m['adopted_ids']),json.dumps(m['rejected']),c['baseline']['reason'],c['baseline'].get('conditional_rear_interval_m'),m['surface_clearance_m'],m['gap_interval_m'],m.get('interval_width_m'),r['reference_gap_m'],c['evaluation']['contains_reference'],m['valid'],m['reason']])
    table=['|setup/frame/direction|sensor-only selection|GT-best diagnostic only|support raw→adopted|baseline|new reason|interval m|reference / contains|',
           '|---|---|---|---|---|---|---|---|']
    for r in results:
        best=next((c for c in r['candidates'] if c['index']==r['evaluator_best_index']),None)
        m=best['measurement'] if best else {};iv=m.get('gap_interval_m')
        table.append(f"|{r['setup']}/{r['frame']}/{r['direction']}|{r['selection']['status']}:{r['selection']['candidate']}|{r['evaluator_best_index']}|{m.get('raw_support',0)}→{len(m.get('adopted_ids',[]))}|{best['baseline']['reason'] if best else '-'}|{m.get('reason')}|{[round(v,3) for v in iv] if iv else '-'}|{r['reference_gap_m']:.3f} / {best['evaluation']['contains_reference'] if best else '-'}|")
    (out/'TABLE.md').write_text('\n'.join(table)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('out');p.add_argument('--policy',default='config/m3_urban_point_selection.json');a=p.parse_args();replay(a.root,a.out,a.policy)
