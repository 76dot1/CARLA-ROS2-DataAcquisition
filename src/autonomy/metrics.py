"""작은 수치 함수만 제공. 빈 데이터는 결과 없음(None)이며 성공이 아니다."""

from math import sqrt
from typing import Iterable

from .types import LeadVehicleObservation, finite


def _samples(values: Iterable[float]) -> list[float]:
    data = list(values)
    if any(not finite(x) for x in data):
        raise ValueError("metric samples must be finite numbers")
    return data


def mean_absolute_error(errors: Iterable[float]) -> float | None:
    data = _samples(errors)
    return sum(abs(e) for e in data) / len(data) if data else None


def root_mean_square_error(errors: Iterable[float]) -> float | None:
    data = _samples(errors)
    return sqrt(sum(e * e for e in data) / len(data)) if data else None


def time_to_collision(lead: LeadVehicleObservation, now_s: float, frame: int,
                      max_age_s: float = 0.5) -> float | None:
    """같은 경로의 유효한 접근 대상만 TTC = gap / 접근속도, 단위 s."""
    if (not lead.stamp.fresh(now_s, max_age_s, frame)
            or lead.exists is not True or lead.on_route is not True
            or not finite(lead.gap_m) or lead.gap_m < 0
            or not finite(lead.relative_speed_mps) or lead.relative_speed_mps >= 0):
        return None
    return lead.gap_m / -lead.relative_speed_mps


def success_summary(outcomes: Iterable[bool | None]) -> dict:
    """None은 미실행/무효 시험. 실행 중 프로그램 오류는 False로 넣는다."""
    data = list(outcomes)
    if any(x is not None and type(x) is not bool for x in data):
        raise ValueError("outcomes must be bool or None")
    successes = sum(x is True for x in data)
    denominator = sum(x is not None for x in data)
    return {"successes": successes, "denominator": denominator,
            "excluded": len(data) - denominator,
            "rate": successes / denominator if denominator else None}
