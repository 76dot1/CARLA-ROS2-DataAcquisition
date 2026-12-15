"""Synthetic colors only: thresholds here are fixtures, not CARLA calibration."""
from dataclasses import replace
import unittest
from autonomy.m3_signal import ColorPolicy,SignalRegion,observe_signal,stop_line_distance,projected_roi
from autonomy.m3_raw import FrontSensorConfig,FrontRgbPacket,RgbSpec,SensorMount
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Signal,Source,Stamp,Behavior,Point,EgoState
from autonomy.behavior import decide
from autonomy.m3_world import assemble_world,ObservationContractError
from autonomy.route import Route
from test_m3_world import fixture

class SignalTests(unittest.TestCase):
    def setUp(self):
        self.policy=ColorPolicy(((Signal.RED,345,15),(Signal.YELLOW,40,75),(Signal.GREEN,90,150)),.5,.5,2,.25)
        self.stamp=Stamp(Source.SENSOR,10.,200,True)
        self.config=FrontSensorConfig('front','signal-sensor','sensor.camera.rgb','ego',SensorMount((0,0,0),(0,0,0)),.05,RgbSpec(4,4,90))
        self.region=SignalRegion(True,True,(0,0,4,4),1.,200,10.)
        self.clock=SimulationClock(10.,200)
    def packet(self,rgb):
        r,g,b=rgb
        return FrontRgbPacket('signal-sensor','front',self.stamp,50.,4,4,90,'BGRA8',bytes((b,g,r,255))*16)
    def observe(self,rgb=(255,0,0),**kw):
        return observe_signal(kw.get('packet',self.packet(rgb)),self.config,kw.get('region',self.region),kw.get('clock',self.clock),self.policy,max_age_s=.25)
    def world(self,r):
        d=fixture();d['signal']=r.observation;d['evidence']['signal']=r.evidence
        return assemble_world(**d)
    def test_red_yellow_green_states_and_behavior(self):
        for rgb,state in [((255,0,0),Signal.RED),((255,255,0),Signal.YELLOW),((0,255,0),Signal.GREEN)]:
            r=self.observe(rgb);self.assertEqual(state,r.observation.state)
            self.assertEqual(Behavior.CRUISE if state is Signal.GREEN else Behavior.STOP_SIGNAL,decide(self.world(r)).behavior)
    def test_red_then_green_releases_signal_constraint(self):
        self.assertEqual(0,decide(self.world(self.observe())).speed_mps)
        self.assertGreater(decide(self.world(self.observe((0,255,0)))).speed_mps,0)
    def test_dark_unknown_is_safe_not_absence(self):
        r=self.observe((0,0,0));self.assertTrue(r.observation.relevant)
        self.assertEqual(Signal.UNKNOWN,r.observation.state)
        self.assertEqual(Behavior.EMERGENCY_STOP,decide(self.world(r)).behavior)
    def test_mixed_colors_unknown(self):
        p=self.packet((255,0,0));p=replace(p,payload=p.payload[:32]+bytes((0,255,0,255))*8)
        self.assertEqual(Signal.UNKNOWN,self.observe(packet=p).observation.state)
    def test_white_desaturated_unknown(self):
        self.assertEqual(Signal.UNKNOWN,self.observe((255,255,255)).observation.state)
    def test_valid_absence_only_verified_geometry(self):
        r=self.observe(region=replace(self.region,relevant=False,roi=None,stop_line_distance_m=None))
        self.assertEqual('VALID_ABSENCE',r.reason);self.assertEqual(Behavior.CRUISE,decide(self.world(r)).behavior)
        r=self.observe(region=replace(self.region,relevant=False,geometry_verified=False))
        self.assertFalse(r.observation.stamp.valid)
    def test_missing_roi_invalid_not_absence(self):
        r=self.observe(region=replace(self.region,roi=None));self.assertFalse(r.observation.stamp.valid)
        with self.assertRaises(ObservationContractError):self.world(r)
    def test_clipped_roi_rejected(self):
        self.assertFalse(self.observe(region=replace(self.region,roi=(-1,0,4,4))).observation.stamp.valid)
    def test_stale_stays_invalid(self):
        r=self.observe(clock=SimulationClock(10.3,206));self.assertEqual('STALE_IMAGE',r.reason)
        self.assertFalse(r.observation.stamp.valid)
    def test_frame_timestamp_preserved(self):
        r=self.observe(clock=SimulationClock(10.1,202))
        self.assertEqual((200,10.),(r.observation.stamp.frame,r.observation.stamp.timestamp_s))
        self.assertEqual(self.stamp,r.evidence.origins[0].stamp)
    def test_gt_source_rejected(self):
        r=self.observe(packet=replace(self.packet((255,0,0)),stamp=replace(self.stamp,source=Source.GROUND_TRUTH)))
        self.assertFalse(r.observation.stamp.valid)
        with self.assertRaises(ObservationContractError):self.world(r)
    def test_bad_payload_and_opaque_reference_not_absence(self):
        for p in [replace(self.packet((255,0,0)),payload=b''),replace(self.packet((255,0,0)),payload=None,image_reference='not-loaded')]:
            self.assertFalse(self.observe(packet=p).observation.stamp.valid)
    def test_missing_input_raises(self):
        with self.assertRaises(ValueError): self.observe(packet=None)
    def test_geometry_must_match_frame(self):
        self.assertFalse(self.observe(region=replace(self.region,frame=199)).observation.stamp.valid)
    def test_stop_distance_front_bumper_signed(self):
        route=Route([Point(0,0),Point(30,0)]);ego=EgoState(Point(10,0),0,0,replace(self.stamp,source=Source.DERIVED))
        self.assertEqual(8,stop_line_distance(route,20,ego,2))
        self.assertEqual(-3,stop_line_distance(route,20,replace(ego,position=Point(21,0)),2))
        with self.assertRaises(ValueError):stop_line_distance(route,20,replace(ego,stamp=replace(self.stamp,source=Source.GROUND_TRUTH)),2)
    def test_projection_bounds(self):
        spec=RgbSpec(100,100,90)
        self.assertEqual((45,45,55,55),projected_roi(((10,-1,1),(10,1,-1)),spec))
        self.assertIsNone(projected_roi(((-1,0,0),(10,1,1)),spec))
    def test_explicit_policy_required(self):
        with self.assertRaises(ValueError):replace(self.policy,min_fraction=0)
