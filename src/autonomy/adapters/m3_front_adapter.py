"""B2B Front raw Shadow only. Existing M2 control/estimator path is unchanged."""
from dataclasses import asdict
import json
import math
import queue
import threading
import time

from .m2_control_adapter import M2ControlAdapter
from .m2_shadow_adapter import write_json
from ..m3_raw import FrontSensorConfig, SensorMount, RgbSpec, RadarSpec
from ..m3_shadow_collector import HistoryPolicy
from ..m3_sensor_bridge import FrontCallbackBridge
from ..m3_shadow_ingress import ShadowIngress, IngressPolicy
from ..m3_evidence_handoff import EvidencePolicy
from ..m3_raw_writer import RawWriter, selected_windows, png_from_bgra, WIDTH, HEIGHT, RAW_BYTES


class MountBlocked(RuntimeError):
    pass


def front_specs(corners):
    """Static local bounding-box corners, never a dynamic GT pose calibration."""
    if len(corners)!=8 or any(len(p)!=3 or not all(math.isfinite(v) for v in p) for p in corners):
        raise MountBlocked('Invalid static bounding box')
    front=max(p[0] for p in corners); roof=max(p[2] for p in corners)
    if roof>=2.0 or not 0<front<5:
        raise MountBlocked('Candidate geometry cannot be confirmed')
    return {'rgb':((1.5,0.,2.),{'image_size_x':'1280','image_size_y':'720','fov':'90',
                'sensor_tick':'0','lens_k':'0','lens_kcube':'0'}),
            'radar':((front+.1,0.,.8),{'horizontal_fov':'30','vertical_fov':'10','range':'60',
                'points_per_second':'1500','sensor_tick':'0'})}


class M3FrontAdapter(M2ControlAdapter):
    def __init__(self, folder, front_folder):
        super().__init__(folder,profile='N0',seed=2042)
        self.front_folder=front_folder
        front_folder.mkdir(parents=True,exist_ok=False)
        self.front=None; self.front_sensors=[]; self.worker=None
        self.wake=threading.Event(); self.finishing=threading.Event(); self.done=threading.Event()
        self.cancel=threading.Event()
        self.callback_events=queue.Queue(maxsize=512)
        self.callback_lock=threading.Lock()
        self.callback_active=0; self.callback_peak=0; self.callback_counts={'rgb':0,'radar':0}
        self.worker_error=None; self.front_final=None; self.front_closed=False
        self.front_partial=None
        self.phase='FRONT_NOT_ARMED'; self.ticks=[]; self.arm_frame=None
        self.metadata_bytes=0; self.writer=None; self.prepare_complete=False

    def _callback(self, kind, bridge, data):
        with self.callback_lock:
            self.callback_counts[kind]+=1; self.callback_active+=1
            self.callback_peak=max(self.callback_peak,self.callback_active)
        try:
            result=bridge(data)
            self.callback_events.put_nowait(asdict(result))
            self.wake.set()
        except Exception as exc:
            self.worker_error=f'callback: {type(exc).__name__}: {exc}'
            self.wake.set()
        finally:
            with self.callback_lock:self.callback_active-=1

    def _line(self, stream, value):
        line=json.dumps(value,allow_nan=False)+'\n'
        self.metadata_bytes+=len(line.encode('utf-8'))
        if self.metadata_bytes>24*1024**2:raise RuntimeError('Front metadata budget exceeded')
        stream.write(line); stream.flush()

    def after_ego_prepare(self):
        """Optional scenario hook; the default raw-only runner is unchanged."""

    def on_front_configs(self, configs):
        """Optional consumer extension, configured before callbacks start."""

    def on_front_packet(self, item):
        """Validated immutable packet, sole consumer thread (never callback)."""

    def on_tick_snapshot(self):
        """Optional evaluation-only snapshot, before consumer tick publication."""

    def _consumer(self):
        try:
            with (self.front_folder/'packets.jsonl').open('x') as packets, (self.front_folder/'callbacks.jsonl').open('x') as callbacks:
                while True:
                    self.wake.clear()
                    if self.cancel.is_set():raise RuntimeError('Shutdown cancelled incomplete collector')
                    while True:
                        try:event=self.callback_events.get_nowait()
                        except queue.Empty:break
                        self._line(callbacks,event)
                    if self.worker_error:raise RuntimeError(self.worker_error)
                    item=self.front.consume_one()
                    if item is not None:
                        record=dict(**item.metadata,collection_status=item.collection.status,
                            timing=asdict(item.collection.timing) if item.collection.timing else None,
                            paired_frame=item.collection.pair.rgb.stamp.frame if item.collection.pair else None,
                            evicted=[asdict(v) for v in item.collection.evicted])
                        self._line(packets,record)
                        self.front.drain_evidence(self.writer)
                        self.on_front_packet(item)
                        continue
                    if self.finishing.is_set():
                        self.front_final=self.front.finish(self.writer)
                        # Core modules retain an offline scope label; this adapter
                        # records live reception separately, not perception validity.
                        self.front_final['core_scope_label']='offline foundation'
                        self.front_final['actual_carla_collection']='ACTUAL_RECEIVED'
                        self.front_final['collector']['actual_carla_collection']='ACTUAL_RECEIVED'
                        break
                    self.wake.wait(.25)
        except BaseException as exc:
            self.worker_error=f'{type(exc).__name__}: {exc}'
        finally:self.done.set()

    def prepare(self,config,offset=0,capture=True):
        # Disable only presentation chase capture; it is not a control input.
        env=super().prepare(config,offset,False)
        self.after_ego_prepare()
        box=self._vehicle.bounding_box
        corners=[(p.x,p.y,p.z) for p in box.get_local_vertices()]
        specs=front_specs(corners)
        self.arm_frame=self.clock().frame
        info=dict(ego_blueprint=self._vehicle.type_id,ego_id=self._vehicle.id,
                  bounding_box_corners=corners,armed_after_frame=self.arm_frame,
                  selected_windows=selected_windows(self.arm_frame),sensors=[],
                  control_path='unchanged M2 GNSS/IMU only; Front raw Shadow has no control output')
        configs=[]
        for kind in ('rgb','radar'):
            xyz,attrs=specs[kind]
            name='sensor.camera.rgb' if kind=='rgb' else 'sensor.other.radar'
            bp=self._world.get_blueprint_library().find(name)
            for key,value in attrs.items():
                if not bp.has_attribute(key):raise MountBlocked(f'Unsupported {name}/{key}')
                bp.set_attribute(key,value)
            mount=self._carla.Transform(self._carla.Location(x=xyz[0],y=xyz[1],z=xyz[2]))
            actor=self._world.spawn_actor(bp,mount,attach_to=self._vehicle)
            self._sensors.append(actor); self.front_sensors.append(actor)
            actual=dict(actor.attributes)
            for key,value in attrs.items():
                if key not in actual or abs(float(actual[key])-float(value))>1e-6:
                    raise MountBlocked(f'Actual sensor attribute mismatch: {kind}/{key}')
            cfg=FrontSensorConfig(f'{self.front_folder.parent.name}-{kind}-{actor.id}',str(actor.id),name,
                str(self._vehicle.id),SensorMount(xyz,(0.,0.,0.)),0.,
                RgbSpec(WIDTH,HEIGHT,90.) if kind=='rgb' else RadarSpec(30.,10.,60.,1500))
            configs.append(cfg)
            info['sensors'].append(dict(kind=kind,actor_id=actor.id,type_id=name,
                requested_attributes=attrs,actual_attributes=actual,mounting=asdict(cfg.mounting),config=asdict(cfg)))
        self.on_front_configs(configs)
        self.writer=RawWriter(self.front_folder/'images')
        self.front=ShadowIngress(*configs,HistoryPolicy(16,16,128,RAW_BYTES,256),
            IngressPolicy(32,96*1024**2,128,64,.5,2.,5.),
            EvidencePolicy(selected_windows(self.arm_frame),22,22*RAW_BYTES,4,4*RAW_BYTES))
        self.front.start(); self.front.publish_tick(self.clock())
        self.worker=threading.Thread(target=self._consumer,name='m3-front-consumer')
        self.worker.start()
        for kind,actor,cfg in zip(('rgb','radar'),self.front_sensors,configs):
            bridge=FrontCallbackBridge(self.front,kind,cfg)
            actor.listen(lambda data,k=kind,b=bridge:self._callback(k,b,data))
        self.phase='FRONT_ARMED_STATIC'
        write_json(self.front_folder/'config.json',info)
        self.complete_front_startup()
        env['sensor_ids']=[s.id for s in self._sensors]
        env['front_shadow']=info
        return env

    def complete_front_startup(self):
        """Original B2B startup/review; stationary positive control overrides only this."""
        for _ in range(30):
            self.advance_sensors()  # Drain M2 raw callbacks, no GT or provider update.
            time.sleep(.05)
        deadline=time.monotonic()+5
        while len(self.writer.ledger)<2 and not self.worker_error and time.monotonic()<deadline:
            time.sleep(.05)
        if self.worker_error:raise RuntimeError(self.worker_error)
        if len(self.writer.ledger)!=2:raise MountBlocked('Static window incomplete')
        last=self.writer.ledger[-1]
        png=png_from_bgra((self.writer.folder/last['file']).read_bytes(),WIDTH,HEIGHT)
        (self.front_folder/'mount-preview.png').write_bytes(png)
        write_json(self.front_folder/'mount-review-required.json',dict(frame=last['frame'],
            checks=['hood/roof occlusion','horizon/road visible','forward traffic region visible'],
            preview='mount-preview.png',status='AWAITING_VISUAL_REVIEW'))
        print('MOUNT_REVIEW_REQUIRED '+str(self.front_folder/'mount-preview.png'),flush=True)
        deadline=time.monotonic()+180
        gate=self.front_folder/'mount-review.json'
        while not gate.exists() and time.monotonic()<deadline and not self.worker_error:time.sleep(.2)
        if self.worker_error:raise RuntimeError(self.worker_error)
        if not gate.exists() or json.loads(gate.read_text()).get('passed') is not True:
            raise MountBlocked('Static Camera view not approved')
        self.phase='FRONT_ARMED_DRIVING'; self.prepare_complete=True

    def tick(self):
        start=time.monotonic_ns()
        frame=super().tick()
        exact=getattr(self,'exact_tick_timing',None)
        if exact is not None:start=exact['request_monotonic_ns']
        self.on_tick_snapshot()
        if self.front is not None and not self.front_closed:
            self.front.publish_tick(self.clock(),request_monotonic_ns=start)
            self.wake.set()
            if self.worker_error or self.front.summary()['failure']:
                raise RuntimeError(self.worker_error or self.front.summary()['failure'])
        self.ticks.append(dict(frame=frame,phase=self.phase,clock=asdict(self.clock()),request_monotonic_ns=start,
                               **({'exact_tick_timing':dict(exact)} if exact is not None else {})))
        return frame

    def close(self):
        front_errors=[]
        try:
            if self.front is not None:
                self.front.request_stop(self.clock())
                time.sleep(.5)  # Bounded late window; NO extra simulation tick.
                for actor in self.front_sensors:
                    try:actor.stop()
                    except Exception as exc:front_errors.append(f'stop: {exc}')
                self.front.mark_sensor_stop_requested(); self.front.seal(); self.front.wait_quiescent()
                self.front_closed=True
                self.finishing.set();self.wake.set()
                self.worker.join(10.)
                if self.worker.is_alive():front_errors.append('consumer join timeout')
                if self.worker_error:front_errors.append(self.worker_error)
                if self.front_final is None:front_errors.append('missing finished summary')
        except BaseException as exc:front_errors.append(f'{type(exc).__name__}: {exc}')
        finally:
            self.front_closed=True
            # Also cover exceptions before seal/stop and partial-start failures.
            for actor in self.front_sensors:
                try:
                    if actor.is_listening:actor.stop()
                except Exception as exc:front_errors.append(f'final stop: {exc}')
            if self.worker is not None and self.worker.is_alive():
                self.cancel.set();self.wake.set();self.worker.join(5.)
                if self.worker.is_alive():front_errors.append('worker still alive after cancel')
            # Join/stop first: main thread may now preserve failed-consumer state.
            # No normal finish and no writer retry are invented for a failed run.
            deadline=time.monotonic()+5.
            while self.callback_active and time.monotonic()<deadline:time.sleep(.01)
            stopped=(self.worker is None or not self.worker.is_alive()) and self.callback_active==0
            if stopped:
                try:
                    with (self.front_folder/'callbacks.jsonl').open('a') as stream:
                        while True:
                            try:event=self.callback_events.get_nowait()
                            except queue.Empty:break
                            self._line(stream,event)
                    if self.front is not None and self.front_final is None:
                        self.front_partial=self.front.finalize_failure(self.worker_error or 'ADAPTER_FAILURE')
                except Exception as exc:front_errors.append(f'partial diagnostics: {type(exc).__name__}: {exc}')
            try:base=super().close()
            except Exception as exc:
                # Preserve sensor diagnostics even if simulator cleanup itself fails.
                base=dict(ok=False,errors=[f'{type(exc).__name__}: {exc}'])
            record=dict(errors=front_errors,summary=self.front.summary() if self.front else None,
                collector=self.front.collector.summary() if self.front else None,
                final=self.front_final,partial=self.front_partial,callbacks=self.callback_counts,in_flight_peak=self.callback_peak,
                prepare_complete=self.prepare_complete,ticks=self.ticks,
                remaining_callback_events=self.callback_events.qsize(),callback_active=self.callback_active)
            write_json(self.front_folder/'shutdown.json',record)
            base['carla_cleanup_ok']=base['ok']
            base['sensor_pipeline_finalization_ok']=not front_errors and self.front_final is not None
            base['partial_diagnostics_preserved']=self.front_partial is not None
            base['world_restoration_ok']=all(base.get(k) is True for k in ('settings_restored','weather_restored','view_restored','map_unchanged'))
            base['front_shutdown_ok']=not front_errors and self.front_final is not None
            base['ok']=base['ok'] and base['front_shutdown_ok']
            return base
