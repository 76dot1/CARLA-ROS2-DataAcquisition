import math, sys
import numpy as np
sys.path[:0] = ['/home/claude/test_stub',
                '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/tools',
                '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/src/collision_avoidance_system']
import sketch_hazards as H

rng = np.random.default_rng(0)

def box(cx, cy, length, width, height, heading=0., n=900):
    """Points on the surface of a box standing on the ground (world frame, z above ground)."""
    u = rng.uniform(-.5, .5, (n, 3)) * [length, width, height]
    face = rng.integers(0, 3, n)
    u[np.arange(n), face] = np.sign(rng.uniform(-1, 1, n)) * np.array([length, width, height])[face] / 2
    u[:, 2] += height / 2
    c, s = math.cos(heading), math.sin(heading)
    x = cx + u[:, 0]*c - u[:, 1]*s
    y = cy + u[:, 0]*s + u[:, 1]*c
    return np.column_stack([x, y, u[:, 2]])

def scan(world_pts, pos, yaw):
    """World points -> sensor frame (+ ground and ego body clutter)."""
    loc = H.world_to_local(world_pts[:, :2], np.asarray(pos, float), yaw)
    pts = np.column_stack([loc, world_pts[:, 2] + H.GROUND_Z])
    ground = np.column_stack([rng.uniform(-20, 50, 3000), rng.uniform(-30, 30, 3000), np.full(3000, H.GROUND_Z + .02)])
    body = np.column_stack([rng.uniform(-2.4, 2.4, 200), rng.uniform(-1, 1, 200), rng.uniform(-1.4, -.9, 200)])
    return np.vstack([pts, ground, body])

class Fake(H.LidarPerception):
    def __init__(self):
        self.scans, self.last_frame, self.tracks = [], None, []
        self.result = self.empty()

path = np.column_stack([np.arange(0, 40, .4), np.zeros(100)])
arc = path[:, 0].copy()
def run(objs_at, frames=6, pos0=(0., 0.), v_ego=0., reach=38.):
    lp = Fake()
    r = None
    for f in range(frames):
        t = f*.08
        pos = np.array([pos0[0] + v_ego*t, pos0[1]])
        pts = np.vstack([o(t) for o in objs_at])
        p = path + [pos[0], 0]
        r = lp.process(scan(pts, pos, 0.), pos, 0., p, arc, reach, t)
    return r

def show(name, r):
    cl = [(c['cls'], round(c['length'], 1), round(c['height'], 1), np.round(c['center'], 1).tolist(),
           np.round(c.get('vel_world', [0, 0]), 1).tolist()) for c in r['clusters']]
    print(f"{name:28s} stop={r['stop']:.1f} cls={r['stop_cls']} oncoming={r['oncoming']} large_near={r['large_near']}")
    print('   clusters', cl)

# A: stationary jet stand-in (bus 10 x 2.6 x 3.2) blocking the lane 20 m ahead
show('A static jet in lane', run([lambda t: box(20, 0, 10, 2.6, 3.2)]))
# B: oncoming jet stand-in in the opposite lane (left = negative y), 4.5 m/s
show('B oncoming jet left lane', run([lambda t: box(35 - 4.5*t, -7, 10, 2.6, 3.2, math.pi)], frames=8))
# C: crossing jet moving from the right (+y) toward the lane, 4 m/s, still outside corridor
show('C crossing jet approaching', run([lambda t: box(18, 9 - 4*t, 10, 2.6, 3.2, -math.pi/2)], frames=8))
# D: pedestrian 12 m ahead slightly right
show('D pedestrian', run([lambda t: box(12, .5, .5, .5, 1.8, n=250)]))
# E: car 15 m ahead
show('E car', run([lambda t: box(15, 0, 4.6, 1.9, 1.45)]))
# F: object beyond reach (goal) should not stop
show('F jet beyond reach=10', run([lambda t: box(20, 0, 10, 2.6, 3.2)], reach=10.))
# G: ego driving at 7 m/s past a parked jet on the shoulder 6 m right -> no stop
show('G parked jet on shoulder', run([lambda t: box(25, 6.5, 10, 2.6, 3.2)], v_ego=7.))
# H: nothing
show('H empty road', run([lambda t: np.zeros((0, 3))]))

# corridor geometry checks
ins, al = H.corridor_hits(np.array([[5., 0.], [5., 3.], [-3., 0.], [45., 0.]]), path, arc)
print('corridor inside', ins.tolist(), 'along', al.round(1).tolist())
# frame transforms round trip
p = np.array([[10., 2.]]); pos = np.array([3., -4.]); yaw = .7
print('roundtrip', np.allclose(H.local_to_world(H.world_to_local(p, pos, yaw), pos, yaw), p))
# local y is to the right: world point south (+y) of an east-facing car
print('right is +y_local', H.world_to_local(np.array([[0., 5.]]), np.zeros(2), 0.).tolist())
# bev renders
lp = Fake(); lp.result = lp.process(scan(box(20, 0, 10, 2.6, 3.2), np.zeros(2), 0.), np.zeros(2), 0., path, arc, 38, 0.)
img = lp.bev(decision='STOP JET 12.5m'); print('bev', img.shape, img.dtype)
