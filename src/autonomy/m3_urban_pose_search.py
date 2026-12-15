"""Bounded diagnostic lattice: common pose witnesses, NEVER certified bounds.

No target identity/GT input. Continuous unsearched poses and support subsets
retain the original envelope. Width upper-bound evaluation is monotone for
containment and rear-center position; no silhouette/surface constraint added.
"""
import math
import time
from .types import Point
from .m3_urban_measurement import unique_projection
from .m3_urban_points import projected_disk


def linspace(lo,hi,n):
    return [lo+(hi-lo)*i/(n-1) for i in range(n)]


def residuals(points,center,yaw,length,width):
    """Euclidean distance to ONE common closed planar rectangle."""
    c,s=math.cos(yaw),math.sin(yaw)
    out=[]
    for p in points:
        x,y=p['world'][:2];dx,dy=x-center[0],y-center[1]
        longitudinal=c*dx+s*dy;lateral=-s*dx+c*dy
        out.append(dict(point_id=p['id'],longitudinal_m=longitudinal,lateral_m=lateral,
            residual_m=math.hypot(max(abs(longitudinal)-length/2,0.),max(abs(lateral)-width/2,0.))))
    return out


def pose_witness(route,points,center,yaw,length,width,front_s,offset,heading_delta,center_s):
    r=residuals(points,center,yaw,length,width)
    rear=[center[0]-length/2*math.cos(yaw),center[1]-length/2*math.sin(yaw)]
    rear_s,_=unique_projection(route,Point(*rear))
    return dict(center_world_xy_m=list(center),center_route_s_m=center_s,lateral_offset_m=offset,
        yaw_rad=yaw,heading_delta_deg=math.degrees(heading_delta),length_m=length,width_m=width,
        residuals=r,max_residual_m=max(p['residual_m'] for p in r),rear_center_world_xy_m=rear,
        rear_route_s_m=rear_s,rear_gap_m=rear_s-front_s)


def search(route,candidate,policy,budget,cells,clock=time.monotonic,front_world=None):
    start=clock();m=candidate['measurement'];front_s=m.get('ego_front_route_s_m')
    out=dict(status='NOT_SEARCHED',original_interval_m=m.get('gap_interval_m'),
        retained_outer_interval_m=m.get('gap_interval_m'),hypotheses=[],evaluations=0,feasible_poses=0,
        numerical_range_m=None,common_cell_disk_range_m=None,numerical_plus_ego_outer_m=None,
        certified=False,selector_eligible=False,unsearched_continuous=True,unsearched_support_subsets=True,
        termination='GRID_COMPLETE_NOT_CONTINUOUS_COMPLETE',grid_budget=budget)
    if not m.get('hypotheses') or front_s is None:
        out.update(status='INSUFFICIENT_SUPPORT_OR_INVALID_SOURCE',elapsed_s=clock()-start);return out
    cellmap={(c['s'],c['segment']):c for c in cells}
    offsets=linspace(-policy['center_lateral_bound_m'],policy['center_lateral_bound_m'],budget['lateral_samples'])
    deltas=linspace(-math.radians(policy['heading_error_deg']),math.radians(policy['heading_error_deg']),budget['heading_samples'])
    lengths=linspace(policy['body_length_min_m'],policy['body_length_max_m'],budget['length_samples'])
    allpoints={p['id']:p for p in candidate['world_points']}
    extremes=[];disk_bounds=[];total_grid=0;halt=False
    for h in m['hypotheses']:
        if h['support']<policy['minimum_support']:
            out['hypotheses'].append(dict(point_ids=h['point_ids'],status='SUPPORT_LT6_RETAINED'));continue
        ps=[allpoints[i] for i in h['point_ids']]
        hgrid=len(h['center_cells'])*len(offsets)*len(deltas)*len(lengths);total_grid+=hgrid
        hr=dict(point_ids=h['point_ids'],grid_total=hgrid,evaluated=0,feasible=0,extremes=None,
                no_witness_does_not_prove_infeasible=True)
        low=high=None;goodcells=set()
        for key in h['center_cells']:
            cell=cellmap[tuple(key)];base=math.atan2(cell['ty'],cell['tx'])
            for offset in offsets:
                center=(cell['x']-offset*cell['ty'],cell['y']+offset*cell['tx'])
                for delta in deltas:
                    for length in lengths:
                        if out['evaluations']>=budget['max_pose_evaluations_per_candidate'] or clock()-start>=budget['max_seconds_per_candidate']:
                            halt=True;out['termination']='BUDGET_EXHAUSTED';break
                        out['evaluations']+=1;hr['evaluated']+=1
                        r=residuals(ps,center,base+delta,length,policy['body_width_max_m'])
                        if max(p['residual_m'] for p in r)>policy['point_pose_error_bound_m']:continue
                        try:w=pose_witness(route,ps,center,base+delta,length,policy['body_width_max_m'],front_s,offset,delta,cell['s'])
                        except ValueError:
                            hr['unresolved_projection_count']=hr.get('unresolved_projection_count',0)+1;continue
                        out['feasible_poses']+=1;hr['feasible']+=1;goodcells.add(tuple(key))
                        if low is None or w['rear_gap_m']<low['rear_gap_m']:low=w
                        if high is None or w['rear_gap_m']>high['rear_gap_m']:high=w
                    if halt:break
                if halt:break
            if halt:break
        if low:
            hr['extremes']=[low,high];extremes.extend([low,high])
            # B diagnostic retains old disk only for sampled cells with a
            # verified common pose. It is NOT an outer bound for unsearched cells.
            for key in goodcells:
                bound=cellmap[key]['rear']
                if bound:disk_bounds.append([bound[0]-front_s,bound[1]-front_s])
        hr['remaining_grid']=hgrid-hr['evaluated'];out['hypotheses'].append(hr)
        if halt:break
    out['remaining_grid_known']=total_grid-out['evaluations']
    out['hypotheses_after_budget_unvisited']=max(0,len(m['hypotheses'])-len(out['hypotheses']))
    if extremes:
        lo=min(extremes,key=lambda w:w['rear_gap_m']);hi=max(extremes,key=lambda w:w['rear_gap_m'])
        out.update(status='FEASIBLE_WITNESSES_NOT_GLOBAL_BOUND',numerical_range_m=[lo['rear_gap_m'],hi['rear_gap_m']],extremes=[lo,hi])
        if disk_bounds:out['common_cell_disk_range_m']=[min(b[0] for b in disk_bounds),max(b[1] for b in disk_bounds)]
        # Existing A pads ego front by <= disk projected bound; direct witnesses
        # above refer to nominal sensor ego. Keep these different quantities apart.
        if front_world is not None:
            fb=projected_disk(route,front_world.x_m,front_world.y_m,policy['point_pose_error_bound_m'],policy['corridor_half_width_m'])
            out['numerical_plus_ego_outer_m']=[lo['rear_gap_m']-(fb[1]-front_s),hi['rear_gap_m']+(front_s-fb[0])]
            if out['common_cell_disk_range_m']:
                out['common_cell_disk_range_m'][0]-=fb[1]-front_s
                out['common_cell_disk_range_m'][1]+=front_s-fb[0]
    else:out['status']='NO_WITNESS_FOUND_NOT_INFEASIBLE'
    out['elapsed_s']=clock()-start
    return out
