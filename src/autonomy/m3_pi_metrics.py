"""Frozen, offline PI comparison mathematics. Never actuates or changes old verdicts."""
import math
from pathlib import Path
import hashlib
import json
from .m3_pi_straight import compare_plans, digest, measurement_interference


def validate_criteria(c):
    exact=dict(schema_version=1,distance_m=40.1,time_s=15.,late_window_s=[10.,15.],target_kmh=20.,
        peak_limit_kmh=21.,overspeed_limit_s=1.,reach_limit_s=5.,unnecessary_brake_below_kmh=19.5,
        meaningful_command_min=.01,max_direct_switches_per_1s_exclusive=4,max_sensor_crossing_boundaries=2,
        settling_band_kmh=.5,settling_hold_s=1.,comparison_round_digits=6,
        settling_is_performance_gate=False,require_both_windows=True)
    for key,value in exact.items():
        if type(c.get(key)) is not type(value) or c[key]!=value:raise ValueError('CRITERIA_'+key)
    return c


def _weighted(cells, key, start, end, target):
    values=[(r[key]*3.6-target,max(0.,min(t+dt,end)-max(t,start))) for r,t,dt in cells]
    weight=sum(w for e,w in values)
    if weight<=0:return dict(duration_s=0.,mae_kmh=None,rmse_kmh=None)
    return dict(duration_s=weight,mae_kmh=sum(abs(e)*w for e,w in values)/weight,
                rmse_kmh=math.sqrt(sum(e*e*w for e,w in values)/weight))


def _episodes(cells, predicate):
    result=[]
    for row,t,dt in cells:
        if not predicate(row):continue
        if result and abs(result[-1]['end_s']-t)<1e-6:
            result[-1]['end_s']=t+dt;result[-1]['duration_s']+=dt
        else:result.append(dict(start_s=t,end_s=t+dt,duration_s=dt))
    return result


def _switches(cells, minimum):
    states=[]
    for r,t,dt in cells:
        cmd=r['command']
        a=(cmd['throttle']>0 if minimum==0 else cmd['throttle']>=minimum)
        b=(cmd['brake']>0 if minimum==0 else cmd['brake']>=minimum)
        states.append(('T' if a else 'B' if b else 'N',t))
    times=[b[1] for a,b in zip(states,states[1:]) if {a[0],b[0]}=={'T','B'}]
    maximum=max((sum(t<=v<t+1.-1e-9 for v in times) for t in times),default=0)
    return dict(count=len(times),times_s=times,max_in_half_open_1s=maximum)


def window_metrics(rows, start_index, end_index, end_time, c):
    """ZOH cells [t_i,t_i+1); crossing state closes but does not start a new cell."""
    start=rows[start_index]['time'];cells=[];interference=[]
    for i in range(start_index,end_index):
        row=rows[i];dt=max(0.,min(rows[i+1]['time'],end_time)-row['time'])
        if dt<=0:continue
        plain=dict(row,sensor=row['sensor_speed_mps'],gt=row['evaluation_only']['ego']['speed_mps'])
        cells.append((plain,row['time']-start,dt))
        reasons=measurement_interference(row)
        if reasons:interference.append(dict(frame=row['frame'],reasons=reasons))
    if not cells:return dict(status='EMPTY_WINDOW',interference=interference)
    duration=end_time-start
    target=c['target_kmh']
    peaks={k:max(r[k]*3.6 for r,t,dt in cells) for k in ('sensor','gt')}
    reach={k:next((t for r,t,dt in cells if r[k]*3.6>=target),None) for k in ('sensor','gt')}
    overspeed={k:_episodes(cells,lambda r,k=k:r[k]*3.6>target) for k in ('sensor','gt')}
    errors={k:_weighted(cells,k,0.,duration,target) for k in ('sensor','gt')}
    tracking={k:(_weighted(cells,k,reach['gt'],duration,target) if reach['gt'] is not None
                 else dict(duration_s=0.,mae_kmh=None,rmse_kmh=None)) for k in ('sensor','gt')}
    acceleration={k:_weighted(cells,k,0.,reach['gt'] if reach['gt'] is not None else duration,target) for k in ('sensor','gt')}
    late={k:_weighted(cells,k,*c['late_window_s'],target) for k in ('sensor','gt')}
    bad_brake=_episodes(cells,lambda r:r['command']['brake']>0 and max(r['sensor'],r['gt'])*3.6<=c['unnecessary_brake_below_kmh'])
    correction=_episodes(cells,lambda r:r['command']['brake']>0 and r['sensor']*3.6>target)
    other_brake=_episodes(cells,lambda r:r['command']['brake']>0 and not(r['sensor']*3.6>target)
        and not(max(r['sensor'],r['gt'])*3.6<=c['unnecessary_brake_below_kmh']))
    above=[r['sensor']*3.6>=target for r,t,dt in cells]
    boundaries=sum(a!=b for a,b in zip([False]+above,above))
    # Dwell needs observed consecutive states at both ends, not an invented tail.
    hold_start=None;settled=None
    for row in rows[start_index:end_index+1]:
        t=row['time']-start
        if t>duration+1e-6:break
        ok=max(abs(row['sensor_speed_mps']*3.6-target),abs(row['evaluation_only']['ego']['speed_mps']*3.6-target))<=c['settling_band_kmh']
        hold_start=t if ok and hold_start is None else hold_start if ok else None
        if hold_start is not None and t-hold_start>=c['settling_hold_s']-1e-6:
            settled=dict(start_s=hold_start,confirmed_s=t);break
    return dict(status='COMPUTED',duration_s=duration,intervals=len(cells),interference=interference,
        peak_kmh=peaks,max_overshoot_kmh={k:max(0,v-target) for k,v in peaks.items()},
        reach_s=reach,overspeed_intervals=overspeed,overspeed_zoh_s={k:sum(x['duration_s'] for x in v) for k,v in overspeed.items()},
        error_including_acceleration=errors,acceleration_error=acceleration,tracking_after_gt_reach=tracking,
        fixed_late_error=late,unnecessary_brake=bad_brake,overspeed_correction_brake=correction,
        other_brake=other_brake,strict_switches=_switches(cells,0),meaningful_switches=_switches(cells,c['meaningful_command_min']),
        sensor_target_crossing_boundaries=boundaries,settling=settled,
        settling_status='OBSERVED' if settled else 'NOT_CONFIRMED',
        tail_rule='No interval beyond last observed timestamp; fixed-time final cell clipped')


def evaluate_rows(rows, result, criteria):
    validate_criteria(criteria)
    validity=[];windows={};start=None
    if not rows:validity.append('EMPTY_LOG')
    try:
        for i,row in enumerate(rows):
            if type(row['frame']) is not int or not math.isfinite(row['time']):raise ValueError('CLOCK_TYPE')
            if i and (row['frame']!=rows[i-1]['frame']+1 or abs(row['time']-rows[i-1]['time']-.05)>1e-6):
                raise ValueError('MISSING_DUPLICATE_REVERSED_FRAME_OR_TIME')
            for state,source in ((row['sensor_ego'],('sensor','derived')),(row['evaluation_only']['ego'],('ground_truth',))):
                stamp=state['stamp']
                if (stamp['source'] not in source or stamp['valid'] is not True or stamp['frame']!=row['frame']
                    or stamp['timestamp_s']!=row['time'] or not math.isfinite(state['speed_mps']) or state['speed_mps']<0):
                    raise ValueError('STATE_CONTRACT')
                if not all(math.isfinite(state['position'][x]) for x in ('x_m','y_m','z_m')):raise ValueError('POSITION')
            if row['sensor_speed_mps']!=row['sensor_ego']['speed_mps']:raise ValueError('SENSOR_SPEED_MISMATCH')
            for name in ('target','command'):
                stamp=row[name]['stamp']
                if (stamp['source']!='derived' or stamp['valid'] is not True or stamp['frame']!=row['frame']
                        or stamp['timestamp_s']!=row['time']):raise ValueError('COMMAND_TARGET_STAMP')
            cmd=row['command']
            if (not all(math.isfinite(cmd[x]) for x in ('throttle','brake','steer'))
                or not 0<=cmd['throttle']<=1 or not 0<=cmd['brake']<=1 or not -1<=cmd['steer']<=1
                or cmd['throttle']*cmd['brake']!=0):raise ValueError('COMMAND_RANGE')
            if not math.isfinite(row['progress_m']):raise ValueError('PROGRESS')
            if i and row['progress_m']<rows[i-1]['progress_m']-.15:raise ValueError('PROGRESS_REVERSED')
            if not all(row.get(k) is True for k in ('attempted','returned','cycle_completed')):raise ValueError('COMMAND_NOT_APPLIED')
            if start is None and row['mode']=='CRUISE' and row['command']['throttle']>0:start=i
        if start is None:validity.append('NO_NORMAL_POSITIVE_THROTTLE')
        else:
            origin=rows[start]
            distance_end=next((i for i in range(start+1,len(rows)) if rows[i]['progress_m']-origin['progress_m']>=criteria['distance_m']),None)
            time_end=next((i for i in range(start+1,len(rows)) if rows[i]['time']-origin['time']>=criteria['time_s']-1e-6),None)
            for name,index in (('spatial',distance_end),('temporal',time_end)):
                if index is None:validity.append(name.upper()+'_WINDOW_INCOMPLETE');index=len(rows)-1
                end=rows[index]['time'] if name=='spatial' or time_end is None else min(rows[index]['time'],origin['time']+criteria['time_s'])
                windows[name]=window_metrics(rows,start,index,end,criteria)
                windows[name]['complete']=(distance_end if name=='spatial' else time_end) is not None
                windows[name]['end_frame']=rows[index]['frame']
                windows[name]['sensor_distance_at_closure_m']=rows[index]['progress_m']-origin['progress_m']
                gt0=origin['evaluation_only'].get('gt_progress_m')
                gtend=rows[index]['evaluation_only'].get('gt_progress_m')
                windows[name]['gt_distance_at_closure_m']=None if gt0 is None or gtend is None else gtend-gt0
                if windows[name]['interference']:validity.append(name.upper()+'_INTERFERENCE')
    except (KeyError,TypeError,ValueError,OverflowError) as ex:
        validity.append('INVALID_DATA: '+str(ex))
    if not result.get('rows_complete'):validity.append('PARTIAL_RUN_DATA')
    lifecycle=(result.get('normal_endpoint') is True and not result.get('errors')
        and not [e for e in result.get('secondary_errors',[]) if not e.startswith('display:')]
        and result.get('cleanup',{}).get('ok') is True and not result.get('cleanup',{}).get('collisions')
        and result.get('restoration',{}).get('ok') is True and not result.get('worker_error'))
    margins=[r.get('evaluation_only',{}).get('whole_body_margin_m',-999) for r in rows]
    lifecycle=bool(lifecycle and margins and all(math.isfinite(x) and x>=.4 for x in margins))
    checks={}
    if not validity:
        for name,m in windows.items():
            checks[name+'_peak']=max(m['peak_kmh'].values())<=criteria['peak_limit_kmh']
            checks[name+'_gt_overspeed']=m['overspeed_zoh_s']['gt']<=criteria['overspeed_limit_s']+1e-6
            checks[name+'_reach']=m['reach_s']['gt'] is not None and m['reach_s']['gt']<=criteria['reach_limit_s']+1e-6
            checks[name+'_unnecessary_brake']=not m['unnecessary_brake']
            checks[name+'_switches']=m['meaningful_switches']['max_in_half_open_1s']<criteria['max_direct_switches_per_1s_exclusive']
            checks[name+'_crossings']=m['sensor_target_crossing_boundaries']<=criteria['max_sensor_crossing_boundaries']
    is_candidate=(result.get('plan',{}).get('controller_integral_policy') in (
        'release_positive_on_target','approach_rise_continuous','near_target_approach_rise')
        or result.get('plan',{}).get('controller_output_policy')=='near_target_rise_throttle')
    performance=('NOT_EVALUATED' if validity else 'ABSOLUTE_CHECKS_PASS_COMPARISON_PENDING' if all(checks.values())
                 else 'FAIL') if is_candidate else 'BASELINE_REFERENCE_NO_CANDIDATE_LIMIT_GATE'
    # A valid time observation can prove nonreach even if low performance prevents
    # the spatial window/endpoint from finishing. Do not hide that failure as NE.
    observed_failures=[]
    temporal=windows.get('temporal',{})
    if (temporal.get('complete') and temporal.get('status')=='COMPUTED' and not temporal['interference']
        and temporal['reach_s']['gt'] is None
        and all(x in ('SPATIAL_WINDOW_INCOMPLETE','PARTIAL_RUN_DATA') for x in validity)):
        observed_failures.append('GT_TARGET_NOT_REACHED_IN_VALID_15S')
        if is_candidate:performance='FAIL'
    return dict(schema_version=1,scope=result.get('scope','UNKNOWN'),conditions='VALID' if not validity else 'INVALID_OR_INCOMPLETE',
        validity_reasons=validity,driving=('PASS_PENDING_SERVER_EXIT' if lifecycle else 'FAIL'),
        server_exit=result.get('server_exit','NOT_VERIFIED'),performance=performance,absolute_checks=checks,
        windows=windows,observed_performance_failures=observed_failures,
        origin=None if start is None else dict(frame=rows[start]['frame'],time=rows[start]['time'],progress_m=rows[start]['progress_m']),
        min_whole_body_margin_m=min(margins) if margins else None,
        candidate_default_adopted=False,prior_urban_verdict='UNCHANGED')


def evaluate_folder(folder, criteria):
    folder=Path(folder);result=json.loads((folder/'result.json').read_text('utf-8'))
    log=result.get('control_log',{})
    name=log.get('path','control.jsonl.partial')
    if name not in ('control.jsonl','control.jsonl.partial'):raise ValueError('LOG_PATH')
    data=(folder/name).read_bytes()
    if hashlib.sha256(data).hexdigest()!=log.get('sha256'):raise ValueError('LOG_HASH')
    if result.get('criteria_sha256')!=digest(criteria):raise ValueError('CRITERIA_HASH')
    rows=[json.loads(line) for line in data.decode('utf-8').splitlines()]
    if len(rows)!=log['rows']:raise ValueError('LOG_COUNT')
    return evaluate_rows(rows,result,criteria),result


def compare_runs(baseline, candidate, baseline_result, candidate_result, criteria):
    validate_criteria(criteria);reasons=[]
    try:compare_plans(baseline_result['plan'],candidate_result['plan'])
    except (KeyError,ValueError) as ex:reasons.append(str(ex))
    for key in ('scope','route_sha256','criteria_sha256','source_manifest'):
        if not baseline_result.get(key) or baseline_result.get(key)!=candidate_result.get(key):reasons.append('PAIR_'+key)
    for key in ('wheelbase_m','max_steer_rad','physics','body_corners','settings','weather','client_version','server_version'):
        a=baseline_result.get('environment',{}).get(key);b=candidate_result.get('environment',{}).get(key)
        if a is None or a!=b:reasons.append('ENVIRONMENT_'+key)
    try:
        for kind in ('sensor','gt'):
            a=baseline_result['initial_state'][kind];b=candidate_result['initial_state'][kind]
            p,q=a['position'],b['position']
            if math.hypot(p['x_m']-q['x_m'],p['y_m']-q['y_m'])>.05:reasons.append('PAIR_INITIAL_POSITION')
            if abs(math.remainder(a['yaw_rad']-b['yaw_rad'],2*math.pi))>math.radians(.5):reasons.append('PAIR_INITIAL_YAW')
            if abs(a['speed_mps']-b['speed_mps'])>.05:reasons.append('PAIR_INITIAL_SPEED')
        for result in (baseline_result,candidate_result):
            if result['controller_initial']['integral']!=0 or result['controller_initial']['previous_target'] is not None:
                reasons.append('CONTROLLER_NOT_RESET')
    except (KeyError,TypeError):reasons.append('INITIAL_STATE_MISSING')
    for name,value in (('baseline',baseline),('candidate',candidate)):
        if value['conditions']!='VALID':reasons.append(name+'_INVALID_DATA')
        if value['driving']!='PASS_PENDING_SERVER_EXIT':reasons.append(name+'_DRIVING_FAIL')
    comparisons={}
    if not reasons:
        for window in ('spatial','temporal'):
            for key in ('sensor','gt'):
                for metric in ('mae_kmh','rmse_kmh'):
                    a=baseline['windows'][window]['tracking_after_gt_reach'][key][metric]
                    b=candidate['windows'][window]['tracking_after_gt_reach'][key][metric]
                    comparisons['_'.join((window,key,metric))]=(a is not None and b is not None and
                        round(b,criteria['comparison_round_digits'])<=round(a,criteria['comparison_round_digits']))
    absolute=candidate['performance']=='ABSOLUTE_CHECKS_PASS_COMPARISON_PENDING'
    passed=absolute and all(comparisons.values())
    pass_label=('OFFLINE_SYNTHETIC_PASS' if baseline_result.get('scope')=='SYNTHETIC_OFFLINE'
                else 'PERFORMANCE_PASS_PENDING_SERVER_EXIT')
    return dict(status='NOT_COMPARABLE' if reasons else pass_label if passed else 'FAIL',
        scope=baseline_result.get('scope'),reasons=reasons,tracking_checks=comparisons,
        server_completion='SEPARATE_NEW_RECEIPTS_REQUIRED',automatic_retries=0,
        adoption='NOT_AUTOMATIC',statistical_claim='ONE_PAIR_NOT_ROBUSTNESS_OR_SUCCESS_RATE')
