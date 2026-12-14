"""Optical signal recognition and fresh-frame movement authority."""
import cv2
import numpy as np
import pytest

from collision_avoidance_system.rgb_signal import LampReading, SignalTracker, find_signal, read_signal


def scene(active, pitch=14, x=80, y=48):
    centers = [(x + slot*pitch, y) for slot in range(4)]
    image = np.full((100, 245, 3), (198, 180, 162), np.uint8)
    cv2.rectangle(image, (x-pitch//2, y-pitch//2), (x + 3*pitch + pitch//2, y+pitch//2),
                  (28, 29, 25), -1)
    for i in active:
        cx, cy = centers[i]
        color = [(13, 0, 198), (0, 218, 255), (0, 225, 0), (0, 225, 0)][i]
        radius = max(1, round(pitch*.30))
        if i == 2:
            cv2.arrowedLine(image, (cx+radius, cy), (cx-radius, cy), color, max(1, radius//2),
                            line_type=cv2.LINE_AA, tipLength=.5)
        else:
            cv2.circle(image, (cx, cy), radius, color, -1, cv2.LINE_AA)
    return image, centers


@pytest.mark.parametrize('pitch', [6, 12, 21])
@pytest.mark.parametrize('active,expected', [
    ([0], LampReading('red')), ([1], LampReading('amber')), ([3], LampReading('green')),
    ([0, 2], LampReading('red', True)), ([2, 3], LampReading('green', True)),
    ([0, 1], LampReading('red', red_amber=True)), ([], None), ([0, 3], None),
])
def test_horizontal_lamp_combinations(pitch, active, expected):
    image, centers = scene(active, pitch=pitch)
    assert read_signal(image, centers) == expected


def test_only_observed_approach_can_authorize():
    image, mine = scene([0])
    other_image, other = scene([3], x=165)
    image[:, 150:] = other_image[:, 150:]
    assert read_signal(image, mine) == LampReading('red')
    assert read_signal(image, other) == LampReading('green')
    image[:, 60:149] = (25, 170, 36)
    assert read_signal(image, mine) is None
    assert read_signal(image, [(1, 3), (8, 3), (15, 3), (22, 3)]) is None


def test_green_sign_white_glare_and_wrong_slot_fail_closed():
    image, centers = scene([3])
    image[:] = (10, 150, 10)
    assert read_signal(image, centers) is None
    image[:], _ = scene([3])
    cv2.circle(image, centers[0], 5, (220, 220, 220), -1)
    assert read_signal(image, centers) is None
    cv2.circle(image, centers[0], 5, (8, 210, 20), -1)
    assert read_signal(image, centers) is None


def test_obscured_applicable_red_slot_cannot_grant_a_visible_green():
    image, centers = scene([3], pitch=8)
    # A beam crossing an unlit lens was visible in the low-resolution
    # forward sensor. Treat a covered slot as ambiguous.
    cv2.line(image, (centers[0][0]-3, 48), (centers[0][0]+3, 48), (212, 212, 212), 2)
    assert read_signal(image, centers) is None


def test_no_cached_green_across_unseen_or_stale_frames():
    tracker = SignalTracker()
    green, red = LampReading('green'), LampReading('red')
    def sample(frame, stamp, now, reading, key='approach'):
        return tracker.update(key, frame, stamp, now, reading)
    assert sample(5, 1., 1.1, green) is None
    assert sample(5, 1., 1.2, green) is None
    assert sample(6, 1.1, 1.2, green) == green
    assert sample(6, 1.1, 1.2, green, key='crossing') is None
    assert sample(6, 1.1, 2., green) is None
    assert sample(16, 2.1, 2.2, green) is None
    assert sample(17, 2.2, 2.3, None) is None
    assert sample(18, 2.3, 2.4, green) is None
    assert sample(19, 2.4, 2.5, red) == red
    arrow = LampReading('red', True)
    assert sample(20, 2.5, 2.6, arrow) is None
    assert sample(21, 2.6, 2.7, arrow) == arrow
    assert sample(20, 2.5, 2.7, arrow) is None

def test_full_frame_selection_with_other_lane_and_ambiguous_heads():
    image = np.full((384, 640, 4), 185, np.uint8)
    def add_head(cx, cy, active):
        image[cy-7:cy+8, cx-27:cx+28] = (8, 8, 8, 255)
        for slot in active:
            color = (0, 0, 205, 255) if slot == 0 else (0, 215, 0, 255)
            cv2.circle(image, (cx+(slot*10-15), cy), 3, color, -1)
    add_head(176, 137, [3])  # Other road, off the driving axis
    assert find_signal(image)[0] is None
    add_head(306, 139, [0, 2])
    assert find_signal(image)[0] == LampReading('red', left=True)
    add_head(367, 141, [3])  # Two plausible heads; the other green must not release the car
    assert find_signal(image)[0] is None


def test_facade_windows_above_signal_do_not_block_through_green():
    # Reproduce the observed image-plane sizes. The windows have a similar
    # aspect ratio, but sit far too high to be a head of that apparent width.
    image=np.full((288,480,4),180,np.uint8)
    image[104:112,258:294]=(8,8,8,255)
    image[43:55,302:352]=(13,13,13,255)
    image[55:65,302:351]=(13,13,13,255)
    cv2.circle(image,(286,107),2,(0,215,0,255),-1)
    assert find_signal(image)[0]==LampReading('green')
