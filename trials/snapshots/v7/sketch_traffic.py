"""Independent scenery tracks for the eight Sketch Town exhibits."""
import math
import random

import numpy as np

from collision_avoidance_system.sketch_exhibit import draw_exhibit


def rounded_path(points):
    path = [np.array(points[0], float)]
    for a,b,c in zip(points, points[1:], points[2:]):
        incoming = np.subtract(a,b)
        outgoing = np.subtract(c,b)
        radius = min(16., .46*np.linalg.norm(incoming), .46*np.linalg.norm(outgoing))
        left = b + radius*incoming/np.linalg.norm(incoming)
        right = b + radius*outgoing/np.linalg.norm(outgoing)
        for t in np.linspace(0,1,25):
            path.append((1-t)**2*left + 2*t*(1-t)*np.array(b) + t*t*right)
    path.append(points[-1])
    path = np.array(path)
    arc = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    return np.column_stack([np.interp(np.linspace(0,arc[-1],math.ceil(arc[-1]*5)),arc,v)
                            for v in path.T])


def overlaps(center, yaw, other, angle):
    # Conservative plan-view rectangles, used only by the replay auditor.
    def axes(a):
        return np.array([[math.cos(a), math.sin(a)],[-math.sin(a), math.cos(a)]])
    vehicle, model = axes(yaw), axes(angle)
    directions = np.vstack((vehicle,model))
    limits = abs(directions@vehicle.T)@[2.55,1.] + abs(directions@model.T)@[8.3,5.4]
    return np.all(abs(directions@(center-other)) < limits)


class Traffic:
    def __init__(self, labels, seed, mode="landing", selected=()):
        self.rng = random.Random(seed)
        self.tracks = {}
        self.events = {}
        self.last_draw = {}
        self.poses = {}
        self.contacts = set()
        self.crossing_end = 0.
        self.station = mode == "station"
        self.fixed = set(selected) if self.station else set()
        self.parked = dict.fromkeys(self.fixed, 0.)
        if not self.fixed.issubset(labels):
            raise ValueError("Unknown hangar")
        for group in ('알파','델타'):
            order = [key for key in labels if key.startswith(group)]
            self.rng.shuffle(order)
            if self.station:
                order.sort(key=lambda k: k in self.fixed)
            alpha = group=='알파'
            x = 52 if alpha else -7
            start = self.rng.uniform(0,3)
            for rank, key in enumerate(order):
                home = labels[key]
                slot = 3-rank if self.station else rank
                y = -49-25*slot
                points = [(x,y),(x,-21)]
                if alpha:
                    points += [(203,-21)]
                    if home[0]<180:
                        points.append((203,home[1]))
                else:
                    points += [(-242,-21),(-270,home[1])]
                track = rounded_path(points+[home])
                if self.station:
                    track = track[::-1]
                if key in self.fixed:
                    self.tracks[key] = (track, None)
                    continue
                self.tracks[key] = (track, start)
                if alpha:
                    junction = np.argmin(np.linalg.norm(track-[203,-21],axis=1))
                    self.crossing_end = max(self.crossing_end,start+junction/35+4)
                if self.station:
                    start += self.rng.uniform(6,10)
                else:
                    start += self.rng.uniform(1.3,2.5) if self.rng.random()<.65 else self.rng.uniform(4,8)
        print('seed',seed,'shared crossing window ends',round(self.crossing_end,1),flush=True)

    def update(self, debug, now, position, yaw):
        for key,(path,start) in self.tracks.items():
            idx = 0 if start is None else min(len(path)-1,max(0,int((now-start)*35)))
            if start is not None and idx==len(path)-1 and key not in self.events:
                self.events[key] = now
                if not self.station:
                    self.parked[key] = now
                print(key,'D' if self.station else 'HOME',round(now,1),flush=True)
            delta = path[min(idx+4,len(path)-1)]-path[max(0,idx-4)]
            angle = math.atan2(delta[1],delta[0])
            center = path[idx]
            self.poses[key] = (center, angle)
            if np.linalg.norm(center-position)<14 and overlaps(position,yaw,center,angle):
                self.contacts.add(key)
            if debug is None or np.linalg.norm(center-position)>150:
                continue
            moving = 0<idx<len(path)-1
            if now-self.last_draw.get(key,-10)<(.08 if moving else .65):
                continue
            self.last_draw[key] = now
            draw_exhibit(debug,.22 if moving else .91,center_x=center[0],center_y=center[1],heading=angle)
        return self.parked
