"""Opt-in sensor continuity prototype; not registered in any actual runner.

Uses R71 sensor association, never GT/radial velocity as Cartesian motion.
Surface continuity is tentative identity. Complete footprints and free space
must come from separate named, current sensor producers; neither is invented.
"""
from dataclasses import dataclass, replace
from math import dist
from autonomy.crossing_yield import CrossingTrack
from autonomy.types import Source, Stamp, finite


@dataclass(frozen=True)
class Footprint:
    measurement_id: str
    producer_id: str
    evidence_id: str
    sensor_ids: tuple
    stamp: Stamp
    coordinates: str
    x_m: float
    y_m: float
    half_x_m: float
    half_y_m: float
    uncertainty_m: float


@dataclass(frozen=True)
class FreeSpace:
    zone_id: str
    producer_id: str
    evidence_id: str
    sensor_ids: tuple
    stamp: Stamp
    coordinates: str
    # Explicit covered rectangle and assessed prediction horizon, not FOV alone.
    bounds: tuple
    horizon_s: float
    complete: bool
    occluded: bool


def iou(a,b):
    area=lambda r:max(0.,r[2]-r[0])*max(0.,r[3]-r[1])
    overlap=area((max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])))
    return overlap/(area(a)+area(b)-overlap) if overlap else 0.


class ContinuityProducer:
    actual_ready=False

    def __init__(self, sensor_adapter, *, max_displacement_m, min_iou,
                 footprint_producers=(), free_space_producers=()):
        if not finite(max_displacement_m) or max_displacement_m<=0 or not 0<min_iou<=1:
            raise ValueError('EXPLICIT_ASSOCIATION_LIMITS_REQUIRED')
        self.adapter=sensor_adapter
        self.limit,self.min_iou=max_displacement_m,min_iou
        self.shape_sources=tuple(footprint_producers);self.free_sources=tuple(free_space_producers)
        self.previous={};self.serial=0;self.last=None;self.occupied={};self.reports={}

    def require_actual_ready(self):
        raise RuntimeError('TRACK_FOOTPRINT_FREE_SPACE_ACTUAL_NOT_VALIDATED')

    @staticmethod
    def provenance(item, observation, producers):
        return (item.producer_id in producers and isinstance(item.evidence_id,str) and bool(item.evidence_id.strip())
            and type(item.sensor_ids) is tuple and bool(item.sensor_ids)
            and all(isinstance(x,str) and bool(x.strip()) for x in item.sensor_ids)
            and len(set(item.sensor_ids))==len(item.sensor_ids)
            and type(item.stamp) is Stamp and item.stamp==observation.stamp
            and item.stamp.source is Source.SENSOR and item.stamp.valid
            and item.coordinates==observation.coordinates)

    def collect(self, detection, radar, estimate, clock, *, footprints=(), free_space=()):
        observations=self.adapter.collect(detection,radar,estimate,clock)
        if type(footprints) is not tuple or type(free_space) is not tuple or len(footprints)>256 or len(free_space)>2:
            raise ValueError('BOUNDED_EXPLICIT_PRODUCER_PACKETS_REQUIRED')
        consecutive=(self.last is not None and clock.frame==self.last.frame+1
                     and 0<clock.timestamp_s-self.last.timestamp_s<=self.adapter.max_age_s+1e-9)
        old=self.previous if consecutive else {}
        self.previous={};self.reports={};self.last=clock
        for feature,ev in self.adapter.last_evidence.items():
            obs=ev.observation;zone=self.adapter.zones[feature];rows=[];tracks=[];errors=[]
            old_rows=old.get(feature,())
            if ev.status in ('INVALID','STALE'):
                self.reports[feature]=dict(status=ev.status,reason=ev.reason,tracks=[],exit='NOT_PROVEN')
                continue
            candidates=[]
            for obj in ev.objects:
                points=obj['world_surface_points_m']
                if not points or obj['ambiguous_support_count']:continue
                point=tuple(sum(p[i] for p in points)/len(points) for i in (0,1))
                matches=[p for p in old_rows if p['label']==obj['raw_label']
                         and dist(point,p['surface_xy'])<=self.limit
                         and iou(obj['bbox_xyxy_px'],p['bbox'])>=self.min_iou]
                candidates.append((obj,point,matches))
            multiplicity={p['id']:sum(any(q['id']==p['id'] for q in m) for _,_,m in candidates) for p in old_rows}
            pending=self.occupied.setdefault(feature,set())
            for obj,point,matches in candidates:
                prior=matches[0] if len(matches)==1 and multiplicity[matches[0]['id']]==1 else None
                if prior is None:
                    self.serial+=1;identity=f'sensor-candidate-{self.serial}';count=1
                else:identity=prior['id'];count=prior['count']+1
                row=dict(id=identity,count=count,label=obj['raw_label'],surface_xy=point,bbox=obj['bbox_xyxy_px'],
                         measurement_id=obj['measurement_id'],stamp=obs.stamp,footprint=None,
                         identity='TENTATIVE_UNIQUE_SENSOR_ASSOCIATION' if prior else 'NEW_OR_AMBIGUOUS',
                         velocity=None,exit='NOT_PROVEN')
                if obj['inside_point_indices']:pending.add(identity)
                shape=[s for s in footprints if type(s) is Footprint and s.measurement_id==obj['measurement_id']]
                if len(shape)>1:errors.append('DUPLICATE_FOOTPRINT')
                if len(shape)==1:
                    s=shape[0]
                    if (not self.provenance(s,obs,self.shape_sources) or
                        not all(finite(v) for v in (s.x_m,s.y_m,s.half_x_m,s.half_y_m,s.uncertainty_m)) or
                        min(s.half_x_m,s.half_y_m)<=0 or s.uncertainty_m<0 or
                        any(abs(p[0]-s.x_m)>s.half_x_m+s.uncertainty_m or
                            abs(p[1]-s.y_m)>s.half_y_m+s.uncertainty_m for p in obj['world_surface_points_m'])):
                        errors.append('INVALID_OR_UNBOUND_FOOTPRINT')
                    else:
                        row['footprint']=s
                        previous_shape=prior['footprint'] if prior else None
                        if previous_shape and previous_shape.producer_id==s.producer_id and previous_shape.sensor_ids==s.sensor_ids:
                            dt=obs.stamp.timestamp_s-prior['stamp'].timestamp_s
                            vx,vy=(s.x_m-previous_shape.x_m)/dt,(s.y_m-previous_shape.y_m)/dt
                            if dist((s.x_m,s.y_m),(previous_shape.x_m,previous_shape.y_m))>self.limit:
                                errors.append('FOOTPRINT_CONTINUITY_MISMATCH')
                            else:
                                row['velocity']=(vx,vy)
                                tracks.append(CrossingTrack(identity,s.x_m,s.y_m,s.half_x_m,s.half_y_m,
                                    vx,vy,s.uncertainty_m,obs.stamp))
                                outside=(s.x_m+s.half_x_m+s.uncertainty_m<zone.x_min or
                                    s.x_m-s.half_x_m-s.uncertainty_m>zone.x_max or
                                    s.y_m+s.half_y_m+s.uncertainty_m<zone.y_min or
                                    s.y_m-s.half_y_m-s.uncertainty_m>zone.y_max)
                                if outside:row['exit']='OBSERVED_COMPLETE_FOOTPRINT_OUTSIDE'
                rows.append(row)
            if len(pending)>256:errors.append('UNRESOLVED_IDENTITY_CAPACITY')
            fs=[v for v in free_space if type(v) is FreeSpace and v.zone_id==zone.identity]
            free=None
            if len(fs)>1:errors.append('DUPLICATE_FREE_SPACE')
            if len(fs)==1:
                f=fs[0]
                if (not self.provenance(f,obs,self.free_sources) or type(f.bounds) is not tuple or len(f.bounds)!=4
                    or not all(finite(x) for x in f.bounds) or not finite(f.horizon_s) or f.horizon_s<=0
                    or type(f.complete) is not bool or type(f.occluded) is not bool
                    or not (f.bounds[0]<=zone.x_min<zone.x_max<=f.bounds[1]
                            and f.bounds[2]<=zone.y_min<zone.y_max<=f.bounds[3])):
                    errors.append('INVALID_OR_INSUFFICIENT_FREE_SPACE')
                elif f.complete and not f.occluded:free=f
            exited={p['id'] for p in rows if p['exit']=='OBSERVED_COMPLETE_FOOTPRINT_OUTSIDE'}
            # A lost/ambiguous risky identity cannot be released by a clear packet.
            missing_exit=pending-exited
            full_shapes=len(tracks)==len(ev.objects)
            clear=free is not None and not errors and not missing_exit and full_shapes
            observations[feature]=replace(obs,tracks=tuple(tracks),coverage_complete=clear,
                occluded=bool(fs and type(fs[0]) is FreeSpace and fs[0].occluded),
                free_space_evidence=free.evidence_id if clear else None,
                assessed_horizon_s=free.horizon_s if clear else 0.,
                sensor_ids=tuple(dict.fromkeys(obs.sensor_ids+(free.sensor_ids if clear else ()))) ,
                stamp=replace(obs.stamp,valid=not errors))
            self.reports[feature]=dict(status='INVALID' if errors else 'EXPLICIT_CLEARANCE_INPUT' if clear else ev.status,
                errors=errors,tracks=rows,unresolved_occupied_ids=sorted(missing_exit),
                exit='OBSERVED' if pending and not missing_exit else 'NOT_PROVEN',
                free_space_evidence=free.evidence_id if clear else None,actual_ready=False)
            self.previous[feature]=rows
        return observations

    def step(self,core,world,*,detection,radar,estimate,clock,footprints=(),free_space=(),**options):
        if world.ego!=estimate.ego or world.stamp.frame!=clock.frame or world.stamp.timestamp_s!=clock.timestamp_s:
            raise ValueError('CONFLICT_CORE_WORLD_BINDING')
        observations=self.collect(detection,radar,estimate,clock,footprints=footprints,free_space=free_space)
        return core.step(world,**observations,ego_origins=estimate.origins,**options),self.reports
