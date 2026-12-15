"""Explicit comparisons and the M2-C elapsed-time stop contract.

No CARLA access. Legacy M1/C1 evidence stays intact.
Tolerance is for named recomputed measurements, never performance thresholds.
"""
from dataclasses import dataclass
import math

ABS_TOL = 1e-15
REL_TOL = 1e-14


def compare_records(expected, actual, *, numeric_paths=(), abs_tol=ABS_TOL, rel_tol=REL_TOL):
    """Return mismatches; only explicitly named float leaves get tolerance.

    JSON tuple/list normalization preserves every element and its order. All
    other types, keys, counts, frames, flags and statuses remain exact.
    """
    if any(type(v) not in (int,float) or not math.isfinite(v) or v < 0 for v in (abs_tol,rel_tol)):
        raise ValueError('Finite nonnegative comparison tolerances required')
    allowed = set(numeric_paths)
    differences = []

    def fail(path, reason, left, right):
        differences.append(dict(path=list(path), reason=reason,
                                expected=left, actual=right))

    def walk(left, right, path):
        if isinstance(left, dict) and isinstance(right, dict):
            if left.keys() != right.keys():
                fail(path, 'keys', sorted(left), sorted(right))
                return
            for key in left:
                walk(left[key], right[key], path + (key,))
        elif isinstance(left, (tuple, list)) and isinstance(right, (tuple, list)):
            if len(left) != len(right):
                fail(path, 'length', len(left), len(right))
                return
            for index, (a, b) in enumerate(zip(left, right)):
                walk(a, b, path + (index,))
        elif type(left) is not type(right):
            fail(path, 'type', left, right)
        elif type(left) is float:
            if not math.isfinite(left) or not math.isfinite(right):
                fail(path, 'nonfinite', repr(left), repr(right))
            elif path in allowed:
                if not math.isclose(left, right, abs_tol=abs_tol, rel_tol=rel_tol):
                    fail(path, 'numeric', left, right)
            elif left != right:
                fail(path, 'exact', left, right)
        elif left != right:
            fail(path, 'exact', left, right)

    walk(expected, actual, ())
    return differences


@dataclass
class StopDuration:
    """Unbroken valid sample run, not proof between observations.

    Only binary64 rounding uncertainty is allowed at the boundary. Missing frames
    break continuity; duplicate/backward frames or timestamps are rejected.
    The caller supplies a sensor-only or a separate GT-only stop predicate.
    """
    required_s: float = 1.0
    first_timestamp: float | None = None
    last_timestamp: float | None = None
    last_frame: int | None = None
    samples: int = 0
    duration_s: float = 0.0

    def __post_init__(self):
        if type(self.required_s) not in (int, float) or not math.isfinite(self.required_s) or self.required_s <= 0:
            raise ValueError('Positive finite stop duration required')

    def _reset_hold(self):
        self.first_timestamp = None
        self.samples = 0
        self.duration_s = 0.0

    def reset(self):
        """Invalidate the hold without relabeling an old state as a new sample."""
        self._reset_hold()

    def time_tolerance_s(self):
        if not self.samples:
            return 0.0
        # One ULP per represented operand/result bounds representation and
        # subtraction rounding. Cap at 1 ps: large clocks cannot loosen the gate.
        return min(1e-12, sum(math.ulp(v) for v in (
            self.first_timestamp, self.last_timestamp, self.duration_s, self.required_s)))

    def passed(self):
        return self.samples > 0 and (self.duration_s >= self.required_s
            or self.required_s - self.duration_s <= self.time_tolerance_s())

    def update(self, timestamp, frame, satisfied):
        if (type(timestamp) not in (int, float) or not math.isfinite(timestamp)
                or type(frame) is not int or frame < 0 or type(satisfied) is not bool):
            self._reset_hold()
            raise ValueError('Invalid stop observation')
        if self.last_timestamp is not None and (timestamp <= self.last_timestamp or frame <= self.last_frame):
            self._reset_hold()
            raise ValueError('Stop observations must advance in time and frame')
        if self.last_frame is not None and frame != self.last_frame + 1:
            self._reset_hold()
        self.last_timestamp, self.last_frame = timestamp, frame
        if not satisfied:
            self._reset_hold()
            return False
        if self.first_timestamp is None:
            self.first_timestamp = timestamp
        self.samples += 1
        self.duration_s = timestamp - self.first_timestamp
        return self.passed()

    def summary(self):
        return dict(criterion='elapsed_time_v1', required_s=self.required_s,
                    samples=self.samples, first_timestamp=self.first_timestamp,
                    last_timestamp=self.last_timestamp if self.samples else None,
                    duration_s=self.duration_s,
                    sample_count_20_pass=self.samples >= 20,
                    elapsed_time_pass=self.passed(), status='PASS' if self.passed() else 'FAIL',
                    consecutive_stop_samples=self.samples,
                    stop_start_timestamp_s=self.first_timestamp,
                    stop_end_timestamp_s=self.last_timestamp if self.samples else None,
                    stop_hold_duration_s=self.duration_s,
                    time_tolerance_s=self.time_tolerance_s())
