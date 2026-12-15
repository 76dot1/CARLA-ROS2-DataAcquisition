"""Offline completed-result handoff ordering; no CARLA or inference."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest.mock import patch
import unittest

from autonomy.m3_detector_run import drive_shadow
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.sensor_contract import MeasurementOrigin,SimulationClock
from autonomy.types import Source,Stamp,LeadVehicleObservation
from test_m3_single_lead import FakeAdapter,FakeControl


class HandoffTests(unittest.TestCase):
    def test_completed_result_consumed_before_next_tick_and_evaluator(self):
        class Adapter(FakeAdapter):
            follow_control=True
            sensor_lead_shadow=True
            def __init__(self):
                super().__init__()
                self.provider=NS(update=lambda g,i,c:FakeControl().step(g,i,c).decision)
                self.latest_sensor_lead=None;self.gt_frames={};self.events_order=[]
                self.pending=None
            def configure_sensor_lead(self,route):pass
            def consume_sensor_lead(self,ego=None,clock=None):
                self.events_order.append(('poll',self.frame))
                if self.pending is not None:
                    self.latest_sensor_lead=self.pending;self.pending=None
            def advance_sensors(self):
                # The preceding cycle's result must be consumed before a
                # potentially blocking advance, not after it returns.
                assert self.pending is None
                self.events_order.append(('advance',self.frame))
                return super().advance_sensors()
            def evaluation_snapshot(self):
                assert len(self.commands)==self.frame
                self.events_order.append(('evaluate',self.frame))
                self.gt_frames[self.frame]=dict(longitudinal_gt_gap_m=999.,ego_gt_speed_mps=4.,lead_gt_speed_mps=3.,gt_longitudinal_relative_speed_mps=-1.)
                raw=Stamp(Source.SENSOR,self.frame*.05,self.frame,True)
                self.pending=LeadSelection(LeadVehicleObservation(True,True,8.,-1.,replace(raw,source=Source.DERIVED)),
                    ObservationEvidence((MeasurementOrigin('camera',raw),MeasurementOrigin('radar',raw)),True),0,(0,0,1,1),{})
                return super().evaluation_snapshot()
        a=Adapter()
        with TemporaryDirectory() as d,patch('autonomy.m3_detector_run.ReadinessGate',return_value=NS(accept=lambda e,c:e)):
            result,rows=drive_shadow(a,dict(route=[dict(x_m=0,y_m=0,z_m=0),dict(x_m=90,y_m=0,z_m=0)]),Path(d)/'run',None,None,None,sleep=lambda _:None)
        self.assertEqual([],result['errors'])
        self.assertEqual('COMPLETED_WINDOW',result['status'])
        for i,(name,f) in enumerate(a.events_order):
            if name=='advance':self.assertEqual(('poll',f),a.events_order[i-1])
        active=[r for r in rows if r.get('follow') and r['follow'].get('observation')]
        self.assertTrue(active)
        for r in active:
            self.assertEqual(r['clock']['frame']-1,r['follow']['observation']['stamp']['frame'])
            self.assertAlmostEqual(.05,r['follow']['observation_age_s'])
            early=r['perception_consume']['early_cycle'];late=r['perception_consume']['pre_control']
            self.assertLessEqual(early['start_monotonic_s'],early['end_monotonic_s'])
            self.assertLessEqual(early['end_monotonic_s'],late['start_monotonic_s'])
            self.assertLessEqual(late['end_monotonic_s'],r['follow']['observation_validation_started_monotonic_s'])
            self.assertEqual(r['clock']['frame']-1,early['source_after'])

    def test_adapter_retains_history_but_latest_completed_is_control_input(self):
        from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
        from test_m3_gap_velocity_shadow import GapVelocityShadowTests
        from test_m3_sensor_lead import SensorLeadTests,IDENTITY_MOUNT
        f=GapVelocityShadowTests();f.setUp()
        s=SensorLeadTests();s.setUp()
        records=[dict(f.a,camera_frame=n,radar_frame=n,camera_timestamp_s=n*.05,radar_timestamp_s=n*.05,
                      camera_sensor_id='camera',radar_sensor_id='radar',status='SUCCESS',reason=None) for n in (10,12)]
        with TemporaryDirectory() as d:
            a=M3DetectorAdapter(Path(d)/'sensors',Path(d)/'front',association=True,sensor_lead_shadow=True)
            a.association=NS(records=lambda:records)
            a.front_configs=(None,NS(mounting=IDENTITY_MOUNT));a.sensor_lead_route=s.route
            a.sensor_lead_lane_half_width=1.75;a.sensor_lead_corners=s.corners
            a.sensor_egos.update({n:replace(s.ego,stamp=Stamp(Source.DERIVED,n*.05,n,True)) for n in (10,12)})
            a.consume_sensor_lead(None,SimulationClock(.65,13))
            self.assertEqual([10,12],[r['camera_frame'] for r in a.sensor_lead_rows])
            self.assertEqual(12,a.latest_sensor_lead.observation.stamp.frame)
            self.assertAlmostEqual(.6,a.latest_sensor_lead.observation.stamp.timestamp_s)
            a.consume_sensor_lead(None,SimulationClock(.7,14))
            self.assertEqual(2,len(a.sensor_lead_rows))
            self.assertEqual(12,a.latest_sensor_lead.observation.stamp.frame)
