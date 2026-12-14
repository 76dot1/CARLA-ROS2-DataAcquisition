"""Observe a late-arriving stream at an unsigned right turn, without recording."""
import argparse
import random
from contextlib import ExitStack
from dataclasses import dataclass
from math import sqrt

import carla
import rclpy
from agents.navigation.local_planner import LocalPlanner, RoadOption

from collision_avoidance_system.lane_geometry import lane_walk
from collision_avoidance_system.signal_timing import JunctionSignals
from collision_avoidance_system.longitudinal_control import stop_line_gap
from demo_sensor_yields import turn_fixtures
from drive_to import drive
from route_traffic import approaching_overlap


@dataclass
class CrossingCar:
    actor: object
    planner: LocalPlanner
    resources: ExitStack
    max_lane_error: float = 0.


class TrafficStream:
    background = 0
    crossing = site = None

    def __init__(self, world, fixture, cleanup, boundary, count=None, interval=None, approach_trigger=None,
                 trial_timeout=180.):
        self.count = random.randint(1, 4) if count is None else count
        self.intervals = [random.uniform(3.5, 9.5) if interval is None else interval
                          for _ in range(self.count - 1)]
        self.spawn_times = []
        self.world = world
        self.start, self.goal, self.route, self.cross_lane, self.exit = fixture
        self.boundary = boundary
        self.approach_trigger = approach_trigger
        self.trial_timeout = trial_timeout
        self.cleanup = cleanup
        self.first = None
        self.cars = []
        self.active_cars = {}
        self.cleared_count = 0
        self.ego = None
        self.road = world.get_map()
        # Follow the selected straight connector, then its actual outbound lane.
        # End before the next junction and leave room for the car's front bumper.
        upstream = self.cross_lane.previous(.5)[0]
        downstream = self.exit.next(.5)[0]
        prefix = list(reversed(list(lane_walk(upstream, 12., backward=True))))
        tail = list(lane_walk(downstream, 55.))
        if len(tail) < 8:
            raise RuntimeError('Cross-traffic lane ends too close to the merge')
        waypoints = prefix + [self.cross_lane] + list(self.cross_lane.next_until_lane_end(1.)) + tail[:-3]
        self.car_path = [(w, RoadOption.LANEFOLLOW) for w in waypoints]
        self.end_pose = waypoints[-1].transform
        self.passed = []
        self.pass_times = []
        self.entry_passes = None
        self.contacts = []
        self.waited = False
        self.entered = False
        self.last_report = -5.
        self.begin = None

    def arrival_due(self, now):
        spawned = len(self.spawn_times)
        return (self.first is not None and spawned < self.count and
                (spawned == 0 or now - self.spawn_times[-1] >= self.intervals[spawned-1]))

    def spawn_car(self, snap):
        spawn = self.car_path[0][0].transform
        for vehicle in self.active_cars.values():
            current = snap.find(vehicle.actor.id)
            if current and current.get_transform().location.distance(spawn.location) < 12.:
                return None
        spawn.location += carla.Location(z=.3)
        library = self.world.get_blueprint_library()
        car = self.world.try_spawn_actor(library.find('vehicle.tesla.model3'), spawn)
        if car is None:
            return None
        resources = self.cleanup.enter_context(ExitStack())
        resources.callback(car.destroy)
        index = len(self.cars)
        sensor = self.world.spawn_actor(library.find('sensor.other.collision'), carla.Transform(), attach_to=car)
        resources.callback(sensor.destroy)
        sensor.listen(lambda event: self.contacts.append(f'NPC {index+1} hit {event.other_actor.type_id}'))
        resources.callback(sensor.stop)
        planner = LocalPlanner(car, opt_dict={'target_speed': 21.6}, map_inst=self.road)
        planner.set_global_plan(self.car_path, stop_waypoint_creation=True)
        self.active_cars[index] = CrossingCar(car, planner, resources)
        self.cars.append(car)
        # Enter the scene already moving. Steering and braking own every later tick.
        car.set_target_velocity(spawn.get_forward_vector() * 6.)
        return car

    def check_contacts(self):
        if self.contacts:
            raise RuntimeError(f'Cross-traffic contact: {self.contacts}')

    def advance_cars(self, snap, now, spawned=None):
        self.check_contacts()
        blockers = list(self.world.get_actors().filter("vehicle.*"))
        for index, vehicle in list(self.active_cars.items()):
            car = vehicle.actor
            actor = snap.find(car.id)
            if car is spawned or actor is None:
                continue
            pose = actor.get_transform()
            forward, right = pose.get_forward_vector(), pose.get_right_vector()
            speed = actor.get_velocity().length()
            loc = pose.location
            lane = min(self.car_path, key=lambda row: row[0].transform.location.distance(loc))[0]
            lane_pose = lane.transform
            lateral = abs((loc-lane_pose.location).dot(lane_pose.get_right_vector()))
            vehicle.max_lane_error = max(vehicle.max_lane_error, lateral)
            if lateral > lane.lane_width/2:
                raise RuntimeError(f'NPC {index+1} left its lane by center offset {lateral:.2f} m')
            # Count the passage only when the back of the NPC clears the exit.
            along = (loc-self.exit.transform.location).dot(self.exit.transform.get_forward_vector())
            if along > car.bounding_box.extent.x and index not in self.passed:
                self.passed.append(index)
                self.pass_times.append(now)
                print(f'{now:.1f}s  car {index+1} cleared exit reference', flush=True)

            remaining = (self.end_pose.location-loc).dot(self.end_pose.get_forward_vector())
            stopping = remaining <= 1.6
            target = min(6., sqrt(3.*max(0., remaining-1.)))
            for lead in blockers:
                if lead.id == car.id:
                    continue
                observed = snap.find(lead.id)
                if observed is None:
                    continue
                delta = observed.get_transform().location-loc
                if 0. < delta.dot(forward) and delta.length()<30. and approaching_overlap(car,lead):
                    stopping=True
                if delta.dot(forward) <= 0 or abs(delta.dot(right)) > car.bounding_box.extent.y+lead.bounding_box.extent.y:
                    continue
                gap = delta.dot(forward)-car.bounding_box.extent.x-lead.bounding_box.extent.x
                target = min(target, sqrt(3.*max(0., gap-3.)))
                closing = max(0.,speed-observed.get_velocity().dot(forward))
                stopping |= gap <= 3.1+.4*closing+closing**2/8.
            vehicle.planner.set_speed(target*3.6)
            control = vehicle.planner.run_step()
            if stopping:
                control.throttle, control.brake = 0., .65
            car.apply_control(control)
            # A parked ego can occupy the downstream waypoint after its demo ends.
            if stopping and speed < .35 and index in self.passed and (remaining <= 1.6 or along > 6.):
                print(f'NPC {index+1} stopped downstream, lane error max {vehicle.max_lane_error:.2f} m', flush=True)
                blockers = [lead for lead in blockers if lead.id != car.id]
                vehicle.resources.close()
                del self.active_cars[index]
                self.cleared_count += 1
        self.check_contacts()

    def observe(self, snap, ego, events):
        if self.begin is None:
            self.begin = snap.timestamp.elapsed_seconds
        now = snap.timestamp.elapsed_seconds - self.begin
        pose = ego.get_transform()
        yaw = (pose.rotation.yaw-self.start.transform.rotation.yaw+180) % 360-180
        speed = ego.get_velocity().length()
        gap = stop_line_gap(pose, ego.bounding_box, self.boundary)
        if self.contacts or (self.trial_timeout is not None and now > self.trial_timeout):
            raise RuntimeError(f'Trial stopped at {now:.1f}s, contacts={self.contacts}')
        if self.first is None and (yaw > 4. or (self.approach_trigger is not None and gap <= self.approach_trigger)):
            self.first = now
        spawned = None
        if self.arrival_due(now):
            spawned = self.spawn_car(snap)
            if spawned is not None:
                self.spawn_times.append(now)
                print(f'{now:.1f}s  approaching car {len(self.cars)}, ego yaw {yaw:.1f}, lane edge {gap:.1f} m', flush=True)
        self.ego = ego
        self.advance_cars(snap, now, spawned)
        if self.cars and len(self.passed) < len(self.cars) and yaw > 4 and gap > 0 and speed < .12:
            self.waited = True
        if gap <= 0 and not self.entered:
            self.entered = True
            self.entry_passes = len(self.passed)
            print(f'{now:.1f}s  ego entered lane, yaw {yaw:.1f}, passed {self.passed}', flush=True)
        if now-self.last_report >= 2:
            self.last_report = now
            print(f'{now:.1f}s yaw={yaw:.1f} gap={gap:.2f} speed={speed:.2f}', flush=True)
        return False

    def verify_traffic(self):
        self.check_contacts()
        if (not self.waited or not self.entered or
                self.cleared_count != self.count or len(self.passed) != self.count):
            raise RuntimeError(f'Incomplete traffic: yielded={self.waited}, entered={self.entered}, passed={len(self.passed)}, '
                               f'cleared={self.cleared_count}/{self.count}')

    def finish(self, events):
        pass


def run_site(client, world, road, signals, ego, fixture, *, count=None):
    from collision_avoidance_system.left_turn_signal import LeftTurnSignals
    from collision_avoidance_system.right_turn_depth import conflict_strips

    turns = LeftTurnSignals(road, {})
    turns.set_route([wp.transform.location for wp, _ in fixture[2]], signals.stops)
    strips = conflict_strips(road, turns.right_turn_at(0))
    with ExitStack() as cleanup:
        pose = fixture[0].transform
        pose.location += carla.Location(z=.3)
        ego.apply_control(carla.VehicleControl(brake=1.))
        ego.set_simulate_physics(False)
        try:
            ego.set_transform(pose)
            ego.set_target_velocity(carla.Vector3D())
            ego.set_target_angular_velocity(carla.Vector3D())
            world.wait_for_tick(8)
        finally:
            ego.set_simulate_physics(True)
        stream = TrafficStream(world, fixture, cleanup, strips[0].boundary, count=count)
        sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                   carla.Transform(), attach_to=ego)
        cleanup.callback(sensor.destroy)
        sensor.listen(lambda event: stream.contacts.append(event.other_actor.type_id))
        cleanup.callback(sensor.stop)
        drive(client, stream.goal.transform.location, False, stream)
        if not stream.entered or ego.get_location().distance(stream.goal.transform.location) > 5:
            raise RuntimeError('Right-turn arrival not verified')
        deadline = world.get_snapshot().timestamp.elapsed_seconds + 45.
        while stream.cleared_count < stream.count:
            snap = world.wait_for_tick(8)
            if snap.timestamp.elapsed_seconds > deadline:
                raise RuntimeError(f'Cross traffic did not clear: {stream.cleared_count}/{stream.count}')
            stream.observe(snap, ego, None)
        stream.verify_traffic()
        gaps = [round(b-a, 1) for a, b in zip(stream.spawn_times, stream.spawn_times[1:])]
        print(f'PASS: {stream.count} vehicles, spawn gaps {gaps} s, '
              f'{stream.entry_passes} passed before entry, ego and NPCs clear', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all-sites', action='store_true', help='Repeat at each unsigned merge')
    args = parser.parse_args()
    client = carla.Client('localhost', 2000)
    client.set_timeout(12)
    world = client.get_world()
    world.wait_for_tick(8)
    road = world.get_map()
    signals = JunctionSignals(world, road)
    sites = turn_fixtures(road, signals)
    if not sites:
        raise RuntimeError('No unsigned right-turn merge on this map')
    ego = next(car for car in world.get_actors().filter('vehicle.*') if car.attributes.get('role_name') == 'hero')
    rclpy.init()
    try:
        for fixture in sites if args.all_sites else sites[:1]:
            print('START approach', fixture[0].transform.location, flush=True)
            run_site(client, world, road, signals, ego, fixture)
    finally:
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
