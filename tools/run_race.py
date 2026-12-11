#!/usr/bin/env python3
"""Run a single Town01 acceptance route using the RViz goal interface."""

import argparse
import json
from pathlib import Path
from dataclasses import dataclass
import math
import time

import carla
from agents.navigation.global_route_planner import GlobalRoutePlanner
from agents.navigation.local_planner import RoadOption
from geometry_msgs.msg import PoseStamped
from rcl_interfaces.msg import Log
import rclpy


RED = carla.TrafficLightState.Red
GREEN = carla.TrafficLightState.Green
TURNS = {RoadOption.LEFT: 'left', RoadOption.RIGHT: 'right'}


@dataclass
class Course:
    route: list
    turns: dict
    signal: carla.TrafficLight
    stop_index: int
    stop_waypoint: carla.Waypoint
    crossing_index: int


def yaw_change(end, start):
    return (end - start + 180) % 360 - 180


def turn_sections(route):
    turns = {}
    for index, (_, option) in enumerate(route):
        if option not in TURNS:
            continue
        name = TURNS[option]
        if name not in turns:
            turns[name] = [max(0, index - 1), index]
        elif index == turns[name][1] + 1:
            turns[name][1] = index
    return turns


def select_course(road_map, origin, lights):
    planner = GlobalRoutePlanner(road_map, 2.0)
    signal_lanes = {}
    for signal in lights:
        for stop in signal.get_stop_waypoints():
            signal_lanes.setdefault((stop.road_id, stop.lane_id), []).append((signal, stop))
    destinations = sorted(
        (point.location for point in road_map.get_spawn_points() if point.location.distance(origin) > 55),
        key=lambda point: point.distance(origin),
    )
    best = None
    for destination in destinations:
        route = planner.trace_route(origin, destination)
        turns = turn_sections(route)
        if set(turns) != {'left', 'right'}:
            continue
        for stop_index in range(9, len(route) - 27):
            waypoint = route[stop_index][0]
            for signal, stop in signal_lanes.get((waypoint.road_id, waypoint.lane_id), ()):
                if waypoint.transform.location.distance(stop.transform.location) > 2.5:
                    continue
                after_turns = max(section[1] for section in turns.values())
                for crossing in range(max(stop_index + 18, after_turns + 14), len(route) - 9):
                    road = route[crossing - 12:crossing + 4]
                    approach = road[0][0].transform.rotation.yaw
                    if not all(not wp.is_junction and abs(yaw_change(wp.transform.rotation.yaw, approach)) < 12
                               for wp, _ in road):
                        continue
                    course = Course(route, turns, signal, stop_index, stop, crossing)
                    if best is None or len(course.route) < len(best.route):
                        best = course
                    break
        if best is not None and len(best.route) < 100:
            break
    if best is None:
        raise RuntimeError('No route combines both turns, a traffic light and a straight crossing.')
    return best


def publish_goal(node, goal):
    publisher = node.create_publisher(PoseStamped, '/goal_pose', 10)
    deadline = time.monotonic() + 10
    while publisher.get_subscription_count() == 0:
        if time.monotonic() >= deadline:
            raise RuntimeError('Navigation is not subscribed to /goal_pose.')
        rclpy.spin_once(node, timeout_sec=0.1)
    msg = PoseStamped()
    msg.header.frame_id = 'map'
    msg.header.stamp = node.get_clock().now().to_msg()
    msg.pose.position.x = goal.location.x
    msg.pose.position.y = -goal.location.y
    msg.pose.position.z = goal.location.z
    yaw = math.radians(-goal.rotation.yaw)
    msg.pose.orientation.z = math.sin(yaw / 2)
    msg.pose.orientation.w = math.cos(yaw / 2)
    publisher.publish(msg)


def spawn_crossing(world, waypoint):
    transform = waypoint.transform
    right = transform.get_right_vector()
    center = transform.location
    offset = waypoint.lane_width / 2 + 0.75
    origin = carla.Location(center.x + right.x * offset, center.y + right.y * offset, center.z + 0.55)
    blueprint = world.get_blueprint_library().filter('walker.pedestrian.*')[0]
    if blueprint.has_attribute('is_invincible'):
        blueprint.set_attribute('is_invincible', 'false')
    walker = world.try_spawn_actor(blueprint, carla.Transform(origin))
    if walker is None:
        raise RuntimeError('Could not spawn the pedestrian beside the road.')
    walker.apply_control(carla.WalkerControl(direction=carla.Vector3D(-right.x, -right.y, 0), speed=2.2))
    return walker, center, right


def run_course(world, ego, course, node, timeout):
    route = course.route
    locations = [wp.transform.location for wp, _ in route]
    light = course.signal
    light.set_state(RED)
    collisions = []
    aeb_messages = []
    node.create_subscription(Log, '/rosout', lambda msg: aeb_messages.append(msg.msg)
                             if msg.msg == 'AEB: BRAKE' else None, 10)
    sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                               carla.Transform(), attach_to=ego)
    sensor.listen(lambda event: collisions.append(event.other_actor.id))
    walker = None
    result = {}
    try:
        publish_goal(node, route[-1][0].transform)
        ego.set_simulate_physics(True)
        print(f'Goal sent. {len(route)} route points; signal {light.id}.', flush=True)
        position_index = 0
        red_hold = 0.0
        approached_signal = False
        green_position = None
        crossing_spawned = False
        last_reported = -20
        signal_pose = course.stop_waypoint.transform
        signal_forward = signal_pose.get_forward_vector()
        walker_in_lane = False
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            snapshot = world.wait_for_tick(10)
            rclpy.spin_once(node, timeout_sec=0)
            position = ego.get_location()
            speed = ego.get_velocity().length() * 3.6
            yaw = ego.get_transform().rotation.yaw
            position_index = min(range(position_index, min(len(route), position_index + 14)),
                                 key=lambda i: locations[i].distance(position))
            if position_index >= last_reported + 20:
                last_reported = position_index
                print(f'Progress {position_index}/{len(route) - 1}, speed {speed:.1f} km/h', flush=True)
            for name, (start, end) in course.turns.items():
                if name not in result and end + 2 <= position_index <= end + 11:
                    entry = route[start][0].transform.rotation.yaw
                    angle = yaw_change(yaw, entry)
                    if 50 < angle * (-1 if name == 'left' else 1) < 130:
                        result[name] = f'{angle:.1f} degrees'
                        print(f'{name}: {result[name]}', flush=True)

            if green_position is None and position_index <= course.stop_index + 1:
                distance = signal_pose.location - position
                to_stop_line = distance.x * signal_forward.x + distance.y * signal_forward.y
                near_line = distance.length() <= 37 and to_stop_line >= 0
                approached_signal |= near_line and speed > 3
                if approached_signal and near_line and speed < 0.5 and to_stop_line >= 2.0:
                    red_hold += snapshot.timestamp.delta_seconds
                else:
                    red_hold = 0.0
                if red_hold >= 1.5:
                    green_position = position
                    light.set_state(GREEN)
                    print(f'red: held {red_hold:.1f} simulation seconds, '
                          f'{to_stop_line:.1f} m before stop line; set green', flush=True)
            if green_position is not None and 'signal' not in result and speed > 3 and position.distance(green_position) >= 4:
                result['signal'] = f'red hold {red_hold:.1f} s, green advance {position.distance(green_position):.1f} m'
                print(f'signal: {result["signal"]}', flush=True)

            trigger_distance = min(28.0, max(14.0, 10.0 + speed * 0.36))
            if (not crossing_spawned and course.crossing_index - 15 <= position_index < course.crossing_index
                    and speed > 6 and position.distance(locations[course.crossing_index]) <= trigger_distance):
                aeb_messages.clear()
                walker, center, right = spawn_crossing(world, route[course.crossing_index][0])
                crossing_spawned = True
                print(f'pedestrian: entered scenario at {speed:.1f} km/h', flush=True)
            if walker is not None:
                actor = snapshot.find(walker.id)
                if actor is not None:
                    pos = actor.get_transform().location
                    lateral = (pos.x - center.x) * right.x + (pos.y - center.y) * right.y
                    if not walker_in_lane and abs(lateral) < 0.5:
                        walker.apply_control(carla.WalkerControl(speed=0.0))
                        walker_in_lane = True
                if walker.id in collisions:
                    raise RuntimeError('The ego collided with the pedestrian.')
                if walker_in_lane and aeb_messages and speed < 0.5 and 2.2 < position.distance(center) < 18.0:
                    result['pedestrian'] = f'stopped {position.distance(center):.1f} m from crossing, no contact'
                    print(f'pedestrian: {result["pedestrian"]}', flush=True)
                    walker.destroy()
                    walker = None
            if position_index >= len(route) - 4 and position.distance(locations[-1]) < 5.0:
                result['finish'] = f'{position.distance(locations[-1]):.1f} m remaining'
                break
        print(f'End state: route point {position_index}/{len(route) - 1}, '
              f'speed {ego.get_velocity().length() * 3.6:.1f} km/h', flush=True)
        return result
    finally:
        if walker is not None:
            walker.destroy()
        sensor.stop()
        sensor.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan-only', action='store_true')
    parser.add_argument('--reset-start', action='store_true', help='place the ego at the lab start before the race')
    parser.add_argument('--timeout', type=float, default=180.0)
    args = parser.parse_args()
    client = carla.Client('127.0.0.1', 2000)
    client.set_timeout(12)
    world = client.get_world()
    world.wait_for_tick(12)
    ego = next((actor for actor in world.get_actors().filter('vehicle.*')
                if actor.attributes.get('role_name') == 'hero'), None)
    if ego is None:
        raise SystemExit('Wait until All objects spawned.')
    road_map = world.get_map()
    if not road_map.name.endswith('Town01'):
        raise SystemExit('This course uses Town01.')
    if args.reset_start:
        if args.plan_only:
            raise SystemExit('--reset-start requires a race run.')
        config_path = Path(__file__).resolve().parents[1] / 'car_definition_file_lab.json'
        config = json.loads(config_path.read_text())
        start = next(obj['spawn_point'] for obj in config['objects'] if obj['id'] == 'hero')
        ego.set_simulate_physics(False)
        ego.set_transform(carla.Transform(
            carla.Location(start['x'], -start['y'], start['z']),
            carla.Rotation(roll=start['roll'], pitch=-start['pitch'], yaw=-start['yaw']),
        ))
        world.wait_for_tick(12)
    lights = list(world.get_actors().filter('traffic.traffic_light'))
    course = select_course(road_map, ego.get_location(), lights)
    print(f'Course: {len(course.route)} points, turns={course.turns}, signal={course.signal.id}, '
          f'stop={course.stop_index}, crossing={course.crossing_index}', flush=True)
    if args.plan_only:
        return
    original_lights = [(light, light.get_state(), light.is_frozen()) for light in lights]
    rclpy.init()
    node = rclpy.create_node('town01_race')
    try:
        for light in lights:
            light.freeze(True)
            light.set_state(GREEN)
        result = run_course(world, ego, course, node, args.timeout)
    finally:
        ego.set_simulate_physics(True)
        for light, state, frozen in original_lights:
            light.set_state(state)
            light.freeze(frozen)
        node.destroy_node()
        rclpy.shutdown()
    required = {'left', 'right', 'signal', 'pedestrian', 'finish'}
    print(f'Result: {result}', flush=True)
    if required - result.keys():
        raise SystemExit(f'Incomplete: {", ".join(sorted(required - result.keys()))}')


if __name__ == '__main__':
    main()
