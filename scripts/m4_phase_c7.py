"""Default-disabled phase diagnostic C7. No new core/transport/actuator.

Only the existing child entrypoint installs these test fault seams. Native ROS
activation additionally needs the consumed, sealed batch capability. Offline
tests substitute external APIs, not Session/Core/guard/actuation code.
"""
import json,time,uuid
from dataclasses import asdict
from threading import Event
from autonomy.adapters import scenario_phase_test_authority as auth

PROFILE=auth.C7_PROFILE
SPEC={c:dict(controls=2 if c=='C09-PREPARE' else 3,
    steps=2 if c in ('C09-PREPARE','C09-REQUEST','C12') else 3,
    consumes=2,complete=2,ack=6 if c=='C09-PREPARE' else 8,
    reason='WORKER_EXIT:7' if c.startswith('C09') else 'CYCLE_DEADLINE',
    target=None,core_exit=7 if c.startswith('C09') else 0) for c in auth.C7_CASES}

def validate(m,d):
    auth.validate_profile(m)
    if m.get('case_id') not in SPEC or m.get('case_spec')!=SPEC[m['case_id']]:raise ValueError('C7_CASE')
    samples,identity=d.load_samples(3)
    if m.get('samples')!=samples or m.get('expected')!=d.direct_expected(samples):raise ValueError('C7_SOURCE_INPUT')
    if any(m['binding'].get(k)!=v for k,v in identity.items()):raise ValueError('C7_BINDING')

class IntentionalExit(BaseException):pass

class Fault:
    def __init__(self,d,folder,m,child):
        self.d,self.folder,self.m=d,folder,m
        self.io,self.g,self.service=child.io,child.guard,child.service
        self.case=m['case_id'];self.used=False;self.held=None;self.released=False;self.release_target=None
        send=self.io.send
        def outgoing(wire):
            v=json.loads(wire)
            if self.case in ('C01','C05','C10') and v.get('kind')=='reply' and v['payload']['request_id']=='request-3':
                self.hit('CONTROL_REPLY_BEFORE_SEND',wire=wire)
                if self.case!='C01':self.held=wire;self.release_target=time.monotonic()+.3
                return True
            return send(wire)
        self.io.send=outgoing
        receive=child.phase.receive
        def phase_receive(wire):
            v=json.loads(wire)
            if self.case=='C09-PREPARE' and v['stage']=='PARK' and v['epoch']==3:
                self.hit('PREPARE_BEFORE_PARK_ACK',wire=wire);raise IntentionalExit()
            return receive(wire)
        child.phase.receive=phase_receive
        handle=self.service.endpoint.handle
        def admission(wire,*a,**kw):
            v=json.loads(wire)
            if v.get('payload',{}).get('request_id')=='request-3':
                if self.case=='C09-REQUEST':
                    self.hit('REQUEST_RECEIVED_BEFORE_ADMISSION',wire=wire);raise IntentionalExit()
                if self.case=='C12':
                    self.hit('ENDPOINT_BEFORE_ADMISSION',wire=wire)
                    Event().wait(.3)
                    self.io.record('c7_pre_admission_return',fault_before_return=self.g.fault.is_set(),reason=self.g.reason)
            return handle(wire,*a,**kw)
        self.service.endpoint.handle=admission
    def hit(self,layer,**kw):
        if self.used:raise RuntimeError('C7_FAULT_REUSED')
        self.used=True;self.io.record('c7_fault_injected',case_id=self.case,layer=layer,
            binding=self.m['binding'],epoch=3,**kw)
    def poll(self):
        if self.held is None or self.released or time.monotonic()<self.release_target:return
        if self.d.bound_read(self.folder,'peer-aborted.json',self.m) is None:return
        if self.io.thread:self.io.thread.join(1.)
        if self.io.thread and self.io.thread.is_alive():raise RuntimeError('C7_CORE_IO_STILL_RUNNING')
        self.io.record('c7_late_release',wire=self.held,reason=self.g.reason,target_local_s=self.release_target)
        self.io.publisher.publish(self.io.String(data=self.held));self.released=True

def peer_callback(io,case):
    original=io.receive
    def callback(msg):
        v=json.loads(msg.data);third=v.get('kind')=='reply' and v.get('payload',{}).get('request_id')=='request-3'
        io.record('c7_callback_enter',wire=msg.data,fault=io.guard.reason)
        if case=='C11' and third:
            io.record('c7_fault_injected',case_id=case,layer='RESPONSE_CALLBACK_INGRESS',wire=msg.data)
            Event().wait(.3)
            io.record('c7_callback_occupied_return',fault_before_return=io.guard.fault.is_set(),reason=io.guard.reason,
                lock_held=io.guard.lock.locked())
        original(msg)
        io.record('c7_callback_return',wire=msg.data,fault=io.guard.reason,rx_size=io.rx.qsize())
    io.subscription.callback=callback

def clock_prepare(d,folder,m,child,test_api):
    # Production clock_prepare verifies two /clock subscribers and two readbacks.
    # Offline only replaces the external ROS message class, via the same routine.
    from m4_scenario_c_batch import clock_prepare as existing
    existing(d,folder,m,child.io,child.io.role,clock_type=None if test_api is None else test_api.Clock)

def drain(d,folder,m,child):
    io=child.io
    if io.thread:io.thread.join(1.)
    if io.thread and io.thread.is_alive():raise RuntimeError('C7_PEER_IO_STILL_RUNNING')
    before=sum(e['event']=='c7_callback_enter' for e in io.events)
    d.receipt(folder,'peer-aborted.json',m,reason=child.guard.reason,brake=child.phase.confirmation())
    end=time.monotonic()+2.
    while sum(e['event']=='c7_callback_enter' for e in io.events)==before:
        if time.monotonic()>end:raise RuntimeError('C7_LATE_CALLBACK_NOT_EXERCISED')
        io.executor.spin_once(timeout_sec=.005)
    d.receipt(folder,'negative-observed.json',m,late_callback=True)

def snapshot(driver,child):
    return dict(acks=len(child.phase.ack_used),complete=len(driver.completed),consumed=dict(child.service.tracker.consumed),
        deadline=child.guard.deadline,diagnostic_apply=driver.boundary.diagnostic_requests,ticks=driver.raw.ticks)

def classify(d,folder,m,exits,forced):
    p=d.bound_read(folder,'peer-result.json',m) or {};c=d.bound_read(folder,'core-result.json',m) or {}
    s=SPEC[m['case_id']];errors=[]
    def req(ok,why):
        if not ok:errors.append(why)
    def timeline(role):
        path=folder/(role+'-timeline.jsonl')
        return [json.loads(l) for l in path.read_text(encoding='utf8').splitlines()] if path.exists() else []
    ps,cs=timeline('peer'),timeline('core');fixture=p.get('driver',{})
    req(exits=={'core':s['core_exit'],'peer':0} and not forced,'CHILD_EXITS')
    req(p.get('status')=='COMPLETED_TEST_PATH' and c.get('status')=='COMPLETED_TEST_PATH','CHILD_PATH')
    req(p.get('ready') and c.get('ready'),'HELLO_READY')
    reason=p.get('watchdog_before_close',{}).get('reason')
    # DDS removal can precede the parent exit receipt. Preserve the first
    # guard reason, and independently require exact owned exit 7 + hook below.
    allowed=(s['reason'],'DDS_PEER_GRAPH_CHANGED','IO:DDS_PEER_GRAPH_CHANGED') if s['core_exit'] else (s['reason'],)
    req(reason in allowed,'EXPECTED_LOCAL_FAULT')
    ids=lambda n:{'request-'+str(i):1 for i in range(1,n+1)}
    req(c.get('step_counts')==ids(s['steps']) and c.get('controller_calls')==ids(s['steps']),'SINGLE_CORE_STEP')
    req(p.get('consumed')==ids(2),'EXACT_CONSUME')
    req(len(fixture.get('completed',[]))==2 and p.get('phase_acks')==s['ack'],'PREFIX_END_ACK')
    req(p.get('wire_counts',{}).get('request')==s['controls'],'REQUEST_COUNT')
    req(fixture.get('positive_applied')==0 and fixture.get('normal_apply')==0 and
        fixture.get('diagnostic_apply')==2 and fixture.get('diagnostic_readback')==2,'BRAKE_ONLY_BOUNDARY')
    req(p.get('recovery',{}).get('status')=='CONFIRMED','LOCAL_BRAKE_CONFIRMATION')
    req(p.get('after_abort_unchanged'),'NO_LATE_ADVANCE')
    req(sum(e['event']=='BRAKE_TICK_AUTHORIZED' for e in fixture.get('phase_events',[]))==1,'ONE_RECOVERY_TICK')
    req(sum(e['event']=='TICK_AUTHORIZED' and e.get('kind')=='NORMAL' for e in fixture.get('phase_events',[]))==2
        and fixture.get('total_test_ticks')==6,'EXACT_BOOTSTRAP_NORMAL_RECOVERY_TICKS')
    req(sum(e['event']=='c7_fault_injected' for e in ps+cs)==1,'EXACT_INJECTION')
    if s['core_exit']:
        req(c.get('expected_exit')==7 and c.get('fault_used') is True and
            sum(e['event']=='c7_intentional_exit' and e.get('stage')==m['case_id'] and e.get('exit_code')==7 for e in cs)==1,
            'OWNED_INTENTIONAL_EXIT_PROVEN')
    req(p.get('cleanup',{}).get('io',{}).get('status')=='PASS' and c.get('cleanup',{}).get('io',{}).get('status')=='PASS','IO_CLEANUP')
    worker=p.get('cleanup',{}).get('worker',{})
    req(worker.get('exit_code')==s['core_exit'] and not worker.get('errors') and
        worker.get('status')==('PASS' if not s['core_exit'] else 'EXIT_FAILED'),'OWNED_WORKER_EXIT_CLASSIFICATION')
    clean=p.get('world_fixture_cleanup',{});boundary=clean.get('boundary',{})
    req(not clean.get('sensors',{}).get('errors') and boundary.get('errors')==[] and
        boundary.get('owned_collision_sensors_clean') is True and clean.get('native_progress')=='NO_CALL_IN_FLIGHT',
        'WORLD_FIXTURE_CLEANUP')
    req(all(x.get('cleanup',{}).get('guard',{}).get('status')=='CLOSED' and not x.get('cleanup',{}).get('io',{}).get('errors') for x in (p,c))
        and c.get('cleanup',{}).get('core',{}).get('state')=='CLOSED','GUARD_CORE_CLEANUP')
    req(p.get('cleanup',{}).get('errors')==(['DDS_CLEANUP_NOT_CONFIRMED'] if s['core_exit'] else []),
        'NO_UNEXPECTED_CLEANUP_ERROR')
    for row in c.get('observed',[]):
        i=int(row['request_id'].split('-')[-1])-1
        req(row['state']==m['expected'][i]['state'],'DIRECT_CONTROLLER_STATE')
    replies=[json.loads(e['wire'])['payload'] for e in cs if e['event']=='c7_reference_checked']
    req(len(replies)==s['steps'],'REFERENCE_COUNT')
    for i,r in enumerate(replies):
        req(r['command']==m['samples'][i]['command'] and r['detail']['target']==m['samples'][i]['target'],'COMMAND_TARGET')
        req(r['binding']==m['binding'] and r['request_id']=='request-'+str(i+1) and
            r['clock']==m['samples'][i]['clock'] and not r['detail']['applied'],'REPLY_BINDING_PROPOSAL')
    requests=[e['wire'] for e in ps if e['event']=='test_wire_publish_return' and
              e.get('topic')=='request' and json.loads(e['wire']).get('kind')=='request']
    received=[e['wire'] for e in cs if e['event']=='receive' and json.loads(e['wire']).get('kind')=='request']
    expected=[]
    for i,sample in enumerate(m['samples'][:s['controls']]):
        estimate,selection,clock=d.values(sample)
        expected.append(d.codec.encode_scenario_request(d.codec.ScenarioRequest(d.codec.ScenarioBinding(**m['binding']),
            'request-'+str(i+1),clock,estimate,selection)))
    req(requests==expected and received==expected,'EXACT_SOURCE_REQUEST_WIRES')
    req(all(row['ended_s']<=row['deadline'] for row in fixture.get('completed',[])),'PREFIX_FIXED_DEADLINES')
    late=[e for e in ps if e['event']=='c7_callback_enter' and json.loads(e['wire']).get('payload',{}).get('request_id')=='request-3']
    if m['case_id'] in ('C05','C10'):
        req(c.get('late_released') and len(late)==1 and late[0]['fault']==s['reason'],'LATE_ACTUAL_CALLBACK')
    if m['case_id']=='C11':
        returns=[e for e in ps if e['event']=='c7_callback_occupied_return']
        req(len(returns)==1 and returns[0]['fault_before_return'] and not returns[0]['lock_held'],'INDEPENDENT_CALLBACK_GUARD')
    if m['case_id']=='C12':
        returns=[e for e in cs if e['event']=='c7_pre_admission_return']
        req(len(returns)==1 and returns[0]['fault_before_return'],'ADMISSION_AFTER_DEADLINE_BLOCKED')
    if m['case_id']=='C10':
        for rows in (ps,cs):req([e['nanoseconds'] for e in rows if e['event']=='test_clock_readback']==[10**9,2*10**9],'CLOCK_1_2_FROZEN')
        req(p.get('test_ros_clock_ns')==2*10**9 and c.get('test_ros_clock_ns')==2*10**9,'CLOCK_STILL_FROZEN_AT_FINALIZATION')
    return dict(status='PASS' if not errors else 'FAIL',case_id=m['case_id'],errors=errors,
        counts=dict(steps=c.get('step_counts'),consumed=p.get('consumed'),complete=len(fixture.get('completed',[])),acks=p.get('phase_acks')),
        fault=p.get('watchdog_before_close'),brake=p.get('recovery'),exits=exits,
        intentional_exit=s['core_exit'],owned_exit_fault='CONFIRMED' if s['core_exit'] and not errors else 'NOT_APPLICABLE',
        late_callbacks=len(late),positive_applied=fixture.get('positive_applied'),
        world_source='TEST_DOUBLE_NOT_CARLA',actual_car_braking='NOT_RUN')

def supervise(d,folder,approval_path):
    from m4_phase_dds_suite import case_supervise
    a=d.read(approval_path);d.validate_approval(a);auth.validate_profile(a)
    folder.mkdir(exist_ok=False,parents=True)
    samples,identity=d.load_samples(3);expected=d.direct_expected(samples)
    batch_id='resume53-'+uuid.uuid4().hex
    bindings={case:asdict(d.codec.ScenarioBinding('c7-'+uuid.uuid4().hex,'c7-'+uuid.uuid4().hex,**identity)) for case in auth.C7_CASES}
    d.write_new(str(approval_path)+'.used.json',dict(batch_id=batch_id,approval_sha256=d.digest(approval_path),supervisor_pid=d.os.getpid()))
    plan=dict(batch_id=batch_id,bindings=bindings,cases=SPEC,limits=auth.LIMITS,scope=auth.C7_SCOPE,
        approval_sha256=d.digest(approval_path),source_manifest=d.source_manifest(),test_profile=PROFILE)
    d.write_new(folder/'batch-manifest.json',plan);results=[];start=time.monotonic()
    for case in auth.C7_CASES:
        if time.monotonic()-start>600 or d.source_manifest()!=plan['source_manifest']:break
        f=folder/case;f.mkdir()
        m=dict(binding=bindings[case],owner=uuid.uuid4().hex,nonce=uuid.uuid4().hex,supervisor_pid=d.os.getpid(),
            batch_id=batch_id,batch_sha256=d.digest(folder/'batch-manifest.json'),source_manifest=plan['source_manifest'],
            samples=samples,expected=expected,test_profile=PROFILE,time_contract=auth.POLICY,scope=auth.C7_SCOPE,
            phase_test_contract=auth.C7_CONTRACT,case_id=case,case_spec=SPEC[case])
        d.write_new(f/'manifest.json',m);r=case_supervise(d,f,m);results.append(r)
        if r['status']!='PASS':break
    result=dict(status='PASS' if len(results)==7 and all(r['status']=='PASS' for r in results) else 'FAIL',
        results=results,not_run=list(auth.C7_CASES[len(results):]),sessions=len(results),retry=0,
        source_unchanged=d.source_manifest()==plan['source_manifest'])
    d.write_new(folder/'batch-result.json',result)
    return 0 if result['status']=='PASS' else 1
