import math

from collision_avoidance_system.path_tracking import tracking_target


def test_backward_or_off_lane_route_cannot_drive():
    points = [(0., 0.), (1., 0.), (3., 0.), (10., 0.)]
    assert tracking_target(points, (0., 0., math.pi), 0, False, 3.) is None
    assert tracking_target(points, (1., 3.5, 0.), 0, True, 3.) is None
    assert tracking_target(points, (0., 0., 0.), 0, False, 3.) == (0, 0.)


def test_route_replacement_and_crossing_keep_forward_branch():
    points = [(0., 0.), (1., 0.), (3., 0.), (10., 0.), (3., 0.), (1., 0.)]
    assert tracking_target(points, (2., 0., 0.), 0, False, 3.)[0] == 1
    assert tracking_target(points, (2., 0., math.pi), 0, False, 3.)[0] == 4
    assert tracking_target(points, (50., 0., 0.), 1, True, 3.) is None


def test_connected_merge_path_can_steer_without_waiting_for_another_odom_tick():
    from types import SimpleNamespace
    from unittest.mock import Mock

    from carla_msgs.msg import CarlaEgoVehicleControl
    from geometry_msgs.msg import PoseStamped
    from nav_msgs.msg import Path
    from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl
    from collision_avoidance_system.queue_camera import QueueCamera
    from collision_avoidance_system.longitudinal_control import LongitudinalControl

    node = SimpleNamespace(queue=QueueCamera(), signal_camera=None, ego_xy=(35., 0.), heading=0., odometry_time=12., path_odom_stamp=0.,
                           path_xy=[(34., 0.), (36., 0.)], speed_limit=25., turn_speed=12.,
                           people=SimpleNamespace(tracks=[]), steer=.04, desired_speed=20., spd=18.,
                           control_time=11.9, stopped=False, aeb_active=False, red_light=False, junction_braking=False,
                           longitudinal=LongitudinalControl(), vehicle_control_publisher=Mock())
    path = Path()
    for x in range(60):
        pose = PoseStamped()
        pose.pose.position.x = float(x)
        pose.pose.position.y = -max(0., x - 35.) * .06
        path.poses.append(pose)

    def brake_and_steer():
        cmd = CarlaEgoVehicleControl(throttle=.3)
        CollisionMonitorControl.planner_control_callback(node, cmd)
        return cmd.brake, cmd.steer

    CollisionMonitorControl.path_callback(node, path)
    assert node.path_acquired and node.path_idx >= 34
    brake, steer = brake_and_steer()
    assert brake == 0 and steer > 0
    CollisionMonitorControl.path_callback(node, Path())
    assert brake_and_steer() == (1., 0.)
    # A relocation followed by a new route still requires fresh odometry.
    CollisionMonitorControl.path_callback(node, path)
    assert brake_and_steer() == (1., 0.)
    node.odometry_time += .1
    node.desired_speed = 20.
    assert brake_and_steer()[0] == 0.
