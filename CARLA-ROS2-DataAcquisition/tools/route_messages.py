"""Publish a continuous CARLA path in the ROS map frame."""
import math
from nav_msgs.msg import Path
from geometry_msgs.msg import PoseStamped


def publish_path(publisher, points):
    path = Path()
    path.header.frame_id = 'map'
    for point, following in zip(points, points[1:] + points[-1:]):
        pose = PoseStamped()
        pose.header.frame_id = 'map'
        pose.pose.position.x, pose.pose.position.y = point.x, -point.y
        pose.pose.position.z = point.z
        half_yaw = math.atan2(point.y - following.y, following.x - point.x) / 2
        pose.pose.orientation.z, pose.pose.orientation.w = math.sin(half_yaw), math.cos(half_yaw)
        path.poses.append(pose)
    publisher.publish(path)
