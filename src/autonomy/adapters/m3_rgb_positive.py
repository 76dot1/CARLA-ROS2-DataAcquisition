"""Stationary positive control using the successful B2B Front acquisition path."""
from dataclasses import asdict
import threading
from .m3_front_adapter import M3FrontAdapter
from .m2_shadow_adapter import write_json
from ..m3_raw import FrontRgbPacket
from ..m3_raw_writer import RawWriter,RAW_BYTES
from ..m3_tick_pacing import TickPacer


class EmptyRoadRgbAdapter(M3FrontAdapter):
    def __init__(self,folder):
        super().__init__(folder/'sensors',folder/'front')
        self.first_writer=RawWriter(folder/'first-image',max_images=1,budget_bytes=RAW_BYTES)
        self.first_saved=threading.Event()
        self.pacer=TickPacer();self.tick_requests=[];self.startup_completed=0

    def _request_tick(self):
        event=dict(phase=self.phase,status='BEGIN')
        self.tick_requests.append(event)
        try:
            frame,timing=self.pacer.request(lambda:self._world.tick(10))
            self.exact_tick_timing=timing
            event.update(status='RETURN',frame=frame,**timing)
            return frame
        except Exception as exc:
            event.update(status='EXCEPTION',error=str(exc))
            raise

    def on_front_packet(self,item):
        # Called by the ORIGINAL B2B sole consumer, after packet validation.
        # No callback IO, no RPC, and no waiting for a selected Phase A offset.
        packet=item.packet
        if isinstance(packet,FrontRgbPacket) and not self.first_writer.ledger:
            self.first_writer(packet)
            write_json(self.first_writer.folder/'first-receipt.json',dict(
                image=self.first_writer.ledger[0],source_stamp=asdict(packet.stamp),
                sensor_id=packet.sensor_id,config_reference=packet.config_reference))
            self.first_saved.set()

    def stationary_step(self):
        clock,g,i,raw=self.advance_sensors()
        self.emergency_brake()
        if raw['collector_violation']:raise RuntimeError('GNSS_IMU_COLLECTOR_FAILURE')
        if self.events():raise RuntimeError('Collision')
        return clock

    def complete_front_startup(self):
        # Keep B2B's 30 static startup ticks; pacing replaces its extra sleep.
        # No image/mount-review wait: there is no driving to authorize here.
        for _ in range(30):
            self.stationary_step();self.startup_completed+=1
        self.phase='STATIONARY_OBSERVATION';self.prepare_complete=True
