"""Regression checks for camera clearance against the planned path."""

import math

import numpy as np
import pytest

from collision_avoidance_system.camera_clearance import observe
from collision_avoidance_system.pedestrian_tracking import PedestrianTracker, Person


def observation(tag=14, column=40, path=None, distances=None):
    tags = np.zeros((40, 80), dtype=np.uint8)
    tags[18:21, column] = tag
    depth = np.full(tags.shape, 18.0) if distances is None else distances
    camera = np.eye(4)
    camera[0, 3] = 2.0
    return observe(tags, depth, 40., camera, (0., 0., 0.),
                   [(0., 0.), (35., 0.)] if path is None else path, 2.5, 1.0)


def test_vehicle_on_sparse_path():
    result = observation()
    assert result.vehicle == pytest.approx(17.5)
    assert result.surface == pytest.approx((20., 0.))


def test_clearance_around_parked_car():
    # 1.4 m lateral distance keeps the car outside the footprint and inside the slow zone.
    result = observation(column=44, distances=np.full((40, 80), 14.0))
    assert result.roadside and math.isinf(result.vehicle)
    assert not observation(column=50).roadside


def test_path_turn_changes_clearance():
    assert math.isinf(observation(path=[(5., 0.), (15., 6.), (30., 6.)]).vehicle)
    result = observation(column=30, path=[(5., 0.), (20., 4.5), (30., 4.5)])
    assert math.isfinite(result.vehicle)


def test_human_positions_outside_vehicle_envelope_are_still_observed():
    result = observation(tag=12, column=44)
    person, = result.people
    assert person.gap == pytest.approx(17.5) and math.isinf(result.vehicle)
    assert person.lateral == pytest.approx(-1.8)
    distant, = observation(tag=12, column=50).people
    assert distant.lateral == pytest.approx(-4.5)


def test_touching_silhouettes_at_distinct_depths_remain_separate():
    tags = np.zeros((40, 80), dtype=np.uint8)
    tags[14:25, 38:44] = 12
    depth = np.full(tags.shape, 11.)
    depth[:, 40:] = 17.
    obs = observe(tags, depth, 40., np.eye(4), (0., 0., 0.),
                  [(0., 0.), (30., 0.)], 2., 1.)
    assert sorted(p.gap for p in obs.people) == pytest.approx([9., 15.])


@pytest.mark.parametrize('side', [-1, 1])
def test_sidewalk_crossing_and_sudden_entry(side):
    tracker = PedestrianTracker()
    for i in range(8):
        t = .1*i
        y = side*4
        person = Person(21+t, y, 20-4*t, y, abs(y)-.2, 0.)
        assert tracker.update([person], t, 25., 1.)[:2] == (math.inf, False)
    for i in range(1, 6):
        y = side*(4.-.14*i)
        person = Person(21.7, y, 17.-.4*i, y, abs(y)-.2, 0.)
        limit, emergency, _ = tracker.update([person], .7+.1*i, 25., 1.)
    assert 0 < limit < 25 and not emergency
    sudden = Person(5., 1.4, 9., 1.4, 1.2, 0.)
    assert tracker.update([sudden, person], 1.3, 25., 1.)[:2] == (0., True)
    assert tracker.update([], 1.4, 12., 1.)[:2] == (0., True)
    assert tracker.update([], 2.3, 12., 1.)[:2] == (math.inf, False)


def test_missing_sensing_holds_position():
    assert not observation(path=[]).valid
    assert not observation(distances=np.zeros((40, 80))).valid
    depth = np.ones((40, 80))
    depth[18, 40] = np.nan
    assert not observation(distances=depth).valid


def test_wall_in_swept_path_and_wall_beside_the_lane():
    camera = np.eye(4)
    camera[:3, 3] = [2., 0., 1.]
    depth = np.full((48, 96), 4.)
    tags = np.zeros((48, 96), dtype=np.uint8)
    def scan():
        return observe(tags, depth, 48., camera, (0., 0., 0.),
                       [(0., 0.), (25., 0.)], 2.5, 1., (0.18, 1.6))
    tags[24, 48] = 4
    assert scan().structure == pytest.approx(3.5)
    tags.fill(0)
    tags[24, 84] = 3
    assert math.isinf(scan().structure)
    tags.fill(0)
    tags[0, 48] = 3
    assert math.isinf(scan().structure)


def test_stopped_queue_requires_confirmed_motion_and_follows_beyond_signal():
    from collision_avoidance_system.queue_camera import StoppedQueue
    q = StoppedQueue()
    for i, gap in enumerate((4.3, 4.32, 4.8, 4.3)):
        q.update(gap, i*.2, 'red')
        assert q.wait_gap == 4.3 and not q.following
    q.update(4.31, .8, 'green')
    assert q.limit == 0.
    q.update(4.61, 1., 'green')
    q.interrupt()
    q.update(4.62, 2., 'green')
    assert not q.following
    q.update(4.79, 2.2, 'red')
    assert q.limit == 0.
    q.update(4.90, 2.4, None)
    assert q.limit == 0.
    q.update(5.08, 2.6, 'green')
    assert q.following and q.launching and q.limit > 0.
    q.update(4.21, 2.8, 'green')
    assert q.limit == 0.
    for i in range(10):
        q.update(math.inf, 3+i*.1, 'green')
    assert q.limit == 0.


def test_depth_ranges_broad_center_surface_without_labels_or_map():
    from collision_avoidance_system.queue_camera import depth_ranges
    h,w = 384,640
    rr,cc = np.indices((h,w))
    floor = np.minimum(1000., 2*(w/2)/np.maximum(.01,rr-(h-1)/2))
    def box(lateral, span):
        d = floor.copy()
        z = 2 - (rr-(h-1)/2)*5/(w/2)
        x = (cc-(w-1)/2)*5/(w/2)
        d[(abs(x-lateral) < span/2) & (z > .3) & (z < 1.3)] = 5.
        return d
    assert depth_ranges(box(0.,1.6))[0] == pytest.approx(5.)
    assert depth_ranges(box(3.,1.6))[0] == math.inf
    assert depth_ranges(box(0.,.25)) == (math.inf, 5.)
    assert depth_ranges(floor) == (math.inf, math.inf)
    assert depth_ranges(floor*0) == (None, None)


def test_queue_does_not_treat_a_distant_replacement_as_lead_motion():
    from collision_avoidance_system.queue_camera import StoppedQueue
    q = StoppedQueue()
    for i,d in enumerate((4.25, 4.25, 20., 20., 20.)):
        q.update(d, i*.1, 'red' if i<2 else 'green')
    assert q.limit == 0.


def test_queue_departure_releases_stationary_brake_and_ramps_accelerator():
    from collision_avoidance_system.queue_camera import StoppedQueue
    q = StoppedQueue()
    q.update(4.3, 0., 'red')
    assert q.pedals(6.) == (0., 1.)
    for t,d in ((.1, 4.6), (.2, 4.9), (.3, 5.1)):
        q.update(d, t, 'green')
    throttle, brake = q.pedals(4.)
    assert 0. < throttle < .05 and brake == 0.
    assert q.pedals(0.) == (0., 1.)


def test_queue_holds_for_foreground_obstacle_even_with_green_and_receding_lead():
    from collision_avoidance_system.queue_camera import StoppedQueue
    q = StoppedQueue()
    q.update(4.2, 0., 'red', 4.1)
    q.update(4.6, .1, 'green', 2.8)
    q.update(4.9, .2, 'green', 2.8)
    assert q.controls_launch and q.blocked and q.limit == 0.
    q.update(5.1, .3, 'green', 5.)
    assert q.launching and q.limit > 0.
    q.update(5.4, .4, 'red', 5.3)
    assert q.limit == 0.
    q.interrupt()
    assert q.limit == 0.


def test_straight_queue_controller_does_not_query_map_or_semantic_clearance():
    from types import SimpleNamespace
    from unittest.mock import Mock
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl
    from collision_avoidance_system.queue_camera import QueueCamera
    q = QueueCamera()
    q.poll = lambda: None
    q.update(4.3, 0., 'red', 4.2)
    forbidden = Mock(side_effect=AssertionError('non-camera queue perception'))
    node = SimpleNamespace(queue=q, spd=0., speed_limit=25., right_turn=None, left_signals=SimpleNamespace(active=None),
                           route_changed=False, check_red_light=forbidden, camera_speed=forbidden,
                           turn_speed_limit=lambda: 25., ego=None, red_light=True, turning=False,
                           ego_xy=None, stopped=True, aeb_active=False, yield_limit_until=0.,
                           get_logger=Mock(), control_speed_publisher=Mock())
    CollisionMonitorControl.timer_callback(node)
    assert node.desired_speed == 0.
    q.update(4.32, .1, 'green', 4.2)
    CollisionMonitorControl.timer_callback(node)
    assert node.desired_speed == 0.
    q.update(4.65, .2, 'green', 4.5)
    q.update(4.9, .3, 'green', 4.8)
    CollisionMonitorControl.timer_callback(node)
    assert 0 < node.desired_speed <= 6.
    forbidden.assert_not_called()
