"""Descriptive metrics only; cannot replace the frozen incomparable primary window."""
from pathlib import Path
from collections import Counter
import json,math,statistics,hashlib
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text('utf-8').splitlines()]
def save(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
def groups(rows,pred):
    g=[];part=[]
    for r in rows:
        if pred(r):part.append(r)
        elif part:g.append(part);part=[]
    if part:g.append(part)
    return g
def event(x):return None if x is None else {k:x[k] for k in ['frame','time','relative_s','sensor_kmh','gt_kmh','target_kmh','progress_m','mode','policy','throttle','brake','caps','binding','i_before','i_after','i_used','i_term','p','effort','release']}
def mean(x):return statistics.fmean(x) if x else None
comparisons={};inputs={}
for label,run in [('Baseline','m3urban-20261010-endpoint-01'),('Candidate','m3urban-20261010-endpoint-pi-release-01')]:
    folder=ROOT/'results/m3'/run;r=read(folder/'result.json');raw=lines(folder/'control.jsonl')
    rows=read(HERE/(label.lower()+'-speed-series.json'));bodies=read(folder/'body-supervision.json');ticks=read(folder/'tick-requests.json')
    for name in ['result.json','control.jsonl','signal-ticks.jsonl','signal-frames.jsonl','body-supervision.json','tick-requests.json','scenario.json','post.json','pre.json','sensors/sensor-settings.json']:
        inputs[(folder/name).relative_to(ROOT).as_posix()]=hashlib.sha256((folder/name).read_bytes()).hexdigest()
    entire=[x for x in rows if x['relative_s']>=0 and x['progress_m']<=40.1]
    normal=[x for x in entire if x['mode']=='CRUISE' and x['target_kmh']==20]
    reach=next((x for x in normal if x['gt_kmh']>=20),None);sreach=next((x for x in normal if x['sensor_kmh']>=20),None)
    post=[x for x in normal if reach and x['time']>=reach['time']];errors=[x['gt_kmh']-20 for x in post]
    switch=[b for a,b in zip(entire,entire[1:]) if a['mode']==b['mode']=='CRUISE' and ((a['throttle']>0 and b['brake']>0) or (a['brake']>0 and b['throttle']>0))]
    unnecessary=groups(entire,lambda x:x['mode']=='CRUISE' and x['target_kmh']==20 and x['brake']>0 and max(x['sensor_kmh'],x['gt_kmh'])<=19.5)
    excess=[]
    for part in groups(entire,lambda x:x['gt_kmh']>20):
        idx=rows.index(part[-1]);excess.append(dict(first=event(part[0]),last_above=event(part[-1]),next=event(rows[idx+1]),samples=len(part),span_s=part[-1]['time']-part[0]['time'],zoh_s=sum(x['next_dt'] for x in part)))
    stable=groups(entire,lambda x:x['mode']=='CRUISE' and x['target_kmh']==20 and abs(x['gt_kmh']-20)<=.5)
    exact=[x['previous_request_interval_ns'] for x in ticks if x.get('previous_request_interval_ns') is not None]
    stages={}
    for ident,label2 in [('467','A'),('461','B')]:
        holds=groups(raw,lambda x:x['signal_id']==ident and x['raw_rgb_color']=='red' and x['mode']=='STOP_SIGNAL' and 'signal' in x['binding'] and x['sensor_speed_mps']<=.2 and x['evaluation_only']['ego']['speed_mps']<=.2)
        def pick(pred):return next((x for x in raw if pred(x)),None)
        def brief(x):return None if x is None else dict(frame=x['frame'],time=x['time'],progress_m=x['progress_m'],sensor_kmh=x['sensor_speed_mps']*3.6,gt_kmh=x['evaluation_only']['ego']['speed_mps']*3.6,green_count=x['green_count'],throttle=x['command']['throttle'])
        lastred=holds[-1][-1]['frame'] if holds else -1
        restart=pick(lambda x:x['frame']>lastred and x['signal_id']==ident and x['raw_rgb_color']=='green' and x['green_count']>=2 and x['command']['throttle']>0)
        stages[label2]=dict(red_holds=[dict(first=brief(g[0]),last=brief(g[-1]),span_s=g[-1]['time']-g[0]['time'],samples=len(g)) for g in holds],
            restart_after_red=brief(restart),green1_after_red=brief(pick(lambda x:x['frame']>lastred and x['signal_id']==ident and x['raw_rgb_color']=='green' and x['green_count']==1)),
            moving_after_restart=brief(pick(lambda x:restart is not None and x['frame']>=restart['frame'] and x['sensor_speed_mps']>.2)))
    accelerations=[(b['gt_kmh']-a['gt_kmh'])/3.6/(b['time']-a['time']) for a,b in zip(entire,entire[1:])]
    sd=read(folder/'sensors/sensor-settings.json')
    comparisons[label]=dict(run=run,scope='DESCRIPTIVE FULL SPATIAL SEGMENT AFTER FIRST THROTTLE; NOT THE FROZEN CONTIGUOUS-CRUISE ACCEPTANCE WINDOW',
        normal_samples=len(normal),interruption_samples=[event(x) for x in entire if x['mode']!='CRUISE' or x['target_kmh']!=20],
        gt_peak=event(max(rows,key=lambda x:x['gt_kmh'])),sensor_peak=event(max(rows,key=lambda x:x['sensor_kmh'])),
        initial_gt_peak=event(max(normal,key=lambda x:x['gt_kmh'])),initial_sensor_peak=event(max(normal,key=lambda x:x['sensor_kmh'])),
        max_excess_kmh=max(x['gt_kmh'] for x in normal)-20,max_excess_percent=(max(x['gt_kmh'] for x in normal)/20-1)*100,
        first_throttle=event(next(x for x in rows if x['relative_s']==0)),first_gt_reach=event(reach),first_sensor_reach=event(sreach),
        gt_exceed_zoh_s=sum(x['next_dt'] for x in entire if x['gt_kmh']>20),exceed_episodes=excess,
        mae_kmh=mean([abs(x) for x in errors]),rmse_kmh=math.sqrt(mean([x*x for x in errors])) if errors else None,tracking_samples=len(post),
        direct_switches=len(switch),switch_events=[event(x) for x in switch],max_switches_in_1s=max((sum(x['time']<=y['time']<x['time']+1 for y in switch) for x in switch),default=0),
        unnecessary_brake_samples=sum(len(x) for x in unnecessary),unnecessary_brake_episodes=len(unnecessary),first_brake=event(next((x for x in normal if x['brake']>0),None)),
        longest_within_band_span_s=max((x[-1]['time']-x[0]['time'] for x in stable),default=0),settled=[dict(first=event(x[0]),span_s=x[-1]['time']-x[0]['time']) for x in stable if x[-1]['time']-x[0]['time']>=1],
        gt_accel_max_mps2=max(accelerations),gt_accel_min_mps2=min(accelerations),gt_accel_mean_mps2=mean(accelerations),
        signals=stages,endpoint=r['endpoint_evaluation'],yaw_change_deg=math.degrees(math.remainder(raw[-1]['evaluation_only']['ego']['yaw_rad']-raw[0]['evaluation_only']['ego']['yaw_rad'],2*math.pi)),
        whole_body_min_m=min(x['margin_m'] for x in bodies),safety_stops=sum(x['mode']=='SAFETY_STOP' for x in raw),
        safety_by_signal_color=dict(Counter(str(x['signal_id'])+':'+x['raw_rgb_color'] for x in raw if x['mode']=='SAFETY_STOP')),
        control_invalid=sum(not x['signal']['stamp']['valid'] and x['mode']!='STARTUP' for x in raw),aborts=sum(bool(x['abort']) for x in raw),collision_count=len(r['cleanup']['collisions']),
        commands=[r['command_attempts'],r['command_returns'],r['completed_cycles']],cleanup_ok=r['cleanup']['ok'],restoration_ok=r['restoration']['ok'],
        tick_requests=len(ticks),tick_exceptions=sum(x['status']!='RETURN' for x in ticks),tick_min_interval_ns=min(exact),no_catch_up=all(x>=50000000 for x in exact),
        noise=sd['noise_spec'],environment={k:r['environment'][k] for k in ('map','spawn','wheelbase_m','max_steer_rad')})
save('diagnostic-comparison.json',comparisons);save('analysis-input-manifest.json',inputs)
print(json.dumps({k:{n:v[n] for n in ('normal_samples','max_excess_kmh','max_excess_percent','gt_exceed_zoh_s','mae_kmh','rmse_kmh','direct_switches','max_switches_in_1s','unnecessary_brake_samples','longest_within_band_span_s','yaw_change_deg','whole_body_min_m','safety_by_signal_color','tick_requests','no_catch_up')} for k,v in comparisons.items()},indent=2))
print('candidate reach',comparisons['Candidate']['first_gt_reach']['relative_s']);print('peak',json.dumps(comparisons['Candidate']['gt_peak'],indent=2))
