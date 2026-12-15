"""Minimum point count only. No simulator/model or coherence implementation."""
from dataclasses import replace
from pathlib import Path
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_m3_lead_support import minimum_support,support_distribution
from autonomy.m3_sensor_lead import LeadCandidate as C,LeadPoint as P
import test_m3_sensor_lead


class LeadSupportTests(unittest.TestCase):
    def setUp(self):
        self.candidates=(C(0,'VEHICLE',.9,(0,0,10,10)),C(1,'VEHICLE',.2,(20,20,30,30)))
        self.points=tuple(P((x,0,0),-1,(i,),False) for i,count,x in ((0,5,22),(1,15,28)) for _ in range(count))
    def test_inclusive_threshold(self):
        self.assertEqual([0,1],[c.index for c in minimum_support(self.candidates,self.points,5)[0]])
        self.assertEqual([1],[c.index for c in minimum_support(self.candidates,self.points,6)[0]])
    def test_count_ambiguous_membership_for_each_bbox(self):
        points=tuple(P((22,0,0),-1,(0,1),True) for _ in range(6))
        self.assertEqual(self.candidates,minimum_support(self.candidates,points,6)[0])
    def test_no_radar_is_not_support(self):
        self.assertEqual((),minimum_support(self.candidates,(),2)[0])
    def test_invalid_threshold(self):
        for n in (0,-1,2.5,True):
            with self.subTest(n=n),self.assertRaises(ValueError):minimum_support(self.candidates,self.points,n)
    def test_fixed_estimators_and_startup_exclusion(self):
        fixture=test_m3_sensor_lead.SensorLeadTests();fixture.setUp()
        kept,_=minimum_support(self.candidates,self.points,6)
        f=replace(fixture.frame,candidates=kept,points=self.points)
        r=fixture.choose(f)
        self.assertEqual(1,r.candidate_index);self.assertEqual(26,r.observation.gap_m)
        self.assertEqual(-1,r.observation.relative_speed_mps)
        r=fixture.choose(replace(f,velocity_eligible=False))
        self.assertIsNone(r.observation.relative_speed_mps);self.assertFalse(r.observation.stamp.valid)
    def test_no_gt_and_inputs_unchanged(self):
        old=(self.candidates,self.points)
        with self.assertRaises(TypeError):minimum_support(*old,6,gt_gap=30)
        minimum_support(*old,6);self.assertEqual(old,(self.candidates,self.points))
    def test_quantiles_and_empty_cohort(self):
        r=support_distribution([0,10,20,30,40])
        self.assertEqual(2,r['p5']);self.assertEqual(20,r['median']);self.assertEqual(38,r['p95'])
        self.assertIsNone(support_distribution([])['median'])
