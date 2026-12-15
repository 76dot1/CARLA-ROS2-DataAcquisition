"""Local OpenDRIVE only. No carla.Client, server, model, or actor creation."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.adapters.m3_signal_route import canonical_signal_target
from autonomy.adapters.m3_urban_route import validate_urban_route
from autonomy.route import Route
from autonomy.types import Point


def build(road_map, xodr):
    corridor = [(5, 1, -1), (224, 1, 188), (8, 1, -1)]
    w = road_map.get_waypoint_xodr(5, 1, 65.)
    addresses = []
    for _ in range(400):
        addresses.append(dict(road_id=w.road_id, lane_id=w.lane_id, s=w.s,
                              junction_id=w.junction_id))
        if w.road_id == 8 and w.s <= 3.:
            break
        choices = [n for n in w.next(.5) if (n.road_id,n.lane_id,n.junction_id) in corridor]
        if len(choices) != 1:
            raise ValueError('Candidate path is not uniquely connected')
        w = choices[0]
    else:
        raise ValueError('Endpoint not reached')
    result = canonical_signal_target(road_map, {'route':addresses})
    for i,p in enumerate(result['route']):
        p.update(junction_id=addresses[i]['junction_id'], advance_m=0. if i==0 else .5)
    result.update(map='Town02', status='OFFLINE_CANDIDATE_NOT_ACTUAL_READY',
                  approved_corridor=corridor, turn='LEFT',
                  endpoint_address=[w.road_id,w.lane_id,result['route'][-1]['s']],
                  xodr_sha256=hashlib.sha256(xodr.encode()).hexdigest())
    route = Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in result['route']])
    k = [abs(math.remainder(b['yaw_rad']-a['yaw_rad'],2*math.pi))/d
         for a,b,d in zip(result['route'],result['route'][1:],route.lengths)]
    junction = [i for i,p in enumerate(result['route']) if p['is_junction']]
    # Existing view run body-identity.json; ideal tangent pose, not actual tracking.
    front, rear, half_width = 2.439901828765869, 2.452479839324951, .9183651804924011
    margins=[]
    for i,p in enumerate(result['route']):
        if i<6 or i>len(result['route'])-7:continue
        c,s=math.cos(p['yaw_rad']),math.sin(p['yaw_rad'])
        for x in (-rear,front):
            for y in (-half_width,half_width):
                q=Point(p['x_m']+c*x-s*y,p['y_m']+s*x+c*y)
                pr=route.project(q,hint=i)
                margins.append(p['lane_width_m']/2-abs(pr.lateral))
    visibility=[]
    for gap in (3.,5.,8.,11.):
        angles=[];forward_errors=[];no_rear_corner_in_fov=0
        center_spacing=gap+front+rear
        for i,p in enumerate(result['route']):
            lead_s=route.cumulative[i]+center_spacing
            if lead_s>route.length:continue
            if not (route.cumulative[junction[0]]-center_spacing <= route.cumulative[i]
                    <=route.cumulative[junction[-1]]):continue
            q=route.at(lead_s);a=route.at(max(0,lead_s-.05));b=route.at(min(route.length,lead_s+.05))
            lyaw=math.atan2(b.y_m-a.y_m,b.x_m-a.x_m)
            # Rear center point, radar mount front+.1, ego frame. No GT estimator input.
            dx=q.x_m-rear*math.cos(lyaw)-p['x_m'];dy=q.y_m-rear*math.sin(lyaw)-p['y_m']
            c,s=math.cos(p['yaw_rad']),math.sin(p['yaw_rad'])
            longitudinal=c*dx+s*dy; lateral=-s*dx+c*dy
            angles.append(abs(math.degrees(math.atan2(lateral,longitudinal-front-.1))))
            corner_angles=[]
            for offset in (-half_width,half_width):
                cx=dx-math.sin(lyaw)*offset;cy=dy+math.cos(lyaw)*offset
                corner_angles.append(abs(math.degrees(math.atan2(-s*cx+c*cy,c*cx+s*cy-front-.1))))
            no_rear_corner_in_fov+=min(corner_angles)>15
            forward_errors.append(longitudinal-front-gap)
        visibility.append(dict(assumed_path_bumper_gap_m=gap, samples=len(angles),
            rear_center_max_abs_azimuth_deg=max(angles),
            outside_radar_half_fov_count=sum(v>15 for v in angles),
            both_rear_corners_outside_radar_count=no_rear_corner_in_fov,
            forward_minus_path_gap_min_m=min(forward_errors),
            forward_minus_path_gap_max_m=max(forward_errors)))
    tree=ET.fromstring(xodr)
    signals=[]
    for road,ident in ((5,'467'),(8,'461')):
        node=tree.find(f"road[@id='{road}']/signals/signal[@id='{ident}']")
        signals.append(dict(xodr_signal_id=ident,road_id=road,lane_id=1,
            landmark_s=float(node.get('s')), stop_route_s=None,lamp_world_points=None,
            actor_id=None, binding='REQUIRES_FRESH_STATIC_ACTOR_AND_STOP_GEOMETRY',
            note='XODR landmark s is NOT an actor stop boundary'))
    result['signals']=signals
    result['analysis']=dict(length_m=route.length, max_curvature_per_m=max(k),
        min_radius_m=1/max(k),junction_route_s=[route.cumulative[junction[0]],route.cumulative[junction[-1]]],
        heading_change_deg=math.degrees(math.remainder(result['route'][-1]['yaw_rad']-result['route'][0]['yaw_rad'],2*math.pi)),
        ideal_body_envelope_min_margin_m=min(margins), body_assumption=[front,rear,half_width],
        radar_visibility=visibility)
    result['speed_plan']=dict(straight_mps=20/3.6, lateral_acceleration_design_mps2=1.0,
        turn_candidate_mps=math.sqrt(1/max(k)),profile_deceleration_mps2=1.5,
        status='DESIGN_VALUES_NOT_ACTUAL_VALIDATED', thirty_kmh_enabled=False)
    return result


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--xodr',required=True)
    parser.add_argument('--output',required=True);args=parser.parse_args()
    import carla
    text=Path(args.xodr).read_text();road_map=carla.Map('Town02-local',text)
    result=build(road_map,text);out=Path(args.output)
    with out.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
    gate=validate_urban_route(road_map,json.loads(out.read_text()))
    print(json.dumps(dict(gate=gate,analysis=result['analysis'],signals=result['signals']),indent=2))


if __name__=='__main__':main()
