"""Comfort limits for the CARLA autonomous longitudinal actuators."""

from math import sqrt


STOP_LINE_MARGIN = 0.8


def stop_line_gap(vehicle_pose, bounding_box, stop_pose):
    """Signed distance from the front of the vehicle to the stop-line plane."""
    forward = stop_pose.get_forward_vector()
    return min(
        (stop_pose.location.x - vertex.x) * forward.x
        + (stop_pose.location.y - vertex.y) * forward.y
        for vertex in bounding_box.get_world_vertices(vehicle_pose)
    )


def approach_speed(gap):
    """Approach the line at walking speed, then hold the brake."""
    remaining = gap - STOP_LINE_MARGIN
    if remaining <= 0.0:
        return 0.0
    braking_speed = sqrt(2.0 * 0.75 * remaining) * 3.6
    return min(braking_speed, max(1.1, 1.30 * remaining))


class LongitudinalControl:
    def __init__(self):
        self.effort = 0.0

    def step(self, raw_throttle, raw_brake, speed, target, elapsed, emergency=False, signal_approach=False, stop_gap=None, seeking_line=False):
        if emergency:
            self.effort = -1.0
            return 0.0, 1.0

        overspeed = (speed - target) / 3.6
        if raw_brake > 0.0:
            desired = -min(0.38, 0.20 + 0.10 * speed / 3.6)
        elif signal_approach and overspeed > 0.04:
            desired = -min(0.38, (overspeed - 0.04) * 0.35)
        elif overspeed > 0.25:
            desired = -min(0.22, (overspeed - 0.25) * 0.14)
        else:
            # Small launches, with enough pedal travel to maintain the cruise speed.
            throttle_limit = min(0.52, 0.23 + 0.014 * speed)
            if signal_approach:
                throttle_limit = 0.45 if speed < 4 and target > speed + 0.5 else min(throttle_limit, 0.30)
            desired = min(throttle_limit, raw_throttle)
            if signal_approach and speed < 1.0 and target > speed + 0.5:
                desired = max(desired, 0.36)

        # Limit pedal changes per simulated second. Coast between pedals.
        elapsed = min(0.2, max(0.0, elapsed))
        braking_rate = 0.50 if raw_brake > 0.0 or signal_approach else 0.28
        rate = 0.38 if desired > self.effort else braking_rate
        limit = rate * elapsed
        self.effort += max(-limit, min(limit, desired - self.effort))
        if seeking_line and raw_brake == 0. and target > 0.:
            # While rolling toward a distant stripe, release the pedal as speed
            # converges. A negative effort held through the slew ramp can stop
            # the car completely before the planner requests throttle again.
            self.effort = max(self.effort, -min(.09, .05 * max(0., overspeed)))
        if stop_gap is not None and speed > .5:
            # A late restrictive aspect can require more braking than the
            # comfort ramp can deliver. Scope the extra pedal to this hold.
            required_deceleration = (speed / 3.6)**2 / (2 * max(.05, stop_gap - STOP_LINE_MARGIN))
            if required_deceleration > 1.5:
                extra_brake = min(1., (required_deceleration - 1.5) / 3.5)
                self.effort = min(0., self.effort)
                return 0., max(-self.effort, extra_brake)
        return max(0.0, self.effort), max(0.0, -self.effort)


def turn_speed_profile(points, cruise_speed, corner_speed):
    """Build a distance-based speed envelope for bends along the route."""
    from bisect import bisect_left, bisect_right
    from math import atan2, hypot, pi

    if not points:
        return []
    distances = [0.0]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        distances.append(distances[-1] + hypot(x1 - x0, y1 - y0))

    bends = []
    for index, (x, y) in enumerate(points):
        before = max(0, bisect_right(distances, distances[index] - 5.0) - 1)
        after = min(len(points) - 1, bisect_left(distances, distances[index] + 5.0))
        if min(distances[index] - distances[before], distances[after] - distances[index]) < 2.5:
            continue
        xb, yb = points[before]
        xa, ya = points[after]
        change = (atan2(ya - y, xa - x) - atan2(y - yb, x - xb) + pi) % (2 * pi) - pi
        if abs(change) > pi / 10:
            bends.append(distances[index])

    if not bends:
        return [cruise_speed] * len(points)

    cruise_squared = (cruise_speed / 3.6) ** 2
    corner_squared = (corner_speed / 3.6) ** 2
    speed_range = cruise_squared - corner_squared
    if speed_range <= 0:
        return [cruise_speed] * len(points)

    # Blend squared speed so the planned deceleration starts and ends at zero.
    braking_length = 1.5 * speed_range / (2 * 0.55)
    exit_acceleration = 1.45  # m/s² along the outgoing straight
    profile = []
    for distance in distances:
        index = bisect_left(bends, distance)
        approach = (bends[index] - distance) / braking_length if index < len(bends) else 1.0
        blend = min(1.0, approach)
        easing = blend * blend * (3.0 - 2.0 * blend)
        limit_squared = corner_squared + easing * speed_range
        if index:
            since_bend = distance - bends[index - 1]
            # Ramp acceleration over the first two metres of the exit.
            ramp = min(2.0, since_bend)
            effective_distance = since_bend - ramp + ramp * ramp / 4.0
            limit_squared = min(limit_squared, corner_squared + 2 * exit_acceleration * effective_distance)
        profile.append(sqrt(limit_squared) * 3.6)
    return profile


def interpolate_route_speed(position, points, speeds, index):
    """Interpolate the cap between adjacent points using the car's projection."""
    x, y = position
    closest_distance = float('inf')
    speed = speeds[index]
    for start in (index - 1, index):
        if not 0 <= start < len(points) - 1:
            continue
        x0, y0 = points[start]
        x1, y1 = points[start + 1]
        dx, dy = x1 - x0, y1 - y0
        length_squared = dx * dx + dy * dy
        if length_squared == 0.0:
            continue
        fraction = min(1.0, max(0.0, ((x - x0) * dx + (y - y0) * dy) / length_squared))
        distance = (x - x0 - fraction * dx) ** 2 + (y - y0 - fraction * dy) ** 2
        if distance < closest_distance:
            closest_distance = distance
            speed = speeds[start] + fraction * (speeds[start + 1] - speeds[start])
    return speed


def painted_lines(road_map):
    import math
    import xml.etree.ElementTree as ET

    from .lane_geometry import LaneIndex
    # Decode OpenDRIVE's road-local (s,t) object coordinates once. The
    # runtime index contains only world poses and painted lane crossings.
    lines = LaneIndex()
    for road in ET.fromstring(road_map.to_opendrive()).findall('road'):
        ids = {int(n.get('id')) for n in road.findall('./lanes/laneSection/*/lane')}
        for line in road.findall('./objects/object[@name="StopLine"]'):
            s, t = float(line.get('s')), float(line.get('t'))
            span = abs(math.sin(float(line.get('hdg'))) * float(line.get('length'))) / 2
            for side in (-1, 1):
                edge = 0.
                for lane in sorted((i for i in ids if side*i > 0), key=abs):
                    wp = road_map.get_waypoint_xodr(int(road.get('id')), lane, s)
                    if wp is None:
                        continue
                    center = side * (edge + wp.lane_width / 2)
                    edge += wp.lane_width
                    if abs(center-t) <= span:
                        lines.add(wp, wp)
    return lines


def intersection_stop_pose(stop, road_map, lines):
    """Use the nearest painted line on the incoming lane, or its junction entrance."""
    from .lane_geometry import lane_walk
    if lines:
        candidates = [mark for backward in (False, True)
                      for sample in lane_walk(stop, 14, 2., backward)
                      for mark in lines.matches(sample)]
        if candidates:
            return min(candidates, key=lambda w: w.transform.location.distance(stop.transform.location)).transform
    waypoint = stop
    for _ in range(30):
        following = waypoint.next(0.4)
        if len(following) != 1 or following[0].is_junction:
            return waypoint.transform
        waypoint = following[0]
    return stop.transform
