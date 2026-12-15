# 2026-10-02 최신 상태 — 기능 개발 일시 중지 / 결과 정리 단계

**URBAN EGO-ONLY LIMITED ACTUAL PASS** — `m3urban-20261002-ego-only-02`.
검증 checkpoint: `6468719b17422f3c27cc511a8636a1cff6305159`. 실행 source checkpoint는 `4613276a88ec9794520aaa08860a603aaa9d2f43`이며 actual 전후 source/config/test 282파일 SHA256 변경0이다. 이번 동기화는 문서 정리이며 코드·설정·검증 결과를 바꾸지 않는다.

- M2 COMPLETE 유지. 센서 기반 localization·route following·직선/완만곡선 Controller 검증을 보존한다.
- 직선 앞차 기능 LIMITED FIRST INTEGRATION COMPLETE, RGB 신호 RED 정지/GREEN 재출발 LIMITED ACTUAL PASS. GREEN+정지 앞차 보호·재출발(384)과 RED+움직이는 앞차(명시적512)의 제한된 통합 PASS를 구분한다. 공용 detector 기본384이며 도시 ego-only는 detector/lead 입력을 사용하지 않는다.
- 이번 urban: 직선 → A RED 정상정지 → GREEN2 재출발 → A 통과 → junction188/road224 좌회전 완주·road8 진출 → B RED STOP_SIGNAL 정상정지. B 사전관측은 A retire 후 회전 중 시작하고 activation 후 fresh B를 소비했다. `lead_enabled=False`다.
- A RED hold12.10s, yaw 변화90.371193°, B activation source5191/age0.050000000745s, B RED hold1.000000015s, 정지선 관측 여유1.997490m, final sensor/GT speed0, body corridor minimum+0.444629m. collision/control INVALID/ABORT0, command825/825/825, server exit0/포트해제.
- B boundary는 OFFLINE FIX VERIFIED에 더해 이번 corrected actual에서 동작 확인. Original ego-only-01 FAIL은 그대로 보존한다. 원본 result의 PASS_PENDING_SERVER_EXIT는 수정하지 않고 assessment와 server exit0 receipt를 결합해 판정한다.
- **한계:** 요청20km/h 대비 GT max22.040094km/h overshoot OPEN ISSUE/not tuned; B UNKNOWN8cycle/SAFETY_STOP; endpoint NOT_EXERCISED; 화면 FPS NOT_MEASURED. Curve lead perception RESEARCH/PAUSED. M3 전체·production/general urban driving·30km/h·multi-seed/weather/traffic robustness 완료가 아니다. 과거 RenderThread exact root cause도 NOT_CONFIRMED다.
- **다음 단계:** 프로젝트 전체 평가표·발표·보고서 준비. Urban ego-only 기능개발은 현재 단계에서 종료했으며 추가 actual·overshoot/UNKNOWN 튜닝·endpoint 시험·curve lead 연구를 자동 진행하지 않는다. ROS2/OpenSCENARIO 및 미검증 확장 목표를 완료로 바꾸지 않는다.

[최종 actual 보고서](M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md). GitHub는 코드·config·tests·경량 보고서, 로컬 `results/`는 원본 evidence, 미commit `CHATGPT_HANDOFF.md`는 상세 재개 문서, Notion은 사람이 읽는 진행 요약이다. OneDrive 경로에 있다는 사실만으로 cloud backup 완료를 뜻하지 않는다.

## 아래 본문은 2026-09-21까지의 역사 기록

아래의 “현재”, “다음”, “미구현/미착수”와 계획 표는 작성 당시 상태다. 최신 상태는 위 요약과 최종 actual 보고서를 따른다. 과거 계획·FAIL·완료 범위는 삭제하거나 소급 재판정하지 않는다.

---

# 프로젝트 발전 과정 — M1에서 M2 완료까지

기준: **2026-09-21**. GT는 Ground Truth(시뮬레이터 정답), closed-loop는 실제 제어 결과가 다음 입력으로 돌아오는 폐루프다. M2-C5 같은 단계와 N1 같은 잡음 조건은 [표기 사전](04_GLOSSARY.md)에 구분돼 있다.

## 방향을 바꾼 분기점: 2026-09-16 조교 면담

```mermaid
flowchart TD
    A[M1 GT 기반 제어 완료] --> B[GT 입력만으로는 센서 기반 주행을 검증할 수 없음]
    B --> C[9월16일 조교 면담]
    C --> D[팀 결정: Sensor-first / Level 3-like는 Stretch]
    D --> E[M2-A 센서 계약 / 오프라인 기반]
    E --> F[M2-B / B2 실제 Shadow / 잡음 / Entry Gate]
    F --> G[M2-C0 준비 / C1 최초 실패와 recovery]
    G --> H[C2 N0 반복 / C3 초기 편차]
    H --> I[C4 최초 N1 / C5 세 seed 반복]
    I --> J[C6 센서 손실 / 안전중단]
    J --> K[M2 정의 범위 COMPLETE]
```

면담에서는 센서 기반 인지·판단·제어를 실제로 완성하고, 범위를 제한하며 선택 근거·실패 분석을 남기는 방향을 논의했다. **Sensor-first 순서, GNSS+IMU 채택, Level 3-like의 Stretch 이동과 Autoware 핵심 범위 제외는 면담 이후 팀의 설계 결정**이다. 조교의 개인 조언을 공식 수업 합격 기준으로 바꾸지 않는다. [결정 근거](DECISIONS.md)

## 시간순으로 읽는 검증 범위

| 시점·단계 | 실제로 넓어진 범위 | 다음 단계가 필요했던 이유 |
|---|---|---|
| 9/15까지 M1 | GT 기반 정상·편차·Ctrl+C 검증 완료 | 센서 오차를 포함한 입력 경로는 아직 없었음 |
| 9/16 면담 이후 M2-A | 센서 계약·좌표·시간·기본 추정의 오프라인 기반 | 실제 CARLA 측정으로 계약을 확인해야 했음 |
| M2-B / B2 | 실제 GNSS/IMU Shadow 비교, N0/N1/N2 합성 잡음, Entry Gate 고정 | Shadow는 센서가 운전한 결과가 아님. 2D 속도와 중단 준비 필요 |
| C0 / C1 | 준비 구현 후 실제 센서 제어 시작; 종료·증거 문제 발견과 recovery | 물리적으로 도착해도 종료·저장 실패면 전체 PASS가 아님 |
| C2 / C3 | N0 정상 3/3, 초기 ±0.5m 복구 2/2 | 무잡음 정상 출발 이외의 입력·초기조건 확인 |
| C4 / C5 | N1 낮은 합성 잡음, 서로 다른 seed 2042/3042/4042에서 3/3 | 잡음 조건의 가능성과 실행 간 변동을 확인 |
| 9/21 C6 | GNSS packet loss → INVALID/ABORT → 실제 안전정지, 시험 18/18 PASS | 마지막 필수 검증인 입력 가용성 상실과 비정상 종료 경로 확인 |
| 9/21 M2 공식 마감 | 사용자 승인으로 제한된 센서 자기 상태/측위 폐루프 검증 COMPLETE | 다음은 M3 신호·앞차 인지/판단 최소 범위 설계 |

Entry Gate는 센서 제어 진입 전 기준이다. N0/N1 holdout 통과와 N2 Shadow 미달을 보존했으며, 이후 실제 폐루프 결과와 혼동하지 않는다. 세 번의 N1 성공은 합성 잡음의 작은 표본이지 현실 센서 성능 보장이 아니다.

## 숨기지 않는 실패와 별도 세션 사건

| 사건 | 당시 결과와 후속 처리 |
|---|---|
| 최초 C1 | 센서 제어는 종점까지 갔지만 진행률 기록·termination/evidence 오류로 전체 FAIL. Sensor/GT projection hint 분리와 증거·저장 보완 후 별도 실행 |
| retry01 | 물리 주행 성공과 별개로 20샘플이 약 0.95초였음. 독립 timestamp 기준 연속 1초로 전환한 retry02에서 PASS; 이전 FAIL 유지 |
| PID 11004 세션 | 예상 밖 sync baseline 반복, 복구 후 조회 불일치, UI hang 후 9/17 21:07 KST 사용자 종료. 원인 미확정, 성능 FAIL과 분리; 이후 fresh-session-per-run |
| C5 R3 | runtime FIRST_RUN_PASS / 최초 auxiliary audit FAIL / corrected offline re-audit PASS. cycle 시점 bytes와 final-drain 이후 bytes를 혼동한 감사 문제. 원본 FAIL 보존 |
| C6 | 의도한 runtime ABORTED / safety test PASS. 새 live final capture counter도 이때 최초 실제 검증 완료 |

[최초 실패와 복구](M2_C1_RECOVERY_2026-09-17.md), [정지 시간 의미 보완](M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md), [C5 재감사](M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md), [C6 결과](M2_C6_SENSOR_LOSS_2026-09-21.md)에 상세 증거를 보존한다.

## M2 완료 이후: 별도 Town04 curve smoke 실제1회 PASS

1. 최초 `curve-20260921-Town04-N0-01`은 차량 생성 전 route-map preflight에서 차단됐다. **actual driving NOT_RUN/control cycle0** 원본 판정은 유지한다.
2. 61점 분석에서 동일road/lane이 확인됐고, 최대0.512542m 차이는 주로 along-track 역조회 sampling 차이였다.
3. 같은 road/lane/s 중심선과 비교하도록 정적검사를 개선했다. 위치0.15m는 그대로이며 Controller/Localization/Route 추종은 변경하지 않았다. 신규22/22,curve포함29/29,관련143/143,Windows/WSL398/398 PASS.
4. `curve-20260921-Town04-N0-02`: Town04 road45/lane-4,127.578m/27.568°,N0/20km/h에서 **실제1회 CURVE SMOKE PASS**. sensor/GT연속정지·충돌0·촬영·cleanup/복원·server exit0 확인.

M2 COMPLETE 유지. 더 급한 곡선·반복/N1 곡선·교차로회전·원형교차로는 미검증이다. [실패→분석→성공 및 checkpoint](CURVE_CHECKPOINT_2026-09-21.md), [현재 상태](03_CURRENT_STATUS.md#curve-status). 이번 checkpoint에서는 새 테스트·주행 없이 기존 결과를 보존했다.

아래는 이전 시점의 안내 원문이다. 과거 NOT_RUN·다음 작업을 당시 기록으로 보존하며, 처음 읽는 팀원은 펼치지 않아도 된다.

<details>
<summary>이전 작성 시점의 누적 기록 펼치기 — 현재 상태와 구분</summary>

# 2026-09-21 공식 마감 — C6 PASS → M2 COMPLETE

1. C5 코드/결과 checkpoint 후 사용자가 마지막 실제 검증을 단일 availability loss로 제한했다.
2. C6 신규12/12,Windows/WSL369/369 PASS 뒤 전용fresh server에서 N0/seed2042 정상READY99회→cycle101 GNSS packet1개 차단→같은cycle INVALID/ABORT→고정안전제동→GT1.000000015초정지. runtime ABORTED/test18/18 PASS,충돌0.
3. 새 live final counter/ledger/inventory/PNG73장·33,537,084bytes 실제일치. cleanup/복원/사후async/null/actor0/전용server exit0. 기존 C5 당시 NOT_RUN은 과거 사실로 보존한다.
4. 사용자가 **M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE**를 확정했다. N1편차/별도Ctrl+C/곡선/N2폐루프/다중fault는완료요건밖선택확장이다.
5. C6코드·테스트4파일 checkpoint a3886e6 정상push 후 경량증거/완료기록을 별도commit으로 보존한다. 이번마감은 새시험/주행없이 기록만 수행한다.

M0/M1완료유지,M2완료,M3/M4/M5완료아님. 다음은 **M3 신호·전방차량 Perception/Behavior 최소 범위 설계**이며 구현미착수다. [공식 요약](M2_COMPLETE_2026-09-21.md).

---
아래는 당시 기록을 보존한다.

# 2026-09-21 추가 기록 — C3 이후 C5까지

| 단계 | 확인된 결과 | 해석과 제한 |
|---|---|---|
| C4 | N1 seed2042 실제 센서 폐루프 PASS | synthetic noise이며 현실 센서 정확도 검증이 아님 |
| C5 R2 | seed3042 PASS | 명시적 Town02 준비 후 실행; 세션 사건은 별도 기록 |
| C5 R3 | seed4042 runtime FIRST_RUN_PASS / 최초 audit FAIL | 마지막 cycle byte와 final drain byte를 같은 시점으로 비교한 오류 |
| C5 재감사 | 불변 원본으로 corrected offline re-audit48/48 PASS; 세 seed3/3 PASS 인정 | 최초 audit FAIL 유지. 새 live counter는 실제 CARLA NOT_RUN |
| 9/21 checkpoint | 코드·테스트와 경량 결과를 분리 보존 | 기존357/357 로그·코드해시 확인만 수행, 새 테스트/주행 없음 |

Repeated unexpected sync, 복구 후 관측 불일치, PID11004 UI hang와21:07KST 수동 종료는 root cause unresolved인 세션 사건이다. CARLA 버그나 N1 성능 FAIL로 확정하지 않는다. 다음은 **M2 완료 기준 검토 및 추가 검증 필요 여부 결정**이며 M2 전체 완료는 아직 확정하지 않는다.

[C5 최종 근거](M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md) / [checkpoint 분류](M2_C5_CHECKPOINT_2026-09-21.md).

---
아래는 C3까지의 발전 기록 원문이다. 당시 NOT_RUN과 다음 작업을 소급 수정하지 않는다.

# 프로젝트가 지금 구조에 이르기까지

읽는 시간: 약 5분. 결과뿐 아니라 **왜 다음 단계가 필요했는지**를 설명한다. 과거 FAIL/PASS와 당시 설계는 보존한다.

| 단계 | 수행한 일과 확인한 사실 | 다음 단계로 간 이유 |
|---|---|---|
| M0 | 순수 Python 자료형·판단 구조·단위 테스트, 개발환경 기반 | 모의 입력만으로 실제 제어를 증명할 수 없었다. |
| M1 — 9/15까지 | GT 기반 Route/Controller로 Town02 약90m·20km/h 실제 주행. 정상3/3,편차2/2,보완 후 Ctrl+C1/1 PASS | 제어 기반은 확보했지만 입력은 시뮬레이터 정답이었다. |
| M1 후 문제 인식 | GT는 실제 자동차가 그대로 받을 수 없는 정답. 처음에는 Level 3-like·ODD·Scenario 확장도 검토 | 확장 기능보다 센서 입력에서 시작하는 기본 파이프라인이 먼저 필요했다. |
| 9/16 조교 면담 | 수정 전사·요약에 센서 기반 인지/판단/제어 우선,범위 제한,평가·실패 분석의 중요성이 기록됨 | 팀은 Sensor-first로 M2 이후 순서를 재설계했다. 조교 의견과 팀의 구체 설계 결정을 구분한다. |
| M2-A | 센서 출처·frame·timestamp·유효성 계약,좌표/yaw 변환,차분속도,GT 분리를 오프라인 구현 | 단위 테스트의 좌표식과 시간 계약이 실제 CARLA 센서에서도 맞는지 확인해야 했다. |
| M2-B | 실제 Town02 좌표 교차검증,정지 GNSS/IMU capture,GT 제어+Sensor Shadow | 무잡음 한 번의 작은 오차만으로 센서 제어 진입 기준을 정할 수 없었다. |
| M2-B2 | N0/N1/N2 합성 잡음,calibration/holdout 분리,Gate freeze. N0/N1 holdout은 추천2D 기준 통과,N2 기준 미달 | 고도 잡음이3D 차분속도에 양의 편향을 만들었다. 2D 채택과 입력 이상 중단 경로가 필요해 당시 CONDITIONAL. |
| M2-C0 | 실제 provider의2D baseline,INITIALIZING/READY/INVALID/ABORT,stale 재사용 금지,오프라인 회귀 | 실제 센서 추정값으로 차량을 제어할 준비를 검증했다. 당시 실제 센서 폐루프는 NOT_RUN. |
| M2-C1 최초 | 센서 제어로 종점까지 갔으나 termination/evidence 실패로 전체 FAIL | 제어 성능뿐 아니라 종료·증거·정리까지 일관되어야 시험이 완료된다. |
| Recovery | sensor/GT projection hint 분리 유지,예산 초과 controlled failure,최상위 결과 저장,raw replay/회귀 | 오프라인 PASS는 실제 callback·촬영·복원까지 보장하지 않아 실제 retry가 필요했다. |
| retry01 | 물리 주행·저장 성공. 사후 exact float 비교와20샘플≈0.95초 문제가 드러남. 종합 FAIL 보존 | 수치의 반올림과 판정 의미를 분리하고 실제 timestamp 기반1초 정지가 필요했다. |
| 의미 보완·통합 | 명시적 작은 수치 tolerance,Sensor/GT 독립 elapsed≥1초 timer,중간 이탈 reset | 기존 retry01을 소급 PASS시키지 않고 새 기준을 별도 실제 실행으로 검증했다. |
| retry02 | 독립 Sensor/GT 각각1.000000015초,저장·cleanup·복원까지 RETRY_PASS | 한 번의 성공 뒤 동일 조건 반복성을 확인했다. |
| M2-C2 | retry02=R1에 R2/R3 각1회 추가,동일 N0 정상3/3 PASS | Route 위 출발만으로는 실제 위치 편차를 표현·복구하는지 알 수 없었다. |
| M2-C3 | 기존 spawn-offset 인자 최소 연결 후 N0 ±0.5m 각각1회,2/2 PASS | 현재 중간 milestone. N1 sensor closed-loop는 아직 NOT_RUN. |

## 대표 실패 사례: 차량은 도착했지만 전체 시험은 FAIL

```mermaid
flowchart TD
    A[최초 C1: 센서 제어로 실제 종점 도달] --> B[종료용 projection hint 유지 실패]
    B --> C[종료 판단용 progress 약18m 정체]
    C --> D[정상 종료 못 함 / 촬영 지속]
    D --> E[450 PNG / evidence 200MiB 초과]
    E --> F[후처리 interrupt / top-level 저장 방해]
    F --> G[최초 전체 FAIL 보존]
    G --> H[센서·GT hint 분리 / 예산·저장 보완]
    H --> I[오프라인 replay·회귀]
    I --> J[retry01:20샘플은 약0.95초]
    J --> K[독립 elapsed-time 기준≥1초 통합]
    K --> L[retry02 완전 PASS]
```

**Projection hint**는 경로의 어느 선분 근처를 탐색할지 이어 주는 상태다. 실제 제어기가 유지하던 힌트와 종료/평가용 투영 상태를 혼동하면 차량의 이동과 진행률 기록이 어긋날 수 있다. 이 문제를 “Controller가 경로를 못 따라갔다”로 뭉뚱그리지 않았다. sensor 제어/종료와 GT 평가의 힌트를 독립적으로 유지하고, 한쪽을 바꿔도 다른 쪽 결과가 변하지 않는지 오프라인으로 확인했다.

retry01 사후 재계산의 최대 약2.8×10⁻¹⁶ 차이는 부동소수점 합산 차이로 확인했다. 수치 필드만 작은 허용오차로 비교하고 frame·상태·순서는 정확히 비교한다. 또 **20Hz에서20개 샘플의 처음~끝은19간격=0.95초**이므로 이후 M2-C에는 실제 timestamp 연속1초 기준을 적용했다. 이전 M1 및 당시 결과를 새로운 기준으로 소급 판정하지 않는다.

원인 분석 → 최소 수정 → 오프라인 회귀 → 별도 실제 실행 → 과거 원본 보존이 개발 방식이다. 실패를 지우거나 threshold를 낮춰 성공으로 만드는 방식은 사용하지 않는다.

## 현재 해석의 경계

- M1 GT 성공은 센서 인지 성공으로 바뀌지 않는다.
- B2 N1 Shadow 통과는 N1 센서 폐루프 성공이 아니다.
- 최초 C1 FAIL, retry01 종합 FAIL, retry02 PASS는 서로 다른 실행이다.
- C2 세 번의 N0 성공을 현실 환경 재현성으로 일반화하지 않는다.
- C3 복구 기준은 공식 수업 기준이 아닌 내부 비교 기준이다.

관련 근거는 [상세 증거 지도](01_PROJECT_OVERVIEW.md), 현재 수치는 [CURRENT_STATUS](03_CURRENT_STATUS.md), 다음 행동은 [NEXT_ACTIONS](../NEXT_ACTIONS.md)에서 확인한다. 조교 면담 의견·우리 결정·미정 후보는 [DECISIONS](DECISIONS.md)에 구분되어 있다.

</details>
