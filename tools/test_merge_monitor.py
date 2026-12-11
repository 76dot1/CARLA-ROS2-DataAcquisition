from types import SimpleNamespace
from unittest.mock import Mock

import carla

from collision_avoidance_system.lane_geometry import LaneIndex
from merge_monitor import GapObservation, return_path
from route_traffic import RouteTraffic, approaching_overlap, bend_limits


def actor(x, y, yaw, speed):
    pose = carla.Transform(carla.Location(x=x, y=y), carla.Rotation(yaw=yaw))
    return SimpleNamespace(
        id=1, get_transform=lambda: pose, get_velocity=lambda: pose.get_forward_vector() * speed,
        get_acceleration=carla.Vector3D, bounding_box=carla.BoundingBox(
            carla.Location(), carla.Vector3D(2.4, .95, .8)))


def test_npc_checks_the_merge_without_braking_in_a_clear_parallel_lane():
    rear = actor(-8, 0, 0, 8)
    assert approaching_overlap(rear, actor(0, 3.5, -25, 4))
    assert not approaching_overlap(rear, actor(0, 3.5, 0, 4))


def test_schedule_waits_for_selected_station_and_confirms_real_pass(monkeypatch):
    traffic = RouteTraffic.__new__(RouteTraffic)
    traffic.started, traffic.rear = True, None
    traffic.yielded = traffic.passed = traffic.completed = False
    traffic.cursor, traffic.last_spawn = 4, -10.
    lane = Mock(road_id=3, section_id=0, lane_id=-2, transform=carla.Transform())
    corridor = LaneIndex()
    corridor.add(lane, True)
    traffic.site = SimpleNamespace(first=8, station=10, last=70, lanes=corridor)
    traffic.ego = actor(0, 0, 0, 5)
    traffic.car = Mock(side_effect=[None, None, Mock(id=13)])
    snap = Mock()
    snap.timestamp.elapsed_seconds = 42.
    monkeypatch.setattr('route_traffic.rear_path', lambda *args: [(lane, None)] * 65)
    traffic.prepare_merge(lane, snap)
    traffic.car.assert_not_called()
    traffic.cursor = 10
    traffic.prepare_merge(lane, snap)
    snap.timestamp.elapsed_seconds += 1.
    traffic.prepare_merge(lane, snap)
    assert traffic.rear_initial_speed == 18
    snap.find.return_value = traffic.rear
    traffic.prepare_merge(lane, snap)
    traffic.observe_yield((7, -4., 3., 20.))
    assert not traffic.yielded
    traffic.observe_yield((13, -4., 3., 20.))
    assert traffic.yielded
    traffic.merged_into(lane)
    assert not traffic.completed
    traffic.passed = True
    traffic.merged_into(lane)
    assert traffic.completed
    traffic.rear = None
    traffic.prepare_merge(lane, snap)
    assert traffic.car.call_count == 3


def test_new_npc_keeps_its_slot_until_visible_in_a_snapshot():
    traffic = RouteTraffic.__new__(RouteTraffic)
    traffic.started = False
    traffic.crossing = traffic.walker = traffic.rear = None
    traffic.world = Mock()
    traffic.world.get_actors.return_value = []
    vehicle = Mock(id=3, is_alive=False)
    traffic.cars = [[vehicle, None, [], None, 0, 22., 20.1]]
    snap = Mock()
    snap.timestamp.elapsed_seconds = 20.
    snap.find.return_value = None
    traffic.tick(snap, carla.Transform())
    assert len(traffic.cars) == 1
    vehicle.get_transform.assert_not_called()
    snap.timestamp.elapsed_seconds = 25.
    traffic.world.get_actor.return_value = None
    traffic.tick(snap, carla.Transform())
    assert traffic.cars == []


def test_return_path_can_be_acquired_at_its_first_frame():
    source = [SimpleNamespace(transform=carla.Transform(carla.Location(x=i))) for i in range(30)]
    pose = carla.Transform(carla.Location(x=.1, y=-.6), carla.Rotation(yaw=-3))
    path = return_path(pose, source[0], source[1:])
    assert path[0].distance(pose.location) < .001
    assert abs(path[-1].y) < .001


def test_fast_rear_slows_before_a_bend():
    points = [(SimpleNamespace(transform=carla.Transform(carla.Location(x=i),
               carla.Rotation(yaw=max(0, i - 15)*2))), None) for i in range(31)]
    limits = bend_limits(points, 48)
    assert limits[0] > limits[10] > limits[17]
    assert 28 < limits[17] < 32


def test_wait_for_continuous_clear_gap_in_requested_lane():
    gap = GapObservation()
    lane = carla.Transform()
    neighbor = carla.Transform(carla.Location(y=3.5))
    assert not gap.update(lane, 10., True)
    assert not gap.update(lane, 11., False)
    assert not gap.update(lane, 13., True)
    assert gap.update(lane, 15., True)
    assert not gap.update(neighbor, 15.2, True)


def test_camera_range_rate_resets_when_contact_is_lost():
    from lane_cameras import RangeHistory
    track = RangeHistory()
    assert track.update(1., 30.) == 0
    assert abs(track.update(1.25, 28.) - 8.) < .001
    assert track.update(1.5, float('inf')) == 0
    assert track.update(1.75, 20.) == 0


def test_lane_marking_fit_uses_visible_paint():
    import numpy as np
    from lane_cameras import fit_lane_markings
    pixels = np.zeros((384,640,4), dtype=np.uint8)
    image = SimpleNamespace(width=640, height=384, step=2560, encoding='bgra8', data=pixels)
    shape = np.array([[-70.,70.], [0.,0.], [0.,0.]])
    assert fit_lane_markings(image, shape, 3.5, -3.5, 0) is None
    for row in range(218,325):
        depth = 640. / (row+.5-192.)
        for y in (-1.75,-5.25):
            col = round(319.5 + 320*(y+.25)/depth)
            if 1 < col < 639:
                pixels[row,col-1:col+2,:3] = (50,234,157)
    offset,slope = fit_lane_markings(image,shape,3.5,-3.5,0)
    assert abs(offset+3.25)<.05 and abs(slope)<.01
