"""M5 evidence-preserving classification. No execution, raw rewriting or ODD inference."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

STATUSES = ('ACTUAL_PASS','ACTUAL_FAIL','SAFE_ABORT','PREFLIGHT_BLOCKED',
            'NOT_RUN','OFFLINE_ONLY','NOT_VERIFIED')
EVALUATION_UNITS = ('NORMAL_DRIVING','BRAKE_ONLY_DIAGNOSTIC','SENSOR_STATIC',
                    'INFRASTRUCTURE_ONLY','OFFLINE_CONTRACT')
SCENARIO_ENVIRONMENTS = {'m4_town02_stationary_lead':'A',
                         'm3_lane_change_town06':'B','m3_lane_radar_static':'B'}


def classify(data):
    """Explicit existing assessment schemas only; unknown/contradictory stays unknown."""
    original=data.get('overall_result',data.get('status',data.get('normal_follow','UNKNOWN')))
    control=data.get('control',{})
    attempts=data.get('counts',{}).get('normal_follow_attempts',data.get('follow_attempts',0))
    driving=(type(attempts) is int and attempts==1 and type(control.get('confirmed')) is int
             and control['confirmed']>0 and control.get('positive_throttle',0)>0)
    if driving:
        terminal=control.get('terminal_brake',{})
        reason=terminal.get('reason','')
        if reason.startswith('LATCHED_EMERGENCY:') and terminal.get('matched') is True:
            if original=='PASS':return 'NOT_VERIFIED',original,driving,'CONTRADICTORY_PASS_AND_ABORT'
            collisions=data.get('performance',{}).get('collision_events')
            if type(collisions) is not int:return 'NOT_VERIFIED',original,driving,'ABORT_SAFETY_NOT_VERIFIED'
            if collisions>0:return 'ACTUAL_FAIL',original,driving,'COLLISION_DURING_ABORT'
            return 'SAFE_ABORT',original,driving,reason
        if data.get('actual_follow_result')=='PASS' and original=='PASS':
            return 'ACTUAL_PASS',original,driving,'RECORDED_ACTUAL_FOLLOW_PASS'
        if original in ('NOT_PASSED','FAIL'):
            return 'ACTUAL_FAIL',original,driving,'RECORDED_ACTUAL_FAILURE'
        return 'NOT_VERIFIED',original,driving,'ACTUAL_VERDICT_UNRESOLVED'
    if ('PREFLIGHT_BLOCKED' in str(original) or original=='ENVIRONMENT_BLOCKED'
            or (original=='BLOCKED_PRECHECK_INFRASTRUCTURE_FAILURE' and data.get('runner_calls')==0)):
        return 'PREFLIGHT_BLOCKED',original,False,data.get('first_blocker','PRE_EXECUTION_BLOCK')
    if str(original).startswith('OFFLINE_'):
        return 'OFFLINE_ONLY',original,False,'NO_ACTUAL_DRIVING_EVIDENCE'
    if original=='NOT_RUN':return 'NOT_RUN',original,False,'EXPLICIT_NOT_RUN'
    return 'NOT_VERIFIED',original,False,'UNSUPPORTED_OR_INSUFFICIENT_EVIDENCE'


def load_record(root, assessment_path, *, environment, source_manifest=None,
                in_odd=None, odd_basis=None, scenario_id=None, evaluation_unit=None):
    root=Path(root).resolve();path=(root/assessment_path).resolve()
    path.relative_to(root)  # Results may only refer to this repository.
    if environment not in ('A','B'):raise ValueError('representative environment A/B required')
    if ((scenario_id is None) != (evaluation_unit is None) or
            scenario_id is not None and (SCENARIO_ENVIRONMENTS.get(scenario_id)!=environment
                                         or evaluation_unit not in EVALUATION_UNITS)):
        raise ValueError('explicit compatible scenario/evaluation-unit binding required')
    if (in_odd is not None and type(in_odd) is not bool) or (in_odd is not None and not odd_basis):
        raise ValueError('explicit ODD evaluation evidence required')
    raw=path.read_bytes();data=json.loads(raw.decode('utf-8-sig'))
    status,original,driving,reason=classify(data)
    manifest=None
    if source_manifest:
        m=(root/source_manifest).resolve();m.relative_to(root)
        if m.is_file():manifest={'path':m.relative_to(root).as_posix(),'sha256':sha256(m.read_bytes()).hexdigest()}
    # A catalog may not silently declare IN_ODD. Require a persisted independent
    # assessment explicitly binding this run to the representative ODD.
    basis=None
    if in_odd is not None:
        b=(root/odd_basis).resolve();b.relative_to(root)
        proof=json.loads(b.read_text(encoding='utf-8-sig'))
        if (proof.get('run_id')!=data.get('run_id') or proof.get('environment')!=environment
                or proof.get('in_odd') is not in_odd
                or scenario_id is not None and (proof.get('scenario_id')!=scenario_id
                                                or proof.get('evaluation_unit')!=evaluation_unit)):
            raise ValueError('ODD proof binding mismatch')
        basis={'path':b.relative_to(root).as_posix(),'sha256':sha256(b.read_bytes()).hexdigest()}
    eligible=(driving and evaluation_unit=='NORMAL_DRIVING' and scenario_id is not None
              and in_odd is True and manifest is not None and bool(data.get('run_id'))
              and status in ('ACTUAL_PASS','ACTUAL_FAIL','SAFE_ABORT'))
    return dict(environment=environment,scenario_id=scenario_id,evaluation_unit=evaluation_unit,
        run_id=data.get('run_id'),status=status,
        original_verdict=original,reason=reason,actual_driving_evidence=driving,
        source_manifest=manifest,in_odd=in_odd,odd_basis=basis,eligible=eligible,
        assessment={'path':path.relative_to(root).as_posix(),'sha256':sha256(raw).hexdigest()},
        metrics=data.get('metrics',data.get('control',{})),original_assessment=data)


def summarize(records):
    # Reimporting the same run must not inflate either count.
    keys=[(r['environment'],r['run_id'] or r['assessment']['path']) for r in records]
    if len(keys)!=len(set(keys)):raise ValueError('duplicate run/evidence')
    out={}
    for env in ('A','B'):
        rows=[r for r in records if r['environment']==env]
        eligible=[r for r in rows if r['eligible']]
        passed=sum(r['status']=='ACTUAL_PASS' for r in eligible)
        out[env]=dict(classifications=dict(Counter(r['status'] for r in rows)),
            in_odd_actual_count=len(eligible),actual_pass_count=passed,
            success_rate=passed/len(eligible) if eligible else None,
            rate_status='COMPUTABLE' if eligible else 'NO_ELIGIBLE_ACTUAL_IN_ODD_RUNS')
    return out


# Restored unchanged M1/M2 public API; verified against the R69 source hash.
import math
from .metrics import mean_absolute_error,root_mean_square_error


def evaluate(samples,cruise_speed,offset=0):
    if not samples:return {'pass':False,'reason':'empty_samples'}
    cruise=[s for s in samples if s['elapsed_s']>=5 and abs(s['target_speed_mps']-cruise_speed)<1e-6]
    tail=samples[-20:]
    stopped=len(tail)==20 and all(abs(s['remaining_m'])<=1 and s['endpoint_distance_m']<=1 and s['speed_mps']<=.2 for s in tail)
    errors=[s['cross_track_m'] for s in samples]
    cruise_mae=mean_absolute_error(s['speed_mps']-s['target_speed_mps'] for s in cruise)
    rmse=root_mean_square_error(errors)
    recovery=offset==0
    if offset:
        for i,s in enumerate(samples):
            if s['elapsed_s']>5:break
            window=samples[i:i+20]
            if len(window)==20 and all(abs(x['cross_track_m'])<=.25 for x in window):
                recovery=True
                break
    checks={'endpoint_stop':stopped,'cross_track_rmse':rmse<=.5,
            'cross_track_max':max(abs(e) for e in errors)<=1,
            'lane_footprint':min(s['lane_margin_m'] for s in samples)>=0,
            'speed_mae':cruise_mae is not None and cruise_mae<=.5,
            'cruise_samples':len(cruise)>=100,
            'speed_peak':max(s['speed_mps'] for s in samples)<=cruise_speed+.8,
            'frames':all(b['frame']==a['frame']+1 and b['input_frame']==a['frame'] for a,b in zip(samples,samples[1:])),
            'recovery':recovery}
    return {'pass':all(checks.values()),'checks':checks,'sample_count':len(samples),
            'cruise_sample_count':len(cruise),'cruise_speed_mae_mps':cruise_mae,
            'cross_track_rmse_m':rmse,'cross_track_max_m':max(abs(e) for e in errors),
            'min_lane_margin_m':min(s['lane_margin_m'] for s in samples),
            'peak_speed_mps':max(s['speed_mps'] for s in samples),
            'final_speed_mps':samples[-1]['speed_mps'],'remaining_m':samples[-1]['remaining_m'],
            'endpoint_distance_m':samples[-1]['endpoint_distance_m'],'simulation_seconds':samples[-1]['elapsed_s']}
