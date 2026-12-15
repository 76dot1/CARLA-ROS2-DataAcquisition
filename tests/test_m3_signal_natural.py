import importlib.util,json,tempfile,threading,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock,patch
from autonomy.adapters.m3_signal_natural import NaturalSignalAdapter,PLANNED_BYTES,BUDGET
from autonomy.adapters.m3_front_adapter import M3FrontAdapter
from autonomy.adapters.m3_rgb_positive import EmptyRoadRgbAdapter
from autonomy.m3_sensor_bridge import FrontCallbackBridge
from autonomy.m3_raw_writer import RawWriter
from autonomy.sensor_contract import SimulationClock
from test_m3_shadow_ingress import session,evidence,image,Radar
from test_m3_shadow_collector import configs
from test_m1_session import snapshot

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'config/m3_signal_road15_static_target.json'
spec=importlib.util.spec_from_file_location('natural_runner',ROOT/'scripts/run_m3_signal_natural.py')
cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)


class NaturalTests(unittest.TestCase):
    def test_original_capture_paths_and_budget(self):
        for name in ('prepare','_callback','_consumer','close','follow_view'):
            self.assertIs(getattr(NaturalSignalAdapter,name),getattr(M3FrontAdapter,name))
        self.assertIs(NaturalSignalAdapter.complete_front_startup,EmptyRoadRgbAdapter.complete_front_startup)
        self.assertLess(PLANNED_BYTES,BUDGET)

    def test_no_signal_setters_or_signal_lifecycle_import(self):
        text=(ROOT/'src/autonomy/adapters/m3_signal_natural.py').read_text()
        for token in ('.freeze(','.set_state(','.set_red_time(','.set_green_time(','.set_yellow_time(','.reset_group(','.freeze_all_traffic_lights(', 'import SignalShadowAdapter','import SignalRecoveryAdapter'):
            self.assertNotIn(token,text)

    def test_delayed_rgb_joins_original_frame_and_missing_label_stays_unlabeled(self):
        from autonomy.m3_raw import FrontRgbPacket
        from autonomy.types import Stamp,Source
        with tempfile.TemporaryDirectory() as d:
            a=NaturalSignalAdapter(Path(d),{'lamp_world_points':[]})
            a.frames[100]=dict(frame=100,timestamp_s=5.,phase='STARTUP',label='RED',label_scope='bracketed',localization_status='READY',ego=object())
            a.frames[101]=dict(frame=101,timestamp_s=5.05,phase='STARTUP',label='GREEN',label_scope='bracketed',localization_status='READY',ego=object())
            cfg=configs()[0]
            from dataclasses import replace
            packet=FrontRgbPacket(cfg.sensor_id,Stamp(Source.SENSOR,5.,100,True),cfg.reference,4,2,'BGRA8',32,bytes(range(32)))
            # Use bridge-created packet to follow the actual dataclass convention.
            ingress=session(ep=evidence());ingress.publish_tick(SimulationClock(5.,100))
            FrontCallbackBridge(ingress,'rgb',cfg)(image());item=ingress.consume_one();packet=item.packet
            a.pending_rgb.put(packet)
            with patch('autonomy.adapters.m3_signal_natural.sensor_roi',return_value=None):a.drain_observer()
            self.assertEqual('RED',a.rows[0]['label']);self.assertEqual(100,a.rows[0]['frame'])
            self.assertEqual('OUT_OF_BOUNDS',a.rows[0]['roi_status'])
            a.pending_rgb.put(replace(packet,stamp=replace(packet.stamp,frame=200)))
            a.drain_observer();self.assertEqual('UNLABELED',a.rows[1]['label'])
            self.assertEqual('NO_SAME_FRAME_SENSOR_POSE',a.rows[1]['roi_status'])
            a.finish_observer()

    def test_actual_writer_first_image_then_failure_persists_result(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'run'
            def factory(folder,target):
                a=NaturalSignalAdapter(folder,target);a.connect=Mock();a.emergency_brake=Mock();a.register_static_target=Mock(return_value={'mutation_calls':0})
                def prepare(cfg):
                    a.front=session(ep=evidence(windows=((110,111),)));a.writer=RawWriter(a.front_folder/'images')
                    a.front.publish_tick(SimulationClock(5.,100));a.clock=lambda:SimulationClock(5.,100)
                    a.worker=threading.Thread(target=a._consumer);a.worker.start()
                    a._callback('rgb',FrontCallbackBridge(a.front,'rgb',configs()[0]),image())
                    a._callback('radar',FrontCallbackBridge(a.front,'radar',configs()[1]),Radar())
                    if not a.first_saved.wait(2):raise AssertionError(a.worker_error)
                    raise RuntimeError('forced failure after first raw')
                def close():
                    a.cancel.set();a.wake.set();a.worker.join(2);return {'ok':False}
                a.prepare=prepare;a.close=close;return a
            s=snapshot();s['settings']['fixed_delta_seconds']=None
            with patch.object(cli,'NaturalSignalAdapter',side_effect=factory),patch.object(cli,'SessionObserver') as ob:
                ob.return_value.snapshot.return_value=s;r=cli.execute(out,TARGET)
            self.assertEqual('FAIL',r['status']);self.assertEqual(bytes(range(32)),(out/'first-image/00000100.bgra').read_bytes())
            self.assertEqual('FAIL',json.loads((out/'result.json').read_text())['status'])
            self.assertEqual('UNLABELED',json.loads((out/'signal-frames.jsonl').read_text())['label'])

if __name__=='__main__':unittest.main()
