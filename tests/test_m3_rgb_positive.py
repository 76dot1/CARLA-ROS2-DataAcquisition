import importlib.util,json,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from autonomy.adapters.m3_rgb_positive import EmptyRoadRgbAdapter
from autonomy.adapters.m3_front_adapter import M3FrontAdapter
from autonomy.m3_sensor_bridge import FrontCallbackBridge
from autonomy.m3_raw_writer import RawWriter
from autonomy.sensor_contract import SimulationClock
from test_m3_shadow_ingress import session,evidence,image,Radar
from test_m3_shadow_collector import configs
from test_m1_session import snapshot

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('positive_runner',ROOT/'scripts/run_m3_rgb_positive.py')
cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)


class PositiveControlTests(unittest.TestCase):
    def test_first_image_then_runtime_exception_persists_real_raw_and_fail(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'run';made=[]
            def factory(folder):
                a=EmptyRoadRgbAdapter(folder);made.append(a)
                a.connect=Mock();a.emergency_brake=Mock()
                def prepare(cfg):
                    a.front=session(ep=evidence(windows=((110,111),)))
                    a.writer=RawWriter(a.front_folder/'images')
                    a.front.publish_tick(SimulationClock(5.,100))
                    a.clock=lambda:SimulationClock(5.,100)
                    a.worker=threading.Thread(target=a._consumer);a.worker.start()
                    # Actual B2B bridge -> ingress -> consumer -> first RawWriter.
                    a._callback('rgb',FrontCallbackBridge(a.front,'rgb',configs()[0]),image())
                    a._callback('radar',FrontCallbackBridge(a.front,'radar',configs()[1]),Radar())
                    if not a.first_saved.wait(2):raise AssertionError(a.worker_error)
                    self.assertEqual([],a.writer.ledger) # Selected offsets not reached.
                    raise RuntimeError('forced next tick timeout after first image')
                a.prepare=prepare
                def close():
                    a.cancel.set();a.wake.set();a.worker.join(2)
                    self.assertFalse(a.worker.is_alive())
                    return {'ok':False,'errors':['simulated server timeout']}
                a.close=close
                return a
            s=snapshot();s['settings']['fixed_delta_seconds']=None
            with patch.object(cli,'EmptyRoadRgbAdapter',side_effect=factory),patch.object(cli,'SessionObserver') as ob:
                ob.return_value.snapshot.return_value=s
                result=cli.execute(out,ROOT/'config/m1_route.json')
            self.assertEqual('FAIL',result['status'])
            self.assertIn('forced next tick timeout',result['errors'][0])
            saved=json.loads((out/'result.json').read_text())
            self.assertEqual('FAIL',saved['status']);self.assertTrue(saved['first_image_integrity']['passed'])
            self.assertEqual(bytes(range(32)),(out/'first-image/00000100.bgra').read_bytes())
            self.assertTrue((out/'first-image/first-preview.png').exists())
            receipt=json.loads((out/'first-image/first-receipt.json').read_text())
            self.assertEqual((100,5.),(receipt['image']['frame'],receipt['source_stamp']['timestamp_s']))
            self.assertEqual(1,made[0].callback_counts['rgb'])

    def test_startup_exactly_30_without_image_wait_or_extra_sleep(self):
        with tempfile.TemporaryDirectory() as d:
            a=EmptyRoadRgbAdapter(Path(d));a.stationary_step=Mock()
            with patch('autonomy.adapters.m3_front_adapter.time.sleep') as sleep:
                a.complete_front_startup()
            self.assertEqual(30,a.stationary_step.call_count);sleep.assert_not_called()
            self.assertEqual(30,a.startup_completed);self.assertEqual('STATIONARY_OBSERVATION',a.phase)

    def test_reuses_original_prepare_callback_consumer_and_view(self):
        self.assertIs(EmptyRoadRgbAdapter.prepare,M3FrontAdapter.prepare)
        self.assertIs(EmptyRoadRgbAdapter._callback,M3FrontAdapter._callback)
        self.assertIs(EmptyRoadRgbAdapter._consumer,M3FrontAdapter._consumer)
        self.assertIs(EmptyRoadRgbAdapter.follow_view,M3FrontAdapter.follow_view)

    def test_duplicate_run_directory_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError):cli.execute(d,ROOT/'config/m1_route.json')

if __name__=='__main__':unittest.main()
