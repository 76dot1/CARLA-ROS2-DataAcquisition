"""Installed Town02 map only; no CARLA client, actors, world, or ticks."""
from pathlib import Path
import hashlib
import json
import math
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace as NS

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
os.chdir(ROOT)
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'tests')]
temp=OUT/'geometry-temp';temp.mkdir(exist_ok=False)
tempfile.tempdir=str(temp)
for key in ('TEMP','TMP','TMPDIR'):os.environ[key]=str(temp)
XODR=Path('D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr')
os.environ['URBAN_XODR']=str(XODR)
import carla
def forbidden_client(*args,**kwargs):raise RuntimeError('RPC_PROHIBITED_IN_LOCAL_MAP_PRECHECK')
carla.Client=forbidden_client
from autonomy.adapters.m3_urban_ego import UrbanEgoAdapter
from autonomy.adapters.m3_urban_route import validate_urban_route
from autonomy.m3_urban_ego import route_from,bind_geometry

doc=json.loads(Path('config/m3_urban_town02_candidate.json').read_text())
plan=json.loads(Path('config/m3_urban_ego_endpoint_pi_release.json').read_text())
ref=json.loads(Path('config/m3_urban_signal_reference.json').read_text())['signals']
route=route_from(doc)
data=XODR.read_text()
assert hashlib.sha256(data.encode()).hexdigest()==doc['xodr_sha256']
road_map=carla.Map('Town02-installed-offline',data)
gate=validate_urban_route(road_map,doc)
bound=bind_geometry(doc,ref,[dict(r,actor_id=900+i,group_ids=[900+i]) for i,r in enumerate(ref)])
front,rear,half_width=doc['analysis']['body_assumption']
adapter=object.__new__(UrbanEgoAdapter)
adapter.document=doc;adapter.route=route;adapter._road_map=road_map;adapter._carla=carla
class Box:
    vertices=[]
    def get_world_vertices(self,transform):return self.vertices
box=Box();adapter._vehicle=NS(bounding_box=box,get_transform=lambda:None)

def pose_check(s, lateral=0., yaw_delta=0.):
    position=route.at(s)
    projection=route.project(position,len(route.lengths)-1 if s>route.length-10 else 0)
    if s>=route.length-10:yaw=doc['route'][-1]['yaw_rad']
    else:
        projection=min((route.project(position,i) for i in range(len(route.lengths))),key=lambda p:p.distance)
        yaw=doc['route'][projection.segment]['yaw_rad']
    x,y=position.x_m,position.y_m
    if s>route.length:x+=(s-route.length)*math.cos(yaw);y+=(s-route.length)*math.sin(yaw)
    x-=lateral*math.sin(yaw);y+=lateral*math.cos(yaw)
    yaw+=yaw_delta
    vertices=[];road_keys=[]
    for dx in (-rear,front):
        for dy in (-half_width,half_width):
            for z in (0.,1.):
                vx=x+dx*math.cos(yaw)-dy*math.sin(yaw)
                vy=y+dx*math.sin(yaw)+dy*math.cos(yaw)
                v=carla.Location(x=vx,y=-vy,z=z);vertices.append(v)
                w=road_map.get_waypoint(v,project_to_road=True,lane_type=carla.LaneType.Driving)
                road_keys.append(None if w is None else [w.road_id,w.lane_id,w.junction_id])
    box.vertices=vertices
    margin=adapter.lane_margin()
    return dict(origin_progress_m=s,endpoint_remaining_m=route.length-s,lateral_m=lateral,yaw_delta_rad=yaw_delta,
                center=[x,y],front_progress_m=s+front,rear_progress_m=s-rear,
                corner_road_keys=road_keys,whole_body_margin_m=margin,approved=margin>=0)

poses=[pose_check(s) for s in route.cumulative]
approach=[pose_check(route.length-10+i*.1) for i in range(106)]
terminal=[pose_check(route.length+offset,lateral,math.radians(yaw))
          for offset in (-.5,-.25,0.,.25,.5) for lateral in (0.,-.25,.25) for yaw in (0.,-3.,3.)]
nominal=pose_check(route.length-.25)
end=doc['route'][-1]
w=road_map.get_waypoint_xodr(end['road_id'],end['lane_id'],end['s'])
ahead=[]
for distance in (0.,.25,.5,1.,2.,3.,4.,5.):
    successors=[w] if distance==0 else w.next(distance)
    ahead.append(dict(distance_from_endpoint_origin_m=distance,waypoints=[dict(road_id=n.road_id,lane_id=n.lane_id,junction_id=n.junction_id,is_junction=n.is_junction,s=n.s) for n in successors]))
with (OUT/'installed-map-test.log').open('x',encoding='utf-8') as log:
    result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_m3_urban_ego.BindingTests.test_live_prepare_validator_and_junction_whole_body'))
receipt=dict(scope='INSTALLED_MAP_GEOMETRY_ONLY_NO_RPC',actual_count=0,client_calls=0,xodr_sha256=doc['xodr_sha256'],
    route_gate=gate,points=len(route.points),length_m=route.length,approved_corridor=doc['approved_corridor'],
    endpoint=end,body_local_extents_m=dict(front=front,rear=rear,half_width=half_width,length=front+rear),
    signals=[{k:b[k] for k in ('identity','activate_s','stop_s')} for b in bound],
    B_stop_to_endpoint_origin_m=route.length-bound[1]['stop_s'],
    B_red_stopped_origin_to_endpoint_m=route.length-(bound[1]['stop_s']-2.-front),
    nominal_endpoint=nominal,nominal_rear_clearance_past_B_m=nominal['rear_progress_m']-bound[1]['stop_s'],
    all_centerline_poses_approved=all(p['approved'] for p in poses),min_centerline_body_margin_m=min(p['whole_body_margin_m'] for p in poses),
    approach=approach,endpoint_envelope=terminal,endpoint_successors=ahead,
    installed_map_test=dict(total=result.testsRun,failures=len(result.failures),errors=len(result.errors),skips=len(result.skipped),success=result.wasSuccessful()))
receipt['status']='PASS_STATIC_NOMINAL_GEOMETRY' if result.wasSuccessful() and nominal['approved'] and receipt['all_centerline_poses_approved'] and receipt['nominal_rear_clearance_past_B_m']>0 else 'BLOCKED_PRECHECK'
receipt['limits']='Static geometry only. Some tolerance-edge poses may be rejected by unchanged whole-body supervisor; no dynamic stop guarantee.'
(OUT/'geometry-precheck.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in receipt.items() if k not in ('approach','endpoint_envelope','endpoint_successors')},ensure_ascii=False,indent=2))
print('TOLERANCE_ENVELOPE_REJECTED',sum(not p['approved'] for p in terminal),'/',len(terminal))
print('NEXT_WAYPOINTS',json.dumps(ahead,ensure_ascii=False))
sys.exit(0 if receipt['status'].startswith('PASS') else 1)
