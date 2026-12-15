"""Hand-computable synthetic metric cases; no CARLA or vehicle model."""
import copy,math,unittest
from autonomy.m3_pi_metrics import evaluate_rows,window_metrics,compare_runs
from pi_straight_support import load,metric_rows,metric_result

class MetricTests(unittest.TestCase):
    def setUp(self):self.c=load('config/m3_pi_straight_criteria.json')

    def test_zoh_weights_peak_reach_error_and_no_final_tail(self):
        rows=metric_rows([0.,22.,20.,19.,100.])
        m=window_metrics(rows,0,4,rows[4]['time'],self.c)
        self.assertAlmostEqual(m['duration_s'],.2)
        self.assertAlmostEqual(m['overspeed_zoh_s']['gt'],.05)
        self.assertEqual(m['peak_kmh']['gt'],22.) # Closure value 100 excluded.
        self.assertAlmostEqual(m['reach_s']['gt'],.05)
        self.assertAlmostEqual(m['error_including_acceleration']['gt']['mae_kmh'],(20+2+0+1)/4)
        self.assertAlmostEqual(m['error_including_acceleration']['gt']['rmse_kmh'],math.sqrt((400+4+0+1)/4))
        self.assertAlmostEqual(m['tracking_after_gt_reach']['gt']['mae_kmh'],1.)

    def test_fixed_time_clips_last_real_interval(self):
        rows=metric_rows([20.,22.,0.])
        m=window_metrics(rows,0,2,rows[0]['time']+.075,self.c)
        self.assertAlmostEqual(m['overspeed_zoh_s']['gt'],.025)
        self.assertAlmostEqual(m['duration_s'],.075)

    def test_overspeed_episodes_are_not_sample_counts(self):
        rows=metric_rows([21.,21.,20.,22.,20.])
        m=window_metrics(rows,0,4,rows[4]['time'],self.c)
        self.assertEqual(len(m['overspeed_intervals']['gt']),2)
        self.assertAlmostEqual(m['overspeed_zoh_s']['gt'],.15)

    def test_unnecessary_and_normal_overspeed_brake_separated(self):
        rows=metric_rows([19.,21.,19.8,20.],brakes=[.1,.2,.005,0.])
        m=window_metrics(rows,0,3,rows[3]['time'],self.c)
        self.assertEqual(len(m['unnecessary_brake']),1)
        self.assertEqual(len(m['overspeed_correction_brake']),1)
        self.assertEqual(len(m['other_brake']),1)

    def test_meaningful_switches_ignore_tiny_but_report_strict(self):
        rows=metric_rows([20.]*7,brakes=[0.,.005,0.,.02,0.,.02,0.])
        m=window_metrics(rows,0,6,rows[6]['time'],self.c)
        self.assertEqual(m['strict_switches']['count'],5)
        self.assertEqual(m['meaningful_switches']['count'],3)

    def test_missing_duplicate_reversed_time_rejected_no_drop(self):
        rows=metric_rows([0.]+[20.]*301)
        for mutation in ('gap','duplicate','reverse','nan','invalid_source','apply'):
            x=copy.deepcopy(rows)
            if mutation=='gap':del x[20]
            elif mutation=='duplicate':x.insert(20,copy.deepcopy(x[20]))
            elif mutation=='reverse':x[20]['time']=0.
            elif mutation=='nan':x[20]['sensor_ego']['speed_mps']=float('nan')
            elif mutation=='invalid_source':x[20]['sensor_ego']['stamp']['source']='ground_truth'
            elif mutation=='apply':x[20]['returned']=False
            a=evaluate_rows(x,metric_result(),self.c)
            self.assertEqual(a['conditions'],'INVALID_OR_INCOMPLETE',mutation)
            self.assertEqual(a['performance'],'NOT_EVALUATED',mutation)

    def test_valid_nonreach_is_performance_fail_and_tracking_undefined(self):
        a=evaluate_rows(metric_rows([0.]+[19.]*301),metric_result(),self.c)
        self.assertEqual(a['conditions'],'VALID',a['validity_reasons'])
        self.assertEqual(a['performance'],'FAIL')
        self.assertIsNone(a['windows']['temporal']['tracking_after_gt_reach']['gt']['mae_kmh'])

    def test_slow_trial_cannot_hide_nonreach_as_incomplete_distance(self):
        rows=metric_rows([0.]+[1.]*301,distance_per_tick=.01)
        r=metric_result();r['rows_complete']=False;r['normal_endpoint']=False;r['errors']=['SIMULATION_TIMEOUT']
        a=evaluate_rows(rows,r,self.c)
        self.assertEqual(a['performance'],'FAIL')
        self.assertIn('GT_TARGET_NOT_REACHED_IN_VALID_15S',a['observed_performance_failures'])

    def test_baseline_overshoot_does_not_invalidate_reference(self):
        a=evaluate_rows(metric_rows([0.]+[22.]*301),metric_result('baseline'),self.c)
        self.assertEqual(a['conditions'],'VALID')
        self.assertEqual(a['performance'],'BASELINE_REFERENCE_NO_CANDIDATE_LIMIT_GATE')
        self.assertFalse(a['absolute_checks']['temporal_peak'])

    def test_settling_needs_observed_duration_and_late_is_fixed(self):
        for n,expected in ((20,'NOT_CONFIRMED'),(21,'OBSERVED')):
            rows=metric_rows([20.]*n)
            m=window_metrics(rows,0,n-1,rows[-1]['time'],self.c)
            self.assertEqual(m['settling_status'],expected)
        a=evaluate_rows(metric_rows([0.]+[20.]*301),metric_result(),self.c)
        self.assertAlmostEqual(a['windows']['temporal']['fixed_late_error']['gt']['duration_s'],5.)

    def test_interference_is_not_deleted_or_shifted(self):
        rows=metric_rows([0.]+[20.]*301);rows[5]['target']['speed_mps']=0.;rows[5]['mode']='SAFETY_STOP'
        a=evaluate_rows(rows,metric_result(),self.c)
        self.assertEqual(a['performance'],'NOT_EVALUATED')
        self.assertEqual(a['origin']['frame'],200)
        self.assertEqual(a['windows']['spatial']['interference'][0]['frame'],205)

    def test_spatial_crossing_closed_on_next_sample_not_interpolated(self):
        a=evaluate_rows(metric_rows([0.]+[20.]*301),metric_result(),self.c)
        self.assertEqual(a['windows']['spatial']['end_frame'],401) # 201 * .2 = 40.2.
        self.assertAlmostEqual(a['windows']['spatial']['duration_s'],10.05)

    def test_empty_and_incomplete_no_pass(self):
        for rows in ([],metric_rows([0.,20.,20.])):
            a=evaluate_rows(rows,metric_result(),self.c)
            self.assertEqual(a['conditions'],'INVALID_OR_INCOMPLETE');self.assertEqual(a['performance'],'NOT_EVALUATED')

    def test_pair_requires_new_inputs_and_actual_initialization_evidence(self):
        a=evaluate_rows(metric_rows([0.]+[20.]*301),metric_result('baseline'),self.c)
        b=evaluate_rows(metric_rows([0.]+[20.]*301),metric_result(),self.c)
        r=compare_runs(a,b,metric_result('baseline'),metric_result(),self.c)
        self.assertEqual(r['status'],'NOT_COMPARABLE');self.assertIn('INITIAL_STATE_MISSING',r['reasons'])

if __name__=='__main__':unittest.main()
