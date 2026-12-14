"""Check a protected left's swept path using paired semantic and depth images."""
from collections import deque
import math

import carla
import cv2
import numpy as np


WIDTH, HEIGHT, FOV = 320, 160, 145.
FOCAL = WIDTH / (2. * math.tan(math.radians(FOV / 2.)))
MAX_AGE = .35


def sample_path(turn, first_point, pose, front):
    """Sample the remaining connector at 0.6 m, including its entry and exit."""
    entry = turn.line.location
    points = ([entry] if first_point == 0 else []) + turn.movement[max(0, first_point - 1):]
    if len(points) < 2:
        points = turn.movement[-2:]
    if len(points) < 2:
        return np.empty((0, 3))
    path = np.array([(p.x, p.y, p.z) for p in points])
    lengths = np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1)
    path = path[np.r_[True, lengths > .02]]
    if len(path) < 2:
        return np.empty((0, 3))
    tangent = path[-1] - path[-2]
    path = np.vstack((path, path[-1] + 8. * tangent / np.linalg.norm(tangent[:2])))
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path[:, :2], axis=0), axis=1))]
    samples = np.arange(0., arc[-1], .6)
    path = np.column_stack([np.interp(samples, arc, coordinates) for coordinates in path.T])
    nose = pose.transform(carla.Location(x=front))
    nearest = np.argmin(np.hypot(path[:, 0] - nose.x, path[:, 1] - nose.y))
    return path[nearest:nearest + 46]


def visibility(depth, camera, path, half_width):
    """Check that both sides of the near swept lane are actually in view."""
    if len(path) < 2:
        return False
    tangent = np.gradient(path[:, :2], axis=0)
    normal = np.column_stack((-tangent[:, 1], tangent[:, 0]))
    normal /= np.maximum(.01, np.linalg.norm(normal, axis=1))[:, None]
    probes = np.repeat(path[:, None, :], 3, axis=1)
    probes[:, :, :2] += normal[:, None, :] * np.array([-.8, 0., .8])[None, :, None] * half_width
    probes = probes[:, :, None, :] + np.array([[0., 0., .65], [0., 0., 1.25]])
    local = (probes - camera[:3, 3]) @ camera[:3, :3]
    x, y, z = local.transpose(3, 0, 1, 2)
    col = np.rint(WIDTH / 2 - .5 + FOCAL * y / np.maximum(x, .1)).astype(int)
    row = np.rint(HEIGHT / 2 - .5 - FOCAL * z / np.maximum(x, .1)).astype(int)
    inside = (x > .15) & (col >= 0) & (col < WIDTH) & (row >= 0) & (row < HEIGHT)
    measured = depth[row.clip(0, HEIGHT - 1), col.clip(0, WIDTH - 1)]
    visible = np.any(inside & (measured >= x - .25), axis=2)
    # The bumper blocks the camera's view of the road immediately beneath it.
    # The existing forward safety camera also guards objects at the nose.
    inspect = np.linalg.norm(path[:, :2] - camera[None, :2, 3], axis=1) >= 2.
    return bool(inspect.any() and visible[inspect].all())


class LeftTurnCamera:
    def __init__(self):
        self.key = None
        self.sensors = []
        self.images = [deque(maxlen=8), deque(maxlen=8)]
        self.mount = None
        self.last_stamp = None
        self.last_pose = None
        self.status = 'waiting for camera'
        self.previous = []

    def close(self):
        for sensor in self.sensors:
            try:
                if sensor.is_alive:
                    sensor.stop()
                    sensor.destroy()
            except RuntimeError:
                pass
        self.sensors.clear()
        # Callbacks from an old sensor cannot enter the next turn's buffers.
        self.images = [deque(maxlen=8), deque(maxlen=8)]
        self.key = self.last_stamp = self.last_pose = None
        self.previous = []
        self.status = 'waiting for camera'

    def open(self, world, ego):
        box = ego.bounding_box
        mount = carla.Transform(carla.Location(x=box.location.x + box.extent.x - .20,
                                               y=-.3 * box.extent.y, z=1.85),
                                carla.Rotation(yaw=-30., pitch=-9.))
        self.mount = np.asarray(mount.get_matrix())
        library = world.get_blueprint_library()
        for name, queue in zip(('semantic_segmentation', 'depth'), self.images):
            bp = library.find('sensor.camera.' + name)
            for k, v in [('image_size_x', WIDTH), ('image_size_y', HEIGHT),
                         ('fov', FOV), ('sensor_tick', .1)]:
                bp.set_attribute(k, str(v))
            sensor = world.try_spawn_actor(bp, mount, attach_to=ego)
            if sensor is None:
                self.close()
                return False
            self.sensors.append(sensor)
            sensor.listen(queue.append)
        return True

    def classify(self, tags, depth, camera, path, half_width, stamp, ego_box=None):
        if not np.any(tags) or not np.any(np.isfinite(depth) & (depth > .1)):
            return 'waiting for camera'
        if len(path) < 2:
            return 'view obstructed'
        current = []
        status = 'clear'
        for lo, hi, label in ((12, 13, 'pedestrian'), (14, 19, 'vehicle')):
            mask = (tags >= lo) & (tags <= hi) & (depth > .1) & (depth < 45.)
            if not mask.any():
                continue
            n, components = cv2.connectedComponents(mask.astype(np.uint8))
            for group in range(1, n):
                row, col = np.nonzero(components == group)
                if len(row) < 2:
                    continue
                d = depth[row, col]
                local = np.column_stack((d, (col + .5 - WIDTH/2) * d / FOCAL,
                                         (HEIGHT/2 - row - .5) * d / FOCAL))
                if ego_box is not None and label == 'vehicle':
                    body = local @ self.mount[:3, :3].T + self.mount[:3, 3]
                    c, e = ego_box.location, ego_box.extent
                    inside_ego = np.all(abs(body - (c.x, c.y, c.z)) <=
                                        np.array((e.x, e.y, e.z)) + .03, axis=1)
                    local = local[~inside_ego]
                    if not len(local):
                        continue
                world = local @ camera[:3, :3].T + camera[:3, 3]
                # A large silhouette can dominate the side camera at close range.
                # Keep its extremities rather than relying on a single centroid.
                points = world[::max(1, len(world)//256)]
                delta = points[:, None, :] - path[None, :, :]
                on_level = (delta[:, :, 2] > -.3) & (delta[:, :, 2] < 3.)
                if np.any(on_level & ((delta[:, :, :2]**2).sum(axis=2) < (half_width + .45)**2)):
                    status = label
                center = np.median(world, axis=0)
                current.append((label, center))
                dt = stamp - self.last_stamp if self.last_stamp is not None else 0.
                past = [p for kind, p in self.previous if kind == label]
                if not past or not 0 < dt <= MAX_AGE:
                    continue
                near = min(past, key=lambda p: np.linalg.norm(center - p))
                motion = (center - near) / dt
                speed = np.linalg.norm(motion[:2])
                if not .5 < speed < (5. if label == 'pedestrian' else 22.):
                    continue
                # Estimate a short time-to-conflict from image motion only.
                future = center + np.arange(.25, 2.01, .25)[:, None] * motion
                delta = future[:, None, :] - path[None, :, :]
                if np.any((abs(delta[:, :, 2]) < 2.) &
                          ((delta[:, :, :2]**2).sum(axis=2) < (half_width + .65)**2)):
                    status = label
        self.previous = current
        if status == 'clear' and not visibility(depth, camera, path, half_width):
            return 'view obstructed'
        return status

    def status_for(self, world, ego, turn, first_point, odometry, now):
        if turn.key != self.key or (self.last_stamp is not None and now < self.last_stamp - .05):
            self.close()
            self.key = turn.key
        if not self.sensors and not self.open(world, ego):
            return self.status
        semantics, depths = [{i.frame: i for i in tuple(q)} for q in self.images]
        common = sorted(semantics.keys() & depths.keys())
        if not common or not odometry or not -.05 <= now - depths[common[-1]].timestamp <= MAX_AGE:
            self.status = 'waiting for camera'
            self.previous = []
            return self.status
        observed = []
        current = odometry[-1][1]
        if self.last_pose is not None:
            if (self.last_pose.location.distance(current.location) > 6. or
                    self.last_pose.get_forward_vector().dot(current.get_forward_vector()) < .75):
                self.status = 'waiting for camera'
                self.previous = []
                observed.append(self.status)
        # Do not miss a short-lived hazard between controller callbacks.
        for frame in common:
            image = depths[frame]
            stamp = image.timestamp
            if now - stamp > MAX_AGE or (self.last_stamp is not None and stamp <= self.last_stamp):
                continue
            exposure, pose = min(odometry, key=lambda pair: abs(pair[0] - stamp))
            if (abs(exposure - stamp) > .18 or pose.location.distance(current.location) > 6. or
                    pose.get_forward_vector().dot(current.get_forward_vector()) < .75):
                self.previous = []
                self.status = 'waiting for camera'
                return self.status
            shape = (HEIGHT, WIDTH, 4)
            raw = np.frombuffer(image.raw_data, np.uint8).reshape(shape).astype(np.float32)
            depth = (raw[:, :, 2] + raw[:, :, 1]*256 + raw[:, :, 0]*65536) * (1000./16777215.)
            tags = np.frombuffer(semantics[frame].raw_data, np.uint8).reshape(shape)[:, :, 2]
            box = ego.bounding_box
            path = sample_path(turn, first_point, pose, box.location.x + box.extent.x)
            camera = np.asarray(pose.get_matrix()) @ self.mount
            if self.last_stamp is not None and stamp - self.last_stamp > MAX_AGE:
                self.previous = []
                observed.append('waiting for camera')
            self.status = self.classify(tags, depth, camera, path, box.extent.y, stamp, box)
            self.last_stamp = stamp
            self.last_pose = pose
            observed.append(self.status)
        return next((status for status in observed if status != 'clear'), self.status)
