"""Session observation, with an explicit one-load Town02 preparation option."""
from datetime import datetime
import math
import time
import traceback

from .m1_adapter import settings_data

WEATHER = ('cloudiness', 'precipitation', 'precipitation_deposits', 'wind_intensity',
           'sun_azimuth_angle', 'sun_altitude_angle', 'fog_density', 'fog_distance',
           'fog_falloff', 'wetness', 'scattering_intensity', 'mie_scattering_scale',
           'rayleigh_scattering_scale', 'dust_storm')


def now():
    return datetime.now().astimezone().isoformat()


def validate_snapshot(data, *, expected_map='Town02'):
    if (data['client_version'], data['server_version'], data['map']) != ('0.9.16', '0.9.16', expected_map):
        raise ValueError('Session version/map mismatch')
    if set(data['actors']) != {'vehicle.*', 'walker.*', 'sensor.*'} or any(data['actors'].values()):
        raise ValueError('Session actors remain')
    if data['settings']['synchronous_mode'] is not False or data['settings']['no_rendering_mode'] is not False:
        raise ValueError('Session must be asynchronous and rendered')
    values = [data['weather'][k] for k in WEATHER]
    values += [data['view'][group][k] for group, keys in (
        ('location', ('x', 'y', 'z')), ('rotation', ('pitch', 'yaw', 'roll'))) for k in keys]
    if not all(type(v) in (int, float) and math.isfinite(v) for v in values):
        raise ValueError('Invalid numeric snapshot')


def compare_snapshots(before, after, *, expected_map='Town02'):
    validate_snapshot(before, expected_map=expected_map)
    validate_snapshot(after, expected_map=expected_map)
    distance = math.sqrt(sum((before['view']['location'][k] - after['view']['location'][k])**2
                             for k in ('x', 'y', 'z')))
    angle = max(abs((before['view']['rotation'][k] - after['view']['rotation'][k] + 180) % 360 - 180)
                for k in ('pitch', 'yaw', 'roll'))
    checks = {'settings': before['settings'] == after['settings'],
              'weather': all(abs(before['weather'][k] - after['weather'][k]) < 1e-5 for k in WEATHER),
              'position_error_m': distance, 'angle_error_deg': angle,
              'map': before['map'] == after['map'] == expected_map}
    checks['ok'] = checks['settings'] and checks['weather'] and checks['map'] and distance < .001 and angle < .001
    return checks


class SessionObserver:
    def __init__(self, client_factory=None, clock=time.monotonic):
        self._factory = client_factory
        self._clock = clock
        self.events = []

    def snapshot(self, host, *, prepare_town02=False, port=2000, rpc_timeout_s=30):
        """Prepare only before a trial; default/post-trial observation never loads a map."""
        if not isinstance(host, str) or not host.strip():
            raise ValueError('Session host must be a nonempty string')
        if type(port) is not int or not 1 <= port <= 65535:
            raise ValueError('Session port must be an integer in 1..65535')
        if type(rpc_timeout_s) not in (int, float) or not math.isfinite(rpc_timeout_s) or rpc_timeout_s <= 0:
            raise ValueError('Session RPC timeout must be finite and positive')
        deadline = self._clock() + 60
        client = None
        # Local dispatch evidence, not proof of a real server connection.
        self.connection = dict(requested=dict(host=host,port=port,rpc_timeout_s=rpc_timeout_s),
                               client_arguments=None,applied_timeouts_s=[])

        def call(stage, operation):
            start = self._clock()
            event = {'stage': stage, 'started_at': now()}
            self.events.append(event)
            try:
                remaining = deadline - start
                if remaining <= 0:
                    raise TimeoutError('Session observation deadline')
                if client is not None:
                    timeout_s = min(rpc_timeout_s, remaining)
                    client.set_timeout(timeout_s)
                    self.connection['applied_timeouts_s'].append(timeout_s)
                result = operation()
                if self._clock() > deadline:
                    raise TimeoutError('Session observation deadline exceeded')
                event['ok'] = True
                return result
            except Exception:
                event['ok'] = False
                event['traceback'] = traceback.format_exc()
                raise
            finally:
                event.update(finished_at=now(), elapsed_s=self._clock() - start)

        factory = self._factory
        if factory is None:
            import carla
            factory = carla.Client
        client = call('client', lambda: factory(host, port))
        self.connection['client_arguments'] = dict(host=host,port=port)
        cv = call('client_version', client.get_client_version)
        sv = call('server_version', client.get_server_version)
        if prepare_town02 and (cv, sv) != ('0.9.16', '0.9.16'):
            raise ValueError('Session version mismatch before map preparation')
        world = call('world', client.get_world)
        raw_map = call('map', lambda: world.get_map().name)
        self.events[-1]['map_name'] = raw_map
        map_name = raw_map.rsplit('/', 1)[-1]
        if prepare_town02 and map_name != 'Town02':
            # Loading destroys actors: never clear an occupied scene to satisfy the guard.
            old_actors = call('actors_before_load', world.get_actors)
            if any(old_actors.filter(p) for p in ('vehicle.*', 'walker.*', 'sensor.*')):
                raise ValueError('Existing actors block Town02 preparation')
            world = call('load_world', lambda: client.load_world('Town02'))
            raw_map = call('map_after_load', lambda: world.get_map().name)
            self.events[-1]['map_name'] = raw_map
            map_name = raw_map.rsplit('/', 1)[-1]
            if map_name != 'Town02':
                raise ValueError('Town02 not confirmed after load')
        # All baseline state below belongs to the confirmed world, never the old map.
        collection = call('actors', world.get_actors)
        actors = {p: [a.id for a in collection.filter(p)]
                  for p in ('vehicle.*', 'walker.*', 'sensor.*')}
        settings = call('settings', lambda: settings_data(world.get_settings()))
        weather = call('weather', lambda: world.get_weather())
        weather_values = {k: getattr(weather, k) for k in WEATHER}
        spectator = call('spectator', world.get_spectator)
        transform = call('view', spectator.get_transform)
        view = {'location': {k: getattr(transform.location, k) for k in ('x', 'y', 'z')},
                'rotation': {k: getattr(transform.rotation, k) for k in ('pitch', 'yaw', 'roll')}}
        snapshot = call('snapshot', world.get_snapshot)
        # Snapshot identifier, NOT an episode ID. Observation only: never tick/wait.
        simulation_snapshot = {'id': snapshot.id, 'frame': snapshot.frame,
            'timestamp': {k: getattr(snapshot.timestamp, k) for k in
                ('elapsed_seconds', 'delta_seconds', 'platform_timestamp')}}
        return {'observed_at': now(), 'client_version': cv, 'server_version': sv,
                'map': map_name, 'actors': actors, 'settings': settings,
                'weather': weather_values, 'view': view,
                'simulation_snapshot': simulation_snapshot}
