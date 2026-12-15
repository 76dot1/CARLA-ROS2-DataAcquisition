"""Follow a stopped lead using synchronized front colour and metric depth images."""
from collections import deque
import math
import time

import cv2
import numpy as np

from .longitudinal_control import approach_speed
from .rgb_signal import find_signal, SignalTracker


def depth_ranges(depth):
    """Lens ranges to the lead surface and the nearest separate foreground obstacle.

    Both front cameras are mounted level at 2 m with a 90 degree horizontal FOV.
    Test physical width and height in the image, so paint and adjacent-lane
    traffic cannot supply a departure measurement.
    """
    h, w = depth.shape
    focal = w / 2.
    step = max(1, w // 240)
    rows = np.arange(h // 2, h, step)
    cols = np.arange(0, w, step)
    d = depth[np.ix_(rows, cols)]
    if np.count_nonzero(np.isfinite(d) & (d > 0)) < .95*d.size:
        return None, None
    lateral = (cols[None, :] - (w-1)/2.) * d / focal
    height = 2. - (rows[:, None] - (h-1)/2.) * d / focal
    upright = (d > .25) & (height > .28) & (height < 2.15)
    # During the first metres, include the flanks and narrow objects such as
    # legs. The wide lead candidate below cannot mask an object ahead of it.
    near = upright & (d < 9.) & (np.abs(lateral) < 1.85)
    near = cv2.medianBlur(near.astype('uint8'), 3).astype(bool)
    nearest = float(d[near].min()) if near.any() else math.inf
    mask = upright & (d < 38.) & (np.abs(lateral) < .85) & (height > .40) & (height < 1.80)
    if not mask.any():
        return math.inf, nearest
    # Separate neighbouring depth layers; a distant surface must not enlarge
    # a narrow nearer object into a vehicle-sized target.
    bands = np.unique(np.floor(d[mask] / .6).astype(int))
    for band in bands:
        region = mask & (d >= band*.6) & (d < (band+2)*.6)
        count, labels, stats, _ = cv2.connectedComponentsWithStats(region.astype('uint8'))
        for idx in range(1, count):
            if stats[idx, cv2.CC_STAT_AREA] < 6:
                continue
            component = labels == idx
            if np.ptp(lateral[component]) >= .68 and np.ptp(height[component]) >= .30:
                return float(np.percentile(d[component], 15)), nearest
    return math.inf, nearest


class StoppedQueue:
    def __init__(self):
        self.reset()

    def reset(self):
        self.active = self.following = self.receded = self.opening = False
        self.released_at = self.last_green = None
        self.blocked = False
        self.wait_gap = self.previous = self.last_stamp = self.clear_since = None
        self.distance = math.inf
        self.limit = math.inf

    @property
    def launching(self):
        return self.following and self.last_stamp - self.released_at <= 2.5

    @property
    def controls_launch(self):
        return self.wait_gap is not None or self.launching

    @property
    def green_visible(self):
        return self.last_green is not None and 0. <= self.last_stamp - self.last_green <= .65

    def pedals(self, target):
        """Initial pedal ramp from the exposure clock and optical clearance."""
        if not self.launching or target <= 0. or self.limit <= 0.:
            return 0., 1.
        ramp = .38 * max(0., self.last_stamp-self.released_at)
        return min(ramp, .40, .15 + .05*min(target, self.limit)), 0.

    def interrupt(self):
        self.receded = False
        self.last_green = None
        self.opening = False
        self.previous = self.clear_since = None
        self.limit = 0.

    def update(self, distance, stamp, through, nearest=math.inf):
        if self.last_stamp is not None and not 0 < stamp-self.last_stamp <= .45:
            self.interrupt()
        self.last_stamp = stamp
        if distance is None:
            self.interrupt()
            return
        if through == 'green':
            self.last_green = stamp
        elif through is not None:
            self.last_green = None
        self.blocked = nearest < 1.8 or nearest + .75 < min(9., distance)
        self.distance = distance
        if through in ('red', 'amber') and distance < 38.:
            self.active = True
        if not self.active:
            self.limit = math.inf
            return
        if math.isfinite(distance):
            self.clear_since = None
            if distance <= 4.45 and not self.following:
                if self.wait_gap is None or distance < self.wait_gap:
                    self.wait_gap = distance
                    self.receded = False
            if self.following and distance <= 4.3:
                self.following = False
                self.wait_gap = distance
                self.receded = False
            if self.wait_gap is not None and self.previous is not None:
                if self.wait_gap+.15 <= distance <= self.wait_gap+1.6:
                    self.opening = True
                if self.opening and (self.previous >= self.wait_gap+.25 and distance >= self.wait_gap+.30
                        and -.03 <= distance-self.previous < 1.8):
                    self.receded = True
                if distance < self.wait_gap+.15:
                    self.opening = self.receded = False
            self.previous = distance
        else:
            self.previous = None
            if self.clear_since is None:
                self.clear_since = stamp

        if self.wait_gap is not None:
            if self.blocked or not (self.receded and through == 'green'):
                self.limit = 0.
                return
            self.wait_gap = None
            self.following = True
            self.released_at = stamp
        if self.launching:
            if self.blocked or not self.green_visible:
                self.released_at = stamp
                self.limit = 0.
                return
        elif self.clear_since is not None and stamp-self.clear_since >= .8:
            self.reset()
            return
        self.limit = approach_speed(distance-3.5) if math.isfinite(distance) else 6.


class QueueCamera(StoppedQueue):
    """Image topics are the only perception inputs. Match by exposure timestamp."""
    def __init__(self):
        super().__init__()
        self.rgb = deque(maxlen=6)
        self.depth = deque(maxlen=6)
        self.tracker = SignalTracker()
        self.last_pair = -1
        self.last_arrival = 0.
        self.last_box = None

    def reset(self):
        super().reset()
        if hasattr(self, 'rgb'):
            self.rgb.clear()
            self.depth.clear()
            self.tracker.samples.clear()
            self.last_box = None
            self.last_pair = -1
            self.last_arrival = 0.

    @staticmethod
    def stamp(msg):
        return msg.header.stamp.sec * 10**9 + msg.header.stamp.nanosec

    def poll(self):
        colours = {self.stamp(m): m for m in self.rgb}
        pair = next(((self.stamp(m), m) for m in reversed(self.depth)
                     if self.stamp(m) in colours), None)
        if pair is None or pair[0] <= self.last_pair:
            if time.monotonic()-self.last_arrival > .4:
                self.interrupt()
            return
        seq, depth = pair
        colour = colours[seq]
        previous_pair = self.last_pair
        self.last_pair, self.last_arrival = seq, time.monotonic()
        if depth.encoding != '32FC1' or colour.encoding not in ('bgra8', 'bgr8'):
            self.interrupt()
            return
        confirmed = None
        # Consume consecutive colour exposures even when the control loop
        # skips a depth frame. Only the final exposure can authorize launch.
        for frame_time, msg in colours.items():
            if previous_pair < frame_time <= seq and seq-frame_time <= 350_000_000:
                confirmed = self.read_light(msg, frame_time)
                if confirmed and confirmed.through != 'green':
                    self.last_green = None
        metres = np.ndarray((depth.height, depth.width), '>f4' if depth.is_bigendian else '<f4',
                            depth.data, strides=(depth.step, 4))
        distance, nearest = depth_ranges(metres)
        self.update(distance, seq*1.e-9, confirmed.through if confirmed else None, nearest)

    def read_light(self, msg, frame_time):
        if msg.encoding not in ('bgra8', 'bgr8'):
            return None
        channels = 4 if msg.encoding == 'bgra8' else 3
        pixels = np.ndarray((msg.height, msg.width, channels), np.uint8, msg.data,
                            strides=(msg.step, channels, 1))
        reading, box = find_signal(pixels)
        if box and self.last_box:
            x, y, w, h = box
            px, py, pw, ph = self.last_box
            if min(x+w, px+pw) <= max(x, px) or min(y+h, py+ph) <= max(y, py):
                self.tracker.samples.clear()
                self.last_green = None
        self.last_box = box
        stamp = frame_time*1.e-9
        return self.tracker.update('front', frame_time, stamp, stamp, reading)
