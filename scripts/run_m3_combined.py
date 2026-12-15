"""One bounded sensor lead + natural RGB signal integration attempt."""
import argparse,json,sys,traceback,os
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_combined_adapter import CombinedAdapter
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.m3_signal_control import SignalControl,boundary_distance
from autonomy.route import Route
from autonomy.controller import Controller
from autonomy.types import Point
from autonomy.m3_raw_writer import png_from_bgra


def execute(out,host,weights,scenario_path):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);a=None;before=None
    r=dict(status='FAIL',run_id=out.name,started_at=now(),errors=[],actual_runs=1,signal_mutations=0,gt_decision_input=0,normal_follow_stop=False,green_stopped_lead_hold=False,sensor_restart=False)
    r.update(command_call_attempts=0,command_call_returns=0,completed_control_cycles=0,safety_cycle_calls=0)
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    try:
        scenario=json.loads(Path(scenario_path).read_text());target=json.loads(Path(scenario['target_file']).read_text());route_cfg=json.loads(Path(scenario['route_file']).read_text());policy=json.loads(Path(scenario['policy_file']).read_text())
        write_json(out/'scenario.json',scenario)
        before=SessionObserver().snapshot(host);validate_snapshot(before);write_json(out/'preflight.json',before)
        if before['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed delta')
        a=CombinedAdapter(out,target,policy,scenario);a.connect(host);r['registration']=a.register_static_target()
        cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=route_cfg['route'])
        r['environment']=a.prepare(cfg);r['prepare_returned']=True
        route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in cfg['route']]);a.configure_sensor_lead(route)
        a.emergency_brake();a.load_and_warm(weights);r['model']=a.model_record
        start=a.start_detector_window();a.observation_start=start.frame;a.phase='STARTUP'
        control=SignalControl(route,Controller(r['environment']['wheelbase_m'],r['environment']['max_steer_rad']),target,a.front_bumper,lead_enabled=True)
        armed=False;approach=None;stop_since=None;green_since=None;restart_s=None;restart_gt=None;end_since=None
        r['minimum_gt_gap_m']=1e9;r['minimum_ego_line_margin_m']=1e9;r['minimum_lead_line_margin_m']=1e9
        with (out/'control.jsonl').open('x',encoding='utf-8') as log:
            for n in range(2400):
                clock,ego=a.control_sensor_step();a.advance_scenario(clock)
                control_mode='STARTUP' if not armed else 'NORMAL'
                command,row=control.step(ego,a.latest,clock,armed=armed,hold=not armed,lead_selection=a.latest_sensor_lead)
                if 'endpoint_limit' in row['target']['reasons']:control_mode='ENDPOINT'
                gt=a.evaluate_pair();truth=a.evaluation_ego();margin=boundary_distance(truth,target['stop_world'],target['route'][0]['yaw_rad'],a.front_bumper)
                r['minimum_gt_gap_m']=min(r['minimum_gt_gap_m'],gt['longitudinal_gt_gap_m']);r['minimum_ego_line_margin_m']=min(r['minimum_ego_line_margin_m'],margin);r['minimum_lead_line_margin_m']=min(r['minimum_lead_line_margin_m'],gt['lead_stop_margin_m'])
                if not armed and not row['input_error']:
                    armed=True;a.phase='APPROACH';approach=row['progress_m'];r['armed_frame']=clock.frame
                stopped=ego.speed_mps<=.2 and gt['ego_gt_speed_mps']<=.2
                following=row['target']['behavior']=='FOLLOW' and 'endpoint_limit' not in row['target']['reasons']
                if armed and row['progress_m']-approach>=1 and following and stopped:
                    if stop_since is None:stop_since=clock.timestamp_s
                    if clock.timestamp_s-stop_since>=1:r['normal_follow_stop']=True
                else:stop_since=None
                if r['normal_follow_stop'] and row['green_distinct_frames']>=2 and stopped and following and gt['lead_gt_speed_mps']<=.2 and a.lead_move_start is None:
                    a.phase='GREEN_LEAD_HOLD'
                    if green_since is None:green_since=clock.timestamp_s
                    if clock.timestamp_s-green_since>=2:
                        r['green_stopped_lead_hold']=True;r['green_hold_s']=clock.timestamp_s-green_since
                        a.advance_scenario(clock,start=True);a.phase='LEAD_MOVE';restart_s=row['progress_m'];restart_gt=route.project(truth.position).s
                else:green_since=None
                if restart_s is not None:
                    r['restart_sensor_m']=row['progress_m']-restart_s;r['restart_gt_m']=route.project(truth.position).s-restart_gt
                    if r['restart_sensor_m']>=1 and r['restart_gt_m']>=1:r['sensor_restart']=True;a.phase='EGO_RESTART'
                    if r['sensor_restart'] and not a.lead_moving and following and stopped and gt['lead_gt_speed_mps']<=.2:
                        if end_since is None:end_since=clock.timestamp_s
                    else:end_since=None
                lane_margin=a.lane_margin()
                safety=row['abort'] or ('Lane boundary safety abort' if lane_margin<-.05 else None) or ('BOUNDARY_OR_GAP' if margin<=.25 or gt['lead_stop_margin_m']<=.25 or gt['longitudinal_gt_gap_m']<=.5 else None)
                row.update(cycle=n,frame=clock.frame,time=clock.timestamp_s,phase=a.phase,ego=asdict(ego),evaluator_only=gt,ego_line_margin_m=margin,ego_lane_margin_m=lane_margin,lead_moving=a.lead_moving,safety_abort=safety)
                row.update(control_mode=control_mode,cycle_completed=False,
                    command_call=dict(method='emergency_brake' if safety else 'apply_control',attempted=False,returned=False,exception=None))
                try:
                    row['command_call']['attempted']=True
                    if safety:
                        r['safety_cycle_calls']+=1;a.emergency_brake()
                    else:
                        r['command_call_attempts']+=1;a.apply_control(command)
                        r['command_call_returns']+=1
                    row['command_call']['returned']=True
                except Exception:
                    row['command_call']['exception']=traceback.format_exc()
                    r['failed_command_cycle']=row
                    log.write(json.dumps(row,allow_nan=False)+'\n');log.flush()
                    raise
                row['cycle_completed']=not bool(safety)
                log.write(json.dumps(row,allow_nan=False)+'\n');log.flush();r['cycles']=n+1
                if row['cycle_completed']:r['completed_control_cycles']+=1
                if safety:raise RuntimeError(str(safety))
                if end_since is not None and clock.timestamp_s-end_since>=1:r['normal_final_stop']=True;break
                if n%100==0 and sum(f.stat().st_size for f in out.rglob('*') if f.is_file())>170*1024**2:raise RuntimeError('EVIDENCE_RESERVE_BUDGET')
            r['elapsed_s']=clock.timestamp_s-start.timestamp_s;r['final_gt']=gt;r['final_ego_line_margin_m']=margin
    except Exception:r['errors'].append(traceback.format_exc())
    finally:
        if a is not None:
            try:a.emergency_brake()
            except Exception:r['errors'].append(traceback.format_exc())
            try:r['cleanup']=a.close()
            except Exception:r['errors'].append(traceback.format_exc())
            try:a.finish_observer()
            except Exception:r['errors'].append(traceback.format_exc())
            r['callbacks']=a.callback_counts;write_json(out/'tick-requests.json',a.tick_requests)
            try:
                if a.first_writer.ledger:
                    r['first_image']=a.first_writer.ledger[0];r['first_integrity']=a.first_writer.audit(r['first_image']['frame']);f=r['first_image']
                    (out/'first-image/first-preview.png').write_bytes(png_from_bgra((out/'first-image'/f['file']).read_bytes(),f['width'],f['height']))
            except Exception:r['errors'].append(traceback.format_exc())
        if before is not None:
            try:
                post=SessionObserver().snapshot(host);write_json(out/'post.json',post);r['restoration']=compare_snapshots(before,post)
            except Exception:r['errors'].append(traceback.format_exc())
        if not r['errors'] and r.get('cleanup',{}).get('ok') and r.get('restoration',{}).get('ok'):
            r['status']='PASS_PENDING_SERVER_EXIT' if all(r.get(k) for k in ['normal_follow_stop','green_stopped_lead_hold','sensor_restart','normal_final_stop']) else 'INCOMPLETE'
        r['finished_at']=now();write_json(out/'result.json',r)
    return r

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--host',required=True);p.add_argument('--weights',required=True);p.add_argument('--scenario',required=True);args=p.parse_args();r=execute(args.output,args.host,args.weights,args.scenario);print(json.dumps(r,indent=2));sys.exit(0 if r['status'].startswith('PASS') else 1)
