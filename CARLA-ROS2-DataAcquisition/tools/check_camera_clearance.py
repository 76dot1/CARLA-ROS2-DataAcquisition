"""Run repeatable camera-clearance trials through the RViz route interface."""

import argparse
from contextlib import ExitStack
import math
import time

import carla
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
import rclpy


CASES = ('original', 'roadside', 'center', 'angled', 'left_blocked', 'boxed',
         'walker', 'walker_left', 'sidewalk')


def select(publisher, waypoint, start=False):
    message = PoseWithCovarianceStamped() if start else PoseStamped()
    message.header.frame_id = 'map'
    pose = message.pose.pose if start else message.pose
    transform = waypoint.transform
    pose.position.x, pose.position.y = transform.location.x, -transform.location.y
    yaw = -math.radians(transform.rotation.yaw) / 2
    pose.orientation.z, pose.orientation.w = math.sin(yaw), math.cos(yaw)
    deadline = time.monotonic() + 6
    while publisher.get_subscription_count() == 0:
        if time.monotonic() >= deadline:
            raise RuntimeError('Start tools/drive_to.py --no-random-events first')
        time.sleep(0.1)
    publisher.publish(message)


def geometry(road, world, name):
    from collision_avoidance_system.lane_geometry import lane_walk
    from turn_entry import adjacent_driving
    if name == 'original':
        parked = next(a for a in world.get_actors()
                      if a.attributes.get('role_name') == 'parked_ford_mustang')
        mid = road.get_waypoint(parked.get_location())
        start = list(lane_walk(mid, 10, backward=True))[-1]
        goal = list(lane_walk(mid, 62))[-1]
        return start, mid, goal, parked.get_location()
    for start in road.generate_waypoints(15.):
        if start.is_junction:
            continue
        path = list(lane_walk(start, 82))
        if len(path) < 83 or not all(adjacent_driving(w, 'right') and adjacent_driving(w, 'left')
                                     for w in path[10:65:3]):
            continue
        if all(w.transform.get_forward_vector().dot(start.transform.get_forward_vector()) > .97
               for w in path[::5]):
            mid = path[43]
            return start, mid, path[-1], mid.transform.location
    raise RuntimeError('This trial needs a straight approach with two legal adjacent lanes')


def park(world, cleanup, waypoint, offset=0.0, angle=0.0):
    transform = waypoint.transform
    transform.location += transform.get_right_vector() * offset + carla.Location(z=0.35)
    transform.rotation = carla.Rotation(yaw=transform.rotation.yaw + angle)
    blueprint = world.get_blueprint_library().find('vehicle.ford.mustang')
    vehicle = world.spawn_actor(blueprint, transform)
    cleanup.callback(vehicle.destroy)
    vehicle.apply_control(carla.VehicleControl(hand_brake=True))


def run(world, road, ego, start_pub, goal_pub, name):
    start, mid, goal, center = geometry(road, world, name)
    right, forward = mid.transform.get_right_vector(), mid.transform.get_forward_vector()
    human = name in ('walker', 'walker_left', 'sidewalk')
    sign = -1 if name == 'walker_left' else 1
    with ExitStack() as cleanup:
        select(start_pub, start, start=True)
        time.sleep(0.5)
        if not human and name != 'original':
            offset = {'roadside': 2.8, 'center': 0., 'angled': 0.85, 'left_blocked': 0., 'boxed': 0.}[name]
            park(world, cleanup, mid, offset, 18 if name == 'angled' else 0)
            if name in ('left_blocked', 'boxed'):
                blocked = mid.previous(17)[0]
                park(world, cleanup, blocked.get_left_lane())
                if name == 'boxed':
                    park(world, cleanup, blocked.get_right_lane())

        contacts = []
        sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                   carla.Transform(), attach_to=ego)
        cleanup.callback(sensor.destroy)
        sensor.listen(lambda event: contacts.append(event.other_actor.type_id))
        cleanup.callback(sensor.stop)
        cleanup.callback(select, start_pub, start, True)
        select(goal_pub, goal)
        # Confirm the picker actually placed the ego at the requested start.
        previous = world.wait_for_tick(10).timestamp.elapsed_seconds
        deadline = previous + 12
        while ego.get_location().distance(start.transform.location) > 5:
            previous = world.wait_for_tick(10).timestamp.elapsed_seconds
            if previous >= deadline:
                raise RuntimeError('The selected start was not accepted')
        deadline = previous + 135
        walker = None
        crossed = passed = ever_stopped = False
        alongside = right_offset = peak = stopped_for = approach_offset = 0.
        while True:
            snap = world.wait_for_tick(10)
            now = snap.timestamp.elapsed_seconds
            pose = ego.get_location()
            speed = ego.get_velocity().length() * 3.6
            ahead = (center - pose).dot(forward)
            goal_gap = pose.distance(goal.transform.location)
            peak = max(peak, speed)
            if ahead > 0:
                approach_offset = max(approach_offset, abs((pose - mid.transform.location).dot(right)))
            if abs(ahead) < 4:
                side = (pose - mid.transform.location).dot(right)
                alongside = max(alongside, abs(side))
                right_offset = max(right_offset, side)
            if 0 < ahead < 32 and peak > 3 and speed < 0.4:
                stopped_for += now - previous
                ever_stopped = True
            else:
                stopped_for = 0.0
            previous = now
            passed |= ahead < -4
            if human and walker is None and ahead < 19:
                origin = center + right * (5.5 if name == 'sidewalk' else 2.7 * sign)
                bp = world.get_blueprint_library().filter('walker.pedestrian.*')[0]
                walker = world.spawn_actor(bp, carla.Transform(origin + carla.Location(z=1)))
                cleanup.callback(walker.destroy)
                walker.apply_control(carla.WalkerControl(direction=right * -sign,
                                     speed=0.0 if name == 'sidewalk' else 1.1))
            person = snap.find(walker.id) if walker is not None else None
            if person and not crossed and (person.get_transform().location - center).dot(right) * sign < -5:
                crossed = True
                walker.apply_control(carla.WalkerControl(speed=0.0))
            arrived = passed and goal_gap < 7.5 and speed < 0.4
            if arrived or contacts or now >= deadline or (name == 'boxed' and stopped_for >= 9):
                break
        final_lane = road.get_waypoint(pose)
        from collision_avoidance_system.lane_geometry import along_distance
        in_goal_lane = (along_distance(final_lane, goal, 8) is not None or
                        along_distance(goal, final_lane, 8) is not None)
        if name in ('center', 'angled', 'left_blocked'):
            arrived = arrived and in_goal_lane
        if name == 'boxed':
            correct = stopped_for >= 9 and not passed and approach_offset < 0.5
        elif name in ('walker', 'walker_left'):
            correct = arrived and ever_stopped and crossed
        elif name == 'original':
            # A real signal governs this approach and may legitimately stop the ego.
            correct = arrived and alongside < 0.5
        elif name == 'left_blocked':
            correct = arrived and right_offset > 2.5
        elif name in ('center', 'angled'):
            correct = arrived and alongside > 2.5
        else:
            correct = arrived and not ever_stopped and alongside < 0.5
        print(f'{name}: goal gap {goal_gap:.1f} m, peak {peak:.1f} km/h, '
              f'stopped {ever_stopped}, alongside offset {alongside:.2f} m, '
              f'crossed {crossed}, goal lane {in_goal_lane}, contacts {contacts}', flush=True)
        return correct and not contacts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', nargs='*', help=', '.join(CASES))
    selected = parser.parse_args().cases or CASES
    if any(name not in CASES for name in selected):
        parser.error('Unknown trial')
    client = carla.Client('localhost', 2000)
    client.set_timeout(10)
    world = client.get_world()
    world.wait_for_tick(10)
    road = world.get_map()
    ego = next(a for a in world.get_actors().filter('vehicle.*') if a.attributes.get('role_name') == 'hero')
    rclpy.init()
    node = rclpy.create_node('camera_clearance_trial')
    try:
        start = node.create_publisher(PoseWithCovarianceStamped, '/destination_driver/start', 1)
        goal = node.create_publisher(PoseStamped, '/destination_driver/goal', 1)
        passed = [run(world, road, ego, start, goal, name) for name in selected]
        print(f'{sum(passed)}/{len(selected)} passed', flush=True)
        return all(passed)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    raise SystemExit(0 if main() else 1)
