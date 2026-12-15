"""Offline urban connection foundation. No simulator, GT, or detector calls."""
from dataclasses import dataclass, replace
import math

from .behavior import BehaviorConfig, decide
from .controller import endpoint_target
from .m3_follow import follow_stamp_fresh
from .types import Behavior, Signal, Source, Stamp, TrafficSignalObservation


@dataclass(frozen=True)
class SignalBoundary:
    identity: str
    activate_s: float
    stop_s: float  # verified route-relative front-bumper boundary, not landmark s


class RouteSignals:
    """GREEN confirmation belongs to one target. Passing requires fresh permission."""
    def __init__(self, boundaries):
        self.boundaries = tuple(boundaries)
        for i,b in enumerate(self.boundaries):
            if (not isinstance(b.identity,str) or not b.identity
                    or not all(math.isfinite(v) for v in (b.activate_s,b.stop_s))
                    or b.activate_s >= b.stop_s
                    or (i and self.boundaries[i-1].stop_s >= b.activate_s)):
                raise ValueError('Invalid signal order/activation')
        if len({b.identity for b in boundaries}) != len(boundaries):
            raise ValueError('Duplicate signal identity')
        self.index=0;self.green_count=0;self.last_frame=-1;self.last_progress=-math.inf

    def observe(self, front_s, target_id, observation, clock):
        if not math.isfinite(front_s) or front_s < self.last_progress-.15:
            raise ValueError('Route discontinuity requires a new signal session')
        self.last_progress=front_s
        stamp=Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,True)
        if self.index>=len(self.boundaries):
            return TrafficSignalObservation(False,Signal.UNKNOWN,None,stamp)
        b=self.boundaries[self.index]
        if front_s < b.activate_s:
            return TrafficSignalObservation(False,Signal.UNKNOWN,None,stamp)
        fresh=(target_id==b.identity and isinstance(observation,TrafficSignalObservation)
               and observation.relevant and observation.stamp.source in (Source.SENSOR,Source.DERIVED)
               and observation.stamp.frame >= self.last_frame
               and follow_stamp_fresh(observation.stamp,clock))
        if not fresh:
            self.green_count=0
            return TrafficSignalObservation(True,Signal.UNKNOWN,b.stop_s-front_s,replace(stamp,valid=False))
        if observation.stamp.frame > self.last_frame:
            self.last_frame=observation.stamp.frame
            self.green_count=self.green_count+1 if observation.state is Signal.GREEN else 0
        state=observation.state
        if state is Signal.GREEN and self.green_count<2:state=Signal.UNKNOWN
        if front_s > b.stop_s:
            if state is not Signal.GREEN:
                raise ValueError('Signal boundary crossed without fresh GREEN2')
            self.index+=1;self.green_count=0;self.last_frame=-1
            # Passed target is retired. Next target stays UNKNOWN until its own RGB.
            return self.observe(front_s,None,None,clock)
        return TrafficSignalObservation(True,state,b.stop_s-front_s,observation.stamp)


def curvature_profile(route, yaws, request_mps=20/3.6, lateral_accel=1., deceleration=1.5):
    """Design caps with a backward braking envelope. Not a tuned actuator model."""
    if len(yaws)!=len(route.points) or min(request_mps,lateral_accel,deceleration)<=0:
        raise ValueError('Invalid speed profile')
    caps=[request_mps]*len(yaws)
    for i,d in enumerate(route.lengths):
        k=abs(math.remainder(yaws[i+1]-yaws[i],2*math.pi))/d
        if k>1e-9:caps[i]=caps[i+1]=min(caps[i],caps[i+1],math.sqrt(lateral_accel/k))
    for i in range(len(caps)-2,-1,-1):
        caps[i]=min(caps[i],math.sqrt(caps[i+1]**2+2*deceleration*route.lengths[i]))
    return caps


def straight_lead_guard(observation, route_yaw_change_rad, expected_lead=True):
    """Do not mislabel straight P10/radial estimates as validated curved estimates."""
    if expected_lead and not observation.exists:return 'EXPECTED_LEAD_NOT_OBSERVED'
    if observation.exists and abs(route_yaw_change_rad)>1e-6:
        return 'CURVED_LEAD_METRICS_NOT_VALIDATED'
    return None


def constrained_target(world, curve_cap_mps, remaining_m, request_mps=20/3.6, *, lead_enabled=True):
    if not math.isfinite(curve_cap_mps) or curve_cap_mps<0:
        raise ValueError('Invalid curvature cap')
    cfg=BehaviorConfig(cruise_speed_mps=request_mps,lead_enabled=lead_enabled)
    target=decide(world,cfg)
    # Diagnostic caps use the same policy operands, without clipping every cap
    # to cruise (that would falsely label GREEN/unlimited lead as binding).
    lead_cap=None
    if target.behavior is not Behavior.EMERGENCY_STOP and world.lead is not None and world.lead.exists and world.lead.on_route:
        room=max(0.,world.lead.gap_m-cfg.standstill_gap_m)
        speed=max(0.,world.ego.speed_mps+world.lead.relative_speed_mps)
        lead_cap=min(room/cfg.time_headway_s,math.sqrt(speed*speed+2*cfg.deceleration_mps2*room))
    signal_cap=None
    if target.behavior is not Behavior.EMERGENCY_STOP and world.signal.relevant and world.signal.state in (Signal.RED,Signal.YELLOW):
        signal_cap=math.sqrt(2*cfg.deceleration_mps2*max(0.,world.signal.stop_line_distance_m-cfg.signal_buffer_m))
    caps=dict(request=request_mps,
        lead=lead_cap, signal=signal_cap,
        curvature=curve_cap_mps,
        endpoint=math.sqrt(3*max(0.,remaining_m-.25)))
    if curve_cap_mps<target.speed_mps:
        target=replace(target,speed_mps=curve_cap_mps,stop_required=curve_cap_mps==0,
                       reasons=target.reasons+('curvature_limit',))
    target=endpoint_target(target,remaining_m)
    binding=[name for name,v in caps.items() if v is not None and math.isclose(v,target.speed_mps,abs_tol=1e-9)]
    if target.behavior is Behavior.EMERGENCY_STOP:binding=['safety',*target.reasons]
    return target,caps,binding


def panel(ego, signal_id, signal, lead, target, caps, binding, mode):
    """Observational string only; caller prints outside callbacks, never onto model RGB."""
    return (f'{mode} speed={ego.speed_mps*3.6:.1f} target={target.speed_mps*3.6:.1f} km/h '
            f'signal={signal_id}:{signal.state.value} lead={"DISABLED" if lead is None else lead.exists} gap={None if lead is None else lead.gap_m} '
            f'caps_kmh='+str({k:None if v is None else round(v*3.6,2) for k,v in caps.items()})+
            ' reasons='+','.join(binding))
