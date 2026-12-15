"""Optional rclpy binding. Importing this module does not require ROS2."""
import json
import time
from .ros2_thin import MessageBridge


def create_node(session, *, synthetic=False, event_sink=None):
    import rclpy
    from rclpy.node import Node
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
    from std_msgs.msg import String

    class ThinNode(Node):
        def __init__(self):
            # Separate relative namespaces; no actuator publisher/subscriber exists.
            super().__init__('thin_core', namespace='m4_synthetic' if synthetic else 'm4')
            self.bridge = MessageBridge(session, synthetic=synthetic)
            self.bridge.poll(time.monotonic())
            qos = QoSProfile(history=HistoryPolicy.KEEP_LAST, depth=1,
                             reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.VOLATILE)
            self.outputs = {name: self.create_publisher(String, name, qos)
                            for name in ('motion_target', 'control_command', 'status')}
            self.inputs = [self.create_subscription(String, name,
                          lambda msg, k=kind: self.receive(k, msg), qos)
                          for name, kind in (('world_state', 'world'), ('simulation_clock', 'clock'))]
            self.watchdog = self.create_timer(.05, lambda: self.emit(self.bridge.poll(time.monotonic())))

        def receive(self, kind, msg):
            now = time.monotonic()
            if event_sink is not None:
                event_sink(dict(event='receive', kind=kind, wire=msg.data, monotonic_s=now))
            self.emit(self.bridge.receive(kind, msg.data, now))

        def emit(self, result):
            if result is None:
                return
            values = self.bridge.wire_result(result)
            values['status'] = json.dumps(dict(session=session, synthetic=synthetic,
                                              status=result.status, actuator_bound=False))
            if event_sink is not None:
                event_sink(dict(event='output', status=result.status, wire=values,
                                integral=self.bridge.core.controller.integral,
                                monotonic_s=time.monotonic()))
            for name, value in values.items():
                self.outputs[name].publish(String(data=value))

    return ThinNode()


def main():
    import argparse
    parser = argparse.ArgumentParser(description='M4 transport-only node, no CARLA actuator')
    parser.add_argument('--session', required=True)
    parser.add_argument('--synthetic', action='store_true')
    args, ros_args = parser.parse_known_args()
    import rclpy
    rclpy.init(args=ros_args)
    node = None
    try:
        node = create_node(args.session, synthetic=args.synthetic)
        rclpy.spin(node)
    finally:
        if node is not None:
            node.emit(node.bridge.fail('NODE_SHUTDOWN'))
            node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
