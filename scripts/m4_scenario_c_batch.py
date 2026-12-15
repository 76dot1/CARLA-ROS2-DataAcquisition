"""Resume43 bounded fault-test hooks and sequential supervisor, never actuation.

Production guard, codec, core and callbacks remain the tested boundaries. The
post-abort executor drain delivers only a predeclared negative test reply; it
does not restart the production I/O loop or clear any latch.
"""
import copy
import hashlib
import json
import os
import time
import traceback
from dataclasses import asdict
from threading import Event

import m4_scenario_b as b

PROFILE='c_batch'
CASE_IDS=tuple('C%02d'%i for i in range(2,14))
SCOPE=dict(wsl_new_start_max=1,ros_children=24,sessions=12,samples_max=10,
    case_seconds=40,retries=0,carla=0,uac=0,install=0,system_changes=0,
    concurrency=1,holder_seconds=1200,request_publish_max=10)
CONTRACT=dict(version='resume43-batch-v1',cases=list(CASE_IDS),normal_prefix=2,
    sessions_max=12,ros_children_per_session=2,request_publish_max=10,automatic_retry=0)


def case_contract(case):
    if case not in CASE_IDS:raise ValueError('C43_CASE_NOT_APPROVED')
    return dict(version='resume43-case-v1',case_id=case,normal_prefix=2,
        fault_request='request-3',sessions=1,retries=0,request_publish_max=10,
        occupied_seconds=.3,nonzero_core_exit=7 if case=='C09' else None)


REMAINING_CASES=('C11','C12','C13')
REMAINING_SCOPE={**SCOPE,'ros_children':6,'sessions':3}
REMAINING_CONTRACT={**CONTRACT,'version':'resume44-remaining-v1','cases':list(REMAINING_CASES),'sessions_max':3}


def batch_spec(v):
    if v.get('test_profile')!=PROFILE:raise ValueError('C_BATCH_PROFILE')
    if v.get('batch_contract')==CONTRACT and v.get('scope')==SCOPE:return SCOPE,CONTRACT,CASE_IDS
    if v.get('batch_contract')==REMAINING_CONTRACT and v.get('scope')==REMAINING_SCOPE:return REMAINING_SCOPE,REMAINING_CONTRACT,REMAINING_CASES
    raise ValueError('C_BATCH_CONTRACT')


def validate_batch(v):batch_spec(v)


def validate_case(v):
    import m4_scenario_c as c
    if (v.get('test_profile')!=c.PROFILE or v.get('c_contract')!=case_contract(v.get('case_id')) or
        v.get('scope')!=c.SCOPE or not v.get('batch_id') or not v.get('batch_sha256')):
        raise ValueError('C43_CHILD_CONTRACT')


def child_authority(d,approval_path,v):
    """A case approval must derive from this immutable, consumed batch manifest."""
    plan_path=approval_path.parent/'batch-manifest.json'
    plan=d.read(plan_path)
    _,_,approved_cases=batch_spec(dict(test_profile=PROFILE,scope=plan['scope'],batch_contract=plan['contract']))
    if (d.digest(plan_path)!=v['batch_sha256'] or plan['batch_id']!=v['batch_id'] or
        plan['source_manifest']!=v['source_manifest'] or plan['cases']!=[case_contract(c) for c in approved_cases] or
        case_contract(v['case_id']) not in plan['cases'] or approval_path.name!=v['case_id']+'-approval.json'):
        raise ValueError('C43_BATCH_AUTHORITY_MISMATCH')


def decode(wire):
    try:return json.loads(wire)
    except (ValueError,TypeError):return {}


class FaultBoundary:
    def __init__(self,io,case,m):
        self.io,self.case,self.m=io,case,m;self.send=io.send;self.used=False;self.original=None

    def __call__(self,wire):
        v=decode(wire)
        if v.get('kind')!='reply' or v['payload']['request_id']!='request-3':return self.send(wire)
        if self.used:raise RuntimeError('FAULT_HOOK_REUSED')
        if v['payload']['binding']!=self.m['binding']:raise RuntimeError('FAULT_BINDING')
        self.used=True;self.original=wire;changed=copy.deepcopy(v);p=changed['payload'];case=self.case
        if case=='C02':p['request_id']='request-foreign'
        elif case=='C04':p['clock']=self.m['samples'][1]['clock']
        elif case=='C06':p['binding']['world_id']+=1
        elif case=='C07':p['binding']['session_id']+='-foreign'
        elif case=='C08':p['binding']['ego_id']+=1
        out=json.dumps(changed,separators=(',',':'),allow_nan=False) if changed!=v else wire
        if case=='C13':out='{malformed-resume43'
        held=case in ('C05','C10')
        self.io.record('fault_injected',case_id=case,original_wire=wire,wire=out,
            original_sha256=hashlib.sha256(wire.encode()).hexdigest(),held=held,
            layer='core_reply_application_send',namespace=self.io.namespace)
        return True if held else self.send(out)


def install_callback_hook(io,case):
    """Replace only this test node's subscription, before starting any executor.

Keep the exact original callback and QoS. Real DDS still calls the wrapper;
the original ingress validation remains mandatory (including after Abort).
"""
    original=io.receive;io.c_callback_fault_armed=False
    def callback(msg):
        v=decode(msg.data);third=v.get('kind')=='reply' and v.get('payload',{}).get('request_id')=='request-3'
        io.record('test_callback_enter',wire=msg.data,reason=io.guard.reason)
        if case=='C11' and third and io.c_callback_fault_armed:
            io.record('occupied_callback_enter');Event().wait(.3)
            io.record('occupied_callback_return',fault_before_return=io.guard.fault.is_set(),reason=io.guard.reason)
        original(msg)
        io.record('test_callback_return',wire=msg.data,reason=io.guard.reason,rx_size=io.rx.qsize())
    # rclpy stores the callback on Subscription; no new subscription, QoS or node.
    io.subscription.callback=callback
    # Explicit API doubles can provide the same replace operation via callback property.
    return callback


def wait_receipt(d,folder,m,name,seconds=2.,io=None):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        value=d.bound_read(folder,name,m)
        if value is not None:return value
        if io is not None:io.wait(.001)
        else:Event().wait(.001)
    raise RuntimeError('DIAGNOSTIC_RECEIPT_TIMEOUT:'+name)


def negative_publish(io,wire,case):
    # Bounded test-only native publication. No production send/pump restart.
    io.record('negative_publish_start',case_id=case,wire=wire,reason=io.guard.reason)
    io.publisher.publish(io.String(data=wire))
    io.record('negative_publish_end',case_id=case,wire=wire,reason=io.guard.reason)


def clock_prepare(d,folder,m,io,role,*,clock_type=None):
    if clock_type is None:
        from rosgraph_msgs.msg import Clock
    else:Clock=clock_type
    # Two participants in isolated ROS_DOMAIN_ID; use_sim_time already enabled.
    if io.node.get_parameter('use_sim_time').value is not True:raise RuntimeError('SIM_CLOCK_NOT_ENABLED')
    pub=io.node.create_publisher(Clock,'/clock',10) if role=='peer' else None
    try:
        if role=='peer':
            end=time.monotonic()+5.
            while pub.get_subscription_count()!=2:
                if time.monotonic()>end:raise RuntimeError('CLOCK_SUBSCRIPTIONS_NOT_TWO')
                io.wait(.005)
        for seconds in (1,2):
            if role=='peer':
                msg=Clock();msg.clock.sec=seconds;msg.clock.nanosec=0;pub.publish(msg)
                io.record('test_clock_publish',nanoseconds=seconds*1000000000)
            end=time.monotonic()+3.
            while io.node.get_clock().now().nanoseconds!=seconds*1000000000:
                if time.monotonic()>end:raise RuntimeError('ROS_CLOCK_READBACK_TIMEOUT')
                io.wait(.005)
            io.record('test_clock_readback',nanoseconds=io.node.get_clock().now().nanoseconds)
            d.receipt(folder,f'clock-{role}-{seconds}.json',m,nanoseconds=seconds*1000000000)
            wait_receipt(d,folder,m,f'clock-{"core" if role=="peer" else "peer"}-{seconds}.json',io=io)
    finally:
        if pub is not None:io.node.destroy_publisher(pub)


def run_child(d,folder,m,role):
    validate_case(m);case=m['case_id'];g=d.SteadyGuard();io=service=context=None;calls={};hook=None
    binding=d.codec.ScenarioBinding(**m['binding'])
    result=dict(role=role,pid=os.getpid(),case_id=case,status='FAIL',observed=[])
    try:
        cwd=os.getcwd();result['working_directory']=dict(actual=cwd,expected=str(d.ROOT),matches=d.Path(cwd).resolve()==d.ROOT)
        if not result['working_directory']['matches']:raise RuntimeError('CHILD_WORKING_DIRECTORY_MISMATCH')
        import rclpy
        from rclpy.context import Context
        from rclpy.utilities import get_rmw_implementation_identifier
        context=Context();rclpy.init(args=[],context=context)
        rmw=get_rmw_implementation_identifier()
        if rmw!='rmw_fastrtps_cpp':raise RuntimeError('FAST_DDS_REQUIRED')
        result['environment']=dict(rclpy_file=rclpy.__file__,rmw=rmw,python=d.sys.executable)
        io=d.create_scenario_io(binding,role,g,context=context,use_sim_time=True);io.trace=True
        io.startup_identity=dict(binding=m['binding'],case_id=case,role=role,pid=os.getpid())
        if role=='core':
            service=d.load_scenario_dds_core(d.ROOT,binding,io,requested_speed_mps=d.SPEED)
            calls=b.instrument(d,io,service,role);hook=FaultBoundary(io,case,m);io.send=hook
            if case=='C12':
                handle=service.endpoint.handle
                def occupied(wire,*args,**kw):
                    if decode(wire).get('payload',{}).get('request_id')=='request-3':
                        io.record('occupied_core_enter');Event().wait(.3)
                        io.record('occupied_core_return',fault_before_return=g.fault.is_set(),reason=g.reason)
                    return handle(wire,*args,**kw)
                service.endpoint.handle=occupied
            service.start();d.receipt(folder,'core-initialized.json',m,pid=os.getpid())
            d.handshake(io,m['nonce'],'core',lambda:startup_owners(d,folder,m,io),ready_check=lambda:d.check_smoke_graph(io))
            if case=='C10':clock_prepare(d,folder,m,io,role)
            result['ready']=True;end=time.monotonic()+25.
            while d.bound_read(folder,'stop-core.json',m) is None:
                if time.monotonic()>end:raise RuntimeError('CORE_CASE_DEADLINE')
                if case=='C09' and len(result['observed'])==2 and d.bound_read(folder,'exit-injection-request.json',m):
                    d.receipt(folder,'exit-injected.json',m,pid=os.getpid(),exit_code=7,method='owned_child_nonzero_return',after_steps=2)
                    io.record('owned_nonzero_exit',exit_code=7);result['expected_exit']=7;break
                if service.process_once():
                    rid=next(reversed(service.endpoint.step_counts));i=int(rid.split('-')[-1])-1
                    state=d.controller_state(service.endpoint.core)
                    if not 0<=i<3 or state!=m['expected'][i]['state']:raise RuntimeError('CONTROLLER_STATE_MISMATCH')
                    result['observed'].append(dict(request_id=rid,state=state))
                    if case=='C03' and len(result['observed'])==3:
                        wait_receipt(d,folder,m,'third-consumed.json',io=io)
                        # Duplicate must be a distinct callback after first consume.
                        hook.send(hook.original);io.record('duplicate_queued',wire=hook.original)
                    if case in ('C05','C13') and len(result['observed'])==3:
                        wait_receipt(d,folder,m,'peer-aborted.json')
                        negative_publish(io,hook.original,case)
                        wait_receipt(d,folder,m,'negative-observed.json')
                        break
                else:io.wait(.001)
            result['status']='STOPPED'
        else:
            service=d.ScenarioDdsPeer(binding,io,d.delegated_worker(folder,m));b.instrument(d,io,service,role)
            install_callback_hook(io,case)
            def startup():
                def owned():
                    service.worker.check();return startup_owners(d,folder,m,io)
                d.handshake(io,m['nonce'],'peer',owned,ready_check=lambda:d.check_smoke_graph(io))
                if case=='C10':clock_prepare(d,folder,m,io,role)
                d.receipt(folder,'peer-ready.json',m,pid=os.getpid(),evidence='matched_graph_and_HELLO_READY_DDS')
            service.start(before_activate=startup);result['ready']=True;last=None
            for i,sample in enumerate(m['samples']):
                if case=='C09' and i==2:
                    d.receipt(folder,'exit-injection-request.json',m,requester_pid=os.getpid())
                    while True:service.poll();io.wait(.001)
                if last is not None:
                    while g.monotonic()<last+.05:service.poll();io.wait(min(.005,last+.05-g.monotonic()))
                service.poll();last=g.monotonic();command,detail=service.observe(*d.values(sample))
                c,t=d.codec._scenario_plain(command),d.codec._scenario_plain(detail['target'])
                if c!=m['expected'][i]['command'] or t!=m['expected'][i]['target']:raise RuntimeError('C_VALUE_MISMATCH')
                result['observed'].append(dict(request_id='request-'+str(i+1),frame=sample['clock']['frame'],command=c,target=t))
                if case=='C11' and i==1:
                    io.c_callback_fault_armed=True;io.record('callback_fault_armed',normal_prefix=2)
            if case=='C03':
                d.receipt(folder,'third-consumed.json',m)
                while io.rx.empty():service.poll();io.wait(.001)
                service.observe(*d.values(m['samples'][-1]))  # existing unsolicited-reply gate, no new publish
            raise RuntimeError('FAULT_NOT_REJECTED')
    except BaseException as exc:
        result.update(error=str(exc),traceback=traceback.format_exc());g.abort(str(exc))
        if result.get('ready'):result['status']='STOPPED'  # independent classifier decides expected vs failure
        if role=='peer' and service is not None:
            if case in ('C05','C13') and result.get('ready'):
                try:
                    # Stop production executor before allowing the test-only late publication.
                    if io.thread:io.thread.join(1.)
                    if io.thread and io.thread.is_alive():raise RuntimeError('NEGATIVE_DRAIN_EXECUTOR_BUSY')
                    # Establish receive baseline before publisher is released (no lost-observation race).
                    before=sum(e['event']=='test_callback_enter' for e in io.events)
                    d.receipt(folder,'peer-aborted.json',m,reason=g.reason)
                    end=time.monotonic()+2.
                    while sum(e['event']=='test_callback_enter' for e in io.events)==before:
                        if time.monotonic()>end:raise RuntimeError('NEGATIVE_REPLY_CALLBACK_NOT_OBSERVED')
                        io.executor.spin_once(timeout_sec=.005)
                    d.receipt(folder,'negative-observed.json',m)
                except Exception as failure:result.update(status='FAIL',diagnostic_error=str(failure))
            if case=='C11' and io.thread:io.thread.join(1.)
            before=dict(service.tracker.consumed);serial=service.serial;tx=len(b.payload_events(io,'publish_start','request'))
            try:service.observe(*d.values(m['samples'][-1]));result['retry_rejected']=False
            except Exception as retry:result.update(retry_rejected=True,retry_error=str(retry))
            result['local_reentry']=dict(serial_unchanged=serial==service.serial,consumed_unchanged=before==service.tracker.consumed,
                request_publish_delta=len(b.payload_events(io,'publish_start','request'))-tx)
    finally:
        result['watchdog_before_close']=b.snapshot(g)
        if io is not None:
            result['startup_state']=getattr(io,'startup_state',None)
            result['startup_diagnostic_errors']=getattr(io,'startup_diagnostic_errors',[])
        if case=='C10' and io is not None:result['final_ros_clock_ns']=io.node.get_clock().now().nanoseconds
        if service is not None:
            if role=='core':result.update(step_counts=service.endpoint.step_counts,controller_calls=calls)
            else:result.update(consumed=service.tracker.consumed,tracker_events=service.tracker.events,
                roundtrips=service.roundtrips,peer_state=service.state,peer_ready=service.ready)
        try:
            if service is not None:result['cleanup']=service.close()
            elif io is not None:g.close();result['cleanup']=io.close()
            if context is not None and context.ok():context.shutdown()
        except BaseException as exc:result.update(status='FAIL',cleanup_error=repr(exc))
        if io is not None:
            with (folder/(role+'-timeline.jsonl')).open('x',encoding='utf8') as f:
                for e in b.timeline(io,role,os.getpid()):f.write(json.dumps(e,allow_nan=False)+'\n')
        d.receipt(folder,role+'-result.json',m,**result)
    return result.get('expected_exit',0) if result['status']=='STOPPED' else 1


def startup_owners(d,folder,m,io):
    """Parent-owned birth/exit receipts, never infer OS ownership from DDS GIDs."""
    rows={};error=None
    for role in ('core','peer'):
        born=d.bound_read(folder,role+'-born.json',m)
        ended=d.bound_read(folder,role+'-exit.json',m)
        rows[role]=dict(pid=born.get('pid') if born else None,
            ownership='MATCHED_PARENT_BIRTH_RECEIPT' if born else 'BIRTH_RECEIPT_PENDING',
            exit_receipt=ended,exit_state='PARENT_REPORTED_EXIT' if ended else 'EXIT_NOT_REPORTED',
            current_os_liveness='SELF_RUNNING' if born and born['pid']==os.getpid() else 'NOT_QUERIED; parent owns handle')
        if ended is not None:error='STARTUP_OWNED_CHILD_EXIT:'+role+':'+str(ended['exit_code'])
    io.startup_owned_children=rows
    if error:raise RuntimeError(error)
    return all(v['pid'] is not None for v in rows.values())


def expected_exit(d,folder,m,role,code):
    if m.get('case_id')!='C09' or role!='core' or code!=7:return False
    proof=d.bound_read(folder,'exit-injected.json',m);born=d.bound_read(folder,'core-born.json',m)
    return bool(proof and born and proof.get('pid')==born.get('pid') and proof.get('exit_code')==7 and proof.get('after_steps')==2)


def classify(d,m,peer,core,ts,exits,forced):
    case=m['case_id'];errors=[];cleanup=[]
    def req(ok,why):
        if not ok:errors.append(why)
    def events(role,name):return [e for e in ts[role] if e['event']==name]
    def wires(role,name,kind):return [e['wire'] for e in events(role,name) if decode(e.get('wire')).get('kind')==kind]
    steps=2 if case in ('C09','C12') else 3;consumes=3 if case=='C03' else 2
    ids=['request-'+str(i+1) for i in range(steps)]
    for role,row in (('peer',peer),('core',core)):
        req(row.get('ready') is True and row.get('status')=='STOPPED',role+'_READY_STATUS')
        req(row.get('startup_state',{}).get('phase')=='READY' and not row.get('startup_diagnostic_errors'),role+'_STARTUP_DIAGNOSTICS')
        decisions=events(role,'startup_ready_decision')
        req(len(decisions)==1 and decisions[0].get('probe_matched') is True and decisions[0].get('graph',{}).get('status')=='READY',role+'_READY_PREDICATE_EVIDENCE')
        req(row.get('working_directory',{}).get('matches') is True,role+'_CWD')
        for name in ('graph_verified','bidirectional_ready' if role=='peer' else 'ready_reply_queued'):
            req(bool(events(role,name)),role+'_READINESS_'+name)
        c=row.get('cleanup',{})
        if c.get('io',{}).get('status')!='PASS' or c.get('guard',{}).get('status')!='CLOSED':cleanup.append(role+'_IO_GUARD')
        for e in ts[role]:req(e.get('clock_domain')==role+':'+str(row['pid'])+':monotonic',role+'_CLOCK_DOMAIN')
    req(core.get('step_counts')==core.get('controller_calls')=={k:1 for k in ids},'STEP_COUNTS')
    req(peer.get('consumed')=={f'request-{i+1}':1 for i in range(consumes)},'CONSUME_COUNTS')
    req(len(peer.get('observed',[]))==consumes,'NORMAL_RETURN_COUNT')
    for i,row in enumerate(peer.get('observed',[])):
        req(i<3 and row['command']==m['expected'][i]['command'] and row['target']==m['expected'][i]['target'],'NORMAL_VALUE')
    for e in events('core','controller_end'):
        i=int(e['request_id'].split('-')[-1])-1
        req(e['state']==m['expected'][i]['state'] and e['command']==m['expected'][i]['command'],'DIRECT_STATE_VALUE')
    for e in events('core','controller_start'):
        s=e['guard_snapshot'];req(s['reason'] is None and all(x is None or e['admitted_s']-x<=.2 for x in (s['anchor'],s['pending'])),'EXPIRED_STEP_ADMISSION')
    requests=wires('peer','publish_start','request')
    req(len(requests)==(2 if case=='C09' else 3) and len(requests)<=10,'REQUEST_PUBLISH_BUDGET')
    req(requests==wires('peer','publish_end','request')==wires('core','receive','request'),'REQUEST_DELIVERY')
    for i,wire in enumerate(requests):
        p=decode(wire)['payload'];s=m['samples'][i]
        req(p['binding']==m['binding'] and p['request_id']==f'request-{i+1}' and p['clock']==s['clock'] and p['estimate']==s['estimate'] and p['selection']==s['selection'],'REQUEST_ORIGIN_CONTRACT')
    fault=peer.get('watchdog_before_close',{});reason=fault.get('reason','');injection=events('core','fault_injected')
    computed=wires('core','compute_end','reply')
    if case not in ('C09','C12'):
        req(len(computed)==3 and len(injection)==1 and injection[0]['original_wire']==computed[-1] and
            injection[0]['original_sha256']==hashlib.sha256(computed[-1].encode()).hexdigest(),'INJECTION_COMPUTED_ORIGINAL')
    replies=wires('core','publish_end','reply');received=wires('peer','receive','reply')
    req(len(replies)>=2 and replies[:2]==received[:2],'NORMAL_PREFIX_DELIVERY')
    for i,wire in enumerate(computed):
        p=decode(wire)['payload']
        req(p['binding']==m['binding'] and p['request_id']==f'request-{i+1}' and p['clock']==m['samples'][i]['clock'],'COMPUTED_IDENTITY')
        req(p['command']==m['expected'][i]['command'] and p['detail']['target']==m['expected'][i]['target'],'COMPUTED_VALUE')
        req(p['detail'].get('applied') is False and p['detail'].get('actuation_enabled') is False and p['detail'].get('command_is_proposal') is True,'NOT_PROPOSAL')
    req(peer.get('peer_state')=='ABORTED' and peer.get('peer_ready') is False and peer.get('retry_rejected') is True,'PEER_LATCH')
    req(peer.get('local_reentry')==dict(serial_unchanged=True,consumed_unchanged=True,request_publish_delta=0),'AUTO_RESUME')
    for e in events('peer','publish_start'):
        if decode(e['wire']).get('kind')=='request':req(e['guard_snapshot']['reason'] is None,'NORMAL_PUBLISH_AFTER_ABORT')
    for e in peer.get('tracker_events',[]):
        if e['state']=='CONSUMED':req(e['wall_s']<=fault.get('detected',float('-inf')),'CONSUME_AFTER_ABORT')
    callbacks=[e for e in events('peer','test_callback_enter') if not decode(e['wire']).get('kind')=='probe']
    if case in ('C02','C04','C06','C07','C08'):
        req(len(injection)==1 and injection[0]['wire']!=injection[0]['original_wire'],'MUTATION_NOT_PROVEN')
        req(len(injection)==1 and any(e['wire']==injection[0]['wire'] for e in callbacks),'MUTATION_NOT_DELIVERED')
        req(reason=='scenario reply/request correlation mismatch','CORRELATION_REJECTION')
        if len(injection)==1:
            expected=decode(injection[0]['original_wire']);p=expected['payload']
            if case=='C02':p['request_id']='request-foreign'
            elif case=='C04':p['clock']=m['samples'][1]['clock']
            elif case=='C06':p['binding']['world_id']+=1
            elif case=='C07':p['binding']['session_id']+='-foreign'
            elif case=='C08':p['binding']['ego_id']+=1
            req(decode(injection[0]['wire'])==expected,'WRONG_MUTATION')
    elif case=='C03':
        dup=events('core','duplicate_queued');req(len(dup)==1,'DUPLICATE_NOT_QUEUED')
        req(len(dup)==1 and sum(e['wire']==dup[0]['wire'] for e in callbacks)==2,'DUPLICATE_TWO_CALLBACKS_REQUIRED')
        req(reason=='LATE_OR_UNSOLICITED_REPLY','DUPLICATE_REJECTION')
    elif case in ('C05','C13'):
        late=events('core','negative_publish_end');req(len(late)==1 and len(injection)==1 and late[0]['wire']==injection[0]['original_wire'],'NEGATIVE_RETRANSMISSION')
        rejection=[e for e in events('peer','test_callback_return') if e.get('reason') and late and e['wire']==late[0]['wire']]
        req(len(rejection)==1 and rejection[0]['rx_size']==0,'LATE_INGRESS_NOT_REJECTED')
        if case=='C05':req(reason in ('STREAM_TIMEOUT','REPLY_TIMEOUT'),'LATE_TIMEOUT')
        else:req('JSON' in reason or 'Expecting' in reason or 'invalid' in reason.lower(),'MALFORMED_REJECTION')
    elif case=='C09':
        req(core.get('expected_exit')==7 and len(events('core','owned_nonzero_exit'))==1,'EXIT_INJECTION')
        req(reason.startswith('WORKER_EXIT:') or reason in ('IO:DDS_PEER_GRAPH_CHANGED','DDS_PEER_GRAPH_CHANGED','STREAM_TIMEOUT','REPLY_TIMEOUT'),'EXIT_DETECTION')
    elif case=='C10':
        req(len(events('peer','test_clock_publish'))==2,'CLOCK_PUBLISH')
        for role,row in (('peer',peer),('core',core)):
            req([e['nanoseconds'] for e in events(role,'test_clock_readback')]==[1000000000,2000000000] and row.get('final_ros_clock_ns')==2000000000,'CLOCK_READBACK_FREEZE')
        req(len(injection)==1 and injection[0]['held'],'CLOCK_REPLY_LOSS')
        req(reason in ('STREAM_TIMEOUT','REPLY_TIMEOUT'),'CLOCK_INDEPENDENT_TIMEOUT')
    elif case in ('C11','C12'):
        role,name=('peer','callback') if case=='C11' else ('core','core')
        start=events(role,'occupied_'+name+'_enter');end=events(role,'occupied_'+name+'_return')
        req(len(start)==len(end)==1 and end[0]['local_s']-start[0]['local_s']>=.3 and end[0]['fault_before_return'],'OCCUPIED_BOUNDARY_GUARD')
        req(reason in ('STREAM_TIMEOUT','REPLY_TIMEOUT'),'OCCUPIED_TIMEOUT')
    if reason in ('STREAM_TIMEOUT','REPLY_TIMEOUT'):
        base=fault['anchor'] if reason=='STREAM_TIMEOUT' else fault['pending']
        req(base is not None and fault['detected']-base>.2 and abs(fault['deadline']-base-.2)<1e-8,'TIMEOUT_EVIDENCE')
    expected_codes={'core':7 if case=='C09' else 0,'peer':0}
    if exits!=expected_codes or forced:cleanup.append('EXIT_OR_FORCED')
    worker=peer.get('cleanup',{}).get('worker',{})
    if case=='C09':
        # Preserve EXIT_FAILED; never relabel worker's nonzero result as normal exit.
        req(worker.get('exit_code')==7,'OWNED_EXIT_READBACK')
        if worker.get('status')!='EXIT_FAILED' or worker.get('errors') or peer.get('cleanup',{}).get('errors')!=['DDS_CLEANUP_NOT_CONFIRMED']:
            cleanup.append('UNEXPECTED_WORKER_CLEANUP_ERROR')
    elif worker.get('status')!='PASS' or peer.get('cleanup',{}).get('errors'):cleanup.append('WORKER_CLEANUP')
    if core.get('cleanup',{}).get('core',{}).get('state')!='CLOSED':cleanup.append('CORE_NOT_CLOSED')
    return dict(status='FAIL' if errors or cleanup else 'PASS',classification='EXPECTED_FAIL_CLOSED' if not errors and not cleanup else 'C_CASE_NOT_PASSED',
        case_id=case,errors=sorted(set(errors)),cleanup_errors=cleanup,core_steps=sum(core.get('step_counts',{}).values()),
        consumes=sum(peer.get('consumed',{}).values()),normal_returns=len(peer.get('observed',[])),request_publishes=len(requests),
        timeout=fault,worker_cleanup=worker,exits=exits,vehicle_apply=0)


def verify(d,folder,m,exits,forced):
    rows={r:d.bound_read(folder,r+'-result.json',m) for r in ('peer','core')}
    if any(v is None for v in rows.values()):return dict(status='FAIL',errors=['MISSING_CHILD_RESULT'])
    ts={r:[json.loads(x) for x in (folder/(r+'-timeline.jsonl')).read_text().splitlines()] for r in rows}
    result=classify(d,m,rows['peer'],rows['core'],ts,exits,forced)
    if m['case_id']=='C09' and not expected_exit(d,folder,m,'core',exits.get('core')):
        result['status']='FAIL';result['errors'].append('OWNED_NONZERO_EXIT_RECEIPT')
    return result


def supervise(d,folder,approval_path):
    a=d.read(approval_path);d.validate_approval(a);scope,contract,cases=batch_spec(a)
    folder.mkdir(exist_ok=False,parents=True)
    batch_id=('resume44-' if contract==REMAINING_CONTRACT else 'resume43-')+d.uuid.uuid4().hex
    d.write_new(d.Path(str(approval_path)+'.used.json'),dict(batch_id=batch_id,approval_sha256=d.digest(approval_path),supervisor_pid=os.getpid()))
    plan=dict(batch_id=batch_id,contract=contract,scope=scope,source_manifest=d.source_manifest(),
        cases=[case_contract(c) for c in cases],approval_sha256=d.digest(approval_path))
    d.write_new(folder/'batch-manifest.json',plan);batch_hash=d.digest(folder/'batch-manifest.json')
    results=[];blocked=[];start=time.monotonic();error=None
    for case in cases:
        if time.monotonic()-start>600: error='BATCH_ACTIVE_BUDGET';break
        if d.source_manifest()!=plan['source_manifest']:error='BATCH_SOURCE_CHANGED';break
        if case=='C10':
            try:
                from rosgraph_msgs.msg import Clock
                d.write_new(folder/'C10-dependency.json',dict(status='PASS',module=Clock.__module__,contexts_started=0))
            except ImportError as exc:
                row=dict(case_id=case,status='BLOCKED',error='ROS_CLOCK_MESSAGE_NOT_AVAILABLE:'+repr(exc))
                blocked.append(row);d.write_new(folder/'C10-dependency.json',row);continue
        child=dict(approved=True,phase1_status='PASS',approval_id=batch_id+'-'+case,user_confirmation=a['user_confirmation'],
            test_profile=d.c_test.PROFILE,case_id=case,c_contract=case_contract(case),scope=d.c_test.SCOPE,
            batch_id=batch_id,batch_sha256=batch_hash,source_manifest=plan['source_manifest'])
        ap=folder/(case+'-approval.json');d.write_new(ap,child)
        try:
            code=d.supervise(folder/case,ap)
            result=d.read(folder/case/'assessment.json')
        except Exception as exc:
            code=1;result=dict(status='FAIL',error=repr(exc),boundary='case_supervisor')
        results.append(dict(case_id=case,exit_code=code,assessment=result))
        if code: error='CASE_NOT_PASSED:'+case;break
    d.write_new(folder/'batch-result.json',dict(status='FAIL' if error else 'PARTIAL' if blocked else 'PASS',error=error,results=results,blocked=blocked,
        not_run=[c for c in cases if c not in [r['case_id'] for r in results]],sessions=len(results),ros_children_max=len(results)*2,
        duration_s=time.monotonic()-start,source_unchanged=d.source_manifest()==plan['source_manifest'],automatic_retry=0))
    return 1 if error or blocked else 0
