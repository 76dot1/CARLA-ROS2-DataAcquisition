"""Saved-log signal/behavior/controller reconstruction; no simulator/runtime use."""
from pathlib import Path
import json, math, sys, hashlib, importlib.abc
from dataclasses import asdict
from collections import Counter
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
class NoRuntime(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'carla','rclpy','torch','rfdetr'}:raise RuntimeError('FORBIDDEN_RUNTIME_IMPORT '+fullname)
sys.meta_path.insert(0,NoRuntime());sys.path.insert(0,str(ROOT/'src'))
from autonomy.controller import Controller
from autonomy.m3_urban_ego import UrbanEgoControl,UrbanSignalSample
from autonomy.m3_signal_shadow import roi_pixels,hsv_pixels,sensor_roi
from autonomy.m3_signal_color import classify
from autonomy.m3_raw import RgbSpec
from autonomy.m3_follow import follow_stamp_fresh
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Stamp,Source,Point,EgoState,TrafficSignalObservation,Signal,MotionTarget,Behavior
def read(p):return json.loads(p.read_text('utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text('utf-8-sig').splitlines() if x]
def save(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
def stamp(x):return Stamp(Source(x['source']),x['timestamp_s'],x['frame'],x['valid'])
def ego(x):return EgoState(Point(**x['position']),x['speed_mps'],x['yaw_rad'],stamp(x['stamp']))
def obs(x):return TrafficSignalObservation(x['relevant'],Signal(x['state']),x['stop_line_distance_m'],stamp(x['stamp']))
def group(items,pred):
    out=[];part=[]
    for r in items:
        if pred(r):part.append(r)
        elif part:out.append(part);part=[]
    if part:out.append(part)
    return out
def reason(r,s):
    if s is None or s['error'] or not s['observation']['stamp']['valid']:return 'OBSERVATION_INVALID_OR_MISSING'
    if s['observation']['state']=='unknown':return 'RGB_VALID_UNKNOWN'
    if s['observation']['state']=='green' and r['green_count']==1:return 'GREEN1_CONFIRMATION_WAIT'
    return 'OTHER_CONFIRMED_REASON'
policy=read(ROOT/'config/m3_signal_hsv_temporary.json')
runs={};validation={};pixel_out={};early=[]
for label,run_id in [('Baseline','m3urban-20261010-endpoint-01'),('Candidate','m3urban-20261010-endpoint-pi-release-01')]:
    folder=ROOT/'results/m3'/run_id
    raw=lines(folder/'control.jsonl');frames=lines(folder/'signal-frames.jsonl');ticks={r['frame']:r for r in lines(folder/'signal-ticks.jsonl')}
    frame_map={(r['signal_id'],r['frame']):r for r in frames};assert len(frame_map)==len(frames)
    result=read(folder/'result.json');env=result['environment'];plan=read(folder/'scenario.json');bindings=read(folder/'registered-targets.json')['bindings']
    binding_map={b['identity']:b for b in bindings};document=read(ROOT/plan['route_file'])
    front=max(x[0] for x in env['front_shadow']['bounding_box_corners'])
    selected_policy=result.get('controller_integral_policy','baseline')
    ctrl=Controller(env['wheelbase_m'],env['max_steer_rad'],integral_policy=selected_policy)
    full=UrbanEgoControl(document,bindings,ctrl,front)
    counter=Controller(env['wheelbase_m'],env['max_steer_rad'],integral_policy='baseline')
    start=next(r for r in raw if r['mode']=='CRUISE' and r['command']['throttle']>0)
    inventory={}
    for inv in folder.rglob('inventory.jsonl'):
        for r in lines(inv):
            if r.get('encoding')=='BGRA8' and 'file' in r:
                p=inv.parent/r['file'];assert p.is_file()
                assert hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
                inventory.setdefault(r['frame'],[]).append((p,r))
    pixels=[]
    for s in frames:
        if s['roi'] is not None and not s['error']:
            e=ticks[s['frame']]['ego'];assert e is not None
            projected=sensor_roi(binding_map[s['signal_id']]['target']['lamp_world_points'],ego(e),RgbSpec(1280,720,90),s['frame'],s['time'])
            assert list(projected)==s['roi'],('ROI_REPROJECTION',label,s['frame'])
            area=(s['roi'][2]-s['roi'][0])*(s['roi'][3]-s['roi'][1])
            supported=[k for k,n in s['support'].items() if n>=policy['minimum_pixels'] and n/area>=policy['minimum_fraction']]
            assert (supported[0].lower() if len(supported)==1 else 'unknown')==s['observation']['state']
            for p,meta in inventory.get(s['frame'],[]):
                assert meta['timestamp_s']==s['time'];data=p.read_bytes()
                hsv=hsv_pixels(roi_pixels(data,meta['width'],s['roi']))
                calculated={k:sum(sat>=policy['min_saturation'] and val>=policy['min_value'] and (lo<=h<=hi if lo<hi else h>=lo or h<=hi) for h,sat,val in hsv) for k,(lo,hi) in policy['hue_bands'].items()}
                assert calculated==s['support'] and classify(hsv,policy,policy['min_saturation'],policy['min_value']).lower()==s['observation']['state']
                green_band=[(h,sat,v) for h,sat,v in hsv if 65.001<=h<=170]
                green_sv=[(h,sat,v) for h,sat,v in green_band if sat>=.5]
                pixels.append(dict(frame=s['frame'],time=s['time'],file=p.relative_to(ROOT).as_posix(),sha256=meta['sha256'],roi=s['roi'],area=area,
                    state=s['observation']['state'],support=calculated,needed_pixels=max(policy['minimum_pixels'],math.ceil(area*policy['minimum_fraction'])),
                    sv_pass_pixels=sum(sat>=.5 and v>=.3 for h,sat,v in hsv),hue_green_pixels=len(green_band),green_hue_s_pass=len(green_sv),
                    green_hue_s_pass_v_max=max((v for h,sat,v in green_sv),default=None),
                    green_hue_s_pass_v_top=sorted((v for h,sat,v in green_sv),reverse=True)[:8],
                    all_pixel_hsv=hsv))
    pixel_out[label]=pixels
    series=[];mismatches=[];joins=[];all_safety=[];counter_diff=[]
    for j,r in enumerate(raw):
        identity=r['source_signal_id'];pf=r['pose_stamp'];s=frame_map.get((identity,pf['frame'])) if pf else None
        sample=None
        if s:
            sample=UrbanSignalSample(obs(s['observation']),stamp(s['pose_stamp']),tuple(s['roi']) if s['roi'] else None,s['support'],s['produced_monotonic'],s['error'],s['signal_id'],s['actor_id'],s['cache_inserted_monotonic'])
            valid_join=(r['raw_rgb_color']==s['observation']['state'] and r['cache_actor_id']==s['actor_id'] and r['cache_target_identity']==identity
                        and r['pose_stamp']==s['pose_stamp'] and r['produced_monotonic']==s['produced_monotonic'] and r['cache_inserted_monotonic']==s['cache_inserted_monotonic']
                        and s['produced_monotonic']<=s['cache_inserted_monotonic']<=r['control_consume_monotonic'])
            if not valid_join:joins.append(r['frame'])
        e=ego(ticks[r['frame']]['ego']);clock=SimulationClock(timestamp_s=r['time'],frame=r['frame'])
        i_before=ctrl.integral;prev_target=ctrl.previous_target
        cmd,out=full.step(e,{identity:sample} if sample else {},clock,startup=r['mode']=='STARTUP')
        out=json.loads(json.dumps(out))  # Same JSON boundary used by the original runner.
        for field in ['signal','raw_rgb_color','signal_age_s','pose_stamp','green_count','retired_signals','progress_m','front_s','remaining_m','caps','binding','target','mode','input_error','abort','command']:
            if out[field]!=r[field]:mismatches.append(dict(frame=r['frame'],field=field,expected=r[field],replayed=out[field]))
        t=r['target'];target=MotionTarget(None if t['target'] is None else Point(**t['target']),t['speed_mps'],t['stop_required'],Behavior(t['behavior']),tuple(t['reasons']),stamp(t['stamp']))
        bypass=r['mode'] in ('STARTUP','ABORT')
        alt=None if bypass else counter.step(e,target,.05)
        if alt is not None and asdict(alt)!=r['command']:counter_diff.append(r['frame'])
        error=t['speed_mps']-e.speed_mps
        after_drop=min(0.,i_before) if prev_target is not None and t['speed_mps']<prev_target-.05 else i_before
        released=not bypass and not t['stop_required'] and t['target'] is not None and selected_policy=='release_positive_on_target' and error<=0 and after_drop>0
        item=dict(frame=r['frame'],time=r['time'],relative_s=r['time']-start['time'],mode=r['mode'],target_kmh=t['speed_mps']*3.6,sensor_kmh=e.speed_mps*3.6,
            gt_kmh=r['evaluation_only']['ego']['speed_mps']*3.6,progress_m=r['progress_m'],throttle=r['command']['throttle'],brake=r['command']['brake'],
            raw_rgb=r['raw_rgb_color'],signal=r['signal']['state'],green_count=r['green_count'],identity=identity,
            i_before=i_before,i_after=ctrl.integral,release_reconstructed=released,
            baseline_replay_command=None if alt is None else asdict(alt),baseline_replay_i=counter.integral,
            next_dt=raw[j+1]['time']-r['time'] if j+1<len(raw) else 0.)
        series.append(item)
        if r['mode']=='SAFETY_STOP':
            category=reason(r,s);all_safety.append(dict(frame=r['frame'],identity=identity,category=category,raw_rgb=r['raw_rgb_color'],source_frame=pf['frame']))
            if label=='Candidate' and r['frame']<35355:
                assert s is not None
                a=(s['roi'][2]-s['roi'][0])*(s['roi'][3]-s['roi'][1]) if s['roi'] else None
                detail=dict(**item,classification=category,source_frame=s['frame'],source_timestamp=s['time'],source_age_s=r['signal_age_s'],
                    static_xodr=identity,actor_id=s['actor_id'],target_name='A' if identity=='467' else 'B',raw_observation=s['observation'],
                    raw_valid=s['observation']['stamp']['valid'],invalid_reason=s['error'],roi=s['roi'],roi_area=a,support=s['support'],
                    supported_colors=[k for k,n in s['support'].items() if n>=1 and n/a>=.01],
                    source_pose_stamp=s['pose_stamp'],same_frame_pose=s['pose_stamp']['frame']==s['frame'] and s['pose_stamp']['timestamp_s']==s['time'],
                    fresh=follow_stamp_fresh(stamp(s['observation']['stamp']),clock),image_files=[p.relative_to(ROOT).as_posix() for p,m in inventory.get(s['frame'],[])],
                    produced_monotonic=s['produced_monotonic'],cache_inserted_monotonic=s['cache_inserted_monotonic'],control_consume_monotonic=r['control_consume_monotonic'],
                    final_observation=r['signal'],behavior=t['behavior'],direct_reasons=t['reasons'],binding=r['binding'],caps=r['caps'],front_s=r['front_s'],remaining_m=r['remaining_m'],
                    attempted=r['attempted'],returned=r['returned'],cycle_completed=r['cycle_completed'])
                early.append(detail)
    assert not joins and not mismatches,(label,joins,mismatches[:10])
    if label=='Baseline':assert not counter_diff
    safety_groups=[]
    for part in group(series,lambda x:x['mode']=='SAFETY_STOP'):
        safety_groups.append(dict(first=part[0]['frame'],last=part[-1]['frame'],samples=len(part),start_s=part[0]['time'],last_s=part[-1]['time'],
            relative_start_s=part[0]['relative_s'],observed_span_s=part[-1]['time']-part[0]['time'],command_zoh_s=sum(x['next_dt'] for x in part),nominal_sample_time_s=len(part)*.05,
            sensor_before_kmh=series[series.index(part[0])-1]['sensor_kmh'],sensor_last_kmh=part[-1]['sensor_kmh'],
            integral_before=part[0]['i_before'],integral_after=part[-1]['i_after']))
    transitions=[]
    for identity in ['467','461']:
        fs=[s for s in frames if s['signal_id']==identity];last=None
        for s in fs:
            state=(s['observation']['state'],s['observation']['stamp']['valid'],s['error'])
            if state!=last:
                e=ticks[s['frame']]['ego']
                transitions.append(dict(identity=identity,source_frame=s['frame'],source_time=s['time'],from_first_throttle_s=s['time']-start['time'],state=state,
                    roi=s['roi'],support=s['support'],sensor_position=None if e is None else e['position'],
                    control_frames=[r['frame'] for r in raw if r['source_signal_id']==identity and r['pose_stamp'] and r['pose_stamp']['frame']==s['frame']]))
                last=state
    freq={}
    for identity in ['467','461']:
        fs=[s for s in frames if s['signal_id']==identity];consumed=[r for r in raw if r['source_signal_id']==identity]
        freq[identity]=dict(raw_samples=len(fs),raw_valid_unknown=sum(s['observation']['stamp']['valid'] and s['observation']['state']=='unknown' for s in fs),
            raw_invalid=sum(not s['observation']['stamp']['valid'] for s in fs),control_samples=len(consumed),
            consumed_raw_unknown=sum(r['raw_rgb_color']=='unknown' for r in consumed),
            safety_categories=dict(Counter(s['category'] for s in all_safety if s['identity']==identity)))
    runs[label]=dict(run=run_id,first_throttle=start,series=series,signal_transitions=transitions,signal_frequency=freq,safety=all_safety,safety_groups=safety_groups,
        first_green2=next(r for r in raw if r['green_count']==2),
        a_retire=next(r for r in raw if r['retired_signals']==1),
        first_gt20=next(x for x in series if x['gt_kmh']>=20),gt_peak=max(series,key=lambda x:x['gt_kmh']),
        first_release=next((x for x in series if x['release_reconstructed']),None),
        counterfactual_command_different_frames=counter_diff)
    validation[label]=dict(control_rows=len(raw),controller_calls=sum(r['mode'] not in ('STARTUP','ABORT') for r in raw),
        replayed_fields=16,full_pipeline_mismatches=mismatches,source_join_errors=joins,roi_reprojected=sum(s['roi'] is not None and not s['error'] for s in frames),
        exact_saved_image_classifications=len(pixels),gt_color_labels=dict(Counter(t['label_scope'] for t in ticks.values())),baseline_command_different_count=len(counter_diff))
    save(label.lower()+'-series.json',series)
    save(label.lower()+'-signal-frames.json',frames)
    save(label.lower()+'-summary.json',{k:v for k,v in runs[label].items() if k!='series'})
assert [r['frame'] for r in early]==[35245,*range(35257,35263),*range(35275,35281)]
assert Counter(r['classification'] for r in early)=={'GREEN1_CONFIRMATION_WAIT':3,'RGB_VALID_UNKNOWN':10}
assert all(r['same_frame_pose'] and r['fresh'] and r['raw_valid'] and r['invalid_reason'] is None for r in early)
assert all(r['throttle']==0 and r['brake']==1 and r['i_after']==0 for r in early)
assert all(r['returned'] and r['cycle_completed'] for r in early)
save('initial-13-samples.json',early);save('pixel-diagnostics.json',pixel_out);save('validation.json',validation)
save('summary.json',dict(analysis_result='B — PARTIALLY_CONFIRMED',existing_actual='FUNCTIONAL PASS / PERFORMANCE NOT_EVALUATED / OVERALL D unchanged',
    initial_categories=dict(Counter(r['classification'] for r in early)),unique_sources=len({r['source_frame'] for r in early}),
    early_groups=[g for g in runs['Candidate']['safety_groups'] if g['first']<35355],
    raw_unknown_unique_sources=len({r['source_frame'] for r in early if r['classification']=='RGB_VALID_UNKNOWN'}),
    raw_unknown_control_samples_with_exact_image=sum(bool(r['image_files']) for r in early if r['classification']=='RGB_VALID_UNKNOWN'),
    raw_unknown_unique_sources_with_exact_image=len({r['source_frame'] for r in early if r['classification']=='RGB_VALID_UNKNOWN' and r['image_files']}),
    first_release=runs['Candidate']['first_release'],first_gt20=runs['Candidate']['first_gt20'],candidate_gt_peak=runs['Candidate']['gt_peak'],
    first_baseline_command_difference_on_candidate_inputs=runs['Candidate']['counterfactual_command_different_frames'][0],
    runtime_modules_loaded=[x for x in ('carla','rclpy','torch','rfdetr') if x in sys.modules],actual_runs=0))
print(json.dumps(validation,indent=2));print(json.dumps(read(HERE/'summary.json'),indent=2))
