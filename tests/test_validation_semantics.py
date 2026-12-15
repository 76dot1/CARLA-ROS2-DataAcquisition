"""Explicit numeric tolerance and elapsed stop semantics; no CARLA."""
import math
import unittest
from autonomy.validation_semantics import compare_records, StopDuration


class NumericComparisonTests(unittest.TestCase):
    def test_machine_precision(self):
        self.assertEqual(compare_records({'mae':.3944927991925401},
            {'mae':.3944927991925398}, numeric_paths={('mae',)}), [])

    def test_meaningful_difference(self):
        self.assertTrue(compare_records({'mae':.3944927991925401},
            {'mae':.394493}, numeric_paths={('mae',)}))

    def test_absolute_and_relative_tolerance(self):
        self.assertEqual(compare_records({'v':0.}, {'v':5e-16}, numeric_paths={('v',)}), [])
        self.assertTrue(compare_records({'v':0.}, {'v':2e-15}, numeric_paths={('v',)}))
        self.assertEqual(compare_records({'v':100.}, {'v':100.+5e-13}, numeric_paths={('v',)}), [])
        self.assertTrue(compare_records({'v':100.}, {'v':100.+2e-12}, numeric_paths={('v',)}))

    def test_unlisted_float_exact(self):
        self.assertTrue(compare_records({'timestamp':1.}, {'timestamp':math.nextafter(1.,2.)}))

    def test_projection_tolerance_is_separate_and_small(self):
        x=.5261841879563128;y=.5261841879562844
        self.assertTrue(compare_records([x],[y],numeric_paths={(0,)}))
        self.assertEqual(compare_records([x],[y],numeric_paths={(0,)},abs_tol=1e-13), [])
        self.assertTrue(compare_records([x],[x+1e-8],numeric_paths={(0,)},abs_tol=1e-13))

    def test_discrete_fields_exact(self):
        before={'frame':35133,'status':'FAIL','failure_kind':'NOT_ESTABLISHED','ok':False}
        for key,value in [('frame',35134),('status','PASS'),('failure_kind',None),('ok',True)]:
            with self.subTest(key=key):
                self.assertTrue(compare_records(before,{**before,key:value}))

    def test_numeric_types_not_coerced(self):
        self.assertTrue(compare_records({'frame':1},{'frame':1.}))
        self.assertTrue(compare_records({'ok':True},{'ok':1}))

    def test_sequence_shape_order_values(self):
        self.assertEqual(compare_records(('a',2,True),['a',2,True]), [])
        for altered in [['a',2], [2,'a',True], ['b',2,True]]:
            self.assertTrue(compare_records(('a',2,True),altered))

    def test_keys_not_dropped(self):
        self.assertTrue(compare_records({'status':'FAIL','errors':[]},{'status':'FAIL'}))

    def test_nonfinite_never_passes(self):
        for v in [math.nan, math.inf, -math.inf]:
            self.assertTrue(compare_records({'v':v},{'v':v},numeric_paths={('v',)}))


class StopDurationTests(unittest.TestCase):
    def test_twenty_samples_is_nineteen_intervals(self):
        timer=StopDuration()
        for i in range(20):self.assertFalse(timer.update(i*.05,i,True))
        self.assertAlmostEqual(timer.duration_s,.95)
        self.assertTrue(timer.summary()['sample_count_20_pass'])
        self.assertFalse(timer.summary()['elapsed_time_pass'])

    def test_one_second_boundary(self):
        timer=StopDuration();timer.update(0.,0,True)
        self.assertFalse(timer.update(1.-1e-12,1,True))
        # One representable step below 1 s is rounding, not a 0.05 s allowance.
        self.assertTrue(timer.update(math.nextafter(1.,0.),2,True))
        self.assertLess(timer.time_tolerance_s(),1e-14)

    def test_twenty_one_fixed_step_samples(self):
        timer=StopDuration()
        for i in range(21):passed=timer.update(10.+i*.05,i,True)
        self.assertTrue(passed);self.assertEqual(timer.samples,21)
        self.assertEqual(timer.duration_s,1.)

    def test_speed_excursion_resets(self):
        timer=StopDuration()
        for i in range(20):timer.update(i*.05,i,0.1<=.2)
        self.assertFalse(timer.update(1.,20,0.201<=.2))
        self.assertFalse(timer.update(1.05,21,0.1<=.2))
        self.assertEqual(timer.samples,1);self.assertEqual(timer.duration_s,0.)

    def test_irregular_timestamp_uses_elapsed_not_count(self):
        timer=StopDuration()
        for i,t in enumerate([0.,.12,.39,.82,.999]):self.assertFalse(timer.update(t,i,True))
        self.assertTrue(timer.update(1.03,5,True));self.assertEqual(timer.samples,6)

    def test_missing_frame_restarts_hold(self):
        timer=StopDuration();timer.update(0.,0,True);timer.update(.5,1,True)
        self.assertFalse(timer.update(1.1,3,True))
        self.assertEqual(timer.duration_s,0.);self.assertEqual(timer.samples,1)

    def test_duplicate_or_backward_rejected(self):
        for t,f in [(0.,1),(-.1,1),(.1,0)]:
            timer=StopDuration();timer.update(0.,0,True)
            with self.assertRaises(ValueError):timer.update(t,f,True)
            self.assertFalse(timer.summary()['elapsed_time_pass'])

    def test_invalid_measurement_resets(self):
        for t,f,ok in [(math.nan,1,True),(math.inf,1,True),(.5,1.,True),(.5,1,None)]:
            timer=StopDuration();timer.update(0.,0,True)
            with self.assertRaises(ValueError):timer.update(t,f,ok)
            self.assertEqual(timer.samples,0)

    def test_not_initialized_not_success(self):
        self.assertFalse(StopDuration().summary()['elapsed_time_pass'])

    def test_bad_required_duration(self):
        for v in [0,-1,math.nan,math.inf,True]:
            with self.assertRaises(ValueError):StopDuration(v)


if __name__=='__main__':unittest.main()
