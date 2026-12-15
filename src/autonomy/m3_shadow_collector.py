"""Bounded raw Front RGB/Radar pairing, offline foundation only.

No persistence, geometric association, GT, WorldState, simulator or control calls.
Call push in collector order; a lock serializes concurrent submitters. Packet
arrival time is supplied by the future callback and never used as simulation time.
One instance belongs to one session (not reusable across a world reload).
"""
from collections import deque
from dataclasses import asdict, dataclass
from threading import Lock

from .m3_raw import FrontRadarPacket, FrontRgbPacket, FrontSensorConfig, raw_packet_error
from .sensor_contract import SimulationClock
from .types import finite


@dataclass(frozen=True)
class HistoryPolicy:
    rgb_frames: int
    radar_frames: int
    diagnostic_samples: int
    max_image_bytes: int
    max_radar_detections: int

    def __post_init__(self):
        if any(type(v) is not int or v <= 0 for v in vars(self).values()):
            raise ValueError('Explicit positive storage bounds required')


@dataclass(frozen=True)
class MeasurementTick:
    """Optional SAME measurement-frame client reference, not a CARLA platform time."""
    clock: SimulationClock
    client_monotonic_s: float


@dataclass(frozen=True)
class PacketTiming:
    kind: str
    frame: int
    measurement_timestamp_s: float
    arrival_monotonic_s: float
    collection_frame: int
    collection_timestamp_s: float
    state_age_s: float
    frame_lag: int
    # Relative to the declared tick reference; NOT exact transport/GPU latency.
    arrival_since_measurement_tick_s: float | None


@dataclass(frozen=True)
class RawFramePair:
    rgb: FrontRgbPacket
    radar: FrontRadarPacket
    timestamp_skew_s: float  # rgb - radar, no freshness threshold applied
    arrival_skew_s: float  # rgb - radar, in the client monotonic clock only
    frame_skew: int = 0


@dataclass(frozen=True)
class UnpairedPacket:
    kind: str
    frame: int
    reason: str


@dataclass(frozen=True)
class CollectionResult:
    sequence: int
    status: str
    reason: str | None = None
    timing: PacketTiming | None = None
    pair: RawFramePair | None = None
    evicted: tuple[UnpairedPacket, ...] = ()


@dataclass
class _Counters:
    received: int = 0
    accepted: int = 0
    rejected: int = 0
    duplicates: int = 0
    out_of_order_arrivals: int = 0
    arrival_timestamp_regressions: int = 0
    missing_frame_gaps: int = 0  # Provisional holes opened, not permanent loss.
    recovered_gap_frames: int = 0
    evicted_unpaired: int = 0
    finalized_unpaired: int = 0
    too_old: int = 0


class _History:
    def __init__(self, capacity):
        self.capacity = capacity
        self.high = None
        self.high_timestamp_s = None  # Scalar survives payload/stamp eviction.
        self.first = None
        self.last_arrival_frame = None
        self.last_arrival_s = None
        self.seen = {}  # frame -> original timestamp, including already emitted pairs
        self.pending = {}  # frame -> packet; paired payloads are released immediately
        self.counts = _Counters()

    @property
    def floor(self):
        return 0 if self.high is None else max(0, self.high - self.capacity + 1)


class FrontShadowCollector:
    def __init__(self, rgb: FrontSensorConfig, radar: FrontSensorConfig, policy: HistoryPolicy):
        if (type(rgb) is not FrontSensorConfig or type(radar) is not FrontSensorConfig
                or rgb.sensor_type != 'sensor.camera.rgb' or radar.sensor_type != 'sensor.other.radar'
                or rgb.sensor_id == radar.sensor_id or rgb.reference == radar.reference
                or rgb.parent_ego_reference != radar.parent_ego_reference
                or type(policy) is not HistoryPolicy):
            raise ValueError('Two distinct front sensors on the same ego required')
        if rgb.spec.width * rgb.spec.height * 4 > policy.max_image_bytes:
            raise ValueError('RGB payload size exceeds configured memory bound')
        self._configs = {'rgb': rgb, 'radar': radar}
        self._policy = policy
        self._histories = {'rgb': _History(policy.rgb_frames), 'radar': _History(policy.radar_frames)}
        self._timings = deque(maxlen=policy.diagnostic_samples)
        self._pair_timings = deque(maxlen=policy.diagnostic_samples)
        self._sequence = self._paired = self._unknown_packets = 0
        self._rejections = {}
        self._clock = None
        self._closed = False
        self._lock = Lock()

    def _reject(self, reason, history=None):
        if history is not None:
            history.counts.rejected += 1
        self._rejections[reason] = self._rejections.get(reason, 0) + 1
        return CollectionResult(self._sequence, 'REJECTED', reason)

    def push(self, packet, *, clock: SimulationClock, measurement_tick: MeasurementTick | None = None):
        """Return each pair once. Caller may persist returned metadata/payloads.

        Same-frame pairing is a RAW candidate, not a time-valid M3 observation.
        Past frames within BOTH rolling windows are allowed. Once either stream
        retires a frame, that frame cannot be resurrected by a later counterpart.
        """
        with self._lock:
            self._sequence += 1
            kind = {FrontRgbPacket: 'rgb', FrontRadarPacket: 'radar'}.get(type(packet))
            if kind is None:
                self._unknown_packets += 1
                return self._reject('INVALID_PACKET_TYPE')
            history = self._histories[kind]
            history.counts.received += 1
            if self._closed:
                return self._reject('COLLECTOR_CLOSED', history)
            error = raw_packet_error(packet, self._configs[kind], clock,
                max_image_bytes=self._policy.max_image_bytes,
                max_radar_detections=self._policy.max_radar_detections)
            if error:
                return self._reject(error, history)
            if self._clock and (clock.frame < self._clock.frame or clock.timestamp_s < self._clock.timestamp_s):
                return self._reject('CLOCK_REGRESSION', history)
            self._clock = clock
            tick_delay = None
            if measurement_tick is not None:
                if (type(measurement_tick) is not MeasurementTick
                        or not isinstance(measurement_tick.clock, SimulationClock)
                        or not measurement_tick.clock.valid()
                        or measurement_tick.clock.frame != packet.stamp.frame
                        or measurement_tick.clock.timestamp_s != packet.stamp.timestamp_s
                        or not finite(measurement_tick.client_monotonic_s)
                        or not 0 <= measurement_tick.client_monotonic_s <= packet.arrival_monotonic_s):
                    return self._reject('INVALID_TICK_REFERENCE', history)
                tick_delay = packet.arrival_monotonic_s - measurement_tick.client_monotonic_s
            frame = packet.stamp.frame
            counts = history.counts
            if history.last_arrival_frame is not None and frame < history.last_arrival_frame:
                counts.out_of_order_arrivals += 1
            if history.last_arrival_s is not None and packet.arrival_monotonic_s < history.last_arrival_s:
                counts.arrival_timestamp_regressions += 1
            history.last_arrival_frame, history.last_arrival_s = frame, packet.arrival_monotonic_s
            if frame in history.seen:
                counts.duplicates += 1
                return self._reject('DUPLICATE_FRAME', history)
            floor = max(h.floor for h in self._histories.values())
            if frame < floor:
                counts.too_old += 1
                return self._reject('OUTSIDE_HISTORY', history)
            # Only compare simulation timestamps to simulation timestamps.
            high_time_conflict = history.high is not None and (
                (frame > history.high and packet.stamp.timestamp_s <= history.high_timestamp_s)
                or (frame < history.high and packet.stamp.timestamp_s >= history.high_timestamp_s))
            if high_time_conflict or any((f < frame and t >= packet.stamp.timestamp_s)
                   or (f > frame and t <= packet.stamp.timestamp_s) for f, t in history.seen.items()):
                return self._reject('MEASUREMENT_TIME_ORDER', history)
            if history.high is None:
                history.first = history.high = frame
                history.high_timestamp_s = packet.stamp.timestamp_s
            elif frame > history.high:
                counts.missing_frame_gaps += frame - history.high - 1
                history.high = frame
                history.high_timestamp_s = packet.stamp.timestamp_s
            elif frame > history.first:
                counts.recovered_gap_frames += 1
            elif frame < history.first:
                # Earlier first packet: discover the interval without losing holes.
                counts.missing_frame_gaps += history.first - frame - 1
                history.first = frame
            counts.accepted += 1
            history.seen[frame] = packet.stamp.timestamp_s
            history.pending[frame] = packet
            evicted = self._prune()
            timing = PacketTiming(kind, frame, packet.stamp.timestamp_s, packet.arrival_monotonic_s,
                clock.frame, clock.timestamp_s, clock.timestamp_s - packet.stamp.timestamp_s,
                clock.frame - frame, tick_delay)
            self._timings.append(timing)
            other = self._histories['radar' if kind == 'rgb' else 'rgb']
            pair = None
            if frame in other.pending:
                rgb_packet = self._histories['rgb'].pending.pop(frame)
                radar_packet = self._histories['radar'].pending.pop(frame)
                pair = RawFramePair(rgb_packet, radar_packet,
                    rgb_packet.stamp.timestamp_s - radar_packet.stamp.timestamp_s,
                    rgb_packet.arrival_monotonic_s - radar_packet.arrival_monotonic_s)
                self._paired += 1
                self._pair_timings.append((frame, pair.timestamp_skew_s, pair.arrival_skew_s, pair.frame_skew))
            return CollectionResult(self._sequence, 'PAIRED' if pair else 'ACCEPTED',
                                    timing=timing, pair=pair, evicted=evicted)

    def _prune(self):
        floor = max(h.floor for h in self._histories.values())
        evicted = []
        for kind, history in self._histories.items():
            for frame in sorted(f for f in history.pending if f < floor):
                del history.pending[frame]
                history.counts.evicted_unpaired += 1
                evicted.append(UnpairedPacket(kind, frame, 'OUTSIDE_HISTORY'))
            for frame in tuple(history.seen):
                if frame < floor:
                    del history.seen[frame]
        return tuple(evicted)

    def finish(self):
        """Report/release remaining raw packets, no disk writes or synthetic pairs."""
        with self._lock:
            remaining = []
            for kind, history in self._histories.items():
                for frame in sorted(history.pending):
                    remaining.append(UnpairedPacket(kind, frame, 'SESSION_END'))
                    history.counts.finalized_unpaired += 1
                history.pending.clear()
            self._closed = True
            return tuple(remaining)

    def summary(self):
        """Lifetime counters + bounded recent diagnostics, never a perception verdict."""
        with self._lock:
            streams = {}
            for kind, history in self._histories.items():
                streams[kind] = dict(asdict(history.counts),
                    unresolved_gap_frames=history.counts.missing_frame_gaps-history.counts.recovered_gap_frames,
                    pending_unpaired=len(history.pending), retained_stamp_count=len(history.seen),
                    pending_frames=sorted(history.pending), high_frame=history.high)
            return dict(received=self._sequence, unknown_packets=self._unknown_packets,
                paired_frames=self._paired, streams=streams, rejections=dict(self._rejections),
                closed=self._closed, timing_samples=[asdict(t) for t in self._timings],
                pair_timing_samples=list(self._pair_timings),
                timing_samples_discarded=sum(h.counts.accepted for h in self._histories.values())-len(self._timings),
                pair_samples_discarded=self._paired-len(self._pair_timings),
                history_policy=asdict(self._policy), sensors=[asdict(c) for c in self._configs.values()],
                timing_tolerance='NOT_YET_DEFINED', actual_carla_collection='NOT_RUN')
