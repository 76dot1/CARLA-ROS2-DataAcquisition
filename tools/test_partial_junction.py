import math

import carla

from course_route import initial_connector_section


class LanePoint:
    def __init__(self, x, y=0., yaw=0., junction=27):
        self.transform = carla.Transform(carla.Location(x=x, y=y), carla.Rotation(yaw=yaw))
        self.is_junction = junction is not None
        self.junction_id = junction
        self.predecessors = []

    def previous(self, distance):
        assert distance == .5
        return self.predecessors


def route_from(points):
    for upstream, downstream in zip(points, points[1:]):
        downstream.predecessors = [upstream]
    return [(points[-1], None)]


def starts_inside_junction(route, *, half_length=2.55, half_width=1.12):
    section = initial_connector_section(route)
    if section is None:
        return False
    (x,y), (tx,ty) = section
    pose = route[0][0].transform
    forward, right = pose.get_forward_vector(), pose.get_right_vector()
    extent = half_length*abs(forward.x*tx + forward.y*ty) + half_width*abs(right.x*tx + right.y*ty)
    return (pose.location.x-x)*tx + (pose.location.y-y)*ty > extent+.35


def test_entry_is_behind_entire_vehicle_only_after_body_clears_mouth():
    points = [LanePoint(-.5, junction=None)] + [LanePoint(i*.5) for i in range(9)]
    assert not starts_inside_junction(route_from(points[:1]))
    assert not starts_inside_junction(route_from(points[:3]))
    assert not starts_inside_junction(route_from(points[:7]))
    assert starts_inside_junction(route_from(points))
    assert not starts_inside_junction(route_from(points), half_length=4.)


def test_curved_partial_connector_uses_directed_lane_and_vehicle_width():
    radius = 6.
    angles = [i*.5/radius for i in range(13)]
    curve = [LanePoint(radius*math.sin(a), radius*(1-math.cos(a)), math.degrees(a))
             for a in angles]
    assert starts_inside_junction(route_from(curve))
    assert not starts_inside_junction(route_from(curve[:7]), half_width=1.8)


def test_discontinuous_or_ambiguous_predecessors_cannot_authorize_clearing():
    route = route_from([LanePoint(0.), LanePoint(4.)])
    assert not starts_inside_junction(route)
    fork = [LanePoint(i*.5) for i in range(10)]
    route = route_from(fork)
    fork[-2].predecessors.append(LanePoint(3.6, y=.1))
    assert not starts_inside_junction(route)
    route = route_from(fork)
    fork[-3].junction_id = 78
    assert not starts_inside_junction(route)
