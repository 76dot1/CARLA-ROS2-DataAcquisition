"""Lane-level junction signals driven by the CARLA episode clock."""
from dataclasses import dataclass, field
from functools import cached_property, lru_cache
from typing import NamedTuple

import carla

from .lane_geometry import LaneIndex, coincides, lane_walk, pose_key
from .lane_guidance import LaneGuidance, connector_direction
from .longitudinal_control import intersection_stop_pose, painted_lines
from .signal_mount import SignalSites

GREEN = carla.TrafficLightState.Green
YELLOW = carla.TrafficLightState.Yellow
RED = carla.TrafficLightState.Red


class Aspect(NamedTuple):
    through: carla.TrafficLightState
    left: bool = False
    red_amber: bool = False


STOP = Aspect(RED)
THROUGH_YELLOW_SECONDS = 6
YELLOW_PHASE = (THROUGH_YELLOW_SECONDS, Aspect(YELLOW))
LEFT_CLEARANCE = (2, Aspect(RED, red_amber=True))

# Durations are in CARLA episode seconds, in display order for one approach.
PHASES = {
    'split': ((28, Aspect(GREEN, left=True)), YELLOW_PHASE, LEFT_CLEARANCE),
    'paired': ((28, Aspect(GREEN)), YELLOW_PHASE, (10, Aspect(RED, left=True)),
               LEFT_CLEARANCE),
    'general': ((40, Aspect(GREEN)), YELLOW_PHASE, (2, STOP),
                (12, Aspect(RED, left=True)), LEFT_CLEARANCE),
}


@lru_cache(maxsize=128)
def slot_timing(plan, protected_slots):
    """One shared clock for all approaches, including asymmetric junctions."""
    windows = []
    elapsed = 0
    for has_left in protected_slots:
        phases = PHASES[plan]
        if not has_left and plan in ('general', 'paired'):
            # No approach served in this slot can use a protected left.
            # Close the through green with normal yellow and all-red clearance.
            phases = phases[:2] + ((LEFT_CLEARANCE[0], STOP),)
        windows.append((elapsed, phases))
        elapsed += sum(duration for duration, _ in phases)
    if plan == 'general' and len(windows) == 1:
        elapsed += 4
    return tuple(windows), elapsed


def phase_at(now, slot, slots, offset, plan, *, protected_slots=None, allow_left=True):
    if plan not in PHASES:
        plan = 'general'
    windows, cycle = slot_timing(plan, protected_slots if protected_slots is not None
                                 else (True,) * slots)
    start, phases = windows[slot]
    t = (now + offset - start) % cycle
    for duration, aspect in phases:
        if t < duration:
            if not allow_left and (aspect.left or aspect.red_amber):
                return Aspect(aspect.through)
            return aspect
        t -= duration
    return STOP


@dataclass(eq=False)
class Approach:
    id: int
    junction: int
    lanes: dict = field(default_factory=dict)
    native: dict = field(default_factory=dict)
    axis: int = 0
    axes: int = 1
    plan: str = 'general'
    offset: float = 0.
    movements: dict = field(default_factory=dict)
    protected_slots: tuple | None = None

    @property
    def yield_only(self):
        return (not self.native and bool(self.movements)
                and all(exits == {'right'} for exits in self.movements.values()))

    @property
    def has_left(self):
        return any('left' in exits for exits in self.movements.values())

    @property
    def has_straight(self):
        return any('straight' in exits for exits in self.movements.values())

    def faces_driver(self, eye, head):
        _, line = self.lanes_left_to_right[-1]
        direction = head - eye
        return direction.dot(line.get_forward_vector()) > .55 * direction.length()

    def phase(self, now):
        aspect = phase_at(now, self.axis, self.axes, self.offset, self.plan,
                        protected_slots=self.protected_slots, allow_left=self.has_left)
        return aspect if self.has_straight else aspect._replace(through=RED)

    @cached_property
    def lanes_left_to_right(self):
        reference = next(iter(self.lanes.values()))[0].transform
        right = reference.get_right_vector()
        return sorted(self.lanes.values(),
                      key=lambda pair: (pair[0].transform.location-reference.location).dot(right))


class JunctionSignals:
    def near_stop_line(self, lane, surface):
        for _, stop, line in self.stops_for(lane):
            delta = line.location - surface
            if delta.length() < 25 and -4 < delta.dot(line.get_forward_vector()) < 22:
                return True
        return False

    def stops_for(self, lane):
        indices = dict.fromkeys(self.stop_index.matches(lane))
        return [self.stops[i] for i in indices]

    def index_entrance(self, lane, index):
        for wp in lane_walk(lane, 85, 2., backward=True):
            self.stop_index.add(wp, index)
        for wp in lane_walk(lane, 12, 2.):
            self.stop_index.add(wp, index)

    def __init__(self, world, road):
        self.world = world
        self.road = road
        markings = painted_lines(road)
        self.stop_index = LaneIndex()
        self.stops = []
        self.approaches = []
        self.by_native = {}
        self.native = {}
        self.previous = {}
        self.next_draw = 0.0
        self.guidance = None
        self.was_frozen = None
        junctions = {p.junction_id: p for edge in road.get_topology() for p in edge if p.is_junction}
        for jid, point in junctions.items():
            center = point.get_junction().bounding_box.location
            offset = round(center.x + center.y)
            entrances = []
            entries = point.get_junction().get_waypoints(carla.LaneType.Driving)
            # Some connectors share their last centimetres but have slightly
            # different tangents. Keep the representative stable under reindexing.
            for entry, exit_lane in sorted(entries, key=lambda pair: pose_key(pair[0])):
                for lane in sorted(entry.previous(.5), key=pose_key):
                    # All parallel entrance lanes share an approach. Walk the
                    # cross section instead of grouping by map segment names.
                    section = [lane]
                    for side in ('get_left_lane', 'get_right_lane'):
                        adjacent = getattr(lane, side)()
                        while (adjacent and adjacent.lane_type == carla.LaneType.Driving
                               and adjacent.transform.get_forward_vector().dot(lane.transform.get_forward_vector()) > .85):
                            section.append(adjacent)
                            adjacent = getattr(adjacent, side)()
                    approach = next((a for a in entrances if any(
                        coincides(w.transform, known.transform, 3.)
                        for w in section for known, _ in a.lanes.values())), None)
                    if approach is None:
                        approach = Approach(-1-len(self.approaches), jid, offset=offset)
                        entrances.append(approach)
                        self.approaches.append(approach)
                    index = next((i for i, (known, _) in approach.lanes.items()
                                  if coincides(lane.transform, known.transform, 3.)), None)
                    if index is None:
                        line = intersection_stop_pose(lane, road, markings)
                        index = len(self.stops)
                        approach.lanes[index] = lane, line
                        self.stops.append((approach, lane, line))
                    direction = connector_direction(lane.transform.rotation.yaw, exit_lane.transform.rotation.yaw)
                    approach.movements.setdefault(index, set()).add(direction)
                    self.index_entrance(lane, index)
            entrances.sort(key=lambda a: next(iter(a.lanes.values()))[0].transform.rotation.yaw % 360)
            headings = []
            for approach in entrances:
                lane, _ = next(iter(approach.lanes.values()))
                heading = lane.transform.get_forward_vector()
                for i, (axis, count) in enumerate(headings):
                    if count == 1 and heading.dot(axis) < -.94:
                        approach.axis = i
                        headings[i] = axis, 2
                        break
                else:
                    approach.axis = len(headings)
                    headings.append((heading, 1))
            paired = (len(headings) == 2 and all(count == 2 for _, count in headings)
                      and len({len(a.lanes) for a in entrances}) == 1)
            for index, approach in enumerate(entrances):
                approach.axes = len(headings)
                if len(entrances) == 4:
                    approach.plan = 'paired' if paired else 'split'
                    if not paired:
                        approach.axis, approach.axes = index, len(entrances)
            if entrances:
                protected_slots = tuple(any(a.axis == axis and a.has_left for a in entrances)
                                        for axis in range(entrances[0].axes))
                for approach in entrances:
                    approach.protected_slots = protected_slots

        for light in world.get_actors().filter('traffic.traffic_light'):
            for stop in light.get_stop_waypoints() or light.get_affected_lane_waypoints():
                nearby = self.stops_for(stop)
                if nearby:
                    approach, _, _ = min(nearby, key=lambda row: row[1].transform.location.distance(stop.transform.location))
                    approach.native[light.id] = light
                    self.by_native[light.id] = approach
                    self.native[light.id] = light

    @cached_property
    def virtual(self):
        approaches = [a for a in self.approaches if not a.native and not a.yield_only]
        if not approaches:
            return []
        sites = SignalSites(self.road)
        return [(a, sites.mount(a.lanes_left_to_right)) for a in approaches]

    def draw_nearby(self, location, now):
        if now < self.next_draw:
            return
        self.next_draw = now + .4
        if self.guidance is None:
            self.guidance = LaneGuidance(self.approaches)
        self.guidance.draw_nearby(self.world.debug, location, now)
        steel = carla.Color(102, 103, 99)
        dim = carla.Color(40, 40, 40)
        for approach, (pole, mast, head) in self.virtual:
            if location.distance(head) > 85:
                continue
            _, line = approach.lanes_left_to_right[-1]
            right = line.get_right_vector()
            state, arrow, red_amber = approach.phase(now)
            def rod(start, end, width, color):
                self.world.debug.draw_line(start, end, thickness=width, color=color, life_time=.43)
            if pole is not None:
                rod(pole, mast, .09, steel)
                rod(mast, head, .09, steel)
            rod(head - right*.81, head + right*.81, .22, dim)
            if not approach.faces_driver(location, head):
                continue
            face = head - line.get_forward_vector()*.20
            for offset, lit, color in ((-.60, state == RED, carla.Color(245, 25, 22)),
                                       (-.20, state == YELLOW or red_amber, carla.Color(255, 180, 18)),
                                       (.60, state == GREEN, carla.Color(18, 250, 65))):
                if offset == .60 and not approach.has_straight:
                    continue
                self.world.debug.draw_point(face + right*offset, size=.15,
                                            color=color if lit else dim, life_time=.43)
            if arrow:
                center = face + right*.20
                tip = center - right*.14
                green = carla.Color(18, 250, 65)
                rod(center + right*.15, tip, .055, green)
                for z in (-.10, .10):
                    rod(tip, center + carla.Location(z=z), .055, green)

    def apply(self, now):
        if self.was_frozen is None and self.native:
            self.was_frozen = next(iter(self.native.values())).is_frozen()
            self.world.freeze_all_traffic_lights(True)
        # Revoke greens before opening another approach.
        changes = []
        for key, light in self.native.items():
            state = self.by_native[key].phase(now).through
            if self.previous.get(key) != state:
                changes.append((key, light, state))
        for key, light, state in sorted(changes, key=lambda item: item[2] == GREEN):
            light.set_state(state)
            self.previous[key] = state

    def close(self):
        if self.was_frozen is not None:
            self.world.freeze_all_traffic_lights(self.was_frozen)
            self.was_frozen = None
