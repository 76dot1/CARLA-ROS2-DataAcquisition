"""Feature-level reflections, not object identity; no live resources."""
from dataclasses import replace
import unittest

from test_m3_conflict_observations import adapter, inputs


class FeatureSupportTests(unittest.TestCase):
    def collect(self, labels, confidences=None, boxes=None, **kw):
        _, d, r, e, c = inputs(label=labels[0], **kw)
        confidences = confidences or [.9] * len(labels)
        boxes = boxes or [d.raw_detections[0].bbox_xyxy_px] * len(labels)
        ds = tuple(replace(d.raw_detections[0], raw_label=label, confidence=conf,
                           bbox_xyxy_px=box) for label, conf, box in zip(labels, confidences, boxes))
        a = adapter(); a.collect(replace(d, raw_detections=ds), r, e, c)
        return a

    def test_same_vehicle_category_one_point_one_representative(self):
        a = self.collect(['car', 'truck', 'car'], [.4, .8, .8])
        evidence = a.last_evidence['crossing']; objects = evidence.objects
        self.assertEqual('RISK', evidence.status)
        self.assertEqual('FEATURE_LEVEL_MULTI_BBOX_RETURN_OVERLAPS_ZONE', evidence.reason)
        self.assertEqual([(), (0,), ()], [o['radar_indices'] for o in objects])
        p = objects[1]['radar_support_provenance'][0]
        self.assertEqual('FEATURE_LEVEL_MULTI_BBOX', p['source'])
        self.assertEqual([0, 1, 2], [d['raw_detection_index'] for d in p['matching_raw_detections']])
        self.assertEqual(1, p['representative_raw_detection_index'])
        self.assertFalse(p['object_identity_confirmed'])

    def test_person_overlap_same_feature_only(self):
        a = self.collect(['person', 'person'])
        self.assertEqual('RISK', a.last_evidence['pedestrian'].status)
        self.assertEqual([(0,), ()], [o['radar_indices'] for o in a.last_evidence['pedestrian'].objects])

    def test_mixed_features_or_unsupported_label_remain_unknown(self):
        for labels in (['car', 'person'], ['car', 'truck', 'suitcase'], ['person', 'suitcase']):
            a = self.collect(labels)
            for ev in a.last_evidence.values():
                self.assertEqual('UNKNOWN', ev.status)
                self.assertTrue(all(o['radar_indices'] == () for o in ev.objects))

    def test_different_overlapping_boxes_never_claim_single_object(self):
        a = self.collect(['car', 'truck'], boxes=[(30., 30., 55., 65.), (45., 35., 75., 70.)])
        objects = a.last_evidence['crossing'].objects
        self.assertEqual(1, sum(len(o['radar_indices']) for o in objects))
        for o in objects:
            for key in ('tracking_id', 'cartesian_velocity_mps', 'object_extent_m', 'position_uncertainty_m'):
                self.assertIsNone(o[key])
            self.assertFalse(o['exit_confirmed'])

    def test_low_confidence_and_no_support_no_feature_risk(self):
        for a in (self.collect(['car', 'truck'], [.09, .08]),
                  self.collect(['car', 'truck'], boxes=[(1., 1., 9., 9.)] * 2)):
            self.assertEqual('UNKNOWN', a.last_evidence['crossing'].status)

    def test_supported_outside_zone_and_disappearance_do_not_prove_clear(self):
        a = self.collect(['car', 'truck'], depth=20.)
        self.assertEqual('UNKNOWN', a.last_evidence['crossing'].status)
        _, d, r, e, c = inputs(101)
        a.collect(replace(d, raw_detections=()), r, e, c)
        for ev in a.last_evidence.values():
            self.assertEqual('UNKNOWN', ev.status)
            self.assertIsNone(ev.free_space_source)

    def test_unique_support_and_default_off_unchanged(self):
        a = self.collect(['car'])
        obj = a.last_evidence['crossing'].objects[0]
        self.assertEqual((0,), obj['radar_indices'])
        self.assertEqual(((11., 0., 0.),), obj['world_surface_points_m'])
        self.assertEqual('UNIQUE_BBOX', obj['radar_support_provenance'][0]['source'])
        self.assertEqual('RGB_RADAR_RETURN_OVERLAPS_ZONE', a.last_evidence['crossing'].reason)
        from autonomy.adapters.conflict_observations import ConflictObservationAdapter
        self.assertEqual({'crossing': None, 'pedestrian': None}, ConflictObservationAdapter().collect())


if __name__ == '__main__': unittest.main()
