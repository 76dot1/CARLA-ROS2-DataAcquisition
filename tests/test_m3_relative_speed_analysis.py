"""Small B4E math/evidence boundary tests; no simulator or inference."""
import copy
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_m3_relative_speed import interval_reference, longitudinal_relative, radial_quantile, validate_pair


class RelativeSpeedTests(unittest.TestCase):
    def test_target_minus_ego_sign(self):
        self.assertEqual(-1,longitudinal_relative((5,0,0),(4,0,0),(1,0,0)))
        self.assertEqual(0,longitudinal_relative((5,0,0),(5,0,0),(1,0,0)))
        self.assertEqual(1,longitudinal_relative((5,0,0),(6,0,0),(1,0,0)))

    def test_projection_is_not_speed_magnitude_difference(self):
        self.assertEqual(-5,longitudinal_relative((5,0,0),(0,5,0),(2,0,0)))

    def test_world_negative_x_forward(self):
        self.assertEqual(-1,longitudinal_relative((-5,0,0),(-4,0,0),(-1,0,0)))

    def test_representatives_preserve_signed_raw_velocity(self):
        self.assertEqual(-3,radial_quantile([-5,-4,-3,-2,-1],startup_eligible=True,quantile='MEDIAN'))
        self.assertAlmostEqual(-4.6,radial_quantile([-5,-4,-3,-2,-1],startup_eligible=True,quantile='P10'))
        self.assertEqual(-4,radial_quantile([-5,-4,-3,-2,-1],startup_eligible=True,quantile='P25'))

    def test_startup_invalid_is_excluded_not_zero(self):
        self.assertIsNone(radial_quantile([1000],startup_eligible=False,quantile='MEDIAN'))

    def test_empty_is_not_zero_relative_speed(self):
        self.assertIsNone(radial_quantile([],startup_eligible=True,quantile='MEDIAN'))

    def test_nonfinite_is_not_silently_filtered(self):
        for value in (math.nan,math.inf,-math.inf):
            with self.subTest(value=value),self.assertRaises(ValueError):
                radial_quantile([1,value],startup_eligible=True,quantile='MEDIAN')

    def test_invalid_reference_direction(self):
        for direction in ((0,0,0),(1,0),(math.nan,0,0)):
            with self.subTest(direction=direction),self.assertRaises(ValueError):
                longitudinal_relative((1,0,0),(2,0,0),direction)

    def test_interval_reference_uses_actual_timestamp(self):
        old=dict(frame=10,timestamp_s=1,ego_transform={'location_m':(0,0,0)},lead_transform={'location_m':(30,0,0)})
        current=dict(frame=11,timestamp_s=1.2,ego_transform={'location_m':(1,0,0)},lead_transform={'location_m':(30.8,0,0)},ego_forward=(1,0,0))
        self.assertAlmostEqual(-1,interval_reference(old,current))
        for patch in ({'frame':12},{'timestamp_s':1}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                interval_reference(old,dict(current,**patch))

    def test_pair_rejects_latest_radar_fallback_and_wrong_stamp(self):
        a=dict(camera_frame=10,radar_frame=10,camera_timestamp_s=1,radar_timestamp_s=1,
            radar_velocity_validity=dict(startup_eligible=True,raw_packet_valid=True,raw_velocity_field_valid=True,
                                         stamp=dict(frame=10,timestamp_s=1,valid=True)))
        truth=dict(frame=10,timestamp_s=1)
        self.assertTrue(validate_pair(a,truth))
        for key,value in (('radar_frame',11),('radar_timestamp_s',1.05)):
            with self.subTest(key=key),self.assertRaises(ValueError):validate_pair(dict(a,**{key:value}),truth)
        wrong=copy.deepcopy(a);wrong['radar_velocity_validity']['stamp']['frame']=9
        with self.assertRaises(ValueError):validate_pair(wrong,truth)

    def test_pair_preserves_startup_decision(self):
        a=dict(camera_frame=10,radar_frame=10,camera_timestamp_s=1,radar_timestamp_s=1,
            radar_velocity_validity=dict(startup_eligible=False,raw_packet_valid=True,raw_velocity_field_valid=True,
                                         stamp=dict(frame=10,timestamp_s=1,valid=True)))
        self.assertFalse(validate_pair(a,dict(frame=10,timestamp_s=1)))
