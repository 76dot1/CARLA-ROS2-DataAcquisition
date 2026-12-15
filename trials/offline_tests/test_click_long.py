import math, sys, types
import numpy as np
sys.path[:0] = ['/home/claude/test_stub',
                '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/tools',
                '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/src/collision_avoidance_system']
import os; os.environ['SDL_VIDEODRIVER'] = 'dummy'
import pygame, carla
import sketch_hazards as H

# A straight east-west two-lane road along y=0 (lane -1 at y=+3.5 heading east, lane 1 at y=-3.5 heading west)
class WP:
    def __init__(self, x, lane):
        self.x, self.lane = x, lane
        y = 3.5 if lane == -1 else -3.5
        yaw = 0. if lane == -1 else 180.
        self.transform = types.SimpleNamespace(location=types.SimpleNamespace(x=x, y=y, z=0.),
                                               rotation=types.SimpleNamespace(yaw=yaw))
        self.lane_type = carla.LaneType.Driving; self.lane_width = 7.; self.is_junction = False
    def step(self, d):  # along the lane direction
        nx = self.x + (d if self.lane == -1 else -d)
        return [WP(nx, self.lane)] if -1200 <= nx <= 1200 else []
    def next(self, d): return self.step(d)
    def previous(self, d): return self.step(-d)
    def get_left_lane(self): return WP(self.x, 1 if self.lane == -1 else -1)
    def get_right_lane(self):
        s = types.SimpleNamespace(lane_type=carla.LaneType.Shoulder); return s
class Town:
    def get_waypoint(self, loc, project_to_road=True, lane_type=None):
        return WP(float(np.clip(loc.x, -1200, 1200)), -1 if loc.y >= 0 else 1)
    def generate_waypoints(self, d):
        return [WP(x, l) for x in np.arange(-1200, 1200, d) for l in (-1, 1)]
class World:
    def get_blueprint_library(self): return types.SimpleNamespace(filter=lambda n: [])
class Debug:
    def __init__(self): self.n = 0
    def draw_line(self, *a, **k): self.n += 1

pygame.init(); screen = pygame.display.set_mode((800, 480))
route = np.column_stack([np.arange(-1000, 1000, .4), np.full(5000, 3.5)])
headings = np.zeros(len(route))
hz = H.Hazards(World(), Town(), route, headings, [], 0., allow_people=True)
mm = hz.minimap
w = mm.to_world(mm.px([[50., 3.5]])[0]); print('minimap roundtrip ~(50,3.5):', w.round(1))
ev = lambda b, xy: types.SimpleNamespace(type=pygame.MOUSEBUTTONDOWN, button=b, pos=tuple(mm.px([xy])[0]))
hz.handle([ev(1, (50, 3.5)), ev(3, (150, 3.5)), ev(2, (100, 3.5)), types.SimpleNamespace(type=pygame.KEYDOWN)])
for j in hz.jets:
    print(j.key, j.kind, 'start', j.path[0].round(1), 'end', j.path[-1].round(1), 'len', round(j.arc[-1], 1))
print('walkers', [(w.key, w.start.round(1), w.end.round(1), w.done) for w in hz.walkers])
# ego drives east at 7 m/s; jets trigger by distance and move
dbg = Debug(); pos = np.array([-60., 3.5])
for k in range(300):
    t = k*.08; pos[0] += 7*.08
    hz.update(dbg, t, pos.copy(), 0.)
for j in hz.jets:
    print(j.key, 'started', None if j.started is None else round(j.started, 1), 'done', j.done, 'at', np.round(j.cached, 1))
print('contacts (no avoidance in this test, expected some)', hz.contacts, 'draw calls', dbg.n)
hz.draw(screen, pos, [((0., 0.), 0.)]); print('minimap draw ok')
print('can_pull sample', H.can_pull_over(Town(), route[:50]).all())
