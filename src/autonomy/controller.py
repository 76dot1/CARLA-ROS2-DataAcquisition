"""Geometric lookahead steering and bounded PI speed feedback."""
from dataclasses import replace
import math
from .types import ControlCommand, Stamp, Source, finite
from .throttle_damping import BASELINE_OUTPUT_POLICY, ThrottleDamping, validate_output_policy


BASELINE_INTEGRAL_POLICY = 'baseline'
RELEASE_POSITIVE_INTEGRAL_POLICY = 'release_positive_on_target'
APPROACH_INTEGRAL_POLICY = 'approach_rise_continuous'
NEAR_TARGET_INTEGRAL_POLICY = 'near_target_approach_rise'
CONTINUOUS_INTEGRAL_POLICIES = (APPROACH_INTEGRAL_POLICY, NEAR_TARGET_INTEGRAL_POLICY)


def validate_integral_parameters(policy, parameters=None):
    """Explicit continuous-policy SI parameters; legacy policies cannot use them."""
    validate_integral_policy(policy)
    if policy not in CONTINUOUS_INTEGRAL_POLICIES:
        if parameters is not None:
            raise ValueError('Integral parameters require approach_rise_continuous')
        return None
    limits = {'approach_width_mps': (.05, 5.), 'prediction_time_s': (.05, 1.),
              'rise_filter_time_s': (.05, 1.), 'integral_decay_time_s': (.25, 10.)}
    if not isinstance(parameters, dict) or set(parameters) != set(limits):
        raise ValueError('Explicit Candidate 2 integral parameters required')
    for name, (low, high) in limits.items():
        if not finite(parameters[name]) or not low <= parameters[name] <= high:
            raise ValueError('Invalid integral parameter: '+name)
    return dict(parameters)


def validate_integral_policy(policy):
    if policy not in (BASELINE_INTEGRAL_POLICY, RELEASE_POSITIVE_INTEGRAL_POLICY, *CONTINUOUS_INTEGRAL_POLICIES):
        raise ValueError('Invalid controller integral policy')
    return policy


def endpoint_target(target, remaining_m, deceleration=1.5):
    if not finite(remaining_m) or deceleration <= 0:
        raise ValueError('Invalid endpoint constraint')
    cap=math.sqrt(2*deceleration*max(0.,remaining_m-.25))
    if cap < target.speed_mps:
        return replace(target,speed_mps=cap,stop_required=cap==0,
                       reasons=target.reasons+('endpoint_limit',))
    return target


class Controller:
    def __init__(self,wheelbase_m=2.85,max_steer_rad=.70,*,integral_policy=BASELINE_INTEGRAL_POLICY,
                 integral_parameters=None, output_policy=BASELINE_OUTPUT_POLICY, output_parameters=None):
        if not finite(wheelbase_m) or not finite(max_steer_rad) or min(wheelbase_m,max_steer_rad)<=0:
            raise ValueError('Invalid steering geometry')
        self.wheelbase=wheelbase_m
        self.max_steer=max_steer_rad
        self.integral_policy=validate_integral_policy(integral_policy)
        self.integral_parameters=validate_integral_parameters(integral_policy,integral_parameters)
        self.output_parameters=validate_output_policy(output_policy,output_parameters)
        self.output_policy=output_policy
        if self.output_parameters is not None and integral_policy!=BASELINE_INTEGRAL_POLICY:
            raise ValueError('Throttle damping requires unchanged Baseline integral')
        self._throttle_damping=ThrottleDamping(self.output_parameters) if self.output_parameters is not None else None
        self.integral=0.
        self.previous_target=None
        self._rise_previous=None
        self._rise_acceleration=0.
        self.last_integral_trace=None

    @property
    def last_output_trace(self):
        return self._throttle_damping.trace if self._throttle_damping is not None else None

    def _reset_rise(self):
        self._rise_previous=None
        self._rise_acceleration=0.
        self.last_integral_trace=None

    def _approach_integral(self,ego,target,error,dt):
        """Current/past sensor samples only; never a vehicle dynamics prediction."""
        p=self.integral_parameters
        previous=self._rise_previous
        elapsed=dt
        if previous is not None:
            speed,timestamp,frame,desired=previous
            elapsed=ego.stamp.timestamp_s-timestamp
            if (ego.stamp.frame!=frame+1 or not .001<=elapsed<=.2
                    or abs(elapsed-dt)>1e-6):
                self._reset_rise()
                raise ValueError('Candidate 2 sensor clock discontinuity')
            if target.speed_mps!=desired:
                self._rise_acceleration=0.
                previous=None
        weight=0.
        if previous is not None:
            rate=(ego.speed_mps-previous[0])/elapsed
            if not finite(rate):
                self._reset_rise()
                raise ValueError('Candidate 2 nonfinite speed trend')
            alpha=-math.expm1(-elapsed/p['rise_filter_time_s'])
            self._rise_acceleration=(1-alpha)*self._rise_acceleration+alpha*rate
            if not finite(self._rise_acceleration):
                self._reset_rise()
                raise ValueError('Candidate 2 nonfinite filtered trend')
            rise=max(0.,self._rise_acceleration)
            width=p['approach_width_mps'];ahead=p['prediction_time_s']*rise
            weight=max(0.,min(1.,(width+ahead-error)/width))*min(1.,ahead/width)
        if self.integral_policy==NEAR_TARGET_INTEGRAL_POLICY:
            # Sensor error alone bounds activation; a large rise cannot move it earlier.
            proximity=max(0.,min(1.,1-error/p['approach_width_mps']))
            near_weight=proximity*proximity*(3-2*proximity)
            approach_weight=weight
            weight*=near_weight
        self._rise_previous=(ego.speed_mps,ego.stamp.timestamp_s,ego.stamp.frame,target.speed_mps)
        trial=max(-2.,min(2.,self.integral+elapsed*((1-weight)*max(error,0.)+min(error,0.))))
        decay=weight*(-math.expm1(-elapsed/p['integral_decay_time_s']))*max(trial,0.)
        self.last_integral_trace=dict(sensor_dt_s=elapsed,filtered_rise_mps2=self._rise_acceleration,
            weight=weight,error_mps=error,integral_before=self.integral,integral_trial=trial,
            positive_decay=decay,integral_used=trial-decay)
        if self.integral_policy==NEAR_TARGET_INTEGRAL_POLICY:
            self.last_integral_trace.update(approach_weight=approach_weight,near_weight=near_weight)
        return trial-decay

    def step(self,ego,target,dt=.05):
        if not finite(dt) or dt<=0:
            if self._throttle_damping is not None:self._throttle_damping.reset()
            if self.integral_policy in CONTINUOUS_INTEGRAL_POLICIES:self._reset_rise()
            raise ValueError('Invalid dt')
        if self.integral_policy in CONTINUOUS_INTEGRAL_POLICIES and not .001<=dt<=.2:
            self._reset_rise()
            raise ValueError('Candidate 2 dt outside numerical range')
        if self._throttle_damping is not None and not .001<=dt<=.2:
            self._throttle_damping.reset()
            raise ValueError('Throttle damping dt outside numerical range')
        stamp=Stamp(Source.DERIVED,ego.stamp.timestamp_s,ego.stamp.frame,True)
        valid=(ego.position.valid() and finite(ego.yaw_rad) and finite(ego.speed_mps)
               and ego.speed_mps>=0 and finite(target.speed_mps) and target.speed_mps>=0
               and ego.stamp.valid and target.stamp.fresh(ego.stamp.timestamp_s,.1,ego.stamp.frame)
               and target.stamp.frame==ego.stamp.frame)
        if self.integral_policy in CONTINUOUS_INTEGRAL_POLICIES or self._throttle_damping is not None:
            valid=valid and ego.stamp.source in (Source.SENSOR,Source.DERIVED)
        if not valid or target.stop_required:
            if self._throttle_damping is not None:self._throttle_damping.reset()
            self.integral=0.
            if self.integral_policy in CONTINUOUS_INTEGRAL_POLICIES:self._reset_rise()
            return ControlCommand(0.,0.,1.,stamp)
        if target.target is None or not target.target.valid():
            if self._throttle_damping is not None:self._throttle_damping.reset()
            self.integral=0.
            if self.integral_policy in CONTINUOUS_INTEGRAL_POLICIES:self._reset_rise()
            return ControlCommand(0.,0.,1.,stamp)
        if self._throttle_damping is not None:self._throttle_damping.observe(ego,target,dt)
        integral_before=self.integral
        dx,dy=target.target.x_m-ego.position.x_m,target.target.y_m-ego.position.y_m
        local_y=-math.sin(ego.yaw_rad)*dx+math.cos(ego.yaw_rad)*dy
        angle=math.atan2(2*self.wheelbase*local_y,max(dx*dx+dy*dy,.01))
        steer=max(-1.,min(1.,angle/self.max_steer))
        error=target.speed_mps-ego.speed_mps
        if self.previous_target is not None and target.speed_mps<self.previous_target-.05:
            self.integral=min(0.,self.integral)
        self.previous_target=target.speed_mps
        # Opt-in: release only positive stored I before this cycle's PI output.
        if self.integral_policy==RELEASE_POSITIVE_INTEGRAL_POLICY and error<=0 and self.integral>0:
            self.integral=0.
        candidate=max(-2.,min(2.,self.integral+error*dt))
        if self.integral_policy in CONTINUOUS_INTEGRAL_POLICIES:
            candidate=self._approach_integral(ego,target,error,dt)
        effort=.55*error+.18*candidate
        if -1 < effort < 1:
            self.integral=candidate
        if self.integral_policy in CONTINUOUS_INTEGRAL_POLICIES:
            self.last_integral_trace.update(p_term=.55*error,i_term=.18*candidate,
                effort=effort,integral_stored=self.integral)
        if self._throttle_damping is not None:
            throttle,brake=self._throttle_damping.apply(effort,error,integral_before,candidate,self.integral)
            return ControlCommand(steer,throttle,brake,stamp)
        return ControlCommand(steer,max(0.,min(1.,effort)),max(0.,min(1.,-effort)),stamp)
