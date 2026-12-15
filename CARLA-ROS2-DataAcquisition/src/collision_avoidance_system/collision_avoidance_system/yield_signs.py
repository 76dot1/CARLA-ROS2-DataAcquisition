"""Roadside signs marking the approaches operated without a traffic signal."""
from dataclasses import dataclass
from math import cos, radians, sin

import carla

from .signal_mount import SignalSites


@dataclass
class YieldSign:
    foot: object
    strokes: list
    next_draw: float = 0.


def roadside_foot(road, sites, lane, forward, right):
    """Keep the post and both boards entirely outside all driving lanes."""
    entry = lane.transform.location
    for require_sidewalk in (True, False):
        for setback in (1.9, 2.5, 3.5, 5., 7., 10., 14.):
            for upstream in (1., 2., 3., 4., 5.):
                foot = entry - upstream*forward + (lane.lane_width/2 + setback)*right
                walk = road.get_waypoint(foot, False, carla.LaneType.Sidewalk)
                if walk and abs(walk.transform.location.z-entry.z) < 1.:
                    foot.z = walk.transform.location.z
                elif require_sidewalk:
                    continue
                if sites.clear(foot):
                    return foot
    return None


def make_yield_sign(road, sites, lane):
    yaw = radians(lane.transform.rotation.yaw)
    forward = carla.Vector3D(cos(yaw), sin(yaw), 0.)
    right = carla.Vector3D(-sin(yaw), cos(yaw), 0.)
    foot = roadside_foot(road, sites, lane, forward, right)
    if foot is None:
        return None
    up = carla.Vector3D(z=1.)
    red, white = carla.Color(1, 0, 0), carla.Color(4, 4, 4)
    blue, back = carla.Color(0, 0, 1), carla.Color(0, 0, 0)
    strokes = [(foot, foot+3.35*up, .085, back)]

    def bar(x1, x2, z, thickness, color, depth):
        row = foot + z*up + depth*forward
        strokes.append((row + x1*right, row + x2*right, thickness, color))

    # Horizontal overlapping strokes make opaque triangular faces at world
    # scale. The white field is inset, leaving a continuous red border.
    top, tip = 3.+1.4/3, 3.-2*1.4/3
    for row in range(29):
        z = tip + row*.05
        half = max(.005, .8*(z-tip)/(top-tip))
        bar(-half, half, z, .062, back, .06)
        bar(-half, half, z, .062, red, -.06)
        inset = half-.17
        if inset > 0 and z < top-.13:
            bar(-inset, inset, z, .062, white, -.13)

    for row in range(9):
        z = 1.75 + (row-4)*.05
        bar(-.54, .54, z, .062, back, .06)
        bar(-.54, .54, z, .062, blue, -.06)
    mid = foot + 1.75*up - .13*forward
    strokes.append((mid-.28*right-.13*up,mid+.28*right+.13*up,.095,white))
    return YieldSign(foot, strokes)


def yield_signs(road, approaches):
    unsigned = [approach for approach in approaches if approach.yield_only]
    if not unsigned:
        return []
    sites = SignalSites(road)
    return [sign for approach in unsigned
            if (sign := make_yield_sign(road, sites, approach.lanes_left_to_right[-1][0])) is not None]


def draw_yield_signs(debug, signs, viewer, now):
    for sign in signs:
        if now < sign.next_draw or sign.foot.distance(viewer)>85.:
            continue
        for first, second, width, color in sign.strokes:
            debug.draw_line(first, second, width, color, life_time=4., persistent_lines=False)
        sign.next_draw = now+3.
