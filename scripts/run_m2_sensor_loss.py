"""C6 one injected availability loss; expected ABORT is not normal route PASS."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.adapters.m2_fault_adapter import SensorLossAdapter, FAULT_CYCLE
from autonomy.adapters.m1_session_adapter import SessionObserver
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.m2_closed_loop import drive, check_capture_budget
from autonomy.m2_readiness import brake_candidate
from autonomy.final_capture import audit_final_capture
from autonomy.validation_semantics import StopDuration
from run_m2_closed_loop import execute

STOP_SPEED = .2
STOP_HOLD_S = 1.
MAX_STOP_CYCLES = 100  # At 20 Hz: at most 5 simulation seconds after ABORT.


class PreparedObserver(SessionObserver):
    def snapshot(self, host, *, prepare_town02=False):
        # Session/map preparation is performed independently before this CLI.
        # A changed baseline must fail, never auto-repair/reload inside the trial.
        return super().snapshot(host)


def safe(value):
    return all(abs(value[k]-v) <= 1e-7 for k, v in
               (('steer', 0.), ('throttle', 0.), ('brake', 1.)))


def drive_fault(adapter, config, output, assessment, frozen_path, *, offset=0, sleep=time.sleep):
    result, rows = drive(adapter, config, output, assessment, frozen_path, offset=offset, sleep=sleep)
    result['fault_injection'] = adapter.injection.event
    result['safety_stop'] = dict(status='NOT_RUN', observations=0)
    # Only the exact expected ABORT may enter bounded protective observation.
    if not (result['status']=='ABORTED' and result.get('abort_reason')=='MISSING_MEASUREMENT'
            and len(rows)==FAULT_CYCLE and adapter.injection.event is not None):
        return result, rows
    timer = StopDuration(STOP_HOLD_S)
    start = rows[-1]['simulation_time_s']
    wall = time.monotonic()
    stop_rows = []
    try:
        with (output/'safety-stop.jsonl').open('x', encoding='utf-8') as stream:
            for step in range(MAX_STOP_CYCLES):
                if time.monotonic()-wall > 40:
                    raise TimeoutError('Safety observation wall deadline')
                clock, _, _, raw = adapter.advance_sensors()
                applied = adapter.applied_control_snapshot()  # Previous brake after physics.
                if not safe(applied):
                    raise ValueError('Applied safe command mismatch')
                command = brake_candidate(clock)
                adapter.apply_control(command)  # Fixed brake only: no estimator/Controller call.
                truth, margin, traffic = adapter.evaluation_snapshot()
                if truth.stamp.frame != clock.frame:
                    raise ValueError('GT safety observation frame mismatch')
                timer.update(truth.stamp.timestamp_s, truth.stamp.frame, truth.speed_mps <= STOP_SPEED)
                row = dict(phase='PROTECTIVE_STOP_OBSERVATION', step=FAULT_CYCLE+step,
                    simulation_frame=clock.frame, simulation_time_s=clock.timestamp_s, **raw,
                    localization=dict(status='ABORT', ego=None),
                    readiness=dict(state='ABORT', events=['ABORT'], reason='LATCHED_ABORT', ego=None),
                    control=dict(input_origin=None, input_stamp_source=None, input_ego=None,
                                 command=asdict(command), applied=True, route=None),
                    applied_previous_command=applied, gt=asdict(truth), gt_safety_stop=timer.summary())
                stream.write(json.dumps(row, allow_nan=False)+'\n');stream.flush()
                rows.append(row);stop_rows.append(row)
                adapter.tap.rows.write(json.dumps(row, allow_nan=False)+'\n');adapter.tap.rows.flush()
                adapter.save_images(output/'frames', result['images'])
                result['capture_bytes']=check_capture_budget(output/'frames')
                result['collisions']=adapter.events()
                if (result['collisions'] or margin<0 or traffic['other_vehicles']
                        or traffic['walkers'] or traffic['relevant_signal']):
                    raise ValueError('Safety supervisor condition during braking')
                if timer.passed():
                    break
                sleep(.05)
            if not timer.passed():
                raise TimeoutError('No continuous GT stop within 5 simulation seconds')
            result['safety_stop']=dict(status='PASS', observations=len(stop_rows),
                elapsed_since_abort_s=clock.timestamp_s-start, final_speed_mps=truth.speed_mps,
                gt_stop=timer.summary(), terminal_frame=clock.frame,
                note='GT evaluates fixed braking only; never a cruise fallback')
    except (Exception, KeyboardInterrupt) as exc:
        result['safety_stop']=dict(status='FAIL', observations=len(stop_rows), gt_stop=timer.summary())
        result['errors'].append(dict(stage='protective_stop_observation', type=type(exc).__name__, message=str(exc)))
    return result, rows


def assess_trial(top, run, rows, stop_rows, after):
    pre = rows[:FAULT_CYCLE-1]
    fault = rows[FAULT_CYCLE-1] if len(rows)>=FAULT_CYCLE else {}
    ready = [r for r in pre if r['localization']['status']=='READY']
    event = run.get('fault_injection') or {}
    after_fault = [fault]+stop_rows if fault else []
    checks = dict(
        expected_runtime_abort=top.get('status')=='ABORTED' and run.get('status')=='ABORTED',
        entry_pass=top.get('entry',{}).get('passed') is True,
        no_errors=not top.get('errors') and not run.get('errors'),
        ready_before_fault=len(pre)==100 and len(ready)==99
            and pre[0]['localization']['status']=='INITIALIZING',
        sensor_control=bool(ready) and all(r['control']['input_origin']=='SENSOR'
            and r['control']['input_stamp_source']=='derived'
            and r['control']['input_ego']==r['localization']['ego'] for r in ready),
        moving_before_fault=bool(ready) and ready[-1]['gt']['speed_mps']>=1.,
        one_scheduled_fault=len([r for r in rows+stop_rows if r.get('fault_injection')])==1
            and event.get('cycle')==FAULT_CYCLE and event.get('frame')==fault.get('simulation_frame')
            and event.get('delivered_gnss','MISSING') is None
            and event.get('dropped_measurement') is not None,
        same_cycle_invalid_abort=fault.get('readiness',{}).get('events') in
            (['INVALID','ABORT'], ('INVALID','ABORT'))
            and fault.get('readiness',{}).get('reason')=='MISSING_MEASUREMENT',
        no_stale_or_gt_fallback=bool(after_fault) and all(
            r['localization']['status']=='ABORT' and r['control']['input_ego'] is None
            and r['control']['input_origin'] is None for r in after_fault),
        safe_commands=bool(after_fault) and all(safe(r['control']['command']) for r in after_fault),
        applied_safe_commands=bool(stop_rows) and all(safe(r['applied_previous_command']) for r in stop_rows),
        physical_stop=run.get('safety_stop',{}).get('status')=='PASS'
            and run['safety_stop'].get('elapsed_since_abort_s',999)<=5.000001
            and run['safety_stop'].get('gt_stop',{}).get('status')=='PASS',
        collision_zero=run.get('collisions')==[] and top.get('cleanup',{}).get('collision_query_ok') is True,
        cleanup=top.get('cleanup',{}).get('ok') is True and top['cleanup'].get('actors_absent') is True,
        restoration=top.get('restoration',{}).get('ok') is True,
        evidence=top.get('evidence',{}).get('status')=='PASS',
        live_final_capture=run.get('capture_counter_origin')=='LIVE_COMPLETED_IMAGE_COMMITS'
            and top.get('final_capture',{}).get('status')=='PASS'
            and run.get('final_capture')==top.get('final_capture')
            and top.get('final_capture_bytes')==run.get('final_capture_bytes')
            and top.get('final_capture_file_count')==run.get('final_capture_file_count'),
        post_baseline=after.get('map')=='Town02' and after['settings']['synchronous_mode'] is False
            and after['settings']['fixed_delta_seconds'] is None
            and after['settings']['no_rendering_mode'] is False and not any(after['actors'].values()))
    return dict(kind='M2-C6 SENSOR AVAILABILITY LOSS', test_verdict='PASS' if all(checks.values()) else 'FAIL',
        runtime_terminal_state=run.get('status'), checks=checks,
        failed_checks=[k for k,v in checks.items() if not v], fault=event,
        safety_stop=run.get('safety_stop'), final_capture=top.get('final_capture'),
        gt_role='evaluation of fixed safety braking only', actual_attempts=top.get('drive_attempts',0))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args()
    top=execute(args.host,args.output,profile='N0',seed=2042,
                observer=PreparedObserver(),factory=SensorLossAdapter,driver=drive_fault)
    assessment=dict(kind='M2-C6 SENSOR AVAILABILITY LOSS',test_verdict='FAIL',errors=[])
    try:
        read=lambda p:json.loads(p.read_text(encoding='utf-8'))
        lines=lambda p:[json.loads(s) for s in p.read_text(encoding='utf-8').splitlines()]
        run=read(args.output/'run/result.json')
        # Shadow rows contain the same applied control plus the later independent GT observation.
        control_rows=[r for r in lines(args.output/'sensors/shadow.jsonl')
                      if r.get('phase')!='PROTECTIVE_STOP_OBSERVATION']
        assessment=assess_trial(top,run,control_rows,
                               lines(args.output/'run/safety-stop.jsonl'),read(args.output/'after.json'))
        assessment['result_json_roundtrip']=read(args.output/'result.json')==json.loads(json.dumps(top))
        final=audit_final_capture(args.output/'run/frames',run['images'],run['capture_ledger'],
                                 last_frame=run['safety_stop']['terminal_frame'])
        assessment['independent_final_capture_reaudit']=final
        if final!=run['final_capture']:assessment['test_verdict']='FAIL'
        if not assessment['result_json_roundtrip']:assessment['test_verdict']='FAIL'
    except (Exception,KeyboardInterrupt) as exc:
        assessment.update(test_verdict='FAIL',error=f'{type(exc).__name__}: {exc}')
    write_json(args.output/'safety-assessment.json',assessment)
    print(json.dumps(assessment,allow_nan=False),flush=True)
    return 0 if assessment['test_verdict']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())
