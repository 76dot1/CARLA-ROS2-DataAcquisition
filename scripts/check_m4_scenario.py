"""Offline pinned-source/XSD and project scenario checks. Never opens CARLA."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from autonomy.route import Route
from autonomy.types import Point

COMMIT = '94ff3b8af752bad2b9d464ad5105868906aa34c0'
CONFIG = ROOT / 'config/scenarios/m4_town02_stationary_lead.json'
XOSC = CONFIG.with_suffix('.xosc')


def check_contract():
    c = json.loads(CONFIG.read_text())
    x = ET.parse(XOSC).getroot()
    assert c['scenario_runner_commit'] == COMMIT
    assert c['actuation_enabled'] is False
    assert c['controller_policy'] == 'baseline'
    assert c['owners']['tick'] == 'scenario_runner'
    assert x.find('FileHeader').get('description').startswith('CARLA:')
    assert x.find('FileHeader').get('revMajor') == '1'
    assert x.find('FileHeader').get('revMinor') == '0'
    assert x.find('RoadNetwork/LogicFile').get('filepath') == c['map'] == 'Town02'
    assert {o.get('name') for o in x.findall('Entities/ScenarioObject')} == {'hero', 'lead'}
    assert x.find(".//Controller/Properties/Property[@name='module']").get('value') == 'autonomy.adapters.scenario_controller'
    assert x.find(".//Controller/Properties/Property[@name='actuation_enabled']").get('value') == 'false'
    assert all(e.get('value') == '0' for e in x.findall('.//AbsoluteTargetSpeed'))
    assert x.find('.//ActivateControllerAction') is None
    assert x.find('.//CustomCommandAction') is None
    route_bytes = (ROOT / c['route_file']).read_bytes()
    assert hashlib.sha256(route_bytes).hexdigest() == c['route_sha256']
    route_config = json.loads(route_bytes)
    assert all((p['road_id'], p['lane_id']) == (12, -1) for p in route_config['route'])
    route = Route([Point(p['x_m'], p['y_m'], p['z_m']) for p in route_config['route']])
    progress = {}
    for name, actor in c['actors'].items():
        assert x.find(f"Entities/ScenarioObject[@name='{name}']/Vehicle").get('name') == actor['blueprint']
        pos = x.find(f".//Private[@entityRef='{name}']//WorldPosition")
        for key, field in [('x','carla_x_m'), ('y','carla_y_m'), ('z','carla_spawn_z_m'), ('h','carla_yaw_rad')]:
            assert float(pos.get(key)) == actor[field]
        projection = route.project(Point(actor['carla_x_m'], -actor['carla_y_m']))
        assert projection.distance < .01
        progress[name] = projection.s
    assert 14 < progress['lead']-progress['hero'] < 15
    assert all(float(t.get('value')) == c['timeout_s'] for t in x.findall('.//StopTrigger//SimulationTimeCondition'))
    return {'project_contract': 'PASS', 'map_geometry': 'STORED_ROUTE_ONLY',
            'lead_center_progress_m': progress['lead'], 'carla_rpc_calls': 0,
            'live_scenario': 'NOT_RUN'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--xsd', action='store_true', help='Require installed lxml and official XSD')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    revision = subprocess.check_output(['git', '-C', str(args.source), 'rev-parse', 'HEAD'], text=True).strip()
    assert revision == COMMIT, 'Wrong ScenarioRunner revision'
    # Source was checked out by Windows Git with CRLF conversion. Use that
    # interpretation for this read-only WSL check; never change global config.
    assert not subprocess.check_output(['git', '-c', 'core.autocrlf=true', '-C', str(args.source),
                                        'status', '--porcelain'], text=True).strip()
    result = check_contract()
    result.update(source_commit=revision, official_configuration_parser='NOT_RUN: requires live client/world',
                  official_xsd='NOT_RUN', validator=None)
    if args.xsd:
        from lxml import etree
        schema_path = args.source / 'srunner/openscenario/OpenSCENARIO.xsd'
        schema = etree.XMLSchema(etree.parse(str(schema_path)))
        schema.assertValid(etree.parse(str(XOSC)))
        result.update(official_xsd='PASS', validator='installed lxml; official pinned XSD, not SR runtime parser',
                      xsd_sha256=hashlib.sha256(schema_path.read_bytes()).hexdigest())
    args.output.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
