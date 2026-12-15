from dataclasses import replace
import unittest
from autonomy.m3_stopped_lead import lead_request,lead_travel_m,STOP_S
from autonomy.m3_follow import SensorFollowControl
from autonomy.controller import Controller
from autonomy.route import Route
from autonomy.types import Point


class StoppedLeadTests(unittest.TestCase):
    def setUp(self):
        from test_m3_follow import FollowTests
        self.fixture=FollowTests();self.fixture.setUp()

    def output(self,gap,lead_speed):
        f=self.fixture
        selection=replace(f.selection,observation=replace(f.selection.observation,
            gap_m=gap,relative_speed_mps=lead_speed-f.ego.speed_mps))
        return SensorFollowControl(Route([Point(0,0),Point(90,0)]),Controller()).step(f.ego,selection,f.clock)

    def test_stationary_lead_progressively_reduces_target_and_zero_at_allowance(self):
        targets=[self.output(g,0)[1]['target']['speed_mps'] for g in (8,5,3.2,3)]
        self.assertEqual(sorted(targets,reverse=True),targets)
        self.assertAlmostEqual(.2/1.5,targets[-2]);self.assertEqual(0,targets[-1])
        command,row=self.output(3,0)
        self.assertEqual('FOLLOW',row['behavior']);self.assertEqual((0.,1.),(command.throttle,command.brake))

    def test_slow_and_stationary_targets_no_larger_than_moving_lead(self):
        # At long range the existing braking constraint can become dominant.
        moving=self.output(11,4)[1]['target']['speed_mps']
        slow=self.output(11,.1)[1]['target']['speed_mps']
        stationary=self.output(11,0)[1]['target']['speed_mps']
        self.assertLessEqual(stationary,slow);self.assertLessEqual(slow,moving)
        self.assertEqual('FOLLOW',self.output(5,0)[1]['behavior'])

    def test_fixed_gentle_profile_zero_hold_no_restart(self):
        self.assertEqual(15/3.6,lead_request(7))
        self.assertAlmostEqual(15/3.6-1,lead_request(8))
        self.assertEqual(0,lead_request(STOP_S));self.assertEqual(0,lead_request(18))
        samples=[lead_request(n*.05) for n in range(361)]
        self.assertLessEqual(max(a-b for a,b in zip(samples,samples[1:])),.050000001)
        self.assertAlmostEqual(37.8472222222,lead_travel_m())

    def test_stale_failure_and_gt_boundary_reuse_existing_checks(self):
        # The same sensor-control path must keep its pre-existing fail-closed contract.
        for name in ('test_stale_safe_latched_never_absence','test_failure_safe','test_gt_inputs_rejected'):
            self.fixture.setUp();getattr(self.fixture,name)()

    def test_window_and_bounded_diagnostic_capacity(self):
        from autonomy.m3_single_lead import ObservationWindow
        from autonomy.sensor_contract import SimulationClock
        from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
        from pathlib import Path
        from tempfile import TemporaryDirectory
        w=ObservationWindow(SimulationClock(1.,20),18.)
        self.assertFalse(w.ended(SimulationClock(18.95,379)))
        self.assertTrue(w.ended(SimulationClock(19.,380)))
        with TemporaryDirectory() as d:
            a=M3DetectorAdapter(Path(d)/'sensors',Path(d)/'front',stopped_lead=True)
            self.assertEqual(256,a.record_capacity)
