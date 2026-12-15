"""Signal-only mitigation: no CARLA server, sensor callbacks or real sleeps."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from autonomy.adapters.m3_signal_adapter import SignalShadowAdapter
from autonomy.adapters.m1_adapter import CarlaAdapter


class NoFollowTests(unittest.TestCase):
    def test_all_settling_stationary_moving_ticks_skip_dynamic_view(self):
        with tempfile.TemporaryDirectory() as d:
            a=SignalShadowAdapter(Path(d));world=Mock();a._world=world
            count=20+180+80
            world.tick.side_effect=range(100,100+count)
            world.get_snapshot.side_effect=[SimpleNamespace(frame=f,timestamp=SimpleNamespace(delta_seconds=.05,elapsed_seconds=f*.05)) for f in range(100,100+count)]
            a.pacer=Mock();a.pacer.request.side_effect=lambda fn:(fn(),{})
            with patch.object(CarlaAdapter,'follow_view',side_effect=AssertionError('dynamic follow forbidden')),patch('time.sleep') as sleep:
                for _ in range(count):a.tick()
                sleep.assert_not_called()
            self.assertEqual(world.tick.call_count,count)
            self.assertEqual(world.get_snapshot.call_count,count)
            self.assertEqual(len(world.mock_calls),count*2)
            self.assertEqual(len(a.follow_events),count)
            self.assertTrue(all(x['operation']=='FOLLOW_VIEW_SKIPPED' for x in a.follow_events))
            self.assertEqual(a.follow_events[-1]['frame'],379)
            self.assertEqual(len(a.tick_timings),count)

    def test_sensor_advance_uses_same_tick_and_measurement_clock(self):
        with tempfile.TemporaryDirectory() as d:
            a=SignalShadowAdapter(Path(d));a._world=Mock();a.tap=Mock()
            a._world.tick.return_value=42
            a._world.get_snapshot.return_value=SimpleNamespace(frame=42,timestamp=SimpleNamespace(delta_seconds=.05,elapsed_seconds=2.1))
            a.pacer=Mock();a.pacer.request.side_effect=lambda fn:(fn(),{})
            a.tap.collect.return_value=('gnss','imu',{})
            clock,*_=a.advance_sensors()
            self.assertEqual((clock.frame,clock.timestamp_s),(42,2.1))
            self.assertEqual(len(a.follow_events),1)
            a._world.get_spectator.assert_not_called()

    def test_close_still_delegates_to_original_restoration(self):
        with tempfile.TemporaryDirectory() as d:
            a=SignalShadowAdapter(Path(d))
            with patch.object(CarlaAdapter,'close',return_value={'ok':True,'view_restored':True}) as close:
                result=a.close()
            close.assert_called_once()
            self.assertTrue(result['view_restored'])
            self.assertEqual(result['signal_restore_errors'],[])

if __name__=='__main__':unittest.main()
