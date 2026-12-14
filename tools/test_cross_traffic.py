"""Cross-traffic scheduling and lane continuity without a running simulator."""
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import carla
import pytest

from collision_avoidance_system.signal_timing import JunctionSignals
from demo_right_turn_stream import TrafficStream
from demo_sensor_yields import turn_fixtures


def test_arrivals_use_each_new_gap_from_the_last_successful_spawn(monkeypatch):
    count = Mock(return_value=3)
    gaps = Mock(side_effect=[4., 8.])
    monkeypatch.setattr('demo_right_turn_stream.random.randint', count)
    monkeypatch.setattr('demo_right_turn_stream.random.uniform', gaps)
    lane = Mock(is_junction=False, transform=carla.Transform())
    lane.previous.return_value = lane.next.return_value = [lane]
    lane.next_until_lane_end.return_value = []
    stream = TrafficStream(Mock(), (lane, lane, [], lane, lane), None,
                           carla.Transform(carla.Location(x=20.)))
    count.assert_called_once_with(1, 4)
    assert stream.intervals == [4., 8.]
    ego = Mock(bounding_box=carla.BoundingBox())
    ego.get_transform.return_value = carla.Transform(rotation=carla.Rotation(yaw=6.))
    ego.get_velocity.return_value = carla.Vector3D()
    # The second scheduled spawn is blocked until t=6. Its successor must wait until t=14.
    stream.spawn_car = Mock(side_effect=[object(), None, object(), object()])
    stream.advance_cars = Mock()
    for t in (0., 0., 3.9, 4., 6., 6., 12., 13.9, 14., 14., 24.):
        snap = SimpleNamespace(timestamp=SimpleNamespace(elapsed_seconds=t))
        stream.observe(snap, ego, None)
    assert stream.spawn_times == [0., 6., 14.]
    assert stream.spawn_car.call_count == 4


def test_town05_crossing_paths_stay_on_connected_lanes_after_each_merge():
    file = Path(os.environ.get('CARLA_ROOT', '')) / 'CarlaUE4/Content/Carla/Maps/OpenDrive/Town05_Opt.xodr'
    if not file.exists():
        pytest.skip('Town05_Opt is not installed')
    road = carla.Map(file.stem, file.read_text())
    world = Mock()
    world.get_map.return_value = road
    world.get_actors.return_value.filter.return_value = []
    fixtures = turn_fixtures(road, JunctionSignals(world, road))
    assert len(fixtures) == 2
    for fixture in fixtures:
        stream = TrafficStream(world, fixture, None, None, count=1)
        path = [w for w, _ in stream.car_path]
        assert all(w.lane_type == carla.LaneType.Driving for w in path)
        assert not path[0].is_junction and not path[-1].is_junction
        for a, b in zip(path, path[1:]):
            delta = b.transform.location - a.transform.location
            assert delta.length() <= 1.1
            assert delta.dot(a.transform.get_forward_vector()) >= -.05
        exit_pose = stream.exit.transform
        assert min(w.transform.location.distance(exit_pose.location) for w in path) < .6
        assert (path[-1].transform.location - exit_pose.location).dot(exit_pose.get_forward_vector()) > 6.
