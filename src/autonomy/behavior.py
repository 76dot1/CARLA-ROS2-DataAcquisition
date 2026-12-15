"""M0 판단 규칙 예제. 실제 차량 제어기/제동 성능 모델은 아직 없다."""

from dataclasses import dataclass
from math import sqrt

from .types import Behavior, MotionTarget, Signal, Source, Stamp, WorldState, finite, kmh_to_mps


@dataclass(frozen=True)
class BehaviorConfig:
    cruise_speed_mps: float = kmh_to_mps(20)
    max_age_s: float = 0.5
    standstill_gap_m: float = 3.0
    time_headway_s: float = 1.5
    signal_buffer_m: float = 2.0
    deceleration_mps2: float = 2.0
    lead_enabled: bool = True

    def __post_init__(self) -> None:
        if type(self.lead_enabled) is not bool:
            raise ValueError('lead_enabled must be explicit boolean')
        values = {k:v for k,v in vars(self).items() if k!='lead_enabled'}
        if any(not finite(v) or v <= 0 for v in values.values()):
            raise ValueError("behavior parameters must be positive and finite")


def decide(world: WorldState, config: BehaviorConfig = BehaviorConfig()) -> MotionTarget:
    """모든 제약의 최소 속도를 택한다. 잘못된 입력은 보수적 정지 목표."""
    ego, lead, signal, route = world.ego, world.lead, world.signal, world.route
    now, frame = world.stamp.timestamp_s, world.stamp.frame
    output_stamp = Stamp(Source.DERIVED, now, frame, True)

    def stop(reason: str, behavior: Behavior = Behavior.EMERGENCY_STOP) -> MotionTarget:
        return MotionTarget(None, 0.0, True, behavior, (reason,), output_stamp)

    if type(frame) is not int or frame < 0 or not finite(now) or now < 0:
        # 시계가 잘못되면 출력도 유효하다고 표시하지 않는다.
        return MotionTarget(None, 0.0, True, Behavior.EMERGENCY_STOP,
                            ("invalid_clock",), Stamp(Source.DERIVED, 0.0, 0, False))
    if (config.lead_enabled and lead is None) or (not config.lead_enabled and lead is not None):
        return stop('lead_scope_mismatch')
    stamps = (world.stamp, ego.stamp, signal.stamp, route.stamp) + ((lead.stamp,) if lead is not None else ())
    if not all(s.fresh(now, config.max_age_s, frame) for s in stamps):
        return stop("invalid_or_stale_input")
    flags = (signal.relevant, route.finished) + ((lead.exists,lead.on_route) if lead is not None else ())
    if any(type(flag) is not bool for flag in flags):
        return stop("invalid_flags")
    if (not ego.position.valid() or not finite(ego.speed_mps) or ego.speed_mps < 0
            or not finite(ego.yaw_rad) or not finite(route.progress)
            or not 0 <= route.progress <= 1):
        return stop("invalid_ego_or_route")
    if lead is not None and not lead.exists and (lead.on_route or lead.gap_m is not None or lead.relative_speed_mps is not None):
        return stop("inconsistent_absent_lead")
    if lead is not None and lead.exists and (not finite(lead.gap_m) or lead.gap_m < 0 or not finite(lead.relative_speed_mps)):
        return stop("invalid_lead")
    if not isinstance(signal.state, Signal):
        return stop("invalid_signal")
    if signal.relevant and (signal.state == Signal.UNKNOWN or not finite(signal.stop_line_distance_m)):
        return stop("unknown_or_invalid_signal")
    if route.finished:
        if route.progress != 1.0:
            return stop("inconsistent_finished_route")
        return stop("route_finished", Behavior.FINISHED)
    if route.target is None or not route.target.valid():
        return stop("missing_route_target")

    constraints = [(config.cruise_speed_mps, Behavior.CRUISE, "cruise_limit")]
    if lead is not None and lead.exists and lead.on_route:
        lead_speed = max(0.0, ego.speed_mps + lead.relative_speed_mps)
        room = max(0.0, lead.gap_m - config.standstill_gap_m)
        # 근거리에서는 움직이는 대상도 따라 출발하지 않도록 별도 0 제약.
        cap = 0.0 if room == 0 else min(room / config.time_headway_s,
                                       sqrt(lead_speed ** 2 + 2 * config.deceleration_mps2 * room))
        constraints.append((cap, Behavior.FOLLOW, "lead_gap_limit"))
    if signal.relevant and signal.state in (Signal.RED, Signal.YELLOW):
        room = max(0.0, signal.stop_line_distance_m - config.signal_buffer_m)
        constraints.append((sqrt(2 * config.deceleration_mps2 * room),
                            Behavior.STOP_SIGNAL, "signal_stop_limit"))
    speed, behavior, _ = min(constraints, key=lambda item: item[0])
    return MotionTarget(route.target, speed, speed == 0, behavior,
                        tuple(item[2] for item in constraints), output_stamp)
