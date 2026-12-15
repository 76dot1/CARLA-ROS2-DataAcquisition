"""Bounded selected raw-image handoff; no encoding, filesystem or simulator IO."""
from collections import deque
from dataclasses import dataclass
from hashlib import sha256

from .final_capture import CAPTURE_BUDGET_BYTES


@dataclass(frozen=True)
class EvidencePolicy:
    windows: tuple[tuple[int, int], ...]  # Inclusive, nonoverlapping measurement frames.
    max_images: int
    budget_bytes: int  # RGB share of total evidence budget, not other artifacts.
    pending_images: int
    pending_bytes: int

    def __post_init__(self):
        if (any(type(v) is not int or v <= 0 for v in
                (self.max_images, self.budget_bytes, self.pending_images, self.pending_bytes))
                or self.budget_bytes > CAPTURE_BUDGET_BYTES or type(self.windows) is not tuple):
            raise ValueError('Explicit bounded evidence policy required')
        last = -1
        for interval in self.windows:
            if (type(interval) is not tuple or len(interval) != 2
                    or any(type(v) is not int for v in interval)
                    or not last < interval[0] <= interval[1]):
                raise ValueError('Ordered disjoint nonnegative frame windows required')
            last = interval[1]


@dataclass(frozen=True)
class WriteReceipt:
    frame: int
    bytes_written: int
    sha256: str  # Acknowledgment of raw bytes, NOT an actual PNG/inventory audit.


class EvidenceError(RuntimeError):
    pass


class SelectedEvidence:
    """Single-consumer owned. Writer is supplied by caller, offline tests use fakes."""
    def __init__(self, policy):
        if type(policy) is not EvidencePolicy:
            raise ValueError('EvidencePolicy required')
        self.policy = policy
        self._pending = deque()
        self._frames = set()  # Bounded by max_images, not all session frames.
        self.selected_count = self.selected_bytes = self.pending_bytes = 0
        self.written_count = self.written_bytes = self.rejected_budget = self.rejected_queue = 0
        self.failure = None
        self.finished = False

    def offer(self, packet):
        if self.failure or self.finished:
            raise EvidenceError('EVIDENCE_NOT_ACCEPTING')
        frame = packet.stamp.frame
        if not any(start <= frame <= end for start, end in self.policy.windows):
            return False
        if type(packet.payload) is not bytes:
            self.failure = 'SELECTED_PAYLOAD_UNAVAILABLE'
            raise EvidenceError(self.failure)
        size = len(packet.payload)
        if frame in self._frames:
            self.failure = 'DUPLICATE_SELECTED_FRAME'
            raise EvidenceError(self.failure)
        if self.selected_count + 1 > self.policy.max_images or self.selected_bytes + size > self.policy.budget_bytes:
            self.rejected_budget += 1
            self.failure = 'EVIDENCE_BUDGET_EXCEEDED'
            raise EvidenceError(self.failure)
        if len(self._pending) >= self.policy.pending_images or self.pending_bytes + size > self.policy.pending_bytes:
            self.rejected_queue += 1
            self.failure = 'EVIDENCE_HANDOFF_OVERFLOW'
            raise EvidenceError(self.failure)
        self._pending.append(packet)
        self._frames.add(frame)
        self.selected_count += 1
        self.selected_bytes += size
        self.pending_bytes += size
        return True

    def drain(self, writer):
        if self.failure or self.finished:
            raise EvidenceError('EVIDENCE_NOT_DRAINABLE')
        while self._pending:
            packet = self._pending[0]
            try:
                receipt = writer(packet)  # Never called by a sensor callback.
                if (type(receipt) is not WriteReceipt or type(receipt.frame) is not int
                        or type(receipt.bytes_written) is not int
                        or receipt.frame != packet.stamp.frame
                        or receipt.bytes_written != len(packet.payload)
                        or receipt.sha256 != sha256(packet.payload).hexdigest()):
                    raise EvidenceError('INVALID_WRITE_RECEIPT')
            except Exception as exc:
                self.failure = 'WRITER_FAILURE'
                raise EvidenceError(self.failure) from exc
            self._pending.popleft()
            self.pending_bytes -= len(packet.payload)
            self.written_count += 1
            self.written_bytes += receipt.bytes_written

    def finish(self, writer):
        self.drain(writer)
        self.finished = True
        return self.summary()

    def summary(self):
        expected = sum(end - start + 1 for start, end in self.policy.windows)
        return dict(selected_image_count=self.selected_count, selected_payload_bytes=self.selected_bytes,
            expected_selected_frames=expected, missing_selected_frames=expected-self.selected_count,
            selection_complete=self.selected_count == expected,
            written_image_count=self.written_count, written_raw_bytes=self.written_bytes,
            pending_images=len(self._pending), pending_bytes=self.pending_bytes,
            rejected_by_budget=self.rejected_budget, rejected_by_handoff=self.rejected_queue,
            failure=self.failure, finished=self.finished,
            accounting_match=self.finished and self.selected_count == self.written_count
                             and self.selected_bytes == self.written_bytes,
            actual_file_integrity='NOT_VERIFIED', encoding='RAW_BGRA8')
