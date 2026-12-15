"""Focused saved-output checks and explicit doubles, never live/model tests."""
from dataclasses import asdict
import json
import sys
import tempfile
import unittest

import analyze_saved as a
from autonomy.m3_sensor_lead import SensorLeadFrame, LeadPoint, select_lead
from autonomy.sensor_contract import MeasurementOrigin
from autonomy.types import EgoState, Point, Source, Stamp
from autonomy.route import Route


class SavedEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result=a.analyze()
        cls.frames={v['frame']:v for v in cls.result['frames']}

    def test_actual_sources_raw_and_64_commands_preserved(self):
        r=self.result
        self.assertEqual([],r['raw_hash_mismatches'])
        self.assertTrue(all(r['source_at_actual_matches'].values()))
        self.assertEqual(64,r['normal_applications'])
        self.assertEqual(64,r['normal_confirmation_matching_requires_saved_schema'])
        self.assertEqual({'NORMAL_SENSOR_CRUISE':40,'NORMAL_SENSOR_FOLLOW':24},r['normal_behaviors'])

    def test_saved_detection_filters_and_radar_projection_reproduce(self):
        self.assertEqual(5,len(self.result['replays']))
        for r in self.result['replays']:
            self.assertTrue(r['detection_filter_equal'])
            self.assertTrue(r['association_discrete_and_raw_equal'])
            self.assertLess(r['geometry_max_abs_roundoff'],1e-10)
        self.assertEqual([4,3,3,2,0],[len(self.frames[f]['association_candidates']) for f in (114212,114214,114216,114218,114220)])

    def test_full_box_class_change_and_remaining_confidence_filter(self):
        f=self.frames[114220]
        full=f['overlapping_full_boxes'][0]
        self.assertEqual(('suitcase',33),(full['raw_label'],full['raw_class_id']))
        self.assertAlmostEqual(.5565600991249084,full['confidence'])
        self.assertGreater(full['iou_with_114218_selected_box'],.96)
        self.assertLess(f['vehicle_max']['iou_with_114218_selected_box'],.01)
        self.assertEqual(73,f['diagnostics']['rejected_by_class'])
        self.assertEqual(10,f['diagnostics']['candidate_count'])
        self.assertTrue(all(c['confidence']<.1 for c in f['vehicle_candidates']))
        self.assertEqual({'CONFIDENCE_FILTERED'},set(c['stage'] for c in self.result['replays'][-1]['candidate_filter_trace']))

    def test_rejected_box_geometry_is_not_production_association(self):
        f=self.frames[114220]
        self.assertEqual(70,f['valid_radar_point_count'])
        self.assertEqual(70,f['image_fov_points'])
        self.assertEqual(54,f['overlapping_full_boxes'][0]['geometric_radar_hits_without_class_or_confidence_acceptance'])
        self.assertEqual({'UNMATCHED':70},f['point_status'])
        self.assertEqual([],f['association_candidates'])

    def test_frame219_has_image_but_no_new_model_result(self):
        f=self.frames[114219]
        self.assertEqual('NOT_RUN_THIS_FRAME',f['model_inference'])
        self.assertEqual(114218,f['reused_origin_frame'])
        self.assertAlmostEqual(.05,f['reused_age_s'],places=7)
        self.assertNotIn('vehicle_max',f)

    def test_empty_selection_cannot_become_lead(self):
        # Actual frame220 points/origins + clearly SYNTHETIC valid ego/route.
        # Geometry cannot affect this empty-candidate result. No GT pose input.
        row=next(r for r in a.read_rows(a.RUN/'sensors/front-observations.jsonl') if r['clock']['frame']==114220)
        assoc=row['producer']['association'];clock=a.SimulationClock(**row['clock'])
        sensor_stamp=Stamp(Source.SENSOR,clock.timestamp_s,clock.frame,True)
        frame=SensorLeadFrame(MeasurementOrigin(assoc['camera_sensor_id'],sensor_stamp),
            MeasurementOrigin(assoc['radar_sensor_id'],sensor_stamp),(),
            tuple(LeadPoint(tuple(p['radar_local_xyz_m']),p['raw']['velocity_mps'],tuple(p['candidate_indices']),False) for p in assoc['points']),True)
        ego=EgoState(Point(0,0),1.,0.,Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,True))
        route=Route([Point(0,0),Point(90,0)])
        mount=a.SensorMount((2.5399018287658692,0.,.8),(0.,0.,0.))
        trace={}
        result=select_lead(frame,ego,route,mount,(),lane_half_width_m=2.,clock=clock,max_age_s=.25,minimum_support=6,trace=trace)
        self.assertEqual(row['producer']['selection'],a.canonical(asdict(result)))
        self.assertEqual('NO_SELECTOR_INPUT_CANDIDATES',trace['final']['absence_reason'])

    def test_existing_readiness_loss_guard_applies_brake_with_doubles(self):
        sys.path.insert(0,str(a.ROOT/'tests'))
        from test_scenario_actuation import ScenarioActuationTests
        tmp=a.OUT/'tmp';tmp.mkdir(exist_ok=True);old_temp=tempfile.tempdir;tempfile.tempdir=str(tmp)
        fixture=ScenarioActuationTests()
        try:
            fixture.setUp()
            boundary=fixture.create();boundary.arm('explicit-test')
            boundary.step(*fixture.inputs(),ready=True)
            args=list(fixture.inputs(frame=21));args[-1]['observation_status']='VALID_ABSENCE'
            with self.assertRaisesRegex(RuntimeError,'READINESS_LOST_AFTER_START'):
                boundary.step(*args,ready=False)
            self.assertEqual(1,sum(c.throttle>0 for c in fixture.world.ego.commands))
            self.assertEqual((0.,1.),(fixture.world.ego.commands[-1].throttle,fixture.world.ego.commands[-1].brake))
        finally:
            fixture.tearDown();tempfile.tempdir=old_temp


if __name__=='__main__':
    unittest.main(verbosity=2)
