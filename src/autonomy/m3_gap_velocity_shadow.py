"""B4F post-drain Shadow evaluation, not lead selection or a control input."""
import math
import statistics

from .m3_gap import estimate_gap, percentile
from .m3_single_lead import iou


def velocity_reference(ego, lead, forward):
    """Evaluation ONLY: exact same-snapshot CARLA velocity vectors, world axes."""
    if any(len(v)!=3 or not all(math.isfinite(x) for x in v) for v in (ego,lead,forward)):
        raise ValueError('Finite 3D velocity/axis required')
    norm=math.sqrt(sum(x*x for x in forward))
    if norm==0:raise ValueError('Nonzero ego forward required')
    unit=tuple(x/norm for x in forward)
    return dict(ego_gt_velocity_world_mps=tuple(ego),lead_gt_velocity_world_mps=tuple(lead),
        ego_forward_unit=unit,gt_longitudinal_relative_speed_mps=sum((l-e)*u for e,l,u in zip(ego,lead,unit)),
        gt_scalar_speed_difference_mps=math.sqrt(sum(x*x for x in lead))-math.sqrt(sum(x*x for x in ego)),
        velocity_reference='same-frame ActorSnapshot velocities projected on ego unit forward; evaluation only')


def representatives(points,mount,corners,*,frame,velocity_eligible):
    """No GT argument: preserve all bbox geometry, exclude ineligible velocity."""
    gap=estimate_gap([p['radar_local_xyz_m'] for p in points],mount,corners,
        estimator='P10',camera_frame=frame,radar_frame=frame,
        ambiguity_present=any(p['status']=='AMBIGUOUS' for p in points))
    speeds=[p['raw']['velocity_mps'] for p in points] if velocity_eligible else []
    if not all(math.isfinite(v) for v in speeds):raise ValueError('Non-finite radial velocity')
    return dict(gap_estimate_m=gap.gap_m,gap_valid=gap.gap_valid,
        relative_speed_estimate_mps=percentile(speeds,.5) if speeds else None,
        relative_speed_valid=bool(speeds),supporting_point_count=len(points),
        velocity_supporting_point_count=len(speeds),startup_ineligible_excluded_point_count=0 if velocity_eligible else len(points),
        ambiguity_present=gap.ambiguity_present)


def metrics(rows,estimate,truth):
    valid=[r for r in rows if r[estimate] is not None]
    delta=[r[estimate]-r[truth] for r in valid]
    return dict(valid_frames=len(valid),bias=statistics.mean(delta) if delta else None,
        mae=statistics.mean(map(abs,delta)) if delta else None,
        rmse=math.sqrt(statistics.mean(x*x for x in delta)) if delta else None,
        p95_absolute_error=percentile(list(map(abs,delta)),.95) if delta else None,
        max_absolute_error=max(map(abs,delta),default=None),
        max_adjacent_change=max((abs(b[estimate]-a[estimate]) for a,b in zip(valid,valid[1:])),default=None))


def evaluate_frames(associations,gt_frames,mount,corners):
    rows=[]
    for a in associations:
        frame=a['camera_frame'];g=gt_frames[frame];validity=a['radar_velocity_validity'];stamp=validity['stamp']
        if not (frame==a['radar_frame']==g['frame']==stamp['frame'] and
                a['camera_timestamp_s']==a['radar_timestamp_s']==g['timestamp_s']==stamp['timestamp_s']):
            raise ValueError('Same-frame Camera/Radar/GT required')
        # Oracle for evaluation only; no production lead selection is claimed.
        best=max(a['candidates'],key=lambda c:iou(c['bbox_xyxy_px'],g['bbox'])) if a['candidates'] and g['bbox'] else None
        overlap=iou(best['bbox_xyxy_px'],g['bbox']) if best else 0
        points=[p for p in a['points'] if best and overlap>0 and best['raw_detection_index'] in p['candidate_indices']]
        eligible=all(validity[k] is True for k in ('startup_eligible','raw_packet_valid','raw_velocity_field_valid')) and stamp['valid'] is True
        reference=velocity_reference(g['ego_gt_velocity_world_mps'],g['lead_gt_velocity_world_mps'],g['ego_forward_unit'])
        row=dict(camera_frame=frame,radar_frame=a['radar_frame'],timestamp_s=g['timestamp_s'],
            selection_source='evaluation-only GT-best-IoU Camera candidate',selected_candidate_index=best['raw_detection_index'] if best else None,
            confidence=best['confidence'] if best else None,gt_best_iou=overlap,velocity_eligible=eligible,
            **representatives(points,mount,corners,frame=frame,velocity_eligible=eligible),
            gt_gap_m=g['longitudinal_gt_gap_m'],**reference)
        for estimate,truth,name in (('gap_estimate_m','gt_gap_m','gap'),('relative_speed_estimate_mps','gt_longitudinal_relative_speed_mps','relative_speed')):
            row[name+'_error']=row[estimate]-row[truth] if row[estimate] is not None else None
            row[name+'_absolute_error']=abs(row[name+'_error']) if row[name+'_error'] is not None else None
        rows.append(row)
    velocity=[r for r in rows if r['relative_speed_valid']]
    sign=lambda v: (v>0)-(v<0)
    summary=dict(frames=len(rows),gap_estimator='P10 longitudinal clearance',relative_speed_estimator='median eligible raw radial velocity',
        gap=metrics(rows,'gap_estimate_m','gt_gap_m'),relative_speed=metrics(rows,'relative_speed_estimate_mps','gt_longitudinal_relative_speed_mps'),
        sign_agreement=sum(sign(r['relative_speed_estimate_mps'])==sign(r['gt_longitudinal_relative_speed_mps']) for r in velocity),
        sign_compared=len(velocity),startup_ineligible_excluded_point_count=sum(r['startup_ineligible_excluded_point_count'] for r in rows),
        supporting_points=sum(r['supporting_point_count'] for r in rows),
        ambiguity_frames=sum(r['ambiguity_present'] for r in rows),
        gt_gap_range=[min(r['gt_gap_m'] for r in rows),max(r['gt_gap_m'] for r in rows)] if rows else None,
        gt_relative_speed_range=[min(r['gt_longitudinal_relative_speed_mps'] for r in rows),max(r['gt_longitudinal_relative_speed_mps'] for r in rows)] if rows else None,
        comparison_complete=bool(rows) and all(r['gap_valid'] and r['relative_speed_valid'] for r in rows),
        production_estimator='NOT_VERIFIED',scope='post-drain actual evidence, GT oracle evaluation; no Behavior/control connection')
    return rows,summary
