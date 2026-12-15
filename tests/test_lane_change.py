"""Synthetic poses/coverage only: command plumbing, never closed-loop driving PASS."""
from dataclasses import replace
import copy
import json
import math
from pathlib import Path
import sys
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.lane_change_route import extract_pair, load_plan
from autonomy.lane_change import (LaneChangeCoordinator, LaneChangeObservation, SectorObservation,
                                  ObservationState as O, Phase, assess_safety)
from autonomy.types import (EgoState, Point, Stamp, Source, WorldState, RouteProgress,
                            TrafficSignalObservation, Signal)


class LaneChangeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT/'config/m3_lane_change_town06.json').read_text())
        cls.xml = (ROOT/cls.config['map_evidence']['excerpt']).read_bytes()
        cls.plan = load_plan(cls.config, cls.xml)

    def world(self, s, frame, *, speed=10/3.6, point=None, yaw=None):
        p, h, _ = self.plan.pose(s)
        stamp = Stamp(Source.MOCK, frame*.05, frame, True)
        ego = EgoState(point or p, speed, h if yaw is None else yaw, stamp)
        return WorldState(ego, None, TrafficSignalObservation(False, Signal.UNKNOWN, None, stamp),
                          RouteProgress(p, 0., False, stamp), stamp)

    def clear(self, frame):
        return LaneChangeObservation(self.plan.target_key, tuple(
            SectorObservation(k, O.CLEAR, Stamp(Source.MOCK, frame*.05, frame, True),
                              True, self.plan.horizon_s, 'explicit_synthetic_free_space')
            for k in ('TARGET_FRONT', 'SIDE', 'TARGET_REAR')), 'SYNTHETIC_TEST')

    def arm(self):
        c = LaneChangeCoordinator(self.plan, offline_synthetic=True)
        self.assertEqual(c.step(self.world(40, 1), self.clear(1)).phase, Phase.PREPARE)
        gate = c.step(self.world(60, 2), self.clear(2))
        self.assertEqual(gate.phase, Phase.SAFETY_CHECK)
        self.assertEqual(gate.command.brake, 1.)
        self.assertEqual(c.step(self.world(60, 3), self.clear(3)).phase, Phase.EXECUTE)
        return c

    def test_real_map_pair_direction_and_corridor(self):
        self.assertEqual(self.plan.target_key, (40, -4, 0))
        self.assertEqual(self.plan.pair['from_bounds'], (0., 3.5))
        self.assertEqual(self.plan.pair['to_bounds'], (-3.5, 0.))
        self.assertEqual(self.plan.pair['marking'], 'broken/both')
        for s, t in ((40, 1.75), (70, 1.75), (120, -1.75), (170, -1.75)):
            p, yaw, k = self.plan.pose(s)
            actual_s, actual_t = self.plan.coordinates(p)
            self.assertAlmostEqual(actual_s, s)
            self.assertAlmostEqual(actual_t, t)
            self.assertAlmostEqual(k, 0.)
        # Independent OpenDRIVE XY anchor: x=x0+s*cos(h)-t*sin(h).
        self.assertAlmostEqual(self.plan.pose(40)[0].y_m, -237.583107612, places=5)

    def test_nominal_continuity_curvature_and_whole_body(self):
        route = self.plan.route()
        self.assertEqual(len(route.points), 261)
        self.assertGreater(route.length, 130.)
        previous_yaw = None
        max_k = 0.
        for i in range(1301):
            p, yaw, k = self.plan.pose(40+i*.1)
            self.assertTrue(self.plan.body_inside(p, yaw))
            max_k = max(max_k, abs(k))
            if previous_yaw is not None:
                self.assertLess(abs(yaw-previous_yaw), .0025)
            previous_yaw = yaw
        self.assertLess(max_k, .009)
        self.assertLess(max_k*self.plan.speed_mps**2, .07)
        for s in (70., 120.):
            left, right = self.plan.pose(s-1e-5), self.plan.pose(s+1e-5)
            self.assertLess(abs(left[1]-right[1]), 1e-9)
            self.assertLess(abs(left[2]-right[2]), 1e-7)

    def test_invalid_map_topology_direction_marking_and_grade(self):
        for kind in ('solid', 'forbidden', 'reverse', 'non_driving', 'junction', 'curve', 'grade', 'lane_loss'):
            with self.subTest(kind=kind):
                root = ET.fromstring(self.xml); road = root.find('road')
                lane = road.find("lanes/laneSection/right/lane[@id='-3']")
                if kind == 'solid': lane.find('roadMark').set('type', 'solid')
                if kind == 'forbidden': lane.find('roadMark').set('laneChange', 'none')
                if kind == 'reverse': lane.find('userData/vectorLane').set('travelDir', 'backward')
                if kind == 'non_driving': lane.set('type', 'shoulder')
                if kind == 'junction': road.set('junction', '1')
                if kind == 'curve': road.find('planView/geometry/line').tag = 'arc'
                if kind == 'grade': road.find('elevationProfile/elevation').set('b', '.02')
                if kind == 'lane_loss': ET.SubElement(road.find('lanes'), 'laneSection', s='100')
                with self.assertRaises(ValueError): extract_pair(ET.tostring(root), 40, -3, -4)
        for a, b in ((-3, -5), (-3, 3), (-2, -3)):
            with self.assertRaises(ValueError): extract_pair(self.xml, 40, a, b)

    def test_reject_abrupt_or_wide_body_and_config_hash(self):
        with self.assertRaises(ValueError): replace(self.plan, change_end_s=75.)
        wide = tuple((x, y*3, z) for x, y, z in self.plan.body_corners)
        with self.assertRaises(ValueError): replace(self.plan, body_corners=wide)
        with self.assertRaises(ValueError): load_plan(self.config, self.xml+b' ')
        config = copy.deepcopy(self.config); config['controller'] = 'near_target_rise_throttle'
        with self.assertRaises(ValueError): load_plan(config, self.xml)
        with self.assertRaises(ValueError): replace(self.plan, speed_mps=35/3.6)

    def test_default_live_not_ready_even_with_clear_fixture(self):
        c = LaneChangeCoordinator(self.plan)
        world = self.world(40, 1)
        # Default rejects MOCK ego as well as any fabricated live clearance.
        stamp = replace(world.stamp, source=Source.SENSOR)
        world = replace(world, stamp=stamp, ego=replace(world.ego, stamp=stamp),
                        signal=replace(world.signal, stamp=stamp), route=replace(world.route, stamp=stamp))
        result = c.step(world, self.clear(1))
        self.assertEqual(result.safety, 'NOT_READY')
        self.assertEqual(result.command.throttle, 0.)
        self.assertEqual(result.command.brake, 1.)
        self.assertNotEqual(result.phase, Phase.EXECUTE)

    def test_block_risk_unknown_ambiguous_stale_and_incomplete_coverage(self):
        base = self.clear(1)
        cases = [(None, 'UNKNOWN'), (replace(base, sectors=()), 'UNKNOWN')]
        for state, expected in ((O.OCCUPIED, 'HAZARD'), (O.UNKNOWN, 'UNKNOWN'), (O.INVALID, 'INVALID')):
            for index in range(3):
                items = list(base.sectors); items[index] = replace(items[index], state=state)
                cases.append((replace(base, sectors=tuple(items)), expected))
        for kwargs, expected in (({'coverage_complete': False}, 'UNKNOWN'),
                                 ({'assessed_horizon_s': 0.}, 'UNKNOWN'),
                                 ({'stamp': Stamp(Source.MOCK, 0., 0, True)}, 'STALE'),
                                 ({'stamp': Stamp(Source.GROUND_TRUTH, .05, 1, True)}, 'INVALID')):
            cases.append((replace(base, sectors=(replace(base.sectors[0], **kwargs),)+base.sectors[1:]), expected))
        for obs, expected in cases:
            with self.subTest(expected=expected, obs=obs):
                c = LaneChangeCoordinator(self.plan, offline_synthetic=True)
                result = c.step(self.world(40, 1), obs)
                self.assertEqual(result.safety, expected)
                self.assertEqual(result.command.throttle, 0.)
                self.assertEqual(result.command.brake, 1.)
                self.assertNotEqual(result.phase, Phase.EXECUTE)
                self.assertAlmostEqual(self.plan.coordinates(result.motion_target.target)[1], 1.75)

    def test_prescribed_pose_flow_through_real_behavior_controller_and_endpoint(self):
        c = LaneChangeCoordinator(self.plan, offline_synthetic=True)
        phases = set(); frame = 0; steers = []
        # Prescribed poses IGNORE output dynamics. This proves data flow only.
        for i in range(937):
            frame += 1; s = min(169.8, 40+i*self.plan.speed_mps*.05)
            result = c.step(self.world(s, frame), self.clear(frame))
            phases.add(result.phase); steers.append(result.command.steer)
            self.assertEqual(result.command.stamp.frame, frame)
        for phase in (Phase.PREPARE, Phase.SAFETY_CHECK, Phase.EXECUTE, Phase.SETTLE, Phase.COMPLETE):
            self.assertIn(phase, phases)
        self.assertTrue(any(abs(s) > .001 for s in steers))
        self.assertEqual(result.command.throttle, 0.)
        self.assertEqual(result.command.brake, 1.)
        self.assertIn('endpoint_limit', result.motion_target.reasons)
        self.assertEqual(c.controller.integral_policy, 'baseline')
        self.assertEqual(c.controller.output_policy, 'baseline')

    def test_hazard_mid_change_brakes_retains_path_and_latches(self):
        c = self.arm(); obs = self.clear(4)
        obs = replace(obs, sectors=(replace(obs.sectors[0], state=O.OCCUPIED),)+obs.sectors[1:])
        out = c.step(self.world(85, 4), obs)
        self.assertEqual(out.phase, Phase.HAZARD_STOP)
        self.assertEqual(out.command.brake, 1.)
        self.assertEqual(out.command.throttle, 0.)
        self.assertNotEqual(out.command.steer, 0.)
        self.assertTrue(out.motion_target.stop_required)
        self.assertFalse(out.control_target.stop_required)
        out2 = c.step(self.world(85, 5, speed=0.), self.clear(5))
        self.assertEqual(out2.phase, Phase.HAZARD_STOP)
        self.assertEqual(out2.command.brake, 1.)

    def test_stale_mid_change_boundary_and_clock_faults(self):
        for mode in ('stale', 'body', 'clock', 'gt_ego', 'wrong_direction'):
            with self.subTest(mode=mode):
                c = self.arm(); world = self.world(85, 4); obs = self.clear(4)
                if mode == 'stale': obs = self.clear(3)
                if mode == 'body': world = replace(world, ego=replace(world.ego, position=Point(210., -260.)))
                if mode == 'clock': world = self.world(85, 7); obs = self.clear(7)
                if mode == 'gt_ego': world = replace(world, ego=replace(world.ego, stamp=replace(world.ego.stamp, source=Source.GROUND_TRUTH)))
                if mode == 'wrong_direction': world = replace(world, ego=replace(world.ego, yaw_rad=math.pi))
                out = c.step(world, obs)
                self.assertEqual(out.phase, Phase.FAULT_STOP)
                self.assertEqual(out.command.throttle, 0.)
                self.assertEqual(out.command.brake, 1.)

    def test_no_complete_without_target_body_alignment_and_hold(self):
        c = self.arm()
        out = c.step(self.world(120, 4), self.clear(4))
        self.assertEqual(out.phase, Phase.SETTLE)
        # One pose at settle station is insufficient; need a continuous one-second hold.
        out = c.step(self.world(145, 5), self.clear(5))
        self.assertEqual(out.phase, Phase.SETTLE)
        for f in range(6, 27): out = c.step(self.world(145, f), self.clear(f))
        self.assertEqual(out.phase, Phase.COMPLETE)
        c = self.arm()
        out = c.step(self.world(165, 4, yaw=.1), self.clear(4))
        self.assertEqual(out.phase, Phase.FAULT_STOP)

    def test_sensor_ego_provider_output_reused_without_gt(self):
        from test_m2_localization import measurements
        from autonomy.localization import SensorEgoProvider, TimingPolicy
        from autonomy.sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
        from autonomy.sensor_contract import SimulationClock
        provider = SensorEgoProvider(MapGeoReference(0, 0, 'synthetic', PROFILE),
                                     PlanarMount(), TimingPolicy(.1, .1))
        c = LaneChangeCoordinator(self.plan, offline_synthetic=True)
        for frame in (1, 2):
            p, yaw, _ = self.plan.pose(40+(frame-1)*.1)
            estimate = provider.update(*measurements(frame, frame*.05, p, yaw), SimulationClock(frame*.05, frame))
        self.assertEqual(estimate.status, 'READY')
        self.assertEqual(estimate.ego.stamp.source, Source.DERIVED)
        out = c.step(replace(self.world(40.1, 2), ego=estimate.ego), self.clear(2))
        self.assertEqual(out.phase, Phase.PREPARE)
        self.assertGreater(out.command.throttle, 0.)
        self.assertEqual(out.command.stamp.frame, 2)

    def test_generator_config_and_source_checks(self):
        sys.path.insert(0, str(ROOT/'tools'))
        from check_lane_change_offline import inspect
        result = inspect(self.config)
        saved = json.loads((ROOT/'config/m3_lane_change_town06_route.json').read_text())
        self.assertEqual(result['route'], saved['route'])
        self.assertEqual(result['actual'], 'NOT_RUN')
        self.assertEqual(result['perception'], 'NOT_READY')


if __name__ == '__main__':
    unittest.main()
