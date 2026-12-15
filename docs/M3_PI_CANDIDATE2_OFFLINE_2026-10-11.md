# PI Candidate 2 구현·핵심 오프라인 검증 — 2026-10-11

**OFFLINE IMPLEMENTED / CORE CHECKS PASS. Candidate 2 actual NOT_RUN, 성능 NOT_VERIFIED.** 기본 Controller는 Baseline이다. Candidate 1·원본 설정·과거 FAIL은 보존한다. 이번 서버/Client/RPC/주행/모델 추론/설치/commit/push/Notion 실행은 0이다.

## 1. 구현 경계

| 파일 | 실제 변경 |
|---|---|
| `src/autonomy/controller.py` | `validate_integral_policy`, 신규 `validate_integral_parameters`, `Controller.__init__/_reset_rise/_approach_integral/step`. opt-in 이름 `approach_rise_continuous`, 센서 과거값과 필터 상태, 적분 가중치·감소·진단 |
| `src/autonomy/m3_pi_straight.py` | `validate_plan/compare_plans/make_control`: Candidate 2 명시적 schema 2와 4개 파라미터 검증/전달. legacy schema 1 유지 |
| `scripts/run_m3_pi_straight.py` | `execute`: C2에만 초기 파라미터와 cycle별 `integral_trace` 저장. 실제 Controller·writer·cleanup 경로 사용 |
| `src/autonomy/m3_pi_metrics.py` | `evaluate_rows`의 후보 식별에 C2 추가. 지표 산술·합격 기준 변경 없음 |
| `scripts/m3_pi_session.py`, `scripts/invoke_m3_pi_session.ps1` | session `Policy=candidate2` 허용, 기존 Candidate와 동일한 새 Baseline gate 필수. `candidate`는 여전히 Candidate 1 |
| `config/m3_pi_straight_candidate2.json` | 별도 설정. Baseline/C1 JSON은 원바이트 보존 |
| `tests/test_controller_approach_integral.py` | 신규 15개 핵심 검사. 기존 테스트 원바이트 보존 |

`compare_plans`는 공통 실행조건을 완전 비교한다. 정책 이름·그 정책의 4개 파라미터와 이를 표현하는 schema 버전만 구분하며 request20/지도/경로/seed/dt/종료/기준은 같아야 한다. 결과의 `plan` 및 `scenario.json`에 전체 설정을 남긴다. `source_manifest`에는 실행 소스가 기록되고, 다음 실제 실행 시 별도 공통 manifest에 설정·테스트·helper도 동결한다.

## 2. 실제 수식과 고정 초기값

이전 [분석 보고서 4절](M3_PI_TRACKING_CAUSE_AND_NEXT_POLICY_2026-10-11.md)의 식을 그대로 구현했다. 단위는 m, m/s, s. `h`는 현재·직전 **센서 EgoState timestamp 차이**이며 첫 유효 입력에는 호출 dt를 사용하고 추세 억제는 0이다.

```text
e = v_target - v_sensor
alpha = 1 - exp(-h / tau_a)
a_filtered = (1-alpha)*a_previous + alpha*(v_sensor-v_previous)/h
a_plus = max(a_filtered, 0)
w = clip((delta + T_p*a_plus - e)/delta, 0, 1)
    * clip(T_p*a_plus/delta, 0, 1)
I_trial = clip(I + h*((1-w)*max(e,0) + min(e,0)), -2, 2)
I_used = I_trial - w*(1-exp(-h/tau_I))*max(I_trial,0)
u = 0.55*e + 0.18*I_used
```

기존 `-1<u<1`일 때만 적분을 저장하는 규칙, 출력 [-1,1]의 throttle/brake 분리, 조향을 유지했다. 이는 PI 적분 정책이며 가속도 미분항을 출력에 더하는 PID가 아니다. GT·미래 프레임·사후 지표를 사용하지 않는다. 필터를 적용한 뒤 양의 부분을 취하므로 속도가 하강하면 억제가 자연스럽게 풀린다.

| 명시적 파라미터 | 초기값 | 선택 이유 |
|---|---:|---|
| `approach_width_mps` (delta) | 0.5m/s | 기본 접근 폭 1.8km/h; 딱 목표 통과 순간에만 반응하지 않음 |
| `prediction_time_s` (T_p) | 0.2s | 0.05초 주기의 4배인 짧은 추세 반영. 차량 미래 상태를 계산하는 모델이 아님 |
| `rise_filter_time_s` (tau_a) | 0.1s | 2주기 수준의 완화; 정상 주기 alpha≈0.39347 |
| `integral_decay_time_s` (tau_I) | 0.75s | 정상 주기에서 양의 trial 잔량 감소 비율 최대 약6.45%; 한 번에 모두 제거하지 않음 |

한 세트만 선택했고 파라미터 탐색·Kp/Ki 튜닝은 없었다. 접근 폭은 고정 속도 문턱이 아니다. 상승률이 크면 `T_p*a_plus` 때문에 목표에서 더 먼 구간에도 가중치가 생긴다. 따라서 빠른 가속에서는 너무 이른 억제·도달 지연 가능성이 남는다.

수치 보호: 파라미터는 정확히 위 4개 유한 수치, delta∈[.05,5], T_p/tau_a∈[.05,1], tau_I∈[.25,10]. 이는 수치 경계이며 성능을 입증한 범위가 아니다. C2는 dt와 timestamp 간격을 [.001,.2]s로 제한하고 연속 frame 및 dt 일치(1e-6s)를 확인한다. 비정상 dt/시간역전/중복/누락/비유한 추세는 새 추세 상태를 비우고 ValueError로 실패를 노출한다. 실제 Runner는 원래의 .05s 시계검사와 예외 안전제동·cleanup을 유지한다. `expm1`로 작은 시간의 지수 차분 손실을 줄였다.

정지·invalid·목표점 없음에서는 기존 적분 0/안전제동 계약과 함께 새 상태도 비운다. 목표가 바뀐 cycle은 추세를 초기화하고 w=0으로 정상 PI를 쓴다. 기존 목표 하향 >.05m/s의 `min(0,I)` 처리는 유지한다. **목표 통과 자체로 양의 I를 0으로 만드는 C1 분기는 C2에 적용하지 않는다.** 연속 억제는 정상 추종의 새 정책이며 기존 안전·목표변경 초기화까지 제거한다는 뜻이 아니다.

## 3. 검증 결과와 발견한 문제

근거 폴더: [오프라인 검사·보존 자료](../results/analysis/2026-10-11-pi-candidate2-offline/).

- 최종 **141 PASS / FAIL·ERROR·SKIP 0 / exit 0**: 신규 15 + 관련 회귀 126. M1 기본 PI, C1, Urban B-stop/Endpoint, 신호 fresh GREEN2/UNKNOWN/stale, 직선 Runner·평가·명령·예외/정리·연결 및 후보별 Baseline gate를 검사했다. 전체 저장소 테스트나 실제 지도/서버 검사를 수행한 것으로 확대하지 않는다.
- 신규 검사는 수식 일치, 목표 통과 연속성, 비상승·회복 시 정상 적분, 잡음/시간/포화/목표변경, explicit opt-in과 기본값, 실제 Runner 생성→`step`→파일 저장→평가기를 포함한다. OS와 CARLA 경계에 기존의 명시적 테스트 대역을 썼다. 19.8km/h 합성 입력은 목표 미도달로 **성능 FAIL**이 되며 이를 테스트의 기대 결과로 확인했다. 실제 C2의 차량 궤적이 아니다.
- 수정 전 Controller 사본과 현재 Controller로 **Baseline 549 + C1 570 = 1,119개 명령 및 stamp 완전 동일**, 내부 적분도 동일. 원본 metric 2개와 전체 pair 비교 JSON 재계산 결과도 완전 일치한다. 원래 후보1 성능 **FAIL 유지**. [재생 판정](../results/analysis/2026-10-11-pi-candidate2-offline/replay-summary.json).
- 최초 신규 검사: 13개 중 1 FAIL(exit1). C2 실제 timestamp 차분에 따른 약6e-17 반올림 차이를 신규 테스트가 완전 동일 비교한 문제였다. 그 신규 비교만 소수14자리 허용오차로 바꿨다. **legacy 1,119명령의 완전 동일 기준은 그대로**다. `new-01.log`와 `test-initial.py` 보존.
- 최초 관련 회귀: 126 tests, assertion FAIL0, subtest ERROR10(exit1). 기존 테스트의 기본 cp949 읽기가 한글 경로를 포함한 UTF-8 예외 기록을 읽지 못했다. 기존 테스트·전역 설정을 고치지 않고 Python `-X utf8`로 같은126+신규15를 재실행해 통과했다. `regression-01.log` 보존. 이번 격리 TEMP/TMP에서는 접근 거부가 없었다.
- 금지 runtime import 차단장치 아래 carla/torch/rclpy/rfdetr import 0. PowerShell 연결 검사는 기존 프로세스 대역만 호출했다.

실제로 사용한 핵심 명령(프로젝트 루트 기준):

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 results/analysis/2026-10-11-pi-candidate2-offline/run_tests.py final-core test_controller_approach_integral test_m1 test_controller_integral_release test_m3_urban_endpoint test_m3_pi_straight test_m3_pi_metrics test_m3_pi_boundaries test_m3_pi_connection test_m3_signal_control test_m3_pi_session.GateTests test_m3_pi_session.WiringTests.test_candidate_success_uses_distinct_paths test_m3_pi_session.WiringTests.test_candidate_rejected_before_server_on_failed_baseline
& 'D:/CARLA/client-check/Scripts/python.exe' -B -X utf8 results/analysis/2026-10-11-pi-candidate2-offline/replay.py
```

둘 다 exit0. 감사 스크립트는 결과 덮어쓰기를 거부한다. 재실행 시 새 테스트 run 이름과 새 분석 출력 폴더를 사용한다. 첫 명령은 process-local TEMP/TMP만 설정한다. 명령·환경·결과 파일은 아래 최종 audit에도 연결한다.

## 4. 과거 입력에서 확인한 동작과 한계

과거 두 주행의 센서·목표 입력을 그대로 C2에 공급한 진단 JSON 2개를 저장했다. w>0인 cycle은 각각193/161개. 첫 억제는 두 입력 모두 원점 후1.15초, 센서 약14.11km/h의 빠른 상승 구간이다. 첫 목표 통과4.50초에서 C2 I는1.310585→1.215319, 계산 throttle .092443/brake0이다. 같은 C1 원본 명령은 brake .128381이다. 이것은 **동일 과거 입력에 대한 명령 계산 차이**이지, C2로 주행하면 같은 시각·속도에 도달한다는 뜻이 아니다.

가설: 사전 양의 적분 억제로 최고속도 초과를 줄이고 일괄 해제에 따른 급제동·재가속 반복을 줄일 수 있다. 반대로 너무 이른 억제, 미달편향, 센서 차분 잡음/필터 지연, 차량 변속 응답 때문에 도달·추종이 나빠질 수 있다. C2 최고속도·초과시간·MAE/RMSE·전환 수는 **actual NOT_VERIFIED**. 새 차량 동역학 모델이나 성능 예측 PASS는 만들지 않았다.

## 5. 다음 실제 비교시험 최소 계획 — 이번에는 실행하지 않음

새 승인 후 **fresh Baseline 1회 → 기능·생명주기 및 비교조건 통과 시 fresh Candidate 2 1회**를 제안한다. 과거 baseline-05와 현재 소스 C2는 source manifest가 다르므로 공식 pair로 묶지 않는다. 두 실행 사이 소스·설정·기준·계수를 바꾸지 않는다. 성능 FAIL이면 반복 튜닝 없이 결과를 남긴다. 실행예산·관찰 준비는 새 승인에서 확인한다.

1. 새 run ID/빈 raw·checks·server 경로, 현 소스와 두 설정/기준의 공통 manifest를 준비한다. 기존 session 도구를 쓰며 Baseline `Policy=baseline`, C2 `Policy=candidate2`. 과거 `candidate`/receipt/준비 답변은 재사용하지 않는다.
2. `invoke_m3_pi_session.ps1`의 Prepare → `m3_pi_session.py precheck` → Show → Run → Close → `m3_pi_session.py assess` 순서를 따른다. 기존 프로세스·포트/디스크·소유권·화면·240/300초 준비 경계, 정확한 `-NoProfile -File` 호출, 127.0.0.1:2000/30초 timeout, 지도/actor0/차체/정적 신호 부재와 live guard를 확인한다. 지도 준비 필요 시 차량 생성 전 기존 절차로만 수행한다.
3. C2 Runner 호출 계획은 다음과 같다. 아래는 **승인 대기 문서 예시**이며 이번에 실행하지 않았다. session Run이 동일 인자를 구성하므로 실제 운영에서는 검증된 session 생명주기 안에서 호출한다.

```text
D:/CARLA/client-check/Scripts/python.exe -u -B -X utf8 scripts/run_m3_pi_straight.py --config config/m3_pi_straight_candidate2.json --output results/m3/<NEW_CANDIDATE2_RUN_ID> --actual-authorized --host 127.0.0.1 --port 2000 --connect-timeout 30
D:/CARLA/client-check/Scripts/python.exe -B -X utf8 scripts/evaluate_m3_pi_straight.py results/m3/<NEW_BASELINE_RUN_ID> results/m3/<NEW_CANDIDATE2_RUN_ID> results/m3/<NEW_PAIR_COMPARISON_JSON>
```

4. 동일 Town02 road12/lane-1 직선120m, 차량 MKZ2020, N0/seed2042/dt.05/request20, lead/추론 OFF. 센서 거리40.1m 및 첫 정상 적용 throttle 이후15초의 **두 평가창**을 유지한다. 최고 GT·센서≤21, GT>20시간≤1초, GT도달≤5초, GT도달 이후 공간/시간×GT/센서×MAE/RMSE **8개 모두 Baseline 이하**가 필수다.
5. 불필요 제동(max(sensor,GT)≤19.5km/h & brake>0)0, 유의미 직접 throttle/brake 전환(각 명령≥.01)은 각 반개구간1초당4회 미만, sensor목표 경계통과≤2도 그대로다. ±.5km/h/1초 정착은 진단 지표이며 새 필수 기준으로 바꾸지 않는다. collision/invalid/ABORT/관련 신호·교통 개입0, 명령적용·종점 위치≤.5m/양쪽속도≤.2m/s 연속≥1s/차체 경계/cleanup/복원/server exit0까지 분리 확인한다.
6. 비교조건·기능 문제는 NOT_COMPARABLE/기능 FAIL, 유효창에서 수치 미달은 성능 FAIL이다. endpoint 기능 PASS만으로 속도 성능 PASS를 선언하지 않는다. 20 통과 후 반복성 및 Urban 회귀, 이후25→30→35 단계별 최고속도·도달·정지거리·안전기준을 사전 확정한다. 이번 구현은35 안정성 증거가 아니다.

## 6. 이력·인계 보존

V1 `CHATGPT_HANDOFF.md` 519,340bytes, SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94`를 원문 그대로 보존하고, 루트의 [CHATGPT_HANDOFF_V2.md](../CHATGPT_HANDOFF_V2.md)를 활성 인계로 지정한다. 앞으로 결과는 V2에 기록한다. STATUS/NEXT_ACTIONS/PROJECT에 활성 문서 안내, DEVELOPMENT_LOG/DECISIONS에 이번 결과를 누적한다.

HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`, 원격 main NOT_VERIFIED 유지. 시작 Git 가시657파일 및 선정 actual 근거9파일의 해시 대조, 허용 변경 목록·문서 원문 보존·V2 링크 검사는 [preservation-after.json](../results/analysis/2026-10-11-pi-candidate2-offline/preservation-after.json)에 기록한다. 원본 결과를 PASS로 고쳐 쓰지 않으며, ignored 전체 대용량 근거를 재감사했다는 뜻은 아니다.
