"""Measure the passing lane with temporary, outward-facing depth cameras."""

from collections import deque
import math

import carla
import numpy as np

from collision_avoidance_system.lane_geometry import lane_walk


def lane_shape(lane, forward_gap):
    """Sample the static lane shape relative to its own tangent."""
    points = list(reversed(list(lane_walk(lane, 66, 2., backward=True))))
    points.extend(list(lane_walk(lane, forward_gap + 5, 2.))[1:])
    # Extend the last tangent across a nearby segment boundary for visibility checks.
    first, last = points[0].transform, points[-1].transform
    centers = [first.location - first.get_forward_vector()*70]
    centers.extend(w.transform.location for w in points)
    centers.append(last.location + last.get_forward_vector()*(forward_gap+5))
    coords = np.array([(p.x, p.y, p.z, 1.) for p in centers]).T
    local = np.asarray(lane.transform.get_inverse_matrix()) @ coords
    anchor = min(range(local.shape[1]), key=lambda i: abs(local[0,i])+abs(local[1,i]))
    lo = hi = anchor
    while lo and local[0,lo] > local[0,lo-1]:
        lo -= 1
    while hi+1 < local.shape[1] and local[0,hi+1] > local[0,hi]:
        hi += 1
    return local[:3,lo:hi+1]



def fit_lane_markings(image, shape, width, offset, slope):
    """Register target-lane boundaries to the calibrated front segmentation image."""
    if image.encoding != 'bgra8' or image.width != 640 or image.height != 384:
        return None
    pixels = np.ndarray((image.height, image.width, 4), np.uint8, buffer=image.data,
                        strides=(image.step, 4, 1))
    # Front camera calibration: x=2 m, z=2 m, horizontal FOV=90 degrees.
    # Back-project road paint on the near pavement. Sample independent rows
    # so a wide foreground stripe does not outweigh the distant dashed line.
    rows = np.arange(218, 325, 2)
    paint = np.all(pixels[rows, :, :3] == (50, 234, 157), axis=2)
    stations, residuals = [], []
    for row, mask in zip(rows, paint):
        cols = np.flatnonzero(mask)
        if not len(cols):
            continue
        depth = 640. / (row + .5 - 192.)
        x = 2. + depth
        y = (cols + .5 - 320.) * depth / 320.
        curve = np.interp(x, shape[0], shape[1])
        predicted = curve + offset + slope*x
        for edge in (-width/2, width/2):
            candidates = y[np.abs(y-predicted-edge) < min(1.2, width*.36)]
            if len(candidates):
                stations.append(x)
                residuals.append(np.median(candidates) - curve - edge)
    if len(stations) < 6 or np.ptp(stations) < 4:
        return None
    x, y = np.asarray(stations), np.asarray(residuals)
    design = np.column_stack((np.ones_like(x), x))
    fit = np.linalg.lstsq(design, y, rcond=None)[0]
    valid = np.abs(y-design@fit) < .32
    if np.count_nonzero(valid) < 6 or np.ptp(x[valid]) < 4:
        return None
    offset, slope = np.linalg.lstsq(design[valid], y[valid], rcond=None)[0]
    return (offset, slope) if abs(slope) < .65 else None


class RangeHistory:
    """Estimate approach speed from successive camera surface distances."""
    def __init__(self):
        self.samples = deque()

    def update(self, stamp, distance):
        if not math.isfinite(distance):
            self.samples.clear()
            return 0.
        if self.samples:
            last_stamp, last_range = self.samples[-1]
            dt = stamp - last_stamp
            # Discontinuities can be a different surface entering the strip.
            # Start a new track rather than interpreting a range jump as speed.
            if dt <= 0 or dt > .5 or abs(distance-last_range) > 1.2 + 22*dt:
                self.samples.clear()
        while self.samples and stamp - self.samples[0][0] > .85:
            self.samples.popleft()
        closing = 0.
        if self.samples and stamp-self.samples[0][0] >= .18:
            t, previous = self.samples[0]
            closing = max(0., (previous-distance)/(stamp-t))
        self.samples.append((stamp, distance))
        return closing


class LaneCameras:
    """Observe the lane ahead, alongside and behind the car during a lane change."""

    WIDTH = 240
    HEIGHT = 112
    FOV = 150

    def __init__(self, world, ego):
        self.world, self.ego = world, ego
        self.box = ego.bounding_box
        self.reason = "waiting for images"
        self.markings = deque(maxlen=8)
        self.lane_fit = None
        self.direction = None
        self.sensors = []
        self.extrinsics = []
        self.frames = {}
        self.rear_track = RangeHistory()
        self.front_track = RangeHistory()
        self.front_closing = 0.
        self.last = None
        self.ready_at = 0.0
        self.front = self.rear = self.closing = 0.0
        self.focal = self.WIDTH / (2 * math.tan(math.radians(self.FOV / 2)))
        rows, cols = np.mgrid[0:self.HEIGHT:2, 0:self.WIDTH:2]
        self.side = (cols + 0.5 - self.WIDTH / 2) / self.focal
        self.up = (self.HEIGHT / 2 - rows - 0.5) / self.focal
        self.visible = False
        self.next_report = 0.0

    def close(self):
        for sensor in self.sensors:
            sensor.stop()
            sensor.destroy()
        self.sensors.clear()
        self.extrinsics.clear()
        self.frames = {}
        self.front_track.samples.clear()
        self.rear_track.samples.clear()
        self.lane_fit = None
        self.direction = self.last = None
        self.visible = False

    def open(self, direction, now):
        self.close()
        self.direction = direction
        self.ready_at = now + 0.45
        sign = -1 if direction == 'left' else 1
        box = self.box.extent
        bp = self.world.get_blueprint_library().find('sensor.camera.depth')
        for key, value in [('image_size_x', self.WIDTH), ('image_size_y', self.HEIGHT),
                           ('fov', self.FOV), ('sensor_tick', 0.12)]:
            bp.set_attribute(key, str(value))
        # Camera views overlap alongside the doors.
        frames = self.frames
        for i, (x, yaw) in enumerate(((-box.x * 0.6, 40), (box.x * 0.6, 140))):
            tf = carla.Transform(carla.Location(x=x, y=sign * (box.y + 0.10), z=2.25),
                                 carla.Rotation(yaw=sign * yaw, pitch=-10))
            sensor = self.world.try_spawn_actor(bp, tf, attach_to=self.ego)
            if sensor is None:
                self.close()
                return
            self.sensors.append(sensor)
            self.extrinsics.append(np.asarray(tf.get_matrix()))
            frames[i] = deque(maxlen=5)
            sensor.listen(frames[i].append)

    def visible_samples(self, mount, depth, samples):
        """Check that a camera ray reaches each target-lane sample."""
        x, y, z, _ = np.linalg.inv(mount) @ samples
        forward = x > 0.1
        distance = np.where(forward, x, 1.0)
        col = np.rint(self.WIDTH / 2 - 0.5 + self.focal * y / distance).astype(int)
        row = np.rint(self.HEIGHT / 2 - 0.5 - self.focal * z / distance).astype(int)
        inside = forward & (col >= 0) & (col < self.WIDTH) & (row >= 0) & (row < self.HEIGHT)
        visible = np.zeros(len(x), dtype=bool)
        visible[inside] = depth[row[inside], col[inside]] > x[inside] - 0.35
        return visible

    def blocked(self, direction, lane, now, forward_gap=17):
        if direction != self.direction:
            previous_fit = self.lane_fit
            self.open(direction, now)
            if previous_fit is not None:
                # During an abort the old and new observed strips are adjacent.
                step = -lane.lane_width if direction == 'left' else lane.lane_width
                self.lane_fit = previous_fit[0] + step, previous_fit[1]
            self.reason = 'opening side cameras'
            return True
        front_frames = {img.frame:img for img in tuple(self.frames[0])}
        pair = next(((front_frames[img.frame], img) for img in reversed(tuple(self.frames[1]))
                     if img.frame in front_frames), None)
        if pair is None or abs(now-pair[0].timestamp) > .5:
            self.reason = 'no recent synchronized depth images'
            self.visible = False
            return True
        images = pair
        stamp = images[0].timestamp
        if self.last == stamp:
            return self.insufficient_gap(now, forward_gap)

        front, rear = math.inf, math.inf
        profile = lane_shape(lane, forward_gap)
        markings = tuple(self.markings)
        if not markings:
            self.reason = 'waiting for front lane image'
            self.visible = False
            return True
        def exposure_delta(msg):
            ts = msg.header.stamp
            return abs(ts.sec+ts.nanosec*1e-9-stamp)
        marking = min(markings, key=exposure_delta)
        ts = marking.header.stamp
        if abs(ts.sec + ts.nanosec*1e-9 - stamp) > .45:
            self.reason = 'front lane image out of date'
            self.visible = False
            return True
        prior = self.lane_fit or ((-1 if direction == 'left' else 1)*lane.lane_width, 0.)
        fit = fit_lane_markings(marking, profile, lane.lane_width, *prior)
        if fit is None:
            self.reason = 'target lane markings not resolved'
            self.visible = False
            return True
        self.lane_fit = fit
        profile[1] += fit[0] + fit[1]*profile[0]
        box = self.box
        distances = np.arange(-61, forward_gap + 2, 3.)
        center_y = np.interp(distances, profile[0], profile[1])
        ground_z = np.interp(distances, profile[0], profile[2])
        samples = np.stack((distances, center_y, ground_z + .9, np.ones_like(distances)))
        # Once the car is in the lane, its body occupies part of the sampled strip.
        seen = ((np.abs(samples[0] - box.location.x) <= box.extent.x + 0.3)
                & (np.abs(samples[1] - box.location.y) <= box.extent.y + 0.3))
        for image, mount in zip(images, self.extrinsics):
            bgra = np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)
            depth = (bgra[:, :, 2].astype(float) + 256. * bgra[:, :, 1]
                     + 65536. * bgra[:, :, 0]) * (1000. / 16777215)
            seen |= self.visible_samples(mount, depth, samples)
            depth = depth[::2, ::2]
            valid = (depth > 0.12) & (depth < 70)
            d = depth[valid]
            xyz = np.stack([d, d * self.side[valid], d * self.up[valid], np.ones_like(d)])
            # Reject our visible body at exposure time, including while steering.
            local = mount @ xyz
            own = ((np.abs(local[0] - box.location.x) <= box.extent.x + 0.12)
                   & (np.abs(local[1] - box.location.y) <= box.extent.y + 0.12))
            s = local[0]
            lateral = local[1] - np.interp(s, profile[0], profile[1])
            height = local[2] - np.interp(s, profile[0], profile[2])
            # At long range, the vertical extent of a pixel can exceed the curb height.
            ground_band = 0.20 + 0.55 * d / self.focal
            occupied = (~own & (s >= -65) & (s <= max(42., forward_gap+12))
                        & (height > ground_band) & (height < 3.3)
                        & (np.abs(lateral) < lane.lane_width / 2 + 0.15))
            gaps = s[occupied]
            if np.any(gaps >= 0):
                front = min(front, float(np.min(gaps[gaps >= 0])))
            if np.any(gaps < 0):
                rear = min(rear, float(-np.max(gaps[gaps < 0])))
        self.closing = self.rear_track.update(stamp, rear)
        self.front_closing = self.front_track.update(stamp, front)
        self.front, self.rear, self.last = front, rear, stamp
        coverage = max(35., 14 + 3 * self.closing)
        # A detected vehicle occludes the road beyond its nearest surface.
        # Check the free space up to it, then judge its measured closing rate.
        required = (distances >= -min(coverage, rear)) & (distances <= min(forward_gap, front))
        self.visible = (coverage <= 61 and profile[0,0] <= -coverage and profile[0,-1] >= forward_gap
                        and bool(np.all(seen[required])))
        self.reason = ('close surface' if self.front < forward_gap + 3*self.front_closing or self.rear < 14+3*self.closing
                       else 'incomplete view' if not self.visible else 'clear')
        if self.insufficient_gap(now, forward_gap) and now >= self.next_report and now >= self.ready_at:
            print(f'Passing lane {direction}: ahead {front:.1f} m, behind {rear:.1f} m, '
                  f'closing {self.closing:.1f} m/s, unseen {distances[required & ~seen].tolist()}', flush=True)
            self.next_report = now + 5
        return self.insufficient_gap(now, forward_gap)

    def insufficient_gap(self, now, forward_gap):
        return (now < self.ready_at or not self.visible or self.front < forward_gap + 3*self.front_closing
                or self.rear < 14 + 3 * self.closing
                or (self.rear < 30 and len(self.rear_track.samples) < 2))
