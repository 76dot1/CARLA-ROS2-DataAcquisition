"""First M2 sensor-control policy, PURE DRY-RUN: no adapter or actuator handle.

INVALID is an event immediately followed by latched ABORT in the same cycle.
There is no last-good EgoState cache, prediction, relabeling, or GT fallback.
"""
from dataclasses import dataclass
import math

from .controller import Controller, endpoint_target
from .localization import SensorEgoProvider
from .m2_entry import EntryAssessment, FROZEN_SHA256, load_frozen
from .route import Route
from .sensor_contract import EgoEstimate, MeasurementOrigin, SimulationClock, stamp_error
from .types import Behavior, ControlCommand, EgoState, MotionTarget, Point, Source, Stamp, finite


def brake_candidate(clock):
    # Same values as M1 CarlaAdapter.emergency_brake()/Controller stop path.
    # Invalid clock is marked invalid, never disguised as a fresh sensor stamp.
    valid = isinstance(clock, SimulationClock) and clock.valid()
    stamp = Stamp(Source.DERIVED, clock.timestamp_s if valid else 0.,
                  clock.frame if valid else 0, valid)
    return ControlCommand(0., 0., 1., stamp)


@dataclass(frozen=True)
class ReadinessDecision:
    state: str
    events: tuple[str, ...]
    reason: str
    ego: EgoState | None = None


class ReadinessGate:
    def __init__(self, frozen_path, start_clock):
        if not isinstance(start_clock, SimulationClock) or not start_clock.valid():
            raise ValueError('Valid arming clock required')
        self.limits = load_frozen(frozen_path)['entry']
        self.start = start_clock
        self.last_clock = start_clock
        self.state = 'INITIALIZING'
        self.abort_reason = None
        self.initializing_seen = False

    def _abort(self, reason):
        self.state = 'ABORT'
        self.abort_reason = reason
        return ReadinessDecision('ABORT', ('INVALID','ABORT'), reason)

    def accept(self, estimate, clock):
        if self.state == 'ABORT':
            return ReadinessDecision('ABORT', ('ABORT',), self.abort_reason)
        if not isinstance(clock, SimulationClock) or not clock.valid():
            return self._abort('INVALID_CLOCK')
        if clock.frame != self.last_clock.frame+1 or not math.isclose(
                clock.timestamp_s-self.last_clock.timestamp_s, .05, rel_tol=0, abs_tol=1e-6):
            return self._abort('CONTROL_CLOCK_GAP_OR_REGRESSION')
        self.last_clock = clock
        if type(estimate) is not EgoEstimate:return self._abort('INVALID_ESTIMATE_TYPE')
        if self.state == 'INITIALIZING' and clock.timestamp_s-self.start.timestamp_s > self.limits['availability']['initialization_max_s']:
            return self._abort('INITIALIZATION_TIMEOUT')
        if estimate.status == 'INITIALIZING' and self.state == 'INITIALIZING' and estimate.ego is None:
            self.initializing_seen = True
            return ReadinessDecision('INITIALIZING', ('INITIALIZING',), 'WAITING_FOR_SENSOR_PAIRS')
        if estimate.status != 'READY' or type(estimate.ego) is not EgoState:
            return self._abort(estimate.status if estimate.status != 'READY' else 'READY_WITHOUT_EGO')
        ego = estimate.ego
        if not self.initializing_seen:return self._abort('READY_BEFORE_INITIALIZATION')
        if (type(ego.stamp) is not Stamp or ego.stamp.source is not Source.DERIVED
                or not ego.stamp.fresh(clock.timestamp_s, self.limits['timing']['age_max_s'], clock.frame)
                or ego.stamp.frame != clock.frame):
            return self._abort('INVALID_EGO_STAMP_OR_AGE')
        if (type(ego.position) is not Point or not ego.position.valid() or not finite(ego.speed_mps)
                or ego.speed_mps < 0 or not finite(ego.yaw_rad) or not -math.pi <= ego.yaw_rad <= math.pi):
            return self._abort('INVALID_EGO_NUMERIC')
        # Speed requires BOTH previous/current GNSS+IMU pairs; retain provenance.
        origins = estimate.origins
        if type(origins) is not tuple or len(origins) != 4 or any(type(o) is not MeasurementOrigin for o in origins):
            return self._abort('INVALID_PROVENANCE')
        for pair, frame in ((origins[:2],clock.frame-1),(origins[2:],clock.frame)):
            if any(stamp_error(o.stamp,clock) or o.stamp.frame != frame for o in pair):
                return self._abort('INVALID_PROVENANCE')
            if pair[0].stamp.timestamp_s != pair[1].stamp.timestamp_s:
                return self._abort('PROVENANCE_PAIR_MISMATCH')
        if origins[-1].stamp.timestamp_s != ego.stamp.timestamp_s:
            return self._abort('PROVENANCE_TIME_MISMATCH')
        if not math.isclose(origins[-1].stamp.timestamp_s-origins[0].stamp.timestamp_s,.05,rel_tol=0,abs_tol=1e-6):
            return self._abort('PROVENANCE_INTERVAL_MISMATCH')
        self.state = 'READY'
        return ReadinessDecision('READY', ('READY',), 'CURRENT_SENSOR_STATE', ego)


@dataclass(frozen=True)
class DryRunCycle:
    decision: ReadinessDecision
    cruise_command: ControlCommand | None
    protective_command: ControlCommand | None
    applied: bool = False


class SensorControlDryRun:
    """Candidate generation only. No apply_control, tick, GT, or Behavior inputs."""
    def __init__(self, provider, route, controller, assessment, frozen_path, start_clock):
        if (type(assessment) is not EntryAssessment or not assessment.passed
                or not assessment.checks or not all(value is True for _,value in assessment.checks)
                or assessment.profile not in ('N0', 'N1') or assessment.gate_sha256 != FROZEN_SHA256):
            raise ValueError('N0/N1 Entry evidence must pass before dry-run arming')
        if type(provider) is not SensorEgoProvider or type(controller) is not Controller or type(route) is not Route:
            raise TypeError('Explicit sensor provider and existing Controller required')
        self.provider, self.route, self.controller = provider, route, controller
        self.gate = ReadinessGate(frozen_path, start_clock)
        self.hint = 0

    def step(self, gnss, imu, clock):
        if self.gate.state == 'ABORT':
            decision = self.gate.accept(None,clock)
        else:
            try:
                decision = self.gate.accept(self.provider.update(gnss,imu,clock),clock)
            except Exception as exc:
                decision = self.gate._abort(f'PROVIDER_OR_GATE_EXCEPTION: {type(exc).__name__}: {exc}')
        if decision.state != 'READY':
            return DryRunCycle(decision, None, brake_candidate(clock))
        ego = decision.ego
        try:
            projection = self.route.project(ego.position,self.hint)
            self.hint = projection.segment
            target = MotionTarget(self.route.at(projection.s+4.+.3*ego.speed_mps),
                                  20/3.6,False,Behavior.CRUISE,('m2_fixed_cruise_dry_run',),ego.stamp)
            target = endpoint_target(target,self.route.length-projection.s)
            return DryRunCycle(decision,self.controller.step(ego,target,.05),None)
        except Exception as exc:
            decision = self.gate._abort(f'CONTROL_CANDIDATE_EXCEPTION: {type(exc).__name__}: {exc}')
            return DryRunCycle(decision,None,brake_candidate(clock))
