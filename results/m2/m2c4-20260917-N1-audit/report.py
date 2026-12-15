"""Write C4 report from completed evidence. No live CARLA or source edits."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];audit=Path(__file__).parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,v):
    p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    assert read(p)==v
run_id='m2c4-20260917-N1-normal-01';folder=ROOT/'results/m2'/run_id
a=read(audit/(run_id+'-assessment.json'));review=read(audit/'preservation-review.json')
assert review['requested_n1_criteria']=='PASS' and a['failed_checks']==['originals_preserved']
top=read(folder/'result.json');run=read(folder/'run/result.json')
assert top['status']=='FIRST_RUN_PASS' and not top['errors'] and top['drive_attempts']==1
assert (audit/'exit-code.txt').read_text(encoding='utf-8-sig').strip()=='0'
metrics=a['localization'];d=a['driving'];t=a['termination'];e=a['evidence'];s=metrics['speed']['2D']['all'];h=metrics['heading_abs_rad'];p=metrics['horizontal_position']
record=dict(label='N1 first',run_id=run_id,status='PASS',initialization_s=a['initialization_from_arming_s'],initialization_from_first_measurement_s=metrics['initialization_s'],
    ready_ratio=metrics['ready_ratio'],invalid_count=metrics['invalid_count'],position_rmse_m=p['rmse'],position_p95_m=p['p95'],position_max_m=p['max'],
    speed_mae_mps=s['mae'],speed_bias_mps=s['bias'],speed_p95_mps=s['p95'],speed_max_mps=s['max_abs'],heading_mean_rad=h['mean'],heading_p95_rad=h['p95'],heading_max_rad=h['max'],
    cruise_speed_mae_mps=d['cruise_speed_mae_mps'],lateral_rmse_m=d['cross_track_rmse_m'],lateral_max_m=d['cross_track_max_m'],endpoint_distance_m=d['endpoint_distance_m'],
    final_speed_mps=d['final_speed_mps'],final_progress_m=t['progress_m'],final_segment=t['segment'],termination_cycle=t['cycle'],termination_frame=t['frame'],
    sensor_stop_duration_s=a['sensor_stop']['duration_s'],gt_stop_duration_s=a['gt_stop']['duration_s'],png_count=e['image_count'],evidence_bytes=e['image_bytes'],collision_count=0,
    gt_fallback_count=0,initializing=a['control']['initializing'],ready=a['control']['ready'],state_age_max_s=metrics['state_age_s']['max'],frame_difference_max=metrics['state_frame_difference_max'],
    evidence_pass=True,cleanup=True,restoration=True,residual_actors=0)
n0=read(ROOT/'docs/M2_C2_N0_SUMMARY_2026-09-17.json')['records']
controls=read(audit/'control-comparison.json')['records'];ref=controls[0];cur=controls[-1]
state='M2-C4 first N1 synthetic-noise sensor closed-loop run PASS; repeated N1 validation NOT_RUN'
summary=dict(status=state,checkpoint='da880c50f16e505525bfd933601603792c739afa',run=record,n0_reference=n0,
    noise_spec=top['noise_spec'],canonical=read(audit/'canonical.json'),entry=top['entry'],postrun_gate=top['localization_gate'],
    sensor_stop=a['sensor_stop'],gt_stop=a['gt_stop'],control_comparison=controls,stop_resets=read(audit/'stop-reset-observations.json'),
    original_auxiliary_audit_status=a['status'],audit_scope_review=review,
    raw_manifest_sha256=hashlib.sha256((audit/'raw-manifest.json').read_bytes()).hexdigest(),
    tests=dict(new=7,windows=333,wsl=333,all_pass=True),actual_runs=1,retries=0,commit_push=False,notion=False)
save(audit/'final-assessment.json',summary);save(ROOT/'docs/M2_C4_N1_SUMMARY_2026-09-17.json',summary)
def table(headers,rows):return '\n'.join(['| '+' | '.join(headers)+' |','|'+'---|'*len(headers)]+['| '+' | '.join(map(str,r))+' |' for r in rows])
def f(v):return f'{v:.9g}' if isinstance(v,float) else str(v)
compare=table(['run','position RMSE m','speed推定 MAE m/s','순항 MAE m/s','횡 RMSE m','종점 m','종료cycle','sensor/GT 정지 s'],[
    [r['label'],f(r['position_rmse_m']),f(r['speed_mae_mps']),f(r['cruise_speed_mae_mps']),f(r['lateral_rmse_m']),f(r['endpoint_distance_m']),r['termination_cycle'],f"{r['sensor_stop_duration_s']:.9f}/{r['gt_stop_duration_s']:.9f}"] for r in n0+[record]])
loc=table(['지표','N1 실측'],[[name,f(record[k])] for name,k in [
    ('horizontal position RMSE / m','position_rmse_m'),('position P95 / m','position_p95_m'),('position max / m','position_max_m'),
    ('speed MAE / m/s','speed_mae_mps'),('speed bias / m/s','speed_bias_mps'),('speed P95 / m/s','speed_p95_mps'),('speed max / m/s','speed_max_mps'),
    ('heading mean / rad','heading_mean_rad'),('heading P95 / rad','heading_p95_rad'),('heading max / rad','heading_max_rad'),
    ('arming→READY / s','initialization_s'),('첫 측정→READY / s','initialization_from_first_measurement_s'),('READY ratio','ready_ratio'),('INVALID','invalid_count'),('state age max / s','state_age_max_s'),('frame difference max','frame_difference_max')]])
command_table=table(['순항 명령(0~1)','N0 R1/R2/R3 각각','N1 1회'],[
    [name,f(ref[key][part][field]),f(cur[key][part][field])] for name,key,part,field in [
        ('throttle 표준편차','throttle','values','stddev_population'),('throttle 주기별 절대변화 평균','throttle','absolute_cycle_change','mean'),('throttle 주기별 변화 max','throttle','absolute_cycle_change','max'),
        ('brake 표준편차','brake','values','stddev_population'),('brake 주기별 절대변화 평균','brake','absolute_cycle_change','mean'),('brake 최대값','brake','values','max')]])
stop_table=table(['종점 근정지 추정속도 m/s','N0 각각','N1'],[[k,f(ref['endpoint_near_stationary_sensor_speed'][k]),f(cur['endpoint_near_stationary_sensor_speed'][k])] for k in ('count','mean','p95','max','stddev_population')])
report=f'''# M2-C4 N1 synthetic-noise 최초 정상 센서 폐루프 — 2026-09-17

**{state}**

사용자 요청의 실제 N1 기준은 PASS다. Runtime FIRST_RUN_PASS / exit0. 보조 과거 보호목록 검사에는 승인된 live source 변경1건으로 FAIL이 남았고,이를 수정·삭제·재실행하지 않고 아래 독립 읽기 검토로 범위를 구분했다. M2전체 완료나 N1 반복성/통계적 강건성을 주장하지 않는다.

## 1. 기준점·canonical source

- 시작main/local/remote=`da880c50f16e505525bfd933601603792c739afa`,staged0. 기존 unrelated modified1/untracked49 보존. Windows/WSL326 PASS 당시 소스/테스트/설정 hash와 일치 확인 후 변경했다.
- profile 정의: `src/autonomy/shadow_profiles.py`, `docs/M2_B2_ROBUSTNESS_2026-09-17.md`.
- 실제 B2 canonical actor 자료: `results/m2/m2b2-20260917-holdout-N1-minus05-01/sensors/sensor-settings.json`.
- 실제 holdout 평가: `results/m2/m2b2-holdout-N1-analysis/metrics.json`. noise_spec과 당시 actor attributes,현재 profile 함수의 seed1042 출력이 정확히 일치했다.
- 고정 `config/m2_entry_gates_v1.json` SHA256=`fffc8a598ccaa418ceac958fd524beb4ad36646218dfa6ddfc21bc5c3b5ee044` 불변. canonical N1 holdout의 position/speed/heading/timing/availability/contract/cleanup 모두PASS,현재 같은 함수 재계산도 동일. N2는 허용하지 않는다.

## 2. 실제 noise attributes·seed·조건

| CARLA raw attribute | 값 | 단위 |
|---|---:|---|
| noise_lat_stddev / noise_lon_stddev | 각각2e-8 | degree |
| noise_alt_stddev | 0.02 | m |
| noise_lat_bias / noise_lon_bias / noise_alt_bias | 각각0 | degree/degree/m |
| noise_accel_stddev_x/y/z | 각각0.01 | m/s² |
| noise_gyro_stddev_x/y/z | 각각0.001 | rad/s |
| noise_gyro_bias_x/y/z | 각각0 | rad/s |
| noise_seed | 2042 | 정수 |
| sensor_tick | 0.0 | simulation seconds,every-frame |

두 actor의 실제 attributes와 요청값이 일치함을 사후 검사했다. 전체raw/단위는 실행의 `sensors/sensor-settings.json` 및 최상위 `noise_spec`에 보존했다. B2 holdout seed1042는 평가 근거의 seed이고,이번 actual seed2042는 C2/C3와 동일하다. 실험 변수는N0→N1이며 seed를 바꾸지 않았다.

N1은 **프로젝트 synthetic robustness condition**이며 현실 GNSS/IMU 정확도가 아니다. Town02 원점 근처 각 수평축 GNSS std의 근사는0.002225499m다. B2에서 확인한 CARLA0.9.16 ComputeCompass 한계를 유지한다: accel/gyro noise는 compass heading에 직접 적용되지 않으므로 이번 성공은 IMU heading noise 강건성 검증이 아니다. compass 잡음을 추가하지 않았다.

## 3. 최소 연결 변경과 회귀

| 파일 | 이번 변경 |
|---|---|
| scripts/run_m2_closed_loop.py | --profile N0/N1,matching holdout 선택,adapter 전달,noise metadata;N1 offset0만 허용 |
| src/autonomy/adapters/m2_control_adapter.py | 기존 B2 attributes/specification에 선택profile 전달;seed2042 유지 |
| src/autonomy/m2_entry.py | 동일 고정Gate와 matching evidence로 N1도 진입 허용,N2 제외 |
| src/autonomy/m2_readiness.py | arming의 Entry profile 허용목록만N0/N1;상태 전이·제어계산 불변 |
| src/autonomy/m2_closed_loop.py | localization metrics의 profile 표기만전달;주행·평가·종료함수불변 |
| tests/test_m2_n1_profile.py | 신규7개:canonical/전달/actor설정/기록/matching Gate/N2차단/READY→ABORT/CLI |
| tests/test_m2_offset_entry.py | 기본profile=N0 CLI인자 기대값 반영 |

Controller,Route,Localization,2Dspeed,gain,noise정의,frozenGate,ReadinessGate,stop/projection/evidence/recovery 계산 불변. AST(코드 구조) 대조로 drive/sensor_progress/evaluate_m2/update_gt_stop/check_capture_budget/ReadinessGate/persist_top_result가 기준점과 동일함도 확인했다.

신규7/7 PASS. Windows3.12.14 전체333/333 PASS(5.131s,exit0). Ubuntu22.04.5/Python3.10.12 수집333/실행333/PASS333(28.225s,exit0). 실제 실행 전에 diff/check·테스트를 완료하고 실행 코드 hash를 동결했다. 실행 중·실행 후 production 수정0.

## 4. 실제 실행·제어 근거

run ID: `{run_id}`. 기존 PID16000/Town02 서버 재사용,새 서버/재시작/지도reload0. 준비 snapshot은CARLA0.9.16/actor0/async/rendered/fixed_delta=null. 디스크C약69.4GB/D142.5GB. 조건은90m거의직선,20km/h,offset0,GNSS+IMU,N1seed2042,sync20Hz,every-frame,2Dspeed,capturetrue다. 주변 차량/관련신호 없음.

실제 WSL Python3.10 명령:

```text
scripts/run_m2_closed_loop.py --host 172.29.80.1 --output results/m2/{run_id} --offset 0 --profile N1
```

GNSS/IMU→Localization→DERIVED EgoState→기존Route/Controller→Vehicle. INITIALIZING1회 제동,READY434/435,이후INVALID0. 모든READY control input과sensor EgoState/frame/source 일치,GTfallback0,supervisor개입0. GT는 명령 적용 이후 독립 평가·로그/ABORT감독에만 사용했다. actual1회,재시도0,추가시험0.

## 5. Localization·시간

{loc}

기존 고정Entry Gate의 actual 재평가도 모두PASS. duplicate/out-of-order/missing/callback error0,pending/unconsumed0. 이 Gate 통과는 M2최종 완료가 아니다.

## 6. Driving·정지·N0와 비교

{compare}

N1 max lateral={record['lateral_max_m']:.9f}m,final speed={record['final_speed_mps']:.12f}m/s,progress={record['final_progress_m']:.9f}m,segment44,collision0. 모든 기존 driving check PASS. Sensor elapsed stop={a['sensor_stop']['duration_s']:.12f}s/21샘플,독립GT={a['gt_stop']['duration_s']:.12f}s/28샘플. 첫 유효sensor1초 충족frame에서 정상 종료했다.

센서 timer는step400에서speed0.260327m/s(직전8샘플),step413에서0.253393m/s(직전6샘플)로 threshold0.2를 넘으며reset됐다. 이후다시연속1초를채웠다. GT의정지시간이더긴것은timer가독립이며sensor 차분속도의잡음이남기때문이라는관측과일치한다. 종료를sample수로강제하거나기준을낮추지않았다.

## 7. 명령 변동과 정지 부근 속도

{command_table}

같은 평가의순항mask(elapsed≥5,목표20/3.6)를GTsample에서정하고같은frame의명령을비교했다. 각run219개명령이며통계는모집단표준편차와연속주기절대차다. throttle-brake 부호반전은N0각0회,N1은6회였다. N1에서명령변동증가가관찰되지만,새진동FAIL기준을사후만들거나통계적유의성을주장하지않는다. 기존속도/완주Gate는PASS다.

{stop_table}

위표는GTspeed≤0.001m/s이고sensor progress>85m인종점근정지부분집합이다. **분석용 분류이며새합격기준이아니다.** N1 정지부근 추정속도가0주변에고정되지않는현상을보존한다. 기존Gate에사용하는GTspeed≤0.2구간의sensor speed P95는{metrics['speed']['2D']['phases']['endpoint_stop']['estimate']['p95']:.9f}m/s로고정한0.25이내다. 필터/Kalman/튜닝은추가하지않았다.

## 8. Evidence·lifecycle

PNG227/inventory227,총107,705,888bytes(200MiB이내),정상파일/목록일치,종료이후frame0. finalizer기존queue drain호출은유지되며추가저장bytes0. top-levelresult와run/localization/settings/collectorJSON저장·parse성공.

cleanup/설정/날씨/시점복원PASS,소유actor160~164모두삭제,잔존vehicle/walker/sensor0. Town02,synchronous=false,fixed_delta=null,no_rendering=false유지. 임의서버종료/추가API시험은하지않았다.

## 9. 보조 audit FAIL과 원본 보존 검토

사후 `assess_n1.py` 결과의 `originals_preserved`만FAIL이었다. **이FAIL JSON/로그는그대로보존했고검사코드를고치거나재실행하지않았다.** 원인: C3에서상속한과거보호목록이raw증거와live `src/autonomy/m2_readiness.py`를함께포함했다. 이파일의유일한차이는이번승인범위인N0/N1profile허용목록과메시지2줄이며,333회귀및주행전에반영된것이다.

별도읽기검토 `preservation-review.json`:HEAD대비두줄변경exact일치,실행전동결hash대비실행후코드변경0,나머지보호항목1887개동일,기존raw증거변경0. 미승인변경/원본손상은발견되지않았다. 요청된N1센서·주행·정지·evidence·lifecycle판정은모두PASS이므로최종run판정PASS와보조역사보호검사FAIL을구분한다. 어느주행기준도완화하지않았다.

이번새원본239파일manifest와SHA256을별도audit에보존했다. 과거최초C1FAIL/retry01FAIL/C2/C3PASS를소급변경하지않는다. N0/N1노이즈가달라졌으므로정상실행들의수치가같아야한다는주장도하지않는다.

## 10. 결과 위치·다음 위험·Git

- 실제원본: `results/m2/{run_id}/`의result/run/sensors/frames.
- 보조audit원본FAIL: `results/m2/m2c4-20260917-N1-audit/{run_id}-assessment.json`.
- 별도범위검토: 같은audit의preservation-review.json,final-assessment.json,raw-manifest.json.
- 명령/정지분석: control-comparison.json,n1-control-timeline.csv,stop-reset-observations.json.
- 경량요약: `docs/M2_C4_N1_SUMMARY_2026-09-17.json`.

N1은seed2042/offset0 **1회 viability test**다. 반복성,seed/조건변화,heading noise,실제fault/Ctrl+C,N1편차,곡선은미검증. 잡음차분속도와명령변동,정지timer reset은반복전검토할위험이다. 이번PASS를근거로필터나새성능기준을자동채택하지않는다.

main HEAD=da880c5 유지,commit/push/Notion0. 이번profile연결·테스트·결과/문서는미commit이며unrelated파일보존,staged0. **다음행동1개: N1첫실행결과와명령변동·정지흔들림을검토하고반복검증범위를결정한다.** 자동추가주행없음.
'''
report=report.replace('speed推定','speed 추정')
(ROOT/'docs/M2_C4_N1_FIRST_RUN_2026-09-17.md').write_text(report,encoding='utf-8')
intro=f'''# 최신 상태 — M2-C4 N1 최초 센서 폐루프 (2026-09-17)

**{state}**

- N1 canonical B2 설정·holdout Gate 재확인,seed2042는C2와동일. profile전달/허용목록/표기만최소연결,Windows/WSL333/333 PASS.
- actual1회/exit0,INITIALIZING1/READY434/invalid0/GTfallback0. 순항MAE0.396179m/s,횡RMSE0.001206m,종점0.249077m,충돌0.
- Sensor정지1.000000015s/GT1.350000020s,PNG227/107705888bytes,저장·cleanup·복원PASS,잔존actor0.
- 보조역사해시검사는승인된m2_readiness profile변경1건으로FAIL. 원본검사를보존하고읽기대조로raw증거불변/실행후코드불변을확인. [상세](docs/M2_C4_N1_FIRST_RUN_2026-09-17.md).
- N1한번의가능성확인뿐이며반복/heading잡음/실제fault/Ctrl+C/곡선미검증. M2전체완료아님. commit/push/Notion0.

---
아래는당시상태기록을그대로보존한다.

'''
path=ROOT/'STATUS.md';path.write_text(intro+path.read_text(encoding='utf-8'),encoding='utf-8')
next_text='''# 다음 시작 행동 — N1 첫 실행 결과 검토 (2026-09-17)

**N1 첫 실행 결과와 명령 변동·정지 추정 속도 흔들림을 검토하고 반복검증 범위를 결정한다. 자동 추가 주행은 하지 않는다.**

docs/M2_C4_N1_FIRST_RUN_2026-09-17.md를 먼저 읽는다. 요청된 N1 주행 기준 PASS,별도 보조audit FAIL은 승인된 profile 코드 변경을 과거 원본보호로 비교한 범위 문제로 확인했다. 원본audit과독립검토를함께보존한다. N1반복·편차·N2·fault·Ctrl+C는미실행,새변경/결과는미commit·미push다.

---
아래는당시다음행동을그대로보존한다.

'''
path=ROOT/'NEXT_ACTIONS.md';path.write_text(next_text+path.read_text(encoding='utf-8'),encoding='utf-8')
with (ROOT/'docs/DEVELOPMENT_LOG.md').open('a',encoding='utf-8') as stream:
    stream.write('\n\n## 2026-09-17 — C4 N1 최초 센서 폐루프1회\n\n'+intro.split('---')[0]+'\nN0대비noise만변경했다. 기존고정Gate/Controller/Localization/정지/복원알고리즘불변. 보조audit FAIL을수정하거나재실행하지않고별도근거로승인된코드변경과raw보존을구분했다. 다음은결과검토이며반복/N1편차/N2/fault/Ctrl+C는실행하지않았다.\n')
print(json.dumps(record,indent=2));print('Report and summary saved; historical audit FAIL retained')
