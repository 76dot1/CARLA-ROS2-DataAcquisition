"""One read-only communication/core path. No CARLA actuator or RPC access.

Clock comes from the single simulation tick owner, separately from WorldState.
Errors latch a stop until a new wrapper/session is constructed. Existing final
actuator/safety supervision remains mandatory for any future CARLA binding.
"""
from dataclasses import dataclass

from ..behavior import BehaviorConfig, decide
from ..controller import Controller
from ..ros2_contract import decode, encode
from ..sensor_contract import SimulationClock
from ..types import (Behavior, ControlCommand, MotionTarget, Source, Stamp,
                     WorldState, finite)


@dataclass(frozen=True)
class CoreResult:
    status: str
    target: MotionTarget
    command: ControlCommand


class ThinCore:
    def __init__(self, *, synthetic=False, config=BehaviorConfig()):
        self.synthetic = synthetic
        self.config = config
        self.controller = Controller()  # unchanged Baseline only
        self.previous = None
        self.fault = None

    def stop(self, reason, clock=None):
        self.fault = self.fault or reason
        self.controller = Controller()  # discard PI state; no automatic resume
        valid_clock = isinstance(clock, SimulationClock) and clock.valid()
        stamp = Stamp(Source.DERIVED, clock.timestamp_s if valid_clock else 0.,
                      clock.frame if valid_clock else 0, False)
        target = MotionTarget(None, 0., True, Behavior.EMERGENCY_STOP, (self.fault,), stamp)
        return CoreResult(self.fault, target, ControlCommand(0., 0., 1., stamp))

    def step(self, world, clock):
        if self.fault:
            return self.stop(self.fault, clock)
        if not isinstance(clock, SimulationClock) or not clock.valid():
            return self.stop('INVALID_CLOCK')
        if world is None:
            return self.stop('MISSING_WORLD', clock)
        # Validate Python callers too, using the same strict wire contract.
        try:
            encode(world, 'validation', synthetic=self.synthetic)
        except (ValueError, TypeError):
            return self.stop('INVALID_CONTRACT', clock)
        if not isinstance(world, WorldState):
            return self.stop('INVALID_CONTRACT', clock)
        stamps = [world.stamp, world.ego.stamp, world.route.stamp, world.signal.stamp]
        if world.lead is not None:
            stamps.append(world.lead.stamp)
        allowed = (Source.SENSOR, Source.DERIVED) + ((Source.MOCK,) if self.synthetic else ())
        for stamp in stamps:
            if stamp.source not in allowed or not stamp.valid or stamp.frame < 0 or stamp.timestamp_s < 0:
                return self.stop('INVALID_SOURCE_OR_STAMP', clock)
            if stamp.frame > clock.frame or stamp.timestamp_s > clock.timestamp_s:
                return self.stop('FUTURE_INPUT', clock)
            if not stamp.fresh(clock.timestamp_s, self.config.max_age_s, clock.frame):
                return self.stop('STALE_INPUT', clock)
        if any(s.frame != clock.frame or s.timestamp_s != clock.timestamp_s
               for s in (world.stamp, world.ego.stamp)):
            return self.stop('EGO_CLOCK_MISMATCH', clock)
        dt = .05
        if self.previous:
            dt = clock.timestamp_s - self.previous.timestamp_s
            if clock.frame != self.previous.frame + 1 or not .001 <= dt <= .2:
                return self.stop('DISCONTINUOUS_CLOCK', clock)
        target = decide(world, self.config)
        command = self.controller.step(world.ego, target, dt)
        self.previous = clock
        if target.behavior is Behavior.EMERGENCY_STOP:
            return self.stop('CORE_REJECTED:' + ','.join(target.reasons), clock)
        return CoreResult('CORE_OUTPUT_ONLY', target, command)


class MessageBridge:
    """Latest pair buffer, frame join, monotonic wall-time loss watchdog.

No clock is fabricated from input stamps or OS epoch time. Synthetic mode is
an explicit wire flag; it is rejected by a default receiving bridge.
"""
    def __init__(self, session, *, synthetic=False, watchdog_s=.2):
        if not finite(watchdog_s) or watchdog_s <= 0:
            raise ValueError('invalid watchdog')
        encode(SimulationClock(0., 0), session, synthetic=synthetic)
        self.session, self.synthetic, self.watchdog_s = session, synthetic, watchdog_s
        self.core = ThinCore(synthetic=synthetic)
        self.pending = {}
        self.last_received = {}
        self.last_wall = None
        self.last_success_wall = None
        self.started_wall = None

    def fail(self, reason):
        self.pending.clear()
        return self.core.stop(reason, self.core.previous)

    def receive(self, kind, text, wall_s):
        if self.started_wall is None:
            self.started_wall = wall_s
        expired = self.poll(wall_s)
        if expired is not None:
            return expired
        try:
            cls = {'world': WorldState, 'clock': SimulationClock}[kind]
            value = decode(text, cls, self.session, synthetic=self.synthetic)
            stamp = value.stamp if kind == 'world' else value
            previous = self.last_received.get(kind)
            if previous and (stamp.frame <= previous.frame or stamp.timestamp_s <= previous.timestamp_s):
                return self.fail('REPLAY_OR_REORDER')
            self.last_received[kind] = stamp
            self.pending[kind] = (value, wall_s)
        except (KeyError, ValueError, TypeError):
            return self.fail('INVALID_MESSAGE')
        if set(self.pending) != {'world', 'clock'}:
            return None
        world, _ = self.pending['world']
        clock, _ = self.pending['clock']
        if world.stamp.frame != clock.frame:
            # Transport callback order may differ; watchdog bounds the wait.
            return None
        self.pending.clear()
        result = self.core.step(world, clock)
        if not self.core.fault:
            self.last_success_wall = wall_s
        return result

    def poll(self, wall_s):
        if not finite(wall_s) or wall_s < 0 or (self.last_wall is not None and wall_s < self.last_wall):
            return self.fail('INVALID_WALL_CLOCK')
        self.last_wall = wall_s
        if self.core.fault:
            return self.fail(self.core.fault)
        if self.started_wall is None:
            stamp = Stamp(Source.DERIVED, 0., 0, False)
            return CoreResult('WAITING_INPUT',
                MotionTarget(None, 0., True, Behavior.EMERGENCY_STOP, ('WAITING_INPUT',), stamp),
                ControlCommand(0., 0., 1., stamp))
        anchor = self.last_success_wall if self.last_success_wall is not None else self.started_wall
        if wall_s - anchor > self.watchdog_s:
            return self.fail('MISSING_OR_TIMEOUT')
        return None

    def wire_result(self, result):
        return {name: encode(value, self.session, synthetic=self.synthetic)
                for name, value in (('motion_target', result.target), ('control_command', result.command))}
