"""B3A fake detector only; no weights/inference, CARLA, files or GT evaluator."""
import ast
from dataclasses import asdict, fields, FrozenInstanceError, replace
import hashlib
import json
from pathlib import Path
import unittest

from autonomy.m3_vehicle_detection import (BgraImage, CameraMeasurement, CandidatePolicy,
    DetectionBatch, DetectorImage, DetectorMetadata, RawDetection, VehicleCandidate,
    detect_candidates, detector_image, image_view)
from autonomy.sensor_contract import SimulationClock
from autonomy.types import Source
from test_m3_shadow_collector import configs, rgb


META = DetectorMetadata('fake', 'test-model-config', 'cpu', 'test-v1', 'no-real-weights')
POLICY = CandidatePolicy('test-policy', (('car', 'VEHICLE'), ('truck', 'VEHICLE')), .5, 'RGB', 32, 8)
CLOCK = SimulationClock(50., 1000)
BOX = RawDetection((0., 0., 3., 2.), 'car', .9, 2)


class FakeBackend:
    metadata = META

    def __init__(self, detections=(), callback=None):
        self.detections, self.callback = detections, callback
        self.calls = []

    def detect(self, image_input):
        self.calls.append(image_input)
        batch = DetectionBatch('SUCCESS', image_input.origin, self.metadata, self.detections, True)
        return self.callback(batch) if self.callback else batch


class VehicleDetectionTests(unittest.TestCase):
    def view(self, packet=None, **kwargs):
        return image_view(packet or rgb(), configs()[0], CLOCK, max_image_bytes=32, **kwargs)

    def observe(self, detections=(), *, packet=None, backend=None, policy=POLICY, **kwargs):
        ticks = iter((1000., 1000.125))
        return detect_candidates(packet or rgb(), configs()[0], backend or FakeBackend(detections),
            policy, clock=CLOCK, monotonic_clock=kwargs.pop('monotonic_clock', lambda: next(ticks)), **kwargs)

    def test_bgra_shape_stride_and_raw_preserved(self):
        p = rgb(); view = self.view(p)
        self.assertIs(p.payload, view.pixels)
        self.assertEqual((4, 2, 16, 'BGRA8'), (view.origin.width, view.origin.height, view.stride_bytes, view.origin.encoding))

    def test_rgb_channel_conversion_all_rows(self):
        image = detector_image(self.view(), 'RGB')
        self.assertEqual(bytes(v for i in range(0, 32, 4) for v in (i+2, i+1, i)), image.pixels)
        self.assertEqual(12, image.stride_bytes)

    def test_bgr_channel_conversion_all_rows(self):
        image = detector_image(self.view(), 'BGR')
        self.assertEqual(bytes(v for i in range(0, 32, 4) for v in (i, i+1, i+2)), image.pixels)

    def test_alpha_ignored_only_in_new_buffer(self):
        original = rgb(); changed = bytearray(original.payload); changed[3::4] = bytes([255] * 8)
        self.assertEqual(detector_image(self.view(original), 'RGB').pixels,
                         detector_image(self.view(replace(original, payload=bytes(changed))), 'RGB').pixels)
        self.assertEqual(bytes(range(32)), original.payload)

    def test_immutable_image_buffers(self):
        view = self.view(); image = detector_image(view, 'RGB')
        with self.assertRaises(TypeError): image.pixels[0] = 1
        with self.assertRaises(FrozenInstanceError): view.stride_bytes = 32
        with self.assertRaises(ValueError): BgraImage(view.origin, 16, bytearray(32))

    def test_bad_stride_rejected(self):
        origin = self.view().origin
        for stride in (0, 15, 17, 16., True):
            with self.subTest(stride=stride), self.assertRaises(ValueError): BgraImage(origin, stride, bytes(32))
        with self.assertRaises(ValueError): DetectorImage(origin, 'RGB', 16, bytes(32))

    def test_dimensions_mismatch_no_detector_call(self):
        for change in (dict(width=5), dict(height=3), dict(width=True)):
            b = FakeBackend(); r = self.observe(packet=replace(rgb(), **change), backend=b)
            self.assertEqual('FAILURE', r.status); self.assertEqual([], b.calls)

    def test_unsupported_encoding_no_detector_call(self):
        r = self.observe(packet=replace(rgb(), encoding='RGBA8'))
        self.assertEqual('IMAGE_INPUT:INVALID_RGB_METADATA', r.failure_reason)

    def test_truncated_oversize_and_mutable_payloads_rejected(self):
        for payload in (bytes(31), bytes(33), bytearray(32)):
            r = self.observe(packet=replace(rgb(), payload=payload))
            self.assertEqual('FAILURE', r.status)

    def test_explicit_reference_loader(self):
        p = replace(rgb(), payload=None, image_reference='opaque-frame')
        seen = []
        def load(reference):
            seen.append(reference); return bytes(range(32))
        r = self.observe(packet=p, reference_loader=load)
        self.assertEqual('SUCCESS', r.status)
        self.assertEqual(['opaque-frame'], seen)
        self.assertEqual('opaque-frame', r.origin.image_reference)

    def test_unresolved_reference_is_failure_not_empty_success(self):
        r = self.observe(packet=replace(rgb(), payload=None, image_reference='opaque'))
        self.assertEqual('IMAGE_INPUT:IMAGE_REFERENCE_UNRESOLVED', r.failure_reason)

    def test_reference_loader_failure_and_wrong_size(self):
        p = replace(rgb(), payload=None, image_reference='opaque')
        def failed(_): raise OSError('test')
        self.assertEqual('IMAGE_INPUT:OSError', self.observe(packet=p, reference_loader=failed).failure_reason)
        self.assertEqual('FAILURE', self.observe(packet=p, reference_loader=lambda _: bytes(31)).status)

    def test_reference_and_payload_not_both_allowed(self):
        self.assertEqual('FAILURE', self.observe(packet=replace(rgb(), image_reference='opaque')).status)

    def test_wrong_identity_and_fov(self):
        for change in (dict(sensor_id='other'), dict(config_reference='other'), dict(horizontal_fov_deg=89.)):
            self.assertEqual('FAILURE', self.observe(packet=replace(rgb(), **change)).status)

    def test_image_budget_before_loader(self):
        b = FakeBackend()
        r = self.observe(backend=b, policy=replace(POLICY, max_image_bytes=31))
        self.assertEqual('IMAGE_INPUT:IMAGE_BUDGET_EXCEEDED', r.failure_reason)
        self.assertFalse(b.calls)

    def test_one_vehicle_candidate(self):
        r = self.observe((BOX,)); c = r.candidates[0]
        self.assertEqual('SUCCESS', r.status)
        self.assertEqual(('VEHICLE', BOX.bbox_xyxy_px, .9, 'car', 2, True),
                         (c.category, c.bbox_xyxy_px, c.confidence, c.raw_label, c.raw_class_id, c.valid))

    def test_multiple_candidates_keep_raw_order_and_indices(self):
        raw = (BOX, replace(BOX, raw_label='person'), replace(BOX, raw_label='truck'))
        r = self.observe(raw)
        self.assertEqual([0, 2], [c.raw_detection_index for c in r.candidates])
        self.assertEqual(['car', 'truck'], [c.raw_label for c in r.candidates])
        self.assertIs(raw, r.raw_detections)

    def test_zero_candidates_valid_coverage(self):
        r = self.observe()
        self.assertEqual(('SUCCESS', None, (), 0), (r.status, r.failure_reason, r.candidates, r.diagnostics.raw_detection_count))

    def test_explicit_backend_failure_not_absence(self):
        b = FakeBackend(callback=lambda batch: replace(batch, status='FAILURE', failure_reason='MODEL_UNAVAILABLE'))
        r = self.observe(backend=b)
        self.assertEqual('BACKEND_FAILURE:MODEL_UNAVAILABLE', r.failure_reason)
        self.assertEqual('FAILURE', r.status)
        self.assertIsNone(r.raw_detections)

    def test_backend_exception_normalized(self):
        def fail(_): raise RuntimeError('backend diagnostic')
        r = self.observe(backend=FakeBackend(callback=fail))
        self.assertEqual('BACKEND_EXCEPTION:RuntimeError', r.failure_reason)
        self.assertEqual(.125, r.diagnostics.processing_duration_s)

    def test_timeout_not_empty_success(self):
        def fail(_): raise TimeoutError()
        self.assertEqual('BACKEND_TIMEOUT', self.observe(backend=FakeBackend(callback=fail)).failure_reason)

    def test_keyboard_interrupt_propagates(self):
        def fail(_): raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt): self.observe(backend=FakeBackend(callback=fail))

    def test_malformed_batch_container(self):
        for result in (None, [], {}, 'SUCCESS'):
            self.assertEqual('MALFORMED_BATCH', self.observe(backend=FakeBackend(callback=lambda _, r=result: r)).failure_reason)

    def test_missing_coverage_not_absence(self):
        for coverage in (False, None, 1):
            b = FakeBackend(callback=lambda batch, c=coverage: replace(batch, coverage_valid=c))
            self.assertEqual('FAILURE', self.observe(backend=b).status)

    def test_status_and_failure_reason_consistency(self):
        for change in (dict(status='UNKNOWN'), dict(failure_reason='error')):
            b = FakeBackend(callback=lambda batch, c=change: replace(batch, **c))
            self.assertEqual('FAILURE', self.observe(backend=b).status)

    def test_bbox_full_frame_half_open_valid(self):
        r = self.observe((replace(BOX, bbox_xyxy_px=(0., 0., 4., 2.)),))
        self.assertEqual('SUCCESS', r.status)
        self.assertEqual((0., 0., 4., 2.), r.candidates[0].bbox_xyxy_px)

    def test_bbox_fractional_coordinates_preserved(self):
        box = (.25, .125, 3.75, 1.9)
        self.assertEqual(box, self.observe((replace(BOX, bbox_xyxy_px=box),)).candidates[0].bbox_xyxy_px)

    def test_zero_area_and_inverted_boxes(self):
        for box in ((0.,0.,0.,1.), (1.,0.,0.,1.), (0.,1.,1.,1.), (0.,2.,1.,1.)):
            r = self.observe((replace(BOX, bbox_xyxy_px=box),))
            self.assertEqual('MALFORMED_DETECTOR_OUTPUT', r.failure_reason)
            self.assertEqual(1, r.diagnostics.rejected_malformed)

    def test_nonfinite_box_and_bool_rejected(self):
        for v in (float('nan'), float('inf'), float('-inf'), True):
            self.assertEqual('FAILURE', self.observe((replace(BOX, bbox_xyxy_px=(v,0.,1.,1.)),)).status)

    def test_out_of_frame_rejected_not_clipped(self):
        for box in ((-.1,0.,1.,1.), (0.,-.1,1.,1.), (0.,0.,4.1,1.), (0.,0.,1.,2.1)):
            r = self.observe((replace(BOX, bbox_xyxy_px=box),))
            self.assertEqual('FAILURE', r.status); self.assertEqual((), r.candidates)

    def test_bad_bbox_structure(self):
        for box in (None, [0,0,1,1], (), (0,1), ('0',0,1,1)):
            self.assertEqual('FAILURE', self.observe((replace(BOX, bbox_xyxy_px=box),)).status)

    def test_class_mapping_explicit_no_implicit_case_conversion(self):
        raw = tuple(replace(BOX, raw_label=s) for s in ('person','traffic light','unknown','Car','motorcycle'))
        r = self.observe(raw)
        self.assertEqual('SUCCESS', r.status); self.assertEqual((), r.candidates)
        self.assertEqual(5, r.diagnostics.rejected_by_class)
        self.assertEqual(raw, r.raw_detections)

    def test_vehicle_mapping_is_configurable(self):
        p = replace(POLICY, class_mapping=(('custom_vehicle', 'VEHICLE'),))
        r = self.observe((BOX, replace(BOX, raw_label='custom_vehicle')), policy=p)
        self.assertEqual(['custom_vehicle'], [c.raw_label for c in r.candidates])

    def test_confidence_threshold_inclusive(self):
        r = self.observe(tuple(replace(BOX, confidence=c) for c in (.49, .5, .51)))
        self.assertEqual([.5, .51], [c.confidence for c in r.candidates])
        self.assertEqual(1, r.diagnostics.rejected_by_confidence)

    def test_invalid_confidence_is_failure_not_filtered(self):
        for confidence in (-.1, 1.1, float('nan'), float('inf'), True, None):
            r = self.observe((replace(BOX, confidence=confidence),))
            self.assertEqual('FAILURE', r.status); self.assertEqual(1, r.diagnostics.rejected_malformed)

    def test_malformed_class(self):
        for change in (dict(raw_label=''), dict(raw_label=None), dict(raw_class_id=True)):
            self.assertEqual('FAILURE', self.observe((replace(BOX, **change),)).status)

    def test_diagnostics_partition_and_whole_batch_failure(self):
        raw = (BOX, replace(BOX, raw_label='person'), replace(BOX, confidence=.1), replace(BOX, confidence=2.))
        r = self.observe(raw); d = r.diagnostics
        self.assertEqual('FAILURE', r.status)
        self.assertEqual((4,0,1,1,1,1), (d.raw_detection_count,d.candidate_count,d.rejected_by_class,
                         d.rejected_by_confidence,d.rejected_malformed,d.withheld_due_to_failure))
        self.assertEqual(((3,'INVALID_CONFIDENCE'),),d.issues)
        self.assertEqual((), r.candidates)

    def test_raw_filtered_outputs_retained(self):
        raw = (replace(BOX, confidence=.1), replace(BOX,raw_label='person'))
        r = self.observe(raw)
        self.assertEqual('SUCCESS', r.status); self.assertEqual(raw, r.raw_detections)
        self.assertEqual(0, r.diagnostics.candidate_count)

    def test_malformed_detection_type_and_container(self):
        self.assertEqual('MALFORMED_DETECTOR_OUTPUT',self.observe((None,)).failure_reason)
        self.assertEqual('MALFORMED_DETECTIONS',self.observe([BOX]).failure_reason)

    def test_detection_budget_fail_closed(self):
        r = self.observe((BOX,)*9)
        self.assertEqual('DETECTION_BUDGET_EXCEEDED',r.failure_reason)
        self.assertEqual(9,r.diagnostics.raw_detection_count)

    def test_measurement_stamp_and_fov_preserved(self):
        p = rgb(); r = self.observe((BOX,),packet=p)
        self.assertIs(p.stamp,r.origin.stamp)
        self.assertIs(p.stamp,r.candidates[0].origin.stamp)
        self.assertEqual((p.sensor_id,p.config_reference,p.horizontal_fov_deg),
                         (r.origin.sensor_id,r.origin.config_reference,r.origin.horizontal_fov_deg))

    def test_inference_clock_separate(self):
        r = self.observe((BOX,))
        self.assertEqual(5.,r.origin.stamp.timestamp_s)
        self.assertEqual((1000.,1000.125,.125),(r.diagnostics.inference_start_monotonic_s,
            r.diagnostics.inference_end_monotonic_s,r.diagnostics.processing_duration_s))

    def test_bad_inference_clock_rejects(self):
        for times in ((2.,1.), (2.,float('nan')),(-1.,0.),(True,2.)):
            values=iter(times)
            self.assertEqual('INVALID_INFERENCE_CLOCK',self.observe((BOX,),monotonic_clock=lambda:next(values)).failure_reason)

    def test_backend_metadata_preserved(self):
        r = self.observe((BOX,))
        self.assertIs(META,r.backend); self.assertIs(META,r.candidates[0].backend)
        self.assertEqual('test-policy',r.policy_reference)

    def test_backend_metadata_mismatch(self):
        b=FakeBackend(callback=lambda batch:replace(batch,backend=replace(META,model_config_id='other')))
        self.assertEqual('BATCH_PROVENANCE_MISMATCH',self.observe(backend=b).failure_reason)

    def test_batch_frame_time_identity_mismatch(self):
        origin=self.view().origin
        for changed in (replace(origin,stamp=replace(origin.stamp,frame=99)),
                        replace(origin,stamp=replace(origin.stamp,timestamp_s=4.9)),
                        replace(origin,sensor_id='other'),replace(origin,width=5)):
            b=FakeBackend(callback=lambda batch,o=changed:replace(batch,origin=o))
            self.assertEqual('BATCH_PROVENANCE_MISMATCH',self.observe(backend=b).failure_reason)

    def test_gt_input_and_gt_output_rejected(self):
        for source in (Source.GROUND_TRUTH,Source.MOCK,Source.DERIVED):
            p=replace(rgb(),stamp=replace(rgb().stamp,source=source))
            self.assertEqual('FAILURE',self.observe(packet=p).status)
        b=FakeBackend((BOX,),callback=lambda batch:replace(batch,source=Source.GROUND_TRUTH))
        self.assertEqual('BATCH_PROVENANCE_MISMATCH',self.observe(backend=b).failure_reason)

    def test_future_and_invalid_sensor_stamp(self):
        for stamp in (replace(rgb().stamp,frame=1001),replace(rgb().stamp,timestamp_s=51.),
                      replace(rgb().stamp,valid=False),None):
            self.assertEqual('FAILURE',self.observe(packet=replace(rgb(),stamp=stamp)).status)

    def test_candidate_has_no_range_speed_lane_or_actor_fields(self):
        names={f.name for f in fields(VehicleCandidate)}
        self.assertFalse(names & {'depth','gap_m','relative_speed_mps','lane','lead','gt_actor_id'})
        with self.assertRaises(TypeError): RawDetection(**dict(asdict(BOX),gt_actor_id=42))

    def test_raw_packet_unchanged(self):
        p=rgb(); before=asdict(p); digest=hashlib.sha256(p.payload).hexdigest()
        self.observe((BOX,),packet=p)
        self.assertEqual(before,asdict(p)); self.assertEqual(digest,hashlib.sha256(p.payload).hexdigest())

    def test_result_strict_json_success_and_failure(self):
        for r in (self.observe((BOX,)),self.observe((replace(BOX,confidence=float('nan')),))):
            data=json.loads(json.dumps(asdict(r),allow_nan=False))
            self.assertEqual(r.status,data['status'])
            self.assertEqual(100,data['origin']['stamp']['frame'])

    def test_policy_requires_explicit_valid_choices(self):
        for change in (dict(confidence_threshold=None),dict(confidence_threshold=1.1),
                       dict(class_mapping=(('car','PERSON'),)),dict(class_mapping=(('car','VEHICLE'),)*2),
                       dict(max_detections=0),dict(channel_order='RGBA')):
            with self.subTest(change=change),self.assertRaises(ValueError):replace(POLICY,**change)

    def test_candidate_validation_cannot_mark_invalid_as_valid(self):
        c=self.observe((BOX,)).candidates[0]
        for change in (dict(valid=False),dict(confidence=float('nan')),dict(bbox_xyxy_px=(0,0,0,0))):
            with self.assertRaises(ValueError):replace(c,**change)

    def test_no_backend_stale_result_reused(self):
        b=FakeBackend((BOX,)); first=self.observe(backend=b)
        b.callback=lambda batch:replace(batch,status='FAILURE',failure_reason='TEST')
        second=self.observe(backend=b,packet=rgb(101))
        self.assertEqual(1,len(first.candidates)); self.assertEqual((),second.candidates)
        self.assertEqual('FAILURE',second.status);self.assertEqual(101,second.origin.stamp.frame)

    def test_module_has_no_simulator_gt_or_model_dependency(self):
        path=Path(__file__).parents[1]/'src/autonomy/m3_vehicle_detection.py'
        tree=ast.parse(path.read_text())
        imports=[n.module or '' for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        self.assertFalse(any(any(x in name for x in ('carla','ground_truth','torch','radar','controller','m3_world')) for name in imports))


if __name__ == '__main__':
    unittest.main()
