"""Offline analysis contracts using synthetic stored detections, no inference."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from analyze_m3_confidence import analyze, distribution, quantile
from autonomy.m3_single_lead import iou


def frame(n,items):
    gt=[10.,10.,30.,30.];t=n*.1;cs=[]
    for j,(box,score,label) in enumerate(items):
        cs.append(dict(bbox_xyxy_px=box,confidence=score,raw_label=label,category='VEHICLE',
            raw_detection_index=j,valid=True,origin=dict(width=100,height=100,
            stamp=dict(frame=n,timestamp_s=t,source='sensor',valid=True))))
    return dict(camera_frame=n,camera_timestamp_s=t,detector_status='SUCCESS',failure_reason=None,
        gt=dict(frame=n,timestamp_s=t,visibility='VISIBLE',bbox=gt,lead_actor_id=7),
        candidates=cs,candidate_gt_ious=[iou(c['bbox_xyxy_px'],gt) for c in cs])


MATCH=([10.,10.,30.,30.],.8,'car')
PARTIAL=([20.,10.,40.,30.],.4,'truck')
FAR=([50.,50.,60.,60.],.6,'bus')


class ConfidenceAnalysisTests(unittest.TestCase):
    def rows(self):return [frame(1,[MATCH,PARTIAL,FAR]),frame(2,[])]
    def test_iou_groups(self):
        r=analyze(self.rows());self.assertEqual(2,r['groups']['0.3']['matched_confidence']['count']);self.assertEqual(1,r['groups']['0.5']['matched_confidence']['count']);self.assertEqual(1,r['groups']['0.7']['matched_confidence']['count'])
    def test_retention_is_frames_not_candidate_count(self):
        s=analyze(self.rows(),thresholds=[.05])['sweep'][0]
        self.assertEqual((1,.5),(s['matched_frames'],s['lead_frame_retention']))
    def test_unmatched_count(self):
        s=analyze(self.rows(),thresholds=[.05])['sweep']
        self.assertEqual((1,2,2),tuple(x['unmatched_candidates'] for x in s))
    def test_zero_multiple_counts(self):
        s=analyze(self.rows(),thresholds=[.05])['sweep'][0]
        self.assertEqual((1,1),(s['zero_candidate_frames'],s['multiple_candidate_frames']))
    def test_confidence_inclusive_boundary(self):
        s=analyze(self.rows(),thresholds=[.8])['sweep'][0];self.assertEqual(1,s['retained_candidates']);self.assertEqual(1,s['matched_frames'])
    def test_high_threshold_lead_loss(self):
        s=analyze(self.rows(),thresholds=[.81])['sweep'][0];self.assertEqual(0,s['matched_frames']);self.assertEqual(2,s['zero_candidate_frames'])
    def test_best_iou_not_best_confidence(self):
        r=analyze([frame(1,[(MATCH[0],.1,'car'),FAR])]);self.assertEqual(.1,r['series'][0]['best_iou_candidate_confidence'])
    def test_low_best_iou_not_forced_tp(self):
        r=analyze([frame(1,[FAR])]);self.assertEqual(0,r['sweep'][0]['matched_frames']);self.assertEqual(0,r['best_iou']['max'])
    def test_duplicate_boxes_do_not_inflate_frame_recall(self):
        s=analyze([frame(1,[MATCH,MATCH])])['sweep'][0];self.assertEqual(2,s['retained_candidates']);self.assertEqual(1,s['matched_frames'])
    def test_tie_break_preserves_input_order(self):
        r=analyze([frame(1,[(MATCH[0],.1,'truck'),MATCH])]);self.assertEqual('truck',r['series'][0]['best_iou_candidate_raw_class'])
    def test_empty_candidates_preserved(self):
        r=analyze([frame(1,[])]);self.assertEqual(1,r['visible_frames']);self.assertIsNone(r['best_iou']['median']);self.assertEqual(1,r['sweep'][0]['zero_candidate_frames'])
    def test_mean_p95_max_counts(self):
        s=analyze(self.rows(),thresholds=[.05])['sweep'][0];self.assertEqual(1.5,s['candidates_per_frame_mean']);self.assertAlmostEqual(2.85,s['candidates_per_frame_p95']);self.assertEqual(3,s['candidates_per_frame_max'])
    def test_quantile_interpolation(self):
        d=distribution([0,1,2,3,4]);self.assertEqual(2,d['median']);self.assertAlmostEqual(.2,d['p5']);self.assertAlmostEqual(3.8,d['p95'])
    def test_singleton_and_empty_quantiles(self):
        self.assertEqual(5,quantile([5],.95));self.assertIsNone(distribution([])['max'])
    def test_deterministic_and_no_input_mutation(self):
        rows=self.rows();before=copy.deepcopy(rows)
        self.assertEqual(json.dumps(analyze(rows),sort_keys=True),json.dumps(analyze(rows),sort_keys=True));self.assertEqual(before,rows)
    def test_raw_class_counts(self):
        r=analyze(self.rows());self.assertEqual(1,r['by_class']['truck']['confidence']['count']);self.assertEqual(0,r['by_class']['motorcycle']['confidence']['count'])
    def test_missing_field(self):
        rows=self.rows();del rows[0]['candidate_gt_ious']
        with self.assertRaises(ValueError):analyze(rows)
    def test_length_mismatch(self):
        rows=self.rows();rows[0]['candidate_gt_ious'].pop()
        with self.assertRaises(ValueError):analyze(rows)
    def test_numeric_invalid(self):
        for val in (float('nan'),float('inf'),-.1,1.1,True):
            with self.subTest(val=val):
                rows=self.rows();rows[0]['candidates'][0]['confidence']=val
                with self.assertRaises(ValueError):analyze(rows)
    def test_stored_iou_corruption(self):
        rows=self.rows();rows[0]['candidate_gt_ious'][0]=.9
        with self.assertRaises(ValueError):analyze(rows)
    def test_float_roundoff_iou_accepted(self):
        rows=self.rows();rows[0]['candidate_gt_ious'][1]+=1e-15;analyze(rows)
    def test_duplicate_frame(self):
        with self.assertRaises(ValueError):analyze([frame(1,[MATCH]),frame(1,[MATCH])])
    def test_out_of_order_frame(self):
        with self.assertRaises(ValueError):analyze([frame(2,[MATCH]),frame(1,[MATCH])])
    def test_gt_frame_mismatch(self):
        rows=self.rows();rows[0]['gt']['frame']=99
        with self.assertRaises(ValueError):analyze(rows)
    def test_candidate_stamp_mismatch(self):
        rows=self.rows();rows[0]['candidates'][0]['origin']['stamp']['timestamp_s']=.2
        with self.assertRaises(ValueError):analyze(rows)
    def test_detector_failure_not_empty_success(self):
        rows=self.rows();rows[0]['detector_status']='FAILURE'
        with self.assertRaises(ValueError):analyze(rows)
    def test_visibility_unknown_not_silently_excluded(self):
        rows=self.rows();rows[0]['gt']['visibility']='UNKNOWN'
        with self.assertRaises(ValueError):analyze(rows)
    def test_missing_input(self):
        with self.assertRaises(ValueError):analyze([])
    def test_multiple_lead_identity(self):
        rows=self.rows();rows[1]['gt']['lead_actor_id']=8
        with self.assertRaises(ValueError):analyze(rows)
    def test_sweep_validation(self):
        for thresholds in ([],[float('nan')],[-.1],[True]):
            with self.assertRaises(ValueError):analyze(self.rows(),thresholds=thresholds)
    def test_collection_threshold_validation(self):
        with self.assertRaises(ValueError):analyze(self.rows(),collection_threshold=.7)
    def test_duplicate_raw_index(self):
        rows=self.rows();rows[0]['candidates'][1]['raw_detection_index']=0
        with self.assertRaises(ValueError):analyze(rows)
    def test_non_best_population_is_not_unmatched_population(self):
        r=analyze([frame(1,[MATCH,MATCH])]);self.assertEqual(1,r['non_best_confidence']['count']);self.assertEqual(0,r['groups']['0.3']['unmatched_confidence']['count'])


if __name__=='__main__':unittest.main()
