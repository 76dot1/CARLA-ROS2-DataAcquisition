"""Decorative Sketch Town parking scenery, facing each access road."""
import math
import xml.etree.ElementTree as ET

import carla
import numpy as np


AREA_NAMES = {'B': '북단', 'I': '남단', 'G': '작전차량중대', 'H': '부대입구'}


def named_hangars(layout):
    """Number each group from top to bottom on the north-up overview."""
    for prefix, group in [('델타', layout[4:]), ('알파', layout[:4])]:
        for number, (center, _) in enumerate(sorted(group, key=lambda item: item[0][1]), 1):
            yield f'{prefix} {number}', center


def parking_stop(center, heading):
    """13 m from centre to entrance, 8 m to model nose, 1 m clearance."""
    return np.asarray(center) + 22.0*np.array([math.cos(heading), math.sin(heading)])


def parking_stops(layout):
    headings = dict(layout)
    return {name: parking_stop(center, headings[center])
            for name, center in named_hangars(layout)}


def placements(town):
    roads = ET.fromstring(town.to_opendrive())
    for lot in roads.findall('road'):
        name = lot.get('name')
        if name not in ('A_lot', 'F_lot', 'top_lot', 'lowleft_lot', 'bottom_lot'):
            continue
        geo = lot.find('planView/geometry')
        theta = math.pi - float(geo.get('hdg'))
        c, s = math.cos(theta), math.sin(theta)
        depth = float(lot.get('length')) / 2
        x = float(geo.get('x')) - depth*c
        y = -float(geo.get('y')) - depth*s
        offsets = (-30.75, -10.25, 10.25, 30.75) if name == 'A_lot' else (0.,)
        for offset in offsets:
            yield (x-offset*s, y+offset*c), theta


def draw_layout(debug, layout, lifetime, keyed=False):
    for center, heading in layout:
        draw_hangar(debug, center, lifetime, heading, keyed)


def draw_hangar(debug, center, lifetime, heading=0., keyed=True):
    x, y = 0., 0.
    c, s = math.cos(heading), math.sin(heading)

    def point(u, v, z):
        return carla.Location(center[0]+c*u-s*v, center[1]+s*u+c*v, z)
    # Use separate colour keys for the curved shell and recessed end wall.
    shell = carla.Color(1, 0, 1)
    end = carla.Color(0, 1, 1)
    if not keyed:
        shell = end = carla.Color(1, 1, 1)
    trim = carla.Color(0, 0, 0)
    stripe = carla.Color(1, 1, 0)

    def line(a, b, size, color):
        debug.draw_line(point(*a), point(*b), size, color, lifetime, True)

    def arch(offset, radius, theta):
        return x+offset, y+radius*math.cos(theta), radius*math.sin(theta)

    for angle in np.linspace(0, math.pi, 105):
        line(arch(-13, 10, angle), arch(13, 10, angle), .44, shell)
    for height in np.arange(.15, 9.95, .25):
        half = math.sqrt(100-height**2)
        line((x-13, y-half, height), (x-13, y+half, height), .36, end)
    for station in (-12.9, -6.5, 0, 6.5, 13):
        for angle in np.arange(48)*math.pi/48:
            for radius in (9.77, 10.21):
                line(arch(station, radius, angle), arch(station, radius, angle+math.pi/48),
                     .15, trim)
    for side in (-1, 1):
        line((x-13, y+side*9.75, .22), (x+13, y+side*9.75, .22), .46, trim)
        line((x-12, y+side*7, .04), (x+24, y+side*7, .04), .1, stripe)
        for z in (.5, 1.2, 1.9):
            line((x+13.1, y+side*9.95, z), (x+13.1, y+side*9.95, z+.32), .37, stripe)
