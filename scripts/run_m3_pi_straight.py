"""One PI experiment attempt. Default CLI only validates files, never creates Client."""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import traceback
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.pi_straight_adapter import StraightPIAdapter
from autonomy.adapters.m1_session_adapter import SessionObserver, validate_snapshot, compare_snapshots, now
from autonomy.m3_pi_straight import validate_plan, make_control, MeasurementWindow, initial_gate, validate_sensor, digest
from autonomy.m3_urban_completion import EndpointCompletion
from autonomy.m3_urban_ego import project_static
from autonomy.pi_trial_io import TrialWriter, write_json_new
from autonomy.types import Source

ROOT=Path(__file__).resolve().parents[1]


def load_inputs(config):
    plan=validate_plan(json.loads(Path(config).read_text('utf-8')))
    document=json.loads((ROOT/plan['route_file']).read_text('utf-8'))
    criteria=json.loads((ROOT/plan['criteria_file']).read_text('utf-8'))
    from autonomy.m3_pi_metrics import validate_criteria
    validate_criteria(criteria)
    return plan,document,criteria


def connection_options(host=None, port=None, connect_timeout=None):
    """All omitted preserves the historical calls; explicit values never fall back."""
    if host is None and port is None and connect_timeout is None:
        return None
    if host is None or port is None or connect_timeout is None:
        raise ValueError('Supply --host, --port and --connect-timeout together')
    if not isinstance(host,str) or not host.strip():
        raise ValueError('Host must be a nonempty string')
    if type(port) is not int or not 1<=port<=65535:
        raise ValueError('Port must be an integer in 1..65535')
    if type(connect_timeout) not in (int,float) or not math.isfinite(connect_timeout) or connect_timeout<=0:
        raise ValueError('Connect timeout must be finite and positive')
    return dict(host=host,port=port,timeout_s=connect_timeout)


def connection_call(receipt, arguments, operation):
    """Record dispatch/return separately; a return is not a network attestation."""
    receipt.update(status='ATTEMPTED',call_arguments=arguments)
    try:
        value=operation()
        receipt['status']='RETURNED'
        return value
    except BaseException as ex:
        receipt.update(status='FAILED',error=type(ex).__name__+': '+str(ex))
        raise


def execute(output, config, *, actual_authorized=False, adapter_factory=StraightPIAdapter,
            observer_factory=SessionObserver, writer_factory=TrialWriter, display=print,
            host=None, port=None, connect_timeout=None):
    connection=connection_options(host,port,connect_timeout)
    # Never allow the default live adapter/observer to run through a test entry.
    synthetic=getattr(adapter_factory,'execution_scope',None)=='SYNTHETIC_OFFLINE'
    if not actual_authorized and not (synthetic and observer_factory is not SessionObserver):
        raise PermissionError('ACTUAL_NOT_AUTHORIZED; default CLI is validation only')
    plan,document,criteria=load_inputs(config)
    out=Path(output);out.mkdir(parents=True,exist_ok=False)
    r=dict(schema_version=1,run_id=out.name,scope='SYNTHETIC_OFFLINE' if synthetic else 'ACTUAL_CARLA',
        status='FAIL',started=now(),plan=plan,errors=[],secondary_errors=[],normal_endpoint=False,
        command_attempts=0,command_returns=0,completed_cycles=0,automatic_retries=0,
        final_emergency_brake='NOT_ATTEMPTED',server_exit='NOT_VERIFIED',rows_complete=False)
    a=None;before=None;writer=None;wall=time.monotonic();row=None
    if connection is not None:
        r['connection']=dict(requested=connection.copy(),network_verification='NOT_VERIFIED',
            evidence_scope=r['scope'],pre=dict(status='NOT_ATTEMPTED'),
            adapter=dict(status='NOT_ATTEMPTED'),post=dict(status='NOT_ATTEMPTED',reason='PRE_SNAPSHOT_UNAVAILABLE'))

    def snapshot(stage):
        observer=observer_factory()
        if connection is None:
            return observer.snapshot('localhost')
        receipt=r['connection'][stage];receipt.pop('reason',None)
        try:
            value=connection_call(receipt,dict(host=connection['host'],port=connection['port'],
                rpc_timeout_s=connection['timeout_s']),lambda:observer.snapshot(connection['host'],
                    port=connection['port'],rpc_timeout_s=connection['timeout_s']))
            used=getattr(observer,'connection',{})
            if (used.get('client_arguments')!={key:connection[key] for key in ('host','port')}
                or used.get('requested')!=receipt['call_arguments']
                or not used.get('applied_timeouts_s')):
                receipt['status']='APPLICATION_NOT_CONFIRMED'
                raise ValueError('OBSERVER_CONNECTION_APPLICATION_NOT_CONFIRMED')
            return value
        finally:
            receipt['observation_events']=getattr(observer,'events',[])
            receipt['used']=getattr(observer,'connection',None)

    try:
        write_json_new(out/'scenario.json',dict(plan=plan,route=document,criteria=criteria))
        source_paths=sorted(p for p in (ROOT/'src/autonomy').rglob('*.py'))+[Path(__file__)]
        r['source_manifest']={p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths}
        r['route_sha256']=digest(document);r['criteria_sha256']=digest(criteria)
        before=snapshot('pre');validate_snapshot(before)
        if before['settings']['fixed_delta_seconds'] is not None:raise ValueError('INITIAL_DT')
        write_json_new(out/'pre.json',before)
        a=adapter_factory(out,document)
        if connection is None:
            a.connect()
        else:
            receipt=r['connection']['adapter']
            connection_call(receipt,connection.copy(),lambda:a.connect(**connection))
            receipt['reported_endpoint']={key:a.metadata.get(key) for key in ('host','port')}
            if receipt['reported_endpoint']!={key:connection[key] for key in ('host','port')}:
                receipt['status']='ENDPOINT_MISMATCH'
                raise ValueError('ADAPTER_CONNECTION_ENDPOINT_MISMATCH')
        env=a.prepare(dict(map='Town02',dt=.05,blueprint=plan['blueprint'],route=document['route']))
        r['environment']=env
        if env['collision_listening'] is not True:raise ValueError('COLLISION_LISTENER')
        control=make_control(document,env,plan)
        r['controller_initial']=dict(integral=control.controller.integral,previous_target=control.controller.previous_target,
                                     policy=control.controller.integral_policy)
        if control.controller.integral_parameters is not None:
            r['controller_initial']['parameters']=dict(control.controller.integral_parameters)
        if control.controller.output_parameters is not None:
            r['controller_initial'].update(output_policy=control.controller.output_policy,
                output_parameters=dict(control.controller.output_parameters))
        window=MeasurementWindow(criteria['distance_m'],criteria['time_s'])
        completion=EndpointCompletion(control.route,.5,0)
        writer=writer_factory(out);last_clock=None
        for n in range(plan['max_ticks']):
            if time.monotonic()-wall>plan['wall_timeout_s']:raise TimeoutError('WALL_TIMEOUT')
            clock,ego=a.control_sensor_step();validate_sensor(ego,clock)
            if last_clock and (clock.frame!=last_clock.frame+1 or abs(clock.timestamp_s-last_clock.timestamp_s-.05)>1e-6):
                raise ValueError('CONTROL_CLOCK_DISCONTINUITY')
            last_clock=clock
            command,row=control.step(ego,{},clock,startup=n<4)
            row.update(sensor_ego=asdict(ego),controller_integral_policy=plan['controller_integral_policy'],
                       attempted=False,returned=False,cycle_completed=False)
            if control.controller.integral_parameters is not None:
                row['integral_trace']=control.controller.last_integral_trace
            if control.controller.output_parameters is not None:
                row['controller_output_policy']=control.controller.output_policy
                row['output_trace']=control.controller.last_output_trace
            r['last_cycle']=row
            try:
                truth=a.evaluation_ego();margin=a.lane_margin()
                if (truth.stamp.source is not Source.GROUND_TRUTH or truth.stamp.valid is not True
                    or truth.stamp.frame!=clock.frame or truth.stamp.timestamp_s!=clock.timestamp_s
                    or not truth.position.valid() or not math.isfinite(truth.speed_mps) or truth.speed_mps<0
                    or not math.isfinite(truth.yaw_rad)):
                    raise ValueError('INVALID_EVALUATION_GT')
                row['evaluation_only']=dict(ego=asdict(truth),whole_body_margin_m=margin,
                    gt_progress_m=project_static(control.route,truth.position).s)
                if not math.isfinite(margin) or margin<0:raise RuntimeError('WHOLE_BODY_CORRIDOR_ABORT')
                if window.origin is None and row['mode']=='CRUISE' and command.throttle>0:
                    r['initial_state']=initial_gate(ego,truth,control.route)
                row['attempted']=True;r['command_attempts']+=1
                row['apply_request_monotonic_s']=time.monotonic()
                a.apply_control(command);row['returned']=True;r['command_returns']+=1
                row['apply_return_monotonic_s']=time.monotonic()
                row['cycle_completed']=True;r['completed_cycles']+=1
                row['measurement']=window.observe(row)
                row['endpoint_evaluation']=completion.observe(ego,truth,clock,row,margin,startup=n<4)
            except BaseException as ex:
                row['exception']=type(ex).__name__+': '+str(ex)
                raise
            finally:
                writer.append(row)
            a.phase=row['mode']
            if row['abort']:raise RuntimeError(row['abort'])
            if row['measurement'].get('interference'):raise RuntimeError('MEASUREMENT_INTERFERENCE')
            if display is not None and n%plan['display_stride']==0:
                try:display(row['panel'])
                except Exception as ex:r['secondary_errors'].append('display: '+str(ex))
            if row['endpoint_evaluation']['complete']:
                r['normal_endpoint']=True;r['endpoint_evaluation']=completion.last
                if not row['measurement']['complete']:raise RuntimeError('WINDOW_INCOMPLETE_AT_ENDPOINT')
                break
            if n%100==0 and sum(p.stat().st_size for p in out.rglob('*') if p.is_file())>plan['evidence_budget_bytes']:
                raise RuntimeError('EVIDENCE_BUDGET')
        else:raise TimeoutError('SIMULATION_TIMEOUT')
        r['measurement']=row['measurement'];r['rows_complete']=True
    except BaseException as ex:
        r['errors'].append(type(ex).__name__+': '+str(ex));r['traceback']=traceback.format_exc()
    finally:
        if a is not None:
            try:a.emergency_brake();r['final_emergency_brake']='APPLIED_FINALLY_NOT_ENDPOINT_SUCCESS'
            except BaseException as ex:r['secondary_errors'].append('emergency_brake: '+str(ex))
            try:r['cleanup']=a.close()
            except BaseException as ex:r['secondary_errors'].append('close: '+str(ex))
            try:
                r['worker_error']=a.worker_error
                write_json_new(out/'tick-requests.json',a.tick_requests)
                write_json_new(out/'body-supervision.json',a.body_checks)
            except BaseException as ex:r['secondary_errors'].append('adapter_receipt: '+str(ex))
        if before is not None:
            try:
                post=snapshot('post');write_json_new(out/'post.json',post)
                r['restoration']=compare_snapshots(before,post)
            except BaseException as ex:r['secondary_errors'].append('restoration: '+str(ex))
        if writer is not None:
            try:r['control_log']=writer.close(r['rows_complete'] and not r['errors'])
            except BaseException as ex:r['secondary_errors'].append('writer_close: '+str(ex));r['rows_complete']=False
        lifecycle=[x for x in r['secondary_errors'] if not x.startswith('display:')]
        if (r['normal_endpoint'] and r['rows_complete'] and not r['errors'] and not lifecycle
            and not r.get('worker_error') and r.get('cleanup',{}).get('ok') is True
            and not r.get('cleanup',{}).get('collisions') and r.get('restoration',{}).get('ok') is True):
            r['status']='OFFLINE_SYNTHETIC_COMPLETE' if synthetic else 'FUNCTIONAL_PASS_PENDING_SERVER_EXIT'
        r.update(finished=now(),wall_s=time.monotonic()-wall)
        try:write_json_new(out/'result.json',r)
        except BaseException as ex:
            r['status']='FAIL';r['errors'].append('RESULT_SAVE_FAILED: '+str(ex))
            # Best effort separate receipt; never retry/overwrite the partial result.
            try:write_json_new(out/'save-failure.json',dict(status='FAIL',errors=r['errors'],normal_endpoint=r['normal_endpoint'],
                **({'connection':r['connection']} if connection is not None else {})))
            except BaseException:pass
    return r


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',default='config/m3_pi_straight_baseline.json')
    parser.add_argument('--output');parser.add_argument('--actual-authorized',action='store_true')
    # Reject repeated connection options, including conflicting repetitions.
    class Once(argparse.Action):
        def __call__(self,parser,namespace,value,option_string=None):
            if getattr(namespace,self.dest) is not None:
                parser.error(option_string+' may be specified only once')
            setattr(namespace,self.dest,value)
    parser.add_argument('--host',action=Once)
    parser.add_argument('--port',type=int,action=Once)
    parser.add_argument('--connect-timeout',type=float,action=Once)
    args=parser.parse_args(argv)
    try:connection=connection_options(args.host,args.port,args.connect_timeout)
    except ValueError as ex:parser.error(str(ex))
    if not args.actual_authorized:
        plan,doc,criteria=load_inputs(args.config)
        print(json.dumps(dict(status='CONFIG_VALID_ONLY_NO_CLIENT',policy=plan['controller_integral_policy'],
                              **({'output_policy':plan['controller_output_policy']} if 'controller_output_policy' in plan else {}),
                              route_sha256=digest(doc),criteria_sha256=digest(criteria),
                              **({'requested_connection':connection} if connection is not None else {}))))
        return 0
    else:
        if not args.output:parser.error('--output is required for one separately authorized attempt')
        options={} if connection is None else dict(host=args.host,port=args.port,connect_timeout=args.connect_timeout)
        result=execute(args.output,args.config,actual_authorized=True,**options)
        print(json.dumps(result,indent=2));return 0 if result['status']=='FUNCTIONAL_PASS_PENDING_SERVER_EXIT' else 1


if __name__=='__main__':sys.exit(main())
