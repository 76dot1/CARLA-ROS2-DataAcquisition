"""Local evidence assembly only. Does not rerun holdout evaluation or simulator."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path.cwd();sys.path.insert(0,str(ROOT/'src'))
from autonomy.route import Route
from autonomy.types import Point
from autonomy.shadow_robustness import check_gates
frozen=json.loads(Path('config/m2_entry_gates_v1.json').read_text())
freeze_hash=hashlib.sha256(Path('config/m2_entry_gates_v1.json').read_bytes()).hexdigest()
assert freeze_hash=='fffc8a598ccaa418ceac958fd524beb4ad36646218dfa6ddfc21bc5c3b5ee044'
route=Route([Point(p['x_m'],p['y_m'],p['z_m']) for p in json.loads(Path('config/m1_route.json').read_text())['route']])
records=[]
for dataset in ('cal','holdout'):
 for profile in ('N0','N1','N2'):
  for phase in (('stationary','shadow') if dataset=='cal' else ('shadow',)):
   if dataset=='cal':
    folder=Path('results/m2')/(('m2b-20260916-stationary-02' if phase=='stationary' else 'm2b-20260916-shadow-01') if profile=='N0' else f'm2b2-20260916-cal-{profile}-{phase}-01')
    analysis=Path(f'results/m2/m2b2-cal-{profile}-{phase}-analysis/metrics.json')
   else:
    folder=Path('results/m2')/dict(N0='m2b2-20260917-holdout-N0-plus05-01',N1='m2b2-20260917-holdout-N1-minus05-01',N2='m2b2-20260917-holdout-N2-zero-01')[profile]
    analysis=Path(f'results/m2/m2b2-holdout-{profile}-analysis/metrics.json')
   m=json.loads(analysis.read_text());result=json.loads((folder/'result.json').read_text());summary=json.loads((folder/'shadow-summary.json').read_text())
   gate=check_gates(m,frozen) if dataset=='cal' else m['entry_evaluation']
   if dataset=='holdout':
    assert result['gate_freeze_sha256']==m['gate_sha256']==freeze_hash
    assert result['started_at']>''
   rows=[json.loads(s) for s in (folder/'sensors/shadow.jsonl').read_text().splitlines()]
   first=next(r for r in rows if r['localization']['ego'])
   offsets={label:route.project(Point(**obj['position'])).lateral for label,obj in [('sensor',first['localization']['ego']),('gt',first['gt'])]}
   after=json.loads((folder/'after.json').read_text())
   trial=result.get('gt_trial',{})
   records.append(dict(dataset=dataset,profile=profile,phase=phase,folder=str(folder),metrics_file=str(analysis),metrics=m,
    entry_evaluation=gate,first_ready_lateral_m=offsets,first_ready_lateral_error_m=offsets['sensor']-offsets['gt'],
    speed_lag_diagnostic=summary['speed_comparison'],sensor_delivery=summary['sensor_delivery'],callback_first=summary['callback_first'],
    longitudinal_error=summary['longitudinal_position_error_m'],lateral_error=summary['lateral_position_error_m'],
    stationary_jitter=summary.get('stationary_position_displacement_m'),compass_change=summary.get('stationary_compass_change_rad'),
    result_status=result['status'],errors=result['errors'],cleanup=result['cleanup'],restoration=result['restoration'],
    after=dict(map=after['map'],settings=after['settings'],actors=after['actors']),
    gt_trial=dict(status=trial.get('status'),evaluation=trial.get('evaluation'),evidence=trial.get('evidence'),collisions=trial.get('collisions')),
    started_at=result.get('started_at',trial.get('started_at')),finished_at=result.get('finished_at',trial.get('finished_at'))))
offline=json.loads(Path('results/m2/m2b2-20260917-offline-detail-01/offline-checks.json').read_text())
evidence=dict(scope='M2-B2 robustness shadow and M2-C entry gate validation; no sensor closed-loop',checkpoint='0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab',gate_sha256=freeze_hash,frozen=frozen,records=records,offline=offline,
 conclusion='CONDITIONAL for N0/N1: 2D implementation/regression and explicit M2-C abort harness required; N2 NO-GO for current unfiltered estimator')
Path('docs/M2_B2_EVIDENCE_2026-09-17.json').write_text(json.dumps(evidence,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf-8')
lines=['# M2-B2 실측 표 — 2026-09-16~17', '', '세부 보고: [M2_B2_ROBUSTNESS_2026-09-17.md](M2_B2_ROBUSTNESS_2026-09-17.md). 아래 수치는 원본 로그의 분석 결과이며 sensor closed-loop 결과가 아니다.', '',
'| 집합/조건/구간 | 위치 RMSE/P95/max m | 속도 2D MAE/bias/P95/max m/s | 속도 3D MAE m/s | READY | Entry(2D) |', '|---|---|---|---:|---:|---|']
for r in records:
 m=r['metrics'];p=m['horizontal_position'];s=m['speed']['2D']['all'];v=m['speed']['3D']['all']
 lines.append(f"| {r['dataset']}/{r['profile']}/{r['phase']} | {p['rmse']:.6g}/{p['p95']:.6g}/{p['max']:.6g} | {s['mae']:.6f}/{s['bias']:.6f}/{s['p95']:.6f}/{s['max_abs']:.6f} | {v['mae']:.6f} | {m['ready_ratio']:.6%} | {'PASS' if r['entry_evaluation']['overall'] else 'FAIL'} |")
lines+=['','## 속도 구간별 비교','', '각 셀은 MAE / bias / absolute-error P95 / max, 단위 m/s. 동일 raw GNSS 쌍을 사용한다. INIT 첫 raw도 다음 READY 차분에 포함하므로 과거 M2-B 표보다 표본이 1개 많다. 기존 결과를 수정한 것이 아니다. 출발 elapsed<5s, 순항 목표20km/h, 종점정지 GT<=.2m/s, 나머지 감속. GT는 분석 구간 분리에만 사용한다.','', '| 실행/구간 | n | 2D | 3D | 2D/3D 추정속도 P95 |','|---|---:|---|---|---|']
for r in records:
 for phase,a in r['metrics']['speed']['2D']['phases'].items():
  b=r['metrics']['speed']['3D']['phases'][phase]
  fmt=lambda v:'/'.join(f"{v[k]:.6f}" for k in ('mae','bias','p95','max_abs'))
  lines.append(f"| {r['dataset']}/{r['profile']}/{r['phase']}/{phase} | {a['errors']['count']} | {fmt(a['errors'])} | {fmt(b['errors'])} | {a['estimate']['p95']:.6f}/{b['estimate']['p95']:.6f} |")
lines+=['','## 시간·heading·실행 증거','', '| 실행 | heading mean/P95/max rad | 초기화 s | age max s | tick→callback GNSS/IMU max s | GT 주행/이미지 |','|---|---|---:|---:|---|---|']
for r in records:
 m=r['metrics'];h=m['heading_abs_rad'];d=r['sensor_delivery'];t=r['gt_trial']
 lines.append(f"| {r['dataset']}/{r['profile']}/{r['phase']} | {h['mean']:.6g}/{h['p95']:.6g}/{h['max']:.6g} | {m['initialization_s']:.8f} | {m['state_age_s']['max']} | {d['gnss']['arrival_since_tick_request_s']['max']:.6f}/{d['imu']['arrival_since_tick_request_s']['max']:.6f} | {t['status'] or '정지수집'}/{(t['evidence'] or {}).get('image_count','해당없음')} |")
lines+=['','tick→callback은 시뮬레이션/RPC를 포함한 wall-clock 간격으로 네트워크 편도 지연과 다르다. 모든 age/frame 차이0, INITIALIZING 1회(.05s), READY 이후 invalid0. Heading noise 검증은 아님.','', '## Holdout 횡편차 보존','', '| 조건 | 첫 READY GT 횡편차 m | sensor 횡편차 m | 차이 m |','|---|---:|---:|---:|']
for r in records:
 if r['dataset']=='holdout':
  o=r['first_ready_lateral_m'];lines.append(f"| {r['profile']} | {o['gt']:.9f} | {o['sensor']:.9f} | {r['first_ready_lateral_error_m']:.9f} |")
lines+=['','## 원본 경로','']
for r in records:lines.append(f"- `{r['folder']}` → `{r['metrics_file']}`; {r['started_at']} ~ {r['finished_at']}; 결과 {r['result_status']}.")
Path('docs/M2_B2_MEASUREMENTS_2026-09-17.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps([dict(dataset=r['dataset'],profile=r['profile'],phase=r['phase'],gate=r['entry_evaluation'],speed2=r['metrics']['speed']['2D']['all'],speed3=r['metrics']['speed']['3D']['all'],offset=r['first_ready_lateral_m']) for r in records],indent=2))
