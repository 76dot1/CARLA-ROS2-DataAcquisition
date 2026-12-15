"""Bounded source-frame evidence; no inference, GT, selector or simulation IO.

Four immutable RGB references + <=512KiB metadata/frame. Reuses the unused
five-image DetectorBridge presentation allowance, not an unbounded image cache.
Only finalization writes. Primary lead loss remains the runner's exception.
"""
from collections import OrderedDict, deque
from dataclasses import asdict
import json
from pathlib import Path
from threading import RLock

from .m3_raw import FrontRgbPacket
from .m3_raw_writer import RawWriter, RAW_BYTES


class LeadLossEvidence:
    capacity = 4
    metadata_limit = 512*1024
    disk_reserve = 4*(RAW_BYTES+metadata_limit)+16384

    def __init__(self, session):
        self.session=session
        self.lock=RLock()
        self.frames=OrderedDict()
        self.last_valid=None
        self.pinned=()
        self.loss=None
        self.errors=deque(maxlen=8)
        self.context={}
        self.evicted=0
        self.peak_rgb_bytes=0

    def completed(self, packet, result):
        """Called at scheduler publication: references only, no serialization/IO."""
        with self.lock:
            if self.loss is not None:return
            if type(packet) is not FrontRgbPacket or type(packet.payload) is not bytes or len(packet.payload)>RAW_BYTES:
                self.errors.append('UNSUPPORTED_RGB_PAYLOAD');return
            f=packet.stamp.frame
            if result.detection.origin.stamp.frame!=f:
                self.errors.append('COMPLETION_FRAME_MISMATCH');return
            if f in self.frames:return
            while len(self.frames)>=self.capacity:
                old=next(k for k in self.frames if k!=self.last_valid)
                del self.frames[old];self.evicted+=1
            self.frames[f]=dict(packet=packet,result=result,metadata=None)
            self.peak_rgb_bytes=max(self.peak_rgb_bytes,sum(len(x['packet'].payload) for x in self.frames.values()))

    def selected(self, frame, ego, association, trace, selection):
        """Actual selector hook, once; bounded metadata snapshot, never disk IO."""
        with self.lock:
            if self.loss is not None:return
            f=frame.camera.stamp.frame
            entry=self.frames.get(f)
            if entry is None:
                self.errors.append('SOURCE_RGB_NOT_RETAINED:'+str(f));return
            try:
                packet=entry['packet'];result=entry['result']
                if (packet.stamp.frame,packet.stamp.timestamp_s)!=(f,frame.camera.stamp.timestamp_s):
                    raise ValueError('RGB_SELECTION_STAMP_MISMATCH')
                data=dict(session=self.session,source_frame=f,rgb=dict(sensor_id=packet.sensor_id,
                    config_reference=packet.config_reference,stamp=asdict(packet.stamp),width=packet.width,height=packet.height,
                    encoding=packet.encoding,horizontal_fov_deg=packet.horizontal_fov_deg),
                    detector=asdict(result),sensor_ego=asdict(ego),selector_input=asdict(frame),
                    association=association,association_filter_trace=entry.get('association_filter_trace','NOT_CAPTURED'),
                    selector_trace=trace,selection=asdict(selection),context=self.context)
                encoded=json.dumps(data,allow_nan=False,separators=(',',':')).encode('utf-8')
                if len(encoded)>self.metadata_limit:raise ValueError('FRAME_METADATA_BUDGET_EXCEEDED')
                entry['metadata']=encoded
                if selection.observation.exists and selection.observation.stamp.valid:self.last_valid=f
            except Exception as exc:self.errors.append('METADATA:'+type(exc).__name__+': '+str(exc))

    def association_filters(self, frame, rows):
        with self.lock:
            if self.loss is None and frame in self.frames:
                self.frames[frame]['association_filter_trace']=rows

    def pin_loss(self, source_frame, control_frame, reason):
        """O(4) references only, before raising; no image wait or disk write."""
        with self.lock:
            if self.loss is not None:return
            self.loss=dict(source_frame=source_frame,control_frame=control_frame,primary_reason=reason,last_valid_source=self.last_valid)
            order=[source_frame,self.last_valid]+list(reversed(self.frames))
            self.pinned=tuple(dict.fromkeys(f for f in order if f is not None))[:self.capacity]

    def finalize(self, folder):
        """Owner invokes only after safety brake. Errors are secondary, explicit."""
        with self.lock:
            report=dict(loss=self.loss,saved=[],missing=[],secondary_errors=list(self.errors),
                capacity=self.capacity,metadata_limit_per_frame=self.metadata_limit,
                reserved_disk_bytes=self.disk_reserve,peak_rgb_bytes=self.peak_rgb_bytes,evicted=self.evicted)
            if self.loss is None:return report
            writer=None
            for f in self.pinned:
                entry=self.frames.get(f)
                if entry is None:
                    report['missing'].append(dict(frame=f,reason='SOURCE_NOT_RETAINED'));continue
                try:
                    if writer is None:writer=RawWriter(Path(folder),max_images=self.capacity,budget_bytes=self.capacity*RAW_BYTES)
                    receipt=writer(entry['packet'])
                    saved=dict(frame=f,rgb_file=f'{f:08d}.bgra',metadata_saved=False,receipt=asdict(receipt))
                    report['saved'].append(saved)
                    if entry['metadata'] is None:
                        report['missing'].append(dict(frame=f,reason='METADATA_NOT_CAPTURED'))
                    else:
                        # Only already validated JSON primitive bytes; exclusive creation.
                        with (Path(folder)/f'{f:08d}.json').open('xb') as out:out.write(entry['metadata'])
                        saved['metadata_saved']=True
                except Exception as exc:report['secondary_errors'].append('WRITE:'+str(f)+': '+type(exc).__name__+': '+str(exc))
            return report
