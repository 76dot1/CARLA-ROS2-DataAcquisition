"""Synthetic contract fixtures only; timings are NOT production acceptance gates."""
from dataclasses import replace
import unittest

from autonomy.behavior import decide
from autonomy.m3_world import (AdjacentLaneObservations, AdjacentVehicleObservation,
    LaneRelation, VehicleRelation, ObservationEvidence, ObservationTimingPolicy,
    ObservationContractError, assemble_world, closing_speed_mps)
from autonomy.sensor_contract import MeasurementOrigin
from autonomy.types import (Behavior, EgoState, LeadVehicleObservation, Point,
    RouteProgress, Signal, Source, Stamp, TrafficSignalObservation, WorldState)


def fixture():
    stamp = Stamp(Source.SENSOR, 10.0, 200, True)
    def lane(side):
        return AdjacentLaneObservations(*(AdjacentVehicleObservation(
            False, side, relation, None, None, stamp) for relation in VehicleRelation))
    data = dict(ego=EgoState(Point(0, 0), 5., 0., replace(stamp, source=Source.DERIVED)),
        route=RouteProgress(Point(10, 0), .2, False, replace(stamp, source=Source.DERIVED)),
        lead=LeadVehicleObservation(False, False, None, None, stamp),
        signal=TrafficSignalObservation(False, Signal.UNKNOWN, None, stamp),
        left=lane(LaneRelation.LEFT), right=lane(LaneRelation.RIGHT),
        required_lanes=(LaneRelation.LEFT, LaneRelation.RIGHT),
        timing=ObservationTimingPolicy(.25, .15))
    names = ('ego', 'lead', 'signal', 'left.front', 'left.rear', 'left.side',
             'right.front', 'right.rear', 'right.side')
    data['required_sensor_ids'] = {n: (n + '-sensor',) for n in names}
    data['evidence'] = {n: ObservationEvidence((MeasurementOrigin(n + '-sensor', stamp),), True) for n in names}
    return data


def change_stamp(data, name, stamp):
    """Simulate an older sensor observation without changing its original stamps."""
    if '.' in name:
        lane, rel = name.split('.')
        group = data[lane]
        data[lane] = replace(group, **{rel: replace(getattr(group, rel), stamp=stamp)})
    else:
        data[name] = replace(data[name], stamp=stamp)
    proof = data['evidence'][name]
    data['evidence'][name] = replace(proof, origins=(replace(proof.origins[0], stamp=stamp),))


class M3WorldTests(unittest.TestCase):
    def assert_rejected(self, data, reason=None):
        with self.assertRaises(ObservationContractError) as caught:
            assemble_world(**data)
        if reason:
            self.assertIn(reason, caught.exception.reason)
        return caught.exception

    def test_current_lead_and_follow_compatibility(self):
        d = fixture()
        d['lead'] = replace(d['lead'], exists=True, on_route=True, gap_m=6., relative_speed_mps=-2.)
        w = assemble_world(**d)
        self.assertIs(w.lead, d['lead'])
        self.assertEqual(decide(w).behavior, Behavior.FOLLOW)
        self.assertEqual(decide(w).speed_mps, 2.)

    def test_valid_absence_cruise(self):
        w = assemble_world(**fixture())
        self.assertIsInstance(w, WorldState)
        self.assertFalse(w.lead.exists)
        self.assertFalse(w.right.rear.exists)
        self.assertEqual(decide(w).behavior, Behavior.CRUISE)

    def test_left_front_rear_and_side(self):
        d = fixture()
        d['left'] = AdjacentLaneObservations(
            replace(d['left'].front, exists=True, gap_m=12., relative_speed_mps=-1.),
            replace(d['left'].rear, exists=True, gap_m=18., relative_speed_mps=3.),
            replace(d['left'].side, exists=True, gap_m=0., relative_speed_mps=0.))
        w = assemble_world(**d)
        self.assertEqual((w.left.front.gap_m, w.left.rear.gap_m, w.left.side.gap_m), (12., 18., 0.))

    def test_right_front_rear(self):
        d = fixture()
        d['right'] = replace(d['right'],
            front=replace(d['right'].front, exists=True, gap_m=9., relative_speed_mps=2.),
            rear=replace(d['right'].rear, exists=True, gap_m=7., relative_speed_mps=4.))
        w = assemble_world(**d)
        self.assertEqual(w.right.rear.relative_speed_mps, 4.)
        self.assertEqual(w.right.front.gap_m, 9.)

    def test_signal_red(self):
        d = fixture()
        d['signal'] = replace(d['signal'], relevant=True, state=Signal.RED, stop_line_distance_m=1.)
        self.assertEqual(decide(assemble_world(**d)).behavior, Behavior.STOP_SIGNAL)

    def test_signal_green(self):
        d = fixture()
        d['signal'] = replace(d['signal'], relevant=True, state=Signal.GREEN, stop_line_distance_m=20.)
        self.assertEqual(decide(assemble_world(**d)).behavior, Behavior.CRUISE)

    def test_signal_yellow(self):
        d = fixture()
        d['signal'] = replace(d['signal'], relevant=True, state=Signal.YELLOW, stop_line_distance_m=1.)
        self.assertEqual(decide(assemble_world(**d)).behavior, Behavior.STOP_SIGNAL)

    def test_unreadable_relevant_signal_is_not_green(self):
        d = fixture()
        d['signal'] = replace(d['signal'], relevant=True)
        w = assemble_world(**d)
        self.assertTrue(w.signal.stamp.valid)
        self.assertEqual(w.signal.state, Signal.UNKNOWN)
        self.assertEqual(decide(w).behavior, Behavior.EMERGENCY_STOP)

    def test_irrelevant_signal_with_measurements_rejected(self):
        d = fixture()
        d['signal'] = replace(d['signal'], state=Signal.GREEN)
        self.assert_rejected(d, 'INCONSISTENT_ABSENCE')

    def test_invalid_signal_not_absence(self):
        d = fixture()
        change_stamp(d, 'signal', replace(d['signal'].stamp, valid=False))
        self.assert_rejected(d, 'INVALID_STALE_OR_FUTURE')

    def test_invalid_sensor_not_absence(self):
        d = fixture()
        change_stamp(d, 'right.rear', replace(d['right'].rear.stamp, valid=False))
        error = self.assert_rejected(d)
        self.assertEqual(error.slot, 'right.rear')

    def test_association_failure_preserved(self):
        d = fixture()
        d['evidence']['lead'] = replace(d['evidence']['lead'], invalid_reason='ASSOCIATION_FAILURE')
        self.assert_rejected(d, 'ASSOCIATION_FAILURE')

    def test_coverage_failure_not_free_gap(self):
        d = fixture()
        d['evidence']['right.rear'] = replace(d['evidence']['right.rear'], coverage_valid=False)
        self.assert_rejected(d, 'UNOBSERVED_COVERAGE')

    def test_missing_required_input(self):
        d = fixture()
        d['lead'] = None
        self.assert_rejected(d, 'MISSING_OR_INVALID_TYPE')

    def test_sensor_source_accepted(self):
        d = fixture()
        self.assertIs(assemble_world(**d).lead.stamp.source, Source.SENSOR)

    def test_derived_multiple_sensor_lineage(self):
        d = fixture()
        stamp = d['lead'].stamp
        older = replace(stamp, timestamp_s=9.9, frame=198)
        d['lead'] = replace(d['lead'], stamp=replace(stamp, source=Source.DERIVED))
        d['required_sensor_ids']['lead'] = ('camera', 'radar')
        d['evidence']['lead'] = ObservationEvidence((MeasurementOrigin('camera', older),
                                                   MeasurementOrigin('radar', stamp)), True)
        w = assemble_world(**d)
        self.assertEqual(dict(w.observation_evidence)['lead'].origins[0].stamp, older)
        self.assertAlmostEqual(w.observation_skew_s, .1)

    def test_gt_and_mock_output_sources_rejected(self):
        for source in (Source.GROUND_TRUTH, Source.MOCK, 'sensor'):
            with self.subTest(source=source):
                d = fixture()
                d['lead'] = replace(d['lead'], stamp=replace(d['lead'].stamp, source=source))
                self.assert_rejected(d, 'NON_SENSOR_SOURCE')

    def test_derived_gt_lineage_rejected(self):
        d = fixture()
        d['lead'] = replace(d['lead'], stamp=replace(d['lead'].stamp, source=Source.DERIVED))
        d['evidence']['lead'] = ObservationEvidence((MeasurementOrigin('lead-sensor',
            replace(d['lead'].stamp, source=Source.GROUND_TRUTH)),), True)
        self.assert_rejected(d, 'NON_SENSOR_LINEAGE')

    def test_derived_without_lineage_rejected(self):
        d = fixture()
        d['evidence']['ego'] = ObservationEvidence((), True)
        self.assert_rejected(d, 'MISSING_SENSOR_LINEAGE')

    def test_required_source_missing(self):
        d = fixture()
        d['required_sensor_ids']['lead'] = ('front-camera', 'front-radar')
        self.assert_rejected(d, 'REQUIRED_SOURCE_MISSING')

    def test_gt_ego_and_route_rejected(self):
        for slot in ('ego', 'route'):
            with self.subTest(slot=slot):
                d = fixture()
                d[slot] = replace(d[slot], stamp=replace(d[slot].stamp, source=Source.GROUND_TRUTH))
                self.assert_rejected(d)

    def test_age_allowed_preserves_original_time_frame(self):
        d = fixture()
        stamp = replace(d['lead'].stamp, timestamp_s=9.875, frame=197)
        change_stamp(d, 'lead', stamp)
        w = assemble_world(**d)
        self.assertEqual(w.lead.stamp, stamp)
        age = next(a for a in w.observation_ages if a.slot == 'lead')
        self.assertEqual((age.age_s, age.frame_lag), (.125, 3))

    def test_stale_rejected(self):
        d = fixture()
        change_stamp(d, 'lead', replace(d['lead'].stamp, timestamp_s=9.5, frame=190))
        self.assert_rejected(d, 'INVALID_STALE_OR_FUTURE')

    def test_acceptable_skew(self):
        d = fixture()
        change_stamp(d, 'signal', replace(d['signal'].stamp, timestamp_s=9.9, frame=198))
        self.assertAlmostEqual(assemble_world(**d).observation_skew_s, .1)

    def test_excessive_skew(self):
        d = fixture()
        change_stamp(d, 'signal', replace(d['signal'].stamp, timestamp_s=9.8, frame=196))
        self.assert_rejected(d, 'EXCESSIVE_TIME_SKEW')

    def test_future_time_or_frame(self):
        for kwargs in ({'timestamp_s':10.1}, {'frame':201}):
            d = fixture()
            change_stamp(d, 'lead', replace(d['lead'].stamp, **kwargs))
            self.assert_rejected(d, 'INVALID_STALE_OR_FUTURE')

    def test_stale_origin_cannot_hide_behind_fresh_derived(self):
        d = fixture()
        d['lead'] = replace(d['lead'], stamp=replace(d['lead'].stamp, source=Source.DERIVED))
        proof = d['evidence']['lead']
        d['evidence']['lead'] = replace(proof, origins=proof.origins +
            (MeasurementOrigin('old-camera', Stamp(Source.SENSOR, 9., 180, True)),))
        self.assert_rejected(d, 'INVALID_STALE_OR_FUTURE_ORIGIN')

    def test_relabelled_observation_rejected(self):
        d = fixture()
        proof = d['evidence']['lead']
        d['evidence']['lead'] = replace(proof, origins=(replace(proof.origins[0],
            stamp=Stamp(Source.SENSOR, 9.9, 198, True)),))
        self.assert_rejected(d, 'RELABELLED_MEASUREMENT')

    def test_duplicate_origin_rejected(self):
        d = fixture()
        proof = d['evidence']['ego']
        d['evidence']['ego'] = replace(proof, origins=proof.origins * 2)
        self.assert_rejected(d, 'DUPLICATE_ORIGIN')

    def test_negative_gap_rejected_front_and_rear(self):
        for relation in ('front', 'rear'):
            d = fixture()
            d['left'] = replace(d['left'], **{relation:replace(getattr(d['left'], relation),
                exists=True, gap_m=-1., relative_speed_mps=0.)})
            self.assert_rejected(d, 'INVALID_GAP_OR_SPEED')

    def test_lane_identity_and_relation_exact(self):
        for kwargs in ({'lane':LaneRelation.RIGHT}, {'lane':'left'}, {'relation':VehicleRelation.REAR}):
            d = fixture()
            d['left'] = replace(d['left'], front=replace(d['left'].front, **kwargs))
            self.assert_rejected(d, 'LANE_SLOT_MISMATCH')

    def test_side_occupancy_not_positive_longitudinal_gap(self):
        d = fixture()
        d['left'] = replace(d['left'], side=replace(d['left'].side, exists=True, gap_m=3., relative_speed_mps=0.))
        self.assert_rejected(d, 'SIDE_REQUIRES_LONGITUDINAL_OVERLAP')

    def test_front_closing_sign(self):
        self.assertEqual(closing_speed_mps(VehicleRelation.FRONT, -2.), 2.)
        self.assertEqual(closing_speed_mps(VehicleRelation.FRONT, 2.), 0.)

    def test_rear_closing_sign(self):
        self.assertEqual(closing_speed_mps(VehicleRelation.REAR, 3.), 3.)
        self.assertEqual(closing_speed_mps(VehicleRelation.REAR, -3.), 0.)

    def test_closing_invalid_input(self):
        for relation, speed in ((VehicleRelation.SIDE, 1.), ('front', 1.), (VehicleRelation.FRONT, float('nan'))):
            with self.assertRaises(ValueError):
                closing_speed_mps(relation, speed)

    def test_all_lanes_distinct(self):
        d = fixture()
        d['lead'] = replace(d['lead'], exists=True, on_route=True, gap_m=5., relative_speed_mps=-1.)
        for lane, gap in (('left', 10.), ('right', 20.)):
            d[lane] = replace(d[lane], front=replace(d[lane].front, exists=True, gap_m=gap, relative_speed_mps=0.))
        w = assemble_world(**d)
        self.assertEqual((w.lead.gap_m,w.left.front.gap_m,w.right.front.gap_m), (5.,10.,20.))

    def test_failure_does_not_return_previous_world(self):
        d = fixture()
        good = assemble_world(**d)
        d['evidence']['left.rear'] = replace(d['evidence']['left.rear'], coverage_valid=False)
        self.assert_rejected(d)
        self.assertEqual(decide(good).behavior, Behavior.CRUISE)

    def test_optional_lanes_not_implicitly_empty(self):
        d = fixture()
        d.update(left=None, right=None, required_lanes=())
        d['evidence'] = {k:v for k,v in d['evidence'].items() if '.' not in k}
        d['required_sensor_ids'] = {k:v for k,v in d['required_sensor_ids'].items() if '.' not in k}
        w = assemble_world(**d)
        self.assertIsNone(w.left)
        self.assertIsNone(w.right)

    def test_required_lane_cannot_be_omitted(self):
        d = fixture()
        d['right'] = None
        self.assert_rejected(d, 'MISSING_REQUIRED_LANE')

    def test_missing_evidence_or_requirement(self):
        for field in ('evidence', 'required_sensor_ids'):
            d = fixture()
            del d[field]['right.rear']
            self.assert_rejected(d, 'MISSING_OR_UNEXPECTED')

    def test_invalid_numeric_and_bool(self):
        for value in (float('nan'), float('inf'), True):
            d = fixture()
            d['lead'] = replace(d['lead'], exists=True, on_route=True, gap_m=value, relative_speed_mps=0.)
            self.assert_rejected(d, 'INVALID_GAP_OR_SPEED')
        d = fixture()
        d['lead'] = replace(d['lead'], exists=0)
        self.assert_rejected(d, 'INVALID_EXISTS')

    def test_absence_with_gap_rejected(self):
        d = fixture()
        d['lead'] = replace(d['lead'], gap_m=0.)
        self.assert_rejected(d, 'INCONSISTENT_ABSENCE')

    def test_invalid_ego_route_and_clock(self):
        for field, kwargs in (('ego', {'speed_mps':float('nan')}),
                              ('route', {'progress':2.}), ('route', {'target':None})):
            d = fixture()
            d[field] = replace(d[field], **kwargs)
            self.assert_rejected(d)
        d = fixture()
        d['ego'] = replace(d['ego'], stamp=replace(d['ego'].stamp, frame=True))
        self.assert_rejected(d, 'INVALID_CLOCK')

    def test_policy_requires_explicit_finite_limits(self):
        for age, skew in ((-1, 0), (0, float('nan')), (True, .1)):
            with self.assertRaises(ValueError):
                ObservationTimingPolicy(age, skew)

    def test_m2_ego_origins_can_include_previous_pair(self):
        d = fixture()
        newest = Stamp(Source.SENSOR, 10., 200, True)
        older = Stamp(Source.SENSOR, 9.95, 199, True)
        d['required_sensor_ids']['ego'] = ('gnss', 'imu')
        d['evidence']['ego'] = ObservationEvidence(tuple(MeasurementOrigin(sensor, stamp)
            for stamp in (older, newest) for sensor in ('gnss', 'imu')), True)
        self.assertEqual(assemble_world(**d).ego, d['ego'])

    def test_same_frame_conflicting_timestamp_rejected(self):
        d = fixture()
        proof = d['evidence']['ego']
        d['evidence']['ego'] = replace(proof, origins=proof.origins +
            (MeasurementOrigin('other', Stamp(Source.SENSOR, 9.9, 200, True)),))
        self.assert_rejected(d, 'ORIGIN_CLOCK_CONFLICT')

    def test_signal_distance_finite_or_unknown(self):
        for state in (Signal.GREEN, Signal.UNKNOWN):
            d = fixture()
            d['signal'] = replace(d['signal'], relevant=True, state=state, stop_line_distance_m=float('inf'))
            self.assert_rejected(d, 'INVALID_DISTANCE')

    def test_gt_evaluation_cannot_change_assembly(self):
        d = fixture()
        expected = assemble_world(**d)
        for position in (Point(1000, -2000), Point(-1000, 800)):
            gt = replace(d['ego'], position=position, stamp=replace(d['ego'].stamp, source=Source.GROUND_TRUTH))
            self.assertNotEqual(gt.position, expected.ego.position)
            self.assertEqual(assemble_world(**d), expected)

    def test_cross_slot_clock_conflict(self):
        d = fixture()
        change_stamp(d, 'lead', Stamp(Source.SENSOR, 9.9, 200, True))
        self.assert_rejected(d, 'ORIGIN_CLOCK_CONFLICT')

    def test_gt_is_not_an_assembler_input_or_import(self):
        import ast
        from pathlib import Path
        import autonomy.m3_world as module
        with self.assertRaises(TypeError):
            assemble_world(**fixture(), ground_truth=fixture()['ego'])
        tree = ast.parse(Path(module.__file__).read_text(encoding='utf-8'))
        imports = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        self.assertFalse(any(name and ('ground_truth' in name or 'carla' in name) for name in imports))


if __name__ == '__main__':
    unittest.main()
