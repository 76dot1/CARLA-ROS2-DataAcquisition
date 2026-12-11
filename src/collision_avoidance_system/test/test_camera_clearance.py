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
