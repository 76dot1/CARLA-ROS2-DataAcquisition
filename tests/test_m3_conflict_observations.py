"""Actual sensor datatypes, synthetic values; no model/CARLA/ROS execution."""
from dataclasses import replace
import math
import unittest

from autonomy.adapters.conflict_observations import ConflictObservationAdapter
from autonomy.m3_raw import *
from autonomy.m3_vehicle_detection import *
from autonomy.sensor_contract import *
from autonomy.types import *
from test_m3_conflict_core import ZONE, ROUTE, CFG, core, world

CAM=FrontSensorConfig('cam-config','camera','sensor.camera.rgb','ego',SensorMount((0.,0.,0.),(0.,0.,0.)),0.,RgbSpec(100,100,90.))
RAD=FrontSensorConfig('rad-config','radar','sensor.other.radar','ego',SensorMount((0.,0.,0.),(0.,0.,0.)),0.,RadarSpec(30.,10.,60.,1500))
META=DetectorMetadata('synthetic','contract-fixture','cpu')


def inputs(frame=100, label='person', depth=11., confidence=.9):
    w=world(frame);s=w.stamp;prev=replace(s,frame=frame-1,timestamp_s=(frame-1)*.05)
    origin=CameraMeasurement('camera','cam-config',s,100,100,90.,'BGRA8',None)
    detection=VehicleShadowResult('SUCCESS',None,origin,META,'existing-raw',(),
        (RawDetection((40.,40.,60.,60.),label,confidence,1),),DetectionDiagnostics(1))
    radar=FrontRadarPacket('radar','rad-config',s,50.,(RadarDetection(depth,0.,0.,-8.),))
    w=replace(w,ego=replace(w.ego,stamp=replace(s,source=Source.DERIVED)))
    estimate=EgoEstimate('READY',w.ego,tuple(MeasurementOrigin(n,t) for t in (prev,s) for n in ('gnss','imu')))
    return w,detection,radar,estimate,SimulationClock(s.timestamp_s,s.frame)


def adapter(**kwargs):
    return ConflictObservationAdapter(CAM,RAD,zones={'crossing':ZONE,'pedestrian':ZONE},
        geometry_evidence='SYNTHETIC_PLANAR_UNDISTORTED_GEOMETRY',**kwargs)


def observe(a, values):
    _,d,r,e,c=values;result=a.collect(d,r,e,c)
    return result,a.last_evidence


class ConflictProducerTests(unittest.TestCase):
    def test_person_raw_before_vehicle_filter_and_zone_risk(self):
        a=adapter();_,e=observe(a,inputs())
        self.assertEqual(e['pedestrian'].status,'RISK')
        obj=e['pedestrian'].objects[0]
        self.assertEqual(obj['world_surface_points_m'],((11.,0.,0.),))
        self.assertEqual(obj['raw_radial_velocity_mps'],(-8.,))
        for field in ('tracking_id','cartesian_velocity_mps','object_extent_m','position_uncertainty_m'):
            self.assertIsNone(obj[field])
        self.assertEqual(len(e['pedestrian'].origins),6)
    def test_vehicle_is_separate_from_pedestrian(self):
        _,e=observe(adapter(),inputs(label='car'))
        self.assertEqual(e['crossing'].status,'RISK');self.assertEqual(e['pedestrian'].status,'UNKNOWN')
    def test_suitcase_and_low_confidence_not_forced_object(self):
        for values in (inputs(label='suitcase'),inputs(confidence=.071740)):
            _,e=observe(adapter(),values)
            self.assertEqual(e['pedestrian'].objects,());self.assertEqual(e['crossing'].objects,())
    def test_zero_detections_and_zero_returns_never_clear(self):
        w,d,r,e,c=inputs();a=adapter()
        a.collect(replace(d,raw_detections=()),replace(r,detections=()),e,c)
        for evidence in a.last_evidence.values():
            self.assertEqual(evidence.status,'UNKNOWN');self.assertIsNone(evidence.free_space_source)
            self.assertFalse(evidence.observation.coverage_complete)
    def test_bbox_overlap_with_other_class_is_ambiguous(self):
        w,d,r,e,c=inputs();a=adapter()
        a.collect(replace(d,raw_detections=d.raw_detections+(replace(d.raw_detections[0],raw_label='suitcase'),)),r,e,c)
        obj=a.last_evidence['pedestrian'].objects[0]
        self.assertEqual(obj['radar_indices'],());self.assertEqual(obj['ambiguous_support_count'],1)
    def test_right_to_left_and_sensor_pose_transform(self):
        w,d,r,e,c=inputs();p=RadarDetection(math.sqrt(122.),math.atan2(1,11),0.,0.)
        ego=replace(e.ego,position=Point(20.,30.),yaw_rad=math.pi/2);e=replace(e,ego=ego)
        a=adapter();a.collect(d,replace(r,detections=(p,)),e,c)
        x,y,z=a.last_evidence['pedestrian'].objects[0]['world_surface_points_m'][0]
        self.assertAlmostEqual(x,21.);self.assertAlmostEqual(y,41.)
    def test_missing_input_invalid_not_empty(self):
        w,d,r,e,c=inputs();a=adapter();a.collect(None,r,e,c)
        self.assertEqual(a.last_evidence['pedestrian'].status,'INVALID')
        self.assertFalse(a.last_evidence['pedestrian'].observation.stamp.valid)
    def test_gt_and_sensor_identity_mismatch_invalid(self):
        for change in ({'stamp':Stamp(Source.GROUND_TRUTH,5.,100,True)},{'sensor_id':'foreign'}):
            w,d,r,e,c=inputs();a=adapter();a.collect(d,replace(r,**change),e,c)
            self.assertEqual(a.last_evidence['pedestrian'].status,'INVALID')
    def test_old_frame_not_reused_and_stale_distinguished(self):
        w,d,r,e,c=inputs()
        for clock,status in ((SimulationClock(5.05,101),'INVALID'),(SimulationClock(5.5,110),'STALE')):
            a=adapter();a.collect(d,r,e,clock);self.assertEqual(a.last_evidence['pedestrian'].status,status)
    def test_duplicate_and_gap(self):
        for values,status in ((inputs(),'INVALID'),(inputs(105),'STALE')):
            a=adapter();observe(a,inputs());_,e=observe(a,values);self.assertEqual(e['pedestrian'].status,status)
    def test_measurement_identity_not_track_or_exit_proof(self):
        a=adapter();_,first=observe(a,inputs());_,second=observe(a,inputs(101,depth=14.))
        self.assertNotEqual(first['pedestrian'].objects[0]['measurement_id'],second['pedestrian'].objects[0]['measurement_id'])
        self.assertEqual(second['pedestrian'].status,'UNKNOWN');self.assertEqual(second['pedestrian'].exit_status,'NOT_PROVEN')
    def test_four_origins_required(self):
        w,d,r,e,c=inputs();a=adapter();a.collect(d,r,replace(e,origins=e.origins[:2]),c)
        self.assertEqual(a.last_evidence['pedestrian'].status,'INVALID')
    def test_sensor_identity_cannot_switch_between_frames(self):
        a=adapter();observe(a,inputs());w,d,r,e,c=inputs(101)
        e=replace(e,origins=tuple(replace(o,sensor_id='new-'+o.sensor_id) for o in e.origins))
        a.collect(d,r,e,c)
        self.assertEqual(a.last_evidence['pedestrian'].reason,'EGO_SENSOR_IDENTITY_CHANGED')
    def test_malformed_and_nonfinite_rejected(self):
        w,d,r,e,c=inputs()
        for point in (RadarDetection(float('nan'),0.,0.,0.),RadarDetection(11.,0.,0.,float('inf'))):
            a=adapter();a.collect(d,replace(r,detections=(point,)),e,c)
            self.assertEqual(a.last_evidence['pedestrian'].status,'INVALID')
    def test_opt_in_core_stops_until_missing_clearance_supplied(self):
        a=adapter();co=core()
        for f in range(100,105):
            w,d,r,e,c=inputs(f,depth=11. if f==100 else 20.)
            (target,command,decisions),evidence=a.step(co,w,detection=d,radar=r,estimate=e,clock=c,
                curve_cap_mps=5.,remaining_m=30.)
            self.assertEqual(command.throttle,0.);self.assertEqual(command.brake,1.)
            self.assertEqual(decisions['pedestrian'].state,'UNKNOWN')
            self.assertEqual(decisions['pedestrian'].reason,'pedestrian_coverage_unknown')
    def test_default_inactive_and_actual_not_ready(self):
        a=ConflictObservationAdapter();self.assertEqual(a.collect(),{'crossing':None,'pedestrian':None})
        with self.assertRaises(RuntimeError):adapter().require_actual_ready()
    def test_wrong_world_binding_cannot_reach_controller(self):
        a=adapter();w,d,r,e,c=inputs();co=core()
        with self.assertRaises(ValueError):a.step(co,replace(w,ego=replace(w.ego,speed_mps=1.)),detection=d,radar=r,estimate=e,clock=c)
    def test_derived_ego_needs_four_sensor_origins_in_core(self):
        w,d,r,e,c=inputs();a=adapter();obs=a.collect(d,r,e,c)
        _,cmd,decision=core().step(w,curve_cap_mps=5.,remaining_m=30.,**obs)
        self.assertEqual(decision['pedestrian'].state,'FAULT');self.assertEqual(cmd.throttle,0.)
    def test_front_pipeline_opt_in_retains_original_evidence_on_stride_skip(self):
        from autonomy.adapters.scenario_sensors import FrontPipeline
        p=object.__new__(FrontPipeline);p.conflict_observer=None
        w,d,r,e,c=inputs();self.assertEqual(p._conflict_detail(d,r,e,c),{})
        p.conflict_observer=adapter()
        self.assertEqual(p._conflict_detail(d,r,e,c)['conflict_observations']['pedestrian']['status'],'RISK')
        w,d,r,e,c=inputs(101)
        reused=p._conflict_detail(None,r,e,c)
        self.assertEqual(reused['conflict_observations']['pedestrian']['status'],'RISK')
        self.assertEqual(reused['conflict_observations']['pedestrian']['observation']['stamp']['frame'],100)
        self.assertTrue(reused['conflict_reused'])


if __name__=='__main__':unittest.main()
