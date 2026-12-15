"""M2 elapsed stop integration; actual provider, offline adapter, no CARLA."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from autonomy.m2_closed_loop import drive, evaluate_m2, update_gt_stop
from autonomy.validation_semantics import StopDuration
from test_m2_closed_loop import FakeAdapter, CONFIG
from test_m2_readiness import assessment, FROZEN


def sample(t, frame, speed=0):
    return dict(simulation_seconds=t, frame=frame, input_frame=frame-1,
        speed_mps=speed, remaining_m=.25, endpoint_distance_m=.25,
        elapsed_s=t, target_speed_mps=0, cross_track_m=0, lane_margin_m=1)


class ElapsedGTTests(unittest.TestCase):
    def test_twenty_then_twenty_one(self):
        rows=[sample(10+i*.05,i) for i in range(20)]
        self.assertFalse(evaluate_m2(rows)['checks']['endpoint_stop'])
        rows.append(sample(11.,20))
        self.assertTrue(evaluate_m2(rows)['checks']['endpoint_stop'])

    def test_reset_requires_new_full_second(self):
        timer=StopDuration()
        for i in range(20):update_gt_stop(timer,sample(i*.05,i))
        self.assertFalse(update_gt_stop(timer,sample(1.,20,.201)))
        for i in range(21,41):
            self.assertFalse(update_gt_stop(timer,sample(i*.05,i)))
        self.assertTrue(update_gt_stop(timer,sample(2.05,41)))

    def test_irregular_elapsed(self):
        timer=StopDuration()
        for i,t in enumerate([0.,.12,.5,.999]):
            self.assertFalse(update_gt_stop(timer,sample(t,i)))
        self.assertTrue(update_gt_stop(timer,sample(1.03,4)))
        self.assertEqual(timer.samples,5)

    def test_endpoint_excursion_also_resets(self):
        timer=StopDuration();update_gt_stop(timer,sample(0.,0))
        outside=sample(1.,1);outside['endpoint_distance_m']=1.01
        self.assertFalse(update_gt_stop(timer,outside))
        self.assertEqual(timer.samples,0)

    def test_sensor_state_cannot_change_gt_evaluation(self):
        rows=[sample(i*.05,i) for i in range(21)]
        expected=evaluate_m2(rows)
        sensor=StopDuration();sensor.update(500.,100,True);sensor.reset()
        self.assertEqual(evaluate_m2(rows),expected)

    def test_empty_cannot_pass(self):
        result=evaluate_m2([])
        self.assertFalse(result['pass']);self.assertEqual(result['gt_stop']['status'],'FAIL')


class ElapsedDriveTests(unittest.TestCase):
    def run_drive(self,positions,gt_speed=0,gt_time_offset=0):
        adapter=FakeAdapter(positions)
        original=adapter.evaluation_snapshot
        def observe():
            ego,margin,traffic=original()
            return replace(ego,speed_mps=gt_speed,
                stamp=replace(ego.stamp,timestamp_s=ego.stamp.timestamp_s+gt_time_offset)),margin,traffic
        adapter.evaluation_snapshot=observe
        adapter.save_images=Mock()
        with tempfile.TemporaryDirectory() as tmp:
            result,rows=drive(adapter,CONFIG,Path(tmp)/'run',assessment(),FROZEN,sleep=lambda _:None)
        return adapter,result,rows

    def test_twenty_samples_do_not_finish(self):
        _,result,rows=self.run_drive([89.75]*21) # one initialization, twenty READY
        self.assertFalse(result['sensor_finish'])
        self.assertEqual(result['sensor_stop']['consecutive_stop_samples'],20)
        self.assertAlmostEqual(result['sensor_stop']['stop_hold_duration_s'],.95)
        self.assertEqual(result['sensor_stop']['status'],'FAIL')
        self.assertEqual(result['errors'][0]['type'],'StopIteration') # offline input exhausted

    def test_next_valid_sample_finishes_and_capture_stops(self):
        adapter,result,rows=self.run_drive([89.75]*50)
        self.assertEqual(result['status'],'COMPLETED',result['errors'])
        self.assertEqual(len(rows),22)
        self.assertEqual(adapter.save_images.call_count,22)
        self.assertEqual(result['sensor_stop']['consecutive_stop_samples'],21)
        self.assertAlmostEqual(result['sensor_stop']['stop_hold_duration_s'],1.)
        self.assertEqual(result['sensor_stop']['status'],'PASS')
        self.assertEqual(result['gt_stop'],result['evaluation']['gt_stop'])

    def test_sensor_speed_excursion_resets_and_refills(self):
        _,result,rows=self.run_drive([89.75]*21+[89.79]*30)
        self.assertEqual(result['status'],'COMPLETED',result['errors'])
        self.assertEqual(rows[21]['sensor_stop']['consecutive_stop_samples'],0)
        self.assertEqual(rows[22]['sensor_stop']['consecutive_stop_samples'],1)
        self.assertEqual(len(rows),43)
        self.assertAlmostEqual(result['sensor_stop']['stop_hold_duration_s'],1.)

    def test_gt_timer_cannot_terminate_or_delay_sensor(self):
        a,first,rows_a=self.run_drive([89.75]*50)
        b,second,rows_b=self.run_drive([89.75]*50,gt_speed=1.,gt_time_offset=1000.)
        self.assertEqual(first['sensor_stop'],second['sensor_stop'])
        self.assertEqual(a.commands,b.commands)
        self.assertEqual(len(rows_a),len(rows_b))
        self.assertEqual(second['status'],'COMPLETED') # trial evaluation still FAIL
        self.assertFalse(second['evaluation']['checks']['endpoint_stop'])
        self.assertEqual(second['gt_stop']['status'],'FAIL')

    def test_sensor_timestamp_not_gt_timestamp(self):
        _,result,rows=self.run_drive([89.75]*50,gt_time_offset=1000.)
        self.assertAlmostEqual(result['sensor_stop']['stop_start_timestamp_s'],.1)
        self.assertAlmostEqual(result['gt_stop']['stop_start_timestamp_s'],1000.1)
        for row in rows[1:]:
            self.assertEqual(row['sensor_stop']['stop_end_timestamp_s'],
                             row['localization']['ego']['stamp']['timestamp_s'])

    def test_invalid_clears_sensor_hold(self):
        _,result,_=self.run_drive([89.75]*21+[None])
        self.assertEqual(result['status'],'ABORTED')
        self.assertEqual(result['sensor_stop']['consecutive_stop_samples'],0)
        self.assertFalse(result['sensor_finish'])


if __name__=='__main__':unittest.main()
