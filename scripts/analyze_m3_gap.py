"""B4C stored evidence only; missing GT stays missing. No CARLA/model imports."""
import argparse
from collections import Counter
from dataclasses import asdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.m3_gap import QUANTILES, estimate_gap, longitudinal_clearances, percentile
from autonomy.m3_raw import SensorMount
from autonomy.m3_single_lead import iou


def gt_longitudinal_gap(ego_world_corners, lead_world_corners, ego_forward):
    """Evaluation ONLY, same definition as adapter.check_initial_lead().

    Requires measured same-frame world vertices/direction; never integrate speed
    or invert a 2D bbox to fabricate these inputs.
    """
    if (len(ego_world_corners) != 8 or len(lead_world_corners) != 8
            or len(ego_forward) != 3 or any(len(p) != 3 for p in (*ego_world_corners, *lead_world_corners))
            or not all(math.isfinite(v) for p in (*ego_world_corners, *lead_world_corners, ego_forward) for v in p)):
        raise ValueError('SAME_FRAME_GT_GEOMETRY_REQUIRED')
    norm = math.sqrt(sum(v*v for v in ego_forward))
    if norm == 0:
        raise ValueError('GT_FORWARD_DIRECTION_REQUIRED')
    unit = tuple(v/norm for v in ego_forward)
    origin = ego_world_corners[0]
    def project(p): return sum((v-o)*u for v, o, u in zip(p, origin, unit))
    return min(map(project, lead_world_corners))-max(map(project, ego_world_corners))


def distribution(values):
    return dict(count=len(values), min=min(values), mean=statistics.mean(values),
                p95=percentile(values,.95), max=max(values)) if values else dict(count=0,min=None,mean=None,p95=None,max=None)


def errors(estimates_and_truth):
    delta = [estimate-truth for estimate,truth in estimates_and_truth
             if estimate is not None and truth is not None]
    return dict(valid_reference_frames=len(delta), bias=statistics.mean(delta) if delta else None,
        mae=statistics.mean(map(abs,delta)) if delta else None,
        rmse=math.sqrt(statistics.mean(d*d for d in delta)) if delta else None,
        p95_absolute_error=percentile(tuple(map(abs,delta)),.95) if delta else None,
        max_absolute_error=max(map(abs,delta)) if delta else None)


def analyze(run, output):
    run, output = Path(run), Path(output)
    output.mkdir(parents=True,exist_ok=False)
    load=lambda name:json.loads((run/name).read_text())
    lines=lambda name:[json.loads(s) for s in (run/name).read_text().splitlines()]
    config=load('front/config.json'); radar=next(s for s in config['sensors'] if s['kind']=='radar')
    mount=SensorMount(tuple(radar['mounting']['translation_m']),tuple(radar['mounting']['rotation_deg']))
    corners=config['bounding_box_corners']
    detections={d['camera_frame']:d for d in lines('detections.jsonl')}
    gt={r['frame']:r for r in load('gt-projection.json')}
    association=lines('radar-camera-association.jsonl')
    assert len(association)==len(detections)>0
    table=[]; point_table=[]; tails=[]; reasons=Counter()
    for a in association:
        frame=a['camera_frame'];d=detections[frame];truth=gt[frame]
        assert frame==a['radar_frame']==truth['frame']
        assert a['camera_timestamp_s']==a['radar_timestamp_s']==truth['timestamp_s']
        candidates=a['candidates']
        best=max(candidates,key=lambda c:iou(c['bbox_xyxy_px'],truth['bbox'])) if candidates and truth['bbox'] else None
        best_iou=iou(best['bbox_xyxy_px'],truth['bbox']) if best else 0
        hits=[p for p in a['points'] if best and best_iou>0 and best['raw_detection_index'] in p['candidate_indices']]
        # Existing B4B has only 2D bbox + speed magnitude, never per-frame 3D GT.
        keys=('ego_world_corners','lead_world_corners','ego_forward')
        reference=gt_longitudinal_gap(*(truth[k] for k in keys)) if all(k in truth for k in keys) else None
        if reference is not None and 'longitudinal_gt_gap_m' in truth:
            assert math.isclose(reference,truth['longitudinal_gt_gap_m'],rel_tol=0,abs_tol=1e-9)
        if reference is None:reasons['SAME_FRAME_LEAD_3D_GEOMETRY_NOT_RECORDED']+=1
        all_clear=longitudinal_clearances([p['radar_local_xyz_m'] for p in hits],mount,corners)
        if all_clear:
            ordered=sorted(all_clear)
            tails.append(dict(frame=frame,minimum=ordered[0],p10=percentile(ordered,.1),
                p25=percentile(ordered,.25),median=percentile(ordered,.5),maximum=ordered[-1],
                max_minus_median=ordered[-1]-percentile(ordered,.5),
                max_adjacent_sorted_gap=max((b-a for a,b in zip(ordered,ordered[1:])),default=0),gt_gap_m=reference))
        for p,c in zip(hits,all_clear):
            point_table.append(dict(frame=frame,point_index=p['radar_detection_index'],clearance_m=c,
                membership=p['status'],raw_depth_m=p['raw']['depth_m'],
                raw_radial_velocity_mps=p['raw']['velocity_mps'],
                velocity_eligibility=a['radar_velocity_validity']))
        for subset in ('all_bbox_points','unique_only'):
            chosen=hits if subset=='all_bbox_points' else [p for p in hits if p['status']=='UNIQUE']
            for estimator in QUANTILES:
                value=estimate_gap([p['radar_local_xyz_m'] for p in chosen],mount,corners,
                    estimator=estimator,camera_frame=frame,radar_frame=a['radar_frame'],
                    ambiguity_present=any(p['status']=='AMBIGUOUS' for p in chosen))
                delta=value.gap_m-reference if value.gap_valid and reference is not None else None
                table.append(dict(subset=subset,estimator=estimator,timestamp_s=a['camera_timestamp_s'],
                    selected_candidate_index=best['raw_detection_index'] if best else None,
                    gt_best_iou=best_iou,**asdict(value),gt_gap_m=reference,error_m=delta,
                    abs_error_m=abs(delta) if delta is not None else None,
                    ego_gt_speed_mps=truth.get('ego_gt_speed_mps'),lead_gt_speed_mps=truth.get('lead_gt_speed_mps')))
    comparisons=[]
    for subset in ('all_bbox_points','unique_only'):
        for estimator in QUANTILES:
            series=[r for r in table if r['subset']==subset and r['estimator']==estimator]
            valid=[r for r in series if r['gap_valid']]
            jumps=[dict(from_frame=a['source_camera_frame'],to_frame=b['source_camera_frame'],
                delta_s=b['timestamp_s']-a['timestamp_s'],absolute_change_m=abs(b['gap_m']-a['gap_m']))
                for a,b in zip(series,series[1:]) if a['gap_valid'] and b['gap_valid']]
            comparisons.append(dict(subset=subset,estimator=estimator,valid_frame_count=len(valid),
                error=errors([(r['gap_m'],r['gt_gap_m']) for r in valid]),
                gap_distribution=distribution([r['gap_m'] for r in valid]),
                cycle_change_distribution=distribution([r['absolute_change_m'] for r in jumps]),
                largest_changes=sorted(jumps,key=lambda r:r['absolute_change_m'],reverse=True)[:3],
                distance_bins=[dict(lower_m=lo,upper_m=hi,**errors(pairs))
                    for lo,hi in ((0,20),(20,25),(25,30),(30,None))
                    if (pairs := [(r['gap_m'],r['gt_gap_m']) for r in valid if r['gt_gap_m'] is not None
                                  and lo<=r['gt_gap_m'] and (hi is None or r['gt_gap_m']<hi)])]))
    for name,rows in (('frame-estimates.csv',table),('points.csv',point_table),('tail-diagnostics.csv',tails)):
        with (output/name).open('w',newline='',encoding='utf-8') as f:
            if rows:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    missing=sum(reasons.values())
    summary=dict(status='INSUFFICIENT_EVIDENCE' if missing else 'COMPARISON_REQUIRES_REVIEW',recommended_estimator=None,
        reason=f'{missing} same-frame GT bumper gaps absent; no estimator automatically selected',
        run_id=run.name,processed_frames=len(association),gt_reference_missing=dict(reasons),
        reference_definition='ego-forward-axis: min(projected lead world bbox vertices) - max(projected ego world bbox vertices)',
        sensor_definition='ego-local hit x minus max ego local bbox x; rigid extrinsics from recorded sensor config',
        ego_front_x_m=max(p[0] for p in corners),radar_mount=asdict(mount),
        initial_gap_evidence=load('lead-initial.json'),comparisons=comparisons,
        max_minus_median_distribution=distribution([r['max_minus_median'] for r in tails]),
        largest_tail_frames=sorted(tails,key=lambda r:r['max_minus_median'],reverse=True)[:5],
        source_sha256={name:hashlib.sha256((run/name).read_bytes()).hexdigest() for name in
            ('radar-camera-association.jsonl','detections.jsonl','gt-projection.json','lead-initial.json','front/config.json')},
        production_lead_selection='NOT_IMPLEMENTED; GT best candidate is evaluation-only oracle',actual_runs=0)
    (output/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False),encoding='utf-8')
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();s=analyze(a.run,a.output);print(json.dumps(dict(status=s['status'],gt_missing=s['gt_reference_missing'])))
