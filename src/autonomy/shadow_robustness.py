"""Read-only distributions and frozen-gate evaluation. No simulator/control IO."""
from dataclasses import replace
from collections import Counter
import json
import math
from pathlib import Path

from .shadow_metrics import distribution, error_metrics
from .sensor_coordinates import MapGeoReference


def errors(values):
    values=list(values)
    if not values:return None
    return dict(**error_metrics(values),p95=distribution(abs(v) for v in values)['p95'])


def analyze_run(folder):
    folder=Path(folder)
    read=lambda p:json.loads((folder/p).read_text(encoding='utf-8'))
    rows=[json.loads(s) for s in (folder/'sensors/shadow.jsonl').read_text().splitlines()]
    if not rows:raise ValueError('No shadow rows')
    setup=read('sensors/sensor-settings.json');collector=read('sensors/collector.json');result=read('result.json')
    geo=MapGeoReference(**setup['georeference'])
    drive_path=folder/'gt_trial/run/samples.jsonl'
    drive={s['frame']:s for s in map(json.loads,drive_path.read_text().splitlines())} if drive_path.exists() else {}
    baseline=rows[0]['simulation_time_s'];ready=[];speed=[];pos=[];heading=[];age=[];frames=[]
    invalid=0.;longest=0.;steady_longest=0.;seen_ready=False;last_raw=None;first_valid=None;dt=.05
    states=Counter()
    for row in rows:
        ego=row['localization']['ego'];gt=row['gt'];states[row['localization']['status']]+=1
        if ego is None:
            invalid+=dt;longest=max(longest,invalid)
            if seen_ready:steady_longest=max(steady_longest,invalid)
        else:
            seen_ready=True;invalid=0.;ready.append(row)
            first_valid=row['simulation_time_s'] if first_valid is None else first_valid
            p,q=ego['position'],gt['position']
            pos.append(math.hypot(p['x_m']-q['x_m'],p['y_m']-q['y_m']))
            heading.append(abs((ego['yaw_rad']-gt['yaw_rad']+math.pi)%(2*math.pi)-math.pi))
            age.append(row['simulation_time_s']-ego['stamp']['timestamp_s']);frames.append(abs(row['simulation_frame']-ego['stamp']['frame']))
            if last_raw and row['gnss']['sensor_frame']==last_raw['sensor_frame']+1:
                a=geo.to_project(last_raw['latitude'],last_raw['longitude'],last_raw['altitude'])
                interval=row['gnss']['sensor_timestamp_s']-last_raw['sensor_timestamp_s']
                if interval<=0:raise ValueError('Invalid difference interval')
                v2=math.hypot(p['x_m']-a.x_m,p['y_m']-a.y_m)/interval
                v3=math.dist([p['x_m'],p['y_m'],p['z_m']],[a.x_m,a.y_m,a.z_m])/interval
                item=dict(frame=row['simulation_frame'],elapsed=row['simulation_time_s']-baseline,
                          gt=gt['speed_mps'],v2=v2,v3=v3,phase='stationary' if not drive else 'other')
                d=drive.get(row['simulation_frame'])
                if drive:
                    if d and d['elapsed_s']<5:item['phase']='departure'
                    elif d and abs(d['target_speed_mps']-20/3.6)<1e-6:item['phase']='cruise'
                    elif gt['speed_mps']<=.2:item['phase']='endpoint_stop'
                    else:item['phase']='deceleration'
                speed.append(item)
        last_raw=row['gnss']
    metric=dict(horizontal_position=distribution(pos),heading_abs_rad=distribution(heading),
        state_age_s=distribution(age),state_frame_difference_max=max(frames) if frames else None,
        states=dict(states),initialization_s=None if first_valid is None else first_valid-baseline,
        ready_ratio=len(ready)/len(rows),longest_invalid_s=longest,steady_longest_invalid_s=steady_longest,
        raw_counts=collector['counts'],unconsumed=collector['unconsumed_callback_count'],row_count=len(rows),
        callback_count=collector['callback_count'],speed={},speed_sample_count=len(speed),
        capture_status=result['status'],collector_contract=result.get('contract_status'),
        cleanup_ok=result.get('cleanup',{}).get('ok'),restoration_ok=result.get('restoration',{}).get('ok'),
        noise=setup.get('noise_spec',{'profile':'N0','seed':42}),
        speed_reference='M1 3D GT velocity magnitude; 2D differs on vertical motion',
        phase_definition='M1 elapsed<5 departure; target=20/3.6 cruise; GT<=.2 endpoint_stop; remaining deceleration; stationary file all stationary')
    for dim,field in (('2D','v2'),('3D','v3')):
        metric['speed'][dim]=dict(all=errors(s[field]-s['gt'] for s in speed),phases={})
        for phase in sorted({s['phase'] for s in speed}):
            part=[s for s in speed if s['phase']==phase]
            metric['speed'][dim]['phases'][phase]=dict(errors=errors(s[field]-s['gt'] for s in part),estimate=distribution(s[field] for s in part))
    if ready:
        p=ready[0]['localization']['ego']['position'];g=ready[0]['gt']['position']
        # Along the configured initial route normal; report actual signed offset separately.
        metric['first_ready_position']=dict(sensor=p,gt=g,frame=ready[0]['simulation_frame'])
    return metric,speed


def check_gates(metric,frozen,dimension=None):
    if frozen.get('status')!='FROZEN':raise ValueError('Unfrozen evaluation forbidden')
    gate=frozen['entry'];dim=dimension or frozen['speed_estimator']
    speed=metric['speed'][dim]['all'];pos=metric['horizontal_position'];yaw=metric['heading_abs_rad']
    if not all((speed,pos,yaw,metric['state_age_s'])):return {'overall':False,'reason':'empty metrics'}
    available_phases=metric['speed'][dim]['phases']
    stops=[v for k,v in available_phases.items() if k in ('stationary','endpoint_stop')]
    checks={
        'position':all(pos[k]<=v for k,v in gate['position'].items()),
        'speed':speed['mae']<=gate['speed']['mae'] and abs(speed['bias'])<=gate['speed']['abs_bias'] and speed['p95']<=gate['speed']['p95'] and speed['max_abs']<=gate['speed']['max_abs'] and all(p['estimate']['p95']<=gate['speed']['stop_p95'] for p in stops),
        'heading':all(yaw[k]<=v for k,v in gate['heading'].items()),
        'timing':metric['state_age_s']['min']>=0 and metric['state_age_s']['max']<=gate['timing']['age_max_s'] and metric['state_frame_difference_max']==0 and all(v==0 for v in metric['raw_counts'].values()) and metric['unconsumed']==0,
        'availability':metric['initialization_s'] is not None and metric['initialization_s']<=gate['availability']['initialization_max_s'] and metric['ready_ratio']>=gate['availability']['ready_ratio_min'] and metric['longest_invalid_s']<=gate['availability']['initial_invalid_max_s'] and metric['steady_longest_invalid_s']==0,
        'contract':metric['collector_contract']=='PASS' and set(metric['states'])<={'READY','INITIALIZING'},
        'cleanup':metric['cleanup_ok'] is True and metric['restoration_ok'] is True and metric['capture_status']=='COMPLETED',
    }
    return dict(checks=checks,overall=all(checks.values()),estimator=dim)
