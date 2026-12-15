"""Post-run only. Frozen-criteria comparison of two independent original trajectories."""
from pathlib import Path
import json,math,statistics,sys,hashlib
from dataclasses import asdict
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.controller import Controller
from autonomy.types import Stamp,Source,Point,EgoState,MotionTarget,Behavior
def read(p):return json.loads(p.read_text('utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text('utf-8').splitlines()]
def write(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
criteria=read(HERE/'evaluation-criteria.json')
assert hashlib.sha256((HERE/'evaluation-criteria.json').read_bytes()).hexdigest()==read(HERE/'final-preflight.json')['CriteriaSha256']
def groups(rows,pred):
    out=[];part=[]
    for r in rows:
        if pred(r):part.append(r)
        elif part:out.append(part);part=[]
    if part:out.append(part)
    return out
def brief(r):
    if r is None:return None
    return {k:r[k] for k in ('frame','time','relative_s','sensor_kmh','gt_kmh','target_kmh','progress_m','mode','caps','binding','policy','throttle','brake','error_mps','p','i_before','i_used','i_after','i_term','effort','release')}
def pair_switch(a,b):return (a['throttle']>0 and b['brake']>0) or (a['brake']>0 and b['throttle']>0)
comparison={};allrows={}
for label,run in [('Baseline',criteria['baseline']),('Candidate',criteria['run_id'])]:
    folder=ROOT/'results/m3'/run;raw=lines(folder/'control.jsonl');result=read(folder/'result.json')
    ticks={x['frame']:x for x in lines(folder/'signal-ticks.jsonl')};env=result['environment'];policy=result.get('controller_integral_policy','baseline')
    controller=Controller(env['wheelbase_m'],env['max_steer_rad'],integral_policy=policy);rows=[];mismatches=[];calls=0
    def stamp(s):return Stamp(Source(s['source']),s['timestamp_s'],s['frame'],s['valid'])
    for j,r in enumerate(raw):
        e=ticks[r['frame']]['ego'];t=r['target'];ego=EgoState(Point(**e['position']),e['speed_mps'],e['yaw_rad'],stamp(e['stamp']))
        target=MotionTarget(None if t['target'] is None else Point(**t['target']),t['speed_mps'],t['stop_required'],Behavior(t['behavior']),tuple(t['reasons']),stamp(t['stamp']))
        bypass=r['mode'] in ('STARTUP','ABORT');stop=target.stop_required or target.target is None;before=controller.integral;error=target.speed_mps-ego.speed_mps
        decreased=not bypass and not stop and controller.previous_target is not None and target.speed_mps<controller.previous_target-.05
        after_drop=min(0,before) if decreased else before
        release=not bypass and not stop and policy=='release_positive_on_target' and error<=0 and after_drop>0
        used=None if bypass or stop else max(-2.,min(2.,(0. if release else after_drop)+error*.05))
        effort=None if used is None else .55*error+.18*used
        if not bypass:
            cmd=controller.step(ego,target,.05);calls+=1
            if any(getattr(cmd,k)!=r['command'][k] for k in ('steer','throttle','brake')) or asdict(cmd.stamp)!=r['command']['stamp']:mismatches.append(r['frame'])
        rows.append(dict(frame=r['frame'],time=r['time'],relative_s=0.,sensor_kmh=ego.speed_mps*3.6,gt_kmh=r['evaluation_only']['ego']['speed_mps']*3.6,
            target_kmh=target.speed_mps*3.6,progress_m=r['progress_m'],mode=r['mode'],caps=r['caps'],binding=r['binding'],policy=r.get('controller_integral_policy','baseline'),
            throttle=r['command']['throttle'],brake=r['command']['brake'],steer=r['command']['steer'],error_mps=error,p=.55*error,
            i_before=before,i_used=used,i_after=controller.integral,i_term=None if used is None else .18*used,effort=effort,release=release,target_drop=decreased,
            next_dt=raw[j+1]['time']-r['time'] if j+1<len(raw) else 0.,returned=r['returned'],cycle_completed=r['cycle_completed']))
    assert not mismatches,mismatches
    start=next((x for x in rows if x['mode'] not in ('STARTUP','ABORT','SAFETY_STOP') and x['throttle']>0 and x['returned'] and x['cycle_completed']),None)
    assert start is not None,'No acceleration; cannot compare'
    for r in rows:r['relative_s']=r['time']-start['time']
    initial=[]
    for x in rows[rows.index(start):]:
        if x['progress_m']>40.1 or x['target_kmh']!=20 or x['mode']!='CRUISE':break
        initial.append(x)
    nxt=rows[rows.index(initial[-1])+1] if initial and rows.index(initial[-1])+1<len(rows) else None
    comparable=bool(initial and initial[0]['progress_m']<=.01 and nxt and nxt['progress_m']>40.1)
    gt_reach=next((x for x in initial if x['gt_kmh']>=20),None);sensor_reach=next((x for x in initial if x['sensor_kmh']>=20),None)
    errors=[x['gt_kmh']-x['target_kmh'] for x in initial if gt_reach and x['time']>=gt_reach['time']]
    switches=[dict(time=b['time'],from_frame=a['frame'],to_frame=b['frame'],from_throttle=a['throttle'],from_brake=a['brake'],to_throttle=b['throttle'],to_brake=b['brake']) for a,b in zip(initial,initial[1:]) if pair_switch(a,b)]
    window_max=max((sum(s['time']<=v['time']<s['time']+1 for v in switches) for s in switches),default=0)
    episodes=[]
    for part in groups(initial,lambda x:x['sensor_kmh']>=x['target_kmh']):
        first=initial.index(part[0]);last=initial.index(part[-1]);boundary_count=0
        if first:boundary_count+=pair_switch(initial[first-1],part[0])
        if last+1<len(initial):boundary_count+=pair_switch(part[-1],initial[last+1])
        episodes.append(dict(first=brief(part[0]),last=brief(part[-1]),boundary_switches=boundary_count))
    exceed=[]
    for part in groups(initial,lambda x:x['gt_kmh']>20):
        j=rows.index(part[-1]);exceed.append(dict(first=brief(part[0]),last=brief(part[-1]),next=brief(rows[j+1] if j+1<len(rows) else None),samples=len(part),span_s=part[-1]['time']-part[0]['time'],zoh_s=sum(x['next_dt'] for x in part)))
    unnecessary=groups(initial,lambda x:x['brake']>0 and max(x['sensor_kmh'],x['gt_kmh'])<=x['target_kmh']-.5)
    stable=groups(initial,lambda x:abs(x['gt_kmh']-x['target_kmh'])<=.5)
    settled=next((p for p in stable if p[-1]['time']-p[0]['time']>=1.),None)
    peak=max(initial,key=lambda x:x['gt_kmh']);sensor_peak=max(initial,key=lambda x:x['sensor_kmh'])
    metrics=dict(run_id=run,policy=policy,raw_sha256=hashlib.sha256((folder/'control.jsonl').read_bytes()).hexdigest(),rows=len(rows),replayed_commands=calls,replay_mismatches=mismatches,
        comparable=comparable,initial_samples=len(initial),initial_first=brief(initial[0]),initial_last=brief(initial[-1]),first_throttle=brief(start),
        first_gt_reach=brief(gt_reach),first_sensor_reach=brief(sensor_reach),first_gt_exceed=brief(next((x for x in initial if x['gt_kmh']>20),None)),
        gt_peak_kmh=peak['gt_kmh'],sensor_peak_kmh=sensor_peak['sensor_kmh'],peak=brief(peak),sensor_peak=brief(sensor_peak),
        whole_gt_peak=brief(max(rows,key=lambda x:x['gt_kmh'])),whole_sensor_peak=brief(max(rows,key=lambda x:x['sensor_kmh'])),
        max_excess_kmh=max(0.,peak['gt_kmh']-20),max_excess_percent=max(0.,(peak['gt_kmh']/20-1)*100),
        gt_exceed_zoh_s=sum(x['next_dt'] for x in initial if x['gt_kmh']>20),sensor_exceed_zoh_s=sum(x['next_dt'] for x in initial if x['sensor_kmh']>20),
        exceed_episodes=exceed,gt_reach_s=None if not gt_reach else gt_reach['relative_s'],sensor_reach_s=None if not sensor_reach else sensor_reach['relative_s'],
        tracking_samples=len(errors),mae_kmh=statistics.fmean(abs(x) for x in errors) if errors else None,rmse_kmh=math.sqrt(statistics.fmean(x*x for x in errors)) if errors else None,
        direct_switches=len(switches),switches=switches,max_switches_in_1s=window_max,sensor_exceed_episodes=episodes,
        max_episode_boundary_switches=max((p['boundary_switches'] for p in episodes),default=0),unnecessary_brake_episodes=len(unnecessary),unnecessary_brake_samples=sum(len(p) for p in unnecessary),
        first_brake=brief(next((x for x in initial if x['brake']>0),None)),releases=[brief(x) for x in rows if x['release']],
        settling_start=brief(settled[0] if settled else None),settling_hold_s=None if settled is None else settled[-1]['time']-settled[0]['time'],
        longest_in_band_span_s=max((p[-1]['time']-p[0]['time'] for p in stable),default=0),
        settling_status='OBSERVED' if settled else 'NOT_SETTLED' if initial[-1]['time']-initial[0]['time']>=1 else 'NOT_EXERCISED')
    comparison[label]=metrics;allrows[label]=rows;write(label.lower()+'-speed-series.json',rows)
base=comparison['Baseline'];cand=comparison['Candidate']
def verdict(v):return 'PASS' if v else 'FAIL'
checks=dict(gt_peak=verdict(cand['gt_peak_kmh']<=criteria['gt_peak_limit_kmh']),sensor_peak=verdict(cand['sensor_peak_kmh']<=criteria['sensor_peak_limit_kmh']),
    gt_exceed_zoh=verdict(cand['gt_exceed_zoh_s']<=criteria['gt_exceed_zoh_limit_s']),reach=verdict(cand['gt_reach_s'] is not None and cand['gt_reach_s']<=criteria['reach_limit_s']),
    mae=verdict(cand['mae_kmh'] is not None and round(cand['mae_kmh'],6)<=criteria['mae_limit_kmh']),
    rmse=verdict(cand['rmse_kmh'] is not None and round(cand['rmse_kmh'],6)<=criteria['rmse_limit_kmh']),
    unnecessary_brake=verdict(cand['unnecessary_brake_episodes']==0),oscillation_window=verdict(cand['max_switches_in_1s']<4),oscillation_episode=verdict(cand['max_episode_boundary_switches']<=2))
if not base['comparable'] or not cand['comparable']:checks={k:'NOT_EVALUATED' for k in checks}
comparison['checks']=checks;comparison['criteria_sha256']=hashlib.sha256((HERE/'evaluation-criteria.json').read_bytes()).hexdigest()
write('speed-comparison.json',comparison)
print(json.dumps({label:{k:s[k] for k in ('gt_peak_kmh','sensor_peak_kmh','gt_exceed_zoh_s','gt_reach_s','mae_kmh','rmse_kmh','direct_switches','max_switches_in_1s','unnecessary_brake_episodes','settling_status','comparable')} for label,s in [('Baseline',base),('Candidate',cand)]},indent=2))
print(json.dumps(checks,indent=2))
