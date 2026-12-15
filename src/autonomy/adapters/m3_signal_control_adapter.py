"""Signal control extension; keeps Natural/B2B capture and shutdown unchanged."""
from dataclasses import asdict
from .m3_signal_natural import NaturalSignalAdapter
from .route_map_validation import validate_route_map
from .m1_adapter import CarlaAdapter
from ..m3_signal_control import signal_sample
from ..m3_raw_writer import RawWriter,RAW_BYTES


def validate_registered_approach(road_map,points,location_factory,stops,target):
    remaining=[];matched=0
    for w in stops:
        loc=w.transform.location
        if ((w.road_id,w.lane_id)==(target['road'],target['lane'])
            and [loc.x,loc.y,loc.z]==target['stop_world'] and w.s==target['stop_xodr_s']):matched+=1
        else:remaining.append(w)
    if matched!=1:raise RuntimeError('Registered stop boundary must match exactly once')
    gate=validate_route_map(road_map,points,location_factory,remaining)
    gate['registered_signal_8m_exemption']=dict(road=target['road'],lane=target['lane'],stop_world=target['stop_world'],matches=matched)
    return gate


class SignalControlAdapter(NaturalSignalAdapter):
    def __init__(self,folder,target,policy):
        super().__init__(folder,target);self.policy=policy;self.latest=None;self.front_bumper=None
        self.startup_hold=True
        self.crop_limit=16384;self.crop_stride=5
        self.sample_period=480;self.sample_limit_ticks=2400
        self.event_writer=RawWriter(folder/'events',max_images=4,budget_bytes=4*RAW_BYTES)
        self.event_phases=set()

    def after_ego_prepare(self):
        self.front_bumper=max(p.x for p in self._vehicle.bounding_box.get_local_vertices())

    def validate_prepared_route(self,road_map,points,location_factory,stops):
        if self.signal is None:raise RuntimeError('Signal target not registered')
        return validate_registered_approach(road_map,points,location_factory,stops,self.target)

    def on_signal_frame(self,packet,meta,row):
        # Only RGB + corresponding sensor ego + static geometry enters perception.
        sample=signal_sample(packet,meta['ego'] if meta else None,self.target,self.front_bumper,self.policy)
        self.latest=sample
        row.update(predicted_color=sample.observation.state.value,observation=asdict(sample.observation),
                   raw_color_support=sample.support,produced_monotonic=sample.produced_monotonic,perception_error=sample.error)
        if row['phase'] in ('APPROACH','RED_HOLD','RESTART','ENDPOINT') and row['phase'] not in self.event_phases:
            self.event_writer(packet);self.event_phases.add(row['phase'])
            row['event_full_raw']=f'events/{packet.stamp.frame:08d}.bgra'

    def emergency_brake(self):
        # Original inherited stationary_step is not used while driving.
        return super().emergency_brake()

    def control_sensor_step(self):
        self.drain_observer() # completed packet first, before the next tick
        clock,g,i,raw=self.advance_sensors()
        if raw['collector_violation']:raise RuntimeError('GNSS_IMU_COLLECTOR_FAILURE')
        if self.events():raise RuntimeError('Collision')
        est=self.provider.update(g,i,clock)
        if est.status!='READY':raise RuntimeError('Localization '+est.status)
        meta=dict(frame=clock.frame,timestamp_s=clock.timestamp_s,phase=self.phase,
            localization_status=est.status,ego=est.ego,**self.labels.get(clock.frame,dict(label='UNLABELED',label_scope='missing')))
        self.frames[clock.frame]=meta
        while len(self.frames)>64:self.frames.popitem(last=False)
        self._record(self.meta_log,{**meta,'ego':asdict(est.ego)})
        self.drain_observer() # latest ready image before freshness / control
        return clock,est.ego

    def evaluation_ego(self):
        return CarlaAdapter.read_ego(self)
