"""Single OSC session binding. Optional approved, sole actuation boundary."""
from dataclasses import asdict
import json
from pathlib import Path

from .scenario_bridge import load_stationary_lead_bridge
from ..m2_readiness import ReadinessGate, brake_candidate
from ..m3_follow import lead_input_error
from ..sensor_contract import SimulationClock
from .scenario_termination import FollowTermination, BrakeDiagnosticTermination,ConflictStopTermination


_sessions = {}


class ScenarioSession:
    """Explicit owner registration before OSC constructs its custom controller.

    current_world is the ScenarioRunner provider's accessor, not a new Client.
    The sensor factory returns a lease with read(clock), close(), and start_clock.
    It must never create an ego, tick, or apply vehicle commands.
    """
    def __init__(self, session_id, world, current_world, project_root, output,
                 sensor_factory, *, role='hero', expected_ego_id=None,
                 live_boundary_factory=None, actuation_approved=False,
                 requested_speed_mps=None, lead_ready_timeout_s=2., brake_only=False,
                 diagnostic_complete=None, follow_complete=None, weather_gate=None,
                 backend='direct', offline_backend_factory=None, time_contract='legacy', phase_contract=None,
                 phase_brake_profile=None, moving_start=None):
        # This separate diagnostic is selectable only with explicit external API doubles.
        # The production launcher has no activation capability in resume52.
        from .scenario_live3_authority import REMOTE_FOLLOW_PROFILE
        from ..scenario_conflict import PROFILE as CONFLICT_PROFILE
        self.phase_enabled=phase_brake_profile is not None
        self.remote_follow=phase_brake_profile==REMOTE_FOLLOW_PROFILE
        self.moving_crossing=phase_brake_profile=='moving_crossing_stop_v1'
        self.conflict_stop=phase_brake_profile==CONFLICT_PROFILE or self.moving_crossing
        self.phase_brake_only=self.phase_enabled and not self.remote_follow and not self.conflict_stop
        if self.phase_enabled:
            from .scenario_diagnostic import require_offline_profile
            require_offline_profile(phase_brake_profile,world,phase_contract)
            if brake_only or backend!='offline_remote' or time_contract!='sr_step_bound_v1':
                raise ValueError('PHASE_BRAKE_ONLY_SELECTION_CONFLICT')
        if time_contract not in ('legacy','sr_step_bound_v1'):
            raise ValueError('UNKNOWN_TIME_CONTRACT')
        if time_contract=='legacy' and phase_contract is not None:
            raise ValueError('EXPLICIT_PHASE_SELECTION_REQUIRED')
        if time_contract!='legacy':
            from .scenario_phase import PhaseContract
            if (backend!='offline_remote' or type(phase_contract) is not PhaseContract or
                    getattr(world,'phase_contract',None) is not phase_contract or
                    phase_contract.binding.session_id!=session_id or brake_only or live_boundary_factory is None):
                raise ValueError('OFFLINE_PHASE_SESSION_DEPENDENCIES_REQUIRED')
        self.moving_start=moving_start
        if self.moving_crossing and not callable(moving_start):raise ValueError('OFFICIAL_SR_MOVEMENT_GATE_REQUIRED')
        if not self.moving_crossing and moving_start is not None:raise ValueError('MOVEMENT_PROFILE_REQUIRED')
        self.phase_contract=phase_contract
        if backend not in ('direct', 'offline_remote'):
            raise ValueError('UNREGISTERED_SCENARIO_BACKEND')
        if ((backend == 'direct' and offline_backend_factory is not None) or
                (backend == 'offline_remote' and not callable(offline_backend_factory))):
            raise ValueError('EXPLICIT_SINGLE_BACKEND_REQUIRED')
        self.backend, self.offline_backend_factory = backend, offline_backend_factory
        if type(brake_only) is not bool or (brake_only and not callable(diagnostic_complete)):
            raise ValueError('BRAKE_ONLY_REQUIRES_COMPLETION_CALLBACK')
        self.brake_only,self.diagnostic_complete=brake_only,diagnostic_complete
        # Generic offline session doubles may omit this; the real integrated
        # runner requires and binds it before creating any project session.
        self.weather_gate=weather_gate
        if weather_gate is not None and (weather_gate.world_id!=world.id or weather_gate.run_id!=session_id):
            raise ValueError('WEATHER_NOT_VERIFIED:SESSION_WORLD_BINDING_MISMATCH')
        if not session_id or session_id in _sessions or not callable(sensor_factory):
            raise ValueError('Unique explicit scenario session required')
        if world.get_map().name.split('/')[-1] != 'Town02':
            raise ValueError('Unexpected scenario map')
        settings=world.get_settings()
        if not settings.synchronous_mode or abs(settings.fixed_delta_seconds-.05)>1e-7:
            raise ValueError('ScenarioRunner must own synchronous .05s ticks')
        self.session_id,self.world,self.world_id=session_id,world,world.id
        self.current_world,self.root=current_world,Path(project_root)
        self.output=Path(output);self.output.mkdir(parents=True,exist_ok=False)
        self.factory,self.role,self.actor_id=sensor_factory,role,expected_ego_id
        if live_boundary_factory is not None and actuation_approved is not True:
            raise ValueError('Explicit approved live boundary required')
        self.live_boundary_factory=live_boundary_factory
        if live_boundary_factory is not None and not brake_only and not callable(follow_complete):
            raise ValueError('NORMAL_ACTUATION_REQUIRES_SR_STOP_CALLBACK')
        self.follow_complete=follow_complete
        self.actuation_approved=actuation_approved is True and live_boundary_factory is not None
        self.requested_speed_mps=requested_speed_mps
        if lead_ready_timeout_s != 2.:raise ValueError('Fixed lead preparation window required')
        self.lead_ready_timeout_s=lead_ready_timeout_s
        self.loop=None
        self.claimed=False;self.closed=False
        _sessions[session_id]=self

    def validate(self, actor):
        live=self.current_world()
        if self.closed or live is None or live.id!=self.world_id or actor.get_world().id!=self.world_id:
            raise RuntimeError('WORLD_OR_SESSION_CHANGED')
        if not actor.is_alive or actor.attributes.get('role_name')!=self.role:
            raise RuntimeError('BORROWED_EGO_INVALID')
        if actor.type_id!='vehicle.lincoln.mkz_2020' or (self.actor_id is not None and actor.id!=self.actor_id):
            raise RuntimeError('BORROWED_EGO_IDENTITY_CHANGED')
        current=live.get_actor(actor.id)
        if current is None or not current.is_alive or current.attributes.get('role_name')!=self.role:
            raise RuntimeError('BORROWED_EGO_MISSING')
        settings=live.get_settings()
        if not settings.synchronous_mode or abs(settings.fixed_delta_seconds-.05)>1e-7:
            raise RuntimeError('TICK_OWNERSHIP_CHANGED')

    def claim(self, actor):
        self.validate(actor)
        if self.claimed:raise RuntimeError('DUPLICATE_EGO_CONTROLLER')
        self.actor_id=actor.id;self.claimed=True
        try:
            self.loop=ProposalLoop(self,actor)
            return self.loop
        except BaseException:
            self.closed=True;_sessions.pop(self.session_id,None)
            raise

    def close(self):
        self.closed=True;_sessions.pop(self.session_id,None)


def claim_session(session_id, actor, *, actuation_enabled=False):
    if session_id not in _sessions:
        raise RuntimeError('UNREGISTERED_SCENARIO_SESSION: no implicit Client or attach')
    session=_sessions[session_id]
    if actuation_enabled is not session.actuation_approved:
        raise RuntimeError('SESSION_ACTUATION_APPROVAL_MISMATCH')
    return session.claim(actor)


class ProposalLoop:
    def __init__(self, session, actor):
        self.session,self.actor=session,actor
        if session.backend == 'direct':
            self.bridge=load_stationary_lead_bridge(session.root,requested_speed_mps=session.requested_speed_mps)
        else:
            from .scenario_backend import OfflineScenarioBackend
            from .scenario_dds import ScenarioDdsPeer
            self.bridge=session.offline_backend_factory(session,actor.id)
            guard=getattr(self.bridge,'guard',None)
            test=getattr(guard,'phase_live_authority',None) or getattr(guard,'phase_test_authority',None)
            if test is not None:
                from .scenario_live3_authority import require_guard
                require_guard(guard,self.bridge.binding,'peer');test.world(session.world)
            if (type(self.bridge) not in (OfflineScenarioBackend, ScenarioDdsPeer) or
                    (self.bridge.offline_only is not True and test is None) or
                    self.bridge.binding.session_id != session.session_id or
                    self.bridge.binding.world_id != session.world_id or
                    self.bridge.binding.ego_id != actor.id or self.bridge.state != 'CREATED'):
                raise ValueError('OFFLINE_BACKEND_SESSION_BINDING_MISMATCH')
        self.stream=(session.output/'commands.jsonl').open('x',encoding='utf8')
        self.lease=None;self.boundary=None;self.closed=False;self.last_clock=None;self.last_command=None
        self.normal_start=None
        self.termination=(ConflictStopTermination(session.follow_complete,self._termination_record,session.phase_contract,
            require_continuity=session.moving_crossing)
            if session.conflict_stop else BrakeDiagnosticTermination(session.follow_complete,self._termination_record,
                              session.phase_contract) if session.phase_brake_only else
            FollowTermination(session.follow_complete,self._termination_record)
            if session.live_boundary_factory and not session.brake_only else None)
        self.sensor_diagnostic=None
        self.phase_ready_clock=None
        try:
            if session.live_boundary_factory:
                self.boundary=session.live_boundary_factory(session.world,actor,session.output,
                    lambda:session.validate(actor))
            if session.phase_contract and (getattr(self.bridge,'phase_contract',None) is not session.phase_contract or
                    getattr(self.boundary,'phase_contract',None) is not session.phase_contract):
                raise ValueError('PHASE_OWNER_CONNECTION_MISMATCH')
            if session.phase_brake_only and not getattr(self.boundary,'phase_brake_only',False):
                raise ValueError('PHASE_BRAKE_BOUNDARY_REQUIRED')
            if session.remote_follow and not getattr(self.boundary,'remote_follow',False):
                raise ValueError('REMOTE_FOLLOW_BOUNDARY_REQUIRED')
            if session.conflict_stop and not getattr(self.boundary,'conflict_stop',False):
                raise ValueError('CONFLICT_STOP_BOUNDARY_REQUIRED')
            if session.phase_contract:
                session.phase_contract.owner_abort_callback=self._phase_tick_failed
                session.phase_contract.failure_owner=self
            self.actor_preparation=getattr(self.boundary,'preparation',None)
            if self.actor_preparation is None:self._start_sensors()
        except BaseException as initialization_error:
            cleanup_errors=[]
            # No tick may be invented during a failed constructor. Brake first,
            # explicitly unverified, then attempt each already-owned teardown.
            try:
                if self.boundary:self.boundary.emergency_stop('INITIALIZATION_EXCEPTION')
            finally:
                phase=session.phase_contract
                if phase:
                    phase.fail_confirmation('INITIALIZATION_NO_CONFIRMATION_TICK')
                    phase.close_deferred()
                for close in (
                    lambda:self.bridge.close('INITIALIZATION_EXCEPTION') if session.backend=='offline_remote' else None,
                    lambda:self.lease.close() if self.lease else None,
                    lambda:self.boundary.close() if self.boundary else None,
                    self.stream.close):
                    try:close()
                    except BaseException as exc:cleanup_errors.append(str(exc))
                initialization_error.initialization_cleanup_errors=cleanup_errors
            raise

    def _start_sensors(self):
        if self.session.weather_gate:
            self.session.weather_gate.check('BEFORE_SENSOR_PREPARATION')
        if self.session.phase_enabled and self.bridge.state=='CREATED':self.bridge.start()
        if self.session.phase_enabled:self.session.phase_contract.startup_prepare()
        phase=self.session.phase_contract
        if phase:phase._event('SENSOR_CREATION_START',observed_s=phase.guard.monotonic())
        self.lease=self.session.factory(self.session.world,self.actor,self.session.output)
        if phase:phase._event('SENSOR_CREATION_RETURN',observed_s=phase.guard.monotonic())
        self.gate=ReadinessGate(self.session.root/'config/m2_entry_gates_v1.json',self.lease.start_clock)
        if self.session.phase_enabled:self.session.phase_contract.check_live()

    def _termination_record(self,row):
        if self.session.phase_contract and row.get('event')=='FOLLOW_STOP_REQUEST':
            self.deferred_stop_record=row;return
        deferred=getattr(self,'deferred_stop_record',None)
        if deferred is not None:
            self.stream.write(json.dumps(deferred,allow_nan=False)+'\n');self.deferred_stop_record=None
        self.stream.write(json.dumps(row,allow_nan=False)+'\n');self.stream.flush()

    def _begin_stop(self,reason,clock):
        if self.session.phase_contract:self.session.phase_contract._event('SR_OWNER_STOP_ENTRY',observed_s=self.session.phase_contract.guard.monotonic())
        terminal=(self.session.phase_brake_only and reason=='DIAGNOSTIC_COMPLETE' or
                  self.session.remote_follow and reason=='NORMAL_STOP_CANDIDATE' or
                  self.session.conflict_stop and reason=='CONFLICT_STOP_COMPLETE')
        if terminal:self.session.phase_contract.terminal_stop(reason)
        elif self.session.backend == 'offline_remote':self.bridge.abort(reason)
        # A boundary exception has already issued its priority brake. Keep that
        # request for next-frame verification rather than issue a duplicate.
        try:self.termination.begin_stop(reason,clock)
        finally:
            pending=self.boundary.pending_control
            phase=self.session.phase_contract
            phase_brake=phase.confirmation() if phase else None
            if not (pending and pending['clock']==asdict(clock)
                    and pending['command']['throttle']==0. and pending['command']['brake']==1.
                    and self.boundary.abort_reason and (not phase or
                        (phase_brake and phase_brake['api_returned'] and phase_brake['clock']==asdict(clock)))):
                prefix='FINALIZATION:' if reason in ('NORMAL_STOP_CANDIDATE','DIAGNOSTIC_COMPLETE','CONFLICT_STOP_COMPLETE') else ''
                self.boundary.emergency_stop(prefix+reason,clock)
        phase=self.session.phase_contract
        if phase:
            state=phase.confirmation()
            if state and state['status'] not in ('BRAKE_APPLIED','TICK_IN_FLIGHT','READBACK'):
                self._phase_complete(False,state.get('error') or state['status'])
        return brake_candidate(clock)

    def _phase_complete(self,brake_confirmed,error=None):
        phase=self.session.phase_contract
        state=phase.confirmation()
        # A later safety/cleanup error cannot erase an already confirmed command.
        brake_confirmed=bool(state and state['status']=='CONFIRMED')
        if not brake_confirmed:phase.fail_confirmation(error or 'BRAKE_NOT_VERIFIED')
        result=self.termination.complete(brake_confirmed=brake_confirmed,error=error)
        result['brake_confirmation']=phase.confirmation()
        result['meaning']='Command readback only; not physical stop or cleanup success'
        (self.session.output/'follow-termination.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        return result

    def _phase_tick_failed(self,reason):
        # Called on the existing returning SR thread, never by watchdog/DDS.
        if self.termination.result is not None:return
        clock=self.last_clock or (self.lease.start_clock if self.lease else None)
        phase=self.session.phase_contract
        if phase.inflight is None and phase.apply_inflight is None:
            try:clock=phase._world_clock()
            except Exception:pass  # No guessed replacement World or owner.
        self.termination.begin_stop('SAFETY_ABORT:TICK:'+reason,clock)
        self.boundary.emergency_stop('TICK_FAILURE:'+reason,clock)
        self._phase_complete(False,reason)  # manager stop; its finally owns cleanup

    def _finish_stop(self,clock):
        phase=self.session.phase_contract
        if phase:
            if self.termination.result is not None:return brake_candidate(clock)
            state=phase.confirmation()
            if not state or state['status'] not in ('READBACK','CONFIRMED'):
                self._phase_complete(False,(state or {}).get('error') or 'BRAKE_READBACK_NOT_READY')
                return brake_candidate(clock)
        try:
            confirmed=self.boundary.confirm_previous(clock)
            ok=bool(confirmed and confirmed['request_clock']==self.termination.request['clock']
                and confirmed['actual']['throttle']==0. and confirmed['actual']['brake']==1.)
            error=None if ok else 'TERMINAL_BRAKE_NOT_CONFIRMED'
            if ok:error=self.boundary.check_terminal_safety(clock,
                normal_stop=self.termination.request['reason']=='NORMAL_STOP_CANDIDATE')
            if phase:ok=ok and phase.confirmation()['status']=='CONFIRMED'
            result=(self._phase_complete if phase else self.termination.complete)(brake_confirmed=ok,
                error=error)
        except Exception as exc:
            result=(self._phase_complete if phase else self.termination.complete)(brake_confirmed=False,error=str(exc))
        (self.session.output/'follow-termination.json').write_text(json.dumps(result,indent=2),encoding='utf8')
        return brake_candidate(clock)

    def record(self, clock, command, detail, *, estimate=None, selection=None, ready=False):
        self.last_command=command
        application=None
        if self.boundary:
            if self.session.weather_gate and (ready or (command and command.throttle>0)):
                self.session.weather_gate.check('BEFORE_FOLLOW_ACTIVE' if self.normal_start is None else 'BEFORE_NORMAL_COMMAND')
            application=self.boundary.step(command,estimate,selection,clock,detail,ready=ready,
                **({'conflicts':self.lease.front.conflict_packet} if ready and self.session.moving_crossing else {}))
        row={'session_id':self.session.session_id,'ego_id':self.actor.id,
             'clock':asdict(clock),'command':asdict(command) if command else None,
             'detail':detail,'application':application,
             'applied':bool(application and application.get('applied') is True),
             'evaluation':'INDEPENDENT_LOG' if self.boundary else 'NOT_RUN'}
        self.stream.write(json.dumps(row,allow_nan=False)+'\n');self.stream.flush()
        if application and application.get('abort_reason'):
            raise RuntimeError('SUPERVISOR:'+application['abort_reason'])
        return command

    def step(self):
        if self.closed:raise RuntimeError('CLOSED_SCENARIO_LOOP')
        clock=self.last_clock or (self.lease.start_clock if self.lease else None)
        try:
            self.session.validate(self.actor)
            snapshot=self.session.current_world().get_snapshot()
            clock=SimulationClock(snapshot.timestamp.elapsed_seconds,snapshot.frame)
            if snapshot.find(self.actor.id) is None:raise RuntimeError('EGO_ABSENT_FROM_SNAPSHOT')
            if self.termination:
                if self.termination.request is not None:return self._finish_stop(clock)
                phase=self.session.phase_contract
                if phase and phase.guard.fault.is_set():
                    return self._begin_stop('SAFETY_ABORT:'+phase.guard.reason,clock)
                pending=self.boundary.pending_control
                if pending and pending['clock']!=asdict(clock):self.boundary.confirm_previous(clock)
                reason=self.termination.decision(clock,normal_stop=self.boundary.normal_stop_candidate())
                if reason:return self._begin_stop(reason,clock)
            if self.session.weather_gate and (self.session.weather_gate.applied or self.lease is not None):
                self.session.weather_gate.check('BEFORE_SENSOR_READINESS')
            if self.actor_preparation is not None and self.lease is None:
                if self.last_clock and clock.frame!=self.last_clock.frame+1:
                    raise RuntimeError('DUPLICATE_OR_MISSING_TICK')
                self.last_clock=clock
                command=self.record(clock,brake_candidate(clock),{'state':'PHYSICS_SETTLING'})
                # No wait/tick here. Return to SR's tree so its sole tick owner runs.
                if self.actor_preparation.ready:self._start_sensors()
                return command
            if self.last_clock is None and clock==self.lease.start_clock:
                self.last_clock=clock
                return self.record(clock,brake_candidate(clock),{'state':'WAITING_FOR_FIRST_TICK'})
            if self.last_clock and clock.frame!=self.last_clock.frame+1:
                raise RuntimeError('DUPLICATE_OR_MISSING_TICK')
            self.last_clock=clock
            phase=self.session.phase_contract
            phase_ready=(self.phase_ready_clock is not None if self.session.phase_enabled else self.gate.initializing_seen)
            if phase and phase_ready:
                if self.session.phase_enabled and clock.frame<=self.phase_ready_clock.frame:
                    raise RuntimeError('PHASE_REQUIRES_FRESH_FRAME_AFTER_READINESS')
                if self.bridge.state=='CREATED':self.bridge.start()
                phase.prepare(clock)
                estimate,selection,sensor_detail=self.lease.read(clock,phase_wait=phase.wait)
                phase.check_live()
            else:estimate,selection,sensor_detail=self.lease.read(clock,
                **({'phase_wait':phase.wait} if self.session.phase_enabled else {}))
            decision=self.gate.accept(estimate,clock)
            if decision.state=='ABORT':raise RuntimeError(decision.reason)
            if decision.state!='READY':
                if self.session.phase_enabled and phase.stage!='STARTUP':
                    raise RuntimeError('PHASE_READINESS_NOT_READY')
                return self.record(clock,brake_candidate(clock),{'state':decision.state,'sensors':sensor_detail})
            if self.session.moving_crossing:
                from ..scenario_continuity import validate_stop_inputs
                validate_stop_inputs(self.lease.front.conflict_packet,selection,clock,
                    binding=phase.binding,estimate=estimate)
            if self.session.phase_enabled and self.phase_ready_clock is None:
                # Readiness evidence belongs to this bootstrap frame, never to
                # the first remote request. SR ticks once and confirms brake
                # before PREPARE reads the next, fresh sensor frame.
                live=sensor_detail.get('live_inference',{})
                lead_not_ready=(not self.session.moving_crossing and (lead_input_error(selection,clock)
                    or selection is None or not selection.observation.exists))
                if (lead_not_ready or live.get('status')!='SUCCESS' or
                        live.get('frame')!=clock.frame or live.get('timestamp_s')!=clock.timestamp_s):
                    raise RuntimeError('PHASE_INITIAL_SENSOR_OR_LEAD_NOT_READY')
                phase.check_live();phase.startup_ready();self.phase_ready_clock=clock
                if self.session.moving_crossing:self.session.moving_start(clock)
                return self.record(clock,brake_candidate(clock),
                    {'state':'PHASE_BOOTSTRAP_READY','sensors':sensor_detail,'ego_estimate':asdict(estimate)},
                    estimate=estimate,selection=selection)
            if self.session.brake_only:
                # Original readiness/provenance gate above is mandatory. No core
                # start/observe, and no need to pretend a detected lead is CLEAR.
                live=sensor_detail.get('live_inference',{})
                complete=(live.get('status')=='SUCCESS' and live.get('frame')==clock.frame
                          and live.get('timestamp_s')==clock.timestamp_s)
                command=self.record(clock,brake_candidate(clock),
                    {'state':'BRAKE_ONLY_SENSOR_READY' if complete else 'BRAKE_ONLY_WAITING_FOR_LIVE_INFERENCE',
                     'sensors':sensor_detail,'ego_estimate':asdict(estimate)},estimate=estimate)
                if complete:
                    self.sensor_diagnostic={'status':'PASS','clock':asdict(clock),
                        'ego_estimate':asdict(estimate),'sensors':sensor_detail,
                        'normal_follow':'NOT_RUN'}
                    (self.session.output/'sensor-readiness.json').write_text(
                        json.dumps(self.sensor_diagnostic,indent=2),encoding='utf8')
                    self.session.diagnostic_complete()  # SR stop flag, never tick.
                elif clock.timestamp_s-self.lease.start_clock.timestamp_s>self.session.lead_ready_timeout_s:
                    raise RuntimeError('BRAKE_ONLY_LIVE_INFERENCE_TIMEOUT')
                return command
            if self.boundary and not self.session.moving_crossing and self.bridge.state=='CREATED' and selection is not None:
                input_error=lead_input_error(selection,clock)
                if input_error:raise RuntimeError(input_error)
            # A stopped-lead trial may not accelerate on valid absence. Wait only
            # before the first core step, with full brake and the original ego
            # readiness gate intact. Once started, existing loss handling applies.
            if self.boundary and not self.session.moving_crossing and self.bridge.state=='CREATED' and (
                    selection is None or not selection.observation.exists):
                if clock.timestamp_s-self.lease.start_clock.timestamp_s > self.session.lead_ready_timeout_s:
                    raise RuntimeError('LEAD_PREPARATION_TIMEOUT')
                return self.record(clock,brake_candidate(clock),
                    {'state':'WAITING_FOR_FIRST_LEAD','sensors':sensor_detail},estimate=estimate)
            if self.bridge.state=='CREATED':self.bridge.start()
            if self.session.conflict_stop:
                packet=self.lease.front.conflict_packet
                if packet is None:raise RuntimeError('CONFLICT_EVIDENCE_MISSING')
                command,detail=self.bridge.observe(estimate,selection,clock,conflicts=packet)
            else:command,detail=self.bridge.observe(estimate,selection,clock)
            detail.update(sensors=sensor_detail,ego_estimate=asdict(estimate))
            expected_observation='VALID_CONFLICT_STOP' if self.session.moving_crossing else 'VALID_LEAD'
            if self.session.backend == 'direct':
                ready=(detail.get('observation_status')=='VALID_LEAD'
                       and self.bridge.follow.world is not None and not self.bridge.follow.abort_reason)
            else:
                ready=(self.bridge.ready and detail.get('state')=='RUNNING'
                       and detail.get('observation_status')==expected_observation)
            self.record(clock,command,detail,estimate=estimate,selection=selection,ready=ready)
            if self.session.conflict_stop and ready:self.termination.proposed(detail)
            if ready and self.normal_start is None:
                self.normal_start=clock
                if self.termination:self.termination.activate(clock)
            if detail['state']=='ABORTED':raise RuntimeError(detail['reason'])
            return command
        except BaseException as exc:
            reason=type(exc).__name__+':'+str(exc)
            if self.termination and isinstance(exc,Exception) and clock is not None:
                # Latch now, then confirm braking on the next SR-owned tick.
                # If the session itself is lost, confirmation fails and cannot PASS.
                if self.termination.request is None:return self._begin_stop('SAFETY_ABORT:'+reason,clock)
                self.termination.complete(brake_confirmed=False,error=reason)
                return brake_candidate(clock)
            # A failed worker/read can precede command generation. Replace the last
            # applied throttle at the same sole boundary; never wait for another tick.
            try:
                if self.boundary:self.boundary.emergency_stop(reason,clock)
                else:self.record(clock,brake_candidate(clock),{'state':'ABORTED','reason':reason})
            finally:self.close('ABORTED:'+reason)
            raise

    def close(self, reason='SCENARIO_ENDED'):
        if self.closed:return self.cleanup
        self.closed=True
        phase=self.session.phase_contract
        if phase:
            # No confirmation tick from cleanup. Close the verdict first, keeping
            # native in-flight/NOT_CLOSED separate from sensor/worker teardown.
            phase_errors=[]
            try:
                if self.termination.request is None:
                    self._begin_stop('SAFETY_ABORT:CLEANUP:'+reason,
                        self.last_clock or self.boundary._start_clock)
                if self.termination.result is None:self._phase_complete(False,'CLEANUP_BEFORE_CONFIRMATION')
            except BaseException as exc:
                phase_errors.append('VERDICT:'+str(exc));phase.fail_confirmation('VERDICT_EXCEPTION')
            finally:
                deferred=phase.close_deferred()
                try:phase.close()
                except BaseException as exc:phase_errors.append('PHASE_CLOSE:'+str(exc))
        boundary_cleanup=None
        if self.boundary:
            confirmed_end=(self.termination and self.termination.result and
                           self.termination.result['brake_confirmed'])
            try:
                if not confirmed_end:self.boundary.emergency_stop('FINALIZATION:'+reason,self.last_clock)
            except Exception:pass  # Boundary records failed attempts; cleanup still required.
            try:boundary_cleanup=self.boundary.close()
            except Exception as exc:boundary_cleanup={'errors':[str(exc)]}
        remote_cleanup=None
        if self.session.backend == 'offline_remote':
            # Stop accepting replies and close only the owned worker. Failure
            # here must not skip sensor/SR/world cleanup owned by other layers.
            try:remote_cleanup=self.bridge.close(reason)
            except Exception as exc:remote_cleanup={'errors':[str(exc)]}
        try:
            cleanup=self.lease.close() if self.lease else {'errors':[],'status':'NOT_CREATED_BEFORE_PHYSICS_READY'}
        except Exception as exc:cleanup={'errors':[str(exc)]}
        self.cleanup={'reason':reason,'sensors':cleanup,
                      'core':remote_cleanup if self.session.backend == 'offline_remote' else self.bridge.close(reason),
                      'follow_termination':self.termination.result if self.termination else None,
                      'boundary':boundary_cleanup,
                      'scenario_actors_destroyed_by_project':False,
                      'world_restored':'EXTERNAL_CONFIRMATION_REQUIRED',
                      'server_exit':'EXTERNAL_CONFIRMATION_REQUIRED','performance':'NOT_RUN'}
        if phase:
            self.cleanup['deferred_detector_cleanup']=deferred
            self.cleanup['phase_errors']=phase_errors
            self.cleanup['brake_confirmation']=phase.confirmation()
            try:(self.session.output/'phase-events.json').write_text(json.dumps(dict(events=phase.events,startup=phase.startup_metrics,first_response=phase.first_response),indent=2),encoding='utf8')
            except Exception as exc:self.cleanup['phase_errors'].append('PHASE_EVIDENCE:'+str(exc))
            self.cleanup['native_progress']=('NOT_VERIFIED' if phase.inflight or phase.apply_inflight else 'NO_CALL_IN_FLIGHT')
        try:
            (self.session.output/'cleanup.json').write_text(json.dumps(self.cleanup,indent=2),encoding='utf8')
        finally:
            self.stream.close();self.session.close()
        return self.cleanup
