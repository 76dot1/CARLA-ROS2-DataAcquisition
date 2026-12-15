"""M2-A fixtures are synthetic sensors; no CARLA/WSL, no performance gate."""
import ast
from dataclasses import replace
import inspect
import math
from pathlib import Path
import unittest

from autonomy.ground_truth import GroundTruthObserver, GroundTruthSample
from autonomy.localization import SensorEgoProvider, TimingPolicy
from autonomy.sensor_contract import GnssMeasurement, ImuMeasurement, SimulationClock
from autonomy.sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
from autonomy.types import Point, Source, Stamp, MotionTarget, Behavior
from autonomy.route import Route
from autonomy.controller import Controller, endpoint_target


def measurements(frame=1, time=.05, position=Point(0, 0, 0), yaw=0):
    # Fixture inverse of the upstream 0.9.16 forward geolocation, origin (0,0).
    # Deliberately separate from the production projection; not measured CARLA data.
    radius_scale = 6378137.0 * .9996
    d, e = position.x_m/radius_scale, -position.y_m/radius_scale
    latitude = math.degrees(math.asin(math.sin(e)/math.cosh(d)))
    longitude = math.degrees(math.atan2(math.sinh(d), math.cos(e)))
    stamp = Stamp(Source.SENSOR, time, frame, True)
    return (GnssMeasurement('gnss', latitude, longitude, position.z_m, stamp),
            ImuMeasurement('imu', (math.pi/2-yaw) % (2*math.pi), (0., 0., 9.81), (0., 0., 0.), stamp))


class M2LocalizationTests(unittest.TestCase):
    def provider(self, mount=PlanarMount()):
        # These .2s limits are TEST FIXTURES, not adopted project thresholds.
        return SensorEgoProvider(MapGeoReference(0, 0, 'synthetic', PROFILE), mount, TimingPolicy(.2, .2))

    def setUp(self):
        self.subject = self.provider()

    def feed(self, frame=1, time=.05, position=Point(0, 0, 0), yaw=0):
        return self.subject.update(*measurements(frame, time, position, yaw), SimulationClock(time, frame))

    def test_no_state_before_two_sensor_pairs(self):
        self.assertIsNone(self.feed().ego)
        self.assertEqual(self.feed(2, .1).status, 'READY')

    def test_stationary_speed(self):
        self.feed()
        self.assertAlmostEqual(self.feed(2, .1).ego.speed_mps, 0)

    def test_horizontal_reference_point_speed_ignores_altitude(self):
        self.feed()
        result = self.feed(2, .15, Point(.3, 0, .4))
        self.assertEqual(result.status, 'READY')
        self.assertAlmostEqual(result.ego.speed_mps, 3, places=6)

    def test_original_measurement_time_and_source_preserved(self):
        self.feed()
        gnss, imu = measurements(2, .1, Point(.25, -.5))
        result = self.subject.update(gnss, imu, SimulationClock(.11, 2))
        self.assertEqual(result.ego.stamp, Stamp(Source.DERIVED, .1, 2, True))
        self.assertEqual(result.origins[-2].stamp, gnss.stamp)
        self.assertEqual(result.origins[-1].stamp, imu.stamp)
        self.assertEqual(len(result.origins), 4)  # Speed depends on BOTH pairs.
        self.assertAlmostEqual(result.ego.position.y_m, -.5)

    def test_duplicate_frame(self):
        self.feed()
        self.assertEqual(self.feed().status, 'DUPLICATE_FRAME')

    def test_out_of_order_frame_with_current_clock(self):
        self.feed(2, .1)
        result = self.subject.update(*measurements(1, .05), SimulationClock(.1, 2))
        self.assertEqual(result.status, 'OUT_OF_ORDER')

    def test_nonincreasing_measurement_timestamp(self):
        self.feed()
        self.assertEqual(self.feed(2, .05).status, 'OUT_OF_ORDER')

    def test_missing_gnss_or_imu(self):
        gnss, imu = measurements()
        for pair in ((None, imu), (gnss, None), (None, None)):
            with self.subTest(pair=pair):
                self.assertEqual(self.subject.update(*pair, SimulationClock(.05, 1)).status, 'MISSING_MEASUREMENT')

    def test_stale_measurement(self):
        self.assertEqual(self.subject.update(*measurements(), SimulationClock(1, 20)).status, 'STALE_MEASUREMENT')

    def test_recent_but_old_frame_not_relabelled(self):
        result = self.subject.update(*measurements(), SimulationClock(.1, 2))
        self.assertEqual(result.status, 'FRAME_LAG')
        self.assertIsNone(result.ego)

    def test_future_timestamp(self):
        self.assertEqual(self.subject.update(*measurements(), SimulationClock(.04, 1)).status, 'FUTURE_MEASUREMENT')

    def test_future_frame(self):
        self.assertEqual(self.subject.update(*measurements(), SimulationClock(.05, 0)).status, 'FUTURE_MEASUREMENT')

    def test_pair_timestamp_or_frame_mismatch(self):
        gnss, imu = measurements()
        for stamp in (Stamp(Source.SENSOR, .04, 1, True), Stamp(Source.SENSOR, .05, 0, True)):
            with self.subTest(stamp=stamp):
                self.assertEqual(self.subject.update(gnss, replace(imu, stamp=stamp), SimulationClock(.05, 1)).status, 'PAIR_MISMATCH')

    def test_nonfinite_sensor_values(self):
        gnss, imu = measurements()
        for bad in (float('nan'), float('inf'), float('-inf')):
            for field in ('latitude_deg', 'longitude_deg', 'altitude_m'):
                with self.subTest(field=field, bad=bad):
                    result = self.subject.update(replace(gnss, **{field: bad}), imu, SimulationClock(.05, 1))
                    self.assertEqual(result.status, 'INVALID_GNSS')
            for field, value in (('compass_rad', bad), ('acceleration_mps2', (bad, 0, 0)), ('angular_velocity_rps', (0, bad, 0))):
                with self.subTest(field=field, bad=bad):
                    self.assertEqual(self.subject.update(gnss, replace(imu, **{field: value}), SimulationClock(.05, 1)).status, 'INVALID_IMU')

    def test_invalid_stamp_and_validity(self):
        gnss, imu = measurements()
        for stamp, status in ((Stamp(Source.SENSOR, .05, True, True), 'INVALID_STAMP'),
                              (Stamp(Source.SENSOR, float('nan'), 1, True), 'INVALID_STAMP'),
                              (Stamp(Source.SENSOR, .05, 1, False), 'INVALID_MEASUREMENT')):
            with self.subTest(stamp=stamp):
                self.assertEqual(self.subject.update(replace(gnss, stamp=stamp), imu, SimulationClock(.05, 1)).status, status)

    def test_wrong_source_cannot_enter_sensor_state(self):
        gnss, imu = measurements()
        for source in (Source.GROUND_TRUTH, Source.MOCK, Source.DERIVED):
            with self.subTest(source=source):
                result = self.subject.update(replace(gnss, stamp=replace(gnss.stamp, source=source)), imu, SimulationClock(.05, 1))
                self.assertEqual(result.status, 'INVALID_SOURCE')

    def test_fault_requires_new_baseline_and_no_replay(self):
        self.feed()
        self.feed(2, .1)
        self.subject.update(None, None, SimulationClock(.1, 2))
        self.assertEqual(self.feed(2, .1).status, 'DUPLICATE_FRAME')
        self.assertEqual(self.feed(3, .15).status, 'INITIALIZING')
        self.assertEqual(self.feed(4, .2).status, 'READY')

    def test_frame_gap(self):
        self.feed()
        result = self.feed(3, .15)
        self.assertEqual(result.status, 'PAIR_GAP')
        self.assertIsNone(result.ego)

    def test_time_gap(self):
        self.feed()
        self.assertEqual(self.feed(2, .5).status, 'PAIR_GAP')

    def test_sensor_identity_change(self):
        self.feed()
        gnss, imu = measurements(2, .1)
        self.assertEqual(self.subject.update(replace(gnss, sensor_id='other'), imu, SimulationClock(.1, 2)).status, 'SENSOR_ID_CHANGED')

    def test_clock_invalid_and_regression(self):
        for clock in (SimulationClock(float('inf'), 1), SimulationClock(.1, True)):
            with self.subTest(clock=clock):
                self.assertEqual(self.subject.update(*measurements(), clock).status, 'INVALID_CLOCK')
        self.feed(2, .1)
        self.assertEqual(self.feed().status, 'CLOCK_REGRESSION')

    def test_mount_correction_before_speed(self):
        self.subject = self.provider(PlanarMount(1, 0, 2))
        self.feed(position=Point(1, 0, 2))
        result = self.feed(2, .1, Point(0, 1, 2), math.pi/2)
        self.assertAlmostEqual(result.ego.position.x_m, 0, places=6)
        self.assertAlmostEqual(result.ego.position.y_m, 0, places=6)
        self.assertAlmostEqual(result.ego.speed_mps, 0, places=5)

    def test_gt_observer_changes_do_not_change_sensor_output(self):
        providers = (self.provider(), self.provider())
        outputs = [[], []]
        for index, provider in enumerate(providers):
            truth = GroundTruthObserver()
            for frame in (1, 2, 3):
                time = frame * .05
                truth.record_truth(GroundTruthSample(Point(index*10000, 123, 0), index*99, index*2,
                                                     Stamp(Source.GROUND_TRUTH, time, frame, True)))
                outputs[index].append(provider.update(*measurements(frame, time, Point(frame*.1, 0)), SimulationClock(time, frame)))
        self.assertEqual(outputs[0], outputs[1])
        self.assertNotIn('truth', inspect.signature(SensorEgoProvider).parameters)
        self.assertFalse(hasattr(truth, 'read_ego'))

    def test_gt_and_sensor_interfaces_not_interchangeable(self):
        truth = GroundTruthSample(Point(0, 0), 0, 0, Stamp(Source.GROUND_TRUTH, .05, 1, True))
        _, imu = measurements()
        self.assertEqual(self.subject.update(truth, imu, SimulationClock(.05, 1)).status, 'INVALID_MEASUREMENT_TYPE')
        with self.assertRaises(TypeError): GroundTruthObserver().record_truth(measurements()[0])
        with self.assertRaises(ValueError): replace(truth, stamp=Stamp(Source.SENSOR, .05, 1, True))

    def test_sensor_module_import_boundary(self):
        root = Path(__file__).resolve().parents[1]/'src/autonomy'
        allowed = {'dataclasses', 'math', 'xml.etree.ElementTree', 'types', 'sensor_contract', 'sensor_coordinates'}
        for name in ('localization.py', 'sensor_contract.py', 'sensor_coordinates.py'):
            tree = ast.parse((root/name).read_text(encoding='utf-8'))
            imports = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import): imports.update(item.name for item in node.names)
                if isinstance(node, ast.ImportFrom): imports.add(node.module)
            self.assertLessEqual(imports, allowed)

    def test_route_controller_consume_ready_state_without_fake_observations(self):
        self.feed(position=Point(0, .5))
        ready = self.feed(2, .1, Point(.25, .5))
        route = Route([Point(0, 0), Point(90, 0)])
        projection = route.project(ready.ego.position)
        target = MotionTarget(route.at(projection.s+5), 20/3.6, False, Behavior.CRUISE,
                              ('m2_fixed_cruise_test',), ready.ego.stamp)
        target = endpoint_target(target, route.length-projection.s)
        command = Controller().step(ready.ego, target, .05)
        self.assertLess(command.steer, 0)
        self.assertGreater(command.throttle, 0)
        self.assertEqual(command.stamp.frame, 2)

    def test_timing_policy_requires_explicit_valid_values(self):
        with self.assertRaises(TypeError): TimingPolicy()
        for value in (0, -1, float('nan'), float('inf'), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                TimingPolicy(value, .2)
