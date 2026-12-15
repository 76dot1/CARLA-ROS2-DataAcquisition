"""Read-only GT evaluation of already selected sensor observations. No feedback."""
from collections import Counter
from .m3_single_lead import iou
from .m3_gap_velocity_shadow import metrics
from .shadow_metrics import distribution


def evaluate_sensor_leads(selections, gt_frames):
    rows=[]
    for r in selections:
        g=gt_frames[r['camera_frame']]; s=r['selection']; o=s['observation']
        if g['frame']!=r['camera_frame'] or g['timestamp_s']!=r['timestamp_s']:
            raise ValueError('Same-frame GT required; no nearest-time fallback')
        rows.append(dict(camera_frame=r['camera_frame'],radar_frame=r['radar_frame'],
            timestamp_s=r['timestamp_s'],valid=o['stamp']['valid'],exists=o['exists'],
            candidate_index=s['candidate_index'],selected_bbox=s['bbox'],
            selected_gt_iou=iou(s['bbox'],g['bbox']) if s['bbox'] and g['bbox'] else 0.,
            gt_visible=g['visibility']=='VISIBLE',
            gap_estimate_m=o['gap_m'] if o['stamp']['valid'] else None,
            relative_speed_estimate_mps=o['relative_speed_mps'] if o['stamp']['valid'] else None,
            gt_gap_m=g['longitudinal_gt_gap_m'],
            gt_longitudinal_relative_speed_mps=g['gt_longitudinal_relative_speed_mps'],
            diagnostics=s['diagnostics']))
    valid=[r for r in rows if r['valid'] and r['exists']]
    return rows,dict(frames=len(rows),valid_lead_frames=len(valid),
        valid_absence_frames=sum(r['valid'] and not r['exists'] for r in rows),
        invalid_frames=sum(not r['valid'] for r in rows),
        failure_reasons=dict(Counter(r['diagnostics']['reason'] for r in rows if not r['valid'])),
        gt_visible_frames=sum(r['gt_visible'] for r in rows),
        selected_gt_overlap_frames=sum(r['selected_gt_iou']>0 for r in valid),
        selected_gt_iou=distribution(r['selected_gt_iou'] for r in valid),
        frame_local_index_changes=sum(a['candidate_index']!=b['candidate_index'] for a,b in zip(valid,valid[1:])),
        index_semantics='frame-local detection index, NOT tracked object identity; inspect IoU/errors for hopping',
        gap=metrics(rows,'gap_estimate_m','gt_gap_m'),
        relative_speed=metrics(rows,'relative_speed_estimate_mps','gt_longitudinal_relative_speed_mps'),
        supporting_points=distribution(r['diagnostics']['supporting_point_count'] for r in valid),
        ambiguity_frames=sum(r['diagnostics']['ambiguity_present'] for r in valid),
        measurement_age_s=distribution(r['diagnostics']['measurement_age_s'] for r in valid),
        gt_role='evaluation only after sensor selection persisted; no feedback',
        production_estimators='NOT_VERIFIED',follow_control='NOT_IMPLEMENTED / NOT_RUN')
