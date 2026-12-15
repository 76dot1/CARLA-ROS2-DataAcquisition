"""One sensor closed-loop; C0 candidates actuated, GT only logged/supervised."""
from dataclasses import asdict
import hashlib
import json
import math
import time
import traceback

from .controller import Controller, endpoint_target
from .evaluation import evaluate
from .m2_readiness import SensorControlDryRun
from .route import Route
from .types import Behavior, MotionTarget, Point
from .shadow_metrics import distribution
from .shadow_robustness import errors, check_gates
from .validation_semantics import StopDuration


def update_gt_stop(timer, sample):
    """Evaluation-only clock/state. Never used by sensor termination."""
    return timer.update(sample['simulation_seconds'], sample['frame'],
        sample['speed_mps'] <= .2 and abs(sample['remaining_m']) <= 1
        and sample['endpoint_distance_m'] <= 1)


def evaluate_m2(samples):
    """Keep M1 driving metrics; replace only M2 endpoint hold semantics."""
    result = evaluate(samples, 20/3.6, 0)
    timer = StopDuration()
    for sample in samples:
        update_gt_stop(timer, sample)
    result['gt_stop'] = timer.summary()
    if samples:
        result['checks']['endpoint_stop'] = timer.passed()
        result['pass'] = all(result['checks'].values())
    return result


def sensor_progress(ego, route, hint=0):
    """No evaluation/GT input: progress, deceleration and finish are sensor-only."""
    projection = route.project(ego.position, hint)
    remaining = route.length - projection.s
    target = endpoint_target(MotionTarget(route.at(projection.s + 4. + .3*ego.speed_mps),
        20/3.6, False, Behavior.CRUISE, ('m2_fixed_cruise_dry_run',), ego.stamp), remaining)
    endpoint = math.hypot(ego.position.x_m-route.points[-1].x_m,
                          ego.position.y_m-route.points[-1].y_m)
    return dict(segment=projection.segment, progress_m=projection.s, remaining_m=remaining, endpoint_distance_m=endpoint,
                target=asdict(target), stopped=abs(remaining)<=1 and endpoint<=1 and ego.speed_mps<=.2)


def gt_sample(truth, route, lane_margin, elapsed, previous_frame, target_speed, hint=0):
    projection = route.project(truth.position, hint)
    return dict(frame=truth.stamp.frame, input_frame=previous_frame,
        simulation_seconds=truth.stamp.timestamp_s, elapsed_s=elapsed,
        source=truth.stamp.source.value, x_m=truth.position.x_m, y_m=truth.position.y_m,
        z_m=truth.position.z_m, yaw_rad=truth.yaw_rad, speed_mps=truth.speed_mps,
        target_speed_mps=target_speed, segment=projection.segment, progress_m=projection.s,
        remaining_m=route.length-projection.s, cross_track_m=projection.lateral,
        endpoint_distance_m=math.hypot(truth.position.x_m-route.points[-1].x_m,
                                      truth.position.y_m-route.points[-1].y_m),
        lane_margin_m=lane_margin)


class CaptureBudgetExceeded(RuntimeError):
    pass


def check_capture_budget(folder):
    used = sum(p.stat().st_size for p in folder.glob('*.png'))
    if used > 200*1024**2:
        raise CaptureBudgetExceeded(f'Capture budget exceeded: {used} > {200*1024**2} bytes')
    return used


def localization_metrics(rows, collector, cleanup, restoration, completed, *, profile='N0', seed=2042):
    ready = [r for r in rows if r['localization']['status']=='READY']
    pos=[]; yaw=[]; speed=[]; age=[]; frames=[]; stops=[]
    for r in ready:
        ego=r['localization']['ego']; gt=r['gt']; p=ego['position']; q=gt['position']
        pos.append(math.hypot(p['x_m']-q['x_m'],p['y_m']-q['y_m']))
        yaw.append(abs((ego['yaw_rad']-gt['yaw_rad']+math.pi)%(2*math.pi)-math.pi))
        speed.append(ego['speed_mps']-gt['speed_mps'])
        age.append(r['simulation_time_s']-ego['stamp']['timestamp_s'])
        frames.append(abs(r['simulation_frame']-ego['stamp']['frame']))
        if gt['speed_mps']<=.2: stops.append(ego['speed_mps'])
    states={s:sum(r['localization']['status']==s for r in rows) for s in {r['localization']['status'] for r in rows}}
    invalid=sum(r['localization']['status'] not in ('READY','INITIALIZING') for r in rows)
    metric=dict(horizontal_position=distribution(pos), heading_abs_rad=distribution(yaw),
        speed={'2D':{'all':errors(speed),'phases':{'endpoint_stop':{'estimate':distribution(stops)}}}},
        state_age_s=distribution(age),state_frame_difference_max=max(frames) if frames else None,
        states=states, row_count=len(rows), ready_ratio=len(ready)/len(rows) if rows else 0,
        initialization_s=ready[0]['simulation_time_s']-rows[0]['simulation_time_s'] if ready else None,
        longest_invalid_s=(len(rows)-len(ready))*.05, steady_longest_invalid_s=invalid*.05,
        invalid_count=invalid, raw_counts=collector['counts'], unconsumed=collector['unconsumed_callback_count'],
        collector_contract='PASS' if ready and not invalid and not any(collector['counts'].values()) else 'FAIL',
        cleanup_ok=cleanup.get('ok'), restoration_ok=restoration.get('ok'),
        capture_status='COMPLETED' if completed else 'INCOMPLETE',
        noise={'profile':profile,'seed':seed}, speed_reference='independent GT 3D velocity magnitude')
    return metric


def drive(adapter, config, output, assessment, frozen_path, *, offset=0, sleep=time.sleep, expected_map='Town02'):
    """Single attempt. Adapter cleanup is ALWAYS owned by caller, including prepare failure."""
    route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in config['route']])
    result=dict(status='FAIL', errors=[], collisions=[], images=[], sample_count=0,
                sensor_finish=False, supervisor_intervention=False)
    samples=[]; rows=[]; stage='prepare'
    sensor_stop=StopDuration(); gt_stop=StopDuration()
    output.mkdir(parents=True,exist_ok=False); (output/'frames').mkdir()
    try:
        result['environment']=adapter.prepare(config,offset,True)
        env=result['environment']
        if (env['map']!=expected_map or env['client_version']!='0.9.16' or env['server_version']!='0.9.16'
                or env['collision_listening'] is not True):raise ValueError('Environment mismatch')
        start=adapter.clock()
        control=SensorControlDryRun(adapter.provider,route,Controller(env['wheelbase_m'],env['max_steer_rad']),
                                   assessment,frozen_path,start)
        result['arming_clock']=asdict(start)
        previous_frame=start.frame; previous_target=20/3.6; gt_hint=0
        wall=time.monotonic(); first_ready=None
        print('INITIALIZING: brake held; waiting for measured GNSS/IMU pairs',flush=True)
        with (output/'samples.jsonl').open('w',encoding='utf-8') as stream, (output/'control-cycles.jsonl').open('w',encoding='utf-8') as cycles:
            for step in range(2400):
                stage='sensor_cycle'
                if time.monotonic()-wall>300:raise TimeoutError('Wall-clock deadline')
                clock,g,i,raw=adapter.advance_sensors()
                cycle=control.step(None if raw['collector_violation'] else g,
                                   None if raw['collector_violation'] else i,clock)
                decision=cycle.decision
                command=cycle.cruise_command or cycle.protective_command
                # C0 already advanced its SENSOR-only hint for this exact command.
                progress=sensor_progress(decision.ego,route,control.hint) if decision.ego else None
                if decision.state=='READY' and decision.ego is not None:
                    sensor_stop.update(decision.ego.stamp.timestamp_s,
                        decision.ego.stamp.frame, progress['stopped'])
                else:
                    sensor_stop.reset()
                if decision.state=='READY' and first_ready is None:
                    first_ready=clock.timestamp_s
                    result['initialization_from_arming_s']=first_ready-start.timestamp_s
                    print('READY: measured sensor state; beginning sensor-only control',flush=True)
                # C0 candidate is the actual actuation; no GT has been queried for this cycle.
                stage='apply_sensor_or_protective_command'
                adapter.apply_control(command)
                row=dict(step=step,simulation_frame=clock.frame,simulation_time_s=clock.timestamp_s,
                    **raw,localization=dict(status=decision.state,ego=asdict(decision.ego) if decision.ego else None),
                    readiness=asdict(decision),control=dict(input_origin='SENSOR' if decision.ego else None,
                    input_stamp_source=decision.ego.stamp.source.value if decision.ego else None,
                    input_ego=asdict(decision.ego) if decision.ego else None,
                    command=asdict(command),applied=True,route=progress),
                    sensor_stop=sensor_stop.summary(),gt=None)
                # Persist actuation before independent GT queries: partial log survives GT errors.
                cycles.write(json.dumps(row,allow_nan=False)+'\n');cycles.flush()
                stage='evaluation_observation'
                truth,margin,traffic=adapter.evaluation_snapshot()
                if truth.stamp.frame!=clock.frame:raise ValueError('GT/sample frame mismatch')
                sample=gt_sample(truth,route,margin,clock.timestamp_s-start.timestamp_s,previous_frame,previous_target,gt_hint)
                gt_hint=sample['segment']  # Independent evaluator state; never sent to control.
                if decision.state=='READY':
                    update_gt_stop(gt_stop, sample)
                else:
                    gt_stop.reset()
                row['gt_stop']=gt_stop.summary()
                row['gt']=asdict(truth);rows.append(row)
                adapter.tap.rows.write(json.dumps(row,allow_nan=False)+'\n');adapter.tap.rows.flush()
                if decision.state=='READY':
                    samples.append(sample);stream.write(json.dumps(sample,allow_nan=False)+'\n');stream.flush()
                stage='capture_evidence'
                adapter.save_images(output/'frames',result['images'])
                result['capture_bytes']=check_capture_budget(output/'frames')
                result['collisions']=adapter.events()
                if decision.state=='ABORT':
                    result.update(status='ABORTED',abort_reason=decision.reason)
                    break
                # Independent GT supervision may only ABORT, never create a successful stop.
                if (result['collisions'] or margin<0 or abs(sample['cross_track_m'])>1
                    or sample['progress_m']<-.5 or sample['progress_m']>route.length+1
                    or traffic['other_vehicles'] or traffic['walkers'] or traffic['relevant_signal']):
                    adapter.emergency_brake()
                    result.update(status='ABORTED',supervisor_intervention=True,
                                  abort_reason='SUPERVISOR_INTERVENTION',supervisor_sample=sample,traffic=traffic)
                    break
                previous_frame=clock.frame
                previous_target=progress['target']['speed_mps'] if progress else 20/3.6
                if step%100==0: print(f"cycle={step} state={decision.state} sensor_progress={progress['progress_m'] if progress else None}",flush=True)
                if sensor_stop.passed():
                    result.update(status='COMPLETED',sensor_finish=True)
                    break
                sleep(max(0.,(step+1)*.05-(time.monotonic()-wall)))
            else:raise TimeoutError('Simulation deadline')
        result['evaluation']=evaluate_m2(samples)
        result['sample_count']=len(samples)
    except (Exception,KeyboardInterrupt) as exc:
        result['errors'].append(dict(stage=stage,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
        result['status']='ABORTED' if isinstance(exc,KeyboardInterrupt) else 'FAIL'
        if isinstance(exc,CaptureBudgetExceeded):result['evidence_budget']='FAIL'
        try:adapter.emergency_brake()
        except (Exception,KeyboardInterrupt) as brake_exc:
            result['errors'].append(dict(stage='failure_brake',type=type(brake_exc).__name__,message=str(brake_exc)))
    finally:
        result['sensor_stop']=sensor_stop.summary()
        result['gt_stop']=gt_stop.summary()
        result['sensor_stop_ticks']=sensor_stop.samples  # Legacy diagnostic alias only.
        result['sample_count']=len(samples)
        result['last_stage']=stage
    return result,rows
