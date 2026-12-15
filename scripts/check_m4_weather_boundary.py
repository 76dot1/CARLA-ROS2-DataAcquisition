"""Official pinned SR environment/parser + explicit World doubles. No Client."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace as NS
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/dependencies/scenario_runner-v0.9.16'
sys.path[:0]=[str(ROOT/'src'),str(SOURCE),'/mnt/d/CARLA/0.9.16/PythonAPI/carla']


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    import carla
    def forbidden(*a,**k):raise AssertionError('Client/RPC/tick forbidden offline')
    carla.Client=forbidden
    import xmlschema
    import py_trees
    from srunner.scenarios.open_scenario import OpenScenario
    from srunner.tools.openscenario_parser import OpenScenarioParser,oneshot_with_check
    from srunner.scenariomanager.carla_data_provider import CarlaDataProvider as Provider
    from srunner.scenariomanager.weather_sim import OSCWeatherBehavior
    from srunner.scenariomanager.scenarioatomics.atomic_behaviors import ChangeRoadFriction
    from autonomy.adapters.scenario_runtime import prepare_xosc,PacedWorld
    from autonomy.adapters.scenario_weather import WeatherGate,load_weather_contract,values
    path=prepare_xosc(ROOT,args.output,'offline-resume22',follow_window=True)
    tree=ET.parse(path)
    xmlschema.XMLSchema(str(SOURCE/'srunner/openscenario/OpenSCENARIO.xsd')).validate(tree)
    tree,parameters=OpenScenarioParser.set_parameters(tree)
    OpenScenarioParser.set_global_parameters(parameters)
    class EnvironmentOnly(OpenScenario):
        def __init__(self):self.config=NS(init=tree.find('Storyboard/Init'),catalogs={})
        def __del__(self):pass
    target=load_weather_contract(ROOT)['weather'];actual=[carla.WeatherParameters(**dict(target,sun_altitude_angle=30.))]
    applications=[]
    def setter(w):applications.append(values(w));actual[0]=w
    w=NS(id=17,get_snapshot=lambda:NS(frame=100,timestamp=NS(elapsed_seconds=5.)),
        get_weather=lambda:actual[0],set_weather=setter,tick=forbidden)
    gate=WeatherGate(ROOT,args.output,'offline-resume22',w,lambda:w,carla.WeatherParameters)
    proxy=PacedWorld(w,args.output)
    proxy.bind_weather_owner(gate,OSCWeatherBehavior,SOURCE/'srunner/scenariomanager/weather_sim.py',
        lambda:{key:getattr(py_trees.blackboard.Blackboard(),key,None)
            for key in ('InitialWeather','InitialEnvironmentSettings')})
    map_double=NS(transform_to_geolocation=lambda _:NS(longitude=0.,latitude=0.))
    try:
        with patch.object(Provider,'get_map',return_value=map_double), patch.object(Provider,'get_world',return_value=proxy), \
             patch.object(ChangeRoadFriction,'update',return_value=py_trees.common.Status.SUCCESS):
            parsed=OpenScenarioParser.get_weather_from_env_action(tree.find('Storyboard/Init'),{})
            parser_values=values(parsed.carla_weather)
            assert parser_values['fog_density']==100 and parser_values['wind_intensity']==30
            assert float(OpenScenarioParser.get_friction_from_env_action(tree.find('Storyboard/Init'),{}))==1.
            env=oneshot_with_check('InitialEnvironmentSettings',EnvironmentOnly()._create_environment_behavior())
            weather=OSCWeatherBehavior()
            weather.tick_once();assert not gate.applied
            env.tick_once();assert not gate.applied
            weather.tick_once();assert gate.applied
            gate.check('BEFORE_SENSOR_PREPARATION');gate.check('BEFORE_FOLLOW_ACTIVE')
            env.tick_once();weather.tick_once();assert len(applications)==1
            result={'official_xsd':'PASS','official_environment_parser':'PASS',
                'official_InitialWeather_ChangeWeather_OSCWeatherBehavior_on_doubles':'PASS',
                'initial_pending_then_one_canonical_apply_readback':'PASS','application_count':len(applications),
                'parser_requested':parser_values,'canonical_actual_on_double':applications[0],
                'preset_ClearNoon_in_installed_API':values(carla.WeatherParameters.ClearNoon),
                'Client_calls':0,'world_ticks':0,'actual_CARLA':'NOT_RUN','actual_inference':'NOT_RUN',
                'full_OpenScenarioConfiguration':'NOT_RUN','friction_spawn':'DOUBLE_NOT_RUN'}
            (args.output/'result.json').write_text(json.dumps(result,indent=2),encoding='utf8')
            print(json.dumps(result,indent=2))
    finally:proxy.close()


if __name__=='__main__':main()
