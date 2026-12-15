"""Next-snapshot cache, real project core and SR stop wiring, all offline doubles."""
from dataclasses import replace
import json
from pathlib import Path
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from autonomy.adapters.scenario_bridge import ScenarioCoreBridge
from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.adapters.scenario_runtime import prepare_xosc
from autonomy.adapters.scenario_termination import FollowTermination
from autonomy.sensor_contract import SimulationClock, EgoEstimate
from autonomy.m2_readiness import brake_candidate
from test_scenario_actuation import ScenarioActuationTests, API

ROOT=Path(__file__).resolve().parents[1]


class Resume18Tests(unittest.TestCase):
    def setUp(self):
        self.f=ScenarioActuationTests();self.f.setUp()
        self.b=self.f.create();self.w=self.f.world;self.b.arm('explicit-test')
        self.loop=None
    def tearDown(self):
        if self.loop:self.loop.close('OFFLINE_END')
        self.f.tearDown()
    def normal(self):return self.b.step(*self.f.inputs(),ready=True)
    def clock(self,frame):
        self.w.frame=frame
        return SimulationClock(1.+(frame-20)*.05,frame)
    def inject(self,**kw):
        previous=self.w.ego.get_control
        self.w.ego.get_control=lambda:NS(**{**vars(previous()),**kw})
    def test_cached_readback_requires_next_frame_before_next_throttle(self):
        self.normal();self.assertEqual(0,self.b.evaluation.samples)
        self.assertEqual(0,self.b.normal_confirmations)
        self.b.confirm_previous(self.clock(21))
        self.assertEqual(1,self.b.normal_confirmations);self.assertEqual(1,self.b.evaluation.samples)
        self.assertEqual(20,self.b.confirmed_control['request_clock']['frame'])
        self.assertEqual(21,self.b.confirmed_control['readback_clock']['frame'])
    def test_same_frame_cannot_confirm_arm_or_allow_first_throttle(self):
        args=list(self.f.inputs(frame=19))
        with self.assertRaisesRegex(RuntimeError,'FRAME_UNCONFIRMED'):self.b.step(*args,ready=True)
        self.assertFalse(any(c.throttle for c in self.w.ego.commands))
    def mismatch(self,**kw):
        self.normal();self.inject(**kw)
        with self.assertRaises(RuntimeError):self.b.step(*self.f.inputs(frame=21),ready=True)
        self.assertEqual(1,sum(c.throttle>0 for c in self.w.ego.commands))
        self.assertEqual((0.,1.),(self.w.ego.commands[-1].throttle,self.w.ego.commands[-1].brake))
        self.assertTrue(self.b.abort_reason);self.assertTrue(self.b.readback_errors)
    def test_resume17_mismatch_is_blocked(self):self.mismatch(throttle=.9,steer=.8)
    def test_throttle_mismatch(self):self.mismatch(throttle=.3)
    def test_brake_mismatch(self):self.mismatch(brake=.3)
    def test_steer_mismatch(self):self.mismatch(steer=.1)
    def test_nonfinite(self):self.mismatch(brake=float('nan'))
    def test_handbrake(self):self.mismatch(hand_brake=True)
    def test_reverse(self):self.mismatch(reverse=True)
    def test_manual_shift(self):self.mismatch(manual_gear_shift=True)
    def test_readback_exception(self):
        self.normal()
        def fail():raise RuntimeError('READ_FAILURE')
        self.w.ego.get_control=fail
        with self.assertRaisesRegex(RuntimeError,'READ_FAILURE'):self.b.step(*self.f.inputs(frame=21),ready=True)
        self.assertEqual(1.,self.w.ego.commands[-1].brake)
    def test_snapshot_changes_during_readback(self):
        self.normal();old=self.w.ego.get_control
        def race():
            c=old();self.w.frame+=1;return c
        self.w.ego.get_control=race
        with self.assertRaisesRegex(RuntimeError,'SNAPSHOT_CHANGED'):self.b.confirm_previous(self.clock(21))
        self.assertTrue(self.b.abort_reason)
    def test_missing_frame_blocks_acceleration(self):
        self.normal()
        with self.assertRaisesRegex(RuntimeError,'CLOCK_GAP'):self.b.step(*self.f.inputs(frame=22),ready=True)
        self.assertEqual(1,sum(c.throttle>0 for c in self.w.ego.commands))
    def test_float32_precision_and_automatic_gear_are_not_false_mismatch(self):
        self.normal();self.inject(throttle=.20000000298023224,steer=-.10000000149011612,gear=1)
        self.b.confirm_previous(self.clock(21));self.assertFalse(self.b.readback_errors)
    def test_explicit_clock_origin_and_once_only(self):
        events=[];t=FollowTermination(lambda:events.append('stop'),events.append)
        self.assertIsNone(t.decision(SimulationClock(1.3,26)))
        self.assertIsNone(t.start)
        t.activate(SimulationClock(1.4,28));t.activate(SimulationClock(2.,40))
        self.assertEqual(1.4,t.start.timestamp_s)
        self.assertIsNone(t.decision(SimulationClock(18.05,361)))
        self.assertEqual('TIME_WINDOW_EXPIRED',t.decision(SimulationClock(19.4,388)))
        t.begin_stop('NORMAL_STOP_CANDIDATE',SimulationClock(19.4,388))
        t.complete(brake_confirmed=True)
        t.complete(brake_confirmed=True,error='POST_STOP_EVIDENCE_FAILURE')
        self.assertEqual(1,events.count('stop'));self.assertEqual('NOT_PASSED',t.result['status'])
    def build_loop(self):
        self.w.get_map=lambda:NS(name='Town02',get_waypoint=lambda vertex,**kw:NS(
            is_junction=False,road_id=12,lane_id=-1,lane_width=3.5,
            transform=__import__('test_scenario_actuation').transform(vertex.x)))
        self.w.get_actor=lambda identity:{3:self.w.ego,4:self.w.lead}.get(identity)
        fixture=self.f
        class Lease:
            start_clock=SimulationClock(1.3,26)
            fault=None;closed=False
            def read(lease,clock):
                if clock.frame==27:return EgoEstimate('INITIALIZING',None),None,{}
                _,e,s,_,_=fixture.inputs(speed=fixture.world.ego.speed,
                    gap=10.-fixture.world.ego.x,frame=clock.frame)
                if lease.fault=='error':raise TimeoutError('WORKER_RESPONSE_TIMEOUT')
                if lease.fault=='invalid':e=replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,valid=False)))
                if lease.fault=='stale':s=replace(s,observation=replace(s.observation,
                    stamp=replace(s.observation.stamp,timestamp_s=0.,frame=0)))
                return e,s,{}
            def close(lease):lease.closed=True;return {'errors':[]}
        self.lease=Lease();self.stops=[]
        for frame in range(20,26):
            clock=self.clock(frame);self.b.step(brake_candidate(clock),None,None,clock,{},ready=False)
        self.clock(26)  # Synthetic physical preparation ends; sensors start at1.3s.
        session=ScenarioSession('resume18-offline',self.w,lambda:self.w,ROOT,Path(self.f.tmp.name)/'session',
            lambda *args:self.lease,live_boundary_factory=lambda *args:self.b,
            actuation_approved=True,requested_speed_mps=10/3.6,follow_complete=lambda:self.stops.append('SR_STOP'))
        with patch('autonomy.adapters.scenario_session.load_stationary_lead_bridge',
            return_value=ScenarioCoreBridge(self.f.route,wheelbase_m=2.86,max_steer_rad=1.22,requested_speed_mps=10/3.6)):
            self.loop=session.claim(self.w.ego)
        for frame in range(26,29):self.clock(frame);self.loop.step()
        self.assertEqual(1.4,self.loop.normal_start.timestamp_s)
        return self.loop
    def test_real_project_loop_timeout_then_verified_brake_single_stop(self):
        loop=self.build_loop()
        for frame in range(29,389):
            self.clock(frame);loop.step()
            if frame==361:self.assertIsNone(loop.termination.request)
        self.assertEqual('TIME_WINDOW_EXPIRED',loop.termination.request['reason'])
        self.assertEqual([],self.stops)
        self.clock(389);loop.step()
        self.assertEqual(['SR_STOP'],self.stops);self.assertEqual('NOT_PASSED',loop.termination.result['status'])
        self.assertTrue(loop.termination.result['brake_confirmed'])
        loop.close();self.assertEqual(['SR_STOP'],self.stops);self.assertTrue(self.lease.closed)
    def test_actual_stop_criteria_early_candidate_then_confirmed_terminal_brake(self):
        loop=self.build_loop()
        for frame in range(29,85):
            self.w.ego.x=min((frame-28)*.35,7.);self.w.ego.speed=1. if frame<49 else .1
            self.clock(frame);loop.step()
            if loop.termination.result:break
        self.assertEqual('NORMAL_STOP_CANDIDATE',loop.termination.result['status'])
        self.assertLess(loop.termination.result['elapsed_follow_s'],18.)
        self.assertEqual(['SR_STOP'],self.stops);self.assertEqual(self.b.normal_requests,self.b.normal_confirmations)
        loop.close();self.assertEqual('PASS',self.f.finish()['status'])
    def test_sensor_failure_latches_brake_and_completes_not_passed(self):
        loop=self.build_loop();self.lease.fault='invalid';self.clock(29);loop.step()
        self.assertIn('SAFETY_ABORT',loop.termination.request['reason'])
        self.assertEqual(1.,self.w.ego.commands[-1].brake)
        self.clock(30);loop.step();self.assertEqual(['SR_STOP'],self.stops)
        self.assertEqual('NOT_PASSED',loop.termination.result['status'])
    def test_stale_sensor_abort(self):
        loop=self.build_loop();self.lease.fault='stale';self.clock(29);loop.step()
        self.assertIn('SAFETY_ABORT',loop.termination.request['reason'])
        self.clock(30);loop.step();self.assertEqual('NOT_PASSED',loop.termination.result['status'])
    def test_safety_brake_unconfirmed_cannot_pass_or_retry(self):
        loop=self.build_loop();self.lease.fault='error';self.clock(29);loop.step()
        self.inject(brake=0.);self.clock(30);loop.step()
        self.assertFalse(loop.termination.result['brake_confirmed'])
        self.assertEqual('NOT_PASSED',loop.termination.result['status']);self.assertEqual(['SR_STOP'],self.stops)
    def test_readback_mismatch_reaches_project_stop_without_next_acceleration(self):
        loop=self.build_loop();before=sum(c.throttle>0 for c in self.w.ego.commands)
        self.inject(throttle=.9,steer=.8);self.clock(29);loop.step()
        self.assertIn('READBACK_VALUE_MISMATCH',loop.termination.request['reason'])
        self.assertEqual(before,sum(c.throttle>0 for c in self.w.ego.commands))
        self.clock(30);loop.step()
        self.assertEqual(['SR_STOP'],self.stops);self.assertFalse(loop.termination.result['brake_confirmed'])
    def test_late_collision_cannot_be_hidden_by_successful_brake_readback(self):
        loop=self.build_loop();self.lease.fault='error';self.clock(29);loop.step()
        self.w.sensors[0].callback(NS(frame=30,timestamp=1.5,other_actor=NS(id=4)))
        self.clock(30);loop.step()
        self.assertTrue(loop.termination.result['brake_confirmed'])
        self.assertIn('COLLISION',loop.termination.result['error'])
        self.assertEqual('NOT_PASSED',loop.termination.result['status'])
    def test_termination_record_failure_still_requests_brake(self):
        loop=self.build_loop();self.lease.fault='error'
        def fail(row):raise OSError('DISK_FULL')
        loop.termination.record=fail
        self.clock(29)
        with self.assertRaisesRegex(OSError,'DISK_FULL'):loop.step()
        self.assertEqual((0.,1.),(self.w.ego.commands[-1].throttle,self.w.ego.commands[-1].brake))
    def test_run_copy_holds_all_three_legacy_end_paths_and_preserves_original(self):
        original=(ROOT/'config/scenarios/m4_town02_stationary_lead.xosc').read_bytes()
        tree=ET.parse(prepare_xosc(ROOT,self.f.tmp.name,'offline18',follow_window=True))
        self.assertEqual([],tree.findall('.//SimulationTimeCondition[@value="18"]'))
        self.assertEqual(3,len(tree.findall('.//ParameterCondition')))
        self.assertEqual('0',tree.find('.//SimulationTimeCondition').get('value'))
        self.assertEqual(original,(ROOT/'config/scenarios/m4_town02_stationary_lead.xosc').read_bytes())


if __name__=='__main__':unittest.main()
