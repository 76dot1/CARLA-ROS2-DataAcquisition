"""B4F exact GT and selected-bbox representatives, no CARLA/model."""
import copy
import unittest
from autonomy.m3_gap_velocity_shadow import velocity_reference,representatives,evaluate_frames
from autonomy.m3_raw import SensorMount


class GapVelocityShadowTests(unittest.TestCase):
    def setUp(self):
        self.mount=SensorMount((0.,0.,0.),(0.,0.,0.))
        self.corners=[(x,y,z) for x in (-2.,2.) for y in (-1.,1.) for z in (0.,1.)]
        self.points=[dict(radar_local_xyz_m=(x,0.,0.),raw={'velocity_mps':v},status='AMBIGUOUS',candidate_indices=[3,4]) for x,v in ((22.,-1.),(24.,-2.),(26.,-3.))]
        self.a=dict(camera_frame=10,radar_frame=10,camera_timestamp_s=1.,radar_timestamp_s=1.,
            radar_velocity_validity=dict(stamp=dict(frame=10,timestamp_s=1.,valid=True),startup_eligible=True,raw_packet_valid=True,raw_velocity_field_valid=True),
            candidates=[dict(raw_detection_index=3,confidence=.7,bbox_xyxy_px=(0,0,10,10))],points=self.points)
        self.gt=dict(frame=10,timestamp_s=1.,bbox=(0,0,10,10),longitudinal_gt_gap_m=20.4,
            **velocity_reference((5.,0.,0.),(3.,0.,0.),(2.,0.,0.)))

    def test_exact_velocity_projection_not_magnitude(self):
        r=velocity_reference((5.,0.,0.),(0.,5.,0.),(2.,0.,0.))
        self.assertEqual(-5.,r['gt_longitudinal_relative_speed_mps'])
        self.assertEqual(0.,r['gt_scalar_speed_difference_mps'])
        self.assertEqual((1.,0.,0.),r['ego_forward_unit'])

    def test_negative_world_axis(self):
        self.assertEqual(-1.,velocity_reference((-5,0,0),(-4,0,0),(-1,0,0))['gt_longitudinal_relative_speed_mps'])

    def test_fixed_p10_and_median(self):
        r=representatives(self.points,self.mount,self.corners,frame=10,velocity_eligible=True)
        self.assertAlmostEqual(20.4,r['gap_estimate_m']);self.assertEqual(-2,r['relative_speed_estimate_mps'])
        self.assertTrue(r['ambiguity_present']);self.assertEqual(3,r['supporting_point_count'])

    def test_startup_excluded_only_from_velocity(self):
        r=representatives(self.points,self.mount,self.corners,frame=10,velocity_eligible=False)
        self.assertTrue(r['gap_valid']);self.assertIsNone(r['relative_speed_estimate_mps'])
        self.assertEqual(3,r['startup_ineligible_excluded_point_count'])

    def test_combined_row_and_exact_comparison(self):
        rows,s=evaluate_frames([self.a],{10:self.gt},self.mount,self.corners)
        self.assertTrue(s['comparison_complete']);self.assertEqual(1,s['sign_agreement'])
        self.assertAlmostEqual(0,s['gap']['mae']);self.assertEqual(0,s['relative_speed']['mae'])
        self.assertEqual(.7,rows[0]['confidence']);self.assertEqual((5.,0.,0.),rows[0]['ego_gt_velocity_world_mps'])

    def test_mismatched_frame_rejected(self):
        for patch in ({'radar_frame':11},{'radar_timestamp_s':1.05}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                evaluate_frames([dict(self.a,**patch)],{10:self.gt},self.mount,self.corners)

    def test_gt_velocity_cannot_change_estimate(self):
        changed=dict(self.gt,**velocity_reference((10,0,0),(1,0,0),(1,0,0)))
        a,_=evaluate_frames([self.a],{10:self.gt},self.mount,self.corners)
        b,_=evaluate_frames([self.a],{10:changed},self.mount,self.corners)
        self.assertEqual(a[0]['relative_speed_estimate_mps'],b[0]['relative_speed_estimate_mps'])
        self.assertNotEqual(a[0]['relative_speed_error'],b[0]['relative_speed_error'])

    def test_missing_vector_never_scalar_fallback(self):
        g=copy.deepcopy(self.gt);del g['lead_gt_velocity_world_mps']
        with self.assertRaises(KeyError):evaluate_frames([self.a],{10:g},self.mount,self.corners)

    def test_empty_evidence_is_not_pass(self):
        a=dict(self.a,points=[]);rows,s=evaluate_frames([a],{10:self.gt},self.mount,self.corners)
        self.assertFalse(s['comparison_complete']);self.assertIsNone(rows[0]['gap_estimate_m'])
        self.assertFalse(evaluate_frames([],{10:self.gt},self.mount,self.corners)[1]['comparison_complete'])
