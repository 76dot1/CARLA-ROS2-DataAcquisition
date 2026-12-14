"""A sensor-only lane change on marked parallel lanes.

Body coordinates are x forward, y right. The policy receives camera-relative
geometry, exposures and GNSS fixes. It has no simulator or route-map interface.
"""
from collections import deque
from dataclasses import dataclass
import math

import cv2
import numpy as np


def paint_lines(bgra, prior=0.):
    """Find straight paint ridges in a near-ground inverse perspective view."""
    h, w = bgra.shape[:2]
    focal = w*.5  # level 90-degree camera, 2 m above ground and 2 m forward
    x = np.arange(5., 22., .35)
    y = np.arange(-9., 9., .05)
    rows = np.rint((h-1)/2 + 2*focal/(x-2.)).astype(int)
    keep = rows < h
    x, rows = x[keep], rows[keep]
    cols = np.rint((w-1)/2 + focal*(y[None,:] + .5*prior*x[:,None]**2)/(x[:,None]-2.)).astype(int)
    image = cv2.cvtColor(bgra, cv2.COLOR_BGRA2GRAY)
    road = image[rows[:,None],cols.clip(0,w-1)].astype(float)
    contrast = road - np.maximum(np.roll(road,5,1), np.roll(road,-5,1))
    evidence = np.clip((contrast-4.)/18.,0,1) * ((cols>4)&(cols<w-5))
    # Alpha carries a camera-derived mask of obstacles occluding the road.
    evidence *= bgra[rows[:,None], cols.clip(0,w-1), 3] > 0
    peaks = []
    offsets = np.arange(-7.,7.01,.10)
    for slope in np.arange(-.33,.331,.015):
        idx = np.rint((offsets[None,:]+slope*x[:,None]-y[0])/.05).astype(int)
        score = evidence[np.arange(len(x))[:,None],idx.clip(0,len(y)-1)].mean(axis=0)
        for i in np.flatnonzero((score>.135) & (score>=np.roll(score,1)) & (score>=np.roll(score,-1))):
            peaks.append((score[i],offsets[i],slope))
    lines = []
    for score,b,m in sorted(peaks,reverse=True):
        if all(abs(b+10*m-ob-10*om)>.75 for ob,om in lines):
            lines.append((b,m))
    # Refine each Hough tangent with the metric positions of the paint ridge.
    estimates = []
    for intercept, slope in lines:
        indices = np.rint((intercept + slope*x - y[0])/.05).astype(int)
        window = np.clip(indices[:, None] + np.arange(-8, 9), 0, len(y)-1)
        weight = evidence[np.arange(len(x))[:, None], window]
        strength = weight.max(axis=1)
        valid = strength > .35
        if valid.sum() < 14 or np.ptp(x[valid]) < 10:
            continue
        positions = (weight*y[window]).sum(axis=1) / np.maximum(weight.sum(axis=1), .001)
        quadratic, tangent, origin = np.polyfit(x[valid], positions[valid], 2, w=strength[valid])
        if abs(quadratic) < .035:
            estimates.append(2*quadratic)
    curvature = float(np.median(estimates)) if estimates else 0.
    return [(b, m, prior + curvature) for b,m in lines]


class LanePair:
    def __init__(self, side):
        self.sign = -1 if side == 'left' else 1
        self.curvature = 0.
        self.divider = self.width = self.slope = None

    def read(self, image):
        prior = self.curvature
        lines = paint_lines(image, prior)
        candidates = []
        if lines:
            observed = float(np.clip(np.median([k for _,_,k in lines]), -.04, .04))
            self.curvature += .12 * (observed - self.curvature)
        k = self.curvature
        lines = [(b + 74*(k-prior), m - 13*(k-prior), k) for b,m,_ in lines]
        for b,m,k in lines:
            # Width from a second, parallel marking, on either side of the divider.
            for edge,em,ek in lines:
                width = abs(edge-b)
                if not (2.8<width<4.25 and abs(m-em)<.16 and abs(k-ek)<.014):
                    continue
                expected = self.divider if self.divider is not None else self.sign*width/2
                error = abs(b-expected) + 2*abs(m-(self.slope or 0.))
                if error < (1.2 if self.divider is not None else 1.5):
                    candidates.append((error,b,(m+em)/2,width,(k+ek)/2))
        if not candidates:
            return False
        _,b,m,width,k = min(candidates)
        self.divider = b if self.divider is None else .65*b+.35*self.divider
        self.slope = m if self.slope is None else .65*m+.35*self.slope
        self.width = width if self.width is None else .12*width+.88*self.width
        return True

    def center(self, target):
        return self.divider + (1 if target else -1)*self.sign*self.width/2


class GNSSSpeed:
    def __init__(self):
        self.fixes = deque(maxlen=36)

    def update(self, t, lat, lon):
        if self.fixes and not 0 < t-self.fixes[-1][0] <= .6:
            self.fixes.clear()
        self.fixes.append((t,lat,lon))

    def speed(self, t):
        fixes=[fix for fix in self.fixes if -.01<=t-fix[0]<=.45]
        if len(fixes)<2 or t-fixes[-1][0]>.35:
            return None
        a,lat,lon=fixes[0]
        b,lat2,lon2=fixes[-1]
        if b-a<.25:
            return None
        return 111319.49*math.hypot(lat2-lat,(lon2-lon)*math.cos(math.radians(lat)))/(b-a)


@dataclass
class Gap:
    front: float
    back: float
    covered: bool
    side_center: float = math.inf


class DepthStrip:
    """Test clearance and visual coverage in the optically registered lane."""
    def __init__(self, mounts, width, height, fov):
        self.mounts=mounts
        self.f=width/(2*math.tan(math.radians(fov/2)))
        r, c = np.mgrid[0:height:2, 0:width]
        self.rays=np.stack([np.ones_like(c),(c+.5-width/2)/self.f,(height/2-r-.5)/self.f])

    def mask_road_obstacles(self, rgb, depths):
        """Project above-ground depth pixels onto the calibrated front RGB view."""
        height, width = rgb.shape[:2]
        focal = width / 2.
        blocked = np.zeros((height, width), np.uint8)
        for depth, mount in zip(depths, self.mounts):
            d = depth[::2, :]
            valid = (d > .2) & (d < 32.)
            x, y, z = mount[:3,:3] @ (self.rays[:,valid]*d[valid]) + mount[:3,3,None]
            visible = (x > 3.) & (x < 24.) & (z > .23) & (z < 3.)
            forward = x[visible] - 2.
            u = np.rint((width-1)/2 + focal*y[visible]/forward).astype(int)
            v = np.rint((height-1)/2 + focal*(2.-z[visible])/forward).astype(int)
            inside = (u >= 0) & (u < width) & (v >= 0) & (v < height)
            blocked[v[inside],u[inside]] = 1
        filtered = rgb.copy()
        filtered[:,:,3] = 255 * (1-cv2.dilate(blocked, np.ones((7,7), np.uint8)))
        return filtered

    def observe(self, images, center, slope, width, flank, curvature):
        stations=np.arange(-40.,22.,2.)
        samples=np.stack((stations,center+slope*stations+.5*curvature*stations**2,np.full_like(stations,1.05)))
        # Along the car we need to see the part of the lane still outside our
        # body. A ray to the nominal stripe center can terminate inside the car
        # or inside the lens near plane. Probe the exposed flank instead.
        alongside = np.abs(stations) < 2.55
        samples[1, alongside] = flank * np.maximum(flank * samples[1, alongside], 1.65)
        visible = np.zeros(stations.shape, dtype=bool)
        side_points = []
        front=back=math.inf
        for depth,mount in zip(images,self.mounts):
            h,w=depth.shape
            rel=mount[:3,:3].T@(samples-mount[:3,3,None])
            z=np.maximum(rel[0],.01)
            col=np.rint((w-1)/2+self.f*rel[1]/z).astype(int)
            row=np.rint((h-1)/2-self.f*rel[2]/z).astype(int)
            inside=(rel[0]>.1)&(col>=0)&(col<w)&(row>=0)&(row<h)
            visible[inside] |= depth[row[inside],col[inside]] >= rel[0,inside]-.45
            d = depth[::2, :]
            valid=np.isfinite(d)&(d>.15)&(d<65)
            xyz=mount[:3,:3]@(self.rays[:,valid]*d[valid])+mount[:3,3,None]
            x,y,height=xyz
            occupied=((np.abs(y-center-slope*x-.5*curvature*x*x)<width*.5+.1)
                      &(height>.22+.35*d[valid]/self.f)&(height<2.8)
                      &((np.abs(x)>2.55)|(np.abs(y)>1.12)))
            nearby = x[occupied & (np.abs(x) < 7.)]
            if len(nearby):
                side_points.append(nearby)
            # Project onto the observed lane tangent while the car yaws across
            # the divider; rotation alone must not look like a closing vehicle.
            length_scale = math.hypot(1., slope)
            x = (x + slope*y) / length_scale
            bumper = (2.55 + 1.12*abs(slope)) / length_scale
            if np.any(occupied & (x>=0)):
                front=min(front,float(x[occupied & (x>=0)].min())-bumper)
            if np.any(occupied & (x<0)):
                back=min(back,float(-x[occupied & (x<0)].max())-bumper)
        required=(stations>=-min(36.,back+2.55))&(stations<=min(18.,front+2.55))
        self.missing = stations[required & ~visible].tolist()
        front = front if front < 38. else math.inf
        back = back if back < 50. else math.inf
        center_x = math.inf
        if side_points:
            # Approximate fore-aft midpoint of the observed near-side surface.
            near, far = np.percentile(np.concatenate(side_points), [2, 98])
            if far - near > 1.:
                center_x = (near + far) / 2
        return Gap(front, back, bool(visible[required].all()), center_x)


class RangeTrack:
    """Positive closing speed means successive optical ranges are getting smaller."""

    def __init__(self):
        self.samples = deque()

    def update(self, t, distance):
        if self.samples:
            previous_time, previous_range = self.samples[-1]
            elapsed = t - previous_time
            discontinuity = math.isfinite(previous_range) != math.isfinite(distance)
            if math.isfinite(previous_range) and math.isfinite(distance):
                discontinuity = abs(previous_range - distance) > 1.2 + 18 * elapsed
            if discontinuity or not 0 < elapsed <= .5:
                self.samples.clear()

        self.samples.append((t, distance))
        while t - self.samples[0][0] > .9:
            self.samples.popleft()
        duration = t - self.samples[0][0]
        closing = 0.
        if math.isfinite(distance) and duration > .2:
            # Fit all ranges in the short window. A single depth pixel at a
            # bumper edge can shift as the two vehicles move across pixels.
            stamps, ranges = np.array(self.samples).T
            relative_time = stamps - stamps.mean()
            closing = -float(relative_time @ (ranges - ranges.mean())
                             / (relative_time @ relative_time))
        return closing, duration >= .35


def rear_clearance(speed_mps):
    """Bumper clearance for the simulator's urban-road policy."""
    return max(2., speed_mps * 3.6 - 15.)


class OpticalMerge:
    def __init__(self, side, pass_first=False):
        self.requested = True
        self.pass_first = pass_first
        self.passing = False
        self.saw_overlap = False
        self.rear_departed = False
        self.side_track = RangeTrack()
        self.parallel_since = None
        self.lanes = LanePair(side)
        self.state = 'observe'
        self.front_track = RangeTrack()
        self.rear_track = RangeTrack()
        self.clear_since = self.settled_since = self.last = None
        self.steer = 0.
        self.trim = .24
        self.corner = False
        self.rate = 0.
        self.last_paint = -math.inf
        self.gap = None
        self.reason = 'waiting for cameras'

    def step(self, t, image, images, strip, speed, *, route_speed_limit=None):
        dt = .1 if self.last is None else t - self.last
        self.last = t
        if not 0 < dt <= .5:
            self.clear_since = self.settled_since = None
        painted = self.lanes.read(image)
        if painted:
            self.last_paint = t
        if speed is None or (t-self.last_paint > .35 and not getattr(self.lanes, 'propagated', False)):
            self.clear_since = self.settled_since = None
            self.reason = 'unresolved lane paint or GNSS'
            return 0., .5, self.steer

        lanes = self.lanes
        curvature = abs(lanes.curvature)
        if curvature > .006:
            self.corner = True
        elif curvature < .0035:
            self.corner = False
        cruise = (12. if self.corner else 25.) / 3.6
        if route_speed_limit is not None:
            cruise = min(cruise, route_speed_limit)
        previous_gap = self.gap
        previous_rate = self.rate
        self.gap = strip.observe(images, lanes.center(True), lanes.slope, lanes.width, lanes.sign, lanes.curvature)
        front_rate, front_tracked = self.front_track.update(t, self.gap.front)
        self.rate, rear_tracked = self.rear_track.update(t, self.gap.back)
        if self.pass_first and self.state == 'merge' and self.gap.covered and math.isinf(self.gap.back):
            if previous_gap and 47.5 <= previous_gap.back < math.inf and previous_rate < -.2:
                self.rear_departed = True
        else:
            self.rear_departed = False
        # A distant return entering the depth sensor range is outside the
        # continuously observed maneuver envelope. Keep checking each frame
        # while its relative-speed track initializes.
        far_rear = (self.state == 'merge' and previous_gap is not None
                    and previous_gap.covered and previous_gap.back > 36. and self.gap.back > 36.)
        far_front = (self.state == 'merge' and previous_gap is not None
                     and previous_gap.covered and previous_gap.front > 30. and self.gap.front > 30.)
        clear = (self.gap.covered and (front_tracked or far_front) and (rear_tracked or self.rear_departed or far_rear)
                 and self.gap.back >= rear_clearance(speed) + .4 + 2.5 * max(0., self.rate)
                 and self.gap.front >= 2.5 + 2.5 * max(0., front_rate))
        if self.pass_first:
            gap = self.gap
            overlap = min(gap.front, gap.back) < 0 and math.isfinite(gap.side_center)
            side_rate, tracked = self.side_track.update(t, gap.side_center)
            missing = strip.missing
            source = strip.observe(images, lanes.center(False), lanes.slope,
                                   min(lanes.width, 2.5), lanes.sign, lanes.curvature)
            moving_together = (painted and overlap and tracked and abs(side_rate) < .5
                               and abs(speed - 12 / 3.6) < .4)
            if not moving_together:
                self.parallel_since = None
            elif self.parallel_since is None:
                self.parallel_since = t
            parallel = self.parallel_since is not None and t - self.parallel_since >= 1.6
            gaining = painted and 0 < gap.front < 16 and front_tracked and front_rate > .35
            if source.front > 12. + speed and (gaining or parallel):
                self.passing = True
            self.saw_overlap |= overlap
            if not self.passing:
                cruise = min(cruise, 12 / 3.6)
            # Require positive rear detection after passing. Lost contact cannot
            # authorize a merge on a suddenly empty-looking camera frame.
            clear = clear and self.passing and self.saw_overlap and (math.isfinite(gap.back) or self.rear_departed)
        self.reason = 'clear' if clear else 'waiting for visible safe gap'
        if self.state == 'observe':
            if not self.requested or not clear:
                self.clear_since = None
            elif self.clear_since is None:
                self.clear_since = t
            elif painted and speed > 2. and t - self.clear_since >= .3:
                self.state = 'merge'
        elif self.state == 'merge' and not clear:
            self.state = 'return'
            self.settled_since = None

        if not self.gap.covered:
            self.reason = f'insufficient depth coverage at {missing if self.pass_first else strip.missing}'

        target_lane = self.state in ('merge', 'settled')
        offset = lanes.center(target_lane)
        lookahead = 12. + .4 * speed
        aim = offset + lanes.slope * lookahead + .5 * lanes.curvature * lookahead**2
        desired = math.atan2(5.8 * aim, lookahead ** 2) / math.radians(70)
        desired = float(np.clip(desired, -.20, .20))
        steer_limit = .19 * min(.5, max(0., dt))
        self.steer += float(np.clip(desired - self.steer, -steer_limit, steer_limit))

        if self.state in ('merge', 'return'):
            aligned = abs(offset) < .32 and abs(lanes.slope) < .06
            if not aligned:
                self.settled_since = None
            elif self.settled_since is None:
                self.settled_since = t
            elif t - self.settled_since >= .8:
                self.state = 'settled' if self.state == 'merge' else 'observe'
                self.clear_since = self.settled_since = None

        # Match a visible lead vehicle while merging. Closing rate comes from
        # successive depth exposures. Leave room at the nose throughout the turn.
        if target_lane and front_tracked and math.isfinite(self.gap.front):
            lead_speed = speed - front_rate
            cruise = min(cruise, max(0., lead_speed + .4 * (self.gap.front - 4.)))
        error = cruise - speed
        self.trim = float(np.clip(self.trim + .014 * error * np.clip(dt, 0., .3), .12, .52))
        effort = self.trim + .14 * error
        throttle = float(np.clip(effort, 0., .49))
        brake = float(np.clip(-effort, 0., .4))
        if not self.pass_first:
            source = strip.observe(images, lanes.center(False), lanes.slope, min(lanes.width, 2.5), lanes.sign, lanes.curvature)
        forward_gap = source.front
        imminent_lead = target_lane and self.gap.front < 1.5 + max(0., front_rate) * 1.2
        if forward_gap < 4. + speed * .6 or imminent_lead:
            throttle, brake = 0., .65
            self.reason += f' forward braking at {forward_gap:.1f} m'
        return throttle if brake == 0 else 0., brake, self.steer
