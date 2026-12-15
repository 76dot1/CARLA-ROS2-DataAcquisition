"""C4 output contracts and synthetic Runner wiring, not vehicle performance."""
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from autonomy.controller import Controller
from autonomy.throttle_damping import RISE_THROTTLE_POLICY as POLICY
from autonomy.types import Source
from autonomy.m3_pi_straight import compare_plans
from autonomy.m3_pi_metrics import evaluate_folder, compare_runs
from test_controller_approach_integral import inputs
from pi_straight_support import ROOT, load, runner, Adapter, Observer

CONFIG='config/m3_pi_straight_candidate4.json'
PARAMS=load(CONFIG)['controller_output_parameters']
def controller():return Controller(output_policy=POLICY,output_parameters=PARAMS)

class ThrottleDampingTests(unittest.TestCase):
    def test_explicit_selection_and_parameter_boundaries(self):
        self.assertEqual(Controller().output_policy,'baseline')
        self.assertIsNone(Controller().last_output_trace)
        for kwargs in [dict(output_policy=POLICY),dict(output_parameters=PARAMS),
                       dict(output_policy='unknown',output_parameters=PARAMS),
                       dict(output_policy=POLICY,output_parameters=PARAMS,integral_policy='release_positive_on_target')]:
            with self.assertRaises(ValueError):Controller(**kwargs)
        for key in PARAMS:
            for bad in [0.,-1.,True,float('inf'),float('nan'),100.]:
                with self.subTest(key=key,bad=bad),self.assertRaises(ValueError):
                    Controller(output_policy=POLICY,output_parameters=dict(PARAMS,**{key:bad}))
        p=dict(PARAMS);c=Controller(output_policy=POLICY,output_parameters=p);p['max_attenuation']=1
        self.assertEqual(c.output_parameters,PARAMS)

    def test_far_initial_acceleration_and_other_targets(self):
        for target in [5.,35/3.6]:
            c=controller();b=Controller()
            for n,v in enumerate([0.,target-2.,target-.6,target-.5]):
                e,t=inputs(v,target,20+n);self.assertEqual(c.step(e,t),b.step(e,t))
                self.assertEqual(c.integral,b.integral)
                self.assertEqual(c.last_output_trace['attenuation_weight'],0.)

    def test_near_rise_formula_actual_timestamp_and_integral_identity(self):
        c=controller();b=Controller();c.integral=b.integral=1.
        for v,frame,tm,dt in [(4.5,20,1.,.05),(4.8,21,1.1,.1)]:
            args=inputs(v,5.,frame,time=tm);cmd=c.step(*args,dt);base=b.step(*args,dt)
            self.assertEqual(c.integral,b.integral);self.assertEqual(cmd.brake,base.brake)
        trace=c.last_output_trace
        a=(1-math.exp(-1))*3.;q=.6;w=.5*q*q*(3-2*q)*a/(a+2.)
        self.assertAlmostEqual(trace['filtered_rise_mps2'],a)
        self.assertAlmostEqual(trace['attenuation_weight'],w)
        self.assertAlmostEqual(cmd.throttle,base.throttle*(1-w))
        self.assertGreater(cmd.throttle,.5*base.throttle)
        self.assertTrue(trace['active']);self.assertTrue(trace['integral_growing_while_attenuated'])

    def test_decline_and_recovery_release_without_integral_reset(self):
        c=controller();b=Controller();c.integral=b.integral=1.
        weights=[]
        for n,v in enumerate([4.6,4.8,4.9,4.8,4.7,4.6,4.5,4.4]):
            args=inputs(v,frame=20+n);cmd=c.step(*args);base=b.step(*args)
            self.assertEqual(c.integral,b.integral);weights.append(c.last_output_trace['attenuation_weight'])
        self.assertGreater(max(weights),0.)
        self.assertEqual(weights[-1],0.);self.assertEqual(cmd,base)

    def test_continuity_at_proximity_and_output_zero_boundaries(self):
        for v in [4.5,5.,5.+.18/.559]:
            values=[]
            for eps in [-1e-8,0.,1e-8]:
                c=controller();c.step(*inputs(v-.1));c.integral=1.
                cmd=c.step(*inputs(v+eps,frame=21));values.append(cmd.throttle-cmd.brake)
            self.assertLess(max(values)-min(values),1e-6)
        c=controller();b=Controller();c.integral=b.integral=1.
        for n in range(150):
            v=5.+.4*math.sin(n*.3)
            a=c.step(*inputs(v,frame=20+n));z=b.step(*inputs(v,frame=20+n))
            self.assertEqual(a.brake,z.brake)
            self.assertEqual(a.throttle>0,z.throttle>0) # No newly introduced brake/zero crossings.
            self.assertGreaterEqual(a.throttle,.5*z.throttle)

    def test_long_attenuation_exposes_bounded_integral_accumulation(self):
        c=controller();b=Controller();growing=0;active=0
        for n in range(600):
            args=inputs(4.65+.05*math.sin(n*.25),frame=20+n)
            cmd=c.step(*args);base=b.step(*args);tr=c.last_output_trace
            self.assertEqual(c.integral,b.integral)
            self.assertLessEqual(abs(c.integral),2.)
            growing+=tr['integral_growing_while_attenuated'];active+=tr['active']
        self.assertGreater(growing,0);self.assertGreater(active,0);self.assertEqual(c.integral,2.)
        # Existing anti-windup is based on raw PI, not attenuated throttle.
        c=controller();b=Controller();c.integral=b.integral=2.
        for n,v in enumerate([0.,1.]):
            args=inputs(v,frame=20+n);c.step(*args);b.step(*args)
            self.assertFalse(c.last_output_trace['pi_storage_allowed'])
            self.assertEqual(c.integral,b.integral)

    def test_bad_dt_clock_and_nonfinite_rate_reset_before_pi_mutation(self):
        for dt in [0.,-1.,float('nan'),float('inf'),.0001,.3]:
            c=controller();c.step(*inputs(4.6));saved=c.integral
            with self.assertRaises(ValueError):c.step(*inputs(4.8,frame=21),dt)
            self.assertIsNone(c.last_output_trace);self.assertEqual(c.integral,saved)
        for frame,tm,dt in [(20,1.,.05),(22,1.1,.1),(21,.95,.05),(21,1.1,.05)]:
            c=controller();c.step(*inputs(4.6));saved=c.integral
            with self.assertRaises(ValueError):c.step(*inputs(4.8,frame=frame,time=tm),dt)
            self.assertIsNone(c.last_output_trace);self.assertEqual(c.integral,saved)
        c=controller();c.step(*inputs(4.6));saved=c.integral
        with self.assertRaises(ValueError):c.step(*inputs(1e308,frame=21))
        self.assertIsNone(c.last_output_trace);self.assertEqual(c.integral,saved)

    def test_stop_invalid_gt_target_change_and_noise(self):
        for case in ['stop','invalid','gt','missing','nan']:
            c=controller();c.integral=1.;c.step(*inputs(4.6));e,t=inputs(4.8,frame=21)
            if case=='stop':t=replace(t,stop_required=True)
            if case=='invalid':e=replace(e,stamp=replace(e.stamp,valid=False))
            if case=='gt':e=replace(e,stamp=replace(e.stamp,source=Source.GROUND_TRUTH))
            if case=='missing':t=replace(t,target=None)
            if case=='nan':e=replace(e,speed_mps=float('nan'))
            cmd=c.step(e,t);self.assertEqual((cmd.throttle,cmd.brake),(0.,1.))
            self.assertEqual(c.integral,0.);self.assertIsNone(c.last_output_trace)
        c=controller();b=Controller();c.integral=b.integral=1.
        for n,(v,target) in enumerate([(4.6,5.),(4.8,5.),(4.9,4.),(4.8,6.)]):
            args=inputs(v,target,20+n);cmd=c.step(*args);base=b.step(*args)
            self.assertEqual(c.integral,b.integral)
            if n>=2:self.assertEqual(c.last_output_trace['attenuation_weight'],0.);self.assertEqual(cmd,base)
        c=controller() # Separate jitter from the preceding 4.8 -> 5.8 m/s speed step.
        for n in range(24,224):
            cmd=c.step(*inputs(5.8+.002*(-1)**n,6.,n))
            self.assertTrue(math.isfinite(cmd.throttle));self.assertLess(c.last_output_trace['attenuation_weight'],.02)

    def test_runner_config_recording_evaluator_and_fault_cleanup(self):
        plan=load(CONFIG);base=load('config/m3_pi_straight_baseline.json')
        self.assertEqual(compare_plans(base,plan)['only_difference'],'controller_output_policy_and_parameters')
        for key,value in [('request_mps',25/3.6),('seed',1),('controller_integral_policy','release_positive_on_target')]:
            with self.assertRaises(ValueError):compare_plans(base,dict(plan,**{key:value}))
        with patch.object(runner,'execute',side_effect=AssertionError('NO_ACTUAL')):
            self.assertEqual(runner.main(['--config',str(ROOT/CONFIG)]),0)
        class SyntheticAdapter(Adapter):pass
        with tempfile.TemporaryDirectory() as td:
            for fault in [None,'clock','sensor','apply','cleanup']:
                SyntheticAdapter.fault=fault;out=Path(td)/str(fault)
                r=runner.execute(out,ROOT/CONFIG,adapter_factory=SyntheticAdapter,observer_factory=Observer,display=None)
                self.assertTrue(SyntheticAdapter.last.closed)
                self.assertEqual(r['controller_initial']['policy'],'baseline')
                self.assertEqual(r['controller_initial']['output_policy'],POLICY)
                if fault:self.assertEqual(r['status'],'FAIL');continue
                rows=[json.loads(x) for x in (out/'control.jsonl').read_text('utf-8').splitlines()]
                traces=[x for x in rows if x['output_trace'] is not None]
                self.assertTrue(any(x['output_trace']['active'] for x in traces))
                for x in traces:
                    self.assertEqual(x['output_trace']['throttle_applied'],x['command']['throttle'])
                    self.assertEqual(x['output_trace']['brake'],x['command']['brake'])
                m,_=evaluate_folder(out,load('config/m3_pi_straight_criteria.json'))
                self.assertEqual(m['performance'],'FAIL') # Synthetic trajectory deliberately never reaches target.
                b=Path(td)/'baseline';br=runner.execute(b,ROOT/'config/m3_pi_straight_baseline.json',adapter_factory=SyntheticAdapter,observer_factory=Observer,display=None)
                bm,_=evaluate_folder(b,load('config/m3_pi_straight_criteria.json'))
                cmp=compare_runs(bm,m,br,r,load('config/m3_pi_straight_criteria.json'))
                self.assertEqual(cmp['reasons'],[]);self.assertEqual(cmp['status'],'FAIL');self.assertEqual(len(cmp['tracking_checks']),8)

    def test_session_admission_and_launcher_with_process_standins(self):
        import test_m3_pi_session as h
        for valid in [False,True]:
            f=h.WiringTests('test_candidate_success_uses_distinct_paths')
            try:
                f.setUp();f.s['Policy']='candidate4';f.s['BaselineGate']=str(f.pair/'baseline-gate.json')
                h.dump(Path(f.s['BaselineGate']),dict(status='BASELINE_VALID_FOR_COMPARISON' if valid else 'ATTEMPT_GATE_FAILED',SourceManifest={}))
                h.dump(f.file,f.s)
                self.assertEqual(h.session.load_session(f.file)['Policy'],'candidate4')
                self.assertEqual(Path(h.session.runner_arguments(f.s)[2]).name,'m3_pi_straight_candidate4.json')
                if valid:
                    f.ready();h.session.admit_run(f.s)
                    (f.root/'scripts/m3_pi_session.py').write_text("import json,sys\nfrom pathlib import Path\ns=json.loads(Path(sys.argv[sys.argv.index('--session')+1]).read_text('utf-8-sig'))\nassert sys.argv[1]=='run' and s['Policy']=='candidate4'\n",encoding='utf-8')
                    result=f.ps('Run');self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    invoked=[];self.assertEqual(h.session.run_once(f.s,run=lambda *a,**kw:invoked.append((a,kw))),0)
                    self.assertEqual(len(invoked),1)
                else:
                    self.assertNotEqual(f.ps('Prepare').returncode,0);self.assertFalse(Path(f.s['Server']).exists())
            finally:f.doCleanups()
