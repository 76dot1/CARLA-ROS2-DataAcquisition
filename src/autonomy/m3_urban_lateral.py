"""Offline free rear-center surface state. No GT or actuator dependency.

World x/y-left; rear center r (not actor origin). u.r=a and
v.r+side_sign*w/2=b. Two planes constrain only two of (rx,ry,w).
Width families are numerical alternatives, never confidence/guaranteed bounds.
"""
import math
import copy
import numpy as np
from .types import Point
from .m3_urban_measurement import unique_projection

POLICY=dict(residual_m=.15,support=6,face_span_m=.30,width_max_m=2.2,
            length_range_m=[4.,5.5],road_half_width_m=2.,
            position_gate_m=.6,max_motion_mps=2.,angle_gate_deg=20.,hold_s=.30,
            width_samples=3,motion='zero-order center hold with 2m/s reachable radius',
            independent_sensor_fusion=False)
def axes(h):return np.array([math.cos(h),math.sin(h)]),np.array([-math.sin(h),math.cos(h)])
def angle(a,b):return abs(math.atan2(math.sin(a-b),math.cos(a-b)))
def projection(route,xy):
 p=Point(float(xy[0]),float(xy[1]),0.);s,t=unique_projection(route,p)
 q=route.at(s);return s,(p.x_m-q.x_m)*(-t[1])+(p.y_m-q.y_m)*t[0]

def observations(candidate,points,origin,identity):
 """Revalidate saved visible-face support; centered rejection not an input gate."""
 if not identity['valid'] or identity['coordinate_frame']!='project_world_y_left':raise ValueError('INVALID_IDENTITY')
 byid={p['id']:np.asarray(p['world'][:2],float) for p in points};out=[];rejected=[]
 for index,m in enumerate(candidate['observation']['models']):
  reason=None;par=m['parameters'];h=par['heading_rad'];u,v=axes(h);a=par['rear_plane'];b=par['side_plane'];sign=par['side_sign']
  ids=m['rear_ids']+m['side_ids'];rear=m['rear_identified'];side=m['side_identified']
  if not m['optimizer_success']:reason='OPTIMIZATION_INCOMPLETE'
  elif m['unexplained_nearer_ids']:reason='UNEXPLAINED_NEARER_OBJECT'
  elif len(set(ids))<6:reason='SUPPORT_LT6'
  elif not rear and not side:reason='FACES_UNIDENTIFIED'
  elif any(i not in byid for i in ids):reason='POINT_ID_MISMATCH'
  else:
   if rear and np.dot(origin[:2],u)>=a:reason='REAR_NOT_VISIBLE'
   if side and sign*(np.dot(origin[:2],v)-b)<=0:reason='SIDE_NOT_VISIBLE'
   for p in m['points']:
    if p['point_id'] in ids and (p['residual_m']>.15+1e-9 or p['ray_earlier_surface_m'] is not None and p['ray_earlier_surface_m']>.15+1e-9):reason='RESIDUAL_OR_VISIBILITY'
  if reason:rejected.append(dict(model=index,reason=reason));continue
  xy=np.array([byid[i] for i in ids]);rearvals=[float(byid[i]@v) for i in m['rear_ids']]
  # Width lower bound is supplied by adopted rear extent, not a GT vehicle size.
  low=max(0.,max(rearvals)-min(rearvals)-.30) if rearvals else 0.
  if rear and side:low=max(low,max(sign*(b-x) for x in rearvals)-.15)
  if low>2.2:rejected.append(dict(model=index,reason='WIDTH_SUPPORT_CONFLICT'));continue
  out.append(dict(identity=identity,candidate=candidate['candidate']['raw_detection_index'],model=index,
   heading=h,a=a if rear else None,b=b if side else None,sign=sign,rear=rear,side=side,
   width_range=[max(low,1e-6),2.2],rear_v_range=[min(rearvals),max(rearvals)] if rearvals else None,
   anchor=xy.mean(axis=0).tolist(),support_points=xy.tolist(),point_ids=ids,score=m['score'],
   original_centered_reason=m['reason'],rank=2 if rear and side else 1,
   null_direction='(-side_sign*v/2, dw=1)' if rear and side else 'unobserved plane-parallel position/shape'))
 return out,rejected

def initial_family(o):
 if not o['rear']:return []
 u,v=axes(o['heading']);lo,hi=o['width_range'];result=[]
 for w in (lo,(lo+hi)/2,hi):
  if o['side']:qs=[o['b']-o['sign']*w/2]
  else:
   mn,mx=o['rear_v_range'];ql=mx-w/2-.15;qh=mn+w/2+.15
   if ql>qh:continue
   qs=[ql,(ql+qh)/2,qh]
  for q in qs:result.append(dict(xy=(u*o['a']+v*q).tolist(),width=w,heading=o['heading']))
 return result

def road_feasible(route,state):
 # Full rectangle domain within known lane half-width plus planar error.
 # Only an admissibility check, not proof of continuous swept-volume clearance.
 u,v=axes(state['heading']);r=np.array(state['xy']);w=state['width']
 try:
  projection(route,r)
  for length in (4.,5.5):
   for x in (0.,length/2,length):
    for y in (-w/2,w/2):
     unique_projection(route,Point(*(r+x*u+y*v),0),max_lateral=2.15)
  return True
 except ValueError:return False

def compatible(a,b):
 if angle(a['heading'],b['heading'])>math.radians(20):return False
 # Offset comparisons at a common world anchor are translation invariant.
 anchor=(np.array(a['anchor'])+b['anchor'])/2
 for kind in ('rear','side'):
  if a[kind] and b[kind]:
   i=0 if kind=='rear' else 1;key='a' if kind=='rear' else 'b'
   if kind=='side' and a['sign']!=b['sign']:return False
   if abs(float(axes(a['heading'])[i]@anchor)-a[key]-(float(axes(b['heading'])[i]@anchor)-b[key]))>.30:return False
 # Surface patches must admit one bounded body, not just similar gap numbers.
 u,v=axes(a['heading']);delta=np.array(a['anchor'])-b['anchor']
 return abs(float(delta@u))<=5.5+.30 and abs(float(delta@v))<=2.2+.30

class LateralTrack:
 def __init__(self,route):
  self.route=route;self.family=[];self.last_time=None;self.last_rear=None;self.last_side=None;self.track=0;self.last_observation=None
 def update(self,time,groups,front_s):
  if self.last_time is not None and time<=self.last_time:raise ValueError('NON_MONOTONIC_SOURCE')
  if not math.isfinite(time):raise ValueError('INVALID_TIME')
  dt=0 if self.last_time is None else time-self.last_time;self.last_time=time
  chosen=[];alternatives=[]
  for group in groups:
   if group:
    # Retain all local alternatives; a provisional score representative is not a unique solution.
    o=min(group,key=lambda x:(-(int(x['rear'])+int(x['side'])),x['score']));chosen.append(o);alternatives.extend(group)
  conflict=any(not compatible(a,b) for i,a in enumerate(chosen) for b in chosen[i+1:])
  state='LOST';reason='NO_SURFACE';used=[];fresh=False
  recent=self.last_rear is not None and time-self.last_rear<=.30+1e-8
  if conflict:state='AMBIGUOUS';reason='CROSS_CANDIDATE_OR_SENSOR_CONFLICT'
  elif chosen:
   primary=min(chosen,key=lambda x:(-(int(x['rear'])+int(x['side'])),x['score']))
   if primary['rear'] and not primary['side']:
    donor=next((o for o in chosen if o['side']),None)
    if donor:
     primary=copy.deepcopy(primary);v=axes(primary['heading'])[1];dv=axes(donor['heading'])[1];anchor=np.array(donor['anchor'])
     primary.update(side=True,b=float(v@anchor)+(donor['b']-float(dv@anchor)),sign=donor['sign'])
   # A side-only sensor may corroborate a rear source, but is never counted as
   # an independent second covariance update. No inverse-variance fusion.
   rear=primary['rear'];side=primary['side'];used=chosen
   if rear:
    proposed=initial_family(primary)
    proposed=[p for p in proposed if road_feasible(self.route,p)]
    if self.family and recent:
     gate=.6+2*dt
     if proposed and (min(np.linalg.norm(np.array(a['xy'])-b['xy']) for a in proposed for b in self.family)>gate or angle(primary['heading'],self.family[0]['heading'])>math.radians(20)):
      state='AMBIGUOUS';reason='TEMPORAL_POSITION_CONFLICT';proposed=[]
    if proposed:
     if not recent:self.track+=1
     self.family=proposed;self.last_rear=time;fresh=True;state='REAR_UPDATE';reason='WIDTH_CENTER_COUPLED_NOT_IDENTIFIED'
    elif state!='AMBIGUOUS':reason='NO_ROAD_FEASIBLE_WIDTH_FAMILY'
   elif side:
    state='SIDE_PARTIAL';reason='ALONG_PLANE_UNOBSERVABLE'
    if self.family and recent:
     u,v=axes(primary['heading']);updated=[]
     for old in self.family:
      if not primary['width_range'][0]<=old['width']<=primary['width_range'][1]:continue
      r=np.array(old['xy']);normal=primary['b']-primary['sign']*old['width']/2-float(v@r)
      if abs(normal)>.6+2*dt:continue
      new=dict(xy=(r+normal*v).tolist(),width=old['width'],heading=primary['heading'])
      along=[float(u@(np.array(p)-new['xy'])) for p in primary['support_points']]
      if along and (min(along)<-.15 or max(along)>5.65):continue
      if road_feasible(self.route,new):updated.append(new)
     if updated:self.family=updated
     else:state='AMBIGUOUS';reason='SIDE_TEMPORAL_CONFLICT'
   if side and state not in ('AMBIGUOUS','LOST'):self.last_side=time
   self.last_observation=primary
  elif self.family and recent:state='PREDICTED';reason='ZERO_ORDER_MOTION_MODEL'
  # Never publish rear coordinates beyond the unchanged hold horizon.
  publish=bool(self.family and (fresh or recent) and state not in ('LOST','AMBIGUOUS'))
  samples=[]
  if publish:
   for f in self.family:
    s,l=projection(self.route,f['xy']);samples.append(dict(**f,route_s=s,lateral=l,gap=s-front_s))
  estimate=samples[len(samples)//2] if samples else None
  return dict(state=state,reason=reason,state_time=time,track_id=self.track or None,last_rear_time=self.last_rear,last_side_time=self.last_side,
   rear_age=time-self.last_rear if self.last_rear is not None else None,current_rear=fresh,
   estimate=estimate,family=samples,width_identified=False,shape_range_m=[0,2.2],
   unobserved_motion_radius_m=2*(time-self.last_rear) if publish and not fresh else 0,
   component_provenance=dict(rear_normal='current_surface' if fresh else 'past_rear' if publish else 'UNOBSERVABLE',
    side_normal='current_surface_plus_unknown_width' if used and any(o['side'] for o in used) else 'prior_family',
    plane_parallel='UNOBSERVABLE_WITH_SIDE_ONLY',velocity='UNOBSERVABLE'),
   used=[dict(sensor=o['identity']['sensor_id'],direction=o['identity'].get('direction'),frame=o['identity']['frame'],candidate=o['candidate'],model=o['model'],rear=o['rear'],side=o['side']) for o in used],
   local_alternatives=len(alternatives),alternative_gap_range=alternative_range(self.route,alternatives,front_s),
   control_valid=False,velocity=None,identity_confirmed=False)

def alternative_range(route,observations,front_s):
 values=[]
 for o in observations:
  for f in initial_family(o):
   if road_feasible(route,f):values.append(projection(route,f['xy'])[0]-front_s)
 return [min(values),max(values)] if values else None
