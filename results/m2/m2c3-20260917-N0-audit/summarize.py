"""Offline C3 report from immutable run evidence; no simulator calls."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[3]
audit=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    assert read(p)==v
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT,text=True,encoding='utf-8').strip()

ids=['m2c3-20260917-N0-offset-plus05','m2c3-20260917-N0-offset-minus05']
assess=[read(audit/(i+'-assessment.json')) for i in ids]
assert all(a['status']=='RETRY_PASS' and not a['failed_checks'] for a in assess)
assert all((audit/(s+'-exit-code.txt')).read_text(encoding='utf-8-sig').strip()=='0' for s in ('plus','minus'))
records=[];manifests={}
for label,a in zip(('+0.5m','-0.5m'),assess):
    m,d,t,e=a['localization'],a['driving'],a['termination'],a['evidence']
    sp=m['speed']['2D']['all'];h=m['heading_abs_rad'];p=m['horizontal_position']
    record=dict(label=label,run_id=a['run_id'],status='PASS',
        initialization_s=a['initialization_from_arming_s'],initialization_from_first_measurement_s=m['initialization_s'],
        ready_ratio=m['ready_ratio'],invalid_count=m['invalid_count'],
        position_rmse_m=p['rmse'],position_p95_m=p['p95'],position_max_m=p['max'],
        speed_mae_mps=sp['mae'],speed_bias_mps=sp['bias'],speed_p95_mps=sp['p95'],speed_max_mps=sp['max_abs'],
        heading_mean_rad=h['mean'],heading_p95_rad=h['p95'],heading_max_rad=h['max'],
        cruise_speed_mae_mps=d['cruise_speed_mae_mps'],lateral_rmse_m=d['cross_track_rmse_m'],
        lateral_max_m=d['cross_track_max_m'],endpoint_distance_m=d['endpoint_distance_m'],final_speed_mps=d['final_speed_mps'],
        final_progress_m=t['progress_m'],final_segment=t['segment'],termination_cycle=t['cycle'],termination_frame=t['frame'],
        sensor_stop_duration_s=a['sensor_stop']['duration_s'],gt_stop_duration_s=a['gt_stop']['duration_s'],
        stop_samples=a['sensor_stop']['samples'],png_count=e['image_count'],evidence_bytes=e['image_bytes'],
        collision_count=0,gt_fallback_count=a['control']['gt_fallback_count'],
        initializing=a['control']['initializing'],ready=a['control']['ready'],state_age_max_s=m['state_age_s']['max'],
        state_frame_difference_max=m['state_frame_difference_max'],raw_counts=m['raw_counts'],
        evidence_pass=a['checks']['evidence'],json_pass=bool(a['parsed_json_files']),
        cleanup=a['checks']['cleanup'],restoration=a['checks']['restoration'],residual_actors=0,
        condition=a['condition'],offset_recovery=a['offset_recovery'])
    records.append(record)
    folder=ROOT/'results/m2'/a['run_id']
    manifests[a['run_id']]={str(p.relative_to(ROOT)).replace('\\','/'):dict(bytes=p.stat().st_size,sha256=sha(p))
        for p in sorted(folder.rglob('*')) if p.is_file()}
save(audit/'raw-manifest.json',manifests)
baseline=read(audit/'before.json');execution=read(audit/'execution-baseline.json')
changed_old=[p for p,h in baseline['protected'].items() if not Path(p).is_file() or sha(Path(p))!=h]
changed_code=[p for p,h in execution['all_code'].items() if sha(Path(p))!=h]
assert not changed_old and not changed_code
assert git('diff','--cached','--name-only')==''
assert git('rev-parse','HEAD')=='1940813fe8c421dd1c092bf94d2ac59c6dfce073'
baseline_records=read(ROOT/'results/m2/m2c2-20260917-N0-audit/comparison.json')['records']
summary=dict(status='M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS',checkpoint=git('rev-parse','HEAD'),
    c2_checkpoint=read(audit/'checkpoint.json'),actual_runs=2,retries=0,scope='N0 only; M2 overall NOT_COMPLETE',
    runtime_change='Spawn offset argument plumbing only; Controller/Route/Localization/config/evaluation unchanged',
    offline_tests=dict(related=38,windows=326,wsl=326,band_analysis=6,all_pass=True),
    records=records,c2_reference=baseline_records,
    between_runs=read(audit/'between-runs.json'),protected_file_count=len(baseline['protected']),
    changed_originals=changed_old,changed_runtime=changed_code,
    raw_manifest=dict(path=str((audit/'raw-manifest.json').relative_to(ROOT)).replace('\\','/'),sha256=sha(audit/'raw-manifest.json'),
        file_counts={k:len(v) for k,v in manifests.items()}),
    assessment_sha256={a['run_id']:sha(audit/(a['run_id']+'-assessment.json')) for a in assess},
    c3_commit_push=False,notion_modified=False)
save(audit/'comparison.json',summary)
save(ROOT/'docs/M2_C3_N0_SUMMARY_2026-09-17.json',summary)

def table(columns,rows):return '\n'.join(['| '+' | '.join(columns)+' |','|'+'---|'*len(columns)]+['| '+' | '.join(str(v) for v in row)+' |' for row in rows])
def fmt(x):return f'{x:.9g}' if isinstance(x,float) else str(x)
def metrics_table(keys):return table(['항목','+0.5m','-0.5m'],[[name]+[fmt(r[key]) for r in records] for name,key in keys])
offset_table=table(['항목','+0.5m','-0.5m'],[[title]+[fmt(r['offset_recovery'][source][key]) for r in records] for title,source,key in [
    ('초기 실제 GT 횡오차 m','gt','initial_lateral_m'),('초기 sensor 횡오차 m','sensor','initial_lateral_m'),
    ('GT 최초 band 진입 s','gt','first_band_entry_s'),('sensor 최초 band 진입 s','sensor','first_band_entry_s'),
    ('GT 연속 band 유지 s','gt','first_band_hold_duration_s'),('sensor 연속 band 유지 s','sensor','first_band_hold_duration_s'),
    ('GT 최대 절대 횡오차 m','gt','maximum_absolute_lateral_m'),('GT 반대방향 overshoot m','gt','maximum_opposite_direction_m'),
    ('Sensor 반대방향 overshoot m','sensor','maximum_opposite_direction_m'),('진입 후 완주까지 유지','gt','band_held_to_finish')]])
compare=table(['run','순항 MAE m/s','횡 RMSE m','종점 m','종료 cycle','초기화 s','sensor/GT 정지 s'],[
    [r['label'],fmt(r['cruise_speed_mae_mps']),fmt(r['lateral_rmse_m']),fmt(r['endpoint_distance_m']),r['termination_cycle'],fmt(r['initialization_s']),f"{r['sensor_stop_duration_s']:.9f}/{r['gt_stop_duration_s']:.9f}"] for r in baseline_records+records])
report=f'''# M2-C3 N0 초기 횡편차 복구 검증 — 2026-09-17

**{summary['status']}**

## 1. C2 checkpoint와 실행 코드 범위

C2 결과 문서5개만 `1940813fe8c421dd1c092bf94d2ac59c6dfce073` / `Record M2-C2 repeated N0 validation`으로 commit하고 normal fast-forward push했다. local/remote main 일치 확인. STATUS/NEXT_ACTIONS/DEVELOPMENT_LOG/C2 보고서/C2 경량 summary만 포함했다. 이 commit의 실행 코드는 이전 `77c3523`과 동일하며 대용량 원본·unrelated 파일은 제외했다.

실행 전 발견: 기존 M2 진입점이 offset0을 고정해 기존 adapter의 spawn offset 기능을 호출하지 못했다. `scripts/run_m2_closed_loop.py`에 제한된 --offset 선택/기록/전달, `src/autonomy/m2_closed_loop.py`에 prepare 인자 전달만 추가했다. tests/test_m2_recovery.py 대역 인자와 신규 tests/test_m2_offset_entry.py 4개를 보완했다. Controller/Route/Localization/평가/센서 설정/정지·projection 로직 변경은 없다. 두 C3 run은 이 동일 고정 코드로 수행했다. **C2와 전체 실행 파일 hash가 같다고 주장하지 않는다.** C3 연결 변경과 결과는 미commit/미push다.

관련38/38,Windows Python3.12.14 전체326/326,WSL Ubuntu22.04.5/Python3.10.12 전체326/326 PASS/exit0 후 실제 실행했다. 별도 offline band 분석6/6도 PASS했다. 테스트 로그와 동결 코드 해시는 audit 폴더에 있다.

## 2. 조건·실행

Town02/CARLA0.9.16,기존90.008581m 거의 직선 Route,20km/h,GNSS+IMU,N0(no-noise,seed2042),sync20Hz/dt.05,every-frame tick0,2D speed,elapsed stop≥1s,capture=true. 별도 교통 actor·관련 신호 없음. 기존 PID16000 서버를 재사용했고 지도 reload/서버 재시작은 없었다. 시작 시 C여유 약69.6GB/D142.6GB.

- `m2c3-20260917-N0-offset-plus05`: 1회 PASS/exit0
- `m2c3-20260917-N0-offset-minus05`: +0.5m 사후 평가 PASS 및 상태복원 확인 후 1회 PASS/exit0
- 총2회,재시도0. 이후 추가 CARLA 시험0. N1/N2/fault/Ctrl+C/곡선/Notion0.

실제 명령은 기존 WSL 진입점 `scripts/run_m2_closed_loop.py --host 172.29.80.1 --output results/m2/<위 run ID> --offset 0.5` 및 `--offset -0.5`다. Ubuntu-22.04/taeho,Python `/home/taeho/.venvs/carla-project/bin/python`,port2000. 전체 명령 기록은 audit console/이번 작업 기록과 연결된다.

Route 중심점은 그대로 두고 기존 adapter의 `(x - sin(yaw)*offset, y + cos(yaw)*offset)` 프로젝트 좌표 법선 이동을 사용했다. CARLA y 변환과 기준 yaw는 기존 구현 그대로다. Route 재생성/이동,estimator snap,GT 초기정답 주입은 없다.

## 3. Sensor 제어·독립 GT 평가

각 run의 현재 frame GNSS/IMU에서 DERIVED EgoState를 만들고 같은 입력을 Route/Controller에 전달하여 실제 apply_control했다. control-cycles의 input_origin=SENSOR/input_ego=localization.ego를 전 READY cycle 대조했고 fallback0,supervisor 개입0이다. GT는 제어 적용 뒤 별도 평가/로그 및 기존 ABORT 감독 경로에서만 읽는다. sensor hint와 GT hint/timer는 분리되어 있다.

초기 READY 전 INITIALIZING1회는 제동 유지/유효 EgoState 없음. 두 run은 각각 새 Python process/provider/hint0/timer0이며 센서ID도 다르다. 시작 code hash와 현재 hash가 일치하고 두 run 설정에서 offset 외 조건은 C2와 같다.

## 4. 편차 복구 결과

**프로젝트 내부 비교 기준이며 공식 수업 기준이 아니다.** GT 실제 횡오차가 5초 이내 ±0.25m band에 진입하고 연속 elapsed≥1초 유지한 뒤 완주해야 한다. 센서 추정 복구는 별도로 기록했다. 시간 원점은 run arming timestamp이고 첫 READY는 약0.1초다. 제어 시작 기준보다 보수적으로 초기화 시간까지 포함한다.

{offset_table}

두 방향 모두 최초 진입 이후 한 번도 band를 이탈하지 않고 종점까지 유지했다. overshoot는 원래 편차의 반대 부호로 넘어간 최대 오차이며 발산은 관찰되지 않았다. sensor/GT 값을 합치지 않았고 같은 frame으로 정렬한 별도 CSV를 보존했다. 20샘플=1초로 판정하지 않으며 timestamp 연속시간을 사용했다.

## 5. Localization·시간

{metrics_table([('position RMSE m','position_rmse_m'),('position P95 m','position_p95_m'),('position max m','position_max_m'),('speed MAE m/s','speed_mae_mps'),('speed bias m/s','speed_bias_mps'),('speed P95 m/s','speed_p95_mps'),('speed max m/s','speed_max_mps'),('heading mean rad','heading_mean_rad'),('heading P95 rad','heading_p95_rad'),('heading max rad','heading_max_rad'),('arming→READY s','initialization_s'),('첫 측정→READY s','initialization_from_first_measurement_s'),('READY ratio','ready_ratio'),('READY 이후 invalid','invalid_count'),('state age max s','state_age_max_s'),('frame 차이 max','state_frame_difference_max')])}

raw duplicate/out-of-order/missing/callback error 모두0. 고정 Entry Gate를 그대로 통과했으며 N0의 작은 위치/heading 오차는 현실 센서 정확도 근거가 아니다. heading noise robustness 한계도 유지한다.

## 6. Driving·정지·정상 C2와 비교

{compare}

{metrics_table([('max lateral m','lateral_max_m'),('final speed m/s','final_speed_mps'),('final progress m','final_progress_m'),('final segment','final_segment'),('정지 샘플 수(진단용)','stop_samples'),('collision','collision_count')])}

Sensor와 GT는 독립 timestamp timer로 각각≥1초를 충족했다. offset 실행은 처음부터 횡오차가 있으므로 RMSE 증가를 단독 실패로 해석하지 않는다. 핵심인 복구시간/이후 안정성 및 기존 속도≤0.50m/s MAE,횡RMSE≤0.50m,종점≤1m,속도≤0.2m/s 연속1초,충돌0 기준을 모두 통과했다. C2는 같은 N0 코드의 정상조건3/3,이번 C3는 방향별1회2/2이며 편차 반복3회나 현실조건 강건성을 검증한 것은 아니다.

## 7. Evidence·cleanup·복원

{metrics_table([('PNG / 동일 inventory 개수','png_count'),('PNG bytes','evidence_bytes'),('evidence PASS','evidence_pass'),('top-level JSON parse','json_pass'),('cleanup','cleanup'),('restoration','restoration'),('잔존 actor','residual_actors')])}

각 run 이미지/목록 일치,손상PNG없음,200MiB 이하,종료 이후 frame 이미지0. 기존 finalizer가 이미 수신한 큐를 drain하는 save_images 호출1회는 유지했지만 추가 저장 bytes0이었다. 따라서 전체 함수호출0으로 과장하지 않는다. top-level result/run result/localization metrics/collector/settings 등 중요 JSON parse를 모두 확인했다.

각 sensor.stop/destroy 성공,collector pending/unconsumed0,Python exit0,사후 vehicle/walker/sensor0. settings/weather/spectator 복원 PASS. +→− 중간 snapshot도 위치·각도차0/설정일치. 종료 후 Town02,synchronous=false,fixed_delta=null,no_rendering=false 유지. 센서 timer·hint의 이전 실행 상태 유입 증거 없음.

## 8. 증거 경로·보존

- 원본: `results/m2/<각 run ID>/result.json`, `run/result.json`, `run/control-cycles.jsonl`, `run/samples.jsonl`, `run/frames/`, `sensors/shadow.jsonl`, sensor raw/settings/collector.
- 사후 별도 평가: `results/m2/m2c3-20260917-N0-audit/<각 run ID>-assessment.json` 및 `-lateral-timeline.csv`.
- 비교/해시: 같은 audit의 comparison.json,raw-manifest.json,execution-baseline.json,before.json,between-runs.json 및 콘솔/exit/test 로그.
- 경량 Git 후보: 이 보고서와 `docs/M2_C3_N0_SUMMARY_2026-09-17.json`,현재 상태 문서 및 최소 offset 연결/테스트. PNG/raw는 로컬 보존.

과거 최초 C1 FAIL472개,retry01FAIL236개,C2 R1/R2/R3 원본을 포함한 보호대상 {len(baseline['protected'])}개 해시 대조 모두 일치. 이번 raw manifest는 {sum(len(v) for v in manifests.values())}개 파일을 별도 보존했다. 과거 FAIL을 PASS로 고치지 않았다. 재계산 수치 비교는 기존 abs_tol1e-15/rel_tol1e-14,frame/status/length/순서는 exact를 유지했다.

## 9. 다음 단계 전 위험·Git

N0 한 지도 거의 직선·작은 ±0.5m 각1회만 검증했다. N1 잡음에서 차분속도 bias/변동과 READY유지·ABORT 가능성,heading robustness,실제 fault/Ctrl+C,곡선은 미검증이다. N2는 단순 estimator stress 한계로 운영범위에서 제외한다. 주변 인지/신호/앞차/ROS2/OpenSCENARIO 미검증. M2 전체 완료가 아니다.

main HEAD=`1940813fe8c421dd1c092bf94d2ac59c6dfce073`,C2만 push완료. C3 연결2파일/관련테스트2파일/새 보고서·summary·상태문서는 미commit/미push,staged0. 기존 unrelated modified/untracked 유지. 최종 status/diff 목록은 audit/git-final.txt에 기록한다.

**다음 행동 1개:** C3 ±0.5m 2/2 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다. 승인 없는 추가 실제 주행은 하지 않는다.
'''
target=ROOT/'docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md'
assert not target.exists()
target.write_text(report,encoding='utf-8')
state=f'''# 최신 상태 — M2-C3 N0 ±0.5m 복구 2/2 PASS (2026-09-17)

**{summary['status']}**

- C2 경량5파일 checkpoint1940813 / normal FF push 완료. C2 checkpoint의 실행코드는77c3523과 동일.
- offset0 고정 진입점을 기존 spawn-offset 기능에 최소 연결한 뒤 관련38/Windows326/WSL326 PASS. Controller/Route/Localization/평가/센서설정 불변. 두 실제run 동일 코드,각1회PASS/exit0,재시도0.
- 실제 GT와 sensor 초기 ±0.5m를 별도 확인. 5초 이내 band 진입/연속1초 이상/완주까지 유지. sensor·GT 독립 정지≥1초,충돌0,저장·cleanup·복원PASS,잔존actor0.
- C3 변경/결과 미commit·미push. 최초FAIL/retry01/C2 원본해시 보존. N1/N2/fault/Ctrl+C/곡선/Notion0. M2 전체완료 아님.
- [상세 비교·수치](docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md). 다음1개: C3 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다.

---
아래는 당시 상태 기록을 그대로 보존한다.

'''
p=ROOT/'STATUS.md';p.write_text(state+p.read_text(encoding='utf-8'),encoding='utf-8')
next_text='''# 다음 시작 행동 — C3 편차 복구 결과 검토 (2026-09-17)

**C3 ±0.5m 2/2 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다. 승인 없는 추가 실제 주행은 하지 않는다.**

docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md를 확인한다. C2 checkpoint1940813 push완료,C3 최소 offset 연결·테스트·결과는 미commit. N0 좌우 각각1회PASS이며 M2전체 완료가 아니다. N1 잡음·heading robustness·실제 fault/Ctrl+C·곡선 위험이 남아 있다.

---
아래는 당시 다음 행동을 그대로 보존한다.

'''
p=ROOT/'NEXT_ACTIONS.md';p.write_text(next_text+p.read_text(encoding='utf-8'),encoding='utf-8')
p=ROOT/'docs/DEVELOPMENT_LOG.md'
with p.open('a',encoding='utf-8') as f:f.write('\n\n## 2026-09-17 — M2-C3 N0 초기 횡편차 복구\n\n'+state.split('---')[0]+'\n실제 GT 복구 시각: '+', '.join(f"{r['label']}={r['offset_recovery']['gt']['first_band_entry_s']:.9f}s" for r in records)+'; 내부 기준,공식 수업 기준 아님. Route를 옮기지 않고 spawn만 법선방향 이동했다. 새 실제 실행은 총2회이며 추가시험 없이 중지했다.\n')
print(json.dumps(dict(status=summary['status'],records=records,protected_files=len(baseline['protected'])),ensure_ascii=False,indent=2))
