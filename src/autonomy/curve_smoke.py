"""Fixed smoke metrics, separate from historical M2 completion criteria."""
import math
from .shadow_metrics import distribution


def geometry(points):
    changes=[(b['yaw_rad']-a['yaw_rad']+math.pi)%(2*math.pi)-math.pi
             for a,b in zip(points,points[1:])]
    lengths=[math.hypot(b['x_m']-a['x_m'],b['y_m']-a['y_m']) for a,b in zip(points,points[1:])]
    if not lengths or min(lengths)<=0:raise ValueError('Degenerate centerline')
    return dict(length_m=sum(lengths),waypoint_count=len(points),
        heading_total_deg=math.degrees(sum(abs(x) for x in changes)),
        heading_net_deg=math.degrees(sum(changes)),
        max_curvature_per_m=max(abs(x)/s for x,s in zip(changes,lengths)),
        junction=any(p['is_junction'] for p in points),
        lanes=sorted({(p['road_id'],p['lane_id']) for p in points}))


def eligible(points):
    g=geometry(points)
    return (80<=g['length_m']<=150 and 25<=g['heading_total_deg']<=120
        and g['max_curvature_per_m']<=.02 and not g['junction'] and len(g['lanes'])==1
        and abs(g['heading_net_deg'])>=.95*g['heading_total_deg']
        and all(p['lane_width_m']>=3.5 and abs(p['pitch_deg'])<=2 for p in points))


def metrics(samples,rows):
    if not samples:raise ValueError('No measured samples')
    steer=[r['control']['command']['steer'] for r in rows if r['localization']['status']=='READY']
    lateral=[s['cross_track_m'] for s in samples]
    signs=[]
    for x in lateral:
        if abs(x)>.25:
            sign=1 if x>0 else -1
            if not signs or sign!=signs[-1]:signs.append(sign)
    variations=[abs(b-a) for a,b in zip(steer,steer[1:])]
    cruise=[s for s in samples if s['elapsed_s']>=5 and abs(s['target_speed_mps']-20/3.6)<1e-6]
    return dict(lateral_abs=distribution([abs(x) for x in lateral]),
        steering_abs=distribution([abs(x) for x in steer]),steering_change=distribution(variations),
        significant_lateral_sign_reversals=max(0,len(signs)-1),
        no_repeated_lateral_oscillation=len(signs)<5,
        speed_tracking_mae_mps=sum(abs(s['speed_mps']-s['target_speed_mps']) for s in samples)/len(samples),
        cruise_speed_mae_mps=(sum(abs(s['speed_mps']-20/3.6) for s in cruise)/len(cruise) if cruise else None),
        min_lane_margin_m=min(s['lane_margin_m'] for s in samples),
        endpoint_distance_m=samples[-1]['endpoint_distance_m'],final_speed_mps=samples[-1]['speed_mps'],
        final_progress_m=samples[-1]['progress_m'])


def assess(run,rows,metric,cleanup,restoration,evidence,final):
    ready=[r for r in rows if r['localization']['status']=='READY']
    checks=dict(sensor_control=bool(ready) and all(r['control']['input_origin']=='SENSOR'
        and r['control']['input_ego']==r['localization']['ego'] for r in ready),
        no_invalid=bool(rows) and all(r['localization']['status'] in ('READY','INITIALIZING') for r in rows),
        completion=run['status']=='COMPLETED' and run['sensor_finish'],
        stop=run['sensor_stop']['status']=='PASS' and run['gt_stop']['status']=='PASS',
        in_lane=metric['min_lane_margin_m']>=0 and metric['lateral_abs']['max']<=1,
        no_oscillation=metric['no_repeated_lateral_oscillation'],
        no_errors=not run['errors'],collision=run['collisions']==[],
        cleanup=cleanup.get('ok') is True,restoration=restoration.get('ok') is True,
        evidence=evidence.get('status')=='PASS',final_capture=final.get('status')=='PASS')
    return dict(status='CURVE SMOKE PASS' if all(checks.values()) else 'CURVE SMOKE FAIL',
                checks=checks,failed_checks=[k for k,v in checks.items() if not v])
