import rclpy
from rclpy.node import Node

from collections import deque
from geometry_msgs.msg import PointStamped
from sensor_msgs.msg import Image
from collision_avoidance_system.camera_clearance import observe
from collision_avoidance_system.queue_camera import QueueCamera
from collision_avoidance_system.pedestrian_tracking import PedestrianTracker
from collision_avoidance_system.path_tracking import tracking_target
from cv_bridge import CvBridge, CvBridgeError
from carla_msgs.msg import CarlaEgoVehicleControl, CarlaEgoVehicleStatus

from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
from std_msgs.msg import Float64, Bool, UInt8
from nav_msgs.msg import Path, Odometry

import cv2
import numpy as np
import math
import time
import carla
from collision_avoidance_system.longitudinal_control import (
    LongitudinalControl, approach_speed, interpolate_route_speed, turn_speed_profile,
)
from collision_avoidance_system.left_turn_signal import LeftTurnSignals
from collision_avoidance_system.left_turn_camera import LeftTurnCamera
from collision_avoidance_system.stop_line_camera import StopLineCamera
from collision_avoidance_system.front_signal import FrontSignalCamera
from collision_avoidance_system.right_turn_depth import RightTurnDepth
from carla_common.transforms import ros_pose_to_carla_transform
from collision_avoidance_system.sarround_monitor import SarroundMonitor
from collision_avoidance_system.signal_timing import JunctionSignals

LINE_SEARCH_KMH = 6.0
BRAKE_LIGHT = int(carla.VehicleLightState.Brake)
TURN_LIGHTS = int(carla.VehicleLightState.LeftBlinker) | int(carla.VehicleLightState.RightBlinker)

class CollisionMonitorControl(Node):
    def __init__(self):
        super().__init__('collision_monitor_control')
        
        self.img_rgb = None
        self.spd = None
        self.speed_limit = 25.0  # km/h on the lab course
        self.indicator_bits = None
        self.create_subscription(UInt8, '/carla/hero/indicator_request', self.indicator_callback,
                                 QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        
        self.external_control = False
        self.external_brake = 0.
        self.create_subscription(Bool, '/carla/hero/vehicle_control_manual_override',
                                 self.override_callback, QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.create_subscription(CarlaEgoVehicleControl, '/carla/hero/vehicle_control_cmd_manual',
                                 self.external_command_callback, 1)

        #create speed command publisher
        qos_profile = QoSProfile(depth=10,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.control_speed_publisher = self.create_publisher(Float64, '/carla/hero/speed_command',qos_profile)


        #monitor and alert module
        show_detection = self.declare_parameter('show_detection', False).value
        self.monitor_module = SarroundMonitor(40.0, show_detection)

        #cv bridge for msg to cv image conversion
        self.cvbridge = CvBridge()
        
        #create subscriber for speed
        self.subscription_spd =self.create_subscription(
            CarlaEgoVehicleStatus,
            '/carla/hero/vehicle_status',
            self.vehicle_speed_callback,
            10
        )        

        self.signal_camera = None
        self.last_signal_report = None
        if show_detection:
            self.create_subscription(Image, '/carla/hero/rgb_front/image', self.image_callback_rgb,
                                     QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT))

        self.front_sensors = []
        self.images = [deque(maxlen=8), deque(maxlen=8)]
        self.last_observation = None
        self.camera_limits = deque([0.0], maxlen=3)
        self.camera_emergency = False
        self.pedestrian_braking = False
        self.speed_samples = deque(maxlen=64)
        self.stopped = False
        self.applied_brake = 0.
        self.people = PedestrianTracker()
        self.queue = QueueCamera()
        camera_qos = QoSProfile(depth=2, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.create_subscription(Image, '/carla/hero/rgb_front/image', lambda msg: self.queue.rgb.append(msg), camera_qos)
        self.create_subscription(Image, '/carla/hero/depth_front_normal/image', lambda msg: self.queue.depth.append(msg), camera_qos)
        self.anchor = None
        self.blocked_since = 0.
        self.obstacle_pub = self.create_publisher(PointStamped, '/destination_driver/obstacle', 1)
        self.obstacle_mode = None

        self.carla_world = None
        self.ego = None
        self.red_light = False
        self.carla_client = None
        self.next_carla_retry = 0.0
        self.carla_map = None
        self.signals = None
        self.left_limit = math.inf
        self.left_signals = None
        self.left_camera = LeftTurnCamera()
        self.left_camera_status = None
        self.junction_braking = False
        self.right_turn = None
        self.right_depth = RightTurnDepth()
        self.turn_odometry = deque(maxlen=24)
        self.signal_time = 0.
        self.route_positions = []
        self.route_changed = True
        self.signal_stops = []
        self.holding_signal = None
        self.cleared_signal = None
        self.signal_gap = None
        self.signal_search = None
        self.search_started = 0.
        self.search_entry_speed = 0.
        self.signal_speed = 0.
        self.aeb_active = False
        self.last_emergency_time = -math.inf
        self.indicators_before_emergency = None
        self.desired_speed = 0.0
        self.odometry_time = None
        self.control_time = None
        self.longitudinal = LongitudinalControl()
        self.vehicle_control_publisher = self.create_publisher(
            CarlaEgoVehicleControl, '/carla/hero/vehicle_control_cmd', 10)
        self.planner_control_subscription = self.create_subscription(
            CarlaEgoVehicleControl, '/carla/hero/planner_control_cmd', self.planner_control_callback, 10)

        #--- added: slow down only when the planned route turns ---
        self.yield_limit_until = 0.0
        self.create_subscription(Bool, '/carla/hero/yield_for_merge', self.yield_callback, 1)
        self.turn_speed = 12.0      # km/h while turning
        self.path_xy = []
        self.path_remaining = []
        self.path_speeds = []
        self.path_idx = 0
        self.path_acquired = False
        self.steer = 0.0
        self.heading = 0.0
        self.ego_xy = None
        self.turning = False
        self.subscription_path = self.create_subscription(
            Path, '/carla/hero/waypoints', self.path_callback,
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.subscription_odom = self.create_subscription(
            Odometry, '/carla/hero/odometry', self.odom_callback, 2)

        #timer for monitoring
        self.timer =self.create_timer(0.1,self.timer_callback)

    def yield_callback(self, msg):
        self.yield_limit_until = time.monotonic() + 1.0 if msg.data else 0.0

    def path_callback(self, msg):
        if not msg.poses:
            self.queue.reset()
            self.signal_search = None
            self.cleared_signal = None
            if self.signal_camera is not None:
                self.line_camera.reset()
        self.anchor = None
        # A start can relocate the car. Wait for fresh odometry on initial
        # acquisition, but track a connected replacement immediately in motion.
        if not self.path_xy or not msg.poses:
            self.path_odom_stamp = self.odometry_time
        if not msg.poses:
            self.pedestrian_braking = False
            self.desired_speed = self.steer = 0.0
            self.people.tracks.clear()
        self.route_positions = [carla.Location(p.pose.position.x, -p.pose.position.y, p.pose.position.z) for p in msg.poses]
        self.route_changed = True
        self.path_xy = [(p.pose.position.x, p.pose.position.y) for p in msg.poses]
        self.path_remaining = [0.] * len(self.path_xy)
        for i in range(len(self.path_xy) - 2, -1, -1):
            self.path_remaining[i] = self.path_remaining[i + 1] + math.dist(self.path_xy[i], self.path_xy[i + 1])
        self.path_speeds = turn_speed_profile(self.path_xy, self.speed_limit, self.turn_speed)
        self.path_idx = 0
        self.path_acquired = False
        if (self.ego_xy is not None and self.odometry_time != self.path_odom_stamp
                and self.path_xy):
            target = tracking_target(self.path_xy, (*self.ego_xy, self.heading), 0, False, 3.)
            if target is not None:
                self.path_idx, _ = target
                self.path_acquired = True

    def odom_callback(self, msg):
        self.ego_xy = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        q = msg.pose.pose.orientation
        self.heading = math.atan2(2*(q.w*q.z + q.x*q.y), 1-2*(q.y*q.y + q.z*q.z))
        stamp = msg.header.stamp
        self.odometry_time = stamp.sec + stamp.nanosec * 1e-9
        self.turn_odometry.append((self.odometry_time, ros_pose_to_carla_transform(msg.pose.pose)))

    def close_cameras(self):
        if self.signal_camera is not None:
            self.signal_camera.close()
            self.signal_camera = None
        for sensor in self.front_sensors:
            if sensor.is_alive and sensor.is_listening:
                sensor.stop()
        self.front_sensors.clear()
        self.images = [deque(maxlen=8), deque(maxlen=8)]
        self.people.tracks.clear()

    def camera_speed(self):
        if self.ego is None or self.ego_xy is None:
            self.pedestrian_braking = False
            return 0., False
        if not self.front_sensors:
            names = ('semantic_segmentation_front_normal','depth_front_normal')
            sensors = {s.attributes.get('role_name'):s for s in self.carla_world.get_actors().filter('sensor.camera.*')
                       if s.parent and s.parent.id == self.ego.id}
            if not all(name in sensors for name in names):
                self.pedestrian_braking = False
                return 0., False
            for name, queue in zip(names,self.images):
                sensor = sensors[name]
                self.front_sensors.append(sensor)
                sensor.listen(queue.append)
            self.fov = float(self.front_sensors[1].attributes['fov'])
        # Pair the original camera images before ROS transport. Their capture
        # transforms map surfaces into world coordinates even as the car moves.
        semantics = {image.frame:image for image in tuple(self.images[0])}
        depth = next((image for image in reversed(tuple(self.images[1])) if image.frame in semantics), None)
        now = self.carla_world.get_snapshot().timestamp.elapsed_seconds
        image = semantics.get(depth.frame) if depth is not None else None
        if (image is None or now - depth.timestamp > .6
                or (image.width, image.height) != (depth.width, depth.height)):
            self.pedestrian_braking = False
            self.camera_limits.clear()
            self.camera_limits.append(0.)
            self.anchor = None
            return 0., False
        if depth.frame == self.last_observation:
            return min(self.camera_limits), self.camera_emergency
        self.last_observation = depth.frame
        self.image_time = depth.timestamp
        shape = (depth.height,depth.width,4)
        bgra = np.frombuffer(depth.raw_data,np.uint8).reshape(shape)
        metres = (bgra[:,:,2].astype(np.float32)+256.*bgra[:,:,1]+65536.*bgra[:,:,0])*(1000./16777215)
        tags = np.frombuffer(image.raw_data,np.uint8).reshape(shape)[:,:,2]
        box = self.ego.bounding_box
        focal = depth.width/(2*math.tan(math.radians(self.fov)/2))
        ego_z = self.ego.get_location().z
        obs = observe(tags, metres, focal, np.asarray(depth.transform.get_matrix()),
                      (*self.ego_xy,self.heading), self.path_xy[max(0,self.path_idx-1):self.path_idx+90],
                      box.location.x+box.extent.x, box.extent.y,
                      (ego_z + .18, ego_z + box.location.z + box.extent.z))
        if self.monitor_module.show_detection and self.img_rgb is not None:
            image.convert(carla.ColorConverter.CityScapesPalette)
            color = np.frombuffer(image.raw_data,np.uint8).reshape(shape)[:,:,:3]
            self.monitor_module.monitor_and_alert(((self.img_rgb,metres,color),self.spd))
        limit = self.speed_limit
        mode = 'clear'
        self.pedestrian_braking = False
        person_emergency = False
        person_gap = math.inf
        if not obs.valid:
            limit, mode = 0., 'waiting for camera and path'
            self.anchor = None
        else:
            person_limit, person_emergency, person_gap = self.people.update(
                obs.people, self.image_time, self.spd, box.extent.y, max(0., now-self.image_time))
            if obs.people and not math.isfinite(person_limit):
                mode = 'pedestrian outside conflict path'
            if obs.roadside:
                limit, mode = 9., 'passing roadside object'
            in_left_turn = False
            if math.isfinite(obs.vehicle):
                turn = self.left_signals.active
                if turn is not None:
                    surface = carla.Location(obs.surface[0], -obs.surface[1], ego_z)
                    in_left_turn = any(point.distance(surface) <= box.extent.y + 1.5
                                       for point in turn.movement)
                # A closer or off-axis hazard still gets its own safety limit.
                # The queue range and release permission come from the image pair.
                other_vehicle = obs.vehicle + 1.2 < self.queue.distance
                if not self.queue.active or other_vehicle:
                    reserve = 3.0 if in_left_turn or self.queue.active else 16.0
                    limit = min(limit, approach_speed(obs.vehicle - reserve))
                mode = 'vehicle in path'
            if math.isfinite(obs.structure):
                limit = min(limit, approach_speed(obs.structure - 3.))
                mode = 'structure in path'
            if person_limit <= limit or person_emergency:
                self.pedestrian_braking = person_emergency or person_limit < self.spd
                limit = min(limit, person_limit)
                mode = 'pedestrian emergency' if person_emergency else 'yielding to pedestrian'
            if obs.surface is None or person_gap < 28 or in_left_turn or self.queue.active:
                self.anchor = None
            elif self.anchor is None or math.dist(self.anchor, obs.surface) > .9:
                self.anchor, self.blocked_since = obs.surface, self.image_time
            elif self.image_time-self.blocked_since >= 3 and obs.vehicle < 35:
                msg = PointStamped()
                msg.header.frame_id = 'map'
                msg.header.stamp = self.get_clock().now().to_msg()
                msg.point.x, msg.point.y = obs.surface
                self.obstacle_pub.publish(msg)
        braking = (self.spd/3.6)**2/6 + self.spd/12
        self.camera_emergency = (obs.vehicle < max(.9, braking) or person_emergency
                                 or obs.structure < max(2., braking)
                                 or (obs.structure < 4.5 and self.spd < 2.))
        self.camera_limits.append(limit)
        if mode != self.obstacle_mode:
            observed_gap = min((p.gap for p in obs.people), default=math.inf)
            self.get_logger().info(f'Front camera: {mode}, vehicle gap={obs.vehicle:.1f}, '
                                   f'pedestrian gap={person_gap if math.isfinite(person_gap) else observed_gap:.1f}, '
                                   f'structure gap={obs.structure:.1f} m, '
                                   f'speed={self.spd:.1f}, limit={limit:.1f} km/h')
            self.obstacle_mode = mode
        return min(self.camera_limits), self.camera_emergency

    def planner_control_callback(self, command):
        if getattr(self, "external_control", False):
            return
        if self.spd is None or self.odometry_time is None:
            return
        elapsed = 0.05 if self.control_time is None else self.odometry_time - self.control_time
        self.control_time = self.odometry_time
        target = None
        if (self.ego_xy is not None and self.path_xy and
                self.odometry_time != self.path_odom_stamp):
            target = tracking_target(self.path_xy, (*self.ego_xy, self.heading), self.path_idx,
                                     self.path_acquired, min(7., 3. + self.spd / 7))
        if target is None:
            self.steer = 0.
            self.longitudinal.effort = 0.
            command.throttle, command.brake, command.steer = 0., 1., 0.
            self.vehicle_control_publisher.publish(command)
            return
        self.path_idx, desired = target
        self.path_acquired = True
        if self.queue.controls_launch:
            target_speed = 0. if self.aeb_active else self.desired_speed
            command.throttle, command.brake = self.queue.pedals(target_speed)
            self.longitudinal.effort = command.throttle - command.brake
        elif self.stopped and self.desired_speed == 0. and not self.aeb_active:
            command.throttle = 0.
            command.brake = max(command.brake, .35)
            self.longitudinal.effort = -command.brake
        else:
            command.throttle, command.brake = self.longitudinal.step(
                command.throttle, command.brake, self.spd, self.desired_speed, elapsed,
                emergency=self.aeb_active, signal_approach=self.red_light or self.junction_braking,
                stop_gap=self.signal_gap if self.red_light else None,
                seeking_line=(self.red_light and self.signal_search is not None
                              and self.signal_search is self.holding_signal
                              and self.desired_speed == self.signal_speed
                              and self.signal_speed >= LINE_SEARCH_KMH))
        change = 1.6 * max(0.0, min(.2, elapsed))
        self.steer += max(-change, min(change, desired - self.steer))
        command.steer = self.steer
        self.vehicle_control_publisher.publish(command)

    def turn_speed_limit(self):
        if self.ego_xy is None or not self.path_xy:
            return self.speed_limit
        return interpolate_route_speed(self.ego_xy, self.path_xy, self.path_speeds, self.path_idx)

    def inspect_left(self, turn, first_point):
        try:
            status = self.left_camera.status_for(self.carla_world, self.ego, turn, first_point,
                                                 self.turn_odometry, self.signal_time)
        except RuntimeError as exc:
            self.left_camera.close()
            self.get_logger().warning(f'Left turn camera unavailable: {exc}', throttle_duration_sec=3.)
            status = 'waiting for camera'
        if self.left_camera_status != status:
            self.get_logger().info(f'Left turn camera: {status}')
        self.left_camera_status = status
        return status

    def measured_gap(self, junction):
        return self.line_camera.gap(junction, self.signal_camera.frames, self.turn_odometry, self.signal_time)

    def read_signal(self, light):
        reading = self.signal_camera.observe(self.signal_time)
        report = (light, reading)
        if self.last_signal_report != report:
            label = str(reading) if reading is not None else f'unreadable ({self.signal_camera.reason})'
            self.get_logger().info(f'Front RGB signal: {label}')
            self.last_signal_report = report
        return reading

    def has_left_arrow(self, light):
        reading = self.read_signal(light)
        return reading is not None and reading.left

    def check_red_light(self):
        try:
            if self.carla_world is None:
                now = time.monotonic()
                if now < self.next_carla_retry:
                    return False
                self.next_carla_retry = now + 2.0
                self.carla_client = carla.Client('localhost', 2000)
                self.carla_client.set_timeout(2.0)
                world = self.carla_client.get_world()
                world.wait_for_tick(2.0)
                camera = next((cam for cam in world.get_actors().filter('sensor.camera.rgb')
                               if cam.attributes.get('role_name') == 'rgb_front' and cam.parent
                               and cam.parent.attributes.get('role_name') == 'hero'), None)
                if camera is None:
                    return False
                ego = camera.parent
                self.signal_camera = FrontSignalCamera(camera)
                self.line_camera = StopLineCamera(float(camera.attributes['fov']),
                                                  ego.bounding_box.location.x + ego.bounding_box.extent.x)
                self.carla_world = world
                self.ego = ego
                self.carla_map = world.get_map()
                self.signals = JunctionSignals(self.carla_world, self.carla_map, survey_lines=False)
                self.left_signals = LeftTurnSignals(self.carla_map, None)
                self.signal_stops = self.signals.stops
                self.route_changed = True
                self.get_logger().info(f'Junction signals ready: {len(self.signals.approaches)} approaches, '
                                       f'{len(self.signals.native)} native lights')
            now = self.carla_world.get_snapshot().timestamp.elapsed_seconds
            self.signal_time = now
            if self.spd is None:
                return False
            if self.route_changed:
                self.left_signals.set_route(self.route_positions, self.signal_stops)
                self.route_changed = False
            self.right_turn = self.left_signals.right_turn_at(self.path_idx)
            transform = self.ego.get_transform()
            if self.right_turn:
                self.left_signals.active = None
                self.left_limit = math.inf
            else:
                self.left_limit = self.left_signals.update(transform, self.ego.bounding_box, self.path_idx,
                                                           now, self.get_logger().info, self.inspect_left,
                                                           self.has_left_arrow, self.measured_gap)
            if self.left_signals.active is None and self.left_camera_status is not None:
                self.left_camera.close()
                self.left_camera_status = None
            # A turn uses its own movement signal. A red through lamp on the
            # same approach must never re-latch the straight-ahead brake.
            exempt = set(self.right_turn.lights if self.right_turn else ())
            if self.left_signals.active:
                exempt.update(self.left_signals.active.lights)
            # Remember passage for this approach even if the lamp or the
            # tracked line disappears for a frame in the intersection.
            if self.cleared_signal is not None:
                _, crossing_pose = self.cleared_signal
                travel = transform.location - crossing_pose.location
                if travel.length() > 40. or travel.dot(crossing_pose.get_forward_vector()) < -1.:
                    self.cleared_signal = None
            self.holding_signal = None
            previous_gap = self.signal_gap
            self.signal_gap = None
            lane = self.carla_map.get_waypoint(transform.location)
            candidates = []
            if lane is not None:
                stopping_distance = max(32.0, (self.spd / 3.6) ** 2 / 1.5 + 18.0)
                forward = transform.get_forward_vector()
                route = self.path_xy[self.path_idx:self.path_idx + 110]
                lane_lights = {a for a, _, _ in self.signals.stops_for(lane)}
                for light, stop, stop_pose in self.signal_stops:
                    if light in exempt or light.yield_only:
                        continue
                    offset = stop_pose.location - transform.location
                    distance = offset.x * forward.x + offset.y * forward.y
                    if not (-1.0 <= distance <= stopping_distance and offset.length() <= stopping_distance + 4.0):
                        continue
                    stop_forward = stop_pose.get_forward_vector()
                    if forward.x * stop_forward.x + forward.y * stop_forward.y < 0.65:
                        continue
                    same_lane = light in lane_lights
                    on_route = any(
                        math.hypot(x - stop_pose.location.x, y + stop_pose.location.y) < 1.8
                        for x, y in route
                    )
                    if same_lane or on_route:
                        candidates.append((distance, light))
                if candidates:
                    distance, light = min(candidates, key=lambda candidate: candidate[0])
                    if self.cleared_signal is not None and self.cleared_signal[0] is light:
                        return False
                    gap = self.measured_gap(light)
                    if gap is not None and gap < 0.:
                        self.cleared_signal = light, transform
                        return False
                    reading = self.read_signal(light)
                    if reading is None or reading.through in ('red', 'amber'):
                        self.holding_signal = light
                        self.signal_gap = gap
                        self.signal_speed = approach_speed(gap) if gap is not None else 0.
                        if reading is not None and reading.through == 'amber':
                            self.signal_search = None
                        # Keep searching under the restrictive aspect if the housing
                        # becomes ambiguous but the RGB camera is still delivering images.
                        # Never infer permission to cross from a previous reading.
                        frames = tuple(self.signal_camera.frames)
                        live_image = any(0. <= now - image.timestamp <= .45 for image in frames)
                        search_red = reading is not None and reading.through == 'red'
                        if gap is None and (search_red or (self.signal_search is light and live_image)):
                            # Search only with fresh odometry.
                            # The junction entrance bounds blind travel. It is not a paint measurement.
                            if self.turn_odometry and abs(now - self.turn_odometry[-1][0]) <= .65:
                                bumper = self.ego.bounding_box.location.x + self.ego.bounding_box.extent.x
                                self.signal_speed = approach_speed(distance - bumper - 1.)
                                if self.signal_search is not light:
                                    self.search_started, self.search_entry_speed = now, self.spd
                                    self.get_logger().info(f'Red: searching for RGB stop line, entrance {distance:.1f} m')
                                self.signal_search = light
                        if self.signal_search is light:
                            # Decelerate into the crawl at 0.5 m/s² instead of giving
                            # the planner a step from cruising speed to walking speed.
                            elapsed = max(0., now - self.search_started)
                            crawl = max(LINE_SEARCH_KMH, self.search_entry_speed - 1.8 * elapsed)
                            self.signal_speed = min(crawl, self.signal_speed)
                        if gap is not None and previous_gap is None:
                            self.get_logger().info(f'RGB stop line acquired: bumper gap {gap:.2f} m')
                        return True

            self.signal_search = None
            # Keep the optical anchor through brief approach-association gaps
            # while the paint is below the hood.
            if not self.right_turn and self.left_signals.active is None and not candidates:
                last_pose = self.line_camera.last_pose
                if last_pose is not None and transform.location.distance(last_pose) > 4.:
                    self.line_camera.reset()
            return False
        except RuntimeError:
            self.left_camera.close()
            self.left_camera_status = None
            self.left_limit = 0.
            self.right_depth.close()
            self.close_cameras()
            self.ego = None
            self.carla_world = None
            self.last_signal_report = None
            self.signals = None
            self.signal_search = None
            self.cleared_signal = None
            self.holding_signal = None
            self.signal_gap = None
            return False

    #call back for timer
    def timer_callback(self,):
        if getattr(self, "external_control", False):
            if self.ego is None:
                self.check_red_light()  # Establish the output vehicle handle.
            return
        turn_limit = self.turn_speed_limit()
        was_following = self.queue.following
        was_waiting = self.queue.wait_gap is not None
        self.queue.poll()
        optical_launch = self.queue.controls_launch
        if (optical_launch and self.left_signals is not None and not self.route_changed
                and self.left_signals.active is None and self.right_turn is None):
            # On a through route no simulator signal or map lookup is needed
            # while the image pair owns the stopped-queue manoeuvre.
            self.signal_gap = None
            self.signal_speed = 0.
            red = not self.queue.green_visible
        else:
            self.right_turn = None
            red = self.check_red_light()
        if self.spd is not None:
            if self.queue.wait_gap is not None and not was_waiting:
                self.get_logger().info(f'RGB/depth queue hold: lens range={self.queue.distance:.2f} m')
            if self.queue.following and not was_following:
                self.get_logger().info(f'RGB green and receding depth surface: lens range={self.queue.distance:.2f} m, '
                                       f'exposure={self.queue.last_stamp:.2f}')
            if optical_launch:
                # The standstill/restart command and close-quarters obstacle veto
                # use the camera pair, including fresh optical green permission.
                limit = min(6., self.queue.limit)
                collision_possible = self.queue.blocked
                self.pedestrian_braking = self.queue.blocked
                self.anchor = None
            else:
                limit, collision_possible = self.camera_speed()
                limit = min(limit, self.queue.limit)
            speed_msg = Float64()
            speed_msg.data = min(limit, self.speed_limit, self.spd+10)
            #--- added: red traffic light -> stop ---
            if red != self.red_light:
                self.red_light = red
                self.get_logger().info('Through signal hold applied' if red else 'Through signal hold released')
            if red:
                speed_msg.data = min(speed_msg.data, self.signal_speed)

            #--- added: slow down only for turns on the route ---
            if self.ego is not None and self.left_signals is not None:
                prior = self.right_depth.status
                try:
                    right_limit = self.right_depth.limit(self.carla_world, self.carla_map, self.ego, self.right_turn,
                                                         self.turn_odometry, self.signal_time, self.measured_gap)
                except RuntimeError as exc:
                    self.right_depth.close()
                    right_limit = 0. if self.right_turn else math.inf
                    self.get_logger().warning(f'Right turn depth unavailable: {exc}', throttle_duration_sec=3.)
                if self.right_depth.status != prior:
                    self.get_logger().info(f'Right turn depth: {self.right_depth.status}')
                speed_msg.data = min(speed_msg.data, right_limit)
                self.junction_braking = math.isfinite(self.left_limit) or math.isfinite(right_limit)
                speed_msg.data = min(speed_msg.data, self.left_limit)
            turning = turn_limit < self.speed_limit - 0.5
            if turning != self.turning:
                self.turning = turning
                self.get_logger().info('TURN: APPROACH' if turning else 'TURN: CLEAR')
            speed_msg.data = min(speed_msg.data, turn_limit)
            if self.ego_xy and self.path_remaining:
                endpoint_gap = self.path_remaining[self.path_idx] + math.dist(self.ego_xy, self.path_xy[self.path_idx])
                speed_msg.data = min(speed_msg.data, approach_speed(endpoint_gap))

            aeb = not self.stopped and (collision_possible or (self.aeb_active and self.spd > .5))
            if aeb != self.aeb_active:
                self.get_logger().info('AEB: BRAKE' if aeb else 'AEB: CLEAR')
                if aeb:
                    if self.speed_samples:
                        self.last_emergency_time = self.speed_samples[-1][0]
                    self.apply_lights(self.applied_brake, hazard=True)
            self.aeb_active = aeb
            if collision_possible or aeb:
                speed_msg.data = 0.0
            if time.monotonic() < self.yield_limit_until:
                speed_msg.data = min(speed_msg.data, 11.0)
            self.desired_speed = speed_msg.data
            self.control_speed_publisher.publish(speed_msg)

    def override_callback(self, msg):
        if self.external_control == msg.data:
            return
        self.external_control = msg.data
        self.aeb_active = self.pedestrian_braking = False
        self.last_emergency_time = -math.inf
        self.indicators_before_emergency = None
        self.speed_samples.clear()
        self.spd = None
        self.external_brake = 0.
        self.indicator_bits = 0
        self.apply_lights(0., False)

    def external_command_callback(self, msg):
        if self.external_control:
            self.external_brake = msg.brake
            self.apply_lights(msg.brake, False)

    def indicator_callback(self, msg):
        self.indicator_bits = msg.data
        if self.external_control:
            self.apply_lights(self.external_brake, False)

    def vehicle_speed_callback(self,msg):
        if getattr(self, "external_control", False):
            return
        speed_mps = msg.velocity #speed in m/s
        speed_kph = speed_mps * 3.6  # speed in km/h
        self.spd = speed_kph
        stamp = msg.header.stamp
        now = stamp.sec + stamp.nanosec * 1e-9
        if self.speed_samples and now < self.speed_samples[-1][0]:
            self.speed_samples.clear()
            self.last_emergency_time = -math.inf
        if not self.speed_samples:
            self.stopped = abs(speed_mps) <= .05
        self.speed_samples.append((now, speed_mps))
        while len(self.speed_samples) > 1 and self.speed_samples[1][0] <= now - .4:
            self.speed_samples.popleft()
        start, previous_speed = self.speed_samples[0]
        dt = now - start
        # Speeds here are m/s and timestamps are simulation seconds. A single
        # near-zero reading during braking does not establish standstill.
        if abs(speed_mps) > .5 / 3.6:
            self.stopped = False
        elif (.4 - 1e-6 <= dt <= .8 and len(self.speed_samples) >= 2
              and all(abs(speed) <= .05 for _, speed in self.speed_samples)):
            self.stopped = True
        deceleration = (previous_speed - speed_mps) / dt if .2 <= dt <= .8 else 0.
        hard_yield = (self.pedestrian_braking and msg.control.brake > 0.
                      and (previous_speed > .5 or speed_mps > .5)
                      and (msg.control.brake >= .65 or deceleration >= 2.5))
        if msg.control.brake <= 0. and getattr(msg.control, 'throttle', 0.) > .02:
            # Propulsion has resumed. A previous AEB latch must not renew
            # its emergency lights during normal or manually commanded travel.
            self.last_emergency_time = -math.inf
        elif not self.stopped and ((self.aeb_active and msg.control.brake > 0.) or hard_yield):
            self.last_emergency_time = now
        self.applied_brake = msg.control.brake
        self.apply_lights(self.applied_brake, 0 <= now - self.last_emergency_time < 4.)

    def apply_lights(self, brake, hazard):
        if self.ego is not None:
            try:
                # CARLA writes the entire light mask. Combine the applied pedal and
                # the route's turn signal here so neither can erase the other.
                current = int(self.ego.get_light_state())
                desired = current | BRAKE_LIGHT if brake > 0.0 else current & ~BRAKE_LIGHT
                intent = self.indicator_bits
                if hazard:
                    if self.indicators_before_emergency is None:
                        self.indicators_before_emergency = current & TURN_LIGHTS
                    intent = TURN_LIGHTS
                elif self.indicators_before_emergency is not None:
                    if intent is None:
                        intent = self.indicators_before_emergency
                    self.indicators_before_emergency = None
                if intent is not None:
                    desired = (desired & ~TURN_LIGHTS) | (intent & TURN_LIGHTS)
                if desired != current:
                    self.ego.set_light_state(carla.VehicleLightState(desired))
            except RuntimeError as exc:
                self.get_logger().warning(f'Unable to update vehicle lights: {exc}', throttle_duration_sec=5.)

    def image_callback_rgb(self, msg):
        try:
            self.img_rgb = self.cvbridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
        except (CvBridgeError, ValueError, RuntimeError, cv2.error) as exc:
            self.get_logger().warning(f'Cannot decode front RGB image: {exc}', throttle_duration_sec=2.)


def main(args=None):
    rclpy.init(args=args)
    node = CollisionMonitorControl()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.left_camera.close()
        node.right_depth.close()
        node.close_cameras()
        node.destroy_node()
        rclpy.try_shutdown()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
