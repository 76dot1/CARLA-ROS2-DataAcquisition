"""Live CARLA view of the four matching parking lots. No recording."""
from collections import deque
import math
import time

import carla
import cv2
import numpy as np
import pygame

from collision_avoidance_system.sketch_exhibit import draw_exhibit, draw_ground_cover
from collision_avoidance_system.sketch_plaza import Plaza
from collision_avoidance_system.sketch_hangars import placements, draw_layout, parking_stop
from preview_sketch_grass import grass_image
from sketch_hangar import shade_hangar


def main():
    client = carla.Client('localhost', 2000)
    client.set_timeout(10.)
    world = client.get_world()
    town = world.get_map()
    plaza = Plaza(town)
    layout = list(placements(town))
    layout[:4] = sorted(layout[:4], key=lambda item: item[0][1])
    if len(layout) != 8 or 'sketch_town_wide' not in town.to_opendrive():
        raise SystemExit('Load the expanded Sketch Town map first.')
    library = world.get_blueprint_library()
    car_bp = library.find('vehicle.dodge.charger_2020')
    car_bp.set_attribute('color', '220,12,5')
    bp = library.find('sensor.camera.rgb')
    for key, value in [('image_size_x','960'), ('image_size_y','640'), ('sensor_tick','.08')]:
        bp.set_attribute(key, value)
    overview = carla.Transform(carla.Location(165, -21, 235), carla.Rotation(pitch=-90, yaw=0))
    camera = world.spawn_actor(bp, overview)
    car = None
    try:
        pygame.init()
        screen = pygame.display.set_mode((960, 640))
        pygame.display.set_caption('Sketch Town | F parking lots')
        font = pygame.font.Font(None, 26)
        clock = pygame.time.Clock()
        frames = deque(maxlen=1)
        camera.listen(frames.append)
        refresh = -1
        view = 0
        pinned = False
        reset = True
        names = ['Overview', 'Alpha 1', 'Alpha 2', 'Alpha 3', 'Alpha 4']
        while True:
            clock.tick(20)
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    return
                if event.type == pygame.KEYDOWN:
                    if pygame.K_0 <= event.key <= pygame.K_4:
                        view = event.key - pygame.K_0
                        pinned = reset = True
                    elif event.key == pygame.K_SPACE:
                        pinned = False
                        reset = True
            if not frames:
                continue
            frame = frames.pop()
            if frame.timestamp >= refresh:
                draw_ground_cover(world.debug, 61.)
                draw_layout(world.debug, layout, 61., keyed=True)
                plaza.draw(world.debug, 61., True)
                for center, heading in layout[:4]:
                    x, y = parking_stop(center, heading)
                    draw_exhibit(world.debug, 61., center_x=x, center_y=y, heading=heading+math.pi)
                refresh = frame.timestamp+60.
            if reset:
                if car is not None:
                    car.destroy()
                    car = None
                if view:
                    center, heading = layout[view-1]
                    n = np.array([math.cos(heading), math.sin(heading)])
                    side = np.array([-n[1], n[0]])
                    origin = np.array(center)+37*n-24*side
                    focus = np.array(center)+16*n
                    pose = carla.Transform(carla.Location(*focus, 56),
                                           carla.Rotation(pitch=-90, yaw=math.degrees(heading)+180))
                    car = world.spawn_actor(car_bp, carla.Transform(carla.Location(*origin,.4),
                                            carla.Rotation(yaw=math.degrees(heading)+90)))
                    car.apply_control(carla.VehicleControl(hand_brake=True))
                else:
                    pose = overview
                camera.set_transform(pose)
                grass = grass_image(960, 640, 90, pose)
                start = time.monotonic()
                reset = moving = passed = False
                print('View', names[view], flush=True)
            elapsed = time.monotonic()-start
            if car is not None:
                if elapsed > 1 and not moving:
                    moving = True
                    car.apply_control(carla.VehicleControl(throttle=.42))
                p = car.get_location()
                travel = (np.array([p.x,p.y])-origin) @ side
                if not passed and travel >= 48:
                    car.apply_control(carla.VehicleControl(brake=1.))
                    passed = True
                    done = time.monotonic()
                    print(names[view], 'passed', round(travel, 2), frame.frame, flush=True)
            if ((passed and time.monotonic()-done > 2) or
                    (not view and not pinned and elapsed > 5)):
                if not pinned:
                    view = (view+1) % 5
                reset = True
            rgb = cv2.cvtColor(np.frombuffer(frame.raw_data, np.uint8).reshape(640,960,4),
                               cv2.COLOR_BGRA2RGB)
            cv2.copyTo(grass, cv2.inRange(rgb, (0,126,0), (49,255,49)), rgb)
            shade_hangar(rgb)
            screen.blit(pygame.image.frombuffer(rgb, (960,640), 'RGB'), (0,0))
            title = f'{names[view]}    |    88 x 72 m    |    {"Hold" if pinned else "Auto"}'
            screen.blit(font.render(title, True, 'white', '#27312e'), (12,12))
            screen.blit(font.render('0 Overview    1-4 Lots    SPACE Auto    ESC Close', True,
                                    'white', '#27312e'), (12,605))
            pygame.display.flip()
    finally:
        if car is not None:
            car.destroy()
        camera.destroy()
        pygame.quit()


if __name__ == '__main__':
    main()
