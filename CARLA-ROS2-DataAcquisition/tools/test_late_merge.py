"""Late rear approach during an already authorized lane change."""
import math

import numpy as np
import pytest

from course_sensor_driver import CourseDriver


@pytest.fixture(params=[('left', -3.5), ('right', 3.5)], ids=['left', 'right'])
def late_merge(request, monkeypatch):
    side, lane_y = request.param
    sign = math.copysign(1., lane_y)
    points = np.array([(x, 0.) for x in range(11)] +
                      [(x, lane_y) for x in range(10, 101)])
    driver = CourseDriver(points, [], [(10, side)], np.zeros(2), np.eye(2))
    # This test isolates the motion decision with an unobstructed view of
    # the target lane. Depth returns below still feed the real range trackers.
    monkeypatch.setattr('course_sensor_driver.visible_stations',
                        lambda centers, *args: np.ones(len(centers), dtype=bool))
    yaw = sign * math.radians(7.)
    speed = 4.4

    def frame(t, y, heading, bumper_gap):
        x = 14. + speed * t * math.cos(heading)
        driver.localize(x, y, math.pi / 2 + heading)
        # A small patch on the nose of the vehicle in the adjacent lane.
        # Project onto the on-board depth frame so the nearest distance
        # behind our rear bumper equals bumper_gap for either compass heading.
        body_x = -2.55 - bumper_gap
        dy = lane_y - y
        dx = (body_x - math.sin(heading) * dy) / math.cos(heading)
        cloud = np.array([[dx - d, dy + w] for d in (.02, .06, .10)
                          for w in (-.03, .03)]) @ driver.axes.T
        return driver.merge_control(t, .1, side, 10, [], None, speed, cloud)

    def approach(final_gap=9.4, closing=2.9, *, reverse_final_heading=False):
        for k in range(66):
            t = k * .1
            progress = np.clip((t - 1.) / 5.5, 0., 1.)
            y = sign * (abs(lane_y) - .55) * progress
            heading = yaw if t > 1. else 0.
            if k == 65 and reverse_final_heading:
                # Change the latest compass observation alone, preserving the
                # same near-divider position and history of closing ranges.
                heading = -yaw
            frame(t, y, heading, final_gap + closing * (6.5 - t))
            if k == 10:
                assert driver.merge == 'merge'
        # The near-car decision must use actual successive optical ranges.
        samples = np.array(driver.rear_track.samples)
        assert samples[-1, 0] - samples[0, 0] >= .5
        assert samples[-1, 1] == pytest.approx(final_gap, abs=.08)
        assert -np.polyfit(samples[:, 0], samples[:, 1], 1)[0] == pytest.approx(closing, abs=.12)

    return driver, lane_y, yaw, frame, approach


def test_nearly_completed_merge_continues_with_sufficient_measured_rear_gap(late_merge):
    driver, lane_y, yaw, frame, approach = late_merge
    approach()
    assert driver.merge == 'merge' and not driver.return_pending
    # Follow the lateral speed implied by the GNSS speed and heading until
    # the trailing corner actually clears the divider.
    for k in range(1, 7):
        elapsed = k * .1
        distance = .55 - 4.4 * abs(math.sin(yaw)) * elapsed
        y = lane_y - math.copysign(distance, lane_y)
        frame(6.5 + elapsed, y, yaw, 9.4 - 2.9 * elapsed)
        if driver.merge is None:
            break
        assert driver.merge == 'merge' and not driver.return_pending
    assert driver.merge is None and len(driver.merged) == 1


@pytest.mark.parametrize('gap,closing', [(2., 2.9), (9.4, 6.)], ids=['too_close', 'too_fast'])
def test_near_target_does_not_override_a_dangerous_rear_approach(late_merge, gap, closing):
    driver, _, _, _, approach = late_merge
    approach(gap, closing)
    assert driver.merge == 'return' and driver.return_pending and not driver.merged


def test_heading_back_to_source_disallows_late_continuation(late_merge):
    driver, _, _, _, approach = late_merge
    approach(reverse_final_heading=True)
    assert driver.merge == 'return' and driver.return_pending and not driver.merged


@pytest.fixture
def mid_merge(late_merge):
    driver, lane_y, yaw, frame, _ = late_merge
    dt = .1
    for k in range(31):
        t = k * dt
        # Start in the source lane, admit against the established 15 m rear
        # range, and enter the divider with the same small relative speed.
        y = 4.4 * math.sin(yaw) * max(0., t - 1.)
        frame(t, y, yaw if t > 1. else 0., 15.)
    assert driver.merge == 'merge' and not driver.return_pending
    assert len(driver.rear_track.samples) >= 6
    return driver, frame, y


def test_distant_discontinuous_rear_range_holds_lateral_then_resumes(mid_merge):
    driver, frame, y = mid_merge
    initial_steer = abs(driver.steer)
    _, _, steer = frame(3.1, y, 0., 26.)
    assert len(driver.rear_track.samples) == 1
    assert driver.merge == 'hold' and not driver.return_pending
    assert abs(steer) <= initial_steer + 1e-8
    for k in range(32, 43):
        previous = abs(steer)
        _, _, steer = frame(k * .1, y, 0., 26.)
        assert not driver.return_pending
        if driver.merge == 'merge':
            assert len(driver.rear_track.samples) >= 4
            break
        assert driver.merge == 'hold' and abs(steer) <= previous + 1e-8
    assert driver.merge == 'merge' and not driver.merged


def test_discontinuous_close_rear_range_requires_immediate_return(mid_merge):
    driver, frame, y = mid_merge
    frame(3.1, y, 0., 2.)
    assert len(driver.rear_track.samples) == 1
    assert driver.merge == 'return' and driver.return_pending and not driver.merged
