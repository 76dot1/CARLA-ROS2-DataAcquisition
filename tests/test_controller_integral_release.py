"""Candidate 1 contracts using synthetic sensor states; no vehicle dynamics."""
from dataclasses import replace
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from autonomy.controller import Controller, RELEASE_POSITIVE_INTEGRAL_POLICY as POLICY
from autonomy.types import Behavior,EgoState,MotionTarget,Point,Source,Stamp
import test_m3_urban_endpoint as endpoint

def inputs(speed=5.,desired=5.,frame=20):
    stamp=Stamp(Source.SENSOR,frame*.05,frame,True)
    return (EgoState(Point(0,0),speed,0,stamp),
            MotionTarget(Point(5,1),desired,False,Behavior.CRUISE,(),stamp))

class IntegralReleaseTests(unittest.TestCase):
    def pair(self,integral=1.,previous=5.):
        a,b=Controller(),Controller(integral_policy=POLICY)
        for c in (a,b):c.integral=integral;c.previous_target=previous
        return a,b

    def test_below_target_accumulation_and_saturation_identical(self):
        for speed,integral in ((4.9,1.),(0.,1.),(4.9,2.),(4.9,-1.)):
            a,b=self.pair(integral)
            self.assertEqual(a.step(*inputs(speed)),b.step(*inputs(speed)))
            self.assertEqual(a.integral,b.integral)

    def test_exact_target_releases_before_output(self):
        a,b=self.pair()
        self.assertAlmostEqual(a.step(*inputs()).throttle,.18)
        cmd=b.step(*inputs());self.assertEqual((b.integral,cmd.throttle,cmd.brake),(0.,0.,0.))

    def test_overspeed_clears_positive_before_current_integration(self):
        a,b=self.pair();cmd=b.step(*inputs(5.1))
        self.assertGreater(a.step(*inputs(5.1)).throttle,0)
        self.assertAlmostEqual(b.integral,-.005)
        self.assertEqual(cmd.throttle,0.);self.assertAlmostEqual(cmd.brake,.0559)

    def test_negative_and_zero_integral_are_not_reset(self):
        for value in (-2.,-1.,0.):
            for speed in (4.9,5.,5.1,10.):
                a,b=self.pair(value)
                self.assertEqual(a.step(*inputs(speed)),b.step(*inputs(speed)))
                self.assertEqual(a.integral,b.integral)

    def test_target_drop_and_saturation_keep_existing_order(self):
        for value in (-1.,1.):
            for speed,desired in ((5.,2.),(2.,3.),(5.,4.99)):
                a,b=self.pair(value)
                ca,cb=a.step(*inputs(speed,desired)),b.step(*inputs(speed,desired))
                if desired<4.95:self.assertEqual(ca,cb);self.assertEqual(a.integral,b.integral)
                elif value>0:self.assertEqual(cb.throttle,0)
        _,b=self.pair(2.)
        self.assertEqual(b.step(*inputs(20.)).brake,1.)
        self.assertEqual(b.integral,0.) # Cleared I, saturation still forbids storing candidate.

    def test_red_full_stop_then_green_restart_is_identical(self):
        a,b=self.pair();ego,target=inputs()
        red=replace(target,speed_mps=0.,stop_required=True)
        self.assertEqual(a.step(ego,red),b.step(ego,red))
        self.assertEqual(a.integral,b.integral)
        ca,cb=a.step(*inputs(0.)),b.step(*inputs(0.))
        self.assertEqual(ca,cb);self.assertEqual(cb.throttle,1.)

    def test_target_rise_preserves_negative_i_and_positive_response(self):
        a,b=self.pair(-.3,2.)
        ca,cb=a.step(*inputs(2.,5.)),b.step(*inputs(2.,5.))
        self.assertEqual(ca,cb);self.assertGreater(cb.throttle,0.)
        self.assertEqual(a.integral,b.integral)

    def test_boundary_oscillation_exposes_switching_risk(self):
        _,b=self.pair()
        commands=[b.step(*inputs(v,frame=20+i)) for i,v in enumerate([5.01,4.99]*10)]
        signs=[1 if c.throttle>0 else -1 if c.brake>0 else 0 for c in commands]
        self.assertEqual(sum(a!=c for a,c in zip(signs,signs[1:])),19)
        self.assertLess(max(max(c.throttle,c.brake) for c in commands),.006)
        # This is a deliberately oscillating input, not observed closed-loop chatter.

    def test_range_mutual_exclusion_steering_and_finite_contracts(self):
        for speed in (0.,4.9,5.,5.1,50.):
            for value in (-2.,0.,2.):
                a,b=self.pair(value)
                ca,cb=a.step(*inputs(speed)),b.step(*inputs(speed))
                self.assertEqual(ca.steer,cb.steer);self.assertEqual(ca.stamp,cb.stamp)
                self.assertTrue(all(math.isfinite(x) for x in (cb.steer,cb.throttle,cb.brake)))
                self.assertTrue(-1<=cb.steer<=1 and 0<=cb.throttle<=1 and 0<=cb.brake<=1)
                self.assertEqual(cb.throttle*cb.brake,0.)
                self.assertTrue(-2<=b.integral<=2)

    def test_invalid_inputs_and_exception_contracts_preserved(self):
        ego,target=inputs()
        for e,t in ((replace(ego,speed_mps=float('nan')),target),
                    (ego,replace(target,target=None)),(ego,replace(target,stamp=replace(target.stamp,frame=1))),
                    (replace(ego,stamp=replace(ego.stamp,valid=False)),target)):
            a,b=self.pair();self.assertEqual(a.step(e,t),b.step(e,t));self.assertEqual(b.integral,0.)
        for dt in (0.,-1.,float('nan')):
            with self.assertRaises(ValueError):Controller(integral_policy=POLICY).step(ego,target,dt)

    def test_opt_in_strict_and_config_diff_is_one_key(self):
        self.assertEqual(Controller().integral_policy,'baseline')
        for invalid in ('typo',None,True,{},[]):
            with self.assertRaises(ValueError):Controller(integral_policy=invalid)
        root=Path(__file__).resolve().parents[1]
        base=json.loads((root/'config/m3_urban_ego_endpoint.json').read_text())
        candidate=json.loads((root/'config/m3_urban_ego_endpoint_pi_release.json').read_text())
        self.assertEqual(candidate.pop('controller_integral_policy'),POLICY)
        self.assertEqual(base,candidate)

    def test_unknown_runner_policy_rejected_before_snapshot(self):
        class Observer:
            def snapshot(self,*a,**kw):raise AssertionError('NO_EXTERNAL_QUERY')
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);plan=endpoint.load('config/m3_urban_ego_endpoint.json')
            plan['controller_integral_policy']='typo';cfg=p/'config.json';cfg.write_text(json.dumps(plan))
            result=endpoint.runner.execute(p/'out',cfg,observer_factory=Observer)
            self.assertEqual(result['status'],'FAIL');self.assertIn('Invalid controller integral policy',result['errors'][0])
            self.assertNotIn('NO_EXTERNAL_QUERY',result['errors'][0])

class CandidateEndpointRunnerTests(endpoint.EndpointRunnerTests):
    """Re-run existing synthetic runner contracts with explicit Candidate configuration."""
    def run_case(self,*args,**kwargs):
        original=endpoint.load
        def candidate_plan(name):
            plan=original(name)
            if name in ('config/m3_urban_ego_endpoint.json','config/m3_urban_ego_only.json'):
                plan=dict(plan,controller_integral_policy=POLICY)
            return plan
        with patch.object(endpoint,'load',side_effect=candidate_plan),patch.object(endpoint.runner,'Controller',wraps=Controller) as factory:
            result,rows,adapter=super().run_case(*args,**kwargs)
        self.assertEqual(factory.call_args.kwargs['integral_policy'],POLICY)
        self.assertEqual(result['controller_integral_policy'],POLICY)
        self.assertTrue(all(r['controller_integral_policy']==POLICY for r in rows))
        return result,rows,adapter

if __name__=='__main__':unittest.main()
