"""Opt-in conflict constraint, promoted from the R69 offline candidate.

Coordinates are in a named route-fixed planar frame, metres and seconds. A map
adapter must supply the conflict rectangle and ego bumper-to-stop-boundary gap.
Sensor tracks must supply Cartesian velocity, never raw radar radial velocity.
Constant-velocity swept rectangles are a bounded offline approximation, not a
validated predictor or free-space producer. Default driving remains disabled.
"""
from dataclasses import dataclass, replace
from math import inf, sqrt

from autonomy.types import Behavior, EgoState, MotionTarget, Source, Stamp, finite
from autonomy.sensor_contract import MeasurementOrigin


@dataclass(frozen=True)
class ConflictZone:
    identity: str
    coordinates: str
    x_min: float
    x_max: float
    y_min: float
    y_max: float

    def valid(self):
        return (bool(self.identity) and bool(self.coordinates)
                and all(finite(x) for x in (self.x_min, self.x_max, self.y_min, self.y_max))
                and self.x_min < self.x_max and self.y_min < self.y_max)


@dataclass(frozen=True)
class CrossingTrack:
    sensor_track_id: str  # Perception-local identity, NOT a CARLA actor ID.
    x_m: float
    y_m: float
    half_x_m: float
    half_y_m: float
    vx_mps: float | None
    vy_mps: float | None
    uncertainty_m: float
    stamp: Stamp
    velocity_kind: str = 'CARTESIAN_TRACK_ESTIMATE'


@dataclass(frozen=True)
class CrossingObservation:
    zone_id: str
    coordinates: str
    sensor_ids: tuple[str, ...]
    stamp: Stamp
    tracks: tuple[CrossingTrack, ...]
    coverage_complete: bool
    occluded: bool
    # Explicit, independently produced clear-space evidence for this frame and
    # configured horizon. Empty detections alone never fill this field.
    free_space_evidence: str | None = None
    assessed_horizon_s: float = 0.0


@dataclass(frozen=True)
class YieldConfig:
    # Required explicit offline trial parameters; not approved driving values.
    max_age_s: float
    horizon_s: float
    clear_hold_s: float
    deceleration_mps2: float
    stop_buffer_m: float
    stopped_mps: float

    def __post_init__(self):
        if any(not finite(v) or v <= 0 for v in vars(self).values()):
            raise ValueError('positive finite offline parameters required')


@dataclass(frozen=True)
class YieldDecision:
    state: str
    target: MotionTarget
    reason: str
    risk_track_ids: tuple[str, ...] = ()
    occupancy_intervals_s: tuple[tuple[float, float], ...] = ()
    evidence: str = 'OFFLINE_ONLY_NOT_ACTUATION_AUTHORITY'


def occupancy_interval(track, zone, horizon_s):
    """Swept expanded AABB overlap in [0,horizon], inclusive boundaries.

    Caller validates units, finite Cartesian estimates and positive sizes.
    None means no predicted intersection in this bounded approximation ONLY.
    """
    enter, leave = 0.0, horizon_s
    for p, v, half, low, high in (
        (track.x_m, track.vx_mps, track.half_x_m, zone.x_min, zone.x_max),
        (track.y_m, track.vy_mps, track.half_y_m, zone.y_min, zone.y_max),
    ):
        low -= half + track.uncertainty_m
        high += half + track.uncertainty_m
        if v == 0:
            if not low <= p <= high:
                return None
            axis_enter, axis_leave = -inf, inf
        else:
            axis_enter, axis_leave = sorted(((low-p)/v, (high-p)/v))
        enter, leave = max(enter, axis_enter), min(leave, axis_leave)
        if enter > leave:
            return None
    return enter, leave


class CrossingYield:
    """Conservative approach -> stop/hold -> evidence-based release proposal.

    Explicit offline opt-in only. Invalid/stale/reordered data latch FAULT until
    a new object is constructed; empty/occluded evidence cannot auto-release.
    Existing lead/signal/endpoint target is only tightened, never overridden.
    """
    max_tracks = None

    def __init__(self, zone, config, *, enabled=False):
        if not isinstance(zone, ConflictZone) or not zone.valid():
            raise ValueError('valid configured conflict zone required')
        if not isinstance(config, YieldConfig) or type(enabled) is not bool:
            raise ValueError('explicit offline contract required')
        self.zone, self.config, self.enabled = zone, config, enabled
        self.last_frame = self.last_time = self.clear_since = None
        self.fault = None
        self.released = False
        self.awaiting_exit = set()

    def evaluate(self, base, ego, observation, stop_gap_m, now_s, frame, *, ego_origins=()):
        if not self.enabled:
            return YieldDecision('DISABLED', base, 'crossing_candidate_not_enabled')
        def stop(reason, state='FAULT'):
            self.clear_since = None
            self.released = False
            stamp = Stamp(Source.DERIVED, now_s if finite(now_s) and now_s >= 0 else 0.0,
                          frame if type(frame) is int and frame >= 0 else 0, False if state == 'FAULT' else True)
            target = replace(base, speed_mps=0.0, stop_required=True,
                             behavior=Behavior.EMERGENCY_STOP if state == 'FAULT' else base.behavior,
                             reasons=base.reasons+(reason,), stamp=stamp)
            return YieldDecision(state, target, reason)
        def fail(reason):
            self.fault = reason
            return stop(reason)
        if self.fault:
            return stop(self.fault)
        if not isinstance(base, MotionTarget) or not isinstance(ego, EgoState):
            raise TypeError('existing core target and sensor EgoState required')
        c = self.config
        if (not finite(now_s) or now_s < 0 or type(frame) is not int or frame < 0
                or not finite(stop_gap_m) or not finite(ego.speed_mps) or ego.speed_mps < 0
                or not finite(base.speed_mps) or base.speed_mps < 0
                or type(base.stop_required) is not bool
                or (base.stop_required and base.speed_mps != 0)):
            return fail('crossing_invalid_input')
        if self.last_frame is not None and (frame <= self.last_frame or now_s <= self.last_time):
            return fail('crossing_nonincreasing_clock')
        if self.last_time is not None and now_s-self.last_time > c.max_age_s + 1e-9:
            return fail('crossing_observation_gap')
        self.last_frame, self.last_time = frame, now_s
        if stop_gap_m < 0 and not self.released:
            return fail('crossing_stop_boundary_passed')
        def fresh(stamp, source):
            return (isinstance(stamp, Stamp) and stamp.source is source
                    and stamp.fresh(now_s, c.max_age_s, frame) and stamp.frame == frame)
        sensor_ego = fresh(ego.stamp, Source.SENSOR)
        if fresh(ego.stamp, Source.DERIVED):
            # SensorEgoProvider emits DERIVED, with two consecutive GNSS/IMU pairs.
            # Preserve that provenance; never relabel its estimate as a raw sensor.
            sensor_ego = (type(ego_origins) is tuple and len(ego_origins) == 4
                and all(type(o) is MeasurementOrigin and isinstance(o.sensor_id,str) and o.sensor_id
                        and type(o.stamp) is Stamp and o.stamp.source is Source.SENSOR
                        and o.stamp.fresh(now_s,c.max_age_s+1e-9,frame) for o in ego_origins))
            if sensor_ego:
                a,b,d,e=ego_origins
                sensor_ego = (a.sensor_id == d.sensor_id and b.sensor_id == e.sensor_id
                    and a.sensor_id != b.sensor_id and a.stamp == b.stamp and d.stamp == e.stamp
                    and a.stamp.frame == frame-1 and d.stamp.frame == frame
                    and a.stamp.timestamp_s < d.stamp.timestamp_s == ego.stamp.timestamp_s)
        if not sensor_ego or not fresh(base.stamp, Source.DERIVED):
            return fail('crossing_invalid_ego_or_target_origin')
        if not isinstance(observation, CrossingObservation):
            return fail('crossing_observation_missing')
        o = observation
        if (o.zone_id != self.zone.identity or o.coordinates != self.zone.coordinates
                or not fresh(o.stamp, Source.SENSOR) or type(o.tracks) is not tuple
                or type(o.sensor_ids) is not tuple or not o.sensor_ids
                or any(not isinstance(s, str) or not s.strip() for s in o.sensor_ids)
                or len(set(o.sensor_ids)) != len(o.sensor_ids)
                or type(o.coverage_complete) is not bool or type(o.occluded) is not bool
                or not finite(o.assessed_horizon_s) or o.assessed_horizon_s < 0):
            return fail('crossing_invalid_or_stale_observation')
        if self.max_tracks is not None and len(o.tracks) > self.max_tracks:
            return fail('single_pedestrian_scope_exceeded')
        risks, intervals, seen = [], [], set()
        for t in o.tracks:
            if (not isinstance(t, CrossingTrack) or not isinstance(t.sensor_track_id, str)
                    or not t.sensor_track_id or t.sensor_track_id in seen
                    or not fresh(t.stamp, Source.SENSOR)
                    or not all(finite(v) for v in (t.x_m,t.y_m,t.half_x_m,t.half_y_m,t.uncertainty_m))
                    or min(t.half_x_m,t.half_y_m) <= 0 or t.uncertainty_m < 0):
                return fail('crossing_invalid_track')
            seen.add(t.sensor_track_id)
            if t.velocity_kind != 'CARTESIAN_TRACK_ESTIMATE' or not finite(t.vx_mps) or not finite(t.vy_mps):
                return stop('crossing_motion_unknown', 'UNKNOWN')
            interval = occupancy_interval(t,self.zone,c.horizon_s)
            if interval is not None:
                risks.append(t.sensor_track_id);intervals.append(interval)
        if o.occluded or not o.coverage_complete:
            self.awaiting_exit.update(risks)
            return stop('crossing_coverage_unknown', 'UNKNOWN')
        if risks:
            self.awaiting_exit.update(risks)
            self.clear_since = None;self.released = False
            cap = sqrt(2*c.deceleration_mps2*max(0.0,stop_gap_m-c.stop_buffer_m))
            # Current occupancy takes precedence over the approach braking cap.
            if any(interval[0] == 0 for interval in intervals):
                cap = 0.0
            speed = min(base.speed_mps,cap)
            target = replace(base,speed_mps=speed,stop_required=base.stop_required or speed == 0,
                             reasons=base.reasons+('crossing_yield',))
            return YieldDecision('YIELD' if speed > 0 else 'HOLD',target,'crossing_yield',tuple(risks),tuple(intervals))
        # A previously risky identity must be seen outside the expanded zone on
        # every clearance-confirmation frame. Disappearance is never exit proof.
        if not self.awaiting_exit.issubset(seen):
            return stop('crossing_exit_not_observed', 'UNKNOWN')
        clear = (o.coverage_complete and not o.occluded
                 and isinstance(o.free_space_evidence,str) and bool(o.free_space_evidence.strip())
                 and o.assessed_horizon_s >= c.horizon_s)
        if not clear:
            return stop('crossing_clearance_not_proven','UNKNOWN')
        if not self.released:
            if ego.speed_mps > c.stopped_mps:
                return stop('crossing_stop_before_release','HOLD')
            if self.clear_since is None:
                self.clear_since = now_s
            if now_s-self.clear_since < c.clear_hold_s:
                # Keep accumulation, unlike unknown/fault handling.
                return YieldDecision('HOLD',replace(base,speed_mps=0.0,stop_required=True,
                    reasons=base.reasons+('crossing_clear_hold',)),'crossing_clear_hold')
            self.released = True
            self.awaiting_exit.clear()
        return YieldDecision('RELEASE',replace(base,reasons=base.reasons+('crossing_clear_confirmed',)),
                             'crossing_clear_confirmed')


class PedestrianYield(CrossingYield):
    """Independent per-crosswalk state; at most one perception-local pedestrian."""
    max_tracks = 1

    def evaluate(self, *args, **kwargs):
        result = super().evaluate(*args, **kwargs)
        rename = lambda text: text.replace('crossing_', 'pedestrian_')
        base = args[0] if args else kwargs['base']
        return replace(result, reason=rename(result.reason),
                       target=replace(result.target, reasons=base.reasons +
                           tuple(rename(x) for x in result.target.reasons[len(base.reasons):])))
