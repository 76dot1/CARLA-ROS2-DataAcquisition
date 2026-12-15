"""One borrowed-Ego actuator and separate GT supervisor/evaluator for M4.

No Client, tick, vehicle creation, autopilot, or borrowed-actor destruction.
The normal command is supplied by the sensor-only core. GT can only veto it.
"""
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import os
import threading
import time
import json
import math
from pathlib import Path
import queue
from types import SimpleNamespace

from .m1_adapter import internal_pose, listening
from .m3_detector_adapter import M3DetectorAdapter
from ..m2_closed_loop import gt_sample
from ..m2_readiness import brake_candidate
from ..m3_follow import follow_stamp_fresh
from ..m3_sensor_lead import LeadSelection
from ..scenario_evaluation import StationaryLeadEvaluation, StopSample
from ..sensor_contract import EgoEstimate, SimulationClock
from ..types import ControlCommand, EgoState, Source, finite
from .scenario_lifecycle import LifecycleJournal


@dataclass(frozen=True)
class ActuationCriteria:
    """Trial thresholds require explicit confirmation; no implicit actual PASS."""
    approach_m: float = 1.
    final_gap_min_m: float | None = None
    final_gap_max_m: float | None = None
    minimum_safe_gap_m: float | None = None
    approved: bool = False
    initial_gap_min_m: float | None = None
    initial_gap_max_m: float | None = None

    def validate(self):
        values=(self.approach_m,self.final_gap_min_m,self.final_gap_max_m,self.minimum_safe_gap_m,
                self.initial_gap_min_m,self.initial_gap_max_m)
        if self.approved is not True or not all(finite(v) and v>0 for v in values):
            raise ValueError('EXPLICIT_APPROVED_TRIAL_CRITERIA_REQUIRED')
        if not self.minimum_safe_gap_m <= self.final_gap_min_m <= self.final_gap_max_m:
            raise ValueError('INCONSISTENT_GAP_CRITERIA')
        if not self.minimum_safe_gap_m <= self.initial_gap_min_m <= self.initial_gap_max_m:
            raise ValueError('INCONSISTENT_INITIAL_GAP_CRITERIA')


class ScenarioActuation:
    """Bounded single writer; caller owns worker/sensor timeout and SR ticks.

    arm() requires same-process session and exclusive-controller attestations.
    It first holds brake, then owns two collision subscriptions. Every normal
    step rechecks both attestations. Exceptions latch STOP; no automatic resume.
    Sensor/worker calls must be bounded by their owners; their exception handler
    calls emergency_stop immediately. This object never starts a second writer.
    """
    def __init__(self, world, ego, lead, route, output, *, carla_api, session_id,
                 validate_session, exclusive_writer_check, criteria=ActuationCriteria(),
                 enabled=False, preparation=None, brake_only=False, phase_contract=None,phase_brake_profile=None):
        if type(brake_only) is not bool:raise ValueError('EXPLICIT_BRAKE_ONLY_MODE_REQUIRED')
        self.brake_only=brake_only
        from .scenario_live3_authority import REMOTE_FOLLOW_PROFILE
        from ..scenario_conflict import PROFILE as CONFLICT_PROFILE
        self.remote_follow=phase_brake_profile==REMOTE_FOLLOW_PROFILE
        self.moving_crossing=phase_brake_profile=='moving_crossing_stop_v1'
        self.conflict_stop=phase_brake_profile==CONFLICT_PROFILE or self.moving_crossing
        self.phase_enabled=phase_brake_profile is not None
        self.phase_brake_only=self.phase_enabled and not self.remote_follow and not self.conflict_stop
        if self.phase_enabled:
            from .scenario_diagnostic import require_offline_profile
            require_offline_profile(phase_brake_profile,world,phase_contract)
            if brake_only:raise ValueError('PHASE_BRAKE_ONLY_SELECTION_CONFLICT')
        if type(enabled) is not bool or not callable(validate_session) or not callable(exclusive_writer_check):
            raise ValueError('Explicit actuation gate and session/writer validators required')
        if ego.id==lead.id or not session_id:
            raise ValueError('Distinct borrowed ego/lead and explicit session required')
        self.world,self.ego,self.lead,self.route=world,ego,lead,route
        self.api,self.session_id=carla_api,session_id
        self.validate_session,self.writer_check=validate_session,exclusive_writer_check
        self.criteria,self.enabled=criteria,enabled
        self.world_id,self.ego_id,self.lead_id=world.id,ego.id,lead.id
        self.phase_contract=phase_contract
        if phase_contract is not None:
            from .scenario_phase import PhaseContract
            if type(phase_contract) is not PhaseContract:raise ValueError('EXPLICIT_OFFLINE_PHASE_REQUIRED')
            phase_contract.bind_boundary(self)
        self.armed=False;self.closed=False;self.abort_reason=None;self.started=False;self.finalized=False
        self.last_clock=None;self.last_application=None;self.last_truth=None
        self.pending_control=None;self.pending_sample=None;self.confirmed_control=None
        self.readback_errors=[];self.normal_requests=0;self.normal_confirmations=0
        self.diagnostic_requests=0;self.diagnostic_confirmations=0
        self.normal_frames=set();self.collisions=[];self.events=queue.Queue()
        self.collision_sensors=[];self.callback_closed=False;self.evaluation=None
        self.supervisor_interventions=[];self.application_errors=[];self.cleanup_errors=[]
        self.last_final_gap=None;self._start_clock=None;self._gt_hint=0;self._sensor_hint=0
        self.initial_gap_records=[];self.initial_preparation_checked=False
        self.crossing_rows=[];self.crossing_config=None
        if self.moving_crossing:
            from .scenario_crossing_scene import load
            self.crossing_config=load(Path(__file__).resolve().parents[3])
        self.preparation=preparation  # Mandatory in the live runner; optional for isolated actuator tests.
        self.output=Path(output);self.output.mkdir(parents=True,exist_ok=True)
        self.lifecycle=LifecycleJournal(self.output)
        self.stream=(self.output/'actuation-evaluation.jsonl').open('x',encoding='utf8')

    def _record(self, row):
        row={'session_id':self.session_id,'utc':datetime.now(timezone.utc).isoformat(),
             'monotonic_ns':time.monotonic_ns(),'pid':os.getpid(),'thread_id':threading.get_native_id(),**row}
        phase=self.phase_contract
        if phase and phase.brake is not None and phase.brake['status'] not in ('CONFIRMED','NOT_VERIFIED'):
            if not hasattr(self,'deferred_records'):self.deferred_records=[]
            self.deferred_records.append(row);return row
        self.stream.write(json.dumps(row,allow_nan=False)+'\n');self.stream.flush()
        return row

    def _clock(self):
        snapshot=self.world.get_snapshot()
        return SimulationClock(snapshot.timestamp.elapsed_seconds,snapshot.frame)

    def _binding(self):
        self.validate_session(self.ego)
        if self.writer_check() is not True:raise RuntimeError('EXCLUSIVE_CONTROLLER_NOT_CONFIRMED')
        if (self.world.id!=self.world_id or not self.ego.is_alive or not self.lead.is_alive
                or self.ego.id!=self.ego_id or self.lead.id!=self.lead_id
                or self.lead.get_world().id!=self.world_id):
            raise RuntimeError('ACTUATOR_WORLD_OR_ACTOR_CHANGED')
        settings=self.world.get_settings()
        if not settings.synchronous_mode or not math.isclose(settings.fixed_delta_seconds,.05,abs_tol=1e-7):
            raise RuntimeError('SINGLE_SYNC_TICK_CONTRACT_LOST')

    def arm(self, session_id):
        if self.closed or self.armed or not self.enabled or session_id!=self.session_id:
            raise RuntimeError('ACTUATION_NOT_AUTHORIZED_FOR_SESSION')
        self.criteria.validate();self._binding()
        self._start_clock=self._clock();self.armed=True
        self.evaluation=StationaryLeadEvaluation(approach_m=self.criteria.approach_m,
            final_gap_m=self.criteria.final_gap_min_m,criteria_approved=True)
        try:
            # Before first sensor callback or waiting for a future SR tick.
            self._apply(brake_candidate(self._start_clock),self._start_clock,'PREPARATION_BRAKE')
            ego_snapshot,lead_snapshot=self._same_frame_actors(self._start_clock)
            gap=M3DetectorAdapter.gap_gt_record(SimpleNamespace(_vehicle=self.ego,lead=self.lead),
                ego_snapshot,lead_snapshot)
            self._check_initial_gap(self._start_clock,gap,'ARM')
            for owner,actor in (('ego',self.ego),('lead',self.lead)):
                sensor=self.world.spawn_actor(self.world.get_blueprint_library().find('sensor.other.collision'),
                    self.api.Transform(),attach_to=actor)
                self.collision_sensors.append(sensor)
                sensor.listen(lambda event,owner=owner:self._collision(owner,event))
                if not sensor.is_alive or not listening(sensor):raise RuntimeError('COLLISION_SUBSCRIPTION_FAILED')
            self._record({'event':'ARMED','clock':asdict(self._start_clock),'criteria':asdict(self.criteria),
                'initial_physical_gap_and_poses':gap,
                'borrowed_ego_id':self.ego_id,'borrowed_lead_id':self.lead_id,
                'owned_collision_sensor_ids':[s.id for s in self.collision_sensors]})
        except BaseException as exc:
            self.emergency_stop('ARM_FAILURE:'+str(exc),self._start_clock)
            self.close();raise
        return True

    def _collision(self,owner,event):
        if self.callback_closed:return
        try:
            item={'owner':owner,'frame':event.frame,'timestamp_s':event.timestamp,
                  'other_actor_id':event.other_actor.id,'role':'EVALUATION_AND_SAFETY_ONLY'}
        except Exception as exc:item={'callback_error':type(exc).__name__}
        self.events.put(item)

    def _collect(self,clock):
        ego,lead=self._same_frame_actors(clock)
        while True:
            try:self.collisions.append(self.events.get_nowait())
            except queue.Empty:break
        if len(self.collision_sensors)!=2 or any(not s.is_alive or not listening(s) for s in self.collision_sensors):
            raise RuntimeError('COLLISION_SUBSCRIPTION_LOST')
        transform,velocity=ego.get_transform(),ego.get_velocity()
        point,yaw=internal_pose(transform.location.x,transform.location.y,transform.location.z,transform.rotation.yaw)
        from ..types import Stamp
        truth=EgoState(point,math.sqrt(velocity.x**2+velocity.y**2+velocity.z**2),yaw,
            Stamp(Source.GROUND_TRUTH,clock.timestamp_s,clock.frame,True))
        # Reuse the existing same-snapshot bumper support-plane implementation.
        gap=M3DetectorAdapter.gap_gt_record(SimpleNamespace(_vehicle=self.ego,lead=self.lead),ego,lead)
        road_map=self.world.get_map();margins=[];body_lanes=[]
        for vertex in self.ego.bounding_box.get_world_vertices(transform):
            wp=road_map.get_waypoint(vertex,project_to_road=True,lane_type=self.api.LaneType.Driving)
            if wp is None or wp.is_junction or (wp.road_id,wp.lane_id)!=(12,-1):
                margins.append(-999.);body_lanes.append(None);continue
            center=wp.transform.location;angle=math.radians(wp.transform.rotation.yaw)
            margins.append(wp.lane_width/2-abs(-math.sin(angle)*(vertex.x-center.x)+math.cos(angle)*(vertex.y-center.y)))
            body_lanes.append([wp.road_id,wp.lane_id])
        if not margins:raise RuntimeError('MISSING_BODY_GEOMETRY')
        sample=gt_sample(truth,self.route,min(margins),clock.timestamp_s-self._start_clock.timestamp_s,
            self.last_clock.frame if self.last_clock else clock.frame,0.,self._gt_hint)
        self._gt_hint=sample['segment']
        actors=self.world.get_actors()
        traffic={'other_vehicles':[a.id for a in actors.filter('vehicle.*') if a.id not in (self.ego_id,self.lead_id)],
                 'walkers':[a.id for a in actors.filter('walker.*')],
                 'relevant_signal':bool(self.ego.is_at_traffic_light())}
        response=None
        if self.last_application and clock.frame>self.last_application['clock']['frame']:
            response={'observed_frame':clock.frame,'prior_application_frame':self.last_application['clock']['frame'],
                'gt_speed_mps':truth.speed_mps,'applied_api_returned':self.last_application['api_returned'],
                'physical_snapshot_observed':True,'desired_response_confirmed':False,
                'meaning':'observed physical response; not proof command caused or achieved desired motion'}
            if self.last_truth:
                dt=clock.timestamp_s-self.last_truth.stamp.timestamp_s
                response['gt_acceleration_mps2']=(truth.speed_mps-self.last_truth.speed_mps)/dt if dt>0 else None
        self.last_truth=truth
        preparation_geometry={}
        crossing_motion=None
        if self.moving_crossing:
            from .scenario_crossing_scene import target_inside_road,motion_record
            inside=target_inside_road(self.lead,lead,road_map,self.api,self.crossing_config)
            crossing_motion=motion_record(clock,gap,inside)
            # Settling remains checked by ActorPreparation's unchanged 2s/1s gates.
            if not self.preparation or self.preparation.ready:self.crossing_rows.append(crossing_motion)
        if self.preparation and not self.preparation.ready:
            for prefix,actor,state in (('ego',self.ego,ego),('lead',self.lead,lead)):
                if prefix=='lead' and self.moving_crossing:
                    preparation_geometry[prefix]=crossing_motion['target_inside_road'];continue
                inside=True
                for vertex in actor.bounding_box.get_world_vertices(state.get_transform()):
                    if not all(finite(v) for v in (vertex.x,vertex.y,vertex.z)):
                        inside=False;break
                    wp=road_map.get_waypoint(vertex,project_to_road=True,lane_type=self.api.LaneType.Driving)
                    if wp is None or wp.is_junction or (wp.road_id,wp.lane_id)!=(12,-1):
                        inside=False;break
                    angle=math.radians(wp.transform.rotation.yaw);center=wp.transform.location
                    if abs(-math.sin(angle)*(vertex.x-center.x)+math.cos(angle)*(vertex.y-center.y))>wp.lane_width/2:
                        inside=False;break
                preparation_geometry[prefix]=inside
        return truth,{'sample':sample,'gap':gap,'traffic':traffic,'collisions':list(self.collisions),
                      **({'crossing_motion':crossing_motion} if self.moving_crossing else {}),
                      'preparation_geometry':preparation_geometry,
                      'body_lanes':body_lanes,'prior_command_response':response}

    def _same_frame_actors(self,clock):
        snapshot=self.world.get_snapshot()
        if (snapshot.frame!=clock.frame or
                not math.isclose(snapshot.timestamp.elapsed_seconds,clock.timestamp_s,rel_tol=0,abs_tol=1e-8)):
            raise RuntimeError('GT_CONTROL_FRAME_TIME_MISMATCH')
        ego=snapshot.find(self.ego_id);lead=snapshot.find(self.lead_id)
        if ego is None or lead is None:raise RuntimeError('BORROWED_ACTOR_MISSING_FROM_SNAPSHOT')
        return ego,lead

    def _check_initial_gap(self,clock,gap,phase):
        actual=gap['longitudinal_gt_gap_m']
        passed=(finite(actual) and self.criteria.initial_gap_min_m<=actual<=self.criteria.initial_gap_max_m)
        record={'event':'INITIAL_GAP_CHECK','phase':phase,'clock':asdict(clock),
            'gt_gap_m':actual,'approved_min_m':self.criteria.initial_gap_min_m,
            'approved_max_m':self.criteria.initial_gap_max_m,'passed':passed,
            'role':'TRIAL_PLACEMENT_GATE_ONLY; never supplied to the sensor core'}
        self.initial_gap_records.append(record);self._record(record)
        if not passed:raise RuntimeError('INITIAL_GT_GAP_OUT_OF_APPROVED_RANGE')

    def _supervise(self,gt,*,settling=False):
        sample,gap,traffic=gt['sample'],gt['gap'],gt['traffic']
        reasons=[]
        if gt['collisions']:reasons.append('COLLISION_OR_COLLISION_CALLBACK_ERROR')
        if (sample['lane_margin_m']<0 or abs(sample['cross_track_m'])>1
                or not -.5<=sample['progress_m']<=self.route.length+1):reasons.append('BODY_OR_ROUTE_VIOLATION')
        if traffic['other_vehicles'] or traffic['walkers'] or traffic['relevant_signal']:
            reasons.append('UNEXPECTED_TRAFFIC_OR_SIGNAL')
        if gap['longitudinal_gt_gap_m']<self.criteria.minimum_safe_gap_m:
            reasons.append('APPROVED_GT_MINIMUM_GAP_GUARD')
        if not settling and not self.moving_crossing and gap['lead_gt_speed_mps']>.2:reasons.append('STATIONARY_LEAD_MOVED')
        if self.moving_crossing and not settling:
            from .scenario_crossing_scene import safety_errors
            reasons.extend(safety_errors(gt['crossing_motion'],self.crossing_config))
        if self.remote_follow and gap['ego_gt_speed_mps']>10/3.6:
            reasons.append('REMOTE_FOLLOW_GT_SPEED_LIMIT_10_KMH')
        values=[sample['lane_margin_m'],sample['cross_track_m'],sample['progress_m'],
                gap['longitudinal_gt_gap_m'],gap['ego_gt_speed_mps'],gap['lead_gt_speed_mps']]
        if not all(finite(v) for v in values):reasons.append('NONFINITE_GT_SAFETY_RECORD')
        return reasons

    def crossing_motion_summary(self):
        from .scenario_crossing_scene import summary
        return summary(self.crossing_rows,self.crossing_config)

    def _sensor_lead_valid(self,estimate,selection,clock,detail):
        if (type(estimate) is not EgoEstimate or estimate.status!='READY' or type(estimate.ego) is not EgoState
                or estimate.ego.stamp.source not in (Source.SENSOR,Source.DERIVED)
                or not estimate.ego.stamp.fresh(clock.timestamp_s,0.,clock.frame)
                or estimate.ego.stamp.frame!=clock.frame or len(estimate.origins)!=4
                or not estimate.ego.position.valid() or not finite(estimate.ego.speed_mps)
                or estimate.ego.speed_mps<0 or not finite(estimate.ego.yaw_rad)
                or any(o.stamp.source is not Source.SENSOR or
                    not o.stamp.fresh(clock.timestamp_s,.1,clock.frame) or
                    o.stamp.frame!=clock.frame-(1 if index<2 else 0)
                    for index,o in enumerate(estimate.origins))
                or type(selection) is not LeadSelection):return False
        origins=estimate.origins
        if (len({o.sensor_id for o in origins})!=2 or
                [o.sensor_id for o in origins[:2]]!=[o.sensor_id for o in origins[2:]] or
                origins[0].stamp.timestamp_s!=origins[1].stamp.timestamp_s or
                origins[2].stamp.timestamp_s!=origins[3].stamp.timestamp_s or
                origins[3].stamp.timestamp_s!=estimate.ego.stamp.timestamp_s or
                not math.isclose(origins[2].stamp.timestamp_s-origins[0].stamp.timestamp_s,.05,abs_tol=1e-7)):
            return False
        obs,proof=selection.observation,selection.evidence
        return (obs.exists is True and obs.on_route is True and obs.stamp.source in (Source.SENSOR,Source.DERIVED)
            and proof.coverage_valid is True and not proof.invalid_reason and len(proof.origins)>=2
            and finite(obs.gap_m) and obs.gap_m>=0 and finite(obs.relative_speed_mps)
            and all(o.stamp.source is Source.SENSOR for o in proof.origins)
            and all(follow_stamp_fresh(s,clock) for s in (obs.stamp,*(o.stamp for o in proof.origins)))
            and max(o.stamp.timestamp_s for o in proof.origins)-min(o.stamp.timestamp_s for o in proof.origins)<=.25
            and detail.get('state')=='RUNNING' and detail.get('behavior') in ('CRUISE','FOLLOW')
            and detail.get('observation_status')=='VALID_LEAD'
            and detail.get('controller_input_origin')=='SENSOR_ONLY'
            and 'lead_gap_limit' in (detail.get('target') or {}).get('reasons',()))

    def _apply(self,command,clock,reason):
        if self.conflict_stop and (command.throttle,command.brake,command.steer)!=(0.,1.,0.):
            raise RuntimeError('CONFLICT_STOP_POSITIVE_OR_NONSTOP_PROPOSAL')
        # Diagnostic-only final hardware/API boundary, including emergency calls.
        if self.brake_only:
            command=brake_candidate(clock);reason='BRAKE_ONLY:'+reason
        if self.phase_brake_only:
            command=brake_candidate(clock)  # Last API boundary, including every exception path.
        intent={'event':'APPLICATION','clock':asdict(clock),'command':asdict(command),
                'reason':reason,'attempted':False,'api_returned':False,'physical_response':'NEXT_SNAPSHOT_REQUIRED'}
        self._record({**intent,'event':'APPLICATION_INTENT'})
        intent['attempted']=True
        native_entered=False
        try:
            normal=reason.startswith(('NORMAL_SENSOR_','PHASE_DIAGNOSTIC:'))
            if self.phase_enabled:
                api_command=self.api.VehicleControl(steer=-command.steer,throttle=command.throttle,brake=command.brake)
                intent['api_requested']={name:getattr(api_command,name) for name in
                    ('throttle','brake','steer','hand_brake','reverse','manual_gear_shift','gear')}
            if self.phase_contract:self.phase_contract.before_apply(command,clock,normal)
            native_entered=True
            self.ego.apply_control(api_command if self.phase_enabled else
                self.api.VehicleControl(steer=-command.steer,throttle=command.throttle,brake=command.brake))
            intent['api_returned']=True
            if self.phase_contract:self.phase_contract.after_apply(clock,normal)
        except BaseException as exc:
            if self.phase_contract and native_entered and not intent['api_returned']:
                self.phase_contract.apply_failed(exc)
            intent['error']=type(exc).__name__+':'+str(exc);self.application_errors.append(intent['error'])
            self._record(intent);raise
        self.last_application=intent
        if not self.brake_only:
            self.pending_control=intent
            if reason.startswith('NORMAL_SENSOR_'):self.normal_requests+=1
            if reason.startswith('PHASE_DIAGNOSTIC:'):self.diagnostic_requests+=1
        self._record(intent)
        return intent

    def confirm_previous(self,clock):
        """Read the episode cache only after SR's next tick; never tick here.

        CARLA 0.9.16 Vehicle::GetControl reads ActorSnapshot, not the last
        ApplyControl RPC. Snapshot sandwich and exact next frame reject old or
        racing cache data. 1e-7 covers float32 control serialization only.
        """
        if self.brake_only:return None
        pending=self.pending_control
        if pending is None:return self.confirmed_control
        expected=actual=flags=None
        try:
            if self.phase_contract:self.phase_contract.before_readback()
            self._binding()
            sent=pending['clock']
            if (not clock.valid() or clock.frame!=sent['frame']+1 or not math.isclose(
                    clock.timestamp_s-sent['timestamp_s'],.05,rel_tol=0,abs_tol=1e-7)):
                raise RuntimeError('CONTROL_READBACK_FRAME_UNCONFIRMED')
            before=self._clock()
            control=self.ego.get_control()
            after=self._clock()
            if before!=clock or after!=clock:raise RuntimeError('CONTROL_READBACK_SNAPSHOT_CHANGED')
            expected={key:pending['command'][key] for key in ('throttle','brake','steer')}
            expected['steer']=-expected['steer']  # internal -> CARLA steering convention
            actual={key:getattr(control,key) for key in expected}
            if not all(finite(v) for v in actual.values()):raise RuntimeError('NONFINITE_CONTROL_READBACK')
            flags={key:getattr(control,key) for key in ('hand_brake','reverse','manual_gear_shift')}
            # Automatic gear is a simulator result, not a requested manual gear.
            if any(type(v) is not bool or v for v in flags.values()):
                raise RuntimeError('CONTROL_READBACK_FLAGS_MISMATCH')
            if any(not math.isclose(actual[k],v,rel_tol=0,abs_tol=1e-7) for k,v in expected.items()):
                raise RuntimeError('CONTROL_READBACK_VALUE_MISMATCH')
            confirmed={'event':'CONTROL_CONFIRMED','request_clock':sent,'readback_clock':asdict(clock),
                'expected':expected,'actual':actual,'flags':flags,'gear':control.gear,
                'reason':pending['reason'],'matched':True}
            self._record(confirmed)
            if pending['reason'].startswith('NORMAL_SENSOR_'):self.normal_confirmations+=1
            if pending['reason'].startswith('PHASE_DIAGNOSTIC:'):self.diagnostic_confirmations+=1
            if self.pending_sample is not None:self.evaluation.observe(self.pending_sample)
            self.pending_sample=None;self.pending_control=None;self.confirmed_control=confirmed
            if self.phase_contract:self.phase_contract.readback(self,clock)
            return confirmed
        except BaseException as exc:
            self.pending_sample=None
            reason=type(exc).__name__+':'+str(exc)
            self.readback_errors.append(reason)
            try:
                self._record({'event':'CONTROL_UNCONFIRMED','request_clock':pending['clock'],
                    'readback_clock':asdict(clock),'reason':reason,'expected':expected,
                    'actual':{k:v if finite(v) else repr(v) for k,v in actual.items()} if actual else None,
                    'flags':flags})
            finally:self.emergency_stop(reason,clock)
            raise

    def normal_stop_candidate(self):
        """Evaluation candidate only; cleanup and external exit gates still apply."""
        e=self.evaluation
        return bool(e and e.samples and e.approached and e.moving and e.hold.passed()
            and not e.errors and not self.abort_reason and not self.readback_errors
            and self.pending_control is None and self.normal_requests==self.normal_confirmations
            and self.last_final_gap is not None
            and self.criteria.final_gap_min_m<=self.last_final_gap<=self.criteria.final_gap_max_m)

    def check_terminal_safety(self,clock,*,normal_stop):
        """Drain late collisions and reuse the existing GT veto on the final tick."""
        truth,gt=self._collect(clock)
        reasons=self._supervise(gt,settling=self.preparation is not None and not self.preparation.ready)
        gap=gt['gap']['longitudinal_gt_gap_m']
        if normal_stop and (truth.speed_mps>.2 or
                not self.criteria.final_gap_min_m<=gap<=self.criteria.final_gap_max_m):
            reasons.append('TERMINAL_NORMAL_STOP_NOT_HELD')
        self._record({'event':'TERMINAL_SAFETY_READBACK','clock':asdict(clock),'gt':gt,'reasons':reasons})
        if reasons:
            self.supervisor_interventions.append({'clock':asdict(clock),'reasons':reasons})
            terminal_reason='TERMINAL_SAFETY:'+','.join(reasons)
            self.abort_reason=self.abort_reason or terminal_reason
            self.evaluation.errors.add('ABORT_OR_SUPERVISOR_INTERVENTION')
            return terminal_reason
        return None

    def _moving_stop_valid(self,estimate,selection,clock,detail,conflicts):
        from ..ros2_contract import ScenarioMovingRequest,_scenario_request
        try:
            _scenario_request(ScenarioMovingRequest(self.phase_contract.binding,'actuation-check',clock,estimate,selection,conflicts))
        except (ValueError,TypeError,AttributeError):return False
        return (detail.get('state')=='RUNNING' and detail.get('observation_status')=='VALID_CONFLICT_STOP'
            and detail.get('observation')==(asdict(selection.observation) if selection is not None else None)
            and detail.get('controller_input_origin')=='SENSOR_ONLY'
            and detail.get('conflict_constraint',{}).get('actual_ready') is False)

    def step(self,proposal,estimate,selection,clock,detail,*,ready=False,conflicts=None):
        if not self.armed or self.closed or self.finalized:raise RuntimeError('ACTUATION_NOT_ARMED_OR_FINALIZED')
        try:
            self._binding()
            if type(clock) is not SimulationClock or not clock.valid():raise RuntimeError('INVALID_ACTUATION_CLOCK')
            if clock.frame in self.normal_frames:raise RuntimeError('DUPLICATE_COMMAND_FRAME')
            if self.last_clock and (clock.frame!=self.last_clock.frame+1 or not math.isclose(
                    clock.timestamp_s-self.last_clock.timestamp_s,.05,rel_tol=0,abs_tol=1e-7)):
                raise RuntimeError('ACTUATION_CLOCK_GAP')
            self.normal_frames.add(clock.frame)
            if not self.brake_only:
                # arm() may precede the first tree update in the same snapshot.
                # Only another preparation brake is allowed there, never motion.
                same_preparation=(not ready and not self.started and self.pending_control is not None
                    and self.pending_control['clock']==asdict(clock))
                if not same_preparation:self.confirm_previous(clock)
            truth,gt=self._collect(clock)
            if self.brake_only:
                control=self.ego.get_control()
                self._record({'event':'ACTUAL_CONTROL_READBACK','clock':asdict(clock),
                    'throttle':control.throttle,'brake':control.brake,'steer':control.steer})
                if control.throttle!=0. or control.brake!=1.:
                    raise RuntimeError('BRAKE_ONLY_CONTROL_READBACK_VIOLATION')
                if ready:raise RuntimeError('NORMAL_DRIVING_FORBIDDEN_IN_BRAKE_ONLY')
            if not self.initial_preparation_checked or (ready and not self.started):
                self._check_initial_gap(clock,gt['gap'],
                    'FIRST_PREPARATION_OR_START' if not self.initial_preparation_checked else 'FIRST_NORMAL_START')
                self.initial_preparation_checked=True
            settling=self.preparation is not None and not self.preparation.ready
            if settling and ready:raise RuntimeError('PHYSICS_SETTLING_NOT_COMPLETE')
            reasons=self._supervise(gt,settling=settling)
            if settling:
                reasons+=self.preparation.observe(clock,gt['gap'],gt['preparation_geometry'])
                self._record({'event':'ACTOR_PREPARATION','clock':asdict(clock),**self.preparation.summary(),
                              'gap':gt['gap'],'geometry':gt['preparation_geometry']})
            valid_lead=self._sensor_lead_valid(estimate,selection,clock,detail) if ready else False
            valid_follow=valid_lead and detail.get('behavior')=='FOLLOW'
            valid_control=(self._moving_stop_valid(estimate,selection,clock,detail,conflicts) if ready and self.moving_crossing else valid_lead)
            if ready and not valid_control:raise RuntimeError('NORMAL_SENSOR_FOLLOW_NOT_VALID')
            if not ready and self.started:raise RuntimeError('READINESS_LOST_AFTER_START')
            if (ready and (type(proposal) is not ControlCommand or proposal.stamp.source is not Source.DERIVED
                    or proposal.stamp.frame!=clock.frame or not proposal.stamp.fresh(clock.timestamp_s,0.,clock.frame))):
                raise RuntimeError('INVALID_COMMAND_PROPOSAL')
            if reasons:
                self.supervisor_interventions.append({'clock':asdict(clock),'reasons':reasons})
                self.abort_reason=self.abort_reason or 'GT_SUPERVISOR:'+','.join(reasons)
            if (self.remote_follow or self.conflict_stop) and self.abort_reason:raise RuntimeError(self.abort_reason)
            if self.conflict_stop and ready:
                c=detail.get('conflict_constraint',{})
                if (c.get('status') not in ('RISK','UNKNOWN') or not detail['target']['stop_required']
                        or detail['target']['speed_mps']!=0 or (proposal.throttle,proposal.brake,proposal.steer)!=(0.,1.,0.)):
                    raise RuntimeError('CONFLICT_STOP_REMOTE_CONSTRAINT_REQUIRED')
            final=proposal if ready and not self.abort_reason else brake_candidate(clock)
            reason=self.abort_reason or ('NORMAL_SENSOR_'+detail['behavior'] if ready else 'PREPARATION_BRAKE')
            if self.phase_brake_only:
                if self.abort_reason:raise RuntimeError(self.abort_reason)
                final=brake_candidate(clock)
                if ready:
                    self.phase_contract.diagnostic_override(proposal,final,clock)
                    reason='PHASE_DIAGNOSTIC:FULL_BRAKE_OVERRIDE'
            self._record({'event':'DECISION','clock':asdict(clock),'proposal':asdict(proposal) if proposal else None,
                'final_command':asdict(final),'ready':ready,'supervisor_reasons':reasons,'gt':gt,
                **({'override_kind':'PHASE_BRAKE_ONLY','request_id':self.phase_contract.request_id,
                    'epoch':self.phase_contract.epoch,'evidence':'CONNECTED_OFFLINE'} if self.phase_brake_only else {})})
            applied=self._apply(final,clock,reason)
            normal=ready and valid_control and not self.abort_reason
            if normal:self.started=True
            evaluation_sample=None
            if self.started and not self.phase_brake_only and not self.conflict_stop:
                ego=estimate.ego if type(estimate) is EgoEstimate else None
                if ego is None:self.evaluation.errors.add('SENSOR_ESTIMATE_LOST')
                else:
                    sensor_projection=self.route.project(ego.position,self._sensor_hint)
                    self._sensor_hint=sensor_projection.segment;progress=sensor_projection.s
                    gap=gt['gap']['longitudinal_gt_gap_m']
                    # The upper gap bounds a completed stop, not early approach.
                    stopped=max(ego.speed_mps,truth.speed_mps)<=.2
                    stop_condition=(not stopped or (valid_follow and gap<=self.criteria.final_gap_max_m and
                        (detail.get('target') or {}).get('speed_mps',float('inf'))<=.2))
                    # In this legacy evaluation data type valid_sensor_follow is
                    # sensor lead-chain validity, not the selected Behavior enum.
                    # CRUISE with a valid tracked lead may establish approach;
                    # only FOLLOW can establish the final normal-stop hold.
                    evaluation_sample=StopSample(truth.stamp,ego.speed_mps,truth.speed_mps,
                        gt['gap']['lead_gt_speed_mps'],progress,gt['sample']['progress_m'],gap,
                        gt['sample']['lane_margin_m'],gt['sample']['cross_track_m'],self.route.length,
                        len(self.collisions),bool(valid_lead),applied['api_returned'],True,bool(normal and stop_condition))
                    if self.brake_only:self.evaluation.observe(evaluation_sample)
                    else:self.pending_sample=evaluation_sample  # accept only on next-frame readback
                    self.last_final_gap=gap
            self.last_clock=clock
            result={'clock':asdict(clock),'final_command':asdict(final),'application':applied,
                'applied':applied['api_returned'],'normal_sensor_follow':bool(normal and valid_follow and not self.phase_brake_only),
                'command_confirmation':'PENDING_NEXT_SR_TICK' if not self.brake_only else 'BRAKE_ONLY_CONTRACT',
                'normal_sensor_control':bool(normal and not self.phase_brake_only),'tracked_lead_valid':bool(valid_lead),
                'behavior':detail.get('behavior'),'abort_reason':self.abort_reason,
                'evaluation':asdict(evaluation_sample) if evaluation_sample else None,
                'stop_hold':self.evaluation.hold.summary(),'prior_command_response':gt['prior_command_response']}
            self._record({'event':'CYCLE_COMPLETE',**result})
            return result
        except BaseException as exc:
            self.emergency_stop(type(exc).__name__+':'+str(exc),clock)
            raise

    def emergency_stop(self,reason,clock=None):
        """Priority override may follow a normal command in the SAME frame.

        A failed API call cannot confirm braking. A server crash may prevent both
        snapshot and brake return; preserve attempt/error, never report a stop.
        """
        finalization=reason.startswith('FINALIZATION:')
        if finalization:self.finalized=True
        else:
            self.abort_reason=self.abort_reason or reason
            if self.evaluation:self.evaluation.errors.add('ABORT_OR_SUPERVISOR_INTERVENTION')
        if not self.armed or self.closed:return {'attempted':False,'api_returned':False,'reason':self.abort_reason}
        if self.phase_contract:
            terminal=(self.phase_contract.terminal and
                      (self.phase_brake_only and reason=='FINALIZATION:DIAGNOSTIC_COMPLETE' or
                       self.remote_follow and reason=='FINALIZATION:NORMAL_STOP_CANDIDATE' or
                       self.conflict_stop and reason=='FINALIZATION:CONFLICT_STOP_COMPLETE'))
            if not terminal:self.phase_contract.guard.abort(reason)
            state=self.phase_contract.confirmation()
            # Re-entry and cleanup cannot renew, resend, or use a previous frame's brake.
            if state and state['status']!='WAIT_BRAKE':
                return {'attempted':False,'api_returned':state['api_returned'],
                        'confirmation':state,'reason':'EXISTING_ABORT_REQUEST_NO_RETRY'}
        if not self.brake_only:self.pending_sample=None
        try:
            if type(clock) is not SimulationClock or not clock.valid():clock=self._clock()
            if not self.ego.is_alive or self.ego.get_world().id!=self.world_id:
                raise RuntimeError('BORROWED_EGO_UNAVAILABLE_FOR_STOP')
            # Emergency safety intent is attempted even after evidence IO fails.
            return self._apply(brake_candidate(clock),clock,reason if finalization else 'LATCHED_EMERGENCY:'+self.abort_reason)
        except BaseException as exc:
            error=type(exc).__name__+':'+str(exc);self.application_errors.append(error)
            if self.phase_contract:
                # Never bypass the phase owner/unknown in-flight RPC check.
                return {'attempted':False,'api_returned':False,'error':error,'physical_response':'NOT_VERIFIED'}
            try:
                if not self.ego.is_alive or self.ego.get_world().id!=self.world_id:
                    raise RuntimeError('BORROWED_EGO_UNAVAILABLE_FOR_STOP')
                self.ego.apply_control(self.api.VehicleControl(steer=0.,throttle=0.,brake=1.))
                return {'attempted':True,'api_returned':True,'evidence_error':error,'physical_response':'NOT_CONFIRMED'}
            except BaseException as stop_exc:
                return {'attempted':True,'api_returned':False,'error':str(stop_exc),'prior_error':error,'physical_response':'NOT_CONFIRMED'}

    def close(self):
        if self.closed:return self.cleanup
        for row in getattr(self,'deferred_records',[]):
            try:self.stream.write(json.dumps(row,allow_nan=False)+'\n')
            except Exception as exc:self.cleanup_errors.append('DEFERRED_RECORD:'+str(exc))
        self.deferred_records=[]
        self.callback_closed=True
        for sensor in reversed(self.collision_sensors):
            try:self.lifecycle.call('COLLISION_STOP:'+str(sensor.id),sensor.stop)
            except Exception as exc:self.cleanup_errors.append('STOP:'+str(exc))
            try:
                if self.lifecycle.call('COLLISION_DESTROY:'+str(sensor.id),sensor.destroy) is not True:self.cleanup_errors.append('DESTROY_NOT_CONFIRMED:'+str(sensor.id))
            except Exception as exc:self.cleanup_errors.append('DESTROY:'+str(exc))
        self.collision_sensors.clear();self.closed=True
        self.cleanup={'errors':self.cleanup_errors,'owned_collision_sensors_clean':not self.cleanup_errors,
                      'borrowed_actors_destroyed':False}
        try:self._record({'event':'CLOSE',**self.cleanup})
        finally:self.stream.close()
        return self.cleanup

    def finish(self,**external_cleanup):
        if self.evaluation is None:return {'status':'NOT_PASSED','reason':'NOT_ARMED'}
        result=self.evaluation.finish(**external_cleanup)
        result['checks'].update(no_gt_safety_intervention=not self.supervisor_interventions,
            normal_commands_confirmed=self.normal_requests>0 and self.normal_requests==self.normal_confirmations,
            no_readback_errors=not self.readback_errors,
            final_brake_confirmed=self.pending_control is None and self.confirmed_control is not None
                and self.confirmed_control['actual']['throttle']==0.
                and self.confirmed_control['actual']['brake']==1.,
            no_abort=not self.abort_reason,no_application_errors=not self.application_errors,
            initial_gap_confirmed=len(self.initial_gap_records)>=2 and self.initial_preparation_checked and
                all(row['passed'] for row in self.initial_gap_records),
            collision_sensors_clean=self.closed and not self.cleanup_errors,
            final_gap_within_confirmed_range=self.last_final_gap is not None and
                self.criteria.final_gap_min_m<=self.last_final_gap<=self.criteria.final_gap_max_m)
        result['status']='PASS' if all(result['checks'].values()) else 'NOT_PASSED'
        result['supervisor_interventions']=self.supervisor_interventions
        result['application_errors']=self.application_errors
        return result
