"""One B2B/Natural capture owner, two perception consumers of immutable packets."""
from collections import OrderedDict
from dataclasses import asdict
import json
from types import SimpleNamespace
from .m3_signal_control_adapter import SignalControlAdapter
from .m3_detector_adapter import M3DetectorAdapter
from .m2_shadow_adapter import write_json
from ..m3_single_lead import DetectorBridge
from ..m3_radar_startup import RadarStartupCollector
from ..m3_shadow_collector import HistoryPolicy
from ..m3_raw_writer import RAW_BYTES
from ..m3_radar_camera import RadarCameraShadow
from ..m3_cleanup_audit import cleanup_audit,CATEGORIES


class CombinedAdapter(SignalControlAdapter):
    def __init__(self,folder,target,policy,scenario):
        super().__init__(folder,target,policy);self.scenario=scenario
        self.bridge=DetectorBridge();self.scheduler=self.startup=self.association=None
        self.record_capacity=1240;self.model_record={};self.memory_records=[]
        self.sensor_egos=OrderedDict();self.sensor_lead_rows=[];self.sensor_lead_clock=None
        self.latest_sensor_lead=None;self.latest_sensor_lead_timing=None
        self.lead=None;self.lead_collision=None;self.lead_id=None;self.scenario_vehicle_ids=()
        self.lead_moving=False;self.lead_move_start=None;self.detector_final=None
        self.radar_validity=[];self.gt_frames=OrderedDict();self.gap_shadow=True

    configure_sensor_lead=M3DetectorAdapter.configure_sensor_lead
    gpu_sample=M3DetectorAdapter.gpu_sample
    load_and_warm=M3DetectorAdapter.load_and_warm
    gap_gt_record=M3DetectorAdapter.gap_gt_record

    def after_ego_prepare(self):
        super().after_ego_prepare()
        c=self._carla;p=self.scenario['lead_pose'];bp=self._world.get_blueprint_library().find(self._vehicle.type_id)
        self.lead=self._world.spawn_actor(bp,c.Transform(c.Location(x=p['x_m'],y=-p['y_m'],z=.5),c.Rotation(yaw=-p['yaw_rad']*180/3.141592653589793)))
        self.lead_id=self.lead.id;self.scenario_vehicle_ids=(self.lead_id,)
        self.lead.apply_control(c.VehicleControl(brake=1))
        self.lead_collision=self._world.spawn_actor(self._world.get_blueprint_library().find('sensor.other.collision'),c.Transform(),attach_to=self.lead)
        self._sensors.append(self.lead_collision)
        self.lead_collision.listen(lambda e:self._events.put(dict(frame=e.frame,timestamp_s=e.timestamp,owner='scenario_lead',other_actor_id=e.other_actor.id)))

    def check_initial_lead(self):
        self.initial_gt=self.evaluate_pair()
        if abs(self.initial_gt['longitudinal_gt_gap_m']-self.scenario['initial_gap_m'])>.5:raise RuntimeError('Initial lead gap mismatch')
        write_json(self.output/'lead-initial.json',self.initial_gt)

    def on_front_configs(self,configs):
        self.front_configs=configs
        self.startup=RadarStartupCollector(self.output.name,*configs,HistoryPolicy(16,16,128,RAW_BYTES,256))
        self.association=RadarCameraShadow(self.output.name,*configs,record_capacity=self.record_capacity)

    def on_front_packet(self,item):
        super().on_front_packet(item) # same immutable RGB, independent bounded signal queue
        with self.bridge.lock:
            result=self.startup.push(item.packet,clock=self.bridge.clock)
            if result.collection.status=='REJECTED':raise RuntimeError('Radar startup mirror rejected packet')
            if result.radar_velocity:
                if len(self.radar_validity)>=2450:raise RuntimeError('Radar diagnostics budget exceeded')
                self.radar_validity.append(asdict(result.radar_velocity))
                self.association.retain(item.packet,result.radar_velocity,clock=self.bridge.clock)
        self.bridge.consume(item.packet) # nonblocking latest-frame scheduler, never steals RGB queue

    def on_tick_snapshot(self):
        super().on_tick_snapshot();self.bridge.publish_clock(self.clock())

    def start_detector_window(self):
        start=self.clock()
        # Same stride/latest-frame machinery; only this scenario's bounded duration differs.
        with self.bridge.lock:
            self.bridge.window=SimpleNamespace(admits=lambda stamp:stamp.frame>start.frame and start.timestamp_s<stamp.timestamp_s<start.timestamp_s+120.,overlay_frames=())
            self.scheduler.arm(start);self.bridge.scheduler=self.scheduler;self.bridge.latest=None
        return start

    def consume_lead(self,ego=None,clock=None):
        if self.scheduler is None:return
        if len(self.sensor_egos)>64:
            for key in list(self.sensor_egos)[:-64]:del self.sensor_egos[key]
        M3DetectorAdapter.consume_sensor_lead(self,ego,clock)

    def control_sensor_step(self):
        self.consume_lead(clock=self.clock())
        clock,ego=super().control_sensor_step()
        self.consume_lead(ego,clock)
        return clock,ego

    def on_signal_frame(self,packet,meta,row):
        super().on_signal_frame(packet,meta,row)
        if row['phase'] in ('GREEN_LEAD_HOLD','LEAD_MOVE','EGO_RESTART') and row['phase'] not in self.event_phases:
            self.event_writer(packet);self.event_phases.add(row['phase'])
            row['event_full_raw']=f'events/{packet.stamp.frame:08d}.bgra'

    def evaluate_pair(self):
        e=self._snapshot.find(self._vehicle.id);l=self._snapshot.find(self.lead_id)
        if e is None or l is None:raise RuntimeError('Owned actor missing in snapshot')
        gt=self.gap_gt_record(e,l)
        w=self._road_map.get_waypoint(l.get_transform().location)
        if (w.road_id,w.lane_id)!=(self.target['road'],self.target['lane']):raise RuntimeError('Scenario lead lane departure')
        import math
        axis=self.target['route'][0]['yaw_rad'];sx,sy,_=self.target['stop_world']
        gt['lead_stop_margin_m']=min((sx-x)*math.cos(axis)+(-sy+y)*math.sin(axis) for x,y,z in gt['lead_world_corners'])
        return gt

    def advance_scenario(self,clock,start=False):
        if start and self.lead_move_start is None:
            self.lead_move_start=clock.timestamp_s;self.lead.apply_control(self._carla.VehicleControl())
            self.lead.enable_constant_velocity(self._carla.Vector3D(x=self.scenario['lead_motion_mps']));self.lead_moving=True
        if self.lead_moving and clock.timestamp_s-self.lead_move_start>=self.scenario['lead_motion_s']:
            self.lead.disable_constant_velocity();self.lead.apply_control(self._carla.VehicleControl(brake=1));self.lead_moving=False

    def close(self):
        errors=[];owned=[a.id for a in [self._vehicle,self.lead,*self._sensors] if a is not None];actions=[]
        self.bridge.stop()
        if self.scheduler is not None:
            self.detector_final=self.scheduler.finish(5);write_json(self.output/'detector-shutdown.json',self.detector_final)
            if self.detector_final['failure'] or self.detector_final['worker_alive']:errors.append('Detector drain failed')
        if self.lead is not None:
            try:
                if self.lead_moving:self.lead.disable_constant_velocity()
                self.lead.apply_control(self._carla.VehicleControl(brake=1))
            except Exception as e:errors.append(str(e))
        for actor in (self.lead_collision,self.lead):
            if actor is None:continue
            try:
                if actor is self.lead_collision:actor.stop()
                ok=bool(actor.destroy());actions.append(dict(actor_id=actor.id,result=ok,evidence='DIRECT_DESTROY_RETURN'))
                if not ok:errors.append('Destroy returned false')
                if actor in self._sensors:self._sensors.remove(actor)
            except Exception as e:errors.append(str(e))
        base=super().close()
        for i in owned:
            if i not in [x['actor_id'] for x in actions]:actions.append(dict(actor_id=i,result=base.get('destroy_'+str(i)),evidence='BASE_CLEANUP_RECORD'))
        try:
            actors=self._world.get_actors();post={k:[a.id for a in actors.filter(k)] for k in CATEGORIES};error=None
        except Exception as e:post=None;error=str(e)
        audit=cleanup_audit(owned,[a['actor_id'] for a in actions],actions,post,verification_error=error)
        base.update(scenario_cleanup=audit,detector_errors=errors);base['ok']=base['ok'] and not errors and audit['cleanup_verdict']=='PASS'
        # Immutable diagnostics, no GT correction to selector outputs.
        write_json(self.output/'sensor-lead-observations.json',[dict(camera_frame=r['camera_frame'],radar_frame=r['radar_frame'],timestamp_s=r['timestamp_s'],observation=r['selection']['observation'],evidence=r['selection']['evidence'],candidate_index=r['selection']['candidate_index'],bbox=r['selection']['bbox'],timing=r['timing'],diagnostics=r['selection']['diagnostics'],selector_trace_summary=r.get('selector_trace_summary')) for r in self.sensor_lead_rows])
        if self.association is not None:
            write_json(self.output/'association-summary.json',self.association.summary())
            event_frames={r['frame'] for r in self.event_writer.ledger}
            selected=[r for r in self.association.records() if r['camera_frame'] in event_frames]
            write_json(self.output/'association-events.json',selected)
        write_json(self.output/'radar-velocity-validity.json',self.radar_validity)
        return base
