"""Conditional surface/path measurement and interval Doppler, not live FOLLOW.

No target actor/pose/GT input, no temporal target identity, no timestamp renewal.
Raw Radar vectors use y-right. World/route use project y-left.
"""
from dataclasses import dataclass
import math
from .m3_follow import follow_stamp_fresh
from .m3_gap import percentile
from .types import Point,Source


def dot(a,b):return sum(x*y for x,y in zip(a,b))


@dataclass(frozen=True)
class Hit:
    local_xyz: tuple
    radial_mps: float | None
    velocity_eligible: bool


def world_point(ego, local):
    c,s=math.cos(ego.yaw_rad),math.sin(ego.yaw_rad)
    x,y,z=local
    return Point(ego.position.x_m+c*x+s*y,ego.position.y_m+s*x-c*y,ego.position.z_m+z)


def unique_projection(route,point,*,max_lateral=2.,ambiguity_m=.05):
    """Global candidates, with remote-branch tie and endpoint clipping rejection."""
    candidates=[]
    for i,(a,b,length) in enumerate(zip(route.points,route.points[1:],route.lengths)):
        dx,dy=b.x_m-a.x_m,b.y_m-a.y_m
        u=((point.x_m-a.x_m)*dx+(point.y_m-a.y_m)*dy)/(length*length)
        clipped=max(0.,min(1.,u));distance=math.hypot(point.x_m-a.x_m-clipped*dx,point.y_m-a.y_m-clipped*dy)
        candidates.append((distance,route.cumulative[i]+clipped*length,i,u,(dx/length,dy/length,0.)))
    best=min(candidates)
    if best[0]>max_lateral:raise ValueError('OUTSIDE_ROUTE_CORRIDOR')
    if (best[2]==0 and best[3]<0) or (best[2]==len(route.lengths)-1 and best[3]>1):
        raise ValueError('ENDPOINT_CLIPPING')
    if any(c[0]<=best[0]+ambiguity_m and abs(c[1]-best[1])>1. for c in candidates):
        raise ValueError('AMBIGUOUS_ROUTE_BRANCH')
    return best[1],best[4]


def tangent_options(route, low, high):
    if low<0 or high>route.length:raise ValueError('CENTER_INTERVAL_OUTSIDE_ROUTE')
    return [((b.x_m-a.x_m)/length,(b.y_m-a.y_m)/length,0.)
            for i,(a,b,length) in enumerate(zip(route.points,route.points[1:],route.lengths))
            if route.cumulative[i]<=high and route.cumulative[i+1]>=low]


def measure(route,profile,ego,previous_ego,camera_stamp,radar_stamp,hits,clock,*,single_candidate=True):
    """One same-frame candidate. Body extent/tangent prior is explicit, conditional.

    gap_m stays None: an arbitrary surface is not a rear bumper. Velocity returns
    both path-progress and ego-axis intervals; these are not interchangeable.
    """
    result=dict(source_camera_frame=camera_stamp.frame,source_radar_frame=radar_stamp.frame,
        timestamp_s=camera_stamp.timestamp_s,distance_valid=False,velocity_valid=False,
        distance_reason=None,velocity_reason='DISTANCE_INVALID',surface_clearance_m=None,
        bumper_gap_interval_m=None,gap_m=None,gap_valid=False,
        relative_path_speed_mps=None,relative_ego_axis_speed_mps=None,
        supporting_point_count=len(hits),scope='CONDITIONAL_SINGLE_BODY_ROUTE_TANGENT_PRIOR',
        follow_ready=False)
    stamps=(camera_stamp,radar_stamp,ego.stamp)
    try:
        if not ego.position.valid() or not math.isfinite(ego.yaw_rad):raise ValueError('INVALID_EGO_POSE')
        if not single_candidate:raise ValueError('CANDIDATE_AMBIGUOUS')
        if camera_stamp.source is not Source.SENSOR or radar_stamp.source is not Source.SENSOR or ego.stamp.source not in (Source.SENSOR,Source.DERIVED):raise ValueError('NON_SENSOR_INPUT')
        if any(not follow_stamp_fresh(s,clock) for s in stamps):raise ValueError('STALE_OR_INVALID')
        if any((s.frame,s.timestamp_s)!=(camera_stamp.frame,camera_stamp.timestamp_s) for s in stamps):raise ValueError('SAME_FRAME_REQUIRED')
        if not profile.data['minimum_support']<=len(hits)<=profile.data['history_max_detections']:raise ValueError('SUPPORT_INCOMPLETE_OR_OVERFLOW')
        if any(len(h.local_xyz)!=3 or not all(math.isfinite(v) for v in h.local_xyz) for h in hits):raise ValueError('INVALID_POINT')
        th=math.tan(math.radians(profile.radar.horizontal_fov_deg/2))
        tv=math.tan(math.radians(profile.radar.vertical_fov_deg/2))
        for h in hits:
            x,y,z=h.local_xyz
            if not 0<x<=profile.radar.range_m+1e-5 or (y/(x*th))**2+(z/(x*tv))**2>1+1e-8:
                raise ValueError('OUTSIDE_CONFIGURED_RADAR_RAY')
            pixel=profile.project_radar(h.local_xyz)
            if pixel is None or not (0<=pixel[0]<profile.camera.width and 0<=pixel[1]<profile.camera.height):raise ValueError('OUTSIDE_COMMON_CAMERA_FOV')
        mount=profile.radar_mount.translation_m
        sensor=world_point(ego,mount)
        front=world_point(ego,(profile.data['body_prior']['front_m'],0.,0.))
        front_s,_=unique_projection(route,front)
        ego_s,ego_tangent=unique_projection(route,ego.position)
        world_hits=[world_point(ego,tuple(a+b for a,b in zip(h.local_xyz,mount))) for h in hits]
        projected=[unique_projection(route,p)[0] for p in world_hits]
        if min(projected)<=front_s:raise ValueError('NOT_AHEAD_ON_ROUTE')
        extent=profile.data['body_prior']['path_extent_bound_m']
        rear_low,rear_high=max(projected)-extent,min(projected)
        if rear_low>rear_high:raise ValueError('MIXED_SUPPORT_EXTENT')
        result.update(distance_valid=True,surface_clearance_m=percentile([s-front_s for s in projected],.1),
            bumper_gap_interval_m=[rear_low-front_s,rear_high-front_s],
            distance_reason='SURFACE_ONLY_REAR_NOT_IDENTIFIED')
    except ValueError as exc:
        result['distance_reason']=str(exc);return result
    try:
        eligible=[(h,p) for h,p in zip(hits,world_hits) if h.velocity_eligible and h.radial_mps is not None]
        result['velocity_supporting_point_count']=len(eligible)
        if len(eligible)<profile.data['minimum_support']:raise ValueError('VELOCITY_SUPPORT_INELIGIBLE')
        if any(not math.isfinite(h.radial_mps) for h,p in eligible):raise ValueError('INVALID_DOPPLER')
        if previous_ego is None:raise ValueError('MISSING_SENSOR_VELOCITY_BASELINE')
        old=previous_ego.stamp;now=ego.stamp;dt=now.timestamp_s-old.timestamp_s
        if not previous_ego.position.valid() or not math.isfinite(previous_ego.yaw_rad):raise ValueError('INVALID_PREVIOUS_POSE')
        if (old.source not in (Source.SENSOR,Source.DERIVED) or not old.valid
                or now.frame-old.frame!=1 or not math.isclose(dt,.05,abs_tol=1e-7)):
            raise ValueError('NONCONSECUTIVE_POSE_BASELINE')
        prev_sensor=world_point(previous_ego,mount)
        sensor_v=tuple((getattr(sensor,k)-getattr(prev_sensor,k))/dt for k in ('x_m','y_m','z_m'))
        ego_v=tuple((getattr(ego.position,k)-getattr(previous_ego.position,k))/dt for k in ('x_m','y_m','z_m'))
        if not all(math.isfinite(x) for x in (*sensor_v,*ego_v)):raise ValueError('INVALID_POSE_VELOCITY')
        # Actor-center location is not supplied. All positions consistent with
        # a symmetric route extent bound remain possible.
        tangents=tangent_options(route,max(projected)-extent/2,min(projected)+extent/2)
        policy=profile.data['doppler'];lo=-math.inf;hi=math.inf
        for h,p in eligible:
            d=(p.x_m-sensor.x_m,p.y_m-sensor.y_m,p.z_m-sensor.z_m)
            norm=math.sqrt(dot(d,d));n=tuple(v/norm for v in d)
            coeffs=[dot(n,t) for t in tangents]
            if (min(abs(v) for v in coeffs)<policy['minimum_abs_los_tangent'] or min(coeffs)*max(coeffs)<=0):raise ValueError('UNOBSERVABLE_LOS_TANGENT')
            numerator=h.radial_mps+dot(n,sensor_v);error=policy['radial_error_bound_mps']
            values=[(numerator+e)/c for c in coeffs for e in (-error,error)]
            lo=max(lo,min(values));hi=min(hi,max(values))
        if lo>hi:raise ValueError('INCOHERENT_DOPPLER_SUPPORT')
        if hi-lo>policy['maximum_speed_interval_width_mps']:raise ValueError('UNOBSERVABLE_SPEED_INTERVAL')
        path_interval=[lo-dot(ego_v,ego_tangent),hi-dot(ego_v,ego_tangent)]
        axis=(math.cos(ego.yaw_rad),math.sin(ego.yaw_rad),0.)
        axis_values=[u*dot(t,axis)-dot(ego_v,axis) for t in tangents for u in (lo,hi)]
        axis_interval=[min(axis_values),max(axis_values)]
        if axis_interval[1]-axis_interval[0]>policy['maximum_speed_interval_width_mps']:raise ValueError('UNOBSERVABLE_EGO_AXIS_INTERVAL')
        result.update(velocity_valid=True,velocity_reason='CONDITIONAL_ROUTE_TANGENT',
            relative_path_speed_interval_mps=path_interval,relative_ego_axis_speed_interval_mps=axis_interval,
            relative_path_speed_mps=sum(path_interval)/2,relative_ego_axis_speed_mps=sum(axis_interval)/2,
            sensor_velocity_world_mps=list(sensor_v),center_route_s_interval_m=[max(projected)-extent/2,min(projected)+extent/2])
    except ValueError as exc:result['velocity_reason']=str(exc)
    return result


def follow_connection(measurement):
    """No automatic type-only conversion of surface/conditional velocity to FOLLOW."""
    return dict(observation=None,action='SAFE_HOLD',reason=(measurement['distance_reason']
        if not measurement['distance_valid'] else 'REAR_BUMPER_AND_CURVED_FOLLOW_NOT_VALIDATED'),
        preserve_timestamp_s=measurement['timestamp_s'])
