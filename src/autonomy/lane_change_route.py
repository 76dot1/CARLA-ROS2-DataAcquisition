"""Restricted flat, straight OpenDRIVE lane pair; no CARLA import or RPC.

OpenDRIVE XY already matches the project's right-handed XY (not CARLA XY).
Unsupported geometry is rejected, not approximated as a valid road.
"""
from dataclasses import dataclass
import hashlib
import math
import xml.etree.ElementTree as ET

from .route import Route
from .types import Point, finite


def _constant(nodes, start_key, *, zero=False):
    if not nodes or float(nodes[0].get(start_key)) != 0:
        raise ValueError('Missing initial polynomial')
    values = []
    for node in nodes:
        coeff = [float(node.get(k)) for k in ('a', 'b', 'c', 'd')]
        if not all(map(math.isfinite, coeff)) or any(coeff[1:]):
            raise ValueError('Only constant polynomials supported')
        values.append(coeff[0])
    if len(set(values)) != 1 or (zero and values[0] != 0):
        raise ValueError('Changing or nonzero profile unsupported')
    return values[0]


def extract_pair(xodr_bytes, road_id, from_lane, to_lane):
    """Validate real lane IDs, forward direction, continuous width and marking."""
    root = ET.fromstring(xodr_bytes)
    road = root.find(f"road[@id='{road_id}']")
    if road is None or road.get('junction') != '-1':
        raise ValueError('Road missing or junction')
    if from_lane >= 0 or to_lane >= 0 or abs(from_lane-to_lane) != 1:
        raise ValueError('Require adjacent negative forward lanes')
    sections = road.findall('lanes/laneSection')
    geometries = road.findall('planView/geometry')
    if (len(sections) != 1 or float(sections[0].get('s')) != 0
            or len(geometries) != 1 or geometries[0].find('line') is None):
        raise ValueError('Require one lane section and one straight geometry')
    g = {k: float(geometries[0].get(k)) for k in ('s', 'x', 'y', 'hdg', 'length')}
    if (not all(map(math.isfinite, g.values())) or g['s'] != 0
            or abs(g['length']-float(road.get('length'))) > 1e-6):
        raise ValueError('Incomplete geometry')
    if road.findall('signals/*'):
        raise ValueError('Signal/signalReference outside initial scope')
    z = _constant(road.findall('elevationProfile/elevation'), 's', zero=True)
    _constant(road.findall('lateralProfile/superelevation'), 's', zero=True)
    if road.findall('lateralProfile/crossfall') or road.findall('lateralProfile/shape'):
        raise ValueError('Cross slope unsupported')
    edge = _constant(road.findall('lanes/laneOffset'), 's')
    lanes = {int(l.get('id')): l for l in sections[0].findall('right/lane')}
    bounds = {}
    for lane_id in range(-1, min(from_lane, to_lane)-1, -1):
        lane = lanes.get(lane_id)
        if lane is None:
            raise ValueError('Lane topology gap')
        width = _constant(lane.findall('width'), 'sOffset')
        if width <= 0 or lane.findall('height'):
            raise ValueError('Invalid/raised lane')
        bounds[lane_id] = (edge-width, edge)
        edge -= width
    for lane_id in (from_lane, to_lane):
        lane = lanes[lane_id]
        directions = lane.findall('userData/vectorLane')
        if (lane.get('type') != 'driving' or not directions
                or any(v.get('travelDir') != 'forward' for v in directions)):
            raise ValueError('Not a confirmed same-direction driving lane')
    boundary = lanes[max(from_lane, to_lane)].findall('roadMark')
    if (len(boundary) != 1 or float(boundary[0].get('sOffset')) != 0
            or boundary[0].get('type') != 'broken' or boundary[0].get('laneChange') != 'both'):
        raise ValueError('Boundary permission not confirmed for entire interval')
    return dict(road_id=road_id, from_lane=from_lane, to_lane=to_lane, section_id=0,
                junction_id=-1, geometry=g, z_m=z, from_bounds=bounds[from_lane],
                to_bounds=bounds[to_lane], objects=[dict(o.attrib) for o in road.findall('objects/object')],
                road_link=[dict(l.attrib, relation=l.tag) for l in road.findall('link/*')],
                xodr_sha256=hashlib.sha256(xodr_bytes).hexdigest(), marking='broken/both')


@dataclass(frozen=True)
class LaneChangePlan:
    pair: dict
    start_s: float
    change_start_s: float
    change_end_s: float
    settle_end_s: float
    end_s: float
    body_corners: tuple  # vehicle-local PROJECT frame, static dimensions only
    speed_mps: float = 10/3.6
    margin_m: float = .25

    def __post_init__(self):
        values = (self.start_s, self.change_start_s, self.change_end_s,
                  self.settle_end_s, self.end_s, self.speed_mps, self.margin_m)
        if not all(finite(x) for x in values) or not 0 < self.speed_mps <= 10/3.6:
            raise ValueError('Initial offline speed envelope only')
        if not (self.start_s+25 <= self.change_start_s < self.change_end_s
                and self.change_end_s+20 <= self.settle_end_s <= self.end_s-20
                and self.margin_m >= .25):
            raise ValueError('Insufficient prepare/settle/stop reserve')
        if (len(self.body_corners) != 8 or any(len(p) != 3 or not all(finite(v) for v in p)
                                             for p in self.body_corners)):
            raise ValueError('Static approved body corners required')
        radius = max(math.hypot(x, y) for x, y, _ in self.body_corners)
        if self.start_s-radius < 0 or self.end_s+radius >= self.pair['geometry']['length']:
            raise ValueError('Body envelope reaches road connection')
        for obj in self.pair['objects']:
            # Unknown-size objects within this road interval need separate verification.
            if self.start_s-radius <= float(obj['s']) <= self.end_s+radius:
                raise ValueError('Road object in initial interval requires review')
        # Dense conservative footprint check + analytic curvature; not a live body check.
        for i in range(math.ceil((self.end_s-self.start_s)/.1)+1):
            s = min(self.end_s, self.start_s+i*.1)
            point, yaw, curvature = self.pose(s)
            if abs(curvature) > .025 or not self.body_inside(point, yaw):
                raise ValueError('Abrupt geometry or body outside approved corridor')

    @property
    def corridor(self):
        return (min(self.pair['from_bounds'][0], self.pair['to_bounds'][0]),
                max(self.pair['from_bounds'][1], self.pair['to_bounds'][1]))

    @property
    def target_key(self):
        return (self.pair['road_id'], self.pair['to_lane'], self.pair['section_id'])

    @property
    def horizon_s(self):
        return (self.settle_end_s-self.change_start_s)/self.speed_mps+1.

    def coordinates(self, point):
        g = self.pair['geometry']; c, sn = math.cos(g['hdg']), math.sin(g['hdg'])
        dx, dy = point.x_m-g['x'], point.y_m-g['y']
        return dx*c+dy*sn, -dx*sn+dy*c

    def pose(self, s, *, source_lane=False):
        g = self.pair['geometry']; length = self.change_end_s-self.change_start_s
        u = max(0., min(1., (s-self.change_start_s)/length))
        a = sum(self.pair['from_bounds'])/2; b = sum(self.pair['to_bounds'])/2
        blend = 10*u**3-15*u**4+6*u**5
        d1 = (b-a)*30*u*u*(1-u)**2/length
        d2 = (b-a)*60*u*(1-u)*(1-2*u)/length**2
        t = a+(b-a)*blend
        if source_lane:
            t, d1, d2 = a, 0., 0.
        c, sn = math.cos(g['hdg']), math.sin(g['hdg'])
        return (Point(g['x']+s*c-t*sn, g['y']+s*sn+t*c, self.pair['z_m']),
                g['hdg']+math.atan(d1), d2/(1+d1*d1)**1.5)

    def body_inside(self, point, yaw, bounds=None):
        if not point.valid() or not finite(yaw):
            return False
        low, high = self.corridor if bounds is None else bounds
        for x, y, _ in self.body_corners:
            p = Point(point.x_m+x*math.cos(yaw)-y*math.sin(yaw),
                      point.y_m+x*math.sin(yaw)+y*math.cos(yaw), point.z_m)
            s, t = self.coordinates(p)
            if not (0 < s < self.pair['geometry']['length']
                    and low+self.margin_m <= t <= high-self.margin_m):
                return False
        return True

    def route(self):
        steps = math.ceil((self.end_s-self.start_s)/.5)
        return Route([self.pose(self.start_s+(self.end_s-self.start_s)*i/steps)[0]
                      for i in range(steps+1)])


def load_plan(config, xodr_bytes):
    if hashlib.sha256(xodr_bytes).hexdigest() != config['map_evidence']['excerpt_sha256']:
        raise ValueError('Map evidence hash mismatch')
    if config['mode'] != 'OFFLINE_ONLY' or config['controller'] != 'baseline':
        raise ValueError('Actual execution/experimental controller not enabled')
    pair = extract_pair(xodr_bytes, config['road_id'], config['from_lane'], config['to_lane'])
    return LaneChangePlan(pair, **config['stations'],
                          body_corners=tuple(tuple(p) for p in config['body_corners_project']),
                          speed_mps=config['speed_mps'])
