from bisect import bisect_left
from itertools import groupby

import carla
from agents.navigation.local_planner import RoadOption
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import UInt8


def turn_indicators(route):
    """Plan lamps up to 200 route metres before each turn, after the previous junction."""
    result = ['off'] * len(route)
    poses = [wp.transform for wp, _ in route]
    distances = [0.]
    for a, b in zip(poses, poses[1:]):
        distances.append(distances[-1] + a.location.distance(b.location))

    def junction(index):
        wp = route[index][0]
        return wp.junction_id if wp.is_junction else None

    approach = 0
    for junction_id, indices in groupby(range(len(route)), junction):
        if junction_id is None:
            continue
        section = list(indices)
        entry, exit_ = section[0], section[-1]
        before = poses[max(0, entry - 1)].rotation.yaw
        after = poses[min(exit_ + 1, len(route) - 1)].rotation.yaw
        angle = (after - before + 180) % 360 - 180
        if abs(angle) > 35:
            direction = 'right' if angle > 0 else 'left'
        else:
            labels = {RoadOption.LEFT: 'left', RoadOption.RIGHT: 'right'}
            direction = next((labels[route[i][1]] for i in section if route[i][1] in labels), 'off')
        if direction != 'off':
            start = bisect_left(distances, distances[entry] - 200., approach, entry)
            result[start:exit_+1] = [direction] * (exit_ + 1 - start)
        approach = exit_ + 1
    return result


class Indicators:
    """Publish maneuver intent to the vehicle light controller."""
    def __init__(self, ego, node):
        self.ego = ego
        self.publisher = node.create_publisher(
            UInt8, '/carla/hero/indicator_request',
            QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.left = int(carla.VehicleLightState.LeftBlinker)
        self.right = int(carla.VehicleLightState.RightBlinker)
        self.mask = self.left | self.right
        self.state = None
        self.requested = None

    def set(self, direction):
        bits = {'left': self.left, 'right': self.right, 'hazard': self.mask, 'off': 0}[direction]
        if direction != self.requested:
            self.publisher.publish(UInt8(data=bits))
            self.requested = direction
            self.state = None
        if self.state != direction and int(self.ego.get_light_state()) & self.mask == bits:
            print(f'CARLA lamps confirmed: {direction}', flush=True)
            self.state = direction
