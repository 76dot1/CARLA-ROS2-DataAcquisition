"""Exercise the RViz driver's handoff between a light and a signed yield approach."""
import math
from unittest.mock import Mock

import numpy as np
import pytest

from collision_avoidance_system.rgb_signal import LampReading
from course_sensor_driver import CourseDriver


@pytest.fixture
def approach(monkeypatch):
    path = np.column_stack((np.arange(121.), np.zeros(121)))
    driver = CourseDriver(path, [(30, 45, 'straight'), (85, 100, 'straight')],
                          [], np.zeros(2), np.eye(2))
    sensors = {'sign': False, 'lamp': None, 'side_limit': 0.}
    monkeypatch.setattr('course_sensor_driver.UnsignedSignTracker.update',
                        lambda *args, **kwargs: sensors['sign'])
    monkeypatch.setattr('course_sensor_driver.find_signal', lambda rgb: (sensors['lamp'], sensors.get('housing')))
    monkeypatch.setattr('course_sensor_driver.UnsignalizedStraightWatch.limit',
                        lambda *args: (sensors['side_limit'], 'watching'))
    monkeypatch.setattr('course_sensor_driver.painted_bar', lambda *args: None)

    def step(t, station):
        driver.index = station
        driver.localize(float(station), 0., math.pi/2)
        return driver.step(t, np.zeros((288, 480, 4), np.uint8), [], Mock(mounts=[]), 0.)[:2]

    return driver, sensors, step


def test_signed_straight_requires_clear_depth_and_rechecks_after_entry(approach):
    driver, sensors, step = approach
    sensors['sign'] = True
    assert step(1., 12) == (0., .8)
    sensors.update(sign=False, side_limit=1.35)
    assert step(1.1, 20)[0] > 0
    assert step(1.2, 30)[0] > 0 and driver.unsigned_entries == {30}
    sensors['side_limit'] = 0.
    assert step(1.3, 34) == (0., .8)
    assert step(2., 84) == (0., .8)
    assert driver.unsigned_watch is None


def test_obscured_lamp_overrides_yield_evidence_on_same_approach(approach):
    driver, sensors, step = approach
    sensors.update(sign=True, side_limit=2.)
    assert step(1., 15)[0] > 0
    sensors['lamp'] = LampReading('red')
    assert step(1.1, 28) == (0., .8)
    sensors['lamp'] = None
    assert step(10., 28) == (0., .8) and driver.unsigned_watch is None
    sensors['lamp'] = LampReading('green')
    step(10.1, 28)
    assert step(10.2, 28)[0] > 0


def test_missing_sign_and_lamp_never_grant_entry(approach):
    driver, _, step = approach
    for t in (1., 2., 20., 120.):
        assert step(t, 29) == (0., .8)
    assert not driver.unsigned_entries and not driver.permitted


def test_isolated_paint_detection_does_not_become_a_stopping_target(approach, monkeypatch):
    driver, _, step = approach
    stripes = iter([(2., 0), None, (2., 0), (2., 0), (2., 0)])
    monkeypatch.setattr('course_sensor_driver.painted_bar', lambda *args: next(stripes))
    for t in (1., 1.1, 1.2, 3.):
        step(t, 12)
        assert driver.line_point is None
    step(3.1, 12)
    assert driver.line_point is not None


def test_visible_unreadable_housing_prevents_unsigned_entry(approach):
    driver, sensors, step = approach
    sensors.update(housing=(220, 120, 38, 10), sign=True, side_limit=3.5)
    assert step(1., 28) == (0., .8)
    sensors['housing'] = None
    assert step(1.1, 28) == (0., .8) and driver.unsigned_watch is None


def test_farther_green_does_not_release_cross_traffic_check(approach):
    driver, sensors, step = approach
    sensors.update(lamp=LampReading('green'), housing=(230, 133, 14, 4), sign=True)
    assert step(1., 28) == (0., .8)
    assert step(1.1, 28) == (0., .8)
    assert driver.unsigned_watch is not None and not driver.green_entries


def test_light_between_two_possible_junctions_does_not_grant_entry(approach):
    driver, sensors, step = approach
    driver.junctions = [(30, 45, 'straight'), (60, 75, 'straight')]
    sensors.update(lamp=LampReading('green'), housing=(230, 115, 26, 7), sign=True, side_limit=3.5)
    assert step(1., 28) == (0., .8)
    assert step(1.1, 28) == (0., .8) and driver.unsigned_watch is None
