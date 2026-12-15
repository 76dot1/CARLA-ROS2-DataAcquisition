"""B4E evaluation-only analysis of saved evidence; no CARLA/model imports.

GT chooses a bbox only for this evaluation. It never enters radial_quantile.
Saved B4D GT has speed magnitudes, NOT instantaneous velocity vectors. Report
that scalar proxy separately from backward-interval position-derived velocity.
Neither is silently relabelled as exact instantaneous longitudinal GT velocity.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.m3_gap import percentile
from autonomy.m3_single_lead import iou
from analyze_m3_gap import distribution, errors

QUANTILES = {'P10': .10, 'P25': .25, 'MEDIAN': .50}


def radial_quantile(values, *, startup_eligible, quantile):
    """Sensor-only representative, unchanged sign, no LOS correction/filter."""
    if quantile not in QUANTILES:
        raise ValueError('Unknown representative')
    if not startup_eligible or not values:
        return None
    if not all(math.isfinite(v) for v in values):
        raise ValueError('Non-finite radial velocity')
    return percentile(values, QUANTILES[quantile])


def longitudinal_relative(ego_velocity, target_velocity, ego_forward):
    """Evaluation-only projection: (target - ego) dot unit ego forward."""
    if any(len(v) != 3 for v in (ego_velocity, target_velocity, ego_forward)):
        raise ValueError('Three-dimensional vectors required')
    if not all(math.isfinite(x) for v in (ego_velocity, target_velocity, ego_forward) for x in v):
        raise ValueError('Finite vectors required')
    norm = math.sqrt(sum(x*x for x in ego_forward))
    if not norm:
        raise ValueError('Nonzero forward required')
    return sum((t-e)*u/norm for e, t, u in zip(ego_velocity, target_velocity, ego_forward))


def interval_reference(previous, current):
    """Backward one-tick average from saved GT positions, NOT GetVelocity()."""
    dt = current['timestamp_s'] - previous['timestamp_s']
    if current['frame'] != previous['frame'] + 1 or not math.isfinite(dt) or dt <= 0:
        raise ValueError('Consecutive positive-time GT required')
    def velocity(key):
        return tuple((b-a)/dt for a, b in zip(previous[key]['location_m'], current[key]['location_m']))
    return longitudinal_relative(velocity('ego_transform'), velocity('lead_transform'), current['ego_forward'])


def validate_pair(a, gt):
    """Reject mismatched data; never use a latest-frame fallback."""
    validity = a['radar_velocity_validity']
    stamp = validity['stamp']
    if not (a['camera_frame'] == a['radar_frame'] == gt['frame'] == stamp['frame']
            and a['camera_timestamp_s'] == a['radar_timestamp_s'] == gt['timestamp_s'] == stamp['timestamp_s']):
        raise ValueError('Same-frame/timestamp evidence required')
    return (validity['startup_eligible'] is True and validity['raw_packet_valid'] is True
            and validity['raw_velocity_field_valid'] is True and stamp['valid'] is True)


def analyze(run, output):
    run, output = Path(run), Path(output)
    # Refuse to overwrite an earlier analysis or any immutable run evidence.
    if output.resolve() == run.resolve() or run.resolve() in output.resolve().parents:
        raise ValueError('Analysis output must be outside source run')
    source_names = ('gt-projection.json', 'radar-camera-association.jsonl')
    hashes = {n: hashlib.sha256((run/n).read_bytes()).hexdigest() for n in source_names}
    gt_rows = json.loads((run/source_names[0]).read_text(encoding='utf-8'))
    gt = {r['frame']: r for r in gt_rows}
    associations = [json.loads(s) for s in (run/source_names[1]).read_text(encoding='utf-8').splitlines()]
    if len(gt) != len(gt_rows) or len({a['camera_frame'] for a in associations}) != len(associations):
        raise ValueError('Duplicate frame')
    rows, point_rows, eligibility = [], [], Counter()
    for a in associations:
        f = a['camera_frame']; g = gt[f]
        eligible = validate_pair(a, g)
        eligibility['eligible' if eligible else 'excluded'] += 1
        # Oracle bbox selection ONLY for evaluation; no production lead selection.
        best = max(a['candidates'], key=lambda c: iou(c['bbox_xyxy_px'], g['bbox'])) if a['candidates'] and g['bbox'] else None
        overlap = iou(best['bbox_xyxy_px'], g['bbox']) if best else 0
        hits = [p for p in a['points'] if best and overlap > 0 and best['raw_detection_index'] in p['candidate_indices']]
        scalar = g['lead_gt_speed_mps'] - g['ego_gt_speed_mps']
        interval = interval_reference(gt[f-1], g) if f-1 in gt else None
        for p in hits:
            raw = p['raw']; cosine = math.cos(raw['altitude_rad'])*math.cos(raw['azimuth_rad'])
            point_rows.append(dict(frame=f,point_index=p['radar_detection_index'],
                radial_velocity_mps=raw['velocity_mps'],azimuth_rad=raw['azimuth_rad'],
                altitude_rad=raw['altitude_rad'],forward_los_cosine=cosine,
                velocity_eligible=eligible,ambiguity=p['status'],
                aligned_motion_only_los_difference_mps=abs(scalar*(1-cosine))))
        for name in QUANTILES:
            value = radial_quantile([p['raw']['velocity_mps'] for p in hits], startup_eligible=eligible, quantile=name)
            rows.append(dict(frame=f,timestamp_s=g['timestamp_s'],estimator=name,
                estimate_mps=value,support=len(hits) if eligible else 0,geometry_support=len(hits),
                velocity_eligible=eligible,gt_best_iou=overlap,
                gt_scalar_speed_difference_proxy_mps=scalar,
                gt_backward_interval_longitudinal_mps=interval,
                scalar_proxy_error_mps=value-scalar if value is not None else None,
                interval_error_mps=value-interval if value is not None and interval is not None else None))
    comparisons = []
    for name in QUANTILES:
        seq = [r for r in rows if r['estimator'] == name and r['estimate_mps'] is not None]
        jumps = [dict(from_frame=a['frame'],to_frame=b['frame'],
            estimated_jump_mps=abs(b['estimate_mps']-a['estimate_mps']),
            scalar_reference_jump_mps=abs(b['gt_scalar_speed_difference_proxy_mps']-a['gt_scalar_speed_difference_proxy_mps']),
            error_jump_mps=abs(b['scalar_proxy_error_mps']-a['scalar_proxy_error_mps'])) for a,b in zip(seq,seq[1:])]
        comparisons.append(dict(estimator=name,valid_frames=len(seq),
            against_scalar_proxy=errors([(r['estimate_mps'],r['gt_scalar_speed_difference_proxy_mps']) for r in seq]),
            against_interval_projection=errors([(r['estimate_mps'],r['gt_backward_interval_longitudinal_mps']) for r in seq]),
            scalar_sign_agreement=sum(r['estimate_mps']*r['gt_scalar_speed_difference_proxy_mps']>0 for r in seq),
            interval_sign_agreement=sum(r['estimate_mps']*r['gt_backward_interval_longitudinal_mps']>0 for r in seq if r['gt_backward_interval_longitudinal_mps'] is not None),
            max_adjacent_jump_mps=max((j['estimated_jump_mps'] for j in jumps),default=None),
            max_adjacent_error_jump_mps=max((j['error_jump_mps'] for j in jumps),default=None),
            largest_jumps=sorted(jumps,key=lambda j:j['estimated_jump_mps'],reverse=True)[:3]))
    frames = [r for r in rows if r['estimator']=='MEDIAN']
    summary = dict(run_id=run.name,processed_frames=len(associations),eligibility=dict(eligibility),
        point_count=len(point_rows),eligible_points=sum(p['velocity_eligible'] for p in point_rows),
        comparisons=comparisons,
        gt_instantaneous_velocity_vectors='NOT_RECORDED',
        gt_scalar_proxy=distribution([r['gt_scalar_speed_difference_proxy_mps'] for r in frames]),
        gt_interval_projection=distribution([r['gt_backward_interval_longitudinal_mps'] for r in frames if r['gt_backward_interval_longitudinal_mps'] is not None]),
        reference_absolute_difference=distribution([abs(r['gt_scalar_speed_difference_proxy_mps']-r['gt_backward_interval_longitudinal_mps']) for r in frames if r['gt_backward_interval_longitudinal_mps'] is not None]),
        closest_scalar_speeds_frame=min(frames,key=lambda r:abs(r['gt_scalar_speed_difference_proxy_mps'])) if frames else None,
        azimuth_rad=distribution([p['azimuth_rad'] for p in point_rows]),
        absolute_azimuth_deg=distribution([abs(math.degrees(p['azimuth_rad'])) for p in point_rows]),
        forward_los_cosine=distribution([p['forward_los_cosine'] for p in point_rows]),
        aligned_motion_only_los_difference=distribution([p['aligned_motion_only_los_difference_mps'] for p in point_rows]),
        raw_radial_velocity=distribution([p['radial_velocity_mps'] for p in point_rows]),
        source_hashes=hashes,source_unchanged=all(hashlib.sha256((run/n).read_bytes()).hexdigest()==h for n,h in hashes.items()),
        selection='REVIEW_REQUIRED',production_estimator='NOT_VERIFIED',
        scope='Same recorded run calibration; evaluation-only GT-best bbox; no inference, CARLA, cosine correction, gap change or Behavior')
    output.mkdir(parents=True,exist_ok=False)
    for name,records in (('frame-estimates.csv',rows),('points.csv',point_rows)):
        with (output/name).open('w',newline='',encoding='utf-8') as handle:
            if records:
                writer=csv.DictWriter(handle,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    (output/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return summary


if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--run',required=True,type=Path);parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();print(json.dumps(analyze(args.run,args.output),indent=2,allow_nan=False))
