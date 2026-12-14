"""Audit complete signal cycles against the lane exits on installed maps."""
from itertools import groupby
import math
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import carla
import pytest

from collision_avoidance_system.signal_timing import (
    GREEN, RED, YELLOW, STOP, PHASES, JunctionSignals, phase_at, slot_timing,
)


MAPS = Path(os.environ.get('CARLA_ROOT', '')) / 'CarlaUE4/Content/Carla/Maps/OpenDrive'


def test_removed_signal_hides_only_parts_of_its_own_assembly():
    from collision_avoidance_system.native_signal_visibility import native_signal_part_ids

    anchor = carla.Transform(carla.Location(x=8.))
    other = carla.Transform(carla.Location(x=10.))
    def part(index, name, pose):
        return SimpleNamespace(id=index, name=name, transform=pose)

    objects = {
        carla.CityObjectLabel.TrafficLight: [part(1, 'A_TrafficLight_0', anchor),
                                            part(2, 'B_TrafficLight_0', other)],
        carla.CityObjectLabel.Poles: [part(3, 'A_Poles_1', anchor), part(4, 'Street_Poles_1', anchor),
                                     part(5, 'B_Poles_1', other)],
    }
    world = SimpleNamespace(get_environment_objects=objects.__getitem__)
    light = SimpleNamespace(get_transform=lambda: anchor)
    assert native_signal_part_ids(world, [light]) == {1, 3}


def test_native_and_virtual_approaches_use_the_same_four_lens_geometry():
    from collision_avoidance_system.signal_timing import Approach
    from collision_avoidance_system.world_signal import LENS_PITCH

    line = carla.Transform()
    lane = SimpleNamespace(transform=line)
    def approach(index, native):
        return Approach(index, 1, lanes={0: (lane, line)}, native=native,
                        movements={0: {'straight', 'left'}})

    net = JunctionSignals.__new__(JunctionSignals)
    native, virtual, unsigned = approach(0, {10: object()}), approach(1, {}), approach(2, {})
    net.virtual = [(a, (None, None, carla.Location(x=20, z=5))) for a in (native, virtual)]
    for a in (native, virtual):
        a.phase = Mock(side_effect=AssertionError('Geometry must not read the aspect'))
        red, amber, arrow, green = net.signal_face(a)
        assert red.y < amber.y < arrow.y < green.y
        assert amber.y - red.y == pytest.approx(LENS_PITCH)
    assert net.signal_face(unsigned) is None


def test_cantilever_ends_at_housing_edge_before_the_inactive_lenses():
    from collision_avoidance_system.signal_timing import STOP
    from collision_avoidance_system.world_signal import draw_signal, lens_centers

    debug = Mock()
    line = carla.Transform()
    head, mast, pole = (carla.Location(20, 0, 5), carla.Location(20, 4, 5),
                        carla.Location(20, 4, 0))
    draw_signal(debug, line, (pole, mast, head), STOP, .3)
    support = [call for call in debug.draw_line.call_args_list if call.args[0] == mast]
    assert len(support) == 1
    assert support[0].args[1].y > lens_centers(line, head)[-1].y


@pytest.mark.parametrize('path', sorted(MAPS.glob('*.xodr')), ids=lambda p: getattr(p, 'stem', ''))
def test_real_junction_cycles(path):
    road = carla.Map(path.stem, path.read_text())
    world = Mock()
    world.get_actors.return_value.filter.return_value = []
    net = JunctionSignals(world, road)
    for _, entrances in groupby(net.approaches, key=lambda a: a.junction):
        entrances = list(entrances)
        first = entrances[0]
        _, cycle = slot_timing(first.plan, first.protected_slots)
        assert all(a.protected_slots == first.protected_slots for a in entrances)
        phases = [[a.phase(t-first.offset) for t in range(cycle)] for a in entrances]
        for a, states in zip(entrances, phases):
            left = any('left' in directions for directions in a.movements.values())
            expected = sum(d for d, state in PHASES[a.plan] if state.left)
            assert sum(s.left for s in states) == (expected if left else 0)
            assert sum(s.red_amber for s in states) == (2 if left else 0)
            straight = any('straight' in exits for exits in a.movements.values())
            assert any(s.through == GREEN for s in states) == straight
            assert sum(s.through == YELLOW for s in states) == (6 if straight else 0)
        for states in zip(*phases):
            active = {a.axis for a, s in zip(entrances, states) if s.through != RED or s.left}
            assert len(active) <= 1


@pytest.mark.parametrize('path', sorted(MAPS.glob('*.xodr')), ids=lambda p: getattr(p, 'stem', ''))
def test_virtual_signal_poles_clear_driving_lanes(path):
    road = carla.Map(path.stem, path.read_text())
    world = Mock()
    world.get_actors.return_value.filter.return_value = []
    net = JunctionSignals(world, road)
    displayed = {a for a, _ in net.virtual}
    junctions_with_left = {a.junction for a in net.approaches
                           if any('left' in exits for exits in a.movements.values())}
    for a in net.approaches:
        eligible = a.junction in junctions_with_left and any(
            exits != {'right'} for exits in a.movements.values())
        assert (a in displayed) == eligible
    for approach, (foot, mast, head) in net.virtual:
        assert foot is not None and mast.z == pytest.approx(head.z)
        assert mast.z - foot.z > 4
        yaw = math.radians(approach.lanes_left_to_right[-1][1].rotation.yaw)
        assert abs((head.x-mast.x)*math.cos(yaw) + (head.y-mast.y)*math.sin(yaw)) < .001
        assert (mast.x, mast.y) == (foot.x, foot.y)
        # Query OpenDRIVE independently of the placement algorithm's sample grid.
        for radius in (0., .6, 1.2):
            for angle in range(0, 360, 15):
                p = foot + carla.Vector3D(x=radius*math.cos(math.radians(angle)),
                                          y=radius*math.sin(math.radians(angle)))
                lane = road.get_waypoint(p, False, carla.LaneType.Driving)
                assert lane is None or not foot.z-2 < lane.transform.location.z < mast.z+1, str(foot)


def test_only_opposing_entrance_has_left_and_next_slot_has_no_left():
    def at(t, axis, allowed):
        return phase_at(t, axis, 2, 0, 'paired', protected_slots=(True, False), allow_left=allowed)
    assert at(34, 0, True).left and at(34, 0, False) == STOP
    assert at(44, 0, True).red_amber and at(44, 0, False) == STOP
    assert at(46, 1, False).through == GREEN
    assert at(74, 1, False).through == YELLOW
    assert at(80, 1, False) == STOP and at(81.99, 0, True) == STOP
    assert at(82, 0, True).through == GREEN


def test_t_junction_near_west_edge_keeps_direct_left():
    import math
    from agents.navigation.global_route_planner import GlobalRoutePlanner
    from agents.navigation.local_planner import RoadOption
    from directed_route import LaneSamples, nearby_lanes, select_connected_route

    path = MAPS / 'Town05_Opt.xodr'
    if not path.exists():
        pytest.skip('Town05_Opt is not installed')
    road = carla.Map(path.stem, path.read_text())
    samples = LaneSamples((wp.transform, wp) for wp in road.generate_waypoints(1.5))
    origin = carla.Location(-248.071, -3.80741)
    destination = carla.Location(-275.131, 24.7448)
    starts = nearby_lanes(samples.near(origin), origin, math.pi)
    goals = nearby_lanes(samples.near(destination), destination, 1.69994)
    start, _, route = select_connected_route(GlobalRoutePlanner(road, 1.), starts, goals, 0., False)
    assert start is not starts[0][1]
    turn = next(i for i, (_, option) in enumerate(route) if option == RoadOption.LEFT)
    assert not any(option in (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT)
                   for _, option in route[:turn])
    assert len({wp.junction_id for wp, _ in route if wp.is_junction}) == 1


def test_background_npc_yields_to_main_road_vehicle_at_right_only_t_entrance():
    from collision_avoidance_system.left_turn_signal import LeftTurnSignals
    from route_traffic import npc_turn_occupied

    path = MAPS / 'Town05_Opt.xodr'
    if not path.exists():
        pytest.skip('Town05_Opt is not installed')
    road = carla.Map(path.stem, path.read_text())
    world = Mock()
    world.get_actors.return_value.filter.return_value = []
    net = JunctionSignals(world, road)
    start = road.get_waypoint(carla.Location(48.8, 141.7))
    approach = net.stops_for(start)[0][0]
    assert approach.yield_only and approach not in dict(net.virtual)
    route = [start]
    for _ in range(35):
        following, = route[-1].next(1.)
        route.append(following)
    turns = LeftTurnSignals(road, {})
    turns.set_route([wp.transform.location for wp in route], net.stops)
    turn = turns.right_turn_at(0)
    assert turn and turn.lights == [approach]

    # The through vehicle advances along the actual main road into the merge.
    end = next(wp for wp in reversed(route) if wp.is_junction)
    junction = end.get_junction()
    entry, = (a for a, b in junction.get_waypoints(carla.LaneType.Driving)
              if b.transform.location.distance(end.transform.location) < 1.5
              and a.transform.get_forward_vector().dot(b.transform.get_forward_vector()) > .95)
    actor = Mock(id=2, type_id='vehicle.test')
    actor.bounding_box.extent = carla.Vector3D(2.2, 1., .8)
    actor.get_location.return_value = entry.transform.location
    actor.get_velocity.return_value = entry.transform.get_forward_vector()*7
    assert npc_turn_occupied([actor], 1, turn)
    actor.get_location.return_value = route[-1].next(15)[0].transform.location
    assert not npc_turn_occupied([actor], 1, turn)
