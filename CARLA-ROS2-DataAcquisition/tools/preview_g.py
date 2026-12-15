"""Live G plaza departure preview. Uses a scripted throttle, no recording."""
from collections import deque
import math
import time

import carla
import cv2
import numpy as np
import pygame

from collision_avoidance_system.sketch_plaza import Plaza
from collision_avoidance_system.sketch_exhibit import draw_ground_cover
from preview_sketch_grass import grass_image
from sketch_hangar import shade_hangar


def main():
    client = carla.Client('localhost', 2000)
    client.set_timeout(10)
    world = client.get_world()
    town = world.get_map()
    plaza = Plaza(town)
    library = world.get_blueprint_library()
    bp = library.find('sensor.camera.rgb')
    for key, value in [('image_size_x','960'), ('image_size_y','600'), ('sensor_tick','.08')]:
        bp.set_attribute(key, value)
    car_bp = library.find('vehicle.dodge.charger_2020')
    car_bp.set_attribute('color', '210,8,4')
    camera = world.spawn_actor(bp, carla.Transform(plaza.point(42,22,14)))
    car = None
    try:
        pygame.init()
        screen = pygame.display.set_mode((960,600))
        pygame.display.set_caption('Sketch Town | G plaza')
        frames = deque(maxlen=1)
        camera.listen(frames.append)
        clock = pygame.time.Clock()
        font = pygame.font.Font(None, 26)
        refresh = -1
        replay = True
        visible = False
        while True:
            clock.tick(20)
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    return
                if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    replay = True
            if not frames:
                continue
            frame = frames.pop()
            if frame.timestamp >= refresh:
                draw_ground_cover(world.debug, 61.)
                plaza.draw(world.debug, 61., True)
                refresh = frame.timestamp+60
            if replay:
                if car is not None and car.is_alive:
                    car.destroy()
                car = world.spawn_actor(car_bp, plaza.departure())
                car.apply_control(carla.VehicleControl(hand_brake=True))
                start = time.monotonic()
                replay = moving = braking = arrived = False
                continue
            if not moving and time.monotonic()-start > 5:
                car.apply_control(carla.VehicleControl(throttle=.39))
                moving = True
            p = car.get_location()
            along = (p.x-plaza.x)*math.cos(plaza.angle)+(p.y-plaza.y)*math.sin(plaza.angle)
            if moving and along < 1 and not braking:
                car.apply_control(carla.VehicleControl(brake=.85))
                braking = True
            if braking and not arrived and car.get_velocity().length() < .1:
                road = town.get_waypoint(p, False, carla.LaneType.Driving)
                print('Stopped', p, 'on driving lane', bool(road), 'along', along, flush=True)
                arrived = True
                end = time.monotonic()
            if arrived and time.monotonic()-end > 4:
                replay = True
            t = np.clip((plaza.middle-along)/42, 0., 1.)
            camera.set_transform(carla.Transform(plaza.point(plaza.middle-26*t, 6+20*t, 6.5+19.5*t),
                                  carla.Rotation(yaw=math.degrees(plaza.angle)-90-20*t, pitch=-10-29*t)))
            rgb = cv2.cvtColor(np.frombuffer(frame.raw_data,np.uint8).reshape(600,960,4),cv2.COLOR_BGRA2RGB)
            mask = cv2.inRange(rgb,(0,126,0),(49,255,49))
            cv2.copyTo(grass_image(960,600,frame.fov,frame.transform),mask,rgb)
            walls, glass = shade_hangar(rgb)
            plaza.render_sign(rgb, frame)
            if not visible and walls and glass:
                print('Building visible',walls,glass,flush=True)
                visible = True
            screen.blit(pygame.image.frombuffer(rgb,(960,600),'RGB'),(0,0))
            screen.blit(font.render('Departure preview      R  Replay     ESC  Close',True,'white','#27312e'),(12,12))
            pygame.display.flip()
    finally:
        if car is not None and car.is_alive:
            car.destroy()
        camera.destroy()
        pygame.quit()


if __name__ == '__main__':
    main()
