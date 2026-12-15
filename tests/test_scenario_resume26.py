"""Only the new identity binding; no actual execution or approval generation."""
import unittest
from autonomy.adapters import scenario_runtime as runtime
from test_scenario_resume24 import synthetic_approval

class Resume26Tests(unittest.TestCase):
    def approval(self):
        return dict(synthetic_approval(),approval_id='m4-resume26',
                    run_id='m4sr-20261014-town02-clearnoon-brake-only-26')
    def test_new_identity_selects_same_brake_only_world_contract(self):
        a=self.approval()
        self.assertEqual(a,runtime.validate_approval(a))
        self.assertTrue(runtime.same_world_session(a))
        self.assertEqual(synthetic_approval(),runtime.validate_approval(synthetic_approval()))
    def test_prior_identity_and_scope_budget_changes_rejected(self):
        for k,v in [('run_id',synthetic_approval()['run_id']),('scope','FOLLOW'),
                    ('initial_map_profile','Legacy'),('max_server_starts',2),
                    ('max_driving_attempts',1),('max_positive_throttle_applications',1),
                    ('normal_driving_authorized',True),('saved_rgb_warmup_iterations',1),
                    ('observation_ready',False),('diagnostics_ready',False)]:
            with self.subTest(key=k),self.assertRaises(ValueError):
                runtime.validate_approval(dict(self.approval(),**{k:v}))
    def test_actual_preparation_proof_remains_mandatory(self):
        with self.assertRaisesRegex(ValueError,'SUPERVISOR_PREPARATION_REQUIRED'):
            runtime.validate_preparation('.',None,self.approval(),None)

if __name__=='__main__':unittest.main()
