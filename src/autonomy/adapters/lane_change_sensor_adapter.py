"""Stationary risk-collection adapter. Live methods require a separately approved run.

CARLA objects remain here. Offline tests bind duck-typed sensor measurements to
the identical extraction/collection/producer/coordinator boundary, without RPC.
"""
from dataclasses import asdict
from collections import deque
import json
from pathlib import Path
import threading
import time

from .m2_control_adapter import M2ControlAdapter
from .m2_shadow_adapter import write_json
from ..lane_change import LaneChangeCoordinator
from ..lane_change_route import extract_pair
from ..lane_change_sensors import LaneRiskProducer, sensor_configs
from ..m3_sensor_bridge import FrontCallbackBridge, extract_packet, BridgeError, diagnostic_value
from ..m3_tick_pacing import TickPacer
from ..types import RouteProgress, Signal, Source, Stamp, TrafficSignalObservation, WorldState


class RadarCollector:
    """Bounded immutable extraction, identity binding, duplicate/overflow latching.

    No callback RPC, inference or disk IO. Old packets remain identifiable as
    old; they are never relabeled with the consumer's frame/time.
    """
    def __init__(self, configs, max_detections):
        self.configs = {cfg.sensor_id: cfg for cfg in configs.values()}
        self.max_detections = max_detections
        self.lock = threading.Lock()
        self.pending = {}
        self.latest = {}
        self.high = {}
        self.errors = {}
        self.diagnostics = deque(maxlen=16)
        self.closed = False

    def receive(self, kind, measurement, *, sensor_id, config_reference):
        with self.lock:
            if self.closed:
                return 'SEALED'
            config = self.configs.get(sensor_id)
            if config is None:
                for identity in self.configs: self.errors[identity] = 'UNBOUND_SENSOR'
                return 'INVALID'
            try:
                if kind != 'radar' or config.reference != config_reference:
                    raise BridgeError('CONFIG_BINDING_MISMATCH')
                packet = extract_packet(kind, measurement, config, time.monotonic_ns(),
                                        max_image_bytes=1, max_detections=self.max_detections)
                if len(packet.detections) != len(measurement):
                    raise BridgeError('RADAR_LENGTH_MISMATCH')
                if packet.stamp.frame <= self.high.get(sensor_id, -1):
                    raise BridgeError('DUPLICATE_OR_REGRESSED_FRAME')
                if len(self.pending) >= 16:
                    raise BridgeError('RADAR_QUEUE_OVERFLOW')
                self.pending[(sensor_id, packet.stamp.frame)] = packet
                self.high[sensor_id] = packet.stamp.frame
                return 'ACCEPTED'
            except BridgeError as exc:
                self.errors[sensor_id] = str(exc)
                self.diagnostics.append(dict(sensor_id=sensor_id, reason=str(exc),
                    original_frame=diagnostic_value(getattr(measurement, 'frame', None)),
                    original_timestamp_s=diagnostic_value(getattr(measurement, 'timestamp', None))))
                return 'INVALID'

    def take(self, clock):
        with self.lock:
            for (identity, frame), packet in tuple(self.pending.items()):
                if frame <= clock.frame:
                    old = self.latest.get(identity)
                    if old is None or frame > old.stamp.frame:
                        self.latest[identity] = packet
                    del self.pending[(identity, frame)]
                else:
                    self.errors[identity] = 'FUTURE_CALLBACK'
            return dict(self.latest), dict(self.errors)

    def seal(self):
        with self.lock:
            self.closed = True
            return dict(errors=dict(self.errors), pending=len(self.pending), high=dict(self.high),
                        diagnostics=list(self.diagnostics))

    def diagnostic_snapshot(self):
        with self.lock:
            return list(self.diagnostics)


class LaneChangeSensorAdapter(M2ControlAdapter):
    """Risk-only path; inherited owner cleanup/localization and full-brake collection."""
    def __init__(self, folder, plan, sensor_policy):
        super().__init__(Path(folder)/'localization', profile='N0', seed=2042)
        self.output = Path(folder)
        self.plan, self.sensor_policy = plan, sensor_policy
        self.coordinator = LaneChangeCoordinator(plan)  # NEVER synthetic mode.
        self.collector = self.producer = None
        self.configs = {}
        self.pacer = TickPacer()
        self._observation_stream = None
        self._rows = 0

    def bind_observation_sensors(self, identities, parent_id):
        if self.collector is not None:
            raise RuntimeError('Sensor binding already sealed')
        self.configs = sensor_configs(self.sensor_policy, identities, parent_id)
        self.collector = RadarCollector(self.configs, self.sensor_policy['max_detections'])
        self.producer = LaneRiskProducer(self.plan, self.configs, self.sensor_policy)
        return {name: FrontCallbackBridge(self.collector, 'radar', cfg) for name, cfg in self.configs.items()}

    def observe_and_decide(self, world, clock):
        if self.collector is None:
            raise RuntimeError('Sensors not bound')
        if world.stamp.frame != clock.frame or world.stamp.timestamp_s != clock.timestamp_s:
            raise ValueError('World/consumer clock mismatch')
        packets, errors = self.collector.take(clock)
        report = self.producer.produce(packets, world.ego, clock, errors)
        decision = self.coordinator.step(world, report.gate)
        if decision.command.throttle != 0 or decision.command.brake != 1:
            raise RuntimeError('Risk-only path attempted movement')
        return report, decision

    def _request_tick(self):
        frame, _ = self.pacer.request(lambda: self._world.tick(10))
        return frame

    def validate_prepared_route(self, road_map, points, location_factory, stops):
        pair = extract_pair(road_map.to_opendrive().encode('utf-8'), 40, -3, -4)
        if {k:v for k,v in pair.items() if k != 'xodr_sha256'} != {
                k:v for k,v in self.plan.pair.items() if k != 'xodr_sha256'}:
            raise RuntimeError('LIVE_STATIC_LANE_PAIR_MISMATCH')
        return super().validate_prepared_route(road_map, points, location_factory, stops)

    def prepare(self, config, offset=0, capture=False):
        """Future approved STATIONARY collection only; never called by offline tests."""
        if (config.get('mode') != 'LANE_SENSOR_COLLECTION_ONLY' or config.get('map') != 'Town06'
                or config.get('dt') != .05 or config.get('blueprint') != 'vehicle.lincoln.mkz_2020'
                or offset != 0 or capture):
            raise ValueError('Explicit stationary collection config required')
        expected, _, _ = self.plan.pose(60., source_lane=True)
        first = config['route'][0]
        if abs(first['x_m']-expected.x_m)+abs(first['y_m']-expected.y_m) > 1e-6:
            raise ValueError('Initial approved stationary pose must be road40/lane-3/s60')
        self.output.mkdir(parents=True, exist_ok=False)
        environment = super().prepare(config, offset, False)
        self.emergency_brake()
        actual = sorted((p.x, -p.y, p.z) for p in self._vehicle.bounding_box.get_local_vertices())
        approved = sorted(self.plan.body_corners)
        if any(abs(a-b) > .01 for p, q in zip(actual, approved) for a, b in zip(p, q)) or len(actual) != 8:
            raise RuntimeError('BODY_READBACK_MISMATCH')
        # Static physical mounting is based on verified body dimensions, not GT motion.
        identities, actors = {}, {}
        for row in self.sensor_policy['sensors']:
            bp = self._world.get_blueprint_library().find('sensor.other.radar')
            attrs = dict(horizontal_fov=row['horizontal_fov_deg'], vertical_fov=row['vertical_fov_deg'],
                         range=row['range_m'], points_per_second=row['points_per_second'], sensor_tick=0)
            for key, value in attrs.items():
                if not bp.has_attribute(key): raise RuntimeError('UNSUPPORTED_SENSOR_ATTRIBUTE '+key)
                bp.set_attribute(key, str(value))
            x, y, z = row['translation_m']; pitch, yaw, roll = row['rotation_deg']; c = self._carla
            actor = self._world.spawn_actor(bp, c.Transform(c.Location(x=x, y=y, z=z),
                c.Rotation(pitch=pitch, yaw=yaw, roll=roll)), attach_to=self._vehicle)
            self._sensors.append(actor); identities[row['name']] = str(actor.id); actors[row['name']] = actor
            if any(abs(float(actor.attributes[k])-v) > 1e-6 for k, v in attrs.items()):
                raise RuntimeError('SENSOR_ATTRIBUTE_READBACK')
        callbacks = self.bind_observation_sensors(identities, str(self._vehicle.id))
        for name, actor in actors.items(): actor.listen(callbacks[name])
        write_json(self.output/'lane-sensor-config.json', dict(configs={k:asdict(v) for k,v in self.configs.items()},
                    mode='RISK_ONLY_COLLECTION', actual_clearance_ready=False))
        self._observation_stream = (self.output/'lane-risk-observations.jsonl').open('x', encoding='utf-8')
        environment['sensor_ids'] = [actor.id for actor in self._sensors]
        return environment

    def apply_control(self, command):
        if command.throttle != 0 or command.brake != 1:
            raise RuntimeError('Stationary sensor collection cannot drive')
        return super().apply_control(command)

    def sample_collection(self):
        """One inherited tick, paired sensor ego, radar reports; no GT fallback."""
        clock, gnss, imu, raw = self.advance_sensors()
        self.emergency_brake()
        if raw['collector_violation'] or self.events():
            raise RuntimeError('SENSOR_OR_COLLISION_VIOLATION')
        estimate = self.provider.update(gnss, imu, clock)
        # Preserve raw Radar even during localization initialization.
        deadline = time.monotonic()+.1
        while True:
            packets, errors = self.collector.take(clock)
            if errors or all(sid in packets and packets[sid].stamp.frame == clock.frame
                             for sid in self.collector.configs) or time.monotonic() >= deadline:
                break
            time.sleep(.002)
        if estimate.ego is None:
            row = dict(phase='INITIALIZING_OR_INVALID_EGO', estimate=asdict(estimate), frame=clock.frame)
        else:
            if estimate.ego.speed_mps > .2:
                raise RuntimeError('STATIONARY_EGO_MOVED')
            stamp = Stamp(Source.DERIVED, clock.timestamp_s, clock.frame, True)
            world = WorldState(estimate.ego, None, TrafficSignalObservation(False, Signal.UNKNOWN, None, stamp),
                               RouteProgress(self.plan.pose(65., source_lane=True)[0], 0., False, stamp), stamp)
            report, decision = self.observe_and_decide(world, clock)
            self.apply_control(decision.command)
            row = dict(report=asdict(report), decision=asdict(decision), estimate=asdict(estimate),
                       collector_diagnostics=self.collector.diagnostic_snapshot())
        row.update(clock=asdict(clock), raw_radar={k:asdict(v) for k,v in packets.items()},
                   radar_errors=errors)
        self._rows += 1
        if self._rows > 600: raise RuntimeError('Stationary collection budget exceeded')
        if self._observation_stream:
            self._observation_stream.write(json.dumps(row, allow_nan=False)+'\n'); self._observation_stream.flush()
        return row

    def close(self):
        collection = self.collector.seal() if self.collector else None
        try:
            report = super().close()  # Owned sensors/ego, settings/weather/view restoration.
        finally:
            if self._observation_stream: self._observation_stream.close()
        report['lane_collection'] = collection
        if collection and collection['errors']:
            report['ok'] = False
        return report
