import copy
import json
import math
from pathlib import Path
import tempfile
import unittest
from autonomy.m3_urban_points import measure_points,select_candidate,circle_route_intervals
from autonomy.m3_urban_measurement import unique_projection
from autonomy.types import Point
from autonomy.route import Route

ROOT=Path(__file__).resolve().parents[1]


class PointSelectionTests(unittest.TestCase):
    def setUp(self):
        self.policy=json.loads((ROOT/'config/m3_urban_point_selection.json').read_text())
        self.route=Route([Point(0,0),Point(100,0)])
        self.identity=dict(coordinate_frame='project_world_y_left',route_sha256='test-route',sensor_id='front-radar',
            source='sensor',frame=10,camera_frame=10,time=.5,camera_time=.5,valid=True)

    def points(self,x,count=6,y=0):
        return [dict(id=i,world=[x+.05*i,y,0.8]) for i in range(count)]

    def run_points(self,points,**kw):
        return measure_points(kw.get('route',self.route),points,Point(10,0),kw.get('identity',self.identity),self.policy)

    def test_outside_background_removed_ids(self):
        ps=self.points(20)+[dict(id=99,world=[40,5,.8])]
        r=self.run_points(ps)
        self.assertEqual(r['adopted_ids'],list(range(6)))
        self.assertIn(dict(point_id=99,reason='OUTSIDE_ROUTE_CORRIDOR'),r['rejected'])
        self.assertTrue(r['gap_interval_m'][0]<=10<=r['gap_interval_m'][1])

    def test_far_inside_background_retained_as_hypothesis(self):
        ps=self.points(20)+[dict(id=99,world=[50,0,.8])]
        r=self.run_points(ps)
        self.assertEqual(r['adopted_ids'],list(range(6)))
        self.assertIn(dict(point_id=99,reason='SEPARATE_FAR_UNSUPPORTED_HYPOTHESIS'),r['rejected'])
        self.assertTrue(any(h['point_ids']==[99] for h in r['hypotheses']))

    def test_small_near_large_far_not_deleted(self):
        ps=self.points(40,15)+[dict(id=99,world=[20,0,.8])]
        r=self.run_points(ps)
        self.assertFalse(r['valid']);self.assertEqual(r['reason'],'UNRESOLVED_NEARER_SUPPORT')
        self.assertFalse(any(p['point_id']==99 for p in r['rejected']))

    def test_side_surface_not_rear_point(self):
        ps=[dict(id=i,world=[20+i*.6,1.,.8]) for i in range(6)]
        r=self.run_points(ps);lo,hi=r['gap_interval_m']
        self.assertLess(lo,10);self.assertGreaterEqual(hi,10)
        self.assertIsNone(r['gap_m']);self.assertIsNone(r['velocity_mps'])

    def test_two_plausible_bodies(self):
        ps=self.points(20)+[dict(id=p['id']+10,world=p['world']) for p in self.points(40)]
        self.assertEqual(self.run_points(ps)['reason'],'MULTIPLE_BODY_HYPOTHESES')

    def test_support_five_six(self):
        self.assertEqual(self.run_points(self.points(20,5))['reason'],'SUPPORT_BELOW_6')
        self.assertEqual(len(self.run_points(self.points(20,6))['adopted_ids']),6)

    def test_identity_frame_and_coordinate(self):
        for key,val in [('coordinate_frame','carla_y_right'),('frame',11),('source','ground_truth'),('valid',False)]:
            identity=dict(self.identity,**{key:val})
            self.assertFalse(self.run_points(self.points(20),identity=identity)['valid'])
        self.assertEqual(self.run_points([dict(id=0,world=[float('nan'),0,0])])['reason'],'INVALID_COORDINATE')

    def test_remote_route_branch(self):
        route=Route([Point(0,0),Point(50,0),Point(50,20),Point(0,20),Point(0,0),Point(50,0)])
        self.assertEqual(self.run_points(self.points(20),route=route)['reason'],'AMBIGUOUS_ROUTE_BRANCH')

    def test_body_incoherent(self):
        ps=[dict(id=i,world=[20+10*i,0,.8]) for i in range(6)]
        self.assertEqual(self.run_points(ps)['reason'],'NO_SINGLE_BODY_SUPPORT_6')

    def test_circle_intersection_analytic(self):
        self.assertEqual(circle_route_intervals(self.route,20,0,3),[[17.,23.]])
        self.assertEqual(circle_route_intervals(self.route,20,4,5),[[17.,23.]])

    def test_alternatives_not_intersected_or_support_ranked(self):
        c=[dict(index=1,measurement=dict(valid=True,reason='OK',gap_interval_m=[7,12])),
           dict(index=2,measurement=dict(valid=True,reason='OK',gap_interval_m=[10,15]))]
        self.assertEqual(select_candidate(c)['status'],'AMBIGUOUS')
        c[1]['measurement']['gap_interval_m']=[20,25]
        self.assertEqual(select_candidate(c)['candidate'],1)

    def test_small_near_candidate_blocks_far_valid_candidate(self):
        far=dict(index=1,measurement=dict(valid=True,reason='OK',gap_interval_m=[20,25]))
        small=dict(index=2,measurement=self.run_points(self.points(20,5)))
        self.assertEqual(select_candidate([far,small])['reason'],'UNSUPPORTED_NEARER_CANDIDATE')

    def test_left_turn_projection_independent_example(self):
        # Analytic L route: 30m east then north; northbound points x=29 are
        # side returns. Projection s=30+y, not ego-forward X.
        route=Route([Point(0,0),Point(30,0),Point(30,40)])
        points=[dict(id=i,world=[29,10+i*.2,.8]) for i in range(6)]
        r=self.run_points(points,route=route)
        self.assertEqual([round(p['s'],4) for p in r['projections']],[40,40.2,40.4,40.6,40.8,41])
        self.assertEqual(r['adopted_ids'],list(range(6)))
        self.assertGreater(r['surface_clearance_m'],30)

    def test_unsupported_invalid_does_not_become_zero_velocity(self):
        r=self.run_points([])
        self.assertFalse(r['valid']);self.assertIsNone(r['velocity_mps'])
        self.assertFalse(r['follow_ready'])

    def test_json_writer_exclusive_and_no_default_change(self):
        import sys
        sys.path.insert(0,str(ROOT/'scripts'))
        from replay_m3_urban_points import write_json
        r=self.run_points(self.points(20))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'result.json';write_json(p,r)
            self.assertEqual(json.loads(p.read_text()),r)
            with self.assertRaises(FileExistsError):write_json(p,r)
        # Existing strict projection still rejects outside points.
        with self.assertRaisesRegex(ValueError,'OUTSIDE_ROUTE_CORRIDOR'):
            unique_projection(self.route,Point(20,4))


if __name__=='__main__':unittest.main()
