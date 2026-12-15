"""Two-way immutable B4G replay: original vs point-level static lane corridor.
No CARLA, inference, NMS, new width, support-count/coherence rule or GT filter.
"""
from dataclasses import asdict,replace
import argparse,csv,hashlib,json,math
from pathlib import Path
from analyze_m3_lead_duplicates import (ROOT,read,lines,write,LeadCandidate,LeadPoint,
    SensorLeadFrame,select_lead,evaluate_sensor_leads,SensorMount,MeasurementOrigin,
    SimulationClock,Source,Stamp,EgoState,Point,Route,distribution)
from autonomy.m3_sensor_lead import _project_all
from autonomy.m3_radar_camera import radar_to_camera
from autonomy.m3_gap import IDENTITY_MOUNT


def point_lane(local,ego,route,mount,half_width):
    """Sensor-only project coordinates; longitudinal is ego-origin x, not gap."""
    x,y,z=radar_to_camera(local,mount,IDENTITY_MOUNT)
    c,s=math.cos(ego.yaw_rad),math.sin(ego.yaw_rad)
    world=Point(ego.position.x_m+c*x+s*y,ego.position.y_m+s*x-c*y,ego.position.z_m+z)
    p=_project_all(route,world);e=_project_all(route,ego.position)
    inside=abs(p.lateral)<=half_width and p.distance<=half_width
    return dict(ego_longitudinal_m=x,ego_lateral_left_m=-y,ego_height_m=z,
        world_x_m=world.x_m,world_y_m=world.y_m,route_s_m=p.s,route_segment=p.segment,
        lane_center_offset_m=p.lateral,route_distance_m=p.distance,
        forward=x>0 and p.s>e.s,corridor_inside=inside,lane_width_m=half_width*2,
        allowed_half_width_m=half_width,keep=inside and x>0 and p.s>e.s)


def analyze(run,out):
    out.mkdir(parents=True,exist_ok=False)
    original_manifest=read(ROOT/'results/m3/m3b4g-20260923/run-original-manifest.json')
    def changed():return [r['path'] for r in original_manifest if hashlib.sha256((run/r['path']).read_bytes()).hexdigest()!=r['sha256']]
    if changed():raise ValueError('Original evidence changed before replay')
    source=read(run/'result.json')['source_hashes']
    if hashlib.sha256((ROOT/'config/m1_route.json').read_bytes()).hexdigest()!=source['config/m1_route.json']:
        raise ValueError('Route differs from actual run')
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in read(ROOT/'config/m1_route.json')['route']])
    policy=read(run/'sensor-lead-policy.json');half=policy['lane_width_m']/2
    m=read(run/'result.json')['association']['radar_config']['mounting']
    mount=SensorMount(tuple(m['translation_m']),tuple(m['rotation_deg']))
    corners=read(run/'front/config.json')['bounding_box_corners'];front=max(p[0] for p in corners)
    originals={r['camera_frame']:r for r in lines(run/'sensor-lead-observations.jsonl')}
    gt={r['frame']:r for r in read(run/'gt-projection.json')}
    output={'baseline':[],'point_lane':[]};diagnostics=[];counts=[]
    for a in lines(run/'radar-camera-association.jsonl'):
        f=a['camera_frame'];o=originals[f];e=o['sensor_ego'];es=e['stamp']
        ego=EgoState(Point(**e['position']),e['speed_mps'],e['yaw_rad'],Stamp(Source(es['source']),es['timestamp_s'],es['frame'],es['valid']))
        cam=MeasurementOrigin(a['camera_sensor_id'],Stamp(Source.SENSOR,a['camera_timestamp_s'],f,True))
        rad=MeasurementOrigin(a['radar_sensor_id'],Stamp(Source.SENSOR,a['radar_timestamp_s'],a['radar_frame'],True))
        v=a['radar_velocity_validity'];eligible=all(v[k] is True for k in ('startup_eligible','raw_packet_valid','raw_velocity_field_valid')) and v['stamp']['valid'] is True
        points=tuple(LeadPoint(tuple(p['radar_local_xyz_m']),p['raw']['velocity_mps'],tuple(p['candidate_indices']),p['status']=='AMBIGUOUS') for p in a['points'])
        frame=SensorLeadFrame(cam,rad,tuple(LeadCandidate(c['raw_detection_index'],'VEHICLE',c['confidence'],tuple(c['bbox_xyxy_px'])) for c in a['candidates']),points,eligible,a['reason'])
        keep=[];record=[]
        for i,p in enumerate(points):
            d=point_lane(p.local_xyz,ego,route,mount,half);raw=a['points'][i]
            record.append(dict(frame=f,radar_index=raw['radar_detection_index'],candidate_indices=list(p.candidates),
                depth_m=raw['raw']['depth_m'],radial_velocity_mps=p.radial_velocity,
                bumper_clearance_m=d['ego_longitudinal_m']-front,**d))
            if d['keep']:keep.append(p)
        diagnostics.extend(record)
        counts.append(dict(frame=f,all_points=len(points),all_removed=sum(not d['keep'] for d in record),
            bbox_points=sum(bool(d['candidate_indices']) for d in record),
            bbox_removed=sum(bool(d['candidate_indices']) and not d['keep'] for d in record)))
        age=o['selection']['diagnostics']['measurement_age_s'];clock=SimulationClock(a['camera_timestamp_s']+age,f+round(age/.05))
        for name,packet in (('baseline',frame),('point_lane',replace(frame,points=tuple(keep)))):
            chosen=select_lead(packet,ego,route,mount,corners,lane_half_width_m=half,clock=clock,max_age_s=policy['max_age_s'])
            s=json.loads(json.dumps(asdict(chosen)))
            if name=='baseline' and s!=o['selection']:raise ValueError('Baseline selection differs')
            output[name].append(dict(camera_frame=f,radar_frame=f,timestamp_s=a['camera_timestamp_s'],selection=s))
    summaries={};evaluations={}
    for name,rows in output.items():
        evaluated,summary=evaluate_sensor_leads(rows,gt);evaluations[name]=evaluated
        summary['iou_counts']={str(t):sum(r['selected_gt_iou']>=t for r in evaluated) for t in (.3,.5,.7)}
        summary['frame7289']=next(r for r in evaluated if r['camera_frame']==7289)
        summaries[name]=summary
        write(out,name+'-observations.json',rows);write(out,name+'-evaluation.json',evaluated)
    changes=[]
    for b,c in zip(evaluations['baseline'],evaluations['point_lane']):
        changes.append(dict(frame=b['camera_frame'],baseline_candidate=b['candidate_index'],filtered_candidate=c['candidate_index'],
            baseline_support=b['diagnostics']['supporting_point_count'],filtered_support=c['diagnostics']['supporting_point_count'],
            abs_error_increase=(abs(c['gap_estimate_m']-c['gt_gap_m'])-abs(b['gap_estimate_m']-b['gt_gap_m'])) if c['gap_estimate_m'] is not None else None))
    result=dict(frames=len(originals),baseline_exact_match_frames=len(originals),lane_policy=policy,variants=summaries,
        totals={k:sum(r[k] for r in counts) for k in ('all_points','all_removed','bbox_points','bbox_removed')},
        per_frame_removal=distribution(r['bbox_removed'] for r in counts),
        frame7289_points=[d for d in diagnostics if d['frame']==7289 and (10 in d['candidate_indices'] or 1 in d['candidate_indices'])],
        other78_worsened=[r for r in changes if r['frame']!=7289 and r['abs_error_increase'] is not None and r['abs_error_increase']>1e-12],
        original_files=len(original_manifest),original_changed=changed(),actual_runs=0,inference_calls=0,
        conclusion='point-level lane relevance insufficient; no operating width adjustment or support/coherence implementation')
    write(out,'comparison.json',result);write(out,'point-audit.json',diagnostics);write(out,'per-frame-counts.json',counts);write(out,'selection-changes.json',changes)
    # Twenty candidate-point memberships (five + fifteen); shared points are explicit.
    table=[dict(candidate=c,**{k:v for k,v in p.items() if k!='candidate_indices'}) for c in (10,1) for p in result['frame7289_points'] if c in p['candidate_indices']]
    with (out/'frame7289-points.csv').open('w',newline='',encoding='utf-8-sig') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(table[0]));writer.writeheader();writer.writerows(table)
    print(json.dumps(dict(totals=result['totals'],variants={k:dict(gap=s['gap'],valid=s['valid_lead_frames'],iou=s['iou_counts'],frame7289=s['frame7289']) for k,s in summaries.items()},point0=result['frame7289_points'][0]),indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();analyze(a.run,a.out)
