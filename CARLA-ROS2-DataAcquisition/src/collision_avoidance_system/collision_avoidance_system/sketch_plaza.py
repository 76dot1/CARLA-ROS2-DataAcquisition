"""G plaza scenery and the departure pose in the plaza's local frame."""
import math
from pathlib import Path
import cv2
import numpy as np
import xml.etree.ElementTree as ET

import carla


class Plaza:
    def __init__(self, town):
        road = ET.fromstring(town.to_opendrive()).find("road[@name='G_plaza']")
        geo = road.find('planView/geometry')
        self.x, self.y = float(geo.get('x')), -float(geo.get('y'))
        self.angle = -float(geo.get('hdg'))
        # Pre-rendered UnGungseo lettering: 평화를 원하는자 전쟁을 준비하라
        self.sign = cv2.imread(str(Path(__file__).with_name('plaza_sign.png')), 0)
        self.middle = float(road.get('length'))/2

    def point(self, u, v, z):
        c, s = math.cos(self.angle), math.sin(self.angle)
        return carla.Location(self.x+c*u-s*v, self.y+s*u+c*v, z)

    def departure(self):
        return carla.Transform(self.point(self.middle, -1.75, .35),
                               carla.Rotation(yaw=180+math.degrees(self.angle)))

    def draw(self, debug, lifetime, keyed):
        stone = carla.Color(1, 0, 1) if keyed else carla.Color(1, 1, 1)
        pane = carla.Color(0, 1, 1) if keyed else carla.Color(0, 0, 1)
        dark = carla.Color(0, 0, 0)
        gold = carla.Color(1, 1, 0)
        white = carla.Color(1, 1, 1)

        def line(a, b, thickness, color):
            def pt(u, v, z):
                return self.point(self.middle+u, v, z)
            debug.draw_line(pt(*a), pt(*b), thickness, color, lifetime, True)

        # A two-storey office with ribbon windows facing the departure bay.
        for i in range(40):
            z = .1 + i*.2
            window = 1.1 <= z <= 3.1 or 5.1 <= z <= 7.1
            for v in (-22, -10):
                line((-12,v,z), (12,v,z), .29, pane if window else stone)
            for u in (-12,12):
                line((u,-22,z), (u,-10,z), .29, stone)
        for i in range(51):
            v = -22.25 + .25*i
            line((-12.4,v,8.1), (12.4,v,8.1), .36, dark)
        for u in range(-12,13,2):
            for z in (1,5):
                line((u,-9.82,z), (u,-9.82,z+2.2), .11, dark)
        for z in (0.25,4.,7.9):
            line((-12,-9.84,z), (12,-9.84,z), .22, dark)
        for u in (-2,0,2):
            line((u,-9.68,0), (u,-9.68,3.3), .17, dark)
        for i in range(13):
            line((-2,-9.78,i*.25), (2,-9.78,i*.25), .31, pane)
        for i in range(10):
            v = -10 + i*.25
            line((-3,v,3.45), (3,v,3.45), .36, dark)
        line((-3,-7.68,3.47), (3,-7.68,3.47), .14, gold)
        for u in (-2.7,2.7):
            line((u,-7.9,0), (u,-7.9,3.4), .17, dark)
        for z in np.linspace(4.86, 7.14, 14):
            line((-10,-9.53,z), (10,-9.53,z), .2, dark)
        for z in (4.82, 7.18):
            line((-10,-9.39,z), (10,-9.39,z), .045, gold)
        # Raster spans in the facade plane, also visible to other CARLA cameras.
        mask = cv2.resize(self.sign, (400, 48), interpolation=cv2.INTER_AREA)
        for row, pixels in enumerate(mask):
            z = 7.2-(row+.5)*.05
            edges = np.flatnonzero(np.diff(np.r_[False, pixels>65, False]))
            for start, end in edges.reshape(-1, 2):
                line((start*.05-10,-9.37,z), (end*.05-10,-9.37,z), .055, gold)
        for v in (-3.5,0.):
            line((-4,v,.035), (4,v,.035), .09, white)
        line((4,-3.5,.035), (4,0.,.035), .09, white)
        for u in (-10,-20,-30):
            line((u+2,-1.75,.035), (u-2,-1.75,.035), .14, white)
            for sign in (-1,1):
                line((u-2,-1.75,.035), (u-.6,-1.75+sign*.85,.035), .14, white)

    def render_sign(self, rgb, frame):
        """Resolve fine strokes at preview resolution using the captured camera pose."""
        points = [self.point(self.middle+u, -9.35, z)
                  for u,z in [(-10,7.2),(10,7.2),(10,4.8),(-10,4.8)]]
        view = np.array(frame.transform.get_inverse_matrix())
        x,y,z,_ = view @ np.array([[p.x,p.y,p.z,1] for p in points]).T
        if min(x) <= 0:
            return
        h,w = rgb.shape[:2]
        f = w/(2*math.tan(math.radians(frame.fov)/2))
        dst = np.float32(np.column_stack((w/2+f*y/x,h/2-f*z/x)))
        src = np.float32([[0,0],[900,0],[900,108],[0,108]])
        matrix = cv2.getPerspectiveTransform(src, dst)
        alpha = cv2.resize(self.sign, (900,108), interpolation=cv2.INTER_AREA)/255.
        panel = np.uint8([19,29,37]+alpha[:,:,None]*np.array([236,188,90]))
        cv2.rectangle(panel,(3,3),(896,104),(205,165,83),2)
        cv2.warpPerspective(panel, matrix, (w,h), dst=rgb, borderMode=cv2.BORDER_TRANSPARENT)
