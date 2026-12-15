"""Resume09 boundaries only: pure doubles + pinned official method, no CARLA."""
import ast
import copy
import fnmatch
import json
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from autonomy.adapters.scenario_lifecycle import LifecycleJournal, restore_world, validate_initial_map_profile
from autonomy.adapters.scenario_runtime import runner_type
from test_scenario_runtime import approved

ROOT=Path(__file__).resolve().parents[1]


class Actors(list):
    def filter(self,pattern):return [a for a in self if fnmatch.fnmatch(a.type_id,pattern)]


def world(town='Town02',identity=17,actors=()):
    calls=[]
    w=NS(id=identity,get_map=lambda:NS(name='Carla/Maps/'+town),
        get_snapshot=lambda:NS(frame=100,timestamp=NS(elapsed_seconds=5.)),
        get_actors=lambda:Actors(actors),get_settings=lambda:NS(synchronous_mode=False),
        apply_settings=lambda v:calls.append(('settings',v)),set_weather=lambda v:calls.append(('weather',v)),
        get_spectator=lambda:NS(set_transform=lambda v:calls.append(('view',v))),calls=calls)
    return w


class Resume09Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name)
        self.journal=LifecycleJournal(self.folder);self.writes={}
    def tearDown(self):self.temp.cleanup()
    def restore(self,client,initial='Town02',**kwargs):
        return restore_world(client,{'map':initial},('settings','weather','view'),
            lambda n,d:self.writes.update({n:copy.deepcopy(d)}),self.journal,
            lambda:{'map':client.get_world().get_map().name.split('/')[-1]},
            lambda a,b:{'ok':a==b},**kwargs)

    def test_same_map_skips_load_but_restores_all_values(self):
        w=world()
        r=self.restore(NS(get_world=lambda:w,load_world=lambda _:self.fail('unneeded load')))
        self.assertTrue(r['ok']);self.assertEqual(0,r['map_load_calls'])
        self.assertEqual('SAME_MAP_NO_LOAD',r['map_decision']['action'])
        self.assertEqual(['settings','weather','view'],[x[0] for x in w.calls])
        self.assertEqual(100,r['final_actor_readback']['frame_after'])

    def test_different_map_loads_once_then_uses_fresh_world(self):
        old=world();new=world('Town10HD_Opt',18);current=[old];loads=[]
        def load(name):loads.append(name);current[0]=new;return old
        r=self.restore(NS(get_world=lambda:current[0],load_world=load),'Town10HD_Opt')
        self.assertTrue(r['ok']);self.assertEqual(['Town10HD_Opt'],loads)
        self.assertEqual([],old.calls);self.assertEqual(3,len(new.calls))
        self.assertEqual(18,r['reacquired_world']['world_id'])

    def test_wrong_loaded_map_or_unchanged_episode_blocks_settings(self):
        for new in [world('Town03',18),world('Town10HD_Opt',17)]:
            current=[world()]
            def load(_):current[0]=new
            r=self.restore(NS(get_world=lambda:current[0],load_world=load),'Town10HD_Opt')
            self.assertFalse(r['ok']);self.assertEqual([],new.calls)
            self.assertIn('RESTORE_NEW_WORLD',r['error'])

    def test_initial_profile_gate_and_legacy_restoration_contract(self):
        validate_initial_map_profile({'map':'Town10HD_Opt'},'Legacy')
        validate_initial_map_profile({'map':'Town02'},'M4Town02')
        for town in ['Town10HD_Opt','Town02_extra','town02']:
            with self.assertRaisesRegex(ValueError,'INITIAL_TOWN02_REQUIRED'):
                validate_initial_map_profile({'map':town},'M4Town02')
        with self.assertRaisesRegex(ValueError,'INVALID_INITIAL_MAP_PROFILE'):
            validate_initial_map_profile({'map':'Town02'},'Unknown')

    def test_provider_progress_is_separate_and_final_remaining_still_blocks(self):
        ego=NS(id=135,type_id='vehicle.ego',is_alive=True);w=world(actors=[ego]);events=[]
        class Base:
            def __init__(base,args):
                base.world=w;base.client=NS(get_world=lambda:w)
                base.manager=NS(cleanup=lambda:events.append('provider'))
            def _cleanup(base):
                self.assertEqual([],base.ego_vehicles);events.append('runner')
        r=runner_type(Base,None,None,NS())(NS(),ROOT,self.folder,approved(),None)
        r.ego_vehicles=[ego];r._cleanup();r._cleanup();r.manager.cleanup()
        self.assertEqual(['provider','runner'],events);self.assertEqual([],r.cleanup_errors)
        progress=r.cleanup_progress
        self.assertEqual('PENDING_FINAL_READBACK',progress['status'])
        self.assertEqual([135],progress['remaining_ego_ids']);self.assertTrue(progress['handle_is_alive']['135'])
        client=NS(get_world=lambda:w,load_world=lambda _:self.fail('must not reload'))
        failed=self.restore(client,cleanup_progress=progress)
        self.assertEqual('FINAL_REMAINING',failed['actor_cleanup_status']);self.assertFalse(failed['ok'])
        self.assertEqual([],w.calls)
        # Independent synthetic final query; never delete/tick to create clearance.
        w.get_actors=lambda:Actors()
        cleared=self.restore(client,cleanup_progress=progress)
        self.assertTrue(cleared['ok']);self.assertEqual('FINAL_EMPTY',cleared['actor_cleanup_status'])
        self.assertEqual([135],cleared['cleanup_progress']['remaining_ego_ids'])

    def test_changed_world_cannot_resolve_prior_cleanup_warning(self):
        w=world(identity=18)
        r=self.restore(NS(get_world=lambda:w),cleanup_progress={'world_id':17})
        self.assertFalse(r['ok']);self.assertEqual([],w.calls)
        r=self.restore(NS(get_world=lambda:w),expected_world_id=17)
        self.assertFalse(r['ok']);self.assertIn('UNEXPECTED_WORLD_RELOAD',r['error'])

    def test_server_loss_never_becomes_restoration_pass(self):
        def lost():raise TimeoutError('server lost')
        r=self.restore(NS(get_world=lost))
        self.assertEqual('RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE',r['status'])
        r=self.restore(NS(get_world=lambda:self.fail('RPC retry')),unavailable_reason='timed out')
        self.assertFalse(r['ok']);self.assertEqual('NOT_VERIFIED',r['actor_cleanup_status'])

    def test_official_same_map_branch_performs_no_load_or_tick(self):
        path=ROOT/'results/dependencies/scenario_runner-v0.9.16/srunner/scenarioconfigs/openscenario_configuration.py'
        tree=ast.parse(path.read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef))
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='_set_carla_town')
        scope={'CarlaDataProvider':NS(set_world=lambda w:None)}
        exec(compile(ast.Module(body=[method],type_ignores=[]),str(path),'exec'),scope)
        w=world();obj=NS(client=NS(get_world=lambda:w,load_world=lambda _:self.fail('official load')),
            xml_tree=ET.fromstring('<OpenSCENARIO><RoadNetwork><LogicFile filepath="Town02"/></RoadNetwork></OpenSCENARIO>'))
        scope['_set_carla_town'](obj)
        self.assertEqual('Town02',obj.town)

    def test_opt_in_rejects_forced_reload_and_unexpected_episode_before_base(self):
        class Base:
            def __init__(base,args):base.client=NS(get_world=lambda:world());base.manager=None
            def _load_and_wait_for_world(base,*args):self.fail('base mutation before gate')
        approval=dict(approved(),initial_map_profile='M4Town02')
        with self.assertRaisesRegex(ValueError,'FORBIDS_SR_RELOAD'):
            runner_type(Base,None,None,NS())(NS(reloadWorld=True),ROOT,self.folder,approval,None)
        runner=runner_type(Base,None,None,NS(__file__='double'))(NS(reloadWorld=False),ROOT,self.folder,approval,None)
        runner.initial_world_id=16
        with patch('autonomy.adapters.scenario_runtime.record_session_phase'):
            with self.assertRaisesRegex(ValueError,'UNEXPECTED_WORLD_RELOAD'):
                runner._load_and_wait_for_world('Town02')


if __name__=='__main__':unittest.main()
