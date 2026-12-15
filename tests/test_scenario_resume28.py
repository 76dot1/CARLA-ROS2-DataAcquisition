"""Fresh FOLLOW dispatch only; no simulator, inference or OS preparation."""
import copy
import inspect
import unittest
from autonomy.adapters import scenario_runtime as runtime
from test_scenario_resume24 import synthetic_approval

def approval():
    a=synthetic_approval()
    a.pop('max_positive_throttle_applications')
    a.update(approval_id='m4-resume28',run_id='m4sr-20261014-town02-clearnoon-follow-28',
        scope='FOLLOW',max_driving_attempts=1,normal_driving_authorized=True,
        same_world_required=True,weather_gate_required=True,max_map_loads=0,max_map_reloads=0,
        max_automatic_retries=0,tick_owner='SCENARIO_RUNNER')
    return a

class Resume28Tests(unittest.TestCase):
    def test_exact_fresh_follow_same_world(self):
        a=approval();self.assertEqual(a,runtime.validate_approval(a))
        self.assertTrue(runtime.same_world_session(a))

    def test_no_unregistered_missing_or_old_id_for_new_run(self):
        for identity in [None,'unknown',*runtime.REGISTERED_APPROVALS[:-1]]:
            with self.subTest(identity=identity),self.assertRaises(ValueError):
                runtime.validate_approval(dict(approval(),approval_id=identity))

    def test_fixed_scope_and_no_fallback(self):
        changes={'run_id':'m4sr-other','scope':'BRAKE_ONLY','initial_map_profile':'Legacy',
            'saved_rgb_warmup_iterations':10,'max_server_starts':2,'max_driving_attempts':2,
            'max_automatic_retries':1,'weather_gate_required':False,'same_world_required':False,
            'max_map_loads':1,'max_map_reloads':1,'tick_owner':'OTHER',
            'requested_speed_kmh':20.,'normal_driving_authorized':False,'observation_s':20}
        for key,value in changes.items():
            with self.subTest(key=key),self.assertRaises(ValueError):
                runtime.validate_approval(dict(approval(),**{key:value}))
        for key in changes:
            a=approval();a.pop(key)
            with self.subTest(missing=key),self.assertRaises(ValueError):runtime.validate_approval(a)

    def test_authorization_and_physical_thresholds_not_weakened(self):
        for key in ('execution_authorized','criteria_confirmed','diagnostics_ready','observation_ready'):
            with self.assertRaises(ValueError):runtime.validate_approval(dict(approval(),**{key:False}))
        a=copy.deepcopy(approval());a['criteria']['minimum_safe_gap_m']=1.
        with self.assertRaises(ValueError):runtime.validate_approval(a)

    def test_required_weather_binding_before_run_and_no_warmup(self):
        source=inspect.getsource(runtime.execute)
        self.assertLess(source.index('runner.weather_gate=WeatherGate'),source.index('runner.run()'))
        self.assertIn('if not same_world_diagnostic:',source)
        self.assertTrue(runtime.same_world_session(approval()))
        self.assertIn('SameWorldClient',source)
        self.assertIn('follow_window=approval.get(\'scope\')!=\'BRAKE_ONLY\'',source)

if __name__=='__main__':unittest.main()
