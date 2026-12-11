import rclpy
from rclpy.node import Node

from sensor_msgs.msg import Image
from cv_bridge import CvBridge
from carla_msgs.msg import CarlaEgoVehicleControl, CarlaEgoVehicleStatus

from rclpy.qos import QoSProfile, DurabilityPolicy
from std_msgs.msg import Float64, Bool
from nav_msgs.msg import Path, Odometry

import cv2
import numpy as np
import math
import time
import carla
from collision_avoidance_system.longitudinal_control import LongitudinalControl, approach_speed
from collision_avoidance_system.sarround_monitor import SarroundMonitor
from collision_avoidance_system.signal_timing import configure_signal_timing




class CollisionMonitorControl(Node):
    def __init__(self):
        super().__init__('collision_monitor_control')
        
        self.img_rgb = None
        self.img_seg = None
        self.img_dep = None
        self.spd = None
        self.speed_limit = 50.00 # km/h - batas kawasan perkotaan (PP 79/2013 / PM 111/2015)
        
        #create speed command publisher
        qos_profile = QoSProfile(depth=10,durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.control_speed_publisher = self.create_publisher(Float64, '/carla/hero/speed_command',qos_profile)


        #monitor and alert module
        show_detection = self.declare_parameter('show_detection', False).value
        self.monitor_module = SarroundMonitor(self.speed_limit - 10, show_detection)

        #cv bridge for msg to cv image conversion
        self.cvbridge = CvBridge()
        
        #create subscriber for speed
        self.subscription_spd =self.create_subscription(
            CarlaEgoVehicleStatus,
            '/carla/hero/vehicle_status',
            self.vehicle_speed_callback,
            10
        )        

        #create subscriber for rgb_front_sensor imager
        self.subscription_rgb =self.create_subscription(
            Image,
            '/carla/hero/rgb_front/image',
            self.image_callback_rgb,
            10
        )

        #create subscriber for seg_front_sensor imager
        self.subscription_seg =self.create_subscription(
            Image,
            '/carla/hero/semantic_segmentation_front_normal/image',
            self.image_callback_seg,
            10
        )

        #create subscriber for depth_front_sensor imager
        self.subscription_dep =self.create_subscription(
            Image,
            '/carla/hero/depth_front_normal/image',
            self.image_callback_dep,
            10
        )

        #--- added: traffic light (GT from CARLA) ---
        self.carla_world = None
        self.ego = None
        self.red_light = False
        self.carla_client = None
        self.next_carla_retry = 0.0
        self.carla_map = None
        self.signal_stops = []
        self.signal_timing_ready = False
        self.holding_signal = None
        self.signal_stop_pose = None
        self.aeb_active = False
        self.desired_speed = 0.0
        self.odometry_time = None
        self.control_time = None
        self.longitudinal = LongitudinalControl()
        self.vehicle_control_publisher = self.create_publisher(
            CarlaEgoVehicleControl, '/carla/hero/vehicle_control_cmd', 10)
        self.planner_control_subscription = self.create_subscription(
            CarlaEgoVehicleControl, '/carla/hero/planner_control_cmd', self.planner_control_callback, 10)

        #--- added: slow down only when the planned route turns ---
        self.turn_speed = 12.0      # km/h while turning
        self.turn_angle = 30.0      # deg, heading change that counts as a turn
        self.turn_lookahead = 40.0  # m, how far ahead on the route to check
        self.path_xy = []
        self.path_idx = 0
        self.ego_xy = None
        self.turning = False
        self.subscription_path = self.create_subscription(
            Path, '/carla/hero/waypoints', self.path_callback,
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.subscription_odom = self.create_subscription(
            Odometry, '/carla/hero/odometry', self.odom_callback, 10)

        #timer for monitoring
        self.timer =self.create_timer(0.1,self.timer_callback)

    def path_callback(self, msg):
        self.path_xy = [(p.pose.position.x, p.pose.position.y) for p in msg.poses]
        self.path_idx = 0

    def odom_callback(self, msg):
        self.ego_xy = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        stamp = msg.header.stamp
        self.odometry_time = stamp.sec + stamp.nanosec * 1e-9

    def planner_control_callback(self, command):
        if self.spd is None or self.odometry_time is None:
            return
        elapsed = 0.05 if self.control_time is None else self.odometry_time - self.control_time
        self.control_time = self.odometry_time
        command.throttle, command.brake = self.longitudinal.step(
            command.throttle, command.brake, self.spd, self.desired_speed, elapsed, self.aeb_active)
        self.vehicle_control_publisher.publish(command)

    def turn_ahead(self):
        pts = self.path_xy
        if self.ego_xy is None or len(pts) < 3:
            return False
        ex, ey = self.ego_xy
        lo = self.path_idx
        hi = min(len(pts), lo + 200)
        best, bi = None, lo
        for i in range(lo, hi):
            d = (pts[i][0] - ex) ** 2 + (pts[i][1] - ey) ** 2
            if best is None or d < best:
                best, bi = d, i
        self.path_idx = bi
        h0 = None
        dist = 0.0
        maxdiff = 0.0
        for i in range(bi, len(pts) - 1):
            dx = pts[i + 1][0] - pts[i][0]
            dy = pts[i + 1][1] - pts[i][1]
            seg = math.hypot(dx, dy)
            if seg < 1e-3:
                continue
            h = math.atan2(dy, dx)
            if h0 is None:
                h0 = h
            diff = abs((h - h0 + math.pi) % (2 * math.pi) - math.pi)
            maxdiff = max(maxdiff, diff)
            dist += seg
            if dist > self.turn_lookahead:
                break
        return math.degrees(maxdiff) > self.turn_angle

    def check_red_light(self):
        try:
            if self.carla_world is None:
                now = time.monotonic()
                if now < self.next_carla_retry:
                    return False
                self.next_carla_retry = now + 2.0
                self.carla_client = carla.Client('localhost', 2000)
                self.carla_client.set_timeout(2.0)
                self.carla_world = self.carla_client.get_world()
                self.carla_map = self.carla_world.get_map()
                self.signal_stops.clear()
                self.signal_timing_ready = False
            if not self.signal_timing_ready:
                lights = self.carla_world.get_actors().filter('traffic.traffic_light')
                if lights:
                    configure_signal_timing(lights)
                    for light in lights:
                        for stop in light.get_stop_waypoints():
                            self.signal_stops.append((light, stop))
                    self.signal_timing_ready = True
            if self.ego is None:
                for a in self.carla_world.get_actors().filter('vehicle.*'):
                    if a.attributes.get('role_name') == 'hero':
                        self.ego = a
                        break
                if self.ego is None:
                    return False
            red = carla.TrafficLightState.Red
            if self.holding_signal is not None:
                if self.holding_signal.get_state() == red:
                    return True
                self.holding_signal = None
                self.signal_stop_pose = None

            transform = self.ego.get_transform()
            lane = self.carla_map.get_waypoint(transform.location)
            if lane is not None:
                stopping_distance = max(30.0, (self.spd / 3.6) ** 2 / 1.9 + 14.0)
                forward = transform.get_forward_vector()
                route = self.path_xy[self.path_idx:self.path_idx + 110]
                for light, stop in self.signal_stops:
                    stop_pose = stop.transform
                    offset = stop_pose.location - transform.location
                    distance = offset.x * forward.x + offset.y * forward.y
                    if not (-1.0 <= distance <= stopping_distance and offset.length() <= stopping_distance + 4.0):
                        continue
                    stop_forward = stop_pose.get_forward_vector()
                    if forward.x * stop_forward.x + forward.y * stop_forward.y < 0.65:
                        continue
                    same_lane = (lane.road_id, lane.lane_id) == (stop.road_id, stop.lane_id)
                    on_route = any(
                        math.hypot(x - stop_pose.location.x, y + stop_pose.location.y) < 1.8
                        for x, y in route
                    )
                    if (same_lane or on_route) and light.get_state() == red:
                        self.holding_signal = light
                        self.signal_stop_pose = stop_pose
                        self.get_logger().info(f'Red approach: signal {light.id}, {distance:.1f} m before stop line')
                        return True

            if self.ego.is_at_traffic_light() and self.ego.get_traffic_light_state() == red:
                self.holding_signal = self.ego.get_traffic_light()
                return True
            return False
        except RuntimeError:
            self.ego = None
            self.carla_world = None
            self.holding_signal = None
            self.signal_stop_pose = None
            return False

    #call back for timer
    def timer_callback(self,):
        if self.img_rgb is None or self.img_seg is None or self.img_dep is None or self.spd is None:
            pass
        else:
            imgs = (self.img_rgb,self.img_dep,self.img_seg)
            collision_possible ,objects_in_colzone = self.monitor_module.monitor_and_alert((imgs,self.spd)) 
            
            speed_msg =Float64()
            #if object detected in colzone then reduce speed
            if objects_in_colzone:
                speed_msg.data = max(0.0,self.spd-1.0)

            else:
                speed_msg.data = min(self.speed_limit,self.spd+10.0)
            
            #--- added: red traffic light -> stop ---
            red = self.check_red_light()
            if red != self.red_light:
                self.red_light = red
                self.get_logger().info('RED LIGHT: STOP' if red else 'GREEN LIGHT: GO')
            if red:
                limit = 0.0
                if self.signal_stop_pose is not None:
                    stop = self.signal_stop_pose
                    offset = stop.location - self.ego.get_location()
                    forward = stop.get_forward_vector()
                    limit = approach_speed(offset.x * forward.x + offset.y * forward.y)
                speed_msg.data = min(speed_msg.data, limit)

            #--- added: slow down only for turns on the route ---
            turning = self.turn_ahead()
            if turning != self.turning:
                self.turning = turning
                self.get_logger().info('TURN: SLOW %.0f km/h' % self.turn_speed if turning else 'TURN: CLEAR')
            if turning:
                speed_msg.data = min(speed_msg.data, self.turn_speed)

            aeb = collision_possible or (self.aeb_active and self.spd > 0.5)
            if aeb != self.aeb_active:
                self.get_logger().info('AEB: BRAKE' if aeb else 'AEB: CLEAR')
            self.aeb_active = aeb
            if aeb:
                speed_msg.data = 0.0
            self.desired_speed = speed_msg.data
            self.control_speed_publisher.publish(speed_msg)

    #callback for vehicle speed
    def vehicle_speed_callback(self,msg):
        speed_mps = msg.velocity #speed in m/s
        speed_kph = speed_mps * 3.6  # speed in km/h
        self.spd = speed_kph

    #call back for rgb sensor 
    def image_callback_rgb(self,msg):
        try:
            cv_img = self.cvbridge.imgmsg_to_cv2(msg,desired_encoding='bgr8')
            #cv2.imshow('rgb image',cv_img)
            #cv2.waitKey(1)
            self.img_rgb = cv_img
        except Exception  as e:
            print('error reading image'+str(e))


    #call back for seg sensor 
    def image_callback_seg(self,msg):
        try:
            cv_img = self.cvbridge.imgmsg_to_cv2(msg,desired_encoding='bgr8')
            #cv2.imshow('seg image',cv_img)
            #cv2.waitKey(1)
            self.img_seg = cv_img
        except Exception  as e:
            print('error reading image'+str(e))


    #call back for depth sensor 
    def image_callback_dep(self,msg):
        try:
            cv_img = self.cvbridge.imgmsg_to_cv2(msg,desired_encoding='passthrough')
            depth_img = np.nan_to_num(cv_img,nan=0.0)
            #depth_norm =cv2.normalize(cv_img,None,0,255,cv2.NORM_MINMAX)
            #depth_norm = np.uint8(depth_norm)
            #cv2.imshow('dep image',depth_norm)
            #cv2.waitKey(1)
            self.img_dep = depth_img

        except Exception  as e:
            print('error reading image'+str(e))


def main(args=None):
    rclpy.init(args=args)
    node = CollisionMonitorControl()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
    cv2.destroyAllWindows()

if __name__ == '__main__':
    main()