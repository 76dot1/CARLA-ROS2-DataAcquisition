"""Click-placed hazards, LiDAR perception and pull-over helpers for Sketch Town.

Used by preview_alpha_visit.py only when --click, --lidar or --night is given.

* jet_returns     the drawn jets have no collision mesh, so the LiDAR rays are
                  intersected with the jet's shape (boxes fitted to the drawing)
                  here, the same ray cast CARLA does for meshes. Hits replace
                  the returns they occlude. No extra actor appears on screen.
* LidarPerception ray-cast LiDAR in the ego frame: obstacles inside the planned
                  corridor, size-based classes (JET/CAR/PERSON/OBJECT) and a
                  short track per cluster to tell oncoming traffic apart.
* Hazards         minimap in the demo window; clicks place a crossing jet,
                  an oncoming jet or a crossing pedestrian on the nearest road.

The driving decisions use only the ego GNSS/IMU estimate and the LiDAR scan.
Ground-truth poses are used to place hazards and to audit contacts, never as a
perception input.
"""
import math

import carla
import cv2
import numpy as np
import pygame

from collision_avoidance_system.sketch_exhibit import draw_exhibit
from sketch_traffic import overlaps, rounded_path


LIDAR_Z = 2.4            # sensor height above the ego origin (ground)
GROUND_Z = -LIDAR_Z      # flat Sketch Town ground in the sensor frame
OBSTACLE_MIN_Z = GROUND_Z + .35
OBSTACLE_MAX_Z = GROUND_Z + 5.0
BODY_X, BODY_Y = 2.9, 1.35   # ignore returns from the ego body
FRONT_OVERHANG = 2.5     # ego centre to front bumper
CORRIDOR = 1.7           # half width of the swept path checked for obstacles
PULL_OFFSET = 4.0        # metres to the right when yielding on a 7 m lane
LIDAR_CHANNELS, LIDAR_UPPER, LIDAR_LOWER = 64, 4., -24.
LIDAR_RANGE, LIDAR_AZ_STEP, LIDAR_HZ = 60., .9, 12.5   # 400 columns per channel
LIDAR_PPS = int(LIDAR_CHANNELS * 360 / LIDAR_AZ_STEP * LIDAR_HZ)


def _jet_boxes():
    """Axis-aligned boxes in the jet frame (x nose, y right, z above ground),
    fitted to draw_exhibit (scale 1.05: length .945, span .83, height .82)."""
    b = [(-6.6, 7.9, -.75, .75, .95, 2.25),     # fuselage
         (1.0, 4.8, -.45, .45, 2.2, 2.85),      # canopy
         (3.9, 4.25, -.15, .15, .3, 1.5),       # nose gear
         ]
    for s in (-1, 1):
        def side(y0, y1):
            return (min(s*y0, s*y1), max(s*y0, s*y1))
        b += [(-3.4, 3.9, *side(0, 1.7), 1.28, 1.48),       # swept wing, 3 slices
              (-3.85, 1.65, *side(1.7, 3.4), 1.28, 1.48),
              (-4.3, -.6, *side(3.4, 5.15), 1.28, 1.48),
              (-6.9, -3.9, *side(.7, 2.8), 1.42, 1.62),     # tailplane
              (-7.1, -3.6, *side(.6, 1.35), 1.6, 2.8),      # fin, lower
              (-7.5, -5.5, *side(.6, 1.35), 2.8, 4.05),     # fin, upper
              (-2.65, -2.25, *side(.95, 1.3), .3, 1.5)]     # main gear
    return np.array(b, float)


JET_BOXES = _jet_boxes()
_FOOT = np.array([JET_BOXES[:, 0].min(), JET_BOXES[:, 1].max(), JET_BOXES[:, 2].min(), JET_BOXES[:, 3].max()])
_ELEV = np.radians(np.linspace(LIDAR_UPPER, LIDAR_LOWER, LIDAR_CHANNELS))
_AZ = np.radians(np.arange(0., 360., LIDAR_AZ_STEP))


def jet_returns(jets_local, sensor_z=LIDAR_Z):
    """Ray-cast the LiDAR pattern against jets given in the ego frame.

    jets_local: iterable of (x, y, heading) with heading relative to the ego.
    Returns (points Nx3 in the sensor frame, range grid channels x azimuths)."""
    grid = np.full((LIDAR_CHANNELS, len(_AZ)), np.inf)
    for jx, jy, jh in jets_local:
        if math.hypot(jx, jy) > LIDAR_RANGE + 9.:
            continue
        c, s = math.cos(jh), math.sin(jh)
        sx, sy = (-jx)*c + (-jy)*s, -(-jx)*s + (-jy)*c      # sensor in the jet frame
        if _FOOT[0] <= sx <= _FOOT[1] and _FOOT[2] <= sy <= _FOOT[3]:
            cols = np.arange(len(_AZ))                      # inside the footprint
        else:
            # azimuth window spanned by the footprint corners
            fx, fy = np.meshgrid(_FOOT[:2], _FOOT[2:])
            cx, cy = jx + fx.ravel()*c - fy.ravel()*s, jy + fx.ravel()*s + fy.ravel()*c
            centre = math.atan2(jy, jx)
            spread = (np.arctan2(cy, cx) - centre + math.pi) % (2*math.pi) - math.pi
            delta = (_AZ - centre + math.pi) % (2*math.pi) - math.pi
            cols = np.nonzero((delta >= spread.min() - .02) & (delta <= spread.max() + .02))[0]
        az = _AZ[cols]
        ce, se = np.cos(_ELEV)[:, None], np.sin(_ELEV)[:, None]
        dirs = np.stack([ce*np.cos(az), ce*np.sin(az), np.broadcast_to(se, (LIDAR_CHANNELS, len(cols)))], -1)
        o = np.array([sx, sy, sensor_z])                    # ray origin in the jet frame
        dj = np.stack([dirs[..., 0]*c + dirs[..., 1]*s, -dirs[..., 0]*s + dirs[..., 1]*c, dirs[..., 2]], -1)
        with np.errstate(divide='ignore', invalid='ignore'):
            inv = 1. / dj                                       # (C, A, 3)
            lo = JET_BOXES[:, 0::2]                             # (M, 3) mins
            hi = JET_BOXES[:, 1::2]
            t1 = (lo[None, None] - o) * inv[:, :, None]         # (C, A, M, 3)
            t2 = (hi[None, None] - o) * inv[:, :, None]
        tmin = np.nan_to_num(np.minimum(t1, t2), nan=-np.inf).max(-1)
        tmax = np.nan_to_num(np.maximum(t1, t2), nan=np.inf).min(-1)
        hit = (tmax >= tmin) & (tmax > 0)
        t = np.where(hit, np.maximum(tmin, 0.), np.inf).min(-1)    # (C, A)
        t[t > LIDAR_RANGE] = np.inf
        grid[:, cols] = np.minimum(grid[:, cols], t)
    ch, col = np.nonzero(np.isfinite(grid))
    r = grid[ch, col]
    ce, se = np.cos(_ELEV[ch]), np.sin(_ELEV[ch])
    pts = np.column_stack([r*ce*np.cos(_AZ[col]), r*ce*np.sin(_AZ[col]), r*se])
    return pts, grid


def merge_jet_returns(raw, jets_local):
    """Add jet hits to a real scan and drop real returns hidden behind them."""
    pts, grid = jet_returns(jets_local)
    if len(pts) == 0:
        return raw
    if len(raw):
        rng = np.linalg.norm(raw, axis=1)
        elev = np.degrees(np.arctan2(raw[:, 2], np.hypot(raw[:, 0], raw[:, 1])))
        ch = np.clip(np.rint((LIDAR_UPPER - elev) / ((LIDAR_UPPER-LIDAR_LOWER)/(LIDAR_CHANNELS-1))), 0,
                     LIDAR_CHANNELS-1).astype(int)
        col = (np.rint(np.degrees(np.arctan2(raw[:, 1], raw[:, 0])) / LIDAR_AZ_STEP).astype(int)) % len(_AZ)
        raw = raw[rng < grid[ch, col] + .3]
    return np.vstack([raw, pts])
CLASS_COLORS = {'JET': (70, 140, 255), 'CAR': (255, 200, 40),
                'PERSON': (255, 60, 200), 'OBJECT': (170, 170, 170)}


# --------------------------------------------------------------------------
# small geometry helpers (pure, unit-tested offline)

def world_to_local(xy, pos, yaw):
    """World XY -> ego frame (x forward, y right), CARLA left-handed axes."""
    d = np.asarray(xy, float) - pos
    c, s = math.cos(yaw), math.sin(yaw)
    return np.column_stack([d[..., 0]*c + d[..., 1]*s, -d[..., 0]*s + d[..., 1]*c])


def local_to_world(xy, pos, yaw):
    xy = np.atleast_2d(np.asarray(xy, float))
    c, s = math.cos(yaw), math.sin(yaw)
    return np.column_stack([pos[0] + xy[:, 0]*c - xy[:, 1]*s, pos[1] + xy[:, 0]*s + xy[:, 1]*c])


def corridor_hits(points_xy, path_xy, path_arc, half_width=CORRIDOR):
    """Which points lie within half_width of the path, and their arc position."""
    if len(points_xy) == 0 or len(path_xy) == 0:
        return np.zeros(len(points_xy), bool), np.zeros(len(points_xy))
    d = np.linalg.norm(points_xy[:, None, :] - path_xy[None, :, :], axis=2)
    nearest = d.argmin(1)
    inside = d[np.arange(len(points_xy)), nearest] < half_width
    # Points beyond the last sample or behind the first are not in the corridor.
    if len(path_xy) > 1:
        tail = path_xy[-1] - path_xy[-2]
        beyond = (nearest == len(path_xy) - 1) & ((points_xy - path_xy[-1]) @ tail > 0)
        head = path_xy[1] - path_xy[0]
        behind = (nearest == 0) & ((points_xy - path_xy[0]) @ head < 0)
        inside &= ~(beyond | behind)
    return inside, path_arc[nearest]


def classify(length, width, height):
    """Size-only class. Colour is never used."""
    if height >= 2.6 or length >= 6.5:
        return 'JET'          # tall (fin 4 m) or long/wide (15 m x 10 m) body
    if length >= 2.8:
        return 'CAR'
    if height >= 1.0 and length <= 1.3:
        return 'PERSON'
    return 'OBJECT'


def find_clusters(points, cell=.3):
    """Connected components on a top-down grid of non-ground ego-frame points."""
    keep = (points[:, 0] > -25) & (points[:, 0] < 55) & (np.abs(points[:, 1]) < 35)
    pts = points[keep]
    if len(pts) == 0:
        return []
    ix = ((pts[:, 0] + 25) / cell).astype(int)
    iy = ((pts[:, 1] + 35) / cell).astype(int)
    grid = np.zeros((int(80/cell) + 2, int(70/cell) + 2), np.uint8)
    grid[ix, iy] = 255
    # 7x7 joins returns up to ~2 m apart: a sparse scan of one jet
    # (nose, wing slices, gear, fin) stays one object.
    grid = cv2.dilate(grid, np.ones((7, 7), np.uint8))
    count, labels = cv2.connectedComponents(grid, connectivity=8)
    owner = labels[ix, iy]
    clusters = []
    for k in range(1, count):
        member = pts[owner == k]
        if len(member) < 4:
            continue
        rect = cv2.minAreaRect(member[:, :2].astype(np.float32))
        w, h = rect[1]
        length, width = max(w, h, .05), min(w, h)
        height = float(member[:, 2].max() - GROUND_Z)
        clusters.append({'points': member, 'center': member[:, :2].mean(0),
                         'rect': rect, 'length': float(length), 'width': float(width),
                         'height': height, 'cls': classify(length, width, height)})
    return clusters


# --------------------------------------------------------------------------

class LidarPerception:
    def __init__(self, spawn, car):
        self.scans = []
        attrs = dict(channels=LIDAR_CHANNELS, range=LIDAR_RANGE, points_per_second=LIDAR_PPS,
                     rotation_frequency=LIDAR_HZ, upper_fov=LIDAR_UPPER, lower_fov=LIDAR_LOWER, sensor_tick=.08,
                     dropoff_general_rate=0.0, dropoff_intensity_limit=1.0,
                     dropoff_zero_intensity=0.0, noise_stddev=0.0)
        sensor = spawn('sensor.lidar.ray_cast', carla.Transform(carla.Location(z=LIDAR_Z)), car, **attrs)
        sensor.listen(self._store)
        self.last_frame = None
        self.tracks = []       # dicts: world, vel, age, stamp
        self.result = self.empty()

    def _store(self, scan):
        self.scans = [scan]

    @staticmethod
    def empty():
        return {'stop': math.inf, 'stop_cls': None, 'stop_moving': False, 'clusters': [], 'oncoming': None,
                'large_near': False, 'points': np.zeros((0, 3)), 'path': np.zeros((0, 2)),
                'fresh': False}

    def update(self, pos, yaw, path_world, path_arc, reach, jets=()):
        """Return obstacle distance (front bumper to first corridor hit) and clusters.

        jets: world (center, heading) of the drawn jets, which the ray cast
        cannot hit by itself; their returns are added before perception."""
        if not self.scans or self.scans[-1].frame == self.last_frame:
            self.result['fresh'] = False
            return self.result
        scan = self.scans[-1]
        self.last_frame = scan.frame
        raw = np.frombuffer(scan.raw_data, dtype=np.float32).reshape(-1, 4)[:, :3].astype(float)
        local = []
        for center, heading in jets:
            x, y = world_to_local(np.asarray(center, float)[None], pos, yaw)[0]
            local.append((x, y, heading - yaw))
        raw = merge_jet_returns(raw, local)
        self.result = self.process(raw, pos, yaw, path_world, path_arc, reach, scan.timestamp)
        return self.result

    def process(self, raw, pos, yaw, path_world, path_arc, reach, stamp):
        body = (np.abs(raw[:, 0]) < BODY_X) & (np.abs(raw[:, 1]) < BODY_Y)
        solid = (raw[:, 2] > OBSTACLE_MIN_Z) & (raw[:, 2] < OBSTACLE_MAX_Z) & ~body
        points = raw[solid]
        within = path_arc <= reach
        path_local = world_to_local(path_world[within], pos, yaw) if within.any() else np.zeros((0, 2))
        arc = path_arc[within]
        clusters = find_clusters(points)
        self._track(clusters, pos, yaw, stamp)
        forward = np.array([math.cos(yaw), math.sin(yaw)])
        stop, stop_cls, oncoming, large_near = math.inf, None, None, False
        stop_moving = False
        for c in clusters:
            for horizon in (0., .75, 1.5):
                shifted = c['points'][:, :2] + horizon*c.get('vel_local', np.zeros(2))
                if horizon and np.linalg.norm(c.get('vel_local', np.zeros(2))) < .8:
                    break
                inside, along = corridor_hits(shifted, path_local, arc)
                if inside.any():
                    gap = float(along[inside].min()) - FRONT_OVERHANG
                    if gap < stop:
                        stop, stop_cls = gap, c['cls']
                        stop_moving = float(np.linalg.norm(c.get('vel_world', np.zeros(2)))) > 1.
                    break
            cx, cy = c['center']
            # Only moving large bodies keep the ego waiting; parked jets beside
            # a hangar must not hold it at the edge forever.
            speed = float(np.linalg.norm(c.get('vel_world', np.zeros(2))))
            if c['cls'] == 'JET' and c.get('age', 0) >= 3 and speed > 1.5 and -12 < cx < 40 and abs(cy) < 20:
                large_near = True
            closing = float(c.get('vel_world', np.zeros(2)) @ forward)
            # Static clusters jitter by ~1.3 m/s between scans: demand clear motion.
            if (c['cls'] == 'JET' and c.get('age', 0) >= 4 and speed > 2.2 and closing < -2.0
                    and 3 < cx < 60 and -14 < cy < .5):
                if oncoming is None or cx < oncoming:
                    oncoming = float(cx)
        return {'stop': stop, 'stop_cls': stop_cls, 'stop_moving': stop_moving,
                'clusters': clusters, 'oncoming': oncoming,
                'large_near': large_near, 'points': points, 'path': path_local, 'fresh': True}

    def _track(self, clusters, pos, yaw, stamp):
        previous = self.tracks
        self.tracks = []
        c, s = math.cos(yaw), math.sin(yaw)
        for cl in clusters:
            world = local_to_world(cl['center'], pos, yaw)[0]
            best = None
            for k, tr in enumerate(previous):
                d = np.linalg.norm(tr['world'] - world)
                if d < 3.5 and (best is None or d < best[0]):
                    best = (d, k)
            vel, age = np.zeros(2), 0
            if best is not None:
                tr = previous.pop(best[1])
                dt = max(1e-3, stamp - tr['stamp'])
                vel = .65*tr['vel'] + .35*(world - tr['world'])/dt
                age = tr['age'] + 1
            cl['vel_world'] = vel
            cl['vel_local'] = np.array([vel[0]*c + vel[1]*s, -vel[0]*s + vel[1]*c])
            cl['age'] = age
            self.tracks.append({'world': world, 'vel': vel, 'age': age, 'stamp': stamp})

    def bev(self, size=180, decision=''):
        """Top-down LiDAR view: forward is up, 50 m x 50 m."""
        img = np.full((size, size, 3), 18, np.uint8)
        r = self.result
        def px(xy):
            xy = np.atleast_2d(xy)
            return np.column_stack([(xy[:, 1] + 25) / 50 * size, (40 - xy[:, 0]) / 50 * size]).astype(np.int32)
        if len(r['path']):
            cv2.polylines(img, [px(r['path'])], False, (40, 120, 40), max(1, int(2*CORRIDOR/50*size)))
        if len(r['points']):
            p = px(r['points'][:, :2])
            ok = (p[:, 0] >= 0) & (p[:, 0] < size) & (p[:, 1] >= 0) & (p[:, 1] < size)
            img[p[ok, 1], p[ok, 0]] = (200, 200, 200)
        for c in r['clusters']:
            box = px(cv2.boxPoints(c['rect']))
            color = CLASS_COLORS[c['cls']]
            cv2.polylines(img, [box], True, color, 1)
            cx, cy = px(c['center'])[0]
            cv2.putText(img, c['cls'], (int(cx) + 3, int(cy)), cv2.FONT_HERSHEY_SIMPLEX, .33, color, 1)
        ego = px(np.array([[2.5, -1.], [2.5, 1.], [-2.5, 1.], [-2.5, -1.]]))
        cv2.fillPoly(img, [ego], (220, 40, 40))
        cv2.putText(img, 'LIDAR', (4, 12), cv2.FONT_HERSHEY_SIMPLEX, .4, (255, 255, 255), 1)
        if decision:
            cv2.putText(img, decision, (4, size - 6), cv2.FONT_HERSHEY_SIMPLEX, .38, (255, 255, 0), 1)
        return img


# --------------------------------------------------------------------------

class ClickJet:
    def __init__(self, key, path, trigger_xy, trigger, speed, kind):
        self.key, self.kind, self.speed = key, kind, speed
        self.path = np.asarray(path, float)
        self.arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(self.path, axis=0), axis=1))]
        self.trigger_xy, self.trigger = np.asarray(trigger_xy, float), trigger
        self.started = None
        self.done = False
        self.last_draw = -10.
        self.cached = self.path[0]
        self.cached_heading = 0.

    def pose(self, now):
        s = 0. if self.started is None else min(self.arc[-1], (now - self.started)*self.speed)
        i = int(np.clip(np.searchsorted(self.arc, s), 1, len(self.path) - 1))
        a, b = self.path[i - 1], self.path[i]
        u = (s - self.arc[i - 1]) / max(1e-6, self.arc[i] - self.arc[i - 1])
        center = a + np.clip(u, 0, 1)*(b - a)
        heading = math.atan2(b[1] - a[1], b[0] - a[0])
        if self.started is not None and s >= self.arc[-1]:
            self.done = True
        return center, heading


class ClickWalker:
    def __init__(self, world, actors, key, start, end, ground_z, trigger_xy, trigger):
        self.key = key
        self.start, self.end = np.asarray(start, float), np.asarray(end, float)
        self.trigger_xy, self.trigger = np.asarray(trigger_xy, float), trigger
        self.started = self.done = False
        bps = world.get_blueprint_library().filter('walker.pedestrian.*')
        self.actor = None
        if bps:
            bp = bps[0]
            if bp.has_attribute('is_invincible'):
                bp.set_attribute('is_invincible', 'false')
            d = self.end - self.start
            yaw = math.degrees(math.atan2(d[1], d[0]))
            self.actor = world.try_spawn_actor(bp, carla.Transform(
                carla.Location(float(start[0]), float(start[1]), ground_z + 1.0), carla.Rotation(yaw=yaw)))
        if self.actor is None:
            print('Pedestrian spawn failed at', np.round(start, 1), flush=True)
            self.done = True
        else:
            actors.append(self.actor)

    def update(self, ego):
        if self.done or self.actor is None:
            return
        if not self.started and np.linalg.norm(ego - self.trigger_xy) < self.trigger:
            self.started = True
            print(self.key, 'starts crossing', flush=True)
        here = self.actor.get_location()
        travelled = np.linalg.norm(np.array([here.x, here.y]) - self.start)
        if self.started and travelled < np.linalg.norm(self.end - self.start):
            d = (self.end - self.start) / np.linalg.norm(self.end - self.start)
            self.actor.apply_control(carla.WalkerControl(direction=carla.Vector3D(float(d[0]), float(d[1]), 0.), speed=1.4))
        elif self.started:
            self.actor.apply_control(carla.WalkerControl(speed=0.))
            self.done = True


class Minimap:
    def __init__(self, town, route, rect=(540, 40, 252, 160)):
        self.rect = pygame.Rect(rect)
        wps = town.generate_waypoints(3.0)
        xy = np.array([(w.transform.location.x, w.transform.location.y) for w in wps] or [(0., 0.)])
        lo, hi = xy.min(0) - 25, xy.max(0) + 25
        self.scale = min(self.rect.w / (hi[0] - lo[0]), self.rect.h / (hi[1] - lo[1]))
        self.origin = lo
        img = np.full((self.rect.h, self.rect.w, 3), (22, 36, 44), np.uint8)
        for p in self.px(xy, local=True):
            cv2.circle(img, (int(p[0]), int(p[1])), 1, (150, 150, 150), -1)
        cv2.polylines(img, [self.px(route[::5], local=True)], False, (110, 95, 30), 1)
        cv2.rectangle(img, (0, 0), (self.rect.w - 1, self.rect.h - 1), (230, 230, 230), 1)
        cv2.putText(img, 'L: jet cross  R: jet oncoming  M: person', (4, self.rect.h - 5),
                    cv2.FONT_HERSHEY_SIMPLEX, .3, (230, 230, 230), 1)
        self._bytes = img.tobytes()
        self.base = pygame.image.frombuffer(self._bytes, (self.rect.w, self.rect.h), 'RGB')

    def px(self, xy, local=False):
        xy = np.atleast_2d(np.asarray(xy, float))
        p = (xy - self.origin) * self.scale
        if not local:
            p += (self.rect.x, self.rect.y)
        return p.astype(np.int32)

    def to_world(self, pos):
        return np.array([(pos[0] - self.rect.x) / self.scale + self.origin[0],
                         (pos[1] - self.rect.y) / self.scale + self.origin[1]])

    def draw(self, screen, ego, jets, walkers, traffic):
        screen.blit(self.base, self.rect.topleft)
        for center, _ in traffic:
            pygame.draw.circle(screen, (90, 200, 255), self.px(center)[0], 2)
        for center in jets:
            pygame.draw.circle(screen, (60, 110, 255), self.px(center)[0], 4)
        for center in walkers:
            pygame.draw.circle(screen, (255, 60, 200), self.px(center)[0], 3)
        pygame.draw.circle(screen, (255, 40, 40), self.px(ego)[0], 4)


class Hazards:
    """Minimap clicks -> jets and pedestrians placed on the nearest road."""

    def __init__(self, world, town, route, headings, actors, ground_z, allow_people):
        self.world, self.town, self.route, self.headings = world, town, route, headings
        self.actors, self.ground_z = actors, ground_z
        self.allow_people = allow_people
        self.minimap = Minimap(town, route)
        self.jets, self.walkers = [], []
        self.contacts = set()
        self.count = 0

    def _route_heading(self, xy):
        d = np.linalg.norm(self.route - xy, axis=1)
        i = int(d.argmin())
        return (self.headings[i], float(d[i]))

    def handle(self, events):
        for e in events:
            if e.type != pygame.MOUSEBUTTONDOWN or not self.minimap.rect.collidepoint(e.pos):
                continue
            xy = self.minimap.to_world(e.pos)
            wp = self.town.get_waypoint(carla.Location(float(xy[0]), float(xy[1]), 0.),
                                        project_to_road=True, lane_type=carla.LaneType.Driving)
            if wp is None:
                continue
            c = np.array([wp.transform.location.x, wp.transform.location.y])
            route_heading, route_gap = self._route_heading(c)
            heading = route_heading if route_gap < 15 else math.radians(wp.transform.rotation.yaw)
            right = np.array([-math.sin(heading), math.cos(heading)])
            self.count += 1
            if e.button == 1:
                self._crossing(c, right)
            elif e.button == 3:
                self._oncoming(wp, c, route_heading if route_gap < 15 else None)
            elif e.button == 2:
                if not self.allow_people:
                    print('Pedestrians need --lidar (the RGB check only knows the jet colours)', flush=True)
                    continue
                key = f'person{self.count}'
                # Stay on the paved lane and shoulder: off-road there is no ground mesh.
                self.walkers.append(ClickWalker(self.world, self.actors, key, c + 6.5*right,
                                                c - 6.5*right, self.ground_z, c, 32.))
                print('Placed', key, 'at', np.round(c, 1), flush=True)

    def _crossing(self, c, right):
        start, end = c + 20*right, c - 20*right
        path = np.linspace(start, end, 81)
        key = f'jet{self.count}'
        self.jets.append(ClickJet(key, path, c, 40., 4.0, 'cross'))
        print('Placed crossing', key, 'at', np.round(c, 1), flush=True)

    def _oncoming(self, wp, c, route_heading, need_opposite=False):
        lane = wp
        found = False
        if route_heading is not None:
            for cand in (wp, wp.get_left_lane(), wp.get_right_lane()):
                if cand is not None and cand.lane_type == carla.LaneType.Driving and \
                        math.cos(math.radians(cand.transform.rotation.yaw) - route_heading) < -.3:
                    lane, found = cand, True
                    break
        if need_opposite and not found:
            return False
        start = None
        for back in (45., 30., 15., 5.):
            prev = lane.previous(back)
            if prev:
                start = prev[0]
                break
        start = start or lane
        pts, w = [], start
        for _ in range(60):
            pts.append((w.transform.location.x, w.transform.location.y))
            nxt = w.next(2.0)
            if not nxt:
                break
            w = nxt[0]
        if len(pts) < 3:
            print('Road too short for an oncoming jet here', flush=True)
            return False
        key = f'jet{self.count}'
        self.jets.append(ClickJet(key, pts, c, 80., 4.5, 'oncoming'))
        print('Placed oncoming', key, 'at', np.round(c, 1), flush=True)
        return True

    # ---- scripted demo: the same three hazards without clicking ----------

    @staticmethod
    def _stretches(mask, lo, hi, min_len):
        """Runs of True in mask[lo:hi] at least min_len samples long."""
        runs, start = [], None
        for i in range(lo, hi):
            if mask[i] and start is None:
                start = i
            if (not mask[i] or i == hi - 1) and start is not None:
                end = i if not mask[i] else i + 1
                if end - start >= min_len:
                    runs.append((start, end))
                start = None
        return runs

    # ---- scripted demo ------------------------------------------------------
    # Jets stay on the taxi routes the background traffic uses: the hub
    # centre line x=203 and the y=-21 taxiway (same points as Traffic tracks).
    HUB_ONCOMING = [(203., 62.), (203., -21.), (52., -21.)]     # leaves like a departure
    HUB_ARRIVAL = [(115., -21.), (203., -21.)]                   # + hub and hangar, as Traffic

    def _road_walker(self, i):
        """Pedestrian crossing the whole paved width at route sample i."""
        c = np.asarray(self.route[i], float)
        wp = self.town.get_waypoint(carla.Location(float(c[0]), float(c[1]), 0.),
                                    project_to_road=True, lane_type=carla.LaneType.Driving)
        if wp is None:
            return False
        right = np.array([-math.sin(self.headings[i]), math.cos(self.headings[i])])
        def width(w):
            return w.lane_width if w is not None and w.lane_type != carla.LaneType.NONE else 0.
        rs = wp.get_right_lane()
        opp = wp.get_left_lane()
        ls = opp.get_right_lane() if opp is not None else None     # shoulder beyond the oncoming lane
        near = wp.lane_width/2 + .6*width(rs if rs is not None and rs.lane_type == carla.LaneType.Shoulder else None)
        far = wp.lane_width/2 + width(opp) + .6*width(ls if ls is not None and ls.lane_type == carla.LaneType.Shoulder else None)
        self.count += 1
        key = f'person{self.count}'
        self.walkers.append(ClickWalker(self.world, self.actors, key, c + near*right,
                                        c - far*right, self.ground_z, c, 30.))
        print('Placed', key, 'at', np.round(c, 1), flush=True)
        return True

    def scenario(self, can_pull, visits, tour=False, labels=None, step=.4):
        """Scripted encounters on normal routes.

        Alpha tour: a jet taxis south on the hub centre line while the car
        drives north to alpha 4 (pull over and yield), a second jet arrives
        along the y=-21 taxiway and turns up the hub while the car heads home
        (wait / yield), and a pedestrian crosses the access road home.
        Other courses: an oncoming jet on the opposite lane of the longest
        wide two-way stretch, and the pedestrian."""
        road, two_way, wide, _ = lane_survey(self.town, self.route, verbose=False)
        n = len(self.route)
        usable = np.zeros(n, bool)
        usable[visits[0]:] = True
        for v in visits:
            usable[max(0, v - int(40/step)):v + int(40/step)] = False
        usable[-int(40/step):] = False
        busy = []
        if tour:
            self.count += 1
            # starts when the car has crossed the y=-21 taxiway northbound, so
            # the meeting happens on the straight hub road, not in the junction
            self.jets.append(ClickJet(f'jet{self.count}', rounded_path(self.HUB_ONCOMING),
                                      (198., -35.), 6., 4.5, 'oncoming'))
            print('Placed oncoming', f'jet{self.count}', 'on the hub centre line', flush=True)
            # Alpha 3 coming home: the same points Traffic uses for an alpha
            # arrival ((203,-21) -> (203, home y) -> home), starting just west
            # of the hub. It starts when the car has left the alpha 4 apron.
            home = (labels or {}).get('알파 3')
            pts = list(self.HUB_ARRIVAL)
            if home is not None and home[1] > 10:
                if home[0] < 180:
                    pts.append((203., float(home[1])))
                pts.append((float(home[0]), float(home[1])))
                where = f'to alpha 3 at {np.round(home, 1)}'
            else:
                pts += [(203., 75.), (150., 75.)]
                where = f'(alpha 3 at {None if home is None else np.round(home, 1)} is not north; leaves the hub west at y=75)'
            self.count += 1
            # waits out of the car's way on the taxiway and starts while the
            # car is stopped at alpha 4
            self.jets.append(ClickJet(f'jet{self.count}', rounded_path(pts), (203., 92.), 9., 6., 'arrival'))
            print('Placed arriving', f'jet{self.count}', 'on the y=-21 taxiway', where, flush=True)
            busy = [np.array([203., -21.]), np.array([203., 0.])]
        else:
            done = False
            for mask in (usable & two_way & wide & can_pull, usable & two_way & wide):
                for a, b in sorted(self._stretches(mask, 0, n, int(50/step)), key=lambda r: r[0] - r[1]):
                    i = a + min(max(int(40/step), (b - a)//2), b - a - int(10/step))
                    c = np.asarray(self.route[i], float)
                    wp = self.town.get_waypoint(carla.Location(float(c[0]), float(c[1]), 0.),
                                                project_to_road=True, lane_type=carla.LaneType.Driving)
                    self.count += 1
                    if wp is not None and self._oncoming(wp, c, self.headings[i], need_opposite=True):
                        busy.append(c)
                        done = True
                        break
                if done:
                    break
            if not done:
                print('Scenario: no wide two-way road for an oncoming jet on this course', flush=True)
        if not self.allow_people:
            return
        spots = [k for k in range(0, n, int(10/step)) if (usable & road)[k]
                 and all(np.linalg.norm(self.route[k] - b) >= 60 for b in busy)]
        last_leg = [k for k in spots if k > visits[-2]]
        pick = last_leg or spots
        if not pick or not self._road_walker(pick[len(pick)//2]):
            print('Scenario: no free road for the pedestrian', flush=True)

    def update(self, debug, now, pos, yaw):
        for jet in self.jets:
            if jet.started is None and np.linalg.norm(pos - jet.trigger_xy) < jet.trigger:
                jet.started = now
                print(jet.key, jet.kind, 'starts moving', round(now, 1), flush=True)
            center, heading = jet.pose(now)
            jet.cached = center
            if np.linalg.norm(center - pos) < 14 and overlaps(pos, yaw, center, heading):
                self.contacts.add(jet.key)
            moving = jet.started is not None and not jet.done
            jet.cached_heading = heading
            if now - jet.last_draw >= (.08 if moving else .65):
                jet.last_draw = now
                draw_exhibit(debug, .22 if moving else .91, center_x=float(center[0]),
                             center_y=float(center[1]), heading=heading)
        for walker in self.walkers:
            walker.update(pos)

    def jet_poses(self):
        return [(j.cached, j.cached_heading) for j in self.jets]

    def draw(self, screen, ego, traffic_poses):
        jets = [j.cached for j in self.jets]
        walkers = []
        for w in self.walkers:
            if w.actor is not None:
                p = w.actor.get_location()
                walkers.append((p.x, p.y))
        self.minimap.draw(screen, ego, jets, walkers, traffic_poses)


def lane_survey(town, route, verbose=True):
    """Per route sample (every 2 m, spread over 5 samples):
    road      on a lane centre outside junctions
    two_way   ... with an oncoming driving lane beside it
    wide      ... on a lane of 6.5 m or more (room to shift 4 m right)
    free_right... with no driving lane on the right"""
    n = len(route)
    road, two_way, wide, free_right = (np.zeros(n, bool) for _ in range(4))
    why = {'junction': 0, 'offset': 0, 'narrow': 0, 'right lane': 0}
    heads = np.unwrap(np.arctan2(*np.gradient(route, axis=0).T[::-1]))
    for i in range(0, n, 5):
        wp = town.get_waypoint(carla.Location(float(route[i][0]), float(route[i][1]), 0.),
                               project_to_road=True, lane_type=carla.LaneType.Driving)
        if wp is None or wp.is_junction:
            why['junction'] += 1
            continue
        loc = wp.transform.location
        if math.hypot(loc.x - route[i][0], loc.y - route[i][1]) > 1.5:
            why['offset'] += 1
            continue
        road[i:i + 5] = True
        for cand in (wp.get_left_lane(), wp.get_right_lane()):
            if cand is not None and cand.lane_type == carla.LaneType.Driving and \
                    math.cos(math.radians(cand.transform.rotation.yaw) - heads[i]) < -.3:
                two_way[i:i + 5] = True
        if wp.lane_width >= 6.5:
            wide[i:i + 5] = True
        else:
            why['narrow'] += 1
        right = wp.get_right_lane()
        if right is None or right.lane_type != carla.LaneType.Driving:
            free_right[i:i + 5] = True
        else:
            why['right lane'] += 1
    if verbose:
        print(f'Lane survey: road {road.mean():.0%}, two-way {two_way.mean():.0%}, '
              f'pull-over {(wide & free_right).mean():.0%} of the route; '
              f'samples {len(range(0, n, 5))}, rejected/narrow {why}', flush=True)
    return road, two_way, wide, free_right


def can_pull_over(town, route, step=.4):
    """Route samples on a straight, wide lane whose right side is free: the
    4 m shift is only made where the road runs straight for 25 m either way."""
    _, _, wide, free_right = lane_survey(town, route)
    heads = np.unwrap(np.arctan2(*np.gradient(route, axis=0).T[::-1]))
    k = int(25/step)
    idx = np.arange(len(route))
    turn = np.maximum(np.abs(heads[np.minimum(idx + k, len(route) - 1)] - heads),
                      np.abs(heads - heads[np.maximum(idx - k, 0)]))
    straight = turn < .12
    ok = wide & free_right & straight
    print(f'Pull-over allowed on {ok.mean():.0%} of the route (straight and wide)', flush=True)
    return ok


def night_weather(world):
    weather = world.get_weather()
    weather.sun_altitude_angle = -35.
    world.set_weather(weather)
