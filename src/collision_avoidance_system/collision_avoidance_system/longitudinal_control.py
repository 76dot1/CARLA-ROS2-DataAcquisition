"""Comfort limits for the CARLA autonomous longitudinal actuators."""

from math import sqrt


def approach_speed(distance):
    """Speed limit in km/h with a 8 m standstill margin at a red signal."""
    return sqrt(2.0 * 0.95 * max(0.0, distance - 8.0)) * 3.6


class LongitudinalControl:
    def __init__(self):
        self.effort = 0.0

    def step(self, raw_throttle, raw_brake, speed, target, elapsed, emergency=False):
        if emergency:
            self.effort = -1.0
            return 0.0, 1.0

        overspeed = (speed - target) / 3.6
        if raw_brake > 0.0:
            desired = -min(0.38, 0.20 + 0.10 * speed / 3.6)
        elif overspeed > 0.25:
            desired = -min(0.38, (overspeed - 0.25) * 0.18)
        else:
            # Small launches, with enough pedal travel to maintain the cruise speed.
            throttle_limit = min(0.85, 0.28 + 0.025 * speed)
            desired = min(throttle_limit, raw_throttle)

        # Limit pedal changes per simulated second. Coast between pedals.
        elapsed = min(0.2, max(0.0, elapsed))
        rate = 0.38 if desired > self.effort else 0.60
        limit = rate * elapsed
        self.effort += max(-limit, min(limit, desired - self.effort))
        return max(0.0, self.effort), max(0.0, -self.effort)
