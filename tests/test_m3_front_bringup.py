"""B2B fake-only tests: actual imports/API are never invoked here."""
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import threading
import time
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch
import zlib

from autonomy.adapters.m3_front_adapter import M3FrontAdapter,front_specs,MountBlocked
from autonomy.adapters.m2_control_adapter import M2ControlAdapter
from autonomy.m3_raw_writer import RawWriter,selected_windows,png_from_bgra,RAW_BYTES
from autonomy.m3_sensor_bridge import FrontCallbackBridge
from autonomy.sensor_contract import SimulationClock
from test_m3_shadow_collector import rgb,configs
from test_m3_shadow_ingress import session,evidence,image,Radar
from test_m1_session import snapshot

ROOT=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location('m3bringup',ROOT/'scripts/run_m3_front_shadow.py')
cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)


class RawEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def test_frozen_windows_budget(self):
        windows=selected_windows(100)
        self.assertEqual(((110,111),(160,179)),windows)
        self.assertEqual(22,sum(b-a+1 for a,b in windows))
        self.assertEqual(81100800,22*RAW_BYTES)
        self.assertLess(22*RAW_BYTES+24*1024**2,200*1024**2)

    def test_actual_raw_write_receipt_inventory_audit(self):
        w=RawWriter(self.root/'raw');r=w(rgb())
        self.assertEqual(32,r.bytes_written)
        a=w.audit(100)
        self.assertTrue(a['passed']);self.assertEqual(32,a['live_final_bytes'])

    def test_corrupted_file_fails_audit(self):
        w=RawWriter(self.root/'raw');w(rgb())
        (w.folder/'00000100.bgra').write_bytes(bytes(32))
        self.assertFalse(w.audit(100)['passed'])

    def test_inventory_value_mismatch_fails(self):
        w=RawWriter(self.root/'raw');w(rgb())
        p=w.folder/'inventory.jsonl';v=json.loads(p.read_text());v['bytes']=31;p.write_text(json.dumps(v))
        self.assertFalse(w.audit(100)['passed'])

    def test_stray_file_fails(self):
        w=RawWriter(self.root/'raw');w(rgb());(w.folder/'stray.bgra').write_bytes(b'x')
        self.assertFalse(w.audit(100)['passed'])

    def test_after_final_fails(self):
        w=RawWriter(self.root/'raw');w(rgb(101));self.assertFalse(w.audit(100)['passed'])

    def test_budget_checked_before_write(self):
        w=RawWriter(self.root/'raw',budget_bytes=31)
        with self.assertRaises(ValueError):w(rgb())
        self.assertEqual([],list(w.folder.iterdir()))

    def test_duplicate_refuses_overwrite(self):
        w=RawWriter(self.root/'raw');w(rgb())
        with self.assertRaises(FileExistsError):w(rgb())
        self.assertEqual(1,len(w.ledger))

    def test_png_pixel_channels_roundtrip(self):
        png=png_from_bgra(bytes([1,2,3,255,4,5,6,255]),2,1)
        offset=8;compressed=b''
        while offset<len(png):
            n=struct.unpack('!I',png[offset:offset+4])[0];kind=png[offset+4:offset+8];data=png[offset+8:offset+8+n]
            if kind==b'IDAT':compressed+=data
            offset+=n+12
        self.assertEqual(b'\x00\x03\x02\x01\x06\x05\x04',zlib.decompress(compressed))

    def test_png_size_rejected(self):
        with self.assertRaises(ValueError):png_from_bgra(b'bad',1280,720)


class FrontConnectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def adapter(self):
        return M3FrontAdapter(self.root/'sensors',self.root/'front')

    def test_geometry_uses_all_local_corners(self):
        corners=[(x,y,z) for x in (-2.3,2.7) for y in (-1.,1.) for z in (.1,1.8)]
        s=front_specs(corners)
        self.assertAlmostEqual(2.8,s['radar'][0][0]);self.assertEqual((1.5,0.,2.),s['rgb'][0])

    def test_occluded_roof_rejected(self):
        with self.assertRaises(MountBlocked):front_specs([(2.,1.,2.)]*8)

    def test_invalid_geometry_rejected(self):
        for corners in ([],[(float('nan'),1.,1.)]*8):
            with self.assertRaises(MountBlocked):front_specs(corners)

    def test_configs_same_as_approved_candidates(self):
        s=front_specs([(2.,1.,1.8)]*8)
        self.assertEqual('0',s['rgb'][1]['sensor_tick']);self.assertEqual('1500',s['radar'][1]['points_per_second'])

    def test_startup_phase_not_armed(self):
        a=self.adapter();self.assertEqual('FRONT_NOT_ARMED',a.phase);self.assertIsNone(a.front)

    def test_original_control_methods_reused(self):
        self.assertIs(M3FrontAdapter.advance_sensors,M2ControlAdapter.advance_sensors)
        self.assertIs(M3FrontAdapter.apply_control,M2ControlAdapter.apply_control)
        self.assertIs(M3FrontAdapter.evaluation_snapshot,M2ControlAdapter.evaluation_snapshot)

    def test_live_worker_fake_measurements_shutdown_order(self):
        a=self.adapter();a.front=session(ep=evidence(windows=((100,100),)))
        a.writer=RawWriter(a.front_folder/'images');a.front.publish_tick(SimulationClock(5.,100))
        a.worker=threading.Thread(target=a._consumer);a.worker.start()
        a._callback('rgb',FrontCallbackBridge(a.front,'rgb',configs()[0]),image())
        a._callback('radar',FrontCallbackBridge(a.front,'radar',configs()[1]),Radar())
        a.front.request_stop(SimulationClock(5.,100));a.front.mark_sensor_stop_requested();a.front.seal();a.front.wait_quiescent()
        a.finishing.set();a.wake.set();a.worker.join(3.)
        self.assertFalse(a.worker.is_alive());self.assertIsNone(a.worker_error)
        self.assertEqual(1,a.front_final['collector']['paired_frames'])
        self.assertTrue(a.writer.audit(100)['passed'])
        lines=[json.loads(x) for x in (a.front_folder/'packets.jsonl').read_text().splitlines()]
        self.assertEqual(['rgb','radar'],[r['kind'] for r in lines])
        self.assertEqual(-2.,lines[1]['detections'][0]['velocity_mps'])

    def test_worker_propagates_failure_and_cancels(self):
        a=self.adapter();a.front=session();a.worker_error='injected failure'
        a.worker=threading.Thread(target=a._consumer);a.worker.start();a.worker.join(3.)
        self.assertTrue(a.done.is_set());self.assertIn('injected failure',a.worker_error)

    def test_partial_prepare_cleanup_without_front(self):
        a=self.adapter()
        with patch.object(M2ControlAdapter,'close',return_value={'ok':True}):
            r=a.close()
        self.assertFalse(r['ok']);self.assertTrue((a.front_folder/'shutdown.json').exists())

    def test_unexpected_sync_baseline_rejected(self):
        s=snapshot();s['settings'].update(synchronous_mode=True,fixed_delta_seconds=.05)
        with self.assertRaises(ValueError):cli.baseline(s)

    def test_fixed_delta_not_automatically_repaired(self):
        s=snapshot();s['settings']['fixed_delta_seconds']=.05
        with self.assertRaises(ValueError):cli.baseline(s)

    def test_normal_baseline(self):
        s=snapshot();s['settings']['fixed_delta_seconds']=None;cli.baseline(s)

    def test_preflight_failure_persists_without_drive(self):
        obs=Mock(events=[]);obs.snapshot.side_effect=ValueError('baseline blocked')
        with patch.object(cli,'SessionObserver',return_value=obs),patch.object(cli,'drive') as driver:
            r=cli.execute('no-network.invalid',self.root/'run')
        self.assertEqual('BLOCKED',r['status']);driver.assert_not_called()
        self.assertEqual('BLOCKED',json.loads((self.root/'run/result.json').read_text())['status'])


if __name__=='__main__':unittest.main()
