#!/usr/bin/env python3
"""Exercise the regular destination driver on a right turn, merge and left turn."""
import argparse
from contextlib import ExitStack
from dataclasses import dataclass, field

import carla
import rclpy
from agents.navigation.global_route_planner import GlobalRoutePlanner
from agents.navigation.local_planner import RoadOption

from collision_avoidance_system.lane_geometry import pose_key
from collision_avoidance_system.signal_timing import GREEN, RED, JunctionSignals
from collision_avoidance_system.longitudinal_control import stop_line_gap
from directed_route import route_from_lane
from drive_to import drive
from merge_event import select_sites
from route_traffic import crossing_edges
from turn_entry import valid_entry


@dataclass
class Demo:
    route: list
    site: object
    crossing: object
    background: int
    merge_only: bool
    require_pass: bool
    contacts: list
    deadline: float = 0.
    turns: set = field(default_factory=set)
    entry_yaw: float = None
    red_wait: object = None
    released: bool = False

    def observe(self, snap, ego, events):
        now = snap.timestamp.elapsed_seconds
        if not self.deadline:
            self.deadline = now + 600 + len(self.route) / 2
        if self.contacts or now > self.deadline:
            raise RuntimeError(f'Course interrupted at {ego.get_location()}, contacts {self.contacts}')
        pose = snap.find(ego.id).get_transform()
        lane = events.road.get_waypoint(pose.location)
        if lane.is_junction and self.entry_yaw is None:
            self.entry_yaw = pose.rotation.yaw
        if not lane.is_junction and self.entry_yaw is not None:
            angle = (pose.rotation.yaw - self.entry_yaw + 180) % 360 - 180
            if 40 < abs(angle) < 145:
                self.turns.add('right' if angle > 0 else 'left')
            self.entry_yaw = None
        speed = snap.find(ego.id).get_velocity().length()
        if self.crossing and not self.released:
            for light, _, line in events.network.stops_for(lane):
                if light.yield_only:
                    continue
                gap = stop_line_gap(pose, ego.bounding_box, line)
                aspect = light.phase(now)
                if -.5 <= gap < 8 and speed < .2 and aspect.through == RED and not aspect.left:
                    self.red_wait = light
                if light is self.red_wait and (aspect.through == GREEN or aspect.left) and speed > .5:
                    self.released = True
        return self.merge_only and events.completed and 'right' in self.turns

    def finish(self, events):
        if self.merge_only or self.turns != {'left', 'right'}:
            raise RuntimeError(f'Course ended before all requested maneuvers: {self.turns}')
        if self.require_pass and not events.completed:
            raise RuntimeError('Arrived without an observed yield, pass and merge')
        if self.crossing and not self.released:
            raise RuntimeError('Arrived without a verified signal stop and release')
        if self.crossing and not events.walker:
            raise RuntimeError('Arrived before the pedestrian crossing was staged')


def select_demo(road, occupied, all_events, merge_only, require_pass, background, network=None):
    planner = GlobalRoutePlanner(road, 1.)
    junctions = {w.junction_id: w.get_junction() for edge in road.get_topology()
                 for w in edge if w.is_junction}
    starts, exits = [], []
    for junction in junctions.values():
        for entry, end in junction.get_waypoints(carla.LaneType.Driving):
            angle = (end.transform.rotation.yaw-entry.transform.rotation.yaw+180) % 360 - 180
            if not 45 < abs(angle) < 140:
                continue
            if angle > 0:
                for start in entry.previous(18.):
                    if (not start.is_junction and valid_entry(start, angle)
                            and valid_entry(end, angle)
                            and all(start.transform.location.distance(p) > 9 for p in occupied)):
                        starts.append(start)
            else:
                exits.extend(p for p in end.next(22.) if not p.is_junction)
    fallback = None
    for start in sorted(starts, key=pose_key):
        for exit_lane in sorted(exits, key=lambda w: (w.transform.location.distance(start.transform.location),
                                                       pose_key(w))):
            route = route_from_lane(planner, start, exit_lane)
            first = next((i for i,(w,a) in enumerate(route) if w.is_junction and
                          a in (RoadOption.LEFT, RoadOption.RIGHT)), None)
            if first is None or route[first][1] != RoadOption.RIGHT:
                continue
            left = next((i for i,(w,a) in enumerate(route[first+1:],first+1)
                         if w.is_junction and a == RoadOption.LEFT), None)
            if left is None:
                continue
            sites = [site for site in select_sites(route) if first < site.station < left
                     and any(action == RoadOption.CHANGELANELEFT for _,action in route[site.first:site.last+1])]
            if not sites:
                continue
            crossing = None
            if all_events:
                # Extend along the through movement to leave room beyond the signal.
                wp = exit_lane
                for _ in range(180):
                    following = wp.next(1.)
                    if not following:
                        break
                    heading = wp.transform.get_forward_vector()
                    wp = max(following, key=lambda p: p.transform.get_forward_vector().dot(heading))
                    route.append((wp, RoadOption.LANEFOLLOW))
                last_signal = next((i for i in range(left+1, len(route)-25)
                                    if not route[i][0].is_junction and route[i+1][0].is_junction
                                    and network.stops_for(route[i][0])), None)
                if last_signal is None:
                    continue
                for wp,_ in route[last_signal+22:-12]:
                    if not wp.is_junction and (edges := crossing_edges(wp)):
                        crossing = wp, edges
                        break
                if crossing is None:
                    continue
            demo = Demo(route, sites[0], crossing, background, merge_only, require_pass, [])
            if require_pass:
                # Let the rear car approach on an established lane, upstream of
                # the earliest merge preview, without holding the ego for a cue.
                change = next(i for i in range(first+1, left)
                              if route[i][1] == RoadOption.CHANGELANELEFT)
                exit_index = next(i for i in range(first+1, change+1) if not route[i][0].is_junction)
                runway = sum(a.transform.location.distance(b.transform.location)
                             for (a, _), (b, _) in zip(route[exit_index:change], route[exit_index+1:change+1]))
                if runway < 100:
                    fallback = fallback or demo
                    continue
            return demo
    if fallback:
        return fallback
    raise RuntimeError('No connected course with the requested turns and legal merge space on this map')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--traffic', type=int, default=4)
    parser.add_argument('--merge-only', action='store_true')
    parser.add_argument('--rear-acceleration', action='store_true')
    parser.add_argument('--all-events', action='store_true')
    args = parser.parse_args()
    if not 2 <= args.traffic <= 24 or (args.all_events and args.merge_only):
        parser.error('Choose 2–24 traffic cars and one finish condition')
    client = carla.Client('localhost', 2000)
    client.set_timeout(12)
    world = client.get_world()
    world.wait_for_tick(12)
    cars = world.get_actors().filter('vehicle.*')
    ego = next(a for a in cars if a.attributes.get('role_name') == 'hero')
    road = world.get_map()
    network = JunctionSignals(world, road) if args.all_events else None
    course = select_demo(road, [a.get_location() for a in cars if a.id != ego.id],
                         args.all_events, args.merge_only, args.rear_acceleration or args.all_events
                         or args.merge_only, args.traffic - 1, network)
    rclpy.init()
    with ExitStack() as cleanup:
        cleanup.callback(rclpy.try_shutdown)
        spawn = course.route[0][0].transform
        spawn.location += carla.Location(z=.4)
        ego.set_simulate_physics(False)
        try:
            ego.set_target_velocity(carla.Vector3D())
            ego.set_target_angular_velocity(carla.Vector3D())
            ego.set_transform(spawn)
            world.wait_for_tick(10)
        finally:
            ego.set_simulate_physics(True)
        sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                   carla.Transform(), attach_to=ego)
        cleanup.callback(sensor.destroy)
        sensor.listen(lambda event: course.contacts.append(event.other_actor.type_id))
        cleanup.callback(sensor.stop)
        drive(client, course.route[-1][0].transform.location, course=course)


if __name__ == '__main__':
    main()
