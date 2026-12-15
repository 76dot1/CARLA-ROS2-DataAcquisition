"""Dedicated PI experiment contracts; shared control and perception stay unchanged."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
import math

from .controller import Controller, validate_integral_policy, validate_integral_parameters, CONTINUOUS_INTEGRAL_POLICIES
from .throttle_damping import BASELINE_OUTPUT_POLICY, RISE_THROTTLE_POLICY, validate_output_policy
from .m3_urban_ego import UrbanEgoControl, route_from
from .types import Source

REQUEST = 20 / 3.6


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     allow_nan=False).encode()).hexdigest()


def validate_plan(plan):
    policy=validate_integral_policy(plan['controller_integral_policy'])
    candidate2=policy in CONTINUOUS_INTEGRAL_POLICIES
    output_policy=plan.get('controller_output_policy',BASELINE_OUTPUT_POLICY)
    validate_output_policy(output_policy,plan.get('controller_output_parameters'))
    candidate4=output_policy==RISE_THROTTLE_POLICY
    if candidate4 and policy!='baseline':raise ValueError('OUTPUT_REQUIRES_BASELINE_INTEGRAL')
    expected = dict(schema_version=3 if candidate4 else 2 if candidate2 else 1, map='Town02', blueprint='vehicle.lincoln.mkz_2020',
        dt=.05, request_mps=REQUEST, profile='N0', seed=2042, startup_control_ticks=4,
        lead_enabled=False, detector_enabled=False, signal_mode='STATIC_ABSENCE_WITH_LIVE_GUARD',
        tick_policy='NO_CATCH_UP', renderer_override=None, stop_speed_mps=.2, stop_hold_s=1.,
        endpoint_position_tolerance_m=.5, max_ticks=1200, wall_timeout_s=180,
        display_stride=10, evidence_budget_bytes=199229440)
    for key, value in expected.items():
        if type(plan.get(key)) is not type(value) or plan[key] != value:
            raise ValueError('STRAIGHT_PLAN_' + key)
    validate_integral_parameters(policy,plan.get('controller_integral_parameters'))
    extra={'controller_integral_parameters'} if candidate2 else set()
    if candidate4:extra|={'controller_output_policy','controller_output_parameters'}
    if set(plan) != set(expected) | {'controller_integral_policy', 'route_file', 'criteria_file'} | extra:
        raise ValueError('UNKNOWN_STRAIGHT_PLAN_KEYS')
    return plan


def compare_plans(baseline, candidate):
    validate_plan(baseline); validate_plan(candidate)
    candidate4=candidate.get('controller_output_policy')==RISE_THROTTLE_POLICY
    if (baseline['controller_integral_policy']!='baseline' or baseline.get('controller_output_policy',BASELINE_OUTPUT_POLICY)!=BASELINE_OUTPUT_POLICY
            or (not candidate4 and candidate['controller_integral_policy'] not in (
                'release_positive_on_target',*CONTINUOUS_INTEGRAL_POLICIES))):
        raise ValueError('EXPECTED_BASELINE_CANDIDATE_ORDER')
    a, b = deepcopy(baseline), deepcopy(candidate)
    a.pop('controller_integral_policy'); b.pop('controller_integral_policy')
    candidate2=candidate['controller_integral_policy'] in CONTINUOUS_INTEGRAL_POLICIES
    if candidate2:
        b.pop('controller_integral_parameters')
        b['schema_version']=a['schema_version']  # Policy metadata version, never a scenario difference.
    if candidate4:
        b.pop('controller_output_policy');b.pop('controller_output_parameters')
        b['schema_version']=a['schema_version']
    if a != b:
        raise ValueError('UNAPPROVED_PAIR_DIFFERENCE')
    return dict(status='PASS', only_difference='controller_output_policy_and_parameters' if candidate4 else 'controller_integral_policy_and_parameters' if candidate2 else 'controller_integral_policy', common_sha256=digest(a))


def make_control(document, environment, plan):
    validate_plan(plan)
    # No fake RGB GREEN or fake lead observation. The empty signal manager is
    # permitted only by verified static absence plus a live, abort-only supervisor.
    controller = Controller(environment['wheelbase_m'], environment['max_steer_rad'],
                            integral_policy=plan['controller_integral_policy'],
                            integral_parameters=plan.get('controller_integral_parameters'),
                            output_policy=plan.get('controller_output_policy',BASELINE_OUTPUT_POLICY),
                            output_parameters=plan.get('controller_output_parameters'))
    return UrbanEgoControl(document, [], controller, environment['front_bumper_m'])


def validate_sensor(ego, clock):
    if (ego.stamp.source not in (Source.SENSOR, Source.DERIVED)
            or not ego.stamp.fresh(clock.timestamp_s, .1, clock.frame)
            or ego.stamp.frame != clock.frame or ego.stamp.timestamp_s != clock.timestamp_s
            or not ego.position.valid() or not math.isfinite(ego.yaw_rad)
            or not math.isfinite(ego.speed_mps) or ego.speed_mps < 0):
        raise ValueError('INVALID_SENSOR_EGO')


def measurement_interference(row):
    reasons = []
    if row['mode'] != 'CRUISE' or row['abort'] or row['target']['stop_required']:
        reasons.append('NOT_CONTINUOUS_CRUISE')
    if not math.isclose(row['target']['speed_mps'], REQUEST, abs_tol=1e-9):
        reasons.append('FINAL_TARGET_CHANGED')
    if row['signal']['relevant'] or not row['signal']['stamp']['valid']:
        reasons.append('SIGNAL_OR_ABSENCE_INVALID')
    if row['lead'] is not None or row['lead_mode'] != 'DISABLED_BY_SCENARIO':
        reasons.append('LEAD_INTERFERENCE')
    for name in ('signal', 'lead'):
        if row['caps'].get(name) is not None:
            reasons.append(name.upper() + '_CAP')
    for name in ('curvature', 'endpoint'):
        if row['caps'].get(name, -1) < REQUEST - 1e-9:
            reasons.append(name.upper() + '_CAP')
    return reasons


class MeasurementWindow:
    """Sensor distance from first applied positive command; no GT control input."""
    def __init__(self, distance_m=40.1, time_s=15.):
        self.distance_m=distance_m; self.time_s=time_s
        self.origin=None; self.distance_end=None; self.time_end=None
        self.interference=[]

    def observe(self, row):
        applied=all(row.get(k) is True for k in ('attempted','returned','cycle_completed'))
        if self.origin is None and row['mode']=='CRUISE' and row['command']['throttle']>0 and applied:
            self.origin=dict(frame=row['frame'],time=row['time'],progress_m=row['progress_m'])
        if self.origin is None:
            return dict(started=False, complete=False)
        elapsed=row['time']-self.origin['time']; distance=row['progress_m']-self.origin['progress_m']
        # The first boundary-crossing state closes the preceding held interval.
        # Its command belongs to the next interval, not to the closed window.
        if self.distance_end is None and distance>=self.distance_m:
            self.distance_end=dict(frame=row['frame'],time=row['time'],distance_m=distance)
        if self.time_end is None and elapsed>=self.time_s-1e-6:
            self.time_end=dict(frame=row['frame'],time=row['time'])
        active=self.distance_end is None or self.time_end is None
        reasons=measurement_interference(row) if active else []
        if reasons:self.interference.append(dict(frame=row['frame'],reasons=reasons))
        return dict(started=True, origin=self.origin, elapsed_s=elapsed, distance_m=distance,
                    distance_end=self.distance_end, time_end=self.time_end,
                    complete=not active, interference=reasons)


def initial_gate(ego, truth, route):
    """Evaluation/abort only. The GT state never enters Controller.step."""
    start=route.points[0]
    distances=[math.hypot(x.position.x_m-start.x_m,x.position.y_m-start.y_m) for x in (ego,truth)]
    yaw=math.atan2(route.points[1].y_m-start.y_m,route.points[1].x_m-start.x_m)
    if (max(distances)>.05 or max(ego.speed_mps,truth.speed_mps)>.2
            or any(abs(math.remainder(x.yaw_rad-yaw,2*math.pi))>math.radians(.5) for x in (ego,truth))):
        raise ValueError('INITIAL_STATE_GATE')
    return dict(sensor=asdict(ego),gt=asdict(truth),spawn_distances_m=distances,
                controller_integral=0.,controller_previous_target=None)
