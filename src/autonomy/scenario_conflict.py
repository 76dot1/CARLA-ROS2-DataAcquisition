"""Opt-in sensor surface evidence and remote stop constraint; no clearance authority.

The rectangle is fixed test geometry, never an actor-state observation. Radar
support remains a surface measurement, with unknown identity/size/velocity.
"""
from dataclasses import dataclass, asdict, replace
import hashlib
import json
from pathlib import Path

from .crossing_yield import ConflictZone
from .sensor_contract import MeasurementOrigin
from .types import Stamp, Source

PROFILE = 'conflict_stop_diagnostic_v1'
SCOPE = 'CONFLICT_STOP_DIAGNOSTIC'
CONFIG_PATH = 'config/scenarios/m4_conflict_stop_diagnostic.json'
SCHEMA = 'autonomy.scenario.conflict.v2'


def core_files(profile=None):
    base=('config/scenarios/m4_town02_stationary_lead.json','config/m1_route.json')
    if profile=='moving_crossing_stop_v1':return (*base,CONFIG_PATH,'config/scenarios/m4_moving_crossing.json')
    return (*base,CONFIG_PATH) if profile==PROFILE else base


def load_config(root):
    raw = (Path(root)/CONFIG_PATH).read_bytes()
    data = json.loads(raw)
    if (set(data) != {'profile','coordinates','zone','max_age_s','geometry_source'}
            or data['profile'] != PROFILE or data['coordinates'] != 'project_world_xy_m'
            or data['max_age_s'] != .1 or data['geometry_source'] !=
                'STATIC_SCENARIO_ROUTE_DESIGN_NOT_ACTOR_OBSERVATION'):
        raise ValueError('CONFLICT_CONFIG_CONTRACT')
    zone = ConflictZone(**data['zone'])
    if not zone.valid() or zone.coordinates != data['coordinates']:
        raise ValueError('CONFLICT_ZONE_CONTRACT')
    return dict(data, sha256=hashlib.sha256(raw).hexdigest())


@dataclass(frozen=True)
class SurfaceObject:
    measurement_id: str
    raw_detection_index: int
    raw_class_id: int
    raw_label: str
    confidence: float
    bbox_xyxy_px: tuple[float, ...]
    radar_indices: tuple[int, ...]
    world_surface_points_m: tuple[tuple[float, ...], ...]
    raw_radial_velocity_mps: tuple[float, ...]
    inside_point_indices: tuple[int, ...]
    tracking_id: None = None
    cartesian_velocity_mps: None = None
    object_extent_m: None = None
    position_uncertainty_m: None = None
    exit_confirmed: bool = False


@dataclass(frozen=True)
class FeatureEvidence:
    feature: str
    status: str
    reason: str
    stamp: Stamp
    origins: tuple[MeasurementOrigin, ...]
    objects: tuple[SurfaceObject, ...]
    coverage: str = 'UNKNOWN'
    occlusion: str = 'UNKNOWN'
    exit_status: str = 'NOT_PROVEN'
    free_space_source: None = None


@dataclass(frozen=True)
class ConflictPacket:
    run_id: str
    session_id: str
    world_id: int
    ego_id: int
    config_sha256: str
    zone: ConflictZone
    evidence: tuple[FeatureEvidence, ...]
    rgb_sha256: str
    actual_ready: bool = False


def make_packet(binding, config, evidences, rgb_sha256):
    fields = SurfaceObject.__dataclass_fields__
    rows = tuple(FeatureEvidence(name, e.status, e.reason, e.observation.stamp,
        e.origins, tuple(SurfaceObject(**{k: o[k] for k in fields}) for o in e.objects))
        for name, e in sorted(evidences.items()))
    return ConflictPacket(binding.run_id, binding.session_id, binding.world_id,
        binding.ego_id, config['sha256'], ConflictZone(**config['zone']), rows, rgb_sha256)


def validate_packet(packet, binding, clock, *, config=None):
    """Typed conversion is performed by the codec first. Stale is a stop input.

    Future, mixed-frame or forged bindings are errors; absent/old information is
    never clearance. Bounds prevent unbounded detector/radar payloads.
    """
    if type(packet) is not ConflictPacket or packet.actual_ready is not False:
        raise ValueError('CONFLICT_FEATURE_REQUIRED')
    if (packet.run_id, packet.session_id, packet.world_id, packet.ego_id) != (
            binding.run_id, binding.session_id, binding.world_id, binding.ego_id):
        raise ValueError('CONFLICT_BINDING')
    for digest in (packet.config_sha256, packet.rgb_sha256):
        if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
            raise ValueError('CONFLICT_HASH')
    if not packet.zone.valid() or packet.zone.coordinates != 'project_world_xy_m':
        raise ValueError('CONFLICT_COORDINATES')
    if config is not None and (packet.config_sha256 != config['sha256'] or
            asdict(packet.zone) != config['zone']):
        raise ValueError('CONFLICT_CONFIG_BINDING')
    if tuple(e.feature for e in packet.evidence) != ('crossing','pedestrian'):
        raise ValueError('CONFLICT_FEATURE_SET')
    stamps = []
    total_points = 0
    for e in packet.evidence:
        if (e.status not in ('RISK','UNKNOWN','STALE','INVALID') or not 0 < len(e.reason) <= 128
                or e.coverage != 'UNKNOWN' or e.occlusion != 'UNKNOWN'
                or e.exit_status != 'NOT_PROVEN' or e.free_space_source is not None):
            raise ValueError('CONFLICT_UNCERTAINTY_CONTRACT')
        s = e.stamp
        if (s.source is not Source.SENSOR or s.frame < 0 or s.timestamp_s < 0
                or s.frame > clock.frame or s.timestamp_s > clock.timestamp_s):
            raise ValueError('CONFLICT_TIME_OR_SOURCE')
        stamps.append((s.frame,s.timestamp_s))
        if e.status in ('RISK','UNKNOWN') and not s.valid:
            raise ValueError('CONFLICT_VALIDITY')
        if e.status == 'INVALID':
            raise ValueError('INVALID_CONFLICT_SENSOR_INPUT:'+e.reason)
        if len(e.origins) != 6 or len({o.sensor_id for o in e.origins}) != 4:
            raise ValueError('CONFLICT_RGB_RADAR_ORIGINS')
        if tuple(o.sensor_id for o in e.origins[2:4])!=tuple(o.sensor_id for o in e.origins[4:]):
            raise ValueError('CONFLICT_EGO_ORIGINS')
        for i,o in enumerate(e.origins):
            prior=i in (2,3)
            if (not o.sensor_id or len(o.sensor_id)>128 or o.stamp.source is not Source.SENSOR
                    or not o.stamp.valid or o.stamp.frame!=s.frame-int(prior)
                    or abs(o.stamp.timestamp_s-(s.timestamp_s-(.05 if prior else 0.)))>1e-7):
                raise ValueError('CONFLICT_MIXED_ORIGIN')
        if len(e.objects)>32:
            raise ValueError('CONFLICT_OBJECT_BOUND')
        ids=set()
        for o in e.objects:
            labels = ('car','motorcycle','bus','truck') if e.feature=='crossing' else ('person',)
            if (o.raw_label not in labels or not .1<=o.confidence<=1 or o.raw_class_id<0
                    or o.raw_detection_index<0 or o.measurement_id in ids
                    or o.measurement_id != f'{e.origins[0].sensor_id}/{s.frame}/{o.raw_detection_index}'
                    or o.tracking_id is not None or o.cartesian_velocity_mps is not None
                    or o.object_extent_m is not None or o.position_uncertainty_m is not None
                    or o.exit_confirmed is not False):
                raise ValueError('CONFLICT_OBJECT_ID_OR_UNSUPPORTED_CLAIM')
            ids.add(o.measurement_id)
            b=o.bbox_xyxy_px
            if len(b)!=4 or not 0<=b[0]<b[2]<=1280 or not 0<=b[1]<b[3]<=720:
                raise ValueError('CONFLICT_BBOX')
            n=len(o.radar_indices);total_points+=n
            if (not 0<=n<=256 or len(set(o.radar_indices))!=n
                    or any(not 0<=i<256 for i in o.radar_indices)
                    or len(o.world_surface_points_m)!=n or len(o.raw_radial_velocity_mps)!=n
                    or any(len(p)!=3 or any(abs(v)>100000 for v in p) for p in o.world_surface_points_m)):
                raise ValueError('CONFLICT_SURFACE_BOUND')
            z=packet.zone
            inside=tuple(i for i,p in enumerate(o.world_surface_points_m)
                if z.x_min<=p[0]<=z.x_max and z.y_min<=p[1]<=z.y_max)
            if o.inside_point_indices != inside:
                raise ValueError('CONFLICT_GEOMETRY_MISMATCH')
        if (e.status=='RISK') != any(o.inside_point_indices for o in e.objects):
            raise ValueError('CONFLICT_RISK_SUPPORT')
    if len(set(stamps))!=1 or total_points>256:
        raise ValueError('CONFLICT_FRAME_OR_TOTAL_BOUND')
    return packet


def load_profile_config(root, profile):
    if profile not in (PROFILE,'moving_crossing_stop_v1'):return None
    config=load_config(root)
    if profile=='moving_crossing_stop_v1':config['continuity_enabled']=True
    return config


class ConflictStopConstraint:
    """One remote target constraint, no second Controller or auto-clear policy."""
    def __init__(self, config):
        self.config=config
        self.last_frame=None
        self.last_packet=None
        self.details=None
        from .scenario_continuity import RemoteContinuity
        self.continuity=RemoteContinuity() if config.get('continuity_enabled') else None

    def bind(self, packet, clock):
        # The endpoint/codec verifies transport binding; the core independently
        # checks the fixed configuration and monotonic observation identity.
        from types import SimpleNamespace
        binding=SimpleNamespace(**{k:getattr(packet,k) for k in ('run_id','session_id','world_id','ego_id')})
        continuity=None
        if self.continuity is not None:
            from .scenario_continuity import validate_moving
            validate_moving(packet,binding,clock,config=self.config)
            continuity=self.continuity.accept(packet)
        else:validate_packet(packet,binding,clock,config=self.config)
        frame=packet.evidence[0].stamp.frame
        if self.last_frame is not None and (frame<self.last_frame or
                (frame==self.last_frame and packet!=self.last_packet)):
            raise ValueError('CONFLICT_REPLAY_OR_MUTATION')
        fresh=clock.timestamp_s-packet.evidence[0].stamp.timestamp_s<=self.config['max_age_s']+1e-9
        risk=fresh and any(e.status=='RISK' for e in packet.evidence)
        new=frame!=self.last_frame
        self.last_frame,self.last_packet=frame,packet
        reason='CONFLICT_RISK_STOP' if risk else 'CONFLICT_UNKNOWN_STOP'
        def constrain(base):
            target=replace(base,speed_mps=0.,stop_required=True,reasons=(*base.reasons,reason))
            self.details=dict(base_target=asdict(base),constrained_target=asdict(target),reason=reason,
                config_sha256=packet.config_sha256,measurement_frame=frame,
                measurement_timestamp_s=packet.evidence[0].stamp.timestamp_s,
                new_measurement=new,reused=frame!=clock.frame,status='RISK' if risk else 'UNKNOWN',
                source='SENSOR',actual_ready=False)
            if continuity is not None:self.details['continuity']=continuity
            return target
        return constrain
