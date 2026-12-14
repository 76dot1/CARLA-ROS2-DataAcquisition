from types import SimpleNamespace

import carla
import cv2
import numpy as np
import pytest

from collision_avoidance_system.stop_line_camera import StopLineCamera, painted_bar


def test_rgb_ranges_nearest_transverse_paint_and_rejects_longitudinal_markings():
    road = np.full((384, 640, 3), 210, np.uint8)
    cv2.rectangle(road, (317, 207), (322, 380), (255,255,255), -1)
    assert painted_bar(road, 90.) is None
    for row in (232, 255):
        road[row:row+2, 235:405] = 242
    distance, row = painted_bar(road, 90.)
    assert row == 256 and distance == pytest.approx(640/65)


def test_blind_spot_carries_only_a_confirmed_paint_observation():
    tracker = StopLineCamera(90., 2.5)
    road = np.full((384, 640, 4), 200, np.uint8)
    road[333:341, 160:480] = 248
    def sample(n, x, pixels):
        image = SimpleNamespace(frame=n, timestamp=n/10, raw_data=pixels.tobytes(), width=640, height=384)
        pose = carla.Transform(carla.Location(x=x))
        return tracker.gap(7, [image], [(n/10, pose)], n/10)
    assert sample(1, 0., road) is None
    distance = sample(2, 0., road)
    blank = np.full_like(road, 200)
    assert 3.6 < distance < 4.2
    assert sample(3, 3., blank) == pytest.approx(distance-3.)
    # With the stripe below the hood, a lost RGB frame at the instant of
    # crossing still leaves a signed range from the confirmed line and odometry.
    crossed = carla.Transform(carla.Location(x=distance+.02))
    assert tracker.gap(7, [], [(.4, crossed)], .4) == pytest.approx(-.02, abs=1e-5)
    assert sample(5, 24., blank) is None


def test_bar_between_crosswalk_and_lettering():
    road = np.full((384, 640, 3), 220, np.uint8)
    road[223:227, 240:400:2] = 249
    road[228:230, 240:400] = 252
    road[231:238, 316:328] = 248
    detection = painted_bar(road, 90.)
    assert detection is not None and detection[1] == 229


def test_broken_crosswalk_stripes_do_not_supply_a_line_range():
    image = np.full((384, 640, 3), 175, np.uint8)
    for x in range(195, 445, 12):
        image[250:263, x:x+6] = 248
    assert painted_bar(image, 90.) is None


def test_distant_single_row_mark_does_not_anchor_the_stop_position():
    image = np.full((384, 640, 3), 175, np.uint8)
    image[210, 280:360] = 245
    assert painted_bar(image, 90.) is None
