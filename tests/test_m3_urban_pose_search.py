import json
import math
from pathlib import Path
import unittest
from autonomy.types import Point
from autonomy.route import Route
from autonomy.m3_urban_points import measure_points,body_cells
from autonomy.m3_urban_pose_search import residuals,pose_witness,search

ROOT=Path(__file__).resolve().parents[1]


class PoseSearchTests(unittest.TestCase):
    def setUp(self):
        self.policy=json.loads((ROOT/'config/m3_urban_point_selection.json').read_text())
        self.budget=json.loads((ROOT/'config/m3_urban_pose_search.json').read_text())
        self.route=Route([Point(0,0),Point(60,0)])
        self.identity=dict(coordinate_frame='project_world_y_left',route_sha256='test',sensor_id='radar',source='sensor',frame=1,camera_frame=1,time=.05,camera_time=.05,valid=True)

    def candidate(self,points):
        return dict(world_points=points,measurement=measure_points(self.route,points,Point(10,0),self.identity,self.policy))

    def test_straight_analytic_common_pose(self):
        points=[dict(id=i,world=[20,i*.1,0]) for i in range(6)]
        w=pose_witness(self.route,points,(22,0),0,4,2.2,10,0,0,22)
        self.assertEqual(w['rear_gap_m'],10)
        self.assertEqual(w['max_residual_m'],0)

    def test_turn_rear_center_projects_to_north_segment(self):
        route=Route([Point(0,0),Point(30,0),Point(30,40)])
        points=[dict(id=i,world=[29,10+i*.2,0]) for i in range(6)]
        w=pose_witness(route,points,(30,12),math.pi/2,4,2.2,10,0,0,42)
        self.assertAlmostEqual(w['rear_route_s_m'],40)
        self.assertAlmostEqual(w['rear_gap_m'],30)

    def test_separately_explainable_not_one_rectangle(self):
        points=[dict(id=0,world=[0,0,0]),dict(id=1,world=[10,0,0])]
        # Diameter exceeds even max rectangle diagonal + two 0.15m errors.
        self.assertGreater(10,math.hypot(5.5,2.2)+.3)
        self.assertEqual(residuals(points[:1],(0,0),0,5.5,2.2)[0]['residual_m'],0)
        self.assertEqual(residuals(points[1:],(10,0),0,5.5,2.2)[0]['residual_m'],0)
        self.assertGreater(max(p['residual_m'] for p in residuals(points,(5,0),0,5.5,2.2)),.15)

    def test_two_witnesses_really_remain(self):
        points=[dict(id=i,world=[20,i*.05,0]) for i in range(6)]
        a=pose_witness(self.route,points,(18,0),0,5,2.2,10,0,0,18)
        b=pose_witness(self.route,points,(22,0),0,5,2.2,10,0,0,22)
        self.assertEqual(a['max_residual_m'],0);self.assertEqual(b['max_residual_m'],0)
        self.assertAlmostEqual(b['rear_gap_m']-a['rear_gap_m'],4)

    def test_budget_never_erases_outer_or_claims_infeasible(self):
        ps=[dict(id=i,world=[20,i*.05,0]) for i in range(6)]
        c=self.candidate(ps);budget=dict(self.budget,max_pose_evaluations_per_candidate=1)
        r=search(self.route,c,self.policy,budget,body_cells(self.route,self.policy))
        self.assertEqual(r['evaluations'],1);self.assertEqual(r['termination'],'BUDGET_EXHAUSTED')
        self.assertFalse(r['certified']);self.assertTrue(r['unsearched_support_subsets'])
        self.assertEqual(r['retained_outer_interval_m'],c['measurement']['gap_interval_m'])

    def test_small_near_evidence_not_deleted(self):
        ps=[dict(id=i,world=[40,i*.05,0]) for i in range(6)]+[dict(id=99,world=[20,0,0])]
        c=self.candidate(ps)
        self.assertEqual(c['measurement']['reason'],'UNRESOLVED_NEARER_SUPPORT')
        r=search(self.route,c,self.policy,self.budget,body_cells(self.route,self.policy))
        self.assertTrue(any(h['point_ids']==[99] and h['status']=='SUPPORT_LT6_RETAINED' for h in r['hypotheses']))
        self.assertFalse(r['selector_eligible'])

    def test_corner_error_is_euclidean_not_per_axis(self):
        r=residuals([dict(id=0,world=[2.6,1.2,0])],(0,0),0,5,2.2)
        self.assertAlmostEqual(r[0]['residual_m'],math.sqrt(.02))


if __name__=='__main__':unittest.main()
