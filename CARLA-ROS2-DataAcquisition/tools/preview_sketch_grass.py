"""Show a fixed Sketch Town camera with procedural grass on its green ground."""
from collections import deque
import math
import time
import argparse
from sketch_hangar import shade_hangar
from collision_avoidance_system.sketch_markings import SketchMarkings
from collision_avoidance_system.sketch_plaza import Plaza
from collision_avoidance_system.sketch_hangars import placements, draw_layout, AREA_NAMES, named_hangars
from functools import lru_cache

import carla
import cv2
import numpy as np
import pygame

from collision_avoidance_system.sketch_exhibit import draw_exhibit, draw_ground_cover


@lru_cache(maxsize=1)
def grass_tile():
    rng = np.random.default_rng(17)
    noise = np.zeros((512, 512), dtype=np.float32)
    for size, weight in ((16, .50), (64, .26), (240, .16), (512, .08)):
        layer = rng.random((size, size), dtype=np.float32)
        noise += weight * cv2.resize(layer, (512, 512), interpolation=cv2.INTER_LINEAR)
    low = np.array([24, 46, 29])
    high = np.array([78, 126, 98])
    return np.uint8(low + noise[:, :, None] * (high - low))


@lru_cache(maxsize=2)
def ground_offsets(width, height, fov, z, pitch, yaw, roll):
    pose = carla.Transform(carla.Location(z=z), carla.Rotation(pitch, yaw, roll))

    y, x = np.indices((height, width), dtype=np.float32)
    focal = width / (2 * math.tan(math.radians(fov / 2)))
    camera_rays = np.stack((np.ones_like(x), (x - width / 2) / focal,
                            -(y - height / 2) / focal))
    rotation = np.asarray(pose.get_matrix(), dtype=np.float32)[:3, :3]
    rays = np.einsum('ij,jhw->ihw', rotation, camera_rays)
    distance = (pose.location.z + 3.25) / np.maximum(-rays[2], .001)
    return rays[0] * distance, rays[1] * distance


def grass_image(width, height, fov, pose):
    """Keep grass anchored to the ground as the camera moves."""
    r = pose.rotation
    dx, dy = ground_offsets(width, height, fov, pose.location.z, r.pitch, r.yaw, r.roll)
    return cv2.remap(grass_tile(), (dx + pose.location.x) * 10,
                     (dy + pose.location.y) * 10, cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_WRAP)


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--hangars', action='store_true')
    modes.add_argument('--overview', action='store_true')
    args = parser.parse_args()
    tour = args.hangars
    client = carla.Client('localhost', 2000)
    client.set_timeout(10.)
    world = client.get_world()
    if 'sketch_town' not in world.get_map().to_opendrive():
        raise SystemExit('Load Sketch Town first.')

    width, height, fov = 800, 600, 90
    pose = carla.Transform(carla.Location(-105, 30, 94), carla.Rotation(pitch=-42, yaw=-28))
    plaza = Plaza(world.get_map())
    markings = SketchMarkings(world.get_map())
    layout = tuple(placements(world.get_map()))
    views = {
        'H': carla.Transform(carla.Location(383, -65, 25), carla.Rotation(pitch=-24, yaw=-10)),
        'A': carla.Transform(carla.Location(-231, -21, 29), carla.Rotation(pitch=-22, yaw=180)),
        'F': carla.Transform(carla.Location(394, -21, 255), carla.Rotation(pitch=-52, yaw=180)),
    }
    if tour:
        pose = views['A']
    if args.overview:
        width, height = 1100, 680
        pose = carla.Transform(carla.Location(80, -5, 490),
                               carla.Rotation(pitch=-90, yaw=-90))
    overview_pose = pose
    grass = grass_image(width, height, fov, pose)
    blueprint = world.get_blueprint_library().find('sensor.camera.rgb')
    for attr, value in (('image_size_x', width), ('image_size_y', height),
                        ('fov', fov), ('sensor_tick', .15)):
        blueprint.set_attribute(attr, str(value))
    frames = deque(maxlen=1)
    camera = world.spawn_actor(blueprint, pose)
    pygame.init()
    try:
        screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption('Sketch Town | Full Map' if args.overview else 'Sketch Town | Grass preview')
        camera.listen(frames.append)
        clock = pygame.time.Clock()
        next_refresh = -math.inf
        reported = False
        font = pygame.font.Font(None, 26)
        if args.overview:
            korean = pygame.font.Font(pygame.font.match_font('notosanscjkkr,notosanscjkjp') or
                                      '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', 14)
            hangar_labels = dict(named_hangars(layout))
        start = time.monotonic()
        pinned = None
        current = 'A'
        seen = set()
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                    return
                if args.overview and event.type == pygame.KEYDOWN and event.key in (pygame.K_h, pygame.K_0):
                    target = views['H'] if event.key == pygame.K_h else overview_pose
                    camera.set_transform(target)
                    pose = target
                    grass = grass_image(width, height, fov, pose)
                if tour and event.type == pygame.KEYDOWN:
                    pinned = {pygame.K_a: 'A', pygame.K_f: 'F'}.get(event.key)
            if tour:
                selected = pinned or ('A', 'F')[int((time.monotonic()-start)/9)%2]
                if selected != current:
                    current = selected
                    pose = views[current]
                    camera.set_transform(pose)
                    grass = grass_image(width, height, fov, pose)
            if frames:
                frame = frames.pop()
                if frame.timestamp >= next_refresh:
                    draw_ground_cover(world.debug, 61.)
                    markings.draw(world.debug)
                    draw_exhibit(world.debug, 61.)
                    draw_layout(world.debug, layout, 61., keyed=True)
                    plaza.draw(world.debug, 61., True)
                    next_refresh = frame.timestamp + 60.
                markings.draw_lamps(world.debug, frame.timestamp)
                image = np.frombuffer(frame.raw_data, np.uint8).reshape(height, width, 4)
                blue, green, red = image[:, :, :3].transpose(2, 0, 1)
                ground = (green > 125) & (blue < 50) & (red < 50)
                rgb = cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
                if args.overview and pose != overview_pose:
                    # The lit green lens can also satisfy the terrain colour key.
                    inverse = np.asarray(frame.transform.get_inverse_matrix())
                    focal = width / (2 * math.tan(math.radians(frame.fov/2)))
                    for lens in markings.signal:
                        x, y, z, _ = inverse @ [lens.x, lens.y, lens.z, 1.]
                        if x > 1:
                            u, v = round(width/2 + focal*y/x), round(height/2 - focal*z/x)
                            radius = max(3, round(focal*.45/x))
                            ground[max(0,v-radius):max(0,v+radius),
                                   max(0,u-radius):max(0,u+radius)] = False
                rgb[ground] = grass[ground]
                shell, wall = shade_hangar(rgb)
                markings.render_face(rgb, frame)
                if tour and current not in seen and shell and abs(frame.transform.location.x-pose.location.x)<1:
                    print(current, 'shell pixels', shell, 'hangars', len(layout), flush=True)
                    seen.add(current)
                screen.blit(pygame.image.frombuffer(rgb, (width, height), 'RGB'), (0, 0))
                if tour:
                    label = f'{current}    |    A  Front     F  Overview     SPACE  Auto     ESC  Close'
                    screen.blit(font.render(label, True, 'white', '#27312e'), (12, 12))
                if args.overview and pose == overview_pose:
                    labels = {'A': (-300, -110), 'B': (64, -252), 'C': (-120, -21),
                              'D': (20, -75), 'E': (203, -21), 'F': (123, -150),
                              'G': (380, -130), 'H': (478, -18), 'I': (64, 229)}
                    scale = width / (2 * pose.location.z)
                    for name, (x, y) in {**labels, **hangar_labels}.items():
                        px = round(width/2 + (x-pose.location.x)*scale)
                        py = round(height/2 + (y-pose.location.y)*scale)
                        title = f'{name}  {AREA_NAMES[name]}' if name in AREA_NAMES else name
                        text = korean.render(title, True, '#fff2c8')
                        rect = text.get_rect(center=(px, py))
                        if name in hangar_labels:
                            if name.startswith('델타') or x > 160:
                                rect.left = px+21
                            else:
                                rect.right = px-21
                        pygame.draw.rect(screen, '#16242c', rect.inflate(12, 0), border_radius=5)
                        screen.blit(text, rect)
                    screen.blit(font.render('Sketch Town  |  Full map  |  H Signal close-up  |  ESC Close',
                                            True, 'white', '#16242c'), (14, 14))
                if args.overview and pose != overview_pose:
                    screen.blit(font.render('G to H  |  0 Full map  |  ESC Close',
                                            True, 'white', '#16242c'), (14, 14))
                pygame.display.flip()
                if np.any(ground) and not reported:
                    print(f'Grass preview rendered on {np.count_nonzero(ground)} ground pixels.', flush=True)
                    reported = True
            clock.tick(20)
    finally:
        camera.destroy()
        pygame.quit()


if __name__ == '__main__':
    main()
