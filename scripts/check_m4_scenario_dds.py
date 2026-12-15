"""One approved, CARLA-free Scenario DDS smoke. Default invocation never launches.

The non-ROS parent owns exactly two Popen children. Peer has only a delegated
core stop/status lease; it never creates or signals another OS process. Records
are exclusive to a new session. This is not the CARLA ScenarioSession backend.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
import uuid

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
sys.path.insert(0,str(ROOT/'scripts'))
import m4_scenario_b as b_test
import m4_scenario_c as c_test
import m4_dds_startup as startup
import m4_phase_dds_suite as phase_test
from autonomy import ros2_contract as codec
from autonomy.adapters.scenario_bridge import load_stationary_lead_bridge
from autonomy.adapters.scenario_backend import WATCHDOG_S
from autonomy.adapters.scenario_dds import ScenarioDdsPeer, SteadyGuard
from autonomy.adapters.scenario_ros2_node import create_scenario_io, load_scenario_dds_core
from autonomy.adapters.scenario_worker import OwnedScenarioWorker, WorkerHandle
from autonomy.sensor_contract import EgoEstimate, SimulationClock
from autonomy.m3_sensor_lead import LeadSelection

SCOPE=dict(wsl_new_start_max=1,ros_children=2,sessions=1,samples_max=10,
           case_seconds=40,retries=0,carla=0,uac=0,install=0,system_changes=0)
RAW=ROOT/'results/m4/m4sr-20261014-town02-clearnoon-follow-28'
SPEED=10/3.6
B_PROFILE = 'b163_original'
B_BLOCKER = 'B_EXPLICIT_CONTRACT_REQUIRED'
B_FIDELITY_TOLERANCE_S = .010  # Predeclared characterization, never a watchdog extension.


def scope_for(profile='smoke10'):
    if profile==phase_test.c7.PROFILE:return dict(phase_test.auth.C7_SCOPE)
    if profile==phase_test.replay.PROFILE:return dict(phase_test.auth.REPLAY_SCOPE)
    if profile==phase_test.PROFILE:return dict(phase_test.auth.SCOPE)
    if profile==c_test.batch.PROFILE:return dict(c_test.batch.SCOPE)
    if profile==c_test.PROFILE:return dict(c_test.SCOPE)
    if profile not in ('smoke10','a163',B_PROFILE):raise ValueError('UNKNOWN_DDS_TEST_PROFILE')
    return {**SCOPE,'samples_max':10 if profile=='smoke10' else 163,
            **({'intervals_max':162} if profile==B_PROFILE else {})}


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf8'))
def write_new(path,value):
    # Temporary file avoids readers observing a partially written receipt.
    path=Path(path)
    if path.exists():raise FileExistsError(path)
    tmp=path.with_name(path.name+'.writing')
    with tmp.open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,allow_nan=False,indent=2)
    if path.exists():raise FileExistsError(path)
    tmp.rename(path)


def source_manifest():
    paths=[Path(__file__).resolve(),ROOT/'scripts/m4_phase_c7.py',ROOT/'scripts/m4_phase_replay.py',ROOT/'scripts/m4_phase_dds_suite.py',ROOT/'scripts/m4_phase_test_world.py',ROOT/'tests/test_scenario_actuation.py',ROOT/'scripts/m4_scenario_b.py',ROOT/'scripts/m4_scenario_c.py',ROOT/'scripts/m4_scenario_c_batch.py',ROOT/'scripts/m4_dds_startup.py',*sorted((ROOT/'src/autonomy').rglob('*.py')),
           *[ROOT/'scripts'/n for n in ('m4_dds_entry.ps1','invoke_m4_scenario_dds.ps1','m4_scenario_dds_bootstrap.bash','run_m4_scenario_dds_environment.py')],
           ROOT/'config/scenarios/m4_town02_stationary_lead.json',ROOT/'config/m1_route.json',ROOT/'config/m2_entry_gates_v1.json',
           ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-26/hold_session.py',
           ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-33/phase2_probe.py',
           ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-37/original-timing-schedule.json',
           RAW/'sensors/commands.jsonl',RAW/'sensors/front-observations.jsonl',
           RAW/'world-before-full-identity.json']
    return {str(p.relative_to(ROOT)).replace('\\','/'):digest(p) for p in paths}


def load_samples(count=10,*,profile='smoke10'):
    limit=scope_for(profile)['samples_max']
    if type(count) is not int or not 1<=count<=limit or (profile in ('a163',B_PROFILE) and count!=163) or (profile==c_test.PROFILE and count!=3):
        raise ValueError('SMOKE_SAMPLE_BUDGET')
    selections={}
    for line in (RAW/'sensors/front-observations.jsonl').read_text(encoding='utf8').splitlines():
        s=json.loads(line)['producer'].get('selection')
        if s is not None:
            stamp=s['observation']['stamp'];key=(stamp['frame'],stamp['timestamp_s'])
            if key in selections:raise ValueError('DUPLICATE_STORED_SELECTION')
            selections[key]=s
    rows=[r for r in map(json.loads,(RAW/'sensors/commands.jsonl').read_text(encoding='utf8').splitlines())
          if r.get('detail',{}).get('state')=='RUNNING']
    if len(rows)!=163:raise ValueError('RESUME28_NORMAL_COUNT_CHANGED')
    samples=[]
    for r in rows[:count]:
        d=r['detail'];stamp=d['observation']['stamp']
        if selections[(stamp['frame'],stamp['timestamp_s'])]['observation']!=d['observation']:
            raise ValueError('STORED_LEAD_EVIDENCE_MISMATCH')
        samples.append(dict(clock=r['clock'],estimate=d['ego_estimate'],
            selection=selections[(stamp['frame'],stamp['timestamp_s'])],
            command=r['command'],target=d['target'],ego_id=r['ego_id']))
    for a,b in zip(samples,samples[1:]):
        if (b['clock']['frame']!=a['clock']['frame']+1 or not math.isclose(
                b['clock']['timestamp_s']-a['clock']['timestamp_s'],.05,rel_tol=0,abs_tol=1e-7)):
            raise ValueError('NONCONTIGUOUS_SAMPLES')
    files={n:digest(ROOT/n) for n in ('config/scenarios/m4_town02_stationary_lead.json','config/m1_route.json')}
    fp=hashlib.sha256(json.dumps(dict(files=files,requested_speed_mps=SPEED),
        sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    identity=dict(world_id=read(RAW/'world-before-full-identity.json')['world_id'],
                  ego_id=samples[0]['ego_id'],core_config_sha256=fp)
    if any(s['ego_id']!=identity['ego_id'] for s in samples):raise ValueError('EGO_CHANGED')
    return samples,identity


def values(s):
    return (codec._scenario_value(s['estimate'],EgoEstimate,wire=True),
            codec._scenario_value(s['selection'],LeadSelection,wire=True),
            codec._scenario_value(s['clock'],SimulationClock,wire=True))


def controller_state(core):
    return codec._scenario_plain({k:v for k,v in vars(core.follow.controller).items() if k!='step'})


def direct_expected(samples):
    core=load_stationary_lead_bridge(ROOT,requested_speed_mps=SPEED);core.start();out=[]
    try:
        for s in samples:
            command,detail=core.observe(*values(s))
            c,t=codec._scenario_plain(command),codec._scenario_plain(detail['target'])
            if c!=s['command'] or t!=s['target']:raise ValueError('STORED_DIRECT_MISMATCH')
            out.append(dict(command=c,target=t,state=controller_state(core)))
        return out
    finally:core.close()


def original_timing_plan():
    """Recover all 162 historical lead-validation intervals; no imputation.

    This is neither sensor production timing nor DDS latency. Retain exact
    commands/front-record line locations and hashes, including stride reuse.
    """
    samples,identity=load_samples(163,profile=B_PROFILE)
    paths={n:RAW/'sensors'/n for n in ('commands.jsonl','front-observations.jsonl')}
    def indexed(path):
        return [(i,json.loads(line),hashlib.sha256(line.encode('utf8')).hexdigest())
                for i,line in enumerate(path.read_text(encoding='utf8').splitlines(),1)]
    front={}
    for line,row,h in indexed(paths['front-observations.jsonl']):
        sel=row['producer'].get('selection')
        if sel is not None:
            stamp=sel['observation']['stamp'];key=(stamp['frame'],stamp['timestamp_s'])
            if key in front:raise ValueError('TIMING_DUPLICATE_SELECTION')
            front[key]=(line,row,h)
    normal=[v for v in indexed(paths['commands.jsonl']) if v[1].get('detail',{}).get('state')=='RUNNING']
    if len(normal)!=163:raise ValueError('TIMING_INPUT_COUNT')
    rows=[]
    for index,((line,row,h),sample) in enumerate(zip(normal,samples)):
        stamp=row['detail']['observation_validation_started_monotonic_s']
        if type(stamp) not in (float,int) or not math.isfinite(stamp) or stamp<0:
            raise ValueError('TIMING_MISSING_OR_INVALID')
        if rows and stamp<=rows[-1]['lead_validation_start_s']:raise ValueError('TIMING_NOT_INCREASING')
        obs=sample['selection']['observation']['stamp'];fline,frow,fh=front[(obs['frame'],obs['timestamp_s'])]
        if frow['producer']['selection']!=sample['selection']:raise ValueError('TIMING_SELECTION_MISMATCH')
        rows.append(dict(index=index,request_ordinal=index+1,clock=sample['clock'],lead_validation_start_s=stamp,
            command_line=line,command_line_sha256=h,front_line=fline,front_line_sha256=fh,
            lead_stamp=obs,ego_origins=sample['estimate']['origins'],rgb_stamp=frow['rgb_stamp'],rgb_sha256=frow['rgb_sha256']))
    gaps=[dict(gap_ordinal=i,from_index=i-1,to_index=i,from_frame=rows[i-1]['clock']['frame'],
        to_frame=rows[i]['clock']['frame'],from_simulation_s=rows[i-1]['clock']['timestamp_s'],
        to_simulation_s=rows[i]['clock']['timestamp_s'],interval_s=rows[i]['lead_validation_start_s']-rows[i-1]['lead_validation_start_s'],
        command_lines=[rows[i-1]['command_line'],rows[i]['command_line']],front_lines=[rows[i-1]['front_line'],rows[i]['front_line']]) for i in range(1,163)]
    exceeded=[g for g in gaps if g['interval_s']>WATCHDOG_S]
    return dict(profile=B_PROFILE,status='OFFLINE_PLAN',execution_ready=False,blocker=B_BLOCKER,
        identity=identity,source='detail.observation_validation_started_monotonic_s',unit='seconds, original process monotonic',
        source_sha256={p.relative_to(ROOT).as_posix():digest(p) for p in paths.values()},rows=rows,intervals=gaps,
        first_over_02=exceeded[0] if exceeded else None,over_02=exceeded,interval_sum_s=sum(g['interval_s'] for g in gaps),
        max_interval_s=max(g['interval_s'] for g in gaps),case_seconds=40,core_active_limit_s=20,
        fidelity_tolerance_s=B_FIDELITY_TOLERANCE_S,actual_dds='NOT_RUN')


def replay_b_offline(peer,samples,plan,expected,*,clock,wait,core_state):
    """One-run B pacing preparation using the existing peer and explicit doubles.

    Not an actual B launcher: the confirmed ingress race blocks real dispatch.
    Next due is previous actual publish-start + original interval. Encoding and
    scheduling lateness are measured, not subtracted or hidden by catch-up.
    Caller owns start/close; no process creation, restart or vehicle command.
    """
    if getattr(peer,'offline_only',False) is not True:raise RuntimeError(B_BLOCKER)
    if getattr(peer,'_b_replay_attempted',False):raise RuntimeError('B_NO_RETRY')
    peer._b_replay_attempted=True
    if plan['profile']!=B_PROFILE or len(samples)!=163 or len(expected)!=163 or len(plan['intervals'])!=162:
        raise ValueError('B_FULL_SCHEDULE_REQUIRED')
    emitted=[];start=clock();previous_publish=None;reason=None;attempted=None
    try:
        for i,sample in enumerate(samples):
            attempted=i
            gap=None if i==0 else plan['intervals'][i-1]['interval_s']
            due=start if gap is None else previous_publish+gap
            # Poll is additional fail-closed checking, not a replacement monitor.
            while clock()<due:
                peer.poll()
                if clock()-start>40:raise RuntimeError('B_CASE_BUDGET')
                wait(min(.005,due-clock()))
            peer.poll()
            if clock()-start>40:raise RuntimeError('B_CASE_BUDGET')
            command,detail=peer.observe(*values(sample))
            c,t=codec._scenario_plain(command),codec._scenario_plain(detail['target'])
            if c!=expected[i]['command'] or t!=expected[i]['target'] or core_state()!=expected[i]['state']:
                raise RuntimeError('B_VALUE_OR_STATE_MISMATCH')
            rid='request-'+str(i+1)
            tx=[e for e in peer.io.events if e['event']=='publish_start' and 'wire' in e
                and json.loads(e['wire']).get('kind')=='request' and json.loads(e['wire'])['payload']['request_id']==rid]
            if len(tx)!=1:raise RuntimeError('B_PUBLISH_TRACE_INCOMPLETE')
            published=tx[0]['local_s'];interval=None if previous_publish is None else published-previous_publish
            emitted.append(dict(index=i,frame=sample['clock']['frame'],request_id=rid,target_interval_s=gap,
                due_s=due,publish_s=published,actual_publish_interval_s=interval,
                interval_error_s=None if gap is None else interval-gap,consume_s=clock(),state_equal=True))
            previous_publish=published
    except Exception as exc:
        reason=str(exc);peer.abort(reason)
    errors=[abs(v['interval_error_s']) for v in emitted if v['interval_error_s'] is not None]
    replies=[e for e in peer.io.events if e['event']=='receive' and 'wire' in e and json.loads(e['wire']).get('kind')=='reply']
    return dict(kind='EXPLICIT_OFFLINE_TRANSPORT',normal_completed=len(emitted),attempted_index=attempted,
        reason=reason,emitted=emitted,deadline=peer.guard.fault_deadline,detected_s=peer.guard.fault_wall,
        last_reply_callback_s=replies[-1]['callback_s'] if replies else None,last_valid_consume_s=peer.tracker.anchor,
        detection_lateness_s=None if peer.guard.fault_deadline is None or peer.guard.fault_wall is None else peer.guard.fault_wall-peer.guard.fault_deadline,
        state=peer.state,ready=peer.ready,elapsed_s=clock()-start,
        fidelity='NOT_EVALUATED' if not errors else 'PASS' if all(e<=B_FIDELITY_TOLERANCE_S for e in errors) else 'FAIL',
        fidelity_tolerance_s=B_FIDELITY_TOLERANCE_S,actual_dds='NOT_RUN')


def probe(binding,nonce,kind):
    return json.dumps(dict(schema='scenario.smoke.readiness.v1',binding=asdict(binding),
                           nonce=nonce,kind=kind),sort_keys=True,separators=(',',':'))


def handshake(io,nonce,role,check=lambda:None,limit_s=8.,ready_check=lambda:None):
    return startup.handshake(io,nonce,role,probe,check,limit_s,ready_check)


def receipt(folder,name,manifest,**fields):
    write_new(folder/name,dict(binding=manifest['binding'],owner=manifest['owner'],**fields))


def bound_read(folder,name,manifest):
    p=folder/name
    if not p.exists():return None
    d=read(p)
    if d.get('binding')!=manifest['binding'] or d.get('owner')!=manifest['owner']:
        raise RuntimeError('FOREIGN_RECEIPT:'+name)
    return d


def delegated_worker(folder,m):
    """Parent-created worker lease; peer can request graceful stop, never kill PID."""
    def poll():
        value=bound_read(folder,'core-exit.json',m)
        return None if value is None else value['exit_code']
    def stop():
        if not (folder/'stop-core.json').exists():receipt(folder,'stop-core.json',m,requester_pid=os.getpid())
    def wait(seconds):
        deadline=time.monotonic()+seconds
        while time.monotonic()<deadline:
            code=poll()
            if code is not None:return code
            time.sleep(.005)
        raise TimeoutError('PARENT_CORE_EXIT_RECEIPT_TIMEOUT')
    def factory(session,worker,token):
        deadline=time.monotonic()+8.
        while bound_read(folder,'core-initialized.json',m) is None:
            if poll() is not None:raise RuntimeError('CORE_EXIT_BEFORE_READY')
            if time.monotonic()>deadline:raise RuntimeError('CORE_INITIALIZATION_TIMEOUT')
            time.sleep(.005)
        initialized=bound_read(folder,'core-initialized.json',m)
        born=bound_read(folder,'core-born.json',m)
        while born is None and time.monotonic()<deadline:
            time.sleep(.005);born=bound_read(folder,'core-born.json',m)
        if born is None or initialized['pid']!=born['pid']:raise RuntimeError('CORE_PID_MISMATCH')
        return WorkerHandle(session,worker,token,lambda:True,poll,stop,wait)
    return OwnedScenarioWorker(m['binding']['session_id'],'supervisor-owned-core',factory,close_timeout_s=3.)


def guard_result(guard):
    return dict(reason=guard.reason,detected_local_s=guard.fault_wall,
                deadline_local_s=guard.fault_deadline,
                detection_lateness_s=None if guard.fault_deadline is None or guard.fault_wall is None
                else guard.fault_wall-guard.fault_deadline)


def check_smoke_graph(io):
    return startup.graph(io)


def prepare_phase_child(folder,m,role,*,worker=None,monotonic=time.monotonic,_test_api=None,context=None,test_authority=None):
    """Selected child assembly and cleanup hooks, before actual ROS construction.

    No approval/receipt fabrication and no legacy fallback. The SR owner still
    must provide its real local PhaseContract World/actuation proofs.
    """
    from autonomy.adapters.scenario_phase import CONTRACT
    from autonomy.adapters.scenario_ros2_node import assemble_phase_child
    if m.get('time_contract')!=CONTRACT:raise ValueError('EXPLICIT_PHASE_SELECTION_REQUIRED')
    binding=codec.ScenarioBinding(**m['binding'])
    child=assemble_phase_child(ROOT,binding,role,requested_speed_mps=SPEED,
        monotonic=monotonic,worker=worker,_test_api=_test_api,context=context,test_authority=test_authority)
    child.result_path=folder/(role+'-phase-result.json')
    return child


def finalize_phase_child(child):
    """Exclusive child result, existing service ownership/cleanup, outside locks.

    Used by the offline child assembly tests; no transport or native execution
    is triggered by result collection. Never upgrades incomplete cleanup.
    """
    if hasattr(child,'final_result'):return child.final_result
    guard=guard_result(child.guard)
    cleanup=child.close()
    result=dict(time_contract=child.time_contract,actual_phase_dds=child.actual,
        binding=asdict(child.io.binding),role=child.io.role,watchdog_before_close=guard,
        phase_events=child.io.phase.events,cleanup=cleanup,
        steps=getattr(getattr(child.service,'endpoint',None),'step_counts',None),
        consumed=getattr(getattr(child.service,'tracker',None),'consumed',None))
    write_new(child.result_path,result)
    child.final_result=result
    return result


def run_child(folder,role,owner):
    m=read(folder/'manifest.json')
    if m.get('test_profile')==c_test.PROFILE:c_test.validate_actual(m)
    if m.get('test_profile')==B_PROFILE:
        try:b_test.validate_manifest(_driver(),m)
        except ValueError as exc:raise RuntimeError(str(exc)) from exc
    if owner!=m['owner'] or os.getppid()!=m['supervisor_pid']:raise RuntimeError('CHILD_OWNERSHIP_MISMATCH')
    if source_manifest()!=m['source_manifest']:raise RuntimeError('SOURCE_CHANGED')
    if m.get('test_profile') in (phase_test.PROFILE,phase_test.replay.PROFILE,phase_test.c7.PROFILE):return phase_test.run_child(_driver(),folder,m,role)
    if m.get('time_contract','legacy')!='legacy':
        # Explicitly selected factory is complete; actual activation remains gated.
        return prepare_phase_child(folder,m,role,
            worker=delegated_worker(folder,m) if role=='peer' else None)
    if m.get('test_profile')==c_test.PROFILE:return c_test.run_child(_driver(),folder,m,role)
    if m.get('test_profile')==B_PROFILE:return b_test.run_child(_driver(),folder,m,role)
    binding=codec.ScenarioBinding(**m['binding']);guard=SteadyGuard()
    io=None;service=None;context=None;observed=[];calls={}
    result=dict(role=role,pid=os.getpid(),status='FAIL')
    try:
        cwd=os.getcwd()
        result['working_directory']=dict(actual=cwd,expected=str(ROOT),matches=Path(cwd).resolve()==ROOT)
        if Path(cwd).resolve()!=ROOT:raise RuntimeError('CHILD_WORKING_DIRECTORY_MISMATCH')
        if m.get('test_profile','smoke10')=='a163':
            if m.get('scope')!=scope_for('a163') or len(m['samples'])!=163 or len(m.get('expected',[]))!=163:
                raise RuntimeError('A_FULL_CASE_CONTRACT')
        # Lazy imports only in the two explicitly approved ROS child processes.
        import rclpy
        from rclpy.context import Context
        from rclpy.utilities import get_rmw_implementation_identifier
        context=Context();rclpy.init(args=[],context=context)
        rmw=get_rmw_implementation_identifier()
        result['environment']=dict(python=sys.executable,version=sys.version,rclpy_file=rclpy.__file__,
            rmw=rmw,domain=os.environ.get('ROS_DOMAIN_ID'),use_sim_time=True)
        if rmw!='rmw_fastrtps_cpp':raise RuntimeError('FAST_DDS_REQUIRED')
        io=create_scenario_io(binding,role,guard,context=context,use_sim_time=True);io.trace=True
        samples=m['samples']
        if role=='core':
            service=load_scenario_dds_core(ROOT,binding,io,requested_speed_mps=SPEED)
            controller=service.endpoint.core.follow.controller;step=controller.step
            def counted(*args,**kwargs):
                key=next(reversed(service.endpoint.step_counts));calls[key]=calls.get(key,0)+1
                return step(*args,**kwargs)
            controller.step=counted  # Observer only, original method receives identical arguments.
            service.start();receipt(folder,'core-initialized.json',m,pid=os.getpid())
            handshake(io,m['nonce'],'core',ready_check=lambda:check_smoke_graph(io))
            deadline=time.monotonic()+20.
            while bound_read(folder,'stop-core.json',m) is None:
                if time.monotonic()>deadline:raise RuntimeError('CORE_CASE_DEADLINE')
                if service.process_once():
                    state=controller_state(service.endpoint.core)
                    if m.get('test_profile')=='a163' and state!=m['expected'][len(observed)]['state']:
                        raise RuntimeError('CONTROLLER_STATE_MISMATCH')
                    observed.append(dict(request_id=next(reversed(service.endpoint.step_counts)),
                                         state=state))
                    if len(observed)>len(samples):raise RuntimeError('EXTRA_REQUEST')
                else:io.wait(.001)
            guard.check()
            result.update(observed=observed,step_counts=service.endpoint.step_counts,
                controller_calls=calls,processing=service.processing)
            if len(observed)!=len(samples):raise RuntimeError('INCOMPLETE_CORE')
        else:
            expected=direct_expected(samples)  # Offline reference BEFORE activation, never returned as DDS output.
            service=ScenarioDdsPeer(binding,io,delegated_worker(folder,m))
            def startup():
                handshake(io,m['nonce'],'peer',service.worker.check,ready_check=lambda:check_smoke_graph(io))
                receipt(folder,'peer-ready.json',m,pid=os.getpid(),evidence='matched_graph_and_HELLO_READY_DDS')
            service.start(before_activate=startup)
            last_start=None;due=time.monotonic()
            for i,s in enumerate(samples):
                while time.monotonic()<due:service.poll();io.wait(min(.005,due-time.monotonic()))
                started=time.monotonic();command,detail=service.observe(*values(s))
                c,t=codec._scenario_plain(command),codec._scenario_plain(detail['target'])
                if c!=expected[i]['command'] or t!=expected[i]['target']:raise RuntimeError('REPLY_VALUE_MISMATCH')
                observed.append(dict(request_id='request-'+str(i+1),frame=s['clock']['frame'],
                    command=c,target=t,expected_state=expected[i]['state'],
                    request_start_local_s=started,stream_interval_s=None if last_start is None else started-last_start))
                last_start=started;due=max(started+.05,time.monotonic())  # No catch-up burst.
            result.update(observed=observed,consumed=service.tracker.consumed,roundtrips=service.roundtrips)
        result['status']='PASS'
    except BaseException as exc:
        result.update(error=repr(exc),traceback=traceback.format_exc())
        guard.abort('SMOKE:'+str(exc))
    finally:
        result['observed']=observed
        if service is not None:
            if role=='peer':result.update(consumed=service.tracker.consumed,roundtrips=service.roundtrips)
            else:result.update(step_counts=service.endpoint.step_counts,controller_calls=calls,processing=service.processing)
        result['watchdog_before_close']=guard_result(guard)
        try:
            if service is not None:result['cleanup']=service.close()
            elif io is not None:guard.close();result['cleanup']=io.close()
            if context is not None and context.ok():context.shutdown()
        except BaseException as exc:result.update(status='FAIL',cleanup_error=repr(exc))
        if io is not None:
            with (folder/(role+'-timeline.jsonl')).open('x',encoding='utf8') as f:
                for e in io.events:f.write(json.dumps({'pid':os.getpid(),'role':role,**e},allow_nan=False)+'\n')
        receipt(folder,role+'-result.json',m,**result)
    return 0 if result['status']=='PASS' else 1


def verify_results(folder,m,exits,forced):
    if m.get('test_profile')==c_test.PROFILE:return c_test.verify(_driver(),folder,m,exits,forced)
    if m.get('test_profile')==B_PROFILE:return b_test.verify(_driver(),folder,m,exits,forced)
    a=bound_read(folder,'peer-result.json',m);b=bound_read(folder,'core-result.json',m)
    errors=[]
    if forced:errors.append('FORCED_EXIT')
    if exits!={'core':0,'peer':0}:errors.append('CHILD_EXIT')
    if not a or not b:return dict(status='FAIL',errors=errors+['MISSING_CHILD_RESULT'])
    for value in (a,b):
        if value['status']!='PASS':errors.append(value['role']+'_FAIL')
        if value['watchdog_before_close']['reason'] is not None:errors.append(value['role']+'_WATCHDOG')
        cleanup=value.get('cleanup',{})
        if cleanup.get('io',{}).get('status')!='PASS' or cleanup.get('guard',{}).get('status')!='CLOSED':
            errors.append(value['role']+'_CLEANUP')
    if a.get('cleanup',{}).get('errors'):errors.append('WORKER_CLEANUP')
    if a.get('cleanup',{}).get('worker',{}).get('status')!='PASS':errors.append('WORKER_EXIT_NOT_CONFIRMED')
    core_cleanup=b.get('cleanup',{}).get('core',{})
    if core_cleanup.get('state')!='CLOSED' or core_cleanup.get('sensor_cleanup_errors'):
        errors.append('CORE_CLOSE_NOT_CONFIRMED')
    n=len(m['samples']);ids={'request-'+str(i+1):1 for i in range(n)}
    if a.get('consumed')!=ids or b.get('step_counts')!=ids or b.get('controller_calls')!=ids:errors.append('EXACTLY_ONCE')
    if len(a.get('observed',[]))!=n or len(b.get('observed',[]))!=n:errors.append('COUNT')
    for peer,core,sample in zip(a.get('observed',[]),b.get('observed',[]),m['samples']):
        if peer['request_id']!=core['request_id'] or peer['expected_state']!=core['state']:errors.append('STATE')
        if peer['command']!=sample['command'] or peer['target']!=sample['target']:errors.append('RAW_VALUE')
    rtts=[v['request_to_consume_s'] for v in a.get('roundtrips',[])]
    if len(rtts)!=n or any(v<0 or v>.2 for v in rtts):errors.append('RTT')
    timing={}
    if m.get('test_profile')=='a163':
        if n!=163 or m.get('scope')!=scope_for('a163'):errors.append('A_FULL_COUNT_OR_SCOPE')
        try:
            verify_a_trace(folder,m)
            timing=dict(rtt=distribution(rtts),stream=distribution([v['stream_interval_s'] for v in a['observed'][1:]]),
                core_compute=distribution([v['core_duration_s'] for v in b['processing']]),
                percentile_method='linear interpolation at (n-1)*p; same-process durations only')
            if len(b['processing'])!=163:errors.append('A_COMPUTE_TIMING_COUNT')
        except Exception as exc:errors.append('A_TRACE_OR_TIMING:'+str(exc))
    return dict(status='FAIL' if errors else 'PASS',errors=errors,normal_samples=n,
                rtt_s=rtts,stream_intervals_s=[v['stream_interval_s'] for v in a.get('observed',[])],
                timing_distribution=timing,carla='NOT_RUN',vehicle_apply=0)


def distribution(values):
    if not values or any(not math.isfinite(v) or v<0 for v in values):raise ValueError('INVALID_TIMING')
    ordered=sorted(values)
    def percentile(p):
        x=(len(ordered)-1)*p;lo=math.floor(x);hi=math.ceil(x)
        return ordered[lo]+(ordered[hi]-ordered[lo])*(x-lo)
    return dict(count=len(values),mean_s=sum(values)/len(values),p50_s=percentile(.5),
        p95_s=percentile(.95),p99_s=percentile(.99),max_s=max(values))


def verify_a_trace(folder,m):
    """Require complete normal A logs, including wire/proposal evidence. No actual I/O."""
    timelines={role:[json.loads(line) for line in (folder/(role+'-timeline.jsonl')).read_text().splitlines()]
               for role in ('peer','core')}
    def wires(role,event,kind):
        return [v['wire'] for v in timelines[role] if v['event']==event and 'wire' in v and json.loads(v['wire']).get('kind')==kind]
    requests=wires('peer','publish_end','request');replies=wires('core','publish_end','reply')
    if len(requests)!=163 or len(replies)!=163 or requests!=wires('core','receive','request') or replies!=wires('peer','receive','reply'):
        raise ValueError('A_WIRE_LOG_COUNT_OR_MATCH')
    for i,(req,rep,s) in enumerate(zip(requests,replies,m['samples'])):
        q=json.loads(req)['payload'];r=json.loads(rep)['payload']
        if (q['binding']!=m['binding'] or r['binding']!=m['binding'] or
            q['request_id']!=r['request_id'] or q['request_id']!='request-'+str(i+1) or
            q['clock']!=s['clock'] or r['clock']!=s['clock'] or q['estimate']!=s['estimate'] or q['selection']!=s['selection']):
            raise ValueError('A_WIRE_ID_OR_INPUT')
        if r['detail']['applied'] or r['detail']['actuation_enabled'] or not r['detail']['command_is_proposal']:
            raise ValueError('A_NOT_PROPOSAL')
    for role,events in [('peer',('request_created','request_deadline','validation_start','consumed')),
                        ('core',('compute_start','compute_end'))]:
        for event in events:
            if sum(v['event']==event for v in timelines[role])!=163:raise ValueError('A_EVENT_LOG_COUNT:'+event)


def validate_approval(value):
    if value.get('test_profile') in (phase_test.PROFILE,phase_test.replay.PROFILE,phase_test.c7.PROFILE):phase_test.auth.validate_profile(value)
    elif value.get('time_contract','legacy')!='legacy':raise ValueError('ACTUAL_PHASE_PROTOCOL_DISABLED')
    profile=value.get('test_profile','smoke10')
    if profile==c_test.batch.PROFILE:c_test.batch.validate_batch(value)
    if profile==c_test.PROFILE:c_test.validate_actual(value)
    if profile==B_PROFILE:
        if value.get('b_contract')!=b_test.CONTRACT:raise ValueError(B_BLOCKER)
        b_test.plan_for(_driver())
    if (value.get('approved') is not True or value.get('scope')!=(c_test.batch.batch_spec(value)[0] if profile==c_test.batch.PROFILE else scope_for(profile)) or
        value.get('phase1_status')!='PASS' or not value.get('approval_id') or
        not value.get('user_confirmation') or value.get('source_manifest')!=source_manifest()):
        raise ValueError('FRESH_PHASE2_APPROVAL_REQUIRED')


def _driver():
    # Also works when tests/environment load this file with importlib by path.
    from types import SimpleNamespace
    return SimpleNamespace(**globals())


def claim_approval(approval_path,binding):
    # One durable consumption record, even if spawn subsequently fails. No retry.
    write_new(approval_path.with_name(approval_path.name+'.used.json'),
              dict(binding=asdict(binding),approval_sha256=digest(approval_path),supervisor_pid=os.getpid()))


def close_owned(children,deadline,events,clock=time.monotonic,pause=time.sleep):
    """Only supplied Popen handles. No process-name search, WSL shutdown or retry."""
    for action,delay in [('terminate',2.),('kill',2.)]:
        for role,p in children.items():
            if p.poll() is None:
                events.append(dict(role=role,pid=p.pid,action=action,local_s=clock()))
                try:getattr(p,action)()
                except Exception as exc:events.append(dict(role=role,pid=p.pid,action=action+'_ERROR',error=repr(exc)))
        until=min(deadline,clock()+delay)
        while any(p.poll() is None for p in children.values()) and clock()<until:pause(.005)
    return {role:p.poll() for role,p in children.items()}


def supervise(folder,approval_path):
    approval=read(approval_path);validate_approval(approval)
    if approval.get('case_id') in c_test.batch.CASE_IDS:
        c_test.batch.child_authority(_driver(),approval_path,approval)
    if sys.platform!='linux' or os.environ.get('WSL_DISTRO_NAME')!='Ubuntu-22.04':
        raise RuntimeError('APPROVED_WSL_UBUNTU_ONLY')
    if os.environ.get('RMW_IMPLEMENTATION')!='rmw_fastrtps_cpp' or os.environ.get('ROS_LOCALHOST_ONLY')!='1':
        raise RuntimeError('PROCESS_ENV_NOT_PREPARED')
    if os.environ.get('ROS_DOMAIN_ID')!='142':raise RuntimeError('DOMAIN_NOT_PREPARED')
    profile=approval.get('test_profile','smoke10');scope=scope_for(profile)
    samples,identity=load_samples(scope['samples_max'],profile=profile);expected=direct_expected(samples)
    folder.mkdir(exist_ok=False,parents=True)
    token=uuid.uuid4().hex
    binding=codec.ScenarioBinding((('m4dds-resume42-c01-' if approval.get('case_id')=='C01' else ('m4dds-resume44-' if approval.get('batch_id','').startswith('resume44-') else 'm4dds-resume43-')+approval['case_id'].lower()+'-') if profile==c_test.PROFILE else 'm4dds-resume33-')+token,
        (('scenario-'+approval['case_id'].lower()+'-') if profile==c_test.PROFILE else 'scenario-smoke-')+uuid.uuid4().hex,**identity)
    claim_approval(approval_path,binding)
    m=dict(binding=asdict(binding),owner=uuid.uuid4().hex,nonce=uuid.uuid4().hex,
        supervisor_pid=os.getpid(),scope=scope,test_profile=profile,approval_sha256=digest(approval_path),
        source_manifest=source_manifest(),samples=samples,python=sys.executable)
    if 'time_contract' in approval:m['time_contract']=approval['time_contract']
    if profile=='a163':m['expected']=expected
    if profile==B_PROFILE:m.update(expected=expected,b_contract=b_test.CONTRACT,b_plan=b_test.plan_for(_driver()))
    if profile==c_test.PROFILE:
        m.update(expected=expected,case_id=approval['case_id'],c_contract=approval['c_contract'])
        if approval['case_id']!='C01':m.update(batch_id=approval['batch_id'],batch_sha256=approval['batch_sha256'])
    write_new(folder/'manifest.json',m)
    children={};streams=[];events=[];exits={};error=None;start=time.monotonic()
    try:
        for role in ('core','peer'):
            out=(folder/(role+'-stdout.txt')).open('x');err=(folder/(role+'-stderr.txt')).open('x');streams += [out,err]
            cmd=[sys.executable,'-B',str(Path(__file__).resolve()),'--child',role,'--folder',str(folder),'--owner',m['owner']]
            p=subprocess.Popen(cmd,stdout=out,stderr=err,cwd=ROOT)
            children[role]=p;receipt(folder,role+'-born.json',m,pid=p.pid,command=cmd,local_s=time.monotonic())
        while time.monotonic()-start<33.:
            for role,p in children.items():
                if role not in exits and p.poll() is not None:
                    exits[role]=p.returncode;receipt(folder,role+'-exit.json',m,pid=p.pid,exit_code=p.returncode,local_s=time.monotonic())
            if any(code!=0 and not c_test.batch.expected_exit(_driver(),folder,m,r,code) for r,code in exits.items()):raise RuntimeError('UNEXPECTED_CHILD_EXIT')
            if len(exits)==2:break
            if 'core' in exits and not (folder/'stop-core.json').exists() and not c_test.batch.expected_exit(_driver(),folder,m,'core',exits['core']):
                stopped=bound_read(folder,'core-result.json',m) if profile in (B_PROFILE,c_test.PROFILE) else None
                if not stopped or stopped.get('status')!='STOPPED' or stopped.get('watchdog_before_close',{}).get('reason') not in ('STREAM_TIMEOUT','REPLY_TIMEOUT'):
                    raise RuntimeError('CORE_EXIT_WITHOUT_STOP')
            time.sleep(.005)
        else:raise TimeoutError('CASE_ACTIVE_BUDGET_33_SECONDS')
    except BaseException as exc:error=repr(exc)
    finally:
        if any(p.poll() is None for p in children.values()):
            if not (folder/'stop-core.json').exists():receipt(folder,'stop-core.json',m,requester_pid=os.getpid())
            until=min(start+36.,time.monotonic()+3.)
            while any(p.poll() is None for p in children.values()) and time.monotonic()<until:time.sleep(.005)
        codes=close_owned(children,start+40.,events)
        for role,p in children.items():
            if role not in exits:
                exits[role]=p.poll();receipt(folder,role+'-exit.json',m,pid=p.pid,exit_code=p.poll(),local_s=time.monotonic())
        for f in streams:f.close()
        try:result=verify_results(folder,m,exits,events)
        except Exception as exc:result=dict(status='FAIL',errors=['ASSESSMENT:'+repr(exc)])
        result.update(supervisor_error=error,forced=events,exit_codes=codes,
                      owned_residual_pids=[p.pid for p in children.values() if p.poll() is None],
                      elapsed_s=time.monotonic()-start)
        result['sources_unchanged']=source_manifest()==m['source_manifest']
        if not result['sources_unchanged']:result['status']='FAIL'
        if error or result['owned_residual_pids'] or result['elapsed_s']>40.:result['status']='FAIL'
        receipt(folder,'assessment.json',m,**result)
    return 0 if result['status']=='PASS' else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--offline-c-plan',choices=sorted(c_test.CASE_MAP))
    p.add_argument('--execute-approved-smoke',action='store_true');p.add_argument('--approval',type=Path)
    p.add_argument('--folder',type=Path);p.add_argument('--child',choices=['core','peer']);p.add_argument('--owner')
    a=p.parse_args()
    if a.offline_c_plan:
        if a.child or a.execute_approved_smoke or a.approval or a.owner or a.folder:
            p.error('C offline plan cannot be combined with execution arguments')
        print(json.dumps(c_test.plan(a.offline_c_plan),indent=2));return 0
    if a.child:
        if a.folder is None or not a.owner:p.error('child requires parent-owned manifest')
        return run_child(a.folder,a.child,a.owner)
    if a.execute_approved_smoke:
        if a.approval is None or a.folder is None:p.error('fresh approval and exclusive folder required')
        return supervise(a.folder,a.approval)
    samples,identity=load_samples();direct_expected(samples)
    print(json.dumps(dict(status='OFFLINE_INPUT_PLAN_ONLY',scope=SCOPE,samples=len(samples),
        identity=identity,actual_dds='NOT_RUN',approval='REQUIRED'),indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
