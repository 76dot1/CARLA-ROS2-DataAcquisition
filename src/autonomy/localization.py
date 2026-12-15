"""M2-A strict paired GNSS/IMU baseline. No CARLA, GT, Behavior or control calls."""
from dataclasses import dataclass
import math

from .sensor_contract import (GnssMeasurement, ImuMeasurement, SimulationClock,
                              MeasurementOrigin, EgoEstimate, stamp_error, measurement_error)
from .sensor_coordinates import MapGeoReference, PlanarMount, compass_to_yaw
from .types import EgoState, Stamp, Source, finite


@dataclass(frozen=True)
class TimingPolicy:
    """Required operational limits; no production/performance defaults are chosen."""
    max_age_s: float
    max_pair_interval_s: float

    def __post_init__(self):
        if not all(finite(v) and v > 0 for v in vars(self).values()):
            raise ValueError('Positive finite timing policy required')


class SensorEgoProvider:
    def __init__(self, georeference: MapGeoReference, mounting: PlanarMount, timing: TimingPolicy):
        if not isinstance(georeference, MapGeoReference) or not isinstance(mounting, PlanarMount) or not isinstance(timing, TimingPolicy):
            raise TypeError('Static sensor configuration required')
        self.georeference, self.mounting, self.timing = georeference, mounting, timing
        self._previous = None
        self._last_stamp = None
        self._sensor_ids = None
        self._clock = None

    def _reject(self, status, origins=()):
        # Reinitialise the speed baseline; retain high-water mark to reject replay.
        self._previous = None
        return EgoEstimate(status, None, origins)

    def update(self, gnss: GnssMeasurement | None, imu: ImuMeasurement | None,
               clock: SimulationClock) -> EgoEstimate:
        if not isinstance(clock, SimulationClock) or not clock.valid():
            return self._reject('INVALID_CLOCK')
        if self._clock and (clock.frame < self._clock.frame or clock.timestamp_s < self._clock.timestamp_s):
            return self._reject('CLOCK_REGRESSION')
        self._clock = clock
        if gnss is None or imu is None:
            return self._reject('MISSING_MEASUREMENT')
        if type(gnss) is not GnssMeasurement or type(imu) is not ImuMeasurement:
            return self._reject('INVALID_MEASUREMENT_TYPE')
        origins = (MeasurementOrigin(gnss.sensor_id, gnss.stamp), MeasurementOrigin(imu.sensor_id, imu.stamp))
        for measurement in (gnss, imu):
            error = stamp_error(measurement.stamp, clock) or measurement_error(measurement)
            if error:
                return self._reject(error, origins)
            if clock.timestamp_s - measurement.stamp.timestamp_s > self.timing.max_age_s:
                return self._reject('STALE_MEASUREMENT', origins)
        ids = (gnss.sensor_id, imu.sensor_id)
        if self._sensor_ids is not None and ids != self._sensor_ids:
            return self._reject('SENSOR_ID_CHANGED', origins)
        stamp = gnss.stamp
        if stamp.frame != imu.stamp.frame or stamp.timestamp_s != imu.stamp.timestamp_s:
            return self._reject('PAIR_MISMATCH', origins)
        if self._last_stamp:
            if stamp.frame == self._last_stamp.frame:
                return self._reject('DUPLICATE_FRAME', origins)
            if stamp.frame < self._last_stamp.frame or stamp.timestamp_s <= self._last_stamp.timestamp_s:
                return self._reject('OUT_OF_ORDER', origins)
        # No prediction/relabeling: this baseline only emits the current control frame.
        if stamp.frame != clock.frame:
            return self._reject('FRAME_LAG', origins)
        try:
            yaw = compass_to_yaw(imu.compass_rad, self.mounting.imu_yaw_rad)
            antenna = self.georeference.to_project(gnss.latitude_deg, gnss.longitude_deg, gnss.altitude_m)
            position = self.mounting.vehicle_position(antenna, yaw)
        except (ValueError, OverflowError):
            return self._reject('COORDINATE_ERROR', origins)
        if not position.valid():
            return self._reject('COORDINATE_ERROR', origins)
        previous = self._previous
        self._last_stamp, self._sensor_ids = stamp, ids
        self._previous = (position, stamp, origins)
        if previous is None:
            return EgoEstimate('INITIALIZING', None, origins)
        old_position, old_stamp, old_origins = previous
        dt = stamp.timestamp_s - old_stamp.timestamp_s
        if stamp.frame != old_stamp.frame + 1 or dt > self.timing.max_pair_interval_s:
            return self._reject('PAIR_GAP', origins)
        # M2-C0: horizontal reference-point displacement on the limited level route.
        # Altitude stays in position; vertical noise must not inflate driving speed.
        speed = math.hypot(position.x_m-old_position.x_m,
                           position.y_m-old_position.y_m) / dt
        if not finite(speed):
            return self._reject('INVALID_SPEED', origins)
        ego = EgoState(position, speed, yaw, Stamp(Source.DERIVED, stamp.timestamp_s, stamp.frame, True))
        return EgoEstimate('READY', ego, old_origins + origins)
