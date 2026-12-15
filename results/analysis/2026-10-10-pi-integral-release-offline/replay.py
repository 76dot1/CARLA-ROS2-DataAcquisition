"""Two-pass replay: baseline gate must pass before candidate assessment."""
from pathlib import Path
import sys,importlib.abc,json,math,csv,hashlib
from dataclasses import asdict
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'src'))
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'carla','torch','rclpy','rfdetr'}:raise RuntimeError('Prohibited runtime '+fullname)
sys.meta_path.insert(0,Block())
from autonomy.controller import Controller,RELEASE_POSITIVE_INTEGRAL_POLICY as POLICY
from autonomy.types import Stamp,Source,Point,EgoState,MotionTarget,Behavior
RUNS=['m3urban-20261002-ego-only-02','m3urban-20261003-ego-only-video-01','m3urban-20261010-endpoint-01']
def read(p):return json.loads(p.read_text('utf-8-sig'))
def lines(p):return [json.loads(x) for x in p.read_text('utf-8-sig').splitlines()]
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)
def stamp(x):return Stamp(Source(x['source']),x['timestamp_s'],x['frame'],x['valid'])
def ego(x):return EgoState(Point(**x['position']),x['speed_mps'],x['yaw_rad'],stamp(x['stamp']))
def target(x):return MotionTarget(None if x['target'] is None else Point(**x['target']),x['speed_mps'],x['stop_required'],Behavior(x['behavior']),tuple(x['reasons']),stamp(x['stamp']))
data={};checks=[];inputs={}
for run in RUNS:
    base=ROOT/'results/m3'/run
    for name in ('control.jsonl','signal-ticks.jsonl','result.json','scenario.json'):
        p=base/name;inputs[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    raw=lines(base/'control.jsonl');ticks={x['frame']:x for x in lines(base/'signal-ticks.jsonl')};env=read(base/'result.json')['environment']
    c=Controller(env['wheelbase_m'],env['max_steer_rad']);mismatches=[];count=0;maximum=0.
    for r in raw:
        if r['mode'] in ('STARTUP','ABORT'):continue
        e=ego(ticks[r['frame']]['ego']);ta=target(r['target']);cmd=c.step(e,ta,.05);count+=1
        diff={k:getattr(cmd,k)-r['command'][k] for k in ('steer','throttle','brake')}
        maximum=max(maximum,*[abs(x) for x in diff.values()])
        if any(v!=0. for v in diff.values()) or asdict(cmd.stamp)!=r['command']['stamp']:
            mismatches.append(dict(frame=r['frame'],difference=diff,stamp_match=asdict(cmd.stamp)==r['command']['stamp']))
    checks.append(dict(run=run,compared=count,max_abs_difference=maximum,mismatches=mismatches))
    data[run]=(raw,ticks,env)
gate=dict(compared=sum(x['compared'] for x in checks),mismatches=sum(len(x['mismatches']) for x in checks),runs=checks)
save('baseline-replay.json',gate);save('input-manifest.json',inputs)
assert gate['compared']==3341 and gate['mismatches']==0,gate
print('BASELINE GATE: 3341 commands exactly equal, including stamps')

def trace(c,e,t,bypass):
    before=c.integral;error=t.speed_mps-e.speed_mps
    stop=t.stop_required or t.target is None
    decrease=not bypass and not stop and c.previous_target is not None and t.speed_mps<c.previous_target-.05
    after_drop=min(0.,before) if decrease else before
    release=not bypass and not stop and c.integral_policy==POLICY and error<=0 and after_drop>0
    integral=None if bypass or stop else max(-2.,min(2.,(0. if release else after_drop)+error*.05))
    effort=None if integral is None else .55*error+.18*integral
    cmd=None if bypass else c.step(e,t,.05)
    if cmd and effort is not None:
        assert cmd.throttle==max(0.,min(1.,effort)) and cmd.brake==max(0.,min(1.,-effort))
    return cmd,dict(i_before=before,i_after=c.integral,i_used=integral,i_term=None if integral is None else .18*integral,
                    effort=effort,released=release,target_drop=decrease)
def metrics(rows):
    def switches(prefix):
        return sum((a[prefix+'throttle']>0 and b[prefix+'brake']>0) or (a[prefix+'brake']>0 and b[prefix+'throttle']>0)
                   for a,b in zip(rows,rows[1:]) if b['frame']==a['frame']+1)
    under=[r for r in rows if r['error_mps']>0 and not r['stop'] and not r['bypass']]
    return dict(samples=len(rows),command_changes=sum(r['b_throttle']!=r['c_throttle'] or r['b_brake']!=r['c_brake'] for r in rows),
        releases=[r['frame'] for r in rows if r['c_released']],
        baseline_above_throttle=sum(r['error_mps']<=0 and r['b_throttle']>0 for r in rows),
        candidate_above_throttle=sum(r['error_mps']<=0 and r['c_throttle']>0 for r in rows),
        below_target_samples=len(under),below_target_throttle_reduced=sum(r['c_throttle']<r['b_throttle'] for r in under),
        max_below_target_throttle_reduction=max((r['b_throttle']-r['c_throttle'] for r in under),default=0.),
        below_target_candidate_brake=sum(r['c_brake']>0 for r in under),
        unnecessary_brake_frames=[r['frame'] for r in under if r['c_brake']>0 and max(r['sensor_kmh'],r['gt_kmh'])<=r['target_kmh']-.5],
        baseline_brake_samples=sum(r['b_brake']>0 for r in rows),candidate_brake_samples=sum(r['c_brake']>0 for r in rows),
        baseline_switches=switches('b_'),candidate_switches=switches('c_'),
        max_throttle_difference=max((abs(r['b_throttle']-r['c_throttle']) for r in rows),default=0.),
        max_brake_difference=max((abs(r['b_brake']-r['c_brake']) for r in rows),default=0.))
summary={}
for run,(raw,ticks,env) in data.items():
    b=Controller(env['wheelbase_m'],env['max_steer_rad']);c=Controller(env['wheelbase_m'],env['max_steer_rad'],integral_policy=POLICY)
    rows=[]
    for r in raw:
        e=ego(ticks[r['frame']]['ego']);ta=target(r['target']);bypass=r['mode'] in ('STARTUP','ABORT')
        bc,bt=trace(b,e,ta,bypass);cc,ct=trace(c,e,ta,bypass)
        bc=asdict(bc) if bc else r['command'];cc=asdict(cc) if cc else r['command']
        assert bc['steer']==cc['steer'] and bc['stamp']==cc['stamp']
        assert all(math.isfinite(cc[k]) for k in ('steer','throttle','brake'))
        assert -1<=cc['steer']<=1 and 0<=cc['throttle']<=1 and 0<=cc['brake']<=1 and cc['throttle']*cc['brake']==0
        assert -2<=c.integral<=2
        if not bypass and not ta.stop_required and ta.speed_mps<=e.speed_mps:assert cc['throttle']==0 and c.integral<=0
        row=dict(frame=r['frame'],t=r['time'],s=r['progress_m'],mode=r['mode'],binding=','.join(r['binding']),
                 sensor_kmh=e.speed_mps*3.6,gt_kmh=r['evaluation_only']['ego']['speed_mps']*3.6,target_kmh=ta.speed_mps*3.6,
                 error_mps=ta.speed_mps-e.speed_mps,p=.55*(ta.speed_mps-e.speed_mps),stop=ta.stop_required,bypass=bypass)
        for prefix,command,tr in [('b_',bc,bt),('c_',cc,ct)]:
            row.update({prefix+k:v for k,v in tr.items()});row.update({prefix+k:command[k] for k in ('throttle','brake','steer')})
        rows.append(row)
    first=next(r for r in rows if r['b_throttle']>0);cross=next(r for r in rows if r['error_mps']<=0 and r['t']>=first['t'])
    for r in rows:r['relative_s']=r['t']-first['t']
    initial=[r for r in rows if r['t']>=first['t'] and r['s']<=40.1 and r['target_kmh']==20]
    restarts=[r for a,r in zip(rows,rows[1:]) if a['stop'] and not r['stop'] and not r['bypass']]
    switch_times=[r['t'] for a,r in zip(initial,initial[1:]) if (a['c_throttle']>0 and r['c_brake']>0) or (a['c_brake']>0 and r['c_throttle']>0)]
    summary[run]=dict(all=metrics(rows),initial_cruise=metrics(initial),peak=max(rows,key=lambda r:r['gt_kmh']),
        first_release=next((r for r in rows if r['c_released']),None),
        before_first_sensor_cross_identical=all(r['b_throttle']==r['c_throttle'] and r['b_brake']==r['c_brake'] for r in rows if r['t']<cross['t']),
        max_initial_switches_in_one_second=max((sum(t<=v<t+1 for v in switch_times) for t in switch_times),default=0),
        by_mode={m:metrics([r for r in rows if r['mode']==m]) for m in sorted({r['mode'] for r in rows})},
        by_binding={m:metrics([r for r in rows if r['binding']==m]) for m in sorted({r['binding'] for r in rows})},
        restarts=restarts,actual_runs=0,new_vehicle_trajectory='NOT_VERIFIED')
    save(run+'-commands.json',rows)
    with (HERE/(run+'-commands.csv')).open('x',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
save('comparison.json',summary)
save('replay-checks.json',dict(status='PASS',baseline_commands=3341,exact_mismatches=0,candidate_commands=3341,forbidden_imports=[k for k in ('carla','rclpy','torch','rfdetr') if k in sys.modules],actual=0))
for run,s in summary.items():print(run,json.dumps({k:v for k,v in s.items() if k in ('all','initial_cruise','peak','before_first_sensor_cross_identical','max_initial_switches_in_one_second')}))
