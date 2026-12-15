"""Optional B2D offline boundary over B1 collection, NOT wired to live ingress.

Raw acceptance, finite radial fields, and startup eligibility are independent.
Eligibility is necessary, never sufficient, for future velocity observations:
no accuracy, freshness, geometric conversion, association or Behavior here.
Use ONE new instance per sensor generation/session. Never carry it across spawn
or world reload, even if the simulator reuses actor IDs. Serialize consumer calls.
"""
from dataclasses import dataclass
from threading import Lock

from .m3_raw import FrontRadarPacket, RadarDetection
from .m3_shadow_collector import CollectionResult, FrontShadowCollector
from .types import Stamp, finite


@dataclass(frozen=True)
class RadarGeneration:
    session_reference: str
    sensor_id: str
    config_reference: str


@dataclass(frozen=True)
class RadarVelocityValidity:
    generation: RadarGeneration
    stamp: Stamp
    raw_packet_valid: bool  # B1 ACCEPTED/PAIRED, including original source/time.
    raw_velocity_field_valid: bool | None  # Finite numeric only; None = no fields.
    geometry_usable: bool  # Raw geometry contract only, not object accuracy.
    startup_eligible: bool
    reason: str
    predecessor: Stamp | None = None  # Accepted LOWER frame and timestamp.
    raw_rejection_reason: str | None = None


@dataclass(frozen=True)
class StartupCollectionResult:
    collection: CollectionResult
    radar_velocity: RadarVelocityValidity | None = None  # Current Radar input.
    pair_velocity: RadarVelocityValidity | None = None  # Original paired decision.


def _finite_velocity_fields(packet):
    if (type(packet.detections) is not tuple or not packet.detections
            or any(type(d) is not RadarDetection for d in packet.detections)):
        return None
    return all(finite(d.velocity_mps) for d in packet.detections)


class RadarStartupCollector:
    """Reuse B1 acceptance/pairing; add bounded, conservative startup diagnostics.

    The earliest accepted measurement stamp is a sufficient predecessor witness;
    it need not be consecutive. Arrival order cannot make a later frame precede
    an earlier one. If a late predecessor arrives after a decision, do NOT amend
    that old decision: false negatives are safer than retroactive eligibility.
    Pending per-frame decisions follow B1 payload lifetime (pair/evict/finish).
    Empty accepted measurements establish history, but create no object/speed.
    """
    def __init__(self, session_reference, rgb, radar, policy):
        if type(session_reference) is not str or not session_reference.strip():
            raise ValueError('Explicit session/generation ownership required')
        self._collector = FrontShadowCollector(rgb, radar, policy)
        self._generation = RadarGeneration(session_reference, radar.sensor_id, radar.reference)
        self._earliest = None
        self._pending = {}
        self._lock = Lock()

    @property
    def generation(self):
        return self._generation

    def push(self, packet, *, clock, measurement_tick=None):
        with self._lock:
            raw = self._collector.push(packet, clock=clock, measurement_tick=measurement_tick)
            validity = None
            if type(packet) is FrontRadarPacket:
                accepted = raw.status in ('ACCEPTED', 'PAIRED')
                previous = self._earliest
                predecessor = previous if (accepted and previous is not None
                    and previous.frame < packet.stamp.frame
                    and previous.timestamp_s < packet.stamp.timestamp_s) else None
                eligible = predecessor is not None
                reason = ('RAW_INVALID' if not accepted else
                          'STARTUP_ELIGIBLE' if eligible else 'STARTUP_NO_PREDECESSOR')
                validity = RadarVelocityValidity(self._generation, packet.stamp,
                    accepted, _finite_velocity_fields(packet), accepted, eligible, reason,
                    predecessor, raw.reason if not accepted else None)
                if accepted:
                    if previous is None or packet.stamp.frame < previous.frame:
                        self._earliest = packet.stamp
                    self._pending[packet.stamp.frame] = validity
            for eviction in raw.evicted:
                if eviction.kind == 'radar':
                    self._pending.pop(eviction.frame, None)
            pair_validity = None
            if raw.pair is not None:
                # Late RGB must retain the Radar decision made at its acceptance.
                pair_validity = self._pending.pop(raw.pair.radar.stamp.frame)
            return StartupCollectionResult(raw, validity, pair_validity)

    def finish(self):
        with self._lock:
            remaining = self._collector.finish()
            self._pending.clear()
            return remaining

    def summary(self):
        with self._lock:
            return dict(raw=self._collector.summary(), generation=self._generation,
                        earliest_accepted_stamp=self._earliest,
                        pending_velocity_decisions=len(self._pending),
                        scope='STARTUP_ONLY; longitudinal speed NOT_VERIFIED; live integration NOT_RUN')
