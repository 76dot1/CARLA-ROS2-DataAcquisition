"""Raw-polar surface replay, core gate before any extension. No inference/RPC."""
import json,sys,time,hashlib,argparse
from pathlib import Path
from types import SimpleNamespace as NS
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.m3_urban_surface import rebuild,fit,POLICY
from autonomy.m3_urban_measurement import world_point,unique_projection
from autonomy.route import Route
from autonomy.types import Point
from analyze_m3_urban_static import config
from replay_m3_urban_points import reference_gap,write_json

ROOT=Path('results/m3/m3urban-20261001-split-static-02')
CORE={('straight',6037,'front'),('middle',7855,'left')}

def run(extend=False):
    out=Path('results/m3/urban-surface-'+('full' if extend else 'core')+'-20261001');out.mkdir(exist_ok=False)
    plan=json.loads((ROOT/'plan.json').read_text());path=Path(plan['route_file']);doc=json.loads(path.read_text())
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in doc['route']]);sha=hashlib.sha256(path.read_bytes()).hexdigest()
    samples=[r for r in map(json.loads,(ROOT/'analysis/samples.jsonl').read_text().splitlines()) if r['phase']=='OBSERVATION']
    write_json(out/'plan.json',dict(policy=POLICY,core=sorted(CORE),extension=extend,route_sha256=sha,
        method='bounded six-start soft_l1 visible orthogonal finite surface fitting',
        surface='rear max width2.2; side max length5.5 are domains not measurements',
        rear_center='intersection of fitted rear plane with nominal route, unresolved center deviation +/-0.25',
        initialization='route mean tangent +/-8deg,0deg; forward 10/50 percentile; sensor-near lateral quantile',
        gate='both core sources have >=1 candidate with >=6 adopted and identifiable rear before evaluating GT',
        actual=0,inference=0,model_error_calibrated=False))
    rows=[];evaluation=[];io_s=0.
    if extend:
        gate=json.loads(Path('results/m3/urban-surface-core-20261001/gate.json').read_text());assert gate['expand_allowed']
        rows=json.loads(Path('results/m3/urban-surface-core-20261001/observations.json').read_text())
    for row in samples:
        key=(row['setup'],row['frame'],row['direction'])
        if (key in CORE)==extend:continue
        folder=ROOT/row['setup'];tick=next(t for t in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines()) if t['frame']==row['frame'])
        ego=tick['sensor_estimate']['ego'];e=NS(position=Point(**ego['position']),yaw_rad=ego['yaw_rad'])
        configs=json.loads((folder/'sensor-configs.json').read_text())[row['direction']];cam,rad=configs;rc=config(rad)
        packet=next(p for p in map(json.loads,(folder/row['direction']/'packets.jsonl').read_text().splitlines()) if p['kind']=='radar' and p['stamp']['frame']==row['frame'])
        origin=row['detector']['origin'];stamp=ego['stamp'];cs=origin['stamp']
        identity=dict(coordinate_frame='project_world_y_left',route_sha256=sha,sensor_id=rad['sensor_id'],camera_id=cam['sensor_id'],
            setup=row['setup'],direction=row['direction'],frame=row['frame'],time=row['time'],source=stamp['source'],
            valid=stamp['valid'] and cs['valid'] and row['radar_same_frame'] and origin['sensor_id']==cam['sensor_id'] and
            (stamp['frame'],stamp['timestamp_s'])==(row['frame'],row['time']) and (cs['frame'],cs['timestamp_s'])==(row['frame'],row['time']))
        eligible={c['raw_detection_index'] for c in row['detector']['candidates'] if c['category']=='VEHICLE' and c['confidence']>=.10 and c['valid']}
        assert eligible=={c['candidate']['raw_detection_index'] for c in row['candidates']}
        front_s=unique_projection(route,world_point(e,(2.4399,0,0)))[0];candidates=[];cache={};total=0.
        for c in row['candidates']:
            start=time.perf_counter();ps,so=rebuild(c['support'],packet,e,rc.mounting,identity)
            ck=tuple(p['id'] for p in ps);reused=ck in cache
            if not reused:cache[ck]=fit(ps,so,route,front_s,identity)
            elapsed=time.perf_counter()-start;total+=elapsed
            candidates.append(dict(candidate=c['candidate'],point_ids=list(ck),world_points=ps,sensor_origin=so.tolist(),
                observation=cache[ck],identical_point_set_reused=reused,raw_to_output_s=elapsed))
        result=dict(setup=row['setup'],frame=row['frame'],direction=row['direction'],identity=identity,candidates=candidates,
            raw_to_output_s=total,control_valid=False,target_identity_confirmed=False)
        start=time.perf_counter();write_json(out/f'{row["setup"]}-{row["frame"]}-{row["direction"]}.json',result);io_s+=time.perf_counter()-start
        rows.append(result);print(row['setup'],row['frame'],[(c['candidate']['raw_detection_index'],c['observation']['status'],c['observation']['gap_m']) for c in candidates],flush=True)
    start=time.perf_counter();write_json(out/'observations.json',rows);io_s+=time.perf_counter()-start
    core=[r for r in rows if (r['setup'],r['frame'],r['direction']) in CORE]
    gate=dict(expand_allowed=all(any(c['observation']['status'] in ('TEMPORARY_SURFACE_ESTIMATE','AMBIGUOUS') for c in r['candidates']) for r in core),
        source_results=[dict(setup=r['setup'],frame=r['frame'],rear_candidates=[c['candidate']['raw_detection_index'] for c in r['candidates'] if c['observation']['status'] in ('TEMPORARY_SURFACE_ESTIMATE','AMBIGUOUS')]) for r in core])
    write_json(out/'gate.json',gate)
    # Only now access actor/GT data; estimates are already durable.
    for r in rows:
        folder=ROOT/r['setup'];tick=next(t for t in map(json.loads,(folder/'ticks.jsonl').read_text().splitlines()) if t['frame']==r['frame'])
        ref=reference_gap(route,tick,json.loads((folder/'actors.json').read_text()))
        for c in r['candidates']:
            o=c['observation'];gap=o['gap_m']
            evaluation.append(dict(setup=r['setup'],frame=r['frame'],direction=r['direction'],candidate=c['candidate']['raw_detection_index'],
                status=o['status'],reason=o['reason'],gap_m=gap,reference_gap_m=ref,error_m=gap-ref if gap is not None else None))
    write_json(out/'evaluation.json',evaluation);write_json(out/'cost.json',dict(raw_to_output_s=sum(r['raw_to_output_s'] for r in rows),json_io_s=io_s,
        scope='raw polar reconstruction + fit + per-candidate assembly; file input parsing and separate evaluator excluded'))
    print(json.dumps(gate))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--extend',action='store_true');run(p.parse_args().extend)
