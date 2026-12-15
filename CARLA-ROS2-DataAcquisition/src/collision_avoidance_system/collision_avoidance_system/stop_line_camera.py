"""Range a painted transverse stripe from a level front RGB camera."""
from math import cos, hypot, radians, sin, tan

import numpy as np


def painted_bar(image, fov):
    """Return near-edge forward range from the lens, and its image row.

    All project front cameras are level, 2 m above the road. Compare paint
    to asphalt on both sides of the band across 2.3 m of the driving lane.
    """
    h, w = image.shape[:2]
    f = w / (2 * tan(radians(fov) / 2))
    horizon = (h - 1) / 2
    rows = np.arange(int(horizon + f * 2 / 38) + 1, h)
    distance = 2 * f / (rows - horizon)
    cols = np.rint((w-1)/2 + f*np.linspace(-1.15, 1.15, 31) / distance[:, None]).astype(int)
    # Keep an asphalt sample in front of and behind the stripe. The offsets
    # grow in pixels as the same width of paint approaches the camera.
    paint = image[rows[:, None], cols, :3].astype(np.int16)
    # A zebra crossing or pavement arrow may border the stop bar.
    # Search a short physical interval on each side for exposed asphalt.
    background = []
    for side in (-1, 1):
        samples = []
        for span in (.35, .60, .90):
            probe = np.rint(horizon + 2*f/(distance + side*span)).astype(int)
            probe = np.maximum(rows+1, probe) if side < 0 else np.minimum(rows-1, probe)
            sample = image[np.minimum(h-1, probe)[:, None], cols, :3].mean(2)
            samples.append(sample)
        background.append(np.minimum.reduce(samples))
    bright = paint.mean(2) - np.maximum(*background) >= 9
    neutral = paint.max(2) - paint.min(2) < 34
    # Near the horizon a single row may cover several metres of pavement.
    # Such a band cannot give a reliable near edge for the stopping target.
    row_span = distance - 2*f/(rows+1-horizon)
    valid = (row_span <= .8) & ((bright & neutral).mean(1) >= .80) & (distance > 2*f/(h-1-horizon)+.60)
    hits = np.flatnonzero(valid)
    if not hits.size:
        return None
    for group in reversed(np.split(hits, np.flatnonzero(np.diff(hits) > 1) + 1)):
        start, end = group[0], group[-1]
        if distance[start] - distance[end] <= .85:
            return 2*f/(rows[end] + .5 - horizon), int(rows[end])
    return None


class StopLineCamera:
    """Track a confirmed RGB line through the short blind spot under the hood."""
    def __init__(self, fov, bumper):
        self.fov = fov
        self.bumper = bumper
        self.reset()

    def reset(self):
        self.key = self.frame = self.point = self.pending = self.last_pose = None
        self.last_seen = -1.

    def gap(self, key, frames, odometry, now):
        if key != self.key:
            self.reset()
            self.key = key
        if not odometry:
            return None
        _, current = odometry[-1]
        xy = current.location
        if self.last_pose and xy.distance(self.last_pose) > 4:
            self.reset()
            self.key = key
        self.last_pose = xy
        yaw = radians(current.rotation.yaw)
        def relative(point):
            return (point[0]-xy.x)*cos(yaw) + (point[1]-xy.y)*sin(yaw) - self.bumper
        for image in tuple(frames):
            if self.frame is not None and image.frame <= self.frame:
                continue
            if not -.001 <= now-image.timestamp <= .45:
                continue
            stamp, pose = min(odometry, key=lambda row: abs(row[0]-image.timestamp))
            if abs(stamp-image.timestamp) > .16:
                continue
            self.frame = image.frame
            # Once the near edge enters the blind spot, keep that line;
            # the next visible white band can be the far side of a crossing.
            if self.point and relative(self.point) < 4.2:
                break
            pixels = np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)
            bar = painted_bar(pixels, self.fov)
            if bar is None:
                self.pending = None
                continue
            distance = bar[0] + 2.0  # front camera x in the vehicle frame
            heading = radians(pose.rotation.yaw)
            point = (pose.location.x + distance*cos(heading), pose.location.y + distance*sin(heading))
            if self.pending and hypot(point[0]-self.pending[0], point[1]-self.pending[1]) < 1.0:
                if self.point is None or abs(relative(point) - relative(self.point)) < 1.4:
                    self.point = point
                    self.last_seen = image.timestamp
            self.pending = point
        if not self.point or now-odometry[-1][0] > .65:
            return None
        gap = relative(self.point)
        if gap > 4.2 and now-self.last_seen > .75:
            self.point = self.pending = None
            return None
        return gap
