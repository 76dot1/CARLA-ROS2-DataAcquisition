"""M3-A offline observation boundary. No detector, CARLA, GT provider or driving calls.

Input producers must report truthful source lineage and observed coverage. This
validator rejects declared GT; it cannot authenticate deliberately mislabelled data.
Timing/source requirements are caller supplied, not M3 performance thresholds.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from .sensor_contract import MeasurementOrigin
from .types import (EgoState, LeadVehicleObservation, Point, RouteProgress, Signal,
                    Source, Stamp, TrafficSignalObservation, WorldState, finite)


class LaneRelation(str, Enum):
    LEFT = "left"
    RIGHT = "right"


class VehicleRelation(str, Enum):
    FRONT = "front"
    REAR = "rear"
    SIDE = "side"


@dataclass(frozen=True)
class AdjacentVehicleObservation:
    exists: bool
    lane: LaneRelation
    relation: VehicleRelation
    # Nonnegative longitudinal bumper clearance, NOT raw radar slant range.
    # SIDE with an object denotes longitudinal overlap: gap_m == 0.
    gap_m: float | None
    relative_speed_mps: float | None  # target - ego along the lane direction
    stamp: Stamp


@dataclass(frozen=True)
class AdjacentLaneObservations:
    front: AdjacentVehicleObservation
    rear: AdjacentVehicleObservation
    side: AdjacentVehicleObservation


@dataclass(frozen=True)
class ObservationEvidence:
    # Reuses the GNSS/IMU origin record; retains every contributing raw stamp.
    origins: tuple[MeasurementOrigin, ...]
    coverage_valid: bool
    invalid_reason: str | None = None


@dataclass(frozen=True)
class ObservationTimingPolicy:
    max_age_s: float
    max_skew_s: float

    def __post_init__(self):
        if any(not finite(v) or v < 0 for v in (self.max_age_s, self.max_skew_s)):
            raise ValueError("Explicit nonnegative finite timing limits required")


@dataclass(frozen=True)
class ObservationAge:
    slot: str
    age_s: float
    frame_lag: int


@dataclass(frozen=True)
class LaneRelativeWorldState(WorldState):
    # None means not supplied / not validated, never an observed empty lane.
    left: AdjacentLaneObservations | None
    right: AdjacentLaneObservations | None
    observation_evidence: tuple[tuple[str, ObservationEvidence], ...]
    observation_ages: tuple[ObservationAge, ...]
    observation_skew_s: float


class ObservationContractError(ValueError):
    def __init__(self, slot: str, reason: str):
        self.slot, self.reason = slot, reason
        super().__init__(f"{slot}: {reason}")


def closing_speed_mps(relation: VehicleRelation, relative_speed_mps: float) -> float:
    """Positive when longitudinal clearance shrinks; no radial/SIDE inference."""
    if not isinstance(relation, VehicleRelation) or relation is VehicleRelation.SIDE:
        raise ValueError("FRONT or REAR required")
    if not finite(relative_speed_mps):
        raise ValueError("Finite longitudinal relative speed required")
    return max(0.0, -relative_speed_mps if relation is VehicleRelation.FRONT else relative_speed_mps)


def assemble_world(*, ego: EgoState, route: RouteProgress,
                   lead: LeadVehicleObservation, signal: TrafficSignalObservation,
                   left: AdjacentLaneObservations | None,
                   right: AdjacentLaneObservations | None,
                   required_lanes: tuple[LaneRelation, ...],
                   evidence: Mapping[str, ObservationEvidence],
                   required_sensor_ids: Mapping[str, tuple[str, ...]],
                   timing: ObservationTimingPolicy) -> LaneRelativeWorldState:
    """Return a validated legacy-compatible WorldState, or raise (no stale output).

    Required slots: ego, lead, signal; each supplied side adds front/rear/side.
    Required source IDs must be configured independently of observations. Empty
    side slots cannot stand in for missing coverage. Route is static-map output
    computed from this sensor ego, stamped DERIVED at the same time/frame.
    """
    def reject(slot, reason):
        raise ObservationContractError(slot, reason)

    if not isinstance(timing, ObservationTimingPolicy):
        reject("timing", "INVALID_POLICY")
    if not isinstance(ego, EgoState) or not isinstance(ego.stamp, Stamp):
        reject("ego", "MISSING_OR_INVALID_TYPE")
    now, frame = ego.stamp.timestamp_s, ego.stamp.frame
    if type(frame) is not int or frame < 0 or not finite(now) or now < 0:
        reject("ego", "INVALID_CLOCK")
    if (not isinstance(ego.position, Point) or not ego.position.valid()
            or not finite(ego.speed_mps) or ego.speed_mps < 0 or not finite(ego.yaw_rad)):
        reject("ego", "INVALID_NUMERIC")
    if not isinstance(lead, LeadVehicleObservation) or not isinstance(signal, TrafficSignalObservation):
        reject("observations", "MISSING_OR_INVALID_TYPE")
    if (type(required_lanes) is not tuple or any(not isinstance(lane, LaneRelation) for lane in required_lanes)
            or len(set(required_lanes)) != len(required_lanes)):
        reject("lanes", "INVALID_REQUIRED_LANES")

    slots = {"ego": ego, "lead": lead, "signal": signal}
    for lane, group in ((LaneRelation.LEFT, left), (LaneRelation.RIGHT, right)):
        if group is None:
            if lane in required_lanes:
                reject(lane.value, "MISSING_REQUIRED_LANE")
            continue
        if not isinstance(group, AdjacentLaneObservations):
            reject(lane.value, "INVALID_LANE_TYPE")
        for relation in VehicleRelation:
            name = f"{lane.value}.{relation.value}"
            obs = getattr(group, relation.value)
            if (not isinstance(obs, AdjacentVehicleObservation) or obs.lane is not lane
                    or obs.relation is not relation):
                reject(name, "LANE_SLOT_MISMATCH")
            slots[name] = obs
    if not isinstance(evidence, Mapping) or set(evidence) != set(slots):
        reject("evidence", "MISSING_OR_UNEXPECTED_SLOT")
    if not isinstance(required_sensor_ids, Mapping) or set(required_sensor_ids) != set(slots):
        reject("sources", "MISSING_OR_UNEXPECTED_REQUIREMENT")

    ages, observation_times, all_stamps = [], [], [ego.stamp]
    for name, obs in slots.items():
        proof = evidence[name]
        if not isinstance(proof, ObservationEvidence):
            reject(name, "MISSING_EVIDENCE")
        if proof.invalid_reason is not None:
            reject(name, f"PROCESSING_FAILURE:{proof.invalid_reason}")
        if proof.coverage_valid is not True:
            reject(name, "UNOBSERVED_COVERAGE")
        stamp = obs.stamp
        if not isinstance(stamp, Stamp) or stamp.source not in (Source.SENSOR, Source.DERIVED) or not isinstance(stamp.source, Source):
            reject(name, "NON_SENSOR_SOURCE")
        if not stamp.fresh(now, timing.max_age_s, frame):
            reject(name, "INVALID_STALE_OR_FUTURE")
        ids = required_sensor_ids[name]
        if (type(ids) is not tuple or not ids or any(type(i) is not str or not i.strip() for i in ids)
                or len(set(ids)) != len(ids)):
            reject(name, "INVALID_SOURCE_REQUIREMENT")
        if type(proof.origins) is not tuple or not proof.origins:
            reject(name, "MISSING_SENSOR_LINEAGE")
        seen, stamps = set(), []
        for origin in proof.origins:
            if (not isinstance(origin, MeasurementOrigin) or type(origin.sensor_id) is not str
                    or not origin.sensor_id.strip() or not isinstance(origin.stamp, Stamp)
                    or origin.stamp.source is not Source.SENSOR):
                reject(name, "NON_SENSOR_LINEAGE")
            raw = origin.stamp
            if not raw.fresh(now, timing.max_age_s, frame):
                reject(name, "INVALID_STALE_OR_FUTURE_ORIGIN")
            key = (origin.sensor_id, raw.frame, raw.timestamp_s)
            if key in seen:
                reject(name, "DUPLICATE_ORIGIN")
            seen.add(key)
            stamps.append(raw)
        if not set(ids).issubset({o.sensor_id for o in proof.origins}):
            reject(name, "REQUIRED_SOURCE_MISSING")
        # The composite stamp is the newest contributing measurement, not the
        # processing/completion time. Old contributors remain age/skew checked.
        if (stamp.timestamp_s != max(s.timestamp_s for s in stamps)
                or stamp.frame != max(s.frame for s in stamps)
                or not any((s.timestamp_s, s.frame) == (stamp.timestamp_s, stamp.frame) for s in stamps)):
            reject(name, "RELABELLED_MEASUREMENT")
        if stamp.source is Source.SENSOR and (len(stamps) != 1):
            reject(name, "COMPOSITE_REQUIRES_DERIVED")
        all_stamps.extend(stamps)
        ages.append(ObservationAge(name, now - stamp.timestamp_s, frame - stamp.frame))
        if name != "ego":
            observation_times.extend(s.timestamp_s for s in stamps)

    # Different sensor frames are permitted, but all share the simulation clock.
    # This also catches an old measurement labelled with ego's current frame.
    ordered = sorted(all_stamps, key=lambda s: (s.frame, s.timestamp_s))
    for a, b in zip(ordered, ordered[1:]):
        if (a.timestamp_s > b.timestamp_s
                or (a.frame == b.frame and a.timestamp_s != b.timestamp_s)):
            reject("observations", "ORIGIN_CLOCK_CONFLICT")
    skew = max(observation_times) - min(observation_times)
    if skew > timing.max_skew_s:
        reject("observations", "EXCESSIVE_TIME_SKEW")

    for name, obs in slots.items():
        if name in ("ego", "signal"):
            continue
        if type(obs.exists) is not bool:
            reject(name, "INVALID_EXISTS")
        if not obs.exists:
            if obs.gap_m is not None or obs.relative_speed_mps is not None:
                reject(name, "INCONSISTENT_ABSENCE")
        elif not finite(obs.gap_m) or obs.gap_m < 0 or not finite(obs.relative_speed_mps):
            reject(name, "INVALID_GAP_OR_SPEED")
        if name == "lead":
            if type(obs.on_route) is not bool or obs.on_route is not obs.exists:
                reject(name, "CURRENT_LEAD_NOT_ON_ROUTE")
        elif obs.exists and obs.relation is VehicleRelation.SIDE and obs.gap_m != 0:
            reject(name, "SIDE_REQUIRES_LONGITUDINAL_OVERLAP")
    if type(signal.relevant) is not bool or not isinstance(signal.state, Signal):
        reject("signal", "INVALID_SIGNAL")
    if not signal.relevant:
        if signal.state is not Signal.UNKNOWN or signal.stop_line_distance_m is not None:
            reject("signal", "INCONSISTENT_ABSENCE")
    elif signal.stop_line_distance_m is not None and not finite(signal.stop_line_distance_m):
        reject("signal", "INVALID_DISTANCE")
    elif signal.state is not Signal.UNKNOWN and signal.stop_line_distance_m is None:
        reject("signal", "MISSING_STOP_BOUNDARY")

    if not isinstance(route, RouteProgress) or not isinstance(route.stamp, Stamp):
        reject("route", "MISSING_OR_INVALID_TYPE")
    if (route.stamp.source is not Source.DERIVED or route.stamp.valid is not True
            or type(route.stamp.frame) is not int or not finite(route.stamp.timestamp_s)
            or (route.stamp.timestamp_s, route.stamp.frame) != (now, frame)):
        reject("route", "EXPECTED_CURRENT_SENSOR_DERIVED_ROUTE")
    if (type(route.finished) is not bool or not finite(route.progress) or not 0 <= route.progress <= 1
            or (route.finished and route.progress != 1)
            or (not route.finished and route.target is None)
            or (route.target is not None and (not isinstance(route.target, Point) or not route.target.valid()))):
        reject("route", "INVALID_ROUTE_GEOMETRY")
    return LaneRelativeWorldState(ego, lead, signal, route,
                                  Stamp(Source.DERIVED, now, frame, True), left, right,
                                  tuple((name, evidence[name]) for name in slots), tuple(ages), skew)
