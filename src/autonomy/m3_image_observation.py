"""Saved-witness diagnostic ranking; never a control observation or bound."""
import json
import math
import numpy as np

OFFSETS=((0,0),(2,0),(-2,0),(0,2),(0,-2))
TIE=0.05  # Fixed dimensionless diagnostic indifference, not GT calibrated.


def archived_poses(search):
    unique={}
    for h in [search]+search.get('hypotheses',[]):
        for p in h.get('extremes') or []:
            key=json.dumps([p['center_world_xy_m'],p['yaw_rad'],p['length_m'],p['width_m'],
                            sorted(r['point_id'] for r in p['residuals'])],sort_keys=True)
            unique[key]=p
    return list(unique.values())


def quality(masks,metadata,context):
    base=masks[0];ious=[];areas=[];contacts=[]
    x0,y0,x1,y1=context['roi']
    for m in masks:
        union=int((m|base).sum());ious.append(float((m&base).sum()/union) if union else 0.)
        areas.append(int(m.sum()))
        # Near ROI border rather than watershed's guaranteed background border.
        border=np.zeros_like(m);border[y0:y0+4,x0:x1]=True;border[y1-4:y1,x0:x1]=True
        border[y0:y1,x0:x0+4]=True;border[y0:y1,x1-4:x1]=True
        contacts.append(float((m&border).sum()/max(1,m.sum())))
    bad=any(x['status']!='REGION_CANDIDATE_UNVERIFIED' for x in metadata)
    weight=0. if bad or min(areas)==0 else min(ious)*(1-max(contacts))*(.5 if context['clipped'] else 1.)
    return dict(status='IMAGE_DEFERRED' if weight==0 else 'UNVERIFIED_DIAGNOSTIC',
                area_px=areas,roi_fraction=[x['roi_fraction'] for x in metadata],
                extraction_status=[x['status'] for x in metadata],seed_iou=ious,
                roi_edge_fraction=contacts,image_or_roi_clipped=context['clipped'],
                image_edge_touch=bool(any(m[0].any() or m[-1].any() or m[:,0].any() or m[:,-1].any() for m in masks)),
                image_weight=weight,donor_index=context['donor_index'],identity_proven=False,
                calibrated_probability=False,rear_status='REAR_NOT_IDENTIFIED')


def image_loss(mask,box,scale):
    """Soft observed side-edge alignment; no roof/interior/occluded-pixel penalty."""
    if box is None or not mask.any():return None
    missing=1-float((mask&box).sum()/mask.sum())
    rows=np.flatnonzero(mask.any(axis=1));errors=[]
    for y in rows:
        a=np.flatnonzero(mask[y]);b=np.flatnonzero(box[y])
        if not len(b):errors.append(1.);continue
        # Outer observed left/right only. Mesh-vs-cuboid mismatch stays soft.
        errors.append(min(1.,(abs(int(a[0])-int(b[0]))+abs(int(a[-1])-int(b[-1])))/(2*max(1.,scale))))
    edge=float(np.median(errors))
    return dict(loss=(missing+edge)/2,missed_fraction=missing,side_edge_loss=edge,
                hard_rejection=False,empty_interior_penalty=False)


def choose(hypotheses,field):
    eligible=[h for h in hypotheses if h.get(field) is not None]
    if not eligible:return dict(status='NO_ESTIMATE',gap_m=None,reason='NO_SAVED_FEASIBLE_HYPOTHESIS',control_valid=False,
                                relative_speed_mps=None,velocity_status='UNOBSERVABLE',identity_confirmed=False)
    order=sorted(eligible,key=lambda h:(h[field],h['id']))
    top=order[0];comp=[h for h in order if h[field]-top[field]<=TIE]
    gaps=[h['gap_m'] for h in comp]
    ambiguous=len(comp)>1 and max(gaps)-min(gaps)>1e-6
    return dict(status='AMBIGUOUS' if ambiguous else 'TEMPORARY_ARCHIVE_ESTIMATE',
                gap_m=None if ambiguous else top['gap_m'],representative_gap_m=top['gap_m'],
                hypothesis_id=top['id'],score=top[field],
                score_margin=None if len(order)<2 else order[1][field]-top[field],
                competitors=[dict(id=h['id'],gap_m=h['gap_m'],score=h[field],delta=h[field]-top[field]) for h in order],
                competitive_gap_range_m=[min(gaps),max(gaps)],
                single_saved_pose=len(order)==1,control_valid=False,
                identity_confirmed=False,unsearched=True,range_is_bound=False,
                rear_status='MODEL_BASED_REAR_NOT_IDENTIFIED',relative_speed_mps=None,
                velocity_status='UNOBSERVABLE')


def score_pose(pid,pose,variant_scores,weight):
    radar=float(np.mean([r['residual_m']/.15 for r in pose['residuals']]))
    # Marginalize endpoint nuisance cases equally; never cherry-pick best box.
    seeds=[];ranges=[]
    for variants in variant_scores:
        vals=[v['loss'] for v in variants if v is not None]
        seeds.append(radar+weight*float(np.mean(vals)) if vals else radar)
        ranges.append([min(vals),max(vals)] if vals else None)
    return dict(id=pid,gap_m=pose['rear_gap_m'],radar_score=radar,
                image_score=float(np.mean(seeds)),seed_scores=seeds,nuisance_ranges=ranges,
                max_radar_residual_m=pose['max_residual_m'],pose=pose)


def write_json(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)


def source_observation(candidates):
    """One source, no cross-camera support or donor votes. Retain alternatives."""
    hypotheses=[h for c in candidates for h in c['hypotheses']]
    return dict(image_off=choose(hypotheses,'radar_score'),image_on=choose(hypotheses,'image_score'),
                candidate_alternatives=[dict(candidate=c['index'],point_ids=c['point_ids'],
                    status=c['image_on']['status']) for c in candidates],
                unresolved_candidates_without_witness=[c['index'] for c in candidates if not c['hypotheses']],
                target_identity_status='UNRESOLVED',control_valid=False,
                interpretation='provisional explanation among archived witnesses; closer separate object not excluded')
