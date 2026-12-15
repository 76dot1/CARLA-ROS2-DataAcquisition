"""Curve harness checks; actual CARLA and controller gains are not exercised."""
import copy
import math
from pathlib import Path
import tempfile
import unittest
from autonomy.curve_smoke import geometry,eligible,metrics,assess
from autonomy.adapters.m1_session_adapter import validate_snapshot,compare_snapshots
from autonomy.m2_closed_loop import drive
from test_m1_session import snapshot
from test_m2_closed_loop import FakeAdapter,CONFIG
from test_m2_readiness import assessment,FROZEN


def arc():
    return [dict(x_m=150*math.sin(i*.8/60),y_m=150*(1-math.cos(i*.8/60)),z_m=0,
        yaw_rad=i*.8/60,pitch_deg=0,road_id=1,lane_id=-1,lane_width_m=3.5,is_junction=False)
        for i in range(61)]


class CurveTests(unittest.TestCase):
    def test_actual_arc_geometry_and_wrap(self):
        a=arc();g=geometry(a)
        self.assertAlmostEqual(g['length_m'],120,delta=.002)
        self.assertAlmostEqual(g['heading_total_deg'],math.degrees(.8))
        for p in a:p['yaw_rad']=(p['yaw_rad']+3+math.pi)%(2*math.pi)-math.pi
        self.assertAlmostEqual(geometry(a)['heading_total_deg'],g['heading_total_deg'])
        self.assertTrue(eligible(a))

    def test_junction_and_lane_transition_excluded(self):
        a=arc();a[30]['is_junction']=True;self.assertFalse(eligible(a))
        a=arc();a[30]['lane_id']=-2;self.assertFalse(eligible(a))

    def test_straight_sharp_and_narrow_excluded(self):
        for key,value in [('yaw_rad',0),('lane_width_m',3),('pitch_deg',4)]:
            a=arc()
            for p in a:p[key]=value
            self.assertFalse(eligible(a))
        a=arc();a[30]['yaw_rad']+=.5;self.assertFalse(eligible(a))

    def test_default_map_validation_preserved(self):
        s=snapshot();validate_snapshot(s)
        s['map']='Town04'
        with self.assertRaises(ValueError):validate_snapshot(s)
        validate_snapshot(s,expected_map='Town04')
        self.assertTrue(compare_snapshots(s,copy.deepcopy(s),expected_map='Town04')['ok'])
        t=copy.deepcopy(s);t['settings']['synchronous_mode']=True
        with self.assertRaises(ValueError):compare_snapshots(s,t,expected_map='Town04')

    def test_explicit_map_drive_uses_existing_sensor_abort(self):
        class Town04Adapter(FakeAdapter):
            def prepare(self,*args):return dict(super().prepare(*args),map='Town04')
        for allowed in [False,True]:
            with tempfile.TemporaryDirectory() as t:
                a=Town04Adapter([0,0,.01,None])
                kwargs={'expected_map':'Town04'} if allowed else {}
                r,rows=drive(a,CONFIG,Path(t)/'run',assessment(),FROZEN,sleep=lambda _:None,**kwargs)
                self.assertEqual(r['status'],'ABORTED' if allowed else 'FAIL')
                if allowed:
                    self.assertEqual(rows[-1]['localization']['status'],'ABORT')
                    self.assertEqual(a.commands[-1].brake,1)
                else:self.assertEqual(a.commands,[])

    def test_metrics_repeated_oscillation_and_steering(self):
        rows=[{'localization':{'status':'READY'},'control':{'command':{'steer':x}}} for x in [0,.1,-.1,.2,-.2]]
        samples=[dict(cross_track_m=x,elapsed_s=6,speed_mps=5,target_speed_mps=20/3.6,
            lane_margin_m=1,endpoint_distance_m=.2,progress_m=119) for x in [.3,-.3,.3,-.3,.3]]
        m=metrics(samples,rows)
        self.assertFalse(m['no_repeated_lateral_oscillation'])
        self.assertEqual(m['significant_lateral_sign_reversals'],4)
        self.assertAlmostEqual(m['steering_abs']['mean'],.12)
        self.assertAlmostEqual(m['steering_change']['max'],.4)

    def test_assessment_rejects_gt_control_and_failed_lifecycle(self):
        run=dict(status='COMPLETED',sensor_finish=True,sensor_stop={'status':'PASS'},gt_stop={'status':'PASS'},errors=[],collisions=[])
        row=dict(localization={'status':'READY','ego':{'x':1}},control={'input_origin':'SENSOR','input_ego':{'x':1}})
        m=dict(min_lane_margin_m=1,lateral_abs={'max':.1},no_repeated_lateral_oscillation=True)
        def call():return assess(run,[row],m,{'ok':True},{'ok':True},{'status':'PASS'},{'status':'PASS'})
        self.assertEqual(call()['status'],'CURVE SMOKE PASS')
        row['control']['input_origin']='GT';self.assertIn('sensor_control',call()['failed_checks'])
        row['control']['input_origin']='SENSOR';run['gt_stop']['status']='FAIL'
        self.assertIn('stop',call()['failed_checks'])

