"""Live demonstration of unsigned right turns and sensor-guarded lane changes."""
import argparse
from contextlib import ExitStack
import random

import carla
import rclpy
from agents.navigation.global_route_planner import GlobalRoutePlanner
from agents.navigation.local_planner import RoadOption
from collision_avoidance_system.signal_timing import JunctionSignals
from directed_route import route_from_lane, trace_lanes
from drive_to import drive, lane_ahead


def turn_fixture(road, planner, signals):
    for approach in signals.approaches:
        if not approach.yield_only or approach.native:
            continue
        lane = approach.lanes_left_to_right[-1][0]
        junction = lane.next(1)[0].get_junction()
        if not junction:
            continue
        edges = junction.get_waypoints(carla.LaneType.Driving)
        for entry, end in edges:
            if entry.transform.location.distance(lane.transform.location) > 1:
                continue
            for cross, exit_lane in edges:
                if (exit_lane.transform.location.distance(end.transform.location) > 1
                        or cross.transform.get_forward_vector().dot(exit_lane.transform.get_forward_vector()) < .95):
                    continue
                start = lane.previous(7)[0]
                goal = end.next(18)[0]
                route = trace_lanes(planner, start, goal)
                if route and cross.previous(25):
                    return start, goal, route, cross, end
    raise RuntimeError('No unsigned right-turn merge on this map')


def merge_fixture(road, planner, side, occupied):
    left = side == 'left'
    adjacent = carla.Waypoint.get_left_lane if left else carla.Waypoint.get_right_lane
    permission = carla.LaneChange.Left if left else carla.LaneChange.Right
    action = RoadOption.CHANGELANELEFT if left else RoadOption.CHANGELANERIGHT
    for start in sorted(road.generate_waypoints(12), key=lambda p: (p.transform.location.x, p.transform.location.y)):
        path = lane_ahead(start, 145)
        if len(path) < 146 or not all(p.lane_change & permission for p in path[:120:6]):
            continue
        lane, goal = adjacent(start), adjacent(path[-1])
        if not lane or not goal or len(lane.previous(46)) != 1:
            continue
        behind = lane_ahead(lane.previous(46)[0], 42)
        heading = start.transform.get_forward_vector()
        if len(behind) < 43 or any(p.transform.get_forward_vector().dot(heading) < .9998 for p in behind[::3]):
            continue
        if any(p.transform.get_forward_vector().dot(heading) < .999 for p in path[::4]):
            continue
        if any(p.transform.location.distance(pos) < 9 for p in path[::3] for pos in occupied):
            continue
        route = route_from_lane(planner, start, goal)
        if any(a == action for _, a in route[:25]):
            return start, goal, route, lane, None
    raise RuntimeError(f'No suitable {side} merge on this map')


class Trial:
    background = 0
    crossing = site = None

    def __init__(self, fixture, side, rng):
        self.start, self.goal, self.route, self.lane, self.exit = fixture
        self.side = side
        self.speed = rng.uniform(3.0, 4.0) if self.exit else rng.uniform(13, 15)
        self.trigger = rng.uniform(.14, .19)
        self.burst = self.crossed = self.autopilot = False
        self.other = None
        self.contacts = []

    def observe(self, snap, ego, events):
        if self.contacts or snap.timestamp.elapsed_seconds-self.begin > 120:
            raise RuntimeError(f'Contact or timeout: {self.contacts}')
        p = ego.get_location()
        if self.other is None:
            return False
        heading = self.lane.transform.get_forward_vector()
        other_pos = self.other.get_location()
        lead = (other_pos-p).dot(heading)
        if self.exit:
            speed = self.speed
            if p.distance(self.exit.transform.location) < 3 and not self.crossed:
                if (other_pos-self.exit.transform.location).dot(heading) < 2:
                    raise RuntimeError('Entered merge before cross traffic cleared')
                self.crossed = True
        else:
            offset = (p-self.start.transform.location).dot(self.start.transform.get_right_vector())
            if self.side == 'left':
                offset = -offset
            self.burst |= offset > self.trigger
            speed = self.speed if self.burst else max(.5, ego.get_velocity().length())
            if offset > self.start.lane_width/2 and not self.crossed:
                if lead < 3:
                    raise RuntimeError('Crossed lane boundary before overtaking car cleared')
                self.crossed = True
        if lead > 35 and not self.exit and not self.autopilot:
            self.other.set_autopilot(True)
            self.autopilot = True
        elif not self.autopilot:
            self.other.set_target_velocity(heading*speed)
        return False

    def finish(self, events):
        pass


def run(client, world, ego, fixture, side, traffic, rng):
    trial = Trial(fixture, side, rng)
    with ExitStack() as cleanup:
        transform = trial.start.transform
        transform.location += carla.Location(z=.3)
        ego.set_simulate_physics(False)
        try:
            ego.set_transform(transform)
            ego.set_target_velocity(carla.Vector3D())
            world.wait_for_tick(5)
        finally:
            ego.set_simulate_physics(True)
        if traffic:
            distance = rng.uniform(10, 14) if trial.exit else rng.uniform(36, 42)
            place = trial.lane.previous(distance)[0].transform
            place.location += carla.Location(z=.3)
            trial.other = world.spawn_actor(world.get_blueprint_library().find('vehicle.tesla.model3'), place)
            cleanup.callback(trial.other.destroy)
            print(f'NPC {distance:.1f} m upstream, target {trial.speed*3.6:.1f} km/h', flush=True)
        sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                   carla.Transform(), attach_to=ego)
        cleanup.callback(sensor.destroy)
        sensor.listen(lambda e: trial.contacts.append(e.other_actor.type_id))
        cleanup.callback(sensor.stop)
        trial.begin = world.get_snapshot().timestamp.elapsed_seconds
        drive(client, trial.goal.transform.location, False, trial)
        if trial.contacts or ego.get_location().distance(trial.goal.transform.location) > 5:
            raise RuntimeError(f'Did not arrive cleanly: {trial.contacts}')
        if traffic and not trial.crossed:
            raise RuntimeError('Did not observe crossing')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=None)
    parser.add_argument('--cases', nargs='+', choices=['turn','left','right'], default=['turn','left','right'])
    parser.add_argument('--count', type=int, default=5)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    client = carla.Client('localhost', 2000)
    client.set_timeout(8)
    world = client.get_world()
    road = world.get_map()
    planner = GlobalRoutePlanner(road, 1)
    vehicles = world.get_actors().filter('vehicle.*')
    ego = next(a for a in vehicles if a.attributes.get('role_name') == 'hero')
    rclpy.init()
    try:
        for side in args.cases:
            fixture = (turn_fixture(road, planner, JunctionSignals(world, road)) if side == 'turn'
                       else merge_fixture(road, planner, side, [a.get_location() for a in vehicles if a.id != ego.id]))
            for i in range(args.count):
                print(f'START {side} {i+1}/{args.count}', flush=True)
                run(client, world, ego, fixture, side, side != 'turn' or i % 2 == 1, rng)
                print(f'PASS {side} {i+1}/{args.count}', flush=True)
    finally:
        rclpy.shutdown()


if __name__ == '__main__':
    main()
