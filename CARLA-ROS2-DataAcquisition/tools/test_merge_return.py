"""A cancelled merge must clear the divider before reserving its retry distance."""
import math

import numpy as np
import pytest

from course_sensor_driver import CourseDriver


@pytest.fixture(params=[('left', -3.5), ('right', 3.5)], ids=['left', 'right'])
def manoeuvre(request, monkeypatch):
    side, lane_y = request.param
    points = np.array([(x, 0.) for x in range(2)] + [(x, lane_y) for x in range(1, 63)])
    # The opposite side of the shared divider is a permitted lane change,
    # followed shortly by a junction. At station x=30 there are 22 m left.
    driver = CourseDriver(points, [(53, 60, side)], [(1, side)], np.zeros(2), np.eye(2))
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centers, *args: np.ones(len(centers), dtype=bool))

    def sample(t, x, y, yaw=0., *, occupied=(), front_obstacle=False):
        driver.localize(x, y, math.pi / 2 + yaw)
        # Short patches on following vehicles, expressed in the mounted-camera
        # body frame after applying this sample's GNSS and heading.
        patches = []
        for occupied_y in occupied:
            patch = np.array([[-4.2 + dx, occupied_y - y + dy]
                              for dx in (-.05, .05) for dy in (-.05, .05)])
            patches.extend(patch @ driver.axes.T)
        if front_obstacle:
            patches.extend([(3.2 + dx, dy) for dx in (-.05, .05) for dy in (-.05, .05)])
        return driver.merge_control(t, .1, side, 1, [], None, 0.,
                                    np.asarray(patches).reshape(-1, 2))

    for tick in range(8):
        sample(tick * .1, 1., 0.)
    assert driver.merge == 'merge'
    return driver, lane_y, sample


def test_short_runway_returns_to_source_before_reserving_a_retry(manoeuvre):
    driver, target_y, sample = manoeuvre
    sign = np.sign(target_y)
    # Reproduce a late cancellation 0.56 m from the target centre with the
    # rear corner still across the divider and a car close behind in target.
    throttle, brake, _ = sample(.8, 30., target_y - sign * .56,
                                sign * math.radians(7.), occupied=[target_y])
    assert driver.merge == 'return' and throttle > 0. and brake == 0.

    # The centre is now in the source lane, but the rear corner still crosses
    # the marking. A centre-distance-only controller would stop here.
    throttle, brake, _ = sample(.9, 31., sign * .12, -sign * math.radians(18.),
                                occupied=[target_y])
    assert driver.merge == 'return' and throttle > 0. and brake == 0.

    throttle, brake, _ = sample(1., 32., 0., occupied=[target_y])
    assert driver.merge == 'observe' and not driver.merged
    assert throttle == 0. and brake > 0.


def test_return_rechecks_source_each_frame_and_rolls_while_holding(manoeuvre):
    driver, target_y, sample = manoeuvre
    centre = target_y * .5
    sample(.8, 30., centre, occupied=[target_y])
    assert driver.merge == 'return'
    throttle, brake, _ = sample(.9, 30., centre, occupied=[target_y, 0.])
    assert driver.merge == 'hold' and throttle > 0. and brake == 0.
    throttle, brake, _ = sample(1., 30., centre, occupied=[target_y])
    assert driver.merge == 'return' and throttle > 0. and brake == 0.


def test_target_reopens_during_a_blocked_return(manoeuvre):
    driver, target_y, sample = manoeuvre
    centre = target_y * .5
    sample(.8, 30., centre, occupied=[target_y])
    assert driver.merge == 'return'
    sample(.9, 30., centre, occupied=[0., target_y])
    assert driver.merge == 'hold'

    # The target stays clear longer than its usual merge-approval dwell.
    # The car is still waiting to complete its accepted return.
    for tick in range(10, 22):
        sample(tick * .1, 30., centre, occupied=[0.])
        assert driver.merge == 'hold' and not driver.merged
    sample(2.2, 31., centre)
    assert driver.merge == 'return'
    sign = np.sign(target_y)
    sample(2.3, 32., sign * .12, -sign * math.radians(18.))
    assert driver.merge == 'return'
    sample(2.4, 33., 0.)
    assert driver.merge == 'observe'
    for tick in range(25, 28):
        sample(tick * .1, 33., 0.)
        assert driver.merge == 'observe'
    sample(2.91, 33., 0.)
    assert driver.merge == 'merge' and not driver.merged


def test_actual_front_obstacle_still_brakes_while_straddling(manoeuvre):
    driver, target_y, sample = manoeuvre
    sample(.8, 30., target_y * .5, occupied=[target_y])
    throttle, brake, _ = sample(.9, 30., target_y * .5, occupied=[target_y],
                                front_obstacle=True)
    assert driver.merge in ('return', 'hold')
    assert throttle == 0. and brake == 1.
    assert driver.reason.startswith('depth obstacle')
