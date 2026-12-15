"""One ego-only urban trial. Launch only after separate user actual approval."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_urban_ego import UrbanEgoAdapter
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.controller import Controller,BASELINE_INTEGRAL_POLICY,validate_integral_policy
from autonomy.m3_urban_ego import UrbanEgoControl
from autonomy.m3_urban_completion import EndpointCompletion,termination_mode


def execute(output,config='config/m3_urban_ego_only.json',*,adapter_factory=UrbanEgoAdapter,
            observer_factory=SessionObserver,display=print):
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    r=dict(run_id=out.name,status='FAIL',started=now(),errors=[],secondary_errors=[],
        lead_enabled=False,signal_mutations=0,command_attempts=0,command_returns=0,completed_cycles=0,
        b_acquired=False,b_red_stop='NOT_EXERCISED',endpoint_stop=False,actual_scope='EGO_ONLY_URBAN_NOT_FOLLOW')
    a=None;before=None;observer=observer_factory();wall=time.monotonic()
    try:
        plan=json.loads(Path(config).read_text());doc=json.loads(Path(plan['route_file']).read_text())
        reference=json.loads(Path(plan['signal_reference']).read_text())['signals'];policy=json.loads(Path(plan['policy_file']).read_text())
        mode=termination_mode(plan);r['termination_mode']=mode
        integral_policy=validate_integral_policy(plan.get('controller_integral_policy',BASELINE_INTEGRAL_POLICY))
        r['controller_integral_policy']=integral_policy
        if mode=='endpoint':r['termination_reason']='NOT_COMPLETED'
        if (plan['lead_enabled'] is not False or plan['detector_enabled'] is not False
            or plan['left_sensors_enabled'] is not False or plan['dt']!=.05 or plan['request_mps']!=20/3.6
            or plan['signal_mutations']!=0 or plan['renderer_override'] is not None):raise ValueError('UNAPPROVED_URBAN_SCOPE')
        write_json(out/'scenario.json',plan)
        write_json(out/'controller-policy.json',dict(controller_integral_policy=integral_policy))
        initial=observer.snapshot('localhost');validate_snapshot(initial,expected_map=initial['map'])
        if initial['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected initial dt')
        before=observer.snapshot('localhost',prepare_town02=True) if initial['map']!='Town02' else initial
        validate_snapshot(before);write_json(out/'pre.json',before)
        a=adapter_factory(out,doc,reference,policy);a.connect();r['binding']=a.register_static_target()
        env=a.prepare(dict(map='Town02',dt=.05,blueprint=plan['blueprint'],route=doc['route']))
        r['environment']=env;a.observation_start=a.clock().frame;a.phase='URBAN_STARTUP'
        control=UrbanEgoControl(doc,a.bindings,Controller(env['wheelbase_m'],env['max_steer_rad'],
            integral_policy=integral_policy),a.front_bumper)
        completion=(EndpointCompletion(control.route,plan['endpoint_position_tolerance_m'],len(a.bindings))
                    if mode=='endpoint' else None)
        start=a.clock().timestamp_s;normal_wall=None;normal_sim=None;hold=None;end_hold=None
        with (out/'control.jsonl').open('x',encoding='utf-8') as stream:
            for n in range(plan['max_ticks']):
                clock,ego=a.control_sensor_step()
                startup=n<plan['startup_control_ticks']
                command,row=control.step(ego,a.samples,clock,startup=startup)
                row['controller_integral_policy']=integral_policy
                a.active_index=control.manager.index;a.phase=row['mode']
                if not startup and normal_wall is None:normal_wall=time.monotonic();normal_sim=clock.timestamp_s
                truth=a.evaluation_ego();margin=a.lane_margin()
                row['evaluation_only']=dict(ego=asdict(truth),whole_body_margin_m=margin)
                if margin<0:raise RuntimeError('URBAN_WHOLE_BODY_CORRIDOR_ABORT')
                row.update(attempted=True,returned=False,cycle_completed=False)
                r['command_attempts']+=1;r['last_cycle']=row
                try:
                    a.apply_control(command);row['returned']=True;r['command_returns']+=1
                    row['cycle_completed']=True;r['completed_cycles']+=1
                    if completion is not None:
                        row['endpoint_evaluation']=completion.observe(ego,truth,clock,row,margin,startup=startup)
                except BaseException as ex:
                    row['exception']=type(ex).__name__+': '+str(ex);raise
                finally:
                    stream.write(json.dumps(row,allow_nan=False)+'\n');stream.flush()
                if n%10==0 and display is not None:
                    try:display(row['panel'])
                    except Exception as ex:r['secondary_errors'].append('display: '+str(ex))
                if row['abort']:raise RuntimeError(row['abort'])
                if row['signal_id']=='461' and row['signal']['stamp']['valid'] and row['raw_rgb_color'] in ('red','yellow','green'):
                    r['b_acquired']=True
                normal_b=(not startup and row['signal_id']=='461' and row['raw_rgb_color']=='red'
                    and row['mode']=='STOP_SIGNAL' and 'signal' in row['binding']
                    and 'endpoint' not in row['binding'] and ego.speed_mps<=.2 and truth.speed_mps<=.2)
                hold=clock.timestamp_s if normal_b and hold is None else hold if normal_b else None
                if hold is not None and clock.timestamp_s-hold>=plan['stop_hold_s']:
                    r['b_red_stop']='OBSERVED_NORMAL_STOP_SIGNAL';r['stop_time']=clock.timestamp_s
                    if completion is None:break
                if completion is not None:
                    if row['endpoint_evaluation']['complete']:
                        r['endpoint_stop']=True;r['termination_reason']='ENDPOINT_STOP_COMPLETED';break
                else:
                    # Preserve the original policy, including the legacy endpoint fallback.
                    endpoint=(not startup and row['mode']=='ENDPOINT' and ego.speed_mps<=.2 and truth.speed_mps<=.2)
                    end_hold=clock.timestamp_s if endpoint and end_hold is None else end_hold if endpoint else None
                    if end_hold is not None and clock.timestamp_s-end_hold>=plan['stop_hold_s']:
                        r['endpoint_stop']=True;break
                if n%100==0 and sum(p.stat().st_size for p in out.rglob('*') if p.is_file())>190*1024**2:
                    raise RuntimeError('EVIDENCE_BUDGET_RESERVE_STOP')
            r['elapsed_sim_s']=clock.timestamp_s-start
            normal_elapsed=None if normal_wall is None else time.monotonic()-normal_wall
            r['normal_sim_wall_ratio']=None if not normal_elapsed else (clock.timestamp_s-normal_sim)/normal_elapsed
            r['screen_fps']='NOT_MEASURED';r['retired_signals']=control.manager.index
            if completion is not None:
                r['endpoint_evaluation']=completion.last
                r['trial_complete']=r['b_acquired'] and r['endpoint_stop']
                if not r['trial_complete']:
                    r['termination_reason']=completion.timeout_reason(r['b_acquired'])
                    r['errors'].append(r['termination_reason'])
            else:
                r['trial_complete']=r['b_acquired'] and (r['endpoint_stop'] or r['b_red_stop']=='OBSERVED_NORMAL_STOP_SIGNAL')
                if not r['trial_complete']:r['errors'].append('B_HANDLING_OR_NORMAL_TERMINATION_NOT_COMPLETED')
    except BaseException:
        r['errors'].append(traceback.format_exc())
        if r.get('termination_mode')=='endpoint':r['termination_reason']='EXCEPTION_OR_ABORT'
    finally:
        if a is not None:
            for operation in ('emergency_brake','close','finish_observer'):
                try:
                    value=getattr(a,operation)()
                    if operation=='close':r['cleanup']=value
                except BaseException:r['secondary_errors'].append(operation+': '+traceback.format_exc())
            r['callbacks']=a.callback_counts;r['worker_error']=a.worker_error
            write_json(out/'tick-requests.json',a.tick_requests)
            write_json(out/'body-supervision.json',a.body_checks)
            r['first_image']=a.first_writer.ledger
        if before is not None:
            try:
                post=observer_factory().snapshot('localhost');write_json(out/'post.json',post)
                r['restoration']=compare_snapshots(before,post)
            except BaseException:r['secondary_errors'].append('post: '+traceback.format_exc())
        lifecycle_errors=[e for e in r['secondary_errors'] if not e.startswith('display:')]
        if r.get('cleanup',{}).get('collisions'):r['errors'].append('COLLISION_DURING_TRIAL_OR_CLEANUP')
        if (not r['errors'] and not lifecycle_errors and not r.get('worker_error')
            and r.get('cleanup',{}).get('ok') and r.get('restoration',{}).get('ok')):
            r['status']='PASS_PENDING_SERVER_EXIT'
        elif r.get('termination_reason')=='ENDPOINT_STOP_COMPLETED':
            r['termination_reason']='ENDPOINT_STOP_COMPLETED_LIFECYCLE_FAILED'
        r['wall_s']=time.monotonic()-wall;r['finished']=now();write_json(out/'result.json',r)
    return r


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--config',default='config/m3_urban_ego_only.json');args=p.parse_args()
    result=execute(args.output,args.config);print(json.dumps(result,indent=2))
    sys.exit(0 if result['status'].startswith('PASS') else 1)
