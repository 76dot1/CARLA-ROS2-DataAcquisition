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

# 처음 참여한 팀원을 위한 프로젝트 브리핑

기준: **2026-09-21 / M2 정의 범위 완료**. 지금은 코드를 수정하거나 CARLA를 실행하기보다, 프로젝트의 목적·변화·검증 범위를 이해하면 된다. CARLA는 도로·차량·센서를 제공하는 운전 시뮬레이터다. 낯선 용어는 [용어와 표기 사전](04_GLOSSARY.md)을 참고한다.

## 1. 지난주 조교 면담에서 무엇을 들었나?

여기서 ‘지난주’는 **2026-09-16 면담**을 뜻한다. 아래는 저장소의 [면담 반영 결정](DECISIONS.md)과 [Sensor-first 로드맵](ROADMAP_SENSOR_FIRST_2026-09-16.md)을 요약한 것이다. 직접 인용문이나 공식 수업 합격 기준이 아니다.

**면담 의견의 핵심**은 목표를 적절히 제한하고 실제로 완성하며, 선택 이유와 반복 실험·실패 분석을 남기자는 것이다. GT(Ground Truth, 시뮬레이터 정답 상태)만으로 운전하는 단계를 넘어, 실제 센서 입력에서 정보를 계산하는 인지·측위 → 판단 → 제어 구조를 우선하자는 방향이었다. GT는 초기 개발에 유용하고 이후에는 독립 평가의 정답으로 활용할 수 있다.

**이를 바탕으로 우리가 정한 우선순위**는 다음과 같다.

- Level 3-like 달성 자체를 기본 필수 목표로 두지 않는다. 기본 기능 완성 후 Stretch Goal(선택 확장)로 남긴다.
- 센서 기반 모듈 구조를 먼저 완성한다. Autoware 비교는 핵심 범위에서 제외한다.
- 기존 Route/Controller를 버리지 않고 그 앞에 센서 입력과 Localization(자기 상태 추정)을 추가한다.
- GNSS+IMU 채택, 구체 단계·반복 횟수·수치 기준은 면담 이후의 **프로젝트 설계 결정**이다. 조교가 정한 공식 요구로 표현하지 않는다.

## 2. 면담 전과 현재는 무엇이 다른가?

| 항목 | 면담 전 M1 / 검토 방향 | 현재 M2 완료 상태 / 이후 계획 |
|---|---|---|
| 자기 차량 상태 | CARLA GT에서 받음 | GNSS+IMU에서 위치·속도·방향을 계산 |
| GT 역할 | 실제 제어 입력에 포함 | 평가·로그용 정답, 별도 감독은 중단만 요청 |
| 주행 | GT-based closed-loop | Sensor-based closed-loop |
| 개발 우선순위 | ROS2·시나리오·Level 3-like 확장 고민 | 센서 기반 모듈 구조를 먼저 실제 검증 |
| Level 3-like | 주요 확장 후보 | 기본 목표 완료 후 Stretch |
| Autoware | 비교 후보 | 핵심 범위 밖 |

**M1은 실패하거나 폐기된 단계가 아니다.** 센서 오차 없이 제어 기반을 먼저 확인한 과정이다. 당시 GT 기반 정상·편차·Ctrl+C 결과는 [M1 원래 보고서](M1_FINAL_VALIDATION_2026-09-15.md)에 보존한다.

### ‘센서를 붙였다’보다 중요한 변화: 제어 입력의 출처

```mermaid
flowchart LR
    subgraph M1["M1 — GT 기반 검증"]
        G1[CARLA Ground Truth] --> E1[EgoState]
        E1 --> R1[Route] --> C1[Controller] --> V1[Vehicle]
    end
    subgraph M2["M2 — 센서 기반 검증"]
        S[CARLA GNSS + IMU] --> L[Localization]
        L --> E2[Sensor-derived EgoState]
        E2 --> R2[Route] --> C2[Controller] --> V2[CARLA Vehicle]
        V2 --> S
        V2 --> G2[Ground Truth] --> EV[Independent Evaluation / Log]
    end
```

GNSS는 위도·경도·고도, IMU는 가속도·각속도·compass를 제공한다. 현재 위치는 정적 지도 좌표로 변환하고, 속도는 GNSS의 수평 위치 차분, 방향은 compass로 계산한다. 복잡한 센서 융합을 구현했다는 뜻은 아니다.

EgoState는 이 위치·속도·방향과 시각·출처·유효성을 담는 내부 자료형이다. **현재 정상 제어기는 GT 대신 센서에서 계산한 EgoState를 받는다.** GT를 추정값에 섞거나 센서 고장 때 GT로 운전을 계속하는 fallback은 없다. 독립 GT 감독기가 위험 시 중단을 요청할 수는 있으며, 그 개입을 정상 자율주행 성공으로 세지 않는다.

## 3. 실제 성공 범위는 어떻게 넓어졌나?

```mermaid
flowchart TD
    A[M1 GT 기반 주행] --> B[실제 GNSS / IMU Shadow 비교]
    B --> C[Sensor-derived EgoState 기반 실제 폐루프]
    C --> D[N0 정상 반복 3/3 PASS]
    D --> E[N0 초기 ±0.5m 복구 2/2 PASS]
    E --> F[N1 서로 다른 seed 반복 3/3 PASS]
    F --> G[GNSS packet loss]
    G --> H[INVALID → ABORT → 실제 안전정지]
    H --> I[M2 정의 범위 완료]
```

**Shadow Mode**에서는 기존 GT 경로가 운전하고 센서 추정값은 기록·비교만 한다. **Closed-loop(폐루프)**에서는 센서 추정값이 실제 제어에 쓰이며 그 움직임이 다음 측정에 반영된다. 로그를 다시 계산하는 오프라인 replay는 실제 재주행과 다르다.

Town02 약 90m 거의 직선, 목표 20km/h에서 N0 정상 3/3·편차 2/2, N1 서로 다른 seed 3/3을 확인했다. 마지막 C6는 정상 센서 제어 중 GNSS packet 하나를 차단했다. `MISSING_MEASUREMENT → INVALID → ABORT` 후 throttle 0 / brake 1 / steer 0을 적용해 실제로 정지했다.

C6의 **18/18 PASS는 한 번의 실제 시험에서 확인한 18개 항목**이지 18회 주행이 아니다. 실행 상태는 의도한 `ABORTED`, 안전중단 시험 판정은 `PASS`다. 새 최종 촬영 집계, 증거 저장·정리·설정 복원도 이 실행에서 확인했다.

이것은 현실 GNSS 정확도, heading 잡음, 모든 고장 또는 일반 도로 안전의 보장이 아니다. 자세한 수치가 필요할 때 [M2 공식 완료 보고서](M2_COMPLETE_2026-09-21.md)를 읽으면 된다.

## 4. M2-C5 N1은 어떻게 읽나?

**M은 큰 개발 단계, A/B/C는 그 안의 세부 단계, C 뒤 숫자는 검증 checkpoint, N은 잡음 시험조건**이다. 이들은 같은 수준의 번호가 아니다.

| 큰 단계 | 의미 | 현재 상태 |
|---|---|---|
| M0 | Project / pure-Python foundation | ✅ |
| M1 | GT-based Route / Controller validation | ✅ |
| M2 | Sensor-based EgoState / Localization closed-loop validation | ✅ |
| M3 | Signal / Lead / Route-driven lane-change Perception & Behavior | ⬜ 설계, 구현 전 |
| M4 | ROS2 / OpenSCENARIO | ⬜ |
| M5 | Repeated evaluation / integrated final validation | ⬜ |

M2-A는 센서 계약·오프라인 측위 기반, M2-B는 실제 GNSS/IMU Shadow, M2-B2는 합성 잡음·Entry Gate(센서 제어 진입 전 기준) 검증이다. M2-C 계열은 실제 센서 폐루프 준비·실행·검증이다.

| M2 내부 checkpoint | 한 줄 설명 |
|---|---|
| C0 | Sensor closed-loop readiness: 실제 실행 전 준비 구현 |
| C1 | 최초 실제 센서 폐루프 및 종료·증거 문제 발견·복구 |
| C2 | N0 정상조건 반복 3/3 |
| C3 | N0 ±0.5m 초기 횡편차 복구 2/2 |
| C4 | N1 synthetic-noise 최초 폐루프 |
| C5 | N1 서로 다른 seed 3/3 반복 |
| C6 | GNSS packet loss → INVALID/ABORT → 실제 안전정지 |

- **N0:** 무잡음 baseline. 좌표·시간·코드 연결을 확인하는 조건.
- **N1:** 낮은 synthetic sensor noise. 현실 장비 정확도를 재현한다고 주장하지 않는다.
- **N2:** 단순 추정기의 한계를 확인하는 stress 조건. Shadow에서 기준 미달 이력이 있고 실제 폐루프는 실행하지 않았다.

예를 들어 `M2-C5 N1`은 **M2의 C5 반복검증을 N1 잡음 조건에서 수행했다**는 뜻이다. `M2-C3 N0 ±0.5m`은 무잡음 조건에서 차량만 경로 중심에서 좌우 0.5m 이동해 출발하고 복구를 확인한 시험이다. 용어의 기준 정의와 seed 의미는 [표기 사전](04_GLOSSARY.md)에 있다.

## 5. 곡선도로와 다음 M3는 어디까지 왔나?

Town04의 완만한 곡선 약127.6m에서 **기존 Route/Controller/Localization을 tuning 없이 사용한 실제 sensor closed-loop 1회가 PASS**했다. 최초 시도는 차량 생성 전 preflight에서 차단됐고, 종방향 역조회 sampling 차이 분석 → 같은 road/lane/s 중심선 비교로 검사 의미 개선 → 별도 실행 PASS 순서다. 최초 FAIL/NOT_RUN은 그대로 보존한다. 더 급한 곡선·반복/N1 곡선·교차로 회전·원형교차로는 미검증이며 M2 COMPLETE는 유지한다. [결과와 이력](CURVE_CHECKPOINT_2026-09-21.md)을 참고한다.

2026-09-21 사용자가 최종 목표를 구체화해 **기존 GNSS+IMU + 전방 RGB + 전·좌·우·후방 Radar**를 기본 M3 설계로 채택했다. 전방 신호·앞차 인식부터 검증하고, 측후방 인식과 Route가 요구하는 인접 1개 차선변경으로 확장한다. ‘대상 없음’과 ‘관측 실패’를 구별한다. **Planned이며 M3 구현·설치·실제 센서 검증은 시작하지 않았다.** 사양·모델·gap 기준은 미정이고 Side RGB/LiDAR는 필요 시 재검토한다.

최종 Core는 직선·곡선 → 앞차 추종/감속/정지 → 신호 → Route-required lane change → 우회전 → moderate traffic → lane change → 좌회전 → 곡선 → 목적지다. 차선변경은 회전을 준비하는 인접 1개 차선 이동이며, 교차로 안에서 도는 Turn과 다르다. 추월·여러 차선 동시 이동은 제외한다. 단일 차선 원형교차로는 Strong Goal(필수 아님), 높은 교통밀도와 복잡한 gap 상호작용은 Stretch다. 이는 면담 후 **사용자의 후속 목표 결정**이지 조교의 공식 요구가 아니다. [M3-A~G와 미정 항목](M3_SCOPE_MULTI_RADAR_2026-09-21.md)을 참고한다.

## 6. GitHub에서는 무엇부터 읽나?

처음에는 저장소의 파일을 클릭해 읽으면 된다. clone·설치·테스트·주행은 지금 팀원의 첫 과제가 아니다.

1. [README](../README.md) — 프로젝트 전체 요약
2. [00_START_HERE](00_START_HERE.md) — 면담 이후 변화와 팀원 브리핑
3. [01_PROJECT_OVERVIEW](01_PROJECT_OVERVIEW.md) — 각 모듈과 정보 흐름
4. [02_PROGRESS_TIMELINE](02_PROGRESS_TIMELINE.md) — 왜 이 순서로 개발했는지
5. [03_CURRENT_STATUS](03_CURRENT_STATUS.md) — 검증/미검증/계획 구분

상세 실험 보고서는 처음부터 전부 읽지 않아도 된다. 수치·실패 원인은 [M2 요약의 단계별 링크](M2_COMPLETE_2026-09-21.md)로 찾고, 용어는 [04](04_GLOSSARY.md), 실행이 필요할 때는 [05](05_HOW_TO_RUN.md), 향후 수정 전 규칙은 [06](06_TEAM_WORKFLOW.md)를 참고한다. GitHub의 경량 결과와 로컬 raw 증거는 다르므로 저장소를 받았다고 모든 실제 시험을 바로 재현할 수 있는 것은 아니다.

## 이 문서를 읽고 나면

다음 질문에 답할 수 있으면 첫 브리핑의 목적을 달성한 것이다.

- 면담 전 M1과 지금의 가장 큰 기술적 차이는 무엇인가?
- 왜 GT를 정상 제어 입력에서 분리했는가?
- M2는 무엇을 검증한 milestone인가?
- M2-C5에서 M2와 C5는 각각 무엇인가?
- N1은 개발단계인가, 시험조건인가?
- 현재 실제 CARLA에서 검증된 것은 어디까지인가?
- 곡선도로는 현재 어떤 상태인가?
- 다음 M3에서는 무엇을 만들 예정인가?
- 더 자세한 실험 결과는 어느 문서에서 확인하는가?
