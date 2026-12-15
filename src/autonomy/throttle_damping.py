"""Opt-in sensor-rise output attenuation. Never changes PI/integral or brake."""
import math
from .types import finite

BASELINE_OUTPUT_POLICY = 'baseline'
RISE_THROTTLE_POLICY = 'near_target_rise_throttle'


def validate_output_policy(policy, parameters=None):
    if policy == BASELINE_OUTPUT_POLICY:
        if parameters is not None:
            raise ValueError('Baseline output has no parameters')
        return None
    if policy != RISE_THROTTLE_POLICY:
        raise ValueError('Invalid controller output policy')
    limits = {'approach_width_mps': (.05, 5.), 'rise_filter_time_s': (.05, 1.),
              'rise_scale_mps2': (.1, 20.), 'max_attenuation': (.01, .8)}
    if not isinstance(parameters, dict) or set(parameters) != set(limits):
        raise ValueError('Explicit throttle attenuation parameters required')
    for key, (low, high) in limits.items():
        if not finite(parameters[key]) or not low <= parameters[key] <= high:
            raise ValueError('Invalid throttle attenuation parameter: '+key)
    return dict(parameters)


class ThrottleDamping:
    def __init__(self, parameters):
        self.parameters = validate_output_policy(RISE_THROTTLE_POLICY, parameters)
        self.reset()

    def reset(self):
        self.previous = None
        self.filtered_rise = 0.
        self.trace = None

    def observe(self, ego, target, dt):
        """Validate before PI mutation; use current/past sensor timestamps only."""
        if not finite(dt) or not .001 <= dt <= .2:
            self.reset()
            raise ValueError('Throttle damping dt outside numerical range')
        previous = self.previous
        elapsed = dt
        if previous is not None:
            speed, timestamp, frame, desired = previous
            elapsed = ego.stamp.timestamp_s-timestamp
            if (ego.stamp.frame != frame+1 or not finite(elapsed) or not .001 <= elapsed <= .2
                    or abs(elapsed-dt) > 1e-6):
                self.reset()
                raise ValueError('Throttle damping sensor clock discontinuity')
            if target.speed_mps != desired:
                self.filtered_rise = 0.
                previous = None
        raw_rise = 0.
        if previous is not None:
            raw_rise = (ego.speed_mps-previous[0])/elapsed
            alpha = -math.expm1(-elapsed/self.parameters['rise_filter_time_s'])
            self.filtered_rise += alpha*(raw_rise-self.filtered_rise)
            if not finite(raw_rise) or not finite(self.filtered_rise):
                self.reset()
                raise ValueError('Throttle damping nonfinite trend')
        error = target.speed_mps-ego.speed_mps
        q = max(0., min(1., 1-error/self.parameters['approach_width_mps']))
        near = q*q*(3-2*q)
        rise = max(0., self.filtered_rise)
        rise_weight = rise/(rise+self.parameters['rise_scale_mps2'])
        weight = self.parameters['max_attenuation']*near*rise_weight
        self.previous = (ego.speed_mps, ego.stamp.timestamp_s, ego.stamp.frame, target.speed_mps)
        self.trace = dict(provenance='CONTROLLER_CURRENT_SENSOR_COMPUTATION',
            target_speed_mps=target.speed_mps, sensor_speed_mps=ego.speed_mps, error_mps=error,
            sensor_dt_s=elapsed, raw_rise_mps2=raw_rise, filtered_rise_mps2=self.filtered_rise,
            near_weight=near, rise_weight=rise_weight, attenuation_weight=weight)
        return weight

    def apply(self, effort, error, integral_before, integral_used, integral_stored):
        before = max(0., min(1., effort))
        throttle = before*(1-self.trace['attenuation_weight'])
        brake = max(0., min(1., -effort))
        active = throttle < before
        self.trace.update(pi_effort=effort, p_term=.55*error, i_term=.18*integral_used,
            throttle_before=before, throttle_applied=throttle, brake=brake, active=active,
            integral_before=integral_before, integral_used=integral_used, integral_stored=integral_stored,
            pi_storage_allowed=-1 < effort < 1,
            integral_growing_while_attenuated=active and integral_stored > integral_before)
        return throttle, brake
