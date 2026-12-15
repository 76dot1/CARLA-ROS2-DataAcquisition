"""One bounded road15 RED experiment; actual execution requires separate approval."""
import argparse,json,sys,traceback,os,time
from pathlib import Path
from dataclasses import asdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from autonomy.adapters.m3_combined_red_adapter import RedCombinedAdapter as CombinedAdapter
from autonomy.m3_combined_red import load_red, RedPhases, require_observed_lead, constraint_winner, DecelerationWitness
from autonomy.adapters.m1_session_adapter import SessionObserver,validate_snapshot,compare_snapshots,now
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.m3_signal_control import SignalControl,boundary_distance
from autonomy.route import Route
from autonomy.controller import Controller
from autonomy.types import Point
from autonomy.m3_raw_writer import png_from_bgra


def execute(out,host,weights,scenario_path,*,detector_input=384):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);a=None;before=None
    r=dict(status='FAIL',run_id=out.name,started_at=now(),errors=[],actual_runs=1,signal_mutations=0,gt_decision_input=0,normal_follow_stop=False,green_stopped_lead_hold=False,sensor_restart=False)
    r.update(command_call_attempts=0,command_call_returns=0,completed_control_cycles=0,safety_cycle_calls=0,phase_edges=[])
    witness=DecelerationWitness();r['deceleration_segments']=witness.segments
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    try:
        scenario=load_red(scenario_path);target=json.loads(Path(scenario['target_file']).read_text());route_cfg=json.loads(Path(scenario['route_file']).read_text());policy=json.loads(Path(scenario['policy_file']).read_text())
        write_json(out/'scenario.json',scenario)
        before=SessionObserver().snapshot(host);validate_snapshot(before);write_json(out/'preflight.json',before)
        if before['settings']['fixed_delta_seconds'] is not None:raise RuntimeError('Unexpected fixed delta')
        a=CombinedAdapter(out,target,policy,scenario,detector_input=detector_input);a.connect(host);r['registration']=a.register_static_target()
        cfg=dict(map='Town02',dt=.05,blueprint='vehicle.lincoln.mkz_2020',route=route_cfg['route'])
        r['environment']=a.prepare(cfg);r['prepare_returned']=True
        a.check_initial_lead()
        route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in cfg['route']]);a.configure_sensor_lead(route)
        a.emergency_brake();a.load_and_warm(weights);r['model']=a.model_record
        start=a.start_detector_window();a.observation_start=start.frame;a.phase='STARTUP'
        control=SignalControl(route,Controller(r['environment']['wheelbase_m'],r['environment']['max_steer_rad']),target,a.front_bumper,lead_enabled=True)
        phases=RedPhases(scenario);approach=None;stop_since=None;end_since=None;dominant_since=None
        r.update(red_stop=False,signal_dominant_moving=False,normal_final_stop=False,dominant_moving_cycles=0,
                 lead_crossed_on_green=False)
        witness_start=None
        r['minimum_gt_gap_m']=1e9;r['minimum_ego_line_margin_m']=1e9;r['minimum_lead_line_margin_m']=1e9
        with (out/'control.jsonl').open('x',encoding='utf-8') as log:
            for n in range(2400):
                clock,ego=a.control_sensor_step()
                r['last_cycle_boundary']=dict(cycle=n,frame=clock.frame,time=clock.timestamp_s,phase=phases.phase,
                    signal_source=asdict(a.latest.observation.stamp) if a.latest else None,
                    lead_source=asdict(a.latest_sensor_lead.observation.stamp) if a.latest_sensor_lead else None,
                    command_attempted=False)
                input_error=control.validate(a.latest,clock) or require_observed_lead(a.latest_sensor_lead,clock)
                if input_error=='RED_EXPERIMENT_LEAD_UNOBSERVED' and phases.green_time is not None:
                    a.pin_lead_loss(clock,input_error)
                action=phases.update(a.latest,clock,input_error)
                if action:
                    stamp=a.latest.observation.stamp
                    r['phase_edges'].append(dict(action=action,source_frame=stamp.frame,source_time=stamp.timestamp_s,
                        consume_frame=clock.frame,consume_time=clock.timestamp_s,consume_monotonic=time.monotonic()))
                    a.set_lead_phase(action,clock);a.request_red_event(action,clock)
                a.phase=phases.phase
                waiting=phases.red_time is None
                if not waiting and approach is None:approach=route.project(ego.position).s
                command,row=control.step(ego,a.latest,clock,armed=phases.green_time is not None,
                    hold=waiting,lead_selection=a.latest_sensor_lead)
                control_mode='STARTUP' if waiting else 'NORMAL'
                if 'endpoint_limit' in row['target']['reasons']:control_mode='ENDPOINT'
                gt=a.evaluate_pair();truth=a.evaluation_ego()
                margin=boundary_distance(truth,target['stop_world'],target['route'][0]['yaw_rad'],a.front_bumper)
                r['minimum_gt_gap_m']=min(r['minimum_gt_gap_m'],gt['longitudinal_gt_gap_m'])
                r['minimum_ego_line_margin_m']=min(r['minimum_ego_line_margin_m'],margin)
                r['minimum_lead_line_margin_m']=min(r['minimum_lead_line_margin_m'],gt['lead_stop_margin_m'])
                if not r['lead_crossed_on_green'] and gt['lead_stop_margin_m'] <= 0:
                    if phases.phase != 'LEAD_GREEN' or row['signal']['state'] != 'green':
                        raise RuntimeError('Lead did not cross during the preceding observed GREEN')
                    r['lead_crossed_on_green']=True
                    r['lead_crossing_time']=clock.timestamp_s
                    a.request_red_event('GREEN_CROSSING',clock)
                winner=constraint_winner(row)
                dominant=(not waiting and not input_error and winner=='SIGNAL' and
                    row['signal']['state']=='red' and row['target']['behavior']=='STOP_SIGNAL' and
                    'endpoint_limit' not in row['target']['reasons'])
                moving=dominant and a.lead_moving and gt['lead_route_longitudinal_mps']>.05
                caps=row['constraint_caps']
                sample=dict(frame=clock.frame,time=clock.timestamp_s,ego_sensor_speed_mps=ego.speed_mps,
                    ego_gt_speed_mps=gt['ego_gt_speed_mps'],target_mps=row['target']['speed_mps'],
                    lead_longitudinal_mps=gt['lead_route_longitudinal_mps'],lead_progress_m=gt['lead_body_audit']['front_m'],
                    caps=caps)
                if moving:
                    r['dominant_moving_cycles']+=1;a.request_red_event('SIGNAL_DOMINANCE',clock)
                if witness.update(moving,sample):r['signal_dominant_moving']=True
                stopped=ego.speed_mps<=.2 and gt['ego_gt_speed_mps']<=.2
                normal_stop=dominant and stopped and row['progress_m']-approach>=1.
                stop_since=(clock.timestamp_s if stop_since is None else stop_since) if normal_stop else None
                if stop_since is not None and clock.timestamp_s-stop_since>=1:
                    r['red_stop']=True;r['red_stop_time']=clock.timestamp_s;r['red_stop_gap_m']=margin
                    a.request_red_event('RED_HOLD',clock)
                both_stopped=normal_stop and phases.phase=='LEAD_BRAKE' and not a.lead_moving and gt['lead_gt_speed_mps']<=.2
                end_since=(clock.timestamp_s if end_since is None else end_since) if both_stopped else None
                lane_margin=a.lane_margin()
                safety=(row['abort'] or (input_error if phases.green_time is not None else None)
                    or ('Lane boundary safety abort' if lane_margin<-.05 else None)
                    or ('BOUNDARY_OR_GAP' if margin<=.25 or gt['longitudinal_gt_gap_m']<=.5 else None))
                row.update(constraint_winner=winner,signal_dominant_moving=moving,
                    lead_scenario_action=action,green_edge_time=phases.green_time,red_edge_time=phases.red_time,
                    normal_red_stop=bool(stop_since is not None))
                row.update(cycle=n,frame=clock.frame,time=clock.timestamp_s,phase=a.phase,ego=asdict(ego),evaluator_only=gt,ego_line_margin_m=margin,ego_lane_margin_m=lane_margin,lead_moving=a.lead_moving,safety_abort=safety)
                row.update(control_mode=control_mode,cycle_completed=False,
                    command_call=dict(method='emergency_brake' if safety else 'apply_control',attempted=False,returned=False,exception=None))
                try:
                    row['command_call']['attempted']=True
                    r['last_cycle_boundary']['command_attempted']=True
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
                if end_since is not None and clock.timestamp_s-end_since>=1:
                    r['normal_final_stop']=True;a.request_red_event('END',clock);break
                if n%100==0 and sum(f.stat().st_size for f in out.rglob('*') if f.is_file())>170*1024**2:raise RuntimeError('EVIDENCE_RESERVE_BUDGET')
            r['elapsed_s']=clock.timestamp_s-start.timestamp_s;r['final_gt']=gt;r['final_ego_line_margin_m']=margin
    except Exception:
        r['errors'].append(traceback.format_exc())
        r['failure_layer']='SCENARIO_ASSUMPTION' if any(x in r['errors'][-1] for x in ('NATURAL_RED_WINDOW','RED_WINDOW_ENDED')) else 'RUNTIME_OR_PERCEPTION'
    finally:
        if a is not None:
            r['lead_commands']=a.lead_commands
            try:a.emergency_brake()
            except Exception:r['errors'].append(traceback.format_exc())
            try:r['cleanup']=a.close()
            except Exception:r['errors'].append(traceback.format_exc())
            try:r['lead_loss_evidence']=a.finalize_lead_loss()
            except Exception:r['lead_loss_evidence']=dict(secondary_errors=[traceback.format_exc()])
            try:a.finish_observer()
            except Exception:r['errors'].append(traceback.format_exc())
            r['callbacks']=a.callback_counts;write_json(out/'tick-requests.json',a.tick_requests)
            r['events']=a.red_event_records;r['events_not_captured']=a.red_event_requests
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
            r['status']='PASS_PENDING_SERVER_EXIT' if all(r.get(k) for k in ['lead_crossed_on_green','red_stop','signal_dominant_moving','normal_final_stop']) else 'INCOMPLETE'
        r['finished_at']=now();write_json(out/'result.json',r)
    return r

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('output');p.add_argument('--host',required=True);p.add_argument('--weights',required=True);p.add_argument('--scenario',required=True);p.add_argument('--detector-input',type=int,choices=(384,512),default=384);args=p.parse_args();r=execute(args.output,args.host,args.weights,args.scenario,detector_input=args.detector_input);print(json.dumps(r,indent=2));sys.exit(0 if r['status'].startswith('PASS') else 1)
