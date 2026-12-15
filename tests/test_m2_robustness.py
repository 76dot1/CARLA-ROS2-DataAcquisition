"""Synthetic profiles, holdout isolation, offline faults and strict gate evaluation."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from autonomy.shadow_profiles import attributes,specification
from autonomy.shadow_robustness import errors,check_gates
from m2_b2_offline_checks import fault_injections
import run_m2_shadow


class RobustnessTests(unittest.TestCase):
    def test_n0_remains_zero_and_every_frame(self):
        for kind in ('gnss','imu'):
            attrs=attributes('N0',kind,42)
            self.assertEqual(attrs['sensor_tick'],'0.0')
            self.assertTrue(all(float(v)==0 for k,v in attrs.items() if k.startswith('noise_') and k!='noise_seed'))

    def test_noise_units_and_no_fake_compass_parameter(self):
        spec=specification('N1',42)
        self.assertAlmostEqual(spec['local_axis_std_approx_m'],.00222549926,places=9)
        self.assertEqual(float(spec['raw']['gnss']['noise_alt_stddev']),.02)
        self.assertFalse(any('compass' in k for k in spec['raw']['imu']))

    def test_profiles_return_independent_attributes(self):
        a=attributes('N1','gnss',42);a['noise_lat_stddev']='999'
        self.assertEqual(float(attributes('N1','gnss',42)['noise_lat_stddev']),2e-8)

    def test_bad_seed_rejected(self):
        for seed in (-1,True,2**31,'42'):
            with self.assertRaises(ValueError):attributes('N1','imu',seed)

    def test_wrong_profile_rejected(self):
        with self.assertRaises(ValueError):attributes('realistic','imu',42)

    def test_error_p95_uses_absolute_values_and_retains_bias(self):
        result=errors([-2.,-1.,0.,1.,2.])
        self.assertEqual(result['bias'],0);self.assertEqual(result['max_abs'],2)
        self.assertEqual(result['p95'],2)

    def test_all_fault_cases_block_and_reinitialize(self):
        report=fault_injections()
        self.assertEqual(report['status'],'PASS',report)
        self.assertEqual(len(report['cases']),10)

    def test_holdout_without_freeze_never_connects(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(run_m2_shadow,'SessionObserver') as observer:
            output=Path(temp)/'out'
            with self.assertRaisesRegex(ValueError,'previously frozen'):
                run_m2_shadow.execute('fake',output,'shadow',dataset='holdout',seed=1042)
            observer.assert_not_called();self.assertFalse(output.exists())

    def test_calibration_seed_cannot_be_holdout(self):
        with tempfile.TemporaryDirectory() as temp,patch.object(run_m2_shadow,'SessionObserver') as observer:
            freeze=Path(temp)/'freeze.json';freeze.write_text(json.dumps(dict(status='FROZEN',calibration_seeds=[42],holdout_seeds=[1042])))
            with self.assertRaisesRegex(ValueError,'independently'):
                run_m2_shadow.execute('fake',Path(temp)/'out','shadow',dataset='holdout',seed=42,gate_freeze=freeze)
            observer.assert_not_called()

    def test_unfrozen_gate_rejected(self):
        with self.assertRaises(ValueError):check_gates({},dict(status='DRAFT'))

    def test_empty_metrics_cannot_pass(self):
        m=dict(speed={'2D':dict(all=None)},horizontal_position=None,heading_abs_rad=None,state_age_s=None)
        self.assertFalse(check_gates(m,dict(status='FROZEN',entry={},speed_estimator='2D'))['overall'])

    def test_gates_keep_contract_and_performance_independent(self):
        freeze=dict(status='FROZEN',speed_estimator='2D',entry=dict(
            position=dict(rmse=.02,p95=.04,max=.08),
            speed=dict(mae=.15,abs_bias=.1,p95=.3,max_abs=.8,stop_p95=.25),
            heading=dict(mean=.005,p95=.01,max=.02),timing=dict(age_max_s=.05),
            availability=dict(initialization_max_s=.2,ready_ratio_min=.99,initial_invalid_max_s=.1)))
        m=dict(horizontal_position=dict(rmse=.001,p95=.002,max=.003),
            heading_abs_rad=dict(mean=.001,p95=.002,max=.003),
            speed={'2D':dict(all=dict(mae=.1,bias=.05,p95=.2,max_abs=.4),
                phases={'stationary':dict(estimate={'p95':.1})})},
            state_age_s=dict(min=0,max=0),state_frame_difference_max=0,raw_counts={'missing':0},unconsumed=0,
            initialization_s=.05,ready_ratio=.99,longest_invalid_s=.05,steady_longest_invalid_s=0,
            collector_contract='PASS',states={'INITIALIZING':1,'READY':99},cleanup_ok=True,restoration_ok=True,capture_status='COMPLETED')
        self.assertTrue(check_gates(m,freeze)['overall'])
        for field,value in (('collector_contract','FAIL'),('unconsumed',1),('steady_longest_invalid_s',.05),('cleanup_ok',False)):
            changed=copy.deepcopy(m);changed[field]=value
            self.assertFalse(check_gates(changed,freeze)['overall'],field)
        for field,value in (('mae',.151),('bias',-.101),('p95',.301),('max_abs',.801)):
            changed=copy.deepcopy(m);changed['speed']['2D']['all'][field]=value
            self.assertFalse(check_gates(changed,freeze)['checks']['speed'],field)


if __name__=='__main__':unittest.main()
