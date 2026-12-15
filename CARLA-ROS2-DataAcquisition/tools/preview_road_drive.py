"""Live driver's-eye inspection of the Sketch Town roads."""
from collections import deque
import argparse
import math
import time
import xml.etree.ElementTree as ET

import carla
import cv2
import numpy as np
import pygame

from collision_avoidance_system.sketch_exhibit import draw_ground_cover
from collision_avoidance_system.sketch_hangars import placements, draw_layout
from collision_avoidance_system.sketch_markings import SketchMarkings
from collision_avoidance_system.sketch_plaza import Plaza
from preview_sketch_grass import grass_image
from sketch_hangar import shade_hangar

COURSES = ('B', 'I', 'C1', 'C2', 'E12', 'E23', 'G_in', 'H_gate')


def green_lamp(rgb):
    # Look for a green lens with a dark housing extending to its left.
    upper = rgb[:rgb.shape[0]//2]
    r, g, b = cv2.split(upper)
    green = cv2.inRange(cv2.subtract(g, cv2.max(r,b)), 50, 255)
    for x, y, w, h, area in cv2.connectedComponentsWithStats(green)[2][1:]:
        if area < 12 or not .35 < w/h < 2.5 or x < 3*w:
            continue
        housing = upper[y:y+h, x-3*w:x]
        if np.mean(housing.max(axis=2) < 105) > .28:
            return True
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", choices=COURSES, default="B")
    parser.add_argument("--repeat", action="store_true")
    args = parser.parse_args()
    client = carla.Client('localhost', 2000)
    client.set_timeout(10.)
    world = client.get_world()
    town = world.get_map()
    roads = {r.get('name'): r for r in ET.fromstring(town.to_opendrive()).findall('road')}
    markings = SketchMarkings(town)
    plaza = Plaza(town)
    hangars = tuple(placements(town))
    lib = world.get_blueprint_library()
    car_bp = lib.find('vehicle.dodge.charger_2020')
    cam_bp = lib.find('sensor.camera.rgb')
    width, height = 800, 480
    for key, value in [('image_size_x', width), ('image_size_y', height), ('sensor_tick', '.07')]:
        cam_bp.set_attribute(key, str(value))
    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption('Sketch Town | Driver view')
    font = pygame.font.Font(None, 26)
    clock = pygame.time.Clock()
    index = COURSES.index(args.start)
    refresh = -1.
    peak = 0.
    try:
        while True:
            name = COURSES[index]
            road = roads[name]
            length = float(road.get('length'))
            lane = -1
            samples = [town.get_waypoint_xodr(int(road.get('id')), lane, float(s))
                       for s in np.arange(4., length-1., .65)]
            if name == 'H_gate':
                plaza_road = roads['G_plaza']
                plaza_end = float(plaza_road.get('length'))
                samples = [town.get_waypoint_xodr(int(road.get('id')), 1, float(s))
                           for s in np.arange(32., 0., -.25)]
                samples.extend(town.get_waypoint_xodr(int(plaza_road.get('id')), 1, float(s))
                               for s in np.arange(plaza_end-.1, plaza_end-35., -.25))
                stop_index = next(i for i, wp in enumerate(samples) if wp.s <= 10.)
            points = np.array([[w.transform.location.x, w.transform.location.y] for w in samples])
            distances = np.r_[0., np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
            angles = np.unwrap(np.radians([w.transform.rotation.yaw for w in samples]))
            bends = np.abs(np.gradient(angles, distances))
            pose = samples[0].transform
            pose.location.z += .35
            vehicle = world.spawn_actor(car_bp, pose)
            camera = None
            frames = deque(maxlen=1)
            finished = None
            reported_h = False
            waiting = False
            released = False
            green_frames = 0
            cycle_start = None
            started = time.monotonic()
            next_index = index if args.repeat else (index+1) % len(COURSES)
            peak = 0.
            worst = 0.
            try:
                camera = world.spawn_actor(
                    cam_bp, carla.Transform(carla.Location(x=1.45, z=1.55),
                                            carla.Rotation(pitch=-4)), attach_to=vehicle)
                camera.listen(frames.append)
                refresh = -1.
                while True:
                    clock.tick(20)
                    advance = False
                    for event in pygame.event.get():
                        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                            return
                        if event.type == pygame.KEYDOWN:
                            if pygame.K_1 <= event.key <= pygame.K_8:
                                next_index = event.key-pygame.K_1
                                advance = True
                            elif event.key == pygame.K_SPACE:
                                advance = True
                    if advance:
                        break
                    if not frames:
                        continue
                    frame = frames.pop()
                    if frame.timestamp >= refresh:
                        draw_ground_cover(world.debug, 61.)
                        markings.draw(world.debug)
                        draw_layout(world.debug, hangars, 61., keyed=True)
                        plaza.draw(world.debug, 61., True)
                        refresh = frame.timestamp+60.
                    rgb = cv2.cvtColor(np.frombuffer(frame.raw_data,np.uint8).reshape(height,width,4),
                                       cv2.COLOR_BGRA2RGB)
                    if cycle_start is None:
                        cycle_start = frame.timestamp
                    markings.draw_lamps(world.debug, frame.timestamp-cycle_start if name == 'H_gate' else frame.timestamp)
                    state = vehicle.get_transform()
                    pos = np.array([state.location.x, state.location.y])
                    speed = vehicle.get_velocity().length()
                    if time.monotonic()-started < .6:
                        vehicle.apply_control(carla.VehicleControl(brake=1.))
                    else:
                        errors = np.linalg.norm(points-pos, axis=1)
                        nearest = int(errors.argmin())
                        progress = distances[nearest]
                        remaining = distances[-1]-progress
                        if name == 'H_gate' and not reported_h and samples[nearest].road_id == int(plaza_road.get('id')):
                            print('H to G: vehicle crossed into G', frame.frame, flush=True)
                            reported_h = True
                        peak = max(speed, peak)
                        worst = max(worst, errors[nearest])
                        aim = min(np.searchsorted(distances, progress+max(3.5,speed*.48)), len(points)-1)
                        dx, dy = points[aim]-pos
                        error = math.atan2(dy,dx)-math.radians(state.rotation.yaw)
                        turn = math.atan2(2*3.*math.sin(error), max(1.,math.hypot(dx,dy)))
                        steer = float(np.clip(turn/.55, -.8, .8))
                        ahead = np.searchsorted(distances, progress+max(7.,speed*1.3))
                        curve = np.max(bends[nearest:max(nearest+1, ahead)])
                        target = min(60/3.6, math.sqrt(2.5/max(curve,.001)),
                                     math.sqrt(4.5*max(0.,remaining-2.5)))
                        if name == 'H_gate' and not released:
                            gap = distances[stop_index]-progress-vehicle.bounding_box.extent.x
                            target = min(6., math.sqrt(3.*max(0.,gap-1.2)))
                            if gap < 1.6 and speed < .15:
                                if not waiting:
                                    print('Stopped, estimated bumper gap', round(gap,2), flush=True)
                                    waiting = True
                                green_frames = green_frames+1 if green_lamp(rgb) else 0
                                if green_frames >= 3:
                                    print('Green detected by RGB', frame.frame, flush=True)
                                    released = True
                        delta = target-speed
                        vehicle.apply_control(carla.VehicleControl(
                            throttle=float(np.clip(delta*.27, 0., .9)),
                            brake=.65 if waiting and not released else float(np.clip(-delta*.19, 0., .8)), steer=steer))
                        if finished is None and ((remaining < 4.5 and speed < .65) or
                                                 time.monotonic()-started > 120):
                            print(name, 'peak km/h', round(peak*3.6,1),
                                  'remaining', round(remaining,1), 'max error', round(worst,2), flush=True)
                            finished = time.monotonic()
                        if finished is not None and time.monotonic()-finished > 1.5:
                            break
                    mask = cv2.inRange(rgb, (0, 126, 0), (49, 255, 49))
                    view = np.asarray(frame.transform.get_inverse_matrix())
                    focal = width/(2*math.tan(math.radians(frame.fov/2)))
                    for lamp in markings.signal:
                        x, y, z, _ = view @ [lamp.x, lamp.y, lamp.z, 1.]
                        if x > 1.:
                            u, v = round(width/2+focal*y/x), round(height/2-focal*z/x)
                            if 0 <= u < width and 0 <= v < height:
                                cv2.circle(mask, (u,v), max(3, round(focal*.7/x)), 0, -1)
                    if cv2.countNonZero(mask):
                        cv2.copyTo(grass_image(width, height, frame.fov, frame.transform), mask, rgb)
                    shade_hangar(rgb)
                    plaza.render_sign(rgb, frame)
                    markings.render_face(rgb, frame)
                    screen.blit(pygame.image.frombuffer(rgb, (width,height), 'RGB'), (0,0))
                    for y, label in [(12, f'{index+1}/8    {name}    |    {speed*3.6:4.0f} km/h'),
                                     (444, '1-8 Select road    SPACE Next    ESC Close')]:
                        screen.blit(font.render(label, True, 'white', '#16242c'), (12,y))
                    pygame.display.flip()
            finally:
                if camera is not None:
                    camera.destroy()
                vehicle.destroy()
            index = next_index
    finally:
        pygame.quit()


if __name__ == '__main__':
    main()
