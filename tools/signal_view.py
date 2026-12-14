"""Compose the third-person road view, mirrors and left cross-traffic camera."""
from array import array
from functools import partial
from threading import Thread

import cv2
import numpy as np
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import Image
from collision_avoidance_system.signal_timing import JunctionSignals


class SignalView(Node):
    def __init__(self, world):
        super().__init__('traffic_signal_view')
        network = JunctionSignals(world, world.get_map())
        self.signal_positions = [mount[2] for _, mount in network.virtual]
        self.mirrors = {}
        for name in ('left', 'rear', 'right'):
            self.create_subscription(Image, f'/carla/hero/rgb_{name}/image',
                                     partial(self.update_mirror, name), 1)
        self.cross_left = None
        self.create_subscription(Image, '/carla/hero/rgb_cross_left/image',
                                 self.update_cross_left, 1)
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

    def update_cross_left(self, image):
        if image.encoding != 'bgra8' or not image.width or not image.height:
            return
        pixels = np.ndarray((image.height, image.width, 4), dtype=np.uint8,
                            buffer=image.data, strides=(image.step, 4, 1))
        # This is a direct side view. Only the three rear-facing mirrors are flipped.
        if image.width > 160 or image.height > 120:
            scale = min(160 / image.width, 120 / image.height)
            size = (max(1, round(image.width * scale)), max(1, round(image.height * scale)))
            pixels = cv2.resize(pixels, size, interpolation=cv2.INTER_AREA)
        stamp = image.header.stamp
        self.cross_left = (stamp.sec + stamp.nanosec * 1e-9, pixels)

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
        now = stamp.sec + stamp.nanosec * 1e-9
        # Align the side view with the road horizon in the empty right margin.
        cv2.putText(pixels, 'LEFT CROSS TRAFFIC', (646, 185), cv2.FONT_HERSHEY_SIMPLEX,
                    0.43, (245, 245, 245, 255), 1, cv2.LINE_AA)
        if self.cross_left is not None and abs(now - self.cross_left[0]) <= 0.6:
            side = self.cross_left[1]
            h, w = side.shape[:2]
            x = 640 + (160 - w) // 2
            pixels[194:194 + h, x:x + w] = side
        else:
            cv2.putText(pixels, 'NO IMAGE', (682, 240), cv2.FONT_HERSHEY_SIMPLEX,
                        0.43, (175, 175, 175, 255), 1, cv2.LINE_AA)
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
