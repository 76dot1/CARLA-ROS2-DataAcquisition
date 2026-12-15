"""Fake measurements/writers only; time/capacity fixtures are not actual gates."""
from hashlib import sha256
import json
from pathlib import Path
from threading import Event, Thread
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from autonomy.m3_evidence_handoff import EvidencePolicy, EvidenceError, SelectedEvidence, WriteReceipt
from autonomy.m3_sensor_bridge import BridgeError, FrontCallbackBridge, extract_packet
from autonomy.m3_shadow_ingress import ShadowIngress, IngressPolicy, IngressError
from autonomy.m3_shadow_collector import HistoryPolicy
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source
from test_m3_shadow_collector import configs, rgb


def image(frame=100, **kw):
    values = dict(frame=frame, timestamp=frame*.05, width=4, height=2, fov=90., raw_data=bytes(range(32)))
    values.update(kw)
    return NS(**values)


class Radar:
    def __init__(self, frame=100, detections=None):
        self.frame, self.timestamp = frame, frame*.05
        self.points = [NS(depth=20., azimuth=.1, altitude=.02, velocity=-2.)] if detections is None else detections

    def __len__(self):
        return len(self.points)

    def __iter__(self):
        return iter(self.points)


class Clock:
    value = 1_000_000_000_000
    def __call__(self):
        return self.value


def policy(**kw):
    values = dict(packets=8, payload_bytes=1024, event_samples=8, tick_records=8,
                  late_window_s=1., publication_wait_s=.1, quiescence_wait_s=.1)
    values.update(kw)
    return IngressPolicy(**values)


def evidence(**kw):
    values = dict(windows=((100, 102),), max_images=4, budget_bytes=128, pending_images=4, pending_bytes=128)
    values.update(kw)
    return EvidencePolicy(**values)


def session(*, start=True, ip=None, ep=None, now=None, history=None):
    s = ShadowIngress(*configs(), history or HistoryPolicy(8, 8, 8, 32, 8),
                      ip or policy(), ep or evidence(), monotonic_ns=now or Clock())
    if start:
        s.start()
    return s


def send(s, kind='rgb', frame=100, measurement=None, **kw):
    c = configs()[0 if kind == 'rgb' else 1]
    return s.receive(kind, measurement if measurement is not None else image(frame) if kind == 'rgb' else Radar(frame),
                     sensor_id=kw.pop('sensor_id', c.sensor_id), config_reference=kw.pop('config_reference', c.reference), **kw)


def publish(s, frame=100):
    s.publish_tick(SimulationClock(frame*.05, frame))


def close(s, frame=100):
    s.request_stop(SimulationClock(frame*.05, frame))
    s.mark_sensor_stop_requested()
    s.seal()
    s.wait_quiescent()


def writer(packet):
    return WriteReceipt(packet.stamp.frame, len(packet.payload), sha256(packet.payload).hexdigest())


class BridgeTests(unittest.TestCase):
    def extract(self, kind='rgb', measurement=None):
        return extract_packet(kind, measurement if measurement is not None else image(),
                              configs()[0 if kind == 'rgb' else 1], 1234567890123,
                              max_image_bytes=32, max_detections=8)

    def test_rgb_values_and_immutable_copy(self):
        raw = bytearray(range(32))
        p = self.extract(measurement=image(raw_data=raw))
        raw[0] = 255
        self.assertEqual(bytes(range(32)), p.payload)
        self.assertEqual((4, 2, 90., 'BGRA8'), (p.width, p.height, p.horizontal_fov_deg, p.encoding))

    def test_radar_fields(self):
        p = self.extract('radar', Radar())
        d = p.detections[0]
        self.assertEqual((20., .1, .02, -2.), (d.depth_m, d.azimuth_rad, d.altitude_rad, d.velocity_mps))

    def test_original_time_and_frame(self):
        p = self.extract(measurement=image(timestamp=4.999))
        self.assertEqual((100, 4.999, Source.SENSOR, True), (p.stamp.frame, p.stamp.timestamp_s, p.stamp.source, p.stamp.valid))

    def test_arrival_clock_is_separate(self):
        p = self.extract()
        self.assertEqual(1234.567890123, p.arrival_monotonic_s)
        self.assertEqual(5., p.stamp.timestamp_s)

    def test_identity_rejection(self):
        for kw in (dict(sensor_id='wrong'), dict(config_reference='wrong')):
            s = session()
            r = send(s, **kw)
            self.assertEqual('INVALID_SENSOR_IDENTITY', r.reason)
            self.assertEqual(0, s.summary()['queued_packets'])

    def test_invalid_source(self):
        self.assertEqual('INVALID_SOURCE', send(session(), source=Source.GROUND_TRUTH).reason)

    def test_malformed_radar(self):
        with self.assertRaises(BridgeError):
            self.extract('radar', Radar(detections=[NS(depth=2.)]))

    def test_nonfinite_values(self):
        for measurement in (image(timestamp=float('nan')), image(fov=float('inf'))):
            with self.assertRaises(BridgeError):
                self.extract(measurement=measurement)
        for field in ('depth', 'azimuth', 'altitude', 'velocity'):
            r = Radar()
            setattr(r.points[0], field, float('nan'))
            with self.assertRaises(BridgeError):
                self.extract('radar', r)

    def test_invalid_payload_or_metadata(self):
        for kw in (dict(raw_data=b'x'), dict(width=5), dict(fov=91.), dict(frame=True)):
            with self.assertRaises(BridgeError):
                self.extract(measurement=image(**kw))

    def test_radar_count_bound_even_if_len_lies(self):
        class Liar(Radar):
            def __len__(self):
                return 0
        with self.assertRaisesRegex(BridgeError, 'RADAR_DETECTION_LIMIT'):
            self.extract('radar', Liar(detections=Radar().points*9))

    def test_empty_radar_preserved_as_raw_not_semantic_absence(self):
        self.assertEqual((), self.extract('radar', Radar(detections=[])).detections)

    def test_bound_callback_no_collector_or_io(self):
        s = session()
        with patch.object(s.collector, 'push', side_effect=AssertionError('callback must not push')):
            r = FrontCallbackBridge(s, 'rgb', configs()[0])(image())
        self.assertEqual('ENQUEUED', r.status)

    def test_no_gt_transform_read(self):
        class Guard:
            frame, timestamp, width, height, fov, raw_data = 100, 5., 4, 2, 90., bytes(32)
            @property
            def transform(self):
                raise AssertionError('GT read')
        self.assertEqual(100, self.extract(measurement=Guard()).stamp.frame)


class IngressTests(unittest.TestCase):
    def test_concurrent_callbacks_pair_once_and_conserve_credits(self):
        from concurrent.futures import ThreadPoolExecutor
        s = session(ip=policy(packets=20, payload_bytes=4096), ep=evidence(windows=()),
                    history=HistoryPolicy(16, 16, 8, 32, 8))
        publish(s, 109)
        jobs = [(kind, frame) for frame in range(100, 110) for kind in ('rgb', 'radar')]
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda item: send(s, *item), jobs))
        self.assertTrue(all(r.status == 'ENQUEUED' for r in results))
        self.assertEqual(20, len({r.sequence for r in results}))
        pairs = []
        for _ in jobs:
            r = s.consume_one()
            if r.collection.pair:
                pairs.append(r.collection.pair.rgb.stamp.frame)
        self.assertEqual(list(range(100, 110)), sorted(pairs))
        self.assertEqual((0, 0, 0), tuple(s.summary()[k] for k in ('active_callbacks', 'occupied_packets', 'reserved_payload_bytes')))

    def test_tick_request_reference_does_not_relabel_measurement(self):
        s = session()
        s.publish_tick(SimulationClock(5., 100), request_monotonic_ns=999_000_000_000)
        send(s)
        r = s.consume_one()
        self.assertEqual(5., r.metadata['stamp']['timestamp_s'])
        self.assertEqual(100, r.metadata['stamp']['frame'])

    def test_radar_zero_bytes_still_occupies_packet_credit(self):
        s = session(ip=policy(packets=1))
        self.assertEqual('ENQUEUED', send(s, 'radar', measurement=Radar(detections=[])).status)
        self.assertEqual(0, s.summary()['reserved_payload_bytes'])
        self.assertEqual('INGRESS_PACKET_OVERFLOW', send(s).reason)

    def test_enqueue_consume_credit_release(self):
        s = session(); publish(s)
        self.assertEqual('ENQUEUED', send(s).status)
        self.assertEqual(32, s.summary()['reserved_payload_bytes'])
        self.assertEqual('ACCEPTED', s.consume_one().collection.status)
        self.assertEqual((0, 0), (s.summary()['occupied_packets'], s.summary()['reserved_payload_bytes']))

    def test_packet_overflow_explicit_sensor_frame_reason(self):
        s = session(ip=policy(packets=1)); send(s)
        r = send(s, 'radar', 101)
        self.assertEqual(('REJECTED', 'radar', 101, 'INGRESS_PACKET_OVERFLOW'), (r.status, r.kind, r.frame, r.reason))
        self.assertEqual('INGRESS_PACKET_OVERFLOW', s.summary()['failure'])

    def test_byte_overflow(self):
        s = session(ip=policy(payload_bytes=128))
        for frame in range(100, 104):
            self.assertEqual('ENQUEUED', send(s, frame=frame).status)
        self.assertEqual('INGRESS_BYTE_OVERFLOW', send(s, frame=104).reason)
        self.assertEqual(128, s.summary()['reserved_payload_bytes'])

    def test_b1_pair_return(self):
        s = session(); publish(s); send(s); send(s, 'radar')
        s.consume_one()
        result = s.consume_one()
        self.assertEqual('PAIRED', result.collection.status)
        self.assertEqual(100, result.collection.pair.rgb.stamp.frame)

    def test_b1_exception_latched(self):
        s = session(); publish(s); send(s)
        with patch.object(s.collector, 'push', side_effect=RuntimeError('injected collector failure')):
            with self.assertRaisesRegex(RuntimeError, 'injected'):
                s.consume_one()
        self.assertEqual('CONSUMER_FAILURE', s.summary()['failure'])
        self.assertEqual('SESSION_FAILED', send(s, frame=101).reason)
        self.assertEqual(0, s.summary()['occupied_packets'])

    def test_b1_duplicate_rejection_propagated(self):
        s = session(); publish(s); send(s); s.consume_one(); send(s)
        with self.assertRaisesRegex(IngressError, 'DUPLICATE_FRAME'):
            s.consume_one()

    def test_callback_then_tick_return(self):
        s = session(); send(s); publish(s)
        self.assertEqual(100, s.consume_one().metadata['stamp']['frame'])

    def test_tick_return_then_callback(self):
        s = session(); publish(s); send(s)
        self.assertEqual(5., s.consume_one().metadata['stamp']['timestamp_s'])

    def test_previous_camera_during_next_frame(self):
        s = session(); publish(s, 101); send(s, 'radar', 100); send(s, 'radar', 101); send(s, frame=100)
        s.consume_one(); s.consume_one()
        r = s.consume_one()
        self.assertEqual(100, r.collection.pair.rgb.stamp.frame)
        self.assertEqual(5., r.metadata['stamp']['timestamp_s'])

    def test_consumer_waits_for_publication_callback_does_not(self):
        s = session(ip=policy(publication_wait_s=2.)); send(s)
        waiting = Event(); results = []
        original = s._condition.wait_for
        def wait(predicate, timeout=None):
            waiting.set()
            return original(predicate, timeout)
        with patch.object(s._condition, 'wait_for', side_effect=wait):
            t = Thread(target=lambda: results.append(s.consume_one()))
            t.start()
            self.assertTrue(waiting.wait(2.))
            publish(s)
            t.join(2.)
        self.assertFalse(t.is_alive())
        self.assertEqual(100, results[0].metadata['stamp']['frame'])

    def test_missing_publication_times_out_without_fake_tick(self):
        s = session(ip=policy(publication_wait_s=.01)); send(s)
        with self.assertRaisesRegex(IngressError, 'TICK_PUBLICATION_TIMEOUT'):
            s.consume_one()
        self.assertEqual(1, s.summary()['queued_packets'])

    def test_future_timestamp_rejected_by_published_clock(self):
        s = session(); publish(s); send(s, measurement=image(timestamp=5.1))
        with self.assertRaisesRegex(IngressError, 'FUTURE_MEASUREMENT'):
            s.consume_one()

    def test_rgb_metadata_no_payload_and_all_radar_values(self):
        s = session(ep=evidence(windows=())); publish(s); send(s); send(s, 'radar')
        r = s.consume_one()
        self.assertFalse(r.evidence_selected)
        self.assertNotIn('payload', r.metadata)
        self.assertEqual(-2., s.consume_one().metadata['detections'][0]['velocity_mps'])

    def test_arrival_ns_exact_and_not_measurement_clock(self):
        clock = Clock(); clock.value += 123
        s = session(now=clock); publish(s); send(s)
        r = s.consume_one()
        self.assertEqual(clock.value, r.metadata['arrival_monotonic_ns'])
        self.assertEqual(5., r.metadata['stamp']['timestamp_s'])

    def test_diagnostic_and_tick_bounds(self):
        s = session(ip=policy(event_samples=2, tick_records=2))
        for frame in range(100, 106):
            publish(s, frame); send(s, 'radar', frame); s.consume_one()
        summary = s.summary()
        self.assertEqual(2, len(summary['recent_events']))
        self.assertEqual(4, summary['discarded_event_samples'])
        self.assertEqual(2, summary['retained_ticks'])

    def test_ingress_vs_history_eviction_separate(self):
        s = session(history=HistoryPolicy(1, 1, 4, 32, 8), ep=evidence(windows=()))
        for frame in (100, 101):
            publish(s, frame); send(s, frame=frame); s.consume_one()
        self.assertEqual(0, s.summary()['occupied_packets'])
        self.assertEqual([101], s.collector.summary()['streams']['rgb']['pending_frames'])
        self.assertIsNone(s.summary()['failure'])

    def test_conversion_failure_releases_credit(self):
        s = session(); r = send(s, measurement=image(raw_data=b''))
        self.assertEqual('REJECTED', r.status)
        self.assertEqual((0, 0, 0), tuple(s.summary()[k] for k in ('active_callbacks', 'occupied_packets', 'reserved_payload_bytes')))

    def test_single_consumer_enforced(self):
        s = session()
        s._consumer_lock.acquire()
        try:
            with self.assertRaisesRegex(IngressError, 'CONCURRENT_CONSUMER'):
                s.consume_one()
        finally:
            s._consumer_lock.release()

    def test_policy_explicit_bounds(self):
        for kw in (dict(packets=0), dict(payload_bytes=0), dict(late_window_s=float('nan'))):
            with self.assertRaises(ValueError):
                policy(**kw)
        with self.assertRaises(ValueError):
            session(ip=policy(payload_bytes=1))


class ShutdownTests(unittest.TestCase):
    def test_quiescence_timeout_is_latched_not_success(self):
        entered, release = Event(), Event()
        s = session(ip=policy(quiescence_wait_s=.01)); publish(s)
        from autonomy.m3_sensor_bridge import extract_packet as real_extract
        def slow(*args, **kw):
            entered.set()
            if not release.wait(2.):
                raise RuntimeError('release timeout')
            return real_extract(*args, **kw)
        with patch('autonomy.m3_shadow_ingress.extract_packet', side_effect=slow):
            t = Thread(target=lambda: send(s)); t.start()
            try:
                self.assertTrue(entered.wait(2.))
                s.request_stop(SimulationClock(5., 100)); s.mark_sensor_stop_requested(); s.seal()
                with self.assertRaisesRegex(IngressError, 'CALLBACK_QUIESCENCE_TIMEOUT'):
                    s.wait_quiescent()
            finally:
                release.set(); t.join(2.)
        self.assertFalse(t.is_alive())
        self.assertEqual('CALLBACK_QUIESCENCE_TIMEOUT', s.summary()['failure'])
        self.assertEqual(0, s.summary()['occupied_packets'])
        with self.assertRaises(IngressError):
            s.finish(writer)

    def test_stop_marker_cannot_be_repeated(self):
        s = session(); publish(s); s.request_stop(SimulationClock(5., 100)); s.mark_sensor_stop_requested()
        with self.assertRaisesRegex(IngressError, 'INVALID_SENSOR_STOP_TRANSITION'):
            s.mark_sensor_stop_requested()

    def test_late_callback_after_finished_cannot_write_evidence(self):
        s = session(); publish(s); close(s); s.finish(writer)
        self.assertEqual('AFTER_SEAL', send(s).reason)
        self.assertEqual(0, s.evidence.summary()['selected_image_count'])

    def test_full_lifecycle_and_drain_order(self):
        s = session(start=False)
        self.assertEqual('CREATED', s.summary()['state']); s.start(); publish(s); send(s)
        s.request_stop(SimulationClock(5., 100))
        self.assertEqual('SEALING', s.summary()['state'])
        s.mark_sensor_stop_requested(); s.seal(); s.wait_quiescent()
        self.assertEqual('SEALED', s.summary()['state']); s.consume_one()
        calls = []
        def output(p):
            self.assertTrue(s.summary()['collector_finished'])
            calls.append(p.stamp.frame)
            return writer(p)
        final = s.finish(output)
        self.assertEqual([100], calls)
        self.assertEqual('FINISHED', s.summary()['state'])
        self.assertTrue(final['evidence']['accounting_match'])
        self.assertEqual('NOT_RUN', final['actual_carla_collection'])

    def test_final_frame_late_packet_accepted(self):
        s = session(); publish(s); s.request_stop(SimulationClock(5., 100))
        self.assertEqual('ENQUEUED', send(s).status)
        self.assertEqual(1, s.summary()['counts']['accepted_late'])

    def test_after_final_frame_rejected_not_evidence(self):
        s = session(); publish(s); s.request_stop(SimulationClock(5., 100))
        self.assertEqual('AFTER_FINAL_FRAME', send(s, frame=101).reason)
        self.assertEqual(0, s.summary()['occupied_packets'])

    def test_after_final_time_rejected(self):
        s = session(); publish(s); s.request_stop(SimulationClock(5., 100))
        self.assertEqual('AFTER_FINAL_FRAME', send(s, measurement=image(timestamp=5.01)).reason)

    def test_after_seal_rejected(self):
        s = session(); publish(s); close(s)
        self.assertEqual('AFTER_SEAL', send(s).reason)

    def test_late_window_expires_by_monotonic_time(self):
        clock = Clock(); s = session(now=clock); publish(s); s.request_stop(SimulationClock(5., 100))
        clock.value += 1_000_000_001
        self.assertEqual('LATE_WINDOW_EXPIRED', send(s).reason)

    def test_queue_nonempty_blocks_finish(self):
        s = session(); publish(s); send(s); close(s)
        with self.assertRaisesRegex(IngressError, 'NOT_READY_TO_FINISH'):
            s.finish(writer)

    def test_active_callback_prevents_empty_queue_finish_then_drains(self):
        entered, release = Event(), Event()
        class SlowImage:
            frame, timestamp, width, height, fov = 100, 5., 4, 2, 90.
            @property
            def raw_data(self):
                entered.set()
                if not release.wait(2.):
                    raise RuntimeError('test release timeout')
                return bytes(32)
        s = session(); publish(s); result = []
        t = Thread(target=lambda: result.append(send(s, measurement=SlowImage())))
        t.start()
        try:
            self.assertTrue(entered.wait(2.))
            self.assertEqual((0, 1), (s.summary()['queued_packets'], s.summary()['active_callbacks']))
            s.request_stop(SimulationClock(5., 100)); s.mark_sensor_stop_requested(); s.seal()
            with self.assertRaisesRegex(IngressError, 'NOT_READY_TO_FINISH'):
                s.finish(writer)
        finally:
            release.set(); t.join(2.)
        self.assertFalse(t.is_alive()); self.assertTrue(s.wait_quiescent())
        self.assertEqual('ENQUEUED', result[0].status)
        s.consume_one()
        self.assertTrue(s.finish(writer)['evidence']['accounting_match'])

    def test_quiescent_wait_uses_condition_notification(self):
        entered, release, waiting = Event(), Event(), Event()
        s = session(ip=policy(quiescence_wait_s=2.)); publish(s)
        from autonomy.m3_sensor_bridge import extract_packet as real_extract
        def slow(*args, **kw):
            entered.set()
            if not release.wait(2.):
                raise RuntimeError('release timeout')
            return real_extract(*args, **kw)
        waited = []
        original = s._condition.wait_for
        def wait(predicate, timeout=None):
            waiting.set()
            return original(predicate, timeout)
        with patch('autonomy.m3_shadow_ingress.extract_packet', side_effect=slow):
            t = Thread(target=lambda: send(s)); t.start()
            self.assertTrue(entered.wait(2.))
            s.request_stop(SimulationClock(5., 100)); s.mark_sensor_stop_requested(); s.seal()
            with patch.object(s._condition, 'wait_for', side_effect=wait):
                w = Thread(target=lambda: waited.append(s.wait_quiescent())); w.start()
                try:
                    self.assertTrue(waiting.wait(2.))
                finally:
                    release.set(); t.join(2.); w.join(2.)
        self.assertEqual([True], waited)

    def test_invalid_transitions(self):
        s = session(start=False)
        for action in (lambda: s.request_stop(SimulationClock(5., 100)), s.seal, s.wait_quiescent, s.mark_sensor_stop_requested):
            with self.assertRaises(IngressError):
                action()
        self.assertEqual('NOT_ARMED', send(s).reason)
        s.start()
        with self.assertRaises(IngressError):
            s.start()
        publish(s)
        s.request_stop(SimulationClock(5., 100))
        with self.assertRaises(IngressError):
            s.seal()

    def test_final_boundary_must_match_published_tick(self):
        s = session(); publish(s)
        with self.assertRaisesRegex(IngressError, 'INVALID_STOP_TRANSITION'):
            s.request_stop(SimulationClock(5.05, 101))

    def test_duplicate_tick_rejected(self):
        s = session(); publish(s)
        with self.assertRaisesRegex(IngressError, 'INVALID_TICK_PUBLICATION'):
            publish(s)

    def test_finish_twice_rejected(self):
        s = session(); publish(s); close(s); s.finish(writer)
        with self.assertRaisesRegex(IngressError, 'NOT_READY_TO_FINISH'):
            s.finish(writer)

    def test_final_writer_failure_no_finished_claim(self):
        s = session(); publish(s); send(s); s.consume_one(); close(s)
        def broken(packet):
            raise OSError('fake writer failure')
        with self.assertRaises(EvidenceError):
            s.finish(broken)
        self.assertEqual('FINAL_DRAIN_FAILURE', s.summary()['failure'])
        self.assertEqual('SEALED', s.summary()['state'])
        self.assertFalse(s.evidence.summary()['finished'])


class EvidenceTests(unittest.TestCase):
    def test_selected_window_inclusive(self):
        e = SelectedEvidence(evidence(windows=((100, 100), (102, 102))))
        self.assertTrue(e.offer(rgb(100))); self.assertFalse(e.offer(rgb(101))); self.assertTrue(e.offer(rgb(102)))
        self.assertEqual(2, e.selected_count)

    def test_count_and_byte_accounting(self):
        e = SelectedEvidence(evidence()); e.offer(rgb()); e.offer(rgb(101))
        self.assertEqual((2, 64, 64), (e.selected_count, e.selected_bytes, e.pending_bytes))
        r = e.finish(writer)
        self.assertEqual((2, 64, 0), (r['written_image_count'], r['written_raw_bytes'], r['pending_bytes']))
        self.assertTrue(r['accounting_match'])
        self.assertEqual('NOT_VERIFIED', r['actual_file_integrity'])

    def test_image_count_budget(self):
        e = SelectedEvidence(evidence(max_images=1)); e.offer(rgb())
        with self.assertRaisesRegex(EvidenceError, 'BUDGET'):
            e.offer(rgb(101))
        self.assertEqual(1, e.rejected_budget)

    def test_byte_budget(self):
        e = SelectedEvidence(evidence(budget_bytes=40)); e.offer(rgb())
        with self.assertRaisesRegex(EvidenceError, 'BUDGET'):
            e.offer(rgb(101))
        self.assertEqual(32, e.selected_bytes)

    def test_pending_count_limit(self):
        e = SelectedEvidence(evidence(pending_images=1)); e.offer(rgb())
        with self.assertRaisesRegex(EvidenceError, 'HANDOFF_OVERFLOW'):
            e.offer(rgb(101))

    def test_pending_bytes_limit(self):
        e = SelectedEvidence(evidence(pending_bytes=40)); e.offer(rgb())
        with self.assertRaisesRegex(EvidenceError, 'HANDOFF_OVERFLOW'):
            e.offer(rgb(101))

    def test_intermediate_drain_does_not_reset_total_budget(self):
        e = SelectedEvidence(evidence(budget_bytes=40)); e.offer(rgb()); e.drain(writer)
        with self.assertRaisesRegex(EvidenceError, 'BUDGET'):
            e.offer(rgb(101))

    def test_wrong_writer_receipt_rejected(self):
        for receipt in (WriteReceipt(101, 32, sha256(rgb().payload).hexdigest()),
                        WriteReceipt(100, 31, sha256(rgb().payload).hexdigest()), WriteReceipt(100, 32, 'wrong')):
            e = SelectedEvidence(evidence()); e.offer(rgb())
            with self.assertRaises(EvidenceError):
                e.finish(lambda p: receipt)
            self.assertEqual(0, e.written_count)

    def test_missing_selected_frames_not_claimed_complete(self):
        e = SelectedEvidence(evidence()); r = e.finish(writer)
        self.assertEqual(3, r['missing_selected_frames'])
        self.assertFalse(r['selection_complete'])

    def test_selected_unpaired_image_still_written(self):
        s = session(); publish(s); send(s); s.consume_one(); close(s)
        r = s.finish(writer)
        self.assertEqual(1, r['evidence']['written_image_count'])
        self.assertEqual(1, len(r['unpaired']))

    def test_budget_failure_propagates_to_coordinator(self):
        s = session(ep=evidence(budget_bytes=1)); publish(s); send(s)
        with self.assertRaises(EvidenceError):
            s.consume_one()
        self.assertEqual('CONSUMER_FAILURE', s.summary()['failure'])
        self.assertEqual('EVIDENCE_BUDGET_EXCEEDED', s.evidence.failure)

    def test_summary_json_roundtrip(self):
        s = session(); publish(s); send(s); s.consume_one(); close(s)
        summary = s.finish(writer)
        serialized = json.loads(json.dumps(summary))
        self.assertEqual(32, serialized['evidence']['written_raw_bytes'])
        self.assertNotIn('raw_data', json.dumps(s.summary()))

    def test_evidence_policy_bounds(self):
        for kw in (dict(windows=((2, 3), (3, 4))), dict(windows=((-1, 1),)), dict(max_images=0), dict(budget_bytes=200*1024**2+1)):
            with self.assertRaises(ValueError):
                evidence(**kw)

    def test_no_simulator_or_execution_module_imports(self):
        import ast
        for name in ('m3_sensor_bridge', 'm3_shadow_ingress', 'm3_evidence_handoff'):
            text = (Path(__file__).parents[1]/'src'/'autonomy'/f'{name}.py').read_text(encoding='utf-8')
            tree = ast.parse(text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    modules = [node.module or '']
                else:
                    continue
                self.assertFalse(any(m.startswith(('carla', 'rclpy', 'controller', 'localization', 'm3_world')) for m in modules))


if __name__ == '__main__':
    unittest.main()
