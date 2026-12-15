import math
from unittest.mock import Mock

import numpy as np
import pytest

from optical_merge import Gap, GNSSSpeed, OpticalMerge


@pytest.mark.parametrize("side", ["left", "right"])
@pytest.mark.parametrize("initial,closing,expected", [
    (17., 0., "merge"),
    (13., -1.5, "merge"),
    (32., 5., "observe"),
    (7., 0., "observe"),
])
def test_relative_motion_and_gap_both_matter(monkeypatch, side, initial, closing, expected):
    driver = OpticalMerge(side)
    monkeypatch.setattr("optical_merge.paint_lines",
                        lambda *_: [(x, 0., 0.) for x in (-5.25, -1.75, 1.75, 5.25)])
    strip = Mock()
    for frame in range(35):
        t = frame / 10
        strip.observe.return_value = Gap(math.inf, initial - closing * t, True)
        driver.step(t, None, None, strip, 25/3.6)
    assert driver.state == expected


def test_missing_lane_paint_or_unobserved_blind_spot_cannot_authorize(monkeypatch):
    driver = OpticalMerge("left")
    blank = np.zeros((288, 480, 4), dtype=np.uint8)
    strip = Mock()
    throttle, brake, _ = driver.step(0., blank, None, strip, 25/3.6)
    assert brake > 0 and throttle == 0
    strip.observe.assert_not_called()
    monkeypatch.setattr("optical_merge.paint_lines", lambda *_: [(-1.75, 0., 0.), (1.75, 0., 0.)])
    strip.observe.return_value = Gap(math.inf, math.inf, False)
    for tick in range(1, 40):
        driver.step(tick / 10, blank, None, strip, 25/3.6)
    assert driver.state == "observe"


def test_gnss_speed_uses_fixes_available_at_exposure():
    speed = GNSSSpeed()
    for tick in range(25):
        t = tick / 10
        speed.update(t, 0., 4 * t / 111319.49)
    assert speed.speed(1.) == pytest.approx(4.)
    assert speed.speed(4.) is None


def test_suddenly_closing_rear_gap_cancels_a_merge(monkeypatch):
    driver = OpticalMerge("right")
    monkeypatch.setattr("optical_merge.paint_lines", lambda *_: [(-1.75, 0., 0.), (1.75, 0., 0.)])
    strip = Mock()
    for frame in range(40):
        t = frame / 10
        strip.observe.return_value = Gap(math.inf, 21., True)
        driver.step(t, None, None, strip, 25/3.6)
    assert driver.state == "merge"
    for frame in range(40, 49):
        t = frame / 10
        strip.observe.return_value = Gap(math.inf, 21. - (t - 3.9) * 6., True)
        driver.step(t, None, None, strip, 25/3.6)
    assert driver.state == "return"


@pytest.mark.parametrize("curvature, speed, corner", [(0., 25., False), (.01, 12., True)])
def test_speed_matches_observed_road_geometry(monkeypatch, curvature, speed, corner):
    driver = OpticalMerge("left")
    markings = [(x - 74 * curvature, 13 * curvature, curvature)
                for x in (-5.25, -1.75, 1.75)]
    monkeypatch.setattr("optical_merge.paint_lines", lambda image, prior: [(b+74*prior, m-13*prior, k) for b,m,k in markings])
    strip = Mock()
    strip.observe.return_value = Gap(math.inf, 25., True)
    for frame in range(45):
        driver.step(frame / 10, None, None, strip, speed / 3.6)
    assert driver.corner == corner
    assert driver.state == "merge"


def test_pass_first_needs_overlap_then_visible_rear_clearance(monkeypatch):
    driver = OpticalMerge("left", pass_first=True)
    monkeypatch.setattr("optical_merge.paint_lines", lambda *_: [(-1.75, 0., 0.), (1.75, 0., 0.)])
    strip = Mock()
    strip.missing = []
    empty = Gap(math.inf, math.inf, True)
    frame = 0

    def advance(target, speed, ticks):
        nonlocal frame
        strip.observe.side_effect = lambda images, center, *args: target if center < -2 else empty
        for _ in range(ticks):
            driver.step(frame / 10, None, None, strip, speed / 3.6)
            frame += 1

    advance(Gap(-1., -1., False, .8), 12., 35)
    assert driver.passing and driver.state == "observe"
    advance(empty, 25., 35)
    assert driver.state == "observe"
    advance(Gap(math.inf, 22., True), 25., 35)
    assert driver.state == "merge"


@pytest.mark.parametrize("back, expected", [(8.8, "observe"), (10., "merge"), (35., "merge")])
def test_rolling_slot_uses_current_speed_and_accepts_larger_clear_gap(monkeypatch, back, expected):
    driver = OpticalMerge("left")
    monkeypatch.setattr("optical_merge.paint_lines", lambda *_: [(-1.75, 0., 0.), (1.75, 0., 0.)])
    strip = Mock()
    strip.observe.side_effect = lambda images, center, *args: (
        Gap(4., back, True) if center < -2 else Gap(math.inf, math.inf, True))
    for tick in range(12):
        driver.step(tick / 10, None, None, strip, 24/3.6)
    assert driver.state == expected
