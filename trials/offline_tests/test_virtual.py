import math, sys, time
import numpy as np
sys.path[:0] = ['/home/claude/test_stub',
                '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/tools',
                '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/src/collision_avoidance_system']
import sketch_hazards as H

# real-scan stand-in: the same ray pattern hitting flat ground + a car box
def ground_scan(extra=()):
    e = H._ELEV[H._ELEV < 0][:, None]; a = H._AZ[None]
    r = H.LIDAR_Z / -np.sin(e) * np.ones_like(a)
    pts = np.stack([r*np.cos(e)*np.cos(a), r*np.cos(e)*np.sin(a), np.broadcast_to(-H.LIDAR_Z, r.shape)], -1).reshape(-1, 3)
    pts = pts[np.linalg.norm(pts, axis=1) < H.LIDAR_RANGE]
    return np.vstack([pts, *extra]) if extra else pts

class Fake(H.LidarPerception):
    def __init__(self):
        self.scans, self.last_frame, self.tracks = [], None, []
        self.result = self.empty()

path = np.column_stack([np.arange(0, 40, .4), np.zeros(100)]); arc = path[:, 0].copy()
def run(jets_at, frames=8, v_ego=0., reach=38., extra=()):
    lp = Fake(); r = None; tt = []
    for f in range(frames):
        t = f*.08; pos = np.array([v_ego*t, 0.])
        jets = [j(t) for j in jets_at]                 # world (center, heading)
        t0 = time.perf_counter()
        local = [(*H.world_to_local(np.array(c)[None], pos, 0.)[0], h) for c, h in jets]
        raw = H.merge_jet_returns(ground_scan(extra), local)
        r = lp.process(raw, pos, 0., path + [pos[0], 0], arc, reach, t)
        tt.append(time.perf_counter()-t0)
    return r, np.mean(tt)*1000

def show(name, rt):
    r, ms = rt
    cl = [(c['cls'], round(c['length'], 1), round(c['height'], 1), np.round(c['center'], 1).tolist(),
           np.round(c.get('vel_world', [0, 0]), 1).tolist()) for c in r['clusters']]
    print(f"{name:30s} stop={r['stop']:.1f} cls={r['stop_cls']} moving={r['stop_moving']} oncoming={r['oncoming']} large_near={r['large_near']} {ms:.0f}ms")
    print('   ', cl)

pts, grid = H.jet_returns([(20., 0., 0.)])
print('jet at 20m: hits', len(pts), 'x', pts[:, 0].min().round(1), pts[:, 0].max().round(1),
      'y', pts[:, 1].min().round(1), pts[:, 1].max().round(1), 'z', (pts[:, 2]-H.GROUND_Z).min().round(2), (pts[:, 2]-H.GROUND_Z).max().round(2))
show('A static jet nose-on 20m', run([lambda t: ((20., 0.), 0.)]))
show('A2 static jet side-on 22m', run([lambda t: ((22., 0.), math.pi/2)]))
show('B oncoming jet left lane', run([lambda t: ((40 - 4.5*t, -7.), math.pi)], frames=10))
show('C crossing jet approaching', run([lambda t: ((20., 14 - 4*t), -math.pi/2)], frames=10))
show('F jet beyond reach=10', run([lambda t: ((22., 0.), 0.)], reach=10.))
show('G parked jet off road', run([lambda t: ((22., 12.), 0.)]))
show('H empty', run([]))
show('I far jet 70m', run([lambda t: ((70., 0.), 0.)]))
# occlusion: a car box behind the jet should vanish
car = np.column_stack([np.full(200, 35.), np.random.uniform(-1, 1, 200), np.random.uniform(-2., -1., 200)])
r, _ = run([lambda t: ((20., 0.), math.pi/2)], extra=(car,))
print('car behind jet hidden:', not any(abs(c['center'][0]-35) < 2 for c in r['clusters']))
# full-circle case: jet right next to ego
t0=time.perf_counter(); p,_=H.jet_returns([(4., 8., .3)]); print('close jet hits', len(p), round((time.perf_counter()-t0)*1000), 'ms')
t0=time.perf_counter(); H.jet_returns([(30., 5*k-15, .1*k) for k in range(7)]); print('7 jets', round((time.perf_counter()-t0)*1000), 'ms')
