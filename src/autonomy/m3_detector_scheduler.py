"""Offline Shadow scheduling: one worker, one pending RGB, bounded diagnostics.

Call submit from the raw-ingress consumer, NOT inference from a sensor callback.
No CARLA/ML imports, Radar association, control output or implicit file IO.
The backend is constructed externally; start_warmup attests loading completed.
One instance belongs to one session. A timed-out Python thread cannot be killed:
results are sealed, failure remains explicit, and the owner must isolate/stop
that runtime before reuse. Thread isolation is not a hard real-time guarantee.
"""
from collections import Counter, deque
from dataclasses import asdict, dataclass
from enum import Enum
from threading import Condition, Thread, current_thread
from time import monotonic

from .m3_raw import FrontRgbPacket, FrontSensorConfig, RgbSpec, raw_packet_error
from .m3_vehicle_detection import CandidatePolicy, DetectorMetadata, detect_candidates
from .sensor_contract import SimulationClock
from .types import Stamp, finite


class DetectorPhase(str, Enum):
    LOADING = 'DETECTOR_LOADING'
    WARMING = 'DETECTOR_WARMING'
    ARMED = 'DETECTOR_ARMED'
    RUNNING = 'DETECTOR_RUNNING'
    DRAINING = 'DETECTOR_DRAINING'
    FINISHED = 'DETECTOR_FINISHED'
    FAILED = 'DETECTOR_FAILED'


class FrameStatus(str, Enum):
    NOT_SCHEDULED = 'NOT_SCHEDULED'
    QUEUED = 'QUEUED'
    PROCESSING = 'PROCESSING'
    SUCCESS_EMPTY = 'SUCCESS_EMPTY'
    SUCCESS_DETECTED = 'SUCCESS_DETECTED'
    SUPERSEDED = 'SUPERSEDED_BY_NEWER'
    FAILURE = 'FAILURE'
    REJECTED_INPUT = 'REJECTED_INPUT'
    CANCELLED = 'CANCELLED_ON_SHUTDOWN'
    ABANDONED = 'ABANDONED_ACTIVE_INFERENCE'


@dataclass(frozen=True)
class SchedulingPolicy:
    frame_stride: int
    fixed_delta_s: float
    event_capacity: int
    result_capacity: int
    duration_capacity: int

    def __post_init__(self):
        if (any(type(v) is not int or v <= 0 for v in
                (self.frame_stride, self.event_capacity, self.result_capacity, self.duration_capacity))
                or not finite(self.fixed_delta_s) or self.fixed_delta_s <= 0):
            raise ValueError('Explicit positive scheduling/storage bounds required')


@dataclass(frozen=True)
class FrameEvent:
    frame: int | None
    measurement_timestamp_s: float | None
    status: FrameStatus
    reason: str | None
    monotonic_s: float


@dataclass(frozen=True)
class ScheduledResult:
    detection: object  # B3A VehicleShadowResult; contains no image/model tensors.
    enqueued_monotonic_s: float
    inference_start_monotonic_s: float
    inference_end_monotonic_s: float
    processing_duration_s: float  # Entire B3A call, not simulation time.
    completion_reference: SimulationClock  # Last caller-published simulation clock.
    age_frames_at_publication: int
    age_simulation_s_at_publication: float
    produced_monotonic_s: float | None = None  # Diagnostic: just before result publication.


@dataclass(frozen=True)
class _Job:
    packet: FrontRgbPacket
    validation_clock: SimulationClock
    enqueued_s: float


class DetectorScheduler:
    def __init__(self, config, backend, candidate_policy, scheduling_policy, *, reference_loader=None):
        if (type(config) is not FrontSensorConfig or type(config.spec) is not RgbSpec
                or config.requested_sensor_tick_s != 0
                or type(candidate_policy) is not CandidatePolicy
                or type(scheduling_policy) is not SchedulingPolicy
                or type(getattr(backend, 'metadata', None)) is not DetectorMetadata
                or not callable(getattr(backend, 'detect', None))
                or config.spec.width * config.spec.height * 4 > candidate_policy.max_image_bytes):
            raise ValueError('Every-frame RGB config, B3A backend and explicit policies required')
        self._config, self._backend = config, backend
        self._candidate, self._policy, self._loader = candidate_policy, scheduling_policy, reference_loader
        self._cv = Condition()
        self._phase = DetectorPhase.LOADING
        self._thread = None
        self._warmup_job = None
        self._pending = self._active = None
        self._clock = self._anchor = self._last_stamp = None
        self._warmed = self._sealed = False
        self._failure = None
        self._unfinished_frame = None
        self._warmup_completed = 0
        self._warmup_durations = deque(maxlen=scheduling_policy.duration_capacity)
        self._events = deque(maxlen=scheduling_policy.event_capacity)
        self._results = deque(maxlen=scheduling_policy.result_capacity)
        self._durations = deque(maxlen=scheduling_policy.duration_capacity)
        self._counts = Counter({k: 0 for k in ('camera_frames', 'eligible', 'scheduled', 'processed',
            'success_empty', 'success_detected', 'failure', 'superseded', 'cancelled_pending',
            'not_scheduled', 'rejected_input', 'skipped_busy', 'events', 'results_evicted', 'candidate_count',
            'abandoned_active')})
        self._duration_sum = self._duration_max = 0.
        self._peak_pending = 0
        self.completion_observer = None  # bounded reference handoff, never IO/inference
        self.completion_observer_errors = deque(maxlen=4)

    def _event(self, packet, status, reason=None, *, retain=True):
        stamp = getattr(packet, 'stamp', None)
        frame = stamp.frame if type(stamp) is Stamp and type(stamp.frame) is int else None
        timestamp = stamp.timestamp_s if type(stamp) is Stamp and finite(stamp.timestamp_s) else None
        event = FrameEvent(frame, timestamp, status, reason, monotonic())
        if retain and not self._sealed:
            self._events.append(event)
            self._counts['events'] += 1
        return event

    def _packet_error(self, packet, clock):
        if type(packet) is not FrontRgbPacket:
            return 'INVALID_PACKET_TYPE'
        return raw_packet_error(packet, self._config, clock,
            max_image_bytes=self._candidate.max_image_bytes, max_radar_detections=0)

    @staticmethod
    def _valid_timeout(timeout_s):
        if not finite(timeout_s) or timeout_s < 0:
            raise ValueError('Explicit finite nonnegative timeout required')

    def start_warmup(self, packet, *, clock, iterations):
        """Explicit offline/synthetic input; runs on the SAME sole worker.

        No camera/Shadow frame counters or results are created during warm-up.
        Loading is the caller's responsibility, not performed in core imports.
        """
        if type(iterations) is not int or iterations <= 0:
            raise ValueError('Positive warmup iterations required')
        error = self._packet_error(packet, clock)
        if error:
            raise ValueError(error)
        with self._cv:
            if self._phase is not DetectorPhase.LOADING or self._sealed:
                raise RuntimeError('INVALID_WARMUP_TRANSITION')
            self._phase = DetectorPhase.WARMING
            self._warmup_job = (packet, clock, iterations)
            self._thread = Thread(target=self._run, name='m3-detector-worker', daemon=True)
            self._thread.start()

    def wait_warmed(self, timeout_s):
        self._valid_timeout(timeout_s)
        with self._cv:
            self._cv.wait_for(lambda: self._warmed or self._sealed
                or self._phase is DetectorPhase.DRAINING, timeout_s)
            return self._warmed and not self._sealed and self._phase is DetectorPhase.WARMING

    def arm(self, reference_clock):
        if type(reference_clock) is not SimulationClock or not reference_clock.valid():
            raise ValueError('INVALID_ARM_CLOCK')
        with self._cv:
            if self._phase is not DetectorPhase.WARMING or not self._warmed or self._sealed:
                raise RuntimeError('DETECTOR_NOT_WARMED')
            self._anchor = self._clock = reference_clock
            self._phase = DetectorPhase.ARMED
            self._cv.notify_all()

    def _update_clock(self, clock):
        if type(clock) is not SimulationClock or not clock.valid():
            raise ValueError('INVALID_CLOCK')
        if self._clock and (clock.frame < self._clock.frame or clock.timestamp_s < self._clock.timestamp_s):
            raise ValueError('CLOCK_REGRESSION')
        if self._clock and clock.frame == self._clock.frame and clock.timestamp_s != self._clock.timestamp_s:
            raise ValueError('SAME_FRAME_TIME_CONFLICT')
        self._clock = clock

    def publish_clock(self, clock):
        """Read-only simulation reference supplied by owner; never ticks a world."""
        with self._cv:
            if self._sealed or self._phase is DetectorPhase.DRAINING:
                raise RuntimeError('PUBLICATION_CLOSED')
            self._update_clock(clock)

    def submit(self, packet, *, clock):
        """Non-inference handoff after raw ingress; bounded lock, no waits/IO.

        Strict increasing measurement frames prevent late/duplicate inputs from
        replacing newer ones. Eligibility uses (frame - explicit arm frame).
        The simulation clock here is an observation, never a rewritten stamp.
        """
        with self._cv:
            if self._phase not in (DetectorPhase.ARMED, DetectorPhase.RUNNING) or self._sealed:
                return self._event(packet, FrameStatus.NOT_SCHEDULED, 'NOT_ACCEPTING', retain=False)
            self._counts['camera_frames'] += 1
            error = self._packet_error(packet, clock)
            if not error:
                try:
                    self._update_clock(clock)
                except ValueError as exc:
                    error = str(exc)
            if not error and self._last_stamp and (
                    packet.stamp.frame <= self._last_stamp.frame
                    or packet.stamp.timestamp_s <= self._last_stamp.timestamp_s):
                error = 'DUPLICATE_OR_OUT_OF_ORDER_MEASUREMENT'
            if error:
                self._counts['rejected_input'] += 1
                return self._event(packet, FrameStatus.REJECTED_INPUT, error)
            self._last_stamp = packet.stamp
            delta = packet.stamp.frame - self._anchor.frame
            if delta < 0 or delta % self._policy.frame_stride:
                self._counts['not_scheduled'] += 1
                return self._event(packet, FrameStatus.NOT_SCHEDULED,
                    'BEFORE_ARM_FRAME' if delta < 0 else 'CADENCE')
            self._counts['eligible'] += 1
            if self._pending is not None:
                self._counts['superseded'] += 1
                self._event(self._pending.packet, FrameStatus.SUPERSEDED)
            self._pending = _Job(packet, clock, monotonic())
            self._peak_pending = 1
            self._counts['scheduled'] += 1
            event = self._event(packet, FrameStatus.QUEUED)
            self._cv.notify_all()
            return event

    def _infer(self, packet, clock):
        return detect_candidates(packet, self._config, self._backend, self._candidate,
            clock=clock, reference_loader=self._loader)

    def _fail(self, reason):
        # Lock held; seal results even if an uncooperative backend remains alive.
        self._failure = self._failure or reason
        if self._active is not None:
            self._unfinished_frame = self._active.packet.stamp.frame
            self._counts['abandoned_active'] += 1
            self._event(self._active.packet, FrameStatus.ABANDONED, reason)
        if self._pending is not None:
            self._counts['cancelled_pending'] += 1
            self._event(self._pending.packet, FrameStatus.CANCELLED, reason)
            self._pending = None
        self._phase = DetectorPhase.FAILED
        self._sealed = True
        self._cv.notify_all()

    def _run(self):
        try:
            with self._cv:
                warm_packet, warm_clock, iterations = self._warmup_job
                self._warmup_job = None
            for _ in range(iterations):
                with self._cv:
                    if self._phase is not DetectorPhase.WARMING:
                        return
                start = monotonic()
                response = self._infer(warm_packet, warm_clock)
                elapsed = monotonic() - start
                with self._cv:
                    if self._sealed:
                        return
                    if response.status != 'SUCCESS':
                        self._fail('WARMUP_FAILURE:' + str(response.failure_reason))
                        return
                    self._warmup_completed += 1
                    self._warmup_durations.append(elapsed)
            # Do not hold the warm-up image for the whole Shadow session.
            del warm_packet, warm_clock, response
            with self._cv:
                if self._phase is not DetectorPhase.WARMING:
                    return
                self._warmed = True
                self._cv.notify_all()
            while True:
                with self._cv:
                    self._cv.wait_for(lambda: self._pending is not None
                        or self._phase in (DetectorPhase.DRAINING, DetectorPhase.FAILED))
                    if self._phase in (DetectorPhase.DRAINING, DetectorPhase.FAILED):
                        return
                    job = self._active = self._pending
                    self._pending = None
                    self._phase = DetectorPhase.RUNNING
                    self._counts['processed'] += 1
                    self._event(job.packet, FrameStatus.PROCESSING)
                start = monotonic()
                response = self._infer(job.packet, job.validation_clock)
                end = monotonic()
                with self._cv:
                    self._active = None
                    if self._sealed:
                        return  # Late result after timeout must not mutate sealed evidence.
                    if response.status == 'FAILURE':
                        status, counter = FrameStatus.FAILURE, 'failure'
                    elif response.candidates:
                        status, counter = FrameStatus.SUCCESS_DETECTED, 'success_detected'
                    else:
                        status, counter = FrameStatus.SUCCESS_EMPTY, 'success_empty'
                    self._counts[counter] += 1
                    self._counts['candidate_count'] += len(response.candidates)
                    self._event(job.packet, status, response.failure_reason)
                    if len(self._results) == self._policy.result_capacity:
                        self._counts['results_evicted'] += 1
                    self._results.append(ScheduledResult(response, job.enqueued_s, start, end, end-start,
                        self._clock, self._clock.frame-job.packet.stamp.frame,
                        self._clock.timestamp_s-job.packet.stamp.timestamp_s,monotonic()))
                    if self.completion_observer is not None:
                        try:self.completion_observer(job.packet,self._results[-1])
                        except Exception as exc:
                            self.completion_observer_errors.append(type(exc).__name__+': '+str(exc))
                    self._durations.append(end-start)
                    self._duration_sum += end-start
                    self._duration_max = max(self._duration_max, end-start)
                    self._cv.notify_all()
                del job, response
        except BaseException as exc:
            with self._cv:
                if not self._sealed:
                    self._fail('WORKER_EXCEPTION:' + type(exc).__name__)
                self._active = None
        finally:
            with self._cv:
                self._active = None
                self._cv.notify_all()

    def wait_idle(self, timeout_s):
        """Testing/orchestration convenience; never call from a sensor callback."""
        self._valid_timeout(timeout_s)
        with self._cv:
            return self._cv.wait_for(lambda: self._active is None and self._pending is None, timeout_s)

    def request_stop(self):
        """Seal scheduling admission without waiting for active inference.

        The simulation owner can apply its stop command immediately. finish()
        remains mandatory to join/seal results after physical stop observation.
        """
        with self._cv:
            if not self._sealed:
                self._phase = DetectorPhase.DRAINING
                if self._pending is not None:
                    self._counts['cancelled_pending'] += 1
                    self._event(self._pending.packet, FrameStatus.CANCELLED, 'SHUTDOWN_BOUNDARY')
                    self._pending = None
                self._cv.notify_all()

    def finish(self, timeout_s):
        """Cancel pending, join active for a bounded time, seal. No thread kill.

        Repeated finish may observe a subsequently stopped thread, but never
        converts a DRAIN_TIMEOUT into a successful lifecycle after the fact.
        """
        self._valid_timeout(timeout_s)
        if self._thread is current_thread():
            raise RuntimeError('WORKER_CANNOT_JOIN_ITSELF')
        self.request_stop()
        if self._thread:
            self._thread.join(timeout_s)
        with self._cv:
            if not self._sealed:
                if self._thread and self._thread.is_alive():
                    self._fail('DRAIN_TIMEOUT')
                else:
                    self._phase = DetectorPhase.FINISHED
                    self._sealed = True
            return self.summary()

    def results(self):
        with self._cv:
            return tuple(self._results)

    def events(self):
        with self._cv:
            return tuple(self._events)

    def summary(self):
        with self._cv:
            completed = self._counts['success_empty'] + self._counts['success_detected'] + self._counts['failure']
            values = sorted(self._durations)
            def percentile(q):
                if not values:
                    return None
                x = (len(values)-1)*q
                low = int(x)
                return values[low] + (values[min(low+1,len(values)-1)]-values[low])*(x-low)
            return dict(phase=self._phase.value, sealed=self._sealed, failure=self._failure,
                worker_alive=bool(self._thread and self._thread.is_alive()),
                unfinished_frame_at_seal=self._unfinished_frame,
                failed_frames_total=self._counts['failure']+self._counts['abandoned_active'],
                anchor=asdict(self._anchor) if self._anchor else None,
                camera_hz=1/self._policy.fixed_delta_s,
                nominal_detector_hz=1/(self._policy.fixed_delta_s*self._policy.frame_stride),
                counts=dict(self._counts), pending_count=int(self._pending is not None),
                active_frame=self._active.packet.stamp.frame if self._active else None,
                peak_pending=self._peak_pending, warmup_completed=self._warmup_completed,
                warmup_recent_durations_s=list(self._warmup_durations),
                retained_results=len(self._results), event_samples_discarded=self._counts['events']-len(self._events),
                durations=dict(completed=completed, retained=len(values), discarded=completed-len(values),
                    lifetime_mean_s=self._duration_sum/completed if completed else None,
                    lifetime_max_s=self._duration_max if completed else None,
                    recent_p50_s=percentile(.5), recent_p95_s=percentile(.95)),
                policy=asdict(self._policy), actual_shadow='NOT_RUN')
