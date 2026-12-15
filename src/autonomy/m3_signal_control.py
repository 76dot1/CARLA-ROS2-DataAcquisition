"""Sensor-only signal connection, existing Behavior and Controller unchanged formulas."""
from dataclasses import dataclass,asdict,replace
from math import cos,sin
from time import monotonic
from .types import Signal,Source,Stamp,TrafficSignalObservation,RouteProgress,WorldState,MotionTarget,Behavior
from .behavior import decide,BehaviorConfig
from .controller import endpoint_target
from .m3_follow import follow_stamp_fresh
from .m2_readiness import brake_candidate
from .m3_signal_shadow import sensor_roi,roi_pixels,hsv_pixels
from .m3_signal_color import classify
from .m3_raw import RgbSpec


@dataclass(frozen=True)
class SignalSample:
    observation: TrafficSignalObservation
    pose_stamp: Stamp
    roi: tuple | None
    support: dict
    produced_monotonic: float
    error: str | None


def boundary_distance(ego,stop_world,axis_yaw,front):
    # Current sensor pose front bumper against the static stop boundary plane.
    x=ego.position.x_m+front*cos(ego.yaw_rad);y=ego.position.y_m+front*sin(ego.yaw_rad)
    return (stop_world[0]-x)*cos(axis_yaw)+(-stop_world[1]-y)*sin(axis_yaw)


def signal_sample(packet,ego,geometry,front,policy):
    error=None;roi=None;support={};state='UNKNOWN';distance=None
    if (packet.stamp.source is not Source.SENSOR or not packet.stamp.valid or ego is None
        or ego.stamp.source not in (Source.SENSOR,Source.DERIVED) or not ego.stamp.valid
        or ego.stamp.frame!=packet.stamp.frame or ego.stamp.timestamp_s!=packet.stamp.timestamp_s):error='SOURCE_OR_POSE_MISMATCH'
    else:
        roi=sensor_roi(geometry['lamp_world_points'],ego,RgbSpec(packet.width,packet.height,90),packet.stamp.frame,packet.stamp.timestamp_s)
        distance=boundary_distance(ego,geometry['stop_world'],geometry['route'][0]['yaw_rad'],front)
        if roi is None:error='OUT_OF_VIEW_ROI'
        else:
            hsv=hsv_pixels(roi_pixels(packet.payload,packet.width,roi))
            state=classify(hsv,policy,policy['min_saturation'],policy['min_value'])
            for label,(lo,hi) in policy['hue_bands'].items():
                support[label]=sum(s>=policy['min_saturation'] and v>=policy['min_value'] and (lo<=h<=hi if lo<hi else h>=lo or h<=hi) for h,s,v in hsv)
    obs=TrafficSignalObservation(True,Signal(state.lower()),distance,replace(packet.stamp,source=Source.DERIVED,valid=error is None))
    return SignalSample(obs,ego.stamp if ego else packet.stamp,roi,support,monotonic(),error)


class SignalControl:
    def __init__(self,route,controller,geometry,front,*,lead_enabled=False):
        self.route=route;self.controller=controller;self.geometry=geometry;self.front=front
        self.lead_enabled=lead_enabled
        self.hint=0;self.last_frame=None;self.greens=0;self.abort=None;self.last_color=None

    def validate(self,sample,clock):
        if sample is None:return 'MISSING_SIGNAL'
        s=sample.observation.stamp;p=sample.pose_stamp
        if sample.error or not s.valid:return sample.error or 'INVALID_SIGNAL'
        if s.source not in (Source.SENSOR,Source.DERIVED) or p.source not in (Source.SENSOR,Source.DERIVED):return 'WRONG_SOURCE'
        if (s.frame,s.timestamp_s)!=(p.frame,p.timestamp_s):return 'POSE_MISMATCH'
        if not follow_stamp_fresh(s,clock):return 'STALE_OR_FUTURE_SIGNAL'
        return None

    def step(self,ego,sample,clock,*,armed=True,hold=False,lead_selection=None):
        consumed=monotonic();error=self.validate(sample,clock)
        lead_error=None
        if self.lead_enabled:
            from .m3_combined import validate_lead
            lead_error=validate_lead(lead_selection,clock)
            error=error or lead_error
        if ego.stamp.source not in (Source.SENSOR,Source.DERIVED) or not ego.stamp.fresh(clock.timestamp_s,.1,clock.frame):error='INVALID_SENSOR_EGO'
        if error:
            self.greens=0
            if armed:self.abort=self.abort or error
        elif sample.observation.stamp.frame!=self.last_frame:
            self.last_frame=sample.observation.stamp.frame
            self.last_color=sample.observation.state
            self.greens=self.greens+1 if self.last_color is Signal.GREEN else 0
        distance=boundary_distance(ego,self.geometry['stop_world'],self.geometry['route'][0]['yaw_rad'],self.front)
        proj=self.route.project(ego.position,self.hint);self.hint=proj.segment
        route=RouteProgress(self.route.at(proj.s+4.+.3*ego.speed_mps),min(1.,max(0.,proj.s/self.route.length)),False,ego.stamp)
        stamp=Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,True)
        if self.abort or error or hold:
            target=MotionTarget(None,0.,True,Behavior.EMERGENCY_STOP,(self.abort or error or 'STARTUP_OR_CYCLE_WAIT_HOLD',),stamp)
            command=brake_candidate(clock);raw_target=target;world=None
        else:
            obs=replace(sample.observation,stop_line_distance_m=distance)
            if obs.state is Signal.GREEN and self.greens<2:obs=replace(obs,state=Signal.UNKNOWN)
            # None is explicit scenario-disabled lead, not a fabricated sensor absence.
            world=WorldState(ego,lead_selection.observation if self.lead_enabled else None,obs,route,stamp)
            raw_target=decide(world,BehaviorConfig(cruise_speed_mps=2.,lead_enabled=self.lead_enabled))
            target=endpoint_target(raw_target,self.route.length-proj.s)
            command=self.controller.step(ego,target,.05)
        caps=None
        if world is not None and self.lead_enabled:
            no_signal=TrafficSignalObservation(False,Signal.UNKNOWN,None,stamp)
            caps=dict(request_mps=2.,
                lead_effective_cap_mps=decide(replace(world,signal=no_signal),BehaviorConfig(cruise_speed_mps=2.)).speed_mps,
                signal_effective_cap_mps=decide(replace(world,lead=None),BehaviorConfig(cruise_speed_mps=2.,lead_enabled=False)).speed_mps,
                endpoint_effective_cap_mps=endpoint_target(replace(raw_target,speed_mps=2.),self.route.length-proj.s).speed_mps)
        return command,dict(constraint_caps=caps,target=asdict(target),pre_endpoint_target=asdict(raw_target),
            signal=asdict(sample.observation) if sample else None,roi=sample.roi if sample else None,
            color_support=sample.support if sample else {},pose_stamp=asdict(sample.pose_stamp) if sample else None,
            current_distance_m=distance,current_distance_stamp=asdict(ego.stamp),
            image_distance_m=sample.observation.stop_line_distance_m if sample else None,
            source_age_s=clock.timestamp_s-sample.observation.stamp.timestamp_s if sample else None,
            produced_monotonic=sample.produced_monotonic if sample else None,consumed_monotonic=consumed,
            green_distinct_frames=self.greens,abort=self.abort,input_error=error,
            lead_mode='SENSOR_ENABLED' if self.lead_enabled else 'DISABLED_BY_SCENARIO; no sensor absence supplied',
            lead=asdict(lead_selection.observation) if lead_selection else None,lead_error=lead_error,
            lead_age_s=clock.timestamp_s-lead_selection.observation.stamp.timestamp_s if lead_selection else None,progress_m=proj.s,
            endpoint_remaining_m=self.route.length-proj.s,command=asdict(command))
