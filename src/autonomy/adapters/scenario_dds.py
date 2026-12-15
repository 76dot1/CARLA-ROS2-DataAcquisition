"""Scenario DDS ports: no CARLA, actuator, ROS clock or process launcher.

I/O and core operations never hold the watchdog lock. The tracker has one
caller (the SR/test owner), callbacks only enqueue. Actual runtime selection
remains disabled; importing this module does not import rclpy.
"""
from dataclasses import asdict
import hashlib
import json
import math
from queue import Queue, Empty, Full
from threading import Event, Lock, Thread, current_thread
import time

from .scenario_backend import RequestTracker, ScenarioCoreEndpoint, WATCHDOG_S
from ..ros2_contract import ScenarioRequest
from ..m3_follow import ControlAdmissionError


def scenario_namespace(binding):
    value=json.dumps(asdict(binding),sort_keys=True,separators=(',',':'),allow_nan=False)
    return '/m4_scenario/s_'+hashlib.sha256(value.encode()).hexdigest()


class _CoreAdmission:
    """One decoded outstanding request, authorized by the receiver's guard.

    Linearization: _check + stage commit under the same short lock as abort.
    No decode, core calculation, callback, I/O or wait is performed under it.
    An admitted stage can be descheduled/overrun; its result is still guarded.
    """
    def __init__(self, guard, request, step_counts):
        self.guard,self.request=guard,request
        self.step_counts=step_counts
        self.core_at=None;self.step_at=None

    def _enter(self, stage):
        g=self.guard
        with g.lock:
            try:
                now=g._check()
                if g.pending is None or g._admission is not self:
                    g._trip('ADMISSION_NOT_OUTSTANDING',now)
                elif (stage=='core' and self.core_at is not None) or (stage=='step' and
                        (self.core_at is None or self.step_at is not None)):
                    g._trip('ADMISSION_STAGE_ORDER',now)
                # Refresh after state checks; this check/commit is the logical start.
                now=g._check()
                if stage=='core':self.core_at=now
                else:
                    self.step_at=now
                    self.step_counts[self.request.request_id]=1
            except RuntimeError as exc:
                raise ControlAdmissionError(str(exc)) from exc

    def enter_core(self):self._enter('core')
    def enter_step(self):self._enter('step')


class SteadyGuard:
    """Independent .05s wall monitor; .2s threshold, no ROS timer/executor.

The Python/OS scheduler is not hard real-time. A process/native call holding
the GIL indefinitely requires an external owned-process supervisor.
"""
    def __init__(self, monotonic=time.monotonic):
        self.monotonic=monotonic
        self.lock=Lock();self.fault=Event();self.stop=Event()
        self.reason=None;self.fault_wall=None;self.last_wall=None;self.fault_deadline=None
        self.anchor=None;self.pending=None;self.thread=None;self.started=False
        self.closed=False
        self._admission=None

    def _trip(self, reason, now):
        if self.reason is None:
            self.reason,self.fault_wall=reason,now
            base=self.anchor if reason=='STREAM_TIMEOUT' else (self.pending if self.pending is not None else self.anchor)
            self.fault_deadline=None if base is None else base+WATCHDOG_S
        self.fault.set()

    def _check(self):
        now=self.monotonic()
        if (type(now) not in (float,int) or not math.isfinite(now) or now<0
                or (self.last_wall is not None and now<self.last_wall)):
            self._trip('INVALID_MONOTONIC_CLOCK',self.last_wall)
        else:
            self.last_wall=now
            if self.pending is not None and now-self.pending>WATCHDOG_S:
                self._trip('REPLY_TIMEOUT',now)
            elif self.anchor is not None and now-self.anchor>WATCHDOG_S:
                self._trip('STREAM_TIMEOUT',now)
        if self.fault.is_set():raise RuntimeError(self.reason)
        return now

    def check(self):
        with self.lock:return self._check()

    def arm(self, at=None):
        with self.lock:
            now=self._check()
            if self.anchor is not None:raise RuntimeError('GUARD_ALREADY_ARMED')
            if at is not None and (not math.isfinite(at) or at>now or at<0):
                self._trip('INVALID_LOCAL_ARRIVAL_TIME',now);raise RuntimeError(self.reason)
            self.anchor=now if at is None else at
            self._check()

    def begin(self, at=None):
        with self.lock:
            now=self._check()
            if self.anchor is None or self.pending is not None:
                self._trip('GUARD_REQUEST_STATE',now);raise RuntimeError(self.reason)
            if at is not None and (not math.isfinite(at) or at>now or at<0):
                self._trip('INVALID_LOCAL_ARRIVAL_TIME',now);raise RuntimeError(self.reason)
            self.pending=now if at is None else at
            self._admission=None
            self._check()

    def admission(self, request, step_counts):
        """After decode, bind exactly once without renewing either deadline."""
        with self.lock:
            now=self._check()
            if self.pending is None or self._admission is not None:
                self._trip('GUARD_ADMISSION_STATE',now);raise RuntimeError(self.reason)
            if getattr(self,'time_contract','legacy') != 'legacy':
                self.validate_request_locked(request)
            self._admission=_CoreAdmission(self,request,step_counts)
            return self._admission

    def complete(self):
        with self.lock:
            now=self._check()
            if self.pending is None:raise RuntimeError('GUARD_NO_PENDING_REQUEST')
            self.anchor=now;self.pending=None;self._admission=None

    def commit_consume(self, tracker, reply):
        """Peer-only linearization: latest check + tracker/guard commit, one lock.

        RequestTracker has one owner, not another lock. abort/close latch this
        same guard before touching tracker state. Do not call public guard or
        tracker poll/abort methods here: the lock is deliberately non-reentrant.
        A committed result still needs the peer's final return check.
        """
        with self.lock:
            try:
                self._check()
                if (tracker._consume_guard is not self or self.pending is None or
                        self.pending != tracker.sent_wall):
                    raise RuntimeError('GUARD_NO_PENDING_REQUEST')
                if tracker.state != 'RUNNING':
                    raise RuntimeError(tracker.reason or 'SESSION_'+tracker.state)
                request=tracker.pending
                if (tracker.phase != 'RECEIVED' or request is None or reply is None or
                        reply is not tracker.reply):
                    raise RuntimeError('REPLY_NOT_AVAILABLE_OR_CONSUMED')
                if (request.binding != tracker.binding or reply.binding != tracker.binding or
                        request.request_id != reply.request_id or request.clock != reply.clock):
                    raise RuntimeError('scenario reply/request correlation mismatch')
                if reply.request_id in tracker.consumed:
                    raise RuntimeError('DUPLICATE_OR_UNSOLICITED_REPLY')
                # Linearization time: no abort latch can interleave with these
                # bounded success writes. No post-commit clock read can undo them.
                now=self._check()
                if tracker.last_wall is not None and now < tracker.last_wall:
                    raise RuntimeError('INVALID_MONOTONIC_CLOCK')
                if now-tracker.sent_wall > getattr(self,'cycle_budget_s',WATCHDOG_S):raise RuntimeError('REPLY_TIMEOUT')
                phased=getattr(self,'time_contract','legacy') != 'legacy'
                if not phased and now-tracker.anchor > WATCHDOG_S:raise RuntimeError('STREAM_TIMEOUT')
                if phased:self.consumed_locked(reply)
                result=tracker._commit_consume(reply,now)
                if not phased:self.anchor=now
                self.pending=None;self._admission=None
                return result
            except Exception as exc:
                self._trip(str(exc),self.last_wall)
                raise

    def abort(self, reason):
        with self.lock:self._trip(reason,self.monotonic())

    def start(self):
        if self.started or self.closed:raise RuntimeError('MONITOR_START_ALREADY_ATTEMPTED')
        self.started=True
        def monitor():
            while not self.stop.wait(.05):
                try:self.check()
                except Exception:return  # fault stays latched, does not call ROS.
        self.thread=Thread(target=monitor,name='scenario-steady-monitor',daemon=True)
        self.thread.start()

    def close(self):
        with self.lock:
            self.closed=True;self._trip('SESSION_CLOSED',self.monotonic())
        self.stop.set()
        if self.thread and self.thread is not current_thread():self.thread.join(.2)
        return dict(status='THREAD_TIMEOUT' if self.thread and self.thread.is_alive() else 'CLOSED',
                    reason=self.reason,fault_wall=self.fault_wall)


class ScenarioRosIO:
    """Bounded rclpy I/O owned by one dedicated executor thread.

publish may block in middleware; it never runs on the tracker/watchdog thread.
Shutdown does not destroy a node concurrently with a stuck publish/callback.
"""
    def __init__(self, binding, role, guard, *, api, context, use_sim_time=False, api_double=False):
        if role not in ('peer','core'):raise ValueError('UNKNOWN_SCENARIO_ROS_ROLE')
        if getattr(guard,'time_contract','legacy')!='legacy' and api_double is not True:
            from .scenario_live3_authority import require_guard
            require_guard(guard,binding,role)
        self.binding,self.role,self.guard=binding,role,guard
        self.offline_only=api_double
        self.namespace=scenario_namespace(binding)
        self.tx=Queue(maxsize=1);self.rx=Queue(maxsize=1)
        self.stop=Event();self.thread=None;self.started=False;self.closed=False
        self.String=api.String;self.events=[];self.trace=False
        self.phase=None
        self.node=api.Node('scenario_'+role,namespace=self.namespace,context=context,
            use_global_arguments=False,parameter_overrides=[api.Parameter('use_sim_time',value=use_sim_time)])
        self.executor=api.SingleThreadedExecutor(context=context)
        self.pub_topic='request' if role=='peer' else 'reply'
        self.sub_topic='reply' if role=='peer' else 'request'
        try:
            qos=api.QoSProfile(history=api.HistoryPolicy.KEEP_LAST,depth=1,
                reliability=api.ReliabilityPolicy.RELIABLE,durability=api.DurabilityPolicy.VOLATILE)
            self.publisher=self.node.create_publisher(api.String,self.pub_topic,qos)
            self.subscription=self.node.create_subscription(api.String,self.sub_topic,self.receive,qos)
            if getattr(guard,'time_contract','legacy')=='sr_step_bound_v1':
                from .scenario_phase_dds import PhaseChannels
                self.phase=PhaseChannels(self,api,qos)
            self.executor.add_node(self.node)
        except BaseException:
            self.node.destroy_node();raise

    def record(self, event, **fields):
        # Optional bounded-test diagnostics: memory only, no disk or parsing in callbacks.
        if self.trace:self.events.append(dict(event=event,local_s=self.guard.monotonic(),**fields))

    def receive(self, msg):
        # No core.step, ROS publish, synchronous response wait or tracker mutation.
        try:
            at=self.guard.check()
            if self.closed:raise RuntimeError('IO_CLOSED')
            if type(msg.data) is not str or len(msg.data)>65536:raise ValueError('INVALID_WIRE')
            self.rx.put_nowait((msg.data,at))
            self.record('receive',wire=msg.data,callback_s=at)
        except Full:self.guard.abort('RECEIVE_QUEUE_OVERFLOW')
        except Exception as exc:self.guard.abort(str(exc))

    def send(self, wire):
        self.guard.check()
        if self.closed or type(wire) is not str or len(wire)>65536:raise RuntimeError('INVALID_SEND')
        try:self.tx.put_nowait(wire)
        except Full:
            self.guard.abort('SEND_QUEUE_OVERFLOW');raise RuntimeError(self.guard.reason)
        return True

    def take(self):
        self.guard.check()
        try:return self.rx.get_nowait()
        except Empty:return None

    def ready(self):
        return (self.publisher.get_subscription_count()==1 and self.node.count_publishers(self.sub_topic)==1
                and (self.phase is None or self.phase.ready()))

    def pump_once(self):
        try:
            if self.closed:return
            if self.phase is not None and self.guard.fault.is_set():self.phase.publish_once()
            self.guard.check()
            # No unmatched graph is accepted after activation; loss is latched.
            if self.guard.anchor is not None and not self.ready():raise RuntimeError('DDS_PEER_GRAPH_CHANGED')
            if self.phase is not None:self.phase.publish_once()
            try:wire=self.tx.get_nowait()
            except Empty:wire=None
            if wire is not None:
                self.guard.check()
                started=self.guard.monotonic()
                self.record('publish_start',wire=wire)
                self.publisher.publish(self.String(data=wire))
                self.record('publish_end',wire=wire)
                self.events.append(dict(event='publish_return',local_start_s=started,
                    local_duration_s=self.guard.monotonic()-started))
                self.guard.check()  # A delayed publication cannot renew the guard.
            self.executor.spin_once(timeout_sec=.005)
        except Exception as exc:self.guard.abort('IO:'+str(exc))

    def start(self):
        if self.started or self.closed:raise RuntimeError('IO_START_ALREADY_ATTEMPTED')
        self.started=True
        def spin():
            while not self.stop.is_set():
                if self.guard.fault.is_set():
                    # At most one queued rejection; no normal work after fault.
                    if self.phase is not None and not self.phase.tx.empty():self.pump_once()
                    break
                self.pump_once()
        self.thread=Thread(target=spin,name='scenario-dds-io',daemon=True)
        self.thread.start()

    def wait(self, seconds):
        self.guard.fault.wait(min(.005,max(.000001,seconds)))

    def close(self):
        if self.closed:return self.cleanup
        self.closed=True;self.stop.set();self.guard.abort('IO_CLOSED')
        phase_pending=self.phase.close() if self.phase is not None else None
        if self.thread and self.thread is not current_thread():self.thread.join(1.)
        errors=[]
        if self.thread and self.thread.is_alive():
            errors.append('IO_THREAD_NOT_EXITED_NODE_NOT_DESTROYED')
        else:
            try:
                if self.executor.shutdown(timeout_sec=.2) is not True:errors.append('EXECUTOR_SHUTDOWN_NOT_CONFIRMED')
            except Exception as exc:errors.append('EXECUTOR:'+str(exc))
            if not errors:
                try:self.executor.remove_node(self.node);self.node.destroy_node()
                except Exception as exc:errors.append('NODE:'+str(exc))
        self.cleanup=dict(status='FAIL' if errors else 'PASS',errors=errors)
        if phase_pending is not None:self.cleanup['phase_discarded']=phase_pending
        return self.cleanup


class ScenarioDdsPeer:
    """SR/test-owner thread API, not callable from an executor callback.

Actual peer is deliberately rejected by ScenarioSession in this phase. Owned
process hooks are supplied by the future approved test supervisor.
"""
    def __init__(self, binding, io, worker, *, time_contract='legacy'):
        if io.role!='peer' or io.binding!=binding or worker.session_id!=binding.session_id:
            raise ValueError('DDS_PEER_BINDING_MISMATCH')
        self.binding,self.io,self.worker=binding,io,worker
        self.guard=io.guard;self.offline_only=io.offline_only
        if time_contract not in ('legacy','sr_step_bound_v1') or time_contract!=getattr(io.guard,'time_contract','legacy'):
            raise ValueError('EXPLICIT_TIME_CONTRACT_MISMATCH')
        self.phase_contract=None
        if time_contract!='legacy':
            from .scenario_phase import PhaseContract
            if io.offline_only is not True:
                from .scenario_live3_authority import require_guard
                require_guard(io.guard,binding,'peer')
            if type(io.guard.phase_owner) is not PhaseContract:
                raise ValueError('OFFLINE_PHASE_OWNER_REQUIRED')
            self.phase_contract=io.guard.phase_owner
            self.phase_contract.bind_peer(self)
        self.tracker=RequestTracker(binding,monotonic=self.guard.monotonic,consume_guard=self.guard)
        self.ready=False;self.closed=False;self.serial=0;self.busy=Lock()
        self.roundtrips=[]

    @property
    def state(self):
        if self.closed:return 'CLOSED'
        return 'ABORTED' if self.guard.fault.is_set() else self.tracker.state

    def abort(self,reason):
        self.ready=False;self.guard.abort(reason);self.tracker.abort(reason)

    def start(self, before_activate=None):
        try:
            if self.tracker.state!='CREATED' or self.closed:raise RuntimeError('PEER_ALREADY_STARTED')
            self.worker.start();self.io.start();self.guard.start()
            start=self.guard.monotonic()
            for _ in range(2002):
                if self.io.ready():break
                self.guard.check();self.worker.check()
                if self.guard.monotonic()-start>8.:raise RuntimeError('DDS_DISCOVERY_TIMEOUT')
                self.io.wait(.005)
            else:raise RuntimeError('DDS_DISCOVERY_POLL_LIMIT')
            if before_activate is not None:before_activate()
            if not self.io.ready():raise RuntimeError('DDS_NOT_READY_AFTER_STARTUP')
            self.guard.arm();self.tracker.start()
        except Exception as exc:self.abort(str(exc));raise

    def poll(self):
        try:self.guard.check();self.worker.check();return self.tracker.poll()
        except Exception as exc:self.abort(str(exc));raise

    def observe(self, estimate, selection, clock, *, conflicts=None):
        if not self.busy.acquire(blocking=False):
            self.guard.abort('PEER_REENTRANT');raise RuntimeError('PEER_REENTRANT')
        self.ready=False
        try:
            self.poll()
            if self.io.take() is not None:raise RuntimeError('LATE_OR_UNSOLICITED_REPLY')
            self.serial+=1
            if self.phase_contract:self.phase_contract.begin_request('request-'+str(self.serial),clock)
            request=ScenarioRequest(self.binding,'request-'+str(self.serial),clock,estimate,selection)
            if conflicts is not None:
                from ..ros2_contract import with_conflicts
                request=with_conflicts(request,conflicts)
            self.io.record('request_created',request_id=request.request_id,frame=clock.frame)
            wire=self.tracker.submit(request)
            # Include codec/queue time, not only time after publication begins.
            started=self.tracker.sent_wall
            self.guard.begin(started)
            self.io.record('request_deadline',request_id=request.request_id,
                request_start_s=started,deadline_s=getattr(self.guard,'deadline',None) or started+WATCHDOG_S,
                strict_reply_deadline_s=started+WATCHDOG_S,cycle_budget_s=getattr(self.guard,'cycle_budget_s',WATCHDOG_S))
            enqueued=self.guard.monotonic()
            self.io.send(wire)
            for _ in range(max(202,math.ceil(getattr(self.guard,'cycle_budget_s',WATCHDOG_S)/.005)+2)):
                self.poll()
                incoming=self.io.take()
                if incoming is not None:
                    wire,received=incoming
                    self.io.record('validation_start',request_id=request.request_id)
                    self.tracker.receive(wire)
                    if self.io.take() is not None:raise RuntimeError('DUPLICATE_REPLY')
                    self.poll();reply=self.tracker.consume();self.guard.check()
                    self.io.record('consumed',request_id=reply.request_id)
                    self.roundtrips.append(dict(request_id=reply.request_id,frame=clock.frame,
                        request_to_enqueue_s=enqueued-started,
                        request_to_callback_s=received-started,
                        request_to_consume_s=self.guard.monotonic()-started))
                    self.poll()  # Recheck guard and owned worker immediately before return.
                    self.ready=True
                    return reply.command,dict(reply.detail)
                self.io.wait(.005)
            raise RuntimeError('BOUNDED_WAIT_EXHAUSTED')
        except Exception as exc:self.abort(str(exc));raise
        finally:self.busy.release()

    def close(self,reason='SESSION_ENDED'):
        if self.closed:return self.cleanup
        self.closed=True;self.ready=False;self.tracker.close()
        guard=self.guard.close()
        # Keep DDS entities alive until the owned core has been asked to stop;
        # otherwise normal teardown can look like a peer-graph failure there.
        try:worker=self.worker.close()
        except Exception as exc:worker=dict(status='EXIT_FAILED',errors=[str(exc)])
        try:io=self.io.close()
        except Exception as exc:io=dict(status='FAIL',errors=[str(exc)])
        self.cleanup=dict(reason=reason,guard=guard,io=io,worker=worker,
            errors=[] if guard['status']=='CLOSED' and io['status']=='PASS' and
                worker['status'] in ('PASS','NOT_CREATED_OR_NOT_OWNED') else ['DDS_CLEANUP_NOT_CONFIRMED'])
        return self.cleanup


class ScenarioDdsCore:
    """One endpoint and one core owner; computation is outside ROS callbacks."""
    def __init__(self, binding, core, io, *, time_contract='legacy'):
        if io.role!='core' or io.binding!=binding:raise ValueError('DDS_CORE_BINDING_MISMATCH')
        if time_contract not in ('legacy','sr_step_bound_v1') or time_contract!=getattr(io.guard,'time_contract','legacy'):
            raise ValueError('EXPLICIT_TIME_CONTRACT_MISMATCH')
        if time_contract!='legacy':
            from .scenario_phase import RemotePhase
            if io.offline_only is not True:
                from .scenario_live3_authority import require_guard
                require_guard(io.guard,binding,'core')
            if type(io.guard.phase_owner) is not RemotePhase:
                raise ValueError('OFFLINE_REMOTE_PHASE_REQUIRED')
        self.endpoint=ScenarioCoreEndpoint(binding,core,guard=io.guard)
        self.io,self.guard=io,io.guard
        self.busy=Lock();self.closed=False;self.processing=[]

    def start(self):
        self.endpoint.start();self.io.start();self.guard.start()

    def process_once(self):
        if not self.busy.acquire(blocking=False):
            self.guard.abort('CORE_OWNER_REENTRANT');raise RuntimeError('CORE_OWNER_REENTRANT')
        try:
            self.guard.check()
            if self.closed:raise RuntimeError('CORE_SERVICE_CLOSED')
            row=self.io.take()
            if self.io.phase is not None:
                # A control packet queued before BEGIN was processed is not
                # legalized by draining the other topic first.
                if row is not None and self.guard.phase_owner.stage!='REQUEST':
                    raise RuntimeError('PHASE_CONTROL_BEFORE_BEGIN')
                self.io.phase.handle_remote()
            if row is None:return False
            wire,received=row
            if self.guard.anchor is None:self.guard.arm(received)
            self.guard.begin(received)
            started=self.guard.monotonic()
            self.io.record('compute_start',wire=wire,received_s=received)
            reply=self.endpoint.handle(wire)
            self.io.record('compute_end',wire=reply)
            self.guard.check()
            self.processing.append(dict(local_arrival_s=received,queue_wait_s=started-received,
                core_duration_s=self.guard.monotonic()-started))
            self.io.send(reply);self.guard.complete()
            if self.io.phase is not None:self.io.phase.core_completed()
            return True
        except Exception as exc:self.guard.abort(str(exc));raise
        finally:self.busy.release()

    def close(self):
        if self.closed:return self.cleanup
        self.closed=True
        guard=self.guard.close();io=self.io.close()
        if self.busy.acquire(blocking=False):
            try:core=self.endpoint.close()
            finally:self.busy.release()
        else:core={'state':'NOT_CLOSED','reason':'CORE_CALL_STILL_RUNNING'}
        self.cleanup=dict(guard=guard,io=io,core=core)
        return self.cleanup
