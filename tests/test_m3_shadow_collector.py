"""Synthetic raw packets only. Fixture bounds are NOT actual sensor tolerances."""
import ast
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
import json
import random
from pathlib import Path
import unittest
from unittest.mock import patch

from autonomy.m3_raw import (FrontRadarPacket, FrontRgbPacket, FrontSensorConfig,
    RadarDetection, RadarSpec, RgbSpec, SensorMount)
from autonomy.m3_shadow_collector import FrontShadowCollector, HistoryPolicy, MeasurementTick
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source, Stamp


def configs():
    mount = SensorMount((0., 0., 0.), (0., 0., 0.))
    return (FrontSensorConfig('rgb-config', 'front-rgb', 'sensor.camera.rgb', 'ego', mount, 0., RgbSpec(4, 2, 90.)),
            FrontSensorConfig('radar-config', 'front-radar', 'sensor.other.radar', 'ego', mount, 0., RadarSpec(30., 10., 60., 1500)))


def collector(rgb_frames=8, radar_frames=8, diagnostic_samples=8):
    return FrontShadowCollector(*configs(), HistoryPolicy(rgb_frames, radar_frames, diagnostic_samples, 32, 8))


def rgb(frame=100, arrival=1000.):
    return FrontRgbPacket('front-rgb', 'rgb-config', Stamp(Source.SENSOR, frame * .05, frame, True),
                          arrival, 4, 2, 90., 'BGRA8', payload=bytes(range(32)))


def radar(frame=100, arrival=1000.):
    return FrontRadarPacket('front-radar', 'radar-config', Stamp(Source.SENSOR, frame * .05, frame, True),
                            arrival, (RadarDetection(20., .1, .02, -2.),))


class ShadowCollectorTests(unittest.TestCase):
    def setUp(self):
        self.c = collector()

    def push(self, packet, **kwargs):
        return self.c.push(packet, clock=kwargs.pop('clock', SimulationClock(50., 1000)), **kwargs)

    def counts(self, kind):
        return self.c.summary()['streams'][kind]

    def reject(self, packet, reason, **kwargs):
        result = self.push(packet, **kwargs)
        self.assertEqual(('REJECTED', reason), (result.status, result.reason))
        self.assertIsNone(result.pair)

    def test_rgb_packet_received(self):
        self.assertEqual('ACCEPTED', self.push(rgb()).status)
        self.assertEqual(1, self.counts('rgb')['accepted'])

    def test_radar_packet_received(self):
        self.assertEqual('ACCEPTED', self.push(radar()).status)
        self.assertEqual(1, self.counts('radar')['accepted'])

    def test_same_frame_pair(self):
        self.push(rgb())
        r = self.push(radar())
        self.assertEqual('PAIRED', r.status)
        self.assertEqual(100, r.pair.rgb.stamp.frame)
        self.assertEqual(0, r.pair.frame_skew)

    def test_radar100_radar101_rgb100_late_pair(self):
        self.push(radar(100))
        self.push(radar(101))
        image = rgb(100, 1002.)
        r = self.push(image)
        self.assertIs(r.pair.rgb, image)
        self.assertEqual(100, r.pair.radar.stamp.frame)
        self.assertEqual([101], self.counts('radar')['pending_frames'])

    def test_rgb_arrives_first(self):
        self.push(rgb(100))
        self.push(rgb(101))
        self.assertEqual(100, self.push(radar(100)).pair.rgb.stamp.frame)

    def test_duplicate_rgb(self):
        self.push(rgb())
        self.reject(replace(rgb(), payload=bytes(32)), 'DUPLICATE_FRAME')
        self.assertEqual(1, self.counts('rgb')['duplicates'])
        self.assertEqual(bytes(range(32)), self.push(radar()).pair.rgb.payload)

    def test_duplicate_radar(self):
        self.push(radar())
        self.reject(radar(), 'DUPLICATE_FRAME')
        self.assertEqual(1, self.counts('radar')['duplicates'])

    def test_paired_frame_cannot_emit_twice(self):
        self.push(rgb())
        self.push(radar())
        self.reject(rgb(), 'DUPLICATE_FRAME')
        self.reject(radar(), 'DUPLICATE_FRAME')
        self.assertEqual(1, self.c.summary()['paired_frames'])

    def test_camera_out_of_order_kept(self):
        self.push(rgb(102))
        self.assertEqual('ACCEPTED', self.push(rgb(100)).status)
        self.assertEqual(1, self.counts('rgb')['out_of_order_arrivals'])
        self.assertIsNotNone(self.push(radar(100)).pair)

    def test_radar_out_of_order_kept(self):
        self.push(radar(102))
        self.assertEqual('ACCEPTED', self.push(radar(100)).status)
        self.assertEqual(1, self.counts('radar')['out_of_order_arrivals'])
        self.assertIsNotNone(self.push(rgb(100)).pair)

    def test_camera_gap_is_provisional(self):
        self.push(rgb(100))
        self.push(rgb(103))
        self.assertEqual(2, self.counts('rgb')['missing_frame_gaps'])
        self.push(rgb(102))
        self.push(rgb(101))
        self.assertEqual(2, self.counts('rgb')['recovered_gap_frames'])
        self.assertEqual(0, self.counts('rgb')['unresolved_gap_frames'])

    def test_radar_gap_is_provisional(self):
        self.push(radar(100))
        self.push(radar(102))
        self.assertEqual(1, self.counts('radar')['unresolved_gap_frames'])
        self.push(radar(101))
        self.assertEqual(0, self.counts('radar')['unresolved_gap_frames'])

    def test_earlier_first_packet_opens_only_internal_gap(self):
        self.push(rgb(103))
        self.push(rgb(100))
        self.assertEqual(2, self.counts('rgb')['missing_frame_gaps'])
        self.push(rgb(101))
        self.push(rgb(102))
        self.assertEqual(0, self.counts('rgb')['unresolved_gap_frames'])

    def test_history_eviction(self):
        self.c = collector(rgb_frames=2)
        self.push(rgb(100))
        self.push(rgb(101))
        r = self.push(rgb(102))
        self.assertEqual([('rgb', 100)], [(x.kind, x.frame) for x in r.evicted])
        self.assertEqual(1, self.counts('rgb')['evicted_unpaired'])

    def test_evicted_counterpart_never_pairs(self):
        self.c = collector(radar_frames=2)
        self.push(radar(100))
        self.push(radar(102))
        self.reject(rgb(100), 'OUTSIDE_HISTORY')
        self.reject(radar(100), 'OUTSIDE_HISTORY')
        self.assertEqual(0, self.c.summary()['paired_frames'])

    def test_faster_stream_retires_other_pending(self):
        self.c = collector(radar_frames=2)
        self.push(rgb(100))
        r = self.push(radar(103))
        self.assertEqual([100], [x.frame for x in r.evicted])
        self.assertEqual(0, self.counts('rgb')['pending_unpaired'])

    def test_history_boundary_inclusive(self):
        self.c = collector(radar_frames=3)
        self.push(radar(102))
        self.push(radar(100))
        self.assertIsNotNone(self.push(rgb(100)).pair)
        self.reject(rgb(99), 'OUTSIDE_HISTORY')

    def test_huge_gap_does_not_allocate_per_missing_frame(self):
        self.push(radar(0))
        self.push(radar(10**9), clock=SimulationClock(5e7, 10**9))
        self.assertEqual(10**9-1, self.counts('radar')['missing_frame_gaps'])
        self.assertEqual(1, self.counts('radar')['retained_stamp_count'])

    def test_long_run_bounds_include_seen_and_diagnostics(self):
        self.c = collector(rgb_frames=3, radar_frames=4, diagnostic_samples=2)
        for f in range(100, 200):
            self.push(rgb(f))
            self.push(radar(f))
        s = self.c.summary()
        self.assertEqual(100, s['paired_frames'])
        self.assertEqual(2, len(s['timing_samples']))
        self.assertEqual(2, len(s['pair_timing_samples']))
        self.assertEqual(198, s['timing_samples_discarded'])
        self.assertEqual(98, s['pair_samples_discarded'])
        for stream in s['streams'].values():
            self.assertLessEqual(stream['retained_stamp_count'], 4)
            self.assertEqual(0, stream['pending_unpaired'])

    def test_original_timestamp_frame_payload_preserved(self):
        image = rgb(100, 9999.)
        original = asdict(image)
        r = self.push(image)
        self.push(radar())
        self.assertEqual(original, asdict(image))
        self.assertEqual(100, r.timing.frame)
        self.assertEqual(1000, r.timing.collection_frame)

    def test_measurement_arrival_clocks_never_subtracted(self):
        r = self.push(rgb(100, 9999.))
        self.assertEqual(45., r.timing.state_age_s)
        self.assertIsNone(r.timing.arrival_since_measurement_tick_s)

    def test_optional_matched_tick_reference(self):
        r = self.push(rgb(100, 1000.2), measurement_tick=MeasurementTick(SimulationClock(5., 100), 1000.))
        self.assertAlmostEqual(.2, r.timing.arrival_since_measurement_tick_s)
        self.assertEqual(45., r.timing.state_age_s)

    def test_bad_tick_reference_rejected(self):
        for reference in (MeasurementTick(SimulationClock(5.05, 101), 999.),
                          MeasurementTick(SimulationClock(5., 100), 1001.),
                          MeasurementTick(SimulationClock(5., 100), float('nan')), object()):
            with self.subTest(reference=reference):
                self.reject(rgb(), 'INVALID_TICK_REFERENCE', measurement_tick=reference)

    def test_raw_same_frame_time_skew_is_diagnostic_not_faked(self):
        self.push(rgb())
        p = replace(radar(), stamp=Stamp(Source.SENSOR, 4.99, 100, True))
        pair = self.push(p).pair
        self.assertAlmostEqual(.01, pair.timestamp_skew_s)
        self.assertEqual(4.99, pair.radar.stamp.timestamp_s)
        self.assertEqual('NOT_YET_DEFINED', self.c.summary()['timing_tolerance'])

    def test_arrival_skew_and_regression_recorded(self):
        self.push(rgb(100, 1001.))
        pair = self.push(radar(100, 1000.)).pair
        self.assertEqual(1., pair.arrival_skew_s)
        self.push(rgb(101, 999.))
        self.assertEqual(1, self.counts('rgb')['arrival_timestamp_regressions'])

    def test_invalid_radar_numeric(self):
        for field in ('depth_m', 'azimuth_rad', 'altitude_rad', 'velocity_mps'):
            for value in (float('nan'), float('inf'), True, '1'):
                with self.subTest(field=field, value=value):
                    self.reject(replace(radar(), detections=(replace(radar().detections[0], **{field: value}),)),
                                'INVALID_RADAR_DETECTION')

    def test_invalid_radar_geometry(self):
        for field, value in (('depth_m', -1), ('depth_m', 61), ('azimuth_rad', 4), ('altitude_rad', 2)):
            with self.subTest(field=field):
                self.reject(replace(radar(), detections=(replace(radar().detections[0], **{field: value}),)),
                            'INVALID_RADAR_DETECTION')

    def test_invalid_radar_container_or_type(self):
        for detections in ([radar().detections[0]], (object(),), tuple(radar().detections * 9)):
            with self.subTest(detections=detections):
                r = self.push(replace(radar(), detections=detections))
                self.assertEqual('REJECTED', r.status)

    def test_empty_radar_packet_raw_only(self):
        self.push(rgb())
        pair = self.push(replace(radar(), detections=())).pair
        self.assertEqual((), pair.radar.detections)
        self.assertFalse(hasattr(pair, 'exists'))
        self.assertFalse(hasattr(pair, 'gap_m'))

    def test_wrong_sensor_identity(self):
        self.reject(replace(rgb(), sensor_id='other'), 'INVALID_SENSOR_ID')
        self.reject(replace(radar(), sensor_id='front-rgb'), 'INVALID_SENSOR_ID')

    def test_wrong_config_reference(self):
        self.reject(replace(rgb(), config_reference='old-session'), 'INVALID_CONFIG_REFERENCE')

    def test_gt_mock_derived_and_string_sources_rejected(self):
        for source in (Source.GROUND_TRUTH, Source.MOCK, Source.DERIVED, 'sensor'):
            with self.subTest(source=source):
                self.reject(replace(rgb(), stamp=replace(rgb().stamp, source=source)), 'INVALID_SOURCE')

    def test_invalid_stamp_and_validity(self):
        self.reject(replace(rgb(), stamp=None), 'INVALID_SOURCE')
        self.reject(replace(rgb(), stamp=replace(rgb().stamp, valid=False)), 'INVALID_MEASUREMENT')
        for field, value in (('frame', -1), ('frame', True), ('timestamp_s', float('nan')), ('timestamp_s', -1)):
            with self.subTest(field=field, value=value):
                self.reject(replace(rgb(), stamp=replace(rgb().stamp, **{field: value})), 'INVALID_STAMP')

    def test_future_frame(self):
        self.reject(rgb(1001), 'FUTURE_MEASUREMENT')

    def test_future_timestamp(self):
        self.reject(replace(rgb(), stamp=replace(rgb().stamp, timestamp_s=51.)), 'FUTURE_MEASUREMENT')

    def test_clock_regression(self):
        self.push(rgb())
        self.reject(radar(), 'CLOCK_REGRESSION', clock=SimulationClock(49., 999))

    def test_invalid_clock(self):
        self.reject(rgb(), 'INVALID_CLOCK', clock=SimulationClock(float('nan'), 1000))

    def test_measurement_timestamp_inconsistent_with_frame_order(self):
        self.push(rgb(100))
        self.reject(replace(rgb(101), stamp=replace(rgb(101).stamp, timestamp_s=4.9)), 'MEASUREMENT_TIME_ORDER')
        self.reject(replace(rgb(99), stamp=replace(rgb(99).stamp, timestamp_s=5.1)), 'MEASUREMENT_TIME_ORDER')

    def test_time_order_survives_other_stream_retirement(self):
        self.push(rgb(100))
        self.push(radar(110))  # Retires RGB's frame-100 retained stamp.
        self.assertEqual(0, self.counts('rgb')['retained_stamp_count'])
        self.reject(replace(rgb(111), stamp=replace(rgb(111).stamp, timestamp_s=4.)),
                    'MEASUREMENT_TIME_ORDER')

    def test_reordered_packets_preserve_pair_values_and_gap_accounting(self):
        for seed in range(20):
            self.c = collector()
            packets = [p(f) for p in (rgb, radar) for f in range(100, 105)]
            random.Random(seed).shuffle(packets)
            pairs = [r.pair for r in map(self.push, packets) if r.pair is not None]
            self.assertEqual(list(range(100, 105)), sorted(p.rgb.stamp.frame for p in pairs))
            for pair in pairs:
                self.assertEqual(pair.rgb.stamp, pair.radar.stamp)
            for kind in ('rgb', 'radar'):
                self.assertEqual(0, self.counts(kind)['unresolved_gap_frames'])

    def test_bounded_reordering_never_resurrects_and_conserves_counts(self):
        self.c = collector(rgb_frames=3, radar_frames=2)
        packets = [p(f) for f in range(100, 120) for p in (rgb, radar)]
        packets += [rgb(101), radar(102), rgb(105)]
        random.Random(17).shuffle(packets)
        paired = []
        for packet in packets:
            result = self.push(packet)
            if result.pair:
                paired.append(result.pair.rgb.stamp.frame)
            for kind in ('rgb', 'radar'):
                c = self.counts(kind)
                self.assertEqual(c['received'], c['accepted'] + c['rejected'])
                self.assertEqual(c['accepted'], self.c.summary()['paired_frames']
                                 + c['pending_unpaired'] + c['evicted_unpaired'])
                self.assertGreaterEqual(c['unresolved_gap_frames'], 0)
        self.assertEqual(len(paired), len(set(paired)))

    def test_invalid_arrival_time(self):
        for value in (float('nan'), float('inf'), -1, True):
            with self.subTest(value=value):
                self.reject(replace(rgb(), arrival_monotonic_s=value), 'INVALID_ARRIVAL_TIMESTAMP')

    def test_invalid_rgb_metadata(self):
        for field, value in (('width', 5), ('height', True), ('horizontal_fov_deg', 80.), ('encoding', 'RGB8')):
            with self.subTest(field=field):
                self.reject(replace(rgb(), **{field: value}), 'INVALID_RGB_METADATA')

    def test_invalid_image_payload(self):
        for payload in (bytes(31), bytes(33), bytearray(32)):
            with self.subTest(payload=payload):
                self.reject(replace(rgb(), payload=payload), 'INVALID_IMAGE_PAYLOAD')

    def test_exactly_one_image_storage(self):
        self.reject(replace(rgb(), payload=None), 'INVALID_IMAGE_STORAGE')
        self.reject(replace(rgb(), image_reference='ref'), 'INVALID_IMAGE_STORAGE')
        self.reject(replace(rgb(), payload=None, image_reference=' '), 'INVALID_IMAGE_REFERENCE')

    def test_opaque_reference_requires_no_disk_access(self):
        with patch('builtins.open', side_effect=AssertionError('No disk IO allowed')):
            self.push(replace(rgb(), payload=None, image_reference='memory-window/frame100'))
            pair = self.push(radar()).pair
        self.assertEqual('memory-window/frame100', pair.rgb.image_reference)

    def test_unknown_packet_including_gt_state_rejected(self):
        self.reject({'gt_position': (1, 2)}, 'INVALID_PACKET_TYPE')
        self.assertEqual(1, self.c.summary()['unknown_packets'])

    def test_no_gt_control_or_world_imports(self):
        root = Path(__file__).resolve().parents[1] / 'src' / 'autonomy'
        for name in ('m3_raw.py', 'm3_shadow_collector.py'):
            tree = ast.parse((root / name).read_text(encoding='utf-8'))
            imports = []
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    imports.append(node.module)
                elif isinstance(node, ast.Import):
                    imports.extend(a.name for a in node.names)
            self.assertFalse(any(any(word in imp for word in ('carla', 'ground_truth', 'controller',
                                 'behavior', 'm3_world', 'localization', 'adapter')) for imp in imports))

    def test_summary_counters_conserve_packets(self):
        self.c = collector(rgb_frames=2, radar_frames=2)
        self.push(rgb(100))
        self.push(radar(100))
        self.push(rgb(101))
        self.push(rgb(103))
        self.reject(rgb(103), 'DUPLICATE_FRAME')
        self.push(radar(103))
        self.push(radar(104))
        self.c.finish()
        s = self.c.summary()
        self.assertEqual(7, s['received'])
        self.assertEqual(2, s['paired_frames'])
        self.assertEqual(1, s['streams']['rgb']['missing_frame_gaps'])
        for stream in s['streams'].values():
            self.assertEqual(stream['received'], stream['accepted'] + stream['rejected'])
            self.assertEqual(stream['accepted'], s['paired_frames'] + stream['pending_unpaired']
                             + stream['evicted_unpaired'] + stream['finalized_unpaired'])

    def test_finish_is_idempotent_and_releases_payload(self):
        self.push(rgb())
        self.assertEqual([100], [p.frame for p in self.c.finish()])
        self.assertEqual((), self.c.finish())
        self.assertEqual(1, self.counts('rgb')['finalized_unpaired'])
        self.assertEqual(0, self.counts('rgb')['pending_unpaired'])
        self.reject(radar(), 'COLLECTOR_CLOSED')

    def test_summary_is_json_serializable_without_image_bytes(self):
        self.push(rgb())
        summary = self.c.summary()
        restored = json.loads(json.dumps(summary, allow_nan=False))
        self.assertEqual('NOT_RUN', restored['actual_carla_collection'])
        self.assertNotIn('payload', json.dumps(restored))
        summary['streams']['rgb']['accepted'] = -1
        self.assertEqual(1, self.counts('rgb')['accepted'])

    def test_session_isolation(self):
        self.push(rgb())
        fresh = collector()
        self.assertIsNone(fresh.push(radar(), clock=SimulationClock(50., 1000)).pair)

    def test_concurrent_duplicate_submission_pairs_once(self):
        packets = [rgb(), radar()] * 5
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(self.push, packets))
        self.assertEqual(1, sum(r.pair is not None for r in results))
        self.assertEqual(list(range(1, 11)), sorted(r.sequence for r in results))


class RawConfigTests(unittest.TestCase):
    def test_mount_units_and_config_round_trip_metadata(self):
        mount = SensorMount((1., -2., .8), (3., 4., 5.))
        cfg = replace(configs()[0], mounting=mount)
        self.assertEqual((3., 4., 5.), cfg.mounting.rotation_deg)
        self.assertEqual('ego', cfg.parent_ego_reference)

    def test_mount_rejects_invalid_vectors(self):
        for vector in ([0, 0, 0], (0, 0), (0, 0, float('nan'))):
            with self.subTest(vector=vector), self.assertRaises(ValueError):
                SensorMount(vector, (0, 0, 0))

    def test_rgb_spec_invalid(self):
        for args in ((0, 2, 90), (4, True, 90), (4, 2, 180), (4, 2, float('nan'))):
            with self.subTest(args=args), self.assertRaises(ValueError):
                RgbSpec(*args)

    def test_radar_spec_invalid(self):
        for args in ((0, 10, 60, 1500), (30, 180, 60, 1500), (30, 10, -1, 1500), (30, 10, 60, False)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                RadarSpec(*args)

    def test_config_identity_type_tick_required(self):
        for field, value in (('sensor_id', ''), ('sensor_type', 'sensor.camera.semantic_segmentation'),
                             ('requested_sensor_tick_s', -1), ('spec', configs()[1].spec), ('mounting', None)):
            with self.subTest(field=field), self.assertRaises(ValueError):
                replace(configs()[0], **{field: value})

    def test_explicit_history_bounds_required(self):
        for index in range(5):
            args = [2, 2, 2, 32, 8]
            args[index] = 0
            with self.subTest(index=index), self.assertRaises(ValueError):
                HistoryPolicy(*args)

    def test_duplicate_sensor_or_parent_configuration_rejected(self):
        c, r = configs()
        for candidate in (replace(r, sensor_id=c.sensor_id), replace(r, reference=c.reference),
                          replace(r, parent_ego_reference='other-ego')):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                FrontShadowCollector(c, candidate, HistoryPolicy(2, 2, 2, 32, 8))

    def test_memory_limit_consistent_with_rgb_spec(self):
        with self.assertRaises(ValueError):
            FrontShadowCollector(*configs(), HistoryPolicy(2, 2, 2, 31, 8))


if __name__ == '__main__':
    unittest.main()
