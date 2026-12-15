"""Only the fresh FOLLOW dispatch and unchanged safety branch selection."""
import copy,json,tempfile,unittest,inspect
from pathlib import Path
from autonomy.adapters import scenario_runtime as runtime
ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'results/analysis/2026-10-12-m4-system-integration/resume-19'
class Resume19Tests(unittest.TestCase):
    def approval(self):
        a=json.loads((HERE/'approval-pending-diagnostics.json').read_text());a['diagnostics_ready']=True
        return a
    def test_approved_follow_uses_same_world_without_changing_old_selection(self):
        a=self.approval();self.assertEqual(a,runtime.validate_approval(a));self.assertTrue(runtime.same_world_session(a))
        for n in (10,11,12,14,16):self.assertTrue(runtime.same_world_session({'approval_id':f'm4-resume{n}'}))
        self.assertFalse(runtime.same_world_session({'approval_id':'m4-resume06'}))
    def test_reject_scope_map_budget_warmup_old_run_or_changed_criteria(self):
        a=self.approval()
        for k,v in [('scope','BRAKE_ONLY'),('run_id','m4sr-20261013-town02-follow-17'),
                ('initial_map_profile','Legacy'),('max_server_starts',2),('max_driving_attempts',2),
                ('normal_driving_authorized',False),('saved_rgb_warmup_iterations',10),('requested_speed_kmh',20),
                ('diagnostics_ready',False),('observation_ready',False)]:
            with self.subTest(key=k),self.assertRaises(ValueError):runtime.validate_approval(dict(a,**{k:v}))
        b=copy.deepcopy(a);b['criteria']['minimum_safe_gap_m']=1.
        with self.assertRaises(ValueError):runtime.validate_approval(b)
    def test_run_local_xosc_preserves_original_three_gates_and_selects_follow_owner(self):
        import xml.etree.ElementTree as ET
        original=ROOT/'config/scenarios/m4_town02_stationary_lead.xosc';before=original.read_bytes()
        with tempfile.TemporaryDirectory() as d:
            p=runtime.prepare_xosc(ROOT,Path(d),self.approval()['run_id'],follow_window=True)
            t=ET.parse(p)
            self.assertEqual(3,len(t.findall('.//ParameterCondition[@parameterRef="projectExternalTerminationHold"]')))
            self.assertFalse(t.findall('.//SimulationTimeCondition[@value="18"]'))
        self.assertEqual(before,original.read_bytes())
    def test_runtime_selection_wires_no_warmup_map_guard_and_normal_boundary(self):
        # Inspect only dispatch structure; physical behavior is covered by unchanged resume18 tests.
        import ast
        tree=ast.parse(inspect.getsource(runtime.execute))
        selectors=[n for n in ast.walk(tree) if isinstance(n,ast.If) and isinstance(n.test,ast.Name)
                   and n.test.id=='same_world_diagnostic']
        bodies=['\n'.join(ast.unparse(n) for n in s.body) for s in selectors]
        self.assertTrue(any('SameWorldClient' in b for b in bodies))
        self.assertTrue(any('warmup-policy.json' in b and 'NOT_RUN' in b for b in bodies))
        source=inspect.getsource(runtime.runner_type)
        self.assertIn('if self.brake_only or same_world_session(self.approval)',source)
        self.assertIn('brake_only=self.brake_only',source)
        self.assertIn("'FOLLOW_TERMINATION_STOP_SR'",source)
if __name__=='__main__':unittest.main()
