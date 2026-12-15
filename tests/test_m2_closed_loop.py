"""C1 offline wiring and failure/ownership checks. No CARLA import/connection."""
from dataclasses import asdict
import inspect
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock, patch

from autonomy.adapters.m2_control_adapter import ControlTap, M2ControlAdapter
from autonomy.m2_closed_loop import drive, sensor_progress, localization_metrics
from autonomy.route import Route
from autonomy.sensor_contract import SimulationClock
from autonomy.types import EgoState, Point, Source, Stamp
from test_m2_readiness import provider, assessment, FROZEN
from test_m2_localization import measurements
from test_m2_shadow import measurement


class FakeAdapter:
    def __init__(self, positions, gt_shift=0):
        self.positions=iter(positions);self.frame=0;self.provider=provider()
        self.commands=[];self.gt_shift=gt_shift;self.tap=NS(rows=io.StringIO())
        self.gt_calls=0
    def prepare(self,*args):
        return dict(wheelbase_m=2.8,max_steer_rad=.7,map='Town02',client_version='0.9.16',
                    server_version='0.9.16',collision_listening=True)
    def clock(self):return SimulationClock(self.frame*.05,self.frame)
    def advance_sensors(self):
        self.frame+=1;self.x=next(self.positions)
        g,i=measurements(self.frame,self.frame*.05,Point(self.x or 0,0))
        if self.x is None:g=None
        return self.clock(),g,i,dict(gnss=None,imu=None,collector_violation=False)
    def apply_control(self,c):self.commands.append(c)
    def evaluation_snapshot(self):
        self.gt_calls+=1
        assert len(self.commands)==self.gt_calls # GT not queried before current command
        truth=EgoState(Point((self.x or 0)+self.gt_shift,0),0,0,Stamp(Source.GROUND_TRUTH,self.frame*.05,self.frame,True))
        return truth,1,dict(other_vehicles=[],walkers=[],relevant_signal=False)
    def save_images(self,*args):pass
    def events(self):return []
    def emergency_brake(self):pass


CONFIG=dict(route=[dict(x_m=0,y_m=0,z_m=0),dict(x_m=90,y_m=0,z_m=0)])


class ControlWiringTests(unittest.TestCase):
    def run_fake(self,positions,gt_shift=0):
        adapter=FakeAdapter(positions,gt_shift)
        with tempfile.TemporaryDirectory() as tmp:
            result,rows=drive(adapter,CONFIG,Path(tmp)/'run',assessment(),FROZEN,sleep=lambda _:None)
            cycles=[json.loads(s) for s in (Path(tmp)/'run/control-cycles.jsonl').read_text().splitlines()]
        return adapter,result,rows,cycles

    def test_initializing_brake_then_sensor_control_then_first_missing_abort(self):
        a,r,rows,cycles=self.run_fake([0,0,.01,None])
        self.assertEqual(r['status'],'ABORTED')
        self.assertEqual([c['localization']['status'] for c in cycles],['INITIALIZING','READY','READY','ABORT'])
        self.assertEqual((a.commands[0].throttle,a.commands[0].brake),(0,1))
        self.assertGreater(a.commands[1].throttle,0)
        self.assertEqual((a.commands[-1].steer,a.commands[-1].throttle,a.commands[-1].brake),(0,0,1))
        self.assertIsNone(cycles[-1]['control']['input_ego'])
        self.assertEqual(cycles[1]['control']['input_stamp_source'],'derived')
        self.assertEqual(cycles[1]['control']['input_origin'],'SENSOR')

    def test_different_gt_does_not_change_applied_commands(self):
        a,*_=self.run_fake([0,0,.01,None])
        b,*_=self.run_fake([0,0,.01,None],.2)
        self.assertEqual(a.commands,b.commands)

    def test_gt_out_of_bounds_only_aborts_never_passes(self):
        _,r,_,_=self.run_fake([0,0],200)
        self.assertEqual(r['status'],'ABORTED')
        self.assertTrue(r['supervisor_intervention'])
        self.assertFalse(r['sensor_finish'])

    def test_sensor_stop_is_independent_from_gt_stop(self):
        route=Route([Point(0,0),Point(90,0)])
        near=EgoState(Point(89.75,0),0,0,Stamp(Source.DERIVED,.1,2,True))
        far=EgoState(Point(10,0),0,0,near.stamp)
        self.assertTrue(sensor_progress(near,route)['stopped'])
        self.assertFalse(sensor_progress(far,route)['stopped'])
        self.assertNotIn('truth',inspect.signature(sensor_progress).parameters)

    def test_gt_cannot_make_completion_a_pass(self):
        # Sensor reaches endpoint; GT is 0.5m behind, still within supervisor range.
        _,r,_,_=self.run_fake([89.75]*23,-.5)
        self.assertEqual(r['status'],'COMPLETED')
        self.assertTrue(r['sensor_finish'])
        self.assertFalse(r['evaluation']['pass']) # no cruise, never a complete trial PASS

    def test_provider_error_partial_logs_and_brake(self):
        with patch('autonomy.localization.SensorEgoProvider.update',side_effect=ValueError('fault')):
            a,r,_,cycles=self.run_fake([0])
        self.assertEqual(r['status'],'ABORTED')
        self.assertEqual(a.commands[0].brake,1)
        self.assertEqual(len(cycles),1)

    def test_inherited_gt_control_read_is_forbidden(self):
        with self.assertRaises(RuntimeError):M2ControlAdapter(Path('unused')).read_ego()


class ControlCaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.tap=ControlTap(Path(self.tmp.name)/'sensors',provider(),wait_s=.001)
        self.addCleanup(self.tap.close)
    def feed(self,f):
        for k in ('gnss','imu'):self.tap.push(k,k,measurement(k,f))
    def collect(self,f):return self.tap.collect(SimulationClock(f*.05,f),0)
    def test_collect_preserves_raw_source_without_updating_provider(self):
        self.feed(1)
        with patch.object(self.tap.provider,'update',side_effect=AssertionError('must not update')):
            g,i,r=self.collect(1)
        self.assertIs(g.stamp.source,Source.SENSOR);self.assertEqual(i.stamp.frame,1)
        self.assertFalse(r['collector_violation'])
    def test_duplicate_pair_cannot_be_hidden(self):
        self.feed(1);self.tap.push('gnss','gnss',measurement('gnss',1))
        self.assertTrue(self.collect(1)[2]['collector_violation'])
    def test_future_pair_cannot_be_used_or_hidden(self):
        self.feed(2);g,i,r=self.collect(1)
        self.assertIsNone(g);self.assertIsNone(i);self.assertTrue(r['collector_violation'])
    def test_missing_pair_not_fabricated(self):
        self.tap.push('gnss','gnss',measurement('gnss',1))
        g,i,r=self.collect(1)
        self.assertIsNotNone(g);self.assertIsNone(i);self.assertTrue(r['collector_violation'])
    def test_out_of_order_callback_blocks_next_cycle(self):
        self.feed(2);self.collect(2);self.feed(1);self.feed(3)
        self.assertTrue(self.collect(3)[2]['collector_violation'])
    def test_close_keeps_ownership_report_on_tap_failure(self):
        adapter=M2ControlAdapter(Path(self.tmp.name)/'unused');adapter.tap=Mock()
        with patch('autonomy.adapters.m1_adapter.CarlaAdapter.close',return_value={'ok':True}) as close:
            self.assertTrue(adapter.close()['ok'])
        close.assert_called_once();adapter.tap.close.assert_called_once()


class SessionFailureTests(unittest.TestCase):
    def test_prepare_failure_still_cleans_and_checks_restoration_once(self):
        import sys
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
        import run_m2_closed_loop as cli
        from test_m1_session import snapshot
        observer=Mock(events=[])
        before=snapshot();before['settings']['fixed_delta_seconds']=None
        observer.snapshot.side_effect=[before,before]
        adapter=Mock();adapter.prepare.side_effect=RuntimeError('prepare failed')
        adapter.close.return_value={'ok':True,'collisions':[]}
        with tempfile.TemporaryDirectory() as tmp, patch.object(cli,'assess_entry',return_value=assessment()):
            r=cli.execute('offline',Path(tmp)/'trial',observer=observer,factory=lambda _:adapter)
        self.assertEqual(r['status'],'FAIL')
        adapter.close.assert_called_once()
        self.assertTrue(r.get('restoration',{}).get('ok'))


if __name__=='__main__':unittest.main()
