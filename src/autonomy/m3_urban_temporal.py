"""Causal per-stream diagnostic correspondence; no GT, control or velocity."""
import math

class SurfaceTrack:
 def __init__(self,policy):
  self.policy=policy;self.last=None;self.last_time=None;self.any_time=None;self.previous_time=None
 def update(self,time,candidates):
  if not math.isfinite(time) or self.previous_time is not None and time<=self.previous_time:raise ValueError('NON_MONOTONIC_SOURCE')
  self.previous_time=time;unique={}
  for c in candidates:
   # Reuse exactly identical same-source point sets only; bbox identity unproven.
   key=tuple(c['point_ids'])
   unique.setdefault(key,c)
  rear=[];side=[]
  for c in unique.values():
   o=c['observation']
   if o['status']=='TEMPORARY_SURFACE_ESTIMATE':
    m=min((m for m in o['models'] if m['gap_m'] is not None and m['reason'] is None),key=lambda m:m['score'])
    rear.append(dict(candidate=c['candidate']['raw_detection_index'],model=m,gap=o['gap_m']))
   else:
    for m in o['models']:
     if m['optimizer_success'] and m['side_identified'] and m['supporting_point_count']>=6 and not m['unexplained_nearer_ids'] and m['surface_kind']=='SIDE_ONLY':
      side.append(dict(candidate=c['candidate']['raw_detection_index'],model=m))
  def angle(m,n):return abs(math.atan2(math.sin(m['parameters']['heading_rad']-n['parameters']['heading_rad']),math.cos(m['parameters']['heading_rad']-n['parameters']['heading_rad'])))
  recent=self.last is not None and time-self.last_time<=self.policy['prediction_hold_s']+1e-9
  gate=self.policy['position_gate_m']+self.policy['max_path_speed_mps']*(time-self.last_time) if recent else None
  matched=[r for r in rear if not recent or abs(r['model']['rear_center']['route_s_m']-self.last['model']['rear_center']['route_s_m'])<=gate and angle(r['model'],self.last['model'])<=math.radians(self.policy['heading_gate_deg'])]
  state='LOST';gap=None;reason='NO_CORRESPONDENCE';selected=None
  if len(matched)==1 and len(rear)==1:
   selected=matched[0];self.last=selected;self.last_time=time;self.any_time=time;state='MEASURED_REAR';gap=selected['gap'];reason='SINGLE_CURRENT_REAR_HYPOTHESIS_IDENTITY_UNPROVEN'
  elif rear:state='AMBIGUOUS';reason='MULTIPLE_OR_INCONSISTENT_REAR_HYPOTHESES'
  elif recent:
   # Side plane corroborates only if its normal and world offset agree. It does
   # not locate a rear center and never refreshes last_full_rear_measurement_time.
   anchor=self.last['model']['rear_center']['world_xy_m']
   def side_offset(model):
    h=model['parameters']['heading_rad'];return -math.sin(h)*anchor[0]+math.cos(h)*anchor[1]-model['parameters']['side_plane']
   matched_side=[s for s in side if angle(s['model'],self.last['model'])<=math.radians(self.policy['heading_gate_deg']) and abs(side_offset(s['model'])-side_offset(self.last['model']))<=.6]
   if matched_side:
    state='SIDE_ONLY';self.any_time=time;reason='SIDE_CORRESPONDENCE_REAR_NOT_MEASURED'
   elif not side:
    state='PREDICTED';gap=self.last['gap'];reason='ZERO_ORDER_HOLD_NOT_MEASUREMENT'
   else:state='AMBIGUOUS';reason='INCONSISTENT_SIDE'
  elif side:
   state='SIDE_ONLY';self.any_time=time;reason='CURRENT_SIDE_ONLY_IDENTITY_AND_REAR_UNRESOLVED'
  return dict(state=state,state_time=time,gap_m=gap,selected=selected,
   last_full_rear_measurement_time=self.last_time,last_any_surface_time=self.any_time,
   measurement_age_s=time-self.last_time if self.last_time is not None else None,
   reason=reason,current_rear_hypotheses=len(rear),current_side_hypotheses=len(side),
   control_valid=False,velocity=None,identity_confirmed=False)
