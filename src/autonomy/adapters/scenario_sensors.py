"""Borrowed ScenarioRunner ego, owned sensors only. No tick or actuation API."""
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import queue
import time
import zlib
from types import SimpleNamespace

from .m2_control_adapter import ControlTap
from .m3_front_adapter import front_specs
from ..localization import SensorEgoProvider, TimingPolicy
from ..sensor_coordinates import MapGeoReference, PlanarMount, PROFILE
from ..shadow_profiles import attributes
from ..sensor_contract import MeasurementOrigin, SimulationClock
from ..types import Source, Stamp
from ..m3_raw import FrontSensorConfig, SensorMount, RgbSpec, RadarSpec
from ..m3_sensor_bridge import extract_packet
from ..m3_shadow_collector import HistoryPolicy
from ..m3_radar_startup import RadarStartupCollector
from ..m3_radar_camera import RadarCameraShadow
from ..m3_vehicle_detection import CandidatePolicy, detect_candidates
from ..m3_sensor_lead import SensorLeadFrame, LeadCandidate, LeadPoint, select_lead
from .scenario_bridge import load_stationary_lead_bridge,load_stationary_lead_layout
from .scenario_lifecycle import LifecycleJournal


class FrontPipeline:
    """Reuse M3 packet/startup/association/selection; bounded synchronous handoff.

    backend is the existing DetectorBackend contract (may be a separate M3
    process). This class contains no ML imports and no GT/actor data input.
    Caller owns backend timeout and cleanup. Live latency remains NOT_RUN.
    """
    def __init__(self, session, configs, backend, route, corners, lane_half_width=2., *, conflict_observer=None):
        self.camera,self.radar=configs
        self.backend,self.route,self.corners=backend,route,corners
        self.lane_half_width=lane_half_width
        self.startup=RadarStartupCollector(session,*configs,HistoryPolicy(16,16,128,1280*720*4,256))
        self.association=RadarCameraShadow(session,*configs,record_capacity=256)
        self.policy=CandidatePolicy('B3B4-collection-0.05-NOT-production',
            tuple((n,'VEHICLE') for n in ('car','motorcycle','bus','truck')),.05,'RGB',1280*720*4,300)
        self.latest=None;self.count=0
        # Explicit future M3 opt-in only; all actual M4 callers keep None.
        self.conflict_observer=conflict_observer
        self.conflict_packet=None;self.conflict_binding=None;self.conflict_config=None

    def _conflict_detail(self, detection, radar, estimate, clock, rgb=None):
        if self.conflict_observer is None:return {}
        if detection is None:
            # Intentional stride2 skip: retain original RGB AND radar evidence.
            # Reuse never advances producer continuity or claims an object exit.
            return {'conflict_observations':{k:asdict(v) for k,v in self.conflict_observer.last_evidence.items()},
                    'conflict_reused':True}
        self.conflict_observer.collect(detection,radar,estimate,clock)
        if getattr(self,'conflict_binding',None) is not None:
            from ..scenario_conflict import make_packet
            current=make_packet(self.conflict_binding,self.conflict_config,
                self.conflict_observer.last_evidence,hashlib.sha256(rgb.payload).hexdigest())
            if getattr(self,'continuity_enabled',False):
                from ..scenario_continuity import make_moving_packet
                current=make_moving_packet(self.conflict_packet,current)
            self.conflict_packet=current
        return {'conflict_observations':{k:asdict(v) for k,v in self.conflict_observer.last_evidence.items()}}

    def update(self, rgb, radar, estimate, clock, *, phase_wait=None):
        if phase_wait:phase_wait.check()
        validity=self.startup.push(radar,clock=clock)
        self.association.retain(radar,validity.radar_velocity,clock=clock)
        self.startup.push(rgb,clock=clock)
        self.count+=1
        if estimate.status!='READY':return None,{'status':'EGO_INITIALIZING'}
        # First READY input is processed, then every other frame (existing stride2).
        if self.count % 2 and self.latest is not None:
            return self.latest,{'status':'REUSED_ORIGINAL_OBSERVATION',
                **self._conflict_detail(None,radar,estimate,clock)}
        backend=self.backend
        if phase_wait:
            # Only the wait-side API changes, never image/preprocessing/model.
            from .scenario_phase import PhaseDetectorWait
            backend=PhaseDetectorWait(backend,phase_wait)
        detection=detect_candidates(rgb,self.camera,backend,self.policy,clock=clock)
        if phase_wait:phase_wait.check()
        if detection.status!='SUCCESS':raise RuntimeError('DETECTOR:'+str(detection.failure_reason))
        self.association.consume((SimpleNamespace(detection=detection,
            age_frames_at_publication=0,age_simulation_s_at_publication=0.),))
        row=self.association.records()[-1]
        camera=MeasurementOrigin(row['camera_sensor_id'],Stamp(Source.SENSOR,row['camera_timestamp_s'],row['camera_frame'],True))
        radar_origin=MeasurementOrigin(row['radar_sensor_id'],Stamp(Source.SENSOR,row['radar_timestamp_s'],row['radar_frame'],True))
        v=row['radar_velocity_validity']
        packet=SensorLeadFrame(camera,radar_origin,
            tuple(LeadCandidate(c['raw_detection_index'],'VEHICLE',c['confidence'],tuple(c['bbox_xyxy_px'])) for c in row['candidates']),
            tuple(LeadPoint(tuple(p['radar_local_xyz_m']),p['raw']['velocity_mps'],tuple(p['candidate_indices']),p['status']=='AMBIGUOUS') for p in row['points']),
            all(v.get(k) is True for k in ('startup_eligible','raw_packet_valid','raw_velocity_field_valid')) and v['stamp']['valid'] is True,
            row['reason'] if row['status']!='SUCCESS' else None)
        self.latest=select_lead(packet,estimate.ego,self.route,self.radar.mounting,self.corners,
            lane_half_width_m=self.lane_half_width,clock=clock,max_age_s=.25,minimum_support=6)
        return self.latest,{'association':row,'detection':asdict(detection),'selection':asdict(self.latest),
            **self._conflict_detail(detection,radar,estimate,clock,rgb)}


class BorrowedSensorLease:
    """Attach only to the already validated ego; teardown never destroys vehicles.

    Construction is a future live operation. Offline tests inject CARLA-shaped
    doubles; this module never constructs a Client or calls world.tick().
    """
    def __init__(self, world, ego, folder, *, carla_api, project_root, session_id, backend):
        self.world,self.ego,self.api=world,ego,carla_api
        self.folder=Path(folder);self.owned=[];self.errors=[];self.closed=False
        self.tap=None;self.stream=None;self.backend=backend
        self.front_queue=queue.Queue(maxsize=32);self.callback_error=None
        self.callbacks={kind:{'count':0,'last':None} for kind in ('gnss','imu','rgb','radar')}
        self.lifecycle=LifecycleJournal(self.folder)
        snapshot=world.get_snapshot()
        self.start_clock=SimulationClock(snapshot.timestamp.elapsed_seconds,snapshot.frame)
        try:
            road_map=world.get_map()
            geo=MapGeoReference.from_opendrive(road_map.to_opendrive(),map_id=road_map.name,projection=PROFILE)
            self.provider=SensorEgoProvider(geo,PlanarMount(),TimingPolicy(.1,.1))
            self.tap=ControlTap(self.folder/'localization',self.provider)
            corners=[(v.x,v.y,v.z) for v in ego.bounding_box.get_local_vertices()]
            specs=front_specs(corners)
            self.sensor_manifest=[];configs=[]
            for kind,name in [('gnss','sensor.other.gnss'),('imu','sensor.other.imu'),('rgb','sensor.camera.rgb'),('radar','sensor.other.radar')]:
                xyz,attrs=((0.,0.,0.),attributes('N0',kind,2042)) if kind in ('gnss','imu') else specs[kind]
                bp=world.get_blueprint_library().find(name)
                for key,value in attrs.items():
                    if not bp.has_attribute(key):raise RuntimeError('UNSUPPORTED_SENSOR_ATTRIBUTE:'+key)
                    bp.set_attribute(key,value)
                sensor=world.spawn_actor(bp,carla_api.Transform(carla_api.Location(x=xyz[0],y=xyz[1],z=xyz[2])),attach_to=ego)
                self.owned.append(sensor)  # Register before checks/listen can fail.
                if sensor.parent is None or sensor.parent.id!=ego.id or sensor.type_id!=name:
                    raise RuntimeError('SENSOR_PARENT_MISMATCH')
                for key,value in attrs.items():
                    if key not in sensor.attributes or abs(float(sensor.attributes[key])-float(value))>1e-6:
                        raise RuntimeError('ACTUAL_SENSOR_ATTRIBUTE_MISMATCH:'+key)
                self.sensor_manifest.append({'kind':kind,'id':sensor.id,'parent_id':ego.id,'attributes':dict(sensor.attributes),'mount_xyz':xyz})
                if kind in ('gnss','imu'):
                    sensor.listen(lambda data,k=kind,sid=sensor.id:self._localization_callback(k,sid,data))
                else:
                    cfg=FrontSensorConfig(f'{session_id}-{kind}-{sensor.id}',str(sensor.id),name,str(ego.id),
                        SensorMount(xyz,(0.,0.,0.)),0.,RgbSpec(1280,720,90.) if kind=='rgb' else RadarSpec(30.,10.,60.,1500))
                    configs.append(cfg)
                    sensor.listen(lambda data,k=kind,c=cfg:self._front_callback(k,c,data))
            route=(load_stationary_lead_layout(project_root)[1] if getattr(world,'phase_brake_mode',False)
                   else load_stationary_lead_bridge(project_root).follow.route)
            self.front=FrontPipeline(session_id,configs,backend,route,corners)
            from ..scenario_conflict import PROFILE as CONFLICT_PROFILE,load_config
            phase=getattr(world,'phase_contract',None)
            if phase is not None and phase.guard.profile in (CONFLICT_PROFILE,'moving_crossing_stop_v1'):
                from .conflict_observations import ConflictObservationAdapter
                from ..crossing_yield import ConflictZone
                cfg=load_config(project_root);zone=ConflictZone(**cfg['zone'])
                self.front.conflict_observer=ConflictObservationAdapter(*configs,
                    zones={'crossing':zone,'pedestrian':zone},max_age_s=cfg['max_age_s'],
                    geometry_evidence=cfg['sha256'])
                self.front.conflict_config=cfg;self.front.conflict_binding=phase.binding
                self.front.continuity_enabled=phase.guard.profile=='moving_crossing_stop_v1'
            (self.folder/'rgb').mkdir(exist_ok=False)
            self.stream=(self.folder/'front-observations.jsonl').open('x',encoding='utf8')
            (self.folder/'sensor-ownership.json').write_text(json.dumps({'session_id':session_id,'ego_id':ego.id,
                'world_id':world.id,'sensors':self.sensor_manifest,'tick_owner':'scenario_runner'},indent=2),encoding='utf8')
        except BaseException as exc:
            phase=getattr(world,'phase_contract',None)
            if phase is None or not phase.defer_failure(self,str(exc)):self.close()
            raise

    def _localization_callback(self, kind, sensor_id, data):
        if self.closed:return
        self._callback_record(kind,str(sensor_id),data)
        self.tap.push(kind,sensor_id,data)

    def _callback_record(self,kind,sensor_id,data):
        row=self.callbacks[kind];row['count']+=1
        row['last']={'sensor_id':sensor_id,'frame':data.frame,'timestamp_s':data.timestamp,
                     'source':'SENSOR','monotonic_ns':time.monotonic_ns()}

    def _front_callback(self, kind, config, data):
        if self.closed:return
        try:
            self._callback_record(kind,config.sensor_id,data)
            packet=extract_packet(kind,data,config,time.monotonic_ns(),max_image_bytes=1280*720*4,max_detections=256)
            self.front_queue.put_nowait((kind,packet))
        except Exception as exc:self.callback_error=type(exc).__name__+':'+str(exc)

    def read(self, clock, *, phase_wait=None):
        if phase_wait:phase_wait.check()
        if self.closed:raise RuntimeError('SENSOR_LEASE_CLOSED')
        if any(not s.is_alive or s.parent is None or s.parent.id!=self.ego.id for s in self.owned):
            raise RuntimeError('SENSOR_IDENTITY_LOST')
        gnss,imu,raw=self.tap.collect(clock,time.monotonic(),**({'phase_wait':phase_wait} if phase_wait else {}))
        if raw['collector_violation']:raise RuntimeError('LOCALIZATION_COLLECTION_INVALID')
        estimate=self.provider.update(gnss,imu,clock)
        packets={};deadline=time.monotonic()+2.
        while len(packets)<2:
            if phase_wait:phase_wait.check()
            if self.callback_error:raise RuntimeError('FRONT_CALLBACK:'+self.callback_error)
            remaining=deadline-time.monotonic()
            if remaining<=0:raise RuntimeError('MISSING_FRONT_PACKET')
            try:
                kind,packet=(phase_wait.get(self.front_queue,deadline,time.monotonic) if phase_wait
                             else self.front_queue.get(timeout=remaining))
            except queue.Empty:raise RuntimeError('MISSING_FRONT_PACKET')
            # Discard only pre-arming samples; later holes/stale never become absence.
            if packet.stamp.frame<=self.start_clock.frame:continue
            if kind in packets or packet.stamp.frame!=clock.frame or packet.stamp.timestamp_s!=clock.timestamp_s:
                raise RuntimeError('FRONT_FRAME_TIME_INVALID')
            packets[kind]=packet
        if self.callback_error:raise RuntimeError('FRONT_CALLBACK:'+self.callback_error)
        image_path=self.folder/'rgb'/f'{clock.frame:09d}.bgra.zlib'
        with image_path.open('xb') as image_file:
            image_file.write(zlib.compress(packets['rgb'].payload,level=1))
        row={'clock':asdict(clock),'radar_raw':asdict(packets['radar']),
             'rgb_stamp':asdict(packets['rgb'].stamp),'rgb_sha256':hashlib.sha256(packets['rgb'].payload).hexdigest(),
             'rgb_bytes':len(packets['rgb'].payload),'rgb_raw_file':str(image_path.relative_to(self.folder)),
             'rgb_format':'zlib-compressed BGRA 1280x720; lossless'}
        try:
            selection,detail=self.front.update(packets['rgb'],packets['radar'],estimate,clock,
                **({'phase_wait':phase_wait} if phase_wait else {}))
            row['producer']=detail
        except BaseException as exc:
            row['producer']={'status':'FAILED','error':type(exc).__name__+':'+str(exc)}
            if phase_wait and phase_wait.phase.failure_owner is not None:
                phase_wait.phase.guard.abort(str(exc))
            raise
        finally:
            if phase_wait and phase_wait.phase.failure_owner is not None and phase_wait.phase.guard.fault.is_set():
                self.deferred_failure_row=row
            else:
                self.stream.write(json.dumps(row,allow_nan=False)+'\n');self.stream.flush()
        detection=detail.get('detection',{})
        if phase_wait:phase_wait.check()
        return estimate,selection,{'localization':raw,'front_status':detail.get('status','PRODUCED'),
            'callbacks':self.callbacks,
            'live_inference':{'status':detection.get('status','NOT_PRODUCED_THIS_FRAME'),
                'frame':packets['rgb'].stamp.frame,'timestamp_s':packets['rgb'].stamp.timestamp_s,
                'input_kind':'CURRENT_CARLA_RGB','rgb_raw_file':row['rgb_raw_file']}}

    def close(self):
        if self.closed:return {'errors':list(self.errors),'owned_sensor_ids':[s.id for s in self.owned]}
        self.closed=True
        for sensor in reversed(self.owned):
            try:
                if sensor.is_alive:
                    try:self.lifecycle.call('SENSOR_STOP:'+str(sensor.id),sensor.stop)
                    except Exception as exc:self.errors.append(str(sensor.id)+':STOP:'+str(exc))
                    # A callback stop failure must not skip owned actor destruction.
                    if self.lifecycle.call('SENSOR_DESTROY:'+str(sensor.id),sensor.destroy) is not True:self.errors.append(str(sensor.id)+':DESTROY_NOT_CONFIRMED')
            except Exception as exc:self.errors.append(str(sensor.id)+':'+str(exc))
        row=getattr(self,'deferred_failure_row',None)
        if row is not None:
            try:self.stream.write(json.dumps(row,allow_nan=False)+'\n');self.stream.flush()
            except Exception as exc:self.errors.append('DEFERRED_FAILURE_ROW:'+str(exc))
            self.deferred_failure_row=None
        for resource in (self.backend,self.tap,self.stream):
            if resource is not None:
                try:self.lifecycle.call('RESOURCE_CLOSE:'+type(resource).__name__,resource.close)
                except Exception as exc:self.errors.append(type(resource).__name__+':'+str(exc))
        (self.folder/'callback-summary.json').write_text(json.dumps(self.callbacks,indent=2),encoding='utf8')
        return {'errors':list(self.errors),'owned_sensor_ids':[s.id for s in self.owned]}
