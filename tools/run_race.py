#!/usr/bin/env python3
"""Run a single acceptance route using the RViz goal interface."""

import argparse
from collections import deque
from itertools import groupby
from dataclasses import dataclass
import math
import time

import carla
from agents.navigation.global_route_planner import GlobalRoutePlanner
from agents.navigation.local_planner import RoadOption
from geometry_msgs.msg import PoseStamped
from rcl_interfaces.msg import Log
import rclpy

from collision_avoidance_system.longitudinal_control import intersection_stop_pose, painted_lines, stop_line_gap


RED = carla.TrafficLightState.Red
GREEN = carla.TrafficLightState.Green
TURNS = {RoadOption.LEFT: 'left', RoadOption.RIGHT: 'right'}


@dataclass
class Course:
    route: list
    turns: list
    signal: carla.TrafficLight
    stop_index: int
    stop_waypoint: carla.Waypoint
    crossing_index: int


def yaw_change(end, start):
    return (end - start + 180) % 360 - 180


def turn_sections(route):
    turns = []
    for option, group in groupby(enumerate(route), key=lambda row: row[1][1]):
        if option in TURNS:
            indices = [index for index, _ in group]
            turns.append((TURNS[option], max(0, indices[0] - 1), indices[-1]))
    return turns


from turn_entry import valid_entry


def turn_lanes_match(route):
    previous = None
    for index, (wp, _) in enumerate(route):
        if wp.is_junction:
            if previous is None and index:
                previous = route[index - 1][0]
            continue
        if previous is None:
            continue
        angle = yaw_change(wp.transform.rotation.yaw, previous.transform.rotation.yaw)
        if not valid_entry(previous, angle):
            return False
        if abs(angle) > 45:
            for lane in (previous, wp):
                outer = lane.get_right_lane() if angle > 0 else lane.get_left_lane()
                if outer and outer.lane_type == carla.LaneType.Driving and outer.lane_id * lane.lane_id > 0:
                    return False
        previous = None
    return True


def select_course(road_map, origin, lights):
    planner = GlobalRoutePlanner(road_map, 2.0)
    from collision_avoidance_system.lane_geometry import LaneIndex
    signal_lanes = LaneIndex()
    for signal in lights:
        for stop in signal.get_stop_waypoints():
            signal_lanes.add(stop, (signal, stop))
    destinations = sorted(
        (point.location for point in road_map.get_spawn_points() if point.location.distance(origin) > 55),
        key=lambda point: point.distance(origin),
    )
    best = None
    for destination in destinations:
        route = planner.trace_route(origin, destination)
        turns = turn_sections(route)
        if {name for name, _, _ in turns} != {'left', 'right'}:
            continue
        for stop_index in range(9, len(route) - 27):
            waypoint = route[stop_index][0]
            for signal, stop in signal_lanes.matches(waypoint, 2.5):
                if waypoint.transform.location.distance(stop.transform.location) > 2.5:
                    continue
                after_turns = max((end for _, _, end in turns), default=0)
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
        raise RuntimeError('No route meets the lane, signal and crossing requirements.')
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
    road_map = world.get_map()
    far_edge = -waypoint.lane_width / 2
    for sample in range(1, 49):
        lateral = -sample * 0.25
        position = center + right * lateral
        if road_map.get_waypoint(position, project_to_road=False, lane_type=carla.LaneType.Driving):
            far_edge = lateral
        elif lateral < far_edge - 1.0:
            break

    walker.apply_control(carla.WalkerControl(direction=carla.Vector3D(-right.x, -right.y, 0), speed=1.5))
    return walker, center, right, far_edge - 1.0


def run_course(world, ego, course, node, timeout, exact_path=False):
    route = course.route
    locations = [wp.transform.location for wp, _ in route]
    light = course.signal
    collisions = []
    aeb_messages = []
    braking_modes = set()

    def record_braking(msg):
        if msg.msg == 'RED LIGHT: STOP':
            braking_modes.add('red')
        elif msg.msg == 'GREEN LIGHT: GO':
            braking_modes.discard('red')
        elif msg.msg == 'AEB: BRAKE':
            braking_modes.add('emergency')
            aeb_messages.append(msg.msg)
        elif msg.msg == 'AEB: CLEAR':
            braking_modes.discard('emergency')

    node.create_subscription(Log, '/rosout', record_braking, 10)
    sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                               carla.Transform(), attach_to=ego)
    sensor.listen(lambda event: collisions.append(event.other_actor.id))
    from indicators import Indicators, turn_indicators
    lamps = Indicators(ego, node)
    planned_lamps = turn_indicators(route)
    walker = None
    result = {}
    try:
        if exact_path:
            from route_messages import publish_path
            from nav_msgs.msg import Path as RoutePath
            from rclpy.qos import QoSProfile, DurabilityPolicy
            pub = node.create_publisher(RoutePath, '/carla/hero/waypoints',
                                        QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
            publish_path(pub, locations)
        else:
            publish_goal(node, route[-1][0].transform)
        ego.set_simulate_physics(True)
        print(f'Goal sent. {len(route)} route points; signal {light.id}.', flush=True)
        position_index = 0
        red_hold_started = None
        red_hold = 0.0
        approached_signal = False
        green_position = None
        signal_samples = set()
        crossing_spawned = False
        last_reported = -20
        road_map = world.get_map()
        signal_pose = intersection_stop_pose(course.stop_waypoint, road_map, painted_lines(road_map))
        speed_history = {start: deque() for _, start, _ in course.turns}
        confirmed_lamps = set()
        completed_turns = set()
        peak_deceleration = dict.fromkeys(speed_history, 0.0)
        exit_samples = set()
        pedestrian_stop = None
        pedestrian_crossed = False
        deadline = time.monotonic() + timeout
        approach_lane = None
        previous_lane = None
        while time.monotonic() < deadline:
            snapshot = world.wait_for_tick(10)
            rclpy.spin_once(node, timeout_sec=0)
            vehicle = snapshot.find(ego.id)
            pose = vehicle.get_transform()
            position = pose.location
            speed = vehicle.get_velocity().length() * 3.6
            if exact_path:
                lane = road_map.get_waypoint(position)
                if lane.is_junction and previous_lane and not previous_lane.is_junction:
                    approach_lane = previous_lane
                if not lane.is_junction and approach_lane:
                    angle = yaw_change(lane.transform.rotation.yaw, approach_lane.transform.rotation.yaw)
                    if not valid_entry(approach_lane, angle):
                        raise RuntimeError(f'Incorrect approach lane at {approach_lane.transform.location}.')
                    if abs(angle) > 45:
                        print(f'Observed turn {angle:.1f} degrees at {lane.transform.location}', flush=True)
                    if angle > 45:
                        for edge in (approach_lane, lane):
                            right = edge.get_right_lane()
                            if right and right.lane_type == carla.LaneType.Driving and right.lane_id * edge.lane_id > 0:
                                raise RuntimeError(f'Right turn crossed an inner lane at {edge.transform.location}.')
                    approach_lane = None
                previous_lane = lane
            if green_position is None and position.distance(signal_pose.location) < 65:
                right = signal_pose.get_right_vector()
                base = signal_pose.location + carla.Location(z=0.08)
                half = course.stop_waypoint.lane_width * 0.47
                world.debug.draw_line(base - right * half, base + right * half,
                                      thickness=0.12, color=carla.Color(255, 255, 255), life_time=0.18)
            yaw = pose.rotation.yaw
            position_index = min(range(position_index, min(len(route), position_index + 14)),
                                 key=lambda i: locations[i].distance(position))
            lamps.set(planned_lamps[position_index])
            if position_index >= last_reported + 20:
                last_reported = position_index
                print(f'Progress {position_index}/{len(route) - 1}, speed {speed:.1f} km/h', flush=True)
            for name, start, end in course.turns:
                if start <= position_index <= end and start not in confirmed_lamps:
                    bit = lamps.left if name == 'left' else lamps.right
                    if int(ego.get_light_state()) & lamps.mask == bit:
                        confirmed_lamps.add(start)
                        print(f'{name} indicator confirmed in turn at route point {position_index}', flush=True)
                for metres in (0, 10, 20):
                    if position_index >= end and (start, metres) not in exit_samples:
                        exit_distance = locations[end].distance(position)
                        if exit_distance >= metres:
                            print(f'{name} exit +{exit_distance:.1f} m: {speed:.1f} km/h', flush=True)
                            exit_samples.add((start, metres))
                history = speed_history[start]
                if braking_modes:
                    history.clear()
                elif max(0, start - 22) <= position_index <= end:
                    now = snapshot.timestamp.elapsed_seconds
                    history.append((now, speed / 3.6))
                    while len(history) > 2 and now - history[1][0] >= 0.6:
                        history.popleft()
                    elapsed = now - history[0][0]
                    if elapsed >= 0.6:
                        deceleration = (history[0][1] - history[-1][1]) / elapsed
                        peak_deceleration[start] = max(peak_deceleration[start], deceleration)
                if start not in completed_turns and end + 2 <= position_index <= end + 11:
                    entry = route[start][0].transform.rotation.yaw
                    angle = yaw_change(yaw, entry)
                    if 50 < angle * (-1 if name == 'left' else 1) < 130:
                        completed_turns.add(start)
                        result[name] = (f'{angle:.1f} degrees, '
                                        f'peak 0.6 s approach deceleration {peak_deceleration[start]:.2f} m/s²')
                        print(f'{name}: {result[name]}', flush=True)

            if green_position is None and position_index <= course.stop_index + 8:
                distance = signal_pose.location - position
                to_stop_line = stop_line_gap(pose, ego.bounding_box, signal_pose)
                if 0 <= to_stop_line <= 55 and distance.length() < 60:
                    band = int(to_stop_line // 10)
                    if band not in signal_samples:
                        signal_samples.add(band)
                        print(f'Red approach {to_stop_line:.1f} m, {speed:.1f} km/h', flush=True)
                near_line = distance.length() <= 37 and to_stop_line >= 0
                approached_signal |= near_line and speed > 3
                if (light.get_state() == RED and approached_signal and near_line
                        and speed < 0.5 and 0.25 <= to_stop_line <= 2.0):
                    if red_hold_started is None:
                        red_hold_started = snapshot.timestamp.elapsed_seconds
                        print(f'Front bumper stopped {to_stop_line:.2f} m before the stop line.', flush=True)
                    red_stop_gap = to_stop_line
                if red_hold_started is not None and light.get_state() == GREEN:
                    red_hold = snapshot.timestamp.elapsed_seconds - red_hold_started
                    green_position = position
            if (green_position is not None and 'signal' not in result and light.get_state() == GREEN
                    and speed > 3 and position.distance(green_position) >= 4):
                result['signal'] = (f'front bumper {red_stop_gap:.2f} m before line, '
                                    f'red hold {red_hold:.1f} simulated s, green advance {position.distance(green_position):.1f} m')
                print(f'signal: {result["signal"]}', flush=True)
            trigger_distance = min(30.0, max(16.0, 11.0 + speed * 0.42))
            if (not crossing_spawned and course.crossing_index - 15 <= position_index < course.crossing_index
                    and speed > 6 and position.distance(locations[course.crossing_index]) <= trigger_distance):
                aeb_messages.clear()
                walker, center, right, far_side = spawn_crossing(world, route[course.crossing_index][0])
                crossing_spawned = True
                print(f'pedestrian: entered scenario at {speed:.1f} km/h', flush=True)
            if walker is not None:
                actor = snapshot.find(walker.id)
                if actor is not None:
                    pos = actor.get_transform().location
                    lateral = (pos.x - center.x) * right.x + (pos.y - center.y) * right.y
                    if not pedestrian_crossed and lateral <= far_side:
                        walker.apply_control(carla.WalkerControl(speed=0.0))
                        pedestrian_crossed = True
                        print('Pedestrian reached the far side and remains visible.', flush=True)
                if walker.id in collisions:
                    raise RuntimeError('The ego collided with the pedestrian.')
                if pedestrian_stop is None and aeb_messages and speed < 0.5 and 2.2 < position.distance(center) < 18.0:
                    pedestrian_stop = position.distance(center)
                    print(f'Car stopped {pedestrian_stop:.1f} m before the crossing.', flush=True)
                if pedestrian_stop is not None and pedestrian_crossed and 'pedestrian' not in result:
                    result['pedestrian'] = f'stopped {pedestrian_stop:.1f} m away; pedestrian crossed fully, no contact'
            if position_index >= len(route) - 4 and position.distance(locations[-1]) < 5.0 and (walker is None or pedestrian_crossed):
                result['finish'] = f'{position.distance(locations[-1]):.1f} m remaining'
                break
        print(f'End state: route point {position_index}/{len(route) - 1}, '
              f'speed {ego.get_velocity().length() * 3.6:.1f} km/h', flush=True)
        return result
    finally:
        lamps.set('off')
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
    if args.reset_start:
        if args.plan_only:
            raise SystemExit('--reset-start requires a race run.')
        starts = road_map.get_spawn_points()
        occupied = [a.get_location() for a in world.get_actors().filter('vehicle.*') if a.id != ego.id]
        start = min((tf for tf in starts if all(tf.location.distance(p) > 8 for p in occupied)),
                    key=lambda tf: tf.location.distance(ego.get_location()), default=None)
        if start is None:
            raise RuntimeError('No free driving spawn point')
        ego.set_simulate_physics(False)
        ego.set_transform(start)
        ego.set_simulate_physics(True)
        world.wait_for_tick(12)
    lights = list(world.get_actors().filter('traffic.traffic_light'))
    course = select_course(road_map, ego.get_location(), lights)
    print(f'Course: {len(course.route)} points, turns={course.turns}, signal={course.signal.id}, '
          f'stop={course.stop_index}, crossing={course.crossing_index}', flush=True)
    if args.plan_only:
        return
    rclpy.init()
    node = rclpy.create_node('town01_race')
    try:
        result = run_course(world, ego, course, node, args.timeout)
    finally:
        ego.set_simulate_physics(True)
        node.destroy_node()
        rclpy.shutdown()
    required = {'left', 'right', 'signal', 'pedestrian', 'finish'}
    print(f'Result: {result}', flush=True)
    if required - result.keys():
        raise SystemExit(f'Incomplete: {", ".join(sorted(required - result.keys()))}')


if __name__ == '__main__':
    main()
