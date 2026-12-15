"""Pinned Action method + inert World doubles only: no CARLA imports or RPC."""
import ast
import json
from pathlib import Path
from types import SimpleNamespace as NS
import tempfile
import unittest
from unittest.mock import patch

from autonomy.adapters.scenario_runtime import PacedWorld, runner_type, finalize_result
from autonomy.adapters.scenario_lifecycle import LifecycleJournal, restore_world
from test_scenario_resume09 import world, Actors
from test_scenario_runtime import approved
import test_scenario_runtime as runtime_fixture

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/dependencies/scenario_runner-v0.9.16/srunner/scenariomanager/scenarioatomics/atomic_behaviors.py'


class Resume15Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name)
        self.actors=Actors();self.w=world(actors=self.actors)
        self.w.get_actors=lambda:self.actors
        self.events=[];self.pool=[];self.identity=['m4sr-test-only',self.w.id,True]
        self.p=PacedWorld(self.w,self.folder,registration_observer=lambda:self.pool[:])
        self.w.get_blueprint_library=lambda:NS(find=lambda _:NS(set_attribute=lambda *a:None))
        self.spawn_error=None;self.spawn_none=False;self.actor=self.new_actor(731)
        self.w.spawn_actor=self.spawn
        # Compile only the unmodified pinned official update function; dependencies inert.
        cls=next(n for n in ast.parse(SOURCE.read_text()).body if isinstance(n,ast.ClassDef) and n.name=='ChangeRoadFriction')
        method=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='update')
        self.provider=NS(get_world=lambda:self.p,get_all_actors=lambda:Actors(),
                         get_actors=lambda:[(i,NS(id=i,type_id='vehicle.test')) for i in self.pool])
        scope={'CarlaDataProvider':self.provider,'py_trees':NS(common=NS(Status=NS(SUCCESS='SUCCESS'))),
               'carla':NS(Location=lambda x,y,z:NS(x=x,y=y,z=z),Transform=lambda:NS())}
        exec(compile(ast.Module(body=[method],type_ignores=[]),str(SOURCE),'exec'),scope)
        self.action_type=type('ChangeRoadFriction',(),{'update':scope['update'],
            '__module__':'srunner.scenariomanager.scenarioatomics.atomic_behaviors'})
        self.action=self.action_type();self.action._friction=1.
    def tearDown(self):
        self.p.close();self.temp.cleanup()
    def new_actor(self,identity,kind='static.trigger.friction',*,retain=False,returned=True):
        a=NS(id=identity,type_id=kind,is_alive=True,get_world=lambda:self.w,destroy_count=0)
        def destroy():
            a.destroy_count+=1;self.events.append('friction_destroy')
            if isinstance(returned,BaseException):raise returned
            if returned and not retain:
                a.is_alive=False
                if a in self.actors:self.actors.remove(a)
            return returned
        a.destroy=destroy;return a
    def spawn(self,*args,**kwargs):
        if self.spawn_error:raise self.spawn_error
        if self.spawn_none:return None
        if self.actor not in self.actors:self.actors.append(self.actor)
        return self.actor
    def bind(self):
        self.p.bind_friction_owner(self.identity[0],self.action_type,SOURCE,lambda:tuple(self.identity))
    def cleanup(self):self.p.cleanup_friction_once(self.pool[:])
    def states(self):
        return [x['state'] for x in map(json.loads,(self.folder/'lifecycle-stages.jsonl').read_text().splitlines())
                if x['stage']=='PROJECT_FRICTION']
    def final_verdict(self):
        receipt=restore_world(NS(get_world=lambda:self.w),{'map':'Town02'},('s','w','v'),
            lambda *a:None,LifecycleJournal(self.folder),lambda:{'map':'Town02'},lambda *a:{'ok':True},
            expected_world_id=self.w.id,initial_actor_identity={'world_id':self.w.id,'actors':[]})
        runtime,supervisor=runtime_fixture.RuntimeTests().finalization_evidence()
        runtime['all_new_actor_cleanup']=receipt['all_new_actor_cleanup']
        runtime['errors']+=self.p.diagnostic_errors
        return receipt,finalize_result(runtime,supervisor)
    def test_official_spawn_registers_and_destroys_once_with_final_readback(self):
        self.bind();self.assertEqual('SUCCESS',self.action.update());self.cleanup();self.cleanup()
        self.assertEqual(1,self.actor.destroy_count)
        self.assertEqual(['REGISTERED','DESTROY_STARTED','DESTROY_RETURNED'],self.states())
        self.assertEqual([],self.p.diagnostic_errors)
        receipt,final=self.final_verdict()
        self.assertEqual('PASS',receipt['all_new_actor_cleanup']['status']);self.assertEqual('PASS',final['status'])
    def test_no_spawn_no_destroy(self):
        self.bind();self.cleanup();self.cleanup();self.assertEqual(0,self.actor.destroy_count)
    def test_spawn_failure_and_none_do_not_register(self):
        self.bind();self.spawn_error=RuntimeError('spawn failed')
        with self.assertRaisesRegex(RuntimeError,'spawn failed'):self.action.update()
        self.spawn_error=None;self.spawn_none=True;self.action.update();self.cleanup()
        self.assertEqual({},self.p._owned_friction);self.assertEqual(0,self.actor.destroy_count)
    def test_type_alone_does_not_grant_ownership(self):
        self.bind();self.p.spawn_actor('bp','pose');self.cleanup()
        self.assertEqual(0,self.actor.destroy_count);self.assertIn('REGISTRATION_BLOCKED',self.states())
        self.assertEqual('NOT_PASSED',self.final_verdict()[1]['status'])
    def test_unbound_or_wrong_action_source_cannot_own(self):
        with self.assertRaisesRegex(ValueError,'UNVERIFIED'):
            self.p.bind_friction_owner(self.identity[0],self.action_type,SOURCE.with_name('other.py'),lambda:tuple(self.identity))
        self.action.update();self.cleanup();self.assertEqual(0,self.actor.destroy_count)
    def test_existing_and_provider_owned_handles_not_registered(self):
        self.actors.append(self.actor);self.bind();self.action.update()
        other=self.new_actor(732);self.actor=other;self.pool.append(other.id);self.action.update();self.cleanup()
        self.assertEqual({},self.p._owned_friction)
        self.assertTrue(all(a.destroy_count==0 for a in self.actors))
    def test_vehicle_sensor_other_owner_not_registered(self):
        self.bind()
        for index,kind in enumerate(['vehicle.test','sensor.test','static.prop.test']):
            self.actor=self.new_actor(800+index,kind);self.action.update()
        self.cleanup();self.assertEqual({},self.p._owned_friction)
        self.assertTrue(all(a.destroy_count==0 for a in self.actors))
    def test_destroy_false_exception_or_success_with_residue_cannot_pass(self):
        self.bind()
        cases=[self.new_actor(810,returned=False),self.new_actor(811,returned=RuntimeError('destroy failed')),
               self.new_actor(812,retain=True)]
        for a in cases:self.actor=a;self.action.update()
        self.cleanup();self.cleanup()
        self.assertEqual([1,1,1],[a.destroy_count for a in cases])
        receipt,final=self.final_verdict()
        self.assertEqual('FAIL',receipt['all_new_actor_cleanup']['status'])
        self.assertEqual('NOT_PASSED',final['status']);self.assertEqual(2,len(self.p.diagnostic_errors))
    def test_successful_destroy_return_is_not_final_removal(self):
        self.bind();self.actor=self.new_actor(813,retain=True);self.action.update();self.cleanup()
        self.assertEqual([],self.p.diagnostic_errors)
        self.assertEqual('NOT_PASSED',self.final_verdict()[1]['status'])
    def test_session_world_and_wrapper_mismatch_block_registration_and_cleanup(self):
        self.bind()
        original=self.identity[:]
        for replacement in [['another',self.w.id,True],[original[0],99,True],[original[0],self.w.id,False]]:
            self.identity[:]=replacement;self.action.update()
        self.assertEqual({},self.p._owned_friction)
        self.identity[:]=original;self.action.update();self.identity[1]=99;self.cleanup();self.cleanup()
        self.assertEqual(0,self.actor.destroy_count);self.assertIn('CLEANUP_FAILED',self.states())
    def test_actor_world_mismatch_blocks_registration(self):
        self.bind();self.actor.get_world=lambda:NS(id=99);self.action.update();self.cleanup()
        self.assertEqual({},self.p._owned_friction);self.assertEqual(0,self.actor.destroy_count)
    def test_already_removed_is_recorded_without_destroy(self):
        self.bind();self.action.update();self.actor.is_alive=False;self.actors.clear();self.cleanup()
        self.assertEqual(0,self.actor.destroy_count);self.assertIn('ALREADY_REMOVED',self.states())
    def test_later_provider_ownership_conflict_blocks_second_owner(self):
        self.bind();self.action.update();self.pool.append(self.actor.id);self.cleanup()
        self.assertEqual(0,self.actor.destroy_count);self.assertTrue(self.p.diagnostic_errors)
    def test_logging_failure_does_not_lose_handle_or_skip_cleanup(self):
        self.bind()
        with patch.object(self.p._journal,'record',side_effect=OSError('disk failure')):
            self.action.update();self.cleanup()
        self.assertEqual(1,self.actor.destroy_count);self.assertTrue(self.p.diagnostic_errors)
    def make_runner(self,error=None):
        outer=self
        def manager():
            self.events.append('manager')
            if error:raise error
        class Base:
            def __init__(self,args):
                self.manager=NS(cleanup=manager);self.world=outer.p
                self.client=NS(get_world=lambda:outer.w)
            def _cleanup(self):outer.events.append('base_cleanup')
        r=runner_type(Base,self.provider,None,None)(NS(),ROOT,self.folder,approved(),
            NS(close=lambda:self.events.append('worker_close')))
        r.paced_world=self.p
        return r
    def test_manager_normal_path_then_runner_cleanup_is_single(self):
        self.bind();self.action.update();r=self.make_runner()
        r.manager.cleanup();r.manager.cleanup();r._cleanup();r._cleanup()
        self.assertEqual(['manager','friction_destroy','worker_close','base_cleanup'],self.events)
        self.assertEqual(1,self.actor.destroy_count);self.assertEqual([],r.cleanup_errors)
    def test_exception_path_preserves_worker_manager_friction_base_order(self):
        self.bind();self.action.update();r=self.make_runner(RuntimeError('manager failure'))
        r._cleanup();r._cleanup();r.manager.cleanup()
        self.assertEqual(['worker_close','manager','friction_destroy','base_cleanup'],self.events)
        self.assertEqual(1,self.actor.destroy_count);self.assertTrue(r.cleanup_errors)
    def test_manager_timeout_blocks_further_actor_rpc(self):
        self.bind();self.action.update();r=self.make_runner(TimeoutError('server timed out'))
        r._cleanup();self.assertEqual(['worker_close','manager'],self.events)
        self.assertEqual(0,self.actor.destroy_count);self.assertTrue(self.p.diagnostic_errors)
    def test_runner_load_binds_official_action_to_this_session(self):
        outer=self
        class Base:
            def __init__(self,args):
                self.world=outer.w;self.client=NS(get_world=lambda:outer.w)
                self.manager=NS(cleanup=lambda:outer.events.append('manager'))
            def _load_and_wait_for_world(self,*a):return True
            def _cleanup(self):outer.events.append('base_cleanup')
        original=self.p
        self.provider.set_world=lambda value:setattr(self,'p',value)
        # Avoid an unrelated second ticks log at the fixture's original path.
        folder=self.folder/'integrated';folder.mkdir()
        # Weather is independently exercised in resume22; retain this test's
        # friction ownership assertions while supplying the new required gate.
        r=runner_type(Base,self.provider,None,NS(__file__='inert-api'),self.action_type,object)(NS(),ROOT,folder,approved(),None)
        r.weather_gate=NS(world_id=self.w.id)
        with patch('autonomy.adapters.scenario_runtime.record_session_phase'), patch.object(PacedWorld,'bind_weather_owner') as weather_bind:
            self.assertTrue(r._load_and_wait_for_world('Town02'))
            weather_bind.assert_called_once()
        original.close()
        self.action.update();r.manager.cleanup();r._cleanup();r.manager.cleanup()
        self.assertEqual(['manager','friction_destroy','base_cleanup'],self.events)
        self.assertEqual('m4sr-test-only',self.p._friction_owner[0])
        self.assertEqual(1,self.actor.destroy_count);self.assertFalse(r.cleanup_errors)


if __name__=='__main__':unittest.main()
