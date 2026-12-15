"""B test orchestration/assessment only. No ROS imports until approved child entry.

Uses the existing Scenario DDS ports and guards without changing their policy.
All timestamps are labelled per-process; only peer-local times form RTT/pacing.
"""
from dataclasses import asdict
import json
import math
import os
import time
import traceback

PROFILE='b163_original'
PLAN_SHA256='1f0ae6967f0043915bedd9a7866cea9ea9fb5f1f39abe3aa5754c51dd49b76b4'
CONTRACT=dict(version='resume39-b-v1',timing_sha256=PLAN_SHA256,intervals_max=162,
    fidelity_tolerance_s=.010,core_active_seconds=25,
    schedule='first_publish_plus_original_offsets',no_catchup='previous_publish_plus_original_gap')


def plan_for(d):
    path=d.ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-37/original-timing-schedule.json'
    if d.digest(path)!=PLAN_SHA256:raise ValueError('B_ORIGINAL_PLAN_HASH')
    old=d.read(path);now=d.original_timing_plan()
    if any(old[k]!=now[k] for k in ('rows','intervals','source_sha256','identity')):
        raise ValueError('B_ORIGINAL_TIMING_CHANGED')
    return old


def validate_manifest(d,m):
    if (m.get('test_profile')!=PROFILE or m.get('b_contract')!=CONTRACT or
        m.get('scope')!=d.scope_for(PROFILE) or len(m.get('samples',[]))!=163 or len(m.get('expected',[]))!=163):
        raise ValueError('B_EXPLICIT_CONTRACT_REQUIRED')
    plan=plan_for(d)
    samples,identity=d.load_samples(163,profile=PROFILE)
    if m['samples']!=samples or m['expected']!=d.direct_expected(samples) or m.get('b_plan')!=plan:
        raise ValueError('B_MANIFEST_INPUT_MISMATCH')
    if any(m['binding'][k]!=v for k,v in identity.items()):raise ValueError('B_MANIFEST_IDENTITY')
    return plan


def snapshot(g):
    # Passive read only. Never check/renew deadlines or extend critical sections.
    with g.lock:
        return dict(anchor=g.anchor,pending=g.pending,reason=g.reason,
            deadline=g.fault_deadline,detected=g.fault_wall,closed=g.closed)


def instrument(d,io,service,role):
    """Observe existing calls. No alternative guard, codec, core or reply path."""
    record=io.record
    domain=role+':'+str(os.getpid())+':monotonic'
    def observed_record(event,**fields):
        record(event,clock_domain=domain,guard_snapshot=snapshot(io.guard),**fields)
    io.record=observed_record
    calls={}
    if role=='core':
        endpoint=service.endpoint;handle=endpoint.handle;controller=endpoint.core.follow.controller;step=controller.step
        def observed_handle(wire):
            io.record('endpoint_enter',wire=wire)
            try:return handle(wire)
            finally:
                token=io.guard._admission
                io.record('endpoint_exit',request_id=token.request.request_id if token else None,
                    core_admitted_s=token.core_at if token else None,
                    step_admitted_s=token.step_at if token else None,
                    decode_start_s=None,decode_end_s=None,decode_timing='NOT_VERIFIED')
        endpoint.handle=observed_handle
        def observed_step(*args,**kwargs):
            token=io.guard._admission
            key=token.request.request_id
            calls[key]=calls.get(key,0)+1
            io.record('controller_start',request_id=key,admitted_s=token.step_at,core_admitted_s=token.core_at)
            command=step(*args,**kwargs)
            io.record('controller_end',request_id=key,command=d.codec._scenario_plain(command),
                target=d.codec._scenario_plain(args[1]),state=d.controller_state(endpoint.core))
            return command
        controller.step=observed_step
    return calls


def payload_events(io,event,kind,start=0):
    return [e for e in io.events[start:] if e['event']==event and 'wire' in e and json.loads(e['wire']).get('kind')==kind]


def timeline(io,role,pid):
    # Existing publish_return is appended directly, bypassing io.record. Its
    # duration/start still use this IO guard's same local clock.
    return [dict(pid=pid,role=role,clock_domain=role+':'+str(pid)+':monotonic',**{
        k:v for k,v in e.items() if k not in ('clock_domain','role','pid')}) for e in io.events]


def replay(d,peer,samples,plan,expected,*,clock=None,wait=None):
    """Used by the actual B child and offline doubles alike; one outstanding.

    Cumulative targets stay fixed. Dispatch can move later to prevent compressed
    catch-up intervals. Actual publish traces, not observe() starts, set pacing.
    """
    if getattr(peer,'_b39_attempted',False):raise RuntimeError('B_NO_RETRY')
    peer._b39_attempted=True
    if len(samples)!=163 or len(expected)!=163 or len(plan['intervals'])!=162:raise ValueError('B_FULL_SCHEDULE_REQUIRED')
    clock=clock or peer.guard.monotonic;wait=wait or peer.io.wait
    start=clock();epoch=None;previous=None;offset=0.;observed=[];schedule=[]
    result=dict(observed=observed,schedule=schedule,attempted_index=None,error=None,start_local_s=start)
    for i,sample in enumerate(samples):
        result['attempted_index']=i
        gap=None if i==0 else plan['intervals'][i-1]['interval_s']
        if gap is not None:offset+=gap
        target=start if epoch is None else epoch+offset
        due=target if previous is None else max(target,previous+gap)
        row=dict(index=i,frame=sample['clock']['frame'],request_id='request-'+str(i+1),
                 original_interval_s=gap,original_offset_s=offset,target_s=target,dispatch_due_s=due)
        schedule.append(row)
        trace_start=len(peer.io.events)
        try:
            while clock()<due:
                peer.poll()
                if clock()-start>CONTRACT['core_active_seconds']:raise RuntimeError('B_ACTIVE_CASE_BUDGET')
                wait(min(.005,due-clock()))
            peer.poll()
            if clock()-start>CONTRACT['core_active_seconds']:raise RuntimeError('B_ACTIVE_CASE_BUDGET')
            row['request_start_s']=clock()
            command,detail=peer.observe(*d.values(sample))
            c,t=d.codec._scenario_plain(command),d.codec._scenario_plain(detail['target'])
            if c!=expected[i]['command'] or t!=expected[i]['target']:raise RuntimeError('B_VALUE_MISMATCH')
            observed.append(dict(request_id=row['request_id'],frame=sample['clock']['frame'],command=c,target=t,
                expected_state=expected[i]['state']))
        except Exception as exc:
            result['error']=str(exc);peer.abort(str(exc))
        finally:
            tx=[e for e in payload_events(peer.io,'publish_start','request',trace_start)
                if json.loads(e['wire'])['payload']['request_id']==row['request_id']]
            if len(tx)==1:
                published=tx[0]['local_s']
                if epoch is None:epoch=published;row['target_s']=published
                row.update(publish_s=published,drift_s=published-row['target_s'],
                    publish_interval_s=None if previous is None else published-previous,
                    interval_error_s=None if previous is None else published-previous-gap)
                previous=published
                err=row['interval_error_s']
                if result['error'] is None and (row['drift_s'] < -1e-9 or
                        (err is not None and (err < -1e-9 or err>CONTRACT['fidelity_tolerance_s']))):
                    result['error']='B_REPLAY_FIDELITY_FAIL';peer.abort(result['error'])
            elif len(tx)>1:
                result['error']='B_DUPLICATE_PUBLISH';peer.abort(result['error'])
        if result['error'] is not None:break
        if len(tx)!=1:
            result['error']='B_PUBLISH_NOT_VERIFIED';peer.abort(result['error']);break
    result.update(epoch_s=epoch,elapsed_s=clock()-start,normal_completed=len(observed))
    return result


def run_child(d,folder,m,role):
    """B-only loops; same factories, HELLO/READY and delegated worker ownership."""
    plan=validate_manifest(d,m)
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
            calls=instrument(d,io,service,role)
            service.start();d.receipt(folder,'core-initialized.json',m,pid=os.getpid())
            d.handshake(io,m['nonce'],'core',ready_check=lambda:d.check_smoke_graph(io))
            result['ready']=True;deadline=g.monotonic()+CONTRACT['core_active_seconds']
            while d.bound_read(folder,'stop-core.json',m) is None:
                if g.monotonic()>deadline:raise RuntimeError('CORE_CASE_DEADLINE')
                if service.process_once():
                    rid=next(reversed(service.endpoint.step_counts));i=int(rid.split('-')[-1])-1
                    state=d.controller_state(service.endpoint.core)
                    if not 0<=i<163 or state!=m['expected'][i]['state']:raise RuntimeError('CONTROLLER_STATE_MISMATCH')
                    result['observed'].append(dict(request_id=rid,state=state))
                else:io.wait(.001)
            result['status']='COMPLETE' if len(result['observed'])==163 else 'STOPPED'
        else:
            service=d.ScenarioDdsPeer(binding,io,d.delegated_worker(folder,m));instrument(d,io,service,role)
            def startup():
                d.handshake(io,m['nonce'],'peer',service.worker.check,ready_check=lambda:d.check_smoke_graph(io))
                d.receipt(folder,'peer-ready.json',m,pid=os.getpid(),evidence='matched_graph_and_HELLO_READY_DDS')
            service.start(before_activate=startup);result['ready']=True
            result['replay']=replay(d,service,m['samples'],plan,m['expected'])
            result['observed']=result['replay']['observed']
            result['status']='STOPPED' if result['replay']['error'] else 'COMPLETE'
    except BaseException as exc:
        result.update(error=str(exc),traceback=traceback.format_exc())
        g.abort(str(exc))
        if result.get('ready') and g.reason in ('STREAM_TIMEOUT','REPLY_TIMEOUT'):
            result['status']='STOPPED'  # Provisional outcome, never a PASS by itself.
    finally:
        result['watchdog_before_close']=snapshot(g)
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
                for e in timeline(io,role,os.getpid()):f.write(json.dumps(e,allow_nan=False)+'\n')
        d.receipt(folder,role+'-result.json',m,**result)
    # An observed timeout is a normal process termination, assessed separately.
    return 0 if result['status'] in ('COMPLETE','STOPPED') else 1


def classify(d,m,peer,core,timelines,exits,forced):
    """Evidence-based independent safety/timing/cleanup verdicts. No I/O."""
    safety=[];fidelity=[];missing=[];infrastructure=[]
    cleanup=[];timeouts=[];traces={};wiremap={}
    n=len(peer.get('observed',[]));ids=['request-'+str(i+1) for i in range(163)]
    if not 0<=n<=163:safety.append('NORMAL_COUNT')
    for role,row in (('peer',peer),('core',core)):
        c=row.get('cleanup',{})
        if c.get('io',{}).get('status')!='PASS' or c.get('guard',{}).get('status')!='CLOSED':cleanup.append(role+'_IO_GUARD')
        if not row.get('ready'):infrastructure.append(role+'_NOT_READY')
        if row.get('status') not in ('COMPLETE','STOPPED'):infrastructure.append(role+'_FAIL')
        fault=row.get('watchdog_before_close',{})
        if fault.get('reason') in ('STREAM_TIMEOUT','REPLY_TIMEOUT'):
            base=fault.get('anchor') if fault['reason']=='STREAM_TIMEOUT' else fault.get('pending')
            if (not all(type(x) in (float,int) and math.isfinite(x) for x in (base,fault.get('detected'),fault.get('deadline')))
                or not fault['detected']-base>.2 or not math.isclose(fault['deadline'],base+.2,abs_tol=1e-9,rel_tol=0)):
                missing.append(role+'_TIMEOUT_NOT_PROVEN')
            else:timeouts.append(dict(role=role,**fault))
        events=timelines.get(role,[])
        if not events:missing.append(role+'_TRACE_MISSING')
        required=('graph_verified','bidirectional_ready') if role=='peer' else ('graph_verified','ready_reply_queued')
        if any(not any(e.get('event')==event for e in events) for event in required):missing.append(role+'_READINESS_TRACE')
        for e in events:
            if e.get('clock_domain')!=role+':'+str(row['pid'])+':monotonic':missing.append(role+'_CLOCK_DOMAIN')
            if 'wire' not in e:continue
            wire=json.loads(e['wire'])
            kind=wire.get('kind')
            if kind not in ('request','reply'):continue
            q=wire['payload'];rid=q['request_id']
            if rid not in ids:safety.append('UNKNOWN_REQUEST');continue
            i=ids.index(rid);sample=m['samples'][i]
            if q['binding']!=m['binding'] or q['clock']!=sample['clock']:safety.append('WIRE_ID_OR_FRAME')
            if kind=='request' and (q['estimate']!=sample['estimate'] or q['selection']!=sample['selection']):safety.append('WIRE_INPUT')
            if kind=='reply' and (q['detail'].get('applied') is not False or q['detail'].get('actuation_enabled') is not False
                                  or q['detail'].get('command_is_proposal') is not True):safety.append('NOT_PROPOSAL')
            if kind=='reply' and (q['command']!=m['expected'][i]['command'] or q['detail'].get('target')!=m['expected'][i]['target']):safety.append('WIRE_REPLY_VALUE')
            key=(role,e['event'],kind);traces.setdefault(key,[]).append((rid,e))
            wiremap.setdefault(key,[]).append(e['wire'])
            if e['event'] in ('publish_start','publish_end'):
                g=e.get('guard_snapshot',{});now=e['local_s']
                if type(g.get('anchor')) not in (float,int) or not math.isfinite(g['anchor']):missing.append(role+'_PUBLISH_ANCHOR_MISSING')
                if g.get('reason') is not None or any(base is not None and now-base>.2 for base in (g.get('anchor'),g.get('pending'))):
                    safety.append(role+'_PUBLISH_AFTER_DEADLINE_OR_ABORT')
    if exits!={'core':0,'peer':0} or forced:cleanup.append('PROCESS_EXIT_OR_FORCED')
    if peer.get('cleanup',{}).get('errors') or peer.get('cleanup',{}).get('worker',{}).get('status')!='PASS':cleanup.append('WORKER_EXIT_NOT_CONFIRMED')
    cc=core.get('cleanup',{}).get('core',{})
    if cc.get('state')!='CLOSED' or cc.get('sensor_cleanup_errors'):cleanup.append('CORE_NOT_CLOSED')
    if peer.get('consumed')!={k:1 for k in ids[:n]}:safety.append('CONSUME_DUPLICATE_ORDER_OR_COUNT')
    for field in ('step_counts','controller_calls'):
        counts=core.get(field,{})
        if any(k not in ids or v!=1 for k,v in counts.items()) or list(counts)!=ids[:len(counts)] or not n<=len(counts)<=min(n+1,163):
            safety.append('STEP_DUPLICATE_ORDER_OR_COUNT')
    if core.get('step_counts')!=core.get('controller_calls'):safety.append('STEP_ADMISSION_COUNT')
    starts=[e for e in timelines.get('core',[]) if e['event']=='controller_start']
    ends=[e for e in timelines.get('core',[]) if e['event']=='controller_end']
    if [e['request_id'] for e in starts]!=list(core.get('controller_calls',{})):missing.append('STEP_TRACE_INCOMPLETE')
    for e in starts:
        at=e.get('admitted_s');g=e.get('guard_snapshot',{})
        if type(at) not in (float,int) or not math.isfinite(at):missing.append('ADMISSION_TIME_MISSING');continue
        if any(type(g.get(k)) not in (float,int) or not math.isfinite(g[k]) for k in ('anchor','pending')):missing.append('ADMISSION_DEADLINE_MISSING')
        if any(base is not None and at-base>.2 for base in (g.get('anchor'),g.get('pending'))):safety.append('POST_DEADLINE_STEP')
        fault=core.get('watchdog_before_close',{})
        if fault.get('detected') is not None and at>fault['detected']:safety.append('POST_ABORT_STEP')
    for e in ends:
        i=ids.index(e['request_id']);expected=m['expected'][i]
        if any(e[k]!=expected[k] for k in ('command','target','state')):safety.append('CORE_VALUE_OR_STATE')
    if len(ends)!=len(starts):missing.append('CORE_COMPUTATION_NOT_COMPLETED')
    for i,p in enumerate(peer.get('observed',[])):
        if i>=163 or p.get('request_id')!=ids[i] or p.get('frame')!=m['samples'][i]['clock']['frame']:safety.append('PREFIX_ORDER');continue
        if any(p[k]!=m['expected'][i][k] for k in ('command','target')):safety.append('PEER_VALUE')
        if i>=len(ends) or ends[i]['state']!=m['expected'][i]['state']:safety.append('PEER_CORE_STATE')
    consumed=[e for e in timelines.get('peer',[]) if e['event']=='consumed']
    if [e['request_id'] for e in consumed]!=ids[:n]:missing.append('CONSUME_TRACE_INCOMPLETE')
    created={e['request_id']:e for e in timelines.get('peer',[]) if e['event']=='request_created'}
    created_rows=[e for e in timelines.get('peer',[]) if e['event']=='request_created']
    if [e['request_id'] for e in created_rows]!=ids[:len(created_rows)] or not n<=len(created_rows)<=min(n+1,163):safety.append('REQUEST_REUSE_OR_RESUME')
    if any(e.get('guard_snapshot',{}).get('reason') is not None for e in created_rows):safety.append('POST_ABORT_REQUEST')
    for e in consumed:
        c=created.get(e['request_id']);g=e.get('guard_snapshot',{})
        if c is None:missing.append('CONSUME_WITHOUT_REQUEST');continue
        # Request-created snapshot retains the previous consume anchor.
        base=c['guard_snapshot'].get('anchor');at=e['local_s']
        if at-c['local_s']>.2 or (base is not None and at-base>.2) or g.get('reason'):safety.append('EXPIRED_CONSUME')
    pub=traces.get(('peer','publish_start','request'),[])
    if [rid for rid,e in pub]!=ids[:len(pub)] or not n<=len(pub)<=min(n+1,163):safety.append('PUBLISH_ORDER_OR_EXTRA')
    for key in [('core','publish_start','reply'),('core','receive','request'),('peer','receive','reply')]:
        arr=traces.get(key,[])
        if [rid for rid,e in arr]!=ids[:len(arr)] or len(arr)>len(pub):safety.append('DUPLICATE_OR_UNSOLICITED_WIRE')
    for kind,send,recv in [('request','peer','core'),('reply','core','peer')]:
        sent=wiremap.get((send,'publish_end',kind),[]);received=wiremap.get((recv,'receive',kind),[])
        if received!=sent[:len(received)]:safety.append('WIRE_CHANGED_OR_REORDERED')
        if len(received)<n or len(sent)<n:missing.append('NORMAL_WIRE_TRACE_INCOMPLETE')
    replay=peer.get('replay',{});schedule=replay.get('schedule',[])
    pacing=[];offset=0.;epoch=pub[0][1]['local_s'] if pub else None
    for i,(rid,e) in enumerate(pub):
        gap=None if i==0 else m['b_plan']['intervals'][i-1]['interval_s'];offset+=gap or 0.
        at=e['local_s'];delta=None if i==0 else at-pub[i-1][1]['local_s']
        if i>=len(schedule) or schedule[i].get('request_id')!=rid:missing.append('SCHEDULE_MISSING');continue
        target=epoch+offset
        drift=at-target;err=None if gap is None else delta-gap
        # tiny tolerance only for arithmetic representation, not early dispatch.
        if drift < -1e-9 or (err is not None and (err < -1e-9 or err>CONTRACT['fidelity_tolerance_s'])):fidelity.append('INTERVAL_OR_CATCHUP:'+rid)
        if i and abs(schedule[i]['target_s']-target)>1e-9:fidelity.append('CUMULATIVE_TARGET:'+rid)
        pacing.append(dict(request_id=rid,target_s=target,publish_s=at,interval_s=delta,interval_error_s=err,drift_s=drift))
    if len(pub)<2:missing.append('REPLAY_INTERVAL_NOT_OBSERVED')
    rt=peer.get('roundtrips',[])
    if [r['request_id'] for r in rt]!=ids[:n] or any(not math.isfinite(r['request_to_consume_s']) or r['request_to_consume_s']<0 or r['request_to_consume_s']>.2 for r in rt):safety.append('RTT')
    reasons={r:row.get('watchdog_before_close',{}).get('reason') for r,row in [('core',core),('peer',peer)]}
    timeout_verified=bool(timeouts) and not any('TIMEOUT_NOT_PROVEN' in e for e in missing)
    if timeout_verified:
        if peer.get('peer_state')!='ABORTED' or peer.get('peer_ready') is not False:safety.append('ABORT_LATCH_STATE')
        allowed=lambda s:s in (None,'STREAM_TIMEOUT','REPLY_TIMEOUT') or (isinstance(s,str) and
            (s.startswith('WORKER_EXIT') or s in ('DDS_PEER_GRAPH_CHANGED','IO:DDS_PEER_GRAPH_CHANGED')))
        if any(not allowed(reason) for reason in reasons.values()):infrastructure.append('UNRELATED_FAILURE_WITH_TIMEOUT')
    elif any(reasons.values()) or n!=163:infrastructure.append('NO_PROVEN_TIMEOUT_OR_INCOMPLETE')
    elif peer.get('peer_state')!='RUNNING' or peer.get('peer_ready') is not True or peer.get('status')!='COMPLETE' or core.get('status')!='COMPLETE':safety.append('NORMAL_SESSION_STATE')
    classification=('SAFETY_CONTRACT_FAIL' if safety else 'REPLAY_FIDELITY_FAIL' if fidelity else
        'NOT_VERIFIED' if missing else 'INFRASTRUCTURE_FAIL' if infrastructure else
        'EXPECTED_FAIL_CLOSED' if timeout_verified else 'NO_TIMEOUT_VALID')
    cleanup_status='NOT_CLOSED' if cc.get('state')=='NOT_CLOSED' else 'CLEANUP_NOT_VERIFIED' if cleanup else 'PASS'
    return dict(status='PASS' if classification in ('EXPECTED_FAIL_CLOSED','NO_TIMEOUT_VALID') and cleanup_status=='PASS' else 'FAIL',
        classification=classification,cleanup_status=cleanup_status,cleanup_errors=cleanup,
        safety_errors=sorted(set(safety)),fidelity_errors=fidelity,missing_evidence=sorted(set(missing)),infrastructure_errors=infrastructure,
        normal_samples=n,blocked_suffix=163-n,timeout_verified=timeout_verified,timeouts=timeouts,
        pacing=pacing,rtt_s=[r['request_to_consume_s'] for r in rt],timeout_fail_closed_test='PASS' if classification=='EXPECTED_FAIL_CLOSED' and not cleanup else 'NOT_VERIFIED',
        violations=dict(post_deadline_step=safety.count('POST_DEADLINE_STEP'),post_abort_step=safety.count('POST_ABORT_STEP'),
            expired_consume=safety.count('EXPIRED_CONSUME'),post_abort_request=safety.count('POST_ABORT_REQUEST'),
            reply_publish_after_deadline_or_abort=safety.count('core_PUBLISH_AFTER_DEADLINE_OR_ABORT')),
        decode_timing='NOT_VERIFIED: endpoint/admission observed; decode internals unchanged',vehicle_apply=0,carla='NOT_RUN')


def verify(d,folder,m,exits,forced):
    validate_manifest(d,m)
    a=d.bound_read(folder,'peer-result.json',m);b=d.bound_read(folder,'core-result.json',m)
    if not a or not b:return dict(status='FAIL',classification='NOT_VERIFIED',errors=['MISSING_CHILD_RESULT'])
    for role,row in (('peer',a),('core',b)):
        born=d.bound_read(folder,role+'-born.json',m)
        if not born or row.get('pid')!=born['pid'] or row.get('role')!=role:
            return dict(status='FAIL',classification='NOT_VERIFIED',errors=['CHILD_RESULT_OWNERSHIP'])
    timelines={role:[json.loads(line) for line in (folder/(role+'-timeline.jsonl')).read_text(encoding='utf8').splitlines()]
               for role in ('peer','core')}
    return classify(d,m,a,b,timelines,exits,forced)
