"""One approved Town02 SR execution; imports CARLA/SR only inside execute()."""
from dataclasses import asdict
import hashlib
import ipaddress
import inspect
import json
from pathlib import Path
import subprocess
import time
import xml.etree.ElementTree as ET

from ..m3_tick_pacing import TickPacer
from .scenario_session import ScenarioSession
from .scenario_sensors import BorrowedSensorLease
from .scenario_bridge import load_stationary_lead_bridge,load_stationary_lead_layout
from .scenario_weather import WeatherGate, load_weather_contract, add_runtime_environment, CONFIG as WEATHER_CONFIG
from .scenario_lifecycle import (LifecycleJournal, restore_world, actor_removal_readback,
                                 validate_initial_map_profile, record_world_boundary, SameWorldClient)

SR_COMMIT='94ff3b8af752bad2b9d464ad5105868906aa34c0'
REGISTERED_APPROVALS=('m4-resume06','m4-resume08','m4-resume10','m4-resume11',
    'm4-resume12','m4-resume14','m4-resume16','m4-resume19','m4-resume23','m4-resume26','m4-resume28')


def same_world_session(approval):
    if approval.get('phase_brake_profile') in ('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1'):return True
    return approval.get('approval_id') in (
        'm4-resume10','m4-resume11','m4-resume12','m4-resume14','m4-resume16','m4-resume19','m4-resume23','m4-resume26','m4-resume28')


def approval_data(path):
    data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    return validate_approval(data)


def record_initial_snapshot(write, snapshot, *, expected_map='Town02'):
    """Preserve observed values even when the unchanged session guard rejects them."""
    from .m1_session_adapter import validate_snapshot
    write('world-before.json',snapshot)
    validate_snapshot(snapshot,expected_map=expected_map)


def record_session_phase(write, client, root, run_id, module_path, phase):
    """Observe before SR map loading, or strictly verify after loading/before actors."""
    from .session_identity import collect_identity
    from .m1_session_adapter import SessionObserver,validate_snapshot
    initial=phase=='BEFORE_SCENARIO_MAP_LOADING'
    if not initial and phase!='AFTER_SCENARIO_MAP_LOADING_BEFORE_ACTORS':
        raise ValueError('INVALID_SESSION_VALIDATION_PHASE')
    config=json.loads((Path(root)/'config/scenarios/m4_town02_stationary_lead.json').read_text())
    prefix='initial' if initial else 'loaded'
    count=0
    def persist(data):
        nonlocal count
        write(f'{prefix}-identity-{count:02d}.json',data);count+=1
    identity=collect_identity(client,run_id=run_id,module_path=module_path,
        expected_version=config['carla_version'],expected_map=config['map'],phase=phase,persist=persist)
    write(prefix+'-identity.json',identity)
    if identity['classification'] not in ('MATCH','MAP_MISMATCH'):
        raise ValueError(identity['classification']+':'+json.dumps(identity))
    observer=SessionObserver(client_factory=lambda h,p:client)
    try:snapshot=observer.snapshot('same-owned-client',rpc_timeout_s=10.)
    finally:write(prefix+'-observer-events.json',observer.events)
    if initial:
        # The initial world is restoration evidence, not a claim that Town02 loaded.
        record_initial_snapshot(write,snapshot,expected_map=snapshot['map'])
    else:
        write('world-after-map-loading.json',snapshot)
        if snapshot['map']!=config['map']:
            raise ValueError('MAP_MISMATCH: observed='+repr(snapshot['map'])+' expected='+repr(config['map']))
        validate_snapshot(snapshot,expected_map=config['map'])
    return snapshot


def validate_approval(data):
    """Direct callers and CLI share the same fail-closed execution gates."""
    from .scenario_diagnostic import reject_actual_diagnostic
    reject_actual_diagnostic(data)
    live=data.get('phase_brake_profile') in ('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1')
    if not live and data.get('approval_id') not in REGISTERED_APPROVALS:
        raise ValueError('UNREGISTERED_APPROVAL_ID')
    if data.get('run_id')=='m4sr-20261014-town02-clearnoon-follow-28' and data.get('approval_id')!='m4-resume28':
        raise ValueError('RESUME28_APPROVAL_RUN_MISMATCH')
    if data.get('initial_map_profile','Legacy') not in ('Legacy','M4Town02'):
        raise ValueError('INVALID_INITIAL_MAP_PROFILE')
    for key in ('execution_authorized','criteria_confirmed','diagnostics_ready'):
        if data.get(key) is not True:raise ValueError('APPROVAL_REQUIRED:'+key)
    # Explicit same-run user waiver is authorization, never evidence of watching.
    waiver=data.get('observation_confirmation_waiver')
    waived=(data.get('observation_ready') is False
            and data.get('observation_status')=='NOT_CONFIRMED'
            and isinstance(waiver,dict) and waiver.get('authorized') is True
            and isinstance(data.get('run_id'),str) and waiver.get('run_id')==data['run_id']
            and isinstance(waiver.get('instruction_sha256'),str)
            and len(waiver['instruction_sha256'])==64
            and all(c in '0123456789abcdef' for c in waiver['instruction_sha256']))
    if data.get('observation_ready') is not True and not waived:
        raise ValueError('APPROVAL_REQUIRED:observation_ready_or_explicit_same_run_waiver')
    if (not isinstance(data.get('run_id'),str) or not data['run_id'].startswith('m4sr-')
            or any(c not in 'abcdefghijklmnopqrstuvwxyz0123456789-' for c in data['run_id'])
            or data.get('scenario')!='m4_town02_stationary_lead' or data.get('port')!=2000):
        raise ValueError('WRONG_SCENARIO_APPROVAL')
    from .scenario_actuation import ActuationCriteria
    ActuationCriteria(**data['criteria']).validate()
    address=ipaddress.ip_address(data['host'])
    if address.version!=4 or not address.is_private or address.is_loopback:
        raise ValueError('EXPLICIT_LOCAL_WSL_WINDOWS_HOST_REQUIRED')
    if data.get('dt_s')!=.05 or data.get('observation_s')!=18:
        raise ValueError('FIXED_TRIAL_TIMING_CHANGED')
    speed=data.get('requested_speed_kmh')
    if type(speed) not in (int,float) or not 0 < speed <= 20:
        raise ValueError('EXPLICIT_TRIAL_REQUEST_SPEED_REQUIRED')
    if data.get('lead_ready_timeout_s')!=2.:
        raise ValueError('FIXED_LEAD_PREPARATION_WINDOW_REQUIRED')
    if data.get('scope')=='BRAKE_ONLY':
        if (data.get('approval_id') not in ('m4-resume08','m4-resume10','m4-resume11','m4-resume12','m4-resume14','m4-resume16','m4-resume23','m4-resume26') or data.get('max_server_starts')!=1
                or data.get('max_positive_throttle_applications')!=0 or data.get('normal_driving_authorized') is not False):
            raise ValueError('BRAKE_ONLY_APPROVAL_SCOPE')
    if data.get('approval_id') in ('m4-resume10','m4-resume11','m4-resume12','m4-resume14','m4-resume16'):
        expected_run={'m4-resume10':'m4sr-20261013-town02-brake-only-10',
                      'm4-resume11':'m4sr-20261013-town02-brake-only-11',
                      'm4-resume12':'m4sr-20261013-town02-brake-only-12',
                      'm4-resume14':'m4sr-20261013-town02-brake-only-14',
                      'm4-resume16':'m4sr-20261013-town02-brake-only-16'}[data['approval_id']]
        if (data.get('scope')!='BRAKE_ONLY' or data.get('initial_map_profile')!='M4Town02'
                or data.get('run_id')!=expected_run):
            raise ValueError('RESUME10_EXACT_SCOPE_REQUIRED')
    if data.get('approval_id') in ('m4-resume23','m4-resume26'):
        # Dispatch support only: fresh approval and live supervisor proof remain mandatory.
        expected_run={'m4-resume23':'m4sr-20261014-town02-clearnoon-brake-only-23',
                      'm4-resume26':'m4sr-20261014-town02-clearnoon-brake-only-26'}[data['approval_id']]
        required={'scope':'BRAKE_ONLY','initial_map_profile':'M4Town02',
            'run_id':expected_run,
            'max_server_starts':1,'max_driving_attempts':0,
            'max_positive_throttle_applications':0,'normal_driving_authorized':False,
            'saved_rgb_warmup_iterations':0}
        if any(type(data.get(k)) is not type(v) or data.get(k)!=v for k,v in required.items()):
            raise ValueError('RESUME23_EXACT_BRAKE_ONLY_SCOPE_REQUIRED')
    if data.get('approval_id') in ('m4-resume19','m4-resume28'):
        required={'scope':'FOLLOW','initial_map_profile':'M4Town02',
            'run_id':('m4sr-20261014-town02-clearnoon-follow-28' if data['approval_id']=='m4-resume28'
                      else 'm4sr-20261013-town02-follow-19'),'max_server_starts':1,
            'max_driving_attempts':1,'normal_driving_authorized':True,
            'saved_rgb_warmup_iterations':0,'requested_speed_kmh':10.}
        if data['approval_id']=='m4-resume28':
            required.update(same_world_required=True,weather_gate_required=True,
                max_map_loads=0,max_map_reloads=0,max_automatic_retries=0,tick_owner='SCENARIO_RUNNER')
        if any(type(data.get(k)) is not type(v) and not (
                type(v) is float and type(data.get(k)) in (int,float))
                or data.get(k)!=v for k,v in required.items()):
            raise ValueError('RESUME19_EXACT_FOLLOW_SCOPE_REQUIRED')
        if data['criteria']!={'approved':True,'initial_gap_min_m':9.5,'initial_gap_max_m':10.5,
                'approach_m':1.,'minimum_safe_gap_m':2.,'final_gap_min_m':2.5,'final_gap_max_m':4.5}:
            raise ValueError('RESUME19_FIXED_CRITERIA_REQUIRED')
    return data


def validate_preparation(root,path,approval,approval_path):
    """Require the Windows supervisor's same-run gate; no standalone CLI attach."""
    if path is None or approval_path is None:raise ValueError('SUPERVISOR_PREPARATION_REQUIRED')
    root,path=Path(root).resolve(),Path(path).resolve()
    checks=root/'results/m4'/(approval['run_id']+'-checks')
    if path!=checks/'runtime-dispatch.json':raise ValueError('WRONG_PREPARATION_RECEIPT_PATH')
    read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
    proof=read(path)
    if read(Path(approval_path))!=approval:raise ValueError('APPROVAL_OBJECT_FILE_MISMATCH')
    if (type(proof.get('server_pid')) is not int or proof['server_pid']<=0
            or not isinstance(proof.get('server_created_utc'),str) or not proof['server_created_utc']):
        raise ValueError('MISSING_SERVER_PROCESS_IDENTITY')
    if proof.get('run_id')!=approval['run_id'] or any(proof.get(k) is not True for k in
            ('preparation_gate_pass','window_visible','diagnostics_verified')):
        raise ValueError('PREPARATION_RECEIPT_INVALID')
    if (proof.get('approval_sha256')!=hashlib.sha256(Path(approval_path).read_bytes()).hexdigest()
            or proof.get('host')!=approval['host'] or proof.get('port')!=approval['port']):
        raise ValueError('PREPARATION_APPROVAL_MISMATCH')
    gate=read(checks/'preparation-invocation/gate.json')
    server=read(root/'results/m4'/(approval['run_id']+'-server')/'server-started.json')
    if server.get('Plan',{}).get('InitialMapProfile','Legacy')!=approval.get('initial_map_profile','Legacy'):
        raise ValueError('SERVER_INITIAL_MAP_PROFILE_MISMATCH')
    rpc_required=approval.get('run_id','').startswith('m4sr-live3-')
    if rpc_required and (gate.get('RpcStatus')!='PASS' or gate.get('RunId')!=approval['run_id']
            or type(proof.get('rpc_preparation_world_id')) is not int
            or gate.get('Rpc',{}).get('world_id')!=proof['rpc_preparation_world_id']):
        raise ValueError('RPC_PREPARATION_NOT_VERIFIED')
    expected_gate='RPC_PREPARATION_GATE_PASS' if rpc_required else 'PREPARATION_GATE_PASS'
    if (gate.get('Status')!=expected_gate or gate.get('AllowRpcProbe') is not True
            or gate.get('Last',{}).get('ApprovedServerPid')!=proof.get('server_pid')
            or server.get('ServerPid')!=proof.get('server_pid')
            or server.get('CreatedAt')!=proof.get('server_created_utc')):
        raise ValueError('SERVER_OR_PREPARATION_IDENTITY_MISMATCH')
    if (checks/'runtime-consumed.json').exists():raise ValueError('RUNTIME_PERMIT_ALREADY_CONSUMED')
    return proof


def prepare_xosc(root, output, session_id, *, follow_window=False, moving_crossing=False):
    """Run-local copy of the same scenario, no tracked success config overwrite."""
    tree=ET.parse(Path(root)/'config/scenarios/m4_town02_stationary_lead.xosc')
    add_runtime_environment(tree, load_weather_contract(root))
    private=tree.find(".//Private[@entityRef='hero']")
    actions=private.findall('PrivateAction')
    if len(actions)!=2 or {next(iter(a)).tag for a in actions}!={'TeleportAction','ControllerAction'}:
        raise ValueError('UNEXPECTED_EGO_ACTION_OR_SECOND_WRITER')
    if tree.findall(".//Actors/EntityRef[@entityRef='hero']"):
        raise ValueError('EGO_STORY_ACTION_FORBIDDEN')
    props=private.find('.//Controller/Properties')
    if props.find("Property[@name='module']").get('value')!='autonomy.adapters.scenario_controller':
        raise ValueError('WRONG_EGO_CONTROLLER')
    props.find("Property[@name='session_id']").set('value',session_id)
    props.find("Property[@name='actuation_enabled']").set('value','true')
    tree.find("ParameterDeclarations/ParameterDeclaration[@name='projectSession']").set('value',session_id)
    if follow_window:
        # The Event also completes the Story at 18s, independent of Act Stop.
        # Hold all three legacy paths false. Only the project end adapter calls
        # manager.stop_scenario; no OSC parameter action can open this latch.
        timers=tree.findall('.//SimulationTimeCondition[@value="18"]')
        if len(timers)!=3:raise ValueError('UNEXPECTED_LEGACY_TERMINATION_TREE')
        parameter='projectExternalTerminationHold'
        if tree.findall('.//ParameterAction'):raise ValueError('UNEXPECTED_PARAMETER_WRITER')
        ET.SubElement(tree.find('ParameterDeclarations'),'ParameterDeclaration',
                      name=parameter,parameterType='integer',value='0')
        for parent in tree.findall('.//ByValueCondition'):
            timer=parent.find('SimulationTimeCondition')
            if timer is not None and timer in timers:
                parent.remove(timer)
                ET.SubElement(parent,'ParameterCondition',parameterRef=parameter,value='1',rule='equalTo')
    if moving_crossing:
        if not follow_window:raise ValueError('MOVING_TERMINATION_OWNER_REQUIRED')
        from .scenario_crossing_scene import configure_xosc
        configure_xosc(tree,root)
    target=Path(output)/'scenario.xosc'
    with target.open('xb') as stream:tree.write(stream,encoding='utf8',xml_declaration=True)
    return target


class PacedWorld:
    """SR remains the only tick caller; existing pacer surrounds its tick API."""
    def __init__(self, world, output, pacer=None, on_spawn=None, registration_observer=None, *, phase_contract=None):
        self._world=world;self._pacer=pacer or TickPacer()
        self.phase_contract=phase_contract
        if phase_contract is not None:
            from .scenario_phase import PhaseContract
            if type(phase_contract) is not PhaseContract:raise ValueError('EXPLICIT_OFFLINE_PHASE_REQUIRED')
            phase_contract.bind_world(self)
        self._on_spawn=on_spawn
        self._journal=LifecycleJournal(output)
        self.diagnostic_errors=[]
        self._registration_observer=registration_observer
        self._friction_owner=None
        self._weather_owner=None
        self._owned_friction={}
        self._friction_cleanup_started=False
        self._stream=(Path(output)/'ticks.jsonl').open('x',encoding='utf8')
    def bind_diagnostic_phase(self,phase,profile):
        from .scenario_diagnostic import require_offline_profile
        require_offline_profile(profile,self,phase)
        if self.phase_contract is not None:raise ValueError('PHASE_WORLD_ALREADY_BOUND')
        self.phase_contract=phase;self.phase_brake_mode=True;phase.bind_world(self)
    def bind_weather_owner(self, gate, behavior_type, official_source, environment_status):
        if (self._weather_owner is not None or gate.world_id != self._world.id
                or behavior_type.__name__!='OSCWeatherBehavior'
                or behavior_type.__module__!='srunner.scenariomanager.weather_sim'
                or Path(behavior_type.update.__code__.co_filename).resolve()!=Path(official_source).resolve()):
            raise ValueError('UNVERIFIED_OFFICIAL_WEATHER_OWNER')
        if not callable(environment_status):raise ValueError('WEATHER_ENVIRONMENT_STATUS_REQUIRED')
        self._weather_owner=(gate,behavior_type,environment_status)
    def set_weather(self, requested):
        if self._weather_owner is None:
            raise RuntimeError('WEATHER_NOT_VERIFIED:OWNER_NOT_BOUND')
        gate,behavior_type,environment_status=self._weather_owner
        caller=inspect.currentframe().f_back
        try:
            instance=caller.f_locals.get('self')
            site={'file':caller.f_code.co_filename,'function':caller.f_code.co_name,'line':caller.f_lineno}
            verified=(type(instance) is behavior_type and caller.f_code is behavior_type.update.__code__)
            animation=getattr(getattr(instance,'_weather',None),'animation',None)
        finally:del caller
        try:environment=environment_status()
        except Exception as exc:gate.fail('INITIAL_ENVIRONMENT_STATUS:'+str(exc),'SR_WEATHER_CALL')
        return gate.apply_initial(self._world,requested,verified_call=verified,animation=animation,
                                  callsite=site,environment_status=environment)
    def bind_friction_owner(self,session_id,action_type,official_source,current_identity):
        """Bind only the pinned Action and this runner's live session/episode."""
        if self._friction_owner is not None:raise ValueError('FRICTION_OWNER_ALREADY_BOUND')
        if (not session_id or action_type.__name__!='ChangeRoadFriction'
                or action_type.__module__!='srunner.scenariomanager.scenarioatomics.atomic_behaviors'
                or Path(action_type.update.__code__.co_filename).resolve()!=Path(official_source).resolve()):
            raise ValueError('UNVERIFIED_FRICTION_ACTION')
        if current_identity()!=(session_id,self._world.id,True):
            raise ValueError('FRICTION_SESSION_WORLD_MISMATCH')
        self._friction_owner=(session_id,self._world.id,action_type,current_identity,
                              frozenset(a.id for a in self._world.get_actors()))
    def _friction_record(self,state,**data):
        try:self._journal.record('PROJECT_FRICTION',state,**data)
        except Exception as exc:self.diagnostic_errors.append('FRICTION_EVIDENCE:'+str(exc))
    def _register_friction(self,actor,verified_call,site):
        if actor is None or actor.type_id!='static.trigger.friction':return
        try:
            owner=self._friction_owner
            if owner is None or not verified_call:raise ValueError('UNVERIFIED_ACTION_OR_SESSION')
            session,world_id,_,identity,initial_ids=owner
            if self._friction_cleanup_started:raise ValueError('SESSION_CLEANUP_STARTED')
            if identity()!=(session,world_id,True) or actor.get_world().id!=world_id:
                raise ValueError('SESSION_WORLD_MISMATCH')
            if actor.id in initial_ids or actor.id in self._owned_friction:
                raise ValueError('PREEXISTING_OR_DUPLICATE_HANDLE')
            if self._registration_observer is None:raise ValueError('PROVIDER_OWNERSHIP_UNKNOWN')
            if actor.id in self._registration_observer():raise ValueError('PROVIDER_ALREADY_OWNS_ACTOR')
            self._owned_friction[actor.id]=actor
            self._friction_record('REGISTERED',session_id=session,world_id=world_id,
                actor_id=actor.id,type_id=actor.type_id,callsite=site)
        except Exception as exc:
            self.diagnostic_errors.append('FRICTION_REGISTRATION:'+str(exc))
            self._friction_record('REGISTRATION_BLOCKED',actor_id=actor.id,error=str(exc))
    def cleanup_friction_once(self,provider_ids,*,unavailable_reason=None):
        """Destroy only verified handles, after manager cleanup; never tick/retry.

        An API return is not final removal. restore_world keeps the independent
        full-World inventory gate. Failed/ambiguous attempts remain failures.
        """
        if self._friction_cleanup_started:return
        self._friction_cleanup_started=True
        for actor_id,actor in self._owned_friction.items():
            try:
                session,world_id,_,identity,_=self._friction_owner
                if unavailable_reason:raise RuntimeError(unavailable_reason)
                if identity()!=(session,world_id,True) or actor.get_world().id!=world_id:
                    raise ValueError('SESSION_WORLD_MISMATCH')
                if provider_ids is None or actor_id in provider_ids:
                    raise ValueError('PROVIDER_OWNERSHIP_UNKNOWN_OR_CONFLICT')
                if not actor.is_alive:
                    self._friction_record('ALREADY_REMOVED',session_id=session,
                        world_id=world_id,actor_id=actor_id,type_id=actor.type_id)
                    continue
                self._friction_record('DESTROY_STARTED',session_id=session,world_id=world_id,
                    actor_id=actor_id,type_id=actor.type_id)
                removed=actor.destroy()
                self._friction_record('DESTROY_RETURNED',actor_id=actor_id,returned=removed,
                    final_removal='PENDING_WORLD_READBACK')
                if removed is not True:raise RuntimeError('DESTROY_RETURNED_FALSE')
            except BaseException as exc:
                self.diagnostic_errors.append('FRICTION_CLEANUP:'+type(exc).__name__+':'+str(exc))
                self._friction_record('CLEANUP_FAILED',actor_id=actor_id,error=str(exc))
    def __getattr__(self,name):return getattr(self._world,name)
    def _record_spawn(self,state,**data):
        try:self._journal.record('WORLD_SPAWN_ACTOR',state,**data)
        except Exception as exc:
            # A successful spawn must return its handle to the actual owner,
            # even if evidence IO fails. Report the diagnostic as incomplete.
            self.diagnostic_errors.append('SPAWN_EVIDENCE:'+type(exc).__name__+':'+str(exc))
    def spawn_actor(self,*args,**kwargs):
        # Method code and instance identity, not a class-name/type-id heuristic.
        caller=inspect.currentframe().f_back
        try:
            site={'file':caller.f_code.co_filename,'function':caller.f_code.co_name,
                  'line':caller.f_lineno,'class':type(caller.f_locals.get('self')).__name__}
            action=self._friction_owner[2] if self._friction_owner else None
            verified_call=(action is not None and type(caller.f_locals.get('self')) is action
                           and caller.f_code is action.update.__code__)
        finally:del caller
        self._record_spawn('STARTED',callsite=site)
        try:actor=self._world.spawn_actor(*args,**kwargs)
        except BaseException as exc:
            self._record_spawn('FAILED',callsite=site,error=str(exc));raise
        observation={}
        try:
            snapshot=self._world.get_snapshot()
            observation={'frame':snapshot.frame,'simulation_time_s':snapshot.timestamp.elapsed_seconds,
                         'timing_scope':'OBSERVATION_AFTER_SPAWN_RETURN_NOT_ENGINE_CREATION_TIME'}
            if self._registration_observer:
                observation['provider_pool_ids_at_return']=self._registration_observer()
        except Exception as exc:self.diagnostic_errors.append('SPAWN_OBSERVATION:'+str(exc))
        self._record_spawn('RETURNED',callsite=site,world_id=self._world.id,
            actor_id=actor.id if actor is not None else None,
            type_id=actor.type_id if actor is not None else None,cleanup_owner='NOT_ASSUMED',**observation)
        self._register_friction(actor,verified_call,site)
        return actor
    def try_spawn_actor(self,*args,**kwargs):
        actor=self._world.try_spawn_actor(*args,**kwargs)
        if actor is not None and self._on_spawn:self._on_spawn(actor)
        return actor
    def tick(self,*args,**kwargs):
        def issued():
            # Pacing wait is outside the guard; permission is consumed immediately
            # before this existing SR-owner RPC, never by a new ticker thread.
            phase=self.phase_contract
            if phase and phase.boundary is None and getattr(self,'phase_brake_mode',False):
                # Official initialization only; no fabricated NORMAL permit.
                ledger=self.diagnostic_initial_ticks
                if getattr(self._world,'initial_tick_port',False):return self._world.tick(*args,**kwargs)
                return ledger.call('WORLD_TICK',lambda:self._world.tick(*args,**kwargs))
            call_args,call_kwargs=args,kwargs
            try:
                if phase:
                    phase.before_tick(self)
                    call_args,call_kwargs=phase.tick_timeout(args,kwargs)
                    phase.tick_call_start()
            except BaseException as exc:
                if phase:
                    phase.tick_not_issued();phase.owner_tick_failure(exc)
                raise
            try:result=self._world.tick(*call_args,**call_kwargs)
            except BaseException as exc:
                if phase:
                    phase.tick_failed(exc);phase.owner_tick_failure(exc)
                raise
            try:
                if phase:phase.tick_returned(self,result)
            except BaseException as exc:
                if phase:phase.owner_tick_failure(exc)
                raise
            return result
        frame,row=self._pacer.request(issued)
        self._stream.write(json.dumps(dict(frame=frame,**row))+'\n');self._stream.flush()
        return frame
    def close(self):self._stream.close()


def runner_type(base, provider, py_trees, carla_api, friction_action_type=None, weather_behavior_type=None,
                *,offline_phase_runtime=None):
    """Small subclass; keeps the official parser, actor creation, tree and manager."""
    class IntegratedRunner(base):
        def __init__(self,args,root,output,approval,backend):
            from .scenario_diagnostic import MODE,PROFILE,reject_actual_diagnostic
            self.phase_diagnostic=approval.get('scope') in (MODE,'REMOTE_FOLLOW_LIMITED','CONFLICT_STOP_DIAGNOSTIC','MOVING_CROSSING_STOP')
            self.phase_runtime=offline_phase_runtime
            if self.phase_diagnostic:
                from .scenario_phase_runtime import OfflinePhaseRuntime
                from .scenario_live3_runtime import Live3PhaseRuntime,ActualLive3Runtime
                if type(offline_phase_runtime) in (Live3PhaseRuntime,ActualLive3Runtime):
                    offline_phase_runtime.validate_selection(approval)
                elif (type(offline_phase_runtime) is not OfflinePhaseRuntime or
                        approval.get('phase_brake_profile')!=PROFILE):
                    reject_actual_diagnostic(approval)
                    raise ValueError('LIVE3_RUNTIME_OWNER_REQUIRED')
            elif offline_phase_runtime is not None:raise ValueError('EXPLICIT_PHASE_BRAKE_SCOPE_REQUIRED')
            self.root,self.output,self.approval,self.backend=Path(root),Path(output),approval,backend
            self.project_session=None;self.boundary=None;self.paced_world=None
            self.weather_gate=None
            self.official_result=False;self.runtime_parser=False;self.cleanup_errors=[]
            self.cleanup_progress=None;self.initial_world_id=None
            self._cleanup_started=False;self._manager_cleanup_started=False
            self.brake_only=approval.get('scope')=='BRAKE_ONLY'
            self._provider_spawn_original=None
            self.lifecycle=LifecycleJournal(self.output)
            if approval.get('initial_map_profile')=='M4Town02' and args.reloadWorld:
                raise ValueError('M4_INITIAL_MAP_FORBIDS_SR_RELOAD')
            super().__init__(args)
            if self.manager:
                official_manager_cleanup=self.manager.cleanup
                def cleanup_manager_once():
                    if self._manager_cleanup_started:return
                    self._manager_cleanup_started=True
                    pool_ids=None;unavailable=None
                    try:
                        if provider is not None and callable(getattr(provider,'get_actors',None)):
                            try:
                                pool=list(provider.get_actors())
                                pool_ids={a.id for _,a in pool if a is not None}
                                self.lifecycle.record('SR_PROVIDER_POOL_BEFORE_CLEANUP','OBSERVED',
                                    actors=[{'id':a.id,'type_id':a.type_id} for _,a in pool if a is not None])
                            except Exception as exc:self.cleanup_errors.append('POOL_EVIDENCE:'+str(exc))
                        return self.lifecycle.call('SR_MANAGER_PROVIDER_CLEANUP',official_manager_cleanup)
                    except BaseException as exc:
                        if isinstance(exc,TimeoutError) or 'time-out' in str(exc).lower() or 'timed out' in str(exc).lower():
                            unavailable='SERVER_UNAVAILABLE_AFTER_MANAGER:'+str(exc)
                        self.cleanup_errors.append('SR_MANAGER:'+str(exc));raise
                    finally:
                        if self.paced_world:
                            self.paced_world.cleanup_friction_once(pool_ids,unavailable_reason=unavailable)
                self.manager.cleanup=cleanup_manager_once
            # A process-local runner owns only actors spawned in this invocation.
            self.ego_vehicles=[]

        def _load_and_wait_for_world(self,town,ego_vehicles=None):
            if self.phase_diagnostic:
                from .scenario_phase_runtime import InitializationClient
                if not isinstance(self.client,InitializationClient):
                    self.client=InitializationClient(self.client,self.phase_runtime.initial_ticks)
            if town!='Town02':raise ValueError('UNAPPROVED_SCENARIO_MAP:'+str(town))
            # Official OpenScenarioConfiguration has already loaded its map.
            # Reject a wrong world before the base method changes settings/ticks.
            write=lambda name,data:(self.output/name).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
            record_session_phase(write,self.client,self.root,self.approval['run_id'],carla_api.__file__,
                                 'AFTER_SCENARIO_MAP_LOADING_BEFORE_ACTORS')
            if self.approval.get('initial_map_profile')=='M4Town02':
                current=self.client.get_world()
                self.lifecycle.record('INITIAL_MAP_EPISODE_CHECK','OBSERVED',
                    initial_world_id=self.initial_world_id,world_id=current.id,map_raw=current.get_map().name)
                if self.initial_world_id is None or current.id!=self.initial_world_id:
                    raise ValueError('UNEXPECTED_WORLD_RELOAD_BEFORE_SCENARIO')
            valid=super()._load_and_wait_for_world(town,ego_vehicles)
            if not valid:return False
            if same_world_session(self.approval):
                record_world_boundary(self.client,self.lifecycle,'WORLD_B_SR_INITIALIZED',
                    expected_id=self.initial_world_id,expected_map='Town02')
            self.runtime_parser=True
            def on_spawn(actor):
                if actor.attributes.get('role_name')=='hero':
                    # SR's own spawn call, before its first physics tick. Only
                    # full brake; normal core opens only after preparation.
                    self.lifecycle.call('CREATION_EGO_FULL_BRAKE',lambda:actor.apply_control(
                        carla_api.VehicleControl(throttle=0.,brake=1.,steer=0.)))
                    snapshot=self.world.get_snapshot()
                    self.lifecycle.record('EGO_SPAWN_RETURN','OBSERVED',actor_id=actor.id,
                        frame=snapshot.frame,timestamp_s=snapshot.timestamp.elapsed_seconds,
                        meaning='RPC spawn returned at this world frame; first physical snapshot follows SR tick')
            self.paced_world=PacedWorld(self.world,self.output,on_spawn=on_spawn if self.brake_only or same_world_session(self.approval) else None,
                registration_observer=lambda:sorted(a.id for _,a in provider.get_actors() if a is not None))
            self.world=self.paced_world
            provider.set_world(self.world)
            if self.weather_gate is None or weather_behavior_type is None:
                raise RuntimeError('WEATHER_NOT_VERIFIED:RUNTIME_GATE_NOT_BOUND')
            self.paced_world.bind_weather_owner(self.weather_gate,weather_behavior_type,
                self.root/'results/dependencies/scenario_runner-v0.9.16/srunner/scenariomanager/weather_sim.py',
                lambda:{key:getattr(py_trees.blackboard.Blackboard(),key,None)
                    for key in ('InitialWeather','InitialEnvironmentSettings')})
            if friction_action_type is not None:
                self.paced_world.bind_friction_owner(self.approval['run_id'],friction_action_type,
                    self.root/'results/dependencies/scenario_runner-v0.9.16/srunner/scenariomanager/scenarioatomics/atomic_behaviors.py',
                    lambda:(self.approval['run_id'],self.client.get_world().id,self.world is self.paced_world))
            return True

        def _prepare_ego_vehicles(self, vehicles):
            super()._prepare_ego_vehicles(vehicles)
            if len(self.ego_vehicles)!=1:raise RuntimeError('EXACTLY_ONE_SR_EGO_REQUIRED')
            actor=self.ego_vehicles[0]
            if self.brake_only or same_world_session(self.approval):
                self._provider_spawn_original=provider.request_new_actors
                def recorded_batch(*args,**kwargs):
                    snapshot=self.world.get_snapshot()
                    self.lifecycle.record('SR_ACTOR_BATCH_REQUEST','STARTED',frame=snapshot.frame,
                        timestamp_s=snapshot.timestamp.elapsed_seconds)
                    actors=self.lifecycle.call('SR_ACTOR_BATCH_SPAWN',lambda:self._provider_spawn_original(*args,**kwargs))
                    if same_world_session(self.approval):
                        record_world_boundary(self.client,self.lifecycle,'WORLD_C_EGO_LEAD_CREATED',
                            expected_id=self.initial_world_id,expected_map='Town02')
                    snapshot=self.world.get_snapshot()
                    for created in actors or []:
                        state=snapshot.find(created.id)
                        pose=state.get_transform() if state else created.get_transform()
                        velocity=state.get_velocity() if state else created.get_velocity()
                        self.lifecycle.record('SR_ACTOR_BATCH_FIRST_OBSERVATION','OBSERVED',actor_id=created.id,
                            role=created.attributes.get('role_name'),frame=snapshot.frame,
                            timestamp_s=snapshot.timestamp.elapsed_seconds,in_snapshot=state is not None,
                            position_m=[pose.location.x,pose.location.y,pose.location.z],
                            velocity_world_mps=[velocity.x,velocity.y,velocity.z],
                            meaning='First snapshot on official batch return, not a fabricated intra-batch creation timestamp')
                    return actors
                provider.request_new_actors=staticmethod(recorded_batch)
            def sensors(world,ego,folder):
                return BorrowedSensorLease(world,ego,folder,carla_api=carla_api,
                    project_root=self.root,session_id=self.approval['run_id'],backend=self.backend)
            if self.phase_diagnostic:
                self.phase_runtime.bind(self.approval['run_id'],self.world,actor,
                    requested_speed_mps=self.approval['requested_speed_kmh']/3.6)
            def actuator(world,ego,folder,validate):
                from .scenario_actuation import ScenarioActuation,ActuationCriteria
                from .scenario_preparation import ActorPreparation
                prep_config=json.loads((self.root/'config/scenarios/m4_town02_stationary_lead.json').read_text())
                if self.approval.get('phase_brake_profile')=='moving_crossing_stop_v1':
                    from .scenario_crossing_scene import preparation_config
                    prep_config=preparation_config(self.root,prep_config)
                route_config=json.loads((self.root/prep_config['route_file']).read_text())
                leads=[a for a in world.get_actors().filter('vehicle.*') if a.attributes.get('role_name')=='lead']
                if len(leads)!=1:raise RuntimeError('EXACTLY_ONE_SR_LEAD_REQUIRED')
                constructing=True
                def writer():
                    registry=getattr(py_trees.blackboard.Blackboard(),'ActorsWithController',{})
                    existing=registry.get(ego.id)
                    if constructing:return existing is None
                    hook=getattr(existing,'control_instance',None)
                    return getattr(getattr(hook,'loop',None),'session',None) is self.project_session
                route=(load_stationary_lead_layout(self.root)[1] if self.phase_diagnostic else
                       load_stationary_lead_bridge(self.root).follow.route)
                diagnostic=(dict(phase_contract=self.phase_runtime.child.phase,
                    phase_brake_profile=self.phase_runtime.profile) if self.phase_diagnostic else {})
                self.boundary=ScenarioActuation(world,ego,leads[0],route,
                    folder,carla_api=carla_api,session_id=self.approval['run_id'],
                    validate_session=lambda a:validate(),exclusive_writer_check=writer,
                    criteria=ActuationCriteria(**self.approval['criteria']),enabled=True,
                    preparation=ActorPreparation(prep_config,route_config['route'][0]['z_m']),brake_only=self.brake_only,
                    **diagnostic)
                self.boundary.arm(self.approval['run_id']);constructing=False
                if self.phase_diagnostic:self.phase_runtime.initial_ticks.phase=self.phase_runtime.child.phase
                return self.boundary
            session_factory=(self.phase_runtime.create_session if self.phase_diagnostic and
                hasattr(self.phase_runtime,'create_session') else ScenarioSession)
            def release_crossing(clock):
                from srunner.tools.openscenario_parser import ParameterRef
                provider.update_osc_global_params({'projectCrossingMove':1})
                value=provider.get_osc_global_param_value('projectCrossingMove')
                comparison=value==ParameterRef('1')
                self.lifecycle.record('OFFICIAL_SR_CROSSING_CONDITION','OBSERVED',
                    frame=clock.frame,simulation_time_s=clock.timestamp_s,parameter='projectCrossingMove',
                    stored_value=value,stored_type=type(value).__name__,official_numeric_comparison=comparison,
                    actual_movement='SEPARATE_GT_EVALUATION_REQUIRED')
                if type(value) is not int or not comparison:raise RuntimeError('CROSSING_RELEASE_CONDITION_NOT_MET')
            self.project_session=session_factory(self.approval['run_id'],self.world,provider.get_world,
                self.root,self.output/'sensors',sensors,expected_ego_id=actor.id,
                live_boundary_factory=actuator,actuation_approved=True,
                requested_speed_mps=self.approval['requested_speed_kmh']/3.6,
                lead_ready_timeout_s=self.approval['lead_ready_timeout_s'],brake_only=self.brake_only,
                weather_gate=self.weather_gate,
                **({'moving_start':lambda clock:self.lifecycle.call('OFFICIAL_SR_CROSSING_PARAMETER_RELEASE',
                    lambda:release_crossing(clock))}
                    if self.approval.get('phase_brake_profile')=='moving_crossing_stop_v1' else {}),
                diagnostic_complete=lambda:self.lifecycle.call('BRAKE_ONLY_SENSOR_COMPLETE_STOP_SR',self.manager.stop_scenario),
                follow_complete=lambda:self.lifecycle.call('FOLLOW_TERMINATION_STOP_SR',self.manager.stop_scenario),
                **(self.phase_runtime.session_options() if self.phase_diagnostic else {}))
            # View only; no ego/world control. Returned values recorded by supervisor.
            transform=actor.get_transform()
            self.world.get_spectator().set_transform(carla_api.Transform(
                transform.location+carla_api.Location(x=8.,z=6.),carla_api.Rotation(pitch=-20.,yaw=180.)))

        def _analyze_scenario(self,config):
            # No OSC criteria means no SR performance verdict. Project evaluation
            # explicitly needs sensor following + actual application + cleanup.
            return None

        def _cleanup(self):
            if self._cleanup_started:return
            self._cleanup_started=True
            if self._provider_spawn_original is not None:
                provider.request_new_actors=staticmethod(self._provider_spawn_original)
            if self.project_session and self.project_session.loop:
                try:self.lifecycle.call('PROJECT_LOOP_CLOSE',lambda:self.project_session.loop.close('SR_FINALIZATION'))
                except Exception as exc:self.cleanup_errors.append('PROJECT:'+str(exc))
            if self.phase_runtime:
                try:
                    result=self.lifecycle.call('PHASE_CORE_IO_CLOSE',self.phase_runtime.close)
                    if result.get('errors'):self.cleanup_errors.append('PHASE_CORE_NOT_CLOSED')
                except Exception as exc:self.cleanup_errors.append('PHASE_CORE:'+str(exc))
            if self.boundary and not self.boundary.closed:
                try:
                    self.boundary.emergency_stop('FINALIZATION:SR_CLEANUP')
                    self.boundary.close()
                except Exception as exc:self.cleanup_errors.append('BOUNDARY:'+str(exc))
            # Callbacks/control are stopped above. Close the owned worker before
            # SR destroys actors and execute() restores a possibly new World.
            if self.backend:
                try:self.lifecycle.call('PROJECT_WORKER_CLOSE',self.backend.close)
                except BaseException as exc:self.cleanup_errors.append('WORKER:'+str(exc))
            if self.manager:
                try:self.manager.cleanup()
                except Exception as exc:self.cleanup_errors.append('SR_MANAGER:'+str(exc))
            try:
                if any('time-out' in e.lower() or 'timed out' in e.lower() for e in self.cleanup_errors):
                    raise TimeoutError('Server unavailable during prior cleanup; no further SR RPC')
                # Official Provider owns both scenario vehicles. The runner's
                # secondary Ego-destroy loop must not retry the same ownership.
                # Intermediate observation is not the final removal verdict.
                # Only restore_world's same-World final check permits restoration.
                if self.ego_vehicles:
                    handles=[a for a in self.ego_vehicles if a is not None]
                    ego_ids={a.id for a in handles}
                    self.ego_vehicles=[]
                    current=self.lifecycle.call('SR_CLEANUP_GET_WORLD',self.client.get_world)
                    if self.world is not None and current.id!=self.world.id:
                        raise RuntimeError('WORLD_CHANGED_BEFORE_ACTOR_CLEANUP')
                    progress=actor_removal_readback(current,self.lifecycle,'SR_CLEANUP_READBACK',handles)
                    remaining=sorted(ego_ids & set(progress['actor_ids']))
                    progress.update(remaining_ego_ids=remaining,
                        status='PENDING_FINAL_READBACK' if remaining else 'EMPTY_AT_INTERMEDIATE_READBACK')
                    self.cleanup_progress=progress
                    self.lifecycle.record('SR_PROVIDER_EGO_REMOVAL_READBACK','OBSERVED',**progress)
                self.lifecycle.call('SR_RUNNER_CLEANUP',super()._cleanup)
            except BaseException as exc:self.cleanup_errors.append('SR_CLEANUP:'+str(exc))
            if self.project_session:self.project_session.close()
    return IntegratedRunner


def execute(root,output,approval,*,approval_path=None,preparation_path=None):
    """Called only after explicit CLI approval. Does not own/start the server."""
    validate_approval(approval)  # Before imports, process startup, or Client construction.
    proof=validate_preparation(root,preparation_path,approval,approval_path)
    if Path(output).resolve()!=Path(root).resolve()/'results/m4'/approval['run_id']:
        raise ValueError('WRONG_RUNTIME_OUTPUT_FOR_SESSION')
    with (Path(preparation_path).parent/'runtime-consumed.json').open('x',encoding='utf8') as permit:
        json.dump(proof,permit)
    live_owner=None
    if approval.get('phase_brake_profile') in ('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1'):
        from .scenario_live3_authority import claim_runtime
        live_owner=claim_runtime(root,approval,approval_path,Path(preparation_path).parent)
    from types import SimpleNamespace
    import carla
    import py_trees
    from scenario_runner import ScenarioRunner
    from srunner.scenariomanager.carla_data_provider import CarlaDataProvider
    from srunner.scenariomanager.scenarioatomics.atomic_behaviors import ChangeRoadFriction
    from srunner.scenariomanager.weather_sim import OSCWeatherBehavior
    from .scenario_detector_process import ScenarioDetectorProcess
    from .m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots
    from check_m4_detector_worker import stored_image

    root,output=Path(root).resolve(),Path(output).resolve()
    output.mkdir(parents=True,exist_ok=False)
    write=lambda name,data:(output/name).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf8')
    result={'run_id':approval['run_id'],'status':'INCOMPLETE','runtime_parser':'NOT_RUN',
        'actual_driving':'NOT_RUN','ros2_in_control_path':False,'errors':[],
        'pacing_scope':'SR manager ticks after world preparation; official initialization/batch ticks are not claimed paced',
        'server_exit':'EXTERNAL_CONFIRMATION_REQUIRED','ports':'EXTERNAL_CONFIRMATION_REQUIRED'}
    backend=runner=None;phase_runtime=None;before=None;old_values=None;restore=None;initial_actor_identity=None
    write('approval.json',approval)
    write('preparation-receipt.json',proof)
    source=root/'results/dependencies/scenario_runner-v0.9.16'
    try:
        revision=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
        if revision!=SR_COMMIT:raise ValueError('SR_SOURCE_PIN_MISMATCH')
        changed=subprocess.check_output(['git','-c','core.autocrlf=true','-C',str(source),'status','--porcelain'],text=True)
        if changed.strip():raise ValueError('OFFICIAL_SR_SOURCE_MODIFIED')
        paths=[root/'config/scenarios/m4_town02_stationary_lead.xosc',root/'config/scenarios/m4_town02_stationary_lead.json',
            root/WEATHER_CONFIG,
            root/'config/m1_route.json',*sorted((root/'src/autonomy').rglob('*.py')),root/'scripts/scenario_detector_worker.py',
            root/'scripts/run_m4_scenario.py']
        write('source-manifest.json',{'sr_commit':revision,'project_head':subprocess.check_output(['git','-C',str(root),'rev-parse','HEAD'],text=True).strip(),
            'files':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}})
        same_world_diagnostic=same_world_session(approval)
        if not same_world_diagnostic:
            backend=ScenarioDetectorProcess(root,approval['run_id'],output/'worker')
            # Saved warmup remains a legacy path; resume10 forbids its repetition.
            front=root/'results/m3/m3d2-20260927-stopped-lead-04/front'
            entry=json.loads((front/'images/inventory.jsonl').read_text().splitlines()[0])
            backend.warmup(stored_image(front,entry),iterations=10)
        if live_owner:
            from .scenario_live3_runtime import ActualLive3Runtime
            phase_runtime=ActualLive3Runtime(live_owner,output)
            result['ros2_in_control_path']=True
        xosc=prepare_xosc(root,output,approval['run_id'],follow_window=approval.get('scope')!='BRAKE_ONLY' and
            (live_owner is None or approval.get('scope') in ('REMOTE_FOLLOW_LIMITED','MOVING_CROSSING_STOP')),
            moving_crossing=approval.get('scope')=='MOVING_CROSSING_STOP')
        args=SimpleNamespace(host=approval['host'],port=approval['port'],timeout=10.,debug=False,sync=True,frameRate=20.,
            agent=None,agentConfig=None,waitForEgo=False,reloadWorld=False,trafficManagerPort=8000,trafficManagerSeed=2042,
            openscenario=str(xosc),openscenarioparams=None,openscenario2=None,route=None,scenario=None,record='',
            output=False,file=False,json=False,junit=False,outputDir=str(output),randomize=False,repetitions=1,
            additionalScenario='',configFile='',route_id=None)
        runner=runner_type(ScenarioRunner,CarlaDataProvider,py_trees,carla,ChangeRoadFriction,OSCWeatherBehavior,
            offline_phase_runtime=phase_runtime)(args,root,output,approval,backend)
        runner.client.set_timeout(10.)
        if same_world_diagnostic:
            runner.client=SameWorldClient(runner.client,runner.lifecycle,write)
            initial_identity=record_world_boundary(runner.client,runner.lifecycle,'WORLD_A_INITIAL_RPC')
            runner.initial_world_id=initial_identity['world_id']
        before=record_session_phase(write,runner.client,root,approval['run_id'],carla.__file__,
                                    'BEFORE_SCENARIO_MAP_LOADING')
        old_world=runner.client.get_world()
        if live_owner is not None and old_world.id!=proof.get('rpc_preparation_world_id'):
            raise ValueError('WORLD_CHANGED_SINCE_RPC_PREPARATION')
        if same_world_diagnostic and old_world.id!=runner.initial_world_id:
            raise ValueError('WORLD_CHANGED_DURING_INITIAL_CAPTURE')
        runner.initial_world_id=old_world.id
        old_values=(old_world.get_settings(),old_world.get_weather(),old_world.get_spectator().get_transform())
        initial_actor_identity={'map_raw':old_world.get_map().name,
            'world_id':old_world.id,'actors':[{'id':a.id,'type_id':a.type_id} for a in old_world.get_actors()]}
        write('world-before-full-identity.json',initial_actor_identity)
        runner.weather_gate=WeatherGate(root,output,approval['run_id'],old_world,runner.client.get_world,
                                       carla.WeatherParameters)
        old_world=None  # Preserve values only, not an old World handle across map loading.
        validate_initial_map_profile(before,approval.get('initial_map_profile','Legacy'))
        if same_world_diagnostic:
            # No saved RGB inference. Start only after the actual initial map gate.
            backend=ScenarioDetectorProcess(root,approval['run_id'],output/'worker')
            runner.backend=backend
            write('warmup-policy.json',{'saved_rgb_inference':'NOT_RUN','reason':'SAME_WORLD_DIAGNOSTIC_REUSE_PRIOR_EVIDENCE'})
        write('world-restoration.json',{'owner':'project_runtime_final_world_restore','ok':False,
                                       'status':'RESTORE_NOT_VERIFIED','last_stage':'SCENARIO_NOT_FINISHED'})
        result['official_runner_return']=bool(runner.run())
    except BaseException as exc:
        result['errors'].append(type(exc).__name__+':'+str(exc))
        import traceback
        (output/'exception.txt').write_text(traceback.format_exc(),encoding='utf8')
    finally:
        if runner:
            try:runner._cleanup()
            except BaseException as exc:result['errors'].append('CLEANUP:'+str(exc))
            result['runtime_parser']='PASS' if runner.runtime_parser else 'NOT_COMPLETED'
            result['errors'].extend(runner.cleanup_errors)
            restore=restore_world(runner.client,before,old_values,write,runner.lifecycle,
                lambda:SessionObserver(client_factory=lambda h,p:runner.client).snapshot(approval['host'],port=approval['port'],rpc_timeout_s=10.),
                lambda a,b:compare_snapshots(a,b,expected_map=before['map']),
                cleanup_progress=runner.cleanup_progress,
                initial_actor_identity=initial_actor_identity,
                expected_world_id=runner.initial_world_id if approval.get('initial_map_profile')=='M4Town02' else None,
                unavailable_reason=next((e for e in runner.cleanup_errors if 'time-out' in e.lower() or 'timed out' in e.lower()),None))
            result['remaining_actors']=restore.get('remaining_actors',{'unknown':[1]})
            result['all_new_actor_cleanup']=restore['all_new_actor_cleanup']
            if result['all_new_actor_cleanup']['status']!='PASS':
                result['errors'].append('ALL_NEW_ACTOR_CLEANUP_NOT_PASSED')
            if not restore['ok']:result['errors'].append(restore['status'])
            if runner.weather_gate:
                if restore['ok']:
                    try:runner.weather_gate.restored()
                    except Exception as exc:
                        restore.update(ok=False,status='RESTORE_NOT_VERIFIED_WEATHER',error=str(exc))
                        write('world-restoration.json',restore)
                        result['errors'].append(str(exc))
                result['weather_precheck']=runner.weather_gate.summary()
                if result['weather_precheck']['status']!='PASS':
                    result['errors'].append('WEATHER_NOT_VERIFIED')
            try:
                if runner.boundary:
                    result['normal_frames']=len(runner.boundary.normal_frames)
                    result['actual_driving']='EXERCISED' if runner.boundary.evaluation and runner.boundary.evaluation.moving else 'NOT_EXERCISED'
                    loop=getattr(runner.project_session,'loop',None)
                    sensors=getattr(loop,'cleanup',{}).get('sensors',{'errors':['NO_CLEANUP']})
                    if live_owner and approval['scope']=='PHASE_BRAKE_ONLY':
                        termination=getattr(getattr(loop,'termination',None),'result',None)
                        result.update(scope='PHASE_BRAKE_ONLY',actual_driving='NOT_RUN',live3_termination=termination,
                            live3_cleanup=getattr(phase_runtime,'cleanup',None),
                            diagnostic_requests=runner.boundary.diagnostic_requests,
                            diagnostic_confirmations=runner.boundary.diagnostic_confirmations)
                        if (not termination or termination.get('status')!='DIAGNOSTIC_COMPLETE' or
                                runner.boundary.diagnostic_requests!=3 or runner.boundary.diagnostic_confirmations!=3):
                            result['errors'].append('LIVE3_THREE_CYCLES_NOT_COMPLETE')
                        result['pending_evaluation']={'status':'NOT_RUN','reason':'NORMAL_FOLLOW_NOT_AUTHORIZED'}
                    elif live_owner and approval['scope'] in ('CONFLICT_STOP_DIAGNOSTIC','MOVING_CROSSING_STOP'):
                        termination=getattr(getattr(loop,'termination',None),'result',None)
                        result.update(scope=approval['scope'],actual_driving='NOT_RUN',
                            live3_termination=termination,diagnostic_requests=runner.boundary.normal_requests,
                            diagnostic_confirmations=runner.boundary.normal_confirmations,
                            actor_preparation=runner.boundary.preparation.summary(),
                            diagnostic_cleanup=getattr(loop,'cleanup',None))
                        if (not termination or termination.get('status')!='CONFLICT_STOP_COMPLETE' or
                                not 3<=runner.boundary.normal_requests<=approval['normal_cycles'] or
                                runner.boundary.normal_requests!=runner.boundary.normal_confirmations or
                                runner.boundary.abort_reason or not runner.boundary.preparation.ready):
                            result['errors'].append('CONFLICT_STOP_EVIDENCE_NOT_COMPLETE')
                        if runner.boundary.moving_crossing:result['crossing_motion']=runner.boundary.crossing_motion_summary()
                        result['pending_evaluation']={'status':'NOT_RUN','reason':'NORMAL_FOLLOW_NOT_AUTHORIZED'}
                    elif runner.brake_only:
                        result['actual_driving']='NOT_RUN'
                        result['scope']='BRAKE_ONLY'
                        result['actor_preparation']=runner.boundary.preparation.summary()
                        result['sensor_diagnostic']=getattr(loop,'sensor_diagnostic',None)
                        result['pending_evaluation']={'status':'NOT_RUN','reason':'NORMAL_FOLLOW_NOT_AUTHORIZED'}
                        result['diagnostic_cleanup']=getattr(loop,'cleanup',None)
                        if not runner.boundary.preparation.ready:result['errors'].append('ACTOR_PREPARATION_NOT_PASSED')
                        if not result['sensor_diagnostic']:result['errors'].append('LIVE_SENSOR_READINESS_NOT_PASSED')
                        if runner.boundary.abort_reason:result['errors'].append(runner.boundary.abort_reason)
                    else:
                        termination=getattr(getattr(loop,'termination',None),'result',None)
                        result['follow_termination']=termination
                        if not termination or termination.get('status')!='NORMAL_STOP_CANDIDATE':
                            result['errors'].append('FOLLOW_TERMINATION_NOT_NORMAL')
                        result['pending_evaluation']=runner.boundary.finish(owned_sensors_clean=sensors.get('errors')==[],
                            scenario_actors_clean=(result['all_new_actor_cleanup']['status']=='PASS'
                                and not any(result.get('remaining_actors',{'unknown':[1]}).values())),
                            world_restored=bool(restore and restore['ok']),runner_exit_ok=False,server_exit_ok=False,ports_released=False)
            except BaseException as exc:result['errors'].append('EVALUATION_FINALIZATION:'+str(exc))
            if runner.paced_world:
                result['errors'].extend(runner.paced_world.diagnostic_errors)
                try:runner.paced_world.close()
                except BaseException as exc:result['errors'].append('PACING_LOG_CLOSE:'+str(exc))
        if backend:
            try:
                worker=backend.close();result['worker_cleanup']=worker
                if worker.get('exit_code')!=0 or worker.get('alive') is not False or worker.get('failure') or worker.get('errors'):
                    result['errors'].append('WORKER_CLEANUP_NOT_NORMAL')
            except BaseException as exc:result['errors'].append('WORKER_CLOSE:'+str(exc))
        if live_owner and approval['scope']=='REMOTE_FOLLOW_LIMITED':
            result.update(scope='REMOTE_FOLLOW_LIMITED',ros2_in_control_path=True)
        if phase_runtime:
            cleanup=phase_runtime.close()
            result['live3_cleanup']=cleanup
            if cleanup.get('errors'):result['errors'].append('LIVE3_OWNER_CLEANUP_FAILED')
        if live_owner:
            try:live_owner.lease.check(cleanup=True)
            except RuntimeError as exc:result['errors'].append(str(exc))
        result['world_restored']=bool(restore and restore['ok'])
        if (result.get('weather_precheck',{}).get('status') in ('FAIL','NOT_VERIFIED')
                or any('WEATHER_NOT_VERIFIED' in e for e in result['errors'])):
            result['failure_classification']='ENVIRONMENT_PRECHECK_FAILURE'
            result['performance_evaluation']='NOT_EVALUATED_ENVIRONMENT_NOT_VERIFIED'
        result['status']='RUNTIME_COMPLETED_PENDING_EXTERNAL_CLEANUP' if not result['errors'] and result.get('official_runner_return') else 'FAILED_OR_INCOMPLETE'
        write('result.json',result)
    return result


def finalize_result(runtime, supervisor):
    """Join independent evidence after processes exit; never rewrite raw verdicts."""
    if not runtime.get('run_id') or runtime['run_id']!=supervisor.get('run_id'):
        raise ValueError('FINALIZATION_SESSION_MISMATCH')
    if runtime.get('scope') in ('PHASE_BRAKE_ONLY','CONFLICT_STOP_DIAGNOSTIC','MOVING_CROSSING_STOP'):
        from .scenario_live3_authority import finalize_live3
        return finalize_live3(runtime,supervisor)
    pending=runtime.get('pending_evaluation',{})
    checks=dict(pending.get('checks',{}))
    required={'criteria_approved','approached','moving','stop_hold','no_errors','has_samples',
        'owned_sensors_clean','scenario_actors_clean','world_restored','runner_exit_ok','server_exit_ok',
        'ports_released','no_gt_safety_intervention','no_abort','no_application_errors','initial_gap_confirmed',
        'collision_sensors_clean','final_gap_within_confirmed_range','normal_commands_confirmed',
        'no_readback_errors','final_brake_confirmed'}
    checks['complete_evaluation']=required<=set(checks)
    inventory=runtime.get('all_new_actor_cleanup',{})
    checks['all_new_actors_removed']=(inventory.get('status')=='PASS'
        and inventory.get('remaining_new_actors')==[])
    normal_status='RUNTIME_COMPLETED_PENDING_EXTERNAL_CLEANUP'
    worker=runtime.get('worker_cleanup',{})
    checks['worker_exited_normally']=(worker.get('exit_code')==0 and worker.get('alive') is False
        and worker.get('forced_kill') is False and not worker.get('failure') and worker.get('errors')==[])
    checks['runner_exit_ok']=(supervisor.get('runner_exit_code')==0 and supervisor.get('owned_wsl_exited') is True
        and runtime.get('status')==supervisor.get('runtime_status')==normal_status and runtime.get('errors')==[])
    checks['server_exit_ok']=(supervisor.get('server_exit_code')==0 and supervisor.get('supervisor_exit_code')==0
        and supervisor.get('server_identity_matched') is True and supervisor.get('forced_termination') is False)
    after=supervisor.get('after') or {}
    checks['ports_released']=after.get('processes')==[] and after.get('ports')==[]
    checks['supervisor_no_errors']=supervisor.get('errors')==[]
    checks['normal_run_exercised']=runtime.get('actual_driving')=='EXERCISED' and supervisor.get('normal_run_entered') is True
    termination=runtime.get('follow_termination') or {}
    checks['single_normal_termination']=(termination.get('status')=='NORMAL_STOP_CANDIDATE'
        and termination.get('brake_confirmed') is True and termination.get('follow')=='EXERCISED')
    if 'weather_precheck' in runtime:
        checks['weather_environment_verified']=runtime['weather_precheck']['status']=='PASS'
    if runtime.get('scope')=='REMOTE_FOLLOW_LIMITED':
        c=runtime.get('live3_cleanup') or {};remote=c.get('remote_core') or {}
        consumed=c.get('consumed') or {};core=c.get('core') or {}
        checks['remote_single_core']=bool(consumed) and all(type(v) is int and v==1 for v in consumed.values()) and remote.get('step_counts')==consumed
        checks['remote_acks']=c.get('ack_count')==3*len(consumed)
        checks['remote_closed']=(remote.get('status')=='PASS' and remote.get('stop_lf') is True and
            remote.get('errors')==[] and c.get('errors')==[] and
            core.get('worker',{}).get('status')=='PASS' and core.get('io',{}).get('status')=='PASS' and
            c.get('context',{}).get('status')=='PASS')
        checks['remote_in_control_path']=runtime.get('ros2_in_control_path') is True
    return {'run_id':runtime['run_id'],'status':'PASS' if all(v is True for v in checks.values()) else 'NOT_PASSED',
        'failure_classification':runtime.get('failure_classification'),
        'performance_evaluation':runtime.get('performance_evaluation','EXISTING_FUNCTIONAL_EVALUATION'),
        'checks':checks,'evaluation_errors':pending.get('errors',[]),'runtime_errors':runtime.get('errors',[]),
        'supervisor_errors':supervisor.get('errors',[]),'ros2_in_control_path':runtime.get('ros2_in_control_path',False),
        'scope':'ONE stopped-lead sensor-control trial only; not M4 completion or speed performance'}
