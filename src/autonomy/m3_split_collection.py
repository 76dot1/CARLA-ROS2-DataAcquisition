"""Independent bounded B2B ingress per fixed sensor pair; collection only."""
from dataclasses import asdict
import json, threading, time
from pathlib import Path
from .m3_raw import FrontRgbPacket
from .m3_raw_writer import RawWriter,RAW_BYTES
from .m3_shadow_collector import HistoryPolicy
from .m3_shadow_ingress import ShadowIngress,IngressPolicy
from .m3_evidence_handoff import EvidencePolicy
from .m3_sensor_bridge import FrontCallbackBridge


class PairCapture:
    def __init__(self,folder,configs,clock,*,selected_offsets=None,max_images=3,metadata_budget=2*1024**2):
        self.folder=Path(folder);self.folder.mkdir(parents=True,exist_ok=False)
        self.configs=configs;self.arm=clock.frame;self.counts={'rgb':0,'radar':0}
        self.error=None;self.final=None;self.finish_event=threading.Event();self.wake=threading.Event()
        self.selected_offsets=(40,60) if selected_offsets is None else tuple(selected_offsets)
        self.metadata_budget=metadata_budget
        self.writer=RawWriter(self.folder/'images',max_images=max_images,budget_bytes=max_images*RAW_BYTES)
        self.ingress=ShadowIngress(*configs,HistoryPolicy(16,16,128,RAW_BYTES,256),
            IngressPolicy(32,96*1024**2,128,64,.5,2.,5.),EvidencePolicy((),3,3*RAW_BYTES,3,3*RAW_BYTES))
        self.ingress.start();self.ingress.publish_tick(clock)
        self.bytes=0;self.previous_radar=None
        self.worker=threading.Thread(target=self.consume,name='split-'+configs[0].sensor_id)
        self.worker.start()

    def callback(self,kind,measurement):
        # Conversion/admission only; no RPC, encoding, model or file write.
        self.counts[kind]+=1
        try:
            cfg=self.configs[0 if kind=='rgb' else 1]
            result=FrontCallbackBridge(self.ingress,kind,cfg)(measurement)
            if result.status=='REJECTED':self.error=str(result)
        except Exception as exc:self.error=f'{type(exc).__name__}: {exc}'
        self.wake.set()

    def publish(self,clock,request_ns):
        self.ingress.publish_tick(clock,request_monotonic_ns=request_ns);self.wake.set()
        if self.error:raise RuntimeError(self.error)

    def consume(self):
        try:
            with (self.folder/'packets.jsonl').open('x',encoding='utf-8') as stream:
                while True:
                    self.wake.clear()
                    if self.error:raise RuntimeError(self.error)
                    item=self.ingress.consume_one()
                    if item is not None:
                        packet=item.packet;row=dict(item.metadata)
                        if isinstance(packet,FrontRgbPacket):
                            if not self.writer.ledger or packet.stamp.frame-self.arm in self.selected_offsets:
                                if not any(x['frame']==packet.stamp.frame for x in self.writer.ledger):self.writer(packet)
                        else:
                            row['velocity_eligible']=self.previous_radar is not None and packet.stamp.frame>self.previous_radar
                            self.previous_radar=packet.stamp.frame
                        line=json.dumps(row,allow_nan=False)+'\n';self.bytes+=len(line.encode())
                        if self.bytes>self.metadata_budget:raise RuntimeError('PAIR_METADATA_BUDGET')
                        stream.write(line);stream.flush();continue
                    if self.finish_event.is_set():
                        self.final=self.ingress.finish(self.writer);break
                    self.wake.wait(.05)
        except BaseException as exc:self.error=f'{type(exc).__name__}: {exc}'

    def close(self,clock,actors):
        errors=[]
        try:
            self.ingress.request_stop(clock)
            time.sleep(.5)  # Same bounded B2B late callback window; no tick.
            for actor in actors:
                try:actor.stop()
                except Exception as exc:errors.append(str(exc))
            self.ingress.mark_sensor_stop_requested();self.ingress.seal();self.ingress.wait_quiescent()
        except Exception as exc:errors.append(str(exc))
        self.finish_event.set();self.wake.set();self.worker.join(10)
        if self.worker.is_alive():errors.append('CONSUMER_JOIN_TIMEOUT')
        if self.error:errors.append(self.error)
        report=dict(ok=not errors and self.final is not None,errors=errors,callbacks=self.counts,final=self.final,
                    image_count=len(self.writer.ledger),arm_frame=self.arm)
        if self.writer.ledger:report['raw_integrity']=self.writer.audit(clock.frame)
        (self.folder/'shutdown.json').write_text(json.dumps(report,indent=2,allow_nan=False))
        return report
