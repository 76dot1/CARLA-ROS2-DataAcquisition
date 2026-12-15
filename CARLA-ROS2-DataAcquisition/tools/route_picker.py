"""Receive start and goal poses from the standard RViz map tools."""
import math
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import carla
from nav_msgs.msg import Path as RoutePath
from route_messages import publish_path
from geometry_msgs.msg import Point, PointStamped, PoseStamped, PoseWithCovarianceStamped
from directed_route import LaneSamples, forward_route, lane_at_pose, nearby_lanes, select_connected_route
from rclpy.qos import QoSProfile, DurabilityPolicy
from visualization_msgs.msg import Marker, MarkerArray
import yaml


def carla_yaw(q):
    """Convert a ROS pose orientation to CARLA radians, including due east."""
    norm2 = q.x*q.x + q.y*q.y + q.z*q.z + q.w*q.w
    if norm2 < 1e-12:
        return None
    return -math.atan2(2 * (q.w*q.z + q.x*q.y), norm2 - 2 * (q.y*q.y + q.z*q.z))


def centerline_marker(road, samples, spacing):
    """Draw the divider between the innermost opposing driving lanes in each section."""
    def divider(wp):
        if wp.is_junction or wp.lane_id >= 0:
            return None
        a = wp.transform
        adjacent = wp.get_left_lane()
        while adjacent:
            b = adjacent.transform
            same = a.get_forward_vector().dot(b.get_forward_vector()) > 0
            if adjacent.lane_type == carla.LaneType.Driving:
                if same:
                    return None
                side = a.get_right_vector()
                sign = 1 if (b.location-a.location).dot(side) > 0 else -1
                mid = ((a.location + side * (sign * wp.lane_width / 2)) +
                       (b.location + b.get_right_vector() * (sign * adjacent.lane_width / 2))) * .5
                return Point(x=mid.x, y=-mid.y, z=mid.z+.1)
            adjacent = adjacent.get_left_lane() if same else adjacent.get_right_lane()
        return None

    marker = Marker()
    marker.header.frame_id = 'map'
    marker.ns = 'centerlines'
    marker.type = Marker.LINE_LIST
    marker.pose.orientation.w = 1.0
    marker.scale.x = 1.3
    marker.color.r = marker.color.g = marker.color.a = 1.0
    for _, wp in samples:
        start = divider(wp)
        if start is None:
            continue
        following = wp.next(spacing)
        if len(following) == 1:
            end = divider(following[0])
            if end is not None:
                marker.points.extend((start, end))
    return marker


class RoutePicker:
    def __init__(self, node, road, planner, world, ego, signal_positions=(), *, current_pose=None):
        self.node, self.planner = node, planner
        self.current_pose = current_pose
        self.road = road
        self.world, self.ego = world, ego
        spacing = 1.5
        self.points = [(wp.transform, wp) for wp in road.generate_waypoints(spacing)]
        self.lanes = LaneSamples(self.points)
        self.start = None
        self.needs_start_retry = False
        self.pending = None
        self.selected_route = []
        self.through_bearing = None
        self.plan_display = node.create_publisher(RoutePath, '/destination_driver/route',
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.road_display = node.create_publisher(MarkerArray, '/destination_driver/roads',
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        roads = Marker()
        roads.header.frame_id = 'map'
        roads.type = Marker.POINTS
        roads.pose.orientation.w = 1.0
        roads.scale.x = roads.scale.y = 1.3
        roads.color.g = roads.color.a = 1.0
        roads.points = [Point(x=tf.location.x, y=-tf.location.y, z=tf.location.z)
                        for tf, _ in self.points]
        lights = Marker()
        lights.header.frame_id = 'map'
        lights.ns = 'signal_heads'
        lights.type = Marker.SPHERE_LIST
        lights.pose.orientation.w = 1.
        lights.scale.x = lights.scale.y = lights.scale.z = 2.8
        lights.color.g, lights.color.b, lights.color.a = .8, 1., 1.
        lights.points = [Point(x=p.x, y=-p.y, z=p.z) for p in signal_positions]
        markers = [roads, centerline_marker(road, self.points, spacing)]
        if lights.points:
            markers.append(lights)
        self.road_display.publish(MarkerArray(markers=markers))
        self.selection = node.create_publisher(MarkerArray, '/destination_driver/selection', 1)
        node.create_subscription(PoseWithCovarianceStamped, '/destination_driver/start',
                                 lambda msg: self.select(msg.header, msg.pose.pose, True), 1)
        node.create_subscription(PoseStamped, '/destination_driver/goal',
                                 lambda msg: self.select(msg.header, msg.pose, False), 1)
        node.create_subscription(PointStamped, '/clicked_point', self.inspect_point, 1)

    def inspect_point(self, msg):
        if msg.header.frame_id != 'map':
            return
        p = msg.point
        pin = Marker()
        pin.header.frame_id, pin.ns = 'map', 'inspection'
        pin.type = Marker.SPHERE
        pin.pose.position = Point(x=p.x, y=p.y, z=p.z + .3)
        pin.pose.orientation.w = 1.
        pin.scale.x = pin.scale.y = pin.scale.z = 1.4
        pin.color.r, pin.color.b, pin.color.a = 1., .8, 1.
        label = Marker()
        label.header.frame_id, label.ns, label.id = 'map', 'inspection', 1
        label.type = Marker.TEXT_VIEW_FACING
        label.pose.position = Point(x=p.x, y=p.y + 4., z=p.z + 2.)
        label.pose.orientation.w = 1.
        label.scale.z = 4.
        label.color.r = label.color.g = label.color.b = label.color.a = 1.
        label.text = f'{self.road.name.rsplit("/", 1)[-1]}  CARLA X={p.x:.1f} Y={-p.y:.1f}'
        self.selection.publish(MarkerArray(markers=[pin, label]))
        self.node.get_logger().info(label.text)

    def config(self):
        base = Path(__file__).resolve().parents[1] / 'carla_selfdrive.rviz'
        config = yaml.safe_load(base.read_text())
        manager = config['Visualization Manager']
        for display in manager['Displays']:
            if display['Name'] == 'PlannedRoute':
                display['Topic']['Value'] = '/destination_driver/route'
            if display['Name'] == 'RoadNetwork':
                display['Topic']['Value'] = '/destination_driver/roads'
                display['Topic']['Durability Policy'] = 'Transient Local'
        xs = [tf.location.x for tf, _ in self.points]
        ys = [-tf.location.y for tf, _ in self.points]
        manager['Views']['Current'] = {
            'Class': 'rviz_default_plugins/TopDownOrtho', 'Name': 'Current View',
            'Target Frame': '<Fixed Frame>', 'Angle': 0,
            'X': (max(xs) + min(xs)) / 2, 'Y': (max(ys) + min(ys)) / 2,
            'Scale': min(500/max(1, max(xs)-min(xs)), 390/max(1, max(ys)-min(ys))),
        }
        for tool in manager['Tools']:
            # Only this driver should consume the poses from this window. The
            # bridge otherwise teleports and publishes its own default route.
            if tool['Class'].endswith('/SetInitialPose'):
                tool['Topic']['Value'] = '/destination_driver/start'
            elif tool['Class'].endswith('/SetGoal'):
                tool['Topic']['Value'] = '/destination_driver/goal'
        manager['Displays'].append({
            'Class': 'rviz_default_plugins/MarkerArray', 'Name': 'Route selection',
            'Enabled': True, 'Value': True, 'Topic': {'Value': '/destination_driver/selection'},
        })
        return config

    def show_route(self, points):
        publish_path(self.plan_display, points)

    def mark(self, pose, text, is_start):
        marker = Marker()
        marker.header.frame_id = 'map'
        marker.id = 0 if is_start else 1
        marker.type = Marker.TEXT_VIEW_FACING
        marker.pose.position.x, marker.pose.position.y = pose.x, -pose.y
        marker.pose.position.z = pose.z + 2
        marker.pose.orientation.w = 1.0
        marker.scale.z = 6.0
        marker.color.r = 0.4 if is_start else 1.0
        marker.color.g, marker.color.b, marker.color.a = 0.9, 0.45, 1.0
        marker.text = text
        self.selection.publish(MarkerArray(markers=[marker]))

    def select(self, header, pose, is_start):
        if header.frame_id != 'map':
            return
        p = carla.Location(pose.position.x, -pose.position.y, pose.position.z)
        yaw = carla_yaw(pose.orientation)
        candidates = nearby_lanes(self.lanes.near(p), p, yaw)
        if not candidates:
            if is_start:
                self.start = None
                self.needs_start_retry = True
            on_road = nearby_lanes(self.lanes.near(p), p, None)
            message = 'Drag along the lane in its travel direction' if on_road else 'Pick a point on a green lane'
            self.mark(p, message, is_start)
            return
        p.z = candidates[0][1].transform.location.z
        if is_start:
            self.show_route([])
            self.needs_start_retry = False
            self.start = p, yaw, candidates
            self.pending = (None, None)
            self.mark(candidates[0][1].transform.location, 'START', True)
            return
        if self.needs_start_retry:
            self.mark(p, 'Select the start lane again first', False)
            return
        if self.start is None:
            tf = self.current_pose() if self.current_pose else self.ego.get_transform()
            if tf is None:
                self.mark(p,'Waiting for GNSS and compass, or select a start lane',True)
                return
            lane = lane_at_pose(self.road, tf, (wp for _, wp in self.lanes.near(tf.location)))
            if lane is None:
                self.mark(p, 'Select a driving-lane start', True)
                return
            origin, start_yaw, starts = tf.location, math.radians(tf.rotation.yaw), [(0., lane)]
        else:
            origin, start_yaw, starts = self.start
        if origin.distance(p) < 2:
            self.mark(p, 'Pick a goal at least 2 m from the start', False)
            return
        bearing = math.atan2(p.y - origin.y, p.x - origin.x)
        prefer_straight = all(h is None or math.cos(h - bearing) >= math.cos(math.pi / 4)
                              for h in (start_yaw, yaw))
        selection = select_connected_route(self.planner, starts, candidates, bearing, prefer_straight)
        if selection is None:
            self.mark(p, 'No continuous route found for these lane directions', False)
            self.node.get_logger().info(
                f'No directed route from ({origin.x:.1f}, {-origin.y:.1f}) to '
                f'({p.x:.1f}, {-p.y:.1f}) in RViz map coordinates')
            return
        start_lane, best, route = selection
        if getattr(self,'current_pose',None):
            from course_route import prepare_right_entries
            try:
                route=prepare_right_entries(route,self.planner)
            except ValueError as exc:
                self.mark(p,str(exc),False)
                return
        start, end = start_lane.transform.location, best.transform.location
        for actor in self.world.get_actors() if self.start is not None else ():
            if actor.id != self.ego.id and actor.type_id.startswith(('vehicle.', 'walker.pedestrian.')):
                if actor.get_location().distance(start) < self.ego.bounding_box.extent.length() + actor.bounding_box.extent.length():
                    self.start = None
                    self.needs_start_retry = True
                    self.mark(start, 'Start occupied', True)
                    return
        if self.start is not None:
            self.mark(start, 'START', True)
        self.mark(end, 'GOAL', False)
        self.selected_route = route
        self.show_route([w.transform.location for w, _ in route])
        self.through_bearing = bearing if prefer_straight and forward_route(route, bearing) else None
        self.pending = start_lane if self.start is not None else None, best
        self.start = None
        self.node.get_logger().info(
            f'Accepted RViz goal at ({end.x:.1f}, {end.y:.1f}) from '
            f'({start.x:.1f}, {start.y:.1f}), heading {start_lane.transform.rotation.yaw:.1f}°')

    def open(self, resources):
        directory = resources.enter_context(TemporaryDirectory(prefix='carla-rviz-'))
        path = Path(directory) / 'route.rviz'
        path.write_text(yaml.safe_dump(self.config(), sort_keys=False))
        # OpenCV sets its private Qt plugin path when the chase view imports
        # cv2. RViz uses the system Qt libraries in its separate process.
        env = os.environ.copy()
        for key in ('QT_QPA_PLATFORM_PLUGIN_PATH', 'QT_QPA_FONTDIR'):
            if '/cv2/' in env.get(key, ''):
                del env[key]
        viewer = subprocess.Popen(['rviz2', '-d', str(path)], env=env)
        def close():
            if viewer.poll() is None:
                viewer.terminate()
                viewer.wait()
        resources.callback(close)
        return viewer
