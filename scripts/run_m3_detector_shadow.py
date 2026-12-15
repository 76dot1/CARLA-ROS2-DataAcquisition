"""B3B4 one attempt. External owner starts/stops fresh server; no repair/retry."""
import argparse
from collections import Counter
from dataclasses import asdict
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from autonomy.adapters.m1_session_adapter import SessionObserver,compare_snapshots,now
from autonomy.adapters.m2_shadow_adapter import write_json
from autonomy.adapters.m3_detector_adapter import M3DetectorAdapter
from autonomy.m3_single_lead import validate_environment
from autonomy.m3_cleanup_audit import cleanup_audit
from autonomy.m3_detector_run import drive_shadow
from autonomy.m2_entry import assess_entry
from autonomy.m3_raw_writer import TOTAL_BUDGET
from autonomy.shadow_metrics import distribution
from autonomy.runner import diagnostic_proof,DIAGNOSTIC_PATH
from run_m3_front_shadow import baseline,front_assessment


def continuous_follow_duration(rows):
    """Observed first-to-last simulation time, reset at every non-FOLLOW cycle."""
    start=None; longest=0.
    for row in rows:
        if (row.get('follow') or {}).get('behavior')!='FOLLOW':
            start=None
            continue
        timestamp=row['clock']['timestamp_s']
        if start is None:
            start=timestamp
        longest=max(longest,timestamp-start)
    return longest


def environment_preflight():
    import carla
    import torch
    import torchvision
    import rfdetr
    versions=dict(python=platform.python_version(),carla=importlib.metadata.version('carla'),
                  torch=torch.__version__,torchvision=torchvision.__version__,rfdetr=importlib.metadata.version('rfdetr'))
    result=validate_environment(versions,torch.cuda.is_available())
    result.update(api_calls=0,model_instances=0,inference_calls=0,executable=sys.executable)
    return result


def execute(host,output,weights,*,association=False,gap_shadow=False,sensor_lead_shadow=False,follow_control=False,initial_gap_m=None,observation_s=8.,stopped_lead=False):
    if stopped_lead and (not follow_control or observation_s!=18. or initial_gap_m!=10.):
        raise ValueError("D2 requires fixed 18s/10m sensor FOLLOW")
    if observation_s==18. and not stopped_lead:
        raise ValueError("18s only for stopped-lead scenario")
    if observation_s not in (8.,10.,18.) or (observation_s!=8. and not follow_control):
        raise ValueError('Only approved FOLLOW window change')
    if initial_gap_m is not None and (not follow_control or initial_gap_m not in (10.,12.)):
        raise ValueError('Only approved FOLLOW initial gaps')
    follow_gap=12. if initial_gap_m is None else initial_gap_m
    if follow_control and not sensor_lead_shadow:
        raise ValueError('FOLLOW requires sensor-only LeadVehicleObservation')
    if sensor_lead_shadow and not gap_shadow:
        raise ValueError('Sensor lead Shadow requires gap Shadow')
    if gap_shadow and not association:
        raise ValueError('Gap Shadow requires same-frame association')
    output=Path(output);output.mkdir(parents=True,exist_ok=False)
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    record=dict(run_id=output.name,status='FAIL',errors=[],started_at=now(),actual_attempts=0,
        positive_vehicle_detection_observed='NO',production_detector_accuracy='NOT_VERIFIED',
        condition=dict(map='Town02',profile='N0',seed=2042,ego_kmh=20,lead_kmh=20,offset_m=0,
            bumper_gap_m=30,dt_s=.05,sensor_tick_s=0,observation_s=observation_s,warmup_iterations=10,
            raw_collection_confidence=.05,gt_role='same-frame evaluation/supervision only',
            radar_role='raw + B2D startup only; no fusion',budget_bytes=TOTAL_BUDGET))
    if association:
        record['condition'].update(radar_role='same-frame Radar-camera bbox membership Shadow',
            association_confidence=.10,association_history_frames=64)
    if gap_shadow:
        record['condition'].update(lead_kmh=15,gap_shadow=True,gt_gap_role='evaluation/safety only',
            gap_supervisor_min_m=12,ego_supervisor_max_mps=None,
            gap_estimator='P10 longitudinal clearance',relative_speed_estimator='median eligible raw radial velocity',
            gt_velocity_role='same-frame world vectors; evaluation only')
        # Nominal kinematics only, not a new speed cap/braking guarantee.
        reserve=29.5-(20-15)/3.6*8
        record['gap_safety_preflight']=dict(initial_min_m=29.5,nominal_closure_m=(20-15)/3.6*8,
            ego_planned_mps=20/3.6,lead_planned_mps=15/3.6,
            nominal_end_gap_m=reserve,existing_gap_supervisor_m=12,passed=reserve>12,
            limitation='planned speeds only; existing gap/collision/lane/sensor supervision retained; no upper-speed guard')
        if reserve<=12:raise RuntimeError('Gap Shadow nominal closing margin insufficient')
    if sensor_lead_shadow:
        record['condition'].update(sensor_lead_shadow=True,lead_selection='sensor-only nearest positive P10 + Route relevance',
            selection_gt_feedback=False,follow_control=False)
    if follow_control:
        from autonomy.m3_follow import TIMING
        record['condition'].update(follow_control=True,bumper_gap_m=follow_gap,gap_supervisor_min_m=None,
            signal_behavior='disabled scenario',freshness_s=TIMING.max_age_s,minimum_radar_support=6)
        record['gap_safety_preflight']=dict(initial_min_m=follow_gap-.5,follow_entry_gap_m=3+1.5*20/3.6,
            lead_kmh=15,standstill_gap_m=3,closure_during_age_m=(6.123-15/3.6)*TIMING.max_age_s,
            relative_braking_distance_m=(6.123-15/3.6)**2/(2*2),
            passed=follow_gap-.5>3+(6.123-15/3.6)*TIMING.max_age_s+(6.123-15/3.6)**2/(2*2),
            limitation='kinematic planning check using known transient envelope and existing Behavior deceleration; not a braking guarantee; no GT gap input')
        if not record['gap_safety_preflight']['passed']:raise RuntimeError('FOLLOW planning margin failed')
    if stopped_lead:
        from autonomy.m3_stopped_lead import DECEL_START_S,DECEL_MPS2,STOP_S
        record['condition']['stopped_lead_profile']=dict(decel_start_s=DECEL_START_S,decel_mps2=DECEL_MPS2,requested_zero_s=STOP_S,window_s=18.,restart=False)
        record['condition']['association_record_capacity']=256
    observer=SessionObserver();adapter=None;before=None;result=None;rows=[];detections=[]
    def error(stage,exc):
        record['errors'].append(dict(stage=stage,type=type(exc).__name__,message=str(exc),traceback=traceback.format_exc()))
    try:
        record['environment_preflight']=environment_preflight()
        if not record['environment_preflight']['passed']:raise RuntimeError('Unified environment mismatch')
        gate=ROOT/'config/m2_entry_gates_v1.json'
        assessment=assess_entry(gate,ROOT/'results/m2/m2b2-holdout-N0-analysis/metrics.json',profile='N0')
        if not assessment.passed:raise RuntimeError('Frozen entry evidence failed')
        record['entry']=asdict(assessment)
        record['collision_proof']=diagnostic_proof(DIAGNOSTIC_PATH,'Town02')
        config=json.loads((ROOT/'config/m1_route.json').read_text())
        scope=json.loads((ROOT/'config/m2_c0_scope.json').read_text())
        if hashlib.sha256((ROOT/'config/m1_route.json').read_bytes()).hexdigest()!=scope['route_file_sha256']:
            raise RuntimeError('Known route hash mismatch')
        before=observer.snapshot(host);write_json(output/'preflight.json',before);baseline(before)
        record['source_hashes']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
            for folder in ('src','scripts','config') for p in (ROOT/folder).rglob('*') if p.suffix in ('.py','.json')}
        write_json(output/'plan.json',record)
        adapter=M3DetectorAdapter(output/'sensors',output/'front',association=association,gap_shadow=gap_shadow,sensor_lead_shadow=sensor_lead_shadow,follow_control=follow_control,initial_gap_m=initial_gap_m,observation_s=observation_s,stopped_lead=stopped_lead);adapter.connect(host)
        record['actual_attempts']=1
        result,rows=drive_shadow(adapter,config,output/'run',assessment,gate,weights)
    except (Exception,KeyboardInterrupt) as exc:error('preflight_or_run',exc)
    finally:
        if adapter is not None:
            try:record['cleanup']=adapter.close()
            except (Exception,KeyboardInterrupt) as exc:error('cleanup',exc)
            try:adapter.gpu_sample('after_run_cleanup')
            except (Exception,KeyboardInterrupt) as exc:error('gpu_final',exc)
        if before is not None:
            try:
                after=observer.snapshot(host);write_json(output/'independent-post.json',after)
                action=record.get('cleanup',{}).get('scenario_cleanup')
                if action is not None:
                    record['independent_cleanup']=cleanup_audit(action['owned_actor_ids'],
                        action['requested_destroy_ids'],action['destroy_call_results'],after['actors'])
                baseline(after)
                record['restoration']=compare_snapshots(before,after)
            except (Exception,KeyboardInterrupt) as exc:
                error('post',exc)
                if 'independent_cleanup' not in record:
                    record['independent_cleanup']=dict(cleanup_verdict='UNVERIFIED',verification_error=str(exc))
        if result is not None:
            try:write_json(output/'run/result.json',result)
            except (Exception,KeyboardInterrupt) as exc:error('run_result',exc)
        if adapter is not None:
            try:record['front']=front_assessment(adapter)
            except (Exception,KeyboardInterrupt) as exc:error('front_audit',exc)
            try:
                detections=adapter.finalize_shadow()
                if gap_shadow:
                    record['gap_relative_speed']=json.loads((output/'gap-relative-speed-summary.json').read_text())
                if sensor_lead_shadow:
                    record['sensor_lead']=json.loads((output/'sensor-lead-summary.json').read_text())
                if association and adapter.association is not None:
                    record['association']=adapter.association.summary()
                record['scheduler']=adapter.scheduler.summary() if adapter.scheduler else None
                record['lead_initial']=adapter.lead_initial
                record['memory']=adapter.memory_records
                visible=[r for r in detections if r['gt']['visibility']=='VISIBLE']
                positives=[r for r in detections if r['positive_observed']]
                record.update(processed_gt_visible=len(visible),positive_frames=len(positives),
                    positive_vehicle_detection_observed='YES' if positives else 'NO',
                    confidence=distribution(c['confidence'] for r in detections for c in r['candidates']),
                    iou=distribution(v for r in detections for v in r['candidate_gt_ious'] if v is not None),
                    inference_s=distribution(r['inference_duration_s'] for r in detections),
                    simulation_age_s=distribution(r['scheduling']['age_simulation_s_at_publication'] for r in detections))
            except (Exception,KeyboardInterrupt) as exc:error('detector_audit',exc)
        try:
            states=Counter(r['readiness']['state'] for r in rows)
            record['states']=dict(states)
            scheduler=record.get('scheduler') or {};counts=scheduler.get('counts',{})
            record['run']=result
            record['checks']=dict(environment=record.get('environment_preflight',{}).get('passed') is True,
                sensor_control=states.get('READY',0)>0 and all(r['control']['input_origin']=='SENSOR' for r in rows if r['readiness']['state']=='READY'),
                no_invalid=set(states)<= {'INITIALIZING','READY'},
                intentional_stop=bool(result and result['status']=='COMPLETED_WINDOW' and result['gt_stop']['status']=='PASS' and result['sensor_stop']['status']=='PASS'),
                observation_duration=bool(result and observation_s-1e-8<=result.get('observation_duration_s',0)<observation_s+.05),
                collision=bool(result is not None and not result['collisions'] and not record.get('cleanup',{}).get('collisions')),
                raw_front=record.get('front',{}).get('passed') is True,
                warmup=scheduler.get('warmup_completed')==10,
                detector=counts.get('processed',0)>0 and counts.get('failure',1)==0 and counts.get('rejected_input',1)==0,
                bounded_full_diagnostics=scheduler.get('event_samples_discarded')==0 and counts.get('results_evicted')==0,
                detector_drain=scheduler.get('phase')=='DETECTOR_FINISHED' and not scheduler.get('worker_alive') and not scheduler.get('failure'),
                same_frame_gt=len(detections)==counts.get('processed',-1),
                overlays=bool(adapter and adapter.bridge.window and set(adapter.bridge.overlays)==set(adapter.bridge.window.overlay_frames)),
                cleanup=record.get('cleanup',{}).get('ok') is True
                    and record.get('independent_cleanup',{}).get('cleanup_verdict')=='PASS',
                restoration=record.get('restoration',{}).get('ok') is True)
            if association:
                a=record.get('association',{})
                record['checks']['association_same_frame']=a.get('frames',0)>0 and a.get('frames')==counts.get('processed') and a.get('frame_status')=={'SUCCESS':a.get('frames')}
                record['association_point_observed']=any(a.get('point_status',{}).get(s,0)>0 for s in ('UNIQUE','AMBIGUOUS'))
                record['checks']['association_point_observed']=record['association_point_observed']
            if gap_shadow:
                comparison=record.get('gap_relative_speed',{})
                record['checks']['gap_relative_speed_same_frame']=comparison.get('comparison_complete') is True and comparison.get('frames')==counts.get('processed')
            if sensor_lead_shadow:
                lead=record.get('sensor_lead',{})
                record['checks']['sensor_lead_complete']=lead.get('frames')==counts.get('processed') and lead.get('invalid_frames')==0
            if follow_control:
                active=[x for x in rows if x.get('follow') is not None]
                states_follow=[x['follow']['behavior'] for x in active]
                record['checks']['sensor_follow_entered']='FOLLOW' in states_follow and (observation_s in (10.,18.) or 'CRUISE' in states_follow)
                if observation_s==10.:
                    record['continuous_follow_duration_s']=continuous_follow_duration(rows)
                    record['checks']['sustained_follow']=record['continuous_follow_duration_s']>=5.
                record['checks']['perception_control_no_abort']=not any(x['follow']['abort_reason'] for x in active)
                if stopped_lead:
                    response=(result or {}).get('stopped_lead_response',{})
                    record['checks']['lead_stop_before_finalization']=response.get('lead_gt_stop',{}).get('status')=='PASS'
                    record['checks']['ego_sensor_stop_by_follow']=response.get('sensor_stop',{}).get('status')=='PASS'
                    record['checks']['ego_gt_stop_by_follow']=response.get('ego_gt_stop',{}).get('status')=='PASS'
                    record['checks']['stable_before_lead_decel']=response.get('deceleration_precondition_passed') is True
                    record['checks']['positive_gap']=bool(active) and min(x['lead_evaluation']['longitudinal_gt_gap_m'] for x in active)>0
                    record['checks']['lead_observation_remains_valid']=all(x['follow']['observation_status'] in ('WAITING','VALID_LEAD') for x in active)
            record['evidence_bytes_before_result']=sum(p.stat().st_size for p in output.rglob('*') if p.is_file())
            record['checks']['budget']=record['evidence_bytes_before_result']<TOTAL_BUDGET-1024*1024  # reserve result overhead
            if not record['errors'] and result and not result['errors'] and all(record['checks'].values()):
                record['status']='RUNTIME_PASS_PENDING_SERVER_EXIT'
            elif not rows:record['status']='BLOCKED'
        except (Exception,KeyboardInterrupt) as exc:error('verdict',exc)
        record['finished_at']=now();record['observer_events']=observer.events
        write_json(output/'result.json',record)
        json.loads((output/'result.json').read_text())
    return record


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--host',required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--weights',type=Path,required=True)
    p.add_argument('--association',action='store_true',help='Enable minimal same-frame Radar-camera Shadow only')
    p.add_argument('--gap-shadow',action='store_true',help='Evaluation-only same-frame GT geometry; lead 15 km/h')
    p.add_argument('--sensor-lead-shadow',action='store_true')
    p.add_argument('--follow-control',action='store_true')
    p.add_argument('--stopped-lead',action='store_true')
    p.add_argument('--initial-gap-m',type=float)
    p.add_argument('--observation-s',type=float,default=8.)
    a=p.parse_args();r=execute(a.host,a.output,a.weights,association=a.association,gap_shadow=a.gap_shadow,sensor_lead_shadow=a.sensor_lead_shadow,follow_control=a.follow_control,initial_gap_m=a.initial_gap_m,observation_s=a.observation_s,stopped_lead=a.stopped_lead)
    print(json.dumps(dict(status=r['status'],run_id=r['run_id'],errors=r['errors'])),flush=True)
    raise SystemExit(0 if r['status']=='RUNTIME_PASS_PENDING_SERVER_EXIT' else 1)
