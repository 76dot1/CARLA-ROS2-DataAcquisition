"""No rfdetr, torch, torchvision, numpy, weights or CARLA installation needed."""
from dataclasses import replace
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest

from autonomy.m3_rfdetr import RFDetrVehicleBackend
from autonomy.m3_vehicle_detection import (CandidatePolicy, DetectorImage, DetectorMetadata,
    detect_candidates, detector_image, image_view)
from autonomy.sensor_contract import SimulationClock
from test_m3_shadow_collector import configs, rgb

META=DetectorMetadata('rfdetr','nano-test','cuda','unit','no-weights')
NAMES={1:'person',2:'bicycle',3:'car',4:'motorcycle',6:'bus',8:'truck'}
POLICY=CandidatePolicy('collection-only',tuple((n,'VEHICLE') for n in ('car','truck','bus','motorcycle')),
                       .05,'RGB',32,300)
CLOCK=SimulationClock(50.,1000)

def output(boxes=None,scores=None,ids=None):
    return SimpleNamespace(xyxy=[[0.,0.,3.,2.]] if boxes is None else boxes,
        confidence=[.7] if scores is None else scores,class_id=[3] if ids is None else ids)

class Array:
    def __init__(self,values):self.values=values
    def tolist(self):return self.values

class RFDetrAdapterTests(unittest.TestCase):
    def observe(self,out=None,predictor=None,policy=POLICY):
        backend=RFDetrVehicleBackend(predictor or (lambda image: out if out is not None else output()),META,NAMES)
        return detect_candidates(rgb(),configs()[0],backend,policy,clock=CLOCK)

    def test_origin_frame_time_and_metadata_preserved(self):
        r=self.observe();self.assertEqual('SUCCESS',r.status)
        self.assertEqual(rgb().stamp,r.candidates[0].origin.stamp)
        self.assertEqual(META,r.candidates[0].backend)
        self.assertEqual((0.,0.,3.,2.),r.candidates[0].bbox_xyxy_px)

    def test_original_1280_coordinates_not_rescaled(self):
        small=detector_image(image_view(rgb(),configs()[0],CLOCK,max_image_bytes=32),'RGB')
        origin=replace(small.origin,width=1280,height=720)
        image=DetectorImage(origin,'RGB',3840,bytes(1280*720*3))
        b=RFDetrVehicleBackend(lambda _:output([[640.,120.,1279.,719.]]),META,NAMES)
        batch=b.detect(image)
        self.assertEqual((640.,120.,1279.,719.),batch.detections[0].bbox_xyxy_px)
        self.assertIs(origin,batch.origin)

    def test_predictor_receives_rgb_bytes(self):
        seen=[]
        r=self.observe(predictor=lambda im:(seen.append(im),output())[1])
        self.assertEqual('SUCCESS',r.status)
        self.assertEqual(bytes((2,1,0)),seen[0].pixels[:3])
        self.assertEqual('RGB',seen[0].channel_order)

    def test_empty_success_is_not_failure(self):
        r=self.observe(output([],[],[]));self.assertEqual('SUCCESS',r.status)
        self.assertEqual((),r.candidates);self.assertEqual(0,r.diagnostics.raw_detection_count)

    def test_four_vehicle_classes_in_order(self):
        r=self.observe(output([[0.,0.,3.,2.]]*4,[.7]*4,[3,8,6,4]))
        self.assertEqual(['car','truck','bus','motorcycle'],[c.raw_label for c in r.candidates])
        self.assertEqual([3,8,6,4],[c.raw_class_id for c in r.candidates])

    def test_person_and_bicycle_remain_raw_only(self):
        r=self.observe(output([[0.,0.,3.,2.]]*2,[.7]*2,[1,2]))
        self.assertEqual('SUCCESS',r.status);self.assertEqual((),r.candidates)
        self.assertEqual(2,r.diagnostics.rejected_by_class);self.assertEqual(2,len(r.raw_detections))

    def test_collection_threshold_not_production_default(self):
        r=self.observe(output(scores=[.04]));self.assertEqual('SUCCESS',r.status)
        self.assertEqual(1,r.diagnostics.rejected_by_confidence)

    def test_numpy_like_arrays_converted_without_numpy(self):
        o=output();o.xyxy=Array(o.xyxy);o.confidence=Array(o.confidence);o.class_id=Array(o.class_id)
        self.assertEqual('SUCCESS',self.observe(o).status)

    def test_mismatched_lengths_fail(self):
        for out in (output(scores=[]),output(ids=[]),output(boxes=[])):
            with self.subTest(out=out):self.assertEqual('FAILURE',self.observe(out).status)

    def test_unknown_and_noninteger_ids_fail(self):
        for v in (99,True,3.,'3'):
            with self.subTest(v=v):self.assertEqual('FAILURE',self.observe(output(ids=[v])).status)

    def test_nonfinite_bbox_fails(self):
        for v in (float('nan'),float('inf'),float('-inf')):
            with self.subTest(v=v):self.assertEqual('MALFORMED_DETECTOR_OUTPUT',
                self.observe(output([[0.,0.,v,2.]])).failure_reason)

    def test_out_of_bounds_not_clipped(self):
        for box in ([-.01,0.,3.,2.],[0.,0.,4.01,2.],[0.,0.,3.,2.01]):
            with self.subTest(box=box):self.assertEqual('FAILURE',self.observe(output([box])).status)

    def test_zero_reversed_or_wrong_length_bbox_fails(self):
        for box in ([0.,0.,0.,1.],[3.,0.,1.,2.],[0.,0.,1.]):
            with self.subTest(box=box):self.assertEqual('FAILURE',self.observe(output([box])).status)

    def test_invalid_confidence_fails(self):
        for v in (float('nan'),float('inf'),1.01,-.1,True,'0.7'):
            with self.subTest(v=v):self.assertEqual('FAILURE',self.observe(output(scores=[v])).status)

    def test_malformed_row_withholds_entire_batch(self):
        r=self.observe(output([[0.,0.,3.,2.],[-1.,0.,3.,2.]],[.9,.8],[3,8]))
        self.assertEqual('FAILURE',r.status);self.assertEqual((),r.candidates)

    def test_bgr_rejected_before_predict(self):
        image=detector_image(image_view(rgb(),configs()[0],CLOCK,max_image_bytes=32),'BGR')
        seen=[];b=RFDetrVehicleBackend(lambda im:seen.append(im),META,NAMES)
        with self.assertRaises(ValueError):b.detect(image)
        self.assertEqual([],seen)

    def test_exception_preserved_as_failure_not_absence(self):
        def bad(im):raise RuntimeError('backend unavailable')
        r=self.observe(predictor=bad)
        self.assertEqual('BACKEND_EXCEPTION:RuntimeError',r.failure_reason)

    def test_timeout_is_distinct(self):
        def bad(im):raise TimeoutError()
        self.assertEqual('BACKEND_TIMEOUT',self.observe(predictor=bad).failure_reason)

    def test_missing_arrays_fail(self):
        self.assertEqual('FAILURE',self.observe(SimpleNamespace()).status)

    def test_mapping_copied(self):
        names=dict(NAMES);b=RFDetrVehicleBackend(lambda _:output(),META,names);names[3]='person'
        image=detector_image(image_view(rgb(),configs()[0],CLOCK,max_image_bytes=32),'RGB')
        self.assertEqual('car',b.detect(image).detections[0].raw_label)

    def test_invalid_configuration_rejected(self):
        for names in ({},{True:'car'},{3:''},{3.:'car'},{3:None}):
            with self.subTest(names=names),self.assertRaises(ValueError):
                RFDetrVehicleBackend(lambda _:output(),META,names)

    def test_dependency_boundary_no_ml_imports(self):
        import autonomy.m3_rfdetr as module
        tree=ast.parse(Path(module.__file__).read_text())
        imports=[n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom)]
        imports += [a.name for n in ast.walk(tree) if isinstance(n,ast.Import) for a in n.names]
        self.assertEqual({'typing','m3_vehicle_detection'},set(imports))

if __name__=='__main__':unittest.main()
