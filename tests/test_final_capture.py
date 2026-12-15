"""No CARLA: completed-image accounting, final drain and strict offline audit."""
import copy
import json
from pathlib import Path
import signal
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from autonomy.adapters.m1_adapter import CarlaAdapter
from autonomy.final_capture import (audit_final_capture, finalize_capture,
                                    reconstruct_historical_ledger, CAPTURE_BUDGET_BYTES)
from test_m1_capture_interrupt import png_bytes

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_m2_closed_loop as cli
from test_m2_readiness import assessment
from test_m1_session import snapshot


class FinalCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name);self.adapter=CarlaAdapter()
        self.inventory=[];self.size=len(png_bytes())

    def queue(self,frame):
        self.adapter._images.put(SimpleNamespace(frame=frame,timestamp=frame*.05,
            save_to_disk=lambda path:Path(path).write_bytes(png_bytes())))

    def save(self):self.adapter.save_images(self.folder,self.inventory)

    def check(self,**kwargs):
        return audit_final_capture(self.folder,self.inventory,self.adapter.capture_ledger_snapshot(),**kwargs)

    def test_a_all_completed_before_termination(self):
        self.queue(1);self.queue(2);self.save()
        result=dict(images=self.inventory,capture_bytes=2*self.size)
        final=finalize_capture(self.adapter,self.folder,result,last_frame=2)
        self.assertEqual(final['final_capture_bytes'],result['capture_bytes'])
        self.assertEqual(final['final_capture_file_count'],2)
        self.assertEqual(final['status'],'PASS')

    def test_b_pending_final_frame_increases_final_only(self):
        self.queue(1);self.save();cycle=self.adapter.capture_ledger_snapshot()
        result=dict(images=self.inventory,capture_bytes=cycle['bytes'])
        self.queue(2);self.save()  # final drain; no new control cycle
        final=finalize_capture(self.adapter,self.folder,result,last_frame=2)
        self.assertEqual(result['capture_bytes'],self.size)
        self.assertEqual(final['final_capture_bytes']-cycle['bytes'],self.size)
        self.assertEqual(final['subsystem_counter_bytes'],final['inventory_bytes'])
        self.assertEqual(final['inventory_bytes'],final['actual_png_bytes'])
        self.assertEqual(final['post_termination_frame_count'],0)
        self.assertTrue(final['termination_frame_included'])
        self.assertEqual(cycle['file_count'],1)  # snapshot did not alias ledger

    def test_c_per_file_byte_mismatch_even_when_totals_equal(self):
        self.queue(1);self.queue(2);self.save()
        ledger=self.adapter.capture_ledger_snapshot()
        ledger['entries'][0]['bytes']+=1;ledger['entries'][1]['bytes']-=1
        with self.assertRaisesRegex(ValueError,'byte mismatch'):
            audit_final_capture(self.folder,self.inventory,ledger)

    def test_d_pending_final_drain_exceeds_budget(self):
        self.queue(1);self.save();cycle_bytes=self.size
        self.queue(2);self.save()
        self.assertLessEqual(cycle_bytes,self.size+1)
        with self.assertRaisesRegex(ValueError,'budget exceeded'):self.check(budget=self.size+1)
        self.assertEqual(CAPTURE_BUDGET_BYTES,209715200)

    def test_budget_boundary_exact_is_allowed(self):
        self.queue(1);self.save()
        self.assertTrue(self.check(budget=self.size)['budget_pass'])

    def test_counter_mismatch_fails(self):
        self.queue(1);self.save();ledger=self.adapter.capture_ledger_snapshot();ledger['bytes']+=1
        with self.assertRaisesRegex(ValueError,'totals inconsistent'):
            audit_final_capture(self.folder,self.inventory,ledger)

    def test_missing_file_fails(self):
        self.queue(1);self.save();(self.folder/'00000001.png').unlink()
        with self.assertRaisesRegex(ValueError,'one-to-one'):self.check()

    def test_duplicate_inventory_fails(self):
        self.queue(1);self.save();self.inventory*=2
        with self.assertRaisesRegex(ValueError,'one-to-one'):self.check()

    def test_corrupt_png_fails(self):
        self.queue(1);self.save();p=self.folder/'00000001.png'
        data=bytearray(p.read_bytes());data[50]^=1;p.write_bytes(data)
        with self.assertRaisesRegex(ValueError,'Invalid or incomplete'):self.check()

    def test_stray_frame_after_termination_fails(self):
        self.queue(1);self.queue(3);self.save()
        with self.assertRaisesRegex(ValueError,'after termination'):self.check(last_frame=2)

    def test_required_final_frame_missing_fails(self):
        self.queue(1);self.save()
        with self.assertRaisesRegex(ValueError,'Termination frame'):self.check(last_frame=2,require_final_frame=True)

    def test_failure_preserves_final_measured_totals(self):
        self.queue(1);self.save();result={'images':self.inventory,'capture_bytes':0}
        with patch('autonomy.final_capture.audit_final_capture',side_effect=ValueError('budget exceeded')):
            with self.assertRaises(ValueError):finalize_capture(self.adapter,self.folder,result)
        self.assertEqual(result['final_capture_bytes'],self.size)
        self.assertEqual(result['final_capture']['status'],'FAIL')
        self.assertEqual(result['capture_bytes'],0)

    def test_reconstruction_does_not_mutate_inventory_or_png(self):
        self.queue(1);self.queue(2);self.save();before=copy.deepcopy(self.inventory)
        files={p.name:p.read_bytes() for p in self.folder.glob('*.png')}
        ledger=reconstruct_historical_ledger(self.folder,self.inventory)
        self.assertEqual(ledger,self.adapter.capture_ledger_snapshot())
        self.assertEqual(self.inventory,before)
        self.assertEqual(files,{p.name:p.read_bytes() for p in self.folder.glob('*.png')})
        self.assertEqual(audit_final_capture(self.folder,before,ledger,last_frame=2)['status'],'PASS')

    def test_interrupt_commits_inventory_and_ledger_together(self):
        previous=signal.getsignal(signal.SIGINT);self.addCleanup(signal.signal,signal.SIGINT,previous)
        def write(path):
            Path(path).write_bytes(png_bytes());signal.raise_signal(signal.SIGINT)
        self.adapter._images.put(SimpleNamespace(frame=1,timestamp=.05,save_to_disk=write))
        with self.assertRaises(KeyboardInterrupt):self.save()
        self.assertEqual(self.check()['final_capture_bytes'],self.size)

    def test_cli_final_drain_precedes_accounting_and_saved_json(self):
        output=self.folder/'trial';observer=SimpleNamespace(events=[])
        baseline=snapshot();baseline['settings']['fixed_delta_seconds']=None
        observer.snapshot=lambda *a,**k:baseline
        adapter=self.adapter;adapter.connect=lambda _:None;adapter.emergency_brake=lambda:None
        order=[]
        adapter.close=lambda:order.append('close') or {'ok':True,'collisions':[]}
        original=adapter.save_images
        def drain(folder,inventory):order.append('drain');original(folder,inventory)
        adapter.save_images=drain
        def drive(_adapter,config,path,*args,**kwargs):
            path.mkdir();(path/'frames').mkdir();(path.parent/'sensors').mkdir()
            (path.parent/'sensors/collector.json').write_text('{}')
            self.queue(1)
            return dict(status='COMPLETED',errors=[],collisions=[],images=[],sample_count=0,
                        capture_bytes=0,evaluation={'pass':True},sensor_finish=True),[]
        real=cli.finalize_capture
        def finalize(*a,**k):order.append('account');return real(*a,**k)
        with patch.object(cli,'assess_entry',return_value=assessment()), \
             patch.object(cli,'drive',side_effect=drive),patch.object(cli,'finalize_capture',side_effect=finalize), \
             patch.object(cli,'check_evidence',return_value={}), \
             patch.object(cli,'localization_metrics',return_value={'invalid_count':0}), \
             patch.object(cli,'check_gates',return_value={'overall':True}):
            top=cli.execute('offline',output,observer=observer,factory=lambda _:adapter)
        self.assertEqual(order,['close','drain','account'])
        self.assertEqual(top['final_capture']['status'],'PASS')
        self.assertEqual(top['final_capture_bytes'],self.size)
        saved=json.loads((output/'run/result.json').read_text())
        self.assertEqual(saved['capture_bytes'],0)
        self.assertEqual(saved['final_capture_bytes'],self.size)
        self.assertEqual(json.loads((output/'result.json').read_text())['final_capture_bytes'],self.size)


if __name__=='__main__':unittest.main()
