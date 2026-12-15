"""GNSS/IMU tap around the unchanged M1 GT adapter. Never supplies control state."""
from dataclasses import asdict
import json
import queue
import threading
import time

from .m1_adapter import CarlaAdapter
from ..sensor_contract import GnssMeasurement, ImuMeasurement, SimulationClock
from ..sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
from ..localization import SensorEgoProvider, TimingPolicy
from ..shadow_profiles import attributes, specification


def write_json(path, value):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False), encoding='utf-8')
    tmp.replace(path)


class SensorTap:
    def __init__(self, folder, provider, wait_s=2.):
        folder.mkdir(parents=True, exist_ok=False)
        self.folder, self.provider, self.wait_s = folder, provider, wait_s
        self.queue = queue.Queue()
        self.lock = threading.Lock()
        self.sequence = 0
        self.pending = {}
        self.seen = set()
        self.last_frame = {}
        self.counts = dict(duplicate=0, out_of_order=0, missing=0, callback_error=0)
        self.raw = (folder/'raw-sensors.jsonl').open('w', encoding='utf-8')
        self.rows = (folder/'shadow.jsonl').open('w', encoding='utf-8')
        self.closed = False

    def push(self, kind, sensor_id, data):
        """Callback only converts raw values. SensorData.transform is never read."""
        try:
            record = dict(kind=kind, sensor_id=sensor_id, sensor_frame=data.frame,
                          sensor_timestamp_s=data.timestamp)
            if kind == 'gnss':
                record.update(latitude=data.latitude, longitude=data.longitude, altitude=data.altitude)
            else:
                record.update(compass=data.compass,
                    accelerometer=[getattr(data.accelerometer,k) for k in ('x','y','z')],
                    gyroscope=[getattr(data.gyroscope,k) for k in ('x','y','z')])
        except Exception as exc:
            record = dict(kind=kind, sensor_id=sensor_id, callback_error=f'{type(exc).__name__}: {exc}')
        with self.lock:
            self.sequence += 1
            record.update(arrival_sequence=self.sequence, arrival_monotonic_s=time.monotonic())
            self.queue.put(record)

    def _accept(self, record, current_frame, sim_time, tick_start):
        record.update(collection_frame=current_frame, collection_simulation_time_s=sim_time,
                      arrival_since_tick_request_s=record['arrival_monotonic_s']-tick_start)
        self.raw.write(json.dumps(record, allow_nan=False)+'\n')
        self.raw.flush()
        if 'callback_error' in record:
            self.counts['callback_error'] += 1
            return
        kind, frame = record['kind'], record['sensor_frame']
        key = (kind, frame)
        if key in self.seen:
            self.counts['duplicate'] += 1
            return
        self.seen.add(key)
        if frame < self.last_frame.get(kind, frame):
            self.counts['out_of_order'] += 1
        self.last_frame[kind] = max(frame, self.last_frame.get(kind, frame))
        if current_frame <= frame <= current_frame+10:
            self.pending.setdefault(frame,{})[kind] = record

    def observe(self, clock, truth, tick_start):
        deadline = time.monotonic()+self.wait_s
        while len(self.pending.get(clock.frame, {})) < 2:
            remaining = deadline-time.monotonic()
            if remaining <= 0:
                break
            try:
                self._accept(self.queue.get(timeout=remaining),clock.frame,clock.timestamp_s,tick_start)
            except queue.Empty:
                break
        while True:
            try:self._accept(self.queue.get_nowait(),clock.frame,clock.timestamp_s,tick_start)
            except queue.Empty:break
        pair = self.pending.pop(clock.frame,{})
        self.pending = {f:p for f,p in self.pending.items() if f > clock.frame}
        g, i = pair.get('gnss'), pair.get('imu')
        self.counts['missing'] += int(g is None)+int(i is None)
        from ..types import Stamp, Source
        gnss = None if g is None else GnssMeasurement(str(g['sensor_id']),g['latitude'],g['longitude'],g['altitude'],
                    Stamp(Source.SENSOR,g['sensor_timestamp_s'],g['sensor_frame'],True))
        imu = None if i is None else ImuMeasurement(str(i['sensor_id']),i['compass'],tuple(i['accelerometer']),tuple(i['gyroscope']),
                    Stamp(Source.SENSOR,i['sensor_timestamp_s'],i['sensor_frame'],True))
        # The GT argument is NEVER passed to provider.update or coordinate conversion.
        estimate = self.provider.update(gnss,imu,clock)
        row = dict(simulation_frame=clock.frame, simulation_time_s=clock.timestamp_s,
                   gnss=g, imu=i, localization=asdict(estimate), gt=asdict(truth),
                   processing_done_monotonic_s=time.monotonic())
        self.rows.write(json.dumps(row,allow_nan=False)+'\n')
        self.rows.flush()
        return estimate.status

    def close(self):
        if not self.closed:
            self.raw.close()
            self.rows.close()
            self.closed = True
            write_json(self.folder/'collector.json',dict(counts=self.counts,callback_count=self.sequence,
                       unconsumed_callback_count=self.queue.qsize(),pending_frames=sorted(self.pending)))


class M2ShadowAdapter(CarlaAdapter):
    """Inherits read_ego/read_observations/apply_control unchanged from M1."""
    def __init__(self, folder, *, profile='N0', seed=42):
        super().__init__()
        self.noise_spec = specification(profile,seed)
        self.shadow_folder = folder
        self.tap = None
        self.shadow_errors = []
        self.shadow_sensor_ids = []

    def prepare(self, config, offset=0, capture=False):
        environment = super().prepare(config,offset,capture)
        geo = MapGeoReference.from_opendrive(self._road_map.to_opendrive(),map_id=self._road_map.name,projection=PROFILE)
        # Collection operating limits, not frozen localization performance gates.
        provider = SensorEgoProvider(geo,PlanarMount(),TimingPolicy(.1,.1))
        self.tap = SensorTap(self.shadow_folder,provider)
        specs = []
        for kind, name in (('gnss','sensor.other.gnss'),('imu','sensor.other.imu')):
            bp = self._world.get_blueprint_library().find(name)
            # Every simulation frame; avoid a separate sensor timer phase at spawn.
            attrs = attributes(self.noise_spec['profile'],kind,self.noise_spec['seed'])
            for key,value in attrs.items():
                if not bp.has_attribute(key):raise ValueError(f'Unsupported sensor attribute: {name}/{key}')
                bp.set_attribute(key,value)
            sensor = self._world.spawn_actor(bp,self._carla.Transform(),attach_to=self._vehicle)
            # Register ownership BEFORE listen, including partial prepare failure.
            self._sensors.append(sensor)
            self.shadow_sensor_ids.append(sensor.id)
            sensor.listen(lambda data,k=kind,sid=sensor.id:self.tap.push(k,sid,data))
            specs.append(dict(role='M2-B shadow localization only',kind=kind,type_id=name,
                              sensor_id=sensor.id,attributes=dict(sensor.attributes),
                              mounting=dict(x=0,y=0,z=0,pitch=0,yaw=0,roll=0)))
        write_json(self.shadow_folder/'sensor-settings.json',dict(map=geo.map_id,georeference=asdict(geo),sensors=specs,
                   timing_policy=asdict(provider.timing),callback_wait_s=self.tap.wait_s,
                   control_source='unchanged M1 Ground Truth',noise_spec=self.noise_spec))
        environment['sensor_ids'] = [s.id for s in self._sensors]
        environment['shadow_sensor_ids'] = self.shadow_sensor_ids
        return environment

    def tick(self):
        tick_start = time.monotonic()
        frame = super().tick()
        if self.tap is not None and not self.tap.closed:
            try:
                truth = super().read_ego()
                self.tap.observe(SimulationClock(self._snapshot.timestamp.elapsed_seconds,frame),truth,tick_start)
            except Exception as exc:
                # Shadow errors are recorded, never substituted into the GT controller
                # or used to declare the M1 route finished. Outer M2-B fails afterwards.
                self.shadow_errors.append(dict(frame=frame,type=type(exc).__name__,message=str(exc)))
        return frame

    def close(self):
        try:
            report = super().close()  # Own GNSS/IMU actors are in the base cleanup list.
        finally:
            if self.tap is not None:self.tap.close()
        report['shadow_sensor_ids'] = self.shadow_sensor_ids
        report['shadow_errors'] = self.shadow_errors
        return report
