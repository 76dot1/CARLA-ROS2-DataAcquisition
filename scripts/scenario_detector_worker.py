"""M4 single model worker; launch only through ScenarioDetectorProcess.

Reuses the pinned M3 Nano384 FP32 preprocessing/output adapter. No CARLA API,
model download, retraining, threshold change, image resize or GT input.
"""
import argparse
from contextlib import redirect_stdout
from dataclasses import asdict
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from autonomy.adapters.scenario_detector_process import METADATA, WEIGHT_SHA256, read_request
from autonomy.m3_detector_input import DetectorInput
from autonomy.m3_rfdetr import RFDetrVehicleBackend
from autonomy.adapters.scenario_lifecycle import LifecycleJournal


def result_message(session_id, header, result, input_record, elapsed_s):
    return {'kind': 'RESULT', 'session_id': session_id,
            'request_id': header['request_id'], 'operation': header['operation'],
            'payload_sha256': header['payload_sha256'], **asdict(result),
            'metadata': asdict(result.backend), 'worker_elapsed_s': elapsed_s,
            'input_transform': dict(input_record),
            'warmup_iterations': header['iterations'] if header['operation'] == 'warmup' else 0}


def load_backend(weights, trace=lambda *a, **k: None):
    trace('MODEL_IMPORTS', 'STARTED')
    import numpy as np
    import torch
    from rfdetr import RFDETRNano
    from rfdetr.assets.coco_classes import COCO_CLASSES
    trace('MODEL_IMPORTS', 'RETURNED')
    path = Path(weights)
    if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != WEIGHT_SHA256:
        raise RuntimeError('PINNED_WEIGHT_MISMATCH')
    if version('rfdetr') != '1.10.1' or not torch.cuda.is_available():
        raise RuntimeError('PINNED_RFDETR_OR_CUDA_UNAVAILABLE')
    trace('MODEL_LOAD', 'STARTED')
    model = RFDETRNano(pretrain_weights=str(path), device='cuda', resolution=384)
    model.model.model.to('cuda').eval()
    torch.cuda.synchronize()
    processor = DetectorInput(model, torch, 384)
    trace('MODEL_LOAD', 'RETURNED', completed_inferences=0)

    def predict(image):
        trace('RGB_ARRAY', 'STARTED', frame=image.origin.stamp.frame)
        array = np.frombuffer(image.pixels, dtype=np.uint8).reshape(720, 1280, 3).copy()
        trace('RGB_ARRAY', 'RETURNED')
        trace('MODEL_PREDICT', 'STARTED')
        with torch.inference_mode():
            output = processor.predict(array)
        trace('MODEL_PREDICT', 'RETURNED')
        trace('CUDA_SYNCHRONIZE', 'STARTED')
        torch.cuda.synchronize()
        trace('CUDA_SYNCHRONIZE', 'RETURNED')
        return output

    return RFDetrVehicleBackend(predict, METADATA, COCO_CLASSES), processor, {
        'numpy': np.__version__, 'torch': torch.__version__, 'rfdetr': version('rfdetr'),
        'python': sys.version, 'cuda_device': torch.cuda.get_device_name(0)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--session-id', required=True)
    parser.add_argument('--weights', required=True)
    parser.add_argument('--diagnostics-path')
    args = parser.parse_args()
    output = sys.stdout
    path = Path(args.diagnostics_path) if args.diagnostics_path else None
    journal = LifecycleJournal(path.parent, path.name, durable=False) if path else None
    context = {'session_id': args.session_id, 'request_id': None}

    def trace(stage, state, **data):
        if journal:journal.record(stage, state, **dict(context, **data))

    def emit(row):
        trace('RESPONSE_SERIALIZE', 'STARTED', kind=row['kind'])
        line = json.dumps(row, allow_nan=False) + '\n'
        trace('RESPONSE_SERIALIZE', 'RETURNED', kind=row['kind'])
        trace('RESPONSE_WRITE', 'STARTED', kind=row['kind'])
        output.write(line)
        output.flush()
        trace('RESPONSE_WRITE', 'RETURNED', kind=row['kind'])

    try:
        trace('WORKER_MAIN', 'STARTED')
        with redirect_stdout(sys.stderr):
            backend, processor, environment = load_backend(args.weights, trace)
        emit({'kind': 'READY', 'session_id': args.session_id,
              'metadata': asdict(backend.metadata), 'environment': environment,
              'readiness':'MODEL_LOADED_FIRST_INFERENCE_NOT_RUN',
              'completed_inferences':0,'live_sensor_readiness':'NOT_VERIFIED'})
        request_id = 0
        last_origin = None
        while True:
            context['request_id'] = None
            trace('REQUEST_READ', 'STARTED')
            decoded = read_request(sys.stdin.buffer, args.session_id, trace)
            if decoded is None:
                trace('WORKER_EOF', 'RETURNED', reason='PARENT_STDIN_CLOSED')
                return 0
            header, image = decoded
            context.update(request_id=header['request_id'], operation=header['operation'])
            trace('REQUEST_READ', 'RETURNED', origin=header['origin'])
            if header['request_id'] != request_id + 1:
                raise ValueError('WORKER_REQUEST_SEQUENCE')
            request_id = header['request_id']
            if header['operation'] == 'warmup' and last_origin is not None:
                raise ValueError('WORKER_WARMUP_AFTER_LIVE')
            if header['operation'] == 'detect' and last_origin is not None:
                if (image.origin.sensor_id != last_origin.sensor_id
                        or image.origin.config_reference != last_origin.config_reference
                        or image.origin.stamp.frame <= last_origin.stamp.frame
                        or image.origin.stamp.timestamp_s <= last_origin.stamp.timestamp_s):
                    raise ValueError('WORKER_STALE_OR_SENSOR_CHANGED')
            started = time.monotonic()
            with redirect_stdout(sys.stderr):
                for _ in range(header['iterations']):
                    trace('INFERENCE', 'STARTED', iteration=_+1, frame=image.origin.stamp.frame)
                    result = backend.detect(image)
                    trace('INFERENCE', 'RETURNED', iteration=_+1, status=result.status)
            if header['operation'] == 'detect':
                last_origin = image.origin
            emit(result_message(args.session_id, header, result,
                                processor.record, time.monotonic() - started))
    except BaseException as exc:
        trace('WORKER', 'FAILED', error=type(exc).__name__+':'+str(exc))
        emit({'kind': 'ERROR', 'session_id': args.session_id,
              'error': type(exc).__name__ + ':' + str(exc)})
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
