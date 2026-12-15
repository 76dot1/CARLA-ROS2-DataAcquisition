"""Targeted saved-evidence gaps: real IPC with inert doubles, no CARLA/ML."""
import ast
from dataclasses import asdict
import importlib.util
import inspect
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from autonomy.adapters.scenario_detector_process import ScenarioDetectorProcess, METADATA, image_request
from autonomy.adapters.scenario_lifecycle import LifecycleJournal, restore_world
from autonomy.adapters.scenario_runtime import PacedWorld, finalize_result
from autonomy.m3_vehicle_detection import DetectionBatch
import test_scenario_detector_process as transport
from test_scenario_detector_process import sample
from test_scenario_resume09 import world, Actors
import test_scenario_runtime as runtime_fixture

ROOT=Path(__file__).resolve().parents[1]


class Resume13Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.folder=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def rows(self,path):return [json.loads(x) for x in path.read_text().splitlines()]
    def worker_module(self):
        spec=importlib.util.spec_from_file_location('worker_double',ROOT/'scripts/scenario_detector_worker.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

    def test_real_worker_entry_ready_is_not_inference_or_live_readiness(self):
        module=self.worker_module();image=sample();h=image_request(image,'test',1,'warmup',2)
        output=io.StringIO();stages=self.folder/'worker-stages.jsonl';calls=[]
        def detect(image):
            ready=json.loads(output.getvalue().splitlines()[0])
            self.assertEqual('MODEL_LOADED_FIRST_INFERENCE_NOT_RUN',ready['readiness'])
            self.assertEqual(0,ready['completed_inferences'])
            self.assertEqual('NOT_VERIFIED',ready['live_sensor_readiness'])
            calls.append(image);return DetectionBatch('SUCCESS',image.origin,METADATA,(),True)
        backend=NS(metadata=METADATA,detect=detect)
        data=json.dumps(h).encode()+b'\n'+image.pixels
        with patch.object(module,'load_backend',return_value=(backend,NS(record={}),{})), \
                patch.object(sys,'argv',['worker','--session-id','test','--weights','unused',
                    '--diagnostics-path',str(stages)]), \
                patch.object(sys,'stdin',NS(buffer=io.BytesIO(data))),patch.object(sys,'stdout',output):
            self.assertEqual(0,module.main())
        rows=[json.loads(x) for x in output.getvalue().splitlines()]
        self.assertEqual(['READY','RESULT'],[x['kind'] for x in rows])
        self.assertEqual('warmup',rows[1]['operation']);self.assertEqual(2,len(calls))
        self.assertEqual(h['origin'],rows[1]['origin'])
        trace=self.rows(stages)
        self.assertEqual([1,2],[r['iteration'] for r in trace if r['stage']=='INFERENCE' and r['state']=='RETURNED'])
        self.assertTrue(all(r['request_id']==1 for r in trace if r['stage']=='INFERENCE'))
        self.assertEqual('WORKER_EOF',trace[-1]['stage'])
        self.assertTrue(all('utc' in r and 'monotonic_ns' in r and 'pid' in r for r in trace))

    def test_model_initialization_failure_never_emits_ready(self):
        module=self.worker_module();output=io.StringIO()
        with patch.object(module,'load_backend',side_effect=RuntimeError('INITIALIZATION_FAILED')), \
                patch.object(sys,'argv',['worker','--session-id','test','--weights','unused']), \
                patch.object(sys,'stdout',output):
            self.assertEqual(1,module.main())
        self.assertEqual('ERROR',json.loads(output.getvalue())['kind'])

    def test_live_two_second_timeout_is_fail_fast_and_not_cooperative_failure(self):
        fixture=transport.ScenarioDetectorTests();fixture.setUp()
        try:
            worker=fixture.worker('timeout');worker.response_timeout_s=2.
            self.assertEqual(2.,inspect.signature(ScenarioDetectorProcess).parameters['response_timeout_s'].default)
            with self.assertRaisesRegex(TimeoutError,'WORKER_RESPONSE_TIMEOUT'):worker.detect(sample())
            cleanup=worker.cleanup
            self.assertTrue(cleanup['forced_kill']);self.assertFalse(cleanup['cooperative_eof_requested'])
            self.assertEqual('FAILURE_LATCHED_FAIL_FAST',cleanup['kill_reason'])
            self.assertNotEqual(0,cleanup['exit_code']);self.assertFalse(cleanup['alive'])
            rows=self.rows(worker.folder/'parent-stages.jsonl')
            self.assertEqual(2.,next(r['timeout_s'] for r in rows if r['stage']=='REQUEST_DEADLINE'))
            self.assertTrue(any(r['stage']=='REQUEST_WRITE' and r['state']=='RETURNED' for r in rows))
            self.assertFalse(any(r['stage']=='RESULT' and r['state']=='VALIDATED' for r in rows))
            worker.close()
            self.assertEqual(1,sum(r['stage']=='WORKER_KILL' and r['state']=='STARTED' for r in self.rows(worker.folder/'parent-stages.jsonl')))
        finally:fixture.tearDown()

    def test_normal_eof_is_distinct_and_warmup_keeps_live_origin_empty(self):
        fixture=transport.ScenarioDetectorTests();fixture.setUp()
        try:
            worker=fixture.worker();worker.warmup(sample(500,25.),iterations=2)
            self.assertIsNone(worker.last_origin)
            self.assertFalse((worker.folder/'sensor-readiness.json').exists())
            worker.detect(sample());cleanup=worker.close()
            self.assertTrue(cleanup['cooperative_eof_requested']);self.assertFalse(cleanup['forced_kill'])
            self.assertEqual(0,cleanup['exit_code']);self.assertIsNone(cleanup['kill_reason'])
        finally:fixture.tearDown()

    def test_unresponsive_normal_close_has_bounded_kill_fallback(self):
        real=subprocess.Popen
        fake="import json,time; print("+repr(json.dumps({'kind':'READY','session_id':'test','metadata':asdict(METADATA)})) +",flush=True); time.sleep(30)"
        def start(command,**kwargs):return real([sys.executable,'-B','-u','-c',fake],**kwargs)
        with patch('autonomy.adapters.scenario_detector_process.subprocess.Popen',start):
            worker=ScenarioDetectorProcess(ROOT,'test',self.folder/'worker',python_executable=sys.executable)
        try:cleanup=worker.close()
        finally:worker.close()
        self.assertTrue(cleanup['cooperative_eof_requested'] and cleanup['forced_kill'])
        self.assertEqual('BOUNDED_CLOSE_FAILED',cleanup['kill_reason'])
        self.assertFalse(cleanup['alive']);self.assertNotEqual(0,cleanup['exit_code'])

    def test_parent_diagnostic_write_failure_cannot_prevent_cancellation(self):
        fixture=transport.ScenarioDetectorTests();fixture.setUp()
        try:
            worker=fixture.worker('timeout')
            with patch.object(worker.journal,'record',side_effect=OSError('disk unavailable')):
                with self.assertRaises(TimeoutError):worker.detect(sample())
            self.assertTrue(worker.cleanup['forced_kill']);self.assertFalse(worker.cleanup['alive'])
            self.assertTrue(worker.cleanup['errors'])
        finally:fixture.tearDown()

    def test_spawn_evidence_failure_keeps_handle_for_actual_owner(self):
        actor=NS(id=777,type_id='sensor.test');calls=[]
        w=world();w.spawn_actor=lambda *a,**k:(calls.append(1) or actor)
        paced=PacedWorld(w,self.folder)
        try:
            with patch.object(paced._journal,'record',side_effect=OSError('disk unavailable')):
                self.assertIs(actor,paced.spawn_actor('bp','pose'))
            self.assertEqual([1],calls);self.assertTrue(paced.diagnostic_errors)
        finally:paced.close()

    def restore(self,w,initial):
        return restore_world(NS(get_world=lambda:w),{'map':'Town02'},('s','w','v'),
            lambda n,d:None,LifecycleJournal(self.folder),lambda:{'map':'Town02'},lambda a,b:{'ok':True},
            expected_world_id=w.id,initial_actor_identity=initial)

    def test_unknown_static_actor_never_deleted_or_hidden_by_empty_vehicle_filters(self):
        actor=NS(id=777,type_id='static.unidentified',destroy=lambda:self.fail('unknown destroy'))
        w=world(actors=[actor]);initial={'world_id':w.id,'actors':[]}
        receipt=self.restore(w,initial)
        self.assertTrue(receipt['ok'])  # settings/weather/view are a separate verdict
        self.assertFalse(any(receipt['remaining_actors'].values()))
        self.assertEqual('FAIL',receipt['all_new_actor_cleanup']['status'])
        self.assertEqual([{'id':777,'type_id':'static.unidentified'}],receipt['all_new_actor_cleanup']['remaining_new_actors'])
        runtime,supervisor=runtime_fixture.RuntimeTests().finalization_evidence()
        runtime['all_new_actor_cleanup']=receipt['all_new_actor_cleanup']
        self.assertEqual('NOT_PASSED',finalize_result(runtime,supervisor)['status'])
        self.assertEqual(['settings','weather','view'],[x[0] for x in w.calls])

    def test_initial_ids_are_compared_only_in_same_episode_and_missing_evidence_fails(self):
        actor=NS(id=777,type_id='static.initial');w=world(actors=[actor])
        initial={'world_id':w.id,'actors':[{'id':777,'type_id':actor.type_id}]}
        self.assertEqual('PASS',self.restore(w,initial)['all_new_actor_cleanup']['status'])
        self.assertEqual('NOT_VERIFIED',self.restore(w,dict(initial,world_id=w.id+1))['all_new_actor_cleanup']['status'])
        runtime,supervisor=runtime_fixture.RuntimeTests().finalization_evidence();runtime.pop('all_new_actor_cleanup')
        self.assertEqual('NOT_PASSED',finalize_result(runtime,supervisor)['status'])

    def test_pinned_official_friction_spawns_without_pool_registration(self):
        # Execute only this pinned official method over inert doubles, no imports
        # of CARLA/SR and no claim that historical ID116 has this identity.
        sr=ROOT/'results/dependencies/scenario_runner-v0.9.16'
        file=sr/'srunner/scenariomanager/scenarioatomics/atomic_behaviors.py'
        tree=ast.parse(file.read_text());cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='ChangeRoadFriction')
        update=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='update')
        actors=Actors();spawns=[];destroy=[];attrs={}
        actor=NS(id=777,type_id='static.trigger.friction',destroy=lambda:destroy.append(777))
        w=world();w.get_actors=lambda:actors
        w.get_blueprint_library=lambda:NS(find=lambda _:NS(set_attribute=lambda k,v:attrs.update({k:v})))
        def spawn(*a,**k):spawns.append(1);actors.append(actor);return actor
        w.spawn_actor=spawn
        paced=PacedWorld(w,self.folder)
        provider=NS(get_all_actors=lambda:actors,get_world=lambda:paced,_carla_actor_pool={})
        scope={'CarlaDataProvider':provider,'py_trees':NS(common=NS(Status=NS(SUCCESS='SUCCESS'))),
               'carla':NS(Location=lambda x,y,z:NS(x=x,y=y,z=z),Transform=lambda:NS())}
        exec(compile(ast.Module(body=[update],type_ignores=[]),str(file),'exec'),scope)
        action=type('ChangeRoadFriction',(),{'update':scope['update']})();action._friction=1.
        try:self.assertEqual('SUCCESS',action.update())
        finally:paced.close()
        self.assertEqual([1],spawns);self.assertEqual({},provider._carla_actor_pool)
        self.assertEqual([],destroy);self.assertEqual('1.0',attrs['friction'])
        row=next(r for r in self.rows(self.folder/'lifecycle-stages.jsonl') if r['stage']=='WORLD_SPAWN_ACTOR' and r['state']=='RETURNED')
        self.assertEqual('ChangeRoadFriction',row['callsite']['class']);self.assertEqual('update',row['callsite']['function'])
        self.assertEqual((777,'static.trigger.friction','NOT_ASSUMED'),(row['actor_id'],row['type_id'],row['cleanup_owner']))
        self.assertEqual('FAIL',self.restore(w,{'world_id':w.id,'actors':[]})['all_new_actor_cleanup']['status'])


if __name__=='__main__':unittest.main()
