"""Frame-local sensor-only lead selection. No actor/GT/evaluator/Behavior input.

Internal project coordinates are x/y-left; raw Radar mount uses CARLA y-right.
No tracking: candidate indices identify a detection within ONE camera frame.
"""
from dataclasses import dataclass, asdict
import hashlib
import json
import math
import statistics

from .m3_gap import IDENTITY_MOUNT, estimate_gap
from .m3_radar_camera import radar_to_camera
from .m3_world import ObservationEvidence
from .sensor_contract import MeasurementOrigin, SimulationClock
from .types import EgoState, LeadVehicleObservation, Point, Source, Stamp


@dataclass(frozen=True)
class LeadCandidate:
    index: int
    category: str
    confidence: float
    bbox: tuple


@dataclass(frozen=True)
class LeadPoint:
    local_xyz: tuple
    radial_velocity: float
    candidates: tuple
    ambiguous: bool


@dataclass(frozen=True)
class SensorLeadFrame:
    camera: MeasurementOrigin
    radar: MeasurementOrigin | None
    candidates: tuple[LeadCandidate, ...]
    points: tuple[LeadPoint, ...]
    velocity_eligible: bool
    failure: str | None = None


@dataclass(frozen=True)
class LeadSelection:
    observation: LeadVehicleObservation
    evidence: ObservationEvidence
    candidate_index: int | None
    bbox: tuple | None
    diagnostics: dict


def _project_all(route, point):
    # Reuse unchanged Route.project; cover the finite static route, not only the
    # control hint's short forward search window (lead is about 30m ahead).
    return min((route.project(point,h) for h in range(0,len(route.lengths),9)),key=lambda p:p.distance)


def route_identity(route):
    points=[asdict(p) for p in route.points]
    return dict(sha256=hashlib.sha256(json.dumps(points,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest(),
                point_count=len(points),length_m=route.length,first=points[0],last=points[-1],points=points)


def select_lead(frame,ego,route,radar_mount,corners,*,lane_half_width_m,clock,max_age_s,minimum_support=1,trace=None):
    if type(frame) is not SensorLeadFrame or type(ego) is not EgoState:
        raise TypeError('SensorLeadFrame and sensor EgoState required; no mapping/GT input')
    origins=(frame.camera,) if frame.radar is None else (frame.camera,frame.radar)
    stamp=frame.camera.stamp
    if trace is not None:
        trace.update(camera=asdict(frame.camera),radar=asdict(frame.radar) if frame.radar else None,
            pose_stamp=asdict(ego.stamp),route=route_identity(route),
            settings=dict(confidence=.10,minimum_support=minimum_support,lane_half_width_m=lane_half_width_m,
                max_age_s=max_age_s,gap='P10',velocity='eligible median',tie_m=1e-6),
            input_candidates=len(frame.candidates),input_points=len(frame.points),velocity_eligible=frame.velocity_eligible,candidates=[])
    def result(exists,gap=None,speed=None,reason=None,candidate=None,**diagnostics):
        valid=reason is None
        if trace is not None:
            trace['final']=dict(exists=exists,on_route=exists,candidate_index=candidate.index if candidate else None,
                invalid_reason=reason,absence_reason=('NO_SELECTOR_INPUT_CANDIDATES' if not frame.candidates else 'NO_ELIGIBLE_CANDIDATE') if not exists and valid else None,
                stamp=asdict(Stamp(Source.DERIVED,stamp.timestamp_s,stamp.frame,valid)))
        return LeadSelection(LeadVehicleObservation(exists,exists,gap,speed,
            Stamp(Source.DERIVED,stamp.timestamp_s,stamp.frame,valid)),
            ObservationEvidence(origins,valid,reason),candidate.index if candidate else None,
            candidate.bbox if candidate else None,dict(reason=reason,confidence=candidate.confidence if candidate else None,**diagnostics))
    if frame.failure:return result(False,reason=frame.failure)
    if frame.radar is None:return result(False,reason='MISSING_RADAR_FRAME')
    if any(o.stamp.source is not Source.SENSOR for o in origins) or ego.stamp.source not in (Source.SENSOR,Source.DERIVED):
        return result(False,reason='NON_SENSOR_SOURCE')
    if any(not o.stamp.fresh(clock.timestamp_s,max_age_s,clock.frame) for o in origins) or not ego.stamp.fresh(clock.timestamp_s,max_age_s,clock.frame):
        return result(False,reason='INVALID_OR_STALE_MEASUREMENT')
    if any((o.stamp.frame,o.stamp.timestamp_s)!=(stamp.frame,stamp.timestamp_s) for o in origins) or (ego.stamp.frame,ego.stamp.timestamp_s)!=(stamp.frame,stamp.timestamp_s):
        return result(False,reason='FRAME_MISMATCH')
    if not math.isfinite(lane_half_width_m) or lane_half_width_m<=0:
        raise ValueError('Static map lane width required')
    ego_projection=_project_all(route,ego.position)
    c,s=math.cos(ego.yaw_rad),math.sin(ego.yaw_rad)
    def relevant(local,diagnostic):
        p=Point(ego.position.x_m+c*local[0]+s*local[1],ego.position.y_m+s*local[0]-c*local[1],ego.position.z_m+local[2])
        q=_project_all(route,p)
        if diagnostic is not None:
            diagnostic['route_projection']=dict(local_representative=local,world_point=asdict(p),projection=asdict(q),
                ego_projection=asdict(ego_projection),forward='NOT_EVALUATED',ahead='NOT_EVALUATED',
                lateral_within='NOT_EVALUATED',distance_within='NOT_EVALUATED',
                limit_m=lane_half_width_m)
        # Preserve the original AND short-circuit order; do not diagnose filters
        # that the selection did not actually execute.
        passed=local[0]>0
        if diagnostic is not None:diagnostic['route_projection']['forward']=passed
        if not passed:return False
        passed=q.s>ego_projection.s
        if diagnostic is not None:diagnostic['route_projection']['ahead']=passed
        if not passed:return False
        passed=abs(q.lateral)<=lane_half_width_m
        if diagnostic is not None:diagnostic['route_projection']['lateral_within']=passed
        if not passed:return False
        passed=q.distance<=lane_half_width_m
        if diagnostic is not None:diagnostic['route_projection']['distance_within']=passed
        return passed
    if type(minimum_support) is not int or minimum_support < 1:
        raise ValueError("minimum_support must be a positive integer")
    options=[];rejected=[];support_rejected=[]
    for candidate in frame.candidates:
        d=None
        if trace is not None:
            d=dict(candidate=asdict(candidate) if type(candidate) is LeadCandidate else {'invalid_type':type(candidate).__name__},
                stage='NOT_EVALUATED',support='NOT_EVALUATED',gap='NOT_EVALUATED',relative_speed='NOT_EVALUATED',route_projection='NOT_EVALUATED')
            trace['candidates'].append(d)
            if type(candidate) is LeadCandidate and not math.isfinite(candidate.confidence):
                d['candidate']['confidence']='NON_FINITE'
        if type(candidate) is not LeadCandidate or candidate.category!='VEHICLE' or not math.isfinite(candidate.confidence) or candidate.confidence<.10:
            if d is not None:d['stage']='CLASS_OR_TYPE_FILTERED' if type(candidate) is not LeadCandidate or candidate.category!='VEHICLE' else 'CONFIDENCE_FILTERED'
            continue
        points=[p for p in frame.points if candidate.index in p.candidates]
        if d is not None:
            d.update(support=dict(count=len(points),minimum=minimum_support),point_refs=[i for i,p in enumerate(frame.points) if candidate.index in p.candidates],
                ambiguity=any(p.ambiguous for p in points),geometry_eligible='NOT_EVALUATED',velocity_eligible=frame.velocity_eligible)
        if not points:
            if d is not None:d['stage']='NO_RADAR'
            continue
        if any(not all(math.isfinite(x) for x in p.local_xyz) or not math.isfinite(p.radial_velocity) for p in points):
            if d is not None:d.update(stage='INVALID_GEOMETRY_OR_VELOCITY',geometry_eligible=False)
            return result(False,reason='INVALID_RADAR_NUMERIC')
        if d is not None:d['geometry_eligible']=True
        if len(points)<minimum_support:
            if d is not None:d['stage']='INSUFFICIENT_SUPPORT'
            support_rejected.append(dict(candidate_index=candidate.index,supporting_point_count=len(points)))
            continue
        gap=estimate_gap([p.local_xyz for p in points],radar_mount,corners,estimator='P10',camera_frame=stamp.frame,
                         radar_frame=frame.radar.stamp.frame,ambiguity_present=any(p.ambiguous for p in points))
        if d is not None:d['gap']=asdict(gap)
        if not gap.gap_valid or gap.gap_m<=0:
            if d is not None:d['stage']='INVALID_OR_NONPOSITIVE_GAP'
            continue
        # Relevance of the SAME P10 representative. No bbox expansion or point
        # filtering changes the approved all-bbox P10/median estimators.
        local=sorted((radar_to_camera(p.local_xyz,radar_mount,IDENTITY_MOUNT) for p in points),key=lambda p:p[0])
        rank=.1*(len(local)-1);lo=int(rank);hi=min(lo+1,len(local)-1)
        representative=tuple(local[lo][i]+(rank-lo)*(local[hi][i]-local[lo][i]) for i in range(3))
        if not relevant(representative,d):
            if d is not None:d['stage']='ROUTE_REJECTED'
            rejected.append(candidate.index);continue
        speed=statistics.median(p.radial_velocity for p in points) if frame.velocity_eligible else None
        if d is not None:d.update(stage='ELIGIBLE',relative_speed=speed)
        options.append((gap,candidate,speed,len(points)))
    if not options:return result(False,route_rejected_indices=rejected,support_rejected=support_rejected,minimum_support=minimum_support,supporting_point_count=0,ambiguity_present=False)
    # Within 1 micrometre of the nearest gap is a numerical tie, not a score.
    nearest=min(x[0].gap_m for x in options)
    tied=[x for x in options if x[0].gap_m-nearest<=1e-6]
    gap,candidate,speed,count=min(tied,key=lambda x:(-x[1].confidence,-x[3],x[1].index))
    if trace is not None:
        trace.update(nearest_gap_m=nearest,tied_indices=[x[1].index for x in tied],eligible_count=len(options))
        for d in trace['candidates']:
            if d['stage']=='ELIGIBLE':
                idx=d['candidate']['index']
                d.update(stage='SELECTED' if idx==candidate.index else 'ELIGIBLE_NOT_SELECTED',
                    selection_reason='WINNER' if idx==candidate.index else 'TIE_BREAK' if idx in trace['tied_indices'] else 'FARTHER_GAP')
    return result(True,gap.gap_m,speed,None if speed is not None else 'VELOCITY_INELIGIBLE',candidate,
        supporting_point_count=count,velocity_supporting_point_count=count if frame.velocity_eligible else 0,
        ambiguity_present=gap.ambiguity_present,eligible_candidate_count=len(options),route_rejected_indices=rejected,
        measurement_age_s=clock.timestamp_s-stamp.timestamp_s,minimum_support=minimum_support,support_rejected=support_rejected)
