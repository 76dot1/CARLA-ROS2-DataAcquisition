"""Lane-level junction signals driven by the CARLA episode clock."""
from dataclasses import dataclass, field
from functools import cached_property, lru_cache
from math import cos, hypot, radians, sin
from typing import NamedTuple

import carla

from .lane_geometry import LaneIndex, coincides, lane_walk, pose_key
from .lane_guidance import LaneGuidance, connector_direction
from .longitudinal_control import intersection_stop_pose, painted_lines
from .native_signal_visibility import native_signal_part_ids
from .signal_mount import SignalSites
from .world_signal import draw_signal, lens_centers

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
FRONT_SIGNAL_COS = cos(radians(25))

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
    unsignalized_junction: bool = False

    @property
    def yield_only(self):
        return self.unsignalized_junction or (not self.native and bool(self.movements)
                and all(exits == {'right'} for exits in self.movements.values()))

    @property
    def has_left(self):
        return any('left' in exits for exits in self.movements.values())

    @property
    def has_straight(self):
        return any('straight' in exits for exits in self.movements.values())

    def is_ahead_of(self, vehicle_pose, head):
        """Check the head's bearing and the orientation of its incoming traffic."""
        _, line = self.lanes_left_to_right[-1]
        yaw = radians(vehicle_pose.rotation.yaw)
        if cos(yaw - radians(line.rotation.yaw)) < FRONT_SIGNAL_COS:
            return False
        dx = head.x - vehicle_pose.location.x
        dy = head.y - vehicle_pose.location.y
        distance = hypot(dx, dy)
        return distance > 0 and dx * cos(yaw) + dy * sin(yaw) >= distance * FRONT_SIGNAL_COS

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

    def __init__(self, world, road, *, survey_lines=True):
        self.world = world
        self.road = road
        markings = painted_lines(road) if survey_lines else None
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
                        line = intersection_stop_pose(lane, road, markings) if survey_lines else lane.transform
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
                has_left_turn = any(a.has_left for a in entrances)
                protected_slots = tuple(any(a.axis == axis and a.has_left for a in entrances)
                                        for axis in range(entrances[0].axes))
                for approach in entrances:
                    approach.protected_slots = protected_slots
                    approach.unsignalized_junction = not has_left_turn

        for light in world.get_actors().filter('traffic.traffic_light'):
            for stop in ((light.get_stop_waypoints() if survey_lines else ()) or light.get_affected_lane_waypoints()):
                nearby = self.stops_for(stop)
                if nearby:
                    approach, _, _ = min(nearby, key=lambda row: row[1].transform.location.distance(stop.transform.location))
                    approach.native[light.id] = light
                    self.by_native[light.id] = approach
                    self.native[light.id] = light

        self.disabled_states = {}
        self.hidden_parts = []

    @cached_property
    def virtual(self):
        approaches = [a for a in self.approaches if not a.yield_only]
        if not approaches:
            return []
        sites = SignalSites(self.road)
        return [(a, sites.mount(a.lanes_left_to_right)) for a in approaches]

    @cached_property
    def faces(self):
        return {a: lens_centers(a.lanes_left_to_right[-1][1], head)
                for a, (_, _, head) in self.virtual}

    def signal_face(self, approach):
        """Surveyed lens centers in R/Y/left/G order, independent of lamp states."""
        return self.faces.get(approach)

    def draw_nearby(self, vehicle_pose, now):
        if now < self.next_draw:
            return
        self.next_draw = now + .15
        if self.guidance is None:
            self.guidance = LaneGuidance(self.approaches)
        location = vehicle_pose.location
        self.guidance.draw_nearby(self.world.debug, location, now)
        for approach, mount in self.virtual:
            head = mount[2]
            if (location.distance(head) > 100
                    or not approach.is_ahead_of(vehicle_pose, head)):
                continue
            # All signal phases change on integral episode seconds. Limit
            # primitive lifetime at a transition so an old green cannot linger.
            aspect = approach.phase(now)
            lifetime = .65
            following_second = int(now) + 1
            if following_second - now < lifetime and approach.phase(following_second) != aspect:
                lifetime = max(.001, following_second - now)
                self.next_draw = min(self.next_draw, following_second)
            draw_signal(self.world.debug, approach.lanes_left_to_right[-1][1], mount, aspect, lifetime)

    def apply(self, now):
        if self.was_frozen is None and self.native:
            self.was_frozen = next(iter(self.native.values())).is_frozen()
            self.world.freeze_all_traffic_lights(True)
            self.disabled_states = {light.id: light.get_state() for light in self.native.values()}
            self.hidden_parts = list(native_signal_part_ids(self.world, self.native.values()))
            if self.hidden_parts:
                self.world.enable_environment_objects(self.hidden_parts, False)
        # Revoke greens before opening another approach.
        changes = []
        for key, light in self.native.items():
            approach = self.by_native[key]
            state = carla.TrafficLightState.Off if approach.unsignalized_junction else approach.phase(now).through
            if self.previous.get(key) != state:
                changes.append((key, light, state))
        for key, light, state in sorted(changes, key=lambda item: item[2] == GREEN):
            light.set_state(state)
            self.previous[key] = state

    def close(self):
        if self.was_frozen is not None:
            if self.hidden_parts:
                self.world.enable_environment_objects(self.hidden_parts, True)
            for light in self.native.values():
                if light.id in self.disabled_states:
                    light.set_state(self.disabled_states[light.id])
            self.world.freeze_all_traffic_lights(self.was_frozen)
            self.was_frozen = None
