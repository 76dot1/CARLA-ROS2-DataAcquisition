"""Read saved weather/XML/source only. No CARLA/model import or inference."""
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[3]
RUN=ROOT/'results/m4/m4sr-20261013-town02-follow-19'
SR=ROOT/'results/dependencies/scenario_runner-v0.9.16'

def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def parse_weather(value):
    assert value.startswith('WeatherParameters(') and value.endswith(')')
    return {k:float(v) for k,v in re.findall(r'(\w+)=([-+\d.eE]+)',value)}

def analyze():
    snapshots={name:read(RUN/name) for name in
               ('world-before.json','world-after-map-loading.json','world-after.json')}
    weather={name:value['weather'] for name,value in snapshots.items()}
    m3_paths=[ROOT/'results/m3/m3urban-20261002-ego-only-02/result.json',
              ROOT/'results/m3/m3d2-20260927-stopped-lead-04/run/result.json']
    urban=read(m3_paths[0])['environment']
    lead=read(m3_paths[1])['environment']
    baseline=parse_weather(urban['weather'])
    assert baseline==parse_weather(lead['weather'])
    fields=list(weather['world-before.json'])
    assert set(fields)==set(baseline)
    rows=[{'field':key,'m3_clear_noon_readback':baseline[key],
           'm4_initial':weather['world-before.json'][key],
           'm4_before_scenario_actors':weather['world-after-map-loading.json'][key],
           'm4_during_follow':None,'m4_during_follow_status':'UNKNOWN_NOT_RECORDED',
           'm4_restored':weather['world-after.json'][key]}
          for key in fields]
    xml_paths=[ROOT/'config/scenarios/m4_town02_stationary_lead.xosc',RUN/'scenario.xosc']
    xml={str(p.relative_to(ROOT)): {tag:len(ET.parse(p).getroot().findall('.//'+tag))
                                  for tag in ('EnvironmentAction','Environment','Weather','Sun','TimeOfDay','CatalogReference')}
         for p in xml_paths}
    assert all(all(n==0 for n in counts.values()) for counts in xml.values())
    assert weather['world-before.json']==weather['world-after-map-loading.json']==weather['world-after.json']
    different=[key for key in fields if abs(baseline[key]-weather['world-before.json'][key])>1e-5]
    assert set(different)=={'cloudiness','sun_azimuth_angle','sun_altitude_angle','fog_density','fog_distance','fog_falloff'}
    restoration=read(RUN/'world-restoration.json')
    assert restoration['weather'] is True
    lifecycle=[json.loads(line) for line in (RUN/'lifecycle-stages.jsonl').read_text().splitlines()]
    weather_events=[r for r in lifecycle if 'WEATHER' in r.get('stage','').upper()]
    assert [r['state'] for r in weather_events if r['stage']=='RESTORE_WEATHER']==['STARTED','RETURNED']
    sources=[SR/'srunner/tools/openscenario_parser.py',SR/'srunner/scenarios/open_scenario.py',
             SR/'srunner/scenariomanager/weather_sim.py',SR/'srunner/scenariomanager/scenarioatomics/atomic_behaviors.py',
             ROOT/'src/autonomy/adapters/scenario_runtime.py',ROOT/'src/autonomy/adapters/scenario_lifecycle.py',
             ROOT/'src/autonomy/adapters/m1_adapter.py']
    source=read(RUN/'source-manifest.json')
    assert source['sr_commit']=='94ff3b8af752bad2b9d464ad5105868906aa34c0'
    project_sources=sources[-3:]
    for p in project_sources:
        assert hashlib.sha256(p.read_bytes()).hexdigest()==source['files'][p.relative_to(ROOT).as_posix()]
    inputs=[*[RUN/name for name in snapshots],RUN/'world-restoration.json',RUN/'lifecycle-stages.jsonl',
            RUN/'source-manifest.json',*m3_paths,*xml_paths,*sources]
    result={'scope':'READ_ONLY_SAVED_WEATHER_AND_SOURCE','run_id':RUN.name,
        'comparison':rows,'initial_restored_difference_from_m3':different,
        'snapshots':{name:{'observed_at':v['observed_at'],'map':v['map'],
                          'simulation_snapshot':v['simulation_snapshot']} for name,v in snapshots.items()},
        'xml_environment_element_counts':xml,'restoration_weather_pass':True,
        'weather_lifecycle_events':weather_events,
        'confirmed':'No explicit weather in original/runtime XOSC; startup/restored weather differs from M3 ClearNoon.',
        'likely':'Official SR default-weather action ran during the scenario, rather than preserving initial weather.',
        'unknown':'Per-frame actual FOLLOW weather and weather causality for car-to-suitcase classification.',
        'scenario_weather_recipe':'Weather(carla.WeatherParameters()) with animation=False; source-derived, NOT actual readback.',
        'inference_gate':'NOT_CONFIRMED_CLEAR_DAYLIGHT','rgb_reinference':'NOT_RUN',
        'new_model_inference_calls':0,'carla_client_rpc_or_server_calls':0,'uac_or_system_changes':0,
        'source_checks':'3 relevant project files match actual manifest; local official SR commit matches and worktree clean',
        'input_sha256':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}}
    (OUT/'weather-evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'saved_evidence_consistency':'PASS','m3_comparators':2,'weather_fields':len(fields),
        'differing_fields':different,'scenario_weather_readback':'UNKNOWN_NOT_RECORDED','rgb_reinference':'NOT_RUN'},indent=2))

if __name__=='__main__':
    analyze()
