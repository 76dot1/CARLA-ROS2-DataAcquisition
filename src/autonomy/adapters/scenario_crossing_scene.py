"""SR-owned crossing scene configuration and independent safety/evaluation only.

No sensor packets, perception association, Controller, tick or apply_control.
The legacy 'lead' role identifies the one borrowed SR target; no stationary lead
is left in the scene to substitute for the moving target's sensor evidence.
"""
import copy
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET

CONFIG='config/scenarios/m4_moving_crossing.json'


def load(root):
    c=json.loads((Path(root)/CONFIG).read_text(encoding='utf8'))
    if (c['profile']!='moving_crossing_stop_v1' or c['map']!='Town02' or c['road_id']!=12
            or c['allowed_target_lanes']!=[-1,1] or c['target_speed_mps']!=1.
            or c['maximum_speed_mps']!=10/3.6 or c['max_requests']!=40
            or c['ego_speed_limit_mps']!=.2 or c['movement_start_parameter']!='projectCrossingMove'):
        raise ValueError('MOVING_SCENE_CONTRACT')
    for k in ('carla_x_m','carla_y_m','carla_yaw_rad'):
        if not math.isfinite(c[k]):raise ValueError('MOVING_SCENE_NONFINITE')
    return c


def configure_xosc(tree,root):
    c=load(root)
    if [x.get('name') for x in tree.findall('.//Entities/ScenarioObject')]!=['hero','lead']:
        raise ValueError('EXACTLY_ONE_CROSSING_TARGET_REQUIRED')
    private=tree.find(".//Init/Actions/Private[@entityRef='lead']")
    pose=private.find('.//WorldPosition')
    for key,field in (('x','carla_x_m'),('y','carla_y_m'),('h','carla_yaw_rad')):pose.set(key,str(c[field]))
    if private.find('.//AbsoluteTargetSpeed').get('value')!='0':raise ValueError('TARGET_MUST_START_STOPPED')
    event=tree.find('.//Story/Act/ManeuverGroup/Maneuver/Event')
    action=event.find('.//SpeedAction')
    action.find('SpeedActionDynamics').set('value','10000')
    action.find('SpeedActionTarget/AbsoluteTargetSpeed').set('value',str(c['target_speed_mps']))
    trigger=event.find('.//ByValueCondition')
    if len(trigger)!=1 or trigger[0].tag!='ParameterCondition':raise ValueError('MOVING_EVENT_NOT_HELD')
    trigger[0].set('parameterRef',c['movement_start_parameter'])
    ET.SubElement(tree.find('ParameterDeclarations'),'ParameterDeclaration',
        name=c['movement_start_parameter'],parameterType='integer',value='0')
    tree.find('FileHeader').set('description','CARLA:M4Town02MovingCrossing_STOP_ONLY')


def preparation_config(root,base):
    c=load(root);out=copy.deepcopy(base)
    for field in ('carla_x_m','carla_y_m','carla_yaw_rad'):out['actors']['lead'][field]=c[field]
    return out


def target_inside_road(actor,state,road_map,api,c):
    for vertex in actor.bounding_box.get_world_vertices(state.get_transform()):
        if not all(math.isfinite(v) for v in (vertex.x,vertex.y,vertex.z)):return False
        wp=road_map.get_waypoint(vertex,project_to_road=True,lane_type=api.LaneType.Driving)
        if wp is None or wp.is_junction or wp.road_id!=c['road_id'] or wp.lane_id not in c['allowed_target_lanes']:return False
        center=wp.transform.location;angle=math.radians(wp.transform.rotation.yaw)
        if abs(-math.sin(angle)*(vertex.x-center.x)+math.cos(angle)*(vertex.y-center.y))>wp.lane_width/2:return False
    return True


def motion_record(clock,gap,inside):
    return dict(frame=clock.frame,timestamp_s=clock.timestamp_s,
        target_xyz_m=gap['lead_transform']['location_m'],target_yaw_deg=gap['lead_transform']['rotation_deg'][1],
        target_speed_mps=gap['lead_gt_speed_mps'],ego_speed_mps=gap['ego_gt_speed_mps'],
        gap_m=gap['longitudinal_gt_gap_m'],target_inside_road=inside,
        role='GROUND_TRUTH_SCENE_SAFETY_AND_EVALUATION_ONLY')


def safety_errors(row,c):
    x,y,z=row['target_xyz_m']
    angle=math.atan2(math.sin(math.radians(row['target_yaw_deg'])-c['carla_yaw_rad']),
                     math.cos(math.radians(row['target_yaw_deg'])-c['carla_yaw_rad']))
    good=(all(math.isfinite(v) for v in (x,y,z,row['target_speed_mps'],row['ego_speed_mps'],angle))
        and c['target_center_x_bounds_m'][0]<=x<=c['target_center_x_bounds_m'][1]
        and c['target_center_y_bounds_m'][0]<=y<=c['target_center_y_bounds_m'][1]
        and abs(angle)<=.05 and row['target_inside_road'] is True
        and row['target_speed_mps']<=c['maximum_speed_mps'] and row['ego_speed_mps']<=c['ego_speed_limit_mps'])
    return [] if good else ['MOVING_TARGET_OR_STATIONARY_EGO_SAFETY_BOUND']


def summary(rows,c):
    distinct={r['frame']:r for r in rows};ordered=[distinct[k] for k in sorted(distinct)]
    displacement=math.dist(ordered[0]['target_xyz_m'][:2],ordered[-1]['target_xyz_m'][:2]) if ordered else 0.
    maximum=max((r['target_speed_mps'] for r in ordered),default=0.)
    return dict(status='PASS' if len(ordered)>=3 and displacement>=c['minimum_evaluation_displacement_m']
        and maximum>0 and all(not safety_errors(r,c) for r in ordered) else 'NOT_PASSED',
        samples=ordered,displacement_m=displacement,max_target_speed_mps=maximum,
        role='INDEPENDENT_GT_EVALUATION_NOT_SENSOR_IDENTITY')
