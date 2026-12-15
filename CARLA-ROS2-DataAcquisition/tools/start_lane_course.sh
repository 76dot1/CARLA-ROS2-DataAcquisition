#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
export CARLA_TOWN="${CARLA_TOWN:-$PWD/maps/sketch_town_wide.xodr}"
config=$(mktemp --suffix=.json)
trap 'rm -f "$config"' EXIT
python3 - "$config" <<'PY'
import json
import os
from pathlib import Path
import sys

config = json.loads(Path('car_definition_file_lab.json').read_text())
sketch = Path(os.environ['CARLA_TOWN']).resolve() == Path('maps/sketch_town_wide.xodr').resolve()
if sketch:
    config['objects'] = [obj for obj in config['objects'] if obj['id'] != 'parked_ford_mustang']
for actor in config['objects']:
    if actor['id'] == 'hero':
        chase = next(s for s in actor['sensors'] if s['id'] == 'rgb_view')
        chase['id'] = 'rgb_chase'
        chase['spawn_point']['pitch'] = 10.0
        for name, x, y, z, pitch, yaw, width, height, fov in (
            ('rear', -2.1, 0.0, 1.65, 2.0, 180.0, 288, 88, 82.0),
            ('left', 0.65, 1.18, 1.2, 2.0, 158.0, 128, 88, 70.0),
            ('right', 0.65, -1.18, 1.2, 2.0, -158.0, 128, 88, 70.0),
            ('cross_left', 2.15, 1.0, 1.8, 5.0, 74.0, 160, 120, 100.0),
        ):
            actor['sensors'].append({
                'type': 'sensor.camera.rgb', 'id': f'rgb_{name}',
                'spawn_point': dict(x=x, y=y, z=z, roll=0.0, pitch=pitch, yaw=yaw),
                'image_size_x': width, 'image_size_y': height, 'fov': fov, 'sensor_tick': 0.2,
            })
        if os.environ['CARLA_TOWN'] == 'Town05_Opt':
            actor['spawn_point'].update(x=-173.18, y=4.03, z=0.7, yaw=-179.86)
        elif sketch:
            # ROS spawn coordinates use the OpenDRIVE y direction.
            actor['spawn_point'].update(x=-150., y=26.25, z=.7, yaw=180.)
        else:
            actor.pop('spawn_point', None)
    elif actor['id'] == 'parked_ford_mustang':
        if os.environ['CARLA_TOWN'] == 'Town05_Opt':
            actor['spawn_point'].update(x=-155.15, y=-9.0, z=0.7, yaw=0.14)
        else:
            actor.pop('spawn_point', None)
Path(sys.argv[1]).write_text(json.dumps(config))
PY
CARLA_OBJECTS_FILE="$config" CARLA_FIXED_DELTA=0.1 TRAFFIC_LIMIT=off bash tools/start.sh use_bridge_route:=false
