"""Operate the CARLA intersection lamps independently of the ego driver."""
import time

import carla
import rclpy
from rclpy.node import Node

from .sketch_markings import SketchMarkings
from .sketch_plaza import Plaza
from .sketch_hangars import placements, draw_layout
from .sketch_exhibit import draw_exhibit, draw_ground_cover
from .signal_timing import JunctionSignals
from .yield_signs import draw_yield_signs, yield_signs


def supplemental_stop_paint(road, network):
    """World scenery for the two surveyed, unmarked Town05 approaches."""
    if road.name.rsplit('/', 1)[-1] not in ('Town05_Opt', 'Town05'):
        return []
    strokes = []
    for x, y, advance in ((-173.45, -91.66, 2.8), (-202.6, -88.2, .75)):
        anchor = carla.Location(x, y)
        approach, _, line = min(network.stops, key=lambda row: row[2].location.distance(anchor))
        if line.location.distance(anchor) > .7:
            continue
        forward = line.get_forward_vector()
        right = line.get_right_vector()
        for lane, _ in approach.lanes.values():
            lateral = (lane.transform.location-line.location).dot(right)
            center = line.location + right*lateral + forward*advance + carla.Vector3D(z=.035)
            half = right * (lane.lane_width/2-.04)
            for i in range(7):
                stripe = center + forward*((i-3)*.055)
                strokes.append((stripe-half, stripe+half))
    return strokes


class SignalEnvironment(Node):
    def __init__(self):
        super().__init__('junction_lamps')
        self.client = carla.Client('localhost', 2000)
        self.client.set_timeout(2.)
        self.world = self.network = self.viewer = None
        self.last_frame = None
        self.next_discovery = 0.
        self.create_timer(.05, self.update)

    def close(self):
        if self.network is not None:
            try:
                self.network.close()
            except RuntimeError:
                pass
        self.world = self.network = self.viewer = self.last_frame = None

    def update(self):
        try:
            if time.monotonic() >= self.next_discovery:
                self.next_discovery = time.monotonic() + 1.
                world = self.client.get_world()
                if self.world is None or self.world.id != world.id:
                    self.close()
                    road = world.get_map()
                    self.network = JunctionSignals(world, road)
                    self.paint = supplemental_stop_paint(road, self.network)
                    self.yield_signs = yield_signs(road, self.network.approaches)
                    self.next_paint = 0.
                    self.sketch = "sketch_town" in road.to_opendrive()
                    self.plaza = Plaza(road) if self.sketch and 'name="G_plaza"' in road.to_opendrive() else None
                    self.hangars = tuple(placements(road)) if self.sketch else ()
                    self.markings = SketchMarkings(road) if self.sketch else None
                    self.next_exhibit = 0.
                    self.world = world
                if self.viewer is None or not self.viewer.is_alive:
                    self.viewer = next((c.parent for c in world.get_actors().filter('sensor.camera.rgb')
                                        if c.attributes.get('role_name') == 'rgb_front' and c.parent
                                        and c.parent.attributes.get('role_name') == 'hero'), None)
            if self.world is None:
                return
            snapshot = self.world.get_snapshot()
            if snapshot.frame == self.last_frame:
                return
            self.last_frame = snapshot.frame
            now = snapshot.timestamp.elapsed_seconds
            if self.sketch and now >= self.next_exhibit:
                draw_ground_cover(self.world.debug, 61.)
                self.markings.draw(self.world.debug)
                draw_exhibit(self.world.debug, 61.)
                draw_layout(self.world.debug, self.hangars, 61.)
                if self.plaza:
                    self.plaza.draw(self.world.debug, 61., False)
                self.next_exhibit = now + 60.
            if self.markings and self.markings.signal and snapshot.frame % 4 == 0:
                self.markings.draw_lamps(self.world.debug, now, .5)
            if now >= self.next_paint:
                self.next_paint = now + 3.
                for start, end in self.paint:
                    self.world.debug.draw_line(start, end, .07, carla.Color(8, 8, 8),
                                               life_time=4., persistent_lines=False)
            self.network.apply(now)
            viewer = snapshot.find(self.viewer.id) if self.viewer is not None else None
            if viewer is not None:
                pose = viewer.get_transform()
                self.network.draw_nearby(pose, now)
                draw_yield_signs(self.world.debug, self.yield_signs, pose.location, now)
        except RuntimeError as exc:
            self.close()
            self.get_logger().warning(f'Waiting for CARLA intersection lamps: {exc}', throttle_duration_sec=3.)


def main():
    rclpy.init()
    node = SignalEnvironment()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.close()
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
