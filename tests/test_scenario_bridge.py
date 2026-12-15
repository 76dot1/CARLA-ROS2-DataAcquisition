from dataclasses import replace
from pathlib import Path
import importlib.util
import unittest

from autonomy.adapters.scenario_bridge import (ScenarioCoreBridge, ScenarioOwnership,
                                               require_live_integration, load_stationary_lead_bridge)
from autonomy.controller import Controller
from autonomy.m3_follow import SensorFollowControl
from autonomy.m3_sensor_lead import LeadSelection
from autonomy.m3_world import ObservationEvidence
from autonomy.route import Route
from autonomy.sensor_contract import EgoEstimate, MeasurementOrigin, SimulationClock
from autonomy.types import EgoState, Point, Source, Stamp, LeadVehicleObservation


class ScenarioBridgeTests(unittest.TestCase):
    def setUp(self):
        self.route = Route([Point(0, 0), Point(90, 0)])
        self.bridge = ScenarioCoreBridge(self.route, wheelbase_m=2.86, max_steer_rad=1.22)
        self.bridge.start()

    def inputs(self, frame=20, speed=2., gap=8.):
        time = 1.+(frame-20)*.05
        stamp = Stamp(Source.DERIVED, time, frame, True)
        raw = replace(stamp, source=Source.SENSOR)
        previous = replace(raw,timestamp_s=time-.05,frame=frame-1)
        estimate = EgoEstimate('READY', EgoState(Point(0,0), speed, 0., stamp),
                               (MeasurementOrigin('gnss', previous), MeasurementOrigin('imu', previous),
                                MeasurementOrigin('gnss', raw), MeasurementOrigin('imu', raw)))
        selection = LeadSelection(LeadVehicleObservation(True, True, gap, -speed, stamp),
            ObservationEvidence((MeasurementOrigin('rgb', raw), MeasurementOrigin('radar', raw)), True),
            1, (0,0,10,10), {})
        return estimate, selection, SimulationClock(time, frame)

    def test_existing_core_commands_and_world_unchanged(self):
        reference = SensorFollowControl(self.route, Controller(2.86, 1.22))
        for frame, speed, gap in [(20,2.,12.),(21,3.,8.),(22,1.,4.),(23,.1,3.)]:
            estimate, selection, clock = self.inputs(frame, speed, gap)
            expected, _ = reference.step(estimate.ego, selection, clock)
            actual, info = self.bridge.observe(estimate, selection, clock)
            self.assertEqual(expected, actual)
            self.assertEqual(reference.world, self.bridge.follow.world)
            self.assertFalse(info['applied'])
        self.assertEqual(1., actual.brake)

    def test_stale_lead_latches_no_resume(self):
        estimate, selection, clock = self.inputs()
        selection = replace(selection, observation=replace(selection.observation,
                         stamp=replace(selection.observation.stamp,timestamp_s=.5,frame=10)))
        command, info = self.bridge.observe(estimate, selection, clock)
        self.assertEqual(1., command.brake)
        self.assertIn('STALE',info['reason'])
        command, info = self.bridge.observe(*self.inputs(21))
        self.assertEqual(1., command.brake)
        with self.assertRaises(RuntimeError): self.bridge.start()

    def test_missing_startup_wait_then_abort(self):
        for frame in range(20, 27):
            estimate, _, clock = self.inputs(frame)
            command, info = self.bridge.observe(estimate, None, clock)
            self.assertEqual(1., command.brake)
        self.assertEqual('MISSING_LEAD_OBSERVATION',info['reason'])

    def test_invalid_and_gt_inputs_stop(self):
        for field in ['gt','stale','invalid','origins','two_origins','malformed','not_ready','nan']:
            with self.subTest(field=field):
                b=ScenarioCoreBridge(self.route,wheelbase_m=2.86,max_steer_rad=1.22);b.start()
                e,s,c=self.inputs()
                if field=='gt':e=replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,source=Source.GROUND_TRUTH)))
                if field=='stale':e=replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,timestamp_s=.9)))
                if field=='invalid':e=replace(e,ego=replace(e.ego,stamp=replace(e.ego.stamp,valid=False)))
                if field=='origins':e=replace(e,origins=())
                if field=='two_origins':e=replace(e,origins=e.origins[2:])
                if field=='malformed':e=replace(e,origins=(None,None))
                if field=='not_ready':e=replace(e,status='INITIALIZING')
                if field=='nan':e=replace(e,ego=replace(e.ego,speed_mps=float('nan')))
                command,info=b.observe(e,s,c)
                self.assertEqual(1.,command.brake);self.assertEqual('ABORTED',info['state'])

    def test_duplicate_skipped_and_wrong_time_ticks(self):
        for clock in [SimulationClock(1.,20),SimulationClock(1.1,22),SimulationClock(1.2,21)]:
            b=ScenarioCoreBridge(self.route,wheelbase_m=2.86,max_steer_rad=1.22);b.start()
            b.observe(*self.inputs())
            command,info=b.observe(*self.inputs(21)[:2],clock)
            self.assertEqual('NON_CONSECUTIVE_TICK',info['reason']);self.assertEqual(0.,command.throttle)

    def test_invalid_initial_clock_has_no_fabricated_stamp(self):
        command,info=self.bridge.observe(*self.inputs()[:2],SimulationClock(float('nan'),-1))
        self.assertIsNone(command);self.assertEqual('INVALID_CLOCK',info['reason'])

    def test_core_exception_safe_and_cleanup_idempotent(self):
        def fail(*args):raise RuntimeError('synthetic')
        self.bridge.follow.step=fail
        command,info=self.bridge.observe(*self.inputs())
        self.assertEqual('CORE_EXCEPTION:RuntimeError',info['reason']);self.assertEqual(1.,command.brake)
        seen=[]
        # Cleanup registration happens before failure in actual integration.
        b=ScenarioCoreBridge(self.route,wheelbase_m=2.86,max_steer_rad=1.22)
        b.register_sensor_cleanup('rgb',lambda: seen.append('rgb') or True)
        b.register_sensor_cleanup('radar',lambda: False)
        b.register_sensor_cleanup('gnss',fail)
        result=b.close('INTERRUPTED');self.assertEqual(result,b.close())
        self.assertEqual(['rgb'],seen);self.assertEqual(2,len(result['sensor_cleanup_errors']))
        self.assertEqual('NOT_EVALUATED',result['scenario_performance'])

    def test_timeout_not_success_and_closed_rejects_input(self):
        self.bridge.observe(*self.inputs())
        result=self.bridge.close('TIMEOUT')
        self.assertEqual('NOT_EVALUATED',result['scenario_performance'])
        with self.assertRaises(RuntimeError):self.bridge.observe(*self.inputs(21))

    def test_ownership_and_actuation_fail_closed(self):
        for policy in [replace(ScenarioOwnership(),tick='m3_runner'),replace(ScenarioOwnership(),actuation_enabled=True)]:
            with self.assertRaises(ValueError):ScenarioCoreBridge(self.route,wheelbase_m=2.86,max_steer_rad=1.22,ownership=policy)
        with self.assertRaises(RuntimeError):require_live_integration()

    def test_xosc_geometry_and_contract(self):
        path=Path(__file__).resolve().parents[1]/'scripts/check_m4_scenario.py'
        spec=importlib.util.spec_from_file_location('scenario_check',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        self.assertEqual('PASS',module.check_contract()['project_contract'])

    def test_real_config_to_core_without_actor_or_simulator(self):
        b=load_stationary_lead_bridge(Path(__file__).resolve().parents[1])
        b.start()
        e,s,c=self.inputs()
        e=replace(e,ego=replace(e.ego,position=b.follow.route.points[0],yaw_rad=3.140912482247387))
        command,info=b.observe(e,s,c)
        self.assertEqual('RUNNING',info['state'])
        self.assertEqual('baseline',b.follow.controller.integral_policy)
        self.assertEqual('baseline',b.follow.controller.output_policy)
        self.assertEqual(c.frame,command.stamp.frame)
        self.assertFalse(info['applied'])


if __name__ == '__main__':unittest.main()
