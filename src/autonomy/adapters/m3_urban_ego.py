"""Ego-only Natural/B2B lifecycle; all simulator objects remain in adapter."""
from dataclasses import asdict
import hashlib
import math
import queue
from .m3_signal_control_adapter import SignalControlAdapter
from .m3_urban_route import validate_urban_route
from .m2_shadow_adapter import write_json
from ..m3_urban_ego import bind_geometry, route_from, project_static, cache_signal
from ..m3_signal_control import signal_sample
from ..types import Point


def corner_margin(document,route,vertices):
    """Whole body corners, route-normal distance; no junction exemption."""
    margins=[]
    for xyz in vertices:
        if len(xyz)!=3 or not all(math.isfinite(v) for v in xyz):raise ValueError('INVALID_BODY_CORNER')
        p=project_static(route,Point(*xyz));i=p.segment
        width=min(document['route'][i]['lane_width_m'],document['route'][i+1]['lane_width_m'])
        margins.append(width/2-abs(p.lateral))
    if len(vertices)!=8:raise ValueError('EXPECTED_EIGHT_BODY_CORNERS')
    return min(margins)


class UrbanEgoAdapter(SignalControlAdapter):
    def __init__(self,folder,document,reference,policy):
        # Placeholder has no actor assumption. Binding must finish before prepare.
        super().__init__(folder,{},policy)
        self.document=document;self.reference=reference;self.bindings=[]
        self.samples_writer=self.samples;self.samples={}
        self.active_index=0;self.body_checks=[];self.route=route_from(document)
        self.sample_period=480;self.sample_limit_ticks=2400

    def register_static_target(self):
        records=[];actors={}
        for a in self._world.get_actors().filter('traffic.traffic_light*'):
            ident=str(a.get_opendrive_id())
            if ident not in ('467','461'):continue
            record=dict(xodr_id=ident,actor_id=a.id,group_ids=[x.id for x in a.get_group_traffic_lights()],
                stop_waypoints=[dict(road=w.road_id,lane=w.lane_id,s=w.s,
                    xyz=[w.transform.location.x,-w.transform.location.y,w.transform.location.z]) for w in a.get_stop_waypoints()],
                lamp_boxes=[[[v.x,-v.y,v.z] for v in box.get_world_vertices(self._carla.Transform())] for box in a.get_light_boxes()])
            records.append(record);actors[ident]=a
        self.bindings=bind_geometry(self.document,self.reference,records)
        self.signal_actors=actors;self.target=self.bindings[0]['target']
        result=dict(bindings=self.bindings,observed=records,signal_mutations=0)
        write_json(self.output/'registered-targets.json',result)
        return result

    def validate_prepared_route(self,road_map,points,location_factory,stops):
        if not self.bindings:raise RuntimeError('BINDING_REQUIRED_BEFORE_PREPARE')
        if points!=self.document['route']:raise ValueError('URBAN_CONFIG_ROUTE_MISMATCH')
        actual_hash=hashlib.sha256(road_map.to_opendrive().encode()).hexdigest()
        if actual_hash!=self.document['xodr_sha256']:raise ValueError('URBAN_MAP_HASH_MISMATCH')
        return validate_urban_route(road_map,self.document)

    def lane_margin(self):
        vertices=self._vehicle.bounding_box.get_world_vertices(self._vehicle.get_transform())
        approved={tuple(x) for x in self.document['approved_corridor']}
        for v in vertices:
            w=self._road_map.get_waypoint(v,project_to_road=True,lane_type=self._carla.LaneType.Driving)
            if w is None:return -999.
            key=(w.road_id,w.lane_id,w.junction_id)
            # Several connector centerlines overlap in junction188. Global nearest
            # road identity is not corridor membership; ONLY the approved route
            # strip below is used there, never the width of the other connector.
            if key not in approved and not (w.is_junction and w.junction_id==188):return -999.
        return corner_margin(self.document,self.route,[[v.x,-v.y,v.z] for v in vertices])

    def on_tick_snapshot(self):
        # Environment/whole-body safety supervisor only. GT never repairs ego/signal.
        actors=self._world.get_actors()
        if any(a.id!=self._vehicle.id for a in actors.filter('vehicle.*')) or actors.filter('walker.*'):
            raise RuntimeError('UNEXPECTED_DYNAMIC_TRAFFIC')
        margin=self.lane_margin()
        self.body_checks.append(dict(frame=self._snapshot.frame,margin_m=margin,scope='GT_SAFETY_ONLY'))
        if margin<0:raise RuntimeError('URBAN_WHOLE_BODY_CORRIDOR_ABORT')
        if self._vehicle.is_at_traffic_light():
            a=self._vehicle.get_traffic_light()
            if a is None or a.id not in {b['actor_id'] for b in self.bindings}:raise RuntimeError('UNREGISTERED_SIGNAL')
        # No dynamic signal GT read: Natural's metadata expects explicit missing label.
        self.labels[self._snapshot.frame]=dict(label='UNLABELED',label_scope='RGB_ONLY_NO_GT_COLOR_QUERY')
        for f in list(self.labels):
            if f<self._snapshot.frame-64:del self.labels[f]

    def drain_observer(self):
        while True:
            try:packet=self.pending_rgb.get_nowait()
            except queue.Empty:return
            meta=self.frames.get(packet.stamp.frame)
            if self.active_index>=len(self.bindings):continue
            b=self.bindings[self.active_index]
            ego=meta['ego'] if meta and meta['timestamp_s']==packet.stamp.timestamp_s else None
            # Next bound target is observed immediately after retirement, independent
            # of control relevance. Missing pose/ROI overwrites with explicit invalid.
            sample=cache_signal(signal_sample(packet,ego,b['target'],self.front_bumper,self.policy),b)
            self.samples[b['identity']]=sample
            row=dict(frame=packet.stamp.frame,time=packet.stamp.timestamp_s,signal_id=b['identity'],
                actor_id=sample.actor_id,observation_target=sample.target_identity,
                pose_stamp=asdict(sample.pose_stamp),produced_monotonic=sample.produced_monotonic,
                cache_inserted_monotonic=sample.cache_inserted_monotonic,
                observation=asdict(sample.observation),roi=sample.roi,support=sample.support,error=sample.error)
            self._record(self.frame_log,row)
            # Fixed sparse evidence, outside callback, plus first raw inherited writer.
            if self.observation_start is not None and (packet.stamp.frame-self.observation_start)%480==0:
                self.samples_writer(packet)

    def prepare(self,config,offset=0,capture=False):
        # Natural already owns a RawWriter named samples; use a separate mapping name.
        return super().prepare(config,offset,False)
