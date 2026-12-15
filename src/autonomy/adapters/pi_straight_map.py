"""Local Map-only geometry. No Client creation, world or actor access here."""
import hashlib
import math
import xml.etree.ElementTree as ET
from ..m3_urban import curvature_profile
from ..m3_urban_ego import route_from
from .route_map_validation import validate_route_map


def waypoint_data(w):
    t=w.transform
    return dict(x_m=t.location.x,y_m=-t.location.y,z_m=t.location.z,
        yaw_rad=-math.radians(t.rotation.yaw),road_id=w.road_id,lane_id=w.lane_id,
        section_id=w.section_id,junction_id=w.junction_id,lane_width_m=w.lane_width,s=w.s)


def build_document(road_map, xodr, body_corners):
    # Fixed candidate, chosen before actual results; no adaptive route length.
    points=[waypoint_data(road_map.get_waypoint_xodr(12,-1,25+i*.5)) for i in range(241)]
    return dict(schema_version=1,map='Town02',xodr_sha256=hashlib.sha256(xodr.encode()).hexdigest(),
        route=points,approved_corridor=[[12,-1,0,-1]],
        analysis=dict(junction_route_s=[-2.,-1.]),
        body_corners_carla=body_corners,body_source='saved Urban endpoint-01/front/config.json; LIVE_RECHECK_REQUIRED',
        absence_basis='road12 has zero signal/signalReference; entire route interior to non-junction lane',
        live_status='LIVE_PRECHECK_REQUIRED')


def validate_geometry(road_map, document, location_factory, xodr, stops=()):
    if hashlib.sha256(xodr.encode()).hexdigest()!=document['xodr_sha256']:
        raise ValueError('STRAIGHT_MAP_HASH')
    if document['approved_corridor']!=[[12,-1,0,-1]]:
        raise ValueError('STRAIGHT_CORRIDOR')
    road=ET.fromstring(xodr).find("road[@id='12']")
    if road is None or road.attrib['junction']!='-1' or list(road.findall('./signals/*')):
        raise ValueError('STATIC_SIGNAL_OR_JUNCTION')
    points=document['route']
    if len(points)!=241 or any((p['road_id'],p['lane_id'],p['section_id'],p['junction_id'])!=(12,-1,0,-1)
            or abs(p['s']-(25+i*.5))>1e-6 for i,p in enumerate(points)):
        raise ValueError('STRAIGHT_CANONICAL_ADDRESSES')
    validate_route_map(road_map,points,location_factory,stops)
    route=route_from(document);caps=curvature_profile(route,[p['yaw_rad'] for p in points])
    if min(caps)<20/3.6-1e-9:raise ValueError('CURVATURE_INTERFERENCE')
    corners=document['body_corners_carla']
    if len(corners)!=8 or any(len(p)!=3 or not all(math.isfinite(v) for v in p) for p in corners):
        raise ValueError('BODY_CORNERS')
    margins=[];previous=None;heading=[];slopes=[]
    # Dense 0.25m canonical sampling, each complete body; live actor remains separate.
    for i in range(481):
        w=road_map.get_waypoint_xodr(12,-1,25+i*.25)
        if w is None or w.is_junction or w.section_id!=0:raise ValueError('DENSE_CORRIDOR')
        p=waypoint_data(w);yaw=p['yaw_rad'];heading.append(yaw)
        if previous:
            nxt=previous.next(.25)
            if not any(n.road_id==12 and n.lane_id==-1 and abs(n.s-w.s)<1e-5 for n in nxt):
                raise ValueError('LANE_CONNECTIVITY')
            slopes.append(abs(w.transform.location.z-previous.transform.location.z)/.25)
        previous=w
        for x,carla_y,z in corners:
            y=-carla_y
            loc=location_factory(x=p['x_m']+x*math.cos(yaw)-y*math.sin(yaw),
                y=-(p['y_m']+x*math.sin(yaw)+y*math.cos(yaw)),z=p['z_m']+z)
            v=road_map.get_waypoint(loc,project_to_road=True)
            if v is None or (v.road_id,v.lane_id,v.section_id,v.junction_id)!=(12,-1,0,-1):
                raise ValueError('BODY_OUTSIDE_CORRIDOR')
            t=v.transform;a=math.radians(t.rotation.yaw)
            lateral=abs(-math.sin(a)*(loc.x-t.location.x)+math.cos(a)*(loc.y-t.location.y))
            margins.append(v.lane_width/2-lateral)
    if min(margins)<.4:raise ValueError('STATIC_BODY_MARGIN')
    turn=sum(abs(math.remainder(b-a,2*math.pi)) for a,b in zip(heading,heading[1:]))
    return dict(status='PASS_STATIC_ONLY',road=12,lane=-1,section=0,junction=-1,
        canonical_s=[25.,145.],points=len(points),length_m=route.length,
        min_whole_body_margin_m=min(margins),max_abs_grade=max(slopes),z_range_m=max(p['z_m'] for p in points)-min(p['z_m'] for p in points),
        heading_total_variation_deg=math.degrees(turn),min_curve_cap_mps=min(caps),
        endpoint_cap_start_m=route.length-(.25+(20/3.6)**2/3),
        spatial_end_remaining_m=route.length-40.1,
        rear_road_start_clearance_m=25+min(p[0] for p in corners),
        front_road_end_clearance_m=float(road.attrib['length'])-145-max(p[0] for p in corners),
        live_stop_waypoints_checked=len(stops),live_status='LIVE_PRECHECK_REQUIRED')
