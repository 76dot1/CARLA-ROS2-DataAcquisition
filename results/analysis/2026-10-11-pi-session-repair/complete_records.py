"""Post-run documentation only; never imports or starts CARLA."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'results/analysis/2026-10-11-pi-session-repair'
PAIR = ROOT / 'results/m3/m3pi-20261011-straight-pair-04-checks'
REPORT = ROOT / 'docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md'
DOCS = ['STATUS.md', 'NEXT_ACTIONS.md', 'CHATGPT_HANDOFF.md', 'docs/DEVELOPMENT_LOG.md', 'docs/DECISIONS.md']
data = json.loads((PAIR / 'final-assessment.json').read_text('utf-8'))
b, c = data['runs']['baseline'], data['runs']['candidate']
assert not REPORT.exists()
for name in DOCS:
    assert (ROOT / name).read_bytes() == (OUT / 'backup' / name).read_bytes(), name

def fmt(x):
    return f'{x:.6f}' if isinstance(x, float) else str(x)

def metrics_table(window):
    a, z = b['fixed_windows'][window], c['fixed_windows'][window]
    fields = [
        ('관측 시간 (s)', lambda m: m['duration_s']),
        ('GT 최고속도 (km/h)', lambda m: m['peak_kmh']['gt']),
        ('센서 최고속도 (km/h)', lambda m: m['peak_kmh']['sensor']),
        ('GT 최대 초과폭 (km/h)', lambda m: m['max_overshoot_kmh']['gt']),
        ('센서 최대 초과폭 (km/h)', lambda m: m['max_overshoot_kmh']['sensor']),
        ('GT >20 지속시간, ZOH (s)', lambda m: m['overspeed_zoh_s']['gt']),
        ('센서 >20 지속시간, ZOH (s)', lambda m: m['overspeed_zoh_s']['sensor']),
        ('GT/센서 최초 목표 도달 (각 s)', lambda m: m['reach_s']['gt']),
        ('전체 GT MAE (km/h)', lambda m: m['error_including_acceleration']['gt']['mae_kmh']),
        ('전체 GT RMSE (km/h)', lambda m: m['error_including_acceleration']['gt']['rmse_kmh']),
        ('전체 센서 MAE (km/h)', lambda m: m['error_including_acceleration']['sensor']['mae_kmh']),
        ('전체 센서 RMSE (km/h)', lambda m: m['error_including_acceleration']['sensor']['rmse_kmh']),
        ('의미 있는 가속·제동 전환 / 1초 최대', lambda m: f"{m['meaningful_switches']['count']} / {m['meaningful_switches']['max_in_half_open_1s']}"),
        ('양수 명령 전환 / 1초 최대', lambda m: f"{m['strict_switches']['count']} / {m['strict_switches']['max_in_half_open_1s']}"),
        ('센서 목표속도 경계 통과 수', lambda m: m['sensor_target_crossing_boundaries']),
        ('19.5km/h 미만 불필요 제동 구간 수', lambda m: len(m['unnecessary_brake'])),
        ('±0.5km/h 1초 정착', lambda m: m['settling_status']),
    ]
    return '\n'.join(['| 지표 | Baseline | Candidate 1 |', '|---|---:|---:|'] +
                     [f'| {label} | {fmt(get(a))} | {fmt(get(z))} |' for label, get in fields])

tracking = ['| 평가창 / 관측 | MAE Baseline → Candidate (km/h) | RMSE Baseline → Candidate (km/h) |', '|---|---:|---:|']
for win, label in [('spatial', '공간'), ('temporal', '15초')]:
    for key, sensor in [('gt', 'GT'), ('sensor', '센서')]:
        x, y = [v['fixed_windows'][win]['tracking_after_gt_reach'][key] for v in (b, c)]
        tracking.append(f"| {label} / {sensor} | {x['mae_kmh']:.6f} → {y['mae_kmh']:.6f} | {x['rmse_kmh']:.6f} → {y['rmse_kmh']:.6f} |")

late = ['| 관측 | 후기 MAE Baseline → Candidate (km/h) | 후기 RMSE Baseline → Candidate (km/h) |', '|---|---:|---:|']
for key, label in [('gt', 'GT'), ('sensor', '센서')]:
    x, y = [v['fixed_windows']['temporal']['fixed_late_error'][key] for v in (b, c)]
    late.append(f"| {label} | {x['mae_kmh']:.6f} → {y['mae_kmh']:.6f} | {x['rmse_kmh']:.6f} → {y['rmse_kmh']:.6f} |")

report = '''# M3 직선 PI — 실행 연결 복구 및 실제 비교 완료 (2026-10-11)

**유효한 직선 Baseline·Candidate 비교자료를 확보했다. 후보 1의 속도 초과는 줄었지만 목표 도달 이후 추종오차가 악화됐고 기존 성능 기준을 충족하지 못했다. 후보 성능 FAIL, 기본 Controller는 Baseline 유지다.**

첫 정상 throttle 이후 15초에서 GT 최고속도 22.165569→21.827316km/h, GT >20 지속시간 3.500000→1.450000초로 감소했다. 최초 도달은 모두 4.5초다. 목표 도달 이후 공간·시간 × 센서·GT × MAE·RMSE의 8개 비교는 모두 악화됐다. 의미 있는 가속↔제동 전환은 0→5회다. 센서 목표 경계 통과는 13→6회로 줄었으나 허용 2회 이하를 넘었다. 성능 저하를 이유로 추가 주행하지 않았다.

## 1. 결과를 나눈 판정

| 구분 | 판정 | 근거 |
|---|---|---|
| 실행 인프라 | 최종 pair PASS | 첫 창 신원 시각 비교 오류 1건 정상 복구 후 새 ID로 실행 |
| 측정자료 | VALID_COMPARISON | 두 평가창 완료, 간섭 없음, 동일 조건 비교 reasons=[] |
| Baseline 주행 기능 | FUNCTIONAL_PASS | 정상 종점·명령·차체·센서·정리 및 서버 종료 |
| Candidate 주행 기능 | FUNCTIONAL_PASS | 정상 종점·명령·차체·센서·정리 및 서버 종료 |
| Candidate 성능 | FAIL | 절대 기준 5개 실패, 추종 비교 8개 모두 실패 |
| 정리 / 서버 | SERVER_EXIT_PASS | 세 서버·supervisor 모두 exit 0, 강제종료 0 |
| 작업 종료 조건 | A | 유효한 한 쌍 확보 후 종료 |

평가기 원본 `comparison.json`의 `FAIL`과 각 raw `result.json`의 서버 종료 전 판정은 수정하지 않았다. 종료 후 수집한 별도 `lifecycle.json`, `completion-gate.json`, `final-assessment.json`으로 기능·서버 종료 판정을 연결한다. 평가 프로세스 exit 0은 계산 완료이며 후보 성능 PASS를 뜻하지 않는다. 한 쌍으로 성공률·통계적 강건성을 주장하지 않는다.

## 2. 이번 실제 시도 및 오류 복구

서버 **3/4회**, 실제 Runner **2/4회**(Baseline 1, Candidate 1), 준비 호출 3회, RPC 사전검사 3회, 확인된 인프라 재시도 1회, 성능 재시도 0회, WM_CLOSE 3회, 강제종료 0회. RPC 사전검사 횟수는 개별 RPC 함수 호출 횟수와 다르다.

| Run ID 끝부분 | 서버 PID | 준비 관측 나이 (s) | 실제 주행 | 종료 |
|---|---:|---:|---|---|
| baseline-04 | 11088 | 245.1378053 | 창 검사 차단, Runner 0 | 정상 종료 |
| baseline-05 | 8328 | 244.9303896 | 1회 / exit 0 | 정상 종료 |
| candidate-05 | 4208 | 244.9781760 | 1회 / exit 0 | 정상 종료 |

첫 baseline-04는 준비 및 RPC/지도 사전검사를 통과했으나 창 표시 직전 PID 생성시각 비교에서 막혔다. JSON 날짜를 문자열로 보존한 새 호출부와 이전 `[datetime]` 비교가 결합해 로컬 +09 시각과 UTC를 빼면서 -32400초의 거짓 불일치를 만들었다. PID·실행파일·부모·포트와 UTC 환산 차이 0을 별도로 확인했다. 소유한 유일한 UnrealWindow에 기존 창 API로 WM_CLOSE를 1회 보냈고 서버/supervisor exit 0과 프로세스·포트 해제를 확인했다. 소유권 불명확 상태로 강제종료한 것이 아니다.

서버가 닫힌 뒤에만 `DateTimeOffset.Parse(...).UtcDateTime` 비교로 최소 수정하고 UTC `Z`/`+09:00` 동치 검사를 추가했다. 이전 소스·오류·종료 근거를 남기고 새 baseline-05/candidate-05에 동일 수정본을 적용했다. 수정은 시간 직렬화 경계에 한정하며 허용오차 0.01초, 제어·측정 의미는 그대로다. 첫 시도에서 주행·성능 자료는 NOT_RUN이다. 예약 candidate-04도 미실행 상태로 보존했다.

관련 근거: [재시도 결정](../results/m3/m3pi-20261011-straight-pair-04-checks/retry-decision-01.json), [최초 오류 진단](../results/m3/m3pi-20261011-straight-baseline-04-checks/window-identity-diagnostic.json), [정상 복구 종료](../results/m3/m3pi-20261011-straight-baseline-04-checks/recovery-wm-close.json).

## 3. 수정 범위와 오프라인 검사

기존 308개 소스·설정·스크립트·테스트는 변경하지 않았다. 아래 4개를 추가했다. 과거 results 내 helper와 성공 설정은 그대로다.

| 추가 파일 | 주요 함수·책임 |
|---|---|
| `scripts/invoke_m3_pi_session.ps1` | `Read-PIContext`, `Assert-PISources`, `Get-PIPreparationArguments`, `Invoke-PIProcess`, `Start-PISupervisor` 및 단계별 Prepare/Supervise/Show/Run/Close: 새 ID·경로 전달, 실제 독립 pwsh -File 준비 호출, stdout/stderr·종료 코드 보존 |
| `scripts/m3_pi_session.py` | `preparation_gate`, `precheck`, `admit_run`, `claim_budget`, `run_once`, `completion_gate`: 이번 receipt/PID/경로 검증, 기존 RPC 검사·Runner·평가기 호출, Baseline 유효성·정리 통과 시 Candidate 허용 |
| `scripts/m3_pi_window.ps1` | 과거 창 helper의 PID·소유권·표시·WM_CLOSE 본문 재사용, ReceiptPath/OutputDirectory/Action 인자와 UTC 비교 |
| `tests/test_m3_pi_session.py` | 실제 PowerShell 상위 진입점·하위 프로세스 통합, 외부 OS·CARLA 효과만 대역으로 검사 |

최종 **18 PASS / FAIL 0 / ERROR 0 / SKIP 0 / exit 0**, 21.630초. 실행은 프로젝트 전용 `M3_SESSION_TEST_OUTPUT` 아래 격리 경로를 사용한 `D:/CARLA/client-check/Scripts/python.exe -m unittest discover -s tests -p test_m3_pi_session.py -v`이다. [최종 로그](../results/analysis/2026-10-11-pi-session-repair/test-05-utc.log)에 개별 검사명이 있다.

핵심 확인: 한글·공백 경로/cwd와 새 ID가 끝까지 전달됨, 독립 -File 호출, 과거 gate/PID/receipt/경로 거부, 준비 실패·Runner 실패·정리 실패 시 차단, 정상 모의 실행의 결과·종료 연결, Baseline 성능 초과를 Candidate 차단 사유로 삼지 않음, Baseline 유효성·정리 실패는 차단, 소스 동일성, 예산 상한, UTC 표현 동치.

첫 test-01 import ERROR 1은 새 모듈 괄호 누락이며 원본 소스와 로그를 보존했다. test-02 13 PASS 후 확대 검사 test-03은 16 PASS/1 FAIL: 콘솔 Tee-Object가 문자열도 함수 반환으로 흘려 실제 exit 7이 0으로 가려졌다. `Out-Host`로 출력과 반환값을 분리한 test-04는 17 PASS, 실제 창 오류 수정 후 test-05는 18 PASS다. 고유 최종 검사 수는 18이며 과거 124/553개를 이번 실행 수로 합산하지 않는다. 원래 오류를 제외하거나 기대값을 낮추지 않았다.

`offline-result.json`은 UTC 수정 전 17 PASS 이력이다. 최종 18 PASS와 구분한다. 결과 추출 중 시작 행에 endpoint cap이 없는 경우 발생한 KeyError는 보고서 추출에서만 수정했으며 raw·평가기·실제 주행에 영향이 없고 actual 재시도가 아니다.

## 4. 동일 실행조건과 실제 호출

Windows Python 3.12.14 64bit / CARLA client·server 0.9.16 / PowerShell 7.6.5. 명시 주소 `127.0.0.1:2000`, 연결 timeout 30초. 검증된 launcher, 준비 caller, observer, 기존 Runner와 평가기를 재사용했다. 기존 240/300초 준비 정책 유지, 준비 RPC 재조회 없음.

Town02 road12/lane-1/section0, OpenDRIVE s25→145, 약 120.005856m. 요청속도 20km/h, 고정 dt=0.05s/NO_CATCH_UP. 신호·선행차 없는 직선이며 교통 신호 기능 검증으로 확대하지 않는다. 최초 지도 Town10HD_Opt에서 기존 절차대로 Town02를 로드했다. 독립 초기화된 두 세션의 경로·물리·센서·환경·초기조건·평가기준과 실행 소스 312개가 일치했고, 설정의 의도적 차이는 `controller_integral_policy` 하나다. Candidate는 `release_positive_on_target`, 기본 Baseline은 유지한다.

실제 호출은 `pwsh -NoProfile -File scripts/invoke_m3_pi_session.ps1 -Action Run -SessionPath <baseline-05-session.json 또는 candidate-05-session.json>`의 보이는 콘솔에서 수행했다. 내부 기존 Runner 인자는 `scripts/run_m3_pi_straight.py --config <각 기존 설정> --output <새 결과경로> --actual-authorized --host 127.0.0.1 --port 2000 --connect-timeout 30`이다. 정확한 절대 argv·PID·시각은 각 `console-process-start.json`, `runner-receipt.json`, `preparation-invocation.json`에 보존했다. 사용자 현재 관찰 준비 답변을 1회 받았고 두 실행 모두 창 visible/foreground/not-minimized를 확인했다.

Baseline Runner UTC 13:14:19.820671→13:14:58.224643(38.407초), Candidate 13:21:21.728877→13:22:01.444036(39.703초). 둘 다 watchdog 미발동, Runner·콘솔·서버·supervisor exit 0. 제어·판단 입력은 기존 센서 기반이며 GT는 평가·별도 안전감독 범위를 유지한다. 모델 추론·설치·gain/정책 수식 변경·Notion·Git 변경 명령은 수행하지 않았다.

## 5. 고정 평가창 수치

MAE는 평균 절대오차, RMSE는 큰 오차에 더 무게가 실리는 제곱평균제곱근 오차다. 시간 가중치를 사용한다. ZOH는 다음 관측 전까지 직전 값을 유지해 초과 시간을 계산하는 기존 방식이다. 평가 시작은 최초 성공한 양의 throttle 명령이다. 공간 창은 40.1m 경계 관측으로 닫히며 Baseline 40.303713m / Candidate 40.307230m에서 닫혔다. 경계를 넘은 마지막 관측 이후 시간을 덧붙이지 않았다.

### 0~15초

{temporal}

### 0~40.1m

{spatial}

공간 창 전체에는 초기 가속도 들어간다. 여기서 전체 GT·센서 RMSE는 소폭 감소했으므로 모든 종류의 RMSE가 악화됐다고 표현하지 않는다. 정식 후보 비교는 아래의 목표 도달 이후 추종오차 8개다.

### 목표 도달 이후 추종오차 — 8개 모두 악화

{tracking}

공간 추종 시간은 4.05→4.30초, 시간 창 추종 시간은 모두 10.50초다. 평가기가 적용하는 기존 반올림 비교 기준도 모두 false다.

### 고정 후기 10~15초

{late}

공간 창은 10초 이전에 끝나므로 후기 지표는 해당 없음(null)이며 0오차로 해석하지 않는다.

### 기존 후보 합격 기준과 실패 사유

| 기준 | 공간 Candidate | 시간 Candidate |
|---|---|---|
| 센서·GT 최고속도 모두 ≤21km/h | FAIL | FAIL |
| GT >20 지속시간 ≤1초 | PASS (0.65초) | FAIL (1.45초) |
| GT 20km/h 최초 도달 ≤5초 | PASS (4.5초) | PASS (4.5초) |
| 19.5km/h 미만 불필요 제동 없음 | PASS | PASS |
| 의미 있는 가속·제동 전환 1초당 4회 미만 | PASS (최대1) | PASS (최대2) |
| 센서 목표속도 경계 통과 ≤2회 | FAIL (3회) | FAIL (6회) |
| 목표 도달 이후 GT·센서 MAE/RMSE 각각 Baseline 이하 | 4개 모두 FAIL | 4개 모두 FAIL |

속도 초과와 경계 통과 수 감소는 개선점이다. 가속·제동 전환 증가와 목표 도달 이후 오차·후기 오차 증가는 악화점이다. ±0.5km/h 범위에서 1초 정착은 두 실행 모두 확인되지 않았다. 이번 자료만으로 내부 적분 변화가 각 구간의 오차를 만든 인과관계를 단정하지 않는다.

## 6. 주행·종점·정리

| 확인 | Baseline | Candidate |
|---|---:|---:|
| 행 / 명령 시도 / 반환 / 완료 cycle | 549 / 549 / 549 / 549 | 570 / 570 / 570 / 570 |
| collision / control INVALID / ABORT / SAFETY_STOP | 각 0 | 각 0 |
| 전체 차체 최소 도로 여유 (m) | 1.076416 | 1.076416 |
| 종점 센서 거리 (m) | 0.248262 | 0.248739 |
| 종점 평가 GT 거리 (m) | 0.248262 | 0.248739 |
| 종점 센서 / GT 속도 (m/s) | 0 / 0 | 0 / 0 |
| 동시 정지 연속 유지 | 21표본 / 1.000000015초 | 21표본 / 1.000000015초 |
| 명령 적용 / 정상 endpoint | PASS | PASS |
| actor 6개 정리 / 잔존 actor 없음 | PASS | PASS |
| 설정·날씨·시점 복원 / worker 종료 | PASS | PASS |
| pre / adapter / post 연결 | 모두 RETURNED | 모두 RETURNED |
| Runner / 서버 / supervisor 종료 코드 | 각 0 | 각 0 |

종점 거리 허용 0.5m, 센서·GT 속도 각각 0.2m/s 이하를 1초 이상 연속 유지하는 기존 기준을 적용했다. 차체 여유 기준 0.4m도 충족했다. 정리와 복원 뒤 남은 actor가 없음을 확인했다. 마지막 OS 조회 UTC 2026-10-11T13:30:38.3328583Z에서도 관련 프로세스 0 / 포트 0이다. 센서 장애 주입이나 신호 위반 시험을 이번 직선 시험에서 수행한 것은 아니다.

## 7. 보존·파일 연결

시작 HEAD main / `8f9914a86d1f831563b457260b7f434609dbcb03`, tracked modified 12 / untracked 파일 132 / staged 0. 기존 미커밋 변경을 초기화하거나 되돌리지 않았다. 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE 유지. 기존 308개와 두 actual의 frozen source 312개, 과거 선택 근거, 이번 raw 84개 및 기존 문서 바이트 보존의 최종 대조는 [preservation-after.json](../results/analysis/2026-10-11-pi-session-repair/preservation-after.json)에 기록한다. 최종 상태문서 5개는 작업 종료 시 1회 누적한다.

- [최종 판정·정량 수치](../results/m3/m3pi-20261011-straight-pair-04-checks/final-assessment.json)
- [원본 평가기 비교 결과](../results/m3/m3pi-20261011-straight-pair-04-checks/comparison.json)
- [실행 소스 manifest v2](../results/m3/m3pi-20261011-straight-pair-04-checks/source-manifest-v2.json)
- [Baseline raw 결과](../results/m3/m3pi-20261011-straight-baseline-05/result.json), [Candidate raw 결과](../results/m3/m3pi-20261011-straight-candidate-05/result.json)
- [Baseline 최종 gate](../results/m3/m3pi-20261011-straight-baseline-05-checks/completion-gate.json), [Candidate 최종 gate](../results/m3/m3pi-20261011-straight-candidate-05-checks/completion-gate.json)
- [Baseline 서버 종료](../results/m3/m3pi-20261011-straight-baseline-05-checks/lifecycle.json), [Candidate 서버 종료](../results/m3/m3pi-20261011-straight-candidate-05-checks/lifecycle.json)
- [마지막 OS 상태](../results/m3/m3pi-20261011-straight-pair-04-checks/os-final.json)
- [raw SHA256](../results/m3/m3pi-20261011-straight-pair-04-checks/raw-manifest.json), [화면과 원본 연결](../results/m3/m3pi-20261011-straight-pair-04-checks/visual-evidence.json)
- [추가 파일·UTC 수정 차이](../results/analysis/2026-10-11-pi-session-repair/changes.diff), [작업일지](../results/analysis/2026-10-11-pi-session-repair/work-log.txt)

아래는 각각 이번 실제 주행 +1.5초 전면 센서 원본을 BGRA→PNG로 정확히 변환한 화면이다. 프레임·시각·원본 SHA가 연결되며 전체 주행 영상은 아니다.

![Baseline 실제 전면 센서](../results/m3/m3pi-20261011-straight-pair-04-checks/baseline-front-frame.png)

![Candidate 실제 전면 센서](../results/m3/m3pi-20261011-straight-pair-04-checks/candidate-front-frame.png)

과거 pair-01/02/03 실패·미실행, Urban Baseline Endpoint PASS, Candidate Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합 D를 그대로 유지한다. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료다.

## 8. 남은 문제와 다음 행동 하나

이번 한 쌍의 실행 연결 차단은 해소됐다. 후보는 성능 기준 실패이므로 기본값으로 채택하지 않는다. 제어기를 다시 튜닝하거나 더 좋은 수치를 얻기 위한 반복 실행은 하지 않았다.

**다음 제안 하나:** 저장된 baseline-05/candidate-05 로그만으로 목표 도달 이후 저속 구간·가속/제동 전환·적분 정책의 관계를 오프라인 분석한다. 이는 제안이며 아직 착수하지 않았다. 제어 수정·추가 actual·기준 변경은 별도 결정이다. 다음 요청 문장: “저장된 직선 비교 로그로 후보 1의 추종오차 악화 원인을 오프라인 분석해 줘. 튜닝과 실제 실행은 하지 마.”
'''
report = report.replace('{temporal}', metrics_table('temporal')).replace('{spatial}', metrics_table('spatial')).replace('{tracking}', '\n'.join(tracking)).replace('{late}', '\n'.join(late))
with REPORT.open('x', encoding='utf-8', newline='\n') as f:
    f.write(report)

common = '''# 2026-10-11 최신 — 직선 PI 실제 비교 확보 / 후보 성능 FAIL

**VALID_COMPARISON / Baseline·Candidate FUNCTIONAL_PASS / CANDIDATE_FAIL / SERVER_EXIT_PASS.** 실행 보조 연결을 수정하고 유효한 baseline-05/candidate-05 한 쌍을 확보했다. 종료 조건 A에 따라 추가 실행 없이 종료한다.

15초 GT 최고속도 22.165569→21.827316km/h, GT >20 지속시간 3.500000→1.450000초로 줄었고 최초 목표 도달은 모두4.5초다. 목표 도달 이후 공간·시간×센서·GT×MAE·RMSE 8개 비교는 모두 악화됐다. 15초 GT 추종 MAE1.454916→1.895795 / RMSE1.554276→2.096513km/h, 의미 있는 가속·제동 전환0→5, 센서 목표 경계 통과13→6이다. 후보는 최고21km/h·시간창초과1초·경계2회 기준 일부와 추종8개 기준에 실패했다. 기본 Controller Baseline/후보 미채택 유지, 한 쌍으로 통계적 강건성 주장 없음.

서버3/4회, Runner2/4회(Baseline1/Candidate1), 확인된 인프라 재시도1, 성능 재시도0, 강제종료0. 첫 baseline-04는 새 창 helper의 로컬/UTC 시각 비교 오류로 주행 전 차단됐다. 정확한 소유권 확인과 WM_CLOSE로 정상 종료한 뒤 UTC 비교를 수정하고18PASS/0FAIL/0ERROR/0SKIP·exit0을 확인했다. 두 실제 주행은 동일 frozen312소스를 사용했다. 각 Runner/서버/supervisor exit0, 마지막 관련 프로세스·포트0.

두 실행 collision/controlINVALID/ABORT/SAFETY_STOP 각0, 명령 Baseline549/549/549·Candidate570/570/570, 차체최소여유 각1.076416m. 종점 센서/GT거리 약0.248262/0.248739m, 속도0/0m/s를21표본1.000000015초 유지, cleanup/복원PASS. 실제 주행화면·sparseRGB·로그 연결 보존, 전체영상이라고 주장하지 않는다.

추가: scripts/invoke_m3_pi_session.ps1, scripts/m3_pi_session.py, scripts/m3_pi_window.ps1, tests/test_m3_pi_session.py. 기존308소스·설정·평가기·테스트 불변. 초기 import ERROR와 exit전달 FAIL, 첫actual 창오류 원본·수정 전 소스·재시도 결정을 보존했다. 상태문서5개는 종료 시 누적, 과거 원문 바이트 보존. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03 유지; remote main NOT_VERIFIED. Git변경명령·설치·보안변경·튜닝·Notion 없음.

과거 Urban Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 및 pair-01/02/03 차단 원본은 그대로다. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지.

보고서: docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md. 근거: results/m3/m3pi-20261011-straight-pair-04-checks/ 및 baseline-05/candidate-05 raw·checks·server, results/analysis/2026-10-11-pi-session-repair/. 최종 보존 대조: 해당 analysis의 preservation-after.json.

'''
tails = {
    'STATUS.md': '현재 단계: 직선 후보 성능 판단 완료(FAIL), 기본값 변경 없음. 다음 구현이나 actual은 시작하지 않는다.\n',
    'NEXT_ACTIONS.md': '다음 행동 하나: 저장된 두 직선 로그로 목표 도달 이후 추종오차·가속/제동 전환의 원인을 오프라인 분석할지 검토한다. 아직 제안이며 튜닝·추가 actual을 자동 진행하지 않는다.\n',
    'CHATGPT_HANDOFF.md': '재개 지점: 유효 비교 완료 상태다. 서버/Runner가 종료되어 있고 남은 실행 예산으로 재시도하지 않는다. 다음은 사용자가 선택할 저장 로그 분석이며 과거 실제 승인을 재사용하지 않는다.\n',
    'docs/DEVELOPMENT_LOG.md': '개발일지: 검증된 launcher/caller/observer/runner/evaluator를 재사용하고 새 ID와 gate 경계를 연결했다. 실패와 성능 악화를 모두 기록했다. 실제 주행 중 관련 소스를 수정하지 않았고 종료 후에만 UTC 비교를 수정했다.\n',
    'docs/DECISIONS.md': '설계 결정: 실행 메타데이터 전달과 현재 gate 소비를 상위 보조 도구에 한정한다. 날짜 신원 비교는 UTC로 정규화하고 콘솔 출력과 종료 코드를 분리한다. Baseline overshoot는 유효 비교 차단 조건으로 삼지 않되 자료·주행·정리 실패는 Candidate를 차단한다. 성능 FAIL을 기능/서버 PASS와 분리하며 후보 기본값 채택은 하지 않는다.\n',
}
for name in DOCS:
    old = (OUT / 'backup' / name).read_bytes()
    (ROOT / name).write_bytes((common + tails[name] + '\n아래는 이번 작업 이전 원문을 그대로 보존한 이력이다.\n\n---\n\n').encode('utf-8') + old)
with (OUT / 'work-log.txt').open('a', encoding='utf-8') as f:
    f.write('\nFinal pair: VALID_COMPARISON, both FUNCTIONAL_PASS, CANDIDATE_FAIL. Server3/4, runner2/4, infrastructure retry1, performance retry0. All exited0, final OS processes/ports0. Added report and accumulated five docs once; old document bytes retained. No more actual or tuning.\n')
print('Report created; five documents accumulated once with original bytes preserved.')
