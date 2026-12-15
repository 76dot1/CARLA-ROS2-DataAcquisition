"""Offline single-lead confidence analysis, never detector inference or control.

All matching is to ONE annotated lead. Unmatched does not mean false positive.
IoU thresholds are sensitivity analyses, not production acceptance thresholds.
Quantiles use linear interpolation at (n-1)*q; empty populations return null.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_single_lead import iou
from reaudit_m3_cleanup import verify_manifest

IOU_LEVELS=(.30,.50,.70)
CLASSES=('car','truck','bus','motorcycle')


def number(x):return type(x) in (int,float) and math.isfinite(x)


def quantile(values,q):
    if not number(q) or not 0<=q<=1:raise ValueError('Invalid quantile')
    if any(not number(x) for x in values):raise ValueError('Nonfinite population')
    if not values:return None
    xs=sorted(values);p=(len(xs)-1)*q;a=int(p);b=min(a+1,len(xs)-1)
    return xs[a]+(xs[b]-xs[a])*(p-a)


def distribution(values):
    values=list(values)
    return dict(count=len(values),**{k:quantile(values,q) for k,q in
        [('min',0),('p5',.05),('p25',.25),('median',.5),('p75',.75),('p95',.95),('max',1)]})


def validate(rows):
    if not isinstance(rows,list) or not rows:raise ValueError('No processed frames')
    last_frame=-1;last_time=-1.;lead_id=None
    for r in rows:
        try:
            f,t=r['camera_frame'],r['camera_timestamp_s'];g=r['gt']
            if type(f) is not int or f<=last_frame or not number(t) or t<0 or t<=last_time:
                raise ValueError('Frame/time order or duplicate')
            if (r['detector_status']!='SUCCESS' or r['failure_reason'] is not None
                or g['visibility']!='VISIBLE' or g['frame']!=f or g['timestamp_s']!=t):
                raise ValueError('Missing/failed detection or same-frame visible GT')
            if type(g['lead_actor_id']) is not int or g['lead_actor_id']<=0:raise ValueError('Invalid lead identity')
            if lead_id is not None and lead_id!=g['lead_actor_id']:raise ValueError('Multiple lead identities')
            lead_id=g['lead_actor_id'];iou(g['bbox'],g['bbox'])
            cs=r['candidates'];vs=r['candidate_gt_ious']
            if not isinstance(cs,list) or not isinstance(vs,list) or len(cs)!=len(vs):raise ValueError('Candidate/IoU length mismatch')
            indices=set()
            for c,v in zip(cs,vs):
                score=c['confidence'];origin=c['origin'];stamp=origin['stamp']
                if not number(score) or not 0<=score<=1 or not number(v) or not 0<=v<=1:
                    raise ValueError('Invalid confidence/IoU')
                if c['category']!='VEHICLE' or c['raw_label'] not in CLASSES or c['valid'] is not True:
                    raise ValueError('Invalid vehicle candidate')
                idx=c['raw_detection_index']
                if type(idx) is not int or idx<0 or idx in indices:raise ValueError('Duplicate/invalid candidate index')
                indices.add(idx)
                if stamp['frame']!=f or stamp['timestamp_s']!=t or stamp['source']!='sensor' or stamp['valid'] is not True:
                    raise ValueError('Candidate origin mismatch')
                box=c['bbox_xyxy_px'];expected=iou(box,g['bbox'])
                if not math.isclose(v,expected,rel_tol=1e-12,abs_tol=1e-12):raise ValueError('Stored IoU differs from boxes')
                w,h=origin['width'],origin['height']
                if not number(w) or not number(h) or w<=0 or h<=0 or not (0<=box[0]<box[2]<=w and 0<=box[1]<box[3]<=h):
                    raise ValueError('Invalid image bounds')
            last_frame=f;last_time=t
        except (KeyError,TypeError,IndexError) as exc:
            raise ValueError('Malformed/missing result field') from exc
    return rows


def sweep(rows,threshold,level):
    counts=[];unmatched=0;miss=[]
    for r in rows:
        kept=[(c,v) for c,v in zip(r['candidates'],r['candidate_gt_ious']) if c['confidence']>=threshold]
        counts.append(len(kept));unmatched+=sum(v<level for c,v in kept)
        if not any(v>=level for c,v in kept):miss.append(r['camera_frame'])
    return dict(confidence_threshold=threshold,iou_threshold=level,visible_frames=len(rows),
        matched_frames=len(rows)-len(miss),lead_frame_retention=(len(rows)-len(miss))/len(rows),
        retained_candidates=sum(counts),unmatched_candidates=unmatched,
        unmatched_per_frame=unmatched/len(rows),zero_candidate_frames=counts.count(0),
        multiple_candidate_frames=sum(n>1 for n in counts),candidates_per_frame_mean=sum(counts)/len(rows),
        candidates_per_frame_p95=quantile(counts,.95),candidates_per_frame_max=max(counts),
        missing_lead_frames=miss)


def analyze(rows,collection_threshold=.05,thresholds=None):
    validate(rows)
    if not number(collection_threshold) or not 0<=collection_threshold<=1:raise ValueError('Invalid collection threshold')
    flat=[(c,v) for r in rows for c,v in zip(r['candidates'],r['candidate_gt_ious'])]
    if any(c['confidence']<collection_threshold for c,v in flat):raise ValueError('Candidate below declared collection threshold')
    maximum=max((c['confidence'] for c,v in flat),default=collection_threshold)
    if thresholds is None:
        thresholds=sorted({collection_threshold,maximum,*[n/20 for n in range(1,21) if collection_threshold<=n/20<=maximum]})
    if not thresholds or any(not number(t) or not 0<=t<=1 for t in thresholds):raise ValueError('Invalid confidence sweep')
    thresholds=sorted(set(thresholds))
    series=[];non_best=[]
    for r in rows:
        vs=r['candidate_gt_ious'];cs=r['candidates'];i=max(range(len(vs)),key=vs.__getitem__) if vs else None
        best=cs[i] if i is not None else None
        non_best.extend(c['confidence'] for j,c in enumerate(cs) if j!=i)
        series.append(dict(frame=r['camera_frame'],timestamp_s=r['camera_timestamp_s'],
            elapsed_from_first_processed_s=r['camera_timestamp_s']-rows[0]['camera_timestamp_s'],
            candidate_count=len(cs),best_iou=vs[i] if i is not None else None,
            best_iou_candidate_confidence=best['confidence'] if best else None,
            best_iou_candidate_raw_class=best['raw_label'] if best else None,
            best_candidate_index=i,
            max_confidence_by_iou={str(q):max((c['confidence'] for c,v in zip(cs,vs) if v>=q),default=None) for q in IOU_LEVELS},
            gt_bbox=r['gt']['bbox']))
    groups={str(q):dict(matched_confidence=distribution(c['confidence'] for c,v in flat if v>=q),
        unmatched_confidence=distribution(c['confidence'] for c,v in flat if v<q)) for q in IOU_LEVELS}
    by_class={label:dict(confidence=distribution(c['confidence'] for c,v in flat if c['raw_label']==label),
        matched_by_iou={str(q):distribution(c['confidence'] for c,v in flat if c['raw_label']==label and v>=q) for q in IOU_LEVELS}) for label in CLASSES}
    return dict(scope='single actor/scenario exploratory analysis; not COCO recall/mAP or production calibration',
        visible_frames=len(rows),candidate_count=len(flat),collection_threshold=collection_threshold,
        best_iou=distribution(s['best_iou'] for s in series if s['best_iou'] is not None),
        best_iou_confidence=distribution(s['best_iou_candidate_confidence'] for s in series if s['best_iou_candidate_confidence'] is not None),
        non_best_confidence=distribution(non_best),all_iou=distribution(v for c,v in flat),
        groups=groups,by_class=by_class,series=series,
        sweep=[sweep(rows,t,q) for q in IOU_LEVELS for t in thresholds],
        unmatched_definition='Not matched to the ONE GT lead; may include other objects, not proven false positives',
        new_inference=0,carla_calls=0,production_confidence_threshold='NOT_VERIFIED')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.resolve().is_relative_to(a.run.resolve()):raise ValueError('Output must be outside immutable run')
    manifest=json.loads(a.manifest.read_text(encoding='utf-8-sig'))
    if not verify_manifest(a.run,manifest)['passed']:raise ValueError('Source evidence hash mismatch')
    path=a.run/'detections.jsonl'
    rows=[json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()]
    result=analyze(rows)
    result['source_run']=a.run.name;result['source_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    result['manifest_sha256']=hashlib.sha256(a.manifest.read_bytes()).hexdigest()
    a.output.mkdir(parents=True,exist_ok=False)
    (a.output/'analysis.json').write_text(json.dumps(result,allow_nan=False,indent=2)+'\n',encoding='utf-8')
    with (a.output/'threshold-sweep.csv').open('x',newline='',encoding='utf-8') as f:
        names=[k for k in result['sweep'][0] if k!='missing_lead_frames'];w=csv.DictWriter(f,fieldnames=names,extrasaction='ignore');w.writeheader();w.writerows(result['sweep'])
    with (a.output/'frame-series.csv').open('x',newline='',encoding='utf-8') as f:
        fields=list(result['series'][0]);w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in result['series']:w.writerow({k:json.dumps(v) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    final=verify_manifest(a.run,manifest)
    if not final['passed']:raise ValueError('Source changed during analysis')
    (a.output/'preservation.json').write_text(json.dumps(final,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(frames=len(rows),candidates=result['candidate_count'],sweep_rows=len(result['sweep']),original_hashes=final['expected_count'])))


if __name__=='__main__':main()
