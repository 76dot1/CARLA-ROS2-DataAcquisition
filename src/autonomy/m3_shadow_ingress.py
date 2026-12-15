"""Offline callback/ingress/drain coordinator. No threads or CARLA actors started.

Ingress credits cover queued, converting and consuming packets. B1 history and
selected writer handoff have their OWN bounds. Byte counts are known raw payload
bytes (Radar float32 fields), not a claim about total Python/native process RSS.
"""
from collections import Counter, OrderedDict, deque
from dataclasses import asdict, dataclass
from enum import Enum
from threading import Condition, Lock, get_ident
import time

from .m3_evidence_handoff import SelectedEvidence
from .m3_raw import FrontRgbPacket
from .m3_sensor_bridge import BridgeError, extract_packet
from .m3_shadow_collector import FrontShadowCollector, MeasurementTick
from .sensor_contract import SimulationClock
from .types import Source, finite


class Lifecycle(str, Enum):
    CREATED = 'CREATED'
    ACCEPTING = 'ACCEPTING'
    SEALING = 'SEALING'  # Fixed final frame, bounded late-admission window.
    SEALED = 'SEALED'
    FINISHED = 'FINISHED'


class IngressError(RuntimeError):
    pass


@dataclass(frozen=True)
class IngressPolicy:
    packets: int
    payload_bytes: int
    event_samples: int
    tick_records: int
    late_window_s: float
    publication_wait_s: float
    quiescence_wait_s: float

    def __post_init__(self):
        if (any(type(v) is not int or v <= 0 for v in
                (self.packets, self.payload_bytes, self.event_samples, self.tick_records))
                or any(not finite(v) or v <= 0 for v in
                       (self.late_window_s, self.publication_wait_s, self.quiescence_wait_s))):
            raise ValueError('Explicit positive ingress bounds required (not perception gates)')


@dataclass(frozen=True)
class CallbackResult:
    sequence: int
    kind: str
    frame: int | None
    status: str
    reason: str | None = None
    diagnostic: dict | None = None


@dataclass(frozen=True)
class _Envelope:
    sequence: int
    kind: str
    packet: object
    arrival_ns: int
    enqueued_ns: int
    size: int


@dataclass(frozen=True)
class ConsumedPacket:
    metadata: dict  # RGB payload omitted; Radar raw fields included.
    collection: object  # B1 CollectionResult; caller owns returned pair lifetime.
    evidence_selected: bool
    packet: object = None  # Immutable validated packet; consumer-side Shadow handoff.


class ShadowIngress:
    def __init__(self, rgb, radar, history, ingress, evidence, *, monotonic_ns=time.monotonic_ns):
        if type(ingress) is not IngressPolicy or not callable(monotonic_ns):
            raise ValueError('IngressPolicy and monotonic clock required')
        self.collector = FrontShadowCollector(rgb, radar, history)
        self.evidence = SelectedEvidence(evidence)
        self._config = {'rgb': rgb, 'radar': radar}
        self._history, self._policy, self._now = history, ingress, monotonic_ns
        self._reserve = {'rgb': rgb.spec.width * rgb.spec.height * 4,
                         'radar': history.max_radar_detections * 16}
        if max(self._reserve.values()) > ingress.payload_bytes:
            raise ValueError('Ingress cannot reserve one maximum raw packet')
        self._condition = Condition()
        self._consumer_lock = Lock()
        self._owner = None
        self._queue = deque()
        self._events = deque(maxlen=ingress.event_samples)
        self._ticks = OrderedDict()
        self._clock = self._final_clock = None
        self._deadline_ns = None
        self._state = Lifecycle.CREATED
        self._stop_marked = self._collector_finished = self._finish_attempted = False
        self._failure = None
        self._failure_context = None
        self._counts = Counter()
        self._sequence = self._active = self._occupied = self._bytes = 0
        self._peak_packets = self._peak_bytes = self._max_consumed = 0

    def _event(self, result):
        self._counts['events'] += 1
        self._events.append(result)
        if result.status == 'REJECTED':
            self._counts['rejected'] += 1
            self._counts[result.reason] += 1
        return result

    def _fail(self, reason, context=None):
        if self._failure is None:
            self._failure = reason
            self._failure_context = context
        self._condition.notify_all()

    def start(self):
        with self._condition:
            if self._state is not Lifecycle.CREATED:
                raise IngressError('INVALID_START_TRANSITION')
            self._state = Lifecycle.ACCEPTING

    def receive(self, kind, measurement, *, sensor_id, config_reference, source=Source.SENSOR):
        """Callback entry: reserve before copying; never wait for queue space/IO.

        A short admission lock and finally-protected in-flight count surround the
        extractor. Rejected-before-admission callbacks can only produce rejection
        metadata, never enqueue a packet or mutate collector/writer state.
        """
        arrival_ns = self._now()
        admitted = False
        with self._condition:
            self._sequence += 1
            seq = self._sequence
            self._counts['received'] += 1
            reason = None
            if kind not in self._config:
                reason = 'INVALID_SENSOR_KIND'
            elif sensor_id != self._config[kind].sensor_id or config_reference != self._config[kind].reference:
                reason = 'INVALID_SENSOR_IDENTITY'
            elif source is not Source.SENSOR:
                reason = 'INVALID_SOURCE'
            elif type(arrival_ns) is not int or arrival_ns < 0:
                reason = 'INVALID_ARRIVAL_CLOCK'
            elif self._state not in (Lifecycle.ACCEPTING, Lifecycle.SEALING):
                reason = 'AFTER_SEAL' if self._state in (Lifecycle.SEALED, Lifecycle.FINISHED) else 'NOT_ARMED'
            elif self._failure:
                reason = 'SESSION_FAILED'
            elif self._state is Lifecycle.SEALING and arrival_ns > self._deadline_ns:
                reason = 'LATE_WINDOW_EXPIRED'
            elif self._occupied >= self._policy.packets:
                reason = 'INGRESS_PACKET_OVERFLOW'
            elif self._bytes + self._reserve[kind] > self._policy.payload_bytes:
                reason = 'INGRESS_BYTE_OVERFLOW'
            if reason:
                if reason in ('INGRESS_PACKET_OVERFLOW', 'INGRESS_BYTE_OVERFLOW',
                              'INVALID_SOURCE', 'INVALID_SENSOR_IDENTITY', 'INVALID_ARRIVAL_CLOCK'):
                    self._fail(reason)
            else:
                admitted = True
                self._active += 1
                self._occupied += 1
                reserve = self._reserve[kind]
                self._bytes += reserve
                self._peak_packets = max(self._peak_packets, self._occupied)
                self._peak_bytes = max(self._peak_bytes, self._bytes)
        # Never call measurement properties under the shared admission lock.
        frame = None
        try:
            try:
                hint = measurement.frame
            except Exception:
                hint = None  # Rejections still carry the original admission reason.
            if type(hint) is int and hint >= 0:
                frame = hint
            if reason:
                with self._condition:
                    return self._event(CallbackResult(seq, kind, frame, 'REJECTED', reason))
            packet = extract_packet(kind, measurement, self._config[kind], arrival_ns,
                max_image_bytes=self._history.max_image_bytes, max_detections=self._history.max_radar_detections)
            size = len(packet.payload) if kind == 'rgb' else len(packet.detections) * 16
            with self._condition:
                if self._final_clock and (packet.stamp.frame > self._final_clock.frame
                                         or packet.stamp.timestamp_s > self._final_clock.timestamp_s):
                    reason = 'AFTER_FINAL_FRAME'
                elif self._failure:
                    reason = 'SESSION_FAILED'
                if reason:
                    return self._event(CallbackResult(seq, kind, frame, 'REJECTED', reason))
                self._queue.append(_Envelope(seq, kind, packet, arrival_ns, self._now(), size))
                self._bytes += size - reserve
                reserve = 0  # Queue now owns this credit; finally only releases active.
                self._counts['enqueued'] += 1
                if self._state in (Lifecycle.SEALING, Lifecycle.SEALED):
                    self._counts['accepted_late'] += 1
                self._condition.notify_all()
                return self._event(CallbackResult(seq, kind, frame, 'ENQUEUED'))
        except Exception as exc:
            error = str(exc) if isinstance(exc, BridgeError) else 'MALFORMED_MEASUREMENT'
            detail = getattr(exc, 'diagnostic', None)
            with self._condition:
                self._fail(error, dict(stage='callback_conversion', frame=frame, kind=kind, diagnostic=detail))
                return self._event(CallbackResult(seq, kind, frame, 'REJECTED', error, detail))
        finally:
            if admitted:
                with self._condition:
                    if reserve:
                        self._bytes -= reserve
                        self._occupied -= 1
                    self._active -= 1
                    self._condition.notify_all()

    def publish_tick(self, clock, request_monotonic_ns=None):
        with self._condition:
            if self._state not in (Lifecycle.ACCEPTING, Lifecycle.SEALING):
                raise IngressError('TICK_PUBLICATION_CLOSED')
            if (not isinstance(clock, SimulationClock) or not clock.valid()
                    or (self._clock and (clock.frame <= self._clock.frame or clock.timestamp_s <= self._clock.timestamp_s))
                    or (self._final_clock and clock.frame > self._final_clock.frame)):
                raise IngressError('INVALID_TICK_PUBLICATION')
            if request_monotonic_ns is not None and (type(request_monotonic_ns) is not int
                                                    or not 0 <= request_monotonic_ns <= self._now()):
                raise IngressError('INVALID_TICK_REFERENCE')
            self._clock = clock
            self._ticks[clock.frame] = (clock, request_monotonic_ns)
            while len(self._ticks) > self._policy.tick_records:
                self._ticks.popitem(last=False)
            self._condition.notify_all()

    def consume_one(self):
        """Only the consumer may wait for tick publication; callbacks never do."""
        if not self._consumer_lock.acquire(blocking=False):
            raise IngressError('CONCURRENT_CONSUMER')
        envelope = None
        try:
            with self._condition:
                if self._owner is None:
                    self._owner = get_ident()
                elif self._owner != get_ident():
                    raise IngressError('CONSUMER_THREAD_CHANGED')
                if self._failure:
                    raise IngressError(self._failure)
                if not self._queue:
                    return None
                first = self._queue[0]
                ready = lambda: self._failure or (self._clock and self._clock.frame >= first.packet.stamp.frame)
                if not self._condition.wait_for(ready, timeout=self._policy.publication_wait_s):
                    self._fail('TICK_PUBLICATION_TIMEOUT')
                    raise IngressError(self._failure)
                if self._failure:
                    raise IngressError(self._failure)
                envelope = self._queue.popleft()
                clock = self._clock
                tick = self._ticks.get(envelope.packet.stamp.frame)
            packet = envelope.packet
            if self._final_clock and (packet.stamp.frame > self._final_clock.frame
                                     or packet.stamp.timestamp_s > self._final_clock.timestamp_s):
                raise IngressError('QUEUED_PACKET_AFTER_FINAL')
            reference = None if tick is None or tick[1] is None else MeasurementTick(tick[0], tick[1] / 1e9)
            result = self.collector.push(packet, clock=clock, measurement_tick=reference)
            if result.status == 'REJECTED':
                raise IngressError('COLLECTOR_' + result.reason)
            selected = self.evidence.offer(packet) if envelope.kind == 'rgb' else False
            metadata = dict(ingress_sequence=envelope.sequence, kind=envelope.kind,
                sensor_id=packet.sensor_id, config_reference=packet.config_reference, stamp=asdict(packet.stamp),
                arrival_monotonic_ns=envelope.arrival_ns, enqueue_monotonic_ns=envelope.enqueued_ns,
                consumed_monotonic_ns=self._now(), raw_payload_bytes=envelope.size,
                selected_image=selected, collector_sequence=result.sequence)
            if envelope.kind == 'radar':
                metadata['detections'] = [asdict(d) for d in packet.detections]
            else:
                metadata.update(width=packet.width, height=packet.height, encoding=packet.encoding,
                                horizontal_fov_deg=packet.horizontal_fov_deg)
            with self._condition:
                self._counts['consumed'] += 1
                self._max_consumed = max(self._max_consumed, packet.stamp.frame)
            return ConsumedPacket(metadata, result, selected, envelope.packet)
        except Exception as exc:
            with self._condition:
                self._fail(str(exc) if isinstance(exc, IngressError) else 'CONSUMER_FAILURE',
                           dict(stage='consumer', frame=envelope.packet.stamp.frame if envelope else None))
                if envelope is not None:
                    self._counts['consumer_failed_packets'] += 1
                    self._event(CallbackResult(envelope.sequence, envelope.kind, envelope.packet.stamp.frame,
                                               'CONSUMER_FAILED', self._failure))
            raise
        finally:
            if envelope is not None:
                with self._condition:
                    self._occupied -= 1
                    self._bytes -= envelope.size
                    self._condition.notify_all()
            self._consumer_lock.release()

    def request_stop(self, final_clock):
        with self._condition:
            if (self._state is not Lifecycle.ACCEPTING or self._clock is None or final_clock != self._clock
                    or final_clock.frame < self._max_consumed):
                raise IngressError('INVALID_STOP_TRANSITION')
            self._final_clock = final_clock
            self._deadline_ns = self._now() + int(self._policy.late_window_s * 1e9)
            self._state = Lifecycle.SEALING

    def mark_sensor_stop_requested(self):
        """Marker only; the future adapter owns the real RPC and its error record."""
        with self._condition:
            if self._state is not Lifecycle.SEALING or self._stop_marked:
                raise IngressError('INVALID_SENSOR_STOP_TRANSITION')
            self._stop_marked = True

    def seal(self):
        with self._condition:
            if self._state is not Lifecycle.SEALING or not self._stop_marked:
                raise IngressError('INVALID_SEAL_TRANSITION')
            self._state = Lifecycle.SEALED
            self._condition.notify_all()

    def wait_quiescent(self):
        with self._condition:
            if self._state is not Lifecycle.SEALED:
                raise IngressError('SEAL_BEFORE_WAIT')
            if not self._condition.wait_for(lambda: self._active == 0, timeout=self._policy.quiescence_wait_s):
                self._fail('CALLBACK_QUIESCENCE_TIMEOUT')
                raise IngressError(self._failure)
            return True

    def drain_evidence(self, writer):
        if not self._consumer_lock.acquire(blocking=False):
            raise IngressError('CONCURRENT_CONSUMER')
        try:
            self.evidence.drain(writer)
        except Exception:
            with self._condition:
                self._fail('WRITER_FAILURE')
            raise
        finally:
            self._consumer_lock.release()

    def finish(self, writer):
        """Reject premature/repeated finish; no implicit queue discard or RPC."""
        if not self._consumer_lock.acquire(blocking=False):
            raise IngressError('CONSUMER_STILL_RUNNING')
        try:
            with self._condition:
                if (self._state is not Lifecycle.SEALED or self._active or self._queue
                        or self._occupied or self._finish_attempted or self._failure):
                    raise IngressError('NOT_READY_TO_FINISH')
                self._finish_attempted = True
            try:
                unpaired = self.collector.finish()
                self._collector_finished = True
                evidence = self.evidence.finish(writer)
            except Exception:
                with self._condition:
                    self._fail('FINAL_DRAIN_FAILURE')
                raise
            with self._condition:
                self._state = Lifecycle.FINISHED
            return dict(unpaired=[asdict(p) for p in unpaired], evidence=evidence,
                        collector=self.collector.summary(), actual_carla_collection='NOT_RUN')
        finally:
            self._consumer_lock.release()

    def finalize_failure(self, reason='ADAPTER_FAILURE'):
        """Quiescent failure-only handoff after worker join; never normal finish.

        Queued, unconsumed payloads are explicitly counted/discarded, not accepted.
        Writer state is observed, not retried. Existing accepted evidence survives.
        """
        if not self._consumer_lock.acquire(blocking=False):
            raise IngressError('CONSUMER_STILL_RUNNING')
        try:
            with self._condition:
                if self._state is not Lifecycle.SEALED or self._active:
                    raise IngressError('SEAL_AND_QUIESCENCE_REQUIRED')
                self._fail(reason)
                while self._queue:
                    item = self._queue.popleft()
                    self._occupied -= 1
                    self._bytes -= item.size
                    self._counts['discarded_on_failure'] += 1
                    self._event(CallbackResult(item.sequence, item.kind, item.packet.stamp.frame,
                                              'DISCARDED_ON_FAILURE', self._failure))
            return dict(summary_kind='PARTIAL', successful_finalization=False,
                        primary_failure=self._failure, failure_context=self._failure_context,
                        ingress=self.summary(), collector=self.collector.summary(),
                        evidence=self.evidence.summary())
        finally:
            self._consumer_lock.release()

    def summary(self):
        # No collector lock while admission is held; no payloads in this snapshot.
        with self._condition:
            return dict(state=self._state.value, failure=self._failure, failure_context=self._failure_context, active_callbacks=self._active,
                quiescent=self._active == 0, queued_packets=len(self._queue), occupied_packets=self._occupied,
                reserved_payload_bytes=self._bytes, peak_packets=self._peak_packets, peak_bytes=self._peak_bytes,
                final_clock=asdict(self._final_clock) if self._final_clock else None,
                sensor_stop_requested=self._stop_marked, collector_finished=self._collector_finished,
                counts=dict(self._counts), recent_events=[asdict(e) for e in self._events],
                discarded_event_samples=self._counts['events']-len(self._events), retained_ticks=len(self._ticks),
                actual_carla_collection='NOT_RUN')
