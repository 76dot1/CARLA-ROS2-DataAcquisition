"""Opt-in tentative surface association. No actor identity, motion or clearance claim."""
from dataclasses import dataclass, replace, asdict
from math import dist, isclose
from .scenario_conflict import ConflictPacket, validate_packet

PROFILE='moving_crossing_stop_v1'
SCOPE='MOVING_CROSSING_STOP'
SCHEMA='autonomy.scenario.crossing.v3'


@dataclass(frozen=True)
class SurfaceLink:
    feature: str
    measurement_id: str
    status: str
    reason: str
    previous_measurement_id: str | None
    previous_frame: int | None
    previous_timestamp_s: float | None
    previous_raw_label: str | None
    previous_radar_indices: tuple[int, ...]
    previous_bbox: tuple[float, ...]
    previous_surface_mean_xy_m: tuple[float, ...]
    surface_mean_xy_m: tuple[float, ...]
    bbox_iou: float | None
    surface_distance_m: float | None
    object_identity_verified: bool = False
    exit_status: str = 'NOT_PROVEN'
    surface_radar_indices: tuple[int, ...] = ()


@dataclass(frozen=True)
class MovingConflictPacket(ConflictPacket):
    continuity: tuple[SurfaceLink, ...] = ()


def base_packet(packet):
    return ConflictPacket(**{k:getattr(packet,k) for k in ConflictPacket.__dataclass_fields__})


def iou(a,b):
    area=lambda x:(x[2]-x[0])*(x[3]-x[1])
    intersection=max(0.,min(a[2],b[2])-max(a[0],b[0]))*max(0.,min(a[3],b[3])-max(a[1],b[1]))
    return intersection/(area(a)+area(b)-intersection)


def surface_support(obj):
    """One in-zone connected patch, not a vehicle center or an identity.

    At least three measured returns; edges <= existing .75m gate. Reject two
    supported patches and chaining wider than 1.5m. Isolated returns and points
    outside the fixed risk zone cannot drag the representative toward background.
    """
    pending=set(obj.inside_point_indices);groups=[]
    while pending:
        seed=min(pending);pending.remove(seed);group=[seed];front=[seed]
        while front:
            i=front.pop()
            neighbours=sorted(j for j in pending if dist(obj.world_surface_points_m[i][:2],obj.world_surface_points_m[j][:2])<=.75)
            pending.difference_update(neighbours);front.extend(neighbours);group.extend(neighbours)
        if len(group)>=3:groups.append(sorted(group))
    if len(groups)!=1:return (),(),('AMBIGUOUS_SUPPORTED_PATCHES' if groups else 'INSUFFICIENT_IN_ZONE_SUPPORT')
    g=groups[0]
    if any(dist(obj.world_surface_points_m[i][:2],obj.world_surface_points_m[j][:2])>1.5 for i in g for j in g):
        return (),(),'EXTENDED_OR_CHAINED_PATCH'
    point=tuple(sum(obj.world_surface_points_m[i][k] for i in g)/len(g) for k in (0,1))
    return point,tuple(obj.radar_indices[i] for i in g),'UNIQUE_IN_ZONE_SURFACE_PATCH'


def surfaces(packet):
    return [(e.feature,o,surface_support(o)[0]) for e in packet.evidence
        if e.status in ('RISK','UNKNOWN') for o in e.objects if o.radar_indices]


def links(previous,current):
    """Mutual unique overlap+surface proximity, measured stride1/2 only.

    .75m admits .278m at the scenario speed cap per .1s plus changing sampled
    surfaces. IoU .2 is a tentative association gate, never NMS/identity proof.
    Neither tolerance permits clearance, acceleration or Cartesian velocity.
    """
    now=current.evidence[0].stamp;old=[];reason='FIRST_OR_MISSING_MEASUREMENT'
    if previous is not None:
        if (previous.run_id,previous.session_id,previous.world_id,previous.ego_id,previous.config_sha256)!=(current.run_id,current.session_id,current.world_id,current.ego_id,current.config_sha256):
            raise ValueError('CONTINUITY_BINDING_CHANGED')
        then=previous.evidence[0].stamp;delta=now.frame-then.frame;dt=now.timestamp_s-then.timestamp_s
        if delta<=0 or dt<=0:raise ValueError('CONTINUITY_CLOCK_REVERSED_OR_DUPLICATED')
        if delta in (1,2) and 0<dt<=.1+1e-7 and isclose(dt,delta*.05,rel_tol=0.,abs_tol=1e-7):
            old=surfaces(previous);reason='NO_UNIQUE_SENSOR_CORRESPONDENCE'
        else:reason='MEASUREMENT_GAP_NOT_LINKED'
    current_rows=surfaces(current);matches=[]
    for f,o,point in current_rows:
        matches.append([i for i,(pf,po,pp) in enumerate(old) if point and pp and pf==f and iou(o.bbox_xyxy_px,po.bbox_xyxy_px)>=.2 and dist(point,pp)<=.75])
    counts={i:sum(i in m for m in matches) for i in range(len(old))};result=[]
    for (f,o,point),m in zip(current_rows,matches):
        prior=old[m[0]] if len(m)==1 and counts[m[0]]==1 else None
        if prior:
            _,po,pp=prior;then=previous.evidence[0].stamp
            result.append(SurfaceLink(f,o.measurement_id,'TENTATIVE_SENSOR_ASSOCIATION',
                'UNIQUE_BBOX_PATCH_MATCH_LABEL_CHANGED' if po.raw_label!=o.raw_label else 'UNIQUE_CATEGORY_BBOX_PATCH_MATCH',
                po.measurement_id,then.frame,then.timestamp_s,po.raw_label,surface_support(po)[1],po.bbox_xyxy_px,pp,point,
                iou(o.bbox_xyxy_px,po.bbox_xyxy_px),dist(point,pp),surface_radar_indices=surface_support(o)[1]))
        else:
            result.append(SurfaceLink(f,o.measurement_id,'UNLINKED',reason if point else surface_support(o)[2],
                None,None,None,None,(),(),(),point,None,None,surface_radar_indices=surface_support(o)[1]))
    return tuple(result)


def make_moving_packet(previous,current):
    return MovingConflictPacket(**{k:getattr(current,k) for k in ConflictPacket.__dataclass_fields__},continuity=links(previous,current))


def validate_moving(packet,binding,clock,*,config=None):
    if type(packet) is not MovingConflictPacket:raise ValueError('MOVING_PACKET_REQUIRED')
    validate_packet(base_packet(packet),binding,clock,config=config)
    rows={o.measurement_id:(f,o,p) for f,o,p in surfaces(packet)}
    if len(packet.continuity)!=len(rows) or {l.measurement_id for l in packet.continuity}!=set(rows):raise ValueError('CONTINUITY_SURFACE_SET')
    for l in packet.continuity:
        f,o,p=rows[l.measurement_id]
        if (l.feature!=f or l.surface_mean_xy_m!=p or l.surface_radar_indices!=surface_support(o)[1]
                or l.object_identity_verified is not False or l.exit_status!='NOT_PROVEN'):raise ValueError('CONTINUITY_UNSUPPORTED_CLAIM')
        if l.status=='TENTATIVE_SENSOR_ASSOCIATION':
            s=packet.evidence[0].stamp
            if (l.previous_frame is None or s.frame-l.previous_frame not in (1,2) or l.previous_timestamp_s is None
                    or not 0<s.timestamp_s-l.previous_timestamp_s<=.1+1e-7 or not l.previous_measurement_id
                    or not isclose(s.timestamp_s-l.previous_timestamp_s,(s.frame-l.previous_frame)*.05,rel_tol=0.,abs_tol=1e-7)
                    or len(l.previous_bbox)!=4 or len(l.previous_surface_mean_xy_m)!=2 or not l.previous_radar_indices
                    or l.bbox_iou is None or not .2<=l.bbox_iou<=1 or l.surface_distance_m is None or not 0<=l.surface_distance_m<=.75):
                raise ValueError('CONTINUITY_LINK_FIELDS')
        elif l.status=='UNLINKED':
            if any(x is not None for x in (l.previous_measurement_id,l.previous_frame,l.previous_timestamp_s,l.previous_raw_label,l.bbox_iou,l.surface_distance_m)) or l.previous_radar_indices or l.previous_bbox or l.previous_surface_mean_xy_m:raise ValueError('CONTINUITY_UNLINKED_FIELDS')
        else:raise ValueError('CONTINUITY_STATUS')
    return packet


def validate_stop_inputs(packet,selection,clock,*,binding=None,estimate=None,config=None):
    """v3 only: real conflict provenance replaces the FOLLOW presence prerequisite.

    None remains None. A typed absence/off-route observation remains unchanged;
    neither is free space. Invalid sensor lineage still fails before Controller.
    """
    from types import SimpleNamespace
    from .m3_follow import lead_input_error
    from .types import finite
    if binding is None:
        binding=SimpleNamespace(**{k:getattr(packet,k) for k in ('run_id','session_id','world_id','ego_id')})
    validate_moving(packet,binding,clock,config=config)
    if estimate is not None:
        if estimate.ego is None or estimate.status!='READY':raise ValueError('MOVING_EGO_NOT_READY')
        if any(tuple(o.sensor_id for o in e.origins[2:])!=tuple(o.sensor_id for o in estimate.origins) for e in packet.evidence):
            raise ValueError('CONFLICT_EGO_IDENTITY_BINDING')
    if selection is None:return
    error=lead_input_error(selection,clock)
    if error:raise ValueError(error)
    obs=selection.observation
    if type(obs.exists) is not bool or type(obs.on_route) is not bool:raise ValueError('MOVING_LEAD_FLAGS')
    if obs.exists:
        if not finite(obs.gap_m) or obs.gap_m<0 or not finite(obs.relative_speed_mps):raise ValueError('MOVING_PRESENT_LEAD_INVALID')
    elif obs.on_route or obs.gap_m is not None or obs.relative_speed_mps is not None:
        raise ValueError('MOVING_ABSENCE_INCONSISTENT')
    for e in packet.evidence:
        if tuple(selection.evidence.origins)!=e.origins[:2] or obs.stamp.frame!=e.stamp.frame or obs.stamp.timestamp_s!=e.stamp.timestamp_s:
            raise ValueError('CONFLICT_SELECTION_LINEAGE_MISMATCH')


class RemoteContinuity:
    """Verify subsequent producer links against the prior received raw surfaces."""
    def __init__(self):self.previous=None;self.report=None
    def accept(self,packet):
        if self.previous is not None and packet.evidence[0].stamp.frame==self.previous.evidence[0].stamp.frame:
            if packet!=self.previous:raise ValueError('CONTINUITY_CACHE_MUTATED')
            return dict(self.report,verification='REUSED_NOT_NEW_LINK')
        verification='SEED_ONLY'
        if self.previous is not None:
            if packet.continuity!=links(self.previous,packet):raise ValueError('CONTINUITY_REMOTE_RECOMPUTATION_MISMATCH')
            verification='VERIFIED_FROM_PREVIOUS_RECEIVED_SENSOR_FRAME'
        self.previous=packet
        self.report=dict(verification=verification,links=[{k:list(v) if type(v) is tuple else v
            for k,v in asdict(l).items()} for l in packet.continuity],
            identity_verified=False,exit_status='NOT_PROVEN',release_allowed=False)
        return self.report


def verified_risk_links(rows):
    """Count each fresh measurement pair once; cache and seed claims do not count."""
    rows=list(rows)
    fresh={r['measurement_frame'] for r in rows if r.get('status')=='RISK'
        and r.get('new_measurement') is True and r.get('reused') is False}
    return {(l['previous_frame'],r['measurement_frame'],l['previous_measurement_id'],l['measurement_id'])
        for r in rows if r['measurement_frame'] in fresh and r.get('reused') is False
        and r.get('new_measurement') is True
        and r.get('continuity',{}).get('verification')=='VERIFIED_FROM_PREVIOUS_RECEIVED_SENSOR_FRAME'
        for l in r['continuity']['links'] if l['status']=='TENTATIVE_SENSOR_ASSOCIATION'
        and l['feature']=='crossing' and l['previous_frame'] in fresh}
