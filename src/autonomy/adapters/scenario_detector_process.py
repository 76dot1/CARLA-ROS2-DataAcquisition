"""One isolated M3 detector process. No CARLA, ML imports, pickle or GT inputs.

The caller validates simulation freshness before detect() (detect_candidates).
Here exact request provenance, ordered measurements and monotonic response time
are enforced. An error permanently latches the process closed; no stale replay.
"""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import queue
import subprocess
import threading
import time

from ..m3_vehicle_detection import (CameraMeasurement, DetectorImage,
    DetectorMetadata, DetectionBatch, RawDetection, _detection_error)
from ..types import Source, Stamp
from .scenario_lifecycle import LifecycleJournal


WEIGHT_SHA256 = 'd8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d'
METADATA = DetectorMetadata('rfdetr', 'RFDETRNano-384-fp32-eager',
                            'cuda:0', '1.10.1', WEIGHT_SHA256)
RGB_BYTES = 1280 * 720 * 3
MAX_HEADER = 16384
MAX_RESPONSE = 1024 * 1024


def origin_from_dict(value):
    value = dict(value)
    stamp = dict(value.pop('stamp'))
    stamp['source'] = Source(stamp['source'])
    return CameraMeasurement(stamp=Stamp(**stamp), **value)


def image_request(image, session_id, request_id, operation='detect', iterations=1):
    if (type(image) is not DetectorImage or image.channel_order != 'RGB'
            or (image.origin.width, image.origin.height) != (1280, 720)
            or len(image.pixels) != RGB_BYTES):
        raise ValueError('WORKER_REQUIRES_UNCHANGED_1280_720_RGB')
    return {'protocol': 1, 'operation': operation, 'session_id': session_id,
            'request_id': request_id, 'origin': asdict(image.origin),
            'channel_order': 'RGB', 'payload_bytes': RGB_BYTES,
            'payload_sha256': hashlib.sha256(image.pixels).hexdigest(),
            'iterations': iterations}


def read_request(stream, session_id, trace=None):
    """Bounded primitive-only input decoder used by the isolated worker."""
    line = stream.readline(MAX_HEADER + 1)
    if not line:
        return None
    if len(line) > MAX_HEADER or not line.endswith(b'\n'):
        raise ValueError('WORKER_HEADER_SIZE')
    header = json.loads(line)
    if (header.get('protocol') != 1 or header.get('session_id') != session_id
            or type(header.get('request_id')) is not int or header['request_id'] < 1
            or header.get('operation') not in ('detect', 'warmup')
            or header.get('payload_bytes') != RGB_BYTES
            or header.get('channel_order') != 'RGB'
            or type(header.get('iterations')) is not int
            or not 1 <= header['iterations'] <= 10
            or (header['operation'] == 'detect' and header['iterations'] != 1)):
        raise ValueError('WORKER_REQUEST_CONTRACT')
    if trace:trace('REQUEST_HEADER', 'RECEIVED', request_id=header['request_id'],
                   operation=header['operation'], origin=header['origin'])
    origin = origin_from_dict(header['origin'])
    if (origin.width, origin.height) != (1280, 720):
        raise ValueError('WORKER_INPUT_GEOMETRY')
    chunks = []
    remaining = RGB_BYTES
    while remaining:
        part = stream.read(remaining)
        if not part:
            raise EOFError('WORKER_TRUNCATED_RGB')
        chunks.append(part)
        remaining -= len(part)
    pixels = b''.join(chunks)
    if hashlib.sha256(pixels).hexdigest() != header['payload_sha256']:
        raise ValueError('WORKER_RGB_HASH_MISMATCH')
    if trace:trace('REQUEST_PAYLOAD', 'VALIDATED', request_id=header['request_id'],
                   payload_bytes=len(pixels), payload_sha256=header['payload_sha256'])
    return header, DetectorImage(origin, 'RGB', origin.width * 3, pixels)


class ScenarioDetectorProcess:
    metadata = METADATA

    def __init__(self, project_root, session_id, output_dir, *,
                 python_executable='/home/WSL_USER/.venvs/m3-perception-rfdetr/bin/python',
                 weights='/home/WSL_USER/.cache/m3-perception-rfdetr/rf-detr-nano.pth',
                 startup_timeout_s=90., response_timeout_s=2.):
        if (not isinstance(session_id, str) or not session_id.strip()
                or not 0 < startup_timeout_s <= 180 or not 0 < response_timeout_s <= 10):
            raise ValueError('INVALID_WORKER_SETUP')
        self.session_id = session_id
        self.response_timeout_s = response_timeout_s
        self.folder = Path(output_dir)
        self.folder.mkdir(parents=True, exist_ok=False)
        # Sidecars do not enter the response queue. Flush without per-stage
        # fsync on the live path; timing includes this instrumentation overhead.
        self.journal = LifecycleJournal(self.folder, 'parent-stages.jsonl', durable=False)
        self.diagnostic_errors = []
        self.closed = False
        self.failure = None
        self.request_id = 0
        self.last_origin = None
        self.ready = None
        self.process = None
        self.responses = queue.Queue(maxsize=2)
        self.lock = threading.Lock()
        self._stderr = (self.folder / 'worker-stderr.log').open('xb')
        self._events = (self.folder / 'requests.jsonl').open('x', encoding='utf8')
        root = Path(project_root).resolve()
        command = [str(python_executable), '-B', '-u',
                   str(root / 'scripts/scenario_detector_worker.py'),
                   '--session-id', session_id, '--weights', str(weights),
                   '--diagnostics-path', str(self.folder / 'worker-stages.jsonl')]
        (self.folder / 'invocation.json').write_text(json.dumps({
            'command': command, 'cwd': str(root), 'session_id': session_id,
            'startup_timeout_s': startup_timeout_s,
            'response_timeout_s': response_timeout_s}, indent=2), encoding='utf8')
        try:
            self._trace('WORKER_SPAWN', 'STARTED', session_id=session_id)
            self.process = subprocess.Popen(command, cwd=root, stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=self._stderr, bufsize=0)
            self._trace('WORKER_SPAWN', 'RETURNED', worker_pid=self.process.pid)
            self._reader = threading.Thread(target=self._read_responses, daemon=True)
            self._reader.start()
            self.ready = self._receive(time.monotonic() + startup_timeout_s)
            if (self.ready.get('kind') != 'READY'
                    or self.ready.get('session_id') != session_id
                    or self.ready.get('metadata') != asdict(self.metadata)):
                raise ValueError('WORKER_READY_CONTRACT:' + str(self.ready))
            self._record(self.ready)
            self._trace('MODEL_READY', 'RECEIVED', worker_pid=self.process.pid,
                meaning='MODEL_LOADED_NOT_FIRST_INFERENCE', live_sensor_readiness='NOT_VERIFIED')
        except BaseException as exc:
            self.failure = type(exc).__name__ + ':' + str(exc)
            self.close()
            raise

    def _trace(self, stage, state, **data):
        # Evidence IO must never prevent failure cancellation or owned teardown.
        context={'session_id':self.session_id}
        context.update(data)
        try:self.journal.record(stage, state, **context)
        except Exception as exc:
            error='DIAGNOSTIC_LOG:'+type(exc).__name__+':'+str(exc)
            if error not in self.diagnostic_errors:self.diagnostic_errors.append(error)

    def _record(self, row):
        self._events.write(json.dumps(row, allow_nan=False) + '\n')
        self._events.flush()

    def _read_responses(self):
        try:
            while True:
                line = self.process.stdout.readline(MAX_RESPONSE + 1)
                if not line:
                    raise EOFError('WORKER_EXITED')
                if len(line) > MAX_RESPONSE or not line.endswith(b'\n'):
                    raise ValueError('WORKER_RESPONSE_SIZE')
                row = json.loads(line)
                self._trace('RESPONSE_PIPE', 'RECEIVED', bytes=len(line),
                    kind=row.get('kind') if isinstance(row,dict) else None,
                    request_id=row.get('request_id') if isinstance(row,dict) else None)
                self.responses.put_nowait(row)
        except BaseException as exc:
            try:
                self.responses.put_nowait(exc)
            except queue.Full:
                self.failure = 'UNSOLICITED_WORKER_OUTPUT'

    def _receive(self, deadline, *, phase_wait=None):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('WORKER_RESPONSE_TIMEOUT')
        try:
            response = (phase_wait.get(self.responses,deadline,time.monotonic) if phase_wait
                        else self.responses.get(timeout=remaining))
        except queue.Empty:
            raise TimeoutError('WORKER_RESPONSE_TIMEOUT') from None
        if isinstance(response, BaseException):
            raise response
        if not isinstance(response, dict):
            raise ValueError('WORKER_RESPONSE_TYPE')
        if response.get('kind') == 'ERROR':
            raise RuntimeError('WORKER_ERROR:' + str(response.get('error')))
        return response

    def _exchange(self, image, operation, iterations, timeout_s, *, phase_wait=None):
        if phase_wait:phase_wait.check()
        if self.closed or self.failure:
            raise RuntimeError('DETECTOR_PROCESS_LATCHED:' + str(self.failure))
        if not self.lock.acquire(blocking=False):
            raise RuntimeError('CONCURRENT_DETECTOR_REQUEST')
        try:
            if operation == 'detect' and self.last_origin is not None:
                old, new = self.last_origin, image.origin
                if (new.sensor_id != old.sensor_id or new.config_reference != old.config_reference
                        or new.stamp.frame <= old.stamp.frame
                        or new.stamp.timestamp_s <= old.stamp.timestamp_s):
                    raise ValueError('STALE_OR_DIFFERENT_SENSOR_REQUEST')
            self.request_id += 1
            self._trace('REQUEST_PREPARE', 'STARTED', request_id=self.request_id,
                operation=operation, origin=asdict(image.origin))
            header = image_request(image, self.session_id, self.request_id, operation, iterations)
            started = time.monotonic()
            deadline = (phase_wait.phase.response_deadline(started,timeout_s) if phase_wait else started + timeout_s)
            self._trace('REQUEST_DEADLINE', 'STARTED', request_id=self.request_id,
                timeout_s=timeout_s, start_monotonic_s=started, deadline_monotonic_s=deadline,
                payload_sha256=header['payload_sha256'])
            sent = queue.Queue(maxsize=1)

            def write():
                try:
                    # A blocked pipe write also obeys the request deadline.
                    data = json.dumps(header, allow_nan=False).encode('utf8') + b'\n' + image.pixels
                    self._trace('REQUEST_SERIALIZE', 'RETURNED', request_id=header['request_id'], bytes=len(data))
                    view = memoryview(data)
                    while view:
                        count = self.process.stdin.write(view)
                        if not count:
                            raise BrokenPipeError('WORKER_STDIN_CLOSED')
                        view = view[count:]
                    self.process.stdin.flush()
                    self._trace('REQUEST_WRITE', 'RETURNED', request_id=header['request_id'])
                    sent.put(None)
                except BaseException as exc:
                    sent.put(exc)

            writer = threading.Thread(target=write, daemon=True)
            if phase_wait:phase_wait.check()
            writer.start()
            try:
                write_result = (phase_wait.get(sent,deadline,time.monotonic) if phase_wait
                    else sent.get(timeout=max(.001, deadline - time.monotonic())))
            except queue.Empty:
                raise TimeoutError('WORKER_WRITE_TIMEOUT') from None
            if write_result is not None:
                raise write_result
            response = self._receive(deadline,**({'phase_wait':phase_wait} if phase_wait else {}))
            self._trace('RESPONSE_QUEUE', 'RECEIVED', request_id=self.request_id)
            if (response.get('kind') != 'RESULT'
                    or response.get('session_id') != self.session_id
                    or response.get('request_id') != self.request_id
                    or response.get('operation') != operation
                    or response.get('origin') != header['origin']
                    or response.get('payload_sha256') != header['payload_sha256']
                    or response.get('metadata') != asdict(self.metadata)
                    or response.get('source') != Source.DERIVED.value
                    or response.get('status') != 'SUCCESS'
                    or response.get('coverage_valid') is not True):
                self._record({'kind': 'REJECTED_RESPONSE', 'response': response,
                              'expected_request': header})
                raise ValueError('WORKER_RESULT_PROVENANCE_OR_STATUS')
            raw = response['detections']
            if not isinstance(raw, list) or len(raw) > 300:
                raise ValueError('WORKER_DETECTION_BUDGET')
            detections = tuple(RawDetection(tuple(d['bbox_xyxy_px']), d['raw_label'],
                d['confidence'], d['raw_class_id']) for d in raw)
            if any(_detection_error(d, image.origin) for d in detections):
                raise ValueError('WORKER_MALFORMED_DETECTION')
            response['parent_elapsed_s'] = time.monotonic() - started
            self._record(response)
            self._trace('RESULT', 'VALIDATED', request_id=self.request_id,
                operation=operation, parent_elapsed_s=response['parent_elapsed_s'],
                live_sensor_readiness='SEPARATE_SENSOR_GATE_REQUIRED')
            if operation == 'detect':
                self.last_origin = image.origin
            if phase_wait:
                phase_wait.check();phase_wait.phase.response_finished(started,True)
            return DetectionBatch('SUCCESS', image.origin, self.metadata, detections, True)
        except BaseException as exc:
            self.failure = type(exc).__name__ + ':' + str(exc)
            if phase_wait and phase_wait.phase.defer_failure(self,self.failure):
                self.deferred_failure=dict(request_id=self.request_id,reason=self.failure,observed_s=time.monotonic())
                if 'started' in locals():phase_wait.phase.response_finished(started,False)
            else:
                self._trace('REQUEST', 'FAILED', request_id=self.request_id,
                    reason=self.failure, worker_exit_code=self.process.poll())
                self.close()
            raise
        finally:
            self.lock.release()

    def detect(self, image, *, phase_wait=None):
        return self._exchange(image, 'detect', 1, self.response_timeout_s,
            **({'phase_wait':phase_wait} if phase_wait else {}))

    def warmup(self, image, *, iterations=10, timeout_s=60.):
        """Actual stored RGB only; does not become a live observation or frame."""
        if self.last_origin is not None or not 0 < timeout_s <= 90:
            raise ValueError('WARMUP_ONLY_BEFORE_LIVE_DETECTION')
        return self._exchange(image, 'warmup', iterations, timeout_s)

    def close(self):
        if self.closed:
            return self.cleanup
        self.closed = True
        errors = []
        process = self.process
        forced = False
        cooperative = False
        kill_reason = None
        self._trace('WORKER_CLOSE', 'STARTED', failure=self.failure,
            deferred_failure=getattr(self,'deferred_failure',None),
            response_queue_size=self.responses.qsize())
        if process is not None:
            # On timeout kill first: closing a full stdin pipe must not block.
            if self.failure and process.poll() is None:
                kill_reason = 'FAILURE_LATCHED_FAIL_FAST'
                self._trace('WORKER_KILL', 'STARTED', reason=kill_reason,
                    cooperative_requested=False, worker_pid=process.pid)
                process.kill()
                forced = True
                self._trace('WORKER_KILL', 'RETURNED', worker_pid=process.pid)
            try:
                process.stdin.close()
                cooperative = not forced
                self._trace('WORKER_STDIN_EOF', 'RETURNED', cooperative_requested=cooperative)
                self._trace('WORKER_WAIT', 'STARTED', timeout_s=3.)
                process.wait(timeout=3.)
                self._trace('WORKER_WAIT', 'RETURNED', exit_code=process.poll())
            except Exception as exc:
                self._trace('WORKER_WAIT', 'FAILED', error=type(exc).__name__+':'+str(exc))
                if process.poll() is None:
                    kill_reason = 'BOUNDED_CLOSE_FAILED'
                    self._trace('WORKER_KILL', 'STARTED', reason=kill_reason, worker_pid=process.pid)
                    process.kill()
                    forced = True
                    self._trace('WORKER_KILL', 'RETURNED', worker_pid=process.pid)
                    try:
                        process.wait(timeout=3.)
                    except Exception as inner:
                        errors.append(str(inner))
                if not forced:
                    errors.append(str(exc))
            process.stdout.close()
        self.cleanup = {'session_id': self.session_id,
            'pid': process.pid if process else None,
            'exit_code': process.poll() if process else None,
            'forced_kill': forced, 'failure': self.failure, 'errors': errors,
            'cooperative_eof_requested':cooperative, 'kill_reason':kill_reason,
            'alive': bool(process and process.poll() is None)}
        self._trace('WORKER_CLOSE', 'RETURNED', cleanup=self.cleanup)
        errors.extend(self.diagnostic_errors)
        self._record({'kind': 'CLEANUP', **self.cleanup})
        self._events.close()
        self._stderr.close()
        (self.folder / 'cleanup.json').write_text(json.dumps(self.cleanup, indent=2), encoding='utf8')
        return self.cleanup
