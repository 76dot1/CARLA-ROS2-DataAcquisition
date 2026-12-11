"""Render horizontal signal heads at CARLA world positions in a chase image."""
from dataclasses import dataclass
import math

import carla
import cv2
import numpy as np

from collision_avoidance_system.signal_timing import JunctionSignals


def draw_head(scene, x, y, radius, through, left=False, red_amber=False, *, has_straight=True, has_left=True):
    """Four lenses, from the approaching driver's left to right."""
    centers = [x + round(k * radius) for k in (-3.9, -1.3, 1.3, 3.9)]
    half_height = radius + max(2, radius // 2)
    cv2.rectangle(scene, (centers[0]-half_height, y-half_height),
                  (centers[-1]+half_height, y+half_height), (40, 40, 37, 255), -1)
    red, amber, green = (45, 47, 255), (16, 172, 255), (76, 255, 45)
    lamps = [(red, through == carla.TrafficLightState.Red),
             (amber, through == carla.TrafficLightState.Yellow or red_amber),
             (green, left), (green, through == carla.TrafficLightState.Green)]
    for index, (cx, (color, lit)) in enumerate(zip(centers, lamps)):
        if (index == 3 and not has_straight) or (index == 2 and not has_left):
            continue
        cv2.circle(scene, (cx, y), radius+1, (16, 17, 16, 255), -1, cv2.LINE_AA)
        lens = color if lit else tuple(round(c * .13) + 13 for c in color)
        if index == 2:
            cv2.arrowedLine(scene, (cx+radius-1, y), (cx-radius+1, y), (*lens, 255),
                            max(2, radius//2), cv2.LINE_AA, tipLength=.5)
        else:
            cv2.circle(scene, (cx, y), radius, (*lens, 255), -1, cv2.LINE_AA)


@dataclass
class NativeHead:
    light: object
    location: object
    stops: list
    checked_from: object = None
    checked_at: float = -1
    visible: bool = False


class TrafficHeads:
    def __init__(self, world, camera):
        self.world = world
        self.camera = camera
        self.ego = camera.parent
        self.road = world.get_map()
        self.fov = float(camera.attributes['fov'])
        self.heads = []
        for light in world.get_actors().filter('traffic.traffic_light'):
            stops = light.get_stop_waypoints() or light.get_affected_lane_waypoints()
            for box in light.get_light_boxes():
                self.heads.append(NativeHead(light, box.location, stops))

        self.network = JunctionSignals(world, self.road)
        self.virtual = self.network.virtual

    def in_sight(self, head, eye, now):
        # Cache visibility between nearby frames; never paint a lamp through a building.
        if (head.checked_from is None or head.checked_from.distance(eye) > 2
                or now - head.checked_at > .5):
            hits = self.world.cast_ray(eye, head.location)
            head.visible = not any(hit.location.distance(head.location) > 1.2 for hit in hits)
            head.checked_from, head.checked_at = eye, now
        return head.visible

    def render(self, scene, now):
        transform = self.camera.get_transform()
        eye = transform.location
        matrix = np.asarray(transform.get_inverse_matrix())
        height, width = scene.shape[:2]
        focal = width / (2 * math.tan(math.radians(self.fov) / 2))

        def camera_point(p):
            return (matrix @ (p.x, p.y, p.z, 1))[:3]

        def project(point):
            depth, side, up = point
            if depth < 1:
                return None
            return round(width/2 + focal*side/depth), round(height/2 - focal*up/depth), depth

        ego_location = self.ego.get_location()
        lane = self.road.get_waypoint(ego_location)
        relevant = {a for a, _, _ in self.network.stops_for(lane)} if lane else set()
        candidates = []
        for approach, mount in self.virtual:
            pole, mast, head = mount
            if head.distance(eye) > 65:
                continue
            if not approach.faces_driver(eye, head):
                continue
            head_point = camera_point(head)
            pos = project(head_point)
            if pos is None:
                continue
            x, y, depth = pos
            if not (0 <= x < width and 0 <= y < height):
                continue
            # Only draw the head if the sight line is clear, including on flyovers.
            if any(hit.location.distance(head) > 1.2 for hit in self.world.cast_ray(eye, head)):
                continue
            thickness = max(1, round(focal * .12 / depth))
            if pole is not None:
                elbow = camera_point(mast)
                for a, b in ((camera_point(pole), elbow), (elbow, head_point)):
                    if a[0] > b[0]:
                        a, b = b, a
                    if b[0] < 1:
                        continue
                    if a[0] < 1:
                        a = a + (b-a) * ((1-a[0])/(b[0]-a[0]))
                        a[0] = 1.
                    cv2.line(scene, project(a)[:2], project(b)[:2],
                             (104, 105, 99, 255), thickness, cv2.LINE_AA)
            aspect = approach.phase(now)
            radius = max(1, min(4, round(focal*.17/depth)))
            draw_head(scene, x, y, radius, *aspect, has_straight=approach.has_straight, has_left=approach.has_left)
            if approach in relevant:
                candidates.append((head.distance(ego_location), abs(x-width/2), pos, aspect, None, approach))

        for head in self.heads:
            if head.location.distance(eye) > 55:
                continue
            approach = self.network.by_native.get(head.light.id)
            if approach not in relevant:
                continue
            pos = project(camera_point(head.location))
            if pos and 0 <= pos[0] < width and 0 <= pos[1] < height:
                # Compose all four lenses at the camera frame timestamp.
                # A native actor exposes only one through color at the current tick.
                aspect = approach.phase(now)
                candidates.append((head.location.distance(ego_location), abs(pos[0]-width/2), pos, aspect, head, approach))
        for _, _, pos, aspect, head, approach in sorted(candidates, key=lambda item: item[:2]):
            if head is None or self.in_sight(head, eye, now):
                self.draw_compact(scene, pos, focal, aspect, approach)
                break

    @staticmethod
    def draw_compact(scene, pos, focal, aspect, approach):
        x, y, depth = pos
        radius = max(3, min(6, round(focal * .20 / depth)))
        draw_head(scene, x, y, radius, *aspect, has_straight=approach.has_straight, has_left=approach.has_left)
