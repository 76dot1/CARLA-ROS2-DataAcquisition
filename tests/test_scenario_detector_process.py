"""Transport subprocess tests with explicit synthetic detections, no model."""
from dataclasses import asdict, replace
import io
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from autonomy.adapters.scenario_detector_process import (
    METADATA, ScenarioDetectorProcess, image_request, read_request)
from autonomy.m3_vehicle_detection import CameraMeasurement, DetectorImage, DetectionBatch
from autonomy.types import Source, Stamp


ROOT = Path(__file__).resolve().parents[1]
FAKE_WORKER = r'''
import json,sys,time
from dataclasses import asdict
sys.path.insert(0,'src')
from autonomy.adapters.scenario_detector_process import METADATA,read_request
session,mode=sys.argv[1:]
def emit(x):print(json.dumps(x),flush=True)
emit(dict(kind='READY',session_id=session,metadata=asdict(METADATA)))
while True:
    request=read_request(sys.stdin.buffer,session)
    if request is None:break
    h,image=request
    if mode=='timeout':time.sleep(5)
    if mode=='exit':sys.exit(7)
    row=dict(kind='RESULT',session_id=session,request_id=h['request_id'],
        operation=h['operation'],origin=h['origin'],payload_sha256=h['payload_sha256'],
        metadata=asdict(METADATA),source='derived',status='SUCCESS',coverage_valid=True,
        detections=[dict(bbox_xyxy_px=[10.,20.,100.,110.],raw_label='car',confidence=.9,raw_class_id=3)])
    if mode=='session':row['session_id']='other'
    if mode=='frame':row['origin']['stamp']['frame']+=1
    if mode=='timestamp':row['origin']['stamp']['timestamp_s']-=.05
    if mode=='hash':row['payload_sha256']='wrong'
    emit(row)
'''


def sample(frame=10, timestamp=1., sensor='camera'):
    origin = CameraMeasurement(sensor, 'saved-camera-config',
        Stamp(Source.SENSOR, timestamp, frame, True),1280,720,90.,'BGRA8',None)
    return DetectorImage(origin,'RGB',1280*3,b'\x03\x02\x01'*(1280*720))


class ScenarioDetectorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.folder = Path(self.temp.name)
        self.workers = []

    def tearDown(self):
        for worker in self.workers:
            worker.close()
        self.temp.cleanup()

    def worker(self, mode='ok'):
        real = subprocess.Popen
        def start(command, **kwargs):
            session = command[command.index('--session-id')+1]
            return real([sys.executable,'-B','-u','-c',FAKE_WORKER,session,mode],**kwargs)
        with patch('autonomy.adapters.scenario_detector_process.subprocess.Popen',start):
            worker=ScenarioDetectorProcess(ROOT,'synthetic-session',self.folder/('worker-'+str(len(self.workers))),
                python_executable=sys.executable,startup_timeout_s=10,response_timeout_s=.5)
        self.workers.append(worker)
        return worker

    def test_primitive_wire_preserves_rgb_and_sensor_origin(self):
        image=sample()
        header=image_request(image,'test',1)
        decoded,pixels=read_request(io.BytesIO(json.dumps(header).encode()+b'\n'+image.pixels),'test')
        self.assertEqual(image,pixels)
        self.assertEqual(header,decoded)
        with self.assertRaises(ValueError):
            read_request(io.BytesIO(json.dumps(header).encode()+b'\n'+image.pixels),'other')

    def test_production_worker_serialization_has_expected_metadata_key(self):
        spec=importlib.util.spec_from_file_location('tested_worker',ROOT/'scripts/scenario_detector_worker.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        image=sample();header=image_request(image,'test',1)
        batch=DetectionBatch('SUCCESS',image.origin,METADATA,(),True)
        result=module.result_message('test',header,batch,{'actual_shape':[1,3,384,384]},.1)
        self.assertEqual(result['metadata'],asdict(METADATA))
        self.assertEqual(result['origin'],header['origin'])
        self.assertEqual(result['payload_sha256'],header['payload_sha256'])

    def test_real_transport_warmup_then_ordered_samples_and_cleanup(self):
        worker=self.worker()
        worker.warmup(sample(500,25.),iterations=10)
        a=worker.detect(sample())
        b=worker.detect(sample(12,1.1))
        self.assertEqual(a.origin,sample().origin)
        self.assertEqual(a.backend,METADATA)
        self.assertEqual(b.detections[0].bbox_xyxy_px,(10.,20.,100.,110.))
        result=worker.close()
        self.assertEqual(result['exit_code'],0)
        self.assertFalse(result['forced_kill'])
        self.assertFalse(result['alive'])

    def test_stale_or_changed_sensor_is_latched(self):
        for image in (sample(),sample(11,.99),sample(11,1.05,'other')):
            with self.subTest(image=image.origin):
                worker=self.worker()
                worker.detect(sample())
                with self.assertRaisesRegex(ValueError,'STALE_OR_DIFFERENT'):
                    worker.detect(image)
                with self.assertRaisesRegex(RuntimeError,'LATCHED'):
                    worker.detect(sample(12,1.1))
                self.assertFalse(worker.cleanup['alive'])

    def test_mixed_session_frame_time_and_payload_are_rejected(self):
        for mode in ('session','frame','timestamp','hash'):
            with self.subTest(mode=mode):
                worker=self.worker(mode)
                with self.assertRaisesRegex(ValueError,'PROVENANCE'):
                    worker.detect(sample())
                self.assertFalse(worker.cleanup['alive'])

    def test_timeout_and_crashed_worker_never_return_empty_success(self):
        for mode,expected in [('timeout',TimeoutError),('exit',EOFError)]:
            with self.subTest(mode=mode):
                worker=self.worker(mode)
                with self.assertRaises(expected):
                    worker.detect(sample())
                self.assertTrue(worker.closed)
                self.assertFalse(worker.cleanup['alive'])
                with self.assertRaises(RuntimeError):
                    worker.detect(sample(12,1.1))

    def test_input_gt_wrong_colour_and_partial_payload_blocked(self):
        with self.assertRaises(ValueError):
            replace(sample().origin,stamp=Stamp(Source.GROUND_TRUTH,1.,10,True))
        with self.assertRaises(ValueError):
            image_request(replace(sample(),channel_order='BGR'),'x',1)
        header=image_request(sample(),'x',1)
        with self.assertRaises(EOFError):
            read_request(io.BytesIO(json.dumps(header).encode()+b'\n'+b'few'),'x')


if __name__=='__main__':
    unittest.main()
