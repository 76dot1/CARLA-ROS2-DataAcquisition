"""Offline CARLA Map geometry analysis. No Client, world, actors, ticks or settings."""
from pathlib import Path
import csv,json,math,hashlib,statistics,sys,importlib.metadata,xml.etree.ElementTree as ET
import carla
BASE=Path('results/curve');OUT=BASE/'curve-20260921-map-analysis'
route=json.loads((BASE/'curve-20260921-Town04-survey/selected-route.json').read_text())['route']
prior=json.loads((BASE/'curve-20260921-Town04-N0-01/map-mismatch-diagnosis.json').read_text())['checks']
asset=Path('/mnt/d/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town04.xodr');xml=asset.read_text()
m=carla.Map('Town04',xml)
def wrap(x):return (x+180)%360-180
def dist(a,b):return math.sqrt(sum((a[k]-b[k])**2 for k in ('x','y','z')))
def loc(p):return dict(x=p.x,y=p.y,z=p.z)
def stats(a):
 a=sorted(a);p=.95*(len(a)-1);l=int(p);h=math.ceil(p)
 return dict(count=len(a),mean=statistics.mean(a),p95=a[l]+(a[h]-a[l])*(p-l),max=max(a))
road=ET.fromstring(xml).find("road[@id='45']")
geometries=[dict(s=float(g.attrib['s']),length=float(g.attrib['length']),kind=list(g)[0].tag,parameters=list(g)[0].attrib) for g in road.findall('planView/geometry')]
rows=[]
for idx,p in enumerate(route):
 source=dict(x=p['x_m'],y=-p['y_m'],z=p['z_m']);source_yaw=-math.degrees(p['yaw_rad'])
 q=m.get_waypoint(carla.Location(**source),project_to_road=False)
 assert q is not None
 t=q.transform;target=loc(t.location);theta=math.radians(t.rotation.yaw)
 dx,dy,dz=[target[k]-source[k] for k in ('x','y','z')]
 a=dx*math.cos(theta)+dy*math.sin(theta);cross=-dx*math.sin(theta)+dy*math.cos(theta)
 canon=m.get_waypoint_xodr(p['road_id'],p['lane_id'],p['s'])
 nearby=canon.next(.1)[0]
 curvature=abs(math.radians(wrap(nearby.transform.rotation.yaw-canon.transform.rotation.yaw)))/nearby.transform.location.distance(canon.transform.location)
 match=dist(target,prior[idx]['location'])
 g=next(g for g in reversed(geometries) if p['s']>=g['s'])
 row=dict(index=idx,source_s=p['s'],query_s=q.s,delta_s=q.s-p['s'],road_id=q.road_id,lane_id=q.lane_id,
  expected_road_id=p['road_id'],expected_lane_id=p['lane_id'],junction=q.is_junction,source_x=source['x'],source_y=source['y'],source_z=source['z'],query_x=target['x'],query_y=target['y'],query_z=target['z'],
  dx_m=dx,dy_m=dy,dz_m=dz,euclidean_xy_m=math.hypot(dx,dy),euclidean_xyz_m=math.sqrt(dx*dx+dy*dy+dz*dz),
  along_m=a,cross_m=cross,abs_along_m=abs(a),abs_cross_m=abs(cross),route_yaw_deg=source_yaw,waypoint_yaw_deg=t.rotation.yaw,
  heading_difference_deg=wrap(t.rotation.yaw-source_yaw),abs_heading_difference_deg=abs(wrap(t.rotation.yaw-source_yaw)),
  curvature_per_m=curvature,reference_geometry=g['kind'],original_query_reproduction_error_m=match,
  xodr_address_position_error_m=dist(loc(canon.transform.location),source),xodr_address_yaw_error_deg=abs(wrap(canon.transform.rotation.yaw-source_yaw)),
  old_gate_distance_pass=prior[idx]['checks']['distance'])
 rows.append(row)
with (OUT/'point-errors.csv').open('x',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
(OUT/'point-errors.json').write_text(json.dumps(rows,indent=2))
# Check linear chord approximation separately at midpoints; never replace route points.
mid=[]
for p,q in zip(route,route[1:]):
 exact=m.get_waypoint_xodr(45,-4,(p['s']+q['s'])/2).transform.location
 chord=dict(x=(p['x_m']+q['x_m'])/2,y=-(p['y_m']+q['y_m'])/2,z=(p['z_m']+q['z_m'])/2)
 mid.append(dist(chord,loc(exact)))
def corr(x,y):
 xm=statistics.mean(x);ym=statistics.mean(y);den=math.sqrt(sum((v-xm)**2 for v in x)*sum((v-ym)**2 for v in y))
 return sum((a-xm)*(b-ym) for a,b in zip(x,y))/den if den else None
summary=dict(scope='OFFLINE static carla.Map from installed OpenDRIVE; no server/API connection',python=sys.version,carla_version=importlib.metadata.version('carla'),asset=str(asset),asset_sha256=hashlib.sha256(asset.read_bytes()).hexdigest(),point_count=len(rows),geometries=geometries,
 statistics={k:stats([r[k] for r in rows]) for k in ('euclidean_xyz_m','abs_along_m','abs_cross_m','abs_heading_difference_deg')},
 original_query_reproduction_max_m=max(r['original_query_reproduction_error_m'] for r in rows),
 xodr_address_position_max_m=max(r['xodr_address_position_error_m'] for r in rows),xodr_address_yaw_max_deg=max(r['xodr_address_yaw_error_deg'] for r in rows),
 identity_all_45_minus4=all((r['road_id'],r['lane_id'])==(45,-4) for r in rows),junction_count=sum(r['junction'] for r in rows),old_gate_failed=sum(not r['old_gate_distance_pass'] for r in rows),
 first_failed=next(r for r in rows if not r['old_gate_distance_pass']),max_distance_point=max(rows,key=lambda r:r['euclidean_xyz_m']),
 groups={kind:dict(euclidean=stats([r['euclidean_xyz_m'] for r in rows if r['reference_geometry']==kind]),cross=stats([r['abs_cross_m'] for r in rows if r['reference_geometry']==kind])) for kind in set(r['reference_geometry'] for r in rows)},
 pearson_curvature_vs_euclidean=corr([r['curvature_per_m'] for r in rows],[r['euclidean_xyz_m'] for r in rows]),chord_midpoint_error_m=stats(mid),
 formulas='d=query-source in CARLA xy; theta=query yaw; along=dx*cos(theta)+dy*sin(theta); cross=-dx*sin(theta)+dy*cos(theta); abs statistics; P95 linear .95*(n-1)')
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
