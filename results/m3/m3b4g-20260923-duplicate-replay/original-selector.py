"""Frame-local sensor-only lead selection. No actor/GT/evaluator/Behavior input.

Internal project coordinates are x/y-left; raw Radar mount uses CARLA y-right.
No tracking: candidate indices identify a detection within ONE camera frame.
"""
from dataclasses import dataclass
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


def select_lead(frame,ego,route,radar_mount,corners,*,lane_half_width_m,clock,max_age_s):
    if type(frame) is not SensorLeadFrame or type(ego) is not EgoState:
        raise TypeError('SensorLeadFrame and sensor EgoState required; no mapping/GT input')
    origins=(frame.camera,) if frame.radar is None else (frame.camera,frame.radar)
    stamp=frame.camera.stamp
    def result(exists,gap=None,speed=None,reason=None,candidate=None,**diagnostics):
        valid=reason is None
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
    def relevant(local):
        p=Point(ego.position.x_m+c*local[0]+s*local[1],ego.position.y_m+s*local[0]-c*local[1],ego.position.z_m+local[2])
        q=_project_all(route,p)
        return local[0]>0 and q.s>ego_projection.s and abs(q.lateral)<=lane_half_width_m and q.distance<=lane_half_width_m
    options=[];rejected=[]
    for candidate in frame.candidates:
        if type(candidate) is not LeadCandidate or candidate.category!='VEHICLE' or not math.isfinite(candidate.confidence) or candidate.confidence<.10:continue
        points=[p for p in frame.points if candidate.index in p.candidates]
        if not points:continue
        if any(not all(math.isfinite(x) for x in p.local_xyz) or not math.isfinite(p.radial_velocity) for p in points):
            return result(False,reason='INVALID_RADAR_NUMERIC')
        gap=estimate_gap([p.local_xyz for p in points],radar_mount,corners,estimator='P10',camera_frame=stamp.frame,
                         radar_frame=frame.radar.stamp.frame,ambiguity_present=any(p.ambiguous for p in points))
        if not gap.gap_valid or gap.gap_m<=0:continue
        # Relevance of the SAME P10 representative. No bbox expansion or point
        # filtering changes the approved all-bbox P10/median estimators.
        local=sorted((radar_to_camera(p.local_xyz,radar_mount,IDENTITY_MOUNT) for p in points),key=lambda p:p[0])
        rank=.1*(len(local)-1);lo=int(rank);hi=min(lo+1,len(local)-1)
        representative=tuple(local[lo][i]+(rank-lo)*(local[hi][i]-local[lo][i]) for i in range(3))
        if not relevant(representative):rejected.append(candidate.index);continue
        speed=statistics.median(p.radial_velocity for p in points) if frame.velocity_eligible else None
        options.append((gap,candidate,speed,len(points)))
    if not options:return result(False,route_rejected_indices=rejected,supporting_point_count=0,ambiguity_present=False)
    # Within 1 micrometre of the nearest gap is a numerical tie, not a score.
    nearest=min(x[0].gap_m for x in options)
    tied=[x for x in options if x[0].gap_m-nearest<=1e-6]
    gap,candidate,speed,count=min(tied,key=lambda x:(-x[1].confidence,-x[3],x[1].index))
    return result(True,gap.gap_m,speed,None if speed is not None else 'VELOCITY_INELIGIBLE',candidate,
        supporting_point_count=count,velocity_supporting_point_count=count if frame.velocity_eligible else 0,
        ambiguity_present=gap.ambiguity_present,eligible_candidate_count=len(options),route_rejected_indices=rejected,
        measurement_age_s=clock.timestamp_s-stamp.timestamp_s)
