"""M2-A plain sensor values: no simulator objects or truth input."""
from dataclasses import dataclass

from .types import EgoState, Source, Stamp, finite


@dataclass(frozen=True)
class GnssMeasurement:
    sensor_id: str
    latitude_deg: float
    longitude_deg: float
    altitude_m: float
    stamp: Stamp


@dataclass(frozen=True)
class ImuMeasurement:
    sensor_id: str
    compass_rad: float
    acceleration_mps2: tuple[float, float, float]
    angular_velocity_rps: tuple[float, float, float]
    stamp: Stamp


@dataclass(frozen=True)
class SimulationClock:
    timestamp_s: float
    frame: int

    def valid(self):
        return (finite(self.timestamp_s) and self.timestamp_s >= 0
                and type(self.frame) is int and self.frame >= 0)


@dataclass(frozen=True)
class MeasurementOrigin:
    sensor_id: str
    stamp: Stamp


@dataclass(frozen=True)
class EgoEstimate:
    """Only READY carries an EgoState. Origins retain original measurement times."""
    status: str
    ego: EgoState | None
    origins: tuple[MeasurementOrigin, ...] = ()


def stamp_error(stamp, clock):
    if not isinstance(stamp, Stamp) or stamp.source is not Source.SENSOR:
        return 'INVALID_SOURCE'
    if stamp.valid is not True:
        return 'INVALID_MEASUREMENT'
    if (type(stamp.frame) is not int or stamp.frame < 0
            or not finite(stamp.timestamp_s) or stamp.timestamp_s < 0):
        return 'INVALID_STAMP'
    if stamp.frame > clock.frame or stamp.timestamp_s > clock.timestamp_s:
        return 'FUTURE_MEASUREMENT'
    return None


def measurement_error(value):
    if not isinstance(value.sensor_id, str) or not value.sensor_id.strip():
        return 'INVALID_SENSOR_ID'
    if isinstance(value, GnssMeasurement):
        if (not all(finite(v) for v in (value.latitude_deg, value.longitude_deg, value.altitude_m))
                or not -90 < value.latitude_deg < 90
                or not -180 <= value.longitude_deg <= 180):
            return 'INVALID_GNSS'
    elif isinstance(value, ImuMeasurement):
        if not finite(value.compass_rad):
            return 'INVALID_IMU'
        for vector in (value.acceleration_mps2, value.angular_velocity_rps):
            if type(vector) is not tuple or len(vector) != 3 or not all(finite(v) for v in vector):
                return 'INVALID_IMU'
    return None
