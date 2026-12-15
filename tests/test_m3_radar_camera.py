"""Minimal association: analytic geometry + mocked live handoff, no CARLA/ML."""
from dataclasses import asdict, replace
import json
from math import pi, sqrt
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch

from autonomy.m3_radar_camera import (RadarCameraShadow, polar_to_local,
    radar_to_camera, project_camera)
from autonomy.m3_raw import RadarDetection, SensorMount
from autonomy.m3_vehicle_detection import (CameraMeasurement, VehicleCandidate,
    VehicleShadowResult, DetectionDiagnostics)
from autonomy.sensor_contract import SimulationClock
from test_m3_shadow_collector import configs, radar, rgb
from test_m3_radar_startup import gate
from test_m3_vehicle_detection import META


ZERO = SensorMount((0.,0.,0.),(0.,0.,0.))
CLOCK = SimulationClock(50.,1000)


def detection(frame=100, boxes=((1.,.5,3.,1.5),), confidences=None):
    p=rgb(frame)
    origin=CameraMeasurement(p.sensor_id,p.config_reference,p.stamp,4,2,90.,'BGRA8',None)
    candidates=tuple(VehicleCandidate(b,'VEHICLE',confidence,'car',2,i,origin,META)
        for i,(b,confidence) in enumerate(zip(boxes,confidences or [.9]*len(boxes))))
    d=VehicleShadowResult('SUCCESS',None,origin,META,'collection-0.05',candidates,(),DetectionDiagnostics(len(candidates)))
    return NS(detection=d,age_frames_at_publication=12,age_simulation_s_at_publication=.6)


def packet(frame=100, points=None):
    return replace(radar(frame),detections=(RadarDetection(20.,0.,0.,-2.),) if points is None else points)


class GeometryTests(unittest.TestCase):
    def test_polar_straight_metres(self):
        self.assertEqual((20.,0.,0.),polar_to_local(packet().detections[0]))

    def test_positive_azimuth_is_right(self):
        xyz=polar_to_local(RadarDetection(10.,pi/6,0.,0.))
        self.assertAlmostEqual(5*sqrt(3),xyz[0]);self.assertAlmostEqual(5,xyz[1])
        self.assertGreater(project_camera(xyz,configs()[0].spec)[0],2)

    def test_positive_altitude_is_up(self):
        xyz=polar_to_local(RadarDetection(10.,0.,pi/6,0.))
        self.assertAlmostEqual(5,xyz[2])
        self.assertLess(project_camera(xyz,configs()[0].spec)[1],1)

    def test_actual_rigid_mount_translation(self):
        # Existing mounts, synthetic point. No stored-run reconstruction.
        r=SensorMount((2.5399018287658692,0.,.8),(0.,0.,0.))
        c=SensorMount((1.5,0.,2.),(0.,0.,0.))
        xyz=radar_to_camera((20.,0.,0.),r,c)
        self.assertAlmostEqual(21.03990182876587,xyz[0]);self.assertAlmostEqual(-1.2,xyz[2])
        self.assertGreater(project_camera(xyz,configs()[0].spec)[1],1)

    def test_mount_yaw_degrees(self):
        p=radar_to_camera((10.,0.,0.),SensorMount((0.,0.,0.),(0.,90.,0.)),ZERO)
        self.assertAlmostEqual(0,p[0]);self.assertAlmostEqual(10,p[1])

    def test_mount_pitch_and_roll_signs(self):
        p=radar_to_camera((10.,0.,0.),SensorMount((0.,0.,0.),(90.,0.,0.)),ZERO)
        self.assertAlmostEqual(10,p[2])
        p=radar_to_camera((0.,10.,0.),SensorMount((0.,0.,0.),(0.,0.,90.)),ZERO)
        self.assertAlmostEqual(-10,p[2])

    def test_common_rotation_cancels(self):
        m=SensorMount((3.,4.,5.),(12.,23.,34.))
        p=radar_to_camera((10.,2.,1.),m,m)
        for x,y in zip(p,(10.,2.,1.)):self.assertAlmostEqual(x,y)

    def test_camera_inverse_rotation(self):
        p=radar_to_camera((0.,10.,0.),ZERO,SensorMount((0.,0.,0.),(0.,90.,0.)))
        self.assertAlmostEqual(10,p[0]);self.assertAlmostEqual(0,p[1])

    def test_pinhole_uses_horizontal_fov_and_square_pixels(self):
        self.assertEqual((2.,1.),project_camera((10.,0.,0.),configs()[0].spec))
        u,v=project_camera((10.,5.,5.),configs()[0].spec)
        self.assertAlmostEqual(3,u);self.assertAlmostEqual(0,v)

    def test_behind_or_camera_plane_not_projected(self):
        for x in (-1.,0.):self.assertIsNone(project_camera((x,0.,0.),configs()[0].spec))


class AssociationTests(unittest.TestCase):
    def setUp(self):
        self.s=RadarCameraShadow('session-a',*configs())
        self.g=gate()

    def retain(self,p=None,shadow=None):
        p=p or packet();v=self.g.push(p,clock=CLOCK).radar_velocity
        (shadow or self.s).retain(p,v,clock=CLOCK)
        return v

    def finish(self,d=None):
        self.s.consume([d or detection()],final=True)
        return self.s.records()[0]

    def test_same_frame_unique_original_indices(self):
        self.retain();r=self.finish()
        self.assertEqual((100,100),(r['camera_frame'],r['radar_frame']))
        self.assertEqual('UNIQUE',r['points'][0]['status'])
        self.assertEqual((0,),r['points'][0]['candidate_indices'])

    def test_overlapping_boxes_ambiguous_without_winner(self):
        self.retain();r=self.finish(detection(boxes=((1.,.5,3.,1.5),(0.,0.,4.,2.))))
        self.assertEqual('AMBIGUOUS',r['points'][0]['status'])
        self.assertEqual((0,1),r['points'][0]['candidate_indices'])

    def test_threshold_only_association_input(self):
        d=detection(boxes=((0.,0.,4.,2.),)*3,confidences=(.05,.0999,.10))
        before=asdict(d.detection);self.retain();r=self.finish(d)
        self.assertEqual((2,),r['points'][0]['candidate_indices'])
        self.assertEqual(before,asdict(d.detection));self.assertEqual(3,len(d.detection.candidates))

    def test_bbox_edge_inclusive_no_expansion(self):
        self.retain();r=self.finish(detection(boxes=((2.,1.,3.,2.),)))
        self.assertEqual('UNIQUE',r['points'][0]['status'])
        self.s=RadarCameraShadow('session-a',*configs());self.g=gate();self.retain()
        r=self.finish(detection(boxes=((2.00001,1.,3.,2.),)))
        self.assertEqual('UNMATCHED',r['points'][0]['status'])

    def test_empty_radar_is_success_not_missing(self):
        self.retain(packet(points=()));r=self.finish()
        self.assertEqual('SUCCESS',r['status']);self.assertEqual([],r['points'])

    def test_no_candidate_is_unmatched(self):
        self.retain();r=self.finish(detection(boxes=()))
        self.assertEqual('UNMATCHED',r['points'][0]['status'])

    def test_newer_radar_never_substitutes_original_frame(self):
        self.retain(packet(101));r=self.finish()
        self.assertEqual('SAME_FRAME_RADAR_MISSING_OR_EVICTED',r['reason'])
        self.assertEqual([],r['points'])

    def test_timestamp_mismatch_rejected(self):
        self.retain(replace(packet(),stamp=replace(packet().stamp,timestamp_s=5.001)))
        self.assertEqual('MEASUREMENT_TIME_MISMATCH',self.finish()['reason'])

    def test_detector_latency_does_not_retimestamp(self):
        self.retain();self.retain(packet(101));r=self.finish()
        self.assertEqual(100,r['radar_frame']);self.assertEqual(5.,r['camera_timestamp_s'])
        self.assertEqual(12,r['detector_age_frames_at_publication'])

    def test_same_frame_timestamp_roundoff_only(self):
        self.retain(replace(packet(),stamp=replace(packet().stamp,timestamp_s=5.+1e-10)))
        self.assertEqual('SUCCESS',self.finish()['status'])

    def test_duplicate_does_not_replace_original(self):
        p=packet();v=self.retain(p)
        with self.assertRaisesRegex(ValueError,'DUPLICATE'):
            self.s.retain(p,v,clock=CLOCK)
        self.assertEqual(-2.,self.finish()['points'][0]['raw']['velocity_mps'])

    def test_result_waits_for_late_radar_then_consumed_once(self):
        d=detection();self.s.consume([d]);self.assertEqual((),self.s.records())
        self.retain();self.s.consume([d]);self.s.consume([d],final=True)
        self.assertEqual(1,len(self.s.records()))

    def test_bounded_history_eviction_is_explicit(self):
        self.s=RadarCameraShadow('session-a',*configs(),history_frames=2)
        for frame in (100,101,102):self.retain(packet(frame))
        self.s.consume([detection()])
        self.assertEqual('UNAVAILABLE',self.s.records()[0]['status'])
        self.assertEqual(2,self.s.summary()['retained_radar_frames'])
        self.assertEqual(1,self.s.summary()['evicted_radar_frames'])

    def test_history_accepts_in_window_out_of_order(self):
        self.retain(packet(101));self.retain(packet(100));r=self.finish()
        self.assertEqual('SUCCESS',r['status'])
        self.assertFalse(r['radar_velocity_validity']['startup_eligible'])

    def test_startup_velocity_eligibility_and_raw_preserved(self):
        p=packet(points=(RadarDetection(20.,0.,0.,3070.),))
        v=self.retain(p);self.retain(packet(101));r=self.finish()
        self.assertEqual(asdict(v),r['radar_velocity_validity'])
        self.assertFalse(r['radar_velocity_validity']['startup_eligible'])
        self.assertEqual(3070.,r['points'][0]['raw']['velocity_mps'])
        self.s.consume([detection(101)],final=True)
        self.assertTrue(self.s.records()[1]['radar_velocity_validity']['startup_eligible'])

    def test_session_and_config_identity_enforced(self):
        p=packet();v=self.g.push(p,clock=CLOCK).radar_velocity
        for wrong in (replace(v,generation=replace(v.generation,session_reference='other')),
                      replace(v,stamp=replace(v.stamp,frame=99))):
            with self.assertRaises(ValueError):self.s.retain(p,wrong,clock=CLOCK)
        with self.assertRaises(ValueError):self.s.retain(replace(p,sensor_id='other'),v,clock=CLOCK)

    def test_camera_and_candidate_provenance_enforced(self):
        self.retain();d=detection();d.detection=replace(d.detection,
            origin=replace(d.detection.origin,config_reference='wrong'))
        self.assertEqual('CAMERA_CONFIGURATION_MISMATCH',self.finish(d)['reason'])
        self.s=RadarCameraShadow('session-a',*configs());self.g=gate();self.retain()
        d=detection();d.detection=replace(d.detection,candidates=detection(101).detection.candidates)
        self.assertEqual('CANDIDATE_PROVENANCE_MISMATCH',self.finish(d)['reason'])

    def test_detector_failure_not_empty_success(self):
        self.retain();d=detection();d.detection=replace(d.detection,status='FAILURE',failure_reason='X')
        self.assertEqual('DETECTOR_FAILURE:X',self.finish(d)['reason'])

    def test_invalid_radar_retains_existing_validation(self):
        p=packet();v=self.g.push(p,clock=CLOCK).radar_velocity
        for point in (RadarDetection(-1,0,0,0),RadarDetection(20,float('nan'),0,0)):
            with self.assertRaises(ValueError):self.s.retain(replace(p,detections=(point,)),v,clock=CLOCK)

    def test_record_budget_never_silently_evicts(self):
        self.s=RadarCameraShadow('session-a',*configs(),record_capacity=1)
        self.retain();self.retain(packet(101));self.finish()
        with self.assertRaisesRegex(RuntimeError,'BUDGET'):self.s.consume([detection(101)],final=True)

    def test_outside_image_and_behind_camera(self):
        c,r=configs();c=replace(c,mounting=SensorMount((25.,0.,0.),(0.,0.,0.)))
        self.s=RadarCameraShadow('session-a',c,r);self.retain()
        self.assertEqual('BEHIND_CAMERA',self.finish()['points'][0]['status'])
        c=replace(c,mounting=SensorMount((0.,100.,0.),(0.,0.,0.)))
        self.s=RadarCameraShadow('session-a',c,r);self.g=gate();self.retain()
        self.assertEqual('OUTSIDE_IMAGE',self.finish()['points'][0]['status'])

    def test_json_records_allow_no_nan(self):
        self.retain();self.finish()
        parsed=json.loads(json.dumps(self.s.records(),allow_nan=False))
        self.assertEqual('UNIQUE',parsed[0]['points'][0]['status'])


class AdapterHandoffTests(unittest.TestCase):
    def test_live_consumer_and_final_drain_use_original_same_frame(self):
        from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
        with TemporaryDirectory() as tmp:
            root=Path(tmp);a=M3DetectorAdapter(root/'sensors',root/'front',association=True)
            a.on_front_configs(configs());a.bridge.publish_clock(CLOCK)
            completed=[];a.scheduler=NS(results=lambda:tuple(completed),events=lambda:())
            a.on_front_packet(NS(packet=packet()))
            completed.append(detection())
            a.on_front_packet(NS(packet=packet(101)))
            self.assertEqual(1,len(a.association.records()))
            completed.append(detection(101))  # Last inference ends after last packet.
            with patch('autonomy.adapters.m3_detector_adapter.evaluate_detection',return_value={}),patch.object(a,'_overlays'):
                a.gt_frames={100:{},101:{}};a.finalize_shadow()
            rows=[json.loads(s) for s in (root/'radar-camera-association.jsonl').read_text().splitlines()]
            self.assertEqual([100,101],[r['radar_frame'] for r in rows])
            summary=json.loads((root/'radar-camera-summary.json').read_text())
            self.assertEqual({'UNIQUE':2},summary['point_status'])
            self.assertEqual(2,summary['frames'])

    def test_default_off_keeps_existing_raw_pipeline(self):
        from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
        with TemporaryDirectory() as tmp:
            root=Path(tmp);a=M3DetectorAdapter(root/'sensors',root/'front')
            a.on_front_configs(configs());a.bridge.publish_clock(CLOCK)
            a.on_front_packet(NS(packet=packet()))
            self.assertIsNone(a.association);self.assertEqual(1,len(a.radar_validity))

    def test_changing_gt_evaluation_does_not_change_association(self):
        from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
        rows=[]
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            for index,fake_gt in enumerate(({100:{'bbox':None}},{100:{'bbox':[100,200,300,400],'lead_speed_mps':999}})):
                # Same generation/session; only GT evaluation changes.
                a=M3DetectorAdapter(root/'sensors',root/f'front-{index}',association=True)
                a.on_front_configs(configs());a.bridge.publish_clock(CLOCK);a.gt_frames=fake_gt
                a.scheduler=NS(results=lambda:(detection(),))
                a.on_front_packet(NS(packet=packet()))
                rows.append(a.association.records())
        self.assertEqual(rows[0],rows[1])

    def test_no_gt_input_or_import_in_association(self):
        import autonomy.m3_radar_camera as module
        text=Path(module.__file__).read_text()
        self.assertNotIn('gt_frames',text);self.assertNotIn('get_transform(',text)
        self.assertNotIn('import carla',text)
