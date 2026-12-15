"""Offline shadow distributions. No performance pass/fail thresholds or control."""
from collections import Counter
import math

from .types import Point


def distribution(values):
    values = list(values)
    if not values:return None
    ordered = sorted(values)
    p = .95*(len(ordered)-1)
    lo,hi=math.floor(p),math.ceil(p)
    return dict(count=len(values),mean=sum(values)/len(values),min=min(values),max=max(values),
                p95=ordered[lo]+(ordered[hi]-ordered[lo])*(p-lo),
                rmse=math.sqrt(sum(v*v for v in values)/len(values)))


def error_metrics(errors):
    errors=list(errors)
    if not errors:return None
    return dict(mae=sum(abs(v) for v in errors)/len(errors),bias=sum(errors)/len(errors),
                max_abs=max(abs(v) for v in errors),count=len(errors))


def summarize(rows, raw, route, collector, *, stationary=False):
    ready=[r for r in rows if r['localization']['status']=='READY']
    statuses=Counter(r['localization']['status'] for r in rows)
    result=dict(scope='M2-B SHADOW; not sensor-controlled driving',performance_gate='NOT_SET',
                row_count=len(rows),ready_count=len(ready),states=dict(statuses),
                valid_state_ratio=len(ready)/len(rows) if rows else None,
                initialization_time_s=(ready[0]['simulation_time_s']-rows[0]['simulation_time_s']) if ready else None,
                collector=collector,percentile_method='linear interpolation at .95*(n-1)',
                callback_latency_definition='arrival minus tick request monotonic time; includes simulation/RPC, not one-way network latency')
    hpos=[];lon=[];lat=[];heading=[];age=[];fdiff=[];provider_errors=[];errors2=[];speed_rows=[]
    location_checks=[]
    prev=None
    hint=0
    for row in rows:
        ego=row['localization']['ego'];gt=row['gt']
        if ego is not None:
            p,t=ego['position'],gt['position']
            dx,dy=p['x_m']-t['x_m'],p['y_m']-t['y_m']
            hpos.append(math.hypot(dx,dy))
            projection=route.project(Point(t['x_m'],t['y_m'],t['z_m']),hint)
            hint=projection.segment
            a,b=route.points[projection.segment:projection.segment+2]
            length=route.lengths[projection.segment]; ux=(b.x_m-a.x_m)/length;uy=(b.y_m-a.y_m)/length
            lon.append(dx*ux+dy*uy);lat.append(-dx*uy+dy*ux)
            heading.append(abs((ego['yaw_rad']-gt['yaw_rad']+math.pi)%(2*math.pi)-math.pi))
            age.append(row['simulation_time_s']-ego['stamp']['timestamp_s'])
            fdiff.append(row['simulation_frame']-ego['stamp']['frame'])
            provider_errors.append(ego['speed_mps']-gt['speed_mps'])
            location_checks.append(dict(frame=row['simulation_frame'],progress_m=projection.s,
                gnss=[row['gnss'][k] for k in ('latitude','longitude','altitude')],
                estimate=p,gt=t,horizontal_error_m=hpos[-1]))
        # Compare 2D/3D over the SAME accepted consecutive measurements.
        if ego is not None and prev is not None and prev['localization']['ego'] is not None:
            old=prev['localization']['ego'];p=ego['position'];q=old['position']
            dt=ego['stamp']['timestamp_s']-old['stamp']['timestamp_s']
            if dt>0 and ego['stamp']['frame']==old['stamp']['frame']+1:
                v2=math.hypot(p['x_m']-q['x_m'],p['y_m']-q['y_m'])/dt
                v3=math.dist([p[k] for k in ('x_m','y_m','z_m')],[q[k] for k in ('x_m','y_m','z_m')])/dt
                errors2.append(v2-gt['speed_mps'])
                speed_rows.append(dict(frame=row['simulation_frame'],time_s=row['simulation_time_s'],
                                       speed_2d=v2,speed_3d=v3,gt_speed=gt['speed_mps']))
        prev=row
    result.update(horizontal_position_m=distribution(hpos),longitudinal_position_error_m=distribution(lon),
                  lateral_position_error_m=distribution(lat),heading_absolute_error_rad=distribution(heading),
                  state_age_s=distribution(age),state_frame_difference=distribution(fdiff),
                  speed_baseline_provider=error_metrics(provider_errors))
    result['speed_comparison']={}
    for dim in ('2d','3d'):
        field='speed_'+dim
        v=[r[field]-r['gt_speed'] for r in speed_rows]
        stopped=[r for r in speed_rows if r['gt_speed']<=.2]  # Existing M1 stop definition, reporting only.
        result['speed_comparison'][dim]=dict(errors=error_metrics(v),
             stopped_estimate_mps=distribution(r[field] for r in stopped),
             stopped_errors=error_metrics(r[field]-r['gt_speed'] for r in stopped))
        # Discrete shift comparison; positive lag means sensor estimate trails GT.
        lag=[]
        if speed_rows and max(r['gt_speed'] for r in speed_rows)-min(r['gt_speed'] for r in speed_rows)>.2:
            for shift in range(-3,4):
                errors=[speed_rows[j][field]-speed_rows[j-shift]['gt_speed'] for j in range(3,len(speed_rows)-3)]
                if errors:lag.append(dict(lag_frames=shift,mae=error_metrics(errors)['mae']))
        result['speed_comparison'][dim]['lag_candidates']=lag
        result['speed_comparison'][dim]['best_lag_frames']=min(lag,key=lambda x:x['mae'])['lag_frames'] if lag else None
        if speed_rows:
            t0=speed_rows[0]['time_s']; peak=max(range(len(speed_rows)),key=lambda j:speed_rows[j]['gt_speed'])
            for label,part in (('start_first_5s',[r for r in speed_rows if r['time_s']-t0<=5]),
                               ('after_peak',[r for r in speed_rows[peak:] if r['gt_speed']> .2])):
                result['speed_comparison'][dim][label]=error_metrics(r[field]-r['gt_speed'] for r in part)
    result['speed_comparison']['sample_count']=len(speed_rows)
    result['speed_comparison']['lag_resolution_s']=.05
    result['speed_comparison']['baseline_choice']='PROPOSAL_ONLY; M2-A estimator unchanged'
    result['spatial_checks']=[min(location_checks,key=lambda r:abs(r['progress_m']-s)) for s in (0,route.length/2,route.length)] if location_checks else []
    result['sensor_delivery']={}
    for kind in ('gnss','imu'):
        items=[r for r in raw if r.get('kind')==kind and 'sensor_frame' in r]
        result['sensor_delivery'][kind]=dict(count=len(items),
             frame_intervals=distribution(b['sensor_frame']-a['sensor_frame'] for a,b in zip(items,items[1:])),
             simulation_intervals_s=distribution(b['sensor_timestamp_s']-a['sensor_timestamp_s'] for a,b in zip(items,items[1:])),
             arrival_since_tick_request_s=distribution(r['arrival_since_tick_request_s'] for r in items),
             measurement_age_s=distribution(r['collection_simulation_time_s']-r['sensor_timestamp_s'] for r in items))
    result['pair_frame_delta']=distribution(r['gnss']['sensor_frame']-r['imu']['sensor_frame'] for r in rows if r['gnss'] and r['imu'])
    result['callback_first']=dict(Counter('gnss' if r['gnss']['arrival_sequence']<r['imu']['arrival_sequence'] else 'imu' for r in rows if r['gnss'] and r['imu']))
    if stationary and ready:
        first=ready[0]['localization']['ego'];p=first['position']
        result['stationary_position_displacement_m']=distribution(math.dist([r['localization']['ego']['position'][k] for k in ('x_m','y_m','z_m')],[p[k] for k in ('x_m','y_m','z_m')]) for r in ready)
        compass0=ready[0]['imu']['compass']
        result['stationary_compass_change_rad']=distribution(abs((r['imu']['compass']-compass0+math.pi)%(2*math.pi)-math.pi) for r in ready)
    allowed=set(statuses)<={'INITIALIZING','READY'}
    result['contract_status']='PASS' if (len(ready)>0 and allowed and statuses.get('INITIALIZING',0)==1 and
        all(v==0 for v in collector.get('counts',{}).values())) else 'FAIL'
    return result,speed_rows
