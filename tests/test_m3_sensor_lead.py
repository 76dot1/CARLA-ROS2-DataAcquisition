import copy
from dataclasses import asdict,replace
import inspect
import math
import unittest
from autonomy.m3_sensor_lead import LeadCandidate as C,LeadPoint as P,SensorLeadFrame,select_lead
from autonomy.m3_sensor_lead_evaluation import evaluate_sensor_leads
from autonomy.sensor_contract import MeasurementOrigin,SimulationClock
from autonomy.types import EgoState,Point,Source,Stamp
from autonomy.route import Route
from autonomy.m3_gap import IDENTITY_MOUNT


class SensorLeadTests(unittest.TestCase):
    def setUp(self):
        self.stamp=Stamp(Source.SENSOR,1.,20,True)
        self.frame=SensorLeadFrame(MeasurementOrigin('camera',self.stamp),MeasurementOrigin('radar',self.stamp),
            (C(0,'VEHICLE',.8,(0,0,10,10)),),
            (P((22.,0.,0.),-1.,(0,),True),P((24.,0.,0.),-3.,(0,),True)),True)
        self.ego=EgoState(Point(0,0),5,0,self.stamp)
        self.route=Route([Point(x,0) for x in range(0,101,2)])
        self.corners=[(x,y,z) for x in (-2,2) for y in (-1,1) for z in (0,1)]
    def choose(self,frame=None,**kwargs):
        return select_lead(frame or self.frame,kwargs.pop('ego',self.ego),kwargs.pop('route',self.route),IDENTITY_MOUNT,self.corners,
            lane_half_width_m=1.75,clock=kwargs.pop('clock',SimulationClock(1.,20)),max_age_s=3.2,**kwargs)
    def test_same_lane_p10_median_and_provenance(self):
        r=self.choose();self.assertTrue(r.observation.stamp.valid)
        self.assertAlmostEqual(20.2,r.observation.gap_m);self.assertEqual(-2,r.observation.relative_speed_mps)
        self.assertEqual(Source.DERIVED,r.observation.stamp.source)
        self.assertTrue(r.diagnostics['ambiguity_present']);self.assertEqual(2,len(r.evidence.origins))
    def test_no_gt_contract(self):
        with self.assertRaises(TypeError):self.choose(gt_gap=1)
        with self.assertRaises(TypeError):self.choose(asdict(self.frame))
        e=replace(self.ego,stamp=replace(self.stamp,source=Source.GROUND_TRUTH))
        self.assertFalse(self.choose(ego=e).observation.stamp.valid)
    def test_nearest_positive(self):
        f=replace(self.frame,candidates=self.frame.candidates+(C(1,'VEHICLE',.2,(0,0,5,5)),),
            points=self.frame.points+(P((12,0,0),-2,(1,),False),))
        self.assertEqual(1,self.choose(f).candidate_index)
    def test_rear_and_outside_excluded(self):
        for xyz in ((-10,0,0),(15,4,0)):
            with self.subTest(xyz=xyz):
                r=self.choose(replace(self.frame,points=(P(xyz,-1,(0,),False),)))
                self.assertFalse(r.observation.exists);self.assertTrue(r.observation.stamp.valid)
    def test_no_radar_box_excluded(self):
        self.assertFalse(self.choose(replace(self.frame,points=())).observation.exists)
    def test_startup_velocity_excluded_not_absence(self):
        r=self.choose(replace(self.frame,velocity_eligible=False))
        self.assertTrue(r.observation.exists);self.assertIsNotNone(r.observation.gap_m)
        self.assertIsNone(r.observation.relative_speed_mps);self.assertFalse(r.observation.stamp.valid)
    def test_valid_absence(self):
        r=self.choose(replace(self.frame,candidates=()))
        self.assertTrue(r.observation.stamp.valid);self.assertFalse(r.observation.exists)
    def test_failure_not_valid_absence(self):
        for f in (replace(self.frame,failure='CAMERA_FAILURE'),replace(self.frame,radar=None),replace(self.frame,failure='ASSOCIATION_INVALID')):
            self.assertFalse(self.choose(f).observation.stamp.valid)
    def test_stale_and_frame_mismatch(self):
        self.assertFalse(self.choose(clock=SimulationClock(5,100)).observation.stamp.valid)
        f=replace(self.frame,radar=MeasurementOrigin('radar',replace(self.stamp,frame=19)))
        self.assertEqual('FRAME_MISMATCH',self.choose(f).diagnostics['reason'])
    def test_tie_high_confidence_then_support_then_index(self):
        f=replace(self.frame,candidates=(C(3,'VEHICLE',.9,(0,0,10,10)),C(1,'VEHICLE',.8,(0,0,10,10))),
            points=(P((22,0,0),-1,(1,3),True),))
        self.assertEqual(3,self.choose(f).candidate_index)
        f=replace(f,candidates=tuple(replace(c,confidence=.9) for c in f.candidates))
        self.assertEqual(1,self.choose(f).candidate_index)
        f=replace(f,points=f.points+(P((22,0,0),-1,(3,),True),))
        self.assertEqual(3,self.choose(f).candidate_index)
    def test_category_and_confidence(self):
        for c in (C(0,'PEDESTRIAN',.8,(0,0,10,10)),C(0,'VEHICLE',.09,(0,0,10,10))):
            self.assertFalse(self.choose(replace(self.frame,candidates=(c,))).observation.exists)
    def test_project_full_route_beyond_control_hint(self):
        f=replace(self.frame,points=(P((50,0,0),-1,(0,),False),))
        self.assertTrue(self.choose(f).observation.exists)
    def test_ego_yaw_and_carla_right_axis(self):
        route=Route([Point(0,y) for y in range(0,101,2)])
        e=replace(self.ego,yaw_rad=math.pi/2)
        self.assertTrue(self.choose(ego=e,route=route).observation.exists)
    def test_gt_evaluator_cannot_mutate_selection(self):
        r=dict(camera_frame=20,radar_frame=20,timestamp_s=1.,selection=asdict(self.choose()))
        original=copy.deepcopy(r)
        g=dict(frame=20,timestamp_s=1.,bbox=(0,0,10,10),visibility='VISIBLE',longitudinal_gt_gap_m=20.,gt_longitudinal_relative_speed_mps=-2.)
        _,a=evaluate_sensor_leads([r],{20:g})
        _,b=evaluate_sensor_leads([r],{20:dict(g,longitudinal_gt_gap_m=1.)})
        self.assertEqual(original,r);self.assertNotEqual(a['gap'],b['gap'])
    def test_adapter_whitelist_same_frame_sensor_context_no_gt_access(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from types import SimpleNamespace as NS
        from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
        from test_m3_gap_velocity_shadow import GapVelocityShadowTests
        fixture=GapVelocityShadowTests();fixture.setUp()
        a=dict(fixture.a,camera_sensor_id='camera',radar_sensor_id='radar',status='SUCCESS',reason=None)
        with TemporaryDirectory() as d:
            adapter=M3DetectorAdapter(Path(d)/'sensors',Path(d)/'front',association=True,gap_shadow=True,sensor_lead_shadow=True)
            adapter.association=NS(records=lambda:(a,))
            adapter.gt_frames=None  # Any accidental evaluator read would fail.
            adapter.front_configs=(None,NS(mounting=IDENTITY_MOUNT))
            adapter.sensor_lead_route=self.route;adapter.sensor_lead_lane_half_width=1.75
            adapter.sensor_lead_corners=self.corners
            ego=replace(self.ego,stamp=replace(self.stamp,frame=10))
            adapter.consume_sensor_lead(ego,SimulationClock(1.,10))
            adapter.consume_sensor_lead(ego,SimulationClock(1.,10))
            self.assertEqual(1,len(adapter.sensor_lead_rows))
            self.assertTrue(adapter.sensor_lead_rows[0]['selection']['observation']['stamp']['valid'])
            timing=adapter.sensor_lead_rows[0]['timing']
            self.assertEqual(10,timing['source_frame'])
            self.assertLessEqual(timing['assembly_start_monotonic_s'],timing['assembled_monotonic_s'])
            self.assertIsNone(timing['detector_produced_monotonic_s'])
            self.assertEqual(timing,adapter.latest_sensor_lead_timing)


class MinimumSupportTests(SensorLeadTests):
    def test_support_boundary(self):
        for n in (5,6,7):
            f=replace(self.frame,points=(P((22,0,0),-1,(0,),False),)*n)
            r=self.choose(f,minimum_support=6)
            self.assertEqual(n>=6,r.observation.exists)
            self.assertTrue(r.observation.stamp.valid)
    def test_near_rejected_far_selected(self):
        f=replace(self.frame,candidates=self.frame.candidates+(C(1,'VEHICLE',.8,(0,0,10,10)),),
            points=(P((12,0,0),-1,(0,),True),)*5+(P((22,0,0),-1,(1,),True),)*6)
        r=self.choose(f,minimum_support=6)
        self.assertEqual(1,r.candidate_index)
        self.assertEqual(5,r.diagnostics['support_rejected'][0]['supporting_point_count'])
    def test_failure_before_support(self):
        r=self.choose(replace(self.frame,radar=None),minimum_support=6)
        self.assertFalse(r.observation.stamp.valid)
        self.assertEqual('MISSING_RADAR_FRAME',r.diagnostics['reason'])
