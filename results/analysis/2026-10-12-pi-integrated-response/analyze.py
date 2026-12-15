"""Stored observations only. No proposed controller, tuning or plant model."""
from pathlib import Path
import sys, json, importlib.util, importlib.abc, statistics
from dataclasses import asdict

class NoRuntime(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, *args):
        if fullname.split('.')[0] in {'carla','torch','rclpy','rfdetr'}:
            raise RuntimeError('Runtime imports prohibited: '+fullname)
sys.meta_path.insert(0, NoRuntime())
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('saved_inputs',ROOT/'results/m3/m3pi-20261012-candidate3-pair-01-checks/analyze_run.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
Controller=helper.Controller
RUNS={
 'B1':'m3pi-20261011-straight-baseline-05',
 'C1':'m3pi-20261011-straight-candidate-05',
 'B2':'m3pi-20261011-candidate2-baseline-01',
 'C2':'m3pi-20261011-candidate2-candidate-01',
 'B3':'m3pi-20261012-candidate3-baseline-01',
 'C3':'m3pi-20261012-candidate3-candidate-01'}
def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
def describe(x):
    return dict(n=len(x),min=min(x),mean=statistics.mean(x),max=max(x)) if x else None
def analyze(label,run):
    folder=ROOT/'results/m3'/run
    result=helper.read(folder/'result.json');plan=result['plan'];env=result['environment']
    rows=[json.loads(x) for x in (folder/result['control_log']['path']).read_text('utf-8-sig').splitlines()]
    metrics=helper.read(ROOT/'results/m3'/f'{run}-checks/metrics.json')
    first=next(r for r in rows if r['mode']=='CRUISE' and r['command']['throttle']>0 and r['returned'] and r['cycle_completed'])
    origin=first['time'];assert origin==metrics['origin']['time']
    ctrl=Controller(env['wheelbase_m'],env['max_steer_rad'],integral_policy=plan['controller_integral_policy'],integral_parameters=plan.get('controller_integral_parameters'))
    timeline=[]; trace_checks=0
    for k,r in enumerate(rows):
        ego,target=helper.inputs(r);before=ctrl.integral;previous_target=ctrl.previous_target
        cmd=ctrl.step(ego,target,.05)
        assert asdict(cmd)==r['command'],(label,r['frame'])
        if 'integral_trace' in r:
            assert ctrl.last_integral_trace==r['integral_trace'];trace_checks+=1
        error=target.speed_mps-ego.speed_mps;trace=ctrl.last_integral_trace
        used=None
        if not target.stop_required and target.target is not None:
            adjusted=before
            if previous_target is not None and target.speed_mps<previous_target-.05:adjusted=min(0,adjusted)
            if plan['controller_integral_policy']=='release_positive_on_target' and error<=0 and adjusted>0:adjusted=0
            used=trace['integral_used'] if trace else max(-2,min(2,adjusted+.05*error))
        p=.55*error if used is not None else None;i=.18*used if used is not None else None
        u=p+i if used is not None else None
        if u is not None:assert cmd.throttle==max(0,min(1,u)) and cmd.brake==max(0,min(1,-u))
        gt=r['evaluation_only']['ego']['speed_mps']
        item=dict(t=r['time']-origin,simulation_time=r['time'],frame=r['frame'],target_kmh=target.speed_mps*3.6,
            sensor_kmh=ego.speed_mps*3.6,gt_kmh=gt*3.6,error=error,integral_before=before,integral_used=used,
            integral_stored=ctrl.integral,p=p,i=i,u_raw=u,u_clipped=cmd.throttle-cmd.brake,
            throttle=cmd.throttle,brake=cmd.brake,trace=trace,mode=r['mode'])
        for offset,name in [(-1,'a_before'),(1,'a_after')]:
            j=k+offset
            if 0<=j<len(rows):
                dt=rows[j]['time']-r['time'];assert abs(abs(dt)-.05)<1e-6
                item[name]=(rows[j]['evaluation_only']['ego']['speed_mps']-gt)/dt
        for n in [2,5]:
            if k+n<len(rows):item[f'a_next_{n*50}ms']=(rows[k+n]['evaluation_only']['ego']['speed_mps']-gt)/(rows[k+n]['time']-r['time'])
        if k:
            old=rows[k-1]['evaluation_only']['ego']['speed_mps']
            item.update(sensor_minus_gt_kmh=(ego.speed_mps-gt)*3.6,sensor_minus_previous_gt_kmh=(ego.speed_mps-old)*3.6,
                        sensor_minus_mid_gt_kmh=(ego.speed_mps-(old+gt)/2)*3.6)
        timeline.append(item)
    window=[r for r in timeline if 0<=r['t']<15]
    assert all(abs(r['target_kmh']-20)<1e-12 and r['mode']=='CRUISE' for r in window)
    reach=next(r for r in window if r['gt_kmh']>=20)
    after=[r for r in window if r['t']>=reach['t']]
    events=dict(first_gt_reach=reach,first_gt_exceed=next(r for r in window if r['gt_kmh']>20),
        first_sensor_reach=next(r for r in window if r['sensor_kmh']>=20),peak_gt=max(window,key=lambda r:r['gt_kmh']),
        first_brake=next((r for r in window if r['brake']>0),None),
        first_below=next((r for r in after if r['gt_kmh']<20),None))
    events['meaningful_switches']=[min(window,key=lambda r:abs(r['t']-t)) for t in metrics['windows']['temporal']['meaningful_switches']['times_s']]
    events['gt_upcrossings']=[b for a,b in zip(window,window[1:]) if a['gt_kmh']<20<=b['gt_kmh']]
    events['gt_downcrossings']=[b for a,b in zip(window,window[1:]) if a['gt_kmh']>=20>b['gt_kmh']]
    events['local_troughs_after_reach']=[b for a,b,c in zip(window,window[1:],window[2:]) if b['t']>=reach['t'] and a['gt_kmh']>b['gt_kmh']<c['gt_kmh']]
    sample_times=[4.35,4.4,4.45,4.5,4.55,4.6,4.65,4.95,5.05,5.2,5.3,8.3,8.35,8.4,8.45,8.5,8.55,8.6,8.65,8.85,9.05]
    events['selected_times']=[min(window,key=lambda r:abs(r['t']-t)) for t in sample_times]
    summary=dict(run=run,origin=dict(time=origin,frame=first['frame']),commands_exact=len(rows),trace_exact=trace_checks,
        window_samples=len(window),request=plan,physics=env.get('physics'),metrics=metrics['windows']['temporal'],
        full_throttle_samples=sum(r['throttle']==1 for r in window),saturated_after_reach=sum(abs(r['u_raw'])>=1 for r in after),
        integral_limit_after_reach=sum(abs(r['integral_used'])==2 for r in after),brake_samples=sum(r['brake']>0 for r in window),
        positive_throttle_deceleration_after_reach=describe([r['a_after'] for r in after if r['throttle']>0 and r['a_after']<0]),
        brake_positive_acceleration=describe([r['a_after'] for r in window if r['brake']>0 and r['a_after']>0]),
        sensor_gt_comparison={key:dict(mae_kmh=statistics.mean(abs(r[key]) for r in window),max_abs_kmh=max(abs(r[key]) for r in window)) for key in ['sensor_minus_gt_kmh','sensor_minus_previous_gt_kmh','sensor_minus_mid_gt_kmh']},
        acceleration=describe([r['a_after'] for r in window]),events=events)
    return summary,timeline
if __name__=='__main__':
    summaries={};timelines={}
    for label,run in RUNS.items():
        summaries[label],timelines[label]=analyze(label,run)
        print(label,'commands exact',summaries[label]['commands_exact'])
    save('summary.json',summaries);save('timelines.json',timelines)
    print('TOTAL EXACT',sum(x['commands_exact'] for x in summaries.values()))
