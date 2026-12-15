"""Static, stylized air-show jet on the D lot of Sketch Town."""
import math

import carla


EXHIBIT_SCALE = 1.05


def draw_ground_cover(debug, lifetime):
    """Fill gaps beneath the flat Sketch Town road and parking meshes."""
    green = carla.Color(0, 1, 0)
    for y in range(-390, 391, 6):
        # The 6.2 m stroke stays below the pavement even at full thickness.
        start = carla.Location(-520, y, -3.25)
        end = carla.Location(740, y, -3.25)
        debug.draw_line(start, end, 6.2, green, lifetime, True)


def draw_exhibit(debug, lifetime, *, center_x=-16.0, center_y=-26.0,
                 altitude=0.0, heading=0.0):
    # CARLA debug strokes saturate at very low RGB values under auto exposure.
    graphite = carla.Color(0, 0, 0)
    steel = carla.Color(1, 1, 1)
    glass = carla.Color(0, 0, 1)

    cos_heading, sin_heading = math.cos(heading), math.sin(heading)

    def point(x, y, z):
        length = .90*x*EXHIBIT_SCALE
        span = .79*y*EXHIBIT_SCALE
        return carla.Location(center_x + length*cos_heading - span*sin_heading,
                              center_y + length*sin_heading + span*cos_heading,
                              altitude + .78*z*EXHIBIT_SCALE)

    def stroke(a, b, width, color):
        debug.draw_line(point(*a), point(*b), .79*width*EXHIBIT_SCALE, color, lifetime, True)

    for sign in (-1, 1):
        for i in range(32):
            y = i * .2
            stroke((-3.1 - .23*y, sign*y, 1.68), (4.1 - 1.16*y, sign*y, 1.68),
                   .23, steel if i == 27 else graphite)
        for i in range(17):
            y = i * .21
            stroke((-7.4 - .12*y, sign*y, 1.85), (-3.7 - .83*y, sign*y, 1.85),
                   .24, graphite)
        for i in range(15):
            z = i * .21
            y = sign * (.78 + .28*z)
            stroke((-7.3 - .23*z, y, 2 + z), (-3.6 - 1.08*z, y, 2 + z),
                   .25, steel if i == 12 else graphite)
        stroke((-7.2, sign*.65, 1.84), (2.5, sign*.57, 1.84), 1.17, graphite)
        stroke((-7.6, sign*.65, 1.84), (-7.15, sign*.65, 1.84), .96, graphite)

    for i in range(76):
        x = -7 + .2*i
        radius = min(1., (8.4-x)*.19, .75+(x+7)*.12)
        for j in range(10):
            angle = j*math.pi/5
            y = radius*.86*math.cos(angle)
            z = 1.94 + radius*.78*math.sin(angle)
            stroke((x,y,z), (x+.24,y,z), max(.1,.59*radius), graphite)
    for i in range(21):
        x = 1.1 + i*.2
        height = .9*math.sin(math.pi*i/20)
        stroke((x,-.52,2.61+height), (x,.52,2.61+height), .29, glass if 6 <= i <= 15 else graphite)
    for x,y in [(4.3,0),(-2.6,1.35),(-2.6,-1.35)]:
        stroke((x,y,.46), (x,y,1.8), .18, graphite)
        stroke((x,y-.21,.42), (x,y+.21,.42), .84, graphite)


if __name__ == '__main__':
    client = carla.Client('localhost', 2000)
    client.set_timeout(10.)
    world = client.get_world()
    if 'sketch_town' not in world.get_map().to_opendrive():
        raise SystemExit('Load Sketch Town first.')
    draw_ground_cover(world.debug, 600.)
    draw_exhibit(world.debug, 600.)
    world.get_spectator().set_transform(carla.Transform(
        carla.Location(-33, -13, 10), carla.Rotation(pitch=-23, yaw=-37)))
