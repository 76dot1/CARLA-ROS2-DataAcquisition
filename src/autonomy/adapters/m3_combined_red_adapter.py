"""RED-only scenario seam; original CombinedAdapter and sensor lifecycle unchanged."""
import json
import time
import math
from pathlib import Path
from .m3_combined_adapter import CombinedAdapter
from .m2_shadow_adapter import write_json
from ..m3_combined_red import body_audit, validate_perception_route
from ..route import Route
from ..types import Point
from ..m3_raw_writer import RAW_BYTES
from ..m3_lead_loss_evidence import LeadLossEvidence
from dataclasses import asdict
from hashlib import sha256


class RedCombinedAdapter(CombinedAdapter):
    def __init__(self,*args,lead_diagnostics=True,detector_input=384):
        super().__init__(*args)
        if type(detector_input) is not int or detector_input not in (384,512):
            raise ValueError('Unsupported detector input')
        self.detector_input=detector_input
        # Reserve five former periodic RGB slots for four loss bundles + metadata.
        # Two periodic + three color samples at most in 120s; sensor cadence unchanged.
        self.samples.max_images=5;self.samples.budget=5*RAW_BYTES
        self.sample_period=1200
        self.event_writer.max_images=7;self.event_writer.budget=7*RAW_BYTES
        self.red_event_requests=[];self.red_event_records=[];self.lead_commands=[]
        self.lead_loss_evidence=LeadLossEvidence(self.output.name) if lead_diagnostics else None
        assert LeadLossEvidence.disk_reserve<=5*RAW_BYTES

    def load_and_warm(self,weights):
        super().load_and_warm(weights,inference_resolution=self.detector_input)
        if self.lead_loss_evidence is not None:
            self.scheduler.completion_observer=self.lead_loss_evidence.completed

    def on_front_configs(self,configs):
        super().on_front_configs(configs)
        if self.lead_loss_evidence is not None:
            self.association.candidate_trace_sink=self.lead_loss_evidence.association_filters

    def pin_lead_loss(self,clock,reason):
        if self.lead_loss_evidence is not None:
            self.lead_loss_evidence.pin_loss(self.latest_sensor_lead.observation.stamp.frame,clock.frame,reason)

    def finalize_lead_loss(self):
        if self.lead_loss_evidence is None:return {'enabled':False}
        report=self.lead_loss_evidence.finalize(self.output/'lead-loss')
        if self.scheduler is not None:
            report['scheduler_observer_errors']=list(self.scheduler.completion_observer_errors)
        if self.association is not None:
            report['association_trace_errors']=list(self.association.candidate_trace_errors)
        return report

    def request_red_event(self,name,clock):
        if not any(r['name']==name for r in self.red_event_requests+self.red_event_records):
            self.red_event_requests.append(dict(name=name,trigger_frame=clock.frame,trigger_time=clock.timestamp_s))

    def after_ego_prepare(self):
        super().after_ego_prepare()
        expected=sorted((x,y,z) for x in (-2.452479839324951,2.439901828765869)
            for y in (-.9183481335639954,.9183651804924011)
            for z in (.0037063956260681152,1.4939839839935303))
        for actor in (self._vehicle,self.lead):
            actual=sorted((p.x,p.y,p.z) for p in actor.bounding_box.get_local_vertices())
            if actual!=expected:raise RuntimeError('RED planned vehicle bounding-box mismatch')
        write_json(self.output/'body-identity.json',dict(expected_local_corners=expected,match=True))

    def register_static_target(self):
        record = super().register_static_target()
        if any(g['frozen'] or g['green_s'] != 10. or g['yellow_s'] != 3. for g in record['group']):
            raise RuntimeError('RED planning natural-cycle assumption mismatch')
        return record

    def on_signal_frame(self, packet, meta, row):
        super().on_signal_frame(packet, meta, row)
        if self.red_event_requests:
            self.event_writer(packet)
            for event in self.red_event_requests:
                self.red_event_records.append(dict(**event,image_frame=packet.stamp.frame,image_time=packet.stamp.timestamp_s,
                    semantics='next consumed actual RGB; trigger and image frames are separate'))
            self.red_event_requests.clear()
            row['event_full_raw'] = f'events/{packet.stamp.frame:08d}.bgra'

    def validate_prepared_route(self, road_map, points, location_factory, stops):
        result = super().validate_prepared_route(road_map, points, location_factory, stops)
        self.perception_payload = json.loads(Path(self.scenario['perception_route_file']).read_text())
        gate = validate_perception_route(road_map, location_factory, self.perception_payload,
                                        points, stops, self.target)
        write_json(self.output/'perception-route-preflight.json', gate)
        return result

    def configure_sensor_lead(self, control_route):
        # No lead actor/position is used to construct this separate static route.
        p = self.perception_payload['route']
        perception = Route([Point(v['x_m'], v['y_m'], v['z_m']) for v in p])
        super().configure_sensor_lead(perception)
        if self.lead_loss_evidence is not None:
            from ..m3_sensor_lead import route_identity
            path=Path(self.scenario['perception_route_file'])
            self.lead_loss_evidence.context=dict(perception_route_file=str(path),
                perception_file_sha256=sha256(path.read_bytes()).hexdigest(),
                actual_selector_route=route_identity(self.sensor_lead_route),control_route=route_identity(control_route),
                front_configs=[asdict(c) for c in self.front_configs],ego_corners=self.sensor_lead_corners,
                lead_policy=json.loads((self.front_folder.parent/'sensor-lead-policy.json').read_text()))

    def set_lead_phase(self, action, clock):
        if self.lead is None or self.lead.id != self.lead_id or self.scenario_vehicle_ids != (self.lead_id,):
            raise RuntimeError('RED owned lead identity mismatch')
        current = getattr(self, 'red_action', None)
        if (current, action) not in ((None, 'FAST'), ('FAST', 'SLOW'), ('SLOW', 'STOP')):
            raise RuntimeError('Invalid RED lead phase transition')
        self.red_action = action
        record=dict(action=action,frame=clock.frame,simulation_time=clock.timestamp_s,begin_monotonic=time.monotonic(),returned=False)
        self.lead_commands.append(record)
        if action == 'STOP':
            self.lead.disable_constant_velocity()
            self.lead.apply_control(self._carla.VehicleControl(brake=1))
            self.lead_moving = False
        else:
            if action == 'FAST':
                self.lead_move_start = clock.timestamp_s
            self.lead.apply_control(self._carla.VehicleControl())
            self.lead.enable_constant_velocity(self._carla.Vector3D(
                x=self.scenario['lead_fast_mps' if action == 'FAST' else 'lead_slow_mps']))
            self.lead_moving = True
        record.update(returned=True,end_monotonic=time.monotonic())

    def evaluate_pair(self):
        gt = super().evaluate_pair()  # original center road/lane check retained
        axis=self.target['route'][0]['yaw_rad']
        v=gt['lead_gt_velocity_world_mps']
        gt['lead_route_longitudinal_mps']=v[0]*math.cos(axis)-v[1]*math.sin(axis)
        gt['lead_body_audit'] = body_audit(self._road_map, self._carla.Location,
                                          gt['lead_world_corners'], self.target, self.scenario)
        front = gt['lead_body_audit']['front_m']
        if getattr(self, 'red_action', None) is None and gt['lead_stop_margin_m'] <= .25:
            raise RuntimeError('Lead crossed before authorized scenario phase')
        if self.lead_moving and front+self.scenario['braking_reserve_m'] > self.scenario['lead_front_max_m']:
            raise RuntimeError('LEAD_BRAKING_RESERVE_EXHAUSTED')
        return gt
