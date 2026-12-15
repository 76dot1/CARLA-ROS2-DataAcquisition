"""Generate nominal route evidence only; no CARLA, model, client, or vehicle dynamics."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.lane_change_route import extract_pair, load_plan


def inspect(config, *, installed_xodr=None):
    raw = (ROOT/config['map_evidence']['excerpt']).read_bytes()
    plan = load_plan(config, raw)
    if installed_xodr is not None:
        original = Path(installed_xodr).read_bytes()
        if hashlib.sha256(original).hexdigest() != config['map_evidence']['source_sha256']:
            raise ValueError('Installed map source changed')
        pair = extract_pair(original, config['road_id'], config['from_lane'], config['to_lane'])
        if {k:v for k,v in pair.items() if k!='xodr_sha256'} != {k:v for k,v in plan.pair.items() if k!='xodr_sha256'}:
            raise ValueError('Map excerpt differs from installed road')
    rows = []
    for i in range(261):
        s = plan.start_s+(plan.end_s-plan.start_s)*i/260
        point, yaw, curvature = plan.pose(s)
        rows.append(dict(s=s, **asdict(point), yaw_rad=yaw, curvature_per_m=curvature))
    return dict(kind='NOMINAL_GEOMETRY_ONLY', actual='NOT_RUN', perception='NOT_READY',
                map=config['map'], road_id=config['road_id'], from_lane=config['from_lane'],
                to_lane=config['to_lane'], stations=config['stations'], source=config['map_evidence'],
                installed_map_checked=installed_xodr is not None, route_length_m=plan.route().length,
                max_curvature_per_m=max(abs(p['curvature_per_m']) for p in rows),
                nominal_lateral_accel_mps2=max(abs(p['curvature_per_m'])*plan.speed_mps**2 for p in rows),
                nominal_braking_distance_m=plan.speed_mps**2/(2*1.5),
                horizon_requirement_s=plan.horizon_s, route=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', default='config/m3_lane_change_town06.json')
    parser.add_argument('--installed-xodr')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = inspect(json.loads((ROOT/args.config).read_text(encoding='utf-8')),
                     installed_xodr=args.installed_xodr)
    out = ROOT/args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='route'}, ensure_ascii=False))
