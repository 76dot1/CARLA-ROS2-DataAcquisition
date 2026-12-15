"""One limited natural RED stop/GREEN restart, no signal setters."""
import argparse,json,sys,traceback
from dataclasses import asdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_signal_control_adapter import SignalControlAdapter
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.m3_signal_control import SignalControl,boundary_distance
from autonomy.route import Route
from autonomy.controller import Controller
from autonomy.types import Point,Signal
from autonomy.m3_raw_writer import png_from_bgra


def execute(out,target_path,route_path,policy_path):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);a=None;before=None
    r=dict(run_id=out.name,status='FAIL',started_at=now(),errors=[],actual_runs=1,signal_mutations=0,
           red_stop=False,green_restart=False,normal_endpoint=False,observation_budget_s=120,gt_decision_input=0)
    try:
        target=json.loads(Path(target_path).read_text());extended=json.loads(Path(route_path).read_text());policy=json.loads(Path(policy_path).read_text())
        cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=extended['route'])
        write_json(out/'scenario.json',dict(config=cfg,target=target,policy=policy,request_cap=2.,freshness=.25,green_distinct=2,signal_mutations=0,
            max_ticks=2400,stop_speed=.2,stop_hold=1.,minimum_restart_m=1.,gt_safety_line_margin_m=.25,
            crop_stride=5,crop_max_bytes=16384,full_period_ticks=480,full_limit_ticks=2400,evidence_budget_bytes=200*1024**2))
        before=SessionObserver().snapshot('localhost');validate_snapshot(before);write_json(out/'preflight.json',before)
        if before['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed dt')
        a=SignalControlAdapter(out,target,policy);a.connect();r['registration']=a.register_static_target()
        r['environment']=a.prepare(cfg);r['prepare_returned']=True
        if abs(a.front_bumper-2.4399018287658692)>.001:raise RuntimeError('Static body geometry differs from preflight')
        route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in cfg['route']])
        control=SignalControl(route,Controller(r['environment']['wheelbase_m'],r['environment']['max_steer_rad']),target,a.front_bumper)
        a.observation_start=a.clock().frame;a.phase='WAIT_CYCLE';seen_green=False
        start=a.clock().timestamp_s;approach_s=None;hold_since=None;restart_s=None;restart_gt=None;endpoint_since=None
        r['minimum_gt_gap_m']=1e9;r['cycles']=0
        with (out/'control.jsonl').open('x',encoding='utf-8') as log:
            for n in range(2400):
                clock,ego=a.control_sensor_step();sample=a.latest
                waiting=a.phase=='WAIT_CYCLE'
                command,row=control.step(ego,sample,clock,armed=not waiting,hold=waiting)
                color=sample.observation.state if sample else Signal.UNKNOWN
                if waiting and not row['input_error']:
                    if color is Signal.GREEN:seen_green=True
                    if seen_green and color is Signal.RED:
                        a.phase='APPROACH';approach_s=row['progress_m'];r['armed_frame']=clock.frame;r['armed_time']=clock.timestamp_s
                        command,row=control.step(ego,sample,clock,armed=True,hold=False)
                truth=a.evaluation_ego();gap=boundary_distance(truth,target['stop_world'],target['route'][0]['yaw_rad'],a.front_bumper)
                r['minimum_gt_gap_m']=min(r['minimum_gt_gap_m'],gap)
                failure=('GT_STOP_BOUNDARY_SAFETY_ABORT' if gap<=.25 else
                         'Lane boundary safety abort' if a.lane_margin()<-.05 else control.abort)
                if failure:
                    a.emergency_brake()
                    row.update(cycle=n,frame=clock.frame,time=clock.timestamp_s,phase='ABORT',ego=asdict(ego),
                        evaluator_only=dict(ego=asdict(truth),gap=gap,signal=a.labels.get(clock.frame)),failure=failure,
                        applied_safe_command=dict(throttle=0,brake=1,steer=0))
                    log.write(json.dumps(row,allow_nan=False)+'\n');log.flush();r['abort_record']=row
                    raise RuntimeError(failure)
                if a.phase=='APPROACH':
                    normal_red=(color is Signal.RED and row['target']['behavior']=='STOP_SIGNAL' and 'endpoint_limit' not in row['target']['reasons']
                                and row['progress_m']-approach_s>=1. and ego.speed_mps<=.2 and truth.speed_mps<=.2)
                    hold_since=clock.timestamp_s if normal_red and hold_since is None else hold_since if normal_red else None
                    if hold_since is not None and clock.timestamp_s-hold_since>=1.:
                        r['red_stop']=True;r['red_stop_time']=clock.timestamp_s;r['red_stop_gt_gap']=gap
                        r['red_stop_sensor_speed']=ego.speed_mps;r['red_stop_gt_speed']=truth.speed_mps
                        a.phase='RED_HOLD'
                if a.phase=='RED_HOLD' and color is Signal.GREEN and control.greens>=2:
                    a.phase='RESTART';restart_s=row['progress_m'];restart_gt=route.project(truth.position,control.hint).s
                    r['restart_release_frame']=clock.frame;r['restart_release_time']=clock.timestamp_s
                if a.phase in ('RESTART','ENDPOINT'):
                    r['restart_sensor_distance_m']=row['progress_m']-restart_s
                    r['restart_gt_distance_m']=route.project(truth.position,control.hint).s-restart_gt
                    if r['restart_sensor_distance_m']>=1. and r['restart_gt_distance_m']>=1.:r['green_restart']=True;a.phase='ENDPOINT'
                    stopped=ego.speed_mps<=.2 and truth.speed_mps<=.2 and 'endpoint_limit' in row['target']['reasons']
                    endpoint_since=clock.timestamp_s if stopped and endpoint_since is None else endpoint_since if stopped else None
                    if endpoint_since is not None and clock.timestamp_s-endpoint_since>=1.:
                        r['normal_endpoint']=True
                a.apply_control(command)
                row.update(cycle=n,frame=clock.frame,time=clock.timestamp_s,phase=a.phase,ego=asdict(ego),
                    evaluator_only=dict(ego=asdict(truth),gap=gap,signal=a.labels.get(clock.frame)),
                    normal_red_stop=r['red_stop'],green_restart=r['green_restart'])
                log.write(json.dumps(row,allow_nan=False)+'\n');log.flush();r['cycles']=n+1
                if n%100==0:
                    used=sum(p.stat().st_size for p in out.rglob('*') if p.is_file())
                    if used>190*1024**2:raise RuntimeError('EVIDENCE_BUDGET_RESERVE_STOP')
                if r['normal_endpoint']:break
            r['final_gt_gap_m']=gap;r['final_sensor_speed']=ego.speed_mps;r['final_gt_speed']=truth.speed_mps
            r['elapsed_s']=clock.timestamp_s-start
            if not (r['red_stop'] and r['green_restart'] and r['normal_endpoint']):r['incomplete']='REQUIRED_PHASE_NOT_EXERCISED_WITHIN_BUDGET'
    except Exception:r['errors'].append(traceback.format_exc())
    finally:
        if a is not None:
            try:a.emergency_brake()
            except Exception:r['errors'].append(traceback.format_exc())
            try:r['cleanup']=a.close()
            except Exception:r['errors'].append(traceback.format_exc())
            try:a.finish_observer()
            except Exception:r['errors'].append(traceback.format_exc())
            r['callbacks']=a.callback_counts;r['worker_error']=a.worker_error
            write_json(out/'tick-requests.json',a.tick_requests)
            try:
                if a.first_writer.ledger:
                    r['first_image']=a.first_writer.ledger[0];first=r['first_image']
                    r['first_integrity']=a.first_writer.audit(first['frame'])
                    (out/'first-image/first-preview.png').write_bytes(png_from_bgra((out/'first-image'/first['file']).read_bytes(),first['width'],first['height']))
            except Exception:r['errors'].append(traceback.format_exc())
        if before is not None:
            try:
                post=SessionObserver().snapshot('localhost');write_json(out/'post.json',post);r['restoration']=compare_snapshots(before,post)
            except Exception:r['errors'].append(traceback.format_exc())
        if not r['errors'] and r.get('cleanup',{}).get('ok') and r.get('restoration',{}).get('ok'):
            r['status']='PASS_PENDING_SERVER_EXIT' if r['red_stop'] and r['green_restart'] and r['normal_endpoint'] else 'INCOMPLETE'
        r['finished_at']=now();write_json(out/'result.json',r)
    return r

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--target',required=True);p.add_argument('--route',required=True);p.add_argument('--policy',default='config/m3_signal_hsv_temporary.json');a=p.parse_args()
    r=execute(a.output,a.target,a.route,a.policy);print(json.dumps(r,indent=2));sys.exit(0 if r['status'].startswith('PASS') else 1)
