"""Endpoint evaluation only; never supplies truth to perception or control."""
import math

from .m3_urban_ego import project_static
from .types import Source, finite
from .validation_semantics import StopDuration


def termination_mode(plan):
    """Absent mode preserves the original runner, including its legacy fallback."""
    mode = plan.get('termination_mode', 'b_stop')
    if mode not in ('b_stop', 'endpoint'):
        raise ValueError('INVALID_URBAN_TERMINATION_MODE')
    if mode == 'endpoint':
        tolerance = plan.get('endpoint_position_tolerance_m')
        if (not finite(tolerance) or not 0 < tolerance <= .5
                or not finite(plan.get('stop_speed_mps')) or not finite(plan.get('stop_hold_s'))
                or plan.get('stop_speed_mps') != .2 or plan.get('stop_hold_s') != 1.
                or type(plan.get('startup_control_ticks')) is not int or plan['startup_control_ticks'] != 4
                or type(plan.get('max_ticks')) is not int
                or not plan['startup_control_ticks'] < plan['max_ticks'] <= 2400):
            raise ValueError('INVALID_ENDPOINT_COMPLETION_POLICY')
    return mode


class EndpointCompletion:
    """Both origins near the endpoint, after signal retirement, for one second.

    Truth is read solely for independent evaluation. A satisfied sample does not
    change MotionTarget/ControlCommand and cannot bypass lifecycle result gates.
    """
    def __init__(self, route, position_tolerance_m, required_signals):
        self.route = route
        self.tolerance = position_tolerance_m
        self.required_signals = required_signals
        self.hold = StopDuration(1.)
        self.last = None

    def observe(self, ego, truth, clock, row, margin, *, startup):
        for name, state, sources in (
                ('SENSOR', ego, (Source.SENSOR, Source.DERIVED)),
                ('GT', truth, (Source.GROUND_TRUTH,))):
            stamp = state.stamp
            if (stamp.source not in sources or stamp.valid is not True
                    or stamp.frame != clock.frame or stamp.timestamp_s != clock.timestamp_s
                    or not state.position.valid() or not finite(state.speed_mps)
                    or state.speed_mps < 0):
                raise ValueError('ENDPOINT_EVALUATION_INVALID_' + name)
        if not finite(margin) or margin < 0:
            raise ValueError('ENDPOINT_EVALUATION_INVALID_CORRIDOR')
        remaining = row['remaining_m']
        if not finite(remaining):
            raise ValueError('ENDPOINT_EVALUATION_INVALID_PROGRESS')
        end = self.route.points[-1]
        sensor_distance = math.hypot(ego.position.x_m-end.x_m, ego.position.y_m-end.y_m)
        gt_distance = math.hypot(truth.position.x_m-end.x_m, truth.position.y_m-end.y_m)
        gt_remaining = self.route.length-project_static(self.route, truth.position).s
        position_ok = (abs(remaining) <= self.tolerance and sensor_distance <= self.tolerance
                       and abs(gt_remaining) <= self.tolerance and gt_distance <= self.tolerance)
        signals_passed = row['retired_signals'] == self.required_signals
        normal_stop = (not startup and not row['abort'] and row['mode'] == 'ENDPOINT'
                       and 'endpoint' in row['binding'] and row['target']['stop_required']
                       and row['target']['speed_mps'] == 0
                       and row['command']['brake'] > 0 and row['command']['throttle'] == 0)
        applied = row['attempted'] is True and row['returned'] is True and row['cycle_completed'] is True
        stopped = ego.speed_mps <= .2 and truth.speed_mps <= .2
        # A gap in simulated time cannot be credited as an observed one-second hold.
        if (self.hold.last_timestamp is not None
                and not math.isclose(clock.timestamp_s-self.hold.last_timestamp, .05, rel_tol=0, abs_tol=1e-6)):
            self.hold.reset()
        complete = self.hold.update(clock.timestamp_s, clock.frame,
                                    bool(normal_stop and applied and signals_passed and position_ok and stopped))
        self.last = dict(scope='EVALUATION_ONLY_NO_CONTROL_FEEDBACK',
            sensor_remaining_m=remaining, gt_remaining_m=gt_remaining,
            sensor_endpoint_distance_m=sensor_distance, gt_endpoint_distance_m=gt_distance,
            position_tolerance_m=self.tolerance, position_ok=position_ok,
            signals_passed=signals_passed, normal_endpoint_stop=bool(normal_stop),
            command_applied=applied, sensor_speed_mps=ego.speed_mps, gt_speed_mps=truth.speed_mps,
            stop_speed_mps=.2, both_speeds_ok=stopped, whole_body_margin_m=margin,
            hold=self.hold.summary(), complete=complete)
        return self.last

    def timeout_reason(self, b_acquired):
        if not b_acquired:
            return 'ENDPOINT_TIMEOUT_BEFORE_B_ACQUISITION'
        if not self.last or not self.last['signals_passed']:
            return 'ENDPOINT_TIMEOUT_WAITING_FOR_B_PASSAGE'
        if not self.last['position_ok']:
            return 'ENDPOINT_TIMEOUT_OUTSIDE_POSITION_TOLERANCE'
        if not self.last['normal_endpoint_stop']:
            return 'ENDPOINT_TIMEOUT_NO_NORMAL_ENDPOINT_STOP'
        return 'ENDPOINT_TIMEOUT_STOP_HOLD_NOT_MET'
