"""Candidate 2 numerical and real runner boundaries; no vehicle dynamics."""
import copy
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from autonomy.controller import Controller, APPROACH_INTEGRAL_POLICY as POLICY
from autonomy.m3_pi_straight import validate_plan,compare_plans
from autonomy.m3_pi_metrics import evaluate_folder,compare_runs
from autonomy.types import Behavior,EgoState,MotionTarget,Point,Source,Stamp
from pi_straight_support import ROOT,load,runner,Adapter,Observer

PARAMS=load('config/m3_pi_straight_candidate2.json')['controller_integral_parameters']
def inputs(speed,target_speed=5.,frame=20,time=None):
    stamp=Stamp(Source.DERIVED,frame*.05 if time is None else time,frame,True)
    return (EgoState(Point(0,0),speed,0,stamp),
            MotionTarget(Point(5,1),target_speed,False,Behavior.CRUISE,(),stamp))
def controller():return Controller(integral_policy=POLICY,integral_parameters=PARAMS)

class ApproachIntegralTests(unittest.TestCase):
    def test_explicit_policy_parameters_and_finite_bounds(self):
        self.assertEqual(Controller().integral_policy,'baseline')
        with self.assertRaises(ValueError):Controller(integral_policy=POLICY)
        with self.assertRaises(ValueError):Controller(integral_parameters=PARAMS)
        for key in PARAMS:
            for bad in [0.,-1.,True,float('nan'),float('inf')]:
                with self.subTest(key=key,bad=bad),self.assertRaises(ValueError):
                    Controller(integral_policy=POLICY,integral_parameters=dict(PARAMS,**{key:bad}))
        with self.assertRaises(ValueError):Controller(integral_policy=POLICY,integral_parameters=dict(PARAMS,unknown=1))
        p=dict(PARAMS);c=Controller(integral_policy=POLICY,integral_parameters=p);p['integral_decay_time_s']=999
        self.assertEqual(c.integral_parameters,PARAMS)

    def test_rising_approach_matches_documented_formula(self):
        c=controller();c.integral=1.;c.step(*inputs(4.6))
        before=c.integral;cmd=c.step(*inputs(4.8,frame=21));t=c.last_integral_trace
        a=(1-math.exp(-.05/.1))*4.
        w=max(0.,min(1.,(.5+.2*a-.2)/.5))*min(1.,.2*a/.5)
        trial=before+.05*(1-w)*.2
        expected=trial-w*(1-math.exp(-.05/.75))*trial
        self.assertAlmostEqual(t['filtered_rise_mps2'],a)
        self.assertAlmostEqual(t['weight'],w)
        self.assertAlmostEqual(c.integral,expected)
        self.assertLess(c.integral,before);self.assertGreater(c.integral,0.)
        self.assertAlmostEqual(cmd.throttle,.55*.2+.18*expected)

    def test_crossing_has_no_zero_reset_and_small_perturbation_is_continuous(self):
        states=[]
        for perturb in [-1e-8,0.,1e-8]:
            c=controller();c.integral=1.8;c.step(*inputs(4.9))
            cmd=c.step(*inputs(5.+perturb,frame=21))
            self.assertGreater(c.integral,1.6)
            self.assertEqual(cmd.brake,0.)
            states.append(c.integral)
        self.assertLess(max(states)-min(states),1e-6)

    def test_far_target_and_nonrising_recovery_keep_normal_integration(self):
        for speeds,desired in [([1.,1.2,1.4],10.),([4.,3.9,3.8],5.)]:
            a=Controller();b=controller()
            for i,v in enumerate(speeds):
                pair=inputs(v,desired,frame=20+i)
                ca,cb=a.step(*pair),b.step(*pair)
                # Candidate 2 uses timestamp subtraction, which can differ by an ulp.
                for field in ('steer','throttle','brake'):
                    self.assertAlmostEqual(getattr(ca,field),getattr(cb,field),places=14)
                self.assertAlmostEqual(a.integral,b.integral,places=14)
                self.assertEqual(b.last_integral_trace['weight'],0.)

    def test_rise_filter_relaxes_after_speed_falls(self):
        c=controller();c.integral=1.
        for i,v in enumerate([4.6,4.8,4.9]):c.step(*inputs(v,frame=20+i))
        self.assertGreater(c.last_integral_trace['weight'],0.)
        for i,v in enumerate([4.8,4.7,4.6,4.5,4.4],23):c.step(*inputs(v,frame=i))
        self.assertEqual(c.last_integral_trace['weight'],0.)
        before=c.integral;c.step(*inputs(4.3,frame=28))
        self.assertGreater(c.integral,before)

    def test_current_sensor_time_interval_not_fixed_fifty_ms(self):
        c=controller();c.step(*inputs(4.5,time=1.))
        c.step(*inputs(4.7,frame=21,time=1.1),dt=.1)
        t=c.last_integral_trace
        self.assertAlmostEqual(t['sensor_dt_s'],.1)
        self.assertAlmostEqual(t['filtered_rise_mps2'],(1-math.exp(-1))*2.)

    def test_bad_dt_duplicate_gap_and_reversal_rejected_and_trend_cleared(self):
        for dt in [0.,-1.,float('nan'),float('inf'),1e-10,1.]:
            c=controller();c.step(*inputs(4.5))
            with self.assertRaises(ValueError):c.step(*inputs(4.7,frame=21),dt=dt)
            self.assertIsNone(c._rise_previous)
        for frame,time,dt in [(20,1.,.05),(19,.95,.05),(22,1.1,.1),(21,1.3,.05),(21,1.05,.1)]:
            c=controller();c.step(*inputs(4.5,time=1.))
            with self.assertRaises(ValueError):c.step(*inputs(4.7,frame=frame,time=time),dt=dt)
            self.assertIsNone(c._rise_previous)

    def test_stop_invalid_and_gt_clear_new_state_without_changing_legacy(self):
        for case in ['stop','invalid','missing','gt']:
            c=controller();c.integral=1.;c.step(*inputs(4.5))
            e,t=inputs(4.7,frame=21)
            if case=='stop':t=replace(t,stop_required=True)
            if case=='invalid':e=replace(e,stamp=replace(e.stamp,valid=False))
            if case=='missing':t=replace(t,target=None)
            if case=='gt':e=replace(e,stamp=replace(e.stamp,source=Source.GROUND_TRUTH))
            cmd=c.step(e,t);self.assertEqual(cmd.brake,1.);self.assertEqual(c.integral,0.)
            self.assertIsNone(c._rise_previous);self.assertEqual(c._rise_acceleration,0.)
        a=Controller();a._rise_previous=('unused',);a._rise_acceleration=999
        b=Controller()
        self.assertEqual(a.step(*inputs(4.7)),b.step(*inputs(4.7)))

    def test_target_change_resets_trend_and_preserves_drop_integral_contract(self):
        for desired in [4.,5.01,6.]:
            c=controller();c.integral=1.;c.step(*inputs(4.6));c.step(*inputs(4.8,frame=21))
            cmd=c.step(*inputs(4.9,desired,frame=22));t=c.last_integral_trace
            self.assertEqual(t['weight'],0.);self.assertEqual(t['filtered_rise_mps2'],0.)
            if desired==4.:self.assertLessEqual(c.integral,0.);self.assertGreater(cmd.brake,0.)

    def test_small_sensor_jitter_bounded_terms_and_rate_limited_decay(self):
        c=controller();c.integral=1.5
        for i in range(200):
            cmd=c.step(*inputs(5.+(.002 if i%2 else -.002),frame=20+i));t=c.last_integral_trace
            self.assertTrue(all(math.isfinite(v) for v in [cmd.throttle,cmd.brake,t['weight'],c.integral]))
            self.assertEqual(cmd.throttle*cmd.brake,0.)
            self.assertTrue(0<=t['weight']<=1)
            self.assertLessEqual(t['positive_decay'],max(t['integral_trial'],0.)*(1-math.exp(-.05/.75))+1e-12)
            self.assertGreater(c.integral,0.)

    def test_negative_integral_bounds_and_saturated_storage_unchanged(self):
        for initial,speed,desired in [(2.,0.,10.),(-2.,10.,1.),(-1.,4.9,5.)]:
            a=Controller();b=controller();a.integral=b.integral=initial
            self.assertEqual(a.step(*inputs(speed,desired)),b.step(*inputs(speed,desired)))
            self.assertEqual(a.integral,b.integral)
        c=controller();c.step(*inputs(0.))
        with self.assertRaises(ValueError):c.step(*inputs(1e308,frame=21))
        self.assertIsNone(c._rise_previous)

class Candidate2ConnectionTests(unittest.TestCase):
    def test_schema_and_pair_only_allow_policy_specific_difference(self):
        b=load('config/m3_pi_straight_baseline.json');c=load('config/m3_pi_straight_candidate2.json')
        self.assertEqual(compare_plans(b,c)['only_difference'],'controller_integral_policy_and_parameters')
        for key,val in [('request_mps',19/3.6),('seed',9),('route_file','x'),('schema_version',1),('gain',.2)]:
            with self.assertRaises(ValueError):compare_plans(b,dict(c,**{key:val}))
        with self.assertRaises(ValueError):validate_plan(dict(c,controller_integral_parameters=None))
        with self.assertRaises(ValueError):validate_plan(dict(b,controller_integral_parameters=PARAMS))

    def test_cli_default_validation_has_no_external_calls(self):
        with patch.object(runner,'execute',side_effect=AssertionError('NO_ACTUAL')):
            self.assertEqual(runner.main(['--config',str(ROOT/'config/m3_pi_straight_candidate2.json')]),0)

    def test_real_runner_step_writer_evaluator_and_failure_gates(self):
        from autonomy.controller import Controller as RealController
        original=RealController.step;seen=[]
        def step(c,e,t,dt=.05):
            seen.append((c.integral_policy,e.stamp.source));return original(c,e,t,dt)
        class TestAdapter(Adapter):pass
        with tempfile.TemporaryDirectory() as td,patch.object(RealController,'step',step):
            for fault in [None,'sensor','apply','cleanup']:
                TestAdapter.fault=fault;out=Path(td)/str(fault)
                r=runner.execute(out,ROOT/'config/m3_pi_straight_candidate2.json',adapter_factory=TestAdapter,observer_factory=Observer,display=None)
                self.assertTrue(TestAdapter.last.closed)
                self.assertEqual(r['plan']['controller_integral_policy'],POLICY)
                self.assertEqual(r['controller_initial']['parameters'],PARAMS)
                rows=[json.loads(x) for x in (out/r['control_log']['path']).read_text().splitlines()]
                self.assertTrue(all('integral_trace' in row for row in rows))
                if fault is None:
                    m,_=evaluate_folder(out,load('config/m3_pi_straight_criteria.json'))
                    self.assertEqual(r['status'],'OFFLINE_SYNTHETIC_COMPLETE')
                    self.assertEqual(m['conditions'],'VALID')
                    self.assertEqual(m['performance'],'FAIL') # Scripted 19.8km/h never reaches 20: not a plant.
                    self.assertTrue(rows[-1]['endpoint_evaluation']['complete'])
                    self.assertTrue(any(row['integral_trace'] for row in rows))
                    base=Path(td)/'baseline'
                    br=runner.execute(base,ROOT/'config/m3_pi_straight_baseline.json',adapter_factory=TestAdapter,observer_factory=Observer,display=None)
                    bm,_=evaluate_folder(base,load('config/m3_pi_straight_criteria.json'))
                    comparison=compare_runs(bm,m,br,r,load('config/m3_pi_straight_criteria.json'))
                    self.assertEqual(comparison['reasons'],[])
                    self.assertEqual(len(comparison['tracking_checks']),8)
                    self.assertEqual(comparison['status'],'FAIL') # Undefined tracking is not a pass.
                else:self.assertEqual(r['status'],'FAIL')
        self.assertTrue(any(p==POLICY for p,src in seen))
        self.assertTrue(all(p in (POLICY,'baseline') and src==Source.DERIVED for p,src in seen))

    def test_session_candidate2_config_and_baseline_gate_with_process_fixtures(self):
        # Reuse existing OS/process replacements; no real launcher, RPC or GUI.
        import test_m3_pi_session as helper
        for valid in (False,True):
            f=helper.WiringTests('test_candidate_success_uses_distinct_paths')
            try:
                f.setUp();f.s['Policy']='candidate2'
                f.s['BaselineGate']=str(f.pair/'baseline-gate.json')
                helper.dump(Path(f.s['BaselineGate']),dict(status='BASELINE_VALID_FOR_COMPARISON' if valid else 'ATTEMPT_GATE_FAILED',SourceManifest={}))
                helper.dump(f.file,f.s)
                self.assertEqual(helper.session.load_session(f.file)['Policy'],'candidate2')
                self.assertEqual(Path(helper.session.runner_arguments(f.s)[2]).name,'m3_pi_straight_candidate2.json')
                if valid:
                    f.ready();helper.session.admit_run(f.s)
                    helper.dump(Path(f.s['BaselineGate']),dict(status='ATTEMPT_GATE_FAILED',SourceManifest={}))
                    with self.assertRaisesRegex(ValueError,'BASELINE_GATE_FAILED'):helper.session.admit_run(f.s)
                else:
                    self.assertNotEqual(f.ps('Prepare').returncode,0)
                    self.assertFalse(Path(f.s['Server']).exists())
            finally:f.doCleanups()
