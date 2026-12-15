from dataclasses import replace
import unittest
from autonomy.m3_follow import follow_stamp_fresh
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Stamp,Source


class FollowFreshnessTests(unittest.TestCase):
    def test_point_two_and_exact_inclusive_boundary(self):
        s=Stamp(Source.SENSOR,1.,20,True)
        self.assertTrue(follow_stamp_fresh(s,SimulationClock(1.2,24)))
        self.assertTrue(follow_stamp_fresh(s,SimulationClock(1.25,25)))

    def test_recorded_five_tick_boundary(self):
        s=Stamp(Source.SENSOR,16.89560876786709,3226,True)
        c=SimulationClock(17.14560877159238,3231)
        self.assertFalse(s.fresh(c.timestamp_s,.25,c.frame))
        self.assertTrue(follow_stamp_fresh(s,c))
        self.assertAlmostEqual(.2500000037252903,c.timestamp_s-s.timestamp_s,places=15)

    def test_no_meaningful_timestamp_or_six_tick_extension(self):
        s=Stamp(Source.SENSOR,1.,20,True)
        self.assertFalse(follow_stamp_fresh(s,SimulationClock(1.250001,25)))
        self.assertFalse(follow_stamp_fresh(s,SimulationClock(1.30,26)))
        self.assertFalse(follow_stamp_fresh(s,SimulationClock(1.2500000037,26)))

    def test_invalid_future_reset_are_not_rescued(self):
        s=Stamp(Source.SENSOR,1.,20,True)
        self.assertFalse(follow_stamp_fresh(replace(s,valid=False),SimulationClock(1.25,25)))
        self.assertFalse(follow_stamp_fresh(s,SimulationClock(.99,25)))
        self.assertFalse(follow_stamp_fresh(s,SimulationClock(1.25,19)))
        self.assertFalse(follow_stamp_fresh(replace(s,timestamp_s=float('nan')),SimulationClock(1.25,25)))

    def test_recorded_boundary_then_real_stale_uses_safe_latched_path(self):
        from test_m3_follow import FollowTests
        from autonomy.sensor_contract import MeasurementOrigin
        f=FollowTests();f.setUp()
        old=Stamp(Source.DERIVED,16.89560876786709,3226,True)
        c=SimulationClock(17.14560877159238,3231)
        raw=replace(old,source=Source.SENSOR)
        selection=replace(f.selection,observation=replace(f.selection.observation,stamp=old),
            evidence=replace(f.selection.evidence,origins=(MeasurementOrigin('camera',raw),MeasurementOrigin('radar',raw))))
        ego=replace(f.ego,stamp=replace(old,timestamp_s=c.timestamp_s,frame=c.frame))
        _,row=f.control.step(ego,selection,c)
        self.assertEqual('FOLLOW',row['behavior']);self.assertIsNone(row['abort_reason'])
        late=SimulationClock(c.timestamp_s+.05000000074505806,3232)
        ego=replace(ego,stamp=replace(ego.stamp,timestamp_s=late.timestamp_s,frame=late.frame))
        command,row=f.control.step(ego,selection,late)
        self.assertEqual('EMERGENCY_STOP',row['behavior']);self.assertEqual('INVALID',row['observation_status'])
        self.assertEqual((0.,1.,0.),(command.throttle,command.brake,command.steer))
