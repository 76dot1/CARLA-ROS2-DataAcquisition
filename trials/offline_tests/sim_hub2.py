import math, sys, numpy as np
sys.path[:0] = ['/home/claude/test_stub', '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/tools',
                '/home/claude/repo/team/CARLA-ROS2-DataAcquisition/src/collision_avoidance_system']
import sketch_hazards as H
from sketch_traffic import overlaps, rounded_path
exec(open('/home/claude/test_stub/test_virtual.py').read().split("path = np.column_stack")[0].split("class Fake")[0])
class Fake(H.LidarPerception):
    def __init__(self):
        self.scans, self.last_frame, self.tracks = [], None, []
        self.result = self.empty()

def sim(name, lane_x, heading, y0, y1, jet_pts, trig_xy, trig_r, jet_speed, delay=0.):
    ys = np.arange(y0, y1, .4*np.sign(y1-y0))
    route = np.column_stack([np.full(len(ys), lane_x), ys])
    n = np.array([-math.sin(heading), math.cos(heading)])
    arc = np.arange(len(ys))*.4
    jet = H.ClickJet('j', rounded_path(jet_pts), trig_xy, trig_r, jet_speed, 'x')
    lp = Fake(); s_along = 0.; lat = 0.; v = 5.75; offset = target_off = 0.; pull = 'LANE'
    last_large = hold_since = -10; contact = False; log = []; t = 0.; cruise = v; mind = 99
    for k in range(int(60/.08)):
        t = k*.08
        idx = min(len(ys)-1, int(s_along/.4))
        pos = route[idx] + lat*n
        if jet.started is None and np.linalg.norm(pos-jet.trigger_xy) < jet.trigger:
            jet.started = t + delay
        c, h = jet.pose(t) if (jet.started is None or t >= jet.started) else jet.pose(jet.started)
        local = [(*H.world_to_local(np.array(c)[None], pos, heading)[0], h-heading)]
        ahead = np.arange(idx, min(len(ys), idx+100))
        lo = target_off if pull in ('PULL','RETURN') else offset
        r = lp.process(H.merge_jet_returns(ground_scan(), local), pos, heading, route[ahead]+lo*n, arc[ahead]-arc[idx], 38., t)
        brake = r['stop'] < 2 + v*v/8; stopf = r['stop'] < 4 or (r['stop_moving'] and r['stop'] < 20)
        cap = math.sqrt(4*max(0, r['stop']-3.5))
        if r['large_near'] or r['oncoming'] is not None: last_large = t
        if pull == 'LANE' and r['oncoming'] is not None:
            pull, target_off = 'PULL', 4.; log.append(f'{t:5.1f} PULL  jet ahead {r["oncoming"]:.0f} m  car y={pos[1]:.0f}')
        shift = lat
        if pull == 'PULL' and offset > 3.85 and shift > 3.5: pull, hold_since = 'HOLD', t; log.append(f'{t:5.1f} HOLD  car x={pos[0]:.1f} y={pos[1]:.0f} shift {lat:.1f}')
        if pull == 'HOLD' and t-hold_since > 1.5 and (t-last_large > 2 or t-hold_since > 25): pull, target_off = 'RETURN', 0.; log.append(f'{t:5.1f} RETURN')
        if pull == 'RETURN' and offset < .15 and abs(shift) < .4: pull = 'LANE'; log.append(f'{t:5.1f} LANE')
        offset += float(np.clip(target_off-offset, -.12, .12))
        tgt = min(7., cap, 2.2 if pull in ('PULL','RETURN') else 7.)
        cruise = min(tgt, cruise + .108)
        if brake or stopf or pull == 'HOLD':
            cruise = 0.; 
            if brake or stopf: log.append(f'{t:5.1f} lidar stop {r["stop"]:.1f} {r["stop_cls"]} state {pull}') if not log or 'lidar stop' not in log[-1] else None
        v = cruise
        s_along += v*.08
        lat += v*.08*(offset-lat)/4.4   # pure pursuit, 4.4 m look-ahead
        if jet.started is not None and t >= jet.started and overlaps(pos, heading, c, h): contact = True
        mind = min(mind, np.linalg.norm(pos-c))
        if jet.done and pull == 'LANE' and t > 5: break
    print(name, '| contact', contact, '| min centre gap', round(mind, 1), '| end car y', round(pos[1]), 't', round(t, 1))
    for l in log: print('   ', l)


sim('E1 hub oncoming (car north on 198)', 197.75, math.pi/2, -60., 90., H.Hazards.HUB_ONCOMING, (198., -35.), 6., 4.5)
for home in ((138., 91.), None):
    pts = list(H.Hazards.HUB_ARRIVAL) + ([(203., home[1]), home] if home else [(203., 75.), (150., 75.)])
    for spd in (5.75, 4.5):
        sim(f'E2 arrival home={home} car {spd} m/s', 208.25, -math.pi/2, 69., -15., pts, (208.25, 64.), 6., 5.)
