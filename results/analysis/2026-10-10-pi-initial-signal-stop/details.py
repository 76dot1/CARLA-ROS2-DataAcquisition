"""Additional descriptive evidence. No altered ROI or color policy feeds control."""
from pathlib import Path
import json, math, sys
from colorsys import rgb_to_hsv
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text('utf-8-sig').splitlines()]
def save(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2)
candidate=read(HERE/'candidate-series.json');base=read(HERE/'baseline-series.json')
summary=read(HERE/'candidate-summary.json');bs=read(HERE/'baseline-summary.json')
run=ROOT/'results/m3'/summary['run'];frames=lines(run/'signal-frames.jsonl');fm={x['frame']:x for x in frames}
context=[]
for frame in range(35261,35281):
    p=run/'front/images'/f'{frame:08}.bgra';raw=p.read_bytes();roi=fm[frame]['roi'];box=[roi[0]-12,roi[1]-12,roi[2]+12,roi[3]+12]
    assert len(raw)==1280*720*4
    hits=[]
    for y in range(box[1],box[3]):
        for x in range(box[0],box[2]):
            b,g,r=raw[(y*1280+x)*4:(y*1280+x)*4+3];h,s,v=rgb_to_hsv(r/255,g/255,b/255);h*=360
            if 65.001<=h<=170 and s>=.5 and v>=.3:
                hits.append(dict(x=x,y=y,h=h,s=s,v=v,in_roi=roi[0]<=x<roi[2] and roi[1]<=y<roi[3]))
    context.append(dict(source_frame=frame,roi=roi,diagnostic_context=box,context_only_not_control=True,green_support_inside=sum(x['in_roi'] for x in hits),
        green_support_outside=sum(not x['in_roi'] for x in hits),green_points=hits,
        green_bbox=None if not hits else [min(x['x'] for x in hits),min(x['y'] for x in hits),max(x['x'] for x in hits)+1,max(x['y'] for x in hits)+1]))
save('same-frame-spatial-context.json',context)
trajectory=[]
for t in [0,.45,1.05,1.95,2.25,4.5,5.95,6.05]:
    b=min(base,key=lambda x:abs(x['relative_s']-t));c=min(candidate,key=lambda x:abs(x['relative_s']-t))
    assert abs(b['relative_s']-t)<1e-6 and abs(c['relative_s']-t)<1e-6
    keys=['frame','time','relative_s','progress_m','gt_kmh','sensor_kmh','mode','i_before','i_after','throttle','brake','raw_rgb']
    trajectory.append(dict(requested_relative_s=t,alignment='nearest actual sample within 1 microsecond, no interpolation',
        Baseline={k:b[k] for k in keys},Candidate={k:c[k] for k in keys},candidate_minus_baseline_position_m=c['progress_m']-b['progress_m'],candidate_minus_baseline_gt_kmh=c['gt_kmh']-b['gt_kmh']))
save('trajectory-alignment.json',trajectory)
def intervals(rows):
    out=[];part=[]
    for x in rows:
        ok=x['relative_s']>=0 and x['progress_m']<=40.1 and x['target_kmh']==20 and x['mode']=='CRUISE'
        if ok:part.append(x)
        elif part:
            out.append(dict(first=part[0]['frame'],last=part[-1]['frame'],start=part[0]['relative_s'],end_observed=part[-1]['relative_s'],next_boundary=x['relative_s'],
                duration_to_boundary=x['relative_s']-part[0]['relative_s'],start_s=part[0]['progress_m'],end_s=part[-1]['progress_m'],next_mode=x['mode'],next_progress_m=x['progress_m'],samples=len(part)));part=[]
    return out
save('cruise-intervals.json',{name:intervals(rows) for name,rows in [('Baseline',base),('Candidate',candidate)]})
cache=dict(source_frames=[fm[f] for f in [35277,35278,35279]],controls=[])
for r in lines(run/'control.jsonl'):
    if 35278<=r['frame']<=35280:cache['controls'].append({k:r[k] for k in ['frame','time','pose_stamp','raw_rgb_color','signal_age_s','green_count','produced_monotonic','cache_inserted_monotonic','control_consume_monotonic']})
save('cache-transition.json',cache)
save('evidence-limitations.json',dict(exact_source_pixels_missing=[35244,35256,35257,35258,35259,35260],
    no_independent_gt_signal_colors=True,no_gt_phase_elapsed_log=True,no_exact_rendered_camera_pose_rotation_log=True,
    no_offline_reconstructed_trajectory=True,third_cluster_actual_same_frame_green_outside_roi=True))
print('PIXEL CONTEXT',[(x['source_frame'],x['green_support_inside'],x['green_support_outside'],x['green_bbox']) for x in context])
print('TRAJECTORY',[(x['requested_relative_s'],x['Baseline']['progress_m'],x['Candidate']['progress_m'],x['Baseline']['gt_kmh'],x['Candidate']['gt_kmh']) for x in trajectory])
print('INTERVALS',read(HERE/'cruise-intervals.json'))
