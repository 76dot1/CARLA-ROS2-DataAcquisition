"""Gap checks and return trajectory on the straight merge approach."""
import math

from collision_avoidance_system.lane_geometry import coincides


class GapObservation:
    """Require an uninterrupted two-second observation before lateral movement."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.lane = self.since = None

    def update(self, lane, now, clear):
        if not clear or self.lane is None or not coincides(self.lane, lane, 5.):
            self.reset()
        if not clear:
            return False
        if self.since is None:
            self.since = now
        self.lane = lane
        return now - self.since >= 2.


def lateral_offset(pose, lane):
    delta = pose.location - lane.transform.location
    right = lane.transform.get_right_vector()
    return delta.x * right.x + delta.y * right.y


def return_path(pose, source, route, final_offset=0.):
    """Match current heading, then ease lateral position and slope to zero."""
    offset = lateral_offset(pose, source)
    yaw_error = (pose.rotation.yaw - source.transform.rotation.yaw + 180) % 360 - 180
    slope = math.tan(math.radians(yaw_error))
    points = [pose.location]
    distance = 0.0
    previous = source.transform.location
    for wp in [source] + route:
        center = wp.transform.location
        distance += previous.distance(center)
        previous = center
        if distance < 2.0:
            continue  # The steering controller needs a target ahead of the ego.
        t = min(1.0, distance / 18.0)
        blend = 1 - t**3 * (10 - 15*t + 6*t*t)
        tangent = t * (1-t)**3 * (1 + 3*t)
        side = final_offset + (offset-final_offset)*blend + 18*slope*tangent
        points.append(center + wp.transform.get_right_vector() * side)
    return points
