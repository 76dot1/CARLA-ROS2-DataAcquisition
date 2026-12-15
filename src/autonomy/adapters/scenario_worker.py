"""Owned worker lifecycle contract. No process creation, discovery or killing.

All hooks are injected. A future real launcher must return the exact owned
handle and implement bounded ready/stop/wait hooks; this module does not launch it.
"""
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class WorkerHandle:
    session_id: str
    worker_id: str
    owner_token: object
    ready: object
    poll: object
    request_stop: object
    wait: object


class OwnedScenarioWorker:
    def __init__(self, session_id, worker_id, factory, *, close_timeout_s):
        if (not session_id or not worker_id or not callable(factory)
                or not math.isfinite(close_timeout_s) or close_timeout_s <= 0):
            raise ValueError('INVALID_WORKER_CONTRACT')
        self.session_id, self.worker_id, self.factory = session_id, worker_id, factory
        self.close_timeout_s = close_timeout_s
        self._token = object()
        self.handle = None
        self.started = False
        self.closed = False
        self.events = []

    def start(self):
        if self.started or self.closed:
            raise RuntimeError('WORKER_START_ALREADY_ATTEMPTED')
        self.started = True  # Failed creation cannot be retried in this session.
        self.events.append('START_REQUEST')
        handle = self.factory(self.session_id, self.worker_id, self._token)
        if (type(handle) is not WorkerHandle or handle.owner_token is not self._token
                or handle.session_id != self.session_id or handle.worker_id != self.worker_id
                or not all(callable(getattr(handle, name)) for name in
                           ('ready', 'poll', 'request_stop', 'wait'))):
            self.events.append('OWNERSHIP_REJECTED')
            raise RuntimeError('WORKER_OWNERSHIP_NOT_VERIFIED')
        self.handle = handle  # Cleanup still required if readiness fails.
        if handle.poll() is not None or handle.ready() is not True:
            self.events.append('NOT_READY')
            raise RuntimeError('WORKER_NOT_READY')
        self.events.append('READY')

    def _owned(self):
        return (type(self.handle) is WorkerHandle and self.handle.owner_token is self._token
                and self.handle.session_id == self.session_id and self.handle.worker_id == self.worker_id)

    def check(self):
        if self.closed or not self._owned():
            raise RuntimeError('WORKER_NOT_RUNNING')
        code = self.handle.poll()
        if code is not None:
            raise RuntimeError('WORKER_EXIT:' + str(code))

    def close(self):
        if self.closed:
            return self.result
        self.closed = True
        self.result = dict(status='NOT_CREATED_OR_NOT_OWNED', exit_code=None, errors=[])
        if self.handle is None:
            return self.result
        if not self._owned():
            self.result.update(status='OWNERSHIP_LOST', errors=['NO_STOP_AUTHORITY'])
            return self.result
        errors = self.result['errors']
        try:
            try:
                code = self.handle.poll()
            except Exception as exc:
                errors.append('POLL:' + str(exc))
                code = None
            if code is None:
                self.events.append('STOP_REQUEST')
                try:
                    self.handle.request_stop()
                except Exception as exc:
                    errors.append('STOP:' + str(exc))
                self.events.append('WAIT_REQUEST')
                code = self.handle.wait(self.close_timeout_s)
            self.result['exit_code'] = code
            self.result['status'] = ('EXIT_TIMEOUT' if code is None else
                                     'PASS' if type(code) is int and code == 0 and not errors
                                     else 'EXIT_FAILED')
        except TimeoutError as exc:
            self.result.update(status='EXIT_TIMEOUT')
            errors.append(str(exc))
        except Exception as exc:
            self.result.update(status='EXIT_FAILED')
            errors.append(str(exc))
        self.events.append(self.result['status'])
        return self.result
