"""Offline body-envelope hypotheses. No GT, detector, CARLA or live selector.

Route cells cover continuous center position, offset and heading uncertainty.
Their inflated rectangles are outer approximations: compatibility does NOT
prove there is one exact body pose, nor that returns share an actor identity.
Ambiguous support sets and unsupported nearer returns remain blocking.
"""
import math
from .types import Point
from .m3_urban_measurement import unique_projection
from .m3_gap import percentile


def projection_record(route, point, corridor=2.):
    # Log the actual nearest global segment even when the strict gate rejects it.
    rows=[]
    for i,(a,b,l) in enumerate(zip(route.points,route.points[1:],route.lengths)):
        dx,dy=b.x_m-a.x_m,b.y_m-a.y_m
        u=((point.x_m-a.x_m)*dx+(point.y_m-a.y_m)*dy)/l**2
        v=max(0.,min(1.,u))
        rows.append((math.hypot(point.x_m-a.x_m-v*dx,point.y_m-a.y_m-v*dy),
                     route.cumulative[i]+v*l,i,u,(dx*(point.y_m-a.y_m)-dy*(point.x_m-a.x_m))/l))
    d,s,i,u,lat=min(rows)
    reason=None
    try: unique_projection(route,point,max_lateral=corridor)
    except ValueError as exc: reason=str(exc)
    return dict(s=s,lateral_m=lat,distance_m=d,segment=i,unclipped_u=u,reason=reason)


def circle_route_intervals(route, x, y, radius):
    """Exact line-segment/circle intersection; keeps every route branch."""
    out=[]
    for i,(a,b,l) in enumerate(zip(route.points,route.points[1:],route.lengths)):
        dx,dy=(b.x_m-a.x_m)/l,(b.y_m-a.y_m)/l
        along=(x-a.x_m)*dx+(y-a.y_m)*dy
        perp2=max(0.,(x-a.x_m)**2+(y-a.y_m)**2-along**2)
        if perp2>radius**2: continue
        half=math.sqrt(max(0.,radius**2-perp2))
        lo,hi=max(0.,along-half),min(l,along+half)
        if lo<=hi:out.append([route.cumulative[i]+lo,route.cumulative[i]+hi])
    merged=[]
    for lo,hi in out:
        if merged and lo<=merged[-1][1]+1e-8:merged[-1][1]=max(hi,merged[-1][1])
        else:merged.append([lo,hi])
    return merged


def projected_disk(route,x,y,radius,corridor):
    """Outer bound on nearest projections of ANY position in a disk.

    If q is within r of p and p's route distance is d, its nearest route
    point is within d+2r of p (triangle inequality). No curvature division.
    """
    rec=projection_record(route,Point(x,y),corridor)
    if rec['reason']:raise ValueError(rec['reason'])
    intervals=circle_route_intervals(route,x,y,rec['distance_m']+2*radius)
    if len(intervals)!=1:raise ValueError('AMBIGUOUS_REAR_BRANCH')
    if intervals[0][0]<=0 or intervals[0][1]>=route.length:raise ValueError('REAR_ENDPOINT_UNCERTAINTY')
    return intervals[0]


def body_cells(route, policy):
    """Each cell stays within one segment, so its nominal tangent is exact."""
    L,W=policy['body_length_max_m'],policy['body_width_max_m']
    angle=math.radians(policy['heading_error_deg'])
    rotation_error=2*math.hypot(L/2,W/2)*math.sin(angle/2)
    cells=[]
    for i,(a,b,l) in enumerate(zip(route.points,route.points[1:],route.lengths)):
        n=math.ceil(l/policy['center_cell_step_m']); half=l/n/2
        tx,ty=(b.x_m-a.x_m)/l,(b.y_m-a.y_m)/l
        for j in range(n):
            u=(j+.5)/n;x=a.x_m+u*(b.x_m-a.x_m);y=a.y_m+u*(b.y_m-a.y_m)
            pad=half+policy['center_lateral_bound_m']+policy['point_pose_error_bound_m']+rotation_error
            # Rear bumper CENTER, not rear-most corner/shortest body distance.
            mean_L=(L+policy['body_length_min_m'])/2
            rx,ry=x-tx*mean_L/2,y-ty*mean_L/2
            radius=half+policy['center_lateral_bound_m']+policy['point_pose_error_bound_m']+(L-policy['body_length_min_m'])/4+L*math.sin(angle/2)
            try:rear=projected_disk(route,rx,ry,radius,policy['corridor_half_width_m'])
            except ValueError:rear=None
            cells.append(dict(s=route.cumulative[i]+u*l,x=x,y=y,tx=tx,ty=ty,
                              hx=L/2+pad,hy=W/2+pad,rear=rear,segment=i))
    return cells


def measure_points(route, points, front_world, identity, policy, cells=None):
    """points={id,world:[x,y,z]}; all values in one sensor/source/world frame."""
    out=dict(valid=False,reason=None,surface_clearance_m=None,gap_interval_m=None,
        gap_m=None,velocity_mps=None,velocity_status='UNOBSERVABLE',follow_ready=False,
        identity=identity,assumptions=policy,raw_support=len(points),adopted_ids=[],
        rejected=[],projections=[],hypotheses=[],scope='CONDITIONAL_OUTER_BODY_ENVELOPE')
    try:
        if identity.get('coordinate_frame')!='project_world_y_left' or not identity.get('route_sha256') or not identity.get('sensor_id'):
            raise ValueError('SOURCE_COORDINATE_ROUTE_IDENTITY')
        if identity.get('source') not in ('sensor','derived') or identity.get('frame')!=identity.get('camera_frame') or identity.get('time')!=identity.get('camera_time'):
            raise ValueError('SOURCE_FRAME_TIME_MISMATCH')
        if not identity.get('valid',False):raise ValueError('INVALID_SOURCE')
        if len(points)>policy['maximum_points'] or len({p['id'] for p in points})!=len(points):raise ValueError('POINT_ID_OR_CAPACITY')
        if any(len(p['world'])!=3 or not all(math.isfinite(v) for v in p['world']) for p in points):raise ValueError('INVALID_COORDINATE')
        front_s,_=unique_projection(route,front_world,max_lateral=policy['corridor_half_width_m'])
        out['ego_front_route_s_m']=front_s
        front_bound=projected_disk(route,front_world.x_m,front_world.y_m,policy['point_pose_error_bound_m'],policy['corridor_half_width_m'])
        usable=[]
        for p in points:
            rec=projection_record(route,Point(*p['world']),policy['corridor_half_width_m'])
            out['projections'].append(dict(point_id=p['id'],**rec))
            if rec['reason'] in ('AMBIGUOUS_ROUTE_BRANCH','ENDPOINT_CLIPPING'):raise ValueError(rec['reason'])
            reason=rec['reason'] or ('NOT_AHEAD' if rec['s']<=front_s else None)
            if reason:out['rejected'].append(dict(point_id=p['id'],reason=reason))
            else:usable.append(dict(p,s=rec['s']))
        out['corridor_support']=len(usable)
        if len(usable)<policy['minimum_support']:raise ValueError('SUPPORT_BELOW_6')
        cells=body_cells(route,policy) if cells is None else cells
        grouped={}
        for cell in cells:
            ids=frozenset(p['id'] for p in usable if
                abs((p['world'][0]-cell['x'])*cell['tx']+(p['world'][1]-cell['y'])*cell['ty'])<=cell['hx'] and
                abs(-(p['world'][0]-cell['x'])*cell['ty']+(p['world'][1]-cell['y'])*cell['tx'])<=cell['hy'])
            if ids:grouped.setdefault(ids,[]).append(cell)
        # Keep maximal compatible sets, not merely the largest-support set.
        maximal=[ids for ids in grouped if not any(ids<other for other in grouped)]
        for ids in sorted(maximal,key=lambda a:sorted(a)):
            cs=grouped[ids];bounds=[c['rear'] for c in cs if c['rear'] is not None]
            out['hypotheses'].append(dict(point_ids=sorted(ids),support=len(ids),
                center_cells=[[c['s'],c['segment']] for c in cs],
                gap_interval_m=([min(b[0] for b in bounds)-front_bound[1],max(b[1] for b in bounds)-front_bound[0]] if bounds else None),
                incomplete_rear_projection=any(c['rear'] is None for c in cs)))
        viable=[h for h in out['hypotheses'] if h['support']>=policy['minimum_support']]
        if not viable:raise ValueError('NO_SINGLE_BODY_SUPPORT_6')
        if len(viable)>1:raise ValueError('MULTIPLE_BODY_HYPOTHESES')
        h=viable[0];ids=set(h['point_ids']);chosen=[p for p in usable if p['id'] in ids]
        residual=[p for p in usable if p['id'] not in ids]
        if any(p['s']<max(p['s'] for p in chosen) for p in residual):raise ValueError('UNRESOLVED_NEARER_SUPPORT')
        # Far small evidence may be excluded only with an explicit residual record.
        out['rejected'] += [dict(point_id=p['id'],reason='SEPARATE_FAR_UNSUPPORTED_HYPOTHESIS') for p in residual]
        out['adopted_ids']=sorted(ids)
        out['surface_clearance_m']=percentile([p['s']-front_s for p in chosen],.1)
        out['gap_interval_m']=h['gap_interval_m']
        if h['incomplete_rear_projection'] or h['gap_interval_m'] is None:raise ValueError('REAR_PROJECTION_UNRESOLVED')
        lo,hi=h['gap_interval_m'];out['interval_width_m']=hi-lo
        if lo<=0:raise ValueError('NONPOSITIVE_LOWER_BOUND')
        if hi-lo>policy['max_interval_width_m']:raise ValueError('INTERVAL_TOO_WIDE')
        out.update(valid=True,reason='CONDITIONAL_ENVELOPE_NOT_IDENTITY_PROOF')
    except ValueError as exc:out['reason']=str(exc)
    return out


def select_candidate(candidates):
    """Nearest interval only if it is strictly separated from every alternative.

    No support ranking or confidence escalation. Equal/overlapping candidates
    remain ambiguous (even if they might be duplicate boxes).
    """
    valid=[c for c in candidates if c['measurement']['valid']]
    blocking=[c for c in candidates if c['measurement']['reason'] in
              ('MULTIPLE_BODY_HYPOTHESES','UNRESOLVED_NEARER_SUPPORT','AMBIGUOUS_ROUTE_BRANCH','INTERVAL_TOO_WIDE','NO_SINGLE_BODY_SUPPORT_6')]
    if blocking:return dict(status='AMBIGUOUS',candidate=None,reason='UNRESOLVED_CANDIDATE_SUPPORT')
    if not valid:return dict(status='INVALID',candidate=None,reason='NO_VALID_INTERVAL')
    wins=[c for c in valid if all(c is o or c['measurement']['gap_interval_m'][1]<o['measurement']['gap_interval_m'][0] for o in valid)]
    if len(wins)!=1:return dict(status='AMBIGUOUS',candidate=None,reason='OVERLAPPING_CANDIDATE_INTERVALS')
    winner=wins[0]
    # A small unsupported *candidate* can also be a nearer obstacle. Do not
    # discard it merely because another bbox reaches six returns.
    for other in candidates:
        m=other['measurement']
        if other is winner or m['valid']:continue
        near=[p['s']-m['ego_front_route_s_m'] for p in m.get('projections',[])
              if p['reason'] is None and p['s']>m['ego_front_route_s_m']]
        if near and min(near)<=winner['measurement']['gap_interval_m'][1]:
            return dict(status='AMBIGUOUS',candidate=None,reason='UNSUPPORTED_NEARER_CANDIDATE')
    return dict(status='SELECTED',candidate=wins[0]['index'],reason='STRICT_NEAREST_DISJOINT_INTERVAL')
