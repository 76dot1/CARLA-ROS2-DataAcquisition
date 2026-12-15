"""Static map boundary: no vehicles, sensors, ticks or settings writers."""
import math
from dataclasses import asdict
from .m1_session_adapter import SessionObserver, validate_snapshot
from .m2_shadow_adapter import write_json
from ..curve_smoke import geometry, eligible
from ..sensor_coordinates import MapGeoReference, PROFILE


def point(w):
    t=w.transform
    return dict(x_m=t.location.x,y_m=-t.location.y,z_m=t.location.z,
        yaw_rad=-math.radians(t.rotation.yaw),pitch_deg=t.rotation.pitch,
        road_id=w.road_id,lane_id=w.lane_id,s=w.s,lane_width_m=w.lane_width,is_junction=w.is_junction)


def transform(p, spawn=False):
    return dict(location=dict(x=p['x_m'],y=-p['y_m'],z=p['z_m']+(.5 if spawn else 0)),
                rotation=dict(pitch=0,roll=0,yaw=-math.degrees(p['yaw_rad'])))


def survey(host, output):
    import carla
    output.mkdir(parents=True,exist_ok=False)
    obs=SessionObserver();first=obs.snapshot(host);write_json(output/'fresh.json',first)
    validate_snapshot(first,expected_map=first['map'])
    if first['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected baseline delta')
    client=carla.Client(host,2000);client.set_timeout(60)
    world=client.get_world()
    if first['map']!='Town04':world=client.load_world('Town04')  # Exactly one explicit load; no repair.
    after=SessionObserver().snapshot(host);write_json(output/'town04.json',after)
    validate_snapshot(after,expected_map='Town04')
    if after['settings']['fixed_delta_seconds'] is not None:raise ValueError('Unexpected Town04 delta')
    road=world.get_map();geo=MapGeoReference.from_opendrive(road.to_opendrive(),map_id=road.name,projection=PROFILE)
    topology=road.get_topology()
    write_json(output/'topology.json',[[point(a),point(b)] for a,b in topology])
    stops=[]
    for s in world.get_actors().filter('traffic.traffic_light*'):stops.extend(s.get_stop_waypoints())
    seeds=sorted(road.generate_waypoints(20.),key=lambda w:(w.road_id,w.lane_id,w.s))
    all_candidates=[]
    for start in seeds:
        if start.is_junction or start.lane_type!=carla.LaneType.Driving:continue
        lane=(start.road_id,start.lane_id)
        # Twenty-metre boundary buffers must have a unique, continuous lane path too.
        prev=start.previous(20.)
        if len(prev)!=1 or prev[0].is_junction or (prev[0].road_id,prev[0].lane_id)!=lane:continue
        route=[start];valid=True
        for _ in range(60):
            nxt=route[-1].next(2.)
            if len(nxt)!=1 or nxt[0].is_junction or (nxt[0].road_id,nxt[0].lane_id)!=lane:
                valid=False;break
            route.append(nxt[0])
        if not valid:continue
        nxt=route[-1].next(20.)
        if len(nxt)!=1 or nxt[0].is_junction or (nxt[0].road_id,nxt[0].lane_id)!=lane:continue
        pts=[point(w) for w in route]
        if not eligible(pts):continue
        distance=min((w.transform.location.distance(s.transform.location) for w in route for s in stops),default=None)
        if distance is not None and distance<20:continue
        # Static map geolocation roundtrip, never dynamic ego calibration.
        cross=[]
        for w in (route[0],route[len(route)//2],route[-1]):
            loc=w.transform.location;g=road.transform_to_geolocation(loc);p=geo.to_project(g.latitude,g.longitude,g.altitude)
            cross.append(dict(latitude=g.latitude,longitude=g.longitude,altitude=g.altitude,
                position_error_m=math.dist((p.x_m,p.y_m,p.z_m),(loc.x,-loc.y,loc.z))))
        if max(x['position_error_m'] for x in cross)>1e-4:raise ValueError('Static coordinate crosscheck failed')
        all_candidates.append(dict(**geometry(pts),route=pts,start=transform(pts[0],True),end=transform(pts[-1]),
            start_yaw_deg=-math.degrees(pts[0]['yaw_rad']),end_yaw_deg=-math.degrees(pts[-1]['yaw_rad']),
            unique_successor=True,boundary_buffer_m=20,signal_stop_distance_min_m=distance,static_geo_crosscheck=cross))
    # Before outcomes: prefer lowest peak curvature, then heading nearest45deg, then canonical order.
    all_candidates.sort(key=lambda x:(x['max_curvature_per_m'],abs(x['heading_total_deg']-45),x['lanes'],x['route'][0]['s']))
    selected=[]
    for candidate in all_candidates:
        if any(candidate['lanes']==x['lanes'] for x in selected):continue
        selected.append(candidate)
        if len(selected)==3:break
    write_json(output/'candidates.json',dict(eligible_count=len(all_candidates),compared=selected,
        selection_policy='minimum peak curvature; nearest45deg; road/lane/s tie break',georeference=asdict(geo),
        candidate_rules='120m centerline;25..120deg;curvature<=.02;single road/lane;nonjunction;unique next;20m buffer'))
    if len(selected)<2:raise ValueError('Fewer than two eligible curve candidates; no actuation')
    chosen=selected[0]
    config=dict(map='Town04',blueprint='vehicle.lincoln.mkz_2020',dt=.05,cruise_speed_mps=20/3.6,
                initial_speed_mps=0,route=chosen['route'],selection=chosen,source='static CARLA lane centerline')
    write_json(output/'selected-route.json',config)
    return dict(candidate_count=len(selected),selected={k:v for k,v in chosen.items() if k!='route'})
