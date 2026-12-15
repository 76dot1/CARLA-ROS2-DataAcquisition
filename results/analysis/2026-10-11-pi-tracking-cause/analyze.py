"""Saved actual data only. Reconstruct EXISTING controllers; no new policy or plant."""
from pathlib import Path
import csv, hashlib, importlib.abc, json, math, subprocess, sys
from dataclasses import asdict
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'src'))
class NoRuntime(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.')[0] in {'carla','torch','rclpy','rfdetr'}:
            raise RuntimeError('OFFLINE_ONLY '+fullname)
sys.meta_path.insert(0,NoRuntime())
from autonomy.controller import Controller
from autonomy.types import Stamp,Source,Point,EgoState,MotionTarget,Behavior
from autonomy.m3_pi_metrics import evaluate_folder

def read(p):return json.loads(p.read_text('utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
def stamp(x):return Stamp(Source(x['source']),x['timestamp_s'],x['frame'],x['valid'])
def ego(x):return EgoState(Point(**x['position']),x['speed_mps'],x['yaw_rad'],stamp(x['stamp']))
def target(x):return MotionTarget(None if x['target'] is None else Point(**x['target']),x['speed_mps'],x['stop_required'],Behavior(x['behavior']),tuple(x['reasons']),stamp(x['stamp']))
def write_csv(name,rows):
    with (HERE/name).open('x',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def trace(c,r):
    e,t=ego(r['sensor_ego']),target(r['target']);before=c.integral
    error=t.speed_mps-e.speed_mps
    stop=t.stop_required or t.target is None
    drop=not stop and c.previous_target is not None and t.speed_mps<c.previous_target-.05
    after_drop=min(0.,before) if drop else before
    release=not stop and c.integral_policy=='release_positive_on_target' and error<=0 and after_drop>0
    used=None if stop else max(-2.,min(2.,(0. if release else after_drop)+error*.05))
    p=None if stop else .55*error
    i=None if stop else .18*used
    effort=None if stop else p+i
    no_release=None if stop else p+.18*max(-2.,min(2.,after_drop+error*.05))
    cmd=c.step(e,t,.05)
    if not stop:
        assert cmd.throttle==max(0.,min(1.,effort)) and cmd.brake==max(0.,min(1.,-effort))
        assert c.integral==(used if -1<effort<1 else (0. if release else after_drop))
    return cmd,dict(error_mps=error,i_before=before,i_used=used,i_after=c.integral,p_term=p,i_term=i,effort=effort,
        released=release,stop=stop,target_drop=drop,effort_without_this_reset=no_release)

def attribution(rows,start,end,field):
    """Fixed original ZOH intervals, additive diagnostic partitions, never new metrics."""
    total=end-start;bins={}
    for r,n in zip(rows,rows[1:]):
        dt=max(0.,min(n['relative_s'],end)-max(r['relative_s'],start))
        if not dt:continue
        speed=r['gt_kmh'];acc=r['gt_accel_before_mps2'];err=r[field]-20
        phase=('above_accelerating' if acc>0 else 'above_decelerating') if speed>=20 else ('below_reaccelerating' if acc>0 else 'below_decelerating')
        b=bins.setdefault(phase,dict(duration_s=0.,abs_error_integral=0.,square_error_integral=0.))
        b['duration_s']+=dt;b['abs_error_integral']+=abs(err)*dt;b['square_error_integral']+=err*err*dt
    for b in bins.values():
        b['mae_contribution_kmh']=b['abs_error_integral']/total
        b['mse_contribution_kmh2']=b['square_error_integral']/total
    return dict(duration_s=total,bins=bins,mae_kmh=sum(b['abs_error_integral'] for b in bins.values())/total,
                rmse_kmh=math.sqrt(sum(b['square_error_integral'] for b in bins.values())/total))

def episodes(rows,predicate,end=15.):
    values=[]
    for r,n in zip(rows,rows[1:]):
        t=r['relative_s'];dt=min(n['relative_s'],end)-max(t,0.)
        if t<0 or dt<=0 or not predicate(r):continue
        if values and abs(values[-1]['end_s']-t)<1e-6: values[-1]['end_s']=t+dt;values[-1]['duration_s']+=dt
        else:values.append(dict(start_s=t,end_s=t+dt,duration_s=dt,first_frame=r['frame']))
    return values

def main():
    docs=['STATUS.md','NEXT_ACTIONS.md','CHATGPT_HANDOFF.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']
    inputs=['src/autonomy/controller.py','src/autonomy/m3_pi_metrics.py','src/autonomy/m3_pi_straight.py','src/autonomy/types.py','config/m3_pi_straight_criteria.json',
            'docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md','results/m3/m3pi-20261011-straight-pair-04-checks/comparison.json']
    for kind in ['baseline','candidate']:
        inputs += [f'results/m3/m3pi-20261011-straight-{kind}-05/{n}' for n in ['control.jsonl','result.json']]
        inputs += [f'results/m3/m3pi-20261011-straight-{kind}-05-checks/metrics.json',f'config/m3_pi_straight_{kind}.json']
    save('input-manifest.json',{p:sha(ROOT/p) for p in inputs})
    visible=subprocess.check_output(['git','ls-files','-z','--cached','--others','--exclude-standard'],cwd=ROOT).decode().split('\0')
    save('before.json',dict(head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip(),
        status=subprocess.check_output(['git','-c','core.quotepath=false','status','--short'],cwd=ROOT).decode(),visible=[p for p in visible if p],
        locks=[str(p) for p in (ROOT/'.git').rglob('*.lock')],docs={p:sha(ROOT/p) for p in docs}))
    for p in docs:
        q=HERE/'before-docs'/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes((ROOT/p).read_bytes())
    criteria=read(ROOT/'config/m3_pi_straight_criteria.json');summary={}
    for kind in ['baseline','candidate']:
        folder=ROOT/f'results/m3/m3pi-20261011-straight-{kind}-05'
        raw=[json.loads(x) for x in (folder/'control.jsonl').read_text().splitlines()]
        metrics,result=evaluate_folder(folder,criteria)
        assert metrics==read(ROOT/f'results/m3/m3pi-20261011-straight-{kind}-05-checks/metrics.json')
        env=result['environment'];policy=result['plan']['controller_integral_policy']
        c=Controller(env['wheelbase_m'],env['max_steer_rad'],integral_policy=policy)
        origin=metrics['origin']['time'];rows=[];mismatch=[]
        for idx,r in enumerate(raw):
            cmd,tr=trace(c,r)
            if asdict(cmd)!=r['command']:mismatch.append(r['frame'])
            gt=r['evaluation_only']['ego']['speed_mps'];t=r['time']
            before=None if not idx else (gt-raw[idx-1]['evaluation_only']['ego']['speed_mps'])/(t-raw[idx-1]['time'])
            after=None if idx+1==len(raw) else (raw[idx+1]['evaluation_only']['ego']['speed_mps']-gt)/(raw[idx+1]['time']-t)
            row=dict(frame=r['frame'],time=t,relative_s=t-origin,request_kmh=r['caps'].get('request',None),target_kmh=r['target']['speed_mps']*3.6,
                sensor_kmh=r['sensor_speed_mps']*3.6,gt_kmh=gt*3.6,throttle=r['command']['throttle'],brake=r['command']['brake'],
                mode=r['mode'],gt_accel_before_mps2=before,gt_accel_after_mps2=after,**tr)
            row['request_kmh']=None if row['request_kmh'] is None else row['request_kmh']*3.6
            rows.append(row)
        assert not mismatch,mismatch
        write_csv(kind+'-timeline.csv',rows);save(kind+'-timeline.json',rows)
        times=metrics['windows']['temporal']['meaningful_switches']['times_s'];switches=[]
        for time in times:
            idx=next(i for i,r in enumerate(rows) if abs(r['relative_s']-time)<1e-7)
            windows={}
            for seconds in [.1,.25,.5]:
                n=rows[idx+round(seconds/.05)]
                windows[str(seconds)]=(n['gt_kmh']-rows[idx]['gt_kmh'])/3.6/(n['time']-rows[idx]['time'])
            switches.append(dict(previous=rows[idx-1],current=rows[idx],forward_mean_acceleration=windows))
        attr={}
        for win in ['spatial','temporal']:
            end=metrics['windows'][win]['duration_s'];start=metrics['windows'][win]['reach_s']['gt'];attr[win]={}
            for key in ['sensor','gt']:
                a=attribution(rows,start,end,key+'_kmh');expected=metrics['windows'][win]['tracking_after_gt_reach'][key]
                assert abs(a['mae_kmh']-expected['mae_kmh'])<1e-12
                assert abs(a['rmse_kmh']-expected['rmse_kmh'])<1e-12
                attr[win][key]=a
        selected=[r for r in rows if 0<=r['relative_s']<15]
        releases=[r for r in selected if r['released']]
        extrema=[]
        for i,r in enumerate(rows[1:-1],1):
            if 4.5<=r['relative_s']<15 and (rows[i-1]['gt_kmh']<r['gt_kmh']>rows[i+1]['gt_kmh'] or rows[i-1]['gt_kmh']>r['gt_kmh']<rows[i+1]['gt_kmh']):
                extrema.append(dict(kind='peak' if rows[i-1]['gt_kmh']<r['gt_kmh'] else 'trough',**r))
        errors=[r['sensor_kmh']-r['gt_kmh'] for r in selected]
        tracking=[r for r in selected if r['relative_s']>=4.5]
        same_windows_target=all(r['request_kmh']==20 and r['target_kmh']==20 for r in selected)
        summary[kind]=dict(policy=policy,replayed=len(rows),mismatches=mismatch,metrics_identical=True,constant_request_and_target_20=same_windows_target,
            releases=releases,switches=switches,attribution=attr,extrema=extrema,
            sensor_minus_gt=dict(mean_kmh=sum(errors)/len(errors),rms_kmh=math.sqrt(sum(e*e for e in errors)/len(errors)),max_abs_kmh=max(map(abs,errors))),
            above=episodes(rows,lambda r:r['gt_kmh']>20),below=episodes(rows,lambda r:r['gt_kmh']<20),
            near_target=episodes(rows,lambda r:4.5<=r['relative_s'] and max(abs(r['sensor_kmh']-20),abs(r['gt_kmh']-20))<=.5),
            first_reacceleration_after_release=next((r for r in rows if releases and r['relative_s']>releases[0]['relative_s'] and r['throttle']>0),None),
            acceleration_phase=metrics['windows']['temporal']['acceleration_error'],metrics=metrics)
    save('summary.json',summary)
    b,c=[read(HERE/(k+'-timeline.json')) for k in ['baseline','candidate']]
    a=[r for r in b if 0<=r['relative_s']<4.5];z=[r for r in c if 0<=r['relative_s']<4.5]
    save('checks.json',dict(status='PASS',commands_reconstructed=sum(s['replayed'] for s in summary.values()),command_mismatches=0,
        frozen_metrics_exact_match=True,additive_attributions=8,initial_90_rows_equal=all(all(abs(x[f]-y[f])<1e-10 for f in ['sensor_kmh','gt_kmh','throttle','brake','i_before','effort']) for x,y in zip(a,z)) and len(a)==len(z)==90,
        runtime_imports=[k for k in ['carla','torch','rfdetr','rclpy'] if k in sys.modules],actual=0,new_policy_implemented=False))
    for k,s in summary.items():
        print(k,'replayed',s['replayed'],'releases',[(round(r['relative_s'],3),r['i_before'],r['i_after']) for r in s['releases']])
        print('switches',[(r['current']['frame'],round(r['current']['relative_s'],3)) for r in s['switches']])
        print('GT attribution',json.dumps(s['attribution']['temporal']['gt']))

if __name__=='__main__':main()
