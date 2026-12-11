"""Connect a global route to the precise driving lanes selected in RViz."""

from collections import defaultdict
import math

import carla

from agents.navigation.local_planner import RoadOption
from collision_avoidance_system.lane_geometry import along_distance, coincides, lane_walk
from networkx import NetworkXException


def aligned(a, b):
    return a.get_forward_vector().dot(b.get_forward_vector()) > 0.65


def follows(a, b, tolerance=2.5):
    base, target = a.transform, b.transform
    delta = target.location - base.location
    return (delta.length() <= tolerance and aligned(base, target)
            and delta.dot(base.get_forward_vector()) >= -0.55)


def junction_leg(start, forward):
    """Keep the selected connector through overlapping roads up to its ordinary lane."""
    points = [start]
    step = 'next' if forward else 'previous'
    while points[-1].is_junction:
        options = getattr(points[-1], step)(1.)
        if len(options) != 1 or len(points) > 250:
            return []
        points.append(options[0])
    return points


def label_leg(points):
    if not points:
        return []
    delta = (points[-1].transform.rotation.yaw - points[0].transform.rotation.yaw + 180) % 360 - 180
    action = RoadOption.LEFT if delta < -25 else RoadOption.RIGHT if delta > 25 else RoadOption.LANEFOLLOW
    return [(p, action if p.is_junction else RoadOption.LANEFOLLOW) for p in points]


def overlaps_behind(anchor, sample, forward):
    """A planner sample can fall just past the join on the same lane."""
    delta = sample.transform.location - anchor.transform.location
    return (coincides(anchor.transform, sample.transform, 1.)
            and forward * delta.dot(anchor.transform.get_forward_vector()) < 0)


def trace_lanes(planner, start, goal):
    prefix = junction_leg(start, True)
    suffix = junction_leg(goal, False)
    if not prefix or not suffix:
        return []
    for index, p in enumerate(prefix):
        if coincides(p.transform, goal.transform, 1.2) and follows(p, goal, 1.2):
            return label_leg(prefix[:index + 1] + [goal])
    suffix.reverse()
    a, b = prefix[-1], suffix[0]
    changes = (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT)
    if follows(a, b, 1.2):
        middle = []
    else:
        try:
            middle = planner.trace_route(a.transform.location, b.transform.location)
        except (KeyError, NetworkXException):
            return []
        if not middle:
            return []
        middle = list(middle)
        # Snap the sampled trace to the exact directed endpoints before checking
        # continuity. A grid point just behind the start is never a driving target.
        while middle and overlaps_behind(a, middle[0][0], 1):
            _, action = middle[0]
            if action in changes:
                middle[0] = a, action
                break
            middle.pop(0)
        while middle and overlaps_behind(b, middle[-1][0], -1):
            _, action = middle[-1]
            if action in changes:
                middle[-1] = b, action
                break
            middle.pop()
        if not middle or not follows(a, middle[0][0]) or not follows(middle[-1][0], b):
            return []
    route = label_leg(prefix) + middle + label_leg(suffix)
    # Overlapping connector endpoints can repeat the goal with several
    # maneuver labels. Once at the requested pose there is no further movement.
    while len(route) > 1 and coincides(route[-2][0].transform, goal.transform, .05):
        _, action = route.pop(-2)
        if action in changes:
            route[-1] = goal, action
    for (a, action), (b, next_action) in zip(route, route[1:]):
        if follows(a, b, 3.0):
            continue
        # The global planner marks a lateral jump explicitly. The destination
        # driver replaces it with a gap-checked transition at execution time.
        if action in changes and action == next_action and aligned(a.transform, b.transform):
            continue
        return []
    return route


class LaneSamples:
    """Index driving-lane samples for local pose and heading lookup."""
    def __init__(self, points):
        self.cells = defaultdict(list)
        for tf, wp in points:
            self.cells[self.cell(tf.location)].append((tf, wp))

    @staticmethod
    def cell(location):
        return math.floor(location.x / 10.), math.floor(location.y / 10.)

    def near(self, location):
        x, y = self.cell(location)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                yield from self.cells.get((x + dx, y + dy), ())


def nearby_lanes(points, location, yaw):
    """Match the RViz map-plane click and drag to directed CARLA lane samples."""
    matches = []
    for tf, wp in points:
        distance = math.hypot(tf.location.x - location.x, tf.location.y - location.y)
        alignment = 1. if yaw is None else math.cos(math.radians(tf.rotation.yaw) - yaw)
        if distance <= wp.lane_width / 2 + 3 and alignment >= .5:
            matches.append((distance + wp.lane_width * (1. - alignment), wp))
    lanes = []
    for score, wp in sorted(matches, key=lambda item: item[0]):
        if not any(along_distance(wp, other, 10) is not None or
                   along_distance(other, wp, 10) is not None for _, other in lanes):
            lanes.append((score, wp))
    return lanes


def faces_bearing(wp, bearing):
    return math.cos(math.radians(wp.transform.rotation.yaw) - bearing) >= math.cos(math.pi / 4)


def forward_route(route, bearing):
    """Recognize a through route, allowing a lane change on the same approach."""
    return bool(route) and all(
        action not in (RoadOption.LEFT, RoadOption.RIGHT)
        and faces_bearing(wp, bearing)
        for wp, action in route)


def through_successors(start, goal, bearing):
    """Follow directed lane connections when the global graph proposes a detour."""
    if not faces_bearing(goal, bearing) or not faces_bearing(start, bearing):
        return []
    x, y = math.cos(bearing), math.sin(bearing)
    end = goal.transform.location
    pending = [(start, None)]
    parent = {start.id: None}
    while pending:
        wp, junction_entry = pending.pop()
        tf = wp.transform
        remaining = (end.x - tf.location.x) * x + (end.y - tf.location.y) * y
        if (coincides(wp.transform, goal.transform, 1.25)
                and remaining >= -0.01 and follows(wp, goal, 1.25)):
            points = [goal]
            while wp is not None:
                points.append(wp)
                wp = parent[wp.id]
            return [(p, RoadOption.STRAIGHT if p.is_junction else RoadOption.LANEFOLLOW)
                    for p in reversed(points)]
        if remaining <= 0:
            continue
        for nxt in wp.next(1.):
            delta = nxt.transform.location - tf.location
            if nxt.id in parent or delta.x * x + delta.y * y <= .35 or not faces_bearing(nxt, bearing):
                continue
            entry = junction_entry
            if wp.is_junction or nxt.is_junction:
                if entry is None:
                    entry = tf.rotation.yaw
                turn = (nxt.transform.rotation.yaw - entry + 180) % 360 - 180
                if abs(turn) > 25:
                    continue
            parent[nxt.id] = wp
            pending.append((nxt, entry if nxt.is_junction else None))
    return []


def merge_point_count(target_lane, goal):
    """Allow a shorter transition when the destination is in the adjacent lane."""
    ahead = along_distance(target_lane, goal, 30)
    if ahead is None:
        return 27
    return min(27, max(14, int(ahead) - 2))


def route_from_lane(planner, start, goal):
    route = trace_lanes(planner, start, goal)
    if route or start.is_junction or start.lane_change == carla.LaneChange.NONE:
        return route
    # The global graph can place its only lane-change edge behind the vehicle.
    # Reconnect through a legal adjacent lane with enough forward merging space.
    for permission, neighbor, change in (
        (carla.LaneChange.Left, start.get_left_lane, RoadOption.CHANGELANELEFT),
        (carla.LaneChange.Right, start.get_right_lane, RoadOption.CHANGELANERIGHT),
    ):
        if not start.lane_change & permission:
            continue
        lane = neighbor()
        if (lane is None or lane.is_junction or lane.lane_type != carla.LaneType.Driving
                or lane.lane_id * start.lane_id <= 0):
            continue
        tail = trace_lanes(planner, lane, goal)
        count = merge_point_count(lane, goal)
        if len(tail) < count or any(
                wp.is_junction or action in (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT)
                for wp, action in tail[:count]):
            continue
        return [(start, change), (lane, change)] + tail[1:]
    return []


def continue_course(planner, start, goal, through_bearing):
    route = route_from_lane(planner, start, goal)
    if through_bearing is not None and not forward_route(route, through_bearing):
        return through_successors(start, goal, through_bearing)
    return route


def short_initial_merge(route):
    """Detect an immediate merge without enough approach pavement to complete it."""
    for lane, action in route:
        if lane.is_junction or lane.transform.location.distance(route[0][0].transform.location) > 2:
            return False
        if action in (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT):
            return sum(1 for _ in lane_walk(lane, 16)) < 17
    return False


def short_final_merge(route):
    """Check space between the last merge and the chosen destination."""
    goal = route[-1][0]
    for lane, action in reversed(route):
        if lane.is_junction or lane.transform.location.distance(goal.transform.location) >= 14:
            return False
        if action in (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT):
            distance = along_distance(lane, goal, 14)
            return distance is not None and distance < 13
    return False


def select_connected_route(planner, starts, goals, bearing, prefer_straight):
    pairs = sorted(((a + b, start, goal) for a, start in starts for b, goal in goals),
                   key=lambda item: item[0])
    best = None
    best_rank = None
    exact_start = starts[0][1] if starts and starts[0][0] < 1. and not starts[0][1].is_junction else None
    exact_goal = goals[0][1] if goals and goals[0][0] < 1. and not goals[0][1].is_junction else None
    for endpoint_error, start, goal in pairs:
        if start.transform.location.distance(goal.transform.location) < 2:
            continue
        route = route_from_lane(planner, start, goal)
        straight = prefer_straight and forward_route(route, bearing)
        if prefer_straight and not straight:
            through = through_successors(start, goal, bearing)
            if through:
                route, straight = through, True
        if not route:
            continue
        length = sum(a.transform.location.distance(b.transform.location)
                     for (a, _), (b, _) in zip(route, route[1:]))
        # A neighbouring connector can be equally close to a click but lead
        # around a whole block. Compare the actual directed travel distances.
        rank = (short_initial_merge(route) or short_final_merge(route), prefer_straight and not straight, exact_goal is not None and goal is not exact_goal,
                exact_start is not None and start is not exact_start,
                length + 3. * endpoint_error, endpoint_error)
        if best_rank is None or rank < best_rank:
            best, best_rank = (start, goal, route), rank
    return best


def lane_at_pose(road, pose, candidates):
    """Prefer an overlapping connector that agrees with the vehicle's actual heading."""
    options = [wp for wp in candidates if aligned(pose, wp.transform)
               and wp.transform.location.distance(pose.location) <= wp.lane_width * 0.55]
    if options:
        return min(options, key=lambda wp: wp.transform.location.distance(pose.location))
    lane = road.get_waypoint(pose.location)
    if (lane and aligned(pose, lane.transform)
            and lane.transform.location.distance(pose.location) <= lane.lane_width * 0.65):
        return lane
    return None
