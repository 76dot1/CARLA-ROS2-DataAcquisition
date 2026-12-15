"""Offline OSC external-control boundary; no CARLA imports or actuator access.

ScenarioRunner owns world/vehicles/ticks. The in-process OSC controller hook
supplies sensor-derived values here; the existing M3 runner cannot co-run.
This module is deliberately NOT a runnable ScenarioRunner actor controller.
"""
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path

from ..controller import Controller
from ..behavior import BehaviorConfig
from ..m2_readiness import brake_candidate
from ..m3_follow import SensorFollowControl, ControlAdmissionError
from ..sensor_contract import EgoEstimate, SimulationClock
from ..route import Route
from ..types import EgoState, Point, Source, finite


def load_stationary_lead_layout(project_root):
    """Validated geometry/config only; no Controller created on the SR peer."""
    root = Path(project_root)
    config = json.loads((root / 'config/scenarios/m4_town02_stationary_lead.json').read_bytes())
    if (config['id'] != 'm4_town02_stationary_lead' or config['map'] != 'Town02'
            or config['status'] != 'OFFLINE_ONLY' or config['actuation_enabled'] is not False
            or config['controller_policy'] != 'baseline'
            or config['owners']['world'] != 'scenario_runner'
            or config['owners']['vehicles'] != 'scenario_runner'
            or config['owners']['tick'] != 'scenario_runner'
            or config['owners']['sensors'] != 'project_sensor_adapter'
            or config['dt_s'] != .05 or config['route_file'] != 'config/m1_route.json'):
        raise ValueError('Unsupported scenario contract')
    route_bytes = (root / config['route_file']).read_bytes()
    if hashlib.sha256(route_bytes).hexdigest() != config['route_sha256']:
        raise ValueError('Route source changed')
    route = Route([Point(p['x_m'], p['y_m'], p['z_m'])
                   for p in json.loads(route_bytes)['route']])
    return config,route


def load_stationary_lead_bridge(project_root, *, requested_speed_mps=None, conflict_config=None):
    """Load the one approved offline scenario. Actor/GT setup stays outside core."""
    config,route=load_stationary_lead_layout(project_root)
    return ScenarioCoreBridge(route, wheelbase_m=config['wheelbase_m'],
                              max_steer_rad=config['max_steer_rad'],
                              requested_speed_mps=requested_speed_mps,conflict_config=conflict_config)


@dataclass(frozen=True)
class ScenarioOwnership:
    world: str = 'scenario_runner'
    vehicles: str = 'scenario_runner'
    tick: str = 'scenario_runner'
    sensors: str = 'project_sensor_adapter'
    dt_s: float = .05
    actuation_enabled: bool = False

    def validate(self):
        if self != ScenarioOwnership():
            raise ValueError('Unsupported ownership, timing or live actuation')


class ScenarioCoreBridge:
    """One session, latched failure, explicit sensor cleanup, command proposals only.

    EgoEstimate comes from existing SensorEgoProvider/readiness. LeadSelection
    comes from existing RGB/Radar sensor producer. No GT/setup input is accepted.
    Disposal callbacks must own sensors only, never the borrowed ego/world.
    """
    def __init__(self, route, *, wheelbase_m, max_steer_rad,
                 ownership=ScenarioOwnership(), requested_speed_mps=None, conflict_config=None):
        ownership.validate()
        self.ownership = ownership
        self._geometry = (wheelbase_m, max_steer_rad)
        behavior = BehaviorConfig()
        if requested_speed_mps is not None:
            if (not finite(requested_speed_mps) or requested_speed_mps <= 0
                    or requested_speed_mps > behavior.cruise_speed_mps):
                raise ValueError('Trial request must be a positive cap within existing cruise')
            from dataclasses import replace
            behavior = replace(behavior, cruise_speed_mps=requested_speed_mps)
        self.follow = SensorFollowControl(route, Controller(wheelbase_m, max_steer_rad),
                                          behavior_config=behavior)
        self.state = 'CREATED'
        self.reason = None
        self.last_clock = None
        self._disposals = []
        self.cleanup_errors = []
        from ..scenario_conflict import ConflictStopConstraint
        self.conflict_constraint=ConflictStopConstraint(conflict_config) if conflict_config is not None else None

    def register_sensor_cleanup(self, sensor_identity, dispose):
        if self.state not in ('CREATED', 'RUNNING'):
            raise RuntimeError('Session no longer accepts sensors')
        if not isinstance(sensor_identity, str) or not sensor_identity or not callable(dispose):
            raise ValueError('Explicit owned sensor identity and cleanup required')
        if sensor_identity in [identity for identity, _ in self._disposals]:
            raise ValueError('Duplicate sensor ownership')
        self._disposals.append((sensor_identity, dispose))

    def start(self):
        if self.state != 'CREATED':
            raise RuntimeError('New session required; no automatic resume')
        self.state = 'RUNNING'

    def _stop(self, reason, clock):
        self.state = 'ABORTED'
        self.reason = self.reason or reason
        self.follow.controller = Controller(*self._geometry)
        # Invalid clocks cannot be relabeled as a current valid command.
        safe_clock = clock if type(clock) is SimulationClock and clock.valid() else self.last_clock
        return (brake_candidate(safe_clock) if safe_clock else None,
                {'state': self.state, 'reason': self.reason, 'applied': False,
                 'actuation_enabled': False, 'command_is_proposal': True})

    def observe(self, estimate, selection, clock, *, admission=None, conflicts=None):
        # Optional transport gate precedes last_clock, FOLLOW and Controller mutation.
        if admission is not None:admission.enter_core()
        if self.state == 'CLOSED':
            raise RuntimeError('Session is closed')
        if self.state != 'RUNNING':
            return self._stop('SESSION_NOT_RUNNING', clock)
        if type(clock) is not SimulationClock or not clock.valid():
            return self._stop('INVALID_CLOCK', clock)
        if self.last_clock and (clock.frame != self.last_clock.frame + 1 or
                not math.isclose(clock.timestamp_s-self.last_clock.timestamp_s,
                                 self.ownership.dt_s, rel_tol=0, abs_tol=1e-7)):
            return self._stop('NON_CONSECUTIVE_TICK', clock)
        self.last_clock = clock
        if type(estimate) is not EgoEstimate or estimate.status != 'READY':
            return self._stop('EGO_NOT_READY', clock)
        try:
            if (self.conflict_constraint is None)!=(conflicts is None):
                raise ValueError('CONFLICT_FEATURE_SELECTION')
            constraint=self.conflict_constraint.bind(conflicts,clock) if self.conflict_constraint else None
            stop_only=None
            if self.conflict_constraint and self.conflict_constraint.continuity is not None:
                from ..scenario_continuity import validate_stop_inputs
                validate_stop_inputs(conflicts,selection,clock,estimate=estimate,config=self.conflict_constraint.config)
                stop_only=conflicts
            return self._observe_ready(estimate, selection, clock, admission=admission,target_constraint=constraint,stop_only_packet=stop_only)
        except (AttributeError, TypeError, ValueError, OverflowError):
            return self._stop('MALFORMED_SENSOR_INPUT', clock)

    def _observe_ready(self, estimate, selection, clock, *, admission=None,target_constraint=None,stop_only_packet=None):
        ego = estimate.ego
        if (type(ego) is not EgoState or ego.stamp.source not in (Source.SENSOR, Source.DERIVED)
                or not ego.stamp.fresh(clock.timestamp_s, 0., clock.frame)
                or ego.stamp.frame != clock.frame or not ego.position.valid()
                or not finite(ego.speed_mps) or ego.speed_mps < 0 or not finite(ego.yaw_rad)):
            return self._stop('INVALID_EGO', clock)
        origins = estimate.origins
        # SensorEgoProvider derives speed from two consecutive GNSS/IMU pairs.
        if (type(origins) is not tuple or len(origins) != 4
                or len({o.sensor_id for o in origins}) != 2
                or [o.sensor_id for o in origins[:2]] != [o.sensor_id for o in origins[2:]]
                or any(not isinstance(o.sensor_id, str) or not o.sensor_id
                       or o.stamp.source is not Source.SENSOR
                       or not o.stamp.fresh(clock.timestamp_s, .1, clock.frame)
                       or o.stamp.frame != clock.frame-(1 if i<2 else 0)
                       for i,o in enumerate(origins))
                or origins[0].stamp.timestamp_s != origins[1].stamp.timestamp_s
                or origins[2].stamp.timestamp_s != origins[3].stamp.timestamp_s
                or origins[3].stamp.timestamp_s != ego.stamp.timestamp_s
                or not math.isclose(origins[2].stamp.timestamp_s-origins[0].stamp.timestamp_s,
                                    .05,rel_tol=0,abs_tol=1e-7)):
            return self._stop('INVALID_EGO_LINEAGE', clock)
        try:
            if target_constraint is not None:
                command, detail = self.follow.step(ego,selection,clock,admission=admission,target_constraint=target_constraint,
                    **({'stop_only_packet':stop_only_packet} if stop_only_packet is not None else {}))
                detail['conflict_constraint']=self.conflict_constraint.details
            elif admission is None:
                command, detail = self.follow.step(ego, selection, clock)
            else:
                command, detail = self.follow.step(ego, selection, clock, admission=admission)
        except ControlAdmissionError:
            raise  # Latched by transport; do not reset or hide partial core state.
        except Exception as exc:
            return self._stop('CORE_EXCEPTION:'+type(exc).__name__, clock)
        if self.follow.abort_reason:
            return self._stop(self.follow.abort_reason, clock)
        return command, {**detail, 'state': self.state, 'applied': False,
                         'actuation_enabled': False, 'command_is_proposal': True}

    def close(self, reason='SCENARIO_ENDED'):
        """Timeout/story completion is never evidence of successful following."""
        if self.state == 'CLOSED':
            return self.summary
        self.reason = self.reason or reason
        self.follow.controller = Controller(*self._geometry)
        for identity, dispose in reversed(self._disposals):
            try:
                if dispose() is not True:
                    self.cleanup_errors.append(identity+':NOT_CONFIRMED')
            except Exception as exc:
                self.cleanup_errors.append(identity+':'+type(exc).__name__)
        self._disposals.clear()
        self.state = 'CLOSED'
        self.summary = {'state': self.state, 'reason': self.reason,
                        'sensor_cleanup_errors': list(self.cleanup_errors),
                        'scenario_performance': 'NOT_EVALUATED',
                        'world_vehicle_cleanup': 'EXTERNAL_OWNER_MUST_CONFIRM',
                        'actuation_enabled': False}
        return self.summary


def require_live_integration():
    raise RuntimeError('NOT_READY: standalone bridge actuation disabled; use the explicitly approved scenario runtime and supervisor')
