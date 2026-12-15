"""Open-front scenery for the Sketch Town previews."""

import carla
import cv2
import numpy as np


def shade_hangar(rgb):
    wall = cv2.inRange(rgb, (0, 120, 120), (80, 255, 255))
    shell = cv2.inRange(rgb, (120, 0, 120), (255, 80, 255))
    rgb[wall != 0] = (90, 100, 111)
    rows, cols = np.nonzero(shell)
    if rows.size:
        brightness = (rows.max()-rows)*85//max(1, int(np.ptp(rows)))
        rgb[rows, cols] = brightness[:, None] + np.array([115, 119, 124])
    return rows.size, cv2.countNonZero(wall)


def approach_camera(x, y, remaining):
    progress = min(1., max(0., (63.-remaining)/45.))
    t = progress*progress*(3-2*progress)
    return carla.Transform(carla.Location(x+24, y+19*(1-t), 25-19*t),
                           carla.Rotation(pitch=-35+31*t, yaw=-145-35*t))
