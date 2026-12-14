"""Follow a CARLA world-coordinate destination on the currently loaded map."""
import argparse
import math
import time
from geometry_msgs.msg import PointStamped
from contextlib import ExitStack

import carla
import rclpy
from agents.navigation.global_route_planner import GlobalRoutePlanner
from agents.navigation.local_planner import RoadOption
from nav_msgs.msg import Path
from sensor_msgs.msg import Image
from std_msgs.msg import Bool
from rclpy.qos import DurabilityPolicy, QoSProfile

from directed_route import LaneSamples, aligned, continue_course, faces_bearing, follows, lane_at_pose, merge_point_count
from collision_avoidance_system.lane_geometry import along_distance, coincides
from indicators import Indicators, turn_indicators
from lane_cameras import LaneCameras
from merge_monitor import GapObservation, lateral_offset, return_path
from route_messages import publish_path
from turn_entry import adjacent_driving


def lane_ahead(w, length):
    points = [w]
    while len(points) <= length:
        following = points[-1].next(1)
        if len(following) != 1 or following[0].is_junction:
            break
        points.append(following[0])
    return points


def control_points(route):
    """Give the steering controller only the continuous, gap-checked part."""
    points = []
    for wp, action in route:
        if action in (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT):
            points.extend(p.transform.location for p in lane_ahead(wp, 65))
            break
        points.append(wp.transform.location)
    return points


def rejoin_route(wp, route):
    """Join the selected itinerary at a forward sample on the same lane."""
    for i, (sample, _) in enumerate(route):
        if coincides(wp.transform, sample.transform) and follows(wp, sample, 1.6):
            return [(wp, RoadOption.LANEFOLLOW)] + route[i:]
    return []


def continuation(source, planner, goal, through_bearing=None):
    """Follow an available connector if the approach has run out of merge space."""
    entry = source[-1]
    choices = []
    for first in entry.next(1):
        points = [first]
        for _ in range(150):
            if not points[-1].is_junction:
                break
            following = points[-1].next(1)
            if len(following) != 1:
                break
            points.append(following[0])
        end = points[-1]
        if end.is_junction:
            continue
        angle = (end.transform.rotation.yaw-entry.transform.rotation.yaw+180)%360-180
        if through_bearing is not None and (
                abs(angle) > 25 or not all(faces_bearing(wp, through_bearing) for wp in points)):
            continue
        if abs(angle) > 35 and adjacent_driving(entry, 'left' if angle < 0 else 'right'):
            continue
        tail = continue_course(planner, end, goal, through_bearing)
        if tail:
            path = [entry] + points + [wp for wp, _ in tail[1:]]
            cost = sum(a.transform.location.distance(b.transform.location) for a, b in zip(path, path[1:]))
            choices.append((cost, points, tail))
    if choices:
        _, connector, tail = min(choices, key=lambda item: item[0])
        return connector, tail
    return None


def alongside_merge_tail(route, marker, current):
    """Did the ego follow the source lane past a change at a road boundary?"""
    _, change = route[marker]
    if current.is_junction or marker + 1 >= len(route) or route[marker + 1][1] != change:
        return False
    neighbor = current.get_left_lane() if change == RoadOption.CHANGELANELEFT else current.get_right_lane()
    if (not neighbor or neighbor.lane_type != carla.LaneType.Driving
            or neighbor.lane_id * current.lane_id <= 0):
        return False
    for j in range(marker + 1, len(route)):
        sample, action = route[j]
        if sample.is_junction or (j > marker + 1 and action in (
                RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT)):
            break
        if coincides(neighbor.transform, sample.transform):
            return True
    return False


def maneuver(route, current):
    distance = 0
    for i, (w, option) in enumerate(route):
        if i:
            distance += w.transform.location.distance(route[i-1][0].transform.location)
        if distance > 65:
            break
        if option in (RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT):
            if (along_distance(current, w, 65) is None
                    and not alongside_merge_tail(route, i, current)):
                break
        if option in (RoadOption.LEFT, RoadOption.CHANGELANELEFT):
            return 'left', option, distance
        if option in (RoadOption.RIGHT, RoadOption.CHANGELANERIGHT):
            return 'right', option, distance
        if w.is_junction:
            break
    return 'off', None, distance


def obstacle_merge(source, direction, count, cameras, snap, forward_gap, events):
    permission = carla.LaneChange.Left if direction == 'left' else carla.LaneChange.Right
    if len(source) < count or not all(p.lane_change & permission and adjacent_driving(p, direction)
                                      for p in source[:count]):
        return None
    lanes = [p.get_left_lane() if direction == 'left' else p.get_right_lane() for p in source[:count]]
    events.request_merge_traffic(lanes[0], detour=True)
    if cameras.blocked(direction, lanes[0], snap.timestamp.elapsed_seconds, forward_gap):
        events.report_camera_yield(lanes[0], cameras)
        return None
    points = []
    for i, (a,b) in enumerate(zip(source,lanes)):
        t = i/(len(lanes)-1)
        blend = t**3*(10-15*t+6*t*t)
        points.append(a.transform.location+(b.transform.location-a.transform.location)*blend)
    return lanes, points


def drive(client, goal=None, random_events=True, course=None):
    if goal is None and course is None:
        from demo_sensor_course import drive_rviz
        return drive_rviz(client,events=random_events)
    world = client.get_world()
    world.wait_for_tick(10)
    road = world.get_map()
    planner = GlobalRoutePlanner(road, 1)
    ego = next(camera.parent for camera in world.get_actors().filter('sensor.camera.rgb')
               if camera.attributes.get('role_name') == 'rgb_front' and camera.parent
               and camera.parent.attributes.get('role_name') == 'hero')
    node = rclpy.create_node('destination_driver')
    lamps = Indicators(ego, node)
    pub = node.create_publisher(Path, '/carla/hero/waypoints',
                                QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
    yield_pub = node.create_publisher(Bool, '/carla/hero/yield_for_merge', 1)
    obstacle = None
    def on_obstacle(msg):
        nonlocal obstacle
        obstacle = (time.monotonic(), carla.Location(msg.point.x, -msg.point.y, 0))
    node.create_subscription(PointStamped, '/destination_driver/obstacle', on_obstacle, 1)
    passing = None
    camera_merge = False
    next_side_check = 0.0
    cameras = LaneCameras(world, ego)
    returning = False
    gap_observation = GapObservation()
    target = None
    source = []
    direction = 'off'
    from signal_view import SignalView
    display = SignalView(world) if any(a.attributes.get('role_name') == 'rgb_chase'
                                  for a in world.get_actors().filter('sensor.camera.rgb')) else None
    (display or node).create_subscription(Image, '/carla/hero/semantic_segmentation_front_normal/image',
                                          lambda msg: cameras.markings.append(msg), 1)
    route = []
    prepared = course.route if course else []
    goal_lane = None
    through_bearing = None
    cruise_points = []
    bypass_exit = None
    bypass_lanes = []
    bypass_tail = []
    merge_tail = []
    waiting_for_lane = False
    unconnected_lane = None
    map_samples = None
    path_mode = None
    wait_end = None
    published_route = False
    from route_traffic import RouteTraffic
    events = RouteTraffic(client, world, road, ego, course.background if course else 4)
    resources = ExitStack()
    resources.callback(events.clear)
    resources.callback(cameras.close)
    try:
        picker = None
        if goal is None:
            from route_picker import RoutePicker
            publish_path(pub, [])
            signal_positions = []
            if display:
                signal_positions.extend(display.signal_positions)
            picker = RoutePicker(node, road, planner, world, ego, signal_positions)
            viewer = picker.open(resources)
        else:
            goal_lane = road.get_waypoint(goal)
            goal = goal_lane.transform.location
        while rclpy.ok():
            if picker is not None:
                if viewer.poll() is not None:
                    if viewer.returncode:
                        raise RuntimeError(f'RViz exited with status {viewer.returncode}')
                    return
                rclpy.spin_once(node, timeout_sec=0.1 if goal is None else 0)
                if picker.pending is not None:
                    cameras.close()
                    camera_merge = False
                    next_side_check = 0.0
                    obstacle = passing = None
                    bypass_exit = None
                    waiting_for_lane = False
                    unconnected_lane = None
                    merge_tail = []
                    events.clear()
                    gap_observation.reset()
                    start, destination = picker.pending
                    picker.pending = None
                    goal_lane = destination
                    prepared = picker.selected_route if destination is not None else []
                    through_bearing = picker.through_bearing if destination is not None else None
                    returning, target, route, published_route = False, None, [], False
                    if start is not None:
                        publish_path(pub, [])
                        transform = start.transform
                        transform.location += carla.Location(z=0.4)
                        ego.set_simulate_physics(False)
                        try:
                            ego.set_target_velocity(carla.Vector3D())
                            ego.set_target_angular_velocity(carla.Vector3D())
                            ego.set_transform(transform)
                            world.wait_for_tick(10)
                        finally:
                            ego.set_simulate_physics(True)
                    if destination is None:
                        publish_path(pub, [])
                        lamps.set('off')
                    goal = destination.transform.location if destination is not None else None
                if goal is None:
                    continue
            else:
                rclpy.spin_once(node, timeout_sec=0)
            snap = world.wait_for_tick(10)
            car = snap.find(ego.id)
            pose = car.get_transform()
            candidates = [p for p, _ in (prepared or route)[:15]]
            if bypass_exit is not None:
                candidates = bypass_lanes + candidates
            if target:
                candidates = list(target) + list(source) + candidates
            w = lane_at_pose(road, pose, candidates)
            if w is None:
                # At overlapping connectors CARLA can project onto a crossing
                # lane at the same XY. Check nearby samples in the ego heading.
                if map_samples is None:
                    map_samples = picker.lanes if picker else LaneSamples(
                        (p.transform, p) for p in road.generate_waypoints(1.5))
                nearby = (p for _, p in map_samples.near(pose.location))
                w = lane_at_pose(road, pose, nearby)
            if w is None:
                if not waiting_for_lane:
                    publish_path(pub, [])
                    lamps.set('off')
                    node.get_logger().warning('Route paused: waiting for an aligned driving lane; goal retained')
                    if picker:
                        picker.mark(goal, 'Waiting for vehicle to align with its lane', False)
                    waiting_for_lane = True
                continue
            if waiting_for_lane:
                waiting_for_lane = False
                unconnected_lane = None
                if picker:
                    picker.mark(goal, 'GOAL', False)
                route, target, passing, bypass_exit = [], None, None, None
                returning = camera_merge = False
                cameras.close()
                prepared = []
            events.tick(snap, pose)
            if course and course.observe(snap, ego, events):
                return
            if camera_merge or passing is not None:
                yield_pub.publish(Bool(data=True))
            remaining = pose.location.distance(goal)
            at_path_end = (target is None and passing is None and bypass_exit is None
                           and route and len(route) <= 10 and published_route
                           and cruise_points and cruise_points[-1].distance(goal) < 2)
            at_goal_lane = (aligned(pose, goal_lane.transform)
                            and abs(lateral_offset(pose, goal_lane)) < goal_lane.lane_width * .5)
            if (at_path_end and at_goal_lane and remaining < 3.5
                    and (remaining < 1.5 or car.get_velocity().length() < .1)):
                if events.started and not events.completed:
                    node.get_logger().info('Route ended without a verified rear pass and merge')
                if picker is None:
                    if course:
                        course.finish(events)
                    return
                publish_path(pub, [])
                lamps.set('off')
                events.clear()
                cameras.close()
                picker.mark(goal, 'ARRIVED', False)
                node.get_logger().info(f'Arrived within {remaining:.1f} m; ready for another goal')
                goal = None
                continue
            if bypass_exit is not None:
                exit_pose = bypass_exit.transform
                passed = ((pose.location-exit_pose.location).dot(exit_pose.get_forward_vector()) >= 0
                          and coincides(exit_pose, w.transform, 5.))
                if not passed:
                    continue
                bypass_exit, route, prepared = None, [], bypass_tail
            keep_merge_path = False
            if target is not None:
                destination_lane = min(target, key=lambda p: p.transform.location.distance(pose.location))
                now = snap.timestamp.elapsed_seconds
                end = target[-1].transform
                settled = (abs(lateral_offset(pose, destination_lane)) < .45
                           and abs((pose.rotation.yaw - destination_lane.transform.rotation.yaw
                                    + 180) % 360 - 180) < 7.)
                at_end = (pose.location - end.location).dot(end.get_forward_vector()) >= -1.
                if not returning and not settled:
                    returning = cameras.blocked(direction, destination_lane, now)
                    if returning:
                        events.report_camera_yield(destination_lane, cameras)
                        gap_observation.reset()
                        node.get_logger().info(
                            f'Cancelling {direction} merge ({cameras.reason}): '
                            f'front={cameras.front:.1f}, rear={cameras.rear:.1f}, '
                            f'closing={cameras.closing:.1f} m/s')
                if returning:
                    yield_pub.publish(Bool(data=True))
                    passing = None
                    if source[-1].transform.location.distance(pose.location) < 20:
                        source.extend(lane_ahead(source[-1], 45)[1:])
                    original = min(source, key=lambda p: p.transform.location.distance(pose.location))
                    index = source.index(original)
                    reverse = 'right' if direction == 'left' else 'left'
                    offset = abs(lateral_offset(pose, original))
                    needs_return_check = offset >= max(.45, original.lane_width/2 - cameras.box.extent.y)
                    blocked = needs_return_check and cameras.blocked(reverse, original, now)
                    if not blocked:
                        if path_mode != "return" or (wait_end.distance(pose.location) < 20
                                                     and wait_end.distance(source[-1].transform.location) > 5):
                            publish_path(pub, return_path(pose, original, source[index+1:]))
                            wait_end = source[-1].transform.location
                            path_mode = "return"
                        lamps.set(reverse if offset > .45 else 'off')
                        yaw_error = (pose.rotation.yaw-original.transform.rotation.yaw+180) % 360 - 180
                        if offset < .45 and abs(yaw_error) < 5:
                            # The vehicle is back in its source lane. Resume
                            # route tracking now, even if the adjacent lane is
                            # still occupied. A new merge must pass the normal
                            # continuous gap check and leave room to turn.
                            target, path_mode = None, None
                            merge_tail = []
                            gap_observation.reset()
                            if camera_merge:
                                route = []
                            returning = camera_merge = False
                            cameras.close()
                    elif path_mode != "holding_offset" or wait_end.distance(pose.location) < 12:
                        # Keep moving parallel while the return lane is occupied or
                        # its cameras warm up. The front camera still limits speed.
                        held_offset = lateral_offset(pose, original)
                        publish_path(pub, return_path(pose, original, source[index+1:], held_offset))
                        path_mode, wait_end = "holding_offset", source[-1].transform.location
                    continue
                if not (settled and at_end):
                    lamps.set(direction)
                    continue
                if merge_tail:
                    i = target.index(destination_lane)
                    prepared = [(p, RoadOption.LANEFOLLOW) for p in target[i:]] + merge_tail[1:]
                    route, merge_tail = [], []
                    # This exact continuation is already on the controller.
                    keep_merge_path = True
                target = None
                events.merged_into(destination_lane)
                camera_merge = False
                if passing is None:
                    cameras.close()
            if passing is not None:
                past, return_direction = passing
                if (pose.location-past.location).dot(past.get_forward_vector()) < 0:
                    lamps.set('off')
                    continue
                source = lane_ahead(w, 60)
                count = 17
                destination = goal_lane
                neighbor = w.get_left_lane() if return_direction == 'left' else w.get_right_lane()
                if neighbor:
                    ahead = along_distance(neighbor, destination, count)
                    if ahead is not None:
                        count = min(count, max(9, round(ahead) + 1))
                back = obstacle_merge(source, return_direction, count, cameras, snap, 18, events)
                if back:
                    lanes, points = back
                    tail = rejoin_route(lanes[-1], route)
                    if not tail:
                        tail = continue_course(planner, lanes[-1], goal_lane, through_bearing)
                    if not tail:
                        back = None
                permission = (carla.LaneChange.Left if return_direction == 'left'
                              else carla.LaneChange.Right)
                if (not back and len(source) >= count
                        and all(p.lane_change & permission and adjacent_driving(p, return_direction)
                                for p in source[:count])):
                    continue
                passing = obstacle = None
                if back:
                    direction = return_direction
                    camera_merge = True
                    target, merge_tail = lanes, tail
                    points.extend(control_points(tail[1:]))
                    publish_path(pub, points)
                    lamps.set(direction)
                    continue
                route = []
                cameras.close()
            if obstacle and time.monotonic()-obstacle[0] < .7 and not w.is_junction:
                location = obstacle[1]
                delta = location-pose.location
                ahead = delta.dot(pose.get_forward_vector())
                # A vehicle near its stop line may be queued. Wait there.
                location.z = pose.location.z
                queue = events.network.near_stop_line(w, location)
                source = lane_ahead(w, 85)
                until = math.ceil(ahead)+12
                if (not queue and 13 < ahead < 38 and remaining > until+12 and len(source)>until+4
                        and abs(delta.dot(pose.get_right_vector())) < w.lane_width/2+.4):
                    now = snap.timestamp.elapsed_seconds
                    directions = ['left', 'right']
                    if cameras.direction in directions:
                        other = 'right' if cameras.direction == 'left' else 'left'
                        directions = ([other, cameras.direction] if now >= next_side_check
                                      else [cameras.direction, other])
                    for direction in directions:
                        if not all(adjacent_driving(p, direction) for p in source[:until + 1]):
                            continue
                        if cameras.direction != direction:
                            next_side_check = now + 4.0
                        transition = obstacle_merge(source, direction, min(21,int(ahead)-2), cameras,
                                                    snap, until, events)
                        if not transition:
                            if cameras.direction == direction:
                                break
                            continue
                        camera_merge = True
                        target, points = transition
                        merge_tail = []
                        for p in source[len(target):until+1]:
                            last = p.get_left_lane() if direction=='left' else p.get_right_lane()
                            points.append(last.transform.location)
                        past = last.transform
                        passing = past, ('right' if direction=='left' else 'left')
                        points.extend(p.transform.location for p in lane_ahead(last,65)[1:])
                        publish_path(pub, points)
                        lamps.set(direction)
                        node.get_logger().info(f'Passing stopped vehicle on {direction}, camera range {ahead:.1f} m')
                        obstacle = None
                        break
                    if target is not None:
                        continue
            if not route:
                if unconnected_lane and coincides(unconnected_lane.transform, w.transform, 1.):
                    continue
                path_mode = "cruise" if keep_merge_path else None
                wait_end = None
                published_route = keep_merge_path
                route = prepared or continue_course(planner, w, goal_lane, through_bearing)
                prepared = []
                if not route:
                    publish_path(pub, [])
                    if picker is None:
                        raise RuntimeError('No connected route from the current lane to the destination')
                    lamps.set('off')
                    picker.mark(goal, 'No continuous route from this lane', False)
                    node.get_logger().warning('Waiting for a connected driving lane; selected goal retained')
                    cameras.close()
                    unconnected_lane = w
                    continue
                if unconnected_lane is not None:
                    unconnected_lane = None
                    picker.mark(goal, 'GOAL', False)
                if random_events and not events.started:
                    events.begin(route, course.site if course else None, course.crossing if course else None)
                planned_lamps = turn_indicators(route)
                # The planner marks a lane change with a lateral jump. Follow the
                # source lane until a traffic-checked transition is published.
                cruise_points = control_points(route)
            # A lateral jump in the global plan has no drivable trajectory.
            # Keep its source marker until the gap-checked maneuver finishes.
            window = route[:15]
            change = next((i for i, (_, action) in enumerate(window) if action in (
                RoadOption.CHANGELANELEFT, RoadOption.CHANGELANERIGHT)), len(window))
            nearby = [i for i, (point, _) in enumerate(window[:change + 1])
                      if aligned(pose, point.transform)]
            index = min(nearby, key=lambda i: route[i][0].transform.location.distance(pose.location)) if nearby else 0
            route = route[index:]
            preview = planned_lamps[len(planned_lamps) - len(route)]
            while (len(route) > 1 and not w.is_junction and not route[0][0].is_junction
                   and route[0][1] in (RoadOption.RIGHT, RoadOption.LEFT)
                   and coincides(w.transform, route[0][0].transform, 2.)):
                route = route[1:]
            direction, option, distance = maneuver(route, w)
            if direction != 'off' and not w.is_junction and adjacent_driving(w, direction):
                mode = "waiting"
                source = lane_ahead(w, 65)
                get_neighbor = lambda p: p.get_left_lane() if direction == 'left' else p.get_right_lane()
                permission = carla.LaneChange.Left if direction == 'left' else carla.LaneChange.Right
                # Keep the current lane while waiting for a legal opening.
                count = merge_point_count(get_neighbor(w), goal_lane)
                # Reserve enough road for a smooth merge while observing the
                # gap. With a short approach, shorten the blend before deciding
                # that the planned turn is unreachable.
                count = min(count, max(14, len(source) - 2))
                hold_end = max(2, len(source) - 15)
                points = [p.transform.location for p in source[:hold_end]]
                if len(source) < count:
                    alternate = continuation(source, planner, goal_lane, through_bearing)
                    if alternate:
                        connector, tail = alternate
                        bypass_exit = connector[-1]
                        bypass_lanes, bypass_tail = source + connector, tail
                        points = [p.transform.location for p in source]
                        points.extend(p.transform.location for p in connector)
                        if picker:
                            picker.show_route(points + [p.transform.location for p, _ in tail[1:]])
                        points.extend(control_points(tail[1:]))
                        angle = (bypass_exit.transform.rotation.yaw-w.transform.rotation.yaw+180)%360-180
                        lamps.set('off' if abs(angle)<35 else ('left' if angle<0 else 'right'))
                        publish_path(pub, points)
                        continue
                if len(source) >= count and len(source) <= 20:
                    yield_pub.publish(Bool(data=True))
                if len(source) >= count and all(p.lane_change & permission and adjacent_driving(p,direction) for p in source[:count]):
                    neighbors = [get_neighbor(p) for p in source[:count]]
                    tail = rejoin_route(neighbors[-1], route)
                    if not tail:
                        tail = continue_course(planner, neighbors[-1], goal_lane, through_bearing)
                    if tail:
                        events.request_merge_traffic(neighbors[0])
                    now = snap.timestamp.elapsed_seconds
                    blocked = cameras.blocked(direction, neighbors[0], now)
                    if blocked:
                        node.get_logger().info(f'Checking {direction} lane: {cameras.reason}',
                                               throttle_duration_sec=4.)
                        events.report_camera_yield(neighbors[0], cameras)
                        yield_pub.publish(Bool(data=True))
                    clear = gap_observation.update(neighbors[0].transform, now, bool(tail) and not blocked)
                    if clear:
                        mode = "merging"
                        target, merge_tail = neighbors, tail
                        points = []
                        for i,(a,b) in enumerate(zip(source,target)):
                            t = i/(count-1)
                            blend = t**3*(10-15*t+6*t*t)
                            points.append(a.transform.location + (b.transform.location-a.transform.location)*blend)
                        points.extend(control_points(tail[1:]))

            else:
                mode = "cruise"
                if cameras.direction and (not obstacle or time.monotonic()-obstacle[0] >= .7):
                    cameras.close()
                gap_observation.reset()
                points = cruise_points
                if preview != 'off' or distance > 25:
                    direction = preview
            lamps.set(direction)
            extend = (mode == "waiting" and wait_end is not None
                      and wait_end.distance(pose.location) < 20
                      and points[-1].distance(wait_end) > 5)
            if mode != path_mode or extend:
                publish_path(pub, points)
                path_mode = mode
                wait_end = points[-1] if mode == "waiting" else None
                published_route = mode == "cruise"
    finally:
        resources.close()
        publish_path(pub, [])
        lamps.set('off')
        if display:
            display.close()
        node.destroy_node()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('x', type=float, nargs='?')
    parser.add_argument('y', type=float, nargs='?')
    parser.add_argument('--z', type=float, default=0)
    parser.add_argument('--no-random-events', action='store_true',
                        help='Use only actors already in the scene for repeatable trials')
    args = parser.parse_args()
    if (args.x is None) != (args.y is None):
        parser.error('supply both X and Y, or omit both to select a route in RViz')
    goal = None if args.x is None else carla.Location(x=args.x, y=args.y, z=args.z)
    rclpy.init()
    try:
        drive(carla.Client('localhost', 2000), goal, not args.no_random_events)
    finally:
        rclpy.shutdown()
