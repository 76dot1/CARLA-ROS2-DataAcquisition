"""Read-only natural signal observer on the proven B2B acquisition path."""
from collections import OrderedDict
from dataclasses import asdict
import json
import queue
from .m3_rgb_positive import EmptyRoadRgbAdapter
from .m2_shadow_adapter import write_json
from .m3_signal_route import validate_signal_route
from ..m3_raw import FrontRgbPacket, RgbSpec
from ..m3_raw_writer import RawWriter, RAW_BYTES
from ..m3_signal_shadow import sensor_roi

OBSERVATION_TICKS=1200
PERIOD=120
MAX_CROP_BYTES=4096
BUDGET=200*1024**2
# 22 inherited + first + 10 periodic + 3 color representatives; no all-frame raw.
PLANNED_BYTES=36*RAW_BYTES+1230*MAX_CROP_BYTES+(24+8+16+8)*1024**2
assert PLANNED_BYTES < BUDGET


def plain(value):
    if isinstance(value,(tuple,list)):return [plain(x) for x in value]
    if isinstance(value,dict):return {k:plain(v) for k,v in value.items()}
    return value


class NaturalSignalAdapter(EmptyRoadRgbAdapter):
    def __init__(self,folder,target):
        super().__init__(folder)
        self.output=folder;self.target=target;self.signal=None
        self.pending_rgb=queue.Queue(maxsize=8) # immutable copied B2B packet references
        self.frames=OrderedDict();self.labels={};self.rows=[]
        self.observation_start=None;self.segment_color=None;self.segment_ticks=0
        self.represented=set();self.samples=RawWriter(folder/'samples',max_images=13,budget_bytes=13*RAW_BYTES)
        self.crops=folder/'roi';self.crops.mkdir(exist_ok=False)
        self.frame_log=(folder/'signal-frames.jsonl').open('x',encoding='utf-8')
        self.meta_log=(folder/'signal-ticks.jsonl').open('x',encoding='utf-8')
        self.signal_bytes=0
        self.crop_limit=MAX_CROP_BYTES;self.crop_stride=1
        self.sample_period=PERIOD;self.sample_limit_ticks=1200

    def _record(self,stream,row):
        line=json.dumps(row,allow_nan=False)+'\n';self.signal_bytes+=len(line.encode('utf-8'))
        if self.signal_bytes>8*1024**2:raise RuntimeError('Signal metadata budget exceeded')
        stream.write(line);stream.flush()

    def register_static_target(self):
        # Explicit fresh map lookup: no inherited SignalShadow/Recovery lifecycle.
        road_map=self._world.get_map();traffic=self._world.get_actors();stops=[];matches=[]
        for actor in traffic.filter('traffic.traffic_light*'):
            ws=actor.get_stop_waypoints();stops.extend(ws)
            if len(ws)!=1:continue
            w=ws[0]
            if (w.road_id,w.lane_id)!=(self.target['road'],self.target['lane']):continue
            boxes=actor.get_light_boxes()
            if len(boxes)!=1:continue
            points=[(v.x,v.y,v.z) for v in boxes[0].get_world_vertices(self._carla.Transform())]
            position=[w.transform.location.x,w.transform.location.y,w.transform.location.z]
            if (plain(points)==plain(self.target['lamp_world_points']) and position==self.target['stop_world']
                and w.s==self.target['stop_xodr_s']):matches.append(actor)
        gate=validate_signal_route(road_map,self.target,self._carla.Location,stops)
        if len(matches)!=1:raise RuntimeError('Static signal identity match count != 1')
        self.signal=matches[0]
        group=self.signal.get_group_traffic_lights()
        data=dict(current_signal_id=self.signal.id,historical_signal_id=self.target['signal_id'],
                  match_count=len(matches),route_gate=gate,mutation_calls=0,
                  group=[dict(id=a.id,state=str(a.get_state()),frozen=a.is_frozen(),
                              red_s=a.get_red_time(),yellow_s=a.get_yellow_time(),green_s=a.get_green_time()) for a in group])
        write_json(self.output/'registered-target.json',data)
        return data

    def on_tick_snapshot(self):
        if self.signal is None:return
        frame=self._snapshot.frame
        # get_state is client cached; bracket by snapshot, record scope honestly.
        state=str(self.signal.get_state()).split('.')[-1].upper()
        after=self._world.get_snapshot().frame
        label=state if after==frame else 'UNLABELED'
        self.labels[frame]=dict(label=label,label_frame=frame,after_label_snapshot=after,
            label_scope='client_cached_state_snapshot_bracketed; server_exact_not_independently_proven')
        for old in list(self.labels):
            if old<frame-64:del self.labels[old]
        actors=self._world.get_actors()
        if any(a.id not in (self._vehicle.id,*getattr(self,'scenario_vehicle_ids',())) for a in actors.filter('vehicle.*')) or actors.filter('walker.*'):
            raise RuntimeError('Unexpected dynamic traffic')
        if self._vehicle.is_at_traffic_light():
            relevant=self._vehicle.get_traffic_light()
            if relevant is None or relevant.id!=self.signal.id:raise RuntimeError('Unexpected relevant signal')

    def on_front_packet(self,item):
        super().on_front_packet(item) # first full raw durable, even before pose is READY
        if isinstance(item.packet,FrontRgbPacket):self.pending_rgb.put_nowait(item.packet)

    def stationary_step(self):
        clock,g,i,raw=self.advance_sensors();self.emergency_brake()
        if raw['collector_violation']:raise RuntimeError('GNSS_IMU_COLLECTOR_FAILURE')
        if self.events():raise RuntimeError('Collision')
        estimate=self.provider.update(g,i,clock)
        if estimate.status not in ('INITIALIZING','READY'):raise RuntimeError('Localization '+estimate.status)
        label=self.labels.get(clock.frame,dict(label='UNLABELED',label_scope='missing'))
        meta=dict(frame=clock.frame,timestamp_s=clock.timestamp_s,phase=self.phase,
            localization_status=estimate.status,ego=estimate.ego if estimate.status=='READY' else None,**label)
        self.frames[clock.frame]=meta
        while len(self.frames)>64:self.frames.popitem(last=False)
        self._record(self.meta_log,{**meta,'ego':asdict(meta['ego']) if meta['ego'] else None})
        self.drain_observer()
        return clock

    def drain_observer(self):
        while True:
            try:packet=self.pending_rgb.get_nowait()
            except queue.Empty:return
            frame=packet.stamp.frame;meta=self.frames.get(frame)
            aligned=meta is not None and meta['timestamp_s']==packet.stamp.timestamp_s
            row=dict(frame=frame,timestamp_s=packet.stamp.timestamp_s,phase=meta['phase'] if aligned else 'UNMATCHED',
                label=meta['label'] if aligned else 'UNLABELED',label_scope=meta.get('label_scope') if aligned else 'missing',
                pose_status=meta['localization_status'] if aligned else 'MISSING',roi=None,roi_status='NO_SAME_FRAME_SENSOR_POSE')
            ego=meta['ego'] if aligned else None
            if ego is not None:
                roi=sensor_roi(self.target['lamp_world_points'],ego,RgbSpec(1280,720,90),frame,packet.stamp.timestamp_s)
                row['roi']=roi;row['roi_status']='OUT_OF_BOUNDS' if roi is None else 'IN_BOUNDS'
                if roi:
                    x0,y0,x1,y1=roi
                    size=4*(x1-x0)*(y1-y0)
                    if size<=self.crop_limit and frame%self.crop_stride==0:
                        crop=b''.join(packet.payload[4*(y*1280+x0):4*(y*1280+x1)] for y in range(y0,y1))
                        name=f'{frame:08d}.bgra'
                        with (self.crops/name).open('xb') as f:f.write(crop)
                        row.update(crop=name,crop_bytes=len(crop))
                    else:row['crop_storage']='CROP_BUDGET_LIMIT' if size>self.crop_limit else 'FIXED_STRIDE_NOT_SELECTED'
            index=None if self.observation_start is None else frame-self.observation_start
            select= index is not None and 1<=index<=self.sample_limit_ticks and index%self.sample_period==0
            if row['label']!=self.segment_color:self.segment_color=row['label'];self.segment_ticks=0
            self.segment_ticks+=1
            if (index is not None and 1<=index<=self.sample_limit_ticks and row['label'] in ('RED','YELLOW','GREEN')
                and self.segment_ticks==6 and row['label'] not in self.represented):
                select=True;self.represented.add(row['label'])
            if select:self.samples(packet);row['full_sample']=f'samples/{frame:08d}.bgra'
            self.on_signal_frame(packet,meta if aligned else None,row)
            self._record(self.frame_log,row);self.rows.append(row)

    def on_signal_frame(self,packet,meta,row):
        """Default observation-only path; control extensions cannot receive evaluator label here implicitly."""

    def finish_observer(self):
        try:self.drain_observer()
        finally:self.frame_log.close();self.meta_log.close()
