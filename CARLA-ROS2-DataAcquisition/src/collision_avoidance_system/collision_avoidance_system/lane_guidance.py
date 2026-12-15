"""Direction arrows on the approach pavement and overhead lane-use signs."""
from dataclasses import dataclass
from math import floor

import carla

from .lane_geometry import lane_walk


def connector_direction(incoming_yaw, exit_yaw):
    angle = (exit_yaw - incoming_yaw + 180.) % 360. - 180.
    if abs(angle) >= 155:
        return 'uturn'
    if abs(angle) <= 35:
        return 'straight'
    return 'right' if angle > 0 else 'left'


def arrow_paths(directions):
    """Normalized strokes shared by the pavement marking and its sign face."""
    yield [(0., .04), (0., .48)]
    if 'straight' in directions:
        yield [(0., .45), (0., .96)]
        yield [(-.24, .76), (0., .96), (.24, .76)]
    for direction, side in (('left', -1), ('right', 1)):
        if direction in directions:
            yield [(0., .45), (.13*side, .57), (.84*side, .69)]
            yield [(.52*side, .80), (.84*side, .69), (.62*side, .49)]
    if 'uturn' in directions:
        yield [(0., .46), (0., .74), (-.20, .90), (-.55, .90), (-.75, .75), (-.75, .35)]
        yield [(-.96, .53), (-.75, .35), (-.52, .53)]


# CARLA debug colors are emissive. Low values keep the white paint and
# blue sign face distinct even on the bright lab map.
WHITE = carla.Color(8, 8, 8)
BLUE = carla.Color(0, 0, 1)
STEEL = carla.Color(0, 0, 0)
UP = carla.Vector3D(z=1.)
# Keep lane-use boards vertically clear of the sightline to the 5.4 m heads.
SIGN_HEIGHT = 7.5


@dataclass
class ApproachDisplay:
    center: carla.Vector3D
    strokes: list
    next_draw: float = 0.


def build_display(approach):
    # Walk backward on each incoming lane. On short blocks keep both markings
    # on this approach rather than walking through the preceding junction.
    layouts = []
    for index, (lane, stop) in approach.lanes.items():
        samples = list(lane_walk(lane, 44., backward=True))
        line_index = min(range(len(samples)),
                         key=lambda i: samples[i].transform.location.distance(stop.location))
        layouts.append((samples, line_index, approach.movements[index]))
    distance = min(min(28, len(samples)-1-line) for samples, line, _ in layouts)
    strokes = []
    mounts = []
    for samples, line, directions in layouts:
        sign = samples[line + distance].transform
        right = sign.get_right_vector()
        forward = sign.get_forward_vector()
        width = min(2.55, samples[line + distance].lane_width * .84)
        center = sign.location + UP * SIGN_HEIGHT
        mounts.append((center, right, samples[line + distance].lane_width, sign.location))
        # Thin overlapping blue strips form an opaque board in the RGB scene.
        for i in range(10):
            row = center + UP * ((i-4.5)*.15)
            strokes.append((row-right*(width/2), row+right*(width/2), .17, BLUE))

        for path in arrow_paths(directions):
            points = [center - forward*.18 + right*(x*width*.43) + UP*((y-.5)*1.30)
                      for x, y in path]
            strokes.extend((a, b, .105, WHITE) for a, b in zip(points, points[1:]))

        available = len(samples)-1-line
        mark_length = min(4.5, max(1.4, available-.5))
        back = min(14., available, max(mark_length, distance*.65))
        # Between back-to-back junctions the incoming lane can be under one
        # metre long. Center a compact glyph at its entrance in that case.
        for path in arrow_paths(directions):
            points = []
            for x, y in path:
                station = line + back - y*mark_length
                i = max(0, floor(station))
                a = samples[i].transform
                b = samples[min(i+1, len(samples)-1)].transform
                if station < 0:
                    centerline = a.location - a.get_forward_vector()*station
                else:
                    centerline = a.location + (b.location-a.location)*(station-i)
                points.append(centerline + a.get_right_vector()*(x*width*.43) + a.get_up_vector()*.065)
            strokes.extend((a, b, .14, WHITE) for a, b in zip(points, points[1:]))

    # A single cantilever carries the whole row, independently of the signal.
    origin, right, _, _ = mounts[0]
    mounts.sort(key=lambda item: (item[0]-origin).dot(right))
    inner = mounts[0][0]
    outer, right, width, ground = mounts[-1]
    foot = ground + right*(width/2 + .85)
    top = foot + UP*(SIGN_HEIGHT+.89)
    strokes.extend([(foot, top, .15, STEEL), (top, outer+UP*.89, .12, STEEL)])
    for a, b in zip(mounts, mounts[1:]):
        strokes.append((a[0]+UP*.89, b[0]+UP*.89, .12, STEEL))
    for center, _, _, _ in mounts:
        strokes.append((center+UP*.65, center+UP*.89, .10, STEEL))
    return ApproachDisplay(inner, strokes)


class LaneGuidance:
    def __init__(self, approaches):
        self.displays = [build_display(a) for a in approaches if a.lanes]

    def draw_nearby(self, debug, location, now):
        due = [display for display in self.displays
               if now >= display.next_draw and location.distance(display.center) <= 95]
        # Spread the drawing calls across ticks near clusters of junctions.
        due.sort(key=lambda d: (d.next_draw, location.distance(d.center)))
        for display in due[:2]:
            for start, end, thickness, color in display.strokes:
                debug.draw_line(start, end, thickness, color, life_time=16., persistent_lines=False)
            display.next_draw = now + 12.
