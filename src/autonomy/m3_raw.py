"""Front-only raw sensor contracts. No CARLA objects, perception or file writer.

Mounts use CARLA ego-local x-forward/y-right/z-up (m), pitch/yaw/roll (deg).
Stamp is the original simulation measurement; arrival_monotonic_s is a separate
client clock. An image reference is opaque: integrity/persistence belongs to the
future evidence writer, not this contract. Declared source is not authentication.
"""
from dataclasses import dataclass
from math import cos, pi

from .sensor_contract import SimulationClock, stamp_error
from .types import Stamp, finite


def _text(value):
    return type(value) is str and bool(value.strip())


def _positive_int(value):
    return type(value) is int and value > 0


@dataclass(frozen=True)
class SensorMount:
    translation_m: tuple[float, float, float]
    rotation_deg: tuple[float, float, float]  # pitch, yaw, roll

    def __post_init__(self):
        for vector in (self.translation_m, self.rotation_deg):
            if type(vector) is not tuple or len(vector) != 3 or not all(map(finite, vector)):
                raise ValueError('Finite static mount required')


@dataclass(frozen=True)
class RgbSpec:
    width: int
    height: int
    horizontal_fov_deg: float

    def __post_init__(self):
        if (not _positive_int(self.width) or not _positive_int(self.height)
                or not finite(self.horizontal_fov_deg) or not 0 < self.horizontal_fov_deg < 180):
            raise ValueError('Invalid RGB specification')


@dataclass(frozen=True)
class RadarSpec:
    horizontal_fov_deg: float
    vertical_fov_deg: float
    range_m: float
    points_per_second: int

    def __post_init__(self):
        if (any(not finite(v) or not 0 < v < 180
                for v in (self.horizontal_fov_deg, self.vertical_fov_deg))
                or not finite(self.range_m) or self.range_m <= 0
                or not _positive_int(self.points_per_second)):
            raise ValueError('Invalid Radar specification')


@dataclass(frozen=True)
class FrontSensorConfig:
    reference: str
    sensor_id: str
    sensor_type: str
    parent_ego_reference: str
    mounting: SensorMount
    requested_sensor_tick_s: float
    spec: RgbSpec | RadarSpec

    def __post_init__(self):
        expected = {'sensor.camera.rgb': RgbSpec, 'sensor.other.radar': RadarSpec}
        if (not all(map(_text, (self.reference, self.sensor_id, self.parent_ego_reference)))
                or type(self.mounting) is not SensorMount
                or type(self.sensor_type) is not str
                or self.sensor_type not in expected or type(self.spec) is not expected[self.sensor_type]
                or not finite(self.requested_sensor_tick_s) or self.requested_sensor_tick_s < 0):
            raise ValueError('Invalid canonical front sensor configuration')


@dataclass(frozen=True)
class FrontRgbPacket:
    sensor_id: str
    config_reference: str
    stamp: Stamp
    arrival_monotonic_s: float
    width: int
    height: int
    horizontal_fov_deg: float
    encoding: str
    payload: bytes | None = None
    image_reference: str | None = None


@dataclass(frozen=True)
class RadarDetection:
    depth_m: float
    azimuth_rad: float
    altitude_rad: float  # Elevation angle, NOT a height in metres.
    velocity_mps: float  # Raw radial speed; NOT longitudinal relative speed.


@dataclass(frozen=True)
class FrontRadarPacket:
    sensor_id: str
    config_reference: str
    stamp: Stamp
    arrival_monotonic_s: float
    detections: tuple[RadarDetection, ...]


# CARLA RadarDetection carries float32 depth/angles. Allow a small rounding
# budget for their projection, NOT an added sensor reach (57.3 um at 60 m).
RADAR_FORWARD_ABS_TOL_M = 1e-6
RADAR_FORWARD_REL_TOL = 8 * 2**-23


def radar_detection_error(point, range_m):
    """CARLA 0.9.16: Range bounds ray endpoint X, depth is radial hit distance.

    range_m comes from validated RadarSpec. Angles are sensor-local radians;
    no route, mounting rotation or GT participates. Full FOV footprint checks
    are outside this depth contract; forward-facing rays are required.
    """
    if type(point) is not RadarDetection:
        return ('detection', 'INVALID_TYPE')
    for field in ('depth_m', 'azimuth_rad', 'altitude_rad', 'velocity_mps'):
        value = getattr(point, field)
        if not finite(value):
            return (field, 'NONFINITE' if type(value) is float else 'INVALID_NUMERIC_TYPE')
    if point.depth_m < 0:
        return ('depth_m', 'OUT_OF_RANGE')
    for field, low, high in (('azimuth_rad', -pi, pi),
                             ('altitude_rad', -pi/2, pi/2)):
        if not low <= getattr(point, field) <= high:
            return (field, 'OUT_OF_RANGE')
    # FOV is strictly < 180 degrees in RadarSpec: orthogonal/backward rays
    # cannot reach a finite forward endpoint. Do not divide by near-zero cos.
    for field in ('azimuth_rad', 'altitude_rad'):
        if abs(getattr(point, field)) >= pi/2:
            return (field, 'NON_FORWARD_RAY')
    forward_depth = point.depth_m * cos(point.altitude_rad) * cos(point.azimuth_rad)
    tolerance = max(RADAR_FORWARD_ABS_TOL_M, RADAR_FORWARD_REL_TOL * range_m)
    if not 0 <= forward_depth <= range_m + tolerance:
        return ('depth_m', 'OUT_OF_RANGE')
    return None


def raw_packet_error(packet, config, clock, *, max_image_bytes, max_radar_detections):
    """Validate without rejecting past frames by age or changing their stamps."""
    if not isinstance(clock, SimulationClock) or not clock.valid():
        return 'INVALID_CLOCK'
    error = stamp_error(packet.stamp, clock)
    if error:
        return error
    if packet.sensor_id != config.sensor_id or type(packet.sensor_id) is not str:
        return 'INVALID_SENSOR_ID'
    if packet.config_reference != config.reference or type(packet.config_reference) is not str:
        return 'INVALID_CONFIG_REFERENCE'
    if not finite(packet.arrival_monotonic_s) or packet.arrival_monotonic_s < 0:
        return 'INVALID_ARRIVAL_TIMESTAMP'
    if type(packet) is FrontRgbPacket:
        spec = config.spec
        if (type(packet.width) is not int or type(packet.height) is not int
                or packet.width != spec.width or packet.height != spec.height
                or not finite(packet.horizontal_fov_deg)
                or packet.horizontal_fov_deg != spec.horizontal_fov_deg or packet.encoding != 'BGRA8'):
            return 'INVALID_RGB_METADATA'
        # Exactly one immutable payload or opaque reference, no implicit disk IO.
        if (packet.payload is None) == (packet.image_reference is None):
            return 'INVALID_IMAGE_STORAGE'
        if packet.payload is not None:
            if (type(packet.payload) is not bytes or len(packet.payload) > max_image_bytes
                    or len(packet.payload) != spec.width * spec.height * 4):
                return 'INVALID_IMAGE_PAYLOAD'
        elif not _text(packet.image_reference):
            return 'INVALID_IMAGE_REFERENCE'
    else:
        if type(packet.detections) is not tuple or len(packet.detections) > max_radar_detections:
            return 'INVALID_RADAR_PACKET'
        for point in packet.detections:
            if radar_detection_error(point, config.spec.range_m):
                return 'INVALID_RADAR_DETECTION'
    return None
