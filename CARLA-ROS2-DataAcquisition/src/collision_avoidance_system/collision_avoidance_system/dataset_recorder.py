#!/usr/bin/env python3
"""Records training data for YOLOPX while driving.

Press 'r' to start/stop recording. Every frame gets saved with the same id
in images, det_annotations, da_seg_annotations, ll_seg_annotations,
seg_images and depth_images. The 2d boxes come from projecting the carla
3d bounding boxes into the camera (see the bounding box tutorial in the
carla docs) and then cropping them to the segmentation pixels.
Output goes to $DATASET_ROOT, no train/val split here.
"""
import json
import os
import select
import sys
import termios
import threading
import time
import tty

import carla
import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from message_filters import ApproximateTimeSynchronizer, Subscriber
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Bool

# cityscapes colors used by the carla segmentation camera (rgb order)
DA_COLORS = [(128, 64, 128), (157, 234, 50)]  # road + road line
LL_COLOR = (157, 234, 50)
CATEGORY_COLORS = {
    "car": [(0, 0, 142)],
    "truck": [(0, 0, 70)],
    "bus": [(0, 60, 100)],
    "motor": [(0, 0, 230), (255, 0, 0)],  # motorcycle + rider
    "bike": [(119, 11, 32), (255, 0, 0)],
    "person": [(220, 20, 60)],
}
MAX_DETECT_DIST = 60.0
MIN_BOX_SIZE = 8
MIN_VISIBLE_PX = 20  # below this the object is considered occluded


class DatasetRecorder(Node):

    def __init__(self):
        super().__init__('dataset_recorder')
        self.bridge = CvBridge()
        self.recording = False
        self.count = 0
        self.session = time.strftime('%Y%m%d_%H%M%S')

        # DATASET_ROOT overrides, otherwise save next to the project
        project_root = os.environ.get(
            'CARLA_PROJECT_ROOT',
            os.path.join(os.environ['HOME'], 'CARLA/CARLA_PROJECT_MIGRATE'))
        self.root = os.environ.get(
            'DATASET_ROOT', os.path.join(project_root, 'yolopx_dataset'))
        for sub in ('images', 'det_annotations', 'da_seg_annotations', 'll_seg_annotations',
                    'seg_images', 'depth_images'):
            os.makedirs(os.path.join(self.root, sub), exist_ok=True)

        # direct carla connection to read the actor bounding boxes
        self.client = carla.Client(os.environ.get('CARLA_HOST', 'localhost'),
                                   int(os.environ.get('CARLA_PORT', '2000')))
        self.client.set_timeout(10.0)
        self.world = self.client.get_world()
        self.camera = None  # found after the stack spawned
        self.K = None

        rgb_sub = Subscriber(self, Image, '/carla/hero/kitti_rgb/image')
        seg_sub = Subscriber(self, Image, '/carla/hero/kitti_seg/image')
        dep_sub = Subscriber(self, Image, '/carla/hero/kitti_depth/image')
        self.sync = ApproximateTimeSynchronizer([rgb_sub, seg_sub, dep_sub],
                                                queue_size=10, slop=0.05)
        self.sync.registerCallback(self.frame_callback)

        self.create_subscription(Bool, '/dataset_recorder/record', self.record_callback, 10)

        threading.Thread(target=self.key_loop, daemon=True).start()
        self.get_logger().info(f"dataset root: {self.root}")
        self.get_logger().info("press 'r' to start/stop recording")

    def record_callback(self, msg):
        self.set_recording(msg.data)

    def set_recording(self, on):
        if on == self.recording:
            return
        self.recording = on
        if on:
            self.get_logger().info("RECORDING started")
        else:
            self.get_logger().info(f"RECORDING stopped ({self.count} frames this session)")

    def key_loop(self):
        if not sys.stdin.isatty():
            return
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            while rclpy.ok():
                if select.select([sys.stdin], [], [], 0.2)[0]:
                    ch = sys.stdin.read(1)
                    if ch in ('r', 'R'):
                        self.set_recording(not self.recording)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

    def find_camera(self):
        for a in self.world.get_actors().filter('sensor.camera.rgb'):
            if a.attributes.get('role_name') == 'kitti_rgb':
                return a
        return None

    @staticmethod
    def build_projection_matrix(w, h, fov_deg):
        focal = w / (2.0 * np.tan(fov_deg * np.pi / 360.0))
        K = np.identity(3)
        K[0, 0] = K[1, 1] = focal
        K[0, 2] = w / 2.0
        K[1, 2] = h / 2.0
        return K

    @staticmethod
    def category_of(actor):
        if actor.type_id.startswith('walker.'):
            return 'person'
        base = actor.attributes.get('base_type', 'car')
        return {'motorcycle': 'motor', 'bicycle': 'bike'}.get(base, base if base in
                                                              ('car', 'truck', 'bus') else 'car')

    def project_boxes(self, seg, width, height):
        """project 3d bounding boxes of nearby vehicles/walkers to 2d."""
        if self.camera is None or not self.camera.is_alive:
            self.camera = self.find_camera()
            if self.camera is None:
                return []
            self.K = self.build_projection_matrix(
                width, height, float(self.camera.attributes.get('fov', '90')))

        cam_tf = self.camera.get_transform()
        w2c = np.array(cam_tf.get_inverse_matrix())
        cam_loc = cam_tf.location
        fwd = cam_tf.get_forward_vector()

        actors = list(self.world.get_actors().filter('vehicle.*')) + \
            list(self.world.get_actors().filter('walker.pedestrian.*'))

        objects = []
        obj_id = 0
        for actor in actors:
            if actor.attributes.get('role_name') == 'hero':
                continue
            loc = actor.get_transform().location
            ray = loc - cam_loc
            if loc.distance(cam_loc) > MAX_DETECT_DIST:
                continue
            if fwd.dot(ray) < 1.0:  # behind the camera
                continue

            xs, ys = [], []
            for vert in actor.bounding_box.get_world_vertices(actor.get_transform()):
                p = np.array([vert.x, vert.y, vert.z, 1.0])
                p_cam = np.dot(w2c, p)
                # ue4 axes to camera axes: (x,y,z) -> (y,-z,x)
                depth = p_cam[0]
                if depth < 0.1:
                    continue
                p_img = np.dot(self.K, [p_cam[1], -p_cam[2], depth])
                xs.append(p_img[0] / p_img[2])
                ys.append(p_img[1] / p_img[2])
            if len(xs) < 4:
                continue

            x1 = max(0.0, min(xs)); y1 = max(0.0, min(ys))
            x2 = min(float(width - 1), max(xs)); y2 = min(float(height - 1), max(ys))
            if x2 - x1 < MIN_BOX_SIZE or y2 - y1 < MIN_BOX_SIZE:
                continue

            category = self.category_of(actor)
            # skip objects that are fully hidden behind something
            region = seg[int(y1):int(y2) + 1, int(x1):int(x2) + 1]
            mask = np.zeros(region.shape[:2], dtype=bool)
            for color in CATEGORY_COLORS.get(category, []):
                b, g, r = color[2], color[1], color[0]
                mask |= (region[:, :, 0] == b) & (region[:, :, 1] == g) & (region[:, :, 2] == r)
            if int(np.count_nonzero(mask)) < MIN_VISIBLE_PX:
                continue

            # projected box is loose when the car is seen at an angle,
            # crop it to the actual class pixels
            rows, cols = np.nonzero(mask)
            tx1 = x1 + float(cols.min()); tx2 = x1 + float(cols.max())
            ty1 = y1 + float(rows.min()); ty2 = y1 + float(rows.max())
            if tx2 - tx1 < MIN_BOX_SIZE or ty2 - ty1 < MIN_BOX_SIZE:
                continue

            objects.append({
                "category": category,
                "id": obj_id,
                "box2d": {"x1": round(tx1, 1), "y1": round(ty1, 1),
                          "x2": round(tx2, 1), "y2": round(ty2, 1)},
            })
            obj_id += 1
        return objects

    def color_mask(self, seg, rgb_color):
        b, g, r = rgb_color[2], rgb_color[1], rgb_color[0]
        return (seg[:, :, 0] == b) & (seg[:, :, 1] == g) & (seg[:, :, 2] == r)

    def frame_callback(self, rgb_msg, seg_msg, dep_msg):
        if not self.recording:
            return
        rgb = self.bridge.imgmsg_to_cv2(rgb_msg, desired_encoding='bgr8')
        seg = self.bridge.imgmsg_to_cv2(seg_msg, desired_encoding='bgr8')
        dep = self.bridge.imgmsg_to_cv2(dep_msg, desired_encoding='passthrough')

        frame_id = f"{self.session}_{self.count:06d}"

        cv2.imwrite(os.path.join(self.root, 'images', frame_id + '.jpg'), rgb)
        cv2.imwrite(os.path.join(self.root, 'seg_images', frame_id + '.png'), seg)
        dep_vis = np.clip(np.nan_to_num(dep, nan=0.0) / 80.0 * 255.0, 0, 255).astype(np.uint8)
        cv2.imwrite(os.path.join(self.root, 'depth_images', frame_id + '.png'), dep_vis)

        da = np.zeros(seg.shape[:2], dtype=np.uint8)
        for color in DA_COLORS:
            da[self.color_mask(seg, color)] = 255
        cv2.imwrite(os.path.join(self.root, 'da_seg_annotations', frame_id + '.png'), da)

        ll = np.where(self.color_mask(seg, LL_COLOR), 255, 0).astype(np.uint8)
        cv2.imwrite(os.path.join(self.root, 'll_seg_annotations', frame_id + '.png'), ll)

        try:
            objects = self.project_boxes(seg, rgb_msg.width, rgb_msg.height)
        except RuntimeError as e:
            self.get_logger().warn(f"bounding boxes skipped this frame: {e}")
            objects = []
        det = {"name": frame_id, "frames": [{"objects": objects}]}
        with open(os.path.join(self.root, 'det_annotations', frame_id + '.json'), 'w') as f:
            json.dump(det, f)

        self.count += 1
        if self.count % 25 == 0:
            self.get_logger().info(f"recorded {self.count} frames")


def main(args=None):
    rclpy.init(args=args)
    node = DatasetRecorder()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
