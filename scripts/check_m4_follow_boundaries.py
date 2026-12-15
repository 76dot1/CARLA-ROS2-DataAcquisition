"""Pinned SR parser/tree/manager on explicit doubles; Client construction forbidden."""
import argparse
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace as NS
from unittest.mock import patch
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/dependencies/scenario_runner-v0.9.16'
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests'),str(SOURCE),'/mnt/d/CARLA/0.9.16/PythonAPI/carla']


def main():
    p=argparse.ArgumentParser();p.add_argument('--case',choices=['parser','manager'],required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    import carla
    def forbidden(*a,**k):raise AssertionError('CARLA Client/RPC forbidden offline')
    carla.Client=forbidden
    import py_trees
    import xmlschema
    from srunner.tools.openscenario_parser import OpenScenarioParser
    from srunner.scenarios.open_scenario import OpenScenario
    from srunner.scenariomanager.carla_data_provider import CarlaDataProvider as Provider
    from srunner.scenariomanager.scenario_manager import ScenarioManager
    from srunner.scenariomanager.timer import GameTime
    from autonomy.adapters.scenario_runtime import prepare_xosc
    path=prepare_xosc(ROOT,args.output,'offline-resume18-'+args.case,follow_window=True)
    tree=ET.parse(path)
    xmlschema.XMLSchema(str(SOURCE/'srunner/openscenario/OpenSCENARIO.xsd')).validate(tree)
    tree,parameters=OpenScenarioParser.set_parameters(tree)
    OpenScenarioParser.set_global_parameters(parameters)
    assert Provider.get_osc_global_param_value('projectExternalTerminationHold')=='0'

    class OfflineStory(OpenScenario):
        # Only physical initialization is omitted; official story/end tree is real.
        def __init__(self):
            self.config=NS(stories=tree.findall('.//Story'),storyboard=tree.find('Storyboard'),catalogs={})
            self.other_actors=[NS(id=4,attributes={'role_name':'lead'},type_id='vehicle.lincoln.mkz_2020')]
            self.ego_vehicles=[]
        def _initialize_parameters(self):return None
        def _create_environment_behavior(self):return None
        def _create_init_behavior(self):return None
        def __del__(self):pass  # No Actor owner or RPC in this offline object.

    story=OfflineStory();behavior=story._create_behavior()
    criteria=story._create_test_criteria()
    assert len(criteria.children)==0  # These ordinary Storyboard Stops are not criteria_*.
    if args.case=='parser':
        original=ET.parse(ROOT/'config/scenarios/m4_town02_stationary_lead.xosc')
        condition=original.find('.//Condition[@name="WindowEndNotSuccess"]')
        old_timer=OpenScenarioParser.convert_condition_to_atomic(condition,[])
        old_timer.initialise()
        fragments=[OpenScenarioParser.convert_condition_to_atomic(c,[]) for c in tree.findall('.//Condition')
                   if c.find('.//ParameterCondition') is not None]
        assert len(fragments)==3
        statuses=[]
        for frame in range(1,402):
            GameTime.on_carla_tick(NS(frame=frame,elapsed_seconds=frame*.05,delta_seconds=.05))
            behavior.tick_once()
            assert behavior.status==py_trees.common.Status.RUNNING
            for atomic in fragments:
                atomic.tick_once();assert atomic.status==py_trees.common.Status.RUNNING
            if frame in (361,388,400):
                statuses.append({'simulation_s':frame*.05,'official_story_status':str(behavior.status),
                                 'original_18s_condition':str(old_timer.update())})
        assert old_timer.update()==py_trees.common.Status.SUCCESS
        result={'official_schema':'PASS','official_three_condition_parser':'PASS',
            'official_Act_Event_Story_tree_through_20s':'PASS','snapshots':statuses,
            'ordinary_Storyboard_Stop_not_criteria':True,
            'physical_init_and_full_OpenScenarioConfiguration':'NOT_RUN'}
    else:
        from test_scenario_resume18 import Resume18Tests
        fixture=Resume18Tests();fixture.setUp();events=[]
        try:
            loop=fixture.build_loop();world=fixture.w
            original_snapshot=world.get_snapshot
            def snapshot():
                value=original_snapshot();value.timestamp.frame=value.frame;value.timestamp.delta_seconds=.05
                return value
            world.get_snapshot=snapshot
            def tick():
                events.append(('SR_WORLD_TICK_DOUBLE',world.frame));world.frame+=1;return world.frame
            world.tick=tick
            class CombinedTree(py_trees.behaviour.Behaviour):
                def update(self):
                    behavior.tick_once()
                    assert behavior.status==py_trees.common.Status.RUNNING
                    loop.step()
                    return py_trees.common.Status.RUNNING
            class WatchdogDouble:
                def __init__(self,*a):pass
                def start(self):pass
                def update(self):pass
                def stop(self):events.append(('WATCHDOG_STOP',world.frame))
                def get_status(self):return True
            manager=ScenarioManager(sync_mode=True)
            manager.scenario_tree=CombinedTree('Official story plus real project loop')
            def terminate():
                events.append(('SCENARIO_TERMINATE',world.frame));loop.close('OFFLINE_SR_CLEANUP')
            manager.scenario=NS(terminate=terminate)
            def stop():
                events.append(('PROJECT_STOP',world.frame));manager.stop_scenario()
            loop.termination.stop_scenario=stop
            world.frame=29
            with patch.object(Provider,'get_world',return_value=world), \
                 patch.object(Provider,'on_carla_tick',return_value=None), \
                 patch.object(Provider,'cleanup',side_effect=lambda:events.append(('PROVIDER_CLEANUP',world.frame))), \
                 patch('srunner.scenariomanager.scenario_manager.Watchdog',WatchdogDouble):
                manager.run_scenario()  # Official loop/tick/stop/cleanup; all physical IO doubled.
            assert loop.closed and loop.termination.result['reason']=='TIME_WINDOW_EXPIRED'
            assert loop.termination.result['brake_confirmed'] is True
            assert loop.termination.result['clock']['frame']==388
            assert math.isclose(loop.termination.result['clock']['timestamp_s'],19.4,rel_tol=0,abs_tol=1e-12)
            assert [v for v in events if v[0]=='PROJECT_STOP']==[('PROJECT_STOP',389)]
            assert sum(v[0]=='SCENARIO_TERMINATE' for v in events)==1
            assert sum(v[0]=='PROVIDER_CLEANUP' for v in events)==1
            assert events[-3:]==[('WATCHDOG_STOP',389),('SCENARIO_TERMINATE',389),('PROVIDER_CLEANUP',389)]
            result={'official_manager_run_stop_cleanup_on_doubles':'PASS','termination':loop.termination.result,
                'final_events':events[-5:],'sole_SR_tick_calls':sum(v[0]=='SR_WORLD_TICK_DOUBLE' for v in events),
                'project_extra_ticks':0,'schema':'PASS','full_runtime_configuration_and_actual_CARLA':'NOT_RUN'}
            for name in ('commands.jsonl','actuation-evaluation.jsonl','follow-termination.json','cleanup.json'):
                source=loop.session.output/name if name!='actuation-evaluation.jsonl' else fixture.b.output/name
                (args.output/name).write_bytes(source.read_bytes())
        finally:fixture.tearDown()
    result.update(case=args.case,Client_calls=0,actual_inference='NOT_RUN',actual_driving='NOT_RUN',
        scope='OFFLINE official classes with synthetic snapshots and explicit IO doubles')
    (args.output/'result.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
