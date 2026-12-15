"""C1 actuator boundary. Sensor pairs and evaluation GT have separate methods."""
from dataclasses import asdict
import queue
import time

from .m1_adapter import CarlaAdapter
from .m2_shadow_adapter import SensorTap, write_json
from ..localization import SensorEgoProvider, TimingPolicy
from ..sensor_contract import GnssMeasurement, ImuMeasurement, SimulationClock
from ..sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
from ..shadow_profiles import attributes, specification
from ..types import Source, Stamp


class ControlTap(SensorTap):
    """Reuse raw callback logging; never update localization or accept a GT value."""
    def collect(self, clock, tick_start, *, phase_wait=None):
        deadline = time.monotonic() + self.wait_s
        while len(self.pending.get(clock.frame, {})) < 2:
            if phase_wait:phase_wait.check()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            try:
                item=(phase_wait.get(self.queue,deadline,time.monotonic) if phase_wait else self.queue.get(timeout=remaining))
                self._accept(item, clock.frame,
                             clock.timestamp_s, tick_start)
            except queue.Empty:
                break
        while True:
            if phase_wait:phase_wait.check()
            try:
                self._accept(self.queue.get_nowait(), clock.frame, clock.timestamp_s, tick_start)
            except queue.Empty:
                break
        pair = self.pending.pop(clock.frame, {})
        self.pending = {f: p for f, p in self.pending.items() if f > clock.frame}
        g, i = pair.get('gnss'), pair.get('imu')
        self.counts['missing'] += int(g is None) + int(i is None)
        gnss = None if g is None else GnssMeasurement(str(g['sensor_id']), g['latitude'],
            g['longitude'], g['altitude'], Stamp(Source.SENSOR, g['sensor_timestamp_s'], g['sensor_frame'], True))
        imu = None if i is None else ImuMeasurement(str(i['sensor_id']), i['compass'],
            tuple(i['accelerometer']), tuple(i['gyroscope']),
            Stamp(Source.SENSOR, i['sensor_timestamp_s'], i['sensor_frame'], True))
        # Duplicates/late/future callbacks must not be hidden by selecting a good pair.
        violation = any(self.counts.values()) or bool(self.pending)
        if phase_wait:phase_wait.check()
        return gnss, imu, dict(gnss=g, imu=i, collector_violation=violation,
                              collector_counts=dict(self.counts))


class M2ControlAdapter(CarlaAdapter):
    def __init__(self, folder, *, profile='N0', seed=2042):
        if profile not in ('N0', 'N1'):
            raise ValueError('Only N0/N1 closed-loop profiles are supported')
        if type(seed) is not int or not 0 <= seed <= 2147483647:
            raise ValueError('Noise seed must be a non-negative signed 32-bit integer')
        super().__init__()
        self.folder = folder
        self.profile = profile
        self.seed = seed  # Default preserves C2/C3/C4; C5 varies only this input.
        self.tap = None
        self.provider = None

    def prepare(self, config, offset=0, capture=True):
        environment = super().prepare(config, offset, capture)
        geo = MapGeoReference.from_opendrive(self._road_map.to_opendrive(),
                                            map_id=self._road_map.name, projection=PROFILE)
        self.provider = SensorEgoProvider(geo, PlanarMount(), TimingPolicy(.1, .1))
        self.tap = ControlTap(self.folder, self.provider)
        specs = []
        for kind, name in (('gnss', 'sensor.other.gnss'), ('imu', 'sensor.other.imu')):
            bp = self._world.get_blueprint_library().find(name)
            for key, value in attributes(self.profile, kind, self.seed).items():
                if not bp.has_attribute(key):
                    raise ValueError(f'Unsupported sensor attribute: {name}/{key}')
                bp.set_attribute(key, value)
            sensor = self._world.spawn_actor(bp, self._carla.Transform(), attach_to=self._vehicle)
            self._sensors.append(sensor)
            sensor.listen(lambda data, k=kind, sid=sensor.id: self.tap.push(k, sid, data))
            specs.append(dict(kind=kind, type_id=name, sensor_id=sensor.id,
                              attributes=dict(sensor.attributes), mounting='identity'))
        write_json(self.folder/'sensor-settings.json', dict(map=geo.map_id,
            georeference=asdict(geo), sensors=specs, noise_spec=specification(self.profile, self.seed),
            control_origin='SENSOR GNSS+IMU; computed EgoState stamp DERIVED',
            gt_role='independent evaluation and spectator display only'))
        environment['sensor_ids'] = [s.id for s in self._sensors]
        return environment

    def clock(self):
        return SimulationClock(self._snapshot.timestamp.elapsed_seconds, self._snapshot.frame)

    def advance_sensors(self):
        start = time.monotonic()
        self.tick()
        clock = self.clock()
        g, i, raw = self.tap.collect(clock, start)
        return clock, g, i, raw

    def evaluation_snapshot(self):
        # This is the ONLY live vehicle state supplied to the C1 logger/evaluator.
        truth = super().read_ego()
        traffic = self._world.get_actors()
        return truth, self.lane_margin(), dict(
            other_vehicles=[a.id for a in traffic.filter('vehicle.*') if a.id != self._vehicle.id],
            walkers=[a.id for a in traffic.filter('walker.*')],
            relevant_signal=self._vehicle.is_at_traffic_light())

    def read_ego(self):
        raise RuntimeError('C1 control must use sensor pairs, not adapter.read_ego')

    def close(self):
        try:
            return super().close()
        finally:
            if self.tap is not None:
                self.tap.close()
