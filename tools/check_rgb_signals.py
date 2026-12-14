"""Exercise a signalized movement and verify it against the raw forward RGB image."""
import argparse
from collections import deque
from contextlib import ExitStack
import math
import time

import carla
import cv2
import numpy as np
import rclpy
from agents.navigation.local_planner import RoadOption
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image

from collision_avoidance_system.lane_geometry import coincides, lane_walk
from collision_avoidance_system.longitudinal_control import stop_line_gap
from collision_avoidance_system.stop_line_camera import painted_bar
from collision_avoidance_system.rgb_signal import find_signal, read_signal
from collision_avoidance_system.signal_timing import JunctionSignals
from demo_unsigned_turns import TurnTrial
from drive_to import drive
from junction_movements import movements


TOPIC = '/carla/hero/rgb_front/image'


def select_movement(road, network, direction, kind, origin):
    choices = []
    action = RoadOption.LEFT if direction == 'left' else RoadOption.STRAIGHT
    for move in movements(road, network):
        if move.action != action:
            continue
        lane = move.approach
        for approach, wp, line in network.stops_for(lane):
            if approach.yield_only or not coincides(wp.transform, lane.transform, 2.):
                continue
            if kind != 'any' and bool(approach.native) != (kind == 'native'):
                continue
            # Leave room to approach under the production driver, then clear the junction.
            if len(list(lane_walk(lane, 16, backward=True))) < 17:
                continue
            if len(list(lane_walk(move.departure, 12))) < 13:
                continue
            priority = (approach.plan != 'paired', origin.distance(line.location))
            choices.append((priority, move, approach, line))
    if not choices:
        raise RuntimeError(f'No {kind} signalized {direction} with sufficient approach and exit')
    return min(choices, key=lambda row: row[0])[1:]


class FrontObservation:
    def __init__(self, node, camera, centers, show):
        self.show = show
        self.hold_text = None
        if self.show:
            cv2.namedWindow('Front RGB - detected signal')
            cv2.moveWindow('Front RGB - detected signal', 40, 80)
        self.node = node
        self.camera = camera
        self.centers = np.asarray([(p.x, p.y, p.z, 1.) for p in centers]).T
        self.poses = deque(maxlen=24)
        self.image = None
        node.create_subscription(Image, TOPIC, self.receive, qos_profile_sensor_data)

    def receive(self, msg):
        self.image = msg
        if self.show and msg.encoding == 'bgra8':
            frame = np.ndarray((msg.height, msg.width, 4), np.uint8, buffer=msg.data,
                               strides=(msg.step, 4, 1))
            reading, box = find_signal(frame)
            display = cv2.cvtColor(frame, cv2.COLOR_BGRA2BGR)
            stripe = painted_bar(frame, float(self.camera.attributes['fov']))
            if stripe:
                distance, row = stripe
                half = int(msg.width * .5 * 1.15 / distance)
                cv2.line(display, (msg.width//2-half, row), (msg.width//2+half, row), (220, 40, 230), 2)
            if box:
                x, y, w, h = box
                cv2.rectangle(display, (x-2,y-2), (x+w+2,y+h+2), (255,210,70), 1)
                zoom = cv2.resize(frame[y:y+h,x:x+w,:3], (136,36), interpolation=cv2.INTER_NEAREST)
                display[-40:-4,-140:-4] = zoom
            label = 'Signal unclear'
            if reading:
                label = reading.through.upper() + (' + LEFT ARROW' if reading.left else
                                                   ' + AMBER' if reading.red_amber else '')
            cv2.putText(display, label, (12, msg.height-16), cv2.FONT_HERSHEY_SIMPLEX,
                        .65, (255,255,255), 2, cv2.LINE_AA)
            if self.hold_text:
                cv2.putText(display, self.hold_text, (10, 28), cv2.FONT_HERSHEY_SIMPLEX,
                            .62, (50, 245, 255), 2, cv2.LINE_AA)
            cv2.imshow('Front RGB - detected signal', display)
            cv2.waitKey(1)

    def on_tick(self, snap):
        actor = snap.find(self.camera.id)
        if actor:
            self.poses.append((snap.timestamp.elapsed_seconds, actor.get_transform()))

    def observe(self, snap):
        now = snap.timestamp.elapsed_seconds
        for _ in range(4):
            rclpy.spin_once(self.node, timeout_sec=0.)
        image = self.image
        poses = tuple(self.poses)
        if image is None or image.encoding != 'bgra8' or not poses:
            return None, ''
        stamp = image.header.stamp.sec + image.header.stamp.nanosec * 1.e-9
        exposure, tf = min(poses, key=lambda entry: abs(entry[0] - stamp))
        if abs(now - stamp) > .5 or abs(exposure - stamp) > .11:
            return None, ''
        x, y, z = (np.asarray(tf.get_inverse_matrix()) @ self.centers)[:3]
        if np.any(x < 1.):
            return None, ''
        focal = image.width / (2. * math.tan(math.radians(float(self.camera.attributes['fov'])) / 2.))
        uv = np.column_stack((image.width / 2. - .5 + focal*y/x,
                              image.height / 2. - .5 - focal*z/x))
        bgr = np.ndarray((image.height, image.width, 4), dtype=np.uint8,
                         buffer=image.data, strides=(image.step, 4, 1))[:, :, :3]
        reading = read_signal(bgr, uv)
        samples = []
        for u, v in uv.round().astype(int):
            if not (1 <= u < image.width-1 and 1 <= v < image.height-1):
                samples.append('out')
                continue
            patch = bgr[v-1:v+2, u-1:u+2]
            rgb = np.median(patch, axis=(0, 1))[::-1].astype(int)
            samples.append('/'.join(map(str, rgb)))
        return reading, ' '.join(samples)


class PaintRuler:
    """Independent downward RGB measurement for scoring only (never published)."""
    def __init__(self, world, ego):
        bp = world.get_blueprint_library().find('sensor.camera.rgb')
        for k, v in [('image_size_x', 320), ('image_size_y', 240), ('fov', 65), ('sensor_tick', .2)]:
            bp.set_attribute(k, str(v))
        bp.set_attribute('role_name', 'verification_paint_ruler')
        bumper = ego.bounding_box.location.x + ego.bounding_box.extent.x
        mount = carla.Transform(carla.Location(x=bumper+2.5, z=8.), carla.Rotation(pitch=-90.))
        self.sensor = world.spawn_actor(bp, mount, attach_to=ego)
        self.images = deque(maxlen=4)
        self.sensor.listen(self.images.append)

    def close(self):
        self.sensor.stop()
        self.sensor.destroy()

    def read(self, now):
        gaps = []
        for image in tuple(self.images):
            if not 0 <= now-image.timestamp <= 1.:
                continue
            pixels = np.frombuffer(image.raw_data, np.uint8).reshape(240, 320, 4)
            scale = 8.*math.tan(math.radians(32.5))/160
            # Each row spans the lane transversely. Require continuous, uniformly bright paint to reject
            # longitudinal arrows, zebra stripes and isolated white pixels.
            luminance = pixels[:,120:200,:3].mean(2)
            low, high = np.percentile(luminance, (8, 92), axis=1)
            rows = np.arange(38, 211)
            offset = round(.85/scale)
            excess = low[rows] - np.maximum(low[rows-offset], low[rows+offset])
            hits = rows[(excess > 10) & (low[rows] > 75) & (high[rows]-low[rows] < 23)]
            for group in reversed(np.split(hits, np.flatnonzero(np.diff(hits)>1)+1)):
                if len(group) < 2 or len(group)*scale > .85:
                    continue
                gap = 2.5 - (group[-1]+.5-119.5)*scale
                if -.4 < gap < 4.:
                    gaps.append(gap)
                    break
        if len(gaps) >= 2 and max(gaps)-min(gaps) <= .09:
            return float(np.median(gaps))
        return None


class SignalTrial(TurnTrial):
    def __init__(self, move, direction, line, observer, ruler=None):
        self.ruler = ruler
        self.paint_plane = None
        super().__init__(move, None)
        self.direction = direction
        self.line = line
        self.observer = observer
        self.hold_since = None
        self.held = self.crossed = False
        self.last_report = -math.inf

    def observe(self, snap, ego, events):
        now = snap.timestamp.elapsed_seconds
        car = snap.find(ego.id)
        gap = stop_line_gap(car.get_transform(), ego.bounding_box, self.line)
        map_gap = gap
        if self.ruler is not None:
            gap = (stop_line_gap(car.get_transform(), ego.bounding_box, self.paint_plane)
                   if self.paint_plane is not None else math.nan)
        speed = car.get_velocity().length()
        reading, rgb = self.observer.observe(snap)
        permit = reading and (reading.left if self.direction == 'left' else reading.through == 'green')
        if now - self.last_report > 5. and not self.crossed:
            print(f'map gap={map_gap:.2f} m speed={speed*3.6:.1f} km/h image={reading} RGB={rgb}', flush=True)
            self.last_report = now
        if (reading is not None and not permit and reading.through != 'amber'
                and speed < .02 and (self.ruler is not None or 0 < gap < 3.)):
            if self.hold_since is None:
                self.hold_since = now
            if now - self.hold_since >= 1. and not self.held:
                if self.ruler is not None:
                    actual = self.ruler.read(now)
                    if actual is None:
                        return super().observe(snap, ego, events)
                    self.observer.hold_text = f'Stopped: bumper to paint {actual:.2f} m'
                    print(f'PAINT RULER: bumper to near paint edge {actual:.2f} m (overhead RGB); '
                          f'map reference {map_gap:.2f} m', flush=True)
                    if not 0 < actual < 1.5:
                        raise RuntimeError(f'Bumper outside stopping tolerance: {actual:.2f} m')
                    pose = car.get_transform()
                    forward = pose.get_forward_vector()
                    front = max((v-pose.location).dot(forward)
                                for v in ego.bounding_box.get_world_vertices(pose))
                    self.paint_plane = carla.Transform(pose.location+forward*(front+actual), pose.rotation)
                    gap = actual
                print(f'HOLD {self.direction}: {gap:.2f} m before line, '
                      f'{speed*3.6:.2f} km/h, {reading}, lens RGB={rgb}', flush=True)
                self.held = True
        else:
            self.hold_since = None
        if gap <= 0 and not self.crossed:
            if not self.held or not permit:
                raise RuntimeError(f'Entry without observed RGB hold and permit: '
                                   f'held={self.held}, image={reading}, RGB={rgb}')
            self.crossed = True
            print(f'ENTRY {self.direction}: {speed*3.6:.2f} km/h, {reading}, lens RGB={rgb}', flush=True)
        return super().observe(snap, ego, events)


def run(direction, kind, show=False, near=None, measure_paint=False):
    client = carla.Client('localhost', 2000)
    client.set_timeout(12.)
    world = client.get_world()
    world.wait_for_tick(8.)
    camera = next(sensor for sensor in world.get_actors().filter('sensor.camera.rgb')
                  if sensor.attributes.get('role_name') == 'rgb_front' and sensor.parent
                  and sensor.parent.attributes.get('role_name') == 'hero')
    ego = camera.parent
    road = world.get_map()
    network = JunctionSignals(world, road)
    move, approach, line = select_movement(road, network, direction, kind, carla.Location(*near) if near else ego.get_location())
    if near and math.hypot(line.location.x-near[0], line.location.y-near[1]) > 1.:
        raise RuntimeError("Requested trial approach was not found")
    print(f'RUN {direction}, {"native" if approach.native else "virtual"} site '
          f'({line.location.x:.1f}, {line.location.y:.1f}), raw sensor {camera.id}', flush=True)
    with ExitStack() as cleanup:
        node = rclpy.create_node('rgb_signal_verifier')
        cleanup.callback(node.destroy_node)
        observer = FrontObservation(node, camera, network.signal_face(approach), show)
        cleanup.callback(world.remove_on_tick, world.on_tick(observer.on_tick))
        ruler = PaintRuler(world, ego) if measure_paint else None
        if ruler:
            cleanup.callback(ruler.close)
        trial = SignalTrial(move, direction, line, observer, ruler)
        # Confirm that the tested image was published by CARLA's camera bridge.
        until = time.monotonic() + 8.
        publishers = set()
        while publishers != {'carla_ros_bridge'} and time.monotonic() < until:
            rclpy.spin_once(node, timeout_sec=.1)
            publishers = {p.node_name for p in node.get_publishers_info_by_topic(TOPIC)}
        if publishers != {'carla_ros_bridge'}:
            raise RuntimeError(f'Unexpected raw RGB publishers: {publishers}')
        sensor = world.spawn_actor(world.get_blueprint_library().find('sensor.other.collision'),
                                   carla.Transform(), attach_to=ego)
        cleanup.callback(sensor.destroy)
        sensor.listen(lambda event: trial.contacts.append(event.other_actor.type_id))
        cleanup.callback(sensor.stop)
        start = trial.route[0][0].transform
        start.location += carla.Location(z=.3)
        ego.apply_control(carla.VehicleControl(brake=1.))
        ego.set_simulate_physics(False)
        try:
            ego.set_transform(start)
            ego.set_target_velocity(carla.Vector3D())
            ego.set_target_angular_velocity(carla.Vector3D())
            world.wait_for_tick(8.)
        finally:
            ego.set_simulate_physics(True)
        # An initial red could be about to end. Observe a complete transition
        # before letting the production driver approach the line.
        start_time = world.get_snapshot().timestamp.elapsed_seconds
        last = -math.inf
        saw_permission = False
        last_other_aspect = -math.inf
        red_since = None
        while True:
            snap = world.wait_for_tick(8.)
            reading, rgb = observer.observe(snap)
            now = snap.timestamp.elapsed_seconds
            if now-last >= 10.:
                print(f'Staging from front image: {reading}, lens RGB={rgb}', flush=True)
                last = now
            if reading and now - start_time >= 1.:
                if reading.left or reading.through == 'green':
                    saw_permission = True
                if reading.left or reading.red_amber or reading.through != 'red':
                    last_other_aspect = now
                    red_since = None
                elif saw_permission and now - last_other_aspect <= 2.:
                    if red_since is None:
                        red_since = now
                    elif now - red_since >= .8:
                        print(f'Fresh red confirmed from front image, lens RGB={rgb}', flush=True)
                        break
            if reading is None:
                red_since = None
            if now - start_time > 210.:
                raise RuntimeError('No verified transition to a fresh red on this approach')
        drive(client, trial.goal, False, trial)
        if not all((trial.crossed, trial.finished, trial.saw_exit)) or trial.contacts:
            raise RuntimeError(f'Left the route or failed to finish; contacts={trial.contacts}')
        print(f'PASS {direction}: RGB hold, authorized entry, correct exit, zero contacts.', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('direction', choices=('straight', 'left'))
    parser.add_argument('--site', choices=('virtual', 'native', 'any'), default='any')
    parser.add_argument('--show', action='store_true', help='Show live RGB detection, without recording')
    parser.add_argument('--near', nargs=2, type=float, metavar=('X', 'Y'), help='Replay a specific approach')
    parser.add_argument('--measure-paint', action='store_true', help='Independently measure the physical paint at standstill')
    args = parser.parse_args()
    rclpy.init()
    try:
        run(args.direction, args.site, args.show, args.near, args.measure_paint)
    finally:
        rclpy.try_shutdown()
