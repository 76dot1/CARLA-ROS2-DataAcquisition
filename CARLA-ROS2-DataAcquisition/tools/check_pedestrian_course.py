"""Drive one route past a sidewalk walker, an approaching walker and a runner."""
import math
import time
from collections import deque
from contextlib import ExitStack
from dataclasses import dataclass, field

import carla
import cv2
import numpy as np
import rclpy
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped
from rcl_interfaces.msg import Log

from check_camera_clearance import select


@dataclass
class Trial:
    name: str
    station: float
    speed: float
    actor: object = None
    started: bool = False
    finished: bool = False
    minimum_clearance: float = math.inf
    nearby_speeds: list = field(default_factory=list)
    warnings: list = field(default_factory=list)
    brakes: list = field(default_factory=list)
    stopped: bool = False
    lateral: float = 0.
    observed: bool = False
    recent_speeds: deque = field(default_factory=deque)
    deceleration: float = 0.


def footprint(actor, pose):
    points = [(p.x, p.y) for p in actor.bounding_box.get_world_vertices(pose)]
    return cv2.convexHull(np.asarray(points, dtype=np.float32))


def clearance(a, b):
    if cv2.intersectConvexConvex(a, b)[0] > 0:
        return 0.
    return min(abs(cv2.pointPolygonTest(poly, tuple(map(float, vertex[0])), True))
               for vertices, poly in ((a, b), (b, a)) for vertex in vertices)


def walk(actor, direction, speed):
    actor.apply_control(carla.WalkerControl(direction=direction, speed=speed))


def run(world, road, node, cleanup):
    from collision_avoidance_system.lane_geometry import lane_walk
    for origin in road.generate_waypoints(25):
        if origin.is_junction:
            continue
        path = list(lane_walk(origin, 207))
        if len(path) < 208:
            continue
        for i in (40, 86, 173):
            tf = path[i].transform
            sidewalk = road.get_waypoint(tf.location + tf.get_right_vector()*5.2,
                                         lane_type=carla.LaneType.Sidewalk)
            if (not sidewalk or sidewalk.transform.location.distance(tf.location) > 8
                    or (sidewalk.transform.location-tf.location).dot(tf.get_right_vector()) <= 0):
                break
        else:
            break
    else:
        raise RuntimeError('No continuous 207 m pedestrian course with adjacent sidewalks')
    def lane(s):
        return path[s]

    start, goal = lane(3), lane(207)
    cases = [Trial('sidewalk', 40, 1.1), Trial('approaching', 86, 1.05),
             Trial('sudden', 173, 3.6)]
    ego = next(a for a in world.get_actors().filter('vehicle.*') if a.attributes.get('role_name') == 'hero')
    pubs = [node.create_publisher(tp, '/destination_driver/'+name, 1) for tp, name in
            ((PoseWithCovarianceStamped, 'start'), (PoseStamped, 'goal'))]
    messages = []
    node.create_subscription(Log, '/rosout', lambda msg: messages.append(msg.msg)
                             if msg.msg.startswith('Front camera:') else None, 50)
    select(pubs[0], start, start=True)
    time.sleep(.4)
    bp = world.get_blueprint_library().filter('walker.pedestrian.*')[0]
    bp.set_attribute('is_invincible', 'false')
    for case in cases:
        tf = lane(case.station).transform
        sidewalk = road.get_waypoint(tf.location + tf.get_right_vector()*5.2,
                                    lane_type=carla.LaneType.Sidewalk)
        origin = sidewalk.transform.location
        # Start near the curb, inside the actual sidewalk polygon.
        offset = (origin - tf.location).dot(tf.get_right_vector())
        origin -= tf.get_right_vector()*min(sidewalk.lane_width/2-.65, max(0., offset-5.5))
        case.actor = world.spawn_actor(bp, carla.Transform(origin+carla.Location(z=.8)))
        cleanup.callback(case.actor.destroy)
    contacts = []
    sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                               carla.Transform(), attach_to=ego)
    cleanup.callback(sensor.destroy)
    sensor.listen(lambda event: contacts.append(event.other_actor.type_id))
    cleanup.callback(sensor.stop)
    select(pubs[1], goal)
    now = world.get_snapshot().timestamp.elapsed_seconds
    deadline = now+20
    while ego.get_location().distance(start.transform.location)>4:
        if world.wait_for_tick(5).timestamp.elapsed_seconds>deadline:
            raise RuntimeError('RViz start was not accepted')
    walk(cases[0].actor, lane(40).transform.get_forward_vector()*-1, cases[0].speed)
    cases[0].started = True
    deadline = now+200
    peak = 0.
    hazards = int(carla.VehicleLightState.LeftBlinker) | int(carla.VehicleLightState.RightBlinker)
    emergency_lamps = None
    lamps_released = False
    while True:
        snap = world.wait_for_tick(5)
        now = snap.timestamp.elapsed_seconds
        car = snap.find(ego.id)
        pose = car.get_transform()
        station = min(range(len(path)), key=lambda i: path[i].transform.location.distance(pose.location))
        speed = car.get_velocity().length()*3.6
        peak = max(peak, speed)
        brake = ego.get_control().brake
        lights = int(ego.get_light_state())
        if cases[-1].started and not cases[-1].finished and emergency_lamps is None:
            if speed > 1 and brake > .85 and (lights & hazards) == hazards:
                emergency_lamps = now, speed, brake
        if emergency_lamps and cases[-1].finished and (lights & hazards) == 0:
            lamps_released = True
        for _ in range(8):
            rclpy.spin_once(node, timeout_sec=0.)
        body = footprint(ego, pose)
        for case in cases:
            walker = snap.find(case.actor.id)
            if not walker:
                raise RuntimeError('Test pedestrian disappeared')
            tf = lane(case.station).transform
            pos = walker.get_transform()
            side = (pos.location-tf.location).dot(tf.get_right_vector())
            case.lateral = side
            gap = (pos.location-pose.location).dot(pose.get_forward_vector()) - ego.bounding_box.extent.x
            case.minimum_clearance = min(case.minimum_clearance,
                                         clearance(body, footprint(case.actor, pos)))
            if case.name == 'sidewalk' and not case.finished:
                pavement = road.get_waypoint(pos.location, lane_type=carla.LaneType.Sidewalk)
                direction = pavement.transform.get_forward_vector()
                if direction.dot(tf.get_forward_vector()) > 0:
                    direction *= -1
                walk(case.actor, direction, case.speed if station < 49 else 0.)
                case.finished = station >= 49
            elif case.name != 'sidewalk':
                if not case.started and 0 < case.station-station < (34 if case.name=='approaching' else 17):
                    case.started = True
                    walk(case.actor, tf.get_right_vector()*-1, case.speed)
                    print('crossing starts',case.name,'bumper gap',round(gap,1),'speed',round(speed,1),flush=True)
                pavement = road.get_waypoint(pos.location, project_to_road=False,
                                             lane_type=carla.LaneType.Sidewalk)
                if case.started and not case.finished and side < 0 and pavement is not None:
                    walk(case.actor, tf.get_right_vector()*-1, 0.)
                    case.finished = True
                elif case.name == 'approaching' and case.started and not case.finished and side < -6:
                    # Beyond both traffic lanes, step briskly up the far curb.
                    walk(case.actor, tf.get_right_vector()*-1, 2.3)
            near = -6 < gap < (18 if case.name == 'sidewalk' else 32) and abs(case.station-station)<38
            if 0 < gap < 40 and any('pedestrian outside conflict path' in msg for msg in messages):
                case.observed = True
            if near:
                case.nearby_speeds.append(speed)
                case.recent_speeds.append((now, speed))
                while len(case.recent_speeds)>1 and now-case.recent_speeds[1][0]>=1.0:
                    case.recent_speeds.popleft()
                t0, v0 = case.recent_speeds[0]
                if now-t0 >= 1.0:
                    case.deceleration = max(case.deceleration, (v0-speed)/(3.6*(now-t0)))
                if speed < .4 and case.started:
                    case.stopped = True
                if brake > .85 and speed > 1 and not case.brakes:
                    case.brakes.append((round(gap,2),round(side,2),round(speed,1)))
                for msg in messages:
                    if 'to pedestrian' in msg or 'pedestrian emergency' in msg:
                        case.warnings.append((round(gap,2),round(side,2),round(speed,1),msg))
                        print('camera',case.name, case.warnings[-1], flush=True)
        messages.clear()
        goal_gap = pose.location.distance(goal.transform.location)
        if (station>190 and goal_gap < 6 and speed < .36 and all(c.finished for c in cases)) or contacts or now > deadline:
            break
    for case in cases:
        speeds = case.nearby_speeds
        print(case.name,'min clearance m',round(case.minimum_clearance,2),'speed range km/h',
              (round(min(speeds),1),round(max(speeds),1)) if speeds else None,
              'stopped',case.stopped,'full brake (gap, side, speed)',case.brakes,
              'finished',case.finished,'end lateral',round(case.lateral,1),
              'camera observed outside path',case.observed,'max 1s deceleration m/s2',
              round(case.deceleration,2), flush=True)
    side, early, sudden = cases
    print('peak km/h',round(peak,2),'goal gap',round(goal_gap,2),'contacts',contacts,flush=True)
    assert not contacts and goal_gap < 6 and all(c.finished for c in cases)
    assert all(c.minimum_clearance > 0 and c.nearby_speeds for c in cases)
    assert side.observed and not side.warnings and not side.stopped and not side.brakes
    assert any(w[1] > ego.bounding_box.extent.y + .75 and 'yielding' in w[3] for w in early.warnings)
    assert not early.brakes and max(early.nearby_speeds)-min(early.nearby_speeds)>2
    assert sudden.brakes and sudden.stopped and any('emergency' in w[3] for w in sudden.warnings)
    print('sudden crossing hazard lamps (sim time, km/h, brake)', emergency_lamps,
          'cleared after crossing', lamps_released, flush=True)
    assert emergency_lamps and lamps_released
    assert peak <= 25.1
    print('PASS',flush=True)


if __name__ == '__main__':
    client = carla.Client('localhost', 2000)
    client.set_timeout(8)
    world = client.get_world()
    road = world.get_map()
    rclpy.init()
    with ExitStack() as cleanup:
        cleanup.callback(rclpy.try_shutdown)
        node = rclpy.create_node('pedestrian_course_check')
        cleanup.callback(node.destroy_node)
        run(world, road, node, cleanup)
