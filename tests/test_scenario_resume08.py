"""Scoped BRAKE_ONLY doubles; no CARLA, RPC or model inference."""
from dataclasses import replace
from pathlib import Path
import tempfile
import unittest

from autonomy.adapters.scenario_runtime import validate_approval
from autonomy.adapters.scenario_session import ScenarioSession
from autonomy.adapters.scenario_sensors import BorrowedSensorLease
from autonomy.adapters.scenario_actuation import ScenarioActuation
from autonomy.m2_readiness import brake_candidate
from autonomy.sensor_contract import SimulationClock
from autonomy.route import Route
from autonomy.types import Point
import test_scenario_actuation as act
import test_scenario_hook as hook
from test_scenario_runtime import approved

ROOT=Path(__file__).resolve().parents[1]


class BrakeOnlyTests(unittest.TestCase):
    def test_final_boundary_forces_brake_and_rejects_ready_or_other_writer(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=act.World();w.ego.get_control=lambda:w.ego.commands[-1]
            b=ScenarioActuation(w,w.ego,w.lead,Route([Point(0,0),Point(90,0)]),tmp,
                carla_api=act.API,session_id='brake08',validate_session=lambda a:None,
                exclusive_writer_check=lambda:True,criteria=act.APPROVED_SYNTHETIC,enabled=True,brake_only=True)
            try:
                b.arm('brake08');c=SimulationClock(1.,20)
                attempted=replace(brake_candidate(c),throttle=.8,brake=0.)
                b._apply(attempted,c,'TEST_POSITIVE_INPUT')
                self.assertEqual((0.,1.),(w.ego.commands[-1].throttle,w.ego.commands[-1].brake))
                row=b.step(attempted,None,None,c,{},ready=False)
                self.assertFalse(row['normal_sensor_control']);self.assertEqual(0,b.evaluation.samples)
                w.frame=21;c=SimulationClock(1.05,21)
                with self.assertRaisesRegex(RuntimeError,'NORMAL_DRIVING_FORBIDDEN'):
                    b.step(attempted,None,None,c,{},ready=True)
                # Independent injected readback failure, not automatic recovery
                # of the production latched state after a rejected cycle.
                b.close()
                b=ScenarioActuation(w,w.ego,w.lead,Route([Point(0,0),Point(90,0)]),Path(tmp)/'second',
                    carla_api=act.API,session_id='brake08b',validate_session=lambda a:None,
                    exclusive_writer_check=lambda:True,criteria=act.APPROVED_SYNTHETIC,enabled=True,brake_only=True)
                b.arm('brake08b');w.ego.commands[-1].throttle=.3
                with self.assertRaisesRegex(RuntimeError,'READBACK_VIOLATION'):
                    b.step(attempted,None,None,c,{},ready=False)
                self.assertEqual(0.,w.ego.commands[-1].throttle)
            finally:b.close()

    def test_actual_callback_path_double_stops_sr_without_starting_core(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=hook.World();stops=[]
            s=ScenarioSession('brake08-sensors',w,lambda:w,ROOT,Path(tmp)/'run',
                lambda w,e,p:BorrowedSensorLease(w,e,p,carla_api=hook.API,project_root=ROOT,
                    session_id='brake08',backend=hook.Backend()),brake_only=True,
                diagnostic_complete=lambda:stops.append('SR_STOP'))
            loop=s.claim(w.ego)
            try:
                loop.step();w.emit();loop.step();self.assertEqual([],stops)
                w.emit();command=loop.step()
                self.assertEqual((0.,1.),(command.throttle,command.brake))
                self.assertEqual(['SR_STOP'],stops);self.assertEqual('CREATED',loop.bridge.state)
                self.assertEqual(4,len(loop.sensor_diagnostic['ego_estimate']['origins']))
                self.assertEqual('PASS',loop.sensor_diagnostic['status'])
                self.assertTrue(all(v['count']==2 for v in loop.lease.callbacks.values()))
                self.assertEqual('CURRENT_CARLA_RGB',loop.sensor_diagnostic['sensors']['live_inference']['input_kind'])
            finally:loop.close()
            self.assertTrue(all(not x.is_alive for x in w.sensors));self.assertTrue(w.ego.is_alive)

    def test_no_live_inference_never_marks_sensor_ready(self):
        from test_scenario_runtime import RuntimeTests
        fixture=RuntimeTests();fixture.setUp()
        try:
            w,lease,loop,_=fixture.prepared_loop('missing')
            stops=[];loop.session.brake_only=True;loop.session.diagnostic_complete=lambda:stops.append(1)
            loop.termination=None  # Match construction of an explicitly BRAKE_ONLY session.
            for frame in range(2,41):
                w.frame=frame;self.assertEqual(1.,loop.step().brake)
            w.frame=41
            with self.assertRaisesRegex(RuntimeError,'LIVE_INFERENCE_TIMEOUT'):loop.step()
            self.assertEqual([],stops);self.assertIsNone(loop.sensor_diagnostic)
            self.assertEqual('CLOSED',loop.bridge.state)
        finally:fixture.tearDown()

    def test_diagnostic_approval_requires_zero_motion_single_start(self):
        a=approved();a.update(scope='BRAKE_ONLY',approval_id='m4-resume08',max_server_starts=1,
            max_positive_throttle_applications=0,normal_driving_authorized=False)
        self.assertEqual(a,validate_approval(a))
        for key,value in [('max_server_starts',2),('normal_driving_authorized',True),('max_positive_throttle_applications',1)]:
            with self.assertRaisesRegex(ValueError,'BRAKE_ONLY'):validate_approval(dict(a,**{key:value}))


if __name__=='__main__':unittest.main()
