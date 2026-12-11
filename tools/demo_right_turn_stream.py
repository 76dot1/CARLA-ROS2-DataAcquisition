"""Observe a late-arriving stream at an unsigned right turn, without recording."""
from contextlib import ExitStack

import carla
import rclpy
from agents.navigation.global_route_planner import GlobalRoutePlanner

from collision_avoidance_system.signal_timing import JunctionSignals
from collision_avoidance_system.longitudinal_control import stop_line_gap
from demo_sensor_yields import turn_fixture
from drive_to import drive


class TrafficStream:
    background = 0
    crossing = site = None

    def __init__(self, world, fixture, cleanup, boundary, count=3, interval=7.):
        self.count = count
        self.interval = interval
        self.world = world
        self.start, self.goal, self.route, self.cross_lane, self.exit = fixture
        self.boundary = boundary
        self.cleanup = cleanup
        self.first = None
        self.cars = []
        self.passed = []
        self.pass_times = []
        self.entry_passes = None
        self.contacts = []
        self.waited = False
        self.entered = False
        self.last_report = -5.
        self.begin = None

    def observe(self, snap, ego, events):
        if self.begin is None:
            self.begin = snap.timestamp.elapsed_seconds
        now = snap.timestamp.elapsed_seconds - self.begin
        pose = ego.get_transform()
        yaw = (pose.rotation.yaw-self.start.transform.rotation.yaw+180) % 360-180
        speed = ego.get_velocity().length()
        gap = stop_line_gap(pose, ego.bounding_box, self.boundary)
        if self.contacts or now > 180:
            raise RuntimeError(f'Trial stopped at {now:.1f}s, contacts={self.contacts}')
        if self.first is None and yaw > 4.:
            self.first = now
        spawned = None
        if self.first is not None and len(self.cars) < self.count and now >= self.first + self.interval*len(self.cars):
            spawn = self.cross_lane.previous(12)[0].transform
            spawn.location += carla.Location(z=.3)
            car = self.world.spawn_actor(self.world.get_blueprint_library().find('vehicle.tesla.model3'), spawn)
            self.cleanup.callback(car.destroy)
            self.cars.append(car)
            spawned = car
            car.set_target_velocity(self.cross_lane.transform.get_forward_vector()*6.)
            print(f'{now:.1f}s  approaching car {len(self.cars)}, ego yaw {yaw:.1f}, lane edge {gap:.1f} m', flush=True)
        heading = self.cross_lane.transform.get_forward_vector()
        for index, car in enumerate(self.cars):
            # A newly spawned actor can still report a zero transform until
            # CARLA publishes its first snapshot. Only score observed actors.
            actor = snap.find(car.id)
            if actor is None or car is spawned:
                continue
            distance = (actor.get_transform().location-self.exit.transform.location).dot(heading)
            if distance < 40:
                car.set_target_velocity(heading*6.)

            if distance >= 0 and index not in self.passed:
                self.passed.append(index)
                self.pass_times.append(now)
                print(f'{now:.1f}s  car {index+1} passed exit reference', flush=True)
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

    def finish(self, events):
        pass


def main():
    from collision_avoidance_system.left_turn_signal import LeftTurnSignals
    from collision_avoidance_system.right_turn_depth import conflict_strips

    client = carla.Client('localhost', 2000)
    client.set_timeout(8)
    world = client.get_world()
    road = world.get_map()
    signals = JunctionSignals(world, road)
    fixture = turn_fixture(road, GlobalRoutePlanner(road, 1.), signals)
    turns = LeftTurnSignals(road, {})
    turns.set_route([wp.transform.location for wp, _ in fixture[2]], signals.stops)
    strips = conflict_strips(road, turns.right_turn_at(0))
    boundary = strips[0].boundary
    ego = next(car for car in world.get_actors().filter('vehicle.*') if car.attributes.get('role_name') == 'hero')
    rclpy.init()
    try:
        with ExitStack() as cleanup:
            pose = fixture[0].transform
            pose.location += carla.Location(z=.3)
            ego.set_simulate_physics(False)
            try:
                ego.set_transform(pose)
                ego.set_target_velocity(carla.Vector3D())
                world.wait_for_tick(5)
            finally:
                ego.set_simulate_physics(True)
            stream = TrafficStream(world, fixture, cleanup, boundary)
            sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                       carla.Transform(), attach_to=ego)
            cleanup.callback(sensor.destroy)
            sensor.listen(lambda e: stream.contacts.append(e.other_actor.type_id))
            cleanup.callback(sensor.stop)
            drive(client, stream.goal.transform.location, False, stream)
            if (stream.contacts or not stream.entered or not stream.waited or stream.entry_passes != 3
                    or ego.get_location().distance(stream.goal.transform.location) > 5):
                raise RuntimeError(f'Incomplete demonstration, waited={stream.waited}, passed={stream.passed}')
            if any(abs(b-a-7.) > 1. for a, b in zip(stream.pass_times, stream.pass_times[1:])):
                raise RuntimeError(f'Unexpected vehicle spacing: {stream.pass_times}')
            print('PASS: yielded during turn, entered, arrived, no contacts', flush=True)
    finally:
        rclpy.shutdown()


if __name__ == '__main__':
    main()
