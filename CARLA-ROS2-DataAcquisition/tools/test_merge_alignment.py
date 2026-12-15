"""A partly completed lane change may need a few metres to clear the divider."""
import math

import numpy as np
import pytest

from course_clearance import HALF_LENGTH, HALF_WIDTH
from course_sensor_driver import CourseDriver


@pytest.fixture(params=[('left', -1), ('right', 1)], ids=['left', 'right'])
def lane_change(request, monkeypatch):
    side, sign = request.param
    target_y = 3.5 * sign
    source = [(x, 0.) for x in range(6)]
    target = [(x, target_y) for x in (*range(5, 27), 26.2, 28., 30., 31., 32., 33.)]
    points = source + target
    change = len(source) - 1
    entrance = points.index((30., target_y))
    driver = CourseDriver(np.array(points), [(entrance, entrance+2, side)],
                          [(change, side)], np.zeros(2), np.eye(2))
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centres, *args: np.ones(len(centres), dtype=bool))

    def command(t, *, limit=math.inf, surfaces=()):
        return driver.merge_control(t, .1, side, change, [], None, 0.,
                                    np.asarray(surfaces).reshape(-1, 2), approach_limit=limit)

    driver.localize(5., 0., math.pi/2)
    for tick in range(8):
        command(tick/10)
    assert driver.merge == 'merge'
    return driver, command, sign, target_y


def pose_near_target(driver, sign, target_y):
    # With a 10-degree inward heading the centre is in the target lane,
    # but the trailing outside corner still projects 13.6 cm beyond the divider.
    yaw = math.radians(10)*sign
    overlap = .34 + HALF_LENGTH*abs(math.sin(yaw)) + HALF_WIDTH*math.cos(yaw) - 1.75
    assert .12 < overlap < .15
    driver.localize(26.2, target_y - .34*sign, math.pi/2+yaw)


def test_clear_lane_allows_finishing_alignment_before_junction(lane_change):
    driver, command, sign, target_y = lane_change
    pose_near_target(driver, sign, target_y)
    throttle, brake, _ = command(.8)
    assert throttle > 0 and brake == 0
    assert not driver.merged
    driver.localize(27., target_y, math.pi/2)
    command(.9)
    assert len(driver.merged) == 1 and not driver.changes


def test_red_signal_still_holds_during_final_alignment(lane_change):
    driver, command, sign, target_y = lane_change
    pose_near_target(driver, sign, target_y)
    throttle, brake, _ = command(.8, limit=0.)
    assert throttle == 0 and brake > .5


def test_obstacle_at_nose_still_holds_during_final_alignment(lane_change):
    driver, command, sign, target_y = lane_change
    pose_near_target(driver, sign, target_y)
    # Depth samples from the near face of an obstacle less than 1 m from the bumper.
    samples = [(3.4, y) for y in np.linspace(-.15, .15, 7)]
    throttle, brake, _ = command(.8, surfaces=samples)
    assert throttle == 0 and brake > .5


def test_same_short_runway_does_not_allow_entry_from_source_lane(lane_change):
    driver, command, _, _ = lane_change
    driver.localize(26.2, 0., math.pi/2)
    throttle, brake, _ = command(.8)
    assert throttle == 0 and brake > .5
    assert not driver.merged


def test_final_alignment_stops_when_no_front_bumper_room_remains(lane_change):
    driver, command, sign, target_y = lane_change
    driver.localize(28., target_y - .34*sign, math.pi/2 + math.radians(10)*sign)
    throttle, brake, _ = command(.8)
    assert throttle == 0 and brake > .5
