"""Bounded 1C transport diagnostic; scripted commands, not M1 planning.

CARLA objects remain inside run_adapter; exported evidence is plain JSON.
"""
import argparse
import datetime
import json
import math
from pathlib import Path
import queue
import time


def settings_data(settings):
    # Compare typed properties: Linux binding repr may print garbage for None dt.
    return {name: getattr(settings, name) for name in (
        'synchronous_mode', 'no_rendering_mode', 'fixed_delta_seconds',
        'substepping', 'max_substep_delta_time', 'max_substeps',
        'max_culling_distance', 'deterministic_ragdolls',
        'tile_stream_distance', 'actor_active_distance', 'spectator_as_ego')}


def run_adapter(host, output, interrupt_at=None):
    import carla
    started = time.monotonic()
    result = dict(status="FAIL", scope="1C scripted transport diagnostic, not M1",
                  source="CARLA_GROUND_TRUTH", host=host, seed=None,
                  seed_note="Fixed blueprint and first map spawn; no random selection",
                  started_at=datetime.datetime.now().astimezone().isoformat(),
                  samples=[], cleanup={}, intentional_interrupt_at=interrupt_at)
    world = original = vehicle = camera = None
    own_ids = []
    try:
        client = carla.Client(host, 2000)
        client.set_timeout(10)
        result.update(client_version=client.get_client_version(), server_version=client.get_server_version())
        if result['client_version'] != '0.9.16' or result['server_version'] != '0.9.16':
            raise RuntimeError('Version mismatch')
        world = client.get_world()
        if world.get_actors().filter('vehicle.*'):
            raise RuntimeError('Existing vehicles: refusing shared scene')
        result.update(map=world.get_map().name, weather=str(world.get_weather()))
        original = world.get_settings()
        result['original_settings'] = settings_data(original)
        settings = world.get_settings()
        settings.synchronous_mode = True
        settings.fixed_delta_seconds = 0.05
        settings.substepping = True
        settings.max_substep_delta_time = 0.01
        settings.max_substeps = 10
        world.apply_settings(settings)
        result['test_settings'] = settings_data(world.get_settings())
        bp = world.get_blueprint_library().find('vehicle.lincoln.mkz_2020')
        bp.set_attribute('role_name', 'codex_1c_probe')
        transform = world.get_map().get_spawn_points()[0]
        result['spawn_transform'] = str(transform)
        vehicle = world.spawn_actor(bp, transform)
        own_ids.append(vehicle.id)
        bp = world.get_blueprint_library().find('sensor.camera.rgb')
        bp.set_attribute('image_size_x', '320')
        bp.set_attribute('image_size_y', '180')
        bp.set_attribute('sensor_tick', '0.0')
        camera = world.spawn_actor(bp, carla.Transform(carla.Location(x=-5, z=3), carla.Rotation(pitch=-15)), attach_to=vehicle)
        own_ids.append(camera.id)
        result['own_actor_ids'] = own_ids
        images = queue.Queue()
        camera.listen(images.put)
        previous = None
        for step in range(300):
            if time.monotonic() - started > 180:
                raise TimeoutError('180s wall budget')
            if step == interrupt_at:
                raise KeyboardInterrupt('Injected interruption at tick boundary')
            phase = 'settle' if step < 20 else 'accelerate' if step < 80 else 'brake'
            command = carla.VehicleControl(throttle=0.3 if phase == 'accelerate' else 0, brake=0 if phase == 'accelerate' else 1)
            vehicle.apply_control(command)
            frame = world.tick(10)
            snapshot = world.get_snapshot()
            if frame != snapshot.frame or (previous is not None and frame != previous + 1):
                raise RuntimeError('Nonconsecutive frame / competing tick owner')
            previous = frame
            if abs(snapshot.timestamp.delta_seconds - .05) > 1e-5:
                raise RuntimeError('Unexpected timestep')
            sensor_deadline = time.monotonic() + 10
            while True:
                image = images.get(timeout=max(.001, sensor_deadline-time.monotonic()))
                if image.frame >= frame:
                    break
                if time.monotonic() >= sensor_deadline:
                    raise TimeoutError('Camera frame deadline')
            if image.frame != frame:
                raise RuntimeError('Camera frame mismatch')
            actor = snapshot.find(vehicle.id)
            if actor is None:
                raise RuntimeError('Missing actor observation')
            pos, vel = actor.get_transform().location, actor.get_velocity()
            sample = dict(step=step, phase=phase, frame=frame, sensor_frame=image.frame,
                          simulation_seconds=snapshot.timestamp.elapsed_seconds,
                          sensor_seconds=image.timestamp, wall_seconds=time.monotonic()-started,
                          validity=True, x_m=pos.x, y_m=pos.y, z_m=pos.z,
                          speed_mps=math.sqrt(vel.x**2+vel.y**2+vel.z**2),
                          throttle=command.throttle, brake=command.brake)
            result['samples'].append(sample)
            if step in (19, 79, 299):
                filename = f'frame-{frame}-{phase}.png'
                image.save_to_disk(str(output.parent / filename))
                sample['rendered_camera_png'] = filename
        a, b = result['samples'][19], result['samples'][79]
        distance = math.hypot(b['x_m']-a['x_m'], b['y_m']-a['y_m'])
        peak = max(s['speed_mps'] for s in result['samples'])
        stop = result['samples'][-1]['speed_mps']
        result['checks'] = dict(displacement_m=distance, peak_speed_mps=peak, final_speed_mps=stop,
                                matched_sensor_frames=len(result['samples']))
        if distance <= .2 or peak <= .3 or stop >= .2:
            raise RuntimeError('Motion/stop criterion failed')
        result['status'] = 'PASS'
    except KeyboardInterrupt as exc:
        result['error'] = str(exc)
        if interrupt_at is not None and len(result['samples']) == interrupt_at:
            result['status'] = 'EXPECTED_INTERRUPT'
    except Exception as exc:
        result['error'] = f'{type(exc).__name__}: {exc}'
    finally:
        for actor in (camera, vehicle):
            if actor is not None:
                try:
                    if actor is camera:
                        actor.stop()
                    result['cleanup'][f'destroy_{actor.id}'] = actor.destroy()
                except Exception as exc:
                    result['cleanup'][f'error_{actor.id}'] = str(exc)
        if own_ids:
            try:
                for _ in range(20):
                    frame = world.tick(10)
                    time.sleep(.02)
                    snapshot = world.get_snapshot()
                    ids = {a.id for a in world.get_actors()}
                    if snapshot.frame >= frame and all(i not in ids and snapshot.find(i) is None for i in own_ids):
                        result['cleanup']['actors_absent'] = True
                        break
            except Exception as exc:
                result['cleanup']['confirmation_error'] = str(exc)
        if original is not None:
            try:
                world.apply_settings(original)
                result['cleanup']['restored_settings'] = settings_data(world.get_settings())
                result['cleanup']['settings_restored'] = result['cleanup']['restored_settings'] == settings_data(original)
            except Exception as exc:
                result['cleanup']['settings_error'] = str(exc)
        if (own_ids and not result['cleanup'].get('actors_absent')) or (original is not None and not result['cleanup'].get('settings_restored')):
            result['status'] = 'FAIL'
        result['wall_seconds'] = time.monotonic()-started
        result['finished_at'] = datetime.datetime.now().astimezone().isoformat()
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--interrupt-at', type=int)
    args = parser.parse_args()
    if args.output.parent.exists():
        parser.error('Use a new run directory to preserve evidence')
    args.output.parent.mkdir(parents=True)
    result = run_adapter(args.host, args.output, args.interrupt_at)
    args.output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k != 'samples'}))
    return 0 if result['status'] in ('PASS', 'EXPECTED_INTERRUPT') else 1


if __name__ == '__main__':
    raise SystemExit(main())
