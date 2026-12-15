"""Official OSC get_controller -> ChangeActorControl -> update/reset, doubles only."""
import json
import os
from pathlib import Path
import sys
import tempfile
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/dependencies/scenario_runner-v0.9.16'
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests'),str(SOURCE),'/mnt/d/CARLA/0.9.16/PythonAPI/carla']
OUT=ROOT/'results/analysis/2026-10-12-m4-scenario-hook'
os.environ['MPLCONFIGDIR']=str(OUT/'mpl-cache')


def main():
    import carla
    def no_client(*a,**k):raise AssertionError('CARLA Client construction forbidden offline')
    carla.Client=no_client
    import py_trees
    import xmlschema
    from srunner.tools.openscenario_parser import OpenScenarioParser
    from srunner.scenariomanager.scenarioatomics.atomic_behaviors import ChangeActorControl,UpdateAllActorControls
    from autonomy.adapters.scenario_session import ScenarioSession
    from autonomy.adapters.scenario_sensors import BorrowedSensorLease
    from test_scenario_hook import World,Backend,API
    tree=ET.parse(ROOT/'config/scenarios/m4_town02_stationary_lead.xosc')
    xmlschema.XMLSchema(str(SOURCE/'srunner/openscenario/OpenSCENARIO.xsd')).validate(tree)
    action=tree.find(".//Private[@entityRef='hero']//ControllerAction")
    # Substitution is explicit for this fragment test; runtime configuration is NOT_RUN.
    action.find(".//Property[@name='session_id']").set('value','official-hook-offline')
    module,params=OpenScenarioParser.get_controller(action,{})
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        world=World()
        session=ScenarioSession(params['session_id'],world,lambda:world,ROOT,Path(folder)/'run',
            lambda w,e,p:BorrowedSensorLease(w,e,p,carla_api=API,project_root=ROOT,session_id=params['session_id'],backend=Backend()))
        atomic=None
        try:
            atomic=ChangeActorControl(world.ego,module,params)
            assert atomic.update()==py_trees.common.Status.SUCCESS
            update=UpdateAllActorControls()
            assert update.update()==py_trees.common.Status.RUNNING
            world.emit();update.update();world.emit();update.update()
            hook=atomic._actor_control.control_instance
            assert hook.loop.gate.state=='READY'
            assert hook.loop.bridge.follow.world.lead.exists
            assert hook.loop.last_command.stamp.frame==2
            (OUT/'official-hook-commands.jsonl').write_bytes((session.output/'commands.jsonl').read_bytes())
            atomic._actor_control.reset()
            assert all(not s.is_alive for s in world.sensors) and world.ego.is_alive
            result={'official_controller_fragment_parser':'PASS','official_ActorControl_import_and_dispatch':'PASS',
                'official_ChangeActorControl_and_UpdateAllActorControls':'PASS','real_ScenarioRunner_run':'NOT_RUN',
                'world_sensors_and_detector':'EXPLICIT_TEST_DOUBLES','official_xmlschema_XSD':'PASS',
                'runtime_configuration_parser':'NOT_RUN','Client_calls':0,'tick_calls':0,'apply_control_calls':0,
                'borrowed_ego_destroy_calls':0,'owned_sensors_destroyed':len(world.sensors),
                'commands_recorded':len((OUT/'official-hook-commands.jsonl').read_text().splitlines())}
            (OUT/'official-hook.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
        finally:
            if atomic:atomic._actor_control.reset()
            session.close();py_trees.blackboard.Blackboard().set('ActorsWithController',{},overwrite=True)


if __name__=='__main__':main()
