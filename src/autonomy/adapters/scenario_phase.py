"""Explicit OFFLINE SR step contract. No ROS/CARLA imports or extra tick owner.

The SR-side guard lock linearizes phase/permit/abort decisions. External calls
never run under it. An approved native call can already be in flight at abort;
this module does not claim to preempt it. Actual protocol remains disabled.
"""
from dataclasses import asdict, dataclass
import json
import math
from queue import Empty
from threading import get_ident, Thread
from functools import wraps

from .scenario_dds import SteadyGuard

CONTRACT = 'sr_step_bound_v1'
LEGACY = 'legacy'
BRAKE_CONFIRMATION_BUDGET_S = .2  # resume47 design value; not a physical stop bound


def latched_transition(method):
    """Latch after the short lock unwinds; never acquire it recursively."""
    @wraps(method)
    def guarded(self,*args,**kwargs):
        try:return method(self,*args,**kwargs)
        except Exception as exc:
            self.guard.abort(str(exc));raise
    return guarded


@dataclass(frozen=True)
class PhaseRecord:
    version: str
    binding: dict
    epoch: int
    frame: int
    request_id: str
    stage: str
    sender: str


def phase_wire(record):
    if (type(record) is not PhaseRecord or record.version != CONTRACT or
            type(record.epoch) is not int or record.epoch < 1 or
            type(record.frame) is not int or record.frame < 0 or
            type(record.request_id) is not str or
            record.stage not in ('PARK', 'BEGIN', 'END', 'ACK_PARK', 'ACK_BEGIN', 'ACK_END') or
            record.sender not in ('sr_owner', 'core')):
        raise ValueError('INVALID_PHASE_RECORD')
    # Reuse strict Scenario identity types (bool must not equal an integer ID).
    from ..ros2_contract import ScenarioBinding, _scenario_value, _scenario_binding
    _scenario_binding(_scenario_value(record.binding,ScenarioBinding,wire=True))
    return json.dumps(asdict(record), sort_keys=True, separators=(',', ':'), allow_nan=False)


def read_phase(wire, binding):
    if type(wire) is not str or len(wire) > 4096:raise ValueError('INVALID_PHASE_WIRE')
    def unique(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('DUPLICATE_PHASE_KEY')
            out[k]=v
        return out
    value=json.loads(wire, object_pairs_hook=unique)
    record=PhaseRecord(**value)
    phase_wire(record)
    if record.binding != asdict(binding):raise ValueError('PHASE_BINDING_MISMATCH')
    return record


class PhaseGuard(SteadyGuard):
    """Same admission and consume lock; explicit fixed phase deadline instead
    of the legacy inter-consume stream anchor. Exactly `>` remains expiration.
    """
    time_contract=CONTRACT

    def __init__(self, monotonic, *, offline_only=False, test_authority=None, live_authority=None, diagnostic_profile=None):
        self.phase_live_authority=live_authority
        self.phase_test_authority=test_authority
        if offline_only is not True:
            from .scenario_live3_authority import require_guard
            require_guard(self)
        self.offline_only=offline_only is True
        super().__init__(monotonic)
        from .scenario_live3_authority import FUNCTIONAL_V2_PROFILE,LIVE_PROFILES
        profile=live_authority.approval['phase_brake_profile'] if live_authority else diagnostic_profile
        self.profile=profile
        if diagnostic_profile is not None and (not offline_only or test_authority is not None or diagnostic_profile not in LIVE_PROFILES):
            raise ValueError('DIAGNOSTIC_TIME_AUTHORITY_REQUIRED')
        # Immutable by public API; profile is fixed before either participant starts.
        self._cycle_budget_s=10. if profile==FUNCTIONAL_V2_PROFILE else .2
        self.phase_owner=None
        self.deadline=None
        self.deadline_kind=None
        self.session_deadline=None

    @property
    def cycle_budget_s(self):return self._cycle_budget_s

    def bind_session_deadline(self, deadline):
        """Bind an existing owner's finite session budget once, before startup.

        Not a renewable idle lease and not a replacement for CYCLE/PREPARE.
        The test factory supplies its existing case/authority expiry.
        """
        with self.lock:
            now=self._check()
            if (self.session_deadline is not None or self.started or self.deadline is not None or
                    type(deadline) not in (int,float) or not math.isfinite(deadline) or deadline<=now):
                raise ValueError('INVALID_CORE_SESSION_BOUND')
            self.session_deadline=deadline

    def _trip(self, reason, now):
        first=self.reason is None
        # Anchor at the SR process's latch, not the caller's old observation.
        local=self.monotonic() if first else now
        super()._trip(reason,local)
        owner=self.phase_owner
        if first and isinstance(owner,PhaseContract):owner.abort_locked(local,reason)

    def start(self):
        """Reuse this guard's single monitor; keep watching the recovery deadline.
        It only latches evidence. No SR callback, apply, tick or cleanup here.
        """
        if self.started or self.closed:raise RuntimeError('MONITOR_START_ALREADY_ATTEMPTED')
        self.started=True
        def monitor():
            while not self.stop.wait(.05):
                try:self.check()
                except Exception:
                    with self.lock:
                        p=self.phase_owner
                        if not isinstance(p,PhaseContract) or p.brake is None:return
                        try:p._brake_check_locked()
                        except RuntimeError:return
                        if p.brake['status'] in ('CONFIRMED','NOT_VERIFIED'):return
        self.thread=Thread(target=monitor,name='scenario-steady-monitor',daemon=True)
        self.thread.start()

    def _check(self):
        p=self.phase_owner
        if isinstance(p,PhaseContract) and p.terminal and not self.fault.is_set():
            return p._brake_check_locked()
        now=self.monotonic()
        if (type(now) not in (int,float) or not math.isfinite(now) or now < 0 or
                (self.last_wall is not None and now < self.last_wall)):
            self._trip('INVALID_MONOTONIC_CLOCK', self.last_wall)
        else:
            self.last_wall=now
            if self.deadline is not None and now > self.deadline:
                self._trip(self.deadline_kind+'_DEADLINE', now)
                self.fault_deadline=self.deadline
            elif self.pending is not None and now-self.pending > self.cycle_budget_s:
                self._trip('REPLY_TIMEOUT', now)
            elif self.session_deadline is not None and now>self.session_deadline:
                self._trip('SESSION_DEADLINE',now)
                self.fault_deadline=self.session_deadline
        if self.fault.is_set():raise RuntimeError(self.reason)
        return now

    def complete(self):
        with self.lock:
            self._check()
            if self.pending is None:raise RuntimeError('GUARD_NO_PENDING_REQUEST')
            self.pending=None;self._admission=None
            # Never renew the BEGIN deadline on reply enqueue.

    def validate_request_locked(self, request):
        p=self.phase_owner
        if p is None:raise RuntimeError('MISSING_PHASE_OWNER')
        p.validate_request_locked(request)

    def consumed_locked(self, reply):
        p=self.phase_owner
        if not isinstance(p, PhaseContract):raise RuntimeError('NOT_SR_PHASE_OWNER')
        p.validate_request_locked(reply)
        p.stage='PROPOSAL';p.command=reply.command
        p._event('CONSUMED_PROPOSAL')


class RemotePhase:
    """Core-local lease. Its clock is never subtracted from the owner clock.
    Late remote BEGIN cannot extend the authoritative SR deadline. Local END
    completion requires ACK publication return, not merely receiving END.
    """
    def __init__(self, binding, guard):
        if type(guard) is not PhaseGuard or guard.phase_owner is not None:
            raise ValueError('EXCLUSIVE_PHASE_GUARD_REQUIRED')
        self.binding,self.guard=binding,guard
        self.epoch=0;self.frame=None;self.request_id='';self.stage='STARTUP'
        guard.phase_owner=self

    def validate_request_locked(self, request):
        if (self.stage != 'REQUEST' or request.binding != self.binding or
                request.clock.frame != self.frame or request.request_id != self.request_id):
            raise RuntimeError('REMOTE_PHASE_REQUEST_MISMATCH')

    def receive(self, wire):
        try:
            r=read_phase(wire,self.binding)  # decode outside guard lock
            with self.guard.lock:
                now=self.guard._check()
                if r.sender != 'sr_owner' or self.guard.pending is not None:
                    raise RuntimeError('PHASE_SENDER_OR_PENDING')
                if r.stage == 'PARK':
                    if (self.stage not in ('STARTUP','COMPLETE') or r.epoch != self.epoch+1 or
                            (self.frame is not None and r.frame != self.frame+1) or r.request_id):
                        raise RuntimeError('PHASE_PARK_ORDER')
                    self.epoch,self.frame,self.request_id=r.epoch,r.frame,''
                    self.stage='PREPARE';self.guard.deadline=now+2.;self.guard.deadline_kind='PREPARE'
                elif r.stage == 'BEGIN':
                    if (self.stage != 'PREPARE' or (r.epoch,r.frame)!=(self.epoch,self.frame) or not r.request_id):
                        raise RuntimeError('PHASE_BEGIN_ORDER')
                    self.stage='REQUEST';self.request_id=r.request_id
                    self.guard.deadline=now+self.guard.cycle_budget_s;self.guard.deadline_kind='CYCLE'
                elif r.stage == 'END':
                    if (self.stage != 'REQUEST' or (r.epoch,r.frame,r.request_id) !=
                            (self.epoch,self.frame,self.request_id)):
                        raise RuntimeError('PHASE_END_ORDER')
                    self.stage='END_ACK_PENDING'  # keep CYCLE through ACK publication
                else:raise RuntimeError('UNEXPECTED_PHASE_ACK')
            return phase_wire(PhaseRecord(CONTRACT,asdict(self.binding),r.epoch,r.frame,
                                          r.request_id,'ACK_'+r.stage,'core'))
        except Exception as exc:
            self.guard.abort(str(exc));raise

    @latched_transition
    def end_ack_published(self, record):
        """Called only by the transport after successful native publish return.

        SR ACK consumption has its own unchanged deadline. No renewed control
        authority is created here. Late/failed publication stays fail-closed.
        """
        with self.guard.lock:
            self.guard._check()
            if (self.stage!='END_ACK_PENDING' or record.stage!='ACK_END' or record.sender!='core' or
                    record.binding!=asdict(self.binding) or
                    (record.epoch,record.frame,record.request_id)!=(self.epoch,self.frame,self.request_id) or
                    self.guard.pending is not None):
                raise RuntimeError('END_ACK_COMPLETION_MISMATCH')
            if self.guard.session_deadline is None:raise RuntimeError('CORE_SESSION_BOUND_REQUIRED')
            self.stage='COMPLETE'
            self.guard.deadline=None;self.guard.deadline_kind=None


class OfflinePhaseLink:
    """Explicit substitute for external transport; real codec/receiver/ACK path.
    This is not a DDS implementation. Never accepted by actual IO factories.
    """
    offline_only=True
    def __init__(self, remote):self.remote=remote;self.records=[]
    def exchange(self, wire, wait):
        wait.check()
        response=self.remote.receive(wire)
        record=read_phase(response,self.remote.binding)
        if record.stage=='ACK_END':self.remote.end_ack_published(record)
        wait.check()
        self.records.append((wire,response))
        return response


class PhaseWait:
    """Cooperative owner waits: one fixed budget; no model preemption claim."""
    def __init__(self, phase):self.phase=phase
    def check(self):return self.phase.check_live()
    def remaining(self):
        now=self.check()
        return max(0.,self.phase.guard.deadline-now)
    def get(self, queue, deadline, monotonic):
        while True:
            self.check()
            local_remaining=deadline-monotonic()
            if local_remaining <= 0:raise Empty
            try:value=queue.get(timeout=min(.05,local_remaining,self.remaining()))
            except Empty:continue
            self.check();return value


class PhaseDetectorWait:
    """Per-call adapter for the existing detector protocol; no shared mutation."""
    def __init__(self,backend,wait):self.backend,self.wait=backend,wait
    def __getattr__(self,name):return getattr(self.backend,name)
    def detect(self,image):
        self.wait.check()
        result=self.backend.detect(image,phase_wait=self.wait)
        self.wait.check()
        return result


class PhaseContract:
    """Single SR-owner authority. All success state writes use guard.lock.
    Receipts are produced by bound PacedWorld/ScenarioActuation methods, not
    supplied as booleans by the caller. External World remains a test double.
    """
    def __init__(self, binding, guard, link, *, offline_only=False):
        test=getattr(guard,'phase_live_authority',None) or getattr(guard,'phase_test_authority',None)
        if test is not None:
            from .scenario_live3_authority import require_guard
            require_guard(guard,binding,'peer')
            if getattr(getattr(link,'io',None),'guard',None) is not guard:
                raise ValueError('PHASE_TEST_LINK_AUTHORITY')
        if ((offline_only is not True and test is None) or type(guard) is not PhaseGuard or
                guard.phase_owner is not None or (getattr(link,'offline_only',False) is not True and test is None)):
            raise ValueError('EXPLICIT_OFFLINE_PHASE_DEPENDENCIES_REQUIRED')
        self.binding,self.guard,self.link=binding,guard,link
        guard.phase_owner=self
        self.stage='STARTUP';self.epoch=0;self.frame=None;self.clock=None;self.request_id=''
        self.command=None;self.events=[];self.owner_thread=get_ident()
        self.world=None;self.boundary=None;self.peer=None
        self.tick_receipt=None;self.inflight=None;self.bootstrap_readback=None
        self.closed=False;self.ack_expected=None;self.ack_used=set()
        self.wait=PhaseWait(self)
        self.recovery='NOT_REQUESTED'
        self.brake=None;self.apply_inflight=None;self.owner_abort_callback=None
        self.tick_native_started=False
        self.terminal=False;self.startup_deadline=None;self.diagnostic_apply=None
        self.diagnostic_bootstrap_ticks={'ACTOR_PREPARATION':0,'SENSOR_PREPARATION':0}
        self.failure_owner=None;self.deferred_resources=[]
        self.functional_startup=False;self.startup_finished=False;self.first_response=None
        self.startup_metrics={}

    def configure_startup(self,profile):
        from .scenario_live3_authority import STARTUP_PROFILES
        self._owner()
        if self.startup_deadline is not None or self.guard.started or self.functional_startup:
            raise ValueError('STARTUP_POLICY_ALREADY_FIXED')
        if profile not in STARTUP_PROFILES:raise ValueError('UNKNOWN_STARTUP_POLICY')
        if self.guard.phase_live_authority is not None:
            if self.guard.phase_live_authority.approval['phase_brake_profile']!=profile:
                raise ValueError('STARTUP_POLICY_AUTHORITY_MISMATCH')
        elif not self.guard.offline_only or self.guard.phase_test_authority is not None:
            raise ValueError('STARTUP_POLICY_AUTHORITY_REQUIRED')
        bound=self.guard.session_deadline
        if bound is None or not 0<bound-self.guard.monotonic()<=580:
            raise ValueError('STARTUP_FIXED_OWNER_BUDGET_REQUIRED')
        self.functional_startup=True

    def response_deadline(self,started,timeout):
        self.check_live()
        if not self.functional_startup or self.startup_finished or self.first_response is not None:
            return started+timeout
        # A long first wait is allowed only after an actual bound brake readback.
        b=self.boundary;r=b.confirmed_control if b else None
        if (self.failure_owner is None or self.stage!='STARTUP' or self.bootstrap_readback is None
                or not r or r['readback_clock']!=asdict(self.bootstrap_readback)
                or r['actual']['throttle']!=0. or r['actual']['brake']!=1.
                or self._world_clock()!=self.bootstrap_readback):
            self.fail('FUNCTIONAL_STARTUP_BRAKE_PROOF_REQUIRED')
        prep=getattr(b,'preparation',None)
        if prep is not None and not prep.ready:self.fail('FUNCTIONAL_ACTOR_NOT_SETTLED')
        self.first_response={'anchor_s':started,'legacy_deadline_s':started+timeout,
                             'deadline_s':self.guard.session_deadline,'status':'WAITING'}
        self._event('FUNCTIONAL_FIRST_REQUEST',observed_s=started,remaining_s=self.guard.session_deadline-started)
        return self.guard.session_deadline

    def response_finished(self,started,success):
        if self.first_response and self.first_response['anchor_s']==started:
            now=self.guard.monotonic();elapsed=now-started
            self.first_response.update(status='SUCCESS' if success else 'FAILED',elapsed_s=elapsed,
                                      legacy_first_request_2s_met=elapsed<=2.)
            self._event('FUNCTIONAL_FIRST_RESPONSE',observed_s=now,success=success)

    def startup_ready(self):
        self.check_live()
        if self.functional_startup and not self.startup_finished:
            now=self.guard.monotonic();self.startup_finished=True
            self.startup_metrics.update(elapsed_s=now-self.startup_metrics['anchor_s'],
                legacy_startup_prepare_2s_met=now<=self.startup_metrics['legacy_deadline_s'])
            # The next fresh observation returns to the ordinary fixed PREPARE budget.
            self.startup_deadline=now+2.;self.guard.deadline=self.startup_deadline
            self.guard.deadline_kind='PREPARE';self._event('FUNCTIONAL_STARTUP_READY',observed_s=now)

    def defer_failure(self,resource,reason):
        if self.failure_owner is None or self.closed:return False
        self._owner();self.guard.abort(reason)
        if resource not in self.deferred_resources:self.deferred_resources.append(resource)
        self._event('FAILURE_TO_SR_OWNER',observed_s=self.guard.monotonic(),reason=reason)
        return True

    def close_deferred(self):
        self._owner();results=[]
        if self.brake is None or self.confirmation()['status'] not in ('CONFIRMED','NOT_VERIFIED'):
            self.fail_confirmation('CLEANUP_BEFORE_BRAKE_VERDICT')
        resources,self.deferred_resources=self.deferred_resources,[]
        for resource in resources:
            try:results.append(resource.close())
            except BaseException as exc:results.append({'errors':[type(exc).__name__+':'+str(exc)]})
        return results

    def startup_prepare(self):
        self._owner()
        with self.guard.lock:
            now=self.guard._check()
            if self.stage!='STARTUP' or self.startup_deadline is not None:
                raise RuntimeError('STARTUP_PREPARE_ALREADY_STARTED')
            self.startup_metrics={'anchor_s':now,'legacy_deadline_s':now+2.,
                'owner_deadline_s':self.guard.session_deadline,'legacy_startup_prepare_2s_met':None}
            self.startup_deadline=self.guard.session_deadline if self.functional_startup else now+2.
            self.guard.deadline=self.startup_deadline;self.guard.deadline_kind='PREPARE'
            self._event('STARTUP_PREPARE_BUDGET_STARTED')

    def terminal_stop(self,reason='DIAGNOSTIC_COMPLETE'):
        """Normal diagnostic end: no fabricated Abort, no repeated recovery budget."""
        self._owner()
        with self.guard.lock:
            if reason!='DIAGNOSTIC_COMPLETE' and not (reason=='NORMAL_STOP_CANDIDATE' and
                    getattr(self.boundary,'remote_follow',False)) and not (
                    reason=='CONFLICT_STOP_COMPLETE' and getattr(self.boundary,'conflict_stop',False)):
                raise RuntimeError('TERMINAL_SCOPE_MISMATCH')
            if self.terminal:return
            now=self.guard._check()
            if self.stage!='COMPLETE' or self.inflight or self.apply_inflight or self.brake:
                raise RuntimeError('TERMINAL_STOP_ORDER')
            self.terminal=True
            self.abort_locked(now,reason)
            self.brake.update(kind='TERMINAL',stop_s=now,abort_s=None)
            self.stage='TERMINAL_BRAKE'
            self._event('NORMAL_TERMINAL_BRAKE_REQUESTED')

    @latched_transition
    def diagnostic_override(self,proposal,final,clock):
        self._owner();self.check_live()
        from ..m2_readiness import brake_candidate
        with self.guard.lock:
            self.guard._check()
            if (not getattr(self.boundary,'phase_brake_only',False) or self.stage!='PROPOSAL'
                    or self.diagnostic_apply is not None or proposal!=self.command
                    or clock!=self.clock or final!=brake_candidate(clock)):
                raise RuntimeError('INVALID_DIAGNOSTIC_OVERRIDE')
            self.diagnostic_apply=(self.epoch,self.request_id,clock,proposal,final)
            self._event('DIAGNOSTIC_OVERRIDE_BOUND',proposal=asdict(proposal),final=asdict(final))

    def abort_locked(self,now,reason):
        """Guard lock held. No RPC, callback, file IO or second authority."""
        if self.brake is not None:return
        valid=type(now) in (int,float) and math.isfinite(now) and now>=0
        self.brake=dict(binding=asdict(self.binding),epoch=self.epoch,frame=self.frame,
            request_id=self.request_id,abort_s=now if valid else None,
            deadline=now+BRAKE_CONFIRMATION_BUDGET_S if valid else None,
            reason=reason,status='WAIT_BRAKE' if valid else 'NOT_VERIFIED',error=None,
            clock=None,command=None,api_returned=False,tick_used=False,readback=None)
        self.command=None;self.ack_expected=None
        self.recovery=self.brake['status']
        self._event('NORMAL_TERMINAL_AUTHORITY_REVOKED' if self.terminal else 'LOCAL_ABORT_AUTHORITY_REVOKED',
                    abort=dict(self.brake))

    def _brake_check_locked(self):
        b=self.brake;now=self.guard.monotonic()
        if b is None:raise RuntimeError('NO_LOCAL_ABORT')
        if (type(now) not in (int,float) or not math.isfinite(now) or
                b['deadline'] is None or now<b.get('stop_s',b['abort_s']) or
                (self.guard.last_wall is not None and now<self.guard.last_wall)):
            self._brake_fail_locked('INVALID_RECOVERY_CLOCK');raise RuntimeError('INVALID_RECOVERY_CLOCK')
        self.guard.last_wall=now
        if b['status']=='NOT_VERIFIED':raise RuntimeError(b['error'] or 'BRAKE_NOT_VERIFIED')
        if b['status']=='CONFIRMED':return now
        if now>b['deadline']:
            self._brake_fail_locked('BRAKE_CONFIRMATION_TIMEOUT');raise RuntimeError('BRAKE_CONFIRMATION_TIMEOUT')
        if b['binding']!=asdict(self.binding) or b['epoch']!=self.epoch:
            self._brake_fail_locked('BRAKE_BINDING_CHANGED');raise RuntimeError('BRAKE_BINDING_CHANGED')
        return now

    def _brake_fail_locked(self,reason):
        if self.brake and self.brake['status'] not in ('CONFIRMED','NOT_VERIFIED'):
            self.brake.update(status='NOT_VERIFIED',error=reason)
            self.recovery='NOT_VERIFIED';self._event('BRAKE_CONFIRMATION_FAILED',error=reason)

    def fail_confirmation(self,reason):
        with self.guard.lock:self._brake_fail_locked(reason)

    def confirmation(self):
        with self.guard.lock:
            if self.brake and self.brake['status'] not in ('CONFIRMED','NOT_VERIFIED'):
                try:self._brake_check_locked()
                except RuntimeError:pass
            return None if self.brake is None else dict(self.brake)

    def owner_tick_failure(self,reason):
        """Only the returning SR owner can stop its manager; monitor never ticks."""
        self._owner();self.guard.abort(str(reason))
        if self.owner_abort_callback:self.owner_abort_callback(str(reason))
        self.fail_confirmation(str(reason))

    def apply_failed(self,reason):
        # API exception does not prove non-delivery. Retain the in-flight marker.
        self.guard.abort('COMMAND_RPC:'+str(reason))
        self.fail_confirmation('NOT_VERIFIED_COMMAND_PROGRESS:'+str(reason))

    def tick_timeout(self,args,kwargs):
        """CARLA per-call frame-wait argument only; NOT the tick-cue RPC timeout."""
        if not self.inflight or self.inflight[2]!='BRAKE':return args,kwargs
        with self.guard.lock:
            remaining=max(0.,self.brake['deadline']-self._brake_check_locked())
            if len(args)>1 or (args and kwargs) or set(kwargs)-{'seconds'}:
                raise RuntimeError('INVALID_TICK_TIMEOUT_ARGUMENTS')
            original=args[0] if args else kwargs.get('seconds',remaining)
            if type(original) not in (int,float) or not math.isfinite(original) or original<0:
                raise RuntimeError('INVALID_TICK_TIMEOUT')
            # CARLA 0.9.16 World::Tick replaces zero *integer milliseconds*
            # with the global networking timeout. Never accidentally select it.
            bounded=min(original,remaining)
            if bounded<.001:raise RuntimeError('NOT_VERIFIED_NATIVE_TIMEOUT_RESOLUTION')
            self._event('BRAKE_TICK_FRAME_WAIT_BOUND',remaining_s=remaining)
            return (),{'seconds':bounded}

    def tick_call_start(self):
        with self.guard.lock:
            if self.inflight is None or self.tick_native_started:raise RuntimeError('TICK_NATIVE_CALL_ORDER')
            if self.inflight[2]=='BRAKE':self._brake_check_locked()
            else:self.guard._check()
            self.tick_native_started=True;self._event('TICK_NATIVE_CALL_ENTERED')

    def tick_not_issued(self):
        with self.guard.lock:
            if self.inflight is not None and not self.tick_native_started:
                self._event('TICK_PERMIT_REVOKED_BEFORE_NATIVE');self.inflight=None

    def before_readback(self):
        self._owner()
        with self.guard.lock:
            if self.guard.fault.is_set() or self.terminal:self._brake_check_locked()
            else:self.guard._check()

    @property
    def state(self):
        if self.closed:return 'CLOSED'
        return 'ABORT' if self.guard.fault.is_set() else self.stage

    def _event(self,event,**kw):
        import os
        self.events.append(dict(event=event,stage=self.stage,epoch=self.epoch,frame=self.frame,
            request_id=self.request_id,local_s=self.guard.last_wall,deadline=self.guard.deadline,
            pid=os.getpid(),thread_id=get_ident(),clock_domain='PROCESS_MONOTONIC',binding=asdict(self.binding),
            owner='SR_OWNER',expected_next_frame=None if self.frame is None else self.frame+1,**kw))

    def fail(self,reason):
        self.guard.abort(reason)
        raise RuntimeError(reason)

    def _owner(self):
        if get_ident()!=self.owner_thread:self.fail('PHASE_OWNER_THREAD_MISMATCH')

    def bind_world(self, world):
        self._owner()
        if self.guard.phase_test_authority is not None:self.guard.phase_test_authority.world(world)
        if self.guard.phase_live_authority is not None:self.guard.phase_live_authority.world(world)
        if self.world is not None or world.id != self.binding.world_id:self.fail('PHASE_WORLD_BINDING')
        self.world=world

    def bind_boundary(self, boundary):
        self._owner()
        if self.guard.phase_test_authority is not None:
            from m4_phase_test_world import API
            self.guard.phase_test_authority.world(boundary.world)
            if boundary.api is not API:self.fail('PHASE_TEST_ACTUATION_API_REQUIRED')
        if (self.boundary is not None or boundary.world is not self.world or
                boundary.session_id!=self.binding.session_id or boundary.ego_id!=self.binding.ego_id):
            self.fail('PHASE_ACTUATOR_BINDING')
        self.boundary=boundary

    def bind_peer(self, peer):
        if self.peer is not None or peer.binding != self.binding or peer.guard is not self.guard:
            self.fail('PHASE_PEER_BINDING')
        self.peer=peer

    def _world_clock(self):
        # Native snapshot/settings and ownership checks deliberately outside lock.
        if self.world is None or self.boundary is None:self.fail('MISSING_PHASE_OWNERS')
        self.boundary._binding()
        if self.world.id != self.binding.world_id:self.fail('PHASE_WORLD_CHANGED')
        s=self.world.get_snapshot()
        from ..sensor_contract import SimulationClock
        return SimulationClock(s.timestamp.elapsed_seconds,s.frame)

    @latched_transition
    def check_live(self):
        self._owner()
        if self.terminal:raise RuntimeError('TERMINAL_NORMAL_FLOW_CLOSED')
        now=self.guard.check()
        if self.closed:self.fail('PHASE_CLOSED')
        if self.peer is None:self.fail('MISSING_PHASE_PEER')
        try:self.peer.worker.check()
        except Exception as exc:self.fail(str(exc))
        if not self.peer.io.ready():self.fail('DDS_PEER_GRAPH_CHANGED')
        if self.stage not in ('STARTUP','READBACK','COMPLETE') and self.inflight is None:
            if self._world_clock()!=self.clock:self.fail('PHASE_SNAPSHOT_CHANGED')
        return self.guard.check()  # include external identity/worker query latency

    def _message(self,stage):
        return PhaseRecord(CONTRACT,asdict(self.binding),self.epoch,self.frame,
                           self.request_id,stage,'sr_owner')

    def _roundtrip(self, stage):
        request=self._message(stage)
        with self.guard.lock:
            self.guard._check();self.ack_expected=request
        response=self.link.exchange(phase_wire(request),self.wait)
        self.accept_ack(response)

    def accept_ack(self, wire):
        try:
            ack=read_phase(wire,self.binding)
            with self.guard.lock:
                self.guard._check();r=self.ack_expected
                key=(ack.epoch,ack.stage)
                if (r is None or ack != PhaseRecord(CONTRACT,r.binding,r.epoch,r.frame,
                        r.request_id,'ACK_'+r.stage,'core') or key in self.ack_used):
                    raise RuntimeError('PHASE_ACK_MISMATCH_OR_DUPLICATE')
                self.ack_used.add(key);self.ack_expected=None;self._event(ack.stage)
        except Exception as exc:self.fail(str(exc))

    @latched_transition
    def prepare(self,clock):
        self._owner()
        with self.guard.lock:
            now=self.guard._check()
            if (self.stage not in ('STARTUP','COMPLETE') or self.inflight is not None or
                    self.tick_receipt is None or self.tick_receipt['frame']!=clock.frame or
                    self.bootstrap_readback!=clock or self.guard.pending is not None or
                    (self.frame is not None and clock.frame!=self.frame+1)):
                raise RuntimeError('PREPARE_EVIDENCE_OR_REENTRY')
            # Receipt/readback eligibility first; the live proof query itself is
            # part of the same 2s, not an uncovered pre-PREPARE blocking wait.
            self.stage='PREPARE_VERIFY'
            self.guard.deadline=self.startup_deadline if self.epoch==0 and self.startup_deadline is not None else now+2.
            self.guard.deadline_kind='PREPARE'
            self._event('PREPARE_BUDGET_STARTED')
        live=self._world_clock()
        with self.guard.lock:
            self.guard._check()
            if live!=clock:raise RuntimeError('PREPARE_LIVE_SNAPSHOT_MISMATCH')
            self.epoch+=1;self.frame=clock.frame;self.clock=clock;self.request_id='';self.command=None
            self.stage='PREPARE';self.diagnostic_apply=None
            self._event('PREPARE_STARTED')
        self._roundtrip('PARK')

    @latched_transition
    def begin_request(self,request_id,clock):
        self.check_live()
        with self.guard.lock:
            now=self.guard._check()
            if self.stage!='PREPARE' or self.ack_expected is not None or clock!=self.clock:
                raise RuntimeError('PHASE_REQUEST_ORDER')
            self.request_id=request_id;self.stage='REQUEST'
            self.guard.deadline=now+self.guard.cycle_budget_s;self.guard.deadline_kind='CYCLE'
            self._event('REQUEST_STARTED')
        self._roundtrip('BEGIN')  # budget already running before codec, queue, ACK

    def validate_request_locked(self,request):
        if (self.stage!='REQUEST' or request.binding!=self.binding or
                request.request_id!=self.request_id or request.clock!=self.clock):
            raise RuntimeError('PHASE_REQUEST_BINDING')

    @latched_transition
    def before_apply(self,command,clock,normal):
        self._owner()
        if normal:self.check_live()
        elif self.guard.fault.is_set() or self.terminal:
            with self.guard.lock:self._brake_check_locked()
        live=self._world_clock()
        with self.guard.lock:
            if self.closed or self.apply_inflight is not None:raise RuntimeError('COMMAND_OWNER_CLOSED_OR_IN_FLIGHT')
            if normal:
                self.guard._check()
                diagnostic=self.diagnostic_apply
                matched=(diagnostic is not None and diagnostic==(self.epoch,self.request_id,clock,self.command,command))
                if self.stage!='PROPOSAL' or clock!=self.clock or live!=clock or (command!=self.command and not matched):
                    raise RuntimeError('PHASE_APPLY_PERMIT')
                if getattr(self.boundary,'phase_brake_only',False) and not matched:
                    raise RuntimeError('DIAGNOSTIC_OVERRIDE_REQUIRED')
                if getattr(self.boundary,'remote_follow',False) and (
                        matched or self.guard.cycle_budget_s!=.2 or self.epoch>361 or command!=self.command):
                    raise RuntimeError('REMOTE_FOLLOW_APPLY_PERMIT')
                if getattr(self.boundary,'conflict_stop',False) and (
                        matched or self.guard.cycle_budget_s!=.2 or self.epoch>(40 if getattr(self.boundary,'moving_crossing',False) else 20) or
                        command!=self.command or (command.throttle,command.brake,command.steer)!=(0.,1.,0.)):
                    raise RuntimeError('CONFLICT_STOP_APPLY_PERMIT')
                self.stage='APPLY_IN_FLIGHT';self._event('APPLY_AUTHORIZED')
            else:
                if command.throttle!=0. or command.brake!=1. or live!=clock or self.inflight is not None:
                    raise RuntimeError('UNVERIFIED_BRAKE_BOUNDARY')
                if self.guard.fault.is_set() or self.terminal:
                    self._brake_check_locked()
                    if self.brake['status']!='WAIT_BRAKE':raise RuntimeError('BRAKE_ALREADY_REQUESTED')
                    self.brake.update(status='APPLY_IN_FLIGHT',clock=asdict(clock),command=asdict(command))
                self._event('BRAKE_AUTHORIZED')
            self.apply_inflight=(clock,normal)

    @latched_transition
    def after_apply(self,clock,normal):
        with self.guard.lock:
            if self.apply_inflight!=(clock,normal):raise RuntimeError('COMMAND_RETURN_MISMATCH')
            self.apply_inflight=None
            if normal:
                self.guard._check()
                if self.stage!='APPLY_IN_FLIGHT':raise RuntimeError('PHASE_APPLY_RETURN_ORDER')
                self.stage='APPLIED';self._event('APPLY_RETURNED_TICK_AVAILABLE')
            elif self.brake is not None:
                self.brake['api_returned']=True
                self._event('BRAKE_API_RETURNED',observed_s=self.guard.monotonic())
                self._brake_check_locked()
                self.brake['status']='BRAKE_APPLIED';self.recovery='BRAKE_APPLIED'

    @latched_transition
    def before_tick(self,port):
        self._owner()
        with self.guard.lock:
            if self.guard.fault.is_set() or self.terminal:self._brake_check_locked()
            else:self.guard._check()
        clock=self._world_clock()
        if self.stage=='APPLIED' and not self.guard.fault.is_set():self.check_live()
        with self.guard.lock:
            if (self.closed or port is not self.world or self.inflight is not None or self.apply_inflight is not None):
                raise RuntimeError('TICK_OWNERSHIP_OR_IN_FLIGHT')
            if self.guard.fault.is_set() or self.terminal:
                self._brake_check_locked();b=self.brake;p=self.boundary.pending_control
                if (b['status']!='BRAKE_APPLIED' or b['tick_used'] or b['clock']!=asdict(clock) or
                        not p or p['clock']!=b['clock'] or p['command']!=b['command'] or not p['api_returned']):
                    raise RuntimeError('NO_SINGLE_BRAKE_TICK_PERMIT')
                b.update(tick_used=True,status='TICK_IN_FLIGHT');self.recovery='TICK_IN_FLIGHT'
                self.inflight=(self.epoch,clock,'BRAKE');self.tick_native_started=False
                self._event('BRAKE_TICK_AUTHORIZED')
                return
            self.guard._check()
            if self.stage=='STARTUP':
                p=self.boundary.pending_control
                if (not p or p['clock']!=asdict(clock) or p['command']['throttle']!=0. or
                        p['command']['brake']!=1. or not p['api_returned']):
                    raise RuntimeError('BOOTSTRAP_BRAKE_REQUIRED')
                if getattr(self.boundary,'phase_enabled',getattr(self.boundary,'phase_brake_only',False)):
                    preparation=getattr(self.boundary,'preparation',None)
                    category=('ACTOR_PREPARATION' if preparation is not None and not preparation.ready
                              else 'SENSOR_PREPARATION')
                    if self.diagnostic_bootstrap_ticks[category]>=40:
                        raise RuntimeError('DIAGNOSTIC_BOOTSTRAP_TICK_BUDGET:'+category)
                    self.diagnostic_bootstrap_ticks[category]+=1
                    self._event('DIAGNOSTIC_BOOTSTRAP_TICK',category=category,
                        count=self.diagnostic_bootstrap_ticks[category])
                kind='BOOTSTRAP'
            elif self.stage=='APPLIED' and clock==self.clock:kind='NORMAL'
            else:raise RuntimeError('NO_SINGLE_TICK_PERMIT')
            self.inflight=(self.epoch,clock,kind);self.stage='TICK_IN_FLIGHT' if kind=='NORMAL' else 'STARTUP'
            self.tick_native_started=False
            self._event('TICK_AUTHORIZED',kind=kind)

    @latched_transition
    def tick_returned(self,port,frame):
        with self.guard.lock:
            if self.inflight and self.inflight[2]=='BRAKE':
                self._event('BRAKE_TICK_RETURN_OBSERVED',observed_s=self.guard.monotonic(),returned_frame=frame)
                try:self._brake_check_locked()
                except RuntimeError:
                    # Native returned, but do not start another settings RPC
                    # after expiry merely to make a late snapshot look verified.
                    self.inflight=None;self.tick_native_started=False
                    self._event('LATE_BRAKE_RETURN_SNAPSHOT_NOT_VERIFIED');raise
        live=self._world_clock()
        with self.guard.lock:
            sent=self.inflight
            if (port is not self.world or sent is None or not self.tick_native_started or
                    frame!=sent[1].frame+1 or live.frame!=frame or
                    not math.isclose(live.timestamp_s-sent[1].timestamp_s,.05,rel_tol=0,abs_tol=1e-7)):
                raise RuntimeError('TICK_RETURN_MISMATCH')
            self.inflight=None;self.tick_native_started=False
            self.tick_receipt=dict(frame=frame,epoch=sent[0],kind=sent[2])
            self._event('TICK_RETURNED',returned_frame=frame)
            if sent[2]=='BRAKE':
                self._brake_check_locked();self.brake['status']='READBACK';self.recovery='READBACK'
                return
            try:self.guard._check()
            except RuntimeError:
                if sent[2]!='NORMAL':raise
                # Known completed NORMAL tick is not a brake receipt. Return to
                # SR's next tree step for the owner brake; no second call here.
                self.stage='ABORT_RETURNED';self._event('NORMAL_TICK_RETURNED_AFTER_ABORT')
                return
            if sent[2]=='NORMAL':self.stage='READBACK'

    def tick_failed(self,reason):
        # Keep in-flight marker: unknown whether the engine advanced. No retry.
        self.recovery='NOT_VERIFIED_TICK_PROGRESS';self.guard.abort('TICK_RPC:'+str(reason))
        self.fail_confirmation('NOT_VERIFIED_TICK_PROGRESS:'+str(reason))

    @latched_transition
    def readback(self,boundary,clock):
        self._owner()
        with self.guard.lock:
            if self.guard.fault.is_set() or self.terminal:
                b=self.brake
                self._event('ABORT_READBACK_OBSERVED',readback_frame=clock.frame,observed_s=self.guard.monotonic())
                self._brake_check_locked()
                r=boundary.confirmed_control
                if (boundary is not self.boundary or self.inflight is not None or self.tick_receipt is None or
                        self.tick_receipt!={'frame':clock.frame,'epoch':b['epoch'],'kind':'BRAKE'} or
                        b['status']!='READBACK' or not r or r['request_clock']!=b['clock'] or
                        r['readback_clock']!=asdict(clock) or clock.frame!=b['clock']['frame']+1 or
                        r['actual']['throttle']!=0. or r['actual']['brake']!=1.):
                    self._brake_fail_locked('BRAKE_READBACK_BINDING');raise RuntimeError('BRAKE_READBACK_BINDING')
                b.update(status='CONFIRMED',readback=r,confirmed_s=self.guard.last_wall)
                self.recovery='CONFIRMED';self._event('BRAKE_COMMAND_CONFIRMED_NOT_PHYSICAL_STOP')
                return
            self.guard._check()
            if (boundary is not self.boundary or self.inflight is not None or self.tick_receipt is None or
                    self.tick_receipt['frame']!=clock.frame or self.stage not in ('STARTUP','READBACK')):
                raise RuntimeError('PHASE_READBACK_ORDER')
            self.bootstrap_readback=clock;self._event('READBACK_VERIFIED',readback_frame=clock.frame)
            normal=self.stage=='READBACK'
        if normal:
            self._roundtrip('END')  # no unbudgeted PARK/ACK gap after consume
            with self.guard.lock:
                self.guard._check();self.stage='COMPLETE';self._event('CYCLE_COMPLETE')

    def close(self):
        with self.guard.lock:
            self.guard._trip('PHASE_CLOSED',self.guard.monotonic())
            self._brake_fail_locked('CLOSED_BEFORE_CONFIRMATION');self.closed=True
