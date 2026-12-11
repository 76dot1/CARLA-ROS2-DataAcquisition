"""Compose the third-person view with its approach signal and three mirrors."""
from array import array
from functools import partial
from threading import Thread

import numpy as np
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import Image
from traffic_heads import TrafficHeads


class SignalView(Node):
    def __init__(self, world):
        super().__init__('traffic_signal_view')
        self.chase = next(a for a in world.get_actors().filter('sensor.camera.rgb')
                          if a.attributes.get('role_name') == 'rgb_chase')
        self.heads = TrafficHeads(world, self.chase)
        self.mirrors = {}
        for name in ('left', 'rear', 'right'):
            self.create_subscription(Image, f'/carla/hero/rgb_{name}/image',
                                     partial(self.update_mirror, name), 1)
        self.output = self.create_publisher(Image, '/carla/hero/rgb_view/image', 1)
        self.create_subscription(Image, '/carla/hero/rgb_chase/image', self.display, 1)
        self.runner = SingleThreadedExecutor()
        self.runner.add_node(self)
        self.worker = Thread(target=self.runner.spin, daemon=True)
        self.worker.start()

    def update_mirror(self, name, image):
        if image.encoding == 'bgra8':
            pixels = np.ndarray((image.height, image.width, 4), dtype=np.uint8,
                                buffer=image.data, strides=(image.step, 4, 1))
            self.mirrors[name] = pixels[:, ::-1].copy()

    def display(self, image):
        if image.encoding != 'bgra8' or (image.width, image.height) != (640, 480):
            self.output.publish(image)
            return

        # The manual-control window blits at native size, with a 220 px HUD on the left.
        frame = Image(header=image.header, width=800, height=600, encoding='bgra8', step=3200)
        frame.data = array('B', [0]) * (frame.step * frame.height)
        pixels = np.frombuffer(frame.data, dtype=np.uint8).reshape(600, 800, 4)
        pixels[:, :, 3] = 255
        pixels[:480, :640] = np.ndarray((480, 640, 4), dtype=np.uint8, buffer=image.data,
                                        strides=(image.step, 4, 1))
        stamp = image.header.stamp
        self.heads.render(pixels[:480, :640], stamp.sec + stamp.nanosec * 1e-9)
        for name, left in (('left', 230), ('rear', 366), ('right', 662)):
            mirror = self.mirrors.get(name)
            if mirror is not None:
                height, width = mirror.shape[:2]
                pixels[496:496 + height, left:left + width] = mirror

        self.output.publish(frame)

    def close(self):
        self.runner.shutdown()
        self.worker.join()
        self.destroy_node()
