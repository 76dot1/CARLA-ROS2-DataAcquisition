"""Ego-only urban control. No actor, detector, GT state or research estimator input."""
from dataclasses import asdict, dataclass
from time import monotonic
from .m3_signal_control import SignalSample
import math
from .m3_urban import RouteSignals, SignalBoundary, curvature_profile, constrained_target, panel
from .m3_follow import follow_stamp_fresh
from .m2_readiness import brake_candidate
from .types import (Point, Source, Stamp, RouteProgress, WorldState, Signal,
                    TrafficSignalObservation, MotionTarget, Behavior)
from .route import Route


@dataclass(frozen=True)
class UrbanSignalSample(SignalSample):
    target_identity: str
    actor_id: int
    cache_inserted_monotonic: float


def cache_signal(sample, binding):
    return UrbanSignalSample(sample.observation, sample.pose_stamp, sample.roi,
        sample.support, sample.produced_monotonic, sample.error,
        binding['identity'], binding['actor_id'], monotonic())


def route_from(document):
    return Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in document['route']])


def project_static(route, position):
    # Static binding has no previous hint; test all windows, not route start only.
    return min((route.project(position,i) for i in range(0,len(route.points)-1,8)),key=lambda p:p.distance)


def bind_geometry(document, reference, current):
    """Whole static geometry match; actor/group identities are session-local."""
    route=route_from(document);bound=[]
    for index,ref in enumerate(reference):
        matches=[r for r in current if r['xodr_id']==ref['xodr_id']]
        if len(matches)!=1:raise ValueError('MISSING_OR_AMBIGUOUS_XODR '+ref['xodr_id'])
        now=matches[0]
        if now['stop_waypoints']!=ref['stop_waypoints'] or now['lamp_boxes']!=ref['lamp_boxes']:
            raise ValueError('STATIC_WHOLE_GEOMETRY_MISMATCH')
        if len(now['stop_waypoints'])!=1 or len(now['lamp_boxes'])!=1:
            raise ValueError('AMBIGUOUS_STOP_OR_LAMP')
        w=now['stop_waypoints'][0]
        if (w['road'],w['lane'])!=((5,1) if index==0 else (8,1)):
            raise ValueError('WRONG_APPROACH')
        proj=project_static(route,Point(*w['xyz']))
        if proj.distance>.15 or not 0<proj.s<route.length:raise ValueError('STOP_NOT_ON_ROUTE')
        activate=0. if index==0 else document['analysis']['junction_route_s'][1]
        if proj.s-activate<2+(20/3.6)**2/4+.25*(20/3.6):
            raise ValueError('ACTIVATION_BRAKING_ROOM')
        point=document['route'][proj.segment]
        target=dict(signal_id=now['actor_id'],road=w['road'],lane=w['lane'],stop_xodr_s=w['s'],
            stop_world=[w['xyz'][0],-w['xyz'][1],w['xyz'][2]],
            lamp_world_points=[[x,-y,z] for x,y,z in now['lamp_boxes'][0]],route=[point])
        bound.append(dict(identity=ref['xodr_id'],actor_id=now['actor_id'],group_ids=now['group_ids'],
                          activate_s=activate,stop_s=proj.s,target=target))
    if len(bound)!=2 or [b['identity'] for b in bound]!=['467','461']:raise ValueError('EXPECTED_TWO_SIGNALS')
    RouteSignals([SignalBoundary(b['identity'],b['activate_s'],b['stop_s']) for b in bound])
    # B's red stop (front=stop-2) must occur before the endpoint stop (origin=end-.25).
    if bound[-1]['stop_s']-2 >= route.length-.25:raise ValueError('ENDPOINT_MASKS_B_STOP')
    return bound


class UrbanEgoControl:
    def __init__(self,document,bindings,controller,front):
        self.document=document;self.bindings=bindings;self.controller=controller;self.front=front
        self.route=route_from(document);self.hint=0;self.front_hint=0;self.abort=None;self.started=False
        self.manager=RouteSignals([SignalBoundary(b['identity'],b['activate_s'],b['stop_s']) for b in bindings])
        self.profile=curvature_profile(self.route,[p['yaw_rad'] for p in document['route']])

    def step(self,ego,samples,clock,*,startup=False):
        consumed=monotonic()
        stamp=Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,True)
        error=None
        if ego.stamp.source not in (Source.SENSOR,Source.DERIVED) or not ego.stamp.fresh(clock.timestamp_s,.1,clock.frame):
            error='INVALID_SENSOR_EGO'
        proj=self.route.project(ego.position,self.hint);self.hint=proj.segment
        front=Point(ego.position.x_m+self.front*math.cos(ego.yaw_rad),ego.position.y_m+self.front*math.sin(ego.yaw_rad))
        fp=self.route.project(front,self.front_hint);self.front_hint=fp.segment
        index=self.manager.index;b=self.bindings[index] if index<len(self.bindings) else None
        identity=b['identity'] if b else None;sample=samples.get(identity)
        raw=None
        if sample is not None:
            raw=sample.observation
            if (not isinstance(sample,UrbanSignalSample) or sample.target_identity!=identity
                or sample.actor_id!=b['actor_id'] or sample.error or sample.roi is None or sample.pose_stamp.source not in (Source.SENSOR,Source.DERIVED)
                or not sample.pose_stamp.valid
                or (sample.pose_stamp.frame,sample.pose_stamp.timestamp_s)!=(raw.stamp.frame,raw.stamp.timestamp_s)):
                raw=None
        try:obs=self.manager.observe(fp.s,identity,raw,clock)
        except ValueError as ex:
            error=str(ex);obs=TrafficSignalObservation(True,Signal.UNKNOWN,None,Stamp(Source.DERIVED,clock.timestamp_s,clock.frame,False))
        if not obs.stamp.valid:error=error or 'MISSING_OR_STALE_RELEVANT_SIGNAL'
        if error and not startup:self.abort=self.abort or error
        progress=RouteProgress(self.route.at(proj.s+4+.3*ego.speed_mps),min(1.,max(0.,proj.s/self.route.length)),False,ego.stamp)
        world=WorldState(ego,None,obs,progress,stamp)
        if startup or self.abort:
            target=MotionTarget(None,0.,True,Behavior.EMERGENCY_STOP,(self.abort or 'STARTUP',),stamp)
            caps={};binding=list(target.reasons);command=brake_candidate(clock)
        else:
            target,caps,binding=constrained_target(world,min(self.profile[proj.segment:proj.segment+2]),
                self.route.length-proj.s,lead_enabled=False)
            command=self.controller.step(ego,target,.05)
        mode=('ABORT' if self.abort else 'STARTUP' if startup else
              'ENDPOINT' if 'endpoint' in binding else 'STOP_SIGNAL' if target.behavior is Behavior.STOP_SIGNAL else
              'SAFETY_STOP' if target.behavior is Behavior.EMERGENCY_STOP else
              'TURN' if self.document['analysis']['junction_route_s'][0]<=proj.s<=self.document['analysis']['junction_route_s'][1] else 'CRUISE')
        current_id=(self.bindings[self.manager.index]['identity']
                    if obs.relevant and self.manager.index<len(self.bindings) else None)
        row=dict(frame=clock.frame,time=clock.timestamp_s,mode=mode,signal_id=current_id,source_signal_id=identity,
            observation_target=identity,control_relevant_target=current_id,
            cache_target_identity=sample.target_identity if isinstance(sample,UrbanSignalSample) else None,
            cache_actor_id=sample.actor_id if isinstance(sample,UrbanSignalSample) else None,
            produced_monotonic=sample.produced_monotonic if sample else None,
            cache_inserted_monotonic=sample.cache_inserted_monotonic if isinstance(sample,UrbanSignalSample) else None,
            control_consume_monotonic=consumed,
            signal=asdict(obs),raw_rgb_color=sample.observation.state.value if sample else None,
            signal_age_s=clock.timestamp_s-sample.observation.stamp.timestamp_s if sample else None,
            pose_stamp=asdict(sample.pose_stamp) if sample else None,green_count=self.manager.green_count,
            retired_signals=self.manager.index,progress_m=proj.s,front_s=fp.s,remaining_m=self.route.length-proj.s,
            caps=caps,binding=binding,target=asdict(target),command=asdict(command),input_error=error,abort=self.abort,
            lead_mode='DISABLED_BY_SCENARIO',lead=None,sensor_speed_mps=ego.speed_mps)
        row['panel']=panel(ego,current_id,obs,None,target,caps,binding,mode)
        return command,row
