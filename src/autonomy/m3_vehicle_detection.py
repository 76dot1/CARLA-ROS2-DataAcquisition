"""Offline RGB -> 2D vehicle candidates. No model, simulator, GT or Radar input.

No resize/letterbox/NMS, implicit file IO or canonical confidence threshold.
Declared provenance is checked, not authenticated against a dishonest backend.
SUCCESS/zero means no candidates under explicit mapping/threshold, NOT proof
of an empty road. FAILURE never means absence. Live integration NOT_RUN.
"""
from dataclasses import dataclass
from time import monotonic
from typing import Callable, Protocol

from .m3_raw import FrontRgbPacket, FrontSensorConfig, RgbSpec, raw_packet_error
from .sensor_contract import SimulationClock
from .types import Source, Stamp, finite


def _text(value):
    return type(value) is str and bool(value.strip())


@dataclass(frozen=True)
class CameraMeasurement:
    sensor_id: str
    config_reference: str
    stamp: Stamp  # Original SENSOR simulation measurement, never inference time.
    width: int
    height: int
    horizontal_fov_deg: float
    encoding: str
    image_reference: str | None

    def __post_init__(self):
        if (not _text(self.sensor_id) or not _text(self.config_reference)
                or type(self.stamp) is not Stamp or self.stamp.source is not Source.SENSOR
                or self.stamp.valid is not True or type(self.stamp.frame) is not int
                or self.stamp.frame < 0 or not finite(self.stamp.timestamp_s)
                or self.stamp.timestamp_s < 0 or self.encoding != 'BGRA8'
                or type(self.width) is not int or self.width <= 0
                or type(self.height) is not int or self.height <= 0
                or not finite(self.horizontal_fov_deg) or not 0 < self.horizontal_fov_deg < 180
                or (self.image_reference is not None and not _text(self.image_reference))):
            raise ValueError('INVALID_CAMERA_MEASUREMENT')


@dataclass(frozen=True)
class BgraImage:
    origin: CameraMeasurement
    stride_bytes: int
    pixels: bytes

    def __post_init__(self):
        if (type(self.origin) is not CameraMeasurement or type(self.stride_bytes) is not int
                or self.stride_bytes != self.origin.width * 4 or type(self.pixels) is not bytes
                or len(self.pixels) != self.stride_bytes * self.origin.height):
            raise ValueError('INVALID_PACKED_BGRA')


@dataclass(frozen=True)
class DetectorImage:
    origin: CameraMeasurement
    channel_order: str
    stride_bytes: int
    pixels: bytes  # Packed row-major uint8, H x W x 3. New immutable bytes.

    def __post_init__(self):
        if (type(self.origin) is not CameraMeasurement or self.channel_order not in ('RGB', 'BGR')
                or type(self.stride_bytes) is not int or self.stride_bytes != self.origin.width * 3
                or type(self.pixels) is not bytes
                or len(self.pixels) != self.stride_bytes * self.origin.height):
            raise ValueError('INVALID_DETECTOR_IMAGE')


def image_view(packet, config, clock, *, max_image_bytes, reference_loader=None):
    """Validate packed B1 BGRA; reference resolution is an explicit caller capability.

    The loader must return bounded immutable raw BGRA bytes, not encoded PNG/JPEG.
    It owns path/hash/file verification; this layer verifies shape, not persistence.
    """
    if (type(config) is not FrontSensorConfig or type(config.spec) is not RgbSpec
            or type(packet) is not FrontRgbPacket):
        raise ValueError('INVALID_RGB_INPUT_TYPE')
    if type(max_image_bytes) is not int or max_image_bytes <= 0:
        raise ValueError('INVALID_IMAGE_BUDGET')
    if config.spec.width * config.spec.height * 4 > max_image_bytes:
        raise ValueError('IMAGE_BUDGET_EXCEEDED')
    error = raw_packet_error(packet, config, clock, max_image_bytes=max_image_bytes,
                             max_radar_detections=0)
    if error:
        raise ValueError(error)
    payload = packet.payload
    if payload is None:
        if reference_loader is None:
            raise ValueError('IMAGE_REFERENCE_UNRESOLVED')
        payload = reference_loader(packet.image_reference)
    origin = CameraMeasurement(packet.sensor_id, packet.config_reference, packet.stamp,
        packet.width, packet.height, packet.horizontal_fov_deg, packet.encoding, packet.image_reference)
    return BgraImage(origin, packet.width * 4, payload)


def detector_image(view, channel_order):
    if type(view) is not BgraImage or channel_order not in ('RGB', 'BGR'):
        raise ValueError('UNSUPPORTED_DETECTOR_IMAGE')
    # No geometry change; alpha is omitted only in a separate detector buffer.
    pixels = bytearray(view.origin.width * view.origin.height * 3)
    for target, source in enumerate((2, 1, 0) if channel_order == 'RGB' else (0, 1, 2)):
        pixels[target::3] = view.pixels[source::4]
    return DetectorImage(view.origin, channel_order, view.origin.width * 3, bytes(pixels))


@dataclass(frozen=True)
class DetectorMetadata:
    backend_name: str
    model_config_id: str
    device: str
    version: str | None = None
    weights_identifier: str | None = None

    def __post_init__(self):
        if (not all(_text(v) for v in (self.backend_name, self.model_config_id, self.device))
                or any(v is not None and not _text(v) for v in (self.version, self.weights_identifier))):
            raise ValueError('INVALID_BACKEND_METADATA')


@dataclass(frozen=True)
class CandidatePolicy:
    reference: str
    class_mapping: tuple[tuple[str, str], ...]  # Explicit raw label -> VEHICLE.
    confidence_threshold: float
    channel_order: str
    max_image_bytes: int
    max_detections: int

    def __post_init__(self):
        if (not _text(self.reference) or type(self.class_mapping) is not tuple
                or any(type(p) is not tuple or len(p) != 2 or not _text(p[0]) or p[1] != 'VEHICLE'
                       for p in self.class_mapping)
                or len({p[0] for p in self.class_mapping}) != len(self.class_mapping)
                or not finite(self.confidence_threshold) or not 0 <= self.confidence_threshold <= 1
                or self.channel_order not in ('RGB', 'BGR')
                or any(type(v) is not int or v <= 0 for v in (self.max_image_bytes, self.max_detections))):
            raise ValueError('INVALID_CANDIDATE_POLICY')


@dataclass(frozen=True)
class RawDetection:
    bbox_xyxy_px: tuple[float, float, float, float]  # Original image, [x1,x2) x [y1,y2).
    raw_label: str
    confidence: float
    raw_class_id: int | None = None


def _detection_error(detection, origin):
    if type(detection) is not RawDetection:
        return 'INVALID_DETECTION_TYPE'
    box = detection.bbox_xyxy_px
    if type(box) is not tuple or len(box) != 4 or not all(finite(v) for v in box):
        return 'INVALID_BBOX_NUMERIC'
    x1, y1, x2, y2 = box
    if not (0 <= x1 < x2 <= origin.width and 0 <= y1 < y2 <= origin.height):
        return 'INVALID_BBOX_BOUNDS_OR_AREA'  # Reject; no implicit clipping.
    if not _text(detection.raw_label) or (detection.raw_class_id is not None
                                         and type(detection.raw_class_id) is not int):
        return 'INVALID_CLASS'
    if not finite(detection.confidence) or not 0 <= detection.confidence <= 1:
        return 'INVALID_CONFIDENCE'
    return None


@dataclass(frozen=True)
class DetectionBatch:
    status: str  # SUCCESS or FAILURE, checked at the boundary.
    origin: CameraMeasurement
    backend: DetectorMetadata
    detections: tuple[RawDetection, ...]
    coverage_valid: bool
    source: Source = Source.DERIVED
    failure_reason: str | None = None


class DetectorBackend(Protocol):
    metadata: DetectorMetadata

    def detect(self, image_input: DetectorImage) -> DetectionBatch: ...


@dataclass(frozen=True)
class VehicleCandidate:
    bbox_xyxy_px: tuple[float, float, float, float]
    category: str
    confidence: float
    raw_label: str
    raw_class_id: int | None
    raw_detection_index: int
    origin: CameraMeasurement
    backend: DetectorMetadata
    valid: bool = True

    def __post_init__(self):
        if (type(self.origin) is not CameraMeasurement or type(self.backend) is not DetectorMetadata
                or self.category != 'VEHICLE' or self.valid is not True
                or type(self.raw_detection_index) is not int or self.raw_detection_index < 0
                or _detection_error(RawDetection(self.bbox_xyxy_px, self.raw_label,
                                    self.confidence, self.raw_class_id), self.origin)):
            raise ValueError('INVALID_VEHICLE_CANDIDATE')


@dataclass(frozen=True)
class DetectionDiagnostics:
    raw_detection_count: int | None
    candidate_count: int = 0
    rejected_by_class: int = 0
    rejected_by_confidence: int = 0
    rejected_malformed: int = 0
    withheld_due_to_failure: int = 0
    issues: tuple[tuple[int, str], ...] = ()
    inference_start_monotonic_s: float | None = None
    inference_end_monotonic_s: float | None = None
    processing_duration_s: float | None = None  # Backend call only, excludes image conversion.


@dataclass(frozen=True)
class VehicleShadowResult:
    status: str
    failure_reason: str | None
    origin: CameraMeasurement | None
    backend: DetectorMetadata
    policy_reference: str
    candidates: tuple[VehicleCandidate, ...]
    raw_detections: tuple[RawDetection, ...] | None  # Only structurally valid finite outputs.
    diagnostics: DetectionDiagnostics


def detect_candidates(packet, config, backend: DetectorBackend, policy: CandidatePolicy,
                      *, clock: SimulationClock, reference_loader=None,
                      monotonic_clock: Callable[[], float] = monotonic):
    """Synchronous offline call. Backend must provide its own future timeout policy.

    TimeoutError is normalized; this wrapper does not terminate a hung backend.
    KeyboardInterrupt/SystemExit propagate. No implicit retries or stale results.
    """
    if type(policy) is not CandidatePolicy or type(backend.metadata) is not DetectorMetadata:
        raise ValueError('INVALID_DETECTOR_CONFIGURATION')
    metadata = backend.metadata
    origin = None
    timing = {}

    def failure(reason, diagnostics=None):
        return VehicleShadowResult('FAILURE', reason, origin, metadata, policy.reference,
            (), None, diagnostics or DetectionDiagnostics(None, **timing))

    try:
        view = image_view(packet, config, clock, max_image_bytes=policy.max_image_bytes,
                          reference_loader=reference_loader)
        origin = view.origin
        image = detector_image(view, policy.channel_order)
    except Exception as exc:
        return failure('IMAGE_INPUT:' + (str(exc) if type(exc) is ValueError else type(exc).__name__))
    start = monotonic_clock()
    if not finite(start) or start < 0:
        return failure('INVALID_INFERENCE_CLOCK')
    timing['inference_start_monotonic_s'] = start
    error = None
    batch = None
    try:
        batch = backend.detect(image)
    except TimeoutError:
        error = 'BACKEND_TIMEOUT'
    except Exception as exc:
        error = 'BACKEND_EXCEPTION:' + type(exc).__name__
    end = monotonic_clock()
    if not finite(end) or end < start:
        return failure('INVALID_INFERENCE_CLOCK')
    timing.update(inference_end_monotonic_s=end, processing_duration_s=end-start)
    if error:
        return failure(error)
    if type(batch) is not DetectionBatch:
        return failure('MALFORMED_BATCH')
    if batch.origin != origin or batch.backend != metadata or batch.source is not Source.DERIVED:
        return failure('BATCH_PROVENANCE_MISMATCH')
    if batch.status == 'FAILURE':
        return failure('BACKEND_FAILURE:' + (batch.failure_reason if _text(batch.failure_reason) else 'UNSPECIFIED'))
    if batch.status != 'SUCCESS' or batch.failure_reason is not None or batch.coverage_valid is not True:
        return failure('INVALID_BATCH_STATUS_OR_COVERAGE')
    if type(batch.detections) is not tuple:
        return failure('MALFORMED_DETECTIONS')
    count = len(batch.detections)
    if count > policy.max_detections:
        return failure('DETECTION_BUDGET_EXCEEDED', DetectionDiagnostics(count, **timing))
    candidates, issues = [], []
    rejected_class = rejected_confidence = 0
    mapping = dict(policy.class_mapping)
    for index, detection in enumerate(batch.detections):
        malformed = _detection_error(detection, origin)
        if malformed:
            issues.append((index, malformed))
        elif detection.raw_label not in mapping:
            rejected_class += 1
        elif detection.confidence < policy.confidence_threshold:
            rejected_confidence += 1
        else:
            candidates.append(VehicleCandidate(detection.bbox_xyxy_px, mapping[detection.raw_label],
                detection.confidence, detection.raw_label, detection.raw_class_id, index, origin, metadata))
    diagnostics = DetectionDiagnostics(count, 0 if issues else len(candidates), rejected_class,
        rejected_confidence, len(issues), len(candidates) if issues else 0, tuple(issues), **timing)
    if issues:
        return failure('MALFORMED_DETECTOR_OUTPUT', diagnostics)
    return VehicleShadowResult('SUCCESS', None, origin, metadata, policy.reference,
        tuple(candidates), batch.detections, diagnostics)
