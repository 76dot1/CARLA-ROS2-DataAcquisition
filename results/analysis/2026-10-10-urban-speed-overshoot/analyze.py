"""Saved-log analysis only: no simulator, inference, policy edits or counterfactual driving."""
from pathlib import Path
from collections import Counter,defaultdict
from dataclasses import asdict
import csv,hashlib,json,math,sys,statistics,importlib.abc

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
class OfflineOnly(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'carla','rclpy','torch','rfdetr'}:
            raise RuntimeError('Forbidden in offline analysis: '+fullname)
sys.meta_path.insert(0,OfflineOnly());sys.path.insert(0,str(ROOT/'src'))
from autonomy.controller import Controller
from autonomy.types import Point,Stamp,Source,EgoState,MotionTarget,Behavior
from autonomy.localization import SensorEgoProvider,TimingPolicy
from autonomy.sensor_coordinates import MapGeoReference,PlanarMount
from autonomy.sensor_contract import GnssMeasurement,ImuMeasurement,SimulationClock

INPUTS={}
def readbytes(name):
    p=ROOT/name;b=p.read_bytes();INPUTS[str(p.relative_to(ROOT)).replace('\\','/')]=dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest());return b
def read(name):return json.loads(readbytes(name).decode('utf-8-sig'))
def lines(name):return [json.loads(s) for s in readbytes(name).decode('utf-8-sig').splitlines()]
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
def stamp(x):return Stamp(Source(x['source']),x['timestamp_s'],x['frame'],x['valid'])
def ego(x):return EgoState(Point(**x['position']),x['speed_mps'],x['yaw_rad'],stamp(x['stamp']))
def target(x):return MotionTarget(None if x['target'] is None else Point(**x['target']),x['speed_mps'],x['stop_required'],Behavior(x['behavior']),tuple(x['reasons']),stamp(x['stamp']))
def mean(x):return statistics.fmean(x) if x else None
def event(x):
    if x is None:return None
    return {k:x[k] for k in ['frame','t','relative_s','s','mode','binding','request_kmh','target_kmh','sensor_kmh','gt_kmh','throttle','brake','steer','error_mps','p','i_before','i_candidate','i_after','i_term','effort','reset_decrease','integral_accepted','gt_accel_mps2','sensor_minus_gt_kmh']}
def ranges(rows,predicate):
    groups=[];g=[]
    for x in rows:
        if predicate(x):g.append(x)
        elif g:groups.append(g);g=[]
    if g:groups.append(g)
    return groups
def exceed(rows,predicate,reference='request_kmh',value='gt_kmh'):
    g=ranges(rows,lambda x:predicate(x) and x[value]>x[reference])
    events=[]
    for part in g:
        i=rows.index(part[-1]);nxt=rows[i+1] if i+1<len(rows) else None
        events.append(dict(first=event(part[0]),last_above=event(part[-1]),next=event(nxt),samples=len(part),
            observed_span_s=part[-1]['t']-part[0]['t'],zoh_duration_s=sum(x['next_dt'] for x in part),
            mean_excess_kmh=mean([x[value]-x[reference] for x in part]),max_excess_kmh=max(x[value]-x[reference] for x in part)))
    flat=[x for p in g for x in p]
    return dict(episodes=events,count=len(g),samples=len(flat),total_observed_span_s=sum(x['observed_span_s'] for x in events),
        total_zoh_s=sum(x['next_dt'] for x in flat),mean_excess_kmh=mean([x[value]-x[reference] for x in flat]),
        max_excess_kmh=max((x[value]-x[reference] for x in flat),default=0))

source_names=['src/autonomy/controller.py','src/autonomy/behavior.py','src/autonomy/m3_urban.py','src/autonomy/m3_urban_ego.py',
 'src/autonomy/localization.py','src/autonomy/sensor_coordinates.py','src/autonomy/sensor_contract.py','src/autonomy/types.py',
 'src/autonomy/route.py','src/autonomy/shadow_profiles.py','src/autonomy/adapters/m1_adapter.py','src/autonomy/adapters/m2_control_adapter.py',
 'src/autonomy/adapters/m2_shadow_adapter.py','src/autonomy/adapters/m3_signal_control_adapter.py','src/autonomy/adapters/m3_urban_ego.py','scripts/run_m3_urban_ego.py']
for name in source_names:readbytes(name)
for name in ['AGENTS.md','PROJECT.md','STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md','docs/M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md','docs/M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md','docs/PRESENTATION_EVIDENCE_PLAN.md']:
    readbytes(name)
run_names=['m3urban-20261002-ego-only-02','m3urban-20261003-ego-only-video-01','m3urban-20261010-endpoint-01']
allrows={};summaries={}
for run in run_names:
    base='results/m3/'+run+'/';raw=lines(base+'control.jsonl');ticks=lines(base+'signal-ticks.jsonl');tickmap={x['frame']:x for x in ticks}
    result=read(base+'result.json');scenario=read(base+'scenario.json');settings=read(base+'sensors/sensor-settings.json')
    measurements=lines(base+'sensors/raw-sensors.jsonl');tickrequests=read(base+'tick-requests.json');collector=read(base+'sensors/collector.json')
    body=read(base+'body-supervision.json');pre=read(base+'pre.json');post=read(base+'post.json')
    route=read(scenario['route_file']);read(scenario['policy_file']);read(scenario['signal_reference'])
    read('results/m3/'+run+'-server/server-observation.json')
    manifest=read('results/m3/'+run+'-checks/'+('source-manifest-before.json' if 'endpoint' in run else 'source-manifest.json'))
    manifest_matches={n:manifest.get(n)==INPUTS[n]['sha256'] for n in source_names}
    assert all(v for n,v in manifest_matches.items() if n!='scripts/run_m3_urban_ego.py'),manifest_matches
    env=result['environment'];control=Controller(env['wheelbase_m'],env['max_steer_rad']);pi_errors=[];output=[]
    for idx,r in enumerate(raw):
        e=ego(tickmap[r['frame']]['ego']);ta=target(r['target']);gt=r['evaluation_only']['ego']
        assert (r['frame'],r['time'])==(e.stamp.frame,e.stamp.timestamp_s)==(gt['stamp']['frame'],gt['stamp']['timestamp_s'])
        assert e.speed_mps==r['sensor_speed_mps']
        before=control.integral;prev=control.previous_target;err=ta.speed_mps-e.speed_mps
        bypass=r['mode'] in ('STARTUP','ABORT');stop=ta.stop_required or ta.target is None
        reset=not bypass and not stop and prev is not None and ta.speed_mps<prev-.05
        candidate=None if bypass or stop else max(-2.,min(2.,(min(0.,before) if reset else before)+err*.05))
        effort=None if candidate is None else .55*err+.18*candidate
        if not bypass:
            command=control.step(e,ta,.05)
            differences={k:getattr(command,k)-r['command'][k] for k in ['steer','throttle','brake']}
            if any(abs(v)>1e-12 for v in differences.values()):pi_errors.append(dict(frame=r['frame'],differences=differences))
            assert asdict(command.stamp)==r['command']['stamp']
        dt=(r['time']-raw[idx-1]['time']) if idx else None
        if idx:assert r['frame']==raw[idx-1]['frame']+1 and abs(dt-.05)<1e-6
        output.append(dict(frame=r['frame'],t=r['time'],relative_s=0,s=r['progress_m'],mode=r['mode'],binding=','.join(r['binding']),
            request_kmh=scenario['request_mps']*3.6,target_kmh=ta.speed_mps*3.6,sensor_kmh=e.speed_mps*3.6,gt_kmh=gt['speed_mps']*3.6,
            throttle=r['command']['throttle'],brake=r['command']['brake'],steer=r['command']['steer'],
            error_mps=err,p=None if candidate is None else .55*err,i_before=before,i_candidate=candidate,i_after=control.integral,
            i_term=None if candidate is None else .18*candidate,effort=effort,reset_decrease=reset,integral_accepted=effort is not None and -1<effort<1,
            bypass=bypass,stop_required=ta.stop_required,sensor_minus_gt_kmh=(e.speed_mps-gt['speed_mps'])*3.6,
            gt_accel_mps2=None if not idx else (gt['speed_mps']-raw[idx-1]['evaluation_only']['ego']['speed_mps'])/dt,
            sensor_accel_mps2=None if not idx else (e.speed_mps-raw[idx-1]['sensor_speed_mps'])/dt,
            signal_cap_kmh=None if r['caps'].get('signal') is None else r['caps']['signal']*3.6,
            curve_cap_kmh=None if r['caps'].get('curvature') is None else r['caps']['curvature']*3.6,
            endpoint_cap_kmh=None if r['caps'].get('endpoint') is None else r['caps']['endpoint']*3.6,
            next_dt=raw[idx+1]['time']-r['time'] if idx+1<len(raw) else 0))
    assert not pi_errors,pi_errors[:5]
    start=next(x for x in output if x['throttle']>0);st=start['t']
    for x in output:x['relative_s']=x['t']-st
    pairs=defaultdict(dict)
    for m in measurements:
        assert m['kind'] not in pairs[m['sensor_frame']]
        pairs[m['sensor_frame']][m['kind']]=m
    provider=SensorEgoProvider(MapGeoReference(**settings['georeference']),PlanarMount(),TimingPolicy(.1,.1))
    sensor_diffs=[];bad_sensor=[];paired=0
    for frame,pair in sorted(pairs.items()):
        g=pair['gnss'];i=pair['imu'];t=g['sensor_timestamp_s']
        assert frame==i['sensor_frame']==g['collection_frame']==i['collection_frame']
        assert t==i['sensor_timestamp_s']==g['collection_simulation_time_s']==i['collection_simulation_time_s']
        gs=Stamp(Source.SENSOR,t,frame,True)
        estimate=provider.update(GnssMeasurement(str(g['sensor_id']),g['latitude'],g['longitude'],g['altitude'],gs),
            ImuMeasurement(str(i['sensor_id']),i['compass'],tuple(i['accelerometer']),tuple(i['gyroscope']),gs),SimulationClock(t,frame))
        if frame in tickmap and tickmap[frame]['ego'] is not None:
            recorded=ego(tickmap[frame]['ego']);assert estimate.status=='READY'
            diff=abs(estimate.ego.speed_mps-recorded.speed_mps);sensor_diffs.append(diff);paired+=1
            if diff>1e-10:bad_sensor.append([frame,diff])
    assert not bad_sensor,bad_sensor[:5]
    peak=max(output,key=lambda x:x['gt_kmh']);speak=max(output,key=lambda x:x['sensor_kmh'])
    first_gt=next(x for x in output if x['gt_kmh']>20);first_sensor=next(x for x in output if x['sensor_kmh']>=20)
    first_end=next(x for x in output if x['t']>first_gt['t'] and x['gt_kmh']<=20)
    peak_end=next(x for x in output if x['t']>peak['t'] and x['gt_kmh']<=20)
    cruise=lambda x:x['mode']=='CRUISE' and abs(x['target_kmh']-20)<1e-9
    initial=[]
    for x in output[output.index(start):]:
        if not cruise(x):break
        initial.append(x)
    low=[x for x in output if x['mode'] not in ('STARTUP','ABORT','SAFETY_STOP') and x['target_kmh']<20-1e-9]
    def metrics(xs):
        if not xs:return None
        errors=[x['gt_kmh']-x['target_kmh'] for x in xs]
        return dict(samples=len(xs),mae_kmh=mean([abs(e) for e in errors]),rmse_kmh=math.sqrt(mean([e*e for e in errors])),
            mean_signed_gt_minus_target_kmh=mean(errors),max_gt_minus_target_kmh=max(errors),
            max_event=event(max(xs,key=lambda x:x['gt_kmh']-x['target_kmh'])),
            brake_samples=sum(x['brake']>0 for x in xs),throttle_brake_switches=sum((a['throttle']>0 and b['brake']>0) or (a['brake']>0 and b['throttle']>0) for a,b in zip(xs,xs[1:])))
    # Lag estimates compare measured sequences only, on uninterrupted first CRUISE.
    lag=[]
    for k in range(-3,4):
        errors=[initial[i]['sensor_kmh']-initial[i-k]['gt_kmh'] for i in range(3,len(initial)-3)]
        lag.append(dict(gt_samples_earlier=k,rmse_kmh=math.sqrt(mean([e*e for e in errors]))))
    positive_above=[x for x in initial if x['sensor_kmh']>x['target_kmh'] and x['throttle']>0]
    full_after=[x for x in initial if x['throttle']==1]
    drop=next((x for x in initial if x['throttle']<1 and x['t']>full_after[0]['t']),None) if full_after else None
    brake=next((x for x in initial if x['brake']>0),None)
    lower=next(x for x in output if x['mode'] not in ('STARTUP','SAFETY_STOP') and x['target_kmh']<20-1e-9)
    summary=dict(run_id=run,rows=len(output),raw_sha256=INPUTS[base+'control.jsonl']['sha256'],started=result['started'],raw_status=result['status'],
        scene=dict(map=env['map'],blueprint=scenario['blueprint'],spawn=env['spawn'],wheelbase_m=env['wheelbase_m'],dt=scenario['dt'],noise=settings['noise_spec'],route_sha=INPUTS[scenario['route_file']]['sha256']),
        source_manifest_matches=manifest_matches,controller_replay=dict(compared=len(output)-sum(x['bypass'] for x in output),mismatches=pi_errors,initial_integral=0,initial_previous_target=None,max_abs_stored_integral=max(abs(x['i_after']) for x in output),
            bound_hits=sum(abs(x['i_candidate'] or 0)==2 for x in output),saturated_effort_samples=sum(abs(x['effort'] or 0)>=1 for x in output)),
        sensor_replay=dict(compared=paired,max_speed_difference_mps=max(sensor_diffs),bad=bad_sensor),
        first_acceleration=event(start),first_sensor_20=event(first_sensor),first_gt_above_20=event(first_gt),first_excess_end=event(first_end),
        peak_gt=event(peak),peak_sensor=event(speak),peak_excess_end=event(peak_end),first_lower_target=event(lower),
        first_throttle_drop=event(drop),first_brake=event(brake),max_overshoot_kmh=peak['gt_kmh']-20,max_overshoot_percent=(peak['gt_kmh']/20-1)*100,
        request_exceed_all=exceed(output,lambda x:True),request_exceed_cruise=exceed(output,cruise),initial_cruise=dict(first=event(initial[0]),last=event(initial[-1]),samples=len(initial),tracking=metrics(initial),
            exceed=exceed(output,lambda x:x in initial),positive_throttle_above_sensor_target_samples=len(positive_above),positive_throttle_above_first=event(positive_above[0] if positive_above else None),
            positive_throttle_above_last=event(positive_above[-1] if positive_above else None)),
        lower_target_tracking={m:metrics([x for x in low if x['mode']==m]) for m in sorted(set(x['mode'] for x in low))},
        safety_tracking=metrics([x for x in output if x['mode']=='SAFETY_STOP']),
        sensor_vs_gt=dict(all_mae_kmh=mean([abs(x['sensor_minus_gt_kmh']) for x in output]),max_abs_kmh=max(abs(x['sensor_minus_gt_kmh']) for x in output),
            max_event=event(max(output,key=lambda x:abs(x['sensor_minus_gt_kmh']))),peak_timestamp_delta_s=speak['t']-peak['t'],initial_lag_rmse=lag,
            initial_max_abs_kmh=max(abs(x['sensor_minus_gt_kmh']) for x in initial)),
        mode_counts=dict(Counter(x['mode'] for x in output)),collector=collector,pi_not_logged=True,actual_new_runs=0)
    summaries[run]=summary;allrows[run]=output
    save(run+'-summary.json',summary)
    with (HERE/(run+'-timeseries.csv')).open('x',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(output[0]));writer.writeheader();writer.writerows(output)
    save(run+'-timeseries.json',output)

comparisons=[];base=allrows[run_names[0]]
fields=['s','target_kmh','sensor_kmh','gt_kmh','throttle','brake','steer','i_after']
for name in run_names[1:]:
    other=allrows[name];prefix=0;maximum={k:0 for k in fields};mismatch=None
    for i,(a,b) in enumerate(zip(base,other)):
        differences={k:abs(a[k]-b[k]) for k in fields}
        for k,d in differences.items():maximum[k]=max(maximum[k],d)
        if mismatch is None and any(d>1e-12 for d in differences.values()):mismatch=dict(index=i,baseline=event(a),compared=event(b),differences=differences)
        if mismatch is None:prefix+=1
    peak_index=next(i for i,x in enumerate(base) if x['frame']==summaries[run_names[0]]['peak_gt']['frame'])
    comparisons.append(dict(baseline=run_names[0],compared=name,matching_initial_prefix_at_1e12=prefix,first_mismatch=mismatch,
        through_global_peak_max_difference={k:max(abs(base[i][k]-other[i][k]) for i in range(peak_index+1)) for k in fields},
        max_differences_by_same_start_cycle=maximum,
        whole_raw_file_sha_equal=summaries[run_names[0]]['raw_sha256']==summaries[name]['raw_sha256']))
save('comparison.json',comparisons);save('input-manifest.json',INPUTS)
save('analysis-checks.json',dict(status='PASS',source_hash_verified=True,controller_replay_total=sum(x['controller_replay']['compared'] for x in summaries.values()),
    controller_mismatches=0,sensor_replay_total=sum(x['sensor_replay']['compared'] for x in summaries.values()),sensor_mismatches=0,
    frame_time_pair_checks=True,actual_runs=0,forbidden_imports_loaded=[x for x in ['carla','rclpy','torch','rfdetr'] if x in sys.modules]))
for run,s in summaries.items():
    print(run,json.dumps({k:s[k] for k in ['rows','peak_gt','peak_sensor','first_acceleration','first_sensor_20','first_gt_above_20','first_excess_end','first_throttle_drop','first_brake','controller_replay','sensor_replay']},ensure_ascii=False))
