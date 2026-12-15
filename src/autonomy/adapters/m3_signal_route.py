"""Signal route generation at the client XODR address boundary, not gate repair."""
import copy
import math
from .route_map_validation import validate_route_map, POSITION_TOLERANCE_M


def canonical_signal_target(road_map, target):
 result=copy.deepcopy(target);points=[];generation=[]
 for index,p in enumerate(target['route']):
  w=road_map.get_waypoint_xodr(p['road_id'],p['lane_id'],p['s'])
  if w is None:raise RuntimeError('No canonical waypoint at requested signal route address')
  t=w.transform
  points.append(dict(x_m=t.location.x,y_m=-t.location.y,z_m=t.location.z,
      yaw_rad=-math.radians(t.rotation.yaw),road_id=w.road_id,lane_id=w.lane_id,
      section_id=w.section_id,s=w.s,lane_width_m=w.lane_width,is_junction=w.is_junction))
  generation.append(dict(index=index,requested_s=p['s'],canonical_s=w.s,delta_s=w.s-p['s']))
 result['route']=points;result['route_generation']=generation
 return result


def route_address_diagnostics(road_map,points):
 rows=[]
 for index,p in enumerate(points):
  w=road_map.get_waypoint_xodr(p['road_id'],p['lane_id'],p['s'])
  rows.append(dict(index=index,stored=p,returned=None if w is None else dict(
      road_id=w.road_id,lane_id=w.lane_id,section_id=w.section_id,s=w.s,
      lane_width_m=w.lane_width,is_junction=w.is_junction,
      x_m=w.transform.location.x,y_m=-w.transform.location.y,z_m=w.transform.location.z,
      yaw_rad=-math.radians(w.transform.rotation.yaw))))
 return rows


def validate_signal_route(road_map,target,location_factory,stops):
 # Never regenerate, normalize numbers, or mutate the input in a validator.
 points=target['route']
 gate=validate_route_map(road_map,points,location_factory,stops)
 connections=[]
 for index,p in enumerate(points):
  w=road_map.get_waypoint_xodr(p['road_id'],p['lane_id'],p['s'])
  if p.get('section_id')!=w.section_id or p.get('is_junction')!=w.is_junction:
   raise RuntimeError(f'Signal route section/junction mismatch: {index}')
  if index:
   prev=points[index-1]
   previous=road_map.get_waypoint_xodr(prev['road_id'],prev['lane_id'],prev['s'])
   following=previous.next(abs(p['s']-prev['s']))
   if len(following)!=1 or (following[0].road_id,following[0].lane_id,following[0].section_id)!=(w.road_id,w.lane_id,w.section_id):
    raise RuntimeError('Signal route connectivity mismatch')
   error=following[0].transform.location.distance(w.transform.location)
   if error>POSITION_TOLERANCE_M:raise RuntimeError('Signal route connectivity position mismatch')
   connections.append(dict(index=index,position_error_m=error))
 stop=target['stop_world'];distances=[]
 for p in (points[0],points[-1]):
  dx=stop[0]-p['x_m'];dy=-stop[1]-p['y_m']
  distances.append(dx*math.cos(p['yaw_rad'])+dy*math.sin(p['yaw_rad']))
 if not distances[0]>distances[1]>=8:raise RuntimeError('Signal stop boundary/order mismatch')
 return dict(gate=gate,connections=connections,stop_longitudinal_from_start_end_m=distances,
             addresses=route_address_diagnostics(road_map,points))
