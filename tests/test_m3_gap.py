"""Small analytic fixtures. No CARLA, inference or historical evidence required."""
from dataclasses import asdict
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_m3_gap import errors, gt_longitudinal_gap
from autonomy.m3_gap import estimate_gap, longitudinal_clearances, percentile
from autonomy.m3_raw import SensorMount


def box(center=0,front=2,rear=-2):
    return [(center+x,y,z) for x in (rear,front) for y in (-1,1) for z in (0,1)]


MOUNT=SensorMount((2.1,0.,.8),(0.,0.,0.))


class GapTests(unittest.TestCase):
    def estimate(self, points=((30.,0.,0.),), **kwargs):
        args=dict(estimator='P10',camera_frame=10,radar_frame=10,ambiguity_present=True)
        args.update(kwargs)
        return estimate_gap(points,MOUNT,box(),**args)

    def test_mount_and_bbox_define_clearance(self):
        self.assertAlmostEqual(30.1,self.estimate().gap_m)

    def test_uses_forward_component_not_radial_depth(self):
        self.assertAlmostEqual(30.1,self.estimate(((30.,10.,5.),)).gap_m)

    def test_mount_rotation_applied(self):
        m=SensorMount((2.1,0.,.8),(0.,90.,0.))
        self.assertAlmostEqual(30.1,longitudinal_clearances(((0.,-30.,0.),),m,box())[0])

    def test_actual_bbox_mount_metadata_not_hardcoded(self):
        c=box(front=2.439901828765869,rear=-2.452479839324951)
        m=SensorMount((2.5399018287658692,0.,.8),(0.,0.,0.))
        self.assertAlmostEqual(30.1,longitudinal_clearances(((30.,0.,0.),),m,c)[0])

    def test_four_quantiles_linear_interpolation(self):
        for q,want in ((0,10),(.1,13),(.25,17.5),(.5,25)):
            self.assertAlmostEqual(want,percentile((40,10,30,20),q))

    def test_single_point_quantiles_same(self):
        for q in (0,.1,.25,.5):self.assertEqual(7,percentile((7,),q))

    def test_empty_is_invalid_not_zero(self):
        r=self.estimate(())
        self.assertFalse(r.gap_valid);self.assertIsNone(r.gap_m)
        self.assertEqual('NO_RADAR_EVIDENCE',r.reason)

    def test_different_frame_no_fallback(self):
        self.assertEqual('FRAME_MISMATCH',self.estimate(radar_frame=11).reason)

    def test_ambiguity_is_preserved_not_discarded(self):
        r=self.estimate();self.assertTrue(r.gap_valid);self.assertTrue(r.ambiguity_present)
        self.assertEqual(1,r.supporting_radar_point_count)

    def test_negative_clearance_not_clipped_to_zero(self):
        r=self.estimate(((-1.,0.,0.),));self.assertFalse(r.gap_valid);self.assertIsNone(r.gap_m)

    def test_nonfinite_rejected(self):
        for v in (float('nan'),float('inf')):
            with self.assertRaises(ValueError):self.estimate(((v,0,0),))

    def test_bad_bbox_rejected(self):
        with self.assertRaises(ValueError):longitudinal_clearances(((10,0,0),),MOUNT,box()[:7])

    def test_contract_has_no_velocity_or_gt(self):
        keys=set(asdict(self.estimate()))
        self.assertNotIn('relative_speed_mps',keys);self.assertNotIn('gt_gap',keys)
        self.assertEqual(10,self.estimate().source_radar_frame)


class EvaluationTests(unittest.TestCase):
    def test_gt_body_to_body_not_center_distance(self):
        self.assertEqual(30,gt_longitudinal_gap(box(),box(34),(1,0,0)))

    def test_gt_translation_rotation_invariance(self):
        rotate=lambda ps:[(-y+100,x-200,z+3) for x,y,z in ps]
        self.assertEqual(30,gt_longitudinal_gap(rotate(box()),rotate(box(34)),(0,1,0)))

    def test_gt_missing_geometry_rejected(self):
        with self.assertRaises(ValueError):gt_longitudinal_gap([],box(34),(1,0,0))

    def test_missing_reference_is_not_zero_error(self):
        r=errors([(30,None),(31,None)]);self.assertEqual(0,r['valid_reference_frames'])
        for k,v in r.items():
            if k!='valid_reference_frames':self.assertIsNone(v)

    def test_signed_bias_and_absolute_errors(self):
        r=errors([(28,30),(31,30)])
        self.assertEqual(-.5,r['bias']);self.assertEqual(1.5,r['mae'])
        self.assertAlmostEqual(2.5**.5,r['rmse']);self.assertEqual(2,r['max_absolute_error'])
