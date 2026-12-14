from collections import deque
from types import SimpleNamespace
from unittest.mock import Mock

import carla
import pytest

from collision_avoidance_system.collision_monitor_control import CollisionMonitorControl


BRAKE = int(carla.VehicleLightState.Brake)
LEFT = int(carla.VehicleLightState.LeftBlinker)
RIGHT = int(carla.VehicleLightState.RightBlinker)
LOW_BEAM = int(carla.VehicleLightState.LowBeam)


@pytest.mark.parametrize('pedal,initial,intent,expected', [
    (.01, LOW_BEAM | LEFT, None, LOW_BEAM | LEFT | BRAKE),
    (1., LOW_BEAM, LEFT | RIGHT, LOW_BEAM | LEFT | RIGHT | BRAKE),
    (0., LOW_BEAM | BRAKE | LEFT | RIGHT, RIGHT, LOW_BEAM | RIGHT),
    (0., LEFT | RIGHT | BRAKE, None, LEFT | RIGHT),
    (.3, RIGHT | BRAKE, RIGHT, RIGHT | BRAKE),
])
def test_applied_pedal_and_indicators_share_one_light_state(pedal, initial, intent, expected):
    ego = Mock()
    ego.get_light_state.return_value = carla.VehicleLightState(initial)
    node = SimpleNamespace(ego=ego, indicator_bits=intent, aeb_active=False,
                           last_emergency_time=float('-inf'), indicators_before_emergency=None)
    node.speed_samples, node.pedestrian_braking = deque(), False
    node.apply_lights = lambda brake, hazard: CollisionMonitorControl.apply_lights(node, brake, hazard)
    status = SimpleNamespace(velocity=0., control=SimpleNamespace(brake=pedal),
                             header=SimpleNamespace(stamp=SimpleNamespace(sec=10, nanosec=0)))
    CollisionMonitorControl.vehicle_speed_callback(node, status)
    if initial == expected:
        ego.set_light_state.assert_not_called()
    else:
        ego.set_light_state.assert_called_once_with(carla.VehicleLightState(expected))


@pytest.mark.parametrize('initial_intent', [LEFT, None])
def test_emergency_overrides_turn_and_releases_to_latest_request(initial_intent):
    ego = Mock()
    ego.get_light_state.return_value = carla.VehicleLightState(LEFT | LOW_BEAM)
    node = SimpleNamespace(ego=ego, indicator_bits=initial_intent, aeb_active=True,
                           last_emergency_time=10., indicators_before_emergency=None)
    node.speed_samples, node.pedestrian_braking = deque(), False
    node.apply_lights = lambda brake, hazard: CollisionMonitorControl.apply_lights(node, brake, hazard)
    stamp = SimpleNamespace(sec=10, nanosec=0)
    status = SimpleNamespace(velocity=6., header=SimpleNamespace(stamp=stamp),
                             control=SimpleNamespace(brake=.3))

    def check(expected):
        CollisionMonitorControl.vehicle_speed_callback(node, status)
        if ego.set_light_state.called:
            ego.get_light_state.return_value = ego.set_light_state.call_args.args[0]
            ego.set_light_state.reset_mock()
        assert int(ego.get_light_state()) == expected

    check(LEFT | RIGHT | BRAKE | LOW_BEAM)
    node.aeb_active = False
    if initial_intent is not None:
        node.indicator_bits = RIGHT
    stamp.sec, status.control.brake = 11, 0.
    check(LEFT | RIGHT | LOW_BEAM)
    stamp.sec = 14
    check((RIGHT if initial_intent is not None else LEFT) | LOW_BEAM)

@pytest.mark.parametrize('pedestrian,brake,v1,expected', [
    (True, .7, 5.95, True),   # Hard pedal while yielding, before AEB.
    (True, .35, 4.9, True),   # Significant measured deceleration with a lighter pedal.
    (True, .25, 5.8, False),  # Normal gradual pedestrian yield.
    (False, .7, 4.9, False),  # A normal traffic stop has no pedestrian conflict.
])
def test_measured_pedestrian_braking(pedestrian, brake, v1, expected):
    node = SimpleNamespace(speed_samples=deque(), aeb_active=False, pedestrian_braking=pedestrian,
                           last_emergency_time=float('-inf'), apply_lights=Mock())
    stamp = SimpleNamespace(sec=10, nanosec=0)
    status = SimpleNamespace(velocity=6., control=SimpleNamespace(brake=0.),
                             header=SimpleNamespace(stamp=stamp))
    CollisionMonitorControl.vehicle_speed_callback(node, status)
    stamp.nanosec = 400000000
    status.velocity, status.control.brake = v1, brake
    CollisionMonitorControl.vehicle_speed_callback(node, status)
    node.apply_lights.assert_called_with(brake, expected)


def test_standstill_holds_pedal_and_moving_emergency_keeps_hazards_after_stop():
    from carla_msgs.msg import CarlaEgoVehicleControl
    from collision_avoidance_system.longitudinal_control import LongitudinalControl

    node = SimpleNamespace(
        speed_samples=deque(), speed_limit=25., stopped=False, aeb_active=False,
        last_emergency_time=float('-inf'), pedestrian_braking=False, apply_lights=Mock(),
        queue=SimpleNamespace(poll=lambda: None, following=False, launching=False, controls_launch=False, wait_gap=None, limit=float("inf")),
        check_red_light=lambda: False, red_light=False, turn_speed_limit=lambda: 25.,
        camera_speed=lambda: (25., True), ego=None, left_signals=None, turning=False,
        get_logger=Mock(), control_speed_publisher=Mock(), yield_limit_until=0.,
        path_remaining=[], ego_xy=(0., 0.), odometry_time=10., path_odom_stamp=0.,
        path_xy=[(0., 0.), (6., 0.)], heading=0., path_idx=0, path_acquired=False,
        control_time=9.9, longitudinal=LongitudinalControl(), junction_braking=False,
        steer=0., vehicle_control_publisher=Mock())

    def tick(tenths, speed):
        stamp = SimpleNamespace(sec=tenths//10, nanosec=(tenths%10)*100000000)
        msg = SimpleNamespace(header=SimpleNamespace(stamp=stamp), velocity=speed,
                              control=SimpleNamespace(brake=.35))
        CollisionMonitorControl.vehicle_speed_callback(node, msg)
        CollisionMonitorControl.timer_callback(node)

    # An obstacle at startup or after a stopped-speed reading fluctuates:
    # the vehicle holds even if the planner requests throttle.
    for t, speed in enumerate((0., .01, .03, .02, .04, .07), start=100):
        tick(t, speed)
        assert node.stopped and not node.aeb_active and node.desired_speed == 0.
        node.apply_lights.assert_called_with(.35, False)
    cmd = CarlaEgoVehicleControl(throttle=.5)
    CollisionMonitorControl.planner_control_callback(node, cmd)
    assert cmd.throttle == 0. and cmd.brake >= .34

    node.camera_speed = lambda: (25., False)
    tick(106, 0.)
    assert node.desired_speed > 0.
    # A new conflict when moving still triggers AEB immediately.
    node.camera_speed = lambda: (0., True)
    tick(107, 2.)
    assert not node.stopped and node.aeb_active
    node.apply_lights.assert_called_with(.35, hazard=True)
    tick(108, 0.)
    assert not node.stopped
    for t in range(109, 116):
        tick(t, .02)
    assert node.stopped and not node.aeb_active
    node.apply_lights.assert_called_with(.35, True)
    for t in range(116, 158):
        tick(t, 0.)
    node.apply_lights.assert_called_with(.35, False)
    assert node.desired_speed == 0.
    tick(158, .15)
    assert not node.stopped and node.aeb_active


def test_propulsion_clears_emergency_latch_even_if_supervisor_is_stale():
    node=SimpleNamespace(speed_samples=deque(),aeb_active=True,pedestrian_braking=False,
                         last_emergency_time=9.8,apply_lights=Mock())
    msg=SimpleNamespace(velocity=3.,control=SimpleNamespace(brake=0.,throttle=.25),
                        header=SimpleNamespace(stamp=SimpleNamespace(sec=10,nanosec=0)))
    CollisionMonitorControl.vehicle_speed_callback(node,msg)
    node.apply_lights.assert_called_with(0.,False)


def test_external_driver_owns_pedals_and_turn_lamps_together():
    node=SimpleNamespace(external_control=False,apply_lights=Mock(),speed_samples=deque())
    CollisionMonitorControl.override_callback(node,SimpleNamespace(data=True))
    CollisionMonitorControl.indicator_callback(node,SimpleNamespace(data=LEFT|RIGHT))
    CollisionMonitorControl.external_command_callback(node,SimpleNamespace(brake=1.))
    node.apply_lights.assert_called_with(1.,False)
    CollisionMonitorControl.indicator_callback(node,SimpleNamespace(data=RIGHT))
    assert node.indicator_bits==RIGHT
    CollisionMonitorControl.external_command_callback(node,SimpleNamespace(brake=0.))
    node.apply_lights.assert_called_with(0.,False)
    node.apply_lights.reset_mock()
    CollisionMonitorControl.vehicle_speed_callback(node,None)
    node.apply_lights.assert_not_called()
    CollisionMonitorControl.override_callback(node,SimpleNamespace(data=False))
    assert node.indicator_bits==0 and not node.external_control
