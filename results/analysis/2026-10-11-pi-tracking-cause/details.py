"""Additional descriptive partitions, not new experiment criteria."""
from analyze import *
s=read(HERE/'summary.json');out={};partitions=[];switch_rows=[]
for k in ['baseline','candidate']:
    rows=read(HERE/(k+'-timeline.json'));selected=[r for r in rows if 0<=r['relative_s']<15]
    err=[];mid=[]
    for a,b in zip(rows,rows[1:]):
        if 0<=b['relative_s']<15:
            err.append(b['sensor_kmh']-b['gt_kmh']);mid.append(b['sensor_kmh']-(a['gt_kmh']+b['gt_kmh'])/2)
    cycles=[]
    for j,ep in enumerate(s[k]['above']):
        end=s[k]['above'][j+1]['start_s'] if j+1<len(s[k]['above']) else 15.
        rr=[r for r in selected if ep['start_s']<=r['relative_s']<end]
        if rr:
            trough=min(rr,key=lambda r:r['gt_kmh']);peak=max(rr,key=lambda r:r['gt_kmh'])
            recovery=next((r for r in rr if r['relative_s']>=ep['end_s'] and r['throttle']>0),None)
            positive=next((r for r in rr if recovery and r['relative_s']>=recovery['relative_s'] and r['i_after']>0),None)
            cycles.append(dict(start_s=ep['start_s'],end_s=end,trough=trough,peak=peak,reacceleration=recovery,integral_positive_again=positive))
    out[k]=dict(sensor_instant_rms_kmh=math.sqrt(sum(x*x for x in err)/len(err)),sensor_midpoint_rms_kmh=math.sqrt(sum(x*x for x in mid)/len(mid)),
                cycles=cycles,near_band_total_s=sum(x['duration_s'] for x in s[k]['near_target']),near_band_longest_s=max(x['duration_s'] for x in s[k]['near_target']))
    for w in ['spatial','temporal']:
        for source in ['sensor','gt']:
            d=s[k]['attribution'][w][source]
            for phase,values in d['bins'].items():partitions.append(dict(run=k,window=w,observation=source,phase_by_gt=phase,**values))
    for j,sw in enumerate(s[k]['switches'],1):
        a,b=sw['previous'],sw['current'];v=dict(event=j)
        for prefix,r in [('before_',a),('after_',b)]:
            v.update({prefix+f:r[f] for f in ['frame','relative_s','sensor_kmh','gt_kmh','error_mps','i_before','i_after','p_term','i_term','effort','throttle','brake','gt_accel_before_mps2','gt_accel_after_mps2']})
        v.update({'gt_mean_accel_next_'+h+'s':x for h,x in sw['forward_mean_acceleration'].items()});switch_rows.append(v)
save('details.json',out);write_csv('error-attribution.csv',partitions);write_csv('five-switches.csv',switch_rows)
print(json.dumps({k:{n:v for n,v in x.items() if n!='cycles'} for k,x in out.items()},indent=2))
