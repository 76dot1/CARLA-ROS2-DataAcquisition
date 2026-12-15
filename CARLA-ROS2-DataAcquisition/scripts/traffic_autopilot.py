#!/usr/bin/env python3
"""Turns on autopilot for the npc vehicles (everything except the hero).

Keep it running, the traffic manager lives inside this process.
Ctrl-C stops the traffic and parks the cars again.
"""
import argparse
import time

import carla


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='localhost')
    ap.add_argument('--port', type=int, default=2000)
    ap.add_argument('--tm-port', type=int, default=8000)
    ap.add_argument('--speed-diff', type=float, default=40.0,
                    help='how far below the speed limit the npcs drive')
    ap.add_argument('--limit', type=int, default=10,
                    help='how many npcs to activate, nearest first (0 = all)')
    args = ap.parse_args()

    client = carla.Client(args.host, args.port)
    client.set_timeout(15.0)
    world = client.get_world()

    tm = client.get_trafficmanager(args.tm_port)
    # tm must be async here, the bridge owns the world tick and a sync tm
    # would never step (npcs just freeze)
    tm.set_synchronous_mode(False)
    tm.set_global_distance_to_leading_vehicle(3.0)
    tm.global_percentage_speed_difference(args.speed_diff)

    # actor list is empty until the world ticks, and on a cold start the
    # bridge can still be loading the town, so wait for the spawn
    vehicles = []
    for _ in range(240):
        vehicles = list(world.get_actors().filter('vehicle.*'))
        if vehicles:
            time.sleep(3.0)  # wait for the rest of the spawn
            vehicles = list(world.get_actors().filter('vehicle.*'))
            break
        time.sleep(1.0)
    npcs = [
        v for v in vehicles
        if v.attributes.get('role_name') != 'hero'
        and not v.attributes.get('role_name', '').startswith('parked_')
    ]
    heroes = [v for v in vehicles if v.attributes.get('role_name') == 'hero']
    if args.limit > 0 and heroes:
        ref = heroes[0].get_transform().location
        npcs.sort(key=lambda v: v.get_transform().location.distance(ref))
        npcs = npcs[:args.limit]
    for v in npcs:
        v.set_autopilot(True, args.tm_port)
        time.sleep(0.2)
    print(f"autopilot ON for {len(npcs)} NPC vehicles (ego 'hero' untouched) - Ctrl-C to stop", flush=True)

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for v in npcs:
            try:
                v.set_autopilot(False, args.tm_port)
            except RuntimeError:
                pass
        print("autopilot OFF")


if __name__ == '__main__':
    main()
