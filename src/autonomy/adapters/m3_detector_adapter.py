"""B3B4 one owned lead + RGB detector Shadow; all CARLA objects stay here."""
from collections import OrderedDict
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import subprocess
import time

from .m3_front_adapter import M3FrontAdapter, MountBlocked
from .m2_shadow_adapter import write_json
from ..m3_detector_scheduler import DetectorScheduler, SchedulingPolicy
from ..m3_radar_startup import RadarStartupCollector
from ..m3_raw import FrontRgbPacket
from ..m3_raw_writer import WIDTH, HEIGHT, RAW_BYTES
from ..m3_shadow_collector import HistoryPolicy
from ..m3_single_lead import DetectorBridge, project_bbox, unexpected_actors, evaluate_detection, json_line
from ..m3_vehicle_detection import CandidatePolicy, DetectorMetadata
from ..m3_cleanup_audit import cleanup_audit, CATEGORIES
from ..m3_radar_camera import RadarCameraShadow
from ..m3_gap_velocity_shadow import evaluate_frames, velocity_reference
from ..m3_sensor_lead import LeadCandidate, LeadPoint, SensorLeadFrame, select_lead
from ..sensor_contract import MeasurementOrigin
from ..types import Source, Stamp
from ..m3_tick_pacing import TickPacer


WEIGHT_SHA256 = 'd8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d'


class M3DetectorAdapter(M3FrontAdapter):
    def __init__(self, folder, front_folder, *, association=False, gap_shadow=False, sensor_lead_shadow=False,follow_control=False,initial_gap_m=None,observation_s=8.,stopped_lead=False):
        super().__init__(folder, front_folder)
        self.lead = None
        self.lead_collision = None
        self.lead_id = None
        self.lead_moving = False
        self.bridge = DetectorBridge()
        self.scheduler = self.startup = self.model = None
        self.gt_frames = OrderedDict()
        self.radar_validity = []  # Hard session cap below, no unbounded history.
        self.model_record = {}
        self.detector_final = None
        self.memory_records = []
        self.lead_initial = None
        self.association_enabled = association
        self.association = None
        self.gap_shadow = gap_shadow
        self.lead_kmh = 15 if gap_shadow else 20
        self.follow_control = follow_control
        self.initial_gap_m = (12. if follow_control else 30.) if initial_gap_m is None else initial_gap_m
        self.observation_s = observation_s
        self.stopped_lead = stopped_lead
        self.scenario_start = None
        self.scenario_request = None
        self.record_capacity = 256 if stopped_lead else 128
        self.latest_sensor_lead = None
        self.latest_sensor_lead_timing = None
        self.sensor_lead_shadow = sensor_lead_shadow
        self.sensor_egos = OrderedDict()
        self.sensor_lead_rows = []
        self.sensor_lead_clock = None
        self.tick_pacer = TickPacer() if follow_control else None

    def _request_tick(self):
        if self.tick_pacer is None:
            return super()._request_tick()
        frame, self.exact_tick_timing = self.tick_pacer.request(lambda: self._world.tick(10))
        return frame

    def configure_sensor_lead(self, route):
        # Static map geometry and ego body geometry, never lead/GT state.
        self.sensor_lead_route = route
        p = route.points[0]
        wp = self._road_map.get_waypoint(self._carla.Location(x=p.x_m,y=-p.y_m,z=p.z_m))
        self.sensor_lead_lane_half_width = wp.lane_width/2
        self.sensor_lead_corners = json.loads((self.front_folder/'config.json').read_text())['bounding_box_corners']
        write_json(self.front_folder.parent/'sensor-lead-policy.json',dict(
            lane_width_m=wp.lane_width,road_id=wp.road_id,lane_id=wp.lane_id,
            geometry_source='static Route first point map query; sensor EgoState projection',
            minimum_radar_support=6,support_scope='temporary Shadow; production NOT_VERIFIED',max_age_s=3.2,age_scope='existing 64-frame Shadow history bound; NOT a validated FOLLOW age',
            rule='nearest positive P10; 1e-6 m numeric tie: confidence, support, frame-local index'))

    def consume_sensor_lead(self, ego=None, clock=None):
        if clock is not None:
            self.sensor_lead_clock = clock
        if ego is not None:
            self.sensor_egos[ego.stamp.frame] = ego
            if len(self.sensor_egos)>640:
                raise RuntimeError('Sensor EgoState history bound exceeded')
        with self.bridge.lock:
            scheduled = ()
            if self.scheduler is not None:
                scheduled = self.scheduler.results()
                self.association.consume(scheduled)
            result_timing = {r.detection.origin.stamp.frame:r for r in scheduled if r.detection.origin is not None}
            for a in self.association.records()[len(self.sensor_lead_rows):]:
                assembly_start = time.monotonic()
                f=a['camera_frame']; e=self.sensor_egos.get(f)
                if e is None:
                    raise RuntimeError('Same-frame sensor EgoState missing; no GT/latest fallback')
                camera=MeasurementOrigin(a['camera_sensor_id'],Stamp(Source.SENSOR,a['camera_timestamp_s'],f,True))
                radar=MeasurementOrigin(a['radar_sensor_id'],Stamp(Source.SENSOR,a['radar_timestamp_s'],a['radar_frame'],True)) if 'radar_frame' in a else None
                validity=a.get('radar_velocity_validity',{})
                eligible=all(validity.get(k) is True for k in ('startup_eligible','raw_packet_valid','raw_velocity_field_valid')) and validity.get('stamp',{}).get('valid') is True
                # The validated upstream VehicleCandidate contract only emits VEHICLE.
                packet=SensorLeadFrame(camera,radar,
                    tuple(LeadCandidate(c['raw_detection_index'],'VEHICLE',c['confidence'],tuple(c['bbox_xyxy_px'])) for c in a['candidates']),
                    tuple(LeadPoint(tuple(p['radar_local_xyz_m']),p['raw']['velocity_mps'],tuple(p['candidate_indices']),p['status']=='AMBIGUOUS') for p in a['points']),
                    eligible,a['reason'] if a['status']!='SUCCESS' else None)
                diagnostic=getattr(self,'lead_loss_evidence',None)
                trace={} if diagnostic is not None else None
                chosen=select_lead(packet,e,self.sensor_lead_route,self.front_configs[1].mounting,self.sensor_lead_corners,
                    lane_half_width_m=self.sensor_lead_lane_half_width,clock=self.sensor_lead_clock,max_age_s=3.2,minimum_support=6,trace=trace)
                if diagnostic is not None:diagnostic.selected(packet,e,a,trace,chosen)
                self.latest_sensor_lead = chosen
                result = result_timing.get(f)
                self.latest_sensor_lead_timing = dict(source_frame=f,
                    detector_produced_monotonic_s=getattr(result,'produced_monotonic_s',None),
                    assembly_start_monotonic_s=assembly_start,assembled_monotonic_s=time.monotonic())
                self.sensor_lead_rows.append(dict(camera_frame=f,radar_frame=a.get('radar_frame'),
                    timestamp_s=a['camera_timestamp_s'],sensor_ego=asdict(e),selection=asdict(chosen),
                    timing=self.latest_sensor_lead_timing))
                if trace is not None:
                    from collections import Counter
                    self.sensor_lead_rows[-1]['selector_trace_summary']=dict(
                        actual_route_sha256=trace['route']['sha256'],route_length_m=trace['route']['length_m'],
                        input_candidates=trace['input_candidates'],input_points=trace['input_points'],
                        stage_counts=dict(Counter(c['stage'] for c in trace['candidates'])),final=trace['final'])

    def after_ego_prepare(self):
        ego = self._vehicle
        wp = self._road_map.get_waypoint(ego.get_transform().location)
        xs = [p.x for p in ego.bounding_box.get_local_vertices()]
        candidates = wp.next(self.initial_gap_m + max(xs)-min(xs))
        if len(candidates) != 1:
            raise MountBlocked('Ambiguous lead lane continuation')
        target = candidates[0]
        if target.is_junction or (wp.road_id,wp.lane_id) != (target.road_id,target.lane_id):
            raise MountBlocked('Lead spawn is not on the same unbranched lane')
        from ..m3_stopped_lead import lead_travel_m
        distance = lead_travel_m() if self.stopped_lead else 20/3.6*self.observation_s
        continuation = target.next(distance + 5)
        if len(continuation) != 1 or continuation[0].is_junction or (continuation[0].road_id,continuation[0].lane_id) != (wp.road_id,wp.lane_id):
            raise MountBlocked('Lead observation corridor is not a single lane')
        transform = target.transform
        transform.location.z += .5
        bp = self._world.get_blueprint_library().find(ego.type_id)
        bp.set_attribute('role_name','m3_single_lead_environment')
        self.lead = self._world.spawn_actor(bp,transform)
        self.lead_id = self.lead.id
        self.expected_lead_lane = (target.road_id,target.lane_id)
        self.lead.apply_control(self._carla.VehicleControl(brake=1))
        collision = self._world.spawn_actor(self._world.get_blueprint_library().find('sensor.other.collision'),
            self._carla.Transform(),attach_to=self.lead)
        self.lead_collision = collision
        self._sensors.append(collision)
        collision.listen(lambda e:self._events.put(dict(frame=e.frame,timestamp_s=e.timestamp,
            owner='scenario_lead',other_actor_id=e.other_actor.id)))

    def on_front_configs(self, configs):
        self.front_configs = configs
        self.startup = RadarStartupCollector(self.front_folder.parent.name,*configs,
            HistoryPolicy(16,16,128,RAW_BYTES,256))
        if self.association_enabled:
            self.association = RadarCameraShadow(self.front_folder.parent.name,*configs,record_capacity=self.record_capacity)

    def on_front_packet(self, item):
        # Called by the verified raw pipeline AFTER validation, never a callback.
        with self.bridge.lock:
            result = self.startup.push(item.packet,clock=self.bridge.clock)
            if result.collection.status == 'REJECTED':
                raise RuntimeError('B2D mirror rejected accepted raw packet')
            if result.radar_velocity:
                if len(self.radar_validity) >= 640:
                    raise RuntimeError('Radar diagnostic bound exceeded')
                self.radar_validity.append(asdict(result.radar_velocity))
                if self.association is not None:
                    self.association.retain(item.packet,result.radar_velocity,clock=self.bridge.clock)
            if self.association is not None and self.scheduler is not None:
                self.association.consume(self.scheduler.results())
        self.bridge.consume(item.packet)

    def on_tick_snapshot(self):
        self.bridge.publish_clock(self.clock())
        if self.lead is None or len(self.front_sensors) != 2:
            return
        actor = self._snapshot.find(self.lead_id)
        if actor is None:
            raise RuntimeError('Owned lead absent from tick snapshot')
        # World remains synchronous/frozen here: no next tick until this returns.
        camera = self.front_sensors[0].get_transform()
        vertices = [(v.x,v.y,v.z) for v in self.lead.bounding_box.get_world_vertices(actor.get_transform())]
        projected = project_bbox(vertices,camera.get_inverse_matrix(),WIDTH,HEIGHT,90.)
        velocity = actor.get_velocity()
        wp = self._road_map.get_waypoint(actor.get_transform().location)
        self.gt_frames[self.clock().frame] = dict(frame=self.clock().frame,
            timestamp_s=self.clock().timestamp_s,lead_actor_id=self.lead_id,**projected,
            lead_road_lane=[wp.road_id,wp.lane_id],
            lead_speed_mps=(velocity.x**2+velocity.y**2+velocity.z**2)**.5,
            camera_pose_source='frozen synchronous tick; snapshot lead + rigid camera transform',
            visibility_scope='geometric frustum only; no pixel occlusion inference')
        if self.gap_shadow:
            ego = self._snapshot.find(self._vehicle.id)
            if ego is None:
                raise RuntimeError('Same-frame ego GT snapshot missing')
            self.gt_frames[self.clock().frame].update(self.gap_gt_record(ego, actor))
        if len(self.gt_frames) > 640:
            raise RuntimeError('GT diagnostic bound exceeded')

    def gap_gt_record(self, ego, lead):
        """Evaluation/supervision only; ActorSnapshots from the same world tick."""
        e, l = ego.get_transform(), lead.get_transform()
        def xyz(v): return (v.x, v.y, v.z)
        def pose(t):
            return dict(location_m=xyz(t.location), rotation_deg=(t.rotation.pitch,t.rotation.yaw,t.rotation.roll))
        ew = [xyz(v) for v in self._vehicle.bounding_box.get_world_vertices(e)]
        lw = [xyz(v) for v in self.lead.bounding_box.get_world_vertices(l)]
        forward = xyz(e.get_forward_vector()); origin = xyz(e.location)
        def longitudinal(p): return sum((v-o)*u for v,o,u in zip(p,origin,forward))
        ef = max(map(longitudinal,ew)); lr = min(map(longitudinal,lw))
        def boundary(s): return tuple(o+s*u for o,u in zip(origin,forward))
        def speed(a): return sum(v*v for v in xyz(a.get_velocity()))**.5
        return dict(ego_transform=pose(e),lead_transform=pose(l),ego_world_corners=ew,
            lead_world_corners=lw,ego_forward=forward,ego_front_bumper=boundary(ef),
            lead_rear_bumper=boundary(lr),bumper_position_semantics='longitudinal support planes on ego axis',
            longitudinal_gt_gap_m=lr-ef,ego_gt_speed_mps=speed(ego),lead_gt_speed_mps=speed(lead),
            **velocity_reference(xyz(ego.get_velocity()),xyz(lead.get_velocity()),forward))

    def gap_safety_violation(self):
        if not self.gap_shadow or getattr(self,'follow_control',False):
            # 12m was a Shadow-only cruise guard. FOLLOW uses sensor Behavior
            # safety; GT gap is logged for evaluation, never a target input.
            return False
        gt = self.gt_frames[self.clock().frame]
        # Evaluation-only conservative supervisor; never a cruise/gap input.
        return gt['longitudinal_gt_gap_m'] <= 12

    def check_initial_lead(self):
        e = self._vehicle.get_transform(); l = self.lead.get_transform()
        ew = self._road_map.get_waypoint(e.location); lw = self._road_map.get_waypoint(l.location)
        f = e.get_forward_vector()
        def longitudinal(vertex):
            return (vertex.x-e.location.x)*f.x+(vertex.y-e.location.y)*f.y+(vertex.z-e.location.z)*f.z
        gap = min(map(longitudinal,self.lead.bounding_box.get_world_vertices(l))) - max(map(longitudinal,self._vehicle.bounding_box.get_world_vertices(e)))
        self.lead_initial = dict(ego_id=self._vehicle.id,lead_id=self.lead_id,
            ego_blueprint=self._vehicle.type_id,lead_blueprint=self.lead.type_id,
            ego_road_lane=[ew.road_id,ew.lane_id],lead_road_lane=[lw.road_id,lw.lane_id],
            bumper_gap_m=gap,requested_gap_m=self.initial_gap_m,initial_condition_tolerance_m=.5,
            frame=self.clock().frame,timestamp_s=self.clock().timestamp_s)
        write_json(self.front_folder.parent/'lead-initial.json',self.lead_initial)
        if (ew.road_id,ew.lane_id) != (lw.road_id,lw.lane_id) or not self.initial_gap_m-.5 <= gap <= self.initial_gap_m+.5:
            raise MountBlocked('Initial lead geometry outside predeclared condition')

    def gpu_sample(self, label):
        import torch
        r = subprocess.run(['nvidia-smi','--query-gpu=memory.used,memory.total,utilization.gpu',
                            '--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5)
        item = dict(label=label,frame=self.clock().frame if self._snapshot else None,
            torch_allocated_bytes=torch.cuda.memory_allocated(),torch_reserved_bytes=torch.cuda.memory_reserved(),
            torch_peak_allocated_bytes=torch.cuda.max_memory_allocated(),torch_peak_reserved_bytes=torch.cuda.max_memory_reserved(),
            nvidia_smi_exit=r.returncode,nvidia_smi_memory_mib_util_percent=r.stdout.strip(),error=r.stderr.strip())
        self.memory_records.append(item)
        write_json(self.front_folder.parent/'gpu-memory.json',self.memory_records)

    def load_and_warm(self, weights, *, inference_resolution=384):
        import numpy as np
        import torch
        from rfdetr import RFDETRNano
        from rfdetr.assets.coco_classes import COCO_CLASSES
        from ..m3_rfdetr import RFDetrVehicleBackend
        path = Path(weights)
        if hashlib.sha256(path.read_bytes()).hexdigest() != WEIGHT_SHA256:
            raise MountBlocked('Explicit pinned model weight mismatch')
        if not torch.cuda.is_available():
            raise MountBlocked('CUDA unavailable; no CPU fallback')
        self.check_initial_lead()
        self.gpu_sample('before_model_load')
        start = time.monotonic()
        self.model = RFDETRNano(pretrain_weights=str(path),device='cuda',resolution=384)
        self.model.model.model.to('cuda').eval()
        torch.cuda.synchronize()
        self.model_record = dict(load_s=time.monotonic()-start,weight_sha256=WEIGHT_SHA256,
            device=str(next(self.model.model.model.parameters()).device),precision='FP32 eager',resolution=384)
        from ..m3_detector_input import DetectorInput
        model_input = DetectorInput(self.model, torch, inference_resolution)
        self.model_record['input_override'] = model_input.record
        self.gpu_sample('after_model_load')
        def predict(image):
            array = np.frombuffer(image.pixels,dtype=np.uint8).reshape(image.origin.height,image.origin.width,3).copy()
            with torch.inference_mode():
                detected = model_input.predict(array)
            torch.cuda.synchronize()
            return detected
        backend = RFDetrVehicleBackend(predict,DetectorMetadata('rfdetr',f'RFDETRNano-{inference_resolution}-fp32-eager',
            'cuda:0','1.10.1',WEIGHT_SHA256),COCO_CLASSES)
        policy = CandidatePolicy('B3B4-collection-0.05-NOT-production',
            tuple((name,'VEHICLE') for name in ('car','motorcycle','bus','truck')),.05,'RGB',RAW_BYTES,300)
        self.scheduler = DetectorScheduler(self.front_configs[0],backend,policy,
            SchedulingPolicy(2,.05,1024,self.record_capacity,self.record_capacity))
        with self.bridge.lock:
            packet = self.bridge.latest
        if type(packet) is not FrontRgbPacket:
            raise MountBlocked('No validated actual static RGB warm-up input')
        self.scheduler.start_warmup(packet,clock=self.clock(),iterations=10)
        if not self.scheduler.wait_warmed(60):
            raise RuntimeError('Actual static warm-up failed or timed out')
        self.model_record['warmup'] = self.scheduler.summary()
        self.model_record['warmup_forward_calls'] = model_input.record['forward_calls']
        write_json(self.front_folder.parent/'model-warmup.json',self.model_record)
        self.gpu_sample('after_warmup')

    def start_observation(self, clock):
        window = self.bridge.start(self.scheduler,clock,self.observation_s)
        self.scenario_start = clock.timestamp_s
        self.lead.apply_control(self._carla.VehicleControl())
        self.lead.enable_constant_velocity(self._carla.Vector3D(x=self.lead_kmh/3.6))
        self.lead_moving = True
        self.phase = 'SHADOW_OBSERVATION'
        return window

    def advance_lead_scenario(self, clock):
        # Scenario actuator only, never query ego/lead GT for the request.
        from ..m3_stopped_lead import lead_request
        elapsed=clock.timestamp_s-self.scenario_start
        speed=lead_request(elapsed)
        if speed>0:
            self.lead.enable_constant_velocity(self._carla.Vector3D(x=speed))
        else:
            if self.lead_moving:
                self.lead.disable_constant_velocity();self.lead_moving=False
            self.lead.apply_control(self._carla.VehicleControl(throttle=0,brake=1,steer=0))
        self.scenario_request=dict(request_timestamp_s=clock.timestamp_s,elapsed_s=elapsed,
            requested_lead_speed_mps=speed,source='fixed scenario clock only')
        return self.scenario_request

    def stop_observation(self):
        self.bridge.stop()
        if self.lead is not None:
            if self.lead_moving:
                self.lead.disable_constant_velocity()
                self.lead_moving = False
            self.lead.apply_control(self._carla.VehicleControl(brake=1))
        self.phase = 'INTENTIONAL_WINDOW_STOP'

    def evaluation_snapshot(self):
        truth,margin,traffic = super().evaluation_snapshot()
        other,walkers = unexpected_actors(traffic['other_vehicles'],traffic['walkers'],self.lead_id)
        traffic.update(observed_vehicle_ids=traffic['other_vehicles'],allowed_vehicle_ids=[self.lead_id],
                       other_vehicles=other,walkers=walkers)
        if tuple(self.gt_frames[self.clock().frame]['lead_road_lane']) != self.expected_lead_lane:
            raise RuntimeError('Owned scenario lead left the predeclared lane')
        return truth,margin,traffic

    def close(self):
        errors = []
        # Snapshot ownership BEFORE cleanup clears actor handles/registrations.
        vehicle = getattr(self, '_vehicle', None)
        owned = sorted({a.id for a in [vehicle,self.lead,*self._sensors] if a is not None})
        requested = []
        actions = []
        try:
            self.stop_observation()
        except BaseException as exc:
            errors.append('lead_stop: '+str(exc))
        try:
            if self.scheduler is not None:
                self.detector_final = self.scheduler.finish(5)
                write_json(self.front_folder.parent/'detector-shutdown.json',self.detector_final)
                if self.detector_final['failure'] or self.detector_final['worker_alive']:
                    errors.append('Detector drain failed')
        except BaseException as exc:
            errors.append('detector_drain: '+str(exc))
        for label,actor in (('lead_collision',self.lead_collision),('lead',self.lead)):
            if actor is None:continue
            if label=='lead_collision':
                try:actor.stop()
                except BaseException as exc:errors.append(label+' stop: '+str(exc))
            requested.append(actor.id)
            try:
                destroyed=bool(actor.destroy())
            except BaseException as exc:
                actions.append(dict(actor_id=actor.id,result=False,evidence='DESTROY_EXCEPTION',error=str(exc)))
                errors.append(label+': '+str(exc))
                continue
            actions.append(dict(actor_id=actor.id,result=destroyed,evidence='DIRECT_DESTROY_RETURN'))
            if not destroyed:errors.append(label+' destroy returned false')
            if label=='lead_collision' and destroyed:
                self._sensors.remove(actor);self.lead_collision=None
        self.lead = None
        try:base = super().close()
        except Exception as exc:base=dict(ok=False,errors=['base_cleanup: '+str(exc)])
        # Existing M1 cleanup owns the remaining actors; keep its exact returns.
        accounted={r['actor_id'] for r in actions}
        for actor_id in owned:
            if actor_id in accounted:continue
            key='destroy_'+str(actor_id);error_key='error_'+str(actor_id)
            if key in base or error_key in base:requested.append(actor_id)
            actions.append(dict(actor_id=actor_id,result=base.get(key,False if error_key in base else None),
                                evidence='BASE_CLEANUP_RECORD',error=base.get(error_key)))
        post=None;verification_error=None
        try:
            actors=self._world.get_actors()
            post={kind:[a.id for a in actors.filter(kind)] for kind in CATEGORIES}
        except Exception as exc:
            verification_error=str(exc)
        audit=cleanup_audit(owned,requested,actions,post,verification_error=verification_error)
        base.update(lead_absent=(self.lead_id not in audit['owned_actor_ids_remaining'])
                    if audit['owned_actor_ids_remaining'] is not None else None,
                    detector_errors=errors,scenario_cleanup=audit)
        base['ok'] = base['ok'] and audit['cleanup_verdict']=='PASS' and not errors
        return base

    def finalize_shadow(self):
        folder = self.front_folder.parent
        rows = []
        # Called after close: detector joined and raw consumer drained. The final
        # completed inference may not have been seen by a subsequent packet.
        if self.association is not None:
            with self.bridge.lock:
                if self.scheduler is not None:
                    self.association.consume(self.scheduler.results(),final=True)
                with (folder/'radar-camera-association.jsonl').open('x') as stream:
                    for row in self.association.records():stream.write(json_line(row))
                write_json(folder/'radar-camera-summary.json',self.association.summary())
        if self.sensor_lead_shadow:
            self.consume_sensor_lead()
            # Persist sensor decisions BEFORE the independent GT evaluator reads them.
            with (folder/'sensor-lead-observations.jsonl').open('x') as stream:
                for row in self.sensor_lead_rows:stream.write(json_line(row))
            from ..m3_sensor_lead_evaluation import evaluate_sensor_leads
            evaluated,summary=evaluate_sensor_leads(self.sensor_lead_rows,self.gt_frames)
            with (folder/'sensor-lead-evaluation.jsonl').open('x') as stream:
                for row in evaluated:stream.write(json_line(row))
            write_json(folder/'sensor-lead-summary.json',summary)
        if self.scheduler is not None:
            for item in self.scheduler.results():
                frame = item.detection.origin.stamp.frame if item.detection.origin else None
                if frame not in self.gt_frames:
                    raise RuntimeError('Missing same-frame GT evaluation')
                rows.append(evaluate_detection(item,self.gt_frames[frame]))
            with (folder/'detections.jsonl').open('x') as stream:
                for row in rows:stream.write(json_line(row))
            write_json(folder/'scheduler-events.json',[asdict(e) for e in self.scheduler.events()])
        write_json(folder/'radar-startup-validity.json',self.radar_validity)
        write_json(folder/'gt-projection.json',list(self.gt_frames.values()))
        if self.gap_shadow and self.association is not None:
            # Post-drain evaluation only. GT selects the evaluation bbox, never
            # controls the car or enters the sensor-only representative function.
            corners=json.loads((self.front_folder/'config.json').read_text())['bounding_box_corners']
            estimates,summary=evaluate_frames(self.association.records(),self.gt_frames,
                self.front_configs[1].mounting,corners)
            with (folder/'gap-relative-speed.jsonl').open('x') as stream:
                for row in estimates:stream.write(json_line(row))
            write_json(folder/'gap-relative-speed-summary.json',summary)
        self._overlays(rows)
        return rows

    def _overlays(self, rows):
        from PIL import Image, ImageDraw
        folder = self.front_folder.parent/'overlays'; folder.mkdir(exist_ok=False)
        by_frame = {r['camera_frame']:r for r in rows}
        inventory = []
        for frame,packet in sorted(self.bridge.overlays.items()):
            im = Image.frombytes('RGBA',(WIDTH,HEIGHT),packet.payload,'raw','BGRA').convert('RGB')
            draw = ImageDraw.Draw(im); gt = self.gt_frames[frame]; row = by_frame.get(frame)
            if gt['bbox']:draw.rectangle(gt['bbox'],outline='cyan',width=3)
            if row:
                for c in row['candidates']:
                    draw.rectangle(c['bbox_xyxy_px'],outline='yellow',width=2)
                    draw.text(c['bbox_xyxy_px'][:2],f"{c['raw_label']} {c['confidence']:.3f}",fill='yellow')
            draw.text((15,15),f"frame {frame} | GT cyan / RF-DETR yellow | {'PROCESSED' if row else 'NOT PROCESSED - no substituted frame'}",fill='white')
            path = folder/f'{frame:08d}.png'; im.save(path)
            inventory.append(dict(frame=frame,file=path.name,bytes=path.stat().st_size,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),processed=row is not None))
        write_json(folder/'inventory.json',inventory)
