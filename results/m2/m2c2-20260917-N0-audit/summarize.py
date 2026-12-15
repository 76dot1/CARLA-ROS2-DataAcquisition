"""Offline C2 comparison. No CARLA or execution commands."""
import hashlib
import json
from pathlib import Path
import statistics

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).parent
def read(path):return json.loads(path.read_text(encoding='utf-8-sig'))

paths=[ROOT/'results/m2/m2c1-20260917-N0-retry02-audit/retry02-assessment.json',
       OUT/'m2c2-20260917-N0-R2-assessment.json',OUT/'m2c2-20260917-N0-R3-assessment.json']
reports=[read(p) for p in paths]
assert all(r['status']=='RETRY_PASS' and all(r['checks'].values()) for r in reports)
records=[]
for name,r in zip(('R1','R2','R3'),reports):
    l=r['localization'];d=r['driving'];s=l['speed']['2D']['all'];p=l['horizontal_position'];h=l['heading_abs_rad']
    raw=ROOT/'results/m2'/r['run_id'];settings=read(raw/'sensors/sensor-settings.json')
    records.append(dict(label=name,run_id=r['run_id'],status='PASS',
        initialization_s=r['initialization_from_arming_s'],initialization_from_first_measurement_s=l['initialization_s'],
        ready_ratio=l['ready_ratio'],invalid_count=l['invalid_count'],
        position_rmse_m=p['rmse'],position_p95_m=p['p95'],position_max_m=p['max'],
        speed_mae_mps=s['mae'],speed_bias_mps=s['bias'],speed_p95_mps=s['p95'],speed_max_mps=s['max_abs'],
        heading_mean_rad=h['mean'],heading_p95_rad=h['p95'],heading_max_rad=h['max'],
        cruise_speed_mae_mps=d['cruise_speed_mae_mps'],lateral_rmse_m=d['cross_track_rmse_m'],lateral_max_m=d['cross_track_max_m'],
        endpoint_distance_m=d['endpoint_distance_m'],final_speed_mps=d['final_speed_mps'],
        final_progress_m=r['termination']['progress_m'],final_segment=r['termination']['segment'],
        termination_cycle=r['termination']['cycle'],termination_frame=r['termination']['frame'],
        sensor_stop_duration_s=r['sensor_stop']['stop_hold_duration_s'],gt_stop_duration_s=r['gt_stop']['stop_hold_duration_s'],
        stop_samples=r['sensor_stop']['consecutive_stop_samples'],png_count=r['evidence']['image_count'],
        evidence_bytes=r['evidence']['image_bytes'],collision_count=len(r['cleanup']['collisions']),
        gt_fallback_count=r['control']['gt_fallback_count'],initializing=r['control']['initializing'],ready=r['control']['ready'],
        evidence_pass=r['checks']['evidence'],json_pass=bool(r['parsed_json_files']),
        cleanup=r['cleanup']['ok'],restoration=r['restoration']['ok'],residual_actors=sum(len(v) for v in r['after']['actors'].values()),
        sensor_ids=[s['sensor_id'] for s in settings['sensors']],
        actor_ids=sorted(int(k.split('_')[1]) for k in r['cleanup'] if k.startswith('destroy_'))))

keys=('cruise_speed_mae_mps','speed_mae_mps','lateral_rmse_m','endpoint_distance_m','initialization_s',
      'termination_cycle','position_rmse_m','heading_mean_rad','sensor_stop_duration_s','gt_stop_duration_s','evidence_bytes')
variation={}
for key in keys:
    values=[r[key] for r in records]
    variation[key]=dict(min=min(values),mean=statistics.mean(values),max=max(values),population_stddev=statistics.pstdev(values))
isolated=all(not set(records[i]['actor_ids']) & set(records[j]['actor_ids']) for i in range(3) for j in range(i+1,3))
assert isolated
manifest={}
for r in records:
    raw=ROOT/'results/m2'/r['run_id']
    manifest.update({str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in raw.rglob('*') if p.is_file()})
before=read(OUT/'before.json')
for p,h in {**before['protected'],**before['code'],**read(OUT/'R2-raw-manifest.json')}.items():
    assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h,p
report=dict(status='M2-C2 PASS',state='M2-C2 N0 sensor closed-loop repeated validation 3/3 PASS',
    scope='CARLA N0 fixed deterministic/no-noise condition only; no real-world robustness claim',
    checkpoint=before['head'],result_commit=False,additional_actual_runs=2,records=records,
    variation=variation,disjoint_owned_actor_ids=isolated,code_unchanged=True,prior_evidence_preserved=True,
    server_reused_pid=16000,not_run=['offset +/-0.5m','N1/N2','sensor fault','Ctrl+C','curves'])
(OUT/'three-run-manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
(OUT/'comparison.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
assert read(OUT/'comparison.json')==report
print(json.dumps(report,ensure_ascii=False,indent=2))
