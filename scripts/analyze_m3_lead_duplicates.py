"""B4G immutable evidence replay; no CARLA, detector inference, or GT selection.

Compare the declared 0.3/0.5/0.7 confidence-ordered greedy NMS variants ONLY.
NMS groups a retained representative and directly overlapping lower-ranked boxes;
it does not merge transitively through suppressed boxes or infer object identity.
"""
import argparse
from dataclasses import asdict, replace
import hashlib
import itertools
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.m3_sensor_lead import LeadCandidate, LeadPoint, SensorLeadFrame, select_lead
from autonomy.m3_sensor_lead_evaluation import evaluate_sensor_leads
from autonomy.m3_single_lead import iou
from autonomy.m3_gap import estimate_gap
from autonomy.m3_raw import SensorMount
from autonomy.sensor_contract import MeasurementOrigin,SimulationClock
from autonomy.types import Source,Stamp,EgoState,Point
from autonomy.route import Route
from autonomy.shadow_metrics import distribution


def suppress_duplicates(candidates, threshold):
    """Sensor boxes only. No default operating threshold, GT, gap, or tracker."""
    if not math.isfinite(threshold) or not 0 < threshold <= 1:
        raise ValueError('IoU threshold must be in (0,1]')
    eligible=[c for c in candidates if c.category=='VEHICLE' and c.confidence>=.10]
    ordered=sorted(eligible,key=lambda c:(-c.confidence,c.index))
    kept=[];suppressed=[]
    for candidate in ordered:
        representative=next((c for c in kept if iou(candidate.bbox,c.bbox)>=threshold),None)
        if representative is None:kept.append(candidate)
        else:suppressed.append(dict(candidate=candidate.index,representative=representative.index,
                                    bbox_iou=iou(candidate.bbox,representative.bbox)))
    return tuple(kept),suppressed


def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))
def lines(path):return [json.loads(x) for x in path.read_text().splitlines()]
def write(folder,name,data):
    (folder/name).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
def area(box):return (box[2]-box[0])*(box[3]-box[1])


def analyze(run,out):
    out.mkdir(parents=True,exist_ok=False)
    # Freeze all run files before reading; replay never writes inside run.
    protected=[dict(path=str(p.relative_to(run)).replace('\\','/'),sha256=hashlib.sha256(p.read_bytes()).hexdigest())
               for p in sorted(run.rglob('*')) if p.is_file()]
    associations=lines(run/'radar-camera-association.jsonl')
    originals={r['camera_frame']:r for r in lines(run/'sensor-lead-observations.jsonl')}
    gt={g['frame']:g for g in read(run/'gt-projection.json')}
    runtime=read(run/'result.json')
    config=read(ROOT/'config/m1_route.json')
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in config['route']])
    raw_mount=runtime['association']['radar_config']['mounting']
    mount=SensorMount(tuple(raw_mount['translation_m']),tuple(raw_mount['rotation_deg']))
    corners=read(run/'front/config.json')['bounding_box_corners']
    policy=read(run/'sensor-lead-policy.json')
    outputs={k:[] for k in ('existing','nms_0.3','nms_0.5','nms_0.7')}
    audit=[];census=[];baseline_differences=[]
    for a in associations:
        f=a['camera_frame'];old=originals[f];e=old['sensor_ego'];stamp=e['stamp']
        ego=EgoState(Point(**e['position']),e['speed_mps'],e['yaw_rad'],Stamp(Source(stamp['source']),stamp['timestamp_s'],stamp['frame'],stamp['valid']))
        camera=MeasurementOrigin(a['camera_sensor_id'],Stamp(Source.SENSOR,a['camera_timestamp_s'],f,True))
        radar=MeasurementOrigin(a['radar_sensor_id'],Stamp(Source.SENSOR,a['radar_timestamp_s'],a['radar_frame'],True))
        validity=a['radar_velocity_validity']
        eligible=all(validity[k] is True for k in ('startup_eligible','raw_packet_valid','raw_velocity_field_valid')) and validity['stamp']['valid'] is True
        frame=SensorLeadFrame(camera,radar,
            tuple(LeadCandidate(c['raw_detection_index'],'VEHICLE',c['confidence'],tuple(c['bbox_xyxy_px'])) for c in a['candidates']),
            tuple(LeadPoint(tuple(p['radar_local_xyz_m']),p['raw']['velocity_mps'],tuple(p['candidate_indices']),p['status']=='AMBIGUOUS') for p in a['points']),eligible,
            a['reason'] if a['status']!='SUCCESS' else None)
        age=old['selection']['diagnostics']['measurement_age_s']
        clock=SimulationClock(a['camera_timestamp_s']+age,f+round(age/.05))
        candidate_rows=[]
        for c in frame.candidates:
            ps=[p for p in frame.points if c.index in p.candidates]
            gap=estimate_gap([p.local_xyz for p in ps],mount,corners,estimator='P10',camera_frame=f,radar_frame=f,ambiguity_present=any(p.ambiguous for p in ps))
            candidate_rows.append(dict(index=c.index,confidence=c.confidence,bbox=c.bbox,area_px2=area(c.bbox),
                p10_gap_m=gap.gap_m,support=len(ps),gt_iou=iou(c.bbox,gt[f]['bbox'])))
        pairs=[dict(a=x.index,b=y.index,iou=iou(x.bbox,y.bbox)) for x,y in itertools.combinations(frame.candidates,2)]
        census.append(dict(frame=f,candidate_count=len(frame.candidates),candidates=candidate_rows,pairs=pairs))
        for name,threshold in (('existing',None),('nms_0.3',.3),('nms_0.5',.5),('nms_0.7',.7)):
            # Never pass candidate_rows/GT into suppression or select_lead.
            kept,suppressed=(frame.candidates,[]) if threshold is None else suppress_duplicates(frame.candidates,threshold)
            chosen=select_lead(replace(frame,candidates=kept),ego,route,mount,corners,
                lane_half_width_m=policy['lane_width_m']/2,clock=clock,max_age_s=policy['max_age_s'])
            selection=json.loads(json.dumps(asdict(chosen)))
            if name=='existing' and selection!=old['selection']:baseline_differences.append(f)
            outputs[name].append(dict(camera_frame=f,radar_frame=a['radar_frame'],timestamp_s=a['camera_timestamp_s'],selection=selection))
            audit.append(dict(frame=f,rule=name,retained_indices=[c.index for c in kept],suppressed=suppressed))
    if baseline_differences:raise ValueError('Baseline mismatch: '+str(baseline_differences))
    summaries={};evaluated={}
    for name,selected in outputs.items():
        evaluated[name],summary=evaluate_sensor_leads(selected,gt)
        summary['iou_frame_counts']={str(t):sum(r['selected_gt_iou']>=t for r in evaluated[name]) for t in (.3,.5,.7)}
        summary['changed_selection_vs_baseline']=sum(r['selection']['candidate_index']!=originals[r['camera_frame']]['selection']['candidate_index'] for r in selected)
        summary['frame7289']=next(r for r in evaluated[name] if r['camera_frame']==7289)
        summary['gap_worsened_frames_excluding_7289']=[r['camera_frame'] for r,b in zip(evaluated[name],evaluated['existing'])
            if r['camera_frame']!=7289 and r['gap_estimate_m'] is not None and abs(r['gap_estimate_m']-r['gt_gap_m'])>abs(b['gap_estimate_m']-b['gt_gap_m'])+1e-12]
        summaries[name]=summary
        write(out,name+'-observations.json',selected)
        write(out,name+'-evaluation.json',evaluated[name])
    worst=next(c for c in census if c['frame']==7289)
    wrong=next(c for c in worst['candidates'] if c['index']==10)
    best=max(worst['candidates'],key=lambda c:c['gt_iou'])
    counts=distribution(c['candidate_count'] for c in census)
    overlap={str(t):dict(pairs=sum(p['iou']>=t for c in census for p in c['pairs']),
        frames=sum(any(p['iou']>=t for p in c['pairs']) for c in census)) for t in (.3,.5,.7)}
    changed=[r['path'] for r in protected if hashlib.sha256((run/r['path']).read_bytes()).hexdigest()!=r['sha256']]
    result=dict(source_run=run.name,frames=len(associations),original_status='FAIL',baseline_exact_match_frames=len(associations),
        candidate_count=counts,confidence=distribution(c['confidence'] for f in census for c in f['candidates']),
        area_px2=distribution(c['area_px2'] for f in census for c in f['candidates']),
        pair_iou=distribution(p['iou'] for f in census for p in f['pairs']),overlap=overlap,
        frame7289_pair=dict(wrong=wrong,gt_best=best,mutual_iou=iou(wrong['bbox'],best['bbox'])),
        variants=summaries,protected_files=len(protected),protected_changed=changed,
        actual_run_count=0,inference_count=0,selection_scope='offline calibration on one existing run; not holdout',
        policy='greedy confidence-ordered direct IoU suppression; no transitive grouping; no default threshold')
    write(out,'candidate-census.json',census);write(out,'suppression-audit.json',audit)
    write(out,'input-manifest.json',protected);write(out,'comparison.json',result)
    print(json.dumps(dict(candidate_count=counts,frame7289_pair=result['frame7289_pair'],
        variants={k:dict(gap=v['gap'],iou=v['iou_frame_counts'],chosen7289=v['frame7289']['candidate_index'],
                        retained=v['valid_lead_frames'],changed=v['changed_selection_vs_baseline']) for k,v in summaries.items()}),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();analyze(args.run,args.out)
