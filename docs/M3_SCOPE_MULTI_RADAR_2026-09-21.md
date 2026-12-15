# M3 설계 변경 — RGB + Multi-Radar / Route-driven lane change

기준: 2026-09-21 KST, 검토 시작 코드 `5510e41623f5b45f8ba08700232763c024642f16`.
**사용자가 채택한 목표·센서 방향을 기록하는 설계 문서다. M3 구현·설치·실제 센서 검증은 NOT_RUN이다.**

## 1. 사실 / 결정 / 후보

| 구분 | 내용 |
|---|---|
| 검증된 사실 | M0/M1/M2 완료. Town04 mild curve sensor closed-loop는 별도 실제 1회 PASS. |
| 이번 사용자 결정 | 도시형 통합 Route를 Core 목표로 확장. Route 수행에 필요한 인접 1개 차선 이동 포함. 전방 RGB + 전·좌·우·후방 Radar를 기본 환경 센서 방향으로 채택. |
| 후속 설계안 | 아래 관계형 관측 계약, Behavior 상태 표현, maneuver 경로 생성 연결과 단계별 검증. 실제 API/enum은 아직 확정하지 않음. |
| 미정 | 모델·장착/센서 사양·association 방식·시간/거리 기준·교통량·반복 횟수. |

이 결정은 9/16 조교 면담의 직접 요구사항이 아니라 **면담 이후 사용자가 구체화한 프로젝트 목표**다. 이전 전방 신호/앞차 중심 설계를 확장하며, M2 완료 조건이나 과거 FAIL/PASS를 소급 변경하지 않는다. [M2 완료](M2_COMPLETE_2026-09-21.md), [곡선 checkpoint](CURVE_CHECKPOINT_2026-09-21.md), [9/16 당시 로드맵](ROADMAP_SENSOR_FIRST_2026-09-16.md)을 보존한다.

## 2. 최종 목표와 제외 범위

**Core — 최종 통합 목표, 아직 미구현**

START → 직선 → 완만한 곡선 → 앞차 추종/감속/정지 → RED 정지/GREEN 재출발 → Route-required lane change → 우회전 → moderate traffic → Route-required lane change → 좌회전 → 곡선 → 종점 정지.

- Lane change: 우회전/좌회전 등 Route 수행에 필요한 **인접 1개 차선 이동**. 예: 1→2, 2→1. 차선 번호는 시나리오 설명이며 CARLA lane_id의 부호/번호와 동일시하지 않는다.
- Turn: 교차로 안에서 Route가 요구하는 좌/우 방향으로 진행. Lane change와 다른 maneuver(주행 동작)다.
- 기본 범위 제외: 추월/추월 후 복귀, 한 번에 여러 차선 이동, 공격적인 gap acceptance(진입 간격 승인), 자유로운 전술적 차선 선택.

**Strong Goal — 필수 성공 조건 아님:** 단일 차선 roundabout, 양보·진입·지정 출구 이탈. 최종 통합 시나리오 후보로 보존한다.

**Stretch:** 높은 교통밀도, 여러 차량의 복잡한 동시 간격 상호작용, 복잡한 roundabout. 기존 Level 3-like ODD/Takeover/Fallback도 별도 Stretch로 유지하며 Autoware는 핵심안 밖이다.

Moderate traffic은 화면에 여러 NPC가 존재할 수 있지만 ego의 주요 판단 관계를 current-lane lead, target-lane front/rear, 필요한 adjacent vehicle, relevant signal로 제한한다. 정확한 밀도·배치는 미정이다. 센서가 본 충돌 후보를 단순히 슬롯 수 제한 때문에 무시해서는 안 되며, 관계가 모호하거나 지원 범위를 넘으면 진행 허가 대신 WAIT/보호 경로로 다룬다. 보행자·교차 교통 등 복잡한 동시 상호작용은 첫 시나리오에서 통제하고, 회전에 필요한 충돌/양보 관계는 회전 단계 진입 전에 별도 정의한다.

## 3. 채택한 기본 센서 방향 — Planned

기존 GNSS + IMU는 유지한다. 새 환경 센서는 **Front RGB Camera 1개 + Front/Left/Right/Rear Radar 각 1개**다. 아직 actor를 생성하거나 실제 수신 범위를 확인하지 않았다.

| 입력 | 역할 | 아직 보장하지 않는 것 |
|---|---|---|
| Front RGB | 신호 검출/색상, 전방 차량·객체의 의미 식별: What is it? | 측후방 객체의 영상 분류, 모든 조명에서의 검출 |
| Front Radar | 현재 차선 앞차 후보의 거리·시선 방향 상대속도 | 반사점이 곧 차량/범퍼 간격이라는 가정 |
| Left/Right Radar | 인접/목표 차선의 옆·앞·뒤 후보와 차선변경 경로의 점유 | 한 센서만으로 목표 차선 전체 관측 |
| Rear Radar | 뒤에서 접근하는 후보의 거리·접근 속도 측정 근거 | 단일 radial velocity가 완전한 경로 방향 속도라는 가정 |
| 정적 Route/Map + sensor EgoState | 현재/인접/목표 차선과 upcoming maneuver 관련성 | 동적 GT 객체 위치/속도로 lane association 대체 |

RGB-only로 최종 목표를 충족하려면 단안 거리 추정·추적·측후방 다중 카메라 처리가 커진다. RGB + Multi-Radar는 의미 식별과 거리/운동 측정을 나누면서 센서 융합, 좌표 변환, 시간 정합, 객체 연결, Route-aware 선택과 간격 승인을 직접 구현·설명할 수 있다는 설계 이유로 채택했다. 단 실제 구현 난이도나 학기 내 완성을 이미 검증한 것은 아니다.

Radar 반사점은 객체 목록이 아니다. 여러 Radar의 겹치는 측정은 중복 제거/연결이 필요하고, 측면에서 얻는 radial velocity(시선 방향 속도)는 종방향 접근속도를 충분히 설명하지 못할 수 있다. 장착 변환·sensor-derived ego motion·시간 변화와 관측 방향을 고려해야 한다. 정지한 차량도 장애물이므로 정적 반사점을 일괄 제거하지 않는다. 정적 지도만으로 동적 대상의 차선 소속이 자동 확정되는 것도 아니다.

Side RGB는 필수가 아니다. Radar의 target-lane association/사각지대 문제가 실제 Shadow에서 확인될 때 추가 후보로 검토한다. LiDAR도 핵심안에서 제외하되 필요 시 재검토한다. 관측하지 못한 공간을 '빈 gap'으로 처리하지 않는다.

기술 의미 참고: [CARLA 센서 API](https://carla.readthedocs.io/en/0.9.16/ref_sensors/), [0.9.16 Radar 상대속도 구현](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L179). 이 문서 작업에서 새 센서 실험은 하지 않았다.

## 4. Perception 계약과 WorldState 확장안

현재 [types.py](../src/autonomy/types.py)에는 EgoState, LeadVehicleObservation, TrafficSignalObservation, RouteProgress, WorldState, MotionTarget이 있다. 기존 lead의 gap_m은 ego 앞 범퍼~앞차 뒤 범퍼의 경로상 간격이며 relative_speed_mps는 대상 속도−ego 속도다. 신호 거리는 신호등 기둥이 아니라 정지 경계까지다. 이 의미를 유지한다.

`AdjacentVehicleObservation`은 **제안 이름**이며 다음 최소 관계를 검토한다.

| 정보 후보 | 의미 |
|---|---|
| exists | 유효한 관측에서 대상 존재 여부. 미검출과 관측 실패 구분 |
| side / lane_relation | LEFT/RIGHT 및 CURRENT/ADJACENT/TARGET 관계. 정적 lane 식별 근거 포함 |
| ahead / behind / alongside | 앞·뒤·옆 관계. 나란히 있는 차량을 front/rear 선택에서 누락하지 않음 |
| longitudinal_gap_m | 앞 대상: ego 앞~대상 뒤, 뒤 대상: 대상 앞~ego 뒤의 비음수 간격. 관계 필드로 방향 구분; 겹침은 별도 점유/보호 근거 |
| relative_speed_mps | 해당 차선 진행 방향에서 대상−ego. rear에서 양수면 뒤차가 더 빨라 접근할 수 있음 |
| stamp / measurement origins | 기존 Source/시뮬레이션 timestamp/frame/validity, 사용한 각 센서 원 측정 근거 |
| invalid reason / coverage | 연결 모호성·사각·누락·지연 등을 구분하는 최소 근거 |

범용 다중 객체 프레임워크를 미리 만들지 않는다. 센서 간/연속 frame의 최소 객체 연결과 행동에 필요한 최근접 관계 선택만 설계한다. `stamp.source=DERIVED`만으로 센서 출처가 증명되지 않으므로 원 SENSOR 측정 계보를 남긴다.

WorldState의 **개념 구조**는 다음과 같다. 현재 코드가 이 구조를 구현했다는 뜻은 아니다.

```text
EgoState
Current lane: lead
Left adjacent lane: nearest front / nearest rear / alongside occupancy
Right adjacent lane: nearest front / nearest rear / alongside occupancy
Relevant traffic signal
Route context: current lane / target lane / upcoming maneuver / remaining distance
Observation validity, coverage, original sensor timestamps/frames
```

여러 detector의 원 출력은 Perception/Fusion 계층에서 정리한다. WorldState 조립 단계는 단위·좌표·source·timestamp/frame 정합을 확인하고, Behavior는 관계형 입력만 받는다. 입력 없음/UNKNOWN을 유효한 '대상 없음'으로 만들지 않는다. 영상 지연은 실제 원 측정 시각으로 다루며 최신 frame 재라벨링을 금지한다. GNSS/IMU의 기존 계약은 유지하고 환경 센서의 허용 지연은 Shadow 근거로 별도 고정한다.

## 5. 정보 경계

```mermaid
flowchart TD
    S["Planned: Front RGB + Front/Left/Right/Rear Radar"] -.-> P["Perception / Fusion / lane-relative selection"]
    L["Existing: GNSS + IMU Localization"] --> E[Sensor EgoState]
    E -.-> P
    Map[Static Route / Map] -.-> P
    P -.-> W[WorldState]
    E -.-> W
    Map -.-> W
    W -.-> B[Behavior / maneuver permission]
    B -.-> T[Planned maneuver path / MotionTarget]
    T -.-> C[Existing Controller]
    GT[Ground Truth] --> Eval[Independent Evaluation]
```

GT는 실제 객체 위치·상대거리·신호 상태·차선변경 성공·정지 위치·충돌의 **평가**에 사용하며 Behavior/Fusion/경로 생성의 동적 입력으로 쓰지 않는다. 센서 metadata에 포함된 실제 world transform이나 객체 ID도 GT 우회 입력으로 사용하지 않는다. 장착은 정적 transform, ego pose는 sensor-derived 값이다. 기존 GT 감독을 유지한다면 중단만 요청하며, 개입한 실행은 정상 자율주행 성공으로 인정하지 않는다.

Route는 목적지·차선 연결·필요한 maneuver를 정의하고 Scenario는 NPC/신호 변화·초기조건을 설정한다. 미래 신호 전환 시각·NPC 정답 궤적·향후 gap은 Behavior에 전달하지 않는다. 정적 신호-차선/정지 경계 정보 활용 방식은 명시적으로 설계하며 현재 신호색을 GT에서 가져오지 않는다.

## 6. Behavior / lane-change 승인 제안

현재 [behavior.py](../src/autonomy/behavior.py)는 순항·앞차·신호 제한의 최소 속도를 선택하고 모든 reasons를 남긴다. CRUISE/FOLLOW/STOP_SIGNAL/EMERGENCY_STOP/FINISHED가 있지만 실제 주변 센서 연결·lane change·turn은 미구현이다.

검토할 개념 의도: PREPARE_LANE_CHANGE_LEFT/RIGHT, LANE_CHANGE_LEFT/RIGHT, TURN_LEFT/RIGHT. 대안은 기존 종방향 Behavior를 유지하고 별도 `maneuver kind + direction + phase(WAIT/EXECUTING/COMPLETE)`를 두는 것이다. 신호 대기와 차선변경 준비를 동시에 표현할 수 있어 상태 조합 폭증을 줄이는 **후자 쪽을 우선 검토**하되 정확한 enum/state machine은 미정이다.

원칙: Safety/INVALID/ABORT > immediate collision constraint > signal constraint > lead/surrounding constraint > Route maneuver requirement > CRUISE. 이는 충돌하는 목표에서 안전 제약을 우선한다는 뜻이며, 하나의 Behavior 이름만 고르고 나머지 제약을 버리는 구조가 아니다. 실제 목표속도는 활성 제한의 최솟값, 경로는 승인된 maneuver와 충돌 제약을 함께 만족해야 한다.

| 상황 | 예정 판단 |
|---|---|
| RED + 앞차 | 신호와 앞차 제한 모두 유지 |
| GREEN + 정지 앞차 | FOLLOW / 앞차 간격 정지 |
| 우회전 준비 + 오른쪽 뒤차 급접근 | 차선변경 WAIT, 현재 차선의 신호/앞차 제약 유지 |
| 유효한 gap 확보 + Route 요구 | 차선변경 승인 가능, 실행 중 계속 주변 관측 |

차선변경 승인 조건 후보는 모두 필요하다: Route 요구, 같은 진행 방향의 목표 인접 차선 존재, front/rear gap 충분, rear closing speed 허용, 옆/이동 경로 점유 없음, 차선변경 금지 구역 아님, maneuver까지 거리 충분, 필요한 관측의 유효성과 범위 확보. 뒤차 TTC(time-to-collision, 현재 상대운동을 유지할 때 접촉까지 시간)는 후보 진단이며 거리·실행시간·점유를 대신하는 단독 기준으로 쓰지 않는다. 수치는 고정하지 않았다.

gap 미확보 시 늦게 무리한 차선변경을 강행하지 않는다. 필요한 차선변경을 놓친 경우의 안전 대기/중단 정책, 실행 중 gap 소실·관측 invalid 시 감속/유지/중단 정책은 **M3-F 진입 전 필수 설계**다. M2의 직선에서 검증한 고정 steer0/brake1을 측방 이동 중에도 항상 안전하다고 가정하지 않는다.

## 7. Lane change와 turn의 경로 연결

현재 [Route](../src/autonomy/route.py)는 정적 polyline 투영이고 [MotionTarget](../src/autonomy/types.py)은 목표점/속도다. 차선변경 전환 궤적·교차로 회전 경로를 자동으로 생성하는 기능은 없다. enum을 추가하는 것만으로 차선변경이 구현되지는 않는다.

M3-F 전에는 현재/목표 차로 중심선과 승인된 maneuver를 연속적인 추종 경로로 바꾸는 최소 계획 계층을 설계해야 한다. 종점/신호 임시정지/차선변경 완료를 구분하고 투영 연속성·차량 footprint·경로 곡률을 오프라인으로 검토한다. 기존 Controller/Localization/Route tracking은 재사용 우선이며 새 maneuver 경로 연결은 별도 승인·검증한다. 이전 곡선 1회 PASS는 차선변경·급한 교차로 회전 검증을 대체하지 않는다.

## 8. M3-A~G와 이후 로드맵 — 모두 계획

| 단계 | 범위 | 다음 단계 전 확인할 것 |
|---|---|---|
| M3-A | Observation / lane-relative WorldState / validity / 시간 정합의 오프라인 기반 | 부재·실패 구분, 앞/뒤 gap·속도 부호, 단위, 원 센서 시각/출처, GT 격리 |
| M3-B | Front RGB + Front Radar actual Shadow | 신호·앞차 의미 연결, 측정 오차/누락/지연·관측범위; 전방 폐루프 기준 고정 |
| M3-C | 신호 폐루프 | Green approach, Red stop, Red→Green restart |
| M3-D | 앞차 폐루프 | 느린 앞차 추종, 감속/정지, gap 유지 |
| M3-E | Left/Right/Rear Multi-Radar 인접 차선 Shadow | target front/rear/alongside, 중복/잘못된 차선 연결, 접근속도·사각·지연, lane-change 기준 고정 |
| M3-F | Route-driven lane change | 인접 1→2 / 2→1, WAIT→승인→완료, 경로/실행 중 보호정책 검증 |
| M3-G | 신호·앞차·차선변경 결합 및 반복 | 상충 제약, gap 대기, 실패 보존과 조건별 반복성 |

전방 Behavior와 측후방 인식을 동시에 구현하지 않는다. M3-A/B에서는 전방 계약/측정의 결정을 먼저 하고, 측후방 gap/사양은 **M3-E Shadow 자료까지 확인한 뒤 M3-F 실제 시험 전에 고정**한다. 같은 평가 결과에 기준을 맞추지 않도록 설계용 데이터와 이후 평가 실행을 분리한다.

좌/우회전은 최종 Core이며 lane change 안정화 이후 별도의 intersection-turn validation 단계로 연결한다(M3-G 이후, M5 통합 전에 기능별 검증; 세부 번호 미정). 신호 준수·정지 경계·교차 교통 양보·회전 경로/점유를 검토해야 하며 M3 초기에 동시에 구현하지 않는다. Roundabout은 그 이후 Strong Goal 후보다.

M4는 기존 ROS2 통신 모듈화 → 호환 ScenarioRunner/OpenSCENARIO 최소 실제 시나리오 연결 방향을 유지한다. 기능별 순수 Python 검증 이후 통합하며, 통신 도입만으로 기능 검증을 대체하지 않는다.

M5는 두 층으로 구성한다.

1. 기능별 반복 정량평가: curve tracking, red/green, lead follow/braking/stopping, lane change 양방향, left/right turn. 인지 오차, 지연, gap, 정지선/차선 준수, 충돌, 추종·종료·lifecycle을 분리한다.
2. 최종 integrated Route: 직선 → 곡선 → 앞차 → 신호 → 차선변경 → 회전 → moderate traffic → 목적지. Core 목표 경로의 기능별 검증을 선행하고, 최종 시연에서 미실행 구간은 명시한다. Roundabout은 여유가 있을 때만 추가한다.

## 9. 아직 미정 / 다음 작업

vehicle detector 모델, 직접 ML training 여부, RGB 해상도/FOV, Radar FOV/range/장착 및 겹침 범위, Radar-camera association 알고리즘, 허용 latency, gap/TTC 임계값, 정확한 traffic density, 시나리오 반복 횟수, roundabout 방식은 미정이다. 측후방 radial 측정의 관측 가능성·위험 관계 구분은 실제 Shadow로 확인한다. 특정 모델·값을 이번 결과 없이 확정하지 않는다.

**다음 실제 구현 작업 하나:** M3-A의 lane-relative Observation/WorldState 계약과 부재·실패·시간·출처·앞뒤 거리/속도 부호를 검증하는 오프라인 테스트 기반을 구현한다. 이는 후속 승인 후 작업이며 **이번 변경은 Markdown 설계/로드맵만**이다. CARLA/API/센서 생성/코드/설치/학습/테스트/WSL/ROS2/OpenSCENARIO/Notion 실행은 하지 않았다.
