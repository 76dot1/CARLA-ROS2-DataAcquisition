# Programming Project · CARLA 자율주행

## Sketch Town 차량 순환 시연

[설치부터 실행까지](CARLA-ROS2-DataAcquisition/SKETCH_TOWN.md) · [도로 지도](CARLA-ROS2-DataAcquisition/maps) · [시연 코드](CARLA-ROS2-DataAcquisition/tools/preview_alpha_visit.py)

작전차량중대에서 출발한 차량이 두 이글루에서 승하차한 뒤 중대로 복귀합니다. 스테이션과 랜딩 모드를 선택할 수 있습니다. 알파 2 → 델타 3 코스는 북단으로 가서 남단으로 돌아오며 각 정차 지점에서 약 3초 동안 비상등을 켭니다.

## Town05 센서 기반 자율주행

기존 RViz 시연은 **RViz에서 직접 지정한 출발지와 목적지 사이를 자차 센서로 주행하는 프로젝트**입니다. CARLA 소스는 `CARLA-ROS2-DataAcquisition/`에 있습니다. [차량 기능 및 실행 가이드](CARLA-ROS2-DataAcquisition/README.md)

| 주행 상황 | 확인할 수 있는 동작 |
|---|---|
| 교차로 | RGB로 빨간불·정지선·좌회전 화살표를 확인하고, 무신호 우회전에서는 실제 합류 차로와 왼쪽 시야를 확인합니다. |
| 차선변경 | 목표 차로 앞뒤 간격과 뒤차의 접근 속도를 보고 합류합니다. 위험해지면 차로를 유지하거나 여유를 확인한 뒤 복귀합니다. |
| 보행자와 목적지 | 차도 쪽으로 접근하는 보행자를 감지해 감속·제동하고, 통과 후 다시 출발해 지정한 목적지에 정차합니다. |

**Town05 시연 결과 · 2026-12-15**
Town05 삼거리에서 회전 전 우깜 점등, 약 12km/h 우회전, 이후 보행자 정지와 재출발을 확인했습니다. 목적지 오차는 0.23m, 최종 속도는 0.00km/h, 접촉은 0회였습니다.

[실습실 설치 및 실행](CARLA-ROS2-DataAcquisition/README.md#실습실에서-실행하기) · [센서와 판단 방식](CARLA-ROS2-DataAcquisition/README.md#차량은-무엇을-보고-판단하나요) · [검증 결과](CARLA-ROS2-DataAcquisition/README.md#검증-결과)

<details>
<summary>기존 DDS·ScenarioRunner 프로젝트와 R80까지의 개발 기록</summary>

## 2026-11-03 — R80까지 GitHub 동기화 기준 / M4 전체 INCOMPLETE

현재 구현은 CARLA 센서→ROS2 DDS→원격 ScenarioCoreBridge/Controller→ScenarioRunner 단일 차량명령 적용·다음 frame 확인까지 연결한다. 교차차량·보행자 판단/관측 계약 및 M5 분류·집계 코드도 포함하지만 실제 미검증 기능을 완료로 세지 않는다.

| 기준점 | 실제 검증 결과 | 한계 |
|---|---|---|
| R74 continuation-03 | 센서→DDS→원격 Controller→무가속 apply/readback **3/3 PASS** | 기능진단v2, 정상 FOLLOW 주행과 구분 |
| R75 | 원격 FOLLOW **167/167**, 이동 **6.886383m**, 최고 **8.513208km/h** | Town02 정지선행차 제한 PASS; wall-clock 20Hz 지속주행 입증 아님 |
| R78 | 신규 RISK **3**, 원격 정지 apply/readback **6**, 목표 **2.778→0m/s**, 제한 actual PASS | 정지 표적 진단 |
| R79 | 정지명령 **5**, 교차표적 이동 **0m**, tentative 연결 **0**, 전체 **NOT_PASSED** | 당시 실패와 사후 정수형 수정은 별도 기록 |
| R80 | 신규 RISK **3**, 원격 tentative 연결 **3**, step/consume/apply/readback **각6**, absent/off-route lead에서도 위험정지 | 표적 이동 **0m**이므로 이동 교차차량 actual **NOT_PASSED** |

R80 남은 문제는 SR 이동 Action/표적 제어명령의 실제 실행 근거 부족과 이동 확인 전에 끝날 수 있는 시험 종료경계다. 이동하지 않은 직접 원인은 **UNKNOWN**. 정지표적 연속성·원격 정지를 이동표적 성공으로 확대하지 않는다. M4 전체, 이동 교차차량 양보/재출발, 보행자 actual, 자유공간 안전성, 범용 자율주행, M5 반복평가는 **미완료**다.

이번 작업은 Git 동기화만 수행한다. 기존 main/origin 이력과 미커밋 원문을 보존하며 CARLA·WSL·ROS2·UAC·실제시험·새 추론·R81 구현0회. 소스·테스트·설정·진행 문서를 반영하고 실행 ZIP·raw·승인영수증·대용량 설치물·개인정보/자격증명은 제외한다. 개인 계정 경로가 있는 게시용 파일은 `WINDOWS_USER`/`WSL_USER` 등으로 익명화하며 **로컬 운영 원문은 그대로 유지**한다. 따라서 Git 사본의 개인경로 placeholder는 실행환경 설정값이 아니고, 실제 검증의 소스 판본은 로컬 R80 manifest/snapshot이다. 알고리즘 변경·시험 재실행 없이 개인정보 표기와 문서 끝 공백만 게시용 사본에서 정리했다. 과거 Git 이력은 재작성하지 않는다.

전체 포함/제외 기준·게시 사본 차이·로컬 자료 의존성은 [Git 인계 검토](docs/GIT_HANDOFF_REVIEW.md)를 따른다. 로컬 상세 결과는 `results/analysis/2026-11-03-r80-github-sync/`에 별도 보존한다. 동기화 완료는 최종 원격 HEAD 대조 기록으로 확인하며 이 사전 요약을 push 성공 영수증으로 사용하지 않는다.

아래는 각 작성 시점의 과거 기록이며 소급 수정하지 않는다.

---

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

[최종 actual 보고서](docs/M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md). GitHub는 코드·config·tests·경량 보고서, 로컬 `results/`는 원본 evidence, 미commit `CHATGPT_HANDOFF.md`는 상세 재개 문서, Notion은 사람이 읽는 진행 요약이다. OneDrive 경로에 있다는 사실만으로 cloud backup 완료를 뜻하지 않는다.

## 아래 본문은 2026-09-21까지의 역사 기록

아래의 “현재”, “다음”, “미구현/미착수”와 계획 표는 작성 당시 상태다. 최신 상태는 위 요약과 최종 actual 보고서를 따른다. 과거 계획·FAIL·완료 범위는 삭제하거나 소급 재판정하지 않는다.

---

# CARLA 기반 모듈형 자율주행 프로젝트

CARLA의 GNSS/IMU와 향후 환경 센서를 이용해 **Localization(측위)–Perception(주변 인지)–Behavior(행동 판단)–Control(차량 제어)**을 모듈형으로 직접 구현하고, 반복 가능한 시나리오에서 주행 성능과 안전 동작을 정량 검증하는 프로젝트입니다.

**2026-09-21 현재: M2 완료.** 센서로 자기 상태를 추정해 제한된 경로를 실제 주행하는 부분까지 검증했습니다. 환경 센서 기반 신호·앞차 인지와 대응은 **M3 계획**이며 아직 실제 통합 구현·검증하지 않았습니다.

## 처음 참여한 팀원이라면

현재 개발 중인 프로젝트입니다. 당분간은 실행이나 코드 수정보다 **프로젝트의 목적·구조·진행상황을 이해하는 용도**로 저장소를 살펴보면 됩니다. 다음 순서로 읽어 주세요.

1. **이 README** — 무엇을 만들고 어디까지 검증했는지
2. [00_START_HERE](docs/00_START_HERE.md) — 기본 개념과 용어
3. [01_PROJECT_OVERVIEW](docs/01_PROJECT_OVERVIEW.md) — 모듈 구조와 정보 경계
4. [02_PROGRESS_TIMELINE](docs/02_PROGRESS_TIMELINE.md) — 개발 과정과 실패·재검증 이력
5. [03_CURRENT_STATUS](docs/03_CURRENT_STATUS.md) — 현재 검증 범위와 남은 단계

상세 실험 보고서는 처음부터 전부 읽지 않아도 됩니다. 현재 상태는 `03_CURRENT_STATUS`, 낯선 표기는 [용어 사전](docs/04_GLOSSARY.md), 과거 실패·재검증은 `02_PROGRESS_TIMELINE`에서 확인하세요.

## 프로젝트 표기법 — Quick Reference

| 표기 | 의미 |
|---|---|
| M0~M5 | 프로젝트의 큰 개발 milestone |
| M2-A/B/B2/C… | M2 내부 개발·검증 subphase |
| C0~C6 | M2-C 센서 폐루프 계열의 순차 checkpoint. C0는 실행 전 준비 |
| N0~N2 | 센서 잡음 시험조건. 개발단계 번호가 아님 |

**M2-C5 N1** = M2 센서 기반 주행의 C5 반복검증에서 N1 synthetic-noise 조건을 사용했다는 뜻입니다. [단계·잡음·용어의 상세 정의](docs/04_GLOSSARY.md)를 참고하세요.

## 최종적으로 만들려는 것

**Core 목표 — Planned:** 지정 Route(경로)를 따라 직선·완만한 곡선 → 앞차 추종·감속·정지 → RED 정지/GREEN 재출발 → 회전을 준비하는 인접 1개 차선변경 → 좌·우회전 → moderate traffic(통제된 중간 교통량) → 목적지 정지로 확장합니다. 기능별 반복 평가와 최종 통합 시연을 구분합니다. **현재 검증한 약 90m 경로가 최종 목표의 전부는 아닙니다.**

단일 차선 원형교차로의 양보·진입·지정 출구는 **Strong Goal(필수 아님)**, 높은 교통밀도·복잡한 동시 간격 판단은 **Stretch**입니다. 추월·다차선 연속 이동은 기본 범위에서 제외합니다. [2026-09-21 목표·M3 설계 변경](docs/M3_SCOPE_MULTI_RADAR_2026-09-21.md)은 사용자 결정이며 과거 완료 범위를 바꾸지 않습니다.

## 현재 milestone

| 단계 | 목표 | 상태 |
|---|---|---|
| M0 | Project / pure-Python foundation | ✅ 완료 |
| M1 | GT-based Route / Controller validation | ✅ 정의 범위 완료 |
| M2 | Sensor-based EgoState / Localization closed-loop validation | ✅ 정의 범위 완료 |
| M3 | Signal / Lead / Route-driven lane-change Perception & Behavior | ⬜ 설계, 구현 전 |
| M4 | ROS2 / OpenSCENARIO | ⬜ 통합 예정 |
| M5 | Repeated evaluation / integrated final validation | ⬜ 최종 통합 평가 예정 |

반복 평가와 기록은 이미 단계마다 수행했지만 M5 전체 완료는 아닙니다. 다음 구현 후보는 M3-A의 관측 계약·WorldState·유효성/시간 정합 오프라인 기반이며, 아직 구현을 시작하지 않았습니다.

## Verified — 실제 검증한 것

**M2 완료 범위는 CARLA 0.9.16 / Town02 / 약 90m 거의 직선 / 목표 20km/h입니다.** 폐루프(closed-loop)는 차량 움직임이 다음 센서 측정과 제어 명령으로 이어지는 실제 실행을 뜻합니다.

- GNSS+IMU에서 만든 **sensor-derived EgoState(자기 위치·속도·방향)**로 실제 차량 제어.
- **N0 무잡음 정상조건 3/3 PASS**, **N0 ±0.5m 초기 편차 복구 2/2 PASS**.
- **N1 synthetic-noise 서로 다른 seed 3/3 PASS**. 프로젝트가 정의한 합성 잡음 조건입니다.
- GNSS packet loss → `MISSING_MEASUREMENT → INVALID → ABORT` → **throttle 0 / brake 1 / steer 0 안전정지**, 실제 CARLA 시험 PASS.
- GT(Ground Truth, 시뮬레이터 정답 상태)는 정상 제어 입력과 분리해 평가·로그에 사용. **GT fallback 0**. 별도 GT 감독은 위험 시 중단만 요청하며 운전을 대신하지 않습니다.
- 독립 Sensor/GT 정지 시간, 충돌, 촬영·결과 저장, 차량·센서 정리와 settings/weather/spectator 복원을 검증했습니다. 센서 손실 시험은 **runtime ABORTED / test PASS**입니다.

M1의 GT 기반 정상·편차·Ctrl+C 검증과 실패·보완 이력도 그대로 보존합니다. 상세 수치는 [M2 공식 완료 보고서](docs/M2_COMPLETE_2026-09-21.md)에서 확인할 수 있습니다.

## 현재 구조와 다음 구조

### CURRENT — M2까지 실제 검증

```mermaid
flowchart LR
    S[CARLA GNSS + IMU] --> L[Localization]
    L --> E[Sensor-derived EgoState]
    E --> R[Route / MotionTarget]
    R --> C[Controller]
    C --> V[CARLA Vehicle]
    V --> S
    V --> G[Ground Truth]
    G --> A[Independent Evaluation / Log]
```

개념 요약입니다. 실제 제어 진입에는 READY 검사가 있으며, 입력이 유효하지 않으면 정상 제어를 중단합니다. GT 감독의 중단 전용 경계는 [구조 안내](docs/01_PROJECT_OVERVIEW.md)에 설명돼 있습니다.

### NEXT — M3 계획, 실제 센서 통합 미구현

```mermaid
flowchart LR
    S[Front RGB + Front/Left/Right/Rear Radar] -.-> P[Perception / Fusion]
    P -.-> W[WorldState]
    E[Sensor-derived EgoState] -.-> W
    W -.-> B[Behavior]
    B -.-> T[MotionTarget]
    T -.-> C[Existing Controller]
```

기존 순수 Python Behavior 규칙은 있지만, 실제 환경 센서 관측의 연결은 미구현입니다. **GNSS+IMU 유지 + 전방 RGB + 전·좌·우·후방 Radar**를 기본 설계로 채택했습니다. 전방 신호·앞차부터 검증하고, 이후 측후방 Shadow와 Route-driven lane change로 진행합니다. 센서 사양·모델·gap 기준은 미정이며 Side RGB/LiDAR는 필요 시 재검토할 후보입니다. 차선변경·회전의 경로 연결도 향후 설계 대상입니다.

## 곡선도로는 어디까지 됐나?

**Town04의 완만한 곡선 구간에서 기존 Route/Controller/Localization을 tuning 없이 사용해 실제 sensor closed-loop 주행을 1회 검증했습니다.** road45/lane-4의 약127.6m·heading 변화27.6° 구간이며, **M2 COMPLETE는 유지합니다.** 최초 시도는 차량 생성 전 preflight에서 차단됐고, 정적 경로 검사를 같은 road/lane/s 중심선 비교로 개선한 뒤 별도 실행에서 PASS했습니다. [실제 결과](docs/CURVE_SMOKE_RETRY_2026-09-21.md)와 [실패→분석→성공 이력](docs/CURVE_CHECKPOINT_2026-09-21.md)을 보존합니다. 더 급한 곡선·반복 검증·N1 곡선·교차로 회전·원형교차로는 미검증입니다.

## Not Yet Verified / Planned — 앞으로 할 것

- 실제 센서 기반 신호·앞차·측후방 인식, Route-driven 인접 1개 차선변경과 대응 Behavior.
- 더 급한 곡선·곡선 반복/N1 검증 및 좌·우회전, 주변 교통을 포함한 최종 통합 시나리오.
- ROS2 통신과 OpenSCENARIO 시나리오 통합.

현재 결과는 **현실 GNSS 성능, heading noise 강건성, 모든 sensor fault, 일반 도로·실차 안전 또는 Level 3 달성**을 보장하지 않습니다. N1 ±0.5m·별도 M2 Ctrl+C·N2 실제 폐루프·다중 dropout 유형은 M2 필수 완료 조건 밖의 선택 확장입니다.

## 더 자세히 보고 싶을 때

- [M1 최종 검증](docs/M1_FINAL_VALIDATION_2026-09-15.md) — GT 기반 제어의 완료 범위
- [M2 공식 완료](docs/M2_COMPLETE_2026-09-21.md) — 단계별 결과와 상세 보고서 연결
- [C5 재감사](docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md) — 최초 audit FAIL 보존과 재감사 PASS
- [C6 센서 손실 안전중단](docs/M2_C6_SENSOR_LOSS_2026-09-21.md) — 의도한 ABORT와 실제 안전정지

GitHub에는 경량 문서·요약을 보존하고 전체 PNG/raw 로그는 로컬 증거로 관리합니다. 당장 실행할 필요는 없으며, 필요할 때 [실행 안내](docs/05_HOW_TO_RUN.md)를 참고하세요.

</details>
