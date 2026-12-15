"""프로젝트 소유 자료형. 내부 단위 m, m/s, s, rad; 오른손 좌표계."""

from dataclasses import dataclass
from enum import Enum
from math import isfinite


def finite(value: object) -> bool:
    return type(value) in (int, float) and isfinite(value)


def kmh_to_mps(value: float) -> float:
    if not finite(value):
        raise ValueError("speed must be finite")
    return value / 3.6


def mps_to_kmh(value: float) -> float:
    if not finite(value):
        raise ValueError("speed must be finite")
    return value * 3.6


class Source(str, Enum):
    GROUND_TRUTH = "ground_truth"
    SENSOR = "sensor"
    MOCK = "mock"
    DERIVED = "derived"


class Signal(str, Enum):
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"
    UNKNOWN = "unknown"


class Behavior(str, Enum):
    CRUISE = "CRUISE"
    FOLLOW = "FOLLOW"
    STOP_SIGNAL = "STOP_SIGNAL"
    EMERGENCY_STOP = "EMERGENCY_STOP"
    FINISHED = "FINISHED"


@dataclass(frozen=True)
class Stamp:
    source: Source
    timestamp_s: float  # 시뮬레이션 시각. 컴퓨터의 실제 시각과 비교하지 않는다.
    frame: int
    valid: bool

    def fresh(self, now_s: float, max_age_s: float, current_frame: int) -> bool:
        return (
            self.valid is True and isinstance(self.source, Source)
            and finite(now_s) and finite(self.timestamp_s) and self.timestamp_s >= 0
            and finite(max_age_s) and max_age_s >= 0
            and type(self.frame) is int and 0 <= self.frame <= current_frame
            and 0 <= now_s - self.timestamp_s <= max_age_s
        )


@dataclass(frozen=True)
class Point:
    x_m: float
    y_m: float
    z_m: float = 0.0

    def valid(self) -> bool:
        return all(finite(v) for v in (self.x_m, self.y_m, self.z_m))


@dataclass(frozen=True)
class EgoState:
    position: Point
    speed_mps: float
    yaw_rad: float
    stamp: Stamp


@dataclass(frozen=True)
class LeadVehicleObservation:
    exists: bool
    on_route: bool
    gap_m: float | None  # 경로를 따라 ego 앞 범퍼~대상 뒤 범퍼의 간격
    relative_speed_mps: float | None  # lead 속도 - ego 속도; 음수이면 접근
    stamp: Stamp


@dataclass(frozen=True)
class TrafficSignalObservation:
    relevant: bool
    state: Signal
    stop_line_distance_m: float | None  # ego 앞 범퍼부터 정지 경계; 통과 후 음수
    stamp: Stamp


@dataclass(frozen=True)
class RouteProgress:
    target: Point | None
    progress: float  # [0, 1], 주행 거리 기반 산정은 M1 이후
    finished: bool
    stamp: Stamp


@dataclass(frozen=True)
class WorldState:
    ego: EgoState
    lead: LeadVehicleObservation | None  # None only with explicit scenario-disabled lead mode
    signal: TrafficSignalObservation
    route: RouteProgress
    stamp: Stamp


@dataclass(frozen=True)
class MotionTarget:
    target: Point | None
    speed_mps: float
    stop_required: bool  # 즉시 목표속도 0; 미래 정지는 reasons로 표현
    behavior: Behavior
    reasons: tuple[str, ...]
    stamp: Stamp


@dataclass(frozen=True)
class ControlCommand:
    steer: float  # [-1, 1], 양수는 내부 좌회전 요청; CARLA 부호 변환은 adapter
    throttle: float
    brake: float
    stamp: Stamp

    def __post_init__(self) -> None:
        if not all(finite(v) for v in (self.steer, self.throttle, self.brake)):
            raise ValueError("control must be finite")
        if not (-1 <= self.steer <= 1 and 0 <= self.throttle <= 1 and 0 <= self.brake <= 1):
            raise ValueError("control outside normalized range")
        if self.throttle > 0 and self.brake > 0:
            raise ValueError("simultaneous throttle/brake is not permitted")
