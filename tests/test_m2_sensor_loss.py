"""C6 harness offline checks; no CARLA connection."""
import copy
from dataclasses import asdict, replace
import inspect
import json
from pathlib import Path
import sys
import tempfile
import unittest

from autonomy.adapters.m2_fault_adapter import GnssPacketDrop, FAULT_CYCLE
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Point
from test_m2_localization import measurements
from test_m2_closed_loop import FakeAdapter, CONFIG
from test_m2_readiness import assessment, FROZEN

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_m2_sensor_loss as trial


class FaultFake(FakeAdapter):
    def __init__(self, shift=0, never_stop=False, bad_readback=False):
        super().__init__([n*.1 for n in range(250)],shift)
        self.injection=GnssPacketDrop()
        self.never_stop=never_stop;self.bad_readback=bad_readback

    def advance_sensors(self):
        clock,g,i,raw=super().advance_sensors()
        g,i,raw=self.injection.deliver(clock,g,i,raw)
        return clock,g,i,raw

    def evaluation_snapshot(self):
        gt,margin,traffic=super().evaluation_snapshot()
        return replace(gt,speed_mps=2. if self.frame<=FAULT_CYCLE or self.never_stop else .1),margin,traffic

    def applied_control_snapshot(self):
        return dict(steer=0.,throttle=.5 if self.bad_readback else 0.,brake=1.)


class PacketTests(unittest.TestCase):
    def test_single_drop_is_fixed_and_raw_measurement_preserved(self):
        drop=GnssPacketDrop();events=[]
        for n in range(1,104):
            clock=SimulationClock(n*.05,n);g,i=measurements(n,n*.05,Point(n*.1,0))
            raw=dict(collector_violation=False,gnss=asdict(g),imu=asdict(i))
            delivered,imu,data=drop.deliver(clock,g,i,raw)
            if n==101:
                self.assertIsNone(delivered);self.assertIs(imu,i)
                self.assertEqual(data['gnss'],raw['gnss'])
                events.append(data['fault_injection'])
            else:self.assertIs(delivered,g)
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['dropped_measurement']['stamp']['frame'],101)
        self.assertEqual(events[0]['imu_frame'],101)

    def test_natural_missing_is_not_relabelled_as_injected(self):
        drop=GnssPacketDrop();drop.cycles=100
        with self.assertRaises(ValueError):drop.deliver(SimulationClock(5.05,101),None,None,{'collector_violation':True})
        self.assertIsNone(drop.event)


class TrialTests(unittest.TestCase):
    def run_fake(self,**kw):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        folder=Path(temp.name)/'run';adapter=FaultFake(**kw)
        run,rows=trial.drive_fault(adapter,CONFIG,folder,assessment(),FROZEN,sleep=lambda _:None)
        stop=[json.loads(s) for s in (folder/'safety-stop.jsonl').read_text().splitlines()]
        return adapter,run,rows[:FAULT_CYCLE],stop

    def envelope(self,run):
        capture=dict(status='PASS',final_capture_bytes=10,final_capture_file_count=1)
        run.update(capture_counter_origin='LIVE_COMPLETED_IMAGE_COMMITS',final_capture=capture,
                   final_capture_bytes=10,final_capture_file_count=1)
        top=dict(status='ABORTED',entry={'passed':True},errors=[],drive_attempts=1,
            cleanup=dict(ok=True,actors_absent=True,collision_query_ok=True),
            restoration={'ok':True},evidence={'status':'PASS'},final_capture=capture,
            final_capture_bytes=10,final_capture_file_count=1)
        after=dict(map='Town02',settings=dict(synchronous_mode=False,fixed_delta_seconds=None,no_rendering_mode=False),
                   actors={'vehicle.*':[],'walker.*':[],'sensor.*':[]})
        return top,after

    def test_same_cycle_abort_no_stale_and_fixed_braking_until_physical_stop(self):
        a,r,rows,stop=self.run_fake()
        self.assertEqual(r['status'],'ABORTED')
        self.assertEqual(rows[-1]['readiness']['events'],('INVALID','ABORT'))
        self.assertEqual(rows[-1]['readiness']['reason'],'MISSING_MEASUREMENT')
        self.assertEqual(sum(x['localization']['status']=='READY' for x in rows),99)
        self.assertTrue(all(x['control']['input_ego'] is None for x in [rows[-1]]+stop))
        self.assertTrue(all(trial.safe(asdict(c)) for c in a.commands[100:]))
        self.assertEqual(r['safety_stop']['status'],'PASS')
        self.assertGreaterEqual(r['safety_stop']['gt_stop']['duration_s'],1.)

    def test_no_provider_update_after_abort(self):
        a,r,rows,stop=self.run_fake()
        self.assertEqual(a.provider._clock.frame,101)
        self.assertGreater(stop[-1]['simulation_frame'],101)
        self.assertEqual(a.provider._previous,None)

    def test_changed_gt_position_does_not_change_control(self):
        a,*_=self.run_fake();b,*_=self.run_fake(shift=.2)
        self.assertEqual(a.commands,b.commands)

    def test_stop_timeout_preserves_abort_and_failed_observations(self):
        a,r,rows,stop=self.run_fake(never_stop=True)
        self.assertEqual(len(stop),100)
        self.assertEqual(r['status'],'ABORTED')
        self.assertEqual(r['safety_stop']['status'],'FAIL')
        self.assertEqual(r['errors'][-1]['type'],'TimeoutError')

    def test_applied_command_mismatch_fails(self):
        a,r,rows,stop=self.run_fake(bad_readback=True)
        self.assertEqual(r['safety_stop']['status'],'FAIL')
        self.assertIn('Applied safe command mismatch',r['errors'][-1]['message'])

    def test_expected_abort_can_pass_without_normal_route_completion(self):
        a,r,rows,stop=self.run_fake();top,after=self.envelope(r)
        self.assertFalse(r['sensor_finish'])
        self.assertFalse(r['evaluation']['pass'])
        result=trial.assess_trial(top,r,rows,stop,after)
        self.assertEqual(result['failed_checks'],[])
        self.assertEqual(result['test_verdict'],'PASS')

    def test_fault_and_lifecycle_failures_cannot_pass(self):
        _,r,rows,stop=self.run_fake();top,after=self.envelope(r)
        for key in ('cleanup','restoration','evidence'):
            altered=copy.deepcopy(top);altered[key]={}
            with self.subTest(key=key):self.assertEqual(trial.assess_trial(altered,r,rows,stop,after)['test_verdict'],'FAIL')
        missing=copy.deepcopy(r);missing['fault_injection']=None
        self.assertEqual(trial.assess_trial(top,missing,rows,stop,after)['test_verdict'],'FAIL')

    def test_gt_fallback_or_stale_ego_rejected(self):
        _,r,rows,stop=self.run_fake();top,after=self.envelope(r)
        altered=copy.deepcopy(stop);altered[0]['control']['input_ego']={'cached':True}
        self.assertFalse(trial.assess_trial(top,r,rows,altered,after)['checks']['no_stale_or_gt_fallback'])

    def test_final_counter_mismatch_rejected(self):
        _,r,rows,stop=self.run_fake();top,after=self.envelope(r)
        top['final_capture_bytes']=11
        self.assertFalse(trial.assess_trial(top,r,rows,stop,after)['checks']['live_final_capture'])

    def test_probe_has_no_normal_control_or_estimator_call_in_braking_tail(self):
        source=inspect.getsource(trial.drive_fault).split('timer = StopDuration')[1]
        self.assertNotIn('provider.update(',source)
        self.assertNotIn('control.step(',source)


if __name__=='__main__':unittest.main()
