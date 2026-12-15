"""Offline CARLA 0.9.16 geometry contract; no simulator/API required."""
from dataclasses import replace
import itertools
import math
import struct
from types import SimpleNamespace
import unittest

from autonomy.m3_raw import (RadarDetection, radar_detection_error,
    RADAR_FORWARD_ABS_TOL_M, RADAR_FORWARD_REL_TOL)
from autonomy.m3_sensor_bridge import BridgeError, extract_packet
from autonomy.sensor_contract import SimulationClock
from test_m3_shadow_collector import configs, collector, radar
from test_m3_shadow_ingress import Radar


# Actual immutable evidence: diagnostic-02, sensor140/frame14316/index38.
# This fixture passing does NOT change the historical run's BLOCKED verdict.
ACTUAL = RadarDetection(60.12261199951172, -0.11446261405944824,
                       -0.0115045215934515, 0.)


def point(depth=60., azimuth=0., altitude=0., velocity=0.):
    return RadarDetection(depth, azimuth, altitude, velocity)


def f32(value):
    return struct.unpack('f', struct.pack('f', value))[0]


class RadarGeometryTests(unittest.TestCase):
    def valid(self, p):
        self.assertIsNone(radar_detection_error(p, 60.))

    def invalid(self, p, field='depth_m', reason='OUT_OF_RANGE'):
        self.assertEqual((field, reason), radar_detection_error(p, 60.))

    def test_actual_recorded_detection(self):
        self.valid(ACTUAL)
        self.assertGreater(ACTUAL.depth_m, 60.)
        self.assertAlmostEqual(59.72523525630811,
            ACTUAL.depth_m*math.cos(ACTUAL.altitude_rad)*math.cos(ACTUAL.azimuth_rad), places=10)

    def test_actual_fixture_through_bridge_preserves_tuple_and_stamp(self):
        raw=SimpleNamespace(depth=ACTUAL.depth_m, azimuth=ACTUAL.azimuth_rad,
                            altitude=ACTUAL.altitude_rad, velocity=ACTUAL.velocity_mps)
        measurement=Radar(14316, [raw]); measurement.timestamp=25.84365549311042
        packet=extract_packet('radar', measurement, configs()[1], 123,
                              max_image_bytes=32, max_detections=8)
        self.assertEqual((ACTUAL,), packet.detections)
        self.assertEqual(14316, packet.stamp.frame)
        self.assertEqual(measurement.timestamp, packet.stamp.timestamp_s)

    def test_actual_fixture_through_collector(self):
        c=collector()
        result=c.push(replace(radar(), detections=(ACTUAL,)), clock=SimulationClock(5.,100))
        self.assertEqual('ACCEPTED', result.status)

    def test_same_angle_beyond_endpoint(self):
        limit=60./(math.cos(ACTUAL.azimuth_rad)*math.cos(ACTUAL.altitude_rad))
        self.invalid(replace(ACTUAL, depth_m=limit+.001))

    def test_same_angle_at_endpoint(self):
        limit=60./(math.cos(ACTUAL.azimuth_rad)*math.cos(ACTUAL.altitude_rad))
        self.valid(replace(ACTUAL, depth_m=limit))

    def test_negative_depth(self):self.invalid(point(-1e-12))
    def test_zero_depth(self):self.valid(point(0.))
    def test_forward_axis_endpoint(self):self.valid(point(60.))
    def test_forward_axis_one_mm_excess_rejected(self):self.invalid(point(60.001))

    def test_nonfinite_all_fields(self):
        for field in ('depth_m','azimuth_rad','altitude_rad','velocity_mps'):
            for value in (float('nan'),float('inf'),float('-inf')):
                with self.subTest(field=field,value=value):
                    self.invalid(replace(ACTUAL, **{field:value}),field,'NONFINITE')

    def test_invalid_numeric_types(self):
        for field in ('depth_m','azimuth_rad','altitude_rad','velocity_mps'):
            for value in (True,None,'0'):
                self.invalid(replace(ACTUAL, **{field:value}),field,'INVALID_NUMERIC_TYPE')

    def test_invalid_detection_type(self):
        self.assertEqual(('detection','INVALID_TYPE'),radar_detection_error(None,60.))

    def test_azimuth_domain(self):self.invalid(point(1.,math.pi+.001),'azimuth_rad')
    def test_altitude_domain(self):self.invalid(point(1.,0.,math.pi/2+.001),'altitude_rad')

    def test_backward_and_orthogonal_rays_rejected(self):
        for angle in (-math.pi,-math.pi/2,math.pi/2,math.pi):
            self.invalid(point(1.,angle),'azimuth_rad','NON_FORWARD_RAY')
        for angle in (-math.pi/2,math.pi/2):
            self.invalid(point(1.,0.,angle),'altitude_rad','NON_FORWARD_RAY')

    def test_signed_velocity_not_longitudinal_limit(self):
        for velocity in (-1000.,0.,1000.):self.valid(replace(ACTUAL,velocity_mps=velocity))

    def test_float32_ray_endpoints(self):
        # Endpoint construction independent of validator: CARLA's elliptical
        # ray fan (X=60, Y/Z=FOV offsets), then float32 radial/angle storage.
        for radius,angle in itertools.product((0.,.1,.5,1.), range(0,360,15)):
            y=math.tan(math.radians(15))*60*radius*math.cos(math.radians(angle))
            z=math.tan(math.radians(5))*60*radius*math.sin(math.radians(angle))
            depth=math.sqrt(60**2+y*y+z*z)
            self.valid(point(f32(depth),f32(math.atan2(y,60)),
                             f32(math.atan2(z,math.hypot(60,y)))))

    def test_forward_tolerance_not_sensor_noise_allowance(self):
        eps=max(RADAR_FORWARD_ABS_TOL_M,RADAR_FORWARD_REL_TOL*60.)
        self.assertAlmostEqual(0.000057220458984375,eps)
        self.assertLess(eps,0.0001)
        self.valid(point(60.+eps*.5))
        self.invalid(point(60.+eps*2))

    def test_absolute_tolerance_at_small_range(self):
        self.assertIsNone(radar_detection_error(point(.01+5e-7),.01))
        self.assertIsNotNone(radar_detection_error(point(.01+2e-6),.01))

    def test_formula_a_b_equivalence_away_from_tolerance(self):
        for az,alt,scale in itertools.product((-.25,0.,.25),(-.08,0.,.08),(.5,.99,1.01,2.)):
            cosine=math.cos(az)*math.cos(alt)
            depth=60./cosine*scale
            self.assertEqual(depth<=60./cosine,radar_detection_error(point(depth,az,alt),60.) is None)

    def test_invalid_packet_still_rejected_whole_with_diagnostics(self):
        raw=SimpleNamespace(depth=61.,azimuth=0.,altitude=0.,velocity=0.)
        good=SimpleNamespace(depth=ACTUAL.depth_m,azimuth=ACTUAL.azimuth_rad,
                             altitude=ACTUAL.altitude_rad,velocity=0.)
        with self.assertRaises(BridgeError) as caught:
            extract_packet('radar',Radar(14316,[good,raw]),configs()[1],123,
                           max_image_bytes=32,max_detections=8)
        d=caught.exception.diagnostic
        self.assertEqual('INVALID_RADAR_DETECTION',str(caught.exception))
        self.assertEqual((1,2,'depth_m',61.),(d['detection_index'],d['packet_detection_count'],
                                          d['failed_field'],d['offending_raw_value']))
        self.assertEqual(14316,d['measurement_frame'])

    def test_sensor_identity_not_relaxed(self):
        p=replace(radar(),detections=(ACTUAL,),sensor_id='wrong')
        self.assertEqual('INVALID_SENSOR_ID',collector().push(p,clock=SimulationClock(5.,100)).reason)

    def test_config_identity_not_relaxed(self):
        p=replace(radar(),detections=(ACTUAL,),config_reference='wrong')
        self.assertEqual('INVALID_CONFIG_REFERENCE',collector().push(p,clock=SimulationClock(5.,100)).reason)


if __name__ == '__main__':unittest.main()
