"""C1 termination/evidence repair: multi-segment route and interrupted persistence."""
import copy
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from autonomy.m2_closed_loop import drive, gt_sample, sensor_progress, CaptureBudgetExceeded
from autonomy.route import Route
from autonomy.types import Point, EgoState, Stamp, Source
from test_m2_closed_loop import FakeAdapter, CONFIG
from test_m2_readiness import assessment, FROZEN
from test_m1_session import snapshot
from test_m1_capture_interrupt import png_bytes

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_m2_closed_loop as cli


class RecoveryGeometryTests(unittest.TestCase):
    def test_multisegment_sensor_finish_and_separate_gt_hint(self):
        config=dict(route=[dict(x_m=x,y_m=0,z_m=0) for x in range(0,91,2)])
        traces=[]
        for shift in (0,-.25):
            adapter=FakeAdapter([0,0]+list(range(1,90))+[89.75]*22,gt_shift=shift)
            with tempfile.TemporaryDirectory() as tmp:
                result,rows=drive(adapter,config,Path(tmp)/'run',assessment(),FROZEN,sleep=lambda _:None)
                samples=[json.loads(l) for l in (Path(tmp)/'run/samples.jsonl').read_text().splitlines()]
            self.assertEqual(result['status'],'COMPLETED',result['errors'])
            self.assertTrue(result['sensor_finish']);self.assertEqual(result['sensor_stop_ticks'],21)
            self.assertEqual(result['sensor_stop']['status'],'PASS')
            self.assertAlmostEqual(result['sensor_stop']['stop_hold_duration_s'],1.)
            self.assertGreater(rows[-1]['control']['route']['progress_m'],89)
            finish=rows[-1]['control']['route']
            # Measured coordinates can straddle the .25 m deceleration boundary.
            # Termination requires a stopped ego, not an exactly-zero target.
            expected_cap=math.sqrt(3*max(0,finish['remaining_m']-.25))
            self.assertEqual(finish['target']['speed_mps'],min(20/3.6,expected_cap))
            self.assertTrue(finish['stopped'])
            self.assertAlmostEqual(finish['remaining_m'],.25,places=7)
            self.assertAlmostEqual(samples[-1]['progress_m'],89.75+shift,places=5)
            self.assertGreater(samples[-1]['segment'],40)
            traces.append(adapter.commands)
        self.assertEqual(traces[0],traces[1])

    def test_independent_projection_states_can_diverge_without_mutation(self):
        route=Route([Point(x,0) for x in range(0,91,2)])
        sensor=EgoState(Point(80,0),0,0,Stamp(Source.DERIVED,.1,2,True))
        gt=EgoState(Point(10,0),0,0,Stamp(Source.GROUND_TRUTH,.1,2,True))
        sensor_before=sensor_progress(sensor,route,39)
        sample=gt_sample(gt,route,1,.1,1,0,4)
        self.assertAlmostEqual(sample['progress_m'],10)
        self.assertEqual(sensor_progress(sensor,route,39),sensor_before)
        self.assertAlmostEqual(sensor_before['progress_m'],80)

    def test_budget_failure_returns_failure_brakes_and_keeps_partial_log(self):
        adapter=FakeAdapter([0,0]);adapter.emergency_brake=Mock()
        with tempfile.TemporaryDirectory() as tmp, patch('autonomy.m2_closed_loop.check_capture_budget',side_effect=CaptureBudgetExceeded('over budget')):
            r,rows=drive(adapter,CONFIG,Path(tmp)/'run',assessment(),FROZEN,sleep=lambda _:None)
            self.assertTrue((Path(tmp)/'run/control-cycles.jsonl').exists())
        self.assertEqual(r['status'],'FAIL');self.assertEqual(r['evidence_budget'],'FAIL')
        self.assertEqual(r['errors'][0]['stage'],'capture_evidence')
        adapter.emergency_brake.assert_called_once()


class RecoveryPersistenceTests(unittest.TestCase):
    def session(self,phase,exc):
        observer=Mock(events=[]);before=snapshot();before['settings']['fixed_delta_seconds']=None
        observer.snapshot.side_effect=[before,before]
        adapter=Mock();adapter.close.return_value={'ok':True,'collisions':[]}
        image=dict(file='00000001.png',frame=1,simulation_seconds=.05)
        size=len(png_bytes())
        adapter.capture_ledger_snapshot.return_value=dict(bytes=size,file_count=1,entries=[dict(image,bytes=size)])
        value=dict(status='COMPLETED',sensor_finish=True,errors=[],collisions=[],images=[image],sample_count=1,
                   evaluation={'pass':True})
        def fake_drive(adapter,config,output,*args,**kwargs):
            self.assertEqual(kwargs,{'offset':0})
            output.mkdir();(output.parent/'sensors').mkdir()
            (output/'frames').mkdir();(output/'frames'/image['file']).write_bytes(png_bytes())
            (output.parent/'sensors/collector.json').write_text('{}')
            return copy.deepcopy(value),[]
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli,'assess_entry',return_value=assessment()), \
             patch.object(cli,'drive',side_effect=fake_drive) as run, \
             patch.object(cli,'check_evidence',return_value={}) as evidence, \
             patch.object(cli,'localization_metrics',return_value={'invalid_count':0}), \
             patch.object(cli,'check_gates',return_value={'overall':True}) as metrics:
            if phase=='evidence':evidence.side_effect=exc
            elif phase=='metrics':metrics.side_effect=exc
            elif phase=='restore':observer.snapshot.side_effect=[before,exc]
            out=Path(tmp)/'trial';r=cli.execute('offline',out,observer=observer,factory=lambda _:adapter)
            saved=json.loads((out/'result.json').read_text())
            # JSON arrays round-trip as lists; retain every ordered value/field.
            self.assertEqual(saved,json.loads(json.dumps(r,allow_nan=False)))
            self.assertEqual(r['status'],'FAIL')
            self.assertTrue(any(e['type']==type(exc).__name__ for e in r['errors']))
            self.assertEqual(observer.snapshot.call_count,2)
            adapter.close.assert_called_once();run.assert_called_once()
            if phase!='restore':self.assertTrue(r['restoration']['ok'])

    def test_evidence_interrupt_keeps_top_result(self):self.session('evidence',KeyboardInterrupt('offline'))
    def test_evidence_budget_error_stays_fail(self):self.session('evidence',ValueError('Capture budget exceeded'))
    def test_metrics_interrupt_keeps_top_result(self):self.session('metrics',KeyboardInterrupt('offline'))
    def test_restoration_interrupt_keeps_top_result(self):self.session('restore',KeyboardInterrupt('offline'))

    def test_atomic_top_save_interruption_keeps_failure_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            original=cli.write_json;calls=[]
            def once(path,value):
                calls.append(path)
                if len(calls)==1:raise KeyboardInterrupt('write interrupted')
                original(path,value)
            record={'status':'FIRST_RUN_PASS','errors':[]}
            with patch.object(cli,'write_json',side_effect=once):cli.persist_top_result(Path(tmp),record)
            saved=json.loads((Path(tmp)/'result.json').read_text())
            self.assertEqual(saved['status'],'FAIL');self.assertEqual(len(calls),2)


if __name__=='__main__':unittest.main()
