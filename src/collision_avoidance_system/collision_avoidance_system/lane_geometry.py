"""Directed lane matching in CARLA world coordinates."""
from collections import defaultdict
import math


def pose_key(wp):
    tf = wp.transform
    return tf.location.x, tf.location.y, tf.location.z, tf.rotation.yaw


def coincides(a, b, reach=1.6):
    delta = b.location - a.location
    return (delta.length() <= reach and abs(delta.dot(a.get_right_vector())) < .8
            and a.get_forward_vector().dot(b.get_forward_vector()) > .85)


def lane_walk(start, distance, step=1., backward=False):
    """Sample the unbranched lane, stopping at the next junction boundary."""
    lane = start
    yield lane
    for _ in range(math.ceil(distance / step)):
        following = lane.previous(step) if backward else lane.next(step)
        if len(following) != 1 or following[0].is_junction != start.is_junction:
            return
        lane = following[0]
        yield lane


def along_distance(start, target, limit):
    if start.transform.location.distance(target.transform.location) > limit + 1.5:
        return None
    for i, lane in enumerate(lane_walk(start, limit)):
        if coincides(lane.transform, target.transform, 1.2):
            return i + (target.transform.location-lane.transform.location).dot(lane.transform.get_forward_vector())
    return None


class LaneIndex:
    """Spatial lookup for directed samples, including on bridges and bends."""
    def __init__(self):
        self.cells = defaultdict(list)

    @staticmethod
    def cell(p):
        return math.floor(p.x / 4), math.floor(p.y / 4)

    def add(self, lane, value):
        tf = lane.transform
        self.cells[self.cell(tf.location)].append((tf, value))

    def matches(self, lane, reach=1.8):
        tf = lane.transform
        x, y = self.cell(tf.location)
        for i in range(x-1, x+2):
            for j in range(y-1, y+2):
                for other, value in self.cells.get((i, j), ()):
                    if coincides(tf, other, reach):
                        yield value
