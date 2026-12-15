"""Offline selection only; fixtures are not execution approvals or receipts."""
import ast
import copy
import inspect
import unittest
from autonomy.adapters import scenario_runtime as runtime


def synthetic_approval():
    # In-memory test data only. Never written to a runtime approval location.
    return dict(approval_id='m4-resume23',
        run_id='m4sr-20261014-town02-clearnoon-brake-only-23',
        scenario='m4_town02_stationary_lead',host='172.29.80.1',port=2000,
        execution_authorized=True,criteria_confirmed=True,diagnostics_ready=True,
        observation_ready=True,scope='BRAKE_ONLY',initial_map_profile='M4Town02',
        dt_s=.05,observation_s=18,requested_speed_kmh=10.,lead_ready_timeout_s=2.,
        max_server_starts=1,max_driving_attempts=0,max_positive_throttle_applications=0,
        normal_driving_authorized=False,saved_rgb_warmup_iterations=0,
        criteria=dict(approved=True,initial_gap_min_m=9.5,initial_gap_max_m=10.5,
            approach_m=1.,minimum_safe_gap_m=2.,final_gap_min_m=2.5,final_gap_max_m=4.5))


class Resume24Tests(unittest.TestCase):
    def test_exact_prepared_selection_and_prior_modes(self):
        a=synthetic_approval()
        self.assertEqual(a,runtime.validate_approval(a))
        self.assertTrue(runtime.same_world_session(a))
        for n in (10,11,12,14,16,19):
            self.assertTrue(runtime.same_world_session({'approval_id':f'm4-resume{n}'}))
        self.assertFalse(runtime.same_world_session({'approval_id':'m4-resume06'}))

    def test_no_follow_legacy_map_old_run_or_extra_budget(self):
        a=synthetic_approval()
        changes=[('scope','FOLLOW'),('initial_map_profile','Legacy'),
            ('run_id','m4sr-20261013-town02-brake-only-16'),('max_server_starts',2),
            ('max_driving_attempts',1),('max_positive_throttle_applications',1),
            ('normal_driving_authorized',True),('saved_rgb_warmup_iterations',10),
            ('max_server_starts',True),('max_driving_attempts',False),
            ('saved_rgb_warmup_iterations','0'),('normal_driving_authorized',0)]
        for key,value in changes:
            with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                runtime.validate_approval(dict(a,**{key:value}))
        for key in ('max_server_starts','max_driving_attempts','max_positive_throttle_applications',
                    'normal_driving_authorized','saved_rgb_warmup_iterations','initial_map_profile'):
            b=copy.deepcopy(a);del b[key]
            with self.subTest(missing=key),self.assertRaises(ValueError):runtime.validate_approval(b)

    def test_no_authority_from_prepared_selection(self):
        for key in ('execution_authorized','criteria_confirmed','diagnostics_ready','observation_ready'):
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,'APPROVAL_REQUIRED'):
                runtime.validate_approval(dict(synthetic_approval(),**{key:False}))
        with self.assertRaisesRegex(ValueError,'SUPERVISOR_PREPARATION_REQUIRED'):
            runtime.validate_preparation('.',None,synthetic_approval(),None)

    def test_existing_runtime_branches_keep_weather_and_no_warmup(self):
        # Structural dispatch check, supplemented by existing functional WeatherGate tests.
        source=inspect.getsource(runtime.execute);tree=ast.parse(source)
        branches=[n for n in ast.walk(tree) if isinstance(n,ast.If)
                  and isinstance(n.test,ast.Name) and n.test.id=='same_world_diagnostic']
        bodies=['\n'.join(ast.unparse(n) for n in branch.body) for branch in branches]
        self.assertTrue(any('SameWorldClient' in b for b in bodies))
        self.assertTrue(any('warmup-policy.json' in b and 'NOT_RUN' in b for b in bodies))
        self.assertIn('WeatherGate(',source)
        self.assertIn('brake_only=self.brake_only',inspect.getsource(runtime.runner_type))


if __name__=='__main__':unittest.main()
