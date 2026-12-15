"""B4D small adapter/evaluation checks; no CARLA or inference."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import Mock

from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
from autonomy.sensor_contract import SimulationClock
from test_m3_gap import gt_longitudinal_gap


def vec(x=0,y=0,z=0): return NS(x=x,y=y,z=z)
def pose(x):
    return NS(location=vec(x),rotation=NS(pitch=0,yaw=0,roll=0),get_forward_vector=lambda:vec(1))
def vertices(t):
    return [vec(t.location.x+x,y,z) for x in (-2,2) for y in (-1,1) for z in (0,1)]
def actor(x,speed): return NS(get_transform=lambda:pose(x),get_velocity=lambda:vec(speed))


class GapShadowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        p=Path(self.tmp.name)
        self.a=M3DetectorAdapter(p/'sensors',p/'front',association=True,gap_shadow=True)
        self.a._vehicle=NS(bounding_box=NS(get_world_vertices=vertices))
        self.a.lead=NS(bounding_box=NS(get_world_vertices=vertices))

    def test_gt_body_clearance_and_poses(self):
        r=self.a.gap_gt_record(actor(100,5.5),actor(134,4.1))
        self.assertEqual(30,r['longitudinal_gt_gap_m'])
        self.assertEqual((102,0,0),r['ego_front_bumper'])
        self.assertEqual((132,0,0),r['lead_rear_bumper'])
        self.assertEqual(134,r['lead_transform']['location_m'][0])
        self.assertEqual((5.5,4.1),(r['ego_gt_speed_mps'],r['lead_gt_speed_mps']))
        self.assertEqual(30,gt_longitudinal_gap(r['ego_world_corners'],r['lead_world_corners'],r['ego_forward']))

    def test_frame_changes_capture_actual_gap_change(self):
        self.assertEqual(29,self.a.gap_gt_record(actor(102,5.5),actor(135,4.1))['longitudinal_gt_gap_m'])

    def test_legacy_default_lead_speed_preserved(self):
        p=Path(self.tmp.name)
        old=M3DetectorAdapter(p/'sensors2',p/'front2')
        self.assertEqual(20,old.lead_kmh);self.assertFalse(old.gap_shadow)
        self.assertFalse(old.gap_safety_violation())

    def test_start_applies_fifteen_only_to_environment_lead(self):
        self.a.bridge=Mock();self.a.lead=Mock();self.a._carla=NS(VehicleControl=lambda:None,Vector3D=vec)
        self.a.start_observation(SimulationClock(timestamp_s=1.,frame=1))
        self.assertAlmostEqual(15/3.6,self.a.lead.enable_constant_velocity.call_args.args[0].x)

    def test_safety_supervisor_exact_current_frame(self):
        self.a.clock=lambda:SimulationClock(timestamp_s=1.,frame=10)
        self.a.gt_frames={9:dict(longitudinal_gt_gap_m=1,ego_gt_speed_mps=8),10:dict(longitudinal_gt_gap_m=20,ego_gt_speed_mps=5.5)}
        self.assertFalse(self.a.gap_safety_violation())
        self.a.gt_frames[10]['longitudinal_gt_gap_m']=12
        self.assertTrue(self.a.gap_safety_violation())

    def test_known_good_speed_transient_not_a_gap_violation(self):
        self.a.clock=lambda:SimulationClock(timestamp_s=1.,frame=10)
        self.a.gt_frames={10:dict(longitudinal_gt_gap_m=30,ego_gt_speed_mps=6.109466965088839)}
        self.assertFalse(self.a.gap_safety_violation())

    def test_missing_current_gt_never_reuses_old(self):
        self.a.clock=lambda:SimulationClock(timestamp_s=1.,frame=10)
        with self.assertRaises(KeyError):self.a.gap_safety_violation()

    def test_preflight_reserve(self):
        reserve=29.5-(20-15)/3.6*8
        self.assertAlmostEqual(18.38888888888889,reserve)
        self.assertGreater(reserve,12)
