"""Surface paint and the three-lamp signal for the Sketch Town review."""
import xml.etree.ElementTree as ET

import carla
import cv2
import numpy as np
from pathlib import Path


class SketchMarkings:
    def __init__(self, town):
        self.paint = []
        self.signal = []
        root = ET.fromstring(town.to_opendrive())
        roads = {node.get('name'): node for node in root.findall('road')}
        if not all(name in roads for name in ('B', 'I', 'G_in', 'H_gate')):
            return
        white, yellow = carla.Color(2, 2, 2), carla.Color(5, 3, 0)

        def lanes(name, distance, ids=(-1, 1)):
            road_id = int(roads[name].get('id'))
            return [town.get_waypoint_xodr(road_id, k, distance) for k in ids]

        def point(wp, fraction):
            t = wp.transform
            p = t.location + t.get_right_vector() * (wp.lane_width * fraction)
            return carla.Location(p.x, p.y, p.z + .055)

        def centre(name, distance):
            a, b = lanes(name, distance)
            p = (a.transform.location + b.transform.location) / 2
            return carla.Location(p.x, p.y, p.z + .055)

        for name in ('B', 'I', 'G_in', 'G_plaza', 'H_gate'):
            if name not in roads or (name == 'G_plaza' and roads[name].find("lanes/laneSection/right/lane[@type='driving']") is None):
                continue
            length = float(roads[name].get('length'))
            for distance in range(0, int(length), 2 if name == 'H_gate' else 7):
                end = min(distance + (2 if name == 'H_gate' else 3), length-.01)
                if name == 'H_gate':
                    self.paint.append((centre(name, distance), centre(name, end), .16, yellow))
                else:
                    self.paint.append((centre(name, distance), centre(name, end), .16, white))
            if name == 'H_gate':
                for distance in range(30, int(length), 6):
                    for a, b in zip(lanes(name, distance), lanes(name, min(distance+3, length-.01))):
                        self.paint.append((point(a, .5), point(b, .5), .16, white))

        stops = [('B', 3), ('I', 3), ('G_in', 2)]
        stops += [(name, float(roads[name].get('length'))-3) for name in ('B', 'I')]
        for name, distance in stops:
            a, b = lanes(name, distance)
            self.paint.append((point(a, .5), point(b, .5), .38, white))

        # Face inbound traffic at the H end of the plaza.
        _, incoming = lanes('H_gate', 1.)
        _, stop = lanes('H_gate', 10.)
        outer = lanes('H_gate', 10., (2,))[0]
        self.paint.append((point(stop, -.5), point(outer, .5), .38, white))
        t = incoming.transform
        right = t.get_right_vector()

        def fixture(offset, height, forward=0.):
            p = t.location + right * offset + t.get_forward_vector() * forward
            return carla.Location(p.x, p.y, p.z + height)

        metal = carla.Color(1, 1, 1)
        dark = carla.Color(0, 0, 0)
        self.paint.extend([
            (fixture(7, 0), fixture(7, 5.6), .24, metal),
            (fixture(7, 5.6), fixture(-1.3, 5.6), .23, metal),
            (fixture(-1.55, 5.34), fixture(.8, 5.34), .90, dark),
        ])
        self.signal = [fixture(offset, 5.34, -.58) for offset in (-1.23, -.4, .43)]

        self.face_corners = [fixture(u, z, -.65) for u,z in
                             [(-1.69,5.82),(.89,5.82),(.89,4.86),(-1.69,4.86)]]
        source = cv2.imread(str(Path(__file__).with_name('signal_face.png')))
        face = cv2.cvtColor(source[66:194, 23:377], cv2.COLOR_BGR2RGB)
        y, x = np.indices(face.shape[:2])
        face[(face.min(axis=2)>150) & (y<16)] = (24,26,30)
        self.faces = []
        for active in range(3):
            texture = face.copy()
            for j, cx in enumerate((58,176,292)):
                lens = (x-cx)**2 + (y-69)**2 < 46**2
                if j != active:
                    texture[lens] = texture[lens]//9+5
                else:
                    texture[lens] = np.clip(texture[lens]*1.4,0,255)
            self.faces.append(texture)

    def render_face(self, rgb, frame):
        if not self.signal:
            return
        h,w = rgb.shape[:2]
        matrix = np.asarray(frame.transform.get_inverse_matrix())
        focal = w/(2*np.tan(np.radians(frame.fov/2)))
        x,y,z,_ = matrix @ np.array([[p.x,p.y,p.z,1] for p in self.face_corners]).T
        if min(x)<1 or max(x)>100:
            return
        dst = np.float32(np.column_stack((w/2+focal*y/x,h/2-focal*z/x)))
        if dst[1,0] <= dst[0,0]:
            return
        transform = cv2.getPerspectiveTransform(np.float32([[0,0],[353,0],[353,127],[0,127]]),dst)
        cv2.warpPerspective(self.faces[self.active],transform,(w,h),dst=rgb,borderMode=cv2.BORDER_TRANSPARENT)

    def draw(self, debug, lifetime=61.):
        for a, b, width, color in self.paint:
            debug.draw_line(a, b, width, color, lifetime, True)

    def draw_lamps(self, debug, now, lifetime=.25):
        phase = now % 23
        active = 0 if phase < 10 else 2 if phase < 20 else 1
        self.active = active
        colors = (carla.Color(2, 0, 0), carla.Color(3, 2, 0), carla.Color(0, 2, 0))
        for i, lamp in enumerate(self.signal):
            top = carla.Location(lamp.x, lamp.y, lamp.z+.09)
            bottom = carla.Location(lamp.x, lamp.y, lamp.z-.09)
            debug.draw_line(bottom, top, .48, colors[i] if i == active else carla.Color(0, 0, 0),
                            lifetime, True)
