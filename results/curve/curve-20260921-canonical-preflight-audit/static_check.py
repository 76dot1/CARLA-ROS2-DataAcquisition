"""Installed static map assets only: no Client, server or actors."""
import copy
import hashlib
import json
from pathlib import Path
import platform
import sys
sys.path.insert(0, 'src')
import carla
from autonomy.adapters.route_map_validation import validate_route_map

out = Path('results/curve/curve-20260921-canonical-preflight-audit')
records = []
for town, route in [('Town02', Path('config/m1_route.json')),
                    ('Town04', Path('results/curve/curve-20260921-Town04-survey/selected-route.json'))]:
    asset = Path('/mnt/d/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive') / (town+'.xodr')
    m = carla.Map(town, asset.read_text())
    points = json.loads(route.read_text())['route']
    report = validate_route_map(m, points, carla.Location)
    rejected = {}
    for key, value in [('road_id', 999999), ('lane_id', 999), ('s', 999999),
                       ('y_m', points[20]['y_m']+.3), ('yaw_rad', points[20]['yaw_rad']+.01)]:
        bad = copy.deepcopy(points); bad[20][key] = value
        try: validate_route_map(m, bad, carla.Location)
        except RuntimeError as exc: rejected[key] = str(exc)
        else: raise AssertionError('Mutation accepted: '+key)
    records.append(dict(map=town, route=str(route), route_sha256=hashlib.sha256(route.read_bytes()).hexdigest(),
                        asset_sha256=hashlib.sha256(asset.read_bytes()).hexdigest(), report=report,
                        rejected_mutations=rejected))
result = dict(status='PASS', python=platform.python_version(), scope='offline carla.Map, no Client', maps=records)
(out/'static-check.json').write_text(json.dumps(result, indent=2))
print(json.dumps({**{k:v for k,v in result.items() if k!='maps'}, 'maps':[
    dict(map=r['map'], points=len(r['report']['points']), mode=r['report']['mode'],
         canonical_position_max=max(p['canonical_position_error_m'] for p in r['report']['points']),
         nearest_distance_max=max(p['nearest_distance_m'] for p in r['report']['points']),
         rejected_mutations=list(r['rejected_mutations'])) for r in records]}, indent=2))
