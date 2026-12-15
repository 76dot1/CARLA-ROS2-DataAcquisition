"""Radar return risk only. No model, CARLA objects, GT, or free-space inference."""
from dataclasses import dataclass
import math

from .m3_raw import FrontSensorConfig, FrontRadarPacket, RadarSpec, SensorMount, raw_packet_error
from .m3_radar_camera import polar_to_local, radar_to_camera
from .sensor_contract import SimulationClock
from .types import EgoState, Point, Source, Stamp, finite
from .lane_change import LaneChangeObservation, SectorObservation, ObservationState as State


REGIONS = ('FRONT', 'SIDE', 'REAR')
GATE_REGIONS = dict(FRONT='TARGET_FRONT', SIDE='SIDE', REAR='TARGET_REAR')
IDENTITY_MOUNT = SensorMount((0., 0., 0.), (0., 0., 0.))


def sensor_configs(document, sensor_ids, parent_id):
    """Bind runtime sensor identity to fixed mounts; no target actor identities."""
    if document['mode'] != 'RISK_ONLY_COLLECTION' or document['clearance_ready'] is not False:
        raise ValueError('Clearance is not implemented')
    if set(sensor_ids) != {x['name'] for x in document['sensors']} or len(set(sensor_ids.values())) != 2:
        raise ValueError('Two unique sensor identities required')
    result = {}
    for row in document['sensors']:
        result[row['name']] = FrontSensorConfig('lane-risk-v1-'+row['name'], str(sensor_ids[row['name']]),
            'sensor.other.radar', str(parent_id),
            SensorMount(tuple(row['translation_m']), tuple(row['rotation_deg'])), 0.,
            RadarSpec(row['horizontal_fov_deg'], row['vertical_fov_deg'], row['range_m'], row['points_per_second']))
        if row['rotation_deg'][0] != 0 or row['rotation_deg'][2] != 0:
            raise ValueError('Initial flat, yaw-only mounting')
    return result


def in_frustum(ego_local_carla, config):
    """Nominal angular/range test only. Does not test occlusion or sampling."""
    x, y, z = radar_to_camera(ego_local_carla, IDENTITY_MOUNT, config.mounting)
    return (0 < x <= config.spec.range_m and abs(math.atan2(y, x)) <= math.radians(config.spec.horizontal_fov_deg/2)
            and abs(math.atan2(z, math.hypot(x, y))) <= math.radians(config.spec.vertical_fov_deg/2))


def body_occluded(ego_local_carla, config, plan):
    """Conservative segment vs approved local body box; other occlusion unknown."""
    corners = [(x, -y, z) for x, y, z in plan.body_corners]
    start = config.mounting.translation_m
    low, high = 0., 1.
    for axis in range(3):
        minimum = min(p[axis] for p in corners); maximum = max(p[axis] for p in corners)
        delta = ego_local_carla[axis]-start[axis]
        if abs(delta) < 1e-12:
            if not minimum <= start[axis] <= maximum: return False
        else:
            a, b = sorted(((minimum-start[axis])/delta, (maximum-start[axis])/delta))
            low, high = max(low, a), min(high, b)
            if low > high: return False
    return low <= high


@dataclass(frozen=True)
class ReturnEvidence:
    sensor_id: str
    stamp: Stamp
    return_index: int  # A sample index, NEVER a tracked actor identity.
    position_project: Point
    relative_road_s_m: float
    road_t_m: float
    region: str
    lane_relation: str
    point_gap_m: float | None
    radial_velocity_mps: float
    longitudinal_relative_speed_mps: float | None = None
    ttc_s: float | None = None
    point_track_rate_mps: float | None = None
    point_closing_time_proxy_s: float | None = None
    uncertainty: tuple = ('RETURN_NOT_OBJECT', 'RADIAL_NOT_LONGITUDINAL', 'VEHICLE_EXTENT_IDENTITY_UNKNOWN')


@dataclass(frozen=True)
class PacketEvidence:
    sensor_id: str
    config_reference: str
    stamp: Stamp | None
    ego_stamp: Stamp | None
    mount: SensorMount
    sensor_position_project: Point | None
    sensor_yaw_project_rad: float | None
    age_s: float | None
    status: str
    reasons: tuple
    raw_packet: FrontRadarPacket | None
    returns: tuple[ReturnEvidence, ...] = ()


@dataclass(frozen=True)
class RegionEvidence:
    region: str
    status: str
    sensor_ids: tuple
    coverage_complete: bool
    occlusion: str
    data_complete: bool
    reasons: tuple
    returns: tuple[ReturnEvidence, ...]


@dataclass(frozen=True)
class SensorRiskReport:
    stamp: Stamp
    target_key: tuple
    packets: tuple[PacketEvidence, ...]
    regions: tuple[RegionEvidence, ...]
    gate: LaneChangeObservation
    clearance_ready: bool = False


class LaneRiskProducer:
    """Current-frame sensor pose projection; no ambiguous object tracking promoted.

    Three single-return frames may yield a POINT motion diagnostic. It is never
    a validated vehicle velocity/TTC and does not affect RISK or clearance.
    """
    def __init__(self, plan, configs, policy):
        self.plan, self.configs, self.policy = plan, dict(configs), policy
        self._points = {}  # Bounded to one three-sample history per sensor.

    def _packet(self, config, packet, ego, clock, error):
        stamp = packet.stamp if isinstance(packet, FrontRadarPacket) else None
        age = clock.timestamp_s-stamp.timestamp_s if stamp and finite(stamp.timestamp_s) else None
        def result(status, reasons, returns=(), position=None, yaw=None):
            return PacketEvidence(config.sensor_id, config.reference, stamp, ego.stamp if ego else None,
                                  config.mounting, position, yaw, age, status, tuple(reasons), packet, tuple(returns))
        if error:
            self._points.pop(config.sensor_id, None)
            return result('INVALID', (error,))
        if packet is None:
            self._points.pop(config.sensor_id, None)
            return result('UNKNOWN', ('MISSING_PACKET',))
        if type(packet) is not FrontRadarPacket:
            return result('INVALID', ('INVALID_PACKET_TYPE',))
        problem = raw_packet_error(packet, config, clock, max_image_bytes=1,
                                   max_radar_detections=self.policy['max_detections'])
        if problem:
            self._points.pop(config.sensor_id, None)
            return result('INVALID', (problem,))
        if age > self.policy['max_age_s']+1e-9:
            self._points.pop(config.sensor_id, None)
            return result('STALE', ('AGE_EXCEEDED',))
        if packet.stamp.frame != clock.frame:
            self._points.pop(config.sensor_id, None)
            return result('UNKNOWN', ('MISSING_CURRENT_FRAME',))
        if (type(ego) is not EgoState or ego.stamp.source not in (Source.SENSOR, Source.DERIVED)
                or not ego.stamp.fresh(clock.timestamp_s, self.policy['max_age_s'], clock.frame)
                or ego.stamp.frame != packet.stamp.frame
                or abs(ego.stamp.timestamp_s-packet.stamp.timestamp_s) > 1e-6
                or not ego.position.valid() or not finite(ego.yaw_rad)
                or not finite(ego.speed_mps) or ego.speed_mps < 0):
            self._points.pop(config.sensor_id, None)
            return result('INVALID', ('EGO_SENSOR_PAIR_MISMATCH',))
        c, sn = math.cos(ego.yaw_rad), math.sin(ego.yaw_rad)
        def to_project(local):
            x, y, z = local; y = -y  # CARLA local y-right -> project local y-left.
            return Point(ego.position.x_m+c*x-sn*y, ego.position.y_m+sn*x+c*y, ego.position.z_m+z)
        sensor_position = to_project(config.mounting.translation_m)
        sensor_yaw = ego.yaw_rad-math.radians(config.mounting.rotation_deg[1])
        ego_s, _ = self.plan.coordinates(ego.position)
        heading = ego.yaw_rad-self.plan.pair['geometry']['hdg']
        longitudinal_body = [x*math.cos(heading)-y*math.sin(heading) for x,y,_ in self.plan.body_corners]
        front, rear = max(longitudinal_body), min(longitudinal_body)
        lo, hi = self.plan.pair['to_bounds']; band = self.policy['lane_boundary_ambiguity_m']
        returns = []
        for index, detection in enumerate(packet.detections):
            if (abs(detection.azimuth_rad) > math.radians(config.spec.horizontal_fov_deg/2)+1e-6
                    or abs(detection.altitude_rad) > math.radians(config.spec.vertical_fov_deg/2)+1e-6):
                self._points.pop(config.sensor_id, None)
                return result('INVALID', ('DETECTION_OUTSIDE_FOV',))
            local = radar_to_camera(polar_to_local(detection), config.mounting, IDENTITY_MOUNT)
            point = to_project(local); s, t = self.plan.coordinates(point); ds = s-ego_s
            region = 'FRONT' if ds > front else 'REAR' if ds < rear else 'SIDE'
            if body_occluded(local, config, self.plan):
                relation = 'SELF_BODY_OCCLUDED'
            elif not self.policy['return_height_above_ego_m'][0] <= local[2] <= self.policy['return_height_above_ego_m'][1]:
                relation = 'HEIGHT_UNRESOLVED'
            elif abs(ds) > self.policy['region_extent_m']:
                relation = 'OUTSIDE_REGION'
            elif lo+band <= t <= hi-band:
                relation = 'TARGET_RETURN'
            elif lo-band <= t <= hi+band:
                relation = 'BOUNDARY_AMBIGUOUS'
            else:
                relation = 'OTHER_LANE_RETURN'
            gap = ds-front if region == 'FRONT' else rear-ds if region == 'REAR' else 0.
            returns.append(ReturnEvidence(config.sensor_id, stamp, index, point, ds, t, region,
                                          relation, gap, detection.velocity_mps))
        # Optional diagnostic: uniquely isolated return, three consecutive frames,
        # same region and stable lateral coordinate. Not object identity assurance.
        from dataclasses import replace
        history = self._points.get(config.sensor_id, [])
        eligible = len(returns) == 1 and returns[0].lane_relation == 'TARGET_RETURN'
        if eligible:
            r = returns[0]
            if (history and (stamp.frame != history[-1][0]+1
                    or not .001 <= stamp.timestamp_s-history[-1][1] <= .1
                    or r.region != history[-1][4] or abs(r.road_t_m-history[-1][3]) > .2)):
                history = []
            history = (history+[(stamp.frame, stamp.timestamp_s, r.relative_road_s_m, r.road_t_m, r.region)])[-3:]
            if len(history) == 3:
                rate = (history[-1][2]-history[0][2])/(history[-1][1]-history[0][1])
                closing = rate if r.region == 'REAR' else -rate if r.region == 'FRONT' else None
                proxy = r.point_gap_m/closing if closing is not None and closing > .1 else None
                returns[0] = replace(r, point_track_rate_mps=rate, point_closing_time_proxy_s=proxy,
                                     uncertainty=r.uncertainty+('POINT_ASSOCIATION_UNVERIFIED',))
            self._points[config.sensor_id] = history
        else:
            self._points.pop(config.sensor_id, None)
        return result('VALID', ('OCCLUSION_UNRESOLVED', 'NO_FREE_SPACE_PROOF'), returns, sensor_position, sensor_yaw)

    def produce(self, packets, ego, clock, errors=None):
        if not isinstance(clock, SimulationClock) or not clock.valid():
            raise ValueError('Invalid simulation clock')
        errors = errors or {}
        evidence = tuple(self._packet(config, packets.get(config.sensor_id), ego, clock,
                                     errors.get(config.sensor_id)) for config in self.configs.values())
        stamp = Stamp(Source.DERIVED, clock.timestamp_s, clock.frame, True)
        regions, gate = [], []
        for region in REGIONS:
            hits = tuple(r for p in evidence if p.status == 'VALID' for r in p.returns if r.region == region)
            risk = any(r.lane_relation == 'TARGET_RETURN' for r in hits)
            # Preserve positive risk even if a different sensor is missing; detailed
            # packet errors are retained. All outcomes still block the maneuver.
            state = 'RISK' if risk else 'INVALID' if any(p.status == 'INVALID' for p in evidence) else (
                'STALE' if any(p.status == 'STALE' for p in evidence) else 'UNKNOWN')
            reasons = ('TARGET_LANE_REFLECTOR_NOT_CLASSIFIED',) if risk else ('NO_VALIDATED_FREE_SPACE',)
            reasons += tuple(sorted({reason for p in evidence for reason in p.reasons}))
            regions.append(RegionEvidence(region, state, tuple(p.sensor_id for p in evidence), False,
                'UNRESOLVED', all(p.status == 'VALID' for p in evidence), reasons, hits))
            mapped = {'RISK': State.OCCUPIED, 'INVALID': State.INVALID, 'STALE': State.STALE, 'UNKNOWN': State.UNKNOWN}[state]
            gate.append(SectorObservation(GATE_REGIONS[region], mapped, stamp, False, 0., 'lane_radar_risk_v1'))
        observation = LaneChangeObservation(self.plan.target_key, tuple(gate), 'SENSOR_RISK_ONLY')
        return SensorRiskReport(stamp, self.plan.target_key, evidence, tuple(regions), observation)
