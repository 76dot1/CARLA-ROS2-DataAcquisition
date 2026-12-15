"""Exact legacy replay and Candidate 2 fixed-input diagnostics, never a new drive."""
from pathlib import Path
import importlib.util
import json
from dataclasses import asdict
import math
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
spec=importlib.util.spec_from_file_location('saved_analysis',HERE.parent/'2026-10-11-pi-tracking-cause/analyze.py')
saved=importlib.util.module_from_spec(spec);spec.loader.exec_module(saved) # Includes no-runtime import guard.
from autonomy.controller import Controller,APPROACH_INTEGRAL_POLICY
from autonomy.m3_pi_metrics import compare_runs
spec=importlib.util.spec_from_file_location('autonomy._before_candidate2_controller',HERE/'before-files/src/autonomy/controller.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)

def save(name,value):
    with (HERE/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)

def main():
    criteria=saved.read(ROOT/'config/m3_pi_straight_criteria.json')
    params=saved.read(ROOT/'config/m3_pi_straight_candidate2.json')['controller_integral_parameters']
    metrics=[];results=[];summary={}
    for kind,expected in [('baseline',549),('candidate',570)]:
        folder=ROOT/f'results/m3/m3pi-20261011-straight-{kind}-05'
        m,r=saved.evaluate_folder(folder,criteria);metrics.append(m);results.append(r)
        assert m==saved.read(ROOT/f'results/m3/m3pi-20261011-straight-{kind}-05-checks/metrics.json')
        rows=[json.loads(s) for s in (folder/'control.jsonl').read_text('utf-8').splitlines()]
        assert len(rows)==expected
        env=r['environment'];args=(env['wheelbase_m'],env['max_steer_rad'])
        legacy=old.Controller(*args,integral_policy=r['plan']['controller_integral_policy'])
        current=Controller(*args,integral_policy=r['plan']['controller_integral_policy'])
        c2=Controller(*args,integral_policy=APPROACH_INTEGRAL_POLICY,integral_parameters=params)
        mismatches=[];traces=[];origin=m['origin']['time']
        for row in rows:
            e,t=saved.ego(row['sensor_ego']),saved.target(row['target'])
            a,b=asdict(legacy.step(e,t,.05)),asdict(current.step(e,t,.05))
            if a!=b or b!=row['command']:mismatches.append(row['frame'])
            assert legacy.integral==current.integral
            cmd=c2.step(e,t,.05)
            assert all(math.isfinite(getattr(cmd,k)) for k in ('steer','throttle','brake'))
            assert -2<=c2.integral<=2 and cmd.throttle*cmd.brake==0
            traces.append(dict(frame=row['frame'],sensor_timestamp_s=e.stamp.timestamp_s,
                relative_s=row['time']-origin,sensor_speed_mps=e.speed_mps,target_mps=t.speed_mps,
                original_command=row['command'],candidate2_recalculated_command=asdict(cmd),
                integral_trace=c2.last_integral_trace,integral_stored=c2.integral))
        assert not mismatches,mismatches
        save(kind+'-fixed-input-recalculation.json',dict(scope='OFFLINE_HISTORICAL_INPUT_COMMANDS_ONLY',
            warning='No Candidate 2 vehicle trajectory or speed metrics; recorded speeds are old inputs.',rows=traces))
        active=[t for t in traces if t['integral_trace'] and t['integral_trace']['weight']>0]
        first=next(t for t in traces if t['relative_s']>=0 and t['sensor_speed_mps']>=20/3.6)
        summary[kind]=dict(count=len(rows),commands_and_stamps_exact=True,integral_state_exact=True,
            old_metrics_exact=True,first_suppression=active[0] if active else None,
            first_sensor_crossing=first,suppressed_cycles=len(active))
    comparison=compare_runs(*metrics,*results,criteria)
    frozen=saved.read(ROOT/'results/m3/m3pi-20261011-straight-pair-04-checks/comparison.json')
    assert frozen==dict(baseline=metrics[0],candidate=metrics[1],comparison=comparison),frozen.keys()
    save('replay-summary.json',dict(status='PASS',legacy_commands_and_stamps=1119,command_mismatches=0,
        original_pair_evaluation_exact=True,original_pair_performance=comparison['status'],runs=summary,
        candidate2_actual_performance='NOT_RUN_NOT_VERIFIED',runtime_imports=[n for n in ['carla','torch','rclpy','rfdetr'] if n in sys.modules]))
    print('PASS: 1119 legacy commands + stamps exact, original pair evaluation exact. Candidate 2 fixed-input commands only.')

if __name__=='__main__':main()
