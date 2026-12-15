"""Frozen-input command diagnostics. No vehicle prediction or CARLA imports."""
import importlib.util
import json
import math
from dataclasses import asdict
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'src'))
spec=importlib.util.spec_from_file_location('guard',HERE/'run_tests.py')
guard=importlib.util.module_from_spec(spec);spec.loader.exec_module(guard)
spec=importlib.util.spec_from_file_location('inputs_only',ROOT/'results/m3/m3pi-20261011-candidate2-pair-01-checks/analyze_run.py')
saved=importlib.util.module_from_spec(spec);spec.loader.exec_module(saved)
from autonomy.controller import Controller,APPROACH_INTEGRAL_POLICY,NEAR_TARGET_INTEGRAL_POLICY
spec=importlib.util.spec_from_file_location('autonomy.frozen_c2',HERE/'before-files/src/autonomy/controller.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
read=saved.read
params=read(ROOT/'config/m3_pi_straight_candidate2.json')['controller_integral_parameters']

class Ablation(old.Controller):
    """Remove one term on frozen input, not a deployable policy."""
    def __init__(self,mode):
        super().__init__(integral_policy=APPROACH_INTEGRAL_POLICY,integral_parameters=params)
        self.mode=mode
    def _approach_integral(self,ego,target,error,dt):
        super()._approach_integral(ego,target,error,dt)
        t=self.last_integral_trace;w=t['weight'];h=t['sensor_dt_s']
        if self.mode=='remove_far' and error>=params['approach_width_mps']:w=0.
        wi=0. if self.mode=='remove_inflow_suppression' else w
        wd=0. if self.mode=='remove_decay' else w
        trial=max(-2.,min(2.,self.integral+h*((1-wi)*max(error,0.)+min(error,0.))))
        decay=wd*(-math.expm1(-h/params['integral_decay_time_s']))*max(trial,0.)
        t.update(weight=w,integral_trial=trial,positive_decay=decay,integral_used=trial-decay)
        return trial-decay

def main(output):
    summary={}; timelines={}
    for name,rid in [('baseline','m3pi-20261011-candidate2-baseline-01'),('candidate2','m3pi-20261011-candidate2-candidate-01'),('candidate1','m3pi-20261011-straight-candidate-05')]:
        folder=ROOT/'results/m3'/rid;r=read(folder/'result.json')
        rows=[json.loads(x) for x in (folder/'control.jsonl').read_text('utf-8').splitlines()]
        kw=dict(integral_policy=r['plan']['controller_integral_policy'],integral_parameters=r['plan'].get('controller_integral_parameters'))
        args=(r['environment']['wheelbase_m'],r['environment']['max_steer_rad'])
        a=old.Controller(*args,**kw);b=Controller(*args,**kw)
        for row in rows:
            e,t=saved.inputs(row)
            assert asdict(a.step(e,t,.05))==asdict(b.step(e,t,.05))==row['command']
            assert a.integral==b.integral and a.last_integral_trace==b.last_integral_trace
            if name=='candidate2':assert b.last_integral_trace==row['integral_trace']
        summary[name]={'exact_commands_stamps_integrals_traces':len(rows)}
        if name=='candidate1':continue
        m=read(ROOT/'results/m3'/(rid+'-checks')/'metrics.json');origin=m['origin']['time']
        ctrls={'c2':old.Controller(integral_policy=APPROACH_INTEGRAL_POLICY,integral_parameters=params),
               'c3':Controller(integral_policy=NEAR_TARGET_INTEGRAL_POLICY,integral_parameters=params),
               'baseline':old.Controller(),**{k:Ablation(k) for k in ['remove_far','remove_decay','remove_inflow_suppression']}}
        line=[];prev=None
        for row in rows:
            e,t=saved.inputs(row);dt=.05 if prev is None else row['time']-prev['time']
            obs={'relative_s':row['time']-origin,'frame':row['frame'],'target_mps':t.speed_mps,
                 'sensor_mps':e.speed_mps,'gt_mps':row['evaluation_only']['ego']['speed_mps'],
                 'actual_command':row['command'],'commands':{},'traces':{}}
            obs['sensor_rate']=None if prev is None else (e.speed_mps-prev['sensor_ego']['speed_mps'])/dt
            obs['gt_rate']=None if prev is None else (obs['gt_mps']-prev['evaluation_only']['ego']['speed_mps'])/dt
            for k,c in ctrls.items():
                cmd=c.step(e,t,.05);obs['commands'][k]=asdict(cmd);obs['traces'][k]=c.last_integral_trace
            line.append(obs);prev=row
        timelines[name]=line
        reach=m['windows']['temporal']['reach_s']['gt'];stats={}
        for label,end in [('first5',5.),('pre_gt_reach',reach),('full15',15.)]:
            totals={k:0. for k in ['inflow_suppressed','positive_decay','existing_residual_decay','far_inflow_suppressed','far_decay','effective_local_integral_reduction']}
            totals['command_impulse_difference']={k:0. for k in ctrls if k!='c2'}
            for x,y in zip(line,line[1:]):
                h=max(0.,min(y['relative_s'],end)-max(x['relative_s'],0.))
                if h<=0:continue
                tr=x['traces']['c2'];e=tr['error_mps'];ih=tr['sensor_dt_s']
                inflow=ih*tr['weight']*max(e,0.);decay=tr['positive_decay']
                totals['inflow_suppressed']+=inflow;totals['positive_decay']+=decay
                totals['existing_residual_decay']+=tr['weight']*(-math.expm1(-ih/.75))*min(max(tr['integral_before'],0.),max(tr['integral_trial'],0.))
                if e>=.5:totals['far_inflow_suppressed']+=inflow;totals['far_decay']+=decay
                local=max(-2.,min(2.,tr['integral_before']+ih*e))-tr['integral_used']
                totals['effective_local_integral_reduction']+=local
                effort=lambda cmd:cmd['throttle']-cmd['brake']
                for k in totals['command_impulse_difference']:
                    totals['command_impulse_difference'][k]+=h*(effort(x['commands'][k])-effort(x['commands']['c2']))
            stats[label]=totals
        events={}
        for when in [1.05,1.10,1.15,1.20,2.,3.,4.5,4.65,5.,7.15,7.20,7.30,7.35,7.45,7.65,11.2,11.35,11.5,11.7]:
            events[str(when)]=min(line,key=lambda x:abs(x['relative_s']-when))
        contributions={}
        for win,w in m['windows'].items():
            start=w['reach_s']['gt'];end=w['duration_s'];duration=end-start
            parts={sense:{sign:{'mae':0.,'mse':0.,'duration_s':0.} for sign in ['below','above']} for sense in ['sensor','gt']}
            for x,y in zip(line,line[1:]):
                h=max(0.,min(end,y['relative_s'])-max(start,x['relative_s']))
                if not h:continue
                sign='below' if x['gt_mps']<20/3.6 else 'above'
                for sense in parts:
                    error=x[sense+'_mps']*3.6-20;z=parts[sense][sign]
                    z['mae']+=abs(error)*h/duration;z['mse']+=error*error*h/duration;z['duration_s']+=h
            for sense in parts:
                assert abs(sum(z['mae'] for z in parts[sense].values())-w['tracking_after_gt_reach'][sense]['mae_kmh'])<1e-10
            contributions[win]=parts
        first_c3=next(x for x in line if x['relative_s']>=0 and x['traces']['c3'] and x['traces']['c3']['weight']>0)
        far=[x for x in line if 0<=x['relative_s']<15 and x['target_mps']-x['sensor_mps']>=.5]
        assert all(x['traces']['c3']['weight']==0 for x in far)
        summary[name].update(stats=stats,events=events,tracking_contributions=contributions,
            c3_first_activation=first_c3,c3_far_cycles_zero=len(far))
    with (HERE/output).open('x',encoding='utf-8') as f:json.dump({'scope':'FROZEN_INPUT_COMMANDS_ONLY_NOT_NEW_TRAJECTORY','summary':summary},f,indent=2)
    print(json.dumps({k:dict(count=v['exact_commands_stamps_integrals_traces'],stats=v.get('stats')) for k,v in summary.items()},indent=2))
if __name__=='__main__':main(sys.argv[1])
