"""Urban offline visible rear/side orthogonal surface fit. No actor/GT input."""
import math
import time
import numpy as np
from scipy.optimize import least_squares
from .types import Point
from .m3_urban_measurement import unique_projection,world_point
from .m3_radar_camera import polar_to_local,radar_to_camera
from .m3_raw import RadarDetection,SensorMount

IDENTITY=SensorMount((0.,0.,0.),(0.,0.,0.))
POLICY=dict(error_m=.15,minimum_support=6,minimum_face_span_m=.30,
            length_max_m=5.5,width_max_m=2.2,heading_bound_deg=10.,
            initializations=6,max_nfev=120,maximum_points=300,
            note='Uncalibrated planar surface approximation; diagnostic only')


def rebuild(support,packet,ego,mount,identity):
    if not identity['valid'] or identity['coordinate_frame']!='project_world_y_left' or identity.get('source','sensor') not in ('sensor','derived'):raise ValueError('INVALID_SOURCE_OR_COORDINATE')
    if packet.get('sensor_id')!=identity.get('sensor_id') or packet['stamp'].get('source','sensor')!='sensor':raise ValueError('SENSOR_ID_OR_SOURCE_MISMATCH')
    if packet['stamp']['frame']!=identity['frame'] or packet['stamp']['timestamp_s']!=identity['time']:raise ValueError('SOURCE_MISMATCH')
    points=[]
    for p in support:
        if p['raw']!=packet['detections'][p['index']]:raise ValueError('POINT_ID_MISMATCH')
        raw=p['raw']
        if not all(math.isfinite(float(v)) for v in raw.values()) or raw['depth_m']<=0:raise ValueError('INVALID_POLAR')
        local=radar_to_camera(polar_to_local(RadarDetection(**raw)),mount,IDENTITY)
        w=world_point(ego,local)
        points.append(dict(id=p['index'],world=[w.x_m,w.y_m,w.z_m],raw=raw))
    o=world_point(ego,mount.translation_m)
    return points,np.array([o.x_m,o.y_m,o.z_m])


def components(params,xy,origin,side_sign):
    theta,a,b=params;u=np.array([math.cos(theta),math.sin(theta)]);v=np.array([-u[1],u[0]])
    pu,pv=xy@u,xy@v;ou,ov=origin@u,origin@v
    # Only sensor-facing rear and sensor-facing side; never opposite faces.
    rd=np.hypot(pu-a,np.maximum(np.maximum(side_sign*(pv-b),-side_sign*(pv-b)-2.2),0))
    sd=np.hypot(pv-b,np.maximum(np.maximum(a-pu,pu-a-5.5),0))
    if ou>=a:rd=np.full(len(xy),1e3)
    if side_sign*(ov-b)<=0:sd=np.full(len(xy),1e3)
    return rd,sd,pu,pv,ou,ov


def route_rear(route,theta,a,side_b,side_sign,reference_xy):
    u=np.array([math.cos(theta),math.sin(theta)]);v=np.array([-u[1],u[0]])
    intersections=[]
    for i,(p,q) in enumerate(zip(route.points,route.points[1:])):
        start=np.array([p.x_m,p.y_m]);delta=np.array([q.x_m-p.x_m,q.y_m-p.y_m]);den=delta@u
        if abs(den)<1e-8:continue
        t=(a-start@u)/den
        if 0<=t<=1:
            r=start+t*delta
            if np.linalg.norm(r-reference_xy)<5.5:
                if not any(np.linalg.norm(r-x[0])<1e-6 for x in intersections):intersections.append((r,route.cumulative[i]+t*route.lengths[i]))
    if len(intersections)!=1:return None,'REAR_ROUTE_INTERSECTION_AMBIGUOUS_OR_MISSING'
    r,s=intersections[0]
    return dict(world_xy_m=r.tolist(),route_s_m=s,assumption='rear center lies on nominal route centerline; +/-0.25 center prior unresolved'),None


def fit(points,origin,route,front_s,identity,*,max_nfev=120):
    start=time.perf_counter();out=dict(identity=identity,control_valid=False,relative_speed_mps=None,
        velocity_status='UNOBSERVABLE',models=[],point_diagnostics=[],gap_m=None,status='NO_ESTIMATE',
        policy=POLICY,gt_input=False)
    if not identity.get('valid') or identity.get('coordinate_frame')!='project_world_y_left' or identity.get('source','sensor') not in ('sensor','derived'):
        out['reason']='INVALID_SOURCE_OR_COORDINATE';return out
    if len(points)>300:out['reason']='POINT_BUDGET_EXCEEDED';return out
    inside=[];progress=[];tangents=[]
    for p in points:
        try:
            if not all(math.isfinite(x) for x in p['world']):raise ValueError('NONFINITE_POINT')
            s,t=unique_projection(route,Point(*p['world']))
            if s<=front_s:raise ValueError('NOT_AHEAD')
            inside.append(p);progress.append(s);tangents.append(t)
            out['point_diagnostics'].append(dict(point_id=p['id'],route_s=s,status='FIT_INPUT'))
        except ValueError as exc:out['point_diagnostics'].append(dict(point_id=p['id'],status=str(exc)))
    if len(inside)<6:out['reason']='SUPPORT_LT6';out['elapsed_s']=time.perf_counter()-start;return out
    xy=np.array([p['world'][:2] for p in inside]);o=np.asarray(origin)[:2]
    if not np.isfinite(o).all():out['reason']='INVALID_ORIGIN';return out
    if np.linalg.norm(np.ptp(xy,axis=0))<.30:out['reason']='DEGENERATE_POINT_SPREAD';return out
    tangent=np.mean(np.array(tangents)[:,:2],axis=0);base=math.atan2(tangent[1],tangent[0]);bound=math.radians(10)
    attempts=[]
    for delta in (-.8*bound,0.,.8*bound):
        theta=base+delta;u=np.array([math.cos(theta),math.sin(theta)]);v=np.array([-u[1],u[0]])
        us,vs=xy@u,xy@v;side_sign=1 if (o@v)>=np.median(vs) else -1
        for quantile in (.1,.5):
            # Second depth seed warm-starts the first fit's heading. Six bounded
            # attempts, not six independent global searches.
            a=float(np.quantile(us,quantile));b=float(np.quantile(vs,.9 if side_sign>0 else .1))
            def residual(x):
                rd,sd,*_=components(x,xy,o,side_sign);return np.minimum(rd,sd)
            solved=least_squares(residual,[theta,a,b],bounds=([base-bound,a-5.5,b-2.2],[base+bound,a+5.5,b+2.2]),
                loss='soft_l1',f_scale=.15,max_nfev=max_nfev)
            rd,sd,pu,pv,ou,ov=components(solved.x,xy,o,side_sign);dist=np.minimum(rd,sd)
            rear=(rd<=sd)&(dist<=.15);side=(sd<rd)&(dist<=.15)
            # Ray first intersection with finite visible segments; reject a hit
            # hidden behind a nearer modeled face. This remains a 2D approximation.
            theta,a,b=map(float,solved.x);visibility=[]
            for j in range(len(xy)):
                ts=[]
                if abs(pu[j]-ou)>1e-9 and ou<a:
                    t=(a-ou)/(pu[j]-ou);z=ov+t*(pv[j]-ov)
                    if t>0 and -2.2-.15<=side_sign*(z-b)<=.15:ts.append(t)
                if abs(pv[j]-ov)>1e-9 and side_sign*(ov-b)>0:
                    t=(b-ov)/(pv[j]-ov);z=ou+t*(pu[j]-ou)
                    if t>0 and a-.15<=z<=a+5.5+.15:ts.append(t)
                earlier=(1-min(ts))*np.linalg.norm(xy[j]-o) if ts else None
                visibility.append(earlier)
                if earlier is not None and earlier>.15:rear[j]=False;side[j]=False
            used=rear|side
            rs=float(np.ptp(pv[rear])) if rear.any() else 0.;ss=float(np.ptp(pu[side])) if side.any() else 0.
            rear_ok=int(rear.sum())>=2 and rs>=.30;side_ok=int(side.sum())>=2 and ss>=.30
            model=dict(parameters=dict(heading_rad=theta,rear_plane=a,side_plane=b,side_sign=side_sign),
                optimizer_success=bool(solved.success),termination=int(solved.status),nfev=int(solved.nfev),
                jacobian_rank=int(np.linalg.matrix_rank(solved.jac)),
                jacobian_singular_values=np.linalg.svd(solved.jac,compute_uv=False).tolist(),
                rear_ids=[inside[j]['id'] for j in np.flatnonzero(rear)],side_ids=[inside[j]['id'] for j in np.flatnonzero(side)],
                rear_span_m=rs,side_span_m=ss,rear_identified=rear_ok,side_identified=side_ok,
                supporting_point_count=int(used.sum()),gap_m=None,reason=None,
                surface_kind='REAR_AND_SIDE' if rear_ok and side_ok else 'REAR_ONLY' if rear_ok else 'SIDE_ONLY' if side_ok else 'UNIDENTIFIED',
                points=[dict(point_id=p['id'],residual_m=float(dist[j]),assigned_face='rear' if rear[j] else 'side' if side[j] else None,
                    status='ADOPTED' if used[j] else 'UNEXPLAINED_RETAINED',ray_earlier_surface_m=visibility[j]) for j,p in enumerate(inside)])
            near=[p['id'] for j,p in enumerate(inside) if not used[j] and progress[j]<min((progress[k] for k in np.flatnonzero(used)),default=float('inf'))-.15]
            model['unexplained_nearer_ids']=near
            if not solved.success:model['reason']='OPTIMIZATION_INCOMPLETE'
            elif used.sum()<6:model['reason']='SURFACE_SUPPORT_LT6'
            elif not rear_ok:model['reason']='REAR_NOT_IDENTIFIED'
            else:
                center,reason=route_rear(route,theta,a,b,side_sign,np.mean(xy[rear],axis=0))
                model['rear_center']=center;model['reason']=reason
                if center:
                    model['gap_m']=center['route_s_m']-front_s
                    # Width is inferred conditionally, never set to 2.2 measured.
                    v=np.array([-math.sin(theta),math.cos(theta)])
                    model['conditional_width_m']=2*side_sign*(b-np.array(center['world_xy_m'])@v) if side_ok else None
                    if side_ok and not 0<model['conditional_width_m']<=2.2:model['reason']='SIDE_ROUTE_WIDTH_ASSUMPTION_CONFLICT';model['gap_m']=None
                if near:model['reason']='UNEXPLAINED_NEARER_OBJECT';model['gap_m']=None
            model['score']=float(np.mean(np.minimum(dist,.15)))
            attempts.append(model)
    out['models']=attempts
    feasible=[m for m in attempts if m['gap_m'] is not None and m['reason'] is None]
    if feasible:
        gaps=[m['gap_m'] for m in feasible];out['numerical_gap_range_m']=[min(gaps),max(gaps)]
        out['status']='AMBIGUOUS' if max(gaps)-min(gaps)>.30 else 'TEMPORARY_SURFACE_ESTIMATE'
        if out['status']=='TEMPORARY_SURFACE_ESTIMATE':out['gap_m']=min(feasible,key=lambda m:m['score'])['gap_m']
        out['reason']='LOCAL_INITIALIZATION_SPREAD' if out['status']=='AMBIGUOUS' else 'ROUTE_CENTER_ASSUMPTION_NOT_VERIFIED'
    else:out['reason']='NO_IDENTIFIABLE_REAR_MODEL'
    out['elapsed_s']=time.perf_counter()-start
    return out
