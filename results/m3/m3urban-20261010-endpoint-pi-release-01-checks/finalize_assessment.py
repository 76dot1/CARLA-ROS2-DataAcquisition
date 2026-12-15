"""Keep functional outcome separate from the frozen experiment comparability gate."""
from pathlib import Path
import json,hashlib,math
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_text('utf-8-sig'))
def save(n,x):
    with (HERE/n).open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,ensure_ascii=False,allow_nan=False)
criteria=read(HERE/'evaluation-criteria.json');fixed=read(HERE/'speed-comparison.json');diagnostic=read(HERE/'diagnostic-comparison.json');functional=read(HERE/'assessment.json')
observations={}
for label in ['Baseline','Candidate']:
    r=read(ROOT/'results/m3'/diagnostic[label]['run']/'result.json');rows=read(HERE/(label.lower()+'-speed-series.json'))
    whole_zoh=sum(x['next_dt'] for x in rows if x['gt_kmh']>20)
    doc=read(ROOT/'config/m3_urban_town02_candidate.json');start,end=doc['analysis']['junction_route_s']
    turn=[x for x in rows if start<=x['progress_m']<=end]
    first_release=next((x for x in rows if x['release']),None)
    observations[label]=dict(whole_gt_above20_zoh_s=whole_zoh,whole_gt_above20_samples=sum(x['gt_kmh']>20 for x in rows),
        control_rows=len(rows),first_release=first_release,last_in_diagnostic_zone=next(x for x in reversed(rows) if x['progress_m']<=40.1),
        turn=dict(samples=len(turn),sensor_min_kmh=min(x['sensor_kmh'] for x in turn),sensor_max_kmh=max(x['sensor_kmh'] for x in turn),gt_max_kmh=max(x['gt_kmh'] for x in turn),
                  brake_samples=sum(x['brake']>0 for x in turn),max_abs_steer=max(abs(x['steer']) for x in turn)),
        endpoint_remaining_sensor=r['endpoint_evaluation']['sensor_remaining_m'],endpoint_remaining_gt=r['endpoint_evaluation']['gt_remaining_m'])
save('extended-observations.json',observations)
assert functional['status']=='PASS' and functional['whole_body_min_m']>=criteria['corridor_min_m']
assert not fixed['Candidate']['comparable'] and fixed['Baseline']['comparable']
assert all(s=='NOT_EVALUATED' for s in fixed['checks'].values())
interruptions=diagnostic['Candidate']['interruption_samples'];assert len(interruptions)==13
assert max(x['time'] for x in interruptions)<observations['Candidate']['first_release']['time']
final=dict(overall='D — BLOCKED / NOT_EXERCISED',qualification='ACTUAL EXECUTED ONCE; NOT BLOCKED_PRECHECK. Required uninterrupted initial comparison segment was NOT_EXERCISED.',
    actual_runs=1,functional='PASS',control_comparison='NOT_EVALUATED — frozen continuous-CRUISE window NOT_COMPARABLE',
    formal_control_checks=fixed['checks'],frozen_criteria_sha256=hashlib.sha256((HERE/'evaluation-criteria.json').read_bytes()).hexdigest(),
    reason='First positive throttle at frame35236; first signal safety interruption at35245. Additional initial interruptions at35257..35262 and35275..35280. Start was not shifted after observing outcomes.',
    supporting_observations=dict(gt_whole_peak_kmh=functional['maximum_gt_kmh'],sensor_whole_peak_kmh=functional['maximum_sensor_kmh'],
        whole_peak_exceeds_21=True,diagnostic_gt_reach_s=diagnostic['Candidate']['first_gt_reach']['relative_s'],diagnostic_mae_kmh=diagnostic['Candidate']['mae_kmh'],diagnostic_rmse_kmh=diagnostic['Candidate']['rmse_kmh']),
    adoption='NOT_APPROVED; baseline remains default',existing_baseline_actual='PRESERVED PASS',overshoot='OPEN',curve_lead='RESEARCH/PAUSED',
    first_release_after_initial_interruptions=True,root_cause_of_unknown_rgb='NOT_CONFIRMED',
    next_one_action='Offline diagnosis of early A-signal UNKNOWN/GREEN2 safety interruptions using these saved inputs; no tuning/retry without approval',
    new_actual_raw_status_preserved=functional['raw_status'],server_exit=functional['server_exit'],runner_exit=functional['runner_exit'],ports_free=functional['ports_free'])
save('final-assessment.json',final)
raw=ROOT/'results/m3'/criteria['run_id'];save('raw-evidence-manifest.json',{p.relative_to(raw).as_posix():sha for p in raw.rglob('*') if p.is_file() for sha in [hashlib.sha256(p.read_bytes()).hexdigest()]})
print(json.dumps(final,indent=2,ensure_ascii=False));print('whole ZOH',{k:v['whole_gt_above20_zoh_s'] for k,v in observations.items()})
