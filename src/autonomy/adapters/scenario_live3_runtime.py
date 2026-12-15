"""Live3 ports: offline doubles and separately sealed actual runtime ownership.

Import creates nothing. Only ActualLive3Runtime with a consumed supervisor lease
can create owned Context/core resources; a double lease grants no live authority.
"""
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
from threading import get_ident
from types import MappingProxyType

from .scenario_phase_runtime import OfflinePhaseRuntime, InitializationTicks
from .scenario_phase import PhaseGuard
from .scenario_ros2_node import _assemble_phase_services
from .scenario_worker import OwnedScenarioWorker
from ..ros2_contract import ScenarioBinding

from .scenario_live3_authority import PROFILE as LIVE3_PROFILE, FUNCTIONAL_PROFILE, FUNCTIONAL_PROFILES, STARTUP_PROFILES, LIVE_PROFILES, REMOTE_FOLLOW_PROFILE
from ..scenario_conflict import core_files
ACTUAL_BLOCK='LIVE3_ACTUAL_DISABLED_LIFETIME_AND_LAUNCH_AUTHORITY_REQUIRED'


def live3_source_paths(root):
    """Freeze local autonomy code and both production entry layers, not C7 logs."""
    root=Path(root)
    return tuple(sorted({p.relative_to(root).as_posix() for p in (root/'src/autonomy').rglob('*.py')} | {
        'scripts/run_m4_scenario.py','scripts/invoke_m4_scenario_session.ps1',
        'config/scenarios/m4_town02_stationary_lead.json','config/m1_route.json'}))


def assemble_live3_double_child(root,binding,role,*,requested_speed_mps,monotonic,
                                session_deadline,ros_api,worker=None,context=None,diagnostic_profile=None):
    """Explicit local-clock deadline; never uses C7's 40s or resets on PARK.

    This is an offline factory. Cross-process deadline transfer and a sealed
    actual authority must be supplied by a separately approved launcher later.
    """
    if ros_api is None:raise ValueError(ACTUAL_BLOCK)
    if role not in ('peer','core'):raise ValueError('LIVE3_ROLE')
    if role=='peer' and (worker is None or worker.session_id!=binding.session_id):
        raise ValueError('LIVE3_WORKER_BINDING')
    guard=PhaseGuard(monotonic,offline_only=True,diagnostic_profile=diagnostic_profile)
    guard.bind_session_deadline(session_deadline)
    return _assemble_phase_services(root,binding,role,guard,requested_speed_mps=requested_speed_mps,
        worker=worker,context=context,_test_api=ros_api)


class _DoubleWorldBinding:
    def __init__(self,runtime,world,ego,phase):
        self.runtime,self.world,self.ego,self.phase=runtime,world,ego,phase

    def check(self,world,phase):
        runtime=self.runtime
        if (world is not self.world or phase is not self.phase or runtime.child is None or
                runtime.child.phase is not phase or not phase.guard.offline_only or
                phase.guard.phase_test_authority is not None or phase.owner_thread!=get_ident() or
                getattr(world,'evidence_source',None)!='TEST_DOUBLE_NOT_CARLA' or
                world.id!=phase.binding.world_id or self.ego.id!=phase.binding.ego_id or
                self.ego.get_world().id!=world.id or runtime.binding!=phase.binding):
            raise ValueError('LIVE3_WORLD_OR_RUNTIME_BINDING')


def require_live3_double(world,phase):
    lease=getattr(phase,'live3_world_binding',None)
    if type(lease) is not _DoubleWorldBinding:raise ValueError(ACTUAL_BLOCK)
    lease.check(world,phase)


class Live3PhaseRuntime(OfflinePhaseRuntime):
    """Concrete SR integration with injectable owned-child and ROS ports.

    Actual launch intentionally closed. No default session/cleanup time budget:
    callers of this offline path must explicitly supply both in their clock.
    The child factory receives immutable source hashes and the same fixed bound.
    """
    offline_only=True

    def __init__(self,root,*,profile,run_id,source_manifest,session_deadline,
                 worker_close_timeout_s,ros_api,monotonic,child_factory,context=None):
        if ros_api is None:raise ValueError(ACTUAL_BLOCK)
        if (profile not in LIVE_PROFILES or not isinstance(run_id,str) or not run_id or
                not callable(monotonic) or not callable(child_factory)):
            raise ValueError('LIVE3_EXPLICIT_PORTS_REQUIRED')
        for value in (session_deadline,worker_close_timeout_s):
            if type(value) not in (float,int) or not math.isfinite(value) or value<=0:
                raise ValueError('LIVE3_FINITE_OWNER_BUDGET_REQUIRED')
        if session_deadline<=monotonic():raise ValueError('LIVE3_SESSION_EXPIRED')
        self.root=Path(root).resolve();self.profile=profile;self.run_id=run_id
        self.source_manifest=MappingProxyType(dict(source_manifest))
        self.verify_sources()
        self.session_deadline=session_deadline;self.worker_close_timeout_s=worker_close_timeout_s
        self.api,self.clock,self.child_factory,self.context=ros_api,monotonic,child_factory,context
        self.child=None;self.used=False;self.initial_ticks=InitializationTicks()

    def verify_sources(self):
        if set(self.source_manifest)!=set(live3_source_paths(self.root)):
            raise ValueError('LIVE3_SOURCE_SET_MISMATCH')
        for name,expected in self.source_manifest.items():
            if hashlib.sha256((self.root/name).read_bytes()).hexdigest()!=expected:
                raise ValueError('LIVE3_SOURCE_HASH_MISMATCH:'+name)

    def validate_selection(self,approval):
        from .scenario_live3_authority import scope_for
        if (approval.get('scope')!=scope_for(self.profile)['scope'] or
                approval.get('phase_brake_profile')!=self.profile or
                approval.get('run_id')!=self.run_id):
            raise ValueError('LIVE3_RUN_PROFILE_BINDING')
        self.verify_sources()

    def bind(self,session_id,world,ego,*,requested_speed_mps):
        if self.used:raise RuntimeError('PHASE_RUNTIME_ALREADY_BOUND')
        self.used=True  # A failed binding cannot authorize a retry.
        self.verify_sources()
        if session_id!=self.run_id:raise ValueError('LIVE3_RUN_SESSION_BINDING')
        if self.clock()>self.session_deadline:raise ValueError('LIVE3_SESSION_EXPIRED')
        if getattr(world,'evidence_source',None)!='TEST_DOUBLE_NOT_CARLA':raise ValueError(ACTUAL_BLOCK)
        current=world.get_actor(ego.id)
        if (current is None or current.id!=ego.id or current.type_id!=ego.type_id or
                ego.get_world().id!=world.id):raise ValueError('LIVE3_EGO_BINDING')
        files={name:self.source_manifest[name] for name in
            core_files(self.profile)}
        digest=hashlib.sha256(json.dumps(dict(files=files,requested_speed_mps=requested_speed_mps),
            sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        self.binding=ScenarioBinding(self.run_id,session_id,world.id,ego.id,digest)
        def create(session,worker,token):
            self.verify_sources()
            if self.clock()>self.session_deadline:raise RuntimeError('LIVE3_SESSION_EXPIRED')
            return self.child_factory(self.binding,session,worker,token,
                session_deadline=self.session_deadline,source_manifest=self.source_manifest,
                close_timeout_s=self.worker_close_timeout_s)
        worker=OwnedScenarioWorker(session_id,session_id+'-core',create,
            close_timeout_s=self.worker_close_timeout_s)
        self.child=assemble_live3_double_child(self.root,self.binding,'peer',requested_speed_mps=requested_speed_mps,
            monotonic=self.clock,session_deadline=self.session_deadline,ros_api=self.api,
            worker=worker,context=self.context,diagnostic_profile=self.profile)
        self.child.phase.live3_world_binding=_DoubleWorldBinding(self,world,ego,self.child.phase)
        if self.profile in STARTUP_PROFILES:self.child.phase.configure_startup(self.profile)
        try:world.bind_diagnostic_phase(self.child.phase,self.profile)
        except BaseException:
            self.child.close('RUNTIME_BIND_FAILURE');raise
        world.diagnostic_initial_ticks=self.initial_ticks
        self.proof=dict(status='CONNECTED_OFFLINE',profile=self.profile,binding=asdict(self.binding),
            actual='NOT_RUN',sensor_input='CURRENT_SESSION_ONLY',core_process_owner='SR_PARENT',
            source_manifest=dict(self.source_manifest),session_deadline=self.session_deadline,
            deadline_clock='EXPLICIT_LOCAL_TEST_CLOCK',actual_block=ACTUAL_BLOCK)
        return self.child

    def create_session(self,*args,**kwargs):
        """SR supplies its unchanged sensor/actuation/WeatherGate factories."""
        from .scenario_session import ScenarioSession
        options=self.session_options()
        expected_world=(self.owner.authority._world if hasattr(self,'owner') else
                        self.child.phase.live3_world_binding.world)
        if (len(args)<2 or args[0]!=self.run_id or args[1] is not expected_world):
            raise ValueError('LIVE3_SESSION_FACTORY_BINDING')
        for key,value in options.items():
            # Runtime owns these ports; callers cannot replace its single core.
            if key=='offline_backend_factory':
                if key in kwargs and kwargs[key] is not self._session_backend:
                    raise ValueError('LIVE3_SESSION_BACKEND_OVERRIDE')
            elif key in kwargs and kwargs[key]!=value:
                raise ValueError('LIVE3_SESSION_OPTION_OVERRIDE:'+key)
        kwargs.update(options)
        return ScenarioSession(*args,**kwargs)

    def session_options(self):
        if self.child is None:raise RuntimeError('PHASE_RUNTIME_NOT_BOUND')
        if not hasattr(self,'_session_backend'):
            self._session_backend=lambda *a:self.child.service
        return dict(backend='offline_remote',offline_backend_factory=self._session_backend,
            time_contract='sr_step_bound_v1',phase_contract=self.child.phase,phase_brake_profile=self.profile)


class ActualLive3Runtime(Live3PhaseRuntime):
    """Selected only by execute() after the consumed Windows owner lease."""
    offline_only=False

    def __init__(self,owner,output,*,context_factory=None,process_factory=None,assembler=None):
        from .scenario_live3_authority import RuntimeOwner,LIFETIME
        from .scenario_live3_process import ContextOwner,CoreProcessFactory,assemble_live_child
        if type(owner) is not RuntimeOwner:raise ValueError('LIVE3_RUNTIME_OWNER_REQUIRED')
        owner.lease.check()
        self.owner,self.root,self.run_id,self.profile=owner,owner.root,owner.approval['run_id'],owner.approval['phase_brake_profile']
        self.source_manifest=owner.approval['source_manifest'];self.output=Path(output)
        self.clock=owner.lease.clock;self.session_deadline=owner.lease.normal_until
        self.worker_close_timeout_s=LIFETIME['core_close_s']
        self.child=None;self.context_owner=None;self.used=False;self.closed=False;self.initial_ticks=InitializationTicks()
        self.context_factory=context_factory or ContextOwner;self.process_factory=process_factory or CoreProcessFactory
        self.assembler=assembler or assemble_live_child

    def verify_sources(self):
        from .scenario_live3_authority import verify_sources
        verify_sources(self.root,self.source_manifest)

    def validate_selection(self,approval):
        if approval!=self.owner.approval:raise ValueError('LIVE3_RUNTIME_APPROVAL_MISMATCH')
        self.verify_sources();self.owner.lease.check()

    def bind(self,session_id,world,ego,*,requested_speed_mps):
        if self.used:raise RuntimeError('PHASE_RUNTIME_ALREADY_BOUND')
        self.used=True;self.verify_sources()
        if session_id!=self.run_id or requested_speed_mps!=10/3.6:raise ValueError('LIVE3_RUNTIME_REQUEST')
        files={name:self.source_manifest[name] for name in
            core_files(self.profile)}
        digest=hashlib.sha256(json.dumps(dict(files=files,requested_speed_mps=requested_speed_mps),
            sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        self.binding=ScenarioBinding(self.run_id,session_id,world.id,ego.id,digest)
        authority=self.owner.bind(self.binding,world)
        try:
            self.context_owner=self.context_factory(self.root,'peer')
            self.core_process=self.process_factory(self.owner,self.output/'ros2-core')
            worker=OwnedScenarioWorker(session_id,session_id+'-core',
                lambda s,w,t:self.core_process(self.binding,s,w,t),close_timeout_s=self.worker_close_timeout_s)
            self.child=self.assembler(self.root,authority,worker=worker,context=self.context_owner.context)
            if self.profile in STARTUP_PROFILES:self.child.phase.configure_startup(self.profile)
            world.bind_diagnostic_phase(self.child.phase,self.profile);world.diagnostic_initial_ticks=self.initial_ticks
            self.child.io.trace=True
            from .scenario_live3_process import handshake
            from .scenario_live3_authority import SessionSourceCheckpoint
            self.source_checkpoint=SessionSourceCheckpoint(authority,clock=self.clock)
            start=self.child.service.start
            def start_once():
                def ready():
                    manifest=__import__('json').loads((self.core_process.folder/'manifest.json').read_text('utf8'))
                    handshake(self.child,manifest['nonce'],'peer',self.child.service.worker.check)
                return start(before_activate=ready)
            self.child.service.start=start_once
            observe=self.child.service.observe
            def current_source(*args,**kwargs):
                self.source_checkpoint.check();return observe(*args,**kwargs)
            self.child.service.observe=current_source
            self.proof=dict(profile=self.profile,binding=asdict(self.binding),actual='LIVE_RUNTIME',
                normal_until=authority.lease.normal_until,cleanup_until=authority.lease.cleanup_until,
                environment=self.context_owner.environment)
            return self.child
        except BaseException as exc:
            self.assembly_cleanup=getattr(exc,'phase_assembly_cleanup',None)
            self.close();raise

    def close(self):
        if self.closed:return self.cleanup
        self.closed=True;errors=[];core=None
        try:
            if self.child:
                core=self.child.close('LIVE3_RUNTIME_CLEANUP')
                errors.extend(core.get('errors',[]))
        except Exception as exc:errors.append('CORE:'+str(exc))
        context=None
        if self.context_owner:
            partial=getattr(self,'assembly_cleanup',None)
            io_closed=((partial is None or partial.get('io',{}).get('status')=='PASS') if self.child is None
                       else (core or {}).get('io',{}).get('status')=='PASS')
            context=self.context_owner.close(io_closed)
            if context['status']!='PASS':errors.append('CONTEXT_NOT_CLOSED')
        proof=None
        if self.child and self.child.service.worker.started:
            try:
                from .scenario_live3_authority import read
                proof=read(self.core_process.folder/'result.json')
                if (proof.get('pid')!=self.core_process.process.pid or proof.get('binding')!=asdict(self.binding) or proof.get('status')!='PASS' or
                        proof.get('stop_lf') is not True or proof.get('errors')!=[] or
                        proof.get('step_counts')!=self.child.service.tracker.consumed):
                    errors.append('LIVE3_CORE_PROOF_NOT_MATCHED')
            except Exception as exc:errors.append('LIVE3_CORE_PROOF_NOT_VERIFIED:'+str(exc))
        checkpoint=getattr(self,'source_checkpoint',None)
        if checkpoint:
            try:checkpoint.audit()
            except Exception as exc:errors.append('SOURCE_FINAL_AUDIT:'+str(exc))
        self.cleanup=dict(core=core,context=context,remote_core=proof,errors=errors,
            source_checkpoints=checkpoint.events if checkpoint else [],
            consumed=dict(self.child.service.tracker.consumed) if self.child else {},
            ack_count=len(self.child.phase.link.records) if self.child else 0)
        if self.owner.authority:self.owner.authority.closed=True
        if self.output.is_dir():
            from .scenario_live3_authority import write_new
            write_new(self.output/'live3-owner-cleanup.json',self.cleanup)
            if self.child:
                write_new(self.output/'live3-peer-events.json',self.child.io.events)
                write_new(self.output/'live3-phase-events.json',dict(events=self.child.phase.events,
                    startup=self.child.phase.startup_metrics,first_response=self.child.phase.first_response))
        return self.cleanup
