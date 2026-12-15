"""Single eight-second Shadow window; unchanged M2 sensor control candidates.

No detector/GT output can become a cruise input. GT may only supervise/confirm
the intentional stop, which is explicitly NOT route completion.
"""
from dataclasses import asdict
import time
import traceback

from .controller import Controller
from .m2_readiness import SensorControlDryRun, ReadinessGate, brake_candidate
from .m3_follow import SensorFollowControl
from .m2_closed_loop import sensor_progress, gt_sample
from .route import Route
from .types import Point
from .validation_semantics import StopDuration
from .m3_single_lead import json_line


def consume_perception_timed(adapter, ego, clock):
    """Diagnostic only; do not wait, schedule work, or change measurement stamps."""
    def source_frame():
        selection=getattr(adapter,'latest_sensor_lead',None)
        return selection.observation.stamp.frame if selection is not None else None
    before=source_frame();start=time.monotonic()
    adapter.consume_sensor_lead(ego,clock)
    return dict(start_monotonic_s=start,end_monotonic_s=time.monotonic(),
        reference_frame=clock.frame,source_before=before,source_after=source_frame())


def drive_shadow(adapter,config,output,assessment,frozen_path,weights,*,sleep=time.sleep):
    result = dict(status='FAIL',errors=[],collisions=[],gt_fallback_count=0,stale_reuse_count=0,
        termination='intentional observation-window termination; NOT route completion',sample_count=0)
    output.mkdir(parents=True,exist_ok=False)
    route = Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in config['route']])
    rows=[]; stage='prepare'; stop=StopDuration(); sensor_stop=StopDuration()
    window=None; ended=False; gt_hint=0
    follow_mode=getattr(adapter,"follow_control",False)
    follow=None; gate=None
    stopped_lead=getattr(adapter,"stopped_lead",False)
    response_sensor=StopDuration();response_gt=StopDuration();lead_stop=StopDuration()
    follow_since=None;decel_checked=False
    try:
        env=adapter.prepare(config,0,True); result['environment']=env
        if env['map']!='Town02' or not env['collision_listening']:
            raise RuntimeError('Wrong environment or collision sensor')
        if getattr(adapter,'sensor_lead_shadow',False):
            adapter.configure_sensor_lead(route)
        stage='model_load_and_warmup'
        adapter.load_and_warm(weights)
        start=adapter.clock()
        if follow_mode:
            gate=ReadinessGate(frozen_path,start)
            follow=SensorFollowControl(route,Controller(env['wheelbase_m'],env['max_steer_rad']))
            control=follow
        else:
            control=SensorControlDryRun(adapter.provider,route,Controller(env['wheelbase_m'],env['max_steer_rad']),
                                       assessment,frozen_path,start)
        wall=time.monotonic(); previous=start.frame
        with (output/'control-cycles.jsonl').open('x') as controls, (output/'evaluation.jsonl').open('x') as evaluations:
            for step in range(600):
                stage='control'
                if time.monotonic()-wall>180:raise TimeoutError('Shadow wall deadline')
                early_consume=pre_control_consume=None
                if follow_mode and getattr(adapter,'sensor_lead_shadow',False):
                    # Consume already-completed perception before another blocking
                    # simulation advance. Keep the post-advance poll for arrivals
                    # during tick/ego collection; never restamp old measurements.
                    early_consume=consume_perception_timed(adapter,None,adapter.clock())
                if stopped_lead and window and not ended:
                    from .m3_stopped_lead import DECEL_START_S
                    prior=adapter.clock()
                    if prior.timestamp_s-window.start.timestamp_s>=DECEL_START_S and not decel_checked:
                        if follow_since is None or prior.timestamp_s-follow_since<2.:
                            raise RuntimeError('D2 pre-deceleration continuous FOLLOW <2s; no schedule repair')
                        decel_checked=True
                    adapter.advance_lead_scenario(prior)
                clock,g,i,raw=adapter.advance_sensors()
                if follow_mode:
                    decision=gate.accept(adapter.provider.update(None if raw['collector_violation'] else g,None if raw['collector_violation'] else i,clock),clock)
                else:
                    cycle=control.step(None if raw['collector_violation'] else g,None if raw['collector_violation'] else i,clock)
                    decision=cycle.decision
                if getattr(adapter,'sensor_lead_shadow',False):
                    pre_control_consume=consume_perception_timed(adapter,decision.ego,clock)
                if decision.state=='READY' and window is None:
                    window=adapter.start_observation(clock)
                    result['shadow_start']=asdict(clock)
                    result['overlay_frames']=window.overlay_frames
                    result['initialization_s']=clock.timestamp_s-start.timestamp_s
                    print('SHADOW_START '+json_line(result['shadow_start']).strip(),flush=True)
                if window and window.ended(clock) and not ended:
                    # Stop admission BEFORE command. Never wait for inference here.
                    adapter.stop_observation(); ended=True
                    result['shadow_end']=asdict(clock)
                    result['observation_duration_s']=clock.timestamp_s-window.start.timestamp_s
                    print('SHADOW_END '+json_line(result['shadow_end']).strip(),flush=True)
                behavior_record=None
                if follow_mode:
                    command=brake_candidate(clock)
                    if not ended and decision.state=='READY':
                        consumed_monotonic = time.monotonic()
                        command,behavior_record=follow.step(decision.ego,adapter.latest_sensor_lead,clock)
                        behavior_record['timing'] = dict(getattr(adapter,'latest_sensor_lead_timing',None) or {},
                            control_consumed_monotonic_s=consumed_monotonic)
                        if follow.abort_reason:
                            result.update(status='ABORTED',abort_reason=follow.abort_reason)
                            adapter.stop_observation(); ended=True
                    if decision.state=='ABORT':
                        result.update(status='ABORTED',abort_reason=decision.reason)
                        adapter.stop_observation(); ended=True
                else:
                    command=brake_candidate(clock) if ended else (cycle.cruise_command or cycle.protective_command)
                adapter.apply_control(command)
                progress=sensor_progress(decision.ego,route,control.hint) if decision.ego else None
                row=dict(step=step,clock=asdict(clock),raw=raw,readiness=asdict(decision),
                    control=dict(input_origin='SENSOR' if decision.ego else None,command=asdict(command),
                                 input_ego=asdict(decision.ego) if decision.ego else None,applied=True),
                    progress=progress,phase='STOPPING' if ended else 'OBSERVATION' if window else 'INITIALIZING')
                if follow_mode:
                    row['follow']=behavior_record
                    row['perception_consume']=dict(early_cycle=early_consume,pre_control=pre_control_consume)
                    row['exact_tick_timing']=getattr(adapter,'exact_tick_timing',None)
                if behavior_record and behavior_record['behavior']=='FOLLOW':
                    if follow_since is None:follow_since=clock.timestamp_s
                else:follow_since=None
                if stopped_lead:row['lead_scenario']=adapter.scenario_request
                controls.write(json_line(row));controls.flush()  # Persist BEFORE GT.
                truth,margin,traffic=adapter.evaluation_snapshot()
                if truth.stamp.frame!=clock.frame:raise RuntimeError('GT/control frame mismatch')
                sample=gt_sample(truth,route,margin,clock.timestamp_s-start.timestamp_s,previous,0 if ended else behavior_record['target']['speed_mps'] if behavior_record else 20/3.6,gt_hint)
                gt_hint=sample['segment'];previous=clock.frame
                row['gt']=asdict(truth);row['evaluation']=sample;row['traffic']=traffic
                if follow_mode:
                    gt=adapter.gt_frames[clock.frame]
                    row['lead_evaluation']={k:gt[k] for k in ('longitudinal_gt_gap_m','ego_gt_speed_mps','lead_gt_speed_mps','gt_longitudinal_relative_speed_mps')}
                if stopped_lead and window and not ended:
                    # Evaluation only: never feed GT predicates to Behavior/command.
                    from .m3_stopped_lead import STOP_S
                    eligible=clock.timestamp_s-window.start.timestamp_s>=STOP_S
                    active_follow=bool(behavior_record and behavior_record['behavior']=='FOLLOW'
                        and behavior_record['observation_status']=='VALID_LEAD')
                    lead_stop.update(clock.timestamp_s,clock.frame,eligible and row['lead_evaluation']['lead_gt_speed_mps']<=.2)
                    response_sensor.update(clock.timestamp_s,clock.frame,eligible and active_follow and decision.ego.speed_mps<=.2)
                    response_gt.update(clock.timestamp_s,clock.frame,eligible and active_follow and truth.speed_mps<=.2)
                    row['response_stop_evaluation']=dict(sensor=response_sensor.summary(),ego_gt=response_gt.summary(),lead_gt=lead_stop.summary())
                rows.append(row)
                evaluations.write(json_line(row));evaluations.flush()
                result['collisions']=adapter.events()
                if getattr(adapter,'gap_shadow',False) and adapter.gap_safety_violation():
                    result.update(status='ABORTED',abort_reason='GAP_SHADOW_SAFETY_SUPERVISOR')
                    adapter.emergency_brake();break
                if decision.state=='ABORT' and not follow_mode:
                    result.update(status='ABORTED',abort_reason=decision.reason);break
                if (result['collisions'] or margin<0 or abs(sample['cross_track_m'])>1 or sample['progress_m']<-.5
                    or sample['progress_m']>route.length+1 or traffic['other_vehicles'] or traffic['walkers'] or traffic['relevant_signal']):
                    result.update(status='ABORTED',abort_reason='SUPERVISOR_INTERVENTION',supervisor=sample,traffic=traffic)
                    adapter.emergency_brake();break
                if adapter.scheduler.summary()['failure'] or adapter.scheduler.summary()['failed_frames_total']:
                    raise RuntimeError('Detector worker failure; no model/device fallback')
                if ended:
                    stop.update(clock.timestamp_s,clock.frame,truth.speed_mps<=.2)
                    sensor_stop.update(clock.timestamp_s,clock.frame,decision.ego is not None and decision.ego.speed_mps<=.2)
                    if stop.passed() and sensor_stop.passed():
                        if result['status']!='ABORTED':result.update(status='COMPLETED_WINDOW',intentional_stop=True)
                        break
                if window and (clock.frame-window.start.frame) in (1,80,159):
                    adapter.gpu_sample('observation_'+str(clock.frame-window.start.frame))
                if step%40==0:print(f"cycle={step} state={decision.state} phase={row['phase']}",flush=True)
                if not follow_mode:
                    sleep(max(0.,(step+1)*.05-(time.monotonic()-wall)))
            else:raise TimeoutError('Shadow simulation deadline')
    except (Exception,KeyboardInterrupt) as exc:
        result['errors'].append(dict(stage=stage,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
    finally:
        try:adapter.emergency_brake()
        except Exception as exc:result['errors'].append(dict(stage='brake',message=str(exc)))
        try:adapter.stop_observation()
        except Exception as exc:result['errors'].append(dict(stage='stop_observation',message=str(exc)))
        result.update(sample_count=len(rows),gt_stop=stop.summary(),sensor_stop=sensor_stop.summary())
        if stopped_lead:
            result['stopped_lead_response']=dict(sensor_stop=response_sensor.summary(),ego_gt_stop=response_gt.summary(),lead_gt_stop=lead_stop.summary(),
                deceleration_precondition_passed=decel_checked,semantics='Only before window-end forced braking; evaluation does not feed ego control')
        if rows:result['final_gt_speed_mps']=rows[-1]['gt']['speed_mps']
    return result,rows
