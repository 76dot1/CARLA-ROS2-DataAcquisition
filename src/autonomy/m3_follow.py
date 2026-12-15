"""First sensor FOLLOW integration; unchanged Behavior/Controller, no GT input."""
from dataclasses import asdict, replace
from math import isfinite, ulp
from struct import pack, unpack
from time import monotonic
from .behavior import BehaviorConfig, decide
from .controller import Controller, endpoint_target
from .m2_readiness import brake_candidate
from .m3_world import ObservationTimingPolicy
from .m3_sensor_lead import LeadSelection
from .types import (Behavior, EgoState, MotionTarget, RouteProgress, Signal,
                    Source, Stamp, TrafficSignalObservation, WorldState)

# B4G observed publication age <=0.10s + nominal detector period0.10s
# + one control period0.05s. Temporary first-run bound, not production latency.
TIMING = ObservationTimingPolicy(max_age_s=.25, max_skew_s=.25)

# Current 20Hz CARLA evidence uses float32(0.05) increments accumulated into
# simulation timestamps. Five increments exceed nominal .25 by 3.72529 ns.
# Scoped to FOLLOW observations; do not relax the shared Stamp contract.
_STEP_REPRESENTATION_ERROR = abs(unpack('!f',pack('!f',.05))[0]-.05)


def follow_stamp_fresh(stamp, clock):
    if stamp.fresh(clock.timestamp_s,TIMING.max_age_s,clock.frame):
        return True
    if (type(stamp.frame) is not int or type(clock.frame) is not int
            or type(stamp.timestamp_s) not in (int,float)
            or type(clock.timestamp_s) not in (int,float)
            or not isfinite(stamp.timestamp_s) or not isfinite(clock.timestamp_s)):
        return False
    ticks=clock.frame-stamp.frame
    if not 0<=ticks<=5:
        return False
    age=clock.timestamp_s-stamp.timestamp_s
    subtraction_error=min(1e-12,ulp(clock.timestamp_s)+ulp(stamp.timestamp_s)+ulp(age))
    tolerance=ticks*_STEP_REPRESENTATION_ERROR+subtraction_error
    # Timestamp remains authoritative. Frame delta only bounds representation
    # allowance; it never replaces timestamp/provenance/future-frame validation.
    return stamp.fresh(clock.timestamp_s,TIMING.max_age_s+tolerance,clock.frame)


def lead_input_error(selection, clock):
    """Existing FOLLOW observation checks, also used before trial acceleration."""
    if selection is None:return 'MISSING_LEAD_OBSERVATION'
    if type(selection) is not LeadSelection:raise TypeError('Typed sensor selection only; no GT mapping')
    obs,proof=selection.observation,selection.evidence
    stamps=[o.stamp for o in proof.origins]
    if not proof.coverage_valid or proof.invalid_reason or not obs.stamp.valid:
        return 'INVALID_LEAD_OBSERVATION'
    if obs.stamp.source not in (Source.SENSOR,Source.DERIVED) or len(stamps)<2 or any(s.source is not Source.SENSOR for s in stamps):
        return 'NON_SENSOR_LEAD_LINEAGE'
    if not all(follow_stamp_fresh(s,clock) for s in [obs.stamp,*stamps]):
        return 'STALE_OR_FUTURE_LEAD_OBSERVATION'
    if max(s.timestamp_s for s in stamps)-min(s.timestamp_s for s in stamps)>TIMING.max_skew_s:
        return 'LEAD_TIME_SKEW'
    return None


class ControlAdmissionError(RuntimeError):
    """A transport owner denied entry; never reinterpret as a core failure/reset."""


class SensorFollowControl:
    def __init__(self, route, controller, *, behavior_config=BehaviorConfig()):
        self.route, self.controller = route, controller
        self.behavior_config = behavior_config
        self.hint = 0
        self.started = None
        self.seen = False
        self.abort_reason = None
        self.world = None

    def step(self, ego, selection, clock, *, admission=None, target_constraint=None, stop_only_packet=None):
        if type(ego) is not EgoState or ego.stamp.source not in (Source.SENSOR, Source.DERIVED):
            raise TypeError('Only sensor-derived EgoState is accepted')
        if type(selection) not in (LeadSelection, type(None)):
            raise TypeError('Typed sensor selection only; no GT mapping')
        if self.started is None:self.started=clock.timestamp_s
        reason=None;age=None
        validation_started=monotonic()  # Diagnostic only; simulation age remains authoritative.
        stop_only=stop_only_packet is not None
        if stop_only:
            from .scenario_continuity import validate_stop_inputs
            if not callable(target_constraint):raise ValueError('STOP_ONLY_CONSTRAINT_REQUIRED')
            validate_stop_inputs(stop_only_packet,selection,clock)
            age=clock.timestamp_s-stop_only_packet.evidence[0].stamp.timestamp_s
        else:
            reason=lead_input_error(selection,clock)
            if selection is not None:age=clock.timestamp_s-selection.observation.stamp.timestamp_s
        waiting=not stop_only and selection is None and not self.seen and clock.timestamp_s-self.started<=TIMING.max_age_s
        if self.abort_reason or reason:
            if not waiting and not self.abort_reason:self.abort_reason=reason
            target=MotionTarget(None,0.,True,Behavior.EMERGENCY_STOP,
                (self.abort_reason or 'WAITING_FOR_FIRST_SENSOR_OBSERVATION',),
                Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,True))
            command=brake_candidate(clock)
        else:
            self.seen=True
            projection=self.route.project(ego.position,self.hint);self.hint=projection.segment
            route=RouteProgress(self.route.at(projection.s+4.+.3*ego.speed_mps),
                min(1.,max(0.,projection.s/self.route.length)),False,ego.stamp)
            # Signal Behavior explicitly disabled for this single-lead scenario.
            # This is a scenario scope declaration, NOT camera signal perception.
            signal=TrafficSignalObservation(False,Signal.UNKNOWN,None,ego.stamp)
            # Explicit route-only base in v3; None is a scope declaration, not a
            # fabricated clear/absent-lead sensor observation. Constraint must stop.
            self.world=WorldState(ego,None if stop_only else selection.observation,signal,route,ego.stamp)
            behavior=replace(self.behavior_config,lead_enabled=False) if stop_only else self.behavior_config
            target=endpoint_target(decide(self.world,behavior),self.route.length-projection.s)
            if target.behavior is Behavior.EMERGENCY_STOP:self.abort_reason='BEHAVIOR_INVALID_INPUT'
            if target_constraint is not None:target=target_constraint(target)
            if stop_only and (not target.stop_required or target.speed_mps!=0):raise ValueError('STOP_ONLY_TARGET_REQUIRED')
            if admission is not None:admission.enter_step()
            command=self.controller.step(ego,target,.05)
        return command,dict(behavior=target.behavior.value,target=asdict(target),
            observation_status='VALID_CONFLICT_STOP' if stop_only else 'WAITING' if waiting else 'INVALID' if reason else 'VALID_LEAD' if selection.observation.exists else 'VALID_ABSENCE',
            observation=asdict(selection.observation) if selection else None,
            observation_age_s=age,abort_reason=self.abort_reason,
            controller_input_origin='SENSOR_ONLY',signal_mode='DISABLED_BY_SCENARIO',
            freshness_bound_s=TIMING.max_age_s,
            observation_validation_started_monotonic_s=validation_started)
