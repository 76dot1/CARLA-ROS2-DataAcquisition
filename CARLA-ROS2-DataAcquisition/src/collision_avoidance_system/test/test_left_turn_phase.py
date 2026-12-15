"""Movement signals remain stable across traffic checks and path updates."""
from math import inf
from unittest.mock import Mock

import carla
import pytest

from collision_avoidance_system.left_turn_signal import LeftTurnSignals, Turn
from collision_avoidance_system.rgb_signal import LampReading
from collision_avoidance_system.signal_timing import Approach, Aspect, JunctionSignals, STOP, GREEN, YELLOW, RED, phase_at


@pytest.mark.parametrize(('incoming_yaw', 'head_y', 'matches_lane', 'visible'), [
    (0, 2, True, True),
    (0, 20, True, False),    # Diagonally ahead of the car
    (90, 0, True, False),    # In front but facing cross traffic
    (0, 0, False, True),    # Head for a parallel approach
])
def test_world_debug_signal_only_on_own_approach(incoming_yaw, head_y, matches_lane, visible):
    pose = carla.Transform()
    line = carla.Transform(carla.Location(), carla.Rotation(yaw=incoming_yaw))
    lane = Mock(transform=line)
    approach = Approach(-1, 0, lanes={0: (lane, line)}, movements={0: {'straight'}})
    head = carla.Location(x=20, y=head_y, z=5)
    net = JunctionSignals.__new__(JunctionSignals)
    net.next_draw = 0
    net.guidance, net.world, net.road = Mock(), Mock(), Mock()
    net.virtual = [(approach, (line.location, head, head))]
    net.stops_for = Mock(return_value=[(approach, lane, line)] if matches_lane else [])
    net.draw_nearby(pose, 1)
    assert net.world.debug.draw_line.called == visible
    net.guidance.draw_nearby.assert_called_once()


@pytest.mark.parametrize(('exit_yaw', 'movement'), [(-90, 'left'), (0, 'straight'), (90, 'right')])
def test_goal_inside_junction_uses_selected_connector(exit_yaw, movement):
    def waypoint(x, yaw, road_id, junction):
        return Mock(road_id=road_id, lane_id=-1, is_junction=junction, junction_id=7,
                    transform=carla.Transform(carla.Location(x=x), carla.Rotation(yaw=yaw)))

    incoming = waypoint(0, 0, 1, False)
    goal = waypoint(1, 0, 2, True)  # The turn has barely begun at the goal.
    exit_lane = waypoint(8, exit_yaw, 2, True)
    goal.next.return_value = [exit_lane]
    exit_lane.next.return_value = []
    other_lane = waypoint(1, 0, 2, True)
    other_lane.lane_id = -2
    goal.get_junction.return_value.get_waypoints.return_value = [
        (other_lane, waypoint(8, 70, 2, True)), (goal, exit_lane)]
    road = Mock()
    road.get_waypoint.side_effect = [incoming, goal]
    approach = Approach(-1, 7, axes=2, plan='paired', movements={0: {'straight', 'left'}})
    signals = LeftTurnSignals(road, {})
    signals.set_route([incoming.transform.location, goal.transform.location],
                      [(approach, incoming, incoming.transform)])
    assert bool(signals.turns) == (movement == 'left')
    assert bool(signals.right_turns) == (movement == 'right')
    if movement == 'left':
        turn, = signals.turns
        assert turn.lights == [approach] and turn.exit == 1
        assert turn.movement == [goal.transform.location]


def test_phase_lengths_and_exclusion():
    for plan, slots, active in (
        ('paired', 2, [Aspect(GREEN)]*28 + [Aspect(YELLOW)]*6 +
         [Aspect(RED, left=True)]*10 + [Aspect(RED, red_amber=True)]*2),
        ('split', 4, [Aspect(GREEN, left=True)]*28 + [Aspect(YELLOW)]*6 +
         [Aspect(RED, red_amber=True)]*2),
        ('general', 2, [Aspect(GREEN)]*40 + [Aspect(YELLOW)]*6 +
         [STOP]*2 + [Aspect(RED, left=True)]*12 + [Aspect(RED, red_amber=True)]*2),
        ('general', 1, [Aspect(GREEN)]*40 + [Aspect(YELLOW)]*6 +
         [STOP]*2 + [Aspect(RED, left=True)]*12 + [Aspect(RED, red_amber=True)]*2 + [STOP]*4),
    ):
        period = len(active) * slots
        for i in range(2 * period * 10):
            now = i / 10
            for slot in range(slots):
                local = (i // 10 - slot * len(active)) % period
                expected = active[local] if local < len(active) else STOP
                assert phase_at(now, slot, slots, 0, plan) == expected


@pytest.mark.parametrize('observation', ['vehicle', 'pedestrian', 'waiting for camera'])
def test_left_arrow_waits_for_continuous_camera_clearance(observation):
    line = carla.Transform(carla.Location(x=2.8))
    pose = carla.Transform()
    box = carla.BoundingBox(carla.Location(), carla.Vector3D(2, 1, 1))
    signals = LeftTurnSignals(None, {})
    signals.distances = [0, 1, 2, 3]
    approach = Approach(-1, 0, axes=2, plan='paired', movements={0: {'straight', 'left'}})
    turn = Turn(1, 3, (0, 2, 1), line, None, [], [approach])
    signals.turns = [turn]
    inspect = Mock()
    arrow_seen = Mock(return_value=False)

    def sample(t, status='clear', index=0):
        inspect.return_value = status
        return signals.update(pose, box, index, t, lambda msg: None, inspect, arrow_seen)

    assert sample(5) == 0
    assert sample(28) == 0
    assert sample(33.9) == 0
    arrow_seen.return_value = True
    assert sample(34) == inf
    assert signals.green and approach.phase(34) == Aspect(RED, left=True)
    assert sample(35, observation) == 0 and signals.green
    assert sample(36) == 0
    assert sample(37.99) == 0
    assert sample(38) == inf
    pose = carla.Transform(carla.Location(x=1))
    assert sample(43.5, index=1) == inf and signals.entered
    arrow_seen.return_value = False
    assert sample(44, index=2) == inf and not signals.green
    assert sample(45, observation, index=2) == 0
    inspect.assert_called_with(turn, 1)
    assert sample(46, index=2) == 0
    assert sample(47.99, index=2) == 0
    assert sample(48, index=2) == inf and not signals.green
    signals.set_route([], [])
    assert signals.active is None and not signals.entered


def test_replanned_midturn_keeps_camera_on_remaining_connector_only():
    from types import SimpleNamespace

    def waypoint(x, y, yaw, junction=True):
        return SimpleNamespace(transform=carla.Transform(carla.Location(x, y), carla.Rotation(yaw=yaw)),
                               is_junction=junction, junction_id=7)

    incoming = waypoint(0, 0, 0, False)
    arc = [waypoint(4, 0, -10), waypoint(12, -4, -40), waypoint(16, -14, -80),
           waypoint(16, -52, -90), waypoint(16, -53, -90)]
    exit_lane = waypoint(16, -54, -90, False)
    divergent = waypoint(20, -53, -90)
    samples = {(w.transform.location.x, w.transform.location.y): w
               for w in [incoming, *arc, exit_lane, divergent]}
    road = SimpleNamespace(get_waypoint=lambda p: samples[p.x, p.y])
    approach = Approach(-1, 7, axes=2, plan='paired', movements={0: {'left'}})
    prior = Turn(1, 5, (7, 0, 0), incoming.transform, incoming,
                 [w.transform.location for w in arc], [approach])
    signals = LeftTurnSignals(road, {})
    signals.turns = [prior]
    signals.distances = [0, 4, 12, 24, 62, 63]
    box = carla.BoundingBox(carla.Location(), carla.Vector3D(2, 1, 1))
    inspect = Mock(return_value='clear')
    arrow_seen = Mock(return_value=True)

    def sample(wp, index, t):
        return signals.update(wp.transform, box, index, t, lambda msg: None, inspect, arrow_seen)

    assert sample(incoming, 0, 34) == 0
    assert sample(arc[0], 1, 36) == inf and signals.entered
    # Even on a large connector the entrance-distance gate must not end monitoring.
    inspect.return_value = 'vehicle'
    arrow_seen.return_value = False
    assert sample(arc[3], 4, 44) == 0
    signals.set_route([w.transform.location for w in [*arc[3:], exit_lane]], [])
    assert sample(arc[3], 0, 45) == 0 and signals.entered and not signals.green
    turn, first = inspect.call_args.args
    assert turn.movement[first:] == [w.transform.location for w in arc[3:]]
    assert turn.movement[first - 1] == arc[2].transform.location
    inspect.return_value = 'clear'
    assert sample(arc[3], 0, 46) == 0
    assert sample(arc[3], 0, 48) == inf and signals.entered
    # Sharing the first point and junction ID is insufficient for a different exit.
    signals.set_route([w.transform.location for w in [arc[3], divergent, exit_lane]], [])
    assert not signals.entered and not signals.turns


@pytest.fixture
def signal_control():
    from types import SimpleNamespace
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl

    approach = Approach(-1, 0, axes=2, plan='paired', movements={0: {'straight', 'left'}})
    line = carla.Transform(carla.Location(x=2.8))
    lane = SimpleNamespace(road_id=3, lane_id=-1)
    turn = Turn(1, 2, (0, 3, -1), line, lane, [], [approach])
    world, ego, road = Mock(), Mock(), Mock()
    ego.get_location.return_value = carla.Location()
    ego.get_transform.return_value = carla.Transform()
    ego.bounding_box = carla.BoundingBox(carla.Location(), carla.Vector3D(2, 1, 1))
    road.get_waypoint.return_value = lane
    signals = LeftTurnSignals(road, {})
    signals.distances = [0, 1, 2]
    signals.turns = [turn]
    control = SimpleNamespace(carla_world=world, ego=ego, signals=Mock(), spd=0,
                              carla_map=road, left_signals=signals, route_changed=False,
                              inspect_left=Mock(return_value='clear'), left_camera_status=None,
                              path_idx=0, signal_stops=[(approach, lane, line)],
                              path_xy=[(2.8, 0)], signal_search=None, signal_camera=SimpleNamespace(frames=[]), signal_gap=None, turn_odometry=[], holding_signal=approach, cleared_signal=None, get_logger=Mock())
    control.signals.stops_for.return_value = [(approach, lane, line)]
    control.measured_gap = Mock(return_value=.79)
    control.line_camera = Mock()
    # The lamp timetable is inaccessible to the ego controller even if it
    # disagrees with the image. Keep one clock value while varying the pixels'
    # interpreted aspect, then jump the clock while retaining the same aspect.
    approach.phase = Mock(side_effect=AssertionError('driver read the signal timetable'))
    control.read_signal = Mock(return_value=LampReading('green'))
    control.has_left_arrow = lambda light: CollisionMonitorControl.has_left_arrow(control, light)
    return control, signals, approach


def test_stop_decision_for_same_red_head_on_left_and_straight(signal_control):
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl
    control, signals, approach = signal_control
    world = control.carla_world
    world.get_snapshot.return_value.timestamp.elapsed_seconds = 5
    assert not CollisionMonitorControl.check_red_light(control)
    assert control.left_limit == 0
    # Keep the route, signal, ego and surveyed geometry identical; moving
    # only the visually measured stripe must change the braking distance.
    from collision_avoidance_system.longitudinal_control import approach_speed
    control.measured_gap.return_value = 6.
    assert not CollisionMonitorControl.check_red_light(control)
    assert control.left_limit == approach_speed(6.)
    control.measured_gap.return_value = None
    world.get_snapshot.return_value.timestamp.elapsed_seconds = 8
    control.read_signal.return_value = None
    assert not CollisionMonitorControl.check_red_light(control)
    assert control.left_limit == 0
    control.read_signal.return_value = LampReading('red', left=True)
    assert not CollisionMonitorControl.check_red_light(control)
    assert control.left_limit == inf and control.holding_signal is None
    signals.turns = []
    assert CollisionMonitorControl.check_red_light(control)
    assert control.holding_signal is approach
    world.get_snapshot.return_value.timestamp.elapsed_seconds = 44
    assert CollisionMonitorControl.check_red_light(control)
    control.read_signal.return_value = None
    assert CollisionMonitorControl.check_red_light(control)
    control.read_signal.return_value = LampReading('green')
    assert not CollisionMonitorControl.check_red_light(control)


@pytest.mark.parametrize('gap', [6., .01, 0., None])
def test_straight_amber_requests_stop_up_to_line(signal_control, gap):
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl
    control, signals, _ = signal_control
    signals.turns = []
    control.spd = 25.
    control.measured_gap.return_value = gap
    assert not CollisionMonitorControl.check_red_light(control)  # through green
    control.read_signal.return_value = LampReading('amber')
    assert CollisionMonitorControl.check_red_light(control)
    assert control.signal_gap == gap


def test_crossed_line_remains_clear_on_amber_and_red(signal_control):
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl
    control, signals, approach = signal_control
    signals.turns = []
    control.measured_gap.return_value = -.01
    control.read_signal.return_value = LampReading('amber')
    assert not CollisionMonitorControl.check_red_light(control)
    for reading in (LampReading('amber'), None, LampReading('red')):
        control.read_signal.return_value = reading
        control.measured_gap.return_value = None
        assert not CollisionMonitorControl.check_red_light(control)
    # A different regulated entrance gets its own decision, even within the
    # same junction. A pass must not grant permission at the next signal.
    other = Approach(-2, approach.junction)
    _, lane, line = control.signal_stops[0]
    control.signal_stops = [(other, lane, line)]
    control.signals.stops_for.return_value = control.signal_stops
    assert CollisionMonitorControl.check_red_light(control)


def test_late_amber_brakes_even_with_planner_throttle():
    from collision_avoidance_system.longitudinal_control import LongitudinalControl
    controller = LongitudinalControl()
    controller.effort = .4
    throttle, brake = controller.step(.4, 0., 25., 0., .1, signal_approach=True, stop_gap=2.)
    assert throttle == 0 and brake == 1.
    throttle, brake = controller.step(.4, 0., 25., 25., .1)
    assert throttle > 0 and brake == 0.
    assert controller.step(.4, 0., 25., 0., .1, emergency=True) == (0., 1.)


def test_front_rgb_permission_follows_pixels_even_when_world_clock_disagrees():
    import cv2
    import numpy as np
    from collision_avoidance_system.front_signal import FrontSignalCamera

    from types import SimpleNamespace
    sensor = SimpleNamespace(attributes={'fov': '90'})
    sensor.listen = lambda callback: setattr(sensor, 'deliver', callback)
    camera = FrontSignalCamera(sensor)
    light = Approach(-1, 0, axes=2, plan='paired', movements={0: {'straight', 'left'}})
    uv = [(305 + i*10, 140) for i in range(4)]
    dark = np.full((384, 640, 3), 190, np.uint8)
    dark[133:148, 293:348] = 12

    def observe(frame, stamp, pixels):
        height, width = pixels.shape[:2]
        sensor.deliver(SimpleNamespace(width=width, height=height, timestamp=stamp, frame=frame,
                                       raw_data=cv2.cvtColor(pixels, cv2.COLOR_BGR2BGRA).tobytes()))
        return camera.observe(stamp)

    red = dark.copy()
    cv2.circle(red, tuple(uv[0]), 4, (0, 0, 210), -1)
    assert light.phase(5).through == GREEN
    assert observe(50, 5., red) == LampReading('red')
    green = dark.copy()
    cv2.circle(green, tuple(uv[3]), 4, (0, 210, 0), -1)
    assert light.phase(40).through == RED
    assert observe(400, 40., green) is None
    assert observe(401, 40.1, green) == LampReading('green')
    assert observe(402, 40.2, dark) is None
    assert observe(403, 40.3, green) is None
    assert observe(404, 40.4, green) == LampReading('green')
    assert camera.observe(41.) is None
    assert observe(405, 40.5, red) == LampReading('red')
    # A later exposure arrived while processing the 40.4s decision tick.
    assert camera.observe(40.4) == LampReading('green')


def test_red_search_advances_until_paint_or_junction_boundary(signal_control):
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl
    control, signals, light = signal_control
    signals.turns = []
    _, lane, entrance = control.signal_stops[0]
    control.signal_stops = [(light, lane, carla.Transform(carla.Location(x=29.)))]
    control.carla_world.get_snapshot.return_value.timestamp.elapsed_seconds = 2.
    control.turn_odometry.append((2., carla.Transform()))
    control.read_signal.return_value = LampReading('red')
    control.measured_gap.return_value = None
    assert CollisionMonitorControl.check_red_light(control)
    assert control.signal_speed == 6.
    control.read_signal.return_value = None
    control.signal_camera.frames = [Mock(timestamp=2.2)]
    control.carla_world.get_snapshot.return_value.timestamp.elapsed_seconds = 2.3
    assert CollisionMonitorControl.check_red_light(control)
    assert control.signal_speed == 6.
    control.carla_world.get_snapshot.return_value.timestamp.elapsed_seconds = 2.8
    control.turn_odometry.append((2.8, carla.Transform()))
    assert CollisionMonitorControl.check_red_light(control)
    assert control.signal_speed == 0.
    control.read_signal.return_value = LampReading('red')
    control.measured_gap.return_value = 9.
    assert CollisionMonitorControl.check_red_light(control)
    assert control.signal_speed == 6.
    control.measured_gap.return_value = .7
    assert CollisionMonitorControl.check_red_light(control)
    assert control.signal_speed == 0.
    control.measured_gap.return_value = None
    control.signal_stops = [(light, lane, entrance)]
    assert CollisionMonitorControl.check_red_light(control)
    assert control.signal_speed == 0.


def test_search_releases_residual_brake_at_crawl_speed_but_keeps_emergency():
    from collision_avoidance_system.longitudinal_control import LongitudinalControl
    control = LongitudinalControl()
    control.effort = -.3
    _, brake = control.step(0., 0., 6., 6., .1, signal_approach=True, seeking_line=True)
    assert brake == 0.
    assert control.step(0., 0., 6., 0., .1, emergency=True, seeking_line=True) == (0., 1.)


def test_red_search_ramps_cruising_speed_down(signal_control):
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl
    control, signals, light = signal_control
    signals.turns = []
    _, lane, _ = control.signal_stops[0]
    control.signal_stops = [(light, lane, carla.Transform(carla.Location(x=29.)))]
    control.measured_gap.return_value = None
    control.read_signal.return_value = LampReading('red')
    control.spd = 15.
    for now, expected in [(0., 15.), (2., 11.4), (5., 6.)]:
        control.carla_world.get_snapshot.return_value.timestamp.elapsed_seconds = now
        control.turn_odometry.append((now, carla.Transform()))
        assert CollisionMonitorControl.check_red_light(control)
        assert control.signal_speed == pytest.approx(expected)
