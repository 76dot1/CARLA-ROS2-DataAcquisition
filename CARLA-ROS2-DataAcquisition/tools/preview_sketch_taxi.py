"""Live road-centre animation for the Sketch Town decorative exhibit."""
from collections import deque
import argparse
import math
import time
import xml.etree.ElementTree as ET

import carla
import numpy as np
import pygame
import cv2

from preview_sketch_grass import grass_image
from sketch_hangar import approach_camera, shade_hangar
from collision_avoidance_system.sketch_plaza import Plaza
from collision_avoidance_system.sketch_hangars import placements, draw_layout, parking_stops

from collision_avoidance_system.sketch_exhibit import EXHIBIT_SCALE, draw_exhibit, draw_ground_cover


def c_straight(town):
    road = ET.fromstring(town.to_opendrive()).find("road[@name='C1']")
    length = float(road.get('length'))
    def position(s):
        a, b = [town.get_waypoint_xodr(int(road.get('id')), k, s).transform.location
                for k in (-1, 1)]
        return np.array([a.x+b.x, a.y+b.y]) / 2
    return position, length


def park_pair(world, town, position, cars):
    origin = position(80.)
    tangent = position(82.) - position(78.)
    tangent /= np.linalg.norm(tangent)
    normal = np.array([-tangent[1], tangent[0]])
    lane = town.get_waypoint(carla.Location(*origin, 0.))
    shoulder = lane.get_right_lane()
    if not shoulder or shoulder.lane_type != carla.LaneType.Shoulder:
        raise RuntimeError('Expected a paved shoulder')
    edge = lane.lane_width + shoulder.lane_width
    bp = world.get_blueprint_library().find('vehicle.dodge.charger_2020')
    for side, color in [(-1, '200,10,10'), (1, '10,40,200')]:
        bp.set_attribute('color', color)
        xy = origin + side * normal * (edge - 1.35)
        yaw = math.degrees(math.atan2(*tangent[::-1])) + (180 if side < 0 else 0)
        car = world.spawn_actor(bp, carla.Transform(carla.Location(*xy, .35),
                                                   carla.Rotation(yaw=yaw)))
        cars.append(car)
        car.apply_control(carla.VehicleControl(hand_brake=True))
        lights = carla.VehicleLightState
        car.set_light_state(lights(lights.LeftBlinker | lights.RightBlinker))
    time.sleep(1.)
    # Conservative top-down separation from the entire wing-width strip.
    # Include a full stroke thickness beyond the outermost wing stroke.
    radius = (31 * .2 + .23) * .79 * EXHIBIT_SCALE
    gaps = []
    for side, car in zip((-1, 1), cars):
        vertices = car.bounding_box.get_world_vertices(car.get_transform())
        corners = np.array([(v.x, v.y) for v in vertices])
        minimum = math.inf
        for s in np.linspace(60, 100, 801):
            dx, dy = position(s+2) - position(s-2)
            axis = np.array([-dy, dx]) / math.hypot(dx, dy)
            minimum = min(minimum, np.min((corners-position(s)) @ (side*axis)) - radius)
        print('side', side, 'minimum projected margin', minimum, flush=True)
        gaps.append(minimum)
    return gaps


def f_parking(town):
    """Follow E north, round the corner, then stop outside Alpha 2."""
    roads = {r.get('name'): r for r in ET.fromstring(town.to_opendrive()).findall('road')}
    lot = roads['F_lot']
    depth = float(lot.get('length'))
    width = sum(float(w.get('a')) for w in lot.findall('.//lane/width'))
    target = parking_stops(tuple(placements(town)))['알파 2']
    approach = roads['E12'].find('planView/geometry')
    start = np.array([float(approach.get('x')), -float(approach.get('y')) + float(approach.get('length'))])
    radius = start[1] - target[1] - float(approach.get('length'))
    pivot = np.array([start[0]-radius, target[1]+radius])
    straight = start[1]-pivot[1]
    end_turn = straight + radius * math.pi/2
    total = end_turn + pivot[0]-target[0]

    def position(s):
        if s < straight:
            return start - [0, s]
        if s < end_turn:
            angle = (s-straight)/radius
            return pivot + radius*np.array([math.cos(angle), -math.sin(angle)])
        return target + [total-min(total, s), 0]

    return position, total, depth, width


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--clearance', action='store_true')
    modes.add_argument('--park-f', action='store_true')
    args = parser.parse_args()
    check = args.clearance
    args.park_f = not check
    client = carla.Client('localhost', 2000)
    client.set_timeout(10.)
    world = client.get_world()
    town = world.get_map()
    if 'sketch_town' not in town.to_opendrive():
        raise SystemExit('Load Sketch Town first.')
    plaza = Plaza(town)
    layout = tuple(placements(town))
    if args.park_f:
        position, length, depth, width = f_parking(town)
    else:
        position, length = c_straight(town)
    bp = world.get_blueprint_library().find('sensor.camera.rgb')
    for key, value in [('image_size_x', '800'), ('image_size_y', '480'), ('sensor_tick', '.08')]:
        bp.set_attribute(key, value)
    frames = deque(maxlen=1)
    camera = world.spawn_actor(bp, carla.Transform(carla.Location(z=40)))
    cars = []
    try:
        if check:
            gaps = park_pair(world, town, position, cars)
        pygame.init()
        screen = pygame.display.set_mode((800, 480))
        pygame.display.set_caption('Sketch Town | E to F | R to replay' if args.park_f else 'Sketch Town | C | ESC to close')
        font = pygame.font.Font(None, 26)
        camera.listen(frames.append)
        clock = pygame.time.Clock()
        distance = 54. if check else 0.
        if args.park_f:
            distance = 0.
            stopped = False
        refresh = -1.
        last = time.monotonic()
        report = -1
        grass_reported = False
        hangar_reported = False
        while True:
            events = pygame.event.get()
            if args.park_f and any(e.type == pygame.KEYDOWN and e.key == pygame.K_r for e in events):
                distance = 0.
                stopped = False
            if any(e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE)
                   for e in events):
                break
            clock.tick(15)
            if not frames:
                continue
            frame = frames.pop()
            if frame.timestamp >= refresh:
                draw_ground_cover(world.debug, 61.)
                draw_layout(world.debug, layout, 61., keyed=True)
                plaza.draw(world.debug, 61., True)
                refresh = frame.timestamp + 60.
            now = time.monotonic()
            speed = (2. if 69 < distance < 92 else 5.) if check else 9.
            if args.park_f:
                speed = min(5., math.sqrt(1.6 * (length-distance)))
            distance += speed * min(now-last, .2)
            if args.park_f:
                distance = min(distance, length)
                if distance == length and not stopped:
                    print('Stopped at F', position(distance), depth, width, flush=True)
                    stopped = True
            if check and distance > 106:
                distance = 54.
            last = now
            x, y = position(distance)
            dx, dy = position(distance+2) - position(distance-2)
            heading = math.atan2(dy, dx)
            draw_exhibit(world.debug, .17, center_x=x, center_y=y, heading=heading)
            if args.park_f:
                camera.set_transform(approach_camera(x, y, length-distance))
            if check:
                camera.set_transform(carla.Transform(carla.Location(x, y, 31),
                                                     carla.Rotation(pitch=-90, yaw=-90)))
            pixels = np.frombuffer(frame.raw_data, np.uint8).reshape(480, 800, 4)
            rgb = cv2.cvtColor(pixels, cv2.COLOR_BGRA2RGB)
            mask = cv2.inRange(rgb, (0, 126, 0), (49, 255, 49))
            if cv2.countNonZero(mask):
                texture = grass_image(800, 480, frame.fov, frame.transform)
                cv2.copyTo(texture, mask, rgb)
                if not grass_reported:
                    print('Textured ground pixels:', cv2.countNonZero(mask), flush=True)
                    grass_reported = True
            shell, wall = shade_hangar(rgb)
            if args.park_f and stopped and not hangar_reported and shell and wall:
                print('F visible: shell, end wall pixels', shell, wall, flush=True)
                hangar_reported = True
            screen.blit(pygame.image.frombuffer(rgb, (800, 480), 'RGB'), (0, 0))
            if check:
                label = f'C    |    Projected margin    L {gaps[0]:.2f} m    R {gaps[1]:.2f} m'
            if args.park_f:
                label = f'E  >  F      {length-distance:.1f} m to stop    |    {speed*3.6:.1f} km/h'
                if stopped:
                    label = 'F   |   PARKED OUTSIDE     |     R  replay'
            screen.blit(font.render(label, True, 'white', '#27312e'), (12, 12))
            pygame.display.flip()
            if int(distance/(5 if check else 50)) != report:
                report = int(distance/(5 if check else 50))
                print(f'frame {frame.frame}  {distance % length:.1f} m  ({x:.1f}, {y:.1f})', flush=True)
    finally:
        for car in cars:
            car.destroy()
        camera.destroy()
        pygame.quit()


if __name__ == '__main__':
    main()
