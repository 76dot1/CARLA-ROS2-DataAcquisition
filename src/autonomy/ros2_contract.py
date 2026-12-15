"""Strict v1 wire codec; std_msgs/String transport, no ROS imports.

Coordinates retain the project's right-handed frame, metres/radians and
left-positive steering. No ENU/TF conversion or observation synthesis occurs.
"""
from dataclasses import fields, is_dataclass
from enum import Enum
import json
import types
from typing import get_args, get_origin, get_type_hints

from . import types as core
from .sensor_contract import SimulationClock

WIRE_TYPES = {c.__name__: c for c in (core.EgoState, core.WorldState,
    core.MotionTarget, core.ControlCommand, SimulationClock)}
SCHEMA = 'autonomy.thin.v1'
COORDINATES = 'project_right_handed_m_rad_left_positive_steer'


def _convert(value, annotation):
    origin, args = get_origin(annotation), get_args(annotation)
    if origin is types.UnionType:
        for item in args:
            try:
                return _convert(value, item)
            except (ValueError, TypeError):
                pass
        raise ValueError('union type mismatch')
    if annotation is type(None):
        if value is not None:
            raise ValueError('expected null')
        return None
    if origin is tuple:
        if type(value) is not list or args != (str, Ellipsis):
            raise ValueError('expected string array')
        return tuple(_convert(v, str) for v in value)
    if is_dataclass(annotation):
        if type(value) is not dict or set(value) != {f.name for f in fields(annotation)}:
            raise ValueError('missing or extra fields: '+annotation.__name__)
        hints = get_type_hints(annotation)
        return annotation(**{k: _convert(v, hints[k]) for k, v in value.items()})
    if isinstance(annotation, type) and issubclass(annotation, Enum):
        if type(value) is not str:
            raise ValueError('expected enum string')
        return annotation(value)
    if annotation is float:
        if not core.finite(value):
            raise ValueError('expected finite number')
    elif type(value) is not annotation:
        raise ValueError('scalar type mismatch')
    return value


def _plain(value):
    if isinstance(value, Enum):
        return value.value
    if is_dataclass(value):
        return {f.name: _plain(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, tuple):
        return [_plain(v) for v in value]
    return value


def _unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate JSON key')
        result[key] = value
    return result


def encode(value, session, *, synthetic=False):
    kind = type(value).__name__
    if WIRE_TYPES.get(kind) is not type(value):
        raise ValueError('unsupported wire type')
    payload = _plain(value)
    _convert(payload, type(value))
    text = json.dumps(dict(schema=SCHEMA, coordinates=COORDINATES, session=session,
                           synthetic=synthetic, kind=kind, payload=payload), allow_nan=False)
    decode(text, type(value), session, synthetic=synthetic)
    return text


def decode(text, expected_type, session, *, synthetic=False):
    if type(session) is not str or not session or len(session) > 128:
        raise ValueError('explicit session required')
    if type(synthetic) is not bool or type(text) is not str or len(text) > 65536:
        raise ValueError('invalid envelope')
    try:
        env = json.loads(text, object_pairs_hook=_unique)
        if type(env) is not dict or set(env) != {'schema','coordinates','session','synthetic','kind','payload'}:
            raise ValueError('invalid envelope fields')
        if (env['schema'] != SCHEMA or env['coordinates'] != COORDINATES
                or env['session'] != session or type(env['synthetic']) is not bool
                or env['synthetic'] != synthetic or WIRE_TYPES.get(env['kind']) is not expected_type):
            raise ValueError('wire contract/session/mode mismatch')
        return _convert(env['payload'], expected_type)
    except (TypeError, KeyError, OverflowError, RecursionError) as exc:
        raise ValueError('malformed wire value') from exc


# Scenario messages are additive. The v1 codec above and its bytes are unchanged.
# No controller, transport, timer, CARLA handle or session-tracking state is owned here.
from dataclasses import dataclass
from math import isclose
from .sensor_contract import EgoEstimate, MeasurementOrigin
from .m3_sensor_lead import LeadSelection
from .m3_world import ObservationEvidence
from .m3_follow import lead_input_error

SCENARIO_SCHEMA = 'autonomy.scenario.v1'


@dataclass(frozen=True)
class ScenarioBinding:
    run_id: str
    session_id: str
    world_id: int
    ego_id: int
    # Pinned by the caller: route + scenario config + approved speed/geometry/policy.
    # The codec compares this identity; it neither loads nor changes core settings.
    core_config_sha256: str


@dataclass(frozen=True)
class ScenarioRequest:
    binding: ScenarioBinding
    request_id: str
    clock: SimulationClock
    estimate: EgoEstimate
    selection: LeadSelection


from .scenario_conflict import ConflictPacket, SCHEMA as CONFLICT_SCHEMA, validate_packet
from .scenario_continuity import MovingConflictPacket, SCHEMA as MOVING_SCHEMA, validate_moving


@dataclass(frozen=True)
class ScenarioConflictRequest(ScenarioRequest):
    conflicts: ConflictPacket


@dataclass(frozen=True)
class ScenarioMovingRequest(ScenarioRequest):
    selection: LeadSelection | None
    conflicts: MovingConflictPacket


@dataclass(frozen=True)
class ScenarioReply:
    binding: ScenarioBinding
    request_id: str
    clock: SimulationClock
    valid: bool
    command: core.ControlCommand | None
    # Exact, whitelisted observe() result fields, before SR adds sensors/evaluation.
    detail: dict


def _scenario_json(value):
    """Finite JSON-only diagnostics; never stringify an arbitrary Python object."""
    if value is None or type(value) in (str, bool):
        return value
    if type(value) in (int, float) and core.finite(value):
        return value
    if type(value) is list:
        return [_scenario_json(v) for v in value]
    if type(value) is dict and all(type(k) is str for k in value):
        return {k: _scenario_json(v) for k, v in value.items()}
    raise ValueError('scenario diagnostics must be finite JSON values')


def _scenario_value(value, annotation, *, wire):
    """Independent typed converter: v1's limited tuple rules remain untouched."""
    origin, args = get_origin(annotation), get_args(annotation)
    if origin is types.UnionType:
        for item in args:
            try:
                return _scenario_value(value, item, wire=wire)
            except (ValueError, TypeError):
                pass
        raise ValueError('scenario union mismatch')
    if is_dataclass(annotation):
        if wire:
            if type(value) is not dict or set(value) != {f.name for f in fields(annotation)}:
                raise ValueError('scenario missing/extra fields: '+annotation.__name__)
            raw = value
        else:
            if type(value) is not annotation:
                raise ValueError('scenario Python type mismatch: '+annotation.__name__)
            raw = {f.name: getattr(value, f.name) for f in fields(annotation)}
        hints = get_type_hints(annotation)
        return annotation(**{k: _scenario_value(v, hints[k], wire=wire) for k, v in raw.items()})
    if origin is tuple or annotation is tuple:
        if type(value) is not (list if wire else tuple):
            raise ValueError('scenario tuple/array type mismatch')
        # Bare tuple occurs only in the existing LeadSelection bbox annotation.
        if annotation is tuple:
            if len(value) != 4:
                raise ValueError('bbox requires four coordinates')
            item_type = float
        elif len(args) == 2 and args[1] is Ellipsis:
            item_type = args[0]
        else:
            raise ValueError('unsupported scenario tuple')
        return tuple(_scenario_value(v, item_type, wire=wire) for v in value)
    if annotation is dict:
        if type(value) is not dict:
            raise ValueError('scenario dictionary required')
        return _scenario_json(value)
    if isinstance(annotation, type) and issubclass(annotation, Enum):
        if wire:
            if type(value) is not str:
                raise ValueError('scenario enum string required')
            return annotation(value)
        if type(value) is not annotation:
            raise ValueError('scenario enum type required')
        return value
    if annotation is float:
        if not core.finite(value):
            raise ValueError('scenario finite number required')
    elif type(value) is not annotation:
        raise ValueError('scenario scalar type mismatch')
    return value


def _scenario_text(value):
    if type(value) is not str or not value.strip() or len(value) > 128:
        raise ValueError('scenario identifier/reason required')


def _scenario_binding(value):
    value = _scenario_value(value, ScenarioBinding, wire=False)
    _scenario_text(value.run_id)
    _scenario_text(value.session_id)
    if value.world_id < 0 or value.ego_id <= 0:
        raise ValueError('invalid World/Ego identity')
    if len(value.core_config_sha256) != 64 or any(c not in '0123456789abcdef' for c in value.core_config_sha256):
        raise ValueError('explicit core configuration SHA256 required')


def _scenario_stamp(stamp, clock, *, sensor=False, current=False, valid=True):
    if (stamp.source not in ((core.Source.SENSOR,) if sensor else (core.Source.SENSOR, core.Source.DERIVED))
            or stamp.valid is not valid or stamp.frame < 0 or stamp.timestamp_s < 0
            or stamp.frame > clock.frame or stamp.timestamp_s > clock.timestamp_s
            or (current and (stamp.frame != clock.frame or stamp.timestamp_s != clock.timestamp_s))):
        raise ValueError('invalid scenario source/frame/time/validity')


def _scenario_selection(selection, clock):
    obs, proof = selection.observation, selection.evidence
    if (not obs.exists or not obs.on_route or obs.gap_m is None or obs.gap_m < 0
            or obs.relative_speed_mps is None or not proof.coverage_valid or proof.invalid_reason is not None):
        raise ValueError('scenario request requires a valid on-route sensed lead')
    if len(proof.origins) != 2 or len({o.sensor_id for o in proof.origins}) != 2:
        raise ValueError('RGB/Radar origins required')
    _scenario_stamp(obs.stamp, clock)
    for item in proof.origins:
        _scenario_text(item.sensor_id)
        _scenario_stamp(item.stamp, clock, sensor=True)
        if (item.stamp.frame, item.stamp.timestamp_s) != (obs.stamp.frame, obs.stamp.timestamp_s):
            raise ValueError('lead origin/observation mismatch')
    if lead_input_error(selection, clock) is not None:
        raise ValueError('invalid/stale lead evidence')
    if selection.candidate_index is None or selection.candidate_index < 0 or selection.bbox is None:
        raise ValueError('selected candidate/bbox required')
    x1, y1, x2, y2 = selection.bbox
    if not x1 < x2 or not y1 < y2:
        raise ValueError('invalid bbox extent')
    d = selection.diagnostics
    required = {'reason','confidence','supporting_point_count','velocity_supporting_point_count',
        'ambiguity_present','eligible_candidate_count','route_rejected_indices','measurement_age_s',
        'minimum_support','support_rejected'}
    if set(d) != required or d['reason'] is not None:
        raise ValueError('incomplete/extra selected-lead diagnostics')
    if not core.finite(d['confidence']) or not .1 <= d['confidence'] <= 1:
        raise ValueError('invalid selected confidence')
    for name in ('supporting_point_count','velocity_supporting_point_count','eligible_candidate_count','minimum_support'):
        if type(d[name]) is not int or d[name] < 1:
            raise ValueError('invalid support count')
    if (d['supporting_point_count'] < d['minimum_support']
            or d['velocity_supporting_point_count'] > d['supporting_point_count']
            or type(d['ambiguity_present']) is not bool
            or not core.finite(d['measurement_age_s']) or d['measurement_age_s'] < 0):
        raise ValueError('invalid lead diagnostics')
    if type(d['route_rejected_indices']) is not list or any(type(i) is not int or i < 0 for i in d['route_rejected_indices']):
        raise ValueError('invalid rejected indices')
    if type(d['support_rejected']) is not list:
        raise ValueError('invalid support rejections')
    for item in d['support_rejected']:
        if (type(item) is not dict or set(item) != {'candidate_index','supporting_point_count'}
                or any(type(v) is not int or v < 0 for v in item.values())):
            raise ValueError('invalid support rejection record')
    # measurement_age_s is the producer's original value, not recomputed on reuse.


def _scenario_request(request):
    cls = type(request) if type(request) in (ScenarioConflictRequest,ScenarioMovingRequest) else ScenarioRequest
    value = _scenario_value(request, cls, wire=False)
    _scenario_binding(value.binding)
    _scenario_text(value.request_id)
    clock, estimate = value.clock, value.estimate
    if not clock.valid() or estimate.status != 'READY' or estimate.ego is None:
        raise ValueError('ready sensor request and valid clock required')
    ego = estimate.ego
    _scenario_stamp(ego.stamp, clock, current=True)
    if ego.speed_mps < 0 or not ego.position.valid():
        raise ValueError('invalid ego state')
    origins = estimate.origins
    if (len(origins) != 4 or len({o.sensor_id for o in origins}) != 2
            or [o.sensor_id for o in origins[:2]] != [o.sensor_id for o in origins[2:]]):
        raise ValueError('four paired GNSS/IMU origins required')
    for i, item in enumerate(origins):
        _scenario_text(item.sensor_id)
        _scenario_stamp(item.stamp, clock, sensor=True)
        if item.stamp.frame != clock.frame-(1 if i < 2 else 0) or not item.stamp.fresh(clock.timestamp_s,.1,clock.frame):
            raise ValueError('invalid ego lineage frame/age')
    if (origins[0].stamp.timestamp_s != origins[1].stamp.timestamp_s
            or origins[2].stamp.timestamp_s != origins[3].stamp.timestamp_s
            or origins[3].stamp.timestamp_s != ego.stamp.timestamp_s
            or not isclose(origins[2].stamp.timestamp_s-origins[0].stamp.timestamp_s,.05,rel_tol=0,abs_tol=1e-7)):
        raise ValueError('invalid ego lineage time')
    if cls is ScenarioMovingRequest:
        from .scenario_continuity import validate_stop_inputs
        validate_stop_inputs(value.conflicts,value.selection,clock,binding=value.binding,estimate=estimate)
    else:_scenario_selection(value.selection, clock)
    if cls in (ScenarioConflictRequest,ScenarioMovingRequest):
        (validate_moving if cls is ScenarioMovingRequest else validate_packet)(value.conflicts,value.binding,clock)
        for e in value.conflicts.evidence:
            if ((value.selection is not None and tuple(o.sensor_id for o in e.origins[:2])!=tuple(o.sensor_id for o in value.selection.evidence.origins))
                    or tuple(o.sensor_id for o in e.origins[2:])!=tuple(o.sensor_id for o in value.estimate.origins)):
                raise ValueError('CONFLICT_SENSOR_IDENTITY_BINDING')
    return value


def _scenario_reply(reply, request):
    request = _scenario_request(request)
    value = _scenario_value(reply, ScenarioReply, wire=False)
    if (value.binding != request.binding or value.request_id != request.request_id or value.clock != request.clock):
        raise ValueError('scenario reply/request correlation mismatch')
    d = value.detail
    flags = {'state','applied','actuation_enabled','command_is_proposal'}
    if (d.get('applied') is not False or d.get('actuation_enabled') is not False
            or d.get('command_is_proposal') is not True):
        raise ValueError('only unapplied command proposals may cross the codec')
    if d.get('state') == 'ABORTED':
        if set(d) != flags | {'reason'} or value.valid:
            raise ValueError('invalid aborted reply')
        _scenario_text(d['reason'])
        if value.command is not None:
            _scenario_stamp(value.command.stamp,value.clock,current=True,valid=value.command.stamp.valid)
            if value.command.stamp.source is not core.Source.DERIVED or value.command.throttle != 0 or value.command.brake != 1:
                raise ValueError('aborted reply cannot propose acceleration')
    elif d.get('state') == 'RUNNING':
        expected = flags | {'behavior','target','observation_status','observation','observation_age_s',
            'abort_reason','controller_input_origin','signal_mode','freshness_bound_s',
            'observation_validation_started_monotonic_s'}
        if type(request) in (ScenarioConflictRequest,ScenarioMovingRequest):expected.add('conflict_constraint')
        if set(d) != expected or not value.valid or value.command is None:
            raise ValueError('incomplete running reply')
        target = _scenario_value(d['target'], core.MotionTarget, wire=True)
        if type(request) in (ScenarioConflictRequest,ScenarioMovingRequest):
            c=d['conflict_constraint'];p=request.conflicts
            fields={'base_target','constrained_target','reason','config_sha256','measurement_frame',
                    'measurement_timestamp_s','new_measurement','reused','status','source','actual_ready'}
            if type(request) is ScenarioMovingRequest:
                fields.add('continuity')
                link=c.get('continuity',{})
                if (set(link)!={'verification','links','identity_verified','exit_status','release_allowed'}
                        or link['verification'] not in ('SEED_ONLY','REUSED_NOT_NEW_LINK','VERIFIED_FROM_PREVIOUS_RECEIVED_SENSOR_FRAME')
                        or link['links']!=_scenario_plain(request.conflicts.continuity)
                        or link['identity_verified'] is not False or link['exit_status']!='NOT_PROVEN' or link['release_allowed'] is not False):
                    raise ValueError('CONTINUITY_REPLY_CONTRACT')
            if set(c)!=fields:raise ValueError('CONFLICT_REPLY_FIELDS')
            base=_scenario_value(c['base_target'],core.MotionTarget,wire=True)
            expected_status=('RISK' if request.clock.timestamp_s-p.evidence[0].stamp.timestamp_s<=.1+1e-9
                and any(e.status=='RISK' for e in p.evidence) else 'UNKNOWN')
            if (c['constrained_target']!=d['target'] or c['config_sha256']!=p.config_sha256
                    or c['measurement_frame']!=p.evidence[0].stamp.frame
                    or c['measurement_timestamp_s']!=p.evidence[0].stamp.timestamp_s
                    or type(c['new_measurement']) is not bool or type(c['reused']) is not bool
                    or c['reused']!=(c['measurement_frame']!=request.clock.frame)
                    or c['status']!=expected_status or c['source']!='SENSOR'
                    or c['actual_ready'] is not False or not target.stop_required or target.speed_mps!=0
                    or c['reason']!='CONFLICT_'+c['status']+'_STOP'
                    or target.reasons!=(*base.reasons,c['reason'])
                    or target.target!=base.target or target.stamp!=base.stamp or target.behavior!=base.behavior):
                raise ValueError('CONFLICT_REPLY_CONSTRAINT')
        moving=type(request) is ScenarioMovingRequest
        observation = _scenario_value(d['observation'], core.LeadVehicleObservation | None if moving else core.LeadVehicleObservation, wire=True)
        if (observation != (request.selection.observation if request.selection is not None else None)
                or d['observation_status'] != ('VALID_CONFLICT_STOP' if moving else 'VALID_LEAD')
                or d['abort_reason'] is not None or d['controller_input_origin'] != 'SENSOR_ONLY'
                or d['signal_mode'] != 'DISABLED_BY_SCENARIO' or type(d['freshness_bound_s']) not in (int,float)
                or d['freshness_bound_s'] != .25 or d['behavior'] != target.behavior.value
                or target.behavior is core.Behavior.EMERGENCY_STOP):
            raise ValueError('core result/input contract mismatch')
        _scenario_stamp(target.stamp,value.clock,current=True)
        _scenario_stamp(value.command.stamp,value.clock,current=True)
        if target.stamp.source is not core.Source.DERIVED or value.command.stamp.source is not core.Source.DERIVED:
            raise ValueError('derived proposal stamps required')
        if target.speed_mps < 0 or (target.stop_required and target.speed_mps != 0):
            raise ValueError('invalid motion target speed')
        if ((target.stop_required or target.target is None)
                and (value.command.steer,value.command.throttle,value.command.brake) != (0.,0.,1.)):
            raise ValueError('proposal contradicts existing Controller stop contract')
        for reason in target.reasons:
            _scenario_text(reason)
        if (not core.finite(d['observation_age_s'])
                or d['observation_age_s'] != value.clock.timestamp_s-(request.conflicts.evidence[0].stamp.timestamp_s if moving else observation.stamp.timestamp_s)
                or not core.finite(d['observation_validation_started_monotonic_s'])
                or d['observation_validation_started_monotonic_s'] < 0):
            raise ValueError('invalid observation timing detail')
        # Remote monotonic is diagnostic only; never compare with local wall time.
    else:
        raise ValueError('unsupported core reply state')
    return value


def _scenario_encode(value, kind, schema=SCENARIO_SCHEMA):
    return json.dumps(dict(schema=schema,coordinates=COORDINATES,kind=kind,
                           payload=_scenario_plain(value)),allow_nan=False)


def _scenario_plain(value):
    if isinstance(value, Enum):return value.value
    if is_dataclass(value):return {f.name:_scenario_plain(getattr(value,f.name)) for f in fields(value)}
    if type(value) is tuple:return [_scenario_plain(v) for v in value]
    if type(value) is dict:return {k:_scenario_plain(v) for k,v in value.items()}
    return value


def _scenario_decode(text, cls, kind, schema=SCENARIO_SCHEMA):
    if type(text) is not str or len(text) > 65536:
        raise ValueError('invalid scenario envelope')
    try:
        env=json.loads(text,object_pairs_hook=_unique)
        if (type(env) is not dict or set(env) != {'schema','coordinates','kind','payload'}
                or env['schema'] != schema or env['coordinates'] != COORDINATES or env['kind'] != kind):
            raise ValueError('invalid scenario envelope fields/version/kind')
        return _scenario_value(env['payload'],cls,wire=True)
    except (TypeError,KeyError,OverflowError,RecursionError) as exc:
        raise ValueError('malformed scenario value') from exc


def scenario_schema(request):
    return MOVING_SCHEMA if type(request) is ScenarioMovingRequest else CONFLICT_SCHEMA if type(request) is ScenarioConflictRequest else SCENARIO_SCHEMA


def with_conflicts(request, conflicts):
    cls=ScenarioMovingRequest if type(conflicts) is MovingConflictPacket else ScenarioConflictRequest
    return cls(request.binding,request.request_id,request.clock,request.estimate,request.selection,conflicts)


def encode_scenario_request(request):
    """READY + valid sensed-lead request only; invalid readiness stays local."""
    value=_scenario_request(request)
    text=_scenario_encode(value,'request',scenario_schema(value))
    decode_scenario_request(text,value.binding)
    return text


def decode_scenario_request(text, expected_binding):
    _scenario_binding(expected_binding)
    if type(text) is not str or len(text)>65536:raise ValueError('invalid scenario envelope')
    envelope=json.loads(text,object_pairs_hook=_unique)
    if type(envelope) is not dict:raise ValueError('invalid scenario envelope')
    schema=envelope.get('schema')
    cls={MOVING_SCHEMA:ScenarioMovingRequest,CONFLICT_SCHEMA:ScenarioConflictRequest,SCENARIO_SCHEMA:ScenarioRequest}.get(schema)
    if cls is None:raise ValueError('UNKNOWN_SCENARIO_SCHEMA')
    value=_scenario_request(_scenario_decode(text,cls,'request',schema))
    if value.binding != expected_binding:
        raise ValueError('scenario binding mismatch')
    return value


def scenario_reply_from_core(request, command, detail):
    """Wrap observe() outputs only. Does not call, reset or own a Controller."""
    if type(detail) is not dict:raise ValueError('core result dictionary required')
    # asdict(MotionTarget) retains Enum and tuple values in the existing core.
    # Normalize those representations only; all fields are validated below.
    detail=_scenario_plain(detail)
    return _scenario_reply(ScenarioReply(request.binding,request.request_id,request.clock,
        detail.get('state')=='RUNNING',command,detail),request)


def encode_scenario_reply(reply, request):
    value=_scenario_reply(reply,request)
    text=_scenario_encode(value,'reply',scenario_schema(request))
    decode_scenario_reply(text,request)
    return text


def decode_scenario_reply(text, request):
    return _scenario_reply(_scenario_decode(text,ScenarioReply,'reply',
        scenario_schema(request)),request)
