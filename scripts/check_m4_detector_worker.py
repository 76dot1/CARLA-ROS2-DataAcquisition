"""Actual isolated model inference of TWO stored actual images; no CARLA import.

Input is a prior actual raw evidence folder, never overlays or synthetic pixels.
No past vehicle trajectory is recomputed or asserted improved by this test.
"""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.scenario_detector_process import ScenarioDetectorProcess
from autonomy.m3_vehicle_detection import CameraMeasurement,BgraImage,detector_image
from autonomy.types import Source,Stamp


def stored_image(front,entry):
    raw=front/'images'/entry['file']
    data=raw.read_bytes()
    if hashlib.sha256(data).hexdigest()!=entry['sha256'] or len(data)!=entry['bytes']:
        raise ValueError('STORED_RAW_CHANGED')
    configs=json.loads((front/'config.json').read_text())['sensors']
    camera=next(c['config'] for c in configs if c['kind']=='rgb')
    origin=CameraMeasurement(camera['sensor_id'],camera['reference'],
        Stamp(Source.SENSOR,entry['timestamp_s'],entry['frame'],True),
        entry['width'],entry['height'],camera['spec']['horizontal_fov_deg'],'BGRA8',str(raw))
    return detector_image(BgraImage(origin,entry['width']*4,data),'RGB')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--front',type=Path,default=ROOT/'results/m3/m3d2-20260927-stopped-lead-04/front')
    parser.add_argument('--worker-python',default='/home/taeho/.venvs/m3-perception-rfdetr/bin/python')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    inventory=list(map(json.loads,(args.front/'images/inventory.jsonl').read_text().splitlines()))
    samples=inventory[:2]
    if len(samples)!=2:raise ValueError('NEED_TWO_STORED_ACTUAL_RGB')
    images=[stored_image(args.front,e) for e in samples]
    result={'scope':'ACTUAL_MODEL_STORED_INPUT_ONLY_NOT_CARLA',
            'samples':samples,'CARLA_Client_RPC_calls':0,'status':'FAIL'}
    backend=None
    try:
        backend=ScenarioDetectorProcess(ROOT,'m4-stored-worker-check',args.output/'process',
            python_executable=args.worker_python)
        backend.warmup(images[0],iterations=10,timeout_s=60)
        rows=[]
        for image in images:
            batch=backend.detect(image)
            assert batch.origin==image.origin
            assert batch.status=='SUCCESS'
            rows.append(asdict(batch))
        result.update(status='PASS',batches=rows,environment=backend.ready['environment'],
            caller_python=sys.executable,caller_numpy_version=__import__('numpy').__version__)
    finally:
        if backend is not None:result['cleanup']=backend.close()
        (args.output/'actual-worker-result.json').write_text(json.dumps(result,indent=2,allow_nan=False))
    if result['cleanup']['alive'] or result['cleanup']['exit_code']!=0:
        raise RuntimeError('WORKER_CLEANUP_FAILED')
    print(json.dumps({'status':result['status'],'samples':len(samples),
        'detections':[len(b['detections']) for b in result['batches']],
        'cleanup':result['cleanup']}))


if __name__=='__main__':main()
