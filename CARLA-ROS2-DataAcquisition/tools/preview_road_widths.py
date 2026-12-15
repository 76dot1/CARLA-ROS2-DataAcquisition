"""Compare the roads at the same overhead camera scale."""
from collections import deque
import time
import xml.etree.ElementTree as ET

import carla
import cv2
import numpy as np
import pygame

from preview_sketch_grass import grass_image
from collision_avoidance_system.sketch_exhibit import draw_ground_cover


def main():
    client = carla.Client('localhost', 2000)
    client.set_timeout(10.)
    world = client.get_world()
    town = world.get_map()
    roads = {r.get('name'): r for r in ET.fromstring(town.to_opendrive()).findall('road')}
    lib = world.get_blueprint_library()
    bp = lib.find('sensor.camera.rgb')
    for k, v in [('image_size_x','960'), ('image_size_y','640'), ('sensor_tick','.15')]:
        bp.set_attribute(k, v)
    car = lib.find('vehicle.dodge.charger_2020')
    views = {}
    actors = []
    try:
        for name in ('G_in','B','I','C1'):
            r = roads[name]
            s = float(r.get('length')) * (.29 if name == 'G_in' else .5)
            points = []
            for lane, color in [(1,'205,12,8'),(-1,'10,35,180')]:
                wp = town.get_waypoint_xodr(int(r.get('id')),lane,s)
                points.append(wp.transform.location)
                pose = town.get_waypoint_xodr(int(r.get('id')),lane,s+lane*3).transform
                pose.location.z = .35
                car.set_attribute('color',color)
                vehicle = world.spawn_actor(car,pose)
                actors.append(vehicle)
                vehicle.apply_control(carla.VehicleControl(hand_brake=True))
            a,b = points
            camera_pose = carla.Transform(carla.Location((a.x+b.x)/2,(a.y+b.y)/2,34),
                                          carla.Rotation(pitch=-90,yaw=wp.transform.rotation.yaw-90))
            width = 2*(wp.lane_width+wp.get_right_lane().lane_width)
            views[name[0]] = camera_pose, width
            print(name,wp.lane_width,width,flush=True)
        camera = world.spawn_actor(bp, views['G'][0])
        actors.append(camera)
        frames = deque(maxlen=1)
        camera.listen(frames.append)
        pygame.init()
        screen = pygame.display.set_mode((960,640))
        pygame.display.set_caption('Sketch Town | Road comparison')
        font = pygame.font.Font(None,28)
        clock = pygame.time.Clock()
        refresh = -1.
        start = time.monotonic()
        pinned = current = None
        seen = set()
        while True:
            clock.tick(15)
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    return
                if event.type == pygame.KEYDOWN:
                    pinned = pygame.key.name(event.key).upper()
                    if pinned not in views:
                        pinned = None
            key = pinned or 'GBIC'[int((time.monotonic()-start)/5)%4]
            if key != current:
                pose,width = views[key]
                camera.set_transform(pose)
                grass = grass_image(960,640,90,pose)
                current = key
            if not frames:
                continue
            frame = frames.pop()
            if frame.timestamp >= refresh:
                draw_ground_cover(world.debug,61.)
                refresh = frame.timestamp+60
            if frame.transform.location.distance(pose.location) > .5:
                continue
            rgb = cv2.cvtColor(np.frombuffer(frame.raw_data,np.uint8).reshape(640,960,4),cv2.COLOR_BGRA2RGB)
            mask = cv2.inRange(rgb,(0,126,0),(49,255,49))
            cv2.copyTo(grass,mask,rgb)
            screen.blit(pygame.image.frombuffer(rgb,(960,640),'RGB'),(0,0))
            for top,label in [(14,f'{key}    |    {width:.1f} m including shoulders    |    Same scale'),
                              (600,'G / B / I / C    Select road      SPACE    Auto      ESC    Close')]:
                screen.blit(font.render(label,True,'white','#27312e'),(14,top))
            pygame.display.flip()
            if key not in seen and cv2.countNonZero(mask):
                print('Displayed',key,frame.frame,flush=True)
                seen.add(key)
    finally:
        for actor in reversed(actors):
            actor.destroy()
        pygame.quit()


if __name__ == '__main__':
    main()
