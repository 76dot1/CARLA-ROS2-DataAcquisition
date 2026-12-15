"""Exact legacy regression and fixed C3-input command calculation, no plant."""
from pathlib import Path
import importlib.util,sys,json
from dataclasses import asdict
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
sys.path[:0]=[str(ROOT/'src'),str(HERE)]
import run_tests # Installs offline runtime-import blocker.
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m);return m
old=module('autonomy.controller_before_c4',HERE/'controller_before.py')
helper=module('old_inputs',ROOT/'results/m3/m3pi-20261012-candidate3-pair-01-checks/analyze_run.py')
from autonomy.controller import Controller
from autonomy.m3_pi_metrics import evaluate_folder
runs=module('prior_analysis',ROOT/'results/analysis/2026-10-12-pi-integrated-response/analyze.py').RUNS
criteria=helper.read(ROOT/'config/m3_pi_straight_criteria.json')
summary={};counterfactual=[]
for label,run in runs.items():
    folder=ROOT/'results/m3'/run;r=helper.read(folder/'result.json');env=r['environment'];p=r['plan']
    args=dict(integral_policy=p['controller_integral_policy'],integral_parameters=p.get('controller_integral_parameters'))
    current=Controller(env['wheelbase_m'],env['max_steer_rad'],**args)
    previous=old.Controller(env['wheelbase_m'],env['max_steer_rad'],**args)
    rows=[json.loads(s) for s in (folder/r['control_log']['path']).read_text('utf-8-sig').splitlines()]
    for row in rows:
        e,t=helper.inputs(row);a=current.step(e,t,.05);b=previous.step(e,t,.05)
        assert asdict(a)==asdict(b)==row['command']
        for key,value in vars(previous).items():assert getattr(current,key)==value,(label,key,row['frame'])
        if 'integral_trace' in row:assert current.last_integral_trace==row['integral_trace']
    metrics,_=evaluate_folder(folder,criteria)
    assert metrics==helper.read(ROOT/'results/m3'/f'{run}-checks/metrics.json')
    summary[label]=dict(run=run,commands_and_legacy_states_exact=len(rows),saved_metrics_exact=True)
    if label=='C3':
        plan=helper.read(ROOT/'config/m3_pi_straight_candidate4.json')
        c4=Controller(env['wheelbase_m'],env['max_steer_rad'],output_policy=plan['controller_output_policy'],output_parameters=plan['controller_output_parameters'])
        baseline=Controller(env['wheelbase_m'],env['max_steer_rad'])
        origin=metrics['origin']['time']
        for row in rows:
            e,t=helper.inputs(row);b=baseline.step(e,t,.05);cmd=c4.step(e,t,.05)
            assert c4.integral==baseline.integral
            assert cmd.brake==b.brake and cmd.steer==b.steer
            assert .5*b.throttle<=cmd.throttle<=b.throttle
            trace=c4.last_output_trace
            counterfactual.append(dict(scope='RECALCULATED_ON_FIXED_C3_SENSOR_INPUT_NOT_ACTUAL_C4',
                frame=row['frame'],relative_s=row['time']-origin,gt_kmh_evaluation_only=row['evaluation_only']['ego']['speed_mps']*3.6,
                c3_recorded_command=row['command'],baseline_recalculated_command=asdict(b),c4_recalculated_command=asdict(cmd),
                c4_recalculated_trace=trace))
window=[x for x in counterfactual if 0<=x['relative_s']<15]
events={str(t):min(window,key=lambda x:abs(x['relative_s']-t)) for t in [4.45,4.5,4.55,4.65,8.3,8.35,8.45,8.5,8.55,8.65]}
summary['fixed_input_c4']=dict(samples=len(counterfactual),events=events,
    active_samples=sum(x['c4_recalculated_trace']['active'] for x in window),
    growing_while_attenuated_samples=sum(x['c4_recalculated_trace']['integral_growing_while_attenuated'] for x in window),
    max_integral=max(x['c4_recalculated_trace']['integral_stored'] for x in window),
    max_weight=max(x['c4_recalculated_trace']['attenuation_weight'] for x in window),
    max_throttle_reduction=max(x['baseline_recalculated_command']['throttle']-x['c4_recalculated_command']['throttle'] for x in window),
    interpretation='Commands only. GT trajectory unchanged. No speed/reach/MAE/performance prediction.')
for filename,value in [('replay-summary.json',summary),('fixed-c3-input.json',counterfactual)]:
    with (HERE/filename).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False)
print(json.dumps({k:v for k,v in summary.items() if k!='fixed_input_c4'},indent=2))
for t,row in events.items():
    print(t,'C3 T/B',row['c3_recorded_command']['throttle'],row['c3_recorded_command']['brake'],
        'fixed baseline T/B',row['baseline_recalculated_command']['throttle'],row['baseline_recalculated_command']['brake'],
        'C4 T/B',row['c4_recalculated_command']['throttle'],row['c4_recalculated_command']['brake'],
        'weight',row['c4_recalculated_trace']['attenuation_weight'])
print('Fixed-input summary', {k:v for k,v in summary['fixed_input_c4'].items() if k!='events'})
