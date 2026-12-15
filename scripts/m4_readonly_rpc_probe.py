"""Read-only identity probe. No tick, settings, actor, ROS or control operations."""
import argparse
import json
import os
import sys
import time


def probe(client, run_id, host, port):
    started = time.monotonic()
    r = dict(status='NOT_VERIFIED', run_id=run_id, host=host, port=port,
             client_version=None, server_version=None, world_id=None, map_raw=None,
             mutation_calls=[], python=sys.executable, pid=os.getpid(), cwd=os.getcwd(), argv=sys.argv)
    try:
        client.set_timeout(2.0)
        r['client_version'] = client.get_client_version()
        r['server_version'] = client.get_server_version()
        if (r['client_version'], r['server_version']) != ('0.9.16', '0.9.16'):
            raise ValueError('VERSION_MISMATCH')
        world = client.get_world()
        r['world_id'], r['map_raw'] = world.id, world.get_map().name
        if type(world.id) is not int or world.id < 0 or r['map_raw'].split('/')[-1] != 'Town02':
            raise ValueError('WORLD_OR_MAP_MISMATCH')
        if client.get_world().id != world.id:
            raise ValueError('WORLD_CHANGED_DURING_PROBE')
        r['status'] = 'PASS'
    except Exception as exc:
        r['error'] = type(exc).__name__ + ':' + str(exc)
    r['elapsed_s'] = time.monotonic() - started
    return r


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run-id', required=True)
    p.add_argument('--host', choices=['172.29.80.1'], required=True)
    p.add_argument('--port', type=int, choices=[2000], required=True)
    a = p.parse_args()
    import carla  # Only an explicitly dispatched child imports the existing API.
    r = probe(carla.Client(a.host, a.port), a.run_id, a.host, a.port)
    print(json.dumps(r, allow_nan=False), flush=True)
    return 0 if r['status'] == 'PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
