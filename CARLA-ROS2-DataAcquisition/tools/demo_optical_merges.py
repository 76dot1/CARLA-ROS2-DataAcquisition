"""Live left/right tests of optical_merge. Simulator geometry is for fixtures and scoring."""
import argparse
from collections import deque
from contextlib import ExitStack
import math
import time

import carla
import numpy as np
import rclpy
from agents.navigation.global_route_planner import GlobalRoutePlanner
from carla_msgs.msg import CarlaEgoVehicleControl
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Bool, UInt8

from demo_sensor_yields import lane_ahead, merge_fixture
from optical_merge import DepthStrip, GNSSSpeed, OpticalMerge, rear_clearance


class Inputs:
    """Pass camera pixels, fixed mount calibrations and onboard GNSS to the driver."""

    def __init__(self, world, ego, side, node, resources, pass_first=False):
        self.rgb = deque(maxlen=12)
        self.fixes = deque(maxlen=24)
        self.speed = GNSSSpeed()
        self.frames = []
        self.last = -1.
        self.last_delivery = time.monotonic()
        self.driver = OpticalMerge(side, pass_first)
        self.command = node.create_publisher(
            CarlaEgoVehicleControl, '/carla/hero/vehicle_control_cmd_manual', 1)
        resources.callback(node.destroy_publisher, self.command)
        library = world.get_blueprint_library()

        def attach(blueprint, mount, receive):
            sensor = world.spawn_actor(blueprint, mount, attach_to=ego)
            resources.callback(sensor.destroy)
            sensor.listen(receive)
            resources.callback(sensor.stop)

        def camera(kind, width, height, fov):
            blueprint = library.find(kind)
            for key, value in [('image_size_x', width), ('image_size_y', height),
                               ('fov', fov), ('sensor_tick', .1)]:
                blueprint.set_attribute(key, str(value))
            return blueprint

        front = camera('sensor.camera.rgb', 480, 288, 90)
        attach(front, carla.Transform(carla.Location(x=2., z=2.)), self.rgb.append)
        gnss = library.find('sensor.other.gnss')
        gnss.set_attribute('sensor_tick', '.1')
        attach(gnss, carla.Transform(),
               lambda fix: self.fixes.append((fix.timestamp, fix.latitude, fix.longitude)))

        self.compasses = deque(maxlen=16)
        self.requires_pose = side == 'both'
        if self.requires_pose:
            imu = library.find('sensor.other.imu')
            imu.set_attribute('sensor_tick', '.1')
            attach(imu, carla.Transform(), lambda m: self.compasses.append((m.timestamp, m.compass)))
        mounts = []
        depth_width, depth_height, depth_fov = 288, 144, 148
        sides = ('left', 'right') if side == 'both' else (side,)
        for view in sides:
            sign = -1 if view == 'left' else 1
            for x, yaw in [(2., 26), (0., 90), (-2., 156)]:
                mount = carla.Transform(carla.Location(x=x, y=sign * 1.08, z=1.08),
                                        carla.Rotation(pitch=-2, yaw=sign * yaw))
                frames = deque(maxlen=12)
                self.frames.append(frames)
                attach(camera('sensor.camera.depth', depth_width, depth_height, depth_fov),
                       mount, frames.append)
                mounts.append(np.array(mount.get_matrix()))
        if side == 'both':
            # During a lane crossing, the target lane centre passes behind the
            # car. Bumper views cover the centreline shadow of the flank cameras.
            for x,yaw in ((2.62,0.),(-2.62,180.)):
                mount=carla.Transform(carla.Location(x=x,z=1.08),carla.Rotation(pitch=-2,yaw=yaw))
                frames=deque(maxlen=12)
                self.frames.append(frames)
                attach(camera('sensor.camera.depth',depth_width,depth_height,depth_fov),mount,frames.append)
                mounts.append(np.array(mount.get_matrix()))
        self.strip = DepthStrip(mounts, depth_width, depth_height, depth_fov)

    def brake(self):
        self.command.publish(CarlaEgoVehicleControl(brake=1.))

    def control(self):
        while self.fixes:
            self.speed.update(*self.fixes.popleft())
        if time.monotonic() - self.last_delivery > .5:
            self.brake()
            self.driver.clear_since = None

        # A shared exposure prevents a moving vehicle in successive camera views
        # from appearing twice or vanishing at the edge of the blind spot.
        rgb = {image.frame: image for image in list(self.rgb)}
        by_camera = [{image.frame: image for image in list(queue)} for queue in self.frames]
        common = set(rgb).intersection(*(set(camera) for camera in by_camera))
        if not common:
            return None
        frame = max(common)
        image = rgb[frame]
        stamp = image.timestamp
        if stamp <= self.last:
            return None
        self.last = stamp
        if self.speed.fixes and self.speed.fixes[-1][0] - stamp > .5:
            self.brake()
            self.driver.clear_since = None
            return None

        self.last_delivery = time.monotonic()
        pixels = np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)
        depths = []
        for camera in by_camera:
            image = camera[frame]
            bgra = np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)
            units = (bgra[:, :, 2].astype(np.float32)
                     + 256 * bgra[:, :, 1].astype(np.float32)
                     + 65536 * bgra[:, :, 0].astype(np.float32))
            depths.append(units * (1000. / 16777215))
        if self.requires_pose:
            fixes = [fix for fix in self.speed.fixes if abs(stamp-fix[0]) <= .15]
            headings = [item for item in tuple(self.compasses) if abs(stamp-item[0]) <= .15]
            if not fixes or not headings:
                self.brake()
                return None
            fix = min(fixes, key=lambda v: abs(v[0]-stamp))
            heading = min(headings, key=lambda v: abs(v[0]-stamp))
            self.driver.localize(fix[1], fix[2], heading[1])
        raw = pixels
        pixels = self.strip.mask_road_obstacles(raw, depths) if not hasattr(self.driver,'localize') else raw
        self.sensor_speed = self.speed.speed(stamp)
        throttle, brake, steer = self.driver.step(
            stamp, pixels, depths, self.strip, self.sensor_speed)
        self.pedals = (round(throttle,2), round(brake,2))
        self.command.publish(CarlaEgoVehicleControl(throttle=throttle, brake=brake, steer=steer))
        return stamp


def curved_fixture(road, side, occupied):
    permission = carla.LaneChange.Left if side == 'left' else carla.LaneChange.Right
    for start in sorted(road.generate_waypoints(5), key=lambda w: (w.transform.location.x, w.transform.location.y)):
        path = lane_ahead(start, 90)
        if len(path) < 91 or not all(w.lane_change & permission for w in path[:70:3]):
            continue
        lane = start.get_left_lane() if side == 'left' else start.get_right_lane()
        if not lane or not lane.previous(40) or lane.lane_type != carla.LaneType.Driving:
            continue
        headings = [w.transform.rotation.yaw for w in path[:71:5]]
        bends = [(b-a+180)%360-180 for a,b in zip(headings, headings[1:])]
        if not (all(2.4 < bend < 4.5 for bend in bends)
                or all(-4.5 < bend < -2.4 for bend in bends)):
            continue
        if any(w.transform.location.distance(pos)<10 for w in path[::3] for pos in occupied):
            continue
        return start, None, None, lane, None
    raise RuntimeError('No marked parallel lanes on a continuous bend')


def pace_vehicle(road, vehicle, speed):
    position = vehicle.get_location()
    ahead = road.get_waypoint(position).next(5.)[0]
    direction = ahead.transform.location - position
    direction.z = 0.
    vehicle.set_target_velocity(direction.make_unit_vector() * speed)
    heading = math.degrees(math.atan2(direction.y, direction.x))
    error = (heading - vehicle.get_transform().rotation.yaw + 180) % 360 - 180
    vehicle.set_target_angular_velocity(carla.Vector3D(z=error * 2))


def bumper_interval(vehicle, pose, origin, axis):
    vertices = vehicle.bounding_box.get_world_vertices(pose)
    coordinates = [(vertex-origin).dot(axis) for vertex in vertices]
    return min(coordinates), max(coordinates)


def trial(world,ego,fixture,side,case,node,geometry):
    start,_,_,lane,_=fixture
    start_tf=start.transform
    forward=start_tf.get_forward_vector()
    right=start_tf.get_right_vector()
    expected = 12. if geometry == 'corner' else 25.
    speed = (expected - (4. if case == 'slow' else 0.)) / 3.6
    pass_first = case in ('ahead', 'abreast')
    if pass_first:
        speed = (8. if case == 'ahead' else 12.) / 3.6
    between = case == 'between'
    if between:
        speed = 23.5 / 3.6
    witnessed = False
    parallel_since = None
    parallel_duration = 0.
    passing_last = False
    measured = []
    upstream = 20. if case == 'slow' else 30.
    if between:
        upstream = 9.0
    road=world.get_map()
    scoring_lane = [point.transform for point in lane_ahead(lane, 145)]
    with ExitStack() as resources:
        held=node.create_publisher(Bool,'/carla/hero/vehicle_control_manual_override',
                    QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        resources.callback(node.destroy_publisher,held)
        lamps=node.create_publisher(UInt8,'/carla/hero/indicator_request',
                    QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL))
        resources.callback(node.destroy_publisher,lamps)
        ctrl=Inputs(world,ego,side,node,resources,pass_first)
        # Issue the lane-change request while already cruising. The trigger is
        # onboard GNSS speed only; traffic is present from the start.
        ctrl.driver.requested = pass_first
        resources.callback(lambda:held.publish(Bool(data=False)))
        resources.callback(ctrl.brake)
        resources.callback(lambda:lamps.publish(UInt8(data=0)))
        held.publish(Bool(data=True))
        ctrl.brake()
        start_tf.location+=carla.Location(z=.25)
        ego.set_simulate_physics(False)
        try:
            ego.set_transform(start_tf)
            world.wait_for_tick(5)
        finally:
            ego.set_simulate_physics(True)
        if pass_first:
            tf = lane.next(12. if case == 'ahead' else 2.)[0].transform
        else:
            tf = lane.previous(upstream)[0].transform
        tf.location+=carla.Location(z=.25)
        npc=world.spawn_actor(world.get_blueprint_library().find('vehicle.tesla.model3'),tf)
        resources.callback(npc.destroy)
        npc.apply_control(carla.VehicleControl(brake=1.))
        vehicles = [npc]
        if between:
            lead_pose = lane.next(24.3 - upstream)[0].transform
            lead_pose.location += carla.Location(z=.25)
            lead = world.spawn_actor(world.get_blueprint_library().find('vehicle.tesla.model3'), lead_pose)
            resources.callback(lead.destroy)
            lead.apply_control(carla.VehicleControl(brake=1.))
            vehicles.append(lead)
        contacts=[]
        impact=world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                 carla.Transform(),attach_to=ego)
        resources.callback(impact.destroy)
        impact.listen(lambda e:contacts.append(e.other_actor.type_id))
        resources.callback(impact.stop)
        end=time.monotonic()+1.8
        while time.monotonic()<end:
            rclpy.spin_once(node,timeout_sec=.03)
            ctrl.brake()
        for vehicle in vehicles:
            vehicle.apply_control(carla.VehicleControl())
        blink=carla.VehicleLightState.LeftBlinker if side=='left' else carla.VehicleLightState.RightBlinker
        lamps.publish(UInt8(data=int(blink)))
        t0=world.get_snapshot().timestamp.elapsed_seconds
        last_log=last_image=t0
        observed=None
        old='observe'
        while True:
            snap=world.wait_for_tick(5)
            for _ in range(3):
                rclpy.spin_once(node,timeout_sec=0.)
            for vehicle in vehicles:
                pace_vehicle(road, vehicle, min(speed, (snap.timestamp.elapsed_seconds-t0)*.85))
            if not ctrl.driver.requested and (getattr(ctrl, 'sensor_speed', None) or 0.) >= expected/3.6-.45:
                ctrl.driver.requested = True
            ts=ctrl.control()
            t=snap.timestamp.elapsed_seconds
            if ts is not None:
                last_image=ts
            # The following measurements never feed the sensor driver.
            e=snap.find(ego.id)
            n=snap.find(npc.id)
            te=e.get_transform()
            along=(te.location-start_tf.location).dot(forward)
            lateral=(te.location-start_tf.location).dot(right)
            nearest=min(scoring_lane,key=lambda mark:mark.location.distance(te.location))
            error=abs((te.location-nearest.location).dot(nearest.get_right_vector()))
            d=ctrl.driver
            if between and d.state in ('merge', 'settled'):
                axis = nearest.get_forward_vector()
                extent = bumper_interval(ego, te, te.location, axis)
                rear_end = bumper_interval(npc, n.get_transform(), te.location, axis)[1]
                lead_end = bumper_interval(lead, snap.find(lead.id).get_transform(), te.location, axis)[0]
                back, front = extent[0]-rear_end, lead_end-extent[1]
                if back <= 0 or front <= 0:
                    raise RuntimeError('Ego footprint outside the moving slot')
                if d.state != old:
                    required = rear_clearance(e.get_velocity().length())
                    print(f'SLOT {d.state}: npc spacing={lead_end-rear_end:.2f}, front={front:.2f}, '
                          f'back={back:.2f}, required={required:.2f}, speed={e.get_velocity().length()*3.6:.2f}, '
                          f'depth front={d.gap.front:.2f}, depth back={d.gap.back:.2f}', flush=True)
                    if back < required or lead_end-rear_end > 21 or not all(map(math.isfinite,(d.gap.front,d.gap.back))):
                        raise RuntimeError('Unverified compact slot or clearance')
            if pass_first:
                axis = nearest.get_forward_vector()
                extents = []
                for vehicle, pose in ((ego, te), (npc, n.get_transform())):
                    vertices = vehicle.bounding_box.get_world_vertices(pose)
                    projected = [(v-te.location).dot(axis) for v in vertices]
                    extents.append((min(projected), max(projected)))
                (ego_rear, ego_front), (npc_rear, npc_front) = extents
                overlap = min(ego_front, npc_front) - max(ego_rear, npc_rear)
                ve = e.get_velocity().length()*3.6
                vn = n.get_velocity().length()*3.6
                if case == 'ahead' and npc_rear > ego_front and ve-vn > 1. and vn > 5. and not witnessed:
                    witnessed = True
                    print(f'SLOW AHEAD: clear bumper distance={npc_rear-ego_front:.1f} m, speeds={ve:.1f}/{vn:.1f} km/h', flush=True)
                if overlap > 0 and abs(ve-vn) < 1.5 and min(ve,vn) > 10:
                    if parallel_since is None:
                        parallel_since = t
                    parallel_duration = max(parallel_duration, t-parallel_since)
                    if case == 'abreast' and not witnessed and parallel_duration >= 1.:
                        witnessed = True
                        print(f'ABREAST: body overlap={overlap:.1f} m, speeds={ve:.1f}/{vn:.1f} km/h', flush=True)
                else:
                    parallel_since = None
                if d.passing and not passing_last:
                    print(f'PASS ACCELERATION: speeds={ve:.1f}/{vn:.1f} km/h, overlap={overlap:.1f} m', flush=True)
                    if case == 'abreast' and not witnessed:
                        raise RuntimeError('No rolling matched-speed overlap before acceleration')
                passing_last = d.passing
                if d.state == 'merge' and old != 'merge' and (not witnessed or ego_rear-npc_front < rear_clearance(e.get_velocity().length())):
                    raise RuntimeError('Merge initiated before verified overtake and clearance')
                if d.state == 'observe' and observed is None and error < start.lane_width*.5:
                    raise RuntimeError('Left source lane before merge authorization')
            if d.state != old or t-last_log>2.:
                print(f'{side} {case} t={t-t0:.1f} state={d.state} actual_y={lateral:.2f} '
                      f'curve={d.lanes.curvature:.4f} paint={d.lanes.divider} slope={d.lanes.slope} gap={d.gap} rear_closing={d.rate:.2f} '
                      f'ego={e.get_velocity().length()*3.6:.1f} npc={n.get_velocity().length()*3.6:.1f} '
                      f'{d.reason} sensor={getattr(ctrl,"sensor_speed",None)} pedals={getattr(ctrl,"pedals",None)} age={t-last_image:.2f}',flush=True)
                last_log=t
            if d.state=='merge' and old!='merge':
                true_gap=(te.location-n.get_transform().location).dot(nearest.get_forward_vector())-ego.bounding_box.extent.x-npc.bounding_box.extent.x
                print(f'Independent bumper-gap check: {true_gap:.1f} m',flush=True)
                observed=(d.gap.back,d.rate,e.get_velocity().length()*3.6,n.get_velocity().length()*3.6)
            if d.state == 'merge':
                measured.append((t, e.get_velocity().length()*3.6, n.get_velocity().length()*3.6))
            elif d.state == 'return':
                measured.clear()
            old=d.state
            end = scoring_lane[-1]
            beyond_course = nearest is end and (te.location-end.location).dot(end.get_forward_vector()) > 0
            if contacts or beyond_course or t-t0>48 or error>6:
                raise RuntimeError(f'Unverified {side} {case}: contacts={contacts}, progress={along:.1f}, error={error:.2f}')
            if d.state=='settled':
                if observed is None or not math.isfinite(observed[0]) or error>.55 or abs(observed[0]-true_gap)>2.:
                    raise RuntimeError(f'Unverified target or rear detection: {observed}, error={error:.2f}')
                back,rate,ve,vn=observed
                times, ego_speeds, npc_speeds = np.asarray(measured).T
                duration = times[-1] - times[0]
                mean_speed = float(np.trapz(ego_speeds, times) / duration)
                mean_npc = float(np.trapz(npc_speeds, times) / duration)
                if (case=='slow' and mean_speed-mean_npc<2.) or (case=='matched' and abs(mean_speed-mean_npc)>2.):
                    raise RuntimeError(f'Traffic speed condition was not met: ego={ve}, npc={vn}')
                if abs(mean_speed-expected)>2.:
                    raise RuntimeError(f'{geometry} mean speed {mean_speed:.1f}, expected {expected}')
                print(f'PASS {geometry} mean={mean_speed:.1f} km/h {side} {case}: ego={ve:.1f} npc={vn:.1f} km/h, camera rear={back:.1f} m, '
                      f'closing={rate:.2f} m/s, final lateral error={error:.2f} m, contacts=0',flush=True)
                return


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sides',nargs='+',choices=['left','right'],default=['left','right'])
    parser.add_argument('--traffic',nargs='+',choices=['slow','matched','ahead','abreast','between'],default=['slow','matched'])
    parser.add_argument('--geometry',nargs='+',choices=['straight','corner'],default=['straight','corner'])
    args=parser.parse_args()
    if 'corner' in args.geometry and any(c in ('ahead', 'abreast', 'between') for c in args.traffic):
        parser.error('Use --geometry straight for passing with the 25 km/h limit')
    client=carla.Client('localhost',2000)
    client.set_timeout(8.)
    w=client.get_world()
    w.wait_for_tick(5.)
    ego=next(c.parent for c in w.get_actors().filter('sensor.camera.rgb')
             if c.attributes.get('role_name')=='rgb_front' and c.parent)
    road=w.get_map()
    planner=GlobalRoutePlanner(road,1.)
    rclpy.init()
    node=rclpy.create_node('optical_lane_change_demo')
    try:
        for side in args.sides:
            for geometry in args.geometry:
                occupied = [a.get_location() for a in w.get_actors().filter('vehicle.*') if a.id != ego.id]
                fixture = (curved_fixture(road, side, occupied) if geometry == 'corner'
                           else merge_fixture(road, planner, side, occupied))
                for case in args.traffic:
                    print('START', geometry, side, case, flush=True)
                    trial(w, ego, fixture, side, case, node, geometry)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__=='__main__':
    main()
