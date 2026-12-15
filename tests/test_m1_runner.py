"""Runner lifecycle tests with no simulator; not evidence of driving performance."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from autonomy import runner
from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.types import EgoState, Point, Stamp, Source, MotionTarget, Behavior


EVENT = {'frame': 42, 'timestamp_s': 2., 'other_actor_id': 9, 'impulse': 1.}
ENV = {'client_version': '0.9.16', 'server_version': '0.9.16', 'map': 'Town02',
       'collision_listening': True, 'wheelbase_m': 2.8, 'max_steer_rad': .7,
       'vehicle_id': 1}
PROOF = {'status': 'PASS', 'environment': ENV,
         'probe': {'status': 'PASS', 'events': [EVENT], 'obstacle_id': 9,
                   'obstacle_absent': True}, 'cleanup': {'ok': True}}
CONFIG = {'map': 'Town02', 'cruise_speed_mps': 5., 'dt': .05,
          'route': [{'x_m': 0., 'y_m': 0., 'z_m': 0.},
                    {'x_m': 1., 'y_m': 0., 'z_m': 0.}]}


class FakeAdapter:
    def __init__(self):
        self.frame = 0
        self.connect = Mock()
        self.prepare = Mock(return_value=copy.deepcopy(ENV))
        self.apply_control = Mock()
        self.emergency_brake = Mock()
        self.close = Mock(return_value={'ok': True, 'collisions': [],
                                       'collision_query_ok': True})
        self.events = Mock(return_value=[])
        self.read_observations = Mock(return_value=(None, None))

    def read_ego(self):
        return EgoState(Point(.8, 0), 0., 0., Stamp(Source.GROUND_TRUTH,
                                                   self.frame*.05, self.frame, True))

    def tick(self):
        self.frame += 1
        return self.frame

    def lane_margin(self):
        return 1.


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.proof = self.root/'proof.json'
        self.proof.write_text(json.dumps(PROOF), encoding='utf-8')
        self.adapter = FakeAdapter()
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        for target, kwargs in [
            ('CarlaAdapter', {'return_value': self.adapter}),
            ('DIAGNOSTIC_PATH', {'new': self.proof, 'create': True}),
            ('subprocess.run', {'return_value': SimpleNamespace(returncode=0, stdout='test')}),
            ('time.sleep', {}),
            ('evaluate', {'return_value': {'pass': True}}),
            ('decide', {'return_value': MotionTarget(Point(1, 0), 0., True,
                           Behavior.CRUISE, (), Stamp(Source.DERIVED, 0., 0, True))}),
        ]:
            self.stack.enter_context(patch('autonomy.runner.'+target, **kwargs))
        self.stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.stderr = self.stack.enter_context(contextlib.redirect_stderr(io.StringIO()))

    def run_case(self, **kwargs):
        return runner.run(copy.deepcopy(CONFIG), self.root/'out', 'never-connect', **kwargs)

    def assert_saved(self, result):
        self.assertEqual(json.loads((self.root/'out/result.json').read_text(encoding='utf-8')), result)

    def test_normal_flow(self):
        result = self.run_case()
        self.assertEqual(result['status'], 'PASS')
        self.adapter.close.assert_called_once()
        self.assert_saved(result)

    def test_late_final_event_rejects_pass(self):
        # 20 loop reads, one drain read, then the final pre-close read.
        self.adapter.events.side_effect = [[]]*21 + [[EVENT]]
        result = self.run_case()
        self.assertEqual(result['status'], 'FAIL')
        self.assertIn(EVENT, result['collisions'])
        self.assert_saved(result)

    def test_close_event_rejects_pass(self):
        self.adapter.close.return_value['collisions'] = [EVENT]
        self.assertEqual(self.run_case()['status'], 'FAIL')

    def test_final_query_error_still_closes(self):
        self.adapter.events.side_effect = [[]]*21 + [RuntimeError('subscription lost')]
        result = self.run_case()
        self.assertEqual(result['status'], 'FAIL')
        self.adapter.close.assert_called_once()
        self.assert_saved(result)

    def test_multiple_errors_preserved(self):
        self.adapter.read_observations.side_effect = RuntimeError('original failure')
        self.adapter.emergency_brake.side_effect = RuntimeError('brake failure')
        self.adapter.close.side_effect = RuntimeError('close failure')
        result = self.run_case()
        self.assertEqual(result['status'], 'FAIL')
        errors = json.dumps(result['errors'])
        for message in ('original failure', 'brake failure', 'close failure'):
            self.assertIn(message, errors)
        self.assert_saved(result)

    def test_close_false(self):
        self.adapter.close.return_value['ok'] = False
        self.assertEqual(self.run_case()['status'], 'FAIL')

    def test_existing_output_preserved(self):
        output = self.root/'out'
        output.mkdir()
        (output/'old').write_bytes(b'original')
        with self.assertRaises(FileExistsError):
            self.run_case()
        self.adapter.connect.assert_not_called()
        self.assertEqual((output/'old').read_bytes(), b'original')

    def test_invalid_proof_never_connects(self):
        self.proof.write_text('{broken', encoding='utf-8')
        result = self.run_case()
        self.assertEqual(result['status'], 'FAIL')
        self.adapter.connect.assert_not_called()
        self.assert_saved(result)

    def test_proof_failure_variants(self):
        variants = [None, {}, dict(PROOF, status='FAIL')]
        for path, value in [(('probe','status'),'FAIL'), (('probe','events'),[]),
                            (('probe','obstacle_id'),10), (('probe','obstacle_absent'),False),
                            (('cleanup','ok'),False), (('environment','map'),'Other'),
                            (('environment','client_version'),'old'),
                            (('environment','server_version'),'old')]:
            bad = copy.deepcopy(PROOF)
            bad[path[0]][path[1]] = value
            variants.append(bad)
        for field, value in [('frame',True), ('timestamp_s',float('nan')), ('impulse',-1),
                             ('other_actor_id',False)]:
            bad = copy.deepcopy(PROOF)
            bad['probe']['events'][0][field] = value
            variants.append(bad)
        for index, bad in enumerate(variants):
            with self.subTest(index=index):
                self.proof.write_text(json.dumps(bad),encoding='utf-8')
                result = runner.run(copy.deepcopy(CONFIG),self.root/f'bad{index}','never-connect')
                self.assertEqual(result['status'],'FAIL')
                self.adapter.connect.assert_not_called()
        self.proof.unlink()
        result = runner.run(copy.deepcopy(CONFIG),self.root/'missing','never-connect')
        self.assertEqual(result['status'],'FAIL')
        self.adapter.connect.assert_not_called()

    def test_storage_failures_never_return_pass(self):
        original_write = Path.write_text
        original_open = Path.open
        for name in ('manifest.json','samples.jsonl','result.json.tmp','replace','serialize'):
            with self.subTest(name=name):
                def write(path, *args, **kwargs):
                    if path.name == name:raise OSError('write failure')
                    return original_write(path,*args,**kwargs)
                def open_file(path, *args, **kwargs):
                    if path.name == name and name=='samples.jsonl':raise OSError('sample failure')
                    return original_open(path,*args,**kwargs)
                self.adapter.connect.reset_mock()
                self.adapter.close.reset_mock()
                with contextlib.ExitStack() as stack:
                    stack.enter_context(patch.object(Path,'write_text',write))
                    stack.enter_context(patch.object(Path,'open',open_file))
                    if name=='replace':stack.enter_context(patch.object(Path,'replace',side_effect=OSError('replace failure')))
                    if name=='serialize':stack.enter_context(patch('autonomy.runner.evaluate',return_value={'pass':True,'bad':object()}))
                    output = self.root/name
                    result=runner.run(copy.deepcopy(CONFIG),output,'never-connect')
                self.assertEqual(result['status'],'FAIL')
                self.adapter.close.assert_called_once()
                if name=='manifest.json':self.adapter.connect.assert_not_called()
                if name in ('result.json.tmp','replace','serialize'):
                    self.assertFalse((output/'result.json').exists())
                    self.assertIn('result_save',[e['stage'] for e in result['errors']])
                if name=='replace':self.assertTrue((output/'result.json.tmp').exists())

    def test_sample_write_failure_after_open_still_closes(self):
        original_open=Path.open
        def open_file(path,*args,**kwargs):
            stream=original_open(path,*args,**kwargs)
            if path.name!='samples.jsonl':return stream
            class FailingStream:
                def __enter__(self):return self
                def write(self,data):
                    stream.write(data[:10])
                    stream.flush()
                    raise OSError('mid-sample write failure')
                def __exit__(self,*args):stream.close()
            return FailingStream()
        with patch.object(Path,'open',open_file):
            result=self.run_case()
        self.assertEqual(result['status'],'FAIL')
        self.assertIn('mid-sample write failure',json.dumps(result['errors']))
        self.adapter.close.assert_called_once()
        self.assertGreater((self.root/'out/samples.jsonl').stat().st_size,0)
        self.assert_saved(result)

    def test_user_interrupt_is_not_injected_at_matching_count(self):
        with patch('autonomy.runner.time.sleep',side_effect=[None,KeyboardInterrupt('user')]):
            result=self.run_case(interrupt_at=1)
        self.assertEqual(result['status'],'INTERRUPTED')

    def test_environment_version_mismatch(self):
        self.adapter.prepare.return_value['server_version']='old'
        self.assertEqual(self.run_case()['status'],'FAIL')
        self.adapter.apply_control.assert_not_called()
        self.adapter.close.assert_called_once()

    def test_query_incomplete_at_close(self):
        self.adapter.close.return_value['collision_query_ok']=False
        self.assertEqual(self.run_case()['status'],'FAIL')

    def test_prepare_mismatch_never_controls(self):
        self.adapter.prepare.return_value['collision_listening'] = False
        self.assertEqual(self.run_case()['status'], 'FAIL')
        self.adapter.apply_control.assert_not_called()
        self.adapter.close.assert_called_once()

    def test_planned_interrupt(self):
        result = self.run_case(interrupt_at=1)
        self.assertEqual(result['status'], 'EXPECTED_INTERRUPT')
        self.adapter.close.assert_called_once()
        self.assert_saved(result)

    def test_user_interrupt(self):
        self.adapter.read_observations.side_effect = KeyboardInterrupt('user')
        self.assertEqual(self.run_case()['status'], 'INTERRUPTED')
        self.adapter.close.assert_called_once()

    def test_interrupt_with_collision_fails(self):
        self.adapter.close.return_value['collisions'] = [EVENT]
        self.assertEqual(self.run_case(interrupt_at=1)['status'], 'FAIL')


class AdapterCloseTests(unittest.TestCase):
    def test_events_queued_during_stop_are_returned(self):
        adapter=CarlaAdapter()
        sensor=Mock(id=3)
        sensor.is_listening=True
        sensor.stop.side_effect=lambda:adapter._events.put(EVENT)
        adapter._sensors=[sensor]
        adapter._world=Mock()
        adapter._world.tick.return_value=2
        adapter._world.get_snapshot.return_value=SimpleNamespace(frame=2,find=lambda _:None)
        adapter._world.get_actors.return_value=[]
        with patch('autonomy.adapters.m1_adapter.time.sleep'):
            result=adapter.close()
        self.assertIn(EVENT,result['collisions'])
        self.assertTrue(result['collision_query_ok'])
        sensor.stop.assert_called_once()
        sensor.destroy.assert_called_once()

    def test_weather_failure_still_restores_settings(self):
        adapter=CarlaAdapter()
        adapter._original_settings=Mock()
        adapter._original_weather=Mock()
        adapter._original_view=Mock()
        adapter._world=Mock()
        adapter._world.set_weather.side_effect=RuntimeError('weather failure')
        result=adapter.close()
        adapter._world.apply_settings.assert_called_once_with(adapter._original_settings)
        adapter._world.get_spectator.return_value.set_transform.assert_called_once()
        self.assertFalse(result['ok'])

    def test_timeout_failure_still_destroys_vehicle(self):
        adapter = CarlaAdapter()
        adapter._client = Mock()
        adapter._client.set_timeout.side_effect = RuntimeError('timeout setup')
        vehicle = Mock(id=1)
        adapter._vehicle = vehicle
        adapter._world = Mock()
        adapter._world.tick.return_value = 2
        adapter._world.get_snapshot.return_value = SimpleNamespace(frame=2, find=lambda _: None)
        adapter._world.get_actors.return_value = []
        with patch('autonomy.adapters.m1_adapter.time.sleep'):
            result = adapter.close()
        vehicle.destroy.assert_called_once()
        self.assertFalse(result['ok'])
