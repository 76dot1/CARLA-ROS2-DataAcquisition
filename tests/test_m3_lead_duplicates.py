"""Offline candidate suppression only; no CARLA/ML dependency or new estimator."""
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_m3_lead_duplicates import suppress_duplicates
from autonomy.m3_sensor_lead import LeadCandidate as C,LeadPoint as P
import test_m3_sensor_lead


class LeadDuplicateTests(unittest.TestCase):
    def test_high_confidence_representative(self):
        boxes=(C(4,'VEHICLE',.2,(0,0,10,10)),C(9,'VEHICLE',.8,(0,0,10,10)))
        kept,removed=suppress_duplicates(boxes,.5)
        self.assertEqual((9,),tuple(c.index for c in kept))
        self.assertEqual(9,removed[0]['representative'])

    def test_deterministic_tie_and_input_order(self):
        boxes=(C(4,'VEHICLE',.8,(0,0,10,10)),C(2,'VEHICLE',.8,(0,0,10,10)))
        self.assertEqual(suppress_duplicates(boxes,.5),suppress_duplicates(boxes[::-1],.5))
        self.assertEqual(2,suppress_duplicates(boxes,.5)[0][0].index)

    def test_inclusive_iou_boundary(self):
        boxes=(C(1,'VEHICLE',.8,(0,0,10,10)),C(2,'VEHICLE',.6,(0,0,5,10)))
        self.assertEqual(1,len(suppress_duplicates(boxes,.5)[0]))
        self.assertEqual(2,len(suppress_duplicates(boxes,.7)[0]))

    def test_direct_suppression_not_transitive_grouping(self):
        boxes=tuple(C(i,'VEHICLE',.9-i*.1,(i*4,0,i*4+10,10)) for i in range(3))
        self.assertEqual([0,2],[c.index for c in suppress_duplicates(boxes,.3)[0]])

    def test_nearest_semantics_between_separate_objects_preserved(self):
        fixture=test_m3_sensor_lead.SensorLeadTests();fixture.setUp()
        frame=replace(fixture.frame,candidates=(C(0,'VEHICLE',.2,(0,0,10,10)),C(1,'VEHICLE',.9,(20,20,30,30))),
            points=(P((12,0,0),-1,(0,),False),P((22,0,0),-2,(1,),False)))
        kept,_=suppress_duplicates(frame.candidates,.5)
        chosen=fixture.choose(replace(frame,candidates=kept))
        self.assertEqual(0,chosen.candidate_index)
        self.assertEqual(10,chosen.observation.gap_m)

    def test_actual_7289_pair_is_not_strongly_overlapping(self):
        # Immutable actual bbox fixture. Expected retention documents the
        # limitation; it is NOT a successful correction of the actual failure.
        boxes=(C(10,'VEHICLE',.1677161455154419,(599.6940307617188,326.3267822265625,664.0655517578125,379.960693359375)),
            C(1,'VEHICLE',.31021130084991455,(618.8731689453125,375.0570983886719,663.9781494140625,406.86553955078125)))
        for t in (.3,.5,.7):
            with self.subTest(t=t):self.assertEqual(2,len(suppress_duplicates(boxes,t)[0]))

    def test_no_gt_or_gap_input_and_no_mutation(self):
        boxes=(C(1,'VEHICLE',.8,(0,0,10,10)),)
        original=boxes
        with self.assertRaises(TypeError):suppress_duplicates(boxes,.5,gt_bbox=(0,0,10,10))
        suppress_duplicates(boxes,.5)
        self.assertEqual(original,boxes)

    def test_invalid_threshold(self):
        for t in (0,-1,1.1,float('nan'),float('inf')):
            with self.subTest(t=t),self.assertRaises(ValueError):suppress_duplicates((),t)
