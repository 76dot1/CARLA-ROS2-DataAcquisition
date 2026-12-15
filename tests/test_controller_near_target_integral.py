"""C3 activation boundary and real offline runner wiring; no dynamics model."""
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from autonomy.controller import Controller, NEAR_TARGET_INTEGRAL_POLICY as POLICY
from autonomy.m3_pi_straight import compare_plans
from autonomy.m3_pi_metrics import evaluate_folder,compare_runs
import test_controller_approach_integral as c2
from pi_straight_support import ROOT,load,runner,Adapter,Observer

PARAMS=load('config/m3_pi_straight_candidate3.json')['controller_integral_parameters']
def controller():return Controller(integral_policy=POLICY,integral_parameters=PARAMS)

class NearTargetTests(unittest.TestCase):
    def test_far_boundary_ignores_large_rise_and_preserves_acceleration(self):
        c=controller();b=Controller();c.integral=b.integral=.7
        for i,v in enumerate([3.,3.9,4.5]):
            args=c2.inputs(v,5.,20+i);a=c.step(*args);z=b.step(*args)
            self.assertEqual(c.last_integral_trace['weight'],0.)
            self.assertAlmostEqual(a.throttle,z.throttle,places=14)
            self.assertAlmostEqual(c.integral,b.integral,places=14)
        self.assertGreater(c.last_integral_trace['approach_weight'],0.)

    def test_near_rising_continuous_decay_and_formula(self):
        c=controller();c.integral=1.5;c.step(*c2.inputs(4.5))
        before=c.integral;c.step(*c2.inputs(4.75,frame=21));tr=c.last_integral_trace
        self.assertAlmostEqual(tr['near_weight'],.5)
        self.assertAlmostEqual(tr['weight'],tr['approach_weight']*.5)
        expected=tr['integral_trial']-tr['weight']*(-math.expm1(-tr['sensor_dt_s']/.75))*max(tr['integral_trial'],0)
        self.assertEqual(tr['integral_used'],expected)
        self.assertGreater(c.integral,0.);self.assertLess(c.integral,before)

    def test_output_continuous_at_both_activation_boundaries(self):
        for speed in [4.5,5.]:
            efforts=[]
            for eps in [-1e-8,0.,1e-8]:
                c=controller();c.integral=1.5;c.step(*c2.inputs(speed-.2))
                cmd=c.step(*c2.inputs(speed+eps,frame=21));efforts.append(cmd.throttle-cmd.brake)
                self.assertGreater(c.integral,1.)
            self.assertLess(max(efforts)-min(efforts),1e-6)

    def test_drop_recovery_and_filter_release(self):
        c=controller();c.integral=1.
        for i,v in enumerate([4.6,4.8,4.9,4.8,4.6,4.4,4.3]):c.step(*c2.inputs(v,frame=20+i))
        self.assertEqual(c.last_integral_trace['weight'],0.)
        before=c.integral;c.step(*c2.inputs(4.2,frame=27))
        self.assertGreater(c.integral,before)

    def test_existing_numerical_reset_source_and_noise_contracts_for_c3(self):
        # Execute the established behavioral assertions with only the policy changed.
        names=['test_explicit_policy_parameters_and_finite_bounds',
            'test_current_sensor_time_interval_not_fixed_fifty_ms',
            'test_bad_dt_duplicate_gap_and_reversal_rejected_and_trend_cleared',
            'test_stop_invalid_and_gt_clear_new_state_without_changing_legacy',
            'test_target_change_resets_trend_and_preserves_drop_integral_contract',
            'test_small_sensor_jitter_bounded_terms_and_rate_limited_decay',
            'test_negative_integral_bounds_and_saturated_storage_unchanged']
        with patch.object(c2,'POLICY',POLICY):
            for name in names:
                with self.subTest(contract=name):getattr(c2.ApproachIntegralTests(name),name)()

    def test_config_pair_and_cli_validation_without_actual(self):
        b=load('config/m3_pi_straight_baseline.json');c=load('config/m3_pi_straight_candidate3.json')
        self.assertEqual(compare_plans(b,c)['status'],'PASS')
        self.assertEqual(c['controller_integral_parameters'],c2.PARAMS)
        for key,value in [('request_mps',25/3.6),('stop_hold_s',.5),('seed',1)]:
            with self.assertRaises(ValueError):compare_plans(b,dict(c,**{key:value}))
        with patch.object(runner,'execute',side_effect=AssertionError('NO_ACTUAL')):
            self.assertEqual(runner.main(['--config',str(ROOT/'config/m3_pi_straight_candidate3.json')]),0)

    def test_runner_controller_writer_evaluator_and_fault_cleanup(self):
        original=Controller.step;seen=[]
        def step(c,e,t,dt=.05):
            seen.append(c.integral_policy);return original(c,e,t,dt)
        class SyntheticAdapter(Adapter):pass
        with tempfile.TemporaryDirectory() as td,patch.object(Controller,'step',step):
            for fault in [None,'sensor','apply','cleanup']:
                SyntheticAdapter.fault=fault;out=Path(td)/str(fault)
                r=runner.execute(out,ROOT/'config/m3_pi_straight_candidate3.json',adapter_factory=SyntheticAdapter,observer_factory=Observer,display=None)
                self.assertTrue(SyntheticAdapter.last.closed)
                self.assertEqual(r['controller_initial']['policy'],POLICY)
                self.assertEqual(r['controller_initial']['parameters'],PARAMS)
                if fault:
                    self.assertEqual(r['status'],'FAIL');continue
                rows=[json.loads(x) for x in (out/'control.jsonl').read_text(encoding='utf-8').splitlines()]
                self.assertTrue(any(x['integral_trace'] and 'near_weight' in x['integral_trace'] for x in rows))
                self.assertTrue(rows[-1]['endpoint_evaluation']['complete'])
                m,_=evaluate_folder(out,load('config/m3_pi_straight_criteria.json'))
                self.assertEqual(m['performance'],'FAIL') # Synthetic 19.8km/h, not a plant.
                b=Path(td)/'baseline'
                br=runner.execute(b,ROOT/'config/m3_pi_straight_baseline.json',adapter_factory=SyntheticAdapter,observer_factory=Observer,display=None)
                bm,_=evaluate_folder(b,load('config/m3_pi_straight_criteria.json'))
                cmp=compare_runs(bm,m,br,r,load('config/m3_pi_straight_criteria.json'))
                self.assertEqual(cmp['reasons'],[]);self.assertEqual(cmp['status'],'FAIL')
                self.assertEqual(len(cmp['tracking_checks']),8)
        self.assertIn(POLICY,seen)

    def test_session_config_gate_python_and_powershell_with_process_fixtures(self):
        import test_m3_pi_session as helper
        for valid in [False,True]:
            f=helper.WiringTests('test_candidate_success_uses_distinct_paths')
            try:
                f.setUp();f.s['Policy']='candidate3';f.s['BaselineGate']=str(f.pair/'baseline-gate.json')
                helper.dump(Path(f.s['BaselineGate']),dict(status='BASELINE_VALID_FOR_COMPARISON' if valid else 'ATTEMPT_GATE_FAILED',SourceManifest={}))
                helper.dump(f.file,f.s)
                self.assertEqual(helper.session.load_session(f.file)['Policy'],'candidate3')
                self.assertEqual(Path(helper.session.runner_arguments(f.s)[2]).name,'m3_pi_straight_candidate3.json')
                if valid:
                    f.ready();helper.session.admit_run(f.s)
                    # Existing fixture covers Prepare/Show only. Supply an explicit
                    # subprocess stand-in for Run; it cannot import or launch CARLA.
                    (f.root/'scripts/m3_pi_session.py').write_text(
                        "import json,sys\nfrom pathlib import Path\n"
                        "s=json.loads(Path(sys.argv[sys.argv.index('--session')+1]).read_text(encoding='utf-8-sig'))\n"
                        "assert sys.argv[1]=='run' and s['Policy']=='candidate3'\n",
                        encoding='utf-8')
                    result=f.ps('Run');self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    invoked=[]
                    self.assertEqual(helper.session.run_once(f.s,run=lambda *a,**kw:invoked.append((a,kw))),0)
                    self.assertEqual(len(invoked),1)
                else:
                    self.assertNotEqual(f.ps('Prepare').returncode,0)
                    self.assertFalse(Path(f.s['Server']).exists())
            finally:f.doCleanups()
