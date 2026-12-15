"""Offline lane-change coordinator and explicit coverage contract.

Sensor risk reports can block execution but cannot authorize it. Only explicitly
synthetic MOCK clear observations can exercise the offline maneuver state machine.
"""
from dataclasses import dataclass, replace
from enum import Enum
import math

from .behavior import BehaviorConfig, decide
from .controller import Controller, endpoint_target
from .types import ControlCommand, MotionTarget, RouteProgress, Source, Stamp, finite


class Phase(str, Enum):
    PREPARE = 'PREPARE'
    SAFETY_CHECK = 'SAFETY_CHECK'
    EXECUTE = 'EXECUTE'
    SETTLE = 'SETTLE'
    COMPLETE = 'COMPLETE'
    HAZARD_STOP = 'HAZARD_STOP'
    FAULT_STOP = 'FAULT_STOP'


class ObservationState(str, Enum):
    CLEAR = 'CLEAR'
    OCCUPIED = 'OCCUPIED'
    UNKNOWN = 'UNKNOWN'
    INVALID = 'INVALID'
    STALE = 'STALE'


@dataclass(frozen=True)
class SectorObservation:
    sector: str  # TARGET_FRONT, SIDE, TARGET_REAR
    state: ObservationState
    stamp: Stamp
    coverage_complete: bool  # Explicit free-space coverage, never empty detections.
    assessed_horizon_s: float  # Collision-free horizon assessed by producer, not elapsed age.
    producer: str


@dataclass(frozen=True)
class LaneChangeObservation:
    target_key: tuple  # road, lane, section
    sectors: tuple[SectorObservation, ...]
    evidence_kind: str = 'NOT_READY'


def assess_safety(observation, plan, now_s, frame, *, offline_synthetic=False):
    """Fail closed. This cannot issue a live clearance or use dynamic GT."""
    if not offline_synthetic:
        if observation is None or observation.evidence_kind != 'SENSOR_RISK_ONLY':
            return 'NOT_READY'
        if (observation.target_key != plan.target_key or len(observation.sectors) != 3
                or {s.sector for s in observation.sectors} != {'TARGET_FRONT', 'SIDE', 'TARGET_REAR'}):
            return 'INVALID'
        for item in observation.sectors:
            if (item.stamp.source != Source.DERIVED or item.producer != 'lane_radar_risk_v1'
                    or not isinstance(item.state, ObservationState)):
                return 'INVALID'
            if not item.stamp.fresh(now_s, .1, frame) or item.stamp.frame != frame:
                return 'STALE'
        for state, outcome in ((ObservationState.OCCUPIED, 'HAZARD'), (ObservationState.INVALID, 'INVALID'),
                               (ObservationState.STALE, 'STALE'), (ObservationState.UNKNOWN, 'UNKNOWN')):
            if any(s.state == state for s in observation.sectors):
                return outcome
        # Even a forged all-CLEAR risk-only report cannot authorize actual motion.
        return 'NOT_READY'
    if observation is None:
        return 'UNKNOWN'
    if (observation.evidence_kind != 'SYNTHETIC_TEST'
            or observation.target_key != plan.target_key):
        return 'INVALID'
    expected = {'TARGET_FRONT', 'SIDE', 'TARGET_REAR'}
    if len(observation.sectors) != 3 or {s.sector for s in observation.sectors} != expected:
        return 'UNKNOWN'
    for item in observation.sectors:
        if (not isinstance(item.state, ObservationState) or item.stamp.source != Source.MOCK
                or item.stamp.valid is not True or not item.producer
                or type(item.coverage_complete) is not bool
                or not finite(item.assessed_horizon_s) or item.assessed_horizon_s < 0):
            return 'INVALID'
        if not item.stamp.fresh(now_s, .1, frame) or item.stamp.frame != frame:
            return 'STALE'
    if any(s.state == ObservationState.INVALID for s in observation.sectors):
        return 'INVALID'
    if any(s.state == ObservationState.OCCUPIED for s in observation.sectors):
        return 'HAZARD'
    if any(s.state != ObservationState.CLEAR or not s.coverage_complete
           or s.assessed_horizon_s < plan.horizon_s for s in observation.sectors):
        return 'UNKNOWN'
    return 'CLEAR'


@dataclass(frozen=True)
class LaneChangeOutput:
    phase: Phase
    safety: str
    reason: str
    motion_target: MotionTarget | None
    control_target: MotionTarget | None  # Separate lateral tracking target when braking.
    command: ControlCommand


class LaneChangeCoordinator:
    def __init__(self, plan, *, offline_synthetic=False):
        self.plan = plan
        self.route = plan.route()
        self.offline_synthetic = offline_synthetic is True
        self.controller = Controller()  # Both policy defaults remain Baseline.
        self.phase = Phase.PREPARE
        self._settle_since = None
        self._previous_clock = None
        self._last_steer = 0.
        self._latched_reason = None
        self._last_s = None

    def step(self, world, observation, dt=.05):
        ego = world.ego
        now, frame = world.stamp.timestamp_s, world.stamp.frame
        clock_valid = (finite(now) and now >= 0 and type(frame) is int and frame >= 0
                       and finite(dt) and .001 <= dt <= .2)
        if self._previous_clock is not None and clock_valid:
            old_time, old_frame = self._previous_clock
            clock_valid = frame == old_frame+1 and abs(now-old_time-dt) < 1e-6
        pose_valid = ego.position.valid() and finite(ego.yaw_rad)
        stamps = (ego.stamp, world.stamp, world.signal.stamp, world.route.stamp)
        if world.lead is not None:
            stamps += (world.lead.stamp,)
        inputs_valid = (clock_valid and pose_valid and finite(ego.speed_mps) and ego.speed_mps >= 0
                        and all(s.source != Source.GROUND_TRUTH and s.fresh(now, .1, frame)
                                and s.frame == frame for s in stamps)
                        and (self.offline_synthetic or all(s.source != Source.MOCK for s in stamps)))
        if clock_valid:
            self._previous_clock = now, frame
        if not inputs_valid:
            self.phase = Phase.FAULT_STOP
            self._latched_reason = 'invalid_sensor_or_clock'
            stamp = Stamp(Source.DERIVED, now if finite(now) and now >= 0 else 0.,
                          frame if type(frame) is int and frame >= 0 else 0, False)
            # No reliable pose: retain last bounded steering while braking. NOT a safety proof.
            return LaneChangeOutput(self.phase, 'INVALID', self._latched_reason, None, None,
                                    ControlCommand(self._last_steer, 0., 1., stamp))
        safety = assess_safety(observation, self.plan, now, frame,
                               offline_synthetic=self.offline_synthetic)
        s, t = self.plan.coordinates(ego.position)
        active = self.phase in (Phase.EXECUTE, Phase.SETTLE, Phase.COMPLETE)
        bounds = None if active or self._latched_reason else self.plan.pair['from_bounds']
        heading_error = math.atan2(math.sin(ego.yaw_rad-self.plan.pair['geometry']['hdg']),
                                   math.cos(ego.yaw_rad-self.plan.pair['geometry']['hdg']))
        if (not self.plan.body_inside(ego.position, ego.yaw_rad, bounds)
                or not self.plan.start_s-1 <= s <= self.plan.end_s+.5
                or abs(heading_error) > math.radians(30)
                or (self._last_s is not None and s < self._last_s-.5)):
            self.phase, self._latched_reason = Phase.FAULT_STOP, 'body_or_route_boundary'
        self._last_s = s
        if active and safety != 'CLEAR' and self._latched_reason is None:
            self.phase = Phase.HAZARD_STOP if safety == 'HAZARD' else Phase.FAULT_STOP
            self._latched_reason = 'during_change_'+safety.lower()
        if self._latched_reason is None:
            if self.phase == Phase.PREPARE and (s >= self.plan.change_start_s-10-1e-6 or safety != 'CLEAR'):
                self.phase = Phase.SAFETY_CHECK
            elif self.phase == Phase.SAFETY_CHECK and safety == 'CLEAR':
                if s > self.plan.change_start_s-5+1e-6:
                    self.phase, self._latched_reason = Phase.FAULT_STOP, 'missed_prepare_gate'
                else:
                    self.phase = Phase.EXECUTE
            elif self.phase == Phase.EXECUTE and s >= self.plan.change_end_s-1e-6:
                self.phase = Phase.SETTLE
            if self.phase == Phase.SETTLE:
                angle = math.atan2(math.sin(ego.yaw_rad-self.plan.pair['geometry']['hdg']),
                                   math.cos(ego.yaw_rad-self.plan.pair['geometry']['hdg']))
                settled = (abs(t-sum(self.plan.pair['to_bounds'])/2) <= .2 and abs(angle) <= math.radians(3)
                           and self.plan.body_inside(ego.position, ego.yaw_rad, self.plan.pair['to_bounds']))
                self._settle_since = (now if self._settle_since is None else self._settle_since) if settled else None
                if s >= self.plan.settle_end_s-1e-6 and self._settle_since is not None and now-self._settle_since >= 1.-1e-9:
                    self.phase = Phase.COMPLETE
                elif s >= self.plan.end_s-5-1e-6:
                    self.phase, self._latched_reason = Phase.FAULT_STOP, 'settle_not_confirmed'
        # Never expose a lateral-change target before clearance. At a mid-change stop,
        # retain the connected path and brake; no automatic return to the source lane.
        source_only = self.phase in (Phase.PREPARE, Phase.SAFETY_CHECK)
        if source_only:
            point = self.plan.pose(min(s+5, self.plan.end_s), source_lane=True)[0]
        else:
            hint = max(0, min(len(self.route.lengths)-1, int((s-self.plan.start_s)/.5)))
            projection = self.route.project(ego.position, hint)
            point = self.route.at(projection.s+5)
        stamp = Stamp(Source.DERIVED, now, frame, True)
        route = RouteProgress(point, max(0., min(1., (s-self.plan.start_s)/(self.plan.end_s-self.plan.start_s))), False, stamp)
        prepared = replace(world, route=route)
        # Initial ego-only fixture is explicit; a live front/side/rear producer is NOT_READY.
        motion = decide(prepared, BehaviorConfig(cruise_speed_mps=self.plan.speed_mps,
                                                 lead_enabled=world.lead is not None))
        motion = endpoint_target(motion, self.plan.end_s-s)
        reason = self._latched_reason or safety
        force_brake = (safety != 'CLEAR' or self._latched_reason is not None
                       or self.phase == Phase.SAFETY_CHECK or motion.stop_required)
        if force_brake:
            motion = replace(motion, speed_mps=0., stop_required=True, reasons=motion.reasons+(reason,))
            tracking = replace(motion, target=point, stop_required=False)
        else:
            tracking = motion
        command = self.controller.step(ego, tracking, dt)
        if force_brake:
            # Preserve lateral route tracking; do not weaken the brake contract.
            self.controller.integral = 0.
            command = replace(command, throttle=0., brake=1.)
        self._last_steer = command.steer
        return LaneChangeOutput(self.phase, safety, reason, motion, tracking, command)
