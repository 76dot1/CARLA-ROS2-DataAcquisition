"""Movement signals remain stable across traffic checks and path updates."""
from math import inf
from unittest.mock import Mock

import carla
import pytest

from collision_avoidance_system.left_turn_signal import LeftTurnSignals, Turn
from collision_avoidance_system.signal_timing import Approach, Aspect, STOP, GREEN, YELLOW, RED, phase_at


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


def test_left_on_red_and_gap_before_entry():
    line = carla.Transform(carla.Location(x=2.8))
    ego = Mock()
    ego.get_location.return_value = carla.Location()
    ego.get_transform.return_value = carla.Transform()
    ego.bounding_box = carla.BoundingBox(carla.Location(), carla.Vector3D(2, 1, 1))
    signals = LeftTurnSignals(None, {})
    signals.distances = [0, 1, 2]
    approach = Approach(-1, 0, axes=2, plan='paired', movements={0: {'straight', 'left'}})
    signals.turns = [Turn(1, 2, (0, 2, 1), line, None, [], [approach])]
    signals.occupied = Mock()

    def sample(t, occupied):
        signals.occupied.return_value = occupied
        return signals.update(None, ego, 0, t, lambda msg: None)

    assert sample(5, False) == 0
    assert sample(28, False) == 0
    assert sample(33.9, False) == 0
    assert sample(34, False) == inf
    assert signals.green and approach.phase(34) == Aspect(RED, left=True)
    assert sample(35, True) == 0 and signals.green
    assert sample(36, False) == 0
    assert sample(38, False) == inf
    ego.get_transform.return_value = carla.Transform(carla.Location(x=1))
    assert sample(43.5, False) == inf and signals.entered
    assert sample(44, False) == inf and not signals.green
    signals.set_route([], [])
    assert signals.active is None and not signals.entered


def test_stop_decision_for_same_red_head_on_left_and_straight():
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
    signals.occupied = Mock(return_value=False)
    control = SimpleNamespace(carla_world=world, ego=ego, signals=Mock(), spd=0,
                              carla_map=road, left_signals=signals, route_changed=False,
                              path_idx=0, signal_stops=[(approach, lane, line)],
                              path_xy=[(2.8, 0)], holding_signal=approach, get_logger=Mock())
    control.signals.stops_for.return_value = [(approach, lane, line)]
    # Wait at the line during through green. The next tick grants a left on red.
    world.get_snapshot.return_value.timestamp.elapsed_seconds = 5
    assert not CollisionMonitorControl.check_red_light(control)
    assert control.left_limit == 0
    world.get_snapshot.return_value.timestamp.elapsed_seconds = 34
    assert not CollisionMonitorControl.check_red_light(control)
    assert control.left_limit == inf and control.holding_signal is None
    signals.turns = []
    assert CollisionMonitorControl.check_red_light(control)
    assert control.holding_signal is approach
    world.get_snapshot.return_value.timestamp.elapsed_seconds = 44
    assert CollisionMonitorControl.check_red_light(control)
