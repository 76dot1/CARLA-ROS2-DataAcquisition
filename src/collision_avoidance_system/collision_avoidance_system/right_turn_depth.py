"""Observe traffic entering a planned right turn with calibrated depth cameras."""
from collections import deque
import math

import carla
import numpy as np

from .longitudinal_control import approach_speed, stop_line_gap


STEP = 1.5
LOOK_BACK = 55.
# Minimum continuously visible road ahead of a conflict; use any additional
# measured contacts out to LOOK_BACK for the time-to-arrival check as well.
REQUIRED_SIGHT = 45.
WIDTH, HEIGHT, FOV = 320, 144, 140.
FOCAL = WIDTH / (2 * math.tan(math.radians(FOV / 2)))


def xyz(wp):
    p = wp.transform.location
    return (p.x, p.y, p.z)


def upstream(wp, length):
    """Follow all directed feeders, including branches in the observation range."""
    pending = [(wp, [], 0.)]
    while pending:
        last, path, covered = pending.pop()
        prev = last.previous(STEP) if covered < length else []
        if not prev:
            yield path[::-1]
        else:
            pending.extend((p, path + [p], covered + STEP) for p in prev)


class LaneStrip:
    def __init__(self, path, conflict, clearance_time, boundary):
        centers = np.array([xyz(w) for w in path])
        arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(centers, axis=0), axis=1))]
        self.gaps = arc[conflict] - arc
        normals = np.array([(w.transform.get_right_vector().x, w.transform.get_right_vector().y, 0.)
                            for w in path])
        widths = np.array([w.lane_width for w in path])
        offsets = np.array([-.28, 0., .28])
        spots = centers[:, None, :] + normals[:, None, :]*(widths[:, None, None]*offsets[None,:,None])
        probes = spots[:, :, None, :] + np.array([[0.,0.,.65], [0.,0.,1.25]])
        self.probes = np.c_[probes.reshape(-1,3), np.ones(probes.size//3)].T
        self.boundary = boundary
        self.inspected = False
        self.entered = False
        self.clearance_time = clearance_time
        self.track = deque()

    def evaluate(self, seen, hit, stamp):
        # A return close to the probe is itself evidence of occupancy. A
        # nearer occluder without a return on the lane leaves that lane unseen.
        hits = hit.reshape(-1,6).any(axis=1)
        visible = seen.reshape(-1,3,2).any(axis=2).sum(axis=1) >= 2
        gap = float(np.min(self.gaps[hits])) if hits.any() else math.inf
        needed = self.gaps <= min(gap, REQUIRED_SIGHT)
        if not np.all(visible[needed] | hits[needed]):
            self.track.clear()
            return 'traffic' if hits.any() else 'view obstructed'
        if not np.isfinite(gap):
            self.track.clear()
            return 'clear'
        if self.track:
            elapsed = stamp-self.track[-1][0]
            if elapsed > .5 or abs(gap-self.track[-1][1]) > STEP*2+22*elapsed:
                self.track.clear()
        while self.track and stamp-self.track[0][0] > 1.2:
            self.track.popleft()
        self.track.append((stamp, gap))
        elapsed = stamp-self.track[0][0]
        if gap < 6. or elapsed < .5:
            return 'traffic'
        closing = max(0., (self.track[0][1]-gap)/elapsed)
        return 'traffic' if gap < 6. + self.clearance_time*closing else 'clear'


def conflict_strips(road, turn):
    junction_wp = next((wp for p in turn.movement if (wp := road.get_waypoint(p)) and wp.is_junction), None)
    if junction_wp is None:
        return None
    edges = junction_wp.get_junction().get_waypoints(carla.LaneType.Driving)
    paths = []
    for start, end in edges:
        middle = list(start.next_until_lane_end(STEP))
        path = [start] + middle
        if path[-1].transform.location.distance(end.transform.location) > .1:
            path.append(end)
        paths.append(path)
    incoming = turn.approach.transform
    choices = [p for p in paths if p[0].transform.get_forward_vector().dot(incoming.get_forward_vector()) > .8
               and (p[-1].transform.rotation.yaw-incoming.rotation.yaw+180)%360-180 > 35]
    if not choices:
        return None
    own = min(choices, key=lambda p: p[0].transform.location.distance(incoming.location)
              + min(w.transform.location.distance(turn.movement[-1]) for w in p))
    center = np.array([xyz(w) for w in own])
    own_arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(center, axis=0), axis=1))]
    strips = []
    for path in paths:
        entry = path[0].transform
        if (entry.get_forward_vector().dot(incoming.get_forward_vector()) > .85
                and entry.location.distance(own[0].transform.location) < 8.):
            continue
        points = np.array([xyz(w) for w in path])
        distances = np.linalg.norm(points[:,None,:]-center[None,:,:], axis=2)
        overlap = np.argwhere(distances < .40*(path[0].lane_width+own[0].lane_width))
        if not len(overlap):
            continue
        first, last = int(overlap[:,0].min()), int(overlap[:,0].max())
        clear_time = (own_arc[overlap[:,1].max()] + 5.)/3.3 + 1.5
        segment = path[:last+1]
        # Observe the downstream edge too, until a passing vehicle clears the merge.
        for _ in range(3):
            following = segment[-1].next(STEP)
            if len(following) != 1:
                break
            segment.append(following[0])
        # Measure the remaining distance from the *whole car* to the near edge
        # of the conflicting lane. The stop line can be well before this edge.
        boundary = own[int(overlap[:,1].min())].transform
        cross_wp = path[first]
        normal = cross_wp.transform.get_right_vector()
        if normal.dot(incoming.location-cross_wp.transform.location) < 0:
            normal = normal * -1.
        if abs(normal.dot(boundary.get_forward_vector())) > .35:
            edge = cross_wp.transform.location + normal*(cross_wp.lane_width*.5)
            inward = math.degrees(math.atan2(-normal.y, -normal.x))
            boundary = carla.Transform(edge, carla.Rotation(yaw=inward))
        for prefix in upstream(path[0], max(0., LOOK_BACK - first*STEP)):
            strips.append(LaneStrip(prefix+segment, len(prefix)+first, clear_time, boundary))
    return strips


def read_probes(image, matrix, probes):
    x, y, z, _ = matrix @ probes
    d = np.maximum(.1, x)
    col = np.rint(WIDTH/2-.5 + FOCAL*y/d).astype(int)
    row = np.rint(HEIGHT/2-.5 - FOCAL*z/d).astype(int)
    inside = (x>.3) & (col>=0) & (col<WIDTH) & (row>=0) & (row<HEIGHT)
    seen, hit = np.zeros(len(x), bool), np.zeros(len(x), bool)
    raw = np.frombuffer(image.raw_data, np.uint8).reshape(HEIGHT,WIDTH,4)
    b, g, r = raw[row[inside],col[inside],:3].astype(float).T
    depth = (r+256*g+65536*b)*(1000./16777215.)
    seen[inside] = depth >= x[inside]-.15
    # Avoid assigning a roadside occluder to a distant lane.
    hit[inside] = np.abs(depth-x[inside])*np.sqrt(1+(y[inside]/d[inside])**2+(z[inside]/d[inside])**2) < .8
    return seen, hit


class RightTurnDepth:
    def __init__(self):
        self.sensors = []
        self.key = None
        self.strips = None
        self.clear_since = self.last = None
        self.at_line_since = None
        self.status = 'idle'

    def close(self):
        for sensor, _, _ in self.sensors:
            try:
                if sensor.is_alive:
                    sensor.stop()
                    sensor.destroy()
            except RuntimeError:
                pass
        self.sensors.clear()
        self.key = self.last = self.clear_since = None
        self.strips = None
        self.at_line_since = None
        self.status = 'idle'

    def open(self, world, ego):
        bp = world.get_blueprint_library().find('sensor.camera.depth')
        for k,v in [('image_size_x', WIDTH), ('image_size_y', HEIGHT), ('fov', FOV), ('sensor_tick', .1)]:
            bp.set_attribute(k, str(v))
        box = ego.bounding_box
        for side,yaw in ((-1,-74), (1,5)):
            mount = carla.Transform(carla.Location(x=box.extent.x-.15, y=side*(box.extent.y-.05), z=1.8),
                                    carla.Rotation(yaw=yaw, pitch=-5.))
            sensor = world.try_spawn_actor(bp, mount, attach_to=ego)
            if sensor is None:
                self.close()
                return False
            frames = deque(maxlen=6)
            self.sensors.append((sensor, np.array(mount.get_inverse_matrix()), frames))
            sensor.listen(frames.append)
        return True

    def limit(self, world, road, ego, turn, odometry, now, line_gap=None):
        if turn is None:
            if self.key is not None or self.sensors:
                self.close()
            return math.inf
        if not odometry:
            return 0.
        _, latest = odometry[-1]
        gap = (line_gap(turn.key[0]) if line_gap else stop_line_gap(latest, ego.bounding_box, turn.line))
        if self.key != turn.key:
            self.close()
            self.key = turn.key
        if gap is not None and gap > 28.:
            return math.inf
        hold = approach_speed(gap) if gap is not None else 0.
        if self.strips is None:
            self.strips = conflict_strips(road, turn)
        if self.strips is None:
            self.status = 'unknown junction geometry'
            return hold
        pending = []
        for strip in self.strips:
            if strip.entered:
                continue
            remaining = stop_line_gap(latest, ego.bounding_box, strip.boundary)
            if remaining <= 2.5 and not strip.inspected:
                strip.inspected = True
                self.clear_since = None
                self.last = None
            pending.append((strip, remaining))
        if not pending:
            self.status = 'entered' if self.strips else 'clear'
            return math.inf
        edge_gap = min(distance for _, distance in pending)
        # If the view becomes uncertain while turning, brake before the edge.
        # These caps are km/h. Leave enough distance to stop on the next image.
        if gap is None:
            # An unmarked entrance still has a crossing traffic boundary.
            # Creep only to the edge observable to the cross-traffic cameras.
            hold = min(4., approach_speed(edge_gap))
        else:
            hold = min(hold, approach_speed(edge_gap))
        peek_speed = min(4., max(1.4, 1.6 * max(0., edge_gap)))
        if not self.sensors and not self.open(world, ego):
            self.status = 'waiting for depth cameras'
            return hold
        frames = [dict((f.frame,f) for f in tuple(queue)) for _,_,queue in self.sensors]
        shared = frames[0].keys() & frames[1].keys()
        if not shared or now-frames[0][max(shared)].timestamp > .301:
            self.status = 'waiting for fresh depth'
            self.clear_since = None
            return hold
        # A ROS callback can span several camera exposures. Evaluate each
        # synchronized pair, including intervening traffic, in capture order.
        latest_frame = max(shared)
        stamp = frames[0][latest_frame].timestamp
        for frame in sorted(shared):
            images = [camera[frame] for camera in frames]
            captured = images[0].timestamp
            if self.last is None and frame != latest_frame:
                continue  # Start a fresh observation at this position.
            if self.last is not None and captured <= self.last:
                continue
            if self.last is None or captured-self.last > .301:
                self.clear_since = None
            exposure, pose = min(odometry, key=lambda pair: abs(pair[0]-captured))
            if abs(exposure-captured) > .2:
                self.clear_since = None
                self.status = 'waiting for localization'
                return hold
            self.last = captured
            inv = np.array(pose.get_inverse_matrix())
            matrices = [mount @ inv for _,mount,_ in self.sensors]
            status = 'clear'
            for strip, _ in pending:
                views = [read_probes(img,matrix,strip.probes) for img,matrix in zip(images,matrices)]
                result = strip.evaluate(views[0][0]|views[1][0], views[0][1]|views[1][1], captured)
                if result != 'clear':
                    status = result if status != 'traffic' else status
            self.status = status
            if status != 'clear':
                self.clear_since = None
            elif self.clear_since is None:
                self.clear_since = captured
        if self.clear_since is None or stamp-self.clear_since < .7:
            if (gap is None or gap <= 1.) and self.at_line_since is None:
                self.at_line_since = now
            if (self.status == 'view obstructed' and self.at_line_since is not None
                    and now-self.at_line_since > .7):
                return min(2., approach_speed(edge_gap))
            return hold
        # Use this tick's synchronized frames even at the boundary. A vehicle
        # newly visible in this frame must still revoke the previous clearance.
        for strip, remaining in pending:
            if remaining <= 0. and strip.inspected:
                strip.entered = True
        if all(strip.entered for strip in self.strips):
            self.status = 'entered'
            return math.inf
        return peek_speed if gap is None or gap < 3. else min(approach_speed(gap) + 3., 12.)
