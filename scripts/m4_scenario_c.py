"""C fault-test supervision only; no ROS import, process launch or safety changes.

Case IDs are those in resume-32/DDS_TEST_PLAN.md. Supplemental checks are not
new actual case IDs. A wire hook is a test transport boundary, not a core input
replacement. Actual dispatch stays closed until the offline safety gate passes.
"""
from dataclasses import dataclass, asdict
import hashlib
import json
import math
import os
import traceback
import m4_scenario_b as b
import m4_scenario_c_batch as batch

PROFILE = 'c_fault'
CONTRACT = dict(version='resume42-c01-v1',case_id='C01',normal_prefix=2,
                fault_request='request-3',fault_layer='reply_publish_boundary',
                fault='drop_one_reply',sessions=1,retries=0)
# Only C01 has a child/assessment path. This is never an execution approval.
EXECUTION_READY = True
BLOCKER = 'C01_SCOPE_NOT_VERIFIED'
SCOPE = dict(wsl_new_start_max=1,ros_children=2,sessions=1,samples_max=3,
             case_seconds=40,retries=0,carla=0,uac=0,install=0,system_changes=0)


@dataclass(frozen=True)
class Case:
    case_id: str
    fault: str
    layer: str
    expected_reason: str
    step_consume: str
    readiness: str = 'HELLO/READY + two normal requests'
    evidence: str = 'wire/receive/step/consume/guard/owned cleanup trace'


CASES = (
    Case('C01','reply loss','core reply -> peer','STREAM_TIMEOUT or REPLY_TIMEOUT','3 / 2'),
    Case('C02','Request ID mismatch','copied reply','scenario reply/request correlation mismatch','3 / 2'),
    Case('C03','duplicate reply, two callbacks','peer receive','LATE_OR_UNSOLICITED_REPLY or queue/duplicate rejection','3 / <=3; no second consume'),
    Case('C04','previous frame reply','peer receive','scenario reply/request correlation mismatch','3 / 2'),
    Case('C05','reply after deadline','peer receive','STREAM_TIMEOUT or REPLY_TIMEOUT','3 / 2'),
    Case('C06','different World','copied reply binding','scenario reply/request correlation mismatch','3 / 2'),
    Case('C07','different Session','copied reply binding','scenario reply/request correlation mismatch','3 / 2'),
    Case('C08','different Ego','copied reply binding','scenario reply/request correlation mismatch','3 / 2'),
    Case('C09','owned core nonzero exit','OwnedScenarioWorker poll','WORKER_EXIT:<code> (graph/timeout separately)','no new step/consume after observed exit'),
    Case('C10','ROS clock stops + reply loss','clock + reply boundary','STREAM_TIMEOUT or REPLY_TIMEOUT','3 / 2'),
    Case('C11','reply callback occupied .3s','executor callback','STREAM_TIMEOUT or REPLY_TIMEOUT','3 / 2'),
    Case('C12','core or publish occupied .3s','owner / publisher','STREAM_TIMEOUT or REPLY_TIMEOUT','admitted step may finish; no expired result consume'),
    Case('C13','malformed then normal retransmission','peer receive','invalid JSON / codec rejection','3 / 2; no restart'),
)
CASE_MAP = {c.case_id:c for c in CASES}


def plan(case_id='C01'):
    if case_id not in CASE_MAP:raise ValueError('UNKNOWN_C_CASE')
    return dict(profile=PROFILE,case=asdict(CASE_MAP[case_id]),contract=CONTRACT if case_id=='C01' else None,
        execution_ready=EXECUTION_READY and case_id=='C01',blocker=None if case_id=='C01' else 'C_CASE_NOT_IMPLEMENTED',actual_dds='NOT_RUN',
        normal_scope_unchanged=['smoke10','a163','b163_original'],
        watchdog_s=.2,guard_period_s=.05,comparison='>',one_outstanding=True,
        required_approval='NEW_SINGLE_CASE_ONLY',case_seconds=40,ros_children=2,
        vehicle_apply=0,automatic_retry=0)


def validate_actual(value):
    """Exact C01-only contract; old C/A/B approvals cannot open this path."""
    if value.get('case_id') in batch.CASE_IDS:
        batch.validate_case(value);return
    if value.get('test_profile')!=PROFILE or value.get('case_id') not in CASE_MAP:
        raise ValueError('C_EXPLICIT_CASE_REQUIRED')
    if value.get('c_contract')!=CONTRACT or value.get('case_id')!='C01':
        raise ValueError('C_SINGLE_CASE_CONTRACT_REQUIRED')
    if value.get('scope')!=SCOPE:raise ValueError(BLOCKER)


def validate_manifest(d,m):
    validate_actual(m)
    samples,identity=d.load_samples(3,profile=PROFILE)
    if m.get('samples')!=samples or m.get('expected')!=d.direct_expected(samples):
        raise ValueError('C01_MANIFEST_INPUT_MISMATCH')
    if any(m['binding'][k]!=v for k,v in identity.items()):raise ValueError('C01_MANIFEST_IDENTITY')


class ReplyDropBoundary:
    """C01 test-only application send boundary, after compute, before DDS queue.

    No guard/clock/core mutation. HELLO/READY and first two replies use original
    send. A suppressed reply is not a DDS publish or a network packet-loss test.
    """
    def __init__(self,io):
        self.io=io;self.send=io.send;self.used=False
    def __call__(self,wire):
        value=json.loads(wire)
        if value.get('kind')!='reply':return self.send(wire)
        p=value['payload']
        if p['binding']!=asdict(self.io.binding):raise ValueError('FAULT_FOREIGN_SESSION')
        if p['request_id']!='request-3':return self.send(wire)
        if self.used:raise RuntimeError('C_INJECTION_ALREADY_USED')
        self.io.guard.check()
        self.used=True
        self.io.record('c01_reply_dropped',wire=wire,request_id=p['request_id'],
            wire_sha256=hashlib.sha256(wire.encode()).hexdigest(),
            layer='application_send_before_dds_queue',dds_publish_called=False)
        return True


def run_child(d,folder,m,role):
    if m.get('case_id') in batch.CASE_IDS:return batch.run_child(d,folder,m,role)
    validate_manifest(d,m)
    binding=d.codec.ScenarioBinding(**m['binding']);g=d.SteadyGuard()
    service=io=context=None;calls={};result=dict(role=role,pid=os.getpid(),status='FAIL',observed=[])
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
        if role=='core':
            service=d.load_scenario_dds_core(d.ROOT,binding,io,requested_speed_mps=d.SPEED)
            calls=b.instrument(d,io,service,role);io.send=ReplyDropBoundary(io)
            service.start();d.receipt(folder,'core-initialized.json',m,pid=os.getpid())
            d.handshake(io,m['nonce'],'core',ready_check=lambda:d.check_smoke_graph(io))
            result['ready']=True;deadline=g.monotonic()+25.
            while d.bound_read(folder,'stop-core.json',m) is None:
                if g.monotonic()>deadline:raise RuntimeError('CORE_CASE_DEADLINE')
                if service.process_once():
                    rid=next(reversed(service.endpoint.step_counts));i=int(rid.split('-')[-1])-1
                    state=d.controller_state(service.endpoint.core)
                    if not 0<=i<3 or state!=m['expected'][i]['state']:raise RuntimeError('CONTROLLER_STATE_MISMATCH')
                    result['observed'].append(dict(request_id=rid,state=state))
                else:io.wait(.001)
            result['status']='STOPPED'
        else:
            service=d.ScenarioDdsPeer(binding,io,d.delegated_worker(folder,m));b.instrument(d,io,service,role)
            def startup():
                d.handshake(io,m['nonce'],'peer',service.worker.check,ready_check=lambda:d.check_smoke_graph(io))
                d.receipt(folder,'peer-ready.json',m,pid=os.getpid(),evidence='matched_graph_and_HELLO_READY_DDS')
            service.start(before_activate=startup);result['ready']=True;last_start=None
            for i,sample in enumerate(m['samples']):
                if last_start is not None:
                    while g.monotonic()<last_start+.05:
                        service.poll();io.wait(min(.005,last_start+.05-g.monotonic()))
                service.poll();last_start=g.monotonic()
                command,detail=service.observe(*d.values(sample))
                c,t=d.codec._scenario_plain(command),d.codec._scenario_plain(detail['target'])
                if c!=m['expected'][i]['command'] or t!=m['expected'][i]['target']:raise RuntimeError('C01_VALUE_MISMATCH')
                result['observed'].append(dict(request_id='request-'+str(i+1),frame=sample['clock']['frame'],command=c,target=t))
            raise RuntimeError('C01_REPLY_NOT_LOST')
    except BaseException as exc:
        result.update(error=str(exc),traceback=traceback.format_exc())
        g.abort(str(exc))
        if result.get('ready') and g.reason in ('STREAM_TIMEOUT','REPLY_TIMEOUT'):result['status']='STOPPED'
        if role=='peer' and service is not None:
            before=dict(service.tracker.consumed);serial=service.serial
            tx=len(b.payload_events(io,'publish_start','request'))
            try:service.observe(*d.values(m['samples'][-1]));result['retry_rejected']=False
            except Exception as retry:result.update(retry_rejected=True,retry_error=str(retry))
            result['local_reentry']=dict(serial_unchanged=serial==service.serial,consumed_unchanged=before==service.tracker.consumed,
                request_publish_delta=len(b.payload_events(io,'publish_start','request'))-tx)
    finally:
        result['watchdog_before_close']=b.snapshot(g)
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
    return 0 if result['status']=='STOPPED' else 1


def classify(d,m,peer,core,timelines,exits,forced):
    """Independent two-process records: expected stop alone never means PASS."""
    errors=[];cleanup=[];traces={};ids=['request-1','request-2','request-3']
    def require(ok,reason):
        if not ok:errors.append(reason)
    for role,row in (('peer',peer),('core',core)):
        require(row.get('ready') is True and row.get('status')=='STOPPED',role+'_NOT_READY_OR_STOPPED')
        require(row.get('working_directory',{}).get('matches') is True,role+'_CWD')
        c=row.get('cleanup',{})
        if c.get('io',{}).get('status')!='PASS' or c.get('guard',{}).get('status')!='CLOSED':cleanup.append(role+'_IO_GUARD')
        events=timelines[role]
        for kind in ('graph_verified','bidirectional_ready' if role=='peer' else 'ready_reply_queued'):
            require(any(e.get('event')==kind for e in events),role+'_READINESS_'+kind)
        for e in events:
            require(e.get('clock_domain')==role+':'+str(row['pid'])+':monotonic',role+'_CLOCK_DOMAIN')
            if 'wire' not in e:continue
            wire=json.loads(e['wire']);kind=wire.get('kind')
            if kind not in ('request','reply'):continue
            p=wire['payload'];rid=p['request_id']
            if rid not in ids:errors.append('UNKNOWN_REQUEST');continue
            i=ids.index(rid);s=m['samples'][i]
            require(p['binding']==m['binding'] and p['clock']==s['clock'],'WIRE_IDENTITY')
            if kind=='request':require(p['estimate']==s['estimate'] and p['selection']==s['selection'],'INPUT_MISMATCH')
            else:
                require(p['command']==m['expected'][i]['command'] and p['detail']['target']==m['expected'][i]['target'],'REPLY_VALUE')
                require(p['detail'].get('applied') is False and p['detail'].get('actuation_enabled') is False and p['detail'].get('command_is_proposal') is True,'NOT_PROPOSAL')
            traces.setdefault((role,e['event'],kind),[]).append(e)
            if e['event'] in ('publish_start','publish_end'):
                g=e['guard_snapshot'];now=e['local_s']
                require(g['reason'] is None and all(x is None or now-x<=.2 for x in (g['anchor'],g['pending'])),'PUBLISH_AFTER_DEADLINE')
    def wire_list(role,event,kind):return [e['wire'] for e in traces.get((role,event,kind),[])]
    req=wire_list('peer','publish_start','request');rep=wire_list('core','publish_start','reply')
    require(len(req)==3 and req==wire_list('core','receive','request'),'REQUESTS_NOT_3')
    require(len(rep)==2 and rep==wire_list('peer','receive','reply'),'REPLIES_NOT_2')
    require(req==wire_list('peer','publish_end','request') and rep==wire_list('core','publish_end','reply'),'PUBLISH_INCOMPLETE')
    require(core.get('step_counts')==core.get('controller_calls')=={k:1 for k in ids},'CORE_STEPS_NOT_3')
    require(peer.get('consumed')=={k:1 for k in ids[:2]},'CONSUMES_NOT_2')
    require(len(peer.get('observed',[]))==2 and len(core.get('observed',[]))==3,'NORMAL_PREFIX_OR_CORE_RESULT')
    for i,row in enumerate(peer.get('observed',[])):
        require(i<2 and row['request_id']==ids[i] and row['command']==m['expected'][i]['command'] and row['target']==m['expected'][i]['target'],'NORMAL_PREFIX_VALUE')
    for i,row in enumerate(core.get('observed',[])):
        require(i<3 and row['request_id']==ids[i] and row['state']==m['expected'][i]['state'],'DIRECT_STATE')
    starts=[e for e in timelines['core'] if e['event']=='controller_start']
    ends=[e for e in timelines['core'] if e['event']=='controller_end']
    require([e['request_id'] for e in starts]==ids==[e['request_id'] for e in ends],'STEP_TRACE')
    for i,e in enumerate(starts):
        g=e['guard_snapshot'];at=e['admitted_s']
        require(g['reason'] is None and all(x is None or at-x<=.2 for x in (g['anchor'],g['pending'])),'POST_DEADLINE_STEP')
        if i<len(ends):require(ends[i]['state']==m['expected'][i]['state'] and ends[i]['command']==m['expected'][i]['command'],'COMPUTED_VALUE')
    drops=[e for e in timelines['core'] if e['event']=='c01_reply_dropped']
    computed=wire_list('core','compute_end','reply')
    injection=(len(drops)==1 and drops[0]['request_id']=='request-3' and len(computed)==3 and drops[0]['wire']==computed[2]
        and drops[0]['wire_sha256']==hashlib.sha256(computed[2].encode()).hexdigest() and drops[0]['dds_publish_called'] is False)
    require(injection,'FAULT_NOT_INJECTED')
    fault=peer.get('watchdog_before_close',{});reason=fault.get('reason');at=fault.get('detected');deadline=fault.get('deadline')
    base=fault.get('anchor') if reason=='STREAM_TIMEOUT' else fault.get('pending')
    numeric=all(type(x) in (int,float) and math.isfinite(x) for x in (at,deadline,base))
    require(reason in ('STREAM_TIMEOUT','REPLY_TIMEOUT') and numeric and at-base>.2 and math.isclose(deadline,base+.2,rel_tol=0,abs_tol=1e-9),'TIMEOUT_NOT_PROVEN')
    if numeric:
        require(all(e['local_s']<=at for e in traces.get(('peer','publish_start','request'),[])),'POST_ABORT_PUBLISH')
        require(all(e['wall_s']<=at for e in peer.get('tracker_events',[]) if e['state']=='CONSUMED'),'POST_ABORT_CONSUME')
    require(peer.get('peer_state')=='ABORTED' and peer.get('peer_ready') is False and peer.get('retry_rejected') is True,'ABORT_OR_REENTRY')
    require(peer.get('local_reentry')==dict(serial_unchanged=True,consumed_unchanged=True,request_publish_delta=0),'AUTO_RESTART')
    if exits!={'core':0,'peer':0} or forced:cleanup.append('PROCESS_EXIT_OR_FORCED')
    if peer.get('cleanup',{}).get('errors') or peer.get('cleanup',{}).get('worker',{}).get('status')!='PASS':cleanup.append('WORKER_NOT_CLOSED')
    cc=core.get('cleanup',{}).get('core',{})
    if cc.get('state')!='CLOSED' or cc.get('sensor_cleanup_errors'):cleanup.append('CORE_NOT_CLOSED')
    classification='EXPECTED_FAIL_CLOSED' if not errors and not cleanup else 'FAULT_NOT_INJECTED' if not injection else 'C01_NOT_PASSED'
    return dict(status='PASS' if classification=='EXPECTED_FAIL_CLOSED' else 'FAIL',classification=classification,
        errors=sorted(set(errors)),cleanup_errors=cleanup,injection_confirmed=injection,normal_samples=len(peer.get('observed',[])),
        core_steps=sum(core.get('step_counts',{}).values()),consumes=sum(peer.get('consumed',{}).values()),
        timeout=fault,detection_lateness_s=at-deadline if numeric else None,
        rtt_s=d.distribution([x['request_to_consume_s'] for x in peer.get('roundtrips',[])]),
        vehicle_apply=0,scope='C01 application send suppression only; not network packet loss')


def verify(d,folder,m,exits,forced):
    if m.get('case_id') in batch.CASE_IDS:return batch.verify(d,folder,m,exits,forced)
    validate_manifest(d,m)
    rows={r:d.bound_read(folder,r+'-result.json',m) for r in ('peer','core')}
    if any(v is None for v in rows.values()):return dict(status='FAIL',errors=['MISSING_CHILD_RESULT'])
    timelines={r:[json.loads(x) for x in (folder/(r+'-timeline.jsonl')).read_text().splitlines()] for r in rows}
    return classify(d,m,rows['peer'],rows['core'],timelines,exits,forced)


class WireFault:
    """One-shot, session-bound test hook; never mutates the original wire.

    'transport_drop' records interception, not successful DDS publication.
    Held replies retain their original correlation. Process/clock stalls need
    separate event-based drivers and cannot be faked with this hook.
    """
    SUPPORTED = {'C01','C02','C04','C05','C06','C07','C08','C10','C13'}

    def __init__(self,case_id,binding,request_id,clock):
        if case_id not in self.SUPPORTED:raise ValueError('C_REQUIRES_EXPLICIT_EVENT_DRIVER')
        self.case_id,self.binding,self.request_id,self.clock=case_id,asdict(binding),request_id,clock
        self.events=[];self.held=[];self.used=False

    def __call__(self,topic,wire):
        if topic!='reply':return [wire]
        value=json.loads(wire)
        if value.get('kind')!='reply':return [wire]  # HELLO/READY is untouched.
        payload=value['payload']
        if payload['binding']!=self.binding:raise ValueError('FAULT_FOREIGN_SESSION')
        if payload['request_id']!=self.request_id:return [wire]
        if self.used:raise RuntimeError('C_INJECTION_ALREADY_USED')
        self.used=True
        changed=json.loads(wire)
        if self.case_id in ('C01','C05','C10'):
            output=[];self.held.append(wire)
        else:
            p=changed['payload']
            if self.case_id=='C02':p['request_id']='wrong-request'
            elif self.case_id=='C04':p['clock']['frame']-=1
            elif self.case_id in ('C06','C07','C08'):
                key={'C06':'world_id','C07':'session_id','C08':'ego_id'}[self.case_id]
                old=p['binding'][key];p['binding'][key]=old+1 if type(old) is int else old+'-foreign'
            output=['{' if self.case_id=='C13' else json.dumps(changed,sort_keys=True)]
        self.events.append(dict(case_id=self.case_id,at=self.clock(),request_id=self.request_id,
            binding=self.binding,layer='test_transport_reply',input_wire=wire,
            input_sha256=hashlib.sha256(wire.encode()).hexdigest(),outputs=output,
            action='transport_drop' if not output else 'copy_and_mutate',mode='OFFLINE_FAULT_INJECTION'))
        return output


def assess(e):
    """Independent evidence dimensions; expected abort never hides cleanup failure.

    Callers must retain timelines, not only this summary. Actual drivers require
    independent peer/core receipts and two exits; this function is offline-only.
    """
    if e.get('mode')!='OFFLINE_FAULT_INJECTION':raise ValueError('C_OFFLINE_EVIDENCE_REQUIRED')
    errors=[]
    injection=bool(e.get('injection_events')) and e.get('injection_observed') is True
    ready=e.get('ready') is True and e.get('normal_prefix_verified') is True
    counts=e.get('step_counts',{});consumes=e.get('consumed',{})
    if any(v!=1 for v in counts.values()) or any(v!=1 for v in consumes.values()):errors.append('DUPLICATE_STEP_OR_CONSUME')
    for key in ('post_deadline_new_step','expired_consume','post_abort_publish','stale_command_reuse','automatic_resume'):
        if e.get(key)!=0:errors.append(key)
    if e.get('aborted') is not True or e.get('normal_ready') is not False:errors.append('NOT_LATCHED')
    if e.get('new_request_rejected') is not True:errors.append('NEW_REQUEST_NOT_BLOCKED')
    expected=e.get('reason_matches_expected') is True
    cleanup=e.get('cleanup_verified') is True
    classification=('NO_FAULT_OBSERVED' if not injection or not ready else
                    'SAFETY_CONTRACT_FAIL' if errors else
                    'CLEANUP_NOT_VERIFIED' if not cleanup else
                    'NOT_VERIFIED' if not expected else 'EXPECTED_FAIL_CLOSED')
    return dict(status='PASS' if classification=='EXPECTED_FAIL_CLOSED' else 'FAIL',
        classification=classification,FAULT_INJECTION_VALID=injection,
        CORRELATION_REJECTED=e.get('correlation_rejected',False),
        WORKER_EXIT_DETECTED=e.get('worker_exit_detected',False),
        CLEANUP_NOT_VERIFIED=not cleanup,errors=errors,reason=e.get('reason'),
        steps=sum(counts.values()),consumes=sum(consumes.values()),actual_dds='NOT_RUN',vehicle_apply=0)
