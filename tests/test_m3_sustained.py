import unittest
from autonomy.m3_single_lead import ObservationWindow
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Stamp,Source
from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
from autonomy.behavior import BehaviorConfig
from autonomy.m3_follow import TIMING

class SustainedScenarioTests(unittest.TestCase):
    def test_follow_duration_resets_and_uses_elapsed_time(self):
        from run_m3_detector_shadow import continuous_follow_duration
        def row(t,state):
            return dict(clock=dict(timestamp_s=t),follow=dict(behavior=state))
        self.assertEqual(5.,continuous_follow_duration([row(1.,'FOLLOW'),row(6.,'FOLLOW')]))
        self.assertAlmostEqual(4.95,continuous_follow_duration([row(1.,'FOLLOW'),row(5.95,'FOLLOW')]))
        self.assertEqual(3.,continuous_follow_duration([row(1.,'FOLLOW'),row(3.,'CRUISE'),row(4.,'FOLLOW'),row(7.,'FOLLOW')]))
    def test_ten_second_window_and_fixed_overlays(self):
        w=ObservationWindow(SimulationClock(1.,20),10.)
        self.assertFalse(w.ended(SimulationClock(10.95,219)))
        self.assertTrue(w.ended(SimulationClock(11.,220)))
        self.assertEqual((22,72,122,172,218),w.overlay_frames)
        self.assertTrue(w.admits(Stamp(Source.SENSOR,10.95,219,True)))
        self.assertFalse(w.admits(Stamp(Source.SENSOR,11.,220,True)))
    def test_old_window_unchanged(self):
        w=ObservationWindow(SimulationClock(1.,20))
        self.assertEqual(8.,w.duration_s);self.assertEqual((22,62,102,142,178),w.overlay_frames)
    def test_scenario_only_no_behavior_changes(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as d:
            a=M3DetectorAdapter(Path(d)/'sensors',Path(d)/'front',association=True,gap_shadow=True,sensor_lead_shadow=True,follow_control=True,initial_gap_m=10.,observation_s=10.)
            self.assertEqual((10.,10.,15),(a.initial_gap_m,a.observation_s,a.lead_kmh))
        c=BehaviorConfig();self.assertEqual((3.,1.5,2.,.25),(c.standstill_gap_m,c.time_headway_s,c.deceleration_mps2,TIMING.max_age_s))
