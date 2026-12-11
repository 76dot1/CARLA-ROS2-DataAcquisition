"""Exercise directed junction endpoints without starting a simulation."""
import math
from unittest.mock import Mock

import carla
from agents.navigation.local_planner import RoadOption
from geometry_msgs.msg import Pose, Quaternion
from drive_to import maneuver
from indicators import turn_indicators

from directed_route import LaneSamples, continue_course, lane_at_pose, nearby_lanes, route_from_lane, select_connected_route, trace_lanes
from route_picker import RoutePicker, carla_yaw


class Waypoint:
    def __init__(self, x, yaw, road, junction=False):
        self.transform = carla.Transform(carla.Location(x=x), carla.Rotation(yaw=yaw))
        self.id, self.section_id, self.s = id(self), 0, x
        self.road_id, self.lane_id = road, -1
        self.junction_id = road if junction else -1
        self.lane_width, self.is_junction = 3.5, junction
        self.lane_change = carla.LaneChange.NONE
        self.ahead, self.behind = [], []

    def next(self, distance):
        return self.ahead

    def previous(self, distance):
        return self.behind


class Planner:
    def __init__(self, route):
        self.route = [(wp, RoadOption.LANEFOLLOW) for wp in route]
        self.queries = []

    def trace_route(self, start, goal):
        self.queries.append((start.x, goal.x))
        return self.route


def test_merge_marker_on_previous_road_survives_until_gap_checked_change():
    change = RoadOption.CHANGELANELEFT
    source, target = Waypoint(0, 0, 7), Waypoint(5, 0, 8)
    current, neighbor = Waypoint(65, 0, 8), Waypoint(65, 0, 8)
    target.lane_id = neighbor.lane_id = -2
    neighbor.lane_type = carla.LaneType.Driving
    current.get_left_lane = lambda: neighbor
    route = [(source, change), (target, change), (neighbor, RoadOption.LANEFOLLOW)]
    assert maneuver(route, current)[:2] == ('left', change)
    # A lane on a later leg across an intersection cannot authorize this merge.
    route.insert(2, (Waypoint(15, 0, 9, junction=True), RoadOption.STRAIGHT))
    assert maneuver(route, current)[0] == 'off'


def test_junction_endpoints_keep_the_selected_lane():
    start = Waypoint(0, 0, 1, True)
    entry, exit_ = Waypoint(1, 0, 2), Waypoint(3, 0, 2)
    goal = Waypoint(4, 0, 3, True)
    start.ahead, goal.behind = [entry], [exit_]
    planner = Planner([entry, exit_])
    result = trace_lanes(planner, start, goal)
    assert planner.queries == [(1, 3)]
    assert result[0][0] is start and result[-1][0] is goal
    opposite = Waypoint(0, 180, 4, True)
    assert lane_at_pose(None, start.transform, [opposite, start]) is start


def test_disconnected_or_backward_segment_is_rejected():
    a, b = Waypoint(0, 0, 1), Waypoint(3, 0, 1)
    assert not trace_lanes(Planner([Waypoint(0, 180, 2), b]), a, b)
    assert not trace_lanes(Planner([a, Waypoint(10, 0, 2), b]), a, b)


def test_east_drag_is_a_direction():
    assert carla_yaw(Quaternion(w=1.0)) == 0
    assert carla_yaw(Quaternion(w=2.0)) == 0
    assert math.isclose(carla_yaw(Quaternion(z=.5, w=.5)), -math.pi / 2)
    assert carla_yaw(Quaternion(w=0.0)) is None
    east, turn = Waypoint(2, 0, 1), Waypoint(.5, 48, 2)
    points = [Waypoint(0, -90, 3), Waypoint(0, 180, 4), Waypoint(3, 0, 1), east, turn]
    matches = nearby_lanes([(p.transform, p) for p in points], carla.Location(), 0)
    assert {wp for _, wp in matches} == {east, turn}


def test_invalid_start_then_retry_on_an_elevated_lane():
    lane = Waypoint(2, 0, 4)
    lane.transform = carla.Transform(carla.Location(x=2, z=10))
    picker = RoutePicker.__new__(RoutePicker)
    picker.lanes = LaneSamples([(lane.transform, lane)])
    picker.mark, picker.show_route = Mock(), Mock()
    header = Mock(frame_id='map')
    pose = Pose()
    pose.position.x = 2.1
    pose.orientation = Quaternion(z=1.0)
    picker.select(header, pose, True)
    assert picker.start is None and picker.needs_start_retry
    pose.orientation = Quaternion(w=1.0)
    picker.select(header, pose, False)
    assert picker.mark.call_args.args[1] == 'Select the start lane again first'
    picker.select(header, pose, True)
    assert picker.mark.call_args.args[1] == 'START'
    assert picker.start[0].z == 10 and picker.start[2][0][1] is lane
    assert not picker.needs_start_retry


def test_prefer_connected_through_lane_over_a_closer_turn():
    a, b, end = Waypoint(0, 0, 1), Waypoint(.5, 0, 2), Waypoint(3, 0, 3)
    intersection = Waypoint(1, 0, 4, True)

    class OverlappingRoads:
        def trace_route(self, start, goal):
            if start.x == 0:
                return [(a, RoadOption.LANEFOLLOW), (intersection, RoadOption.RIGHT),
                        (end, RoadOption.LANEFOLLOW)]
            return [(b, RoadOption.LANEFOLLOW), (end, RoadOption.LANEFOLLOW)]

    planner = OverlappingRoads()
    starts, goals = [(0., a), (1., b)], [(0., end)]
    assert select_connected_route(planner, starts, goals, 0, True)[0] is b
    assert select_connected_route(planner, starts, goals, 0, False)[0] is a
    # A turn is still reachable if none of the selected lanes connects straight.
    assert select_connected_route(planner, starts[:1], goals, 0, True)[0] is a


def test_replanning_a_through_route_follows_real_successors():
    start, mid, exit_, goal = (Waypoint(0, 0, 1), Waypoint(1, 0, 2, True),
                               Waypoint(2, 0, 3), Waypoint(3, 0, 3))
    turn = Waypoint(1, 35, 4, True)
    planner = Planner([start, turn, goal])
    planner.route[1] = turn, RoadOption.RIGHT
    assert continue_course(planner, start, goal, None)
    start.ahead, turn.ahead = [turn], [exit_]
    assert not continue_course(planner, start, goal, 0)
    start.ahead.append(mid)
    mid.ahead = [exit_]
    assert [wp for wp, _ in continue_course(planner, start, goal, 0)] == [start, mid, exit_, goal]


def test_overlapping_planner_samples_do_not_reverse_the_path():
    start, goal = Waypoint(0, 0, 1), Waypoint(3, 0, 1)
    planner = Planner([Waypoint(-.5, 0, 1), Waypoint(1.5, 0, 1), Waypoint(3.5, 0, 1)])
    assert [wp.transform.location.x for wp, _ in trace_lanes(planner, start, goal)] == [0, 1.5, 3]


def test_trim_submetre_endpoint_overlap_before_direction_checks():
    start, goal = Waypoint(0, 0, 1), Waypoint(4, 0, 1)
    planner = Planner([Waypoint(x, 0, 1) for x in (-.74, .14, 1.14, 2.14, 3.14, 4.74)])
    assert [round(wp.transform.location.x, 2) for wp, _ in trace_lanes(planner, start, goal)] == [0, .14, 1.14, 2.14, 3.14, 4]
    # A discontinuity beyond the trimmed sample must still reject this trace.
    planner.route = [(Waypoint(x, 0, 1), RoadOption.LANEFOLLOW) for x in (-.74, 9., 4.74)]
    assert not trace_lanes(planner, start, goal)


def test_endpoint_clipping_retains_the_gap_checked_lane_change():
    start, goal = Waypoint(0, 0, 1), Waypoint(5, 0, 1)
    goal.transform = carla.Transform(carla.Location(x=5, y=3.5))
    first, last = Waypoint(-.74, 0, 1), Waypoint(5.8, 0, 1)
    last.transform = carla.Transform(carla.Location(x=5.8, y=3.5))
    planner = Planner([])
    change = RoadOption.CHANGELANERIGHT
    planner.route = [(first, change), (last, change)]
    route = trace_lanes(planner, start, goal)
    assert route[-2:] == [(start, change), (goal, change)]


def test_merge_after_the_global_lane_change_edge():
    start = Waypoint(0, 0, 1)
    start.lane_change = carla.LaneChange.Left
    target = [Waypoint(i, 0, 1) for i in range(40)]
    for w in target:
        w.lane_id, w.lane_type = -2, carla.LaneType.Driving
        w.transform.location = carla.Location(x=w.transform.location.x, y=3.5)
    start.get_left_lane = lambda: target[0]
    start.get_right_lane = lambda: None

    class Graph:
        def trace_route(self, a, b):
            return [(w, RoadOption.LANEFOLLOW) for w in target] if a.y > 3 else []

    route = route_from_lane(Graph(), start, target[-1])
    assert route[:2] == [(start, RoadOption.CHANGELANELEFT), (target[0], RoadOption.CHANGELANELEFT)]
    assert route[-1][0] is target[-1]
    start.lane_change = carla.LaneChange.NONE
    assert not route_from_lane(Graph(), start, target[-1])


def test_defer_lane_change_beyond_a_straight_junction():
    from drive_to import maneuver

    start, junction, next_road = Waypoint(0, 0, 1), Waypoint(10, 0, 2, True), Waypoint(20, 0, 3)
    route = [(start, RoadOption.LANEFOLLOW), (junction, RoadOption.STRAIGHT),
             (next_road, RoadOption.CHANGELANELEFT)]
    assert maneuver(route, start)[0] == 'off'
    assert maneuver(route[2:], next_road)[0] == 'left'


def test_turn_lamps_follow_route_metres_and_only_the_next_junction():
    follow, straight = RoadOption.LANEFOLLOW, RoadOption.STRAIGHT
    route = [(Waypoint(x, 0, 1), follow) for x in (0, 40, 41, 193)]
    route += [(Waypoint(241, 0, 2, True), RoadOption.LEFT), (Waypoint(248, -85, 2, True), follow),
              (Waypoint(250, -90, 3), follow), (Waypoint(260, -90, 4, True), straight),
              (Waypoint(270, -90, 5), follow), (Waypoint(289, -90, 6, True), follow),
              (Waypoint(295, 0, 6, True), follow), (Waypoint(303, 0, 7), follow)]
    assert turn_indicators(route) == ['off', 'off', 'left', 'left', 'left', 'left',
                                      'off', 'off', 'right', 'right', 'right', 'off']


def test_merge_on_a_continuous_approach_can_start_before_the_road_id_changes():
    from drive_to import maneuver

    a, b, c = Waypoint(0, 0, 1), Waypoint(1, 0, 1), Waypoint(2, 0, 2)
    a.ahead, b.ahead = [b], [c]
    route = [(a, RoadOption.LANEFOLLOW), (b, RoadOption.LANEFOLLOW), (c, RoadOption.CHANGELANELEFT)]
    assert maneuver(route, a)[0] == 'left'
    b.is_junction = True
    assert maneuver(route, a)[0] == 'off'


def test_merge_rejoins_the_selected_forward_lane_and_keeps_its_destination():
    from drive_to import rejoin_route

    crossing = Waypoint(10, 90, 2, True)
    before, end, after, goal = (Waypoint(x, 0, 1) for x in (8, 10, 11, 18))
    route = [(w, RoadOption.LANEFOLLOW) for w in (before, crossing, after, goal)]
    joined = rejoin_route(end, route)
    assert [w for w, _ in joined] == [end, after, goal]


def test_ambiguous_junction_click_uses_the_shorter_reachable_course(monkeypatch):
    start = Waypoint(0, 0, 1)
    first, second = Waypoint(10, 0, 2, True), Waypoint(11, 0, 3, True)
    block = Waypoint(40, 180, 4)
    def traces(planner, a, goal):
        points = [a, block, goal] if goal is first else [a, goal]
        return [(w, RoadOption.LANEFOLLOW) for w in points]
    monkeypatch.setattr('directed_route.route_from_lane', traces)
    _, goal, _ = select_connected_route(None, [(0., start)], [(0., first), (1., second)], 0., False)
    assert goal is second


def test_recover_an_aligned_connector_when_nearest_lane_crosses_it():
    from types import SimpleNamespace
    along, across = Waypoint(10.2, 0, 2, True), Waypoint(9.9, 90, 3, True)
    road = SimpleNamespace(get_waypoint=lambda pos: across)
    pose = carla.Transform(carla.Location(x=9.9))
    samples = LaneSamples([(wp.transform, wp) for wp in (along, across)])
    assert lane_at_pose(road, pose, []) is None
    assert lane_at_pose(road, pose, (wp for _, wp in samples.near(pose.location))) is along


def test_native_head_uses_the_aspect_at_exposure_when_actor_state_has_advanced():
    import numpy as np
    from types import SimpleNamespace
    from collision_avoidance_system.signal_timing import Approach
    from traffic_heads import NativeHead, TrafficHeads

    camera = Mock(attributes={'fov': '90'})
    camera.get_transform.return_value = carla.Transform()
    camera.parent.get_location.return_value = carla.Location()
    head = NativeHead(Mock(), carla.Location(x=20.), [])
    approach = Approach(-1, 1, axes=2, plan='general', movements={0: {'straight', 'left'}})
    # A late frame may be rendered while the native head is already green.
    head.light.get_state.return_value = carla.TrafficLightState.Green
    heads = TrafficHeads.__new__(TrafficHeads)
    heads.road, heads.world = Mock(), Mock()
    heads.world.cast_ray.return_value = []
    heads.camera, heads.ego, heads.fov = camera, camera.parent, 90.
    heads.virtual, heads.heads = [], [head]
    heads.network = SimpleNamespace(by_native={head.light.id: approach},
                                    stops_for=lambda lane: [(approach, None, None)])
    red, amber, green = (45, 47, 255), (16, 172, 255), (76, 255, 45)
    for stamp, enabled in ((59.9, (True, False, True)), (60., (True, True, False)),
                           (61.9, (True, True, False)), (62., (True, False, False))):
        scene = np.zeros((480, 640, 4), dtype=np.uint8)
        heads.render(scene, stamp)
        lit = tuple(tuple(scene[240, 320 + round(k * 3), :3]) == color
                    for k, color in zip((-3.9, -1.3, 1.3), (red, amber, green)))
        assert lit == enabled
