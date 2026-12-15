"""Match planned movements to junction entrances and check turning conflicts."""
from dataclasses import dataclass
from itertools import groupby
from math import inf

import carla

from .lane_geometry import LaneIndex, along_distance
from .longitudinal_control import approach_speed, intersection_stop_pose, stop_line_gap


CLEAR_SECONDS = 2.0


@dataclass
class Turn:
    entry: int
    exit: int
    key: tuple
    line: carla.Transform
    approach: carla.Waypoint
    movement: list
    lights: list
    movement_offset: int = 0


class LeftTurnSignals:
    def __init__(self, road, markings):
        self.distances = []
        self.road = road
        self.markings = markings
        self.right_turns = []
        self.turns = []
        self.key = None
        self.active = None
        self.clear_since = None
        self.green = False
        self.entered = False

    def set_route(self, positions, signals):
        previous = self.active if self.entered else None
        self.active = None
        self.right_turns = []
        self.turns = []
        if not positions:
            self.key = self.active = None
            self.entered = False
        self.distances = [0.0]
        for start_point, end_point in zip(positions, positions[1:]):
            self.distances.append(self.distances[-1] + end_point.distance(start_point))
        path = [self.road.get_waypoint(p) for p in positions]
        approach_start = 0
        for junction, points in groupby(enumerate(path), key=lambda item: item[1].is_junction):
            if not junction:
                continue
            section = list(points)
            first, last = section[0][0], section[-1][0]
            start = approach_start
            approach_start = last + 1
            movement = [w.transform.location for _, w in section]
            offset = None
            if previous and start == 0 and section[0][1].junction_id == previous.key[0]:
                offset = self.continuation_offset(previous, section)
            if first == 0:
                if offset is not None:
                    # Include the preceding sample for the camera's tangent at
                    # the new first point. Never join it directly to the old stop line.
                    prefix = previous.movement[max(0, offset - 1):offset]
                    self.active = Turn(first, last, previous.key, previous.line, previous.approach,
                                       prefix + movement, previous.lights, len(prefix))
                    self.turns.append(self.active)
                continue
            approach = path[first - 1]
            if last + 1 < len(path):
                exit_lane = path[last + 1]
            else:
                # A goal inside the junction still crosses the entrance signal.
                # Read the selected connector's exit heading without extending the route.
                terminal = path[last]
                exit_lane = terminal
                for _ in range(150):
                    if not exit_lane.is_junction:
                        break
                    choices = exit_lane.next(1.)
                    if len(choices) != 1:
                        break
                    exit_lane = choices[0]
            angle = (exit_lane.transform.rotation.yaw - approach.transform.rotation.yaw + 180) % 360 - 180
            if -35 <= angle <= 35 or angle >= 155:
                continue
            same_approach = [(light, pose) for light, stop, pose in signals
                             if light.junction == section[0][1].junction_id
                             and (along_distance(stop, approach, 30) is not None or
                                  along_distance(approach, stop, 30) is not None)]
            line = (min(same_approach, key=lambda item: item[1].location.distance(movement[0]))[1]
                    if same_approach else approach.transform if self.markings is None
                    else intersection_stop_pose(approach, self.road, self.markings))
            key = (section[0][1].junction_id, round(line.location.x, 1), round(line.location.y, 1))
            turn = Turn(first, last, key, line, approach, movement, [a for a, _ in same_approach])
            if angle > 0:
                self.right_turns.append((start, turn))
            else:
                self.turns.append(turn)
                if offset is not None and turn.key == previous.key:
                    self.active = turn
        if previous and self.active is None:
            self.key = None
            self.entered = self.green = False
            self.clear_since = None

    def continuation_offset(self, previous, section):
        """Match the replacement's directed lane samples in forward order."""
        lanes = LaneIndex()
        for i, point in enumerate(previous.movement):
            lanes.add(self.road.get_waypoint(point), i)
        first = None
        last = 0
        for _, wp in section:
            matches = (i for i in lanes.matches(wp) if i >= last)
            last = min(matches, key=lambda i: wp.transform.location.distance(previous.movement[i]),
                       default=None)
            if last is None:
                return None
            if first is None:
                first = last
        return first

    def right_turn_at(self, index):
        return next((turn for start, turn in self.right_turns if start <= index <= turn.exit
                     and self.distances[turn.entry] - self.distances[index] <= 55), None)

    def update(self, pose, bounding_box, index, now, log, inspect, has_left_arrow, line_gap=None):
        """Combine movement authority with clearance along the remaining turn."""
        turn = next((t for t in self.turns if index <= t.exit), None)
        committed = self.entered and turn is not None and self.active is turn
        def measure():
            if line_gap is not None:
                return line_gap(turn.key[0])
            return stop_line_gap(pose, bounding_box, turn.line)  # scripted background vehicles
        if committed and index < turn.entry and (measure() or 0.) > 0:
            # A new start can put the vehicle upstream of the same connector.
            committed = False
        self.active = None
        if (turn is None or not turn.lights or (not committed and
                (self.distances[turn.entry] - self.distances[index] > 55 or
                 pose.location.distance(turn.line.location) > 50))):
            self.key = None
            self.entered = self.green = False
            self.clear_since = None
            return inf
        if turn.key != self.key or (self.entered and not committed):
            self.key = turn.key
            self.green = self.entered = False
            self.clear_since = None
        if not self.entered and index < turn.entry and pose.get_forward_vector().dot(turn.line.get_forward_vector()) < .65:
            return inf
        self.active = turn
        arrow = has_left_arrow(turn.lights[0])
        if arrow != self.green:
            log('Left turn: green arrow' if arrow else 'Left turn: arrow ended')
        self.green = arrow
        gap = measure()
        if inspect(turn, turn.movement_offset + max(0, index - turn.entry)) != 'clear':
            self.clear_since = None
        elif self.clear_since is None:
            self.clear_since = now
        clear = self.clear_since is not None and now - self.clear_since >= CLEAR_SECONDS
        if self.entered:
            # After commitment the arrow may expire, but the path must stay clear.
            return inf if clear else 0.
        if arrow and clear:
            if (gap is not None and gap <= 0) or index >= turn.entry:
                self.entered = True
                log('Left turn: entered on green arrow')
            return inf
        return approach_speed(gap) if gap is not None else 0.
