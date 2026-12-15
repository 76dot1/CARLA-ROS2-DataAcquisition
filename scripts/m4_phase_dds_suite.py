"""One resume49 batch: real DDS, explicit external World/actuation fixtures.
No CARLA imports/clients, no installs, no retries, no implicit activation.
"""
from dataclasses import asdict
import json,os,time,traceback,uuid
from threading import Event
from pathlib import Path
from autonomy.adapters import scenario_phase_test_authority as auth
from autonomy.adapters.scenario_phase_dds import decode
import m4_phase_replay as replay
import m4_phase_c7 as c7

PROFILE=auth.PROFILE
SPEC={
 'NORMAL3':dict(target=None,controls=3,steps=3,consumes=3,complete=3,ack=9,reason='TEST_NORMAL_END'),
 'PARK_MISSING':dict(target='ACK_PARK',controls=0,steps=0,consumes=0,complete=0,ack=0,reason='PREPARE_DEADLINE'),
 'BEGIN_DELAY':dict(target='ACK_BEGIN',controls=0,steps=0,consumes=0,complete=0,ack=1,reason='CYCLE_DEADLINE'),
 'END_MISSING':dict(target='ACK_END',controls=1,steps=1,consumes=1,complete=0,ack=2,reason='CYCLE_DEADLINE'),
 'ACK_AFTER_ABORT':dict(target='ACK_PARK',controls=0,steps=0,consumes=0,complete=0,ack=0,reason='PREPARE_DEADLINE')}

def spec_for(m):
    if m.get('test_profile')==c7.PROFILE:return c7.SPEC[m['case_id']]
    return replay.SPEC if m.get('test_profile')==replay.PROFILE else SPEC[m['case_id']]

def validate_case(m,d=None):
    auth.validate_profile(m)
    if m.get('test_profile')==c7.PROFILE:return c7.validate(m,d)
    if m.get('test_profile')==replay.PROFILE:
        if d is None:raise ValueError('PHASE163_DRIVER_REQUIRED')
        replay.validate(d,m);return
    if m.get('case_id') not in SPEC or m.get('case_spec')!=SPEC[m['case_id']]:raise ValueError('PHASE_CASE_SPEC')
    if len(m.get('samples',[]))!=3 or len(m.get('expected',[]))!=3:raise ValueError('PHASE_THREE_SAMPLES_REQUIRED')

class PublisherAudit:
    def __init__(self,io,publisher,topic,counts,limits):self.io,self.original,self.topic,self.counts,self.limits=io,publisher,topic,counts,limits
    def get_subscription_count(self):return self.original.get_subscription_count()
    def publish(self,msg):
        v=json.loads(msg.data);kind=v.get('kind');key=self.topic
        if self.topic in ('request','reply') and v.get('schema')=='scenario.smoke.readiness.v1':key=kind
        cap=self.limits[{'request':'control_request_publish_max','reply':'control_reply_publish_max',
            'phase_request':'phase_request_publish_max','phase_ack':'phase_ack_publish_max','HELLO':'hello_max','READY':'ready_max'}[key]]
        self.counts[key]=self.counts.get(key,0)+1
        if self.counts[key]>cap:raise RuntimeError('PHASE_WIRE_BUDGET:'+key)
        self.io.record('test_wire_publish_start',topic=self.topic,kind=kind,wire=msg.data)
        self.original.publish(msg)
        self.io.record('test_wire_publish_return',topic=self.topic,kind=kind,wire=msg.data)

def instrument(io,limits=auth.LIMITS):
    io.trace=True;counts={}
    io.publisher=PublisherAudit(io,io.publisher,io.pub_topic,counts,limits)
    io.phase.publisher=PublisherAudit(io,io.phase.publisher,io.phase.pub_topic,counts,limits)
    original=io.phase.receive
    def callback(msg):
        io.record('phase_callback_enter',wire=msg.data,fault=io.guard.reason,rx_size=io.phase.rx.qsize())
        original(msg)
        io.record('phase_callback_return',wire=msg.data,fault=io.guard.reason,rx_size=io.phase.rx.qsize())
    io.phase.subscription.callback=callback
    return counts

class AckFault:
    def __init__(self,d,folder,m,io):
        self.d,self.folder,self.m,self.io=d,folder,m,io;self.case=m['case_id'];self.send=io.phase.send
        self.used=False;self.held=None;self.released=False;self.release_target=None
    def __call__(self,wire,**kwargs):
        value,r=decode(wire,self.io.binding)
        if r.stage!=spec_for(self.m)['target'] or r.epoch!=1:return self.send(wire,**kwargs)
        if self.used or not value['accepted']:raise RuntimeError('FAULT_TARGET_NOT_VALID_OR_REPEATED')
        self.used=True;at=time.monotonic()
        self.io.record('phase_fault_injected',case_id=self.case,wire=wire,layer='valid_ACK_before_application_send',
            withheld_s=at,epoch=r.epoch,request_id=r.request_id)
        if self.case in ('BEGIN_DELAY','ACK_AFTER_ABORT'):
            self.held=wire;self.release_target=at+.3 if self.case=='BEGIN_DELAY' else None
        return True
    def poll(self):
        if self.held is None or self.released:return
        ready=(time.monotonic()>=self.release_target if self.case=='BEGIN_DELAY' else
               self.d.bound_read(self.folder,'peer-aborted.json',self.m) is not None)
        if not ready:return
        # Existing C test technique: isolated negative publication, never a
        # restarted normal IO loop or cleared guard. Executor is already stopped.
        if self.io.thread:self.io.thread.join(1.)
        if self.io.thread and self.io.thread.is_alive():raise RuntimeError('NEGATIVE_PUBLISH_IO_STILL_BUSY')
        self.io.record('late_ack_release',target_local_s=self.release_target,wire=self.held,reason=self.io.guard.reason)
        self.io.phase.publisher.publish(self.io.String(data=self.held));self.released=True
        self.io.record('late_ack_publish_return',wire=self.held)

def drain_late(d,folder,m,child):
    io=child.io
    if io.thread:io.thread.join(1.)
    if io.thread and io.thread.is_alive():raise RuntimeError('NEGATIVE_DRAIN_IO_STILL_BUSY')
    before=len([e for e in io.events if e['event']=='phase_callback_enter'])
    # Receipt is only test coordination; ACK bytes always cross DDS.
    d.receipt(folder,'peer-aborted.json',m,reason=child.guard.reason,brake=child.phase.confirmation())
    end=time.monotonic()+auth.LIMITS['negative_drain_seconds']
    while len([e for e in io.events if e['event']=='phase_callback_enter'])==before:
        if time.monotonic()>end:raise RuntimeError('LATE_ACK_NOT_EXERCISED')
        io.executor.spin_once(timeout_sec=.005)
    d.receipt(folder,'negative-observed.json',m,late_callback=True)

def run_child(d,folder,m,role,*,_test_api=None,_worker=None):
    validate_case(m,d);full=m.get('test_profile')==replay.PROFILE
    is_c7=m.get('test_profile')==c7.PROFILE
    child=context=driver=hook=schedule=None;counts={};result=dict(status='FAIL',role=role,pid=os.getpid(),case_id=m['case_id'])
    try:
        if Path(os.getcwd()).resolve()!=d.ROOT:raise RuntimeError('PHASE_CHILD_CWD')
        authority=auth.claim(d.ROOT,folder,m,role) if _test_api is None else None
        if _test_api is None:
            import rclpy
            from rclpy.context import Context
            from rclpy.utilities import get_rmw_implementation_identifier
            context=Context();rclpy.init(args=[],context=context)
            rmw=get_rmw_implementation_identifier()
            if rmw!='rmw_fastrtps_cpp':raise RuntimeError('FAST_DDS_REQUIRED')
            result['environment']=dict(python=d.sys.executable,cwd=os.getcwd(),rclpy_file=rclpy.__file__,rmw=rmw)
        worker=(_worker or d.delegated_worker(folder,m)) if role=='peer' else None
        child=d.prepare_phase_child(folder,m,role,worker=worker,context=context,test_authority=authority,_test_api=_test_api)
        io,g,service=child.io,child.guard,child.service
        counts=instrument(io,m['phase_test_contract']['limits']);io.startup_identity=dict(binding=m['binding'],case_id=m['case_id'],role=role,pid=os.getpid())
        if full:replay.instrument(child,m,d)
        result['observed']=[]
        owned=lambda:d.c_test.batch.startup_owners(d,folder,m,io)
        if role=='core':
            if is_c7:
                hook=c7.Fault(d,folder,m,child)
                send=io.send
                def reference(wire):
                    v=json.loads(wire)
                    if v.get('kind')=='reply':
                        i=int(v['payload']['request_id'].split('-')[-1])-1
                        if v['payload']['command']!=m['samples'][i]['command'] or v['payload']['detail']['target']!=m['samples'][i]['target']:
                            raise RuntimeError('C7_REFERENCE_MISMATCH')
                        io.record('c7_reference_checked',wire=wire)
                    return send(wire)
                io.send=reference
            else:hook=AckFault(d,folder,m,io);io.phase.send=hook
            calls={};controller=service.endpoint.core.follow.controller;step=controller.step
            def counted(*args,**kw):
                key=next(reversed(service.endpoint.step_counts));calls[key]=calls.get(key,0)+1
                return step(*args,**kw)
            controller.step=counted
            service.start();d.receipt(folder,'core-initialized.json',m,pid=os.getpid())
            d.handshake(io,m['nonce'],'core',owned,ready_check=lambda:d.check_smoke_graph(io))
            if is_c7 and m['case_id']=='C10':c7.clock_prepare(d,folder,m,child,_test_api)
            result['ready']=True;end=time.monotonic()+(33. if full else 25.)
            while d.bound_read(folder,'stop-core.json',m) is None:
                if time.monotonic()>end:raise RuntimeError('PHASE_CORE_ACTIVE_LIMIT')
                hook.poll()
                if not g.fault.is_set():
                    try:processed=service.process_once()
                    except c7.IntentionalExit:
                        result['expected_exit']=7
                        io.record('c7_intentional_exit',exit_code=7,stage=m['case_id'])
                        break
                    except RuntimeError:
                        if not ((hook.used or (is_c7 and m['case_id']=='C11')) and g.reason in ('PREPARE_DEADLINE','CYCLE_DEADLINE')):raise
                        processed=False
                    if processed:
                        rid=next(reversed(service.endpoint.step_counts))
                        result['observed'].append(dict(request_id=rid,state=d.controller_state(service.endpoint.core)))
                elif not hook.used and m['case_id']!='NORMAL3' and not full and not (is_c7 and m['case_id']=='C11'):
                    raise RuntimeError('CORE_FAULT_BEFORE_INJECTION:'+str(g.reason))
                Event().wait(.001)
            result.update(step_counts=service.endpoint.step_counts,controller_calls=calls,
                processing=service.processing,fault_used=hook.used,late_released=hook.released)
        else:
            if is_c7:c7.peer_callback(io,m['case_id'])
            def startup():
                def check():service.worker.check();return owned()
                d.handshake(io,m['nonce'],'peer',check,ready_check=lambda:d.check_smoke_graph(io))
                if is_c7 and m['case_id']=='C10':c7.clock_prepare(d,folder,m,child,_test_api)
                result['ready']=True;d.receipt(folder,'peer-ready.json',m,evidence='HELLO_READY_AND_FOUR_TOPIC_GRAPH')
            start=service.start;service.start=lambda:start(before_activate=startup)
            from m4_phase_test_world import Driver
            if full:schedule=replay.Replay(m['timing_plan'],child.phase,io)
            driver=Driver(d,child,m,folder,input_schedule=schedule,diagnostic_profile=c7.PROFILE if is_c7 else None)
            if full:replay.instrument_driver(driver,io)
            problem=None
            try:
                for _ in range(163 if full else 3 if is_c7 or m['case_id']=='NORMAL3' else 1):
                    if not driver.cycle():break
            except Exception as exc:problem=str(exc);g.abort(problem)
            if (m['case_id']=='NORMAL3' or full) and not g.fault.is_set():g.abort('TEST_NORMAL_END')
            if not g.fault.is_set():raise RuntimeError('FAULT_NOT_EXERCISED')
            result['cycle_error']=problem
            result['recovery']=driver.recover()
            if is_c7 and m['case_id']=='C11' and io.thread:io.thread.join(1.)
            before=dict(acks=len(child.phase.ack_used),completed=len(driver.completed),consumed=dict(service.tracker.consumed),
                deadline=g.deadline,normal_applied=driver.boundary.normal_requests,
                diagnostic_applied=driver.boundary.diagnostic_requests,ticks=driver.raw.ticks)
            if m['case_id'] in ('BEGIN_DELAY','ACK_AFTER_ABORT'):drain_late(d,folder,m,child)
            if is_c7 and m['case_id'] in ('C05','C10'):c7.drain(d,folder,m,child)
            after=dict(acks=len(child.phase.ack_used),completed=len(driver.completed),consumed=dict(service.tracker.consumed),
                deadline=g.deadline,normal_applied=driver.boundary.normal_requests,
                diagnostic_applied=driver.boundary.diagnostic_requests,ticks=driver.raw.ticks)
            result.update(after_abort_unchanged=before==after,before_late=before,after_late=after,
                driver=driver.result(),consumed=service.tracker.consumed,roundtrips=service.roundtrips,
                phase_acks=len(child.phase.ack_used),phase_state=child.phase.stage)
            if schedule:result['input_replay']=schedule.result()
        result['status']='COMPLETED_TEST_PATH'
    except BaseException as exc:
        result.update(error=str(exc),traceback=traceback.format_exc())
        if child:child.guard.abort('PHASE_TEST:'+str(exc))
    finally:
        if child:
            if full:
                result['queue_observed_max']=getattr(child.io,'phase_replay_qmax',{})
                result['pending_before_finalize']=dict(control_tx=child.io.tx.qsize(),control_rx=child.io.rx.qsize(),
                    phase_tx=child.io.phase.tx.qsize(),phase_rx=child.io.phase.rx.qsize(),ack_expected=child.io.phase.expected)
            result.update(watchdog_before_close=d.guard_result(child.guard),wire_counts=counts,
                phase_events=child.io.phase.events,startup_state=getattr(child.io,'startup_state',None),
                test_ros_clock_ns=child.io.node.get_clock().now().nanoseconds if _test_api is None or is_c7 else 'TEST_DOUBLE_FROZEN')
            try:
                if driver:result['world_fixture_cleanup']=driver.close()
                result['finalization']=d.finalize_phase_child(child)
                result['cleanup']=result['finalization']['cleanup']
            except Exception as exc:result.update(status='FAIL',cleanup_error=repr(exc))
            with (folder/(role+'-timeline.jsonl')).open('x',encoding='utf8') as f:
                for e in child.io.events:f.write(json.dumps(e,allow_nan=False)+'\n')
        if context is not None:
            try:
                if context.ok():context.shutdown()
                result['context_shutdown']=True
            except Exception as exc:result.update(status='FAIL',context_error=repr(exc))
        d.receipt(folder,role+'-result.json',m,**result)
    return result.get('expected_exit',0) if result['status']=='COMPLETED_TEST_PATH' else 1

def classify(d,folder,m,exits,forced):
    if m.get('test_profile')==c7.PROFILE:return c7.classify(d,folder,m,exits,forced)
    p=d.bound_read(folder,'peer-result.json',m);c=d.bound_read(folder,'core-result.json',m)
    if not p or not c:return dict(status='FAIL',errors=['MISSING_RESULT'])
    errors=[];s=spec_for(m);full=m.get('test_profile')==replay.PROFILE
    def req(ok,why):
        if not ok:errors.append(why)
    req(p.get('ready') and c.get('ready'),'ACTUAL_READY')
    req(p['status']==c['status']=='COMPLETED_TEST_PATH','CHILD_PATH')
    req(exits=={'core':0,'peer':0} and not forced,'PROCESS_EXIT')
    req(p.get('wire_counts',{}).get('request',0)==s['controls'],'REQUEST_COUNT')
    req(sum(c.get('step_counts',{}).values())==s['steps'] and
        sum(c.get('controller_calls',{}).values())==s['steps'] and
        all(v==1 for v in c.get('controller_calls',{}).values()),'STEP_COUNT')
    req(sum(p.get('consumed',{}).values())==s['consumes'] and all(v==1 for v in p.get('consumed',{}).values()),'CONSUME_COUNT')
    fixture=p.get('driver',{})
    req(len(fixture.get('completed',[]))==s['complete'] and p.get('phase_acks')==s['ack'],'PHASE_COUNTS')
    req(p.get('watchdog_before_close',{}).get('reason')==s['reason'],'LOCAL_REASON')
    req(p.get('recovery',{}).get('status')=='CONFIRMED','LOCAL_RECOVERY_MODEL')
    req(p.get('after_abort_unchanged') is True,'AFTER_ABORT_AUTHORITY')
    req(fixture.get('normal_apply')==s['consumes'] and fixture.get('normal_readback')==s['consumes'],'APPLY_READBACK_MODEL')
    req(all(r['ended_s']<=r['deadline'] for r in fixture.get('completed',[])),'CYCLE_DEADLINE')
    req(not p.get('cleanup',{}).get('errors') and p.get('cleanup',{}).get('worker',{}).get('status')=='PASS','PEER_CLEANUP')
    req(c.get('cleanup',{}).get('core',{}).get('state')=='CLOSED' and c.get('cleanup',{}).get('io',{}).get('status')=='PASS','CORE_CLEANUP')
    ps=[json.loads(x) for x in (folder/'peer-timeline.jsonl').read_text().splitlines()]
    cs=[json.loads(x) for x in (folder/'core-timeline.jsonl').read_text().splitlines()]
    inject=[e for e in cs if e['event']=='phase_fault_injected']
    req(len(inject)==(0 if m['case_id']=='NORMAL3' or full else 1),'FAULT_INJECTION')
    late=[e for e in ps if e['event']=='phase_callback_enter' and e['fault']]
    if m['case_id'] in ('BEGIN_DELAY','ACK_AFTER_ABORT'):
        req(len(late)==1 and c.get('late_released') is True,'LATE_ACK_ACTUAL_CALLBACK')
        req(late[0]['fault']==s['reason'] if late else False,'LATE_ACK_AFTER_ABORT')
    def wires(rows,event,topic=None):
        return [e['wire'] for e in rows if e['event']==event and (topic is None or e.get('topic')==topic)]
    req(wires(ps,'test_wire_publish_return','phase_request')==wires(cs,'phase_callback_enter'),'PHASE_REQUEST_WIRE_MATCH')
    req(wires(cs,'test_wire_publish_return','phase_ack')==wires(ps,'phase_callback_enter'),'PHASE_ACK_WIRE_MATCH')
    events=fixture.get('phase_events',[])
    normal_permits=sum(e['event']=='TICK_AUTHORIZED' and e.get('kind')=='NORMAL' for e in events)
    brake_permits=sum(e['event']=='BRAKE_TICK_AUTHORIZED' for e in events)
    req(normal_permits==s['consumes'] and brake_permits==1,'TICK_PERMIT_COUNTS')
    req(len(c.get('observed',[]))==s['steps'],'DIRECT_STATE_COUNT')
    # peer receives, rather than publishes, the real computed control replies.
    replies=[json.loads(e['wire'])['payload'] for e in ps if e['event']=='receive' and json.loads(e['wire']).get('kind')=='reply']
    for i,r in enumerate(replies):
        req(r['command']==m['samples'][i]['command'] and r['detail']['target']==m['samples'][i]['target'],'SAVED_COMMAND_TARGET')
    for i,r in enumerate(c.get('observed',[])):req(r['state']==m['expected'][i]['state'],'DIRECT_CONTROLLER_STATE')
    req(len(replies)==s['consumes'],'REPLY_COUNT')
    # Per-owner timings only; do not subtract the other process's clock.
    phase_rtts=[]
    enq={e['phase_id']:e['local_s'] for e in p.get('phase_events',[]) if e['event']=='enqueue'}
    for e in p.get('phase_events',[]):
        if e['event']=='consume_ack':phase_rtts.append(e['local_s']-enq[e['phase_id']])
    if full:
        ids={'request-'+str(i):1 for i in range(1,164)}
        req(c.get('step_counts')==ids and c.get('controller_calls')==ids and p.get('consumed')==ids,'EXACT_REQUEST_IDS')
        binding=d.codec.ScenarioBinding(**m['binding']);expected_wires=[]
        for i,sample in enumerate(m['samples']):
            estimate,selection,clock=d.values(sample)
            expected_wires.append(d.codec.encode_scenario_request(d.codec.ScenarioRequest(binding,'request-'+str(i+1),clock,estimate,selection)))
        def control_requests(rows,event,topic=None):
            return [w for w in wires(rows,event,topic) if json.loads(w).get('kind')=='request']
        req(control_requests(ps,'test_wire_publish_return','request')==expected_wires and
            control_requests(cs,'receive')==expected_wires,'EXACT_INPUT_SOURCE_CLOCK_WIRE')
        req(p.get('wire_counts',{}).get('phase_request')==489 and c.get('wire_counts',{}).get('phase_ack')==489 and
            c.get('wire_counts',{}).get('reply')==163,'EXACT_PHASE_REPLY_COUNTS')
        req(len(p.get('input_replay',{}).get('rows',[]))==163,'INPUT_DELIVERY_COMPLETENESS')
        for owner in (p,c):
            pending=owner.get('pending_before_finalize',{})
            req(all(pending.get(k)==0 for k in ('control_tx','control_rx','phase_tx','phase_rx')) and
                pending.get('ack_expected') is None,'PENDING_NOT_EMPTY')
    result=dict(status='PASS' if not errors else 'FAIL',case_id=m['case_id'],errors=errors,
        counts=dict(control_publish=s['controls'] if not errors else p.get('wire_counts',{}).get('request',0),
            steps=sum(c.get('step_counts',{}).values()),consumes=sum(p.get('consumed',{}).values()),
            cycles=len(fixture.get('completed',[])),acks=p.get('phase_acks')),
        phase_rtt_s=phase_rtts,control_rtt_s=[r['request_to_consume_s'] for r in p.get('roundtrips',[])],
        cycle_elapsed_s=[r['ended_s']-(r['deadline']-.2) for r in fixture.get('completed',[])],
        tick_permits=dict(normal=normal_permits,recovery=brake_permits),
        phase_events=events,core_processing=c.get('processing',[]),
        local_recovery_model=p.get('recovery'),watchdog=p.get('watchdog_before_close'),exits=exits,
        real_world='NOT_RUN',actual_brake='NOT_RUN',world_source='TEST_DOUBLE',late_callbacks=len(late))
    if full:
        result['original_interval_fidelity']=replay.timing_result(p.get('input_replay',{}).get('rows',[]))
        result['status_scope']='PROTOCOL_CONTINUITY_AND_CLEANUP; timing separately judged'
    return result

def supervise(d,folder,approval_path):
    a=d.read(approval_path);d.validate_approval(a);auth.validate_profile(a)
    if a.get('test_profile')==c7.PROFILE:return c7.supervise(d,folder,approval_path)
    if a.get('test_profile')==replay.PROFILE:return supervise_replay(d,folder,approval_path,a)
    folder.mkdir(exist_ok=False,parents=True)
    samples,identity=d.load_samples(3);expected=d.direct_expected(samples)
    batch_id='resume49-'+uuid.uuid4().hex
    bindings={case:asdict(d.codec.ScenarioBinding('m4phase49-'+uuid.uuid4().hex,'phase-'+uuid.uuid4().hex,**identity)) for case in auth.CASES}
    d.write_new(Path(str(approval_path)+'.used.json'),dict(batch_id=batch_id,approval_sha256=d.digest(approval_path),supervisor_pid=os.getpid()))
    plan=dict(batch_id=batch_id,bindings=bindings,cases=SPEC,limits=auth.LIMITS,scope=auth.SCOPE,
        approval_sha256=d.digest(approval_path),source_manifest=d.source_manifest(),test_profile=PROFILE)
    d.write_new(folder/'batch-manifest.json',plan);results=[];start=time.monotonic()
    for case in auth.CASES:
        if d.source_manifest()!=plan['source_manifest'] or time.monotonic()-start>600:break
        case_dir=folder/case;case_dir.mkdir()
        m=dict(binding=bindings[case],owner=uuid.uuid4().hex,nonce=uuid.uuid4().hex,supervisor_pid=os.getpid(),
            batch_id=batch_id,batch_sha256=d.digest(folder/'batch-manifest.json'),source_manifest=plan['source_manifest'],
            samples=samples,expected=expected,test_profile=PROFILE,time_contract=auth.POLICY,scope=auth.SCOPE,
            phase_test_contract=auth.CONTRACT,case_id=case,case_spec=SPEC[case])
        d.write_new(case_dir/'manifest.json',m)
        result=case_supervise(d,case_dir,m);results.append(result)
        if result['status']!='PASS':break
    result=dict(status='PASS' if len(results)==5 and all(r['status']=='PASS' for r in results) else 'FAIL',
        results=results,not_run=list(auth.CASES[len(results):]),sessions=len(results),retry=0,
        elapsed_s=time.monotonic()-start,source_unchanged=d.source_manifest()==plan['source_manifest'])
    d.write_new(folder/'batch-result.json',result)
    return 0 if result['status']=='PASS' else 1

def supervise_replay(d,folder,approval_path,a):
    folder.mkdir(exist_ok=False,parents=True)
    samples,expected,timing,identity=replay.inputs(d)
    batch_id='resume50-'+uuid.uuid4().hex
    binding=asdict(d.codec.ScenarioBinding('m4phase50-'+uuid.uuid4().hex,'phase163-'+uuid.uuid4().hex,**identity))
    d.write_new(Path(str(approval_path)+'.used.json'),dict(batch_id=batch_id,approval_sha256=d.digest(approval_path),supervisor_pid=os.getpid()))
    plan=dict(batch_id=batch_id,bindings={'PHASE163':binding},cases={'PHASE163':replay.SPEC},
        limits=auth.REPLAY_LIMITS,scope=auth.REPLAY_SCOPE,approval_sha256=d.digest(approval_path),
        source_manifest=d.source_manifest(),test_profile=replay.PROFILE)
    d.write_new(folder/'batch-manifest.json',plan)
    case_dir=folder/'PHASE163';case_dir.mkdir()
    m=dict(binding=binding,owner=uuid.uuid4().hex,nonce=uuid.uuid4().hex,supervisor_pid=os.getpid(),
        batch_id=batch_id,batch_sha256=d.digest(folder/'batch-manifest.json'),source_manifest=plan['source_manifest'],
        samples=samples,expected=expected,timing_plan=timing,input_sha256=replay.digest(dict(samples=samples,expected=expected,plan=timing)),
        test_profile=replay.PROFILE,time_contract=auth.POLICY,scope=auth.REPLAY_SCOPE,
        phase_test_contract=auth.REPLAY_CONTRACT,case_id='PHASE163',case_spec=replay.SPEC)
    d.write_new(case_dir/'manifest.json',m)
    result=case_supervise(d,case_dir,m)
    continuity=result['status']=='PASS';fidelity=result.get('original_interval_fidelity',{}).get('status')=='PASS'
    status=('ACTUAL_PHASE163_TIMING_REPLAY_PASS' if continuity and fidelity else
        'PHASE163_CONTINUITY_PASS_TIMING_REPLAY_NOT_PASSED' if continuity else 'PHASE163_NOT_PASSED')
    d.write_new(folder/'batch-result.json',dict(status=status,continuity='PASS' if continuity else 'NOT_PASSED',
        fidelity='PASS' if fidelity else 'NOT_PASSED',results=[result],sessions=1,retry=0,source_unchanged=d.source_manifest()==plan['source_manifest']))
    return 0 if continuity and fidelity else 1

def case_supervise(d,folder,m):
    children={};streams=[];exits={};forced=[];error=None;start=time.monotonic()
    try:
        for role in ('core','peer'):
            out=(folder/(role+'-stdout.txt')).open('x');err=(folder/(role+'-stderr.txt')).open('x');streams += [out,err]
            cmd=[d.sys.executable,'-B',str(d.ROOT/'scripts/check_m4_scenario_dds.py'),'--child',role,'--folder',str(folder),'--owner',m['owner']]
            p=d.subprocess.Popen(cmd,stdout=out,stderr=err,cwd=d.ROOT);children[role]=p
            d.receipt(folder,role+'-born.json',m,pid=p.pid,command=cmd,local_s=time.monotonic())
        while time.monotonic()-start<33.:
            for role,p in children.items():
                if role not in exits and p.poll() is not None:
                    exits[role]=p.returncode;d.receipt(folder,role+'-exit.json',m,pid=p.pid,exit_code=p.returncode)
            allowed_core=spec_for(m).get('core_exit',0)
            if any(code!=(allowed_core if role=='core' else 0) for role,code in exits.items()):raise RuntimeError('UNEXPECTED_CHILD_EXIT')
            if len(exits)==2:break
            Event().wait(.005)
        else:raise RuntimeError('CASE_ACTIVE_BUDGET')
    except Exception as exc:error=str(exc)
    finally:
        if children and not (folder/'stop-core.json').exists():d.receipt(folder,'stop-core.json',m,requester_pid=os.getpid())
        codes=d.close_owned(children,start+40.,forced)
        for role,p in children.items():
            if role not in exits and p.poll() is not None:
                exits[role]=p.returncode;d.receipt(folder,role+'-exit.json',m,pid=p.pid,exit_code=p.returncode)
        for stream in streams:stream.close()
        try:result=classify(d,folder,m,exits,forced)
        except Exception as exc:result=dict(status='FAIL',case_id=m['case_id'],errors=['CLASSIFY:'+repr(exc)])
        residual=[p.pid for p in children.values() if p.poll() is None]
        result.update(supervisor_error=error,forced=forced,owned_residual_pids=residual,elapsed_s=time.monotonic()-start,
            source_unchanged=d.source_manifest()==m['source_manifest'])
        if error or residual or result['elapsed_s']>40 or not result['source_unchanged']:result['status']='FAIL'
        d.receipt(folder,'assessment.json',m,**result)
    return result
