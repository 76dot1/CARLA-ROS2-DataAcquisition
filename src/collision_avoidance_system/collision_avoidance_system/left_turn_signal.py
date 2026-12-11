"""Match planned movements to junction entrances and check turning conflicts."""
from dataclasses import dataclass
from itertools import groupby
from math import inf

import carla

from .lane_geometry import along_distance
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
        self.right_turns = []
        self.turns = []
        if not positions:
            self.key = self.active = None
            self.entered = False
        self.distances = [0.0]
        for previous, current in zip(positions, positions[1:]):
            self.distances.append(self.distances[-1] + current.distance(previous))
        path = [self.road.get_waypoint(p) for p in positions]
        approach_start = 0
        for junction, points in groupby(enumerate(path), key=lambda item: item[1].is_junction):
            if not junction:
                continue
            section = list(points)
            first, last = section[0][0], section[-1][0]
            start = approach_start
            approach_start = last + 1
            if first == 0:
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
            movement = [w.transform.location for _, w in section]
            same_approach = [(light, pose) for light, stop, pose in signals
                             if light.junction == section[0][1].junction_id
                             and (along_distance(stop, approach, 30) is not None or
                                  along_distance(approach, stop, 30) is not None)]
            line = (min(same_approach, key=lambda item: item[1].location.distance(movement[0]))[1]
                    if same_approach else intersection_stop_pose(approach, self.road, self.markings))
            key = (section[0][1].junction_id, round(line.location.x, 1), round(line.location.y, 1))
            turn = Turn(first, last, key, line, approach, movement, [a for a, _ in same_approach])
            if angle > 0:
                self.right_turns.append((start, turn))
            else:
                self.turns.append(turn)

    def right_turn_at(self, index):
        return next((turn for start, turn in self.right_turns if start <= index <= turn.exit
                     and self.distances[turn.entry] - self.distances[index] <= 55), None)

    def occupied(self, world, ego, turn, first_point=0):
        # Test the swept path against nearby vehicles and pedestrians, including
        # their projected motion while the ego starts from rest.
        for actor in world.get_actors():
            if actor.id == ego.id or not actor.type_id.startswith(('vehicle.', 'walker.pedestrian.')):
                continue
            position = actor.get_location()
            velocity = actor.get_velocity()
            if position.distance(turn.line.location) > 45 + 6 * velocity.length():
                continue
            clearance = 1.5 + actor.bounding_box.extent.y
            speed2 = velocity.x**2 + velocity.y**2
            for point in turn.movement[first_point:]:
                delta = point - position
                t = min(6, max(0, (delta.x*velocity.x + delta.y*velocity.y) / speed2)) if speed2 else 0
                if point.distance(position + velocity*t) < clearance + actor.bounding_box.extent.x:
                    return True
        return False

    def update(self, world, ego, index, now, log):
        turn = next((t for t in self.turns if index <= t.exit), None)
        self.active = None
        if (turn is None or not turn.lights or self.distances[turn.entry] - self.distances[index] > 55
                or ego.get_location().distance(turn.line.location) > 50):
            self.key = None
            self.entered = self.green = False
            return inf
        if turn.key != self.key:
            self.key = turn.key
            self.green = self.entered = False
            self.clear_since = None
        pose = ego.get_transform()
        if not self.entered and index < turn.entry and pose.get_forward_vector().dot(turn.line.get_forward_vector()) < .65:
            return inf
        self.active = turn
        arrow = turn.lights[0].phase(now).left
        if arrow != self.green:
            log('Left turn: green arrow' if arrow else 'Left turn: arrow ended')
        self.green = arrow
        if self.entered:
            return inf

        gap = stop_line_gap(pose, ego.bounding_box, turn.line)
        if self.occupied(world, ego, turn, max(0, index - turn.entry)):
            self.clear_since = None
        elif self.clear_since is None:
            self.clear_since = now
        clear = self.clear_since is not None and now - self.clear_since >= CLEAR_SECONDS
        if arrow and clear:
            if gap <= 0:
                self.entered = True
                log('Left turn: entered on green arrow')
            return inf
        return approach_speed(gap)
