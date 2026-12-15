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

# 현재 프로젝트 상태 — 2026-09-21

**M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE**

현재 큰 단계는 아래와 같다. GT는 시뮬레이터 정답, N0/N1은 잡음 시험조건, C0~C6는 M2 내부 checkpoint다. [표기·용어 기준](04_GLOSSARY.md)을 참고한다.

| Milestone | 목표 | 상태 |
|---|---|---|
| M0 | Project / pure-Python foundation | ✅ |
| M1 | GT-based Route / Controller validation | ✅ |
| M2 | Sensor-based EgoState / Localization closed-loop validation | ✅ |
| M3 | Signal / Lead / Route-driven lane-change Perception & Behavior | ⬜ 설계, 구현 전 |
| M4 | ROS2 / OpenSCENARIO | ⬜ |
| M5 | Repeated evaluation / integrated final validation | ⬜ |

## Verified — 실제 검증한 범위

**실제 CARLA:** Town02 약 90m 거의 직선·20km/h, GNSS+IMU에서 계산한 EgoState로 실제 폐루프 제어를 수행했다. N0 무잡음 정상 3/3, N0 ±0.5m 복구 2/2, N1 낮은 합성 잡음의 서로 다른 seed 3/3 PASS다. GT는 정상 제어 입력과 분리했다.

C6는 READY 상태 주행 중 GNSS packet 하나를 차단해 MISSING_MEASUREMENT → INVALID → ABORT → 고정 안전제동 → 실제 정지를 확인했다. **한 번의 실제 safety test에서 18/18 항목 PASS**, runtime ABORTED다. GT fallback·stale 재사용·충돌 0, 결과·촬영 저장·cleanup·settings/weather/spectator 복원 PASS. 새 live final capture counter도 C6에서 실제 검증됐다.

**오프라인 검증은 별개:** M2 최종 C6 코드의 신규12/12·Windows/WSL369/369 기록과, 이후 curve preflight 개선의 신규22/22·curve포함29/29·관련143/143·Windows/WSL398/398 PASS를 구분한다. 별도 실제곡선1회 PASS는 아래 실제 실행 근거다. 이번 checkpoint 작업에서는 기존 로그·source hash만 확인했고 테스트나 CARLA를 실행하지 않았다.

[공식 M2 완료 범위와 수치](M2_COMPLETE_2026-09-21.md), [발전 과정과 실패 보존](02_PROGRESS_TIMELINE.md)을 기준으로 해석한다. 현실 GNSS 정확도·heading noise 강건성·모든 fault·일반 도로·실차·Level 3 달성은 주장하지 않는다.

## Implemented but not actually validated — 구현과 실제 검증의 간격

- 기존 순수 Python Behavior 규칙은 구현·오프라인 시험 이력이 있다. 실제 환경 센서에서 나온 신호·앞차 관측을 연결한 판단·제어는 아직 검증하지 않았다.
- Town04 완만한 곡선 하나의 실제 검증은 완료했지만, 더 급한 곡선·반복/N1 곡선·교차로 회전·원형교차로 검증은 없다.

<a id="curve-status"></a>

### Town04 curve: 실제 완만한 곡선 1회 검증

**Actual mild curved-road driving: verified once on Town04.** M2 COMPLETE 유지.

- road45/lane-4,61점,127.578m,heading 변화27.568°,N0/20km/h에서 기존 Route/Controller/Localization tuning 없이 실제1회 PASS.
- `curve-20260921-Town04-N0-02`: READY564/INVALID0/GTfallback0,순항MAE0.392691m/s,lateral RMSE0.017424m/max0.025765m,endpoint0.248094m.
- Sensor/GT정지각1.000000015s,collision0,PNG/inventory292/292,125,533,392bytes,cleanup/복원PASS,최종Town04/async/null/rendered/actor0,server exit0.
- 최초 `-01`은 차량 생성 전 preflight 차단/control0/actual driving NOT_RUN이었다. 이 FAIL을 삭제하거나 소급 PASS로 변경하지 않는다.
- 분석 후 정적검사를 같은 road/lane/s 중심선 비교로 바꿨으며 기존0.15m를 확대하지 않았다. 이 단일 성공이 일반 곡선 능력 전체 검증은 아니다.

[실제 결과](CURVE_SMOKE_RETRY_2026-09-21.md) · [최초 차단](CURVE_SMOKE_RESULT_2026-09-21.md) · [정적 분석](CURVE_ROUTE_MAP_ANALYSIS_2026-09-21.md) · [checkpoint/경량 evidence](CURVE_CHECKPOINT_2026-09-21.md).

## Planned — 앞으로 설계할 것

2026-09-21 사용자 결정으로 **GNSS+IMU 유지 + 전방 RGB + 전·좌·우·후방 Radar**를 M3 기본 설계로 채택했다. 모두 Planned이며 실제 추가 센서·M3 구현은 아직 없다. 전방 Shadow/신호/앞차 → 측후방 Shadow → Route-driven 인접 1개 차선변경 → 결합 검증의 M3-A~G로 진행할 계획이다. 사양·모델·gap/시간 기준은 미정이다. 다음 구현 후보 하나는 **M3-A 관측/WorldState 계약과 유효성·시간·출처·앞뒤 간격/속도 부호의 오프라인 기반**이다. [최신 설계와 결정 범위](M3_SCOPE_MULTI_RADAR_2026-09-21.md).

최종 Core에는 Route-required lane change와 이후 좌/우회전·moderate traffic·종점 정지를 포함한다. 추월/다차선 동시 이동은 제외한다. 단일 차선 roundabout의 양보/진입/지정 출구는 Strong Goal(필수 아님), 높은 밀도·복잡한 gap 상호작용은 Stretch다. M4 ROS2/OpenSCENARIO는 유지하고 M5는 기능별 반복평가와 통합 Route를 나눈다. N1 편차·별도 M2 Ctrl+C·N2 실제 폐루프·다중 dropout·curve의 기존 M2 선택 분류 및 M2 완료는 바꾸지 않는다.

현재 안내는 여기까지다. 아래 과거 문구는 작성 시점의 상태를 보존하며 최신 판정으로 읽지 않는다.

<details>
<summary>이전 시점의 상태 기록 펼치기 — C6 이전 NOT_RUN 포함</summary>

# 공식 현재 상태 — M2 정의 범위 완료 (2026-09-21)

**M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE**

사용자가 C6 결과와 현재 M2 완료 범위를 승인했다. Town02 약90m 거의 직선/20km/h에서 GNSS+IMU sensor-derived 폐루프 N0 정상3/3, N0±0.5m2/2, N1서로다른seed3/3, 단일 GNSS packet loss의 INVALID→ABORT 안전중단을 실제 검증했다. C6 runtime ABORTED / test PASS18/18, GT정지1.000000015s,충돌0. 새 live final counter는 C6에서73장/33,537,084bytes 실제일치 PASS,cleanup/복원/전용server정상종료PASS.

| 단계 | 공식 상태 |
|---|---|
| M0 | ✅ 완료 |
| M1 | ✅ GT-based Route/Controller validation |
| M2 | ✅ Sensor-based Ego-State / Localization closed-loop validation |
| M3 | ⬜ Signal / lead-vehicle Perception & Behavior 미착수 |
| M4 | ⬜ ROS2 / OpenSCENARIO 미완료 |
| M5 | ⬜ repeated evaluation / reproducibility / final submission 최종마감 전 |

M5 관련 반복시험/기록은 누적해 왔으나 최종제출단계 완료는 아니다. 현실GNSS성능/heading noise/모든fault/곡선·일반도로/실차/Level3는 주장하지 않는다. 최초C1 FAIL,retry01의0.95초,C5 R3 runtimePASS/최초auditFAIL/재감사PASS와 PID11004 원인미확정세션사건을 보존한다.

N1±0.5m,별도M2 Ctrl+C,curve,N2 actual closed-loop,multiple dropout types는 **out of M2 completion requirement / optional·future extension**이다. NOT_RUN 사실을 완료로 바꾸지 않으며 M2 마감의 미충족 필수요건으로 다루지 않는다.

다음 행동은 **M3 신호·전방차량 Perception/Behavior 최소 범위 설계**뿐이다. M3 구현·Camera/LiDAR·새CARLA주행은 시작하지 않는다. [공식 마감 요약](M2_COMPLETE_2026-09-21.md).

---
아래는 당시 기록이며 소급 변경하지 않는다.

# 현재 프로젝트 상태 — 2026-09-21 갱신

**M2-C5 N1 synthetic-noise sensor closed-loop 3/3 PASS across distinct seeds**.

M0/M1 완료 이력, M2-C2 N0 정상3/3 및 C3 N0 ±0.5m 2/2 PASS는 유지한다. C5는 N1 seed2042/3042/4042에서 성공했다. M2 전체 완료는 아직 확정하지 않았다. Town02 약90m 거의 직선·20km/h라는 범위 한계를 유지한다.

- R3 runtime `FIRST_RUN_PASS`, 최초 auxiliary audit `FAIL`, corrected offline re-audit `PASS`를 구분한다. 최종 PNG/inventory225/225,107,143,770bytes,200MiB 이내다.
- 기존 신규15/15·관련72/72·Windows/WSL357/357·재감사48/48 PASS 기록과 현재 코드 해시를 확인했다. 오늘 테스트나 CARLA는 실행하지 않았다.
- **new live final capture counter actual CARLA validation = NOT_RUN**. 과거 R3는 불변 PNG로 재구성한 장부를 이용해 재감사했으며 당시 live counter 측정이 아니다.
- N1 연결은 구현·실제 검증됐다. 현실 GNSS 정확도, compass heading noise 강건성, 서로 독립인 서버3세션을 검증했다는 뜻은 아니다.
- PID11004의 unexpected sync·in-place recovery 불일치·UI hang/사용자 수동 종료는 별도 세션 사건으로 보존하며 원인은 미확정이다.

다음 행동은 **M2 완료 기준 검토 및 추가 검증 필요 여부 결정**. [C5 최종 재감사](M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md), [선별 checkpoint](M2_C5_CHECKPOINT_2026-09-21.md), [NEXT_ACTIONS](../NEXT_ACTIONS.md)를 기준으로 읽는다.

---
아래는 9/17 C3 당시의 안내 원문이다. 아래의 N1 NOT_RUN·N0 전용 진입점 설명은 당시 상태이며 현재 상태는 위 내용을 따른다.

# 현재 프로젝트 상태

**2026-09-17 / M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS**

CARLA N0 무잡음·거의 직선 제한 조건에서 GNSS+IMU 기반 센서 폐루프 정상3회와 초기 ±0.5m 복구를 검증했다. **M2 전체 및 자율주행 프로젝트 전체 완료는 아니다.**

| Milestone | 상태 | 확인 범위 |
|---|---|---|
| M0 | ✅ 완료 | 순수 Python 기반·오프라인 테스트·환경 기반 |
| M1 | ✅ 정의 범위 완료 | GT 기반 제어: 정상3/3·편차2/2·보완 후 Ctrl+C1/1 |
| M2 | 🟡 진행 | Sensor-based Ego-State / Localization Closed-loop Validation |
| M2-C2 | ✅ N0 정상3/3 PASS | retry02 + R2 + R3 |
| M2-C3 | ✅ N0 ±0.5m 2/2 PASS | 각 방향1회,GT 독립 복구 평가 |
| N1 sensor closed-loop | ⬜ NOT_RUN | B2의 N1 Shadow와 구분 |
| M3 | ⬜ 실제 센서 연결 미구현 | 신호·전방 차량 Perception/Behavior |
| M4 | ⬜ 실제 통합 미검증 | ROS2 이후 OpenSCENARIO/ScenarioRunner |
| M5 | 🟡 기록은 진행 / 최종 마감 전 | 반복 평가·재현성·최종 문서·영상·제출 |
| Stretch | ⬜ 계획 | Level 3-like ODD/Takeover/Fallback |

## Verified — 실제 검증됨

Town02 약90m·20km/h·GNSS+IMU·N0·sync20Hz·2D 속도·capture=true. 다음은 실제 주행 결과다.

| 실행 | 순항 MAE m/s | 횡 RMSE m | 종점 m | GT 복구 진입 s |
|---|---:|---:|---:|---:|
| C2 R1 | 0.394493 | 0.001289 | 0.248093 | 해당 없음 |
| C2 R2 | 0.394493 | 0.001289 | 0.248093 | 해당 없음 |
| C2 R3 | 0.394493 | 0.001289 | 0.248093 | 해당 없음 |
| C3 +0.5m | 0.395972 | 0.130581 | 0.248108 | 1.850 |
| C3 −0.5m | 0.396063 | 0.130570 | 0.248082 | 1.850 |

각 run Sensor/GT 정지 각각1.000000015초,최종속도0,충돌0,PNG223장,저장·cleanup·복원 PASS. C3 두 방향 모두 ±0.25m band를 진입 후19.500초/완주까지 유지했다. READY 이후 INVALID0,GTfallback0. 수치 출처: [C2](M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md) / [C3](M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md).

오프라인 검증은 별개다. 현재 C3 코드의 Windows3.12.14/WSL3.10.12 전체326/326 PASS 기록과 코드 hash 일치를 이번 문서 작업에서 확인했다. 테스트·CARLA는 이번 작업에서 재실행하지 않았다.

## Implemented but unverified — 구현됐지만 해당 실제 상황은 미검증

- READY 상실→ABORT 경로·stale 미사용: 오프라인 검증됨. M2-C 실제 센서 fault 주입·Ctrl+C 시험은 아직 안 했다. M1 Ctrl+C 결과로 대체하지 않는다.
- 기존 Behavior 규칙: 오프라인 코드/테스트 존재. 실제 RGB/LiDAR 관측을 연결한 신호·앞차 판단은 미검증.
- N1/N2 noise profile과 Shadow 수집/분석 경로: B2에서 사용. 현재 실제 C 실행 진입점은 N0로 고정되어 N1 선택 기능이 없다.

## Planned — 다음 또는 확장 계획

**다음 기술 검증: N1 synthetic noise 조건에서 정상 offset 0 sensor closed-loop 1회.** 현재 NOT_RUN이며 기존 N0 명령을 N1 시험이라고 부르면 안 된다. 실행 전 진입점의 최소 연결 범위·고정 profile/seed·중단 기준을 확인해야 한다.

현실 GNSS 정확도·N1 폐루프 robustness·곡선·신호·앞차·실제 센서 fault·ROS2·OpenSCENARIO·Level 3-like는 검증 성과에 포함하지 않는다. N2는 현재 단순 estimator의 stress 한계로 운영 범위에서 제외한다.

C3 checkpoint: `aeed1e0c351b356d04559e85859a25e681fc2c8f`. 최초 C1 FAIL과 retry01 FAIL은 보존되어 있다. 변경 과정은 [발전 기록](02_PROGRESS_TIMELINE.md), 세부 누적 상태는 [STATUS](../STATUS.md), 다음 행동은 [NEXT_ACTIONS](../NEXT_ACTIONS.md)를 읽는다.

</details>
