"""Post-run original-log diagnostics; never calls CARLA or changes verdict criteria."""
from pathlib import Path
import json,sys,math
from dataclasses import asdict
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];sys.path.insert(0,str(ROOT/'src'))
from autonomy.controller import Controller
from autonomy.types import Stamp,Source,Point,EgoState,MotionTarget,Behavior
from autonomy.m3_pi_metrics import evaluate_folder
def read(p):return json.loads(p.read_text('utf-8-sig'))
def stamp(x):return Stamp(Source(x['source']),x['timestamp_s'],x['frame'],x['valid'])
def inputs(r):
    e,t=r['sensor_ego'],r['target']
    return (EgoState(Point(**e['position']),e['speed_mps'],e['yaw_rad'],stamp(e['stamp'])),
        MotionTarget(None if t['target'] is None else Point(**t['target']),t['speed_mps'],t['stop_required'],Behavior(t['behavior']),tuple(t['reasons']),stamp(t['stamp'])))
def save(p,x):
    with p.open('x',encoding='utf-8') as f:json.dump(x,f,ensure_ascii=False,indent=2,allow_nan=False)
def intervals(rows,start,end,predicate):
    episodes=[]
    for a,b in zip(rows,rows[1:]):
        lo=max(a['relative_s'],start);hi=min(b['relative_s'],end)
        if hi<=lo or not predicate(a):continue
        if episodes and abs(episodes[-1]['end_s']-lo)<1e-6:episodes[-1]['end_s']=hi;episodes[-1]['duration_s']+=hi-lo
        else:episodes.append(dict(start_s=lo,end_s=hi,duration_s=hi-lo))
    return dict(total_s=sum(e['duration_s'] for e in episodes),longest_s=max((e['duration_s'] for e in episodes),default=0.),episodes=episodes)
def main(kind):
    s=read(HERE/(kind+'-session.json'));folder=Path(s['Raw']);checks=Path(s['Checks'])
    criteria=read(ROOT/'config/m3_pi_straight_criteria.json');m,r=evaluate_folder(folder,criteria)
    assert m==read(checks/'metrics.json')
    rows=[json.loads(x) for x in (folder/r['control_log']['path']).read_text('utf-8').splitlines()]
    origin=m['origin']['time'];env=r['environment'];plan=r['plan']
    ctrl=Controller(env['wheelbase_m'],env['max_steer_rad'],integral_policy=plan['controller_integral_policy'],integral_parameters=plan.get('controller_integral_parameters'))
    timeline=[]
    for row in rows:
        before=ctrl.integral;e,t=inputs(row);cmd=ctrl.step(e,t,.05)
        assert asdict(cmd)==row['command'],row['frame']
        if kind=='candidate':assert ctrl.last_integral_trace==row['integral_trace'],row['frame']
        timeline.append(dict(frame=row['frame'],relative_s=row['time']-origin,sensor_kmh=e.speed_mps*3.6,
            gt_kmh=row['evaluation_only']['ego']['speed_mps']*3.6,throttle=cmd.throttle,brake=cmd.brake,
            integral_before=before,integral_after=ctrl.integral,trace=row.get('integral_trace'),mode=row['mode']))
    temporal=[x for x in timeline if 0<=x['relative_s']<15]
    first=lambda test:next((x for x in temporal if test(x)),None)
    reach=m['windows']['temporal']['reach_s']['gt']
    diagnostic=dict(run_id=s['RunId'],scope='ACTUAL_LOG_ANALYSIS',commands_replayed=len(rows),command_mismatches=0,
        integral_provenance='RECORDED_AND_EXACT_REPLAY_CHECKED' if kind=='candidate' else 'RECONSTRUCTED_EXACT_COMMAND_REPLAY',
        peak_events={name:{k:next(x for x in timeline if x['relative_s']>=0 and x['relative_s']<w['duration_s'] and x[k+'_kmh']==w['peak_kmh'][k]) for k in ['sensor','gt']} for name,w in m['windows'].items()},
        first_suppression=first(lambda x:x['trace'] is not None and x['trace']['weight']>0),
        first_gt_reach=first(lambda x:x['gt_kmh']>=20),first_sensor_reach=first(lambda x:x['sensor_kmh']>=20),
        below_target_after_gt_reach=None if reach is None else intervals(timeline,reach,15,lambda x:x['gt_kmh']<20),
        both_within_half_kmh=intervals(timeline,0,15,lambda x:max(abs(x['sensor_kmh']-20),abs(x['gt_kmh']-20))<=.5),
        meaningful_switch_events=[next(x for x in temporal if abs(x['relative_s']-t)<1e-6) for t in m['windows']['temporal']['meaningful_switches']['times_s']],
        endpoint=rows[-1]['endpoint_evaluation'],safety_stop_cycles=sum(x['mode']=='SAFETY_STOP' for x in rows),
        abort_cycles=sum(bool(x['abort']) for x in rows),invalid_commands=sum(not x['command']['stamp']['valid'] for x in rows),
        command_counts={k:r[k] for k in ['command_attempts','command_returns','completed_cycles']},
        min_margin=m['min_whole_body_margin_m'],life=read(checks/'lifecycle.json'),gate=read(checks/'completion-gate.json'))
    if kind=='baseline':
        extra=(diagnostic['gate']['status']=='BASELINE_VALID_FOR_COMPARISON' and not diagnostic['safety_stop_cycles']
               and not diagnostic['abort_cycles'] and not diagnostic['invalid_commands']
               and all(w['complete'] and not w['interference'] for w in m['windows'].values())
               and abs(m['windows']['temporal']['fixed_late_error']['gt']['duration_s']-5)<1e-6
               and diagnostic['endpoint']['complete'])
        diagnostic['supplemental_baseline_gate']='PASS' if extra else 'FAIL'
    save(checks/'diagnostics.json',diagnostic);save(checks/'diagnostic-timeline.json',timeline)
    print(json.dumps(dict(run=s['RunId'],gate=diagnostic['gate']['status'],conditions=m['conditions'],
        performance=m['performance'],windows={k:{n:w[n] for n in ['peak_kmh','overspeed_zoh_s','reach_s','tracking_after_gt_reach','meaningful_switches','sensor_target_crossing_boundaries']} for k,w in m['windows'].items()},
        supplemental=diagnostic.get('supplemental_baseline_gate')),indent=2))
    if kind=='baseline' and not extra:raise SystemExit(1)
if __name__=='__main__':main(sys.argv[1])
