from pathlib import Path
import json,math,statistics
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
name='m3urban-20261010-endpoint-01';data=json.loads((HERE/(name+'-timeseries.json')).read_text('utf-8'))
summary=json.loads((HERE/(name+'-summary.json')).read_text('utf-8'))
initial=[x for x in data if summary['initial_cruise']['first']['frame']<=x['frame']<=summary['initial_cruise']['last']['frame']]
def first(pred):return next((x for x in data if pred(x)),None)
def groups(seq,pred):
    out=[];cur=[]
    for x in seq:
        if pred(x):cur.append(x)
        elif cur:out.append(cur);cur=[]
    if cur:out.append(cur)
    return out
def concise(x):return None if x is None else {k:x[k] for k in ['frame','t','relative_s','s','sensor_kmh','gt_kmh','target_kmh','throttle','brake','i_after','p','i_term','effort','gt_accel_mps2']}
peak=summary['peak_gt'];idx=next(i for i,x in enumerate(data) if x['frame']==peak['frame'])
scope=data[idx-10:idx+11]
band=groups(initial,lambda x:x['relative_s']>=4.5 and abs(x['gt_kmh']-20)<=.5)
longest=max(band,key=len) if band else []
lags=[(initial[i]['gt_kmh']-initial[i]['sensor_kmh'],initial[i]['gt_kmh']-initial[i-1]['gt_kmh']) for i in range(1,len(initial))]
alpha=sum(a*b for a,b in lags)/sum(b*b for a,b in lags)
fit_rmse=math.sqrt(statistics.fmean((a-alpha*b)**2 for a,b in lags))
raw=[json.loads(x) for x in (ROOT/'results/m3'/name/'control.jsonl').read_text('utf-8').splitlines()]
ticks={x['frame']:x for x in (json.loads(s) for s in (ROOT/'results/m3'/name/'signal-ticks.jsonl').read_text('utf-8').splitlines())}
position_velocity=[]
for previous,current in zip(raw,raw[1:]):
    a=previous['evaluation_only']['ego']['position'];b=current['evaluation_only']['ego']['position'];dt=current['time']-previous['time']
    fd=math.hypot(b['x_m']-a['x_m'],b['y_m']-a['y_m'])/dt
    position_velocity.append(abs(fd-current['sensor_speed_mps']))
lower={}
for binding in ['signal','curvature','endpoint']:
    xs=[x for x in data if binding in x['binding'].split(',') and x['target_kmh']<20-1e-9]
    moving=[x for x in xs if x['gt_kmh']>.72 or x['target_kmh']>.72]
    def met(ys):
        if not ys:return None
        return dict(samples=len(ys),mae_kmh=statistics.fmean(abs(x['gt_kmh']-x['target_kmh']) for x in ys),
            max_positive_error_kmh=max(x['gt_kmh']-x['target_kmh'] for x in ys),
            exceed_samples=sum(x['gt_kmh']>x['target_kmh'] for x in ys),exceed_zoh_s=sum(x['next_dt'] for x in ys if x['gt_kmh']>x['target_kmh']))
    lower[binding]=dict(all=met(xs),moving_excludes_both_under_0_2mps=met(moving))
throttle_drops_velocity_rises=[x['frame'] for a,x in zip(initial,initial[1:]) if x['throttle']<a['throttle'] and x['gt_kmh']>a['gt_kmh']]
afterbrake=first(lambda x:x['relative_s']>0 and x['brake']>0)
output=dict(excess_episodes=[dict(first=concise(e['first']),last=concise(e['last_above']),next=concise(e['next']),samples=e['samples'],span_s=e['observed_span_s'],zoh_s=e['zoh_duration_s'],mean=e['mean_excess_kmh'],maximum=e['max_excess_kmh']) for e in summary['request_exceed_all']['episodes']],
    peak_neighborhood=scope,first_post_acceleration_brake=concise(afterbrake),
    longest_within_0_5kmh_after_reaching=dict(samples=len(longest),span_s=longest[-1]['t']-longest[0]['t'] if longest else 0,first=concise(longest[0] if longest else None),last=concise(longest[-1] if longest else None)),
    stable_1s_within_0_5kmh=False if not longest else longest[-1]['t']-longest[0]['t']>=1,
    finite_difference_vs_gt_position_max_mps=max(position_velocity),
    fractional_lag_descriptive_fit=dict(alpha_previous_sample=alpha,equivalent_seconds=alpha*.05,rmse_kmh=fit_rmse,scope='Descriptive interpolation of logged scalar speeds; not measured sensor latency or causal dynamics identification'),
    throttle_decreasing_and_gt_increasing_frames=throttle_drops_velocity_rises,lower_target_by_binding=lower,
    initial_integral_bound_samples=sum(abs(x['i_candidate'] or 0)==2 for x in initial),
    initial_effort_saturated_samples=sum(abs(x['effort'] or 0)>=1 for x in initial),
    initial_gt_above20_with_positive_throttle=sum(x['gt_kmh']>20 and x['throttle']>0 for x in initial),
    total_gt_below20_after_global_peak_till_end=all(x['gt_kmh']<=20 for x in data if x['frame']>=summary['peak_excess_end']['frame']))
with (HERE/'supplement.json').open('x',encoding='utf-8') as f:json.dump(output,f,ensure_ascii=False,indent=2)
print(json.dumps({k:v for k,v in output.items() if k not in ['peak_neighborhood','throttle_decreasing_and_gt_increasing_frames']},ensure_ascii=False,indent=2))
