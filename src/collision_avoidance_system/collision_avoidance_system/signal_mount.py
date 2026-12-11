"""Place a virtual signal's upright clear of the mapped driving surface."""
from collections import defaultdict
from itertools import chain
from math import cos, floor, radians, sin

import carla

from .lane_geometry import lane_walk


class SignalSites:
    STEP = 1.0
    CLEARANCE = 1.25  # Road edge to upright center, including the post thickness.
    CELL = 8.0
    HEIGHT = 5.4

    def __init__(self, road):
        self.road = road
        self.cells = defaultdict(list)
        ends = (wp for edge in road.get_topology() for wp in edge)
        for wp in chain(road.generate_waypoints(self.STEP), ends):
            p = wp.transform.location
            # Cover the whole lane between samples, including short connectors.
            radius = wp.lane_width / 2 + self.CLEARANCE + self.STEP / 2
            disc = (p.x, p.y, p.z, radius * radius)
            for x in range(floor((p.x-radius)/self.CELL), floor((p.x+radius)/self.CELL)+1):
                for y in range(floor((p.y-radius)/self.CELL), floor((p.y+radius)/self.CELL)+1):
                    self.cells[x, y].append(disc)

    def clear(self, foot):
        for x, y, z, radius_sq in self.cells.get((floor(foot.x/self.CELL), floor(foot.y/self.CELL)), ()):
            if (-2 < z-foot.z < self.HEIGHT+1
                    and (foot.x-x)**2 + (foot.y-y)**2 <= radius_sq):
                return False
        lane = self.road.get_waypoint(foot, project_to_road=False, lane_type=carla.LaneType.Driving)
        return lane is None or not -2 < lane.transform.location.z-foot.z < self.HEIGHT+1

    def foot_sites(self, lane, line, side, head):
        # Start at the stop line and follow the actual approach back around a bend.
        samples = list(lane_walk(lane, 26, 2, backward=True))
        first = min(range(len(samples)), key=lambda i: samples[i].transform.location.distance(line.location))
        sites = []
        for wp in samples[first:first+8]:
            tf = wp.transform
            for setback in (2., 3., 4.5, 6., 9., 12., 16.):
                foot = tf.location + tf.get_right_vector() * (side * (wp.lane_width/2 + setback))
                sites.append((foot.distance(head), foot))
        for _, foot in sorted(sites, key=lambda item: item[0]):
            sidewalk = self.road.get_waypoint(foot, False, carla.LaneType.Sidewalk)
            if sidewalk and abs(sidewalk.transform.location.z-foot.z) < 1:
                foot.z = sidewalk.transform.location.z
            yield foot

    def mount(self, lanes_left_to_right):
        lane, line = lanes_left_to_right[-1]
        inner = lanes_left_to_right[0][1].location
        center = line.location + (inner - line.location)*.5
        yaw = radians(line.rotation.yaw)
        forward = carla.Vector3D(cos(yaw), sin(yaw), 0)
        right = carla.Vector3D(-sin(yaw), cos(yaw), 0)

        def cantilever(foot):
            # Put both ends of the arm at the same height and approach depth.
            mast = carla.Location(foot.x, foot.y, foot.z + self.HEIGHT)
            head = mast + right * (center-foot).dot(right)
            return foot, mast, head

        # Look for a sidewalk across the junction facing approaching drivers.
        # Use the mouths of this junction to bound the search on short blocks.
        for following in lane.next(1.):
            if not following.is_junction:
                continue
            edges = following.get_junction().get_waypoints(carla.LaneType.Driving)
            far = max(((w.transform.location-line.location).dot(forward)
                       for edge in edges for w in edge), default=0.)
            if 5 < far <= 38:
                for extra in (1., 3., 5.):
                    for setback in (2., 3.5, 5.):
                        foot = line.location + forward*(far+extra) + right*(lane.lane_width/2+setback)
                        walk = self.road.get_waypoint(foot, False, carla.LaneType.Sidewalk)
                        if walk and abs(walk.transform.location.z-foot.z) < 1:
                            foot.z = walk.transform.location.z
                            if self.clear(foot):
                                return cantilever(foot)
            break

        head = center + forward*6 + carla.Vector3D(z=self.HEIGHT)
        for lane_line, side in ((lanes_left_to_right[-1], 1), (lanes_left_to_right[0], -1)):
            for foot in self.foot_sites(*lane_line, side, head):
                if self.clear(foot):
                    return cantilever(foot)
        return None, None, head
