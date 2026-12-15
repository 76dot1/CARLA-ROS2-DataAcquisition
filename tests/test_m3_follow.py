from dataclasses import replace
import unittest
from autonomy.behavior import BehaviorConfig
from autonomy.controller import Controller
from autonomy.m3_follow import SensorFollowControl, TIMING
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.sensor_contract import MeasurementOrigin,SimulationClock
from autonomy.route import Route
from autonomy.types import EgoState,Point,Source,Stamp,LeadVehicleObservation

class FollowTests(unittest.TestCase):
    def setUp(self):
        self.stamp=Stamp(Source.DERIVED,1.,20,True)
        self.ego=EgoState(Point(0,0),5.5,0,self.stamp)
        raw=replace(self.stamp,source=Source.SENSOR)
        self.selection=LeadSelection(LeadVehicleObservation(True,True,8.,-1.3,self.stamp),
            ObservationEvidence((MeasurementOrigin('camera',raw),MeasurementOrigin('radar',raw)),True),1,(0,0,10,10),{})
        self.control=SensorFollowControl(Route([Point(0,0),Point(90,0)]),Controller())
        self.clock=SimulationClock(1.,20)
    def test_fresh_lead_follow_and_controller_response(self):
        command,r=self.control.step(self.ego,self.selection,self.clock)
        self.assertEqual('FOLLOW',r['behavior']);self.assertAlmostEqual(5/1.5,r['target']['speed_mps'])
        self.assertGreater(command.brake,0);self.assertEqual(0,command.throttle)
        self.assertIs(self.selection.observation,self.control.world.lead)
    def test_valid_absence_cruise(self):
        lead=replace(self.selection.observation,exists=False,on_route=False,gap_m=None,relative_speed_mps=None)
        _,r=self.control.step(self.ego,replace(self.selection,observation=lead),self.clock)
        self.assertEqual('CRUISE',r['behavior']);self.assertEqual('VALID_ABSENCE',r['observation_status'])
    def test_stale_safe_latched_never_absence(self):
        ego=replace(self.ego,stamp=replace(self.stamp,timestamp_s=1.3,frame=26))
        command,r=self.control.step(ego,self.selection,SimulationClock(1.3,26))
        self.assertEqual('INVALID',r['observation_status']);self.assertEqual(1,command.brake)
        _,r=self.control.step(self.ego,self.selection,self.clock)
        self.assertEqual('EMERGENCY_STOP',r['behavior']);self.assertIsNotNone(r['abort_reason'])
    def test_failure_safe(self):
        s=replace(self.selection,evidence=replace(self.selection.evidence,coverage_valid=False,invalid_reason='RADAR_FAILURE'))
        c,r=self.control.step(self.ego,s,self.clock)
        self.assertEqual(1,c.brake);self.assertEqual('INVALID',r['observation_status'])
    def test_gt_inputs_rejected(self):
        with self.assertRaises(TypeError):self.control.step(replace(self.ego,stamp=replace(self.stamp,source=Source.GROUND_TRUTH)),self.selection,self.clock)
        with self.assertRaises(TypeError):self.control.step(self.ego,{'gt_gap':8},self.clock)
        s=replace(self.selection,observation=replace(self.selection.observation,stamp=replace(self.stamp,source=Source.GROUND_TRUTH)))
        _,r=self.control.step(self.ego,s,self.clock);self.assertEqual('NON_SENSOR_LEAD_LINEAGE',r['abort_reason'])
    def test_reuse_original_observation_stamp(self):
        for t,f in [(1.,20),(1.05,21)]:
            e=replace(self.ego,stamp=replace(self.stamp,timestamp_s=t,frame=f))
            _,r=self.control.step(e,self.selection,SimulationClock(t,f))
            self.assertEqual('FOLLOW',r['behavior']);self.assertEqual(20,r['observation']['stamp']['frame'])
    def test_startup_wait_then_timeout(self):
        c,r=self.control.step(self.ego,None,self.clock)
        self.assertEqual('WAITING',r['observation_status']);self.assertEqual(1,c.brake)
        e=replace(self.ego,stamp=replace(self.stamp,timestamp_s=1.3,frame=26))
        _,r=self.control.step(e,None,SimulationClock(1.3,26));self.assertEqual('MISSING_LEAD_OBSERVATION',r['abort_reason'])
    def test_existing_rule_not_tuned_and_transition(self):
        self.assertEqual((3,1.5,2),(BehaviorConfig().standstill_gap_m,BehaviorConfig().time_headway_s,BehaviorConfig().deceleration_mps2))
        self.assertEqual(.25,TIMING.max_age_s)
        far=replace(self.selection,observation=replace(self.selection.observation,gap_m=12))
        _,a=self.control.step(self.ego,far,self.clock);_,b=self.control.step(self.ego,self.selection,self.clock)
        self.assertEqual(('CRUISE','FOLLOW'),(a['behavior'],b['behavior']))


class FollowRunnerTests(unittest.TestCase):
    def test_runner_routes_behavior_command_to_vehicle_before_evaluation(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from types import SimpleNamespace as NS
        from unittest.mock import patch
        from test_m3_single_lead import FakeAdapter,FakeControl
        from autonomy.m3_detector_run import drive_shadow
        from autonomy.m3_sensor_lead import LeadSelection
        class Adapter(FakeAdapter):
            follow_control=True
            sensor_lead_shadow=True
            def __init__(self):
                super().__init__();self.provider=NS(update=lambda g,i,c:FakeControl().step(g,i,c).decision)
                self.gt_frames={};self.latest_sensor_lead=None
            def configure_sensor_lead(self,route):pass
            def consume_sensor_lead(self,ego,clock):
                if ego is None:return
                raw=replace(ego.stamp,source=Source.SENSOR)
                obs=LeadVehicleObservation(True,True,12. if clock.frame<50 else 8.,-1.,ego.stamp)
                self.latest_sensor_lead=LeadSelection(obs,ObservationEvidence((MeasurementOrigin('camera',raw),MeasurementOrigin('radar',raw)),True),0,(0,0,1,1),{})
            def evaluation_snapshot(self):
                assert len(self.commands)==self.frame
                self.gt_frames[self.frame]=dict(longitudinal_gt_gap_m=999.,ego_gt_speed_mps=4.,lead_gt_speed_mps=3.,gt_longitudinal_relative_speed_mps=-1.)
                return super().evaluation_snapshot()
        adapter=Adapter()
        with TemporaryDirectory() as d,patch('autonomy.m3_detector_run.ReadinessGate',return_value=NS(accept=lambda estimate,clock:estimate)):
            result,rows=drive_shadow(adapter,dict(route=[dict(x_m=0,y_m=0,z_m=0),dict(x_m=90,y_m=0,z_m=0)]),Path(d)/'run',None,None,None,sleep=lambda _:None)
        self.assertEqual([],result['errors']);self.assertEqual('COMPLETED_WINDOW',result['status'])
        active=[r['follow'] for r in rows if r.get('follow')]
        times=[r['timing']['control_consumed_monotonic_s'] for r in active]
        self.assertEqual(sorted(times),times)
        self.assertTrue(all(isinstance(t,float) for t in times))
        self.assertIn('CRUISE',[r['behavior'] for r in active]);self.assertIn('FOLLOW',[r['behavior'] for r in active])
        self.assertTrue(any(r['observation']['gap_m']==8 and r['target']['speed_mps']<20/3.6 for r in active))
