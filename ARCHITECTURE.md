# M2-A 현재 구현 경계 — 2026-09-16 후속

GNSS/IMU raw 자료형 → 정적 지도 좌표·장착/yaw 변환 → 시간 정합·두 표본 차분 → sensor-derived EgoState가 순수 Python으로 구현됐다. 실제 CARLA 수집/연결은 NOT_RUN이다. GT observer는 별도 평가 자료형·기록 경로로 분리하며 센서 provider가 import하거나 입력받지 않는다.

M2 실제 주행 경로는 향후 **센서 EgoState → Route + fixed cruise MotionTarget → 기존 Controller**인 명시적 test harness로 연결한다. 가짜 앞차/신호 관측이나 WorldState를 만들지 않는다. 그 연결의 오프라인 예만 테스트했고 실제 harness·감독기는 아직 없다. GT 감독 개입은 ABORTED/SUPERVISOR_INTERVENTION으로 남길 설계다. 기존 M1 경로는 수정하지 않았다.

아래 전체 Perception/WorldState/Behavior 구조는 M3 이후 연결 목표다. 지금 Perception/Localization 모두 미구현이라는 이전 표기 중 Localization은 **오프라인 기반 구현 / 실제 센서 미검증**으로 갱신한다. [모듈과 좌표 제약](docs/M2_A_OFFLINE_2026-09-16.md).

---
## 아래는 M2-A 이전 설계 기록


# 현재 구현 경계와 센서 기반 확장 설계 — 2026-09-16

## 실제 구현과 검증 상태

| 구성 | 현재 코드 상태 | 실제 검증 범위 |
|---|---|---|
| Adapter / runner | CARLA 연결·Town02 명시적 준비·자기 차량/센서 관리·기록·정리·복원 구현 | M1 정의 범위 실제 검증 |
| Route / Controller | 경로 투영·목표점과 기하 기반 조향·PI 속도 제어 구현 | 약 90m 거의 직선, 20km/h, ±0.5m 복구까지 |
| WorldState / MotionTarget | CARLA 객체를 노출하지 않는 내부 자료형과 판단→제어 연결 구현 | M1에서 자기 상태는 GT 기반 |
| Behavior | 순항·신호·앞차 제약의 순수 Python 로직과 단위 시험 존재 | 신호·앞차의 실제 CARLA 센서 폐루프는 미검증 |
| RGB / collision sensor | 발표용 촬영과 충돌 관측 구현 | RGB 촬영은 인지 알고리즘 구현을 뜻하지 않음 |
| Perception / Localization | 센서 기반 처리 계층 미구현 | 아래는 새 설계, 실제 검증 없음 |
| ROS2 / ScenarioRunner / ODD | 향후 통합·확장 대상 | 실제 통합 미구현·미검증 |

아래 과거 M0 본문의 “Controller 미구현”, “adapter stub” 등은 당시 상태이며 현재 구현 상태가 아니다. M1의 기존 주행 경로와 평가 함수는 보존한다.

## 새 목표 구조 — 설계이며 아직 구현되지 않음

```mermaid
flowchart LR
    Sensor["CARLA Sensor"] --> Adapter["Adapter · 원시값/좌표 변환"]
    Adapter --> PL["Perception / Localization · 신규 설계"]
    PL --> WS["WorldState"]
    WS --> Behavior["Behavior"]
    Behavior --> MT["MotionTarget"]
    MT --> Controller["Controller"]
    Controller --> Vehicle["Vehicle"]
    Vehicle --> Sensor
    Route["Route · 경로/목표"] --> WS
    GT["Ground Truth · 별도 정답 수집"] --> Eval["Logging / Evaluation"]
    PL --> Eval
    WS --> Eval
    Controller --> Eval
    Scenario["Scenario · 사건/조건"] --> Env["CARLA 환경"]
```

이 도식 전체가 구현·검증됐다는 뜻이 아니다. 기존 모듈의 M1 검증 범위는 위 표와 [M1 보고서](docs/M1_FINAL_VALIDATION_2026-09-15.md)로 한정한다. 현재 M1의 GT 기반 Adapter → WorldState 실행 경로는 과거 기준선으로 계속 보존한다.

### 모듈 책임과 정보 경계

- **Adapter:** CARLA 객체·센서 콜백을 내부 값으로 변환한다. CARLA 객체를 Perception/Behavior/Controller에 전달하지 않는다. 시뮬레이션 frame·측정 시각·source·validity(유효성)를 유지한다.
- **Localization:** 센서로 자기 위치·속도·방향을 추정한다. **Perception:** 센서로 신호·전방 대상과 관측 유효성을 구성한다. 두 출력은 WorldState 조립 단계에서 만난다.
- **WorldState:** 원시 이미지/점군 전체가 아니라 판단에 필요한 상태를 담는다. 대상 없음과 관측 실패를 구분한다. 구체 자료형 추가는 아직 초안이다.
- **Behavior → MotionTarget → Controller:** 기존 책임과 단위를 유지한다. GT를 센서 출력으로 표시해 넣거나 결측 시 몰래 GT로 대체하지 않는다.
- **Route:** 어디를 따라갈지 정의한다. 정적 지도 기반 Route 사용과 센서 기반 자기 상태는 구분한다. 지도·정지선·초기 정렬 정보의 허용 범위는 M2 계약에서 명시적으로 결정한다.
- **Scenario:** 신호 변화·앞차 행동·날씨·초기 조건 등 사건을 제어한다. 미래 사건 시각, 앞차의 예정 제동, 숨겨진 객체 정답을 Behavior 입력으로 전달하지 않는다. Scenario의 전체 계획은 실행 기록과 사후 평가에만 사용한다.
- **GT 평가 경로:** 참 위치·속도·객체·신호 상태는 센서 추정값과 비교하는 독립 경로로 보낸다. 센서 패킷에 포함된 simulator world transform이나 semantic 정답도 측위/인지 입력에 무심코 섞지 않는다. 시험 감독용 GT 중단 장치를 허용한다면 차량 자율 판단과 분리해 기록한다.
- **시간과 좌표:** tick(시뮬레이션 한 단계) 주체는 하나다. 내부 단위 m·m/s·s·rad, 좌표 변환 책임과 센서 장착 위치를 명시한다. 다중 센서의 원래 측정 시각을 지우고 최신 frame으로 다시 붙여 유효성을 위장하지 않는다.

현재 Controller의 입력 시각/frame 계약과 지연된 센서 관측을 연결하는 방식은 미결정이다. 이를 이유 없이 완화하지 않고, 상태 추정 시각과 원 측정 provenance(출처 이력)를 함께 보존하는 설계를 먼저 검토한다.

ROS2는 이후 통신 계층으로 붙인다. OpenSCENARIO/ScenarioRunner는 Scenario 실행 수단이며 판단 알고리즘의 정답 공급자가 아니다. 센서 후보 비교와 필드 초안은 [M2 센서 계약](docs/M2_SENSOR_CONTRACT_PLAN.md)을 따른다.

---

# M0 당시 논리 구조 — 과거 원문 보존

아래의 구현/미구현 표기는 M0 시점의 기록이다. 현재 상태는 위 9/16 표를 따른다.


# 논리 구조와 M0 구현 경계

2026-09-12 검증 추가: Windows CARLA↔WSL Python 경계의 진단 스크립트 차량 제어·RGB 스트림은 실제 검증됨(docs/D1_1C_RESULT.md). 본체 Adapter→Planner→Controller 폐루프와 ROS2/SR는 이 결과에 포함되지 않는다.

현재 적용 (2026-09-10): 기본 추진 방향 A: CARLA + Python 직접 구현 + ROS2 + OpenSCENARIO. 목표와 스택 방향을 선택한 것이며 호환 버전·OS·설치 방식이나 실제 통합 성공을 확정한 것은 아니다.
아래 흐름은 직접 구현 중심 A 방향의 설계로 유지한다. M0 자료형/핵심 로직과 외부 연결 경계를 보존한다. ROS2 통신과 OpenSCENARIO 실행의 구체 연결은 후속 호환성 조사/실제 검증 대상이다. 초기 Ground Truth와 최종 센서 인식 범위 판단을 분리한다. 미채택 B/Autoware용 연결을 구현했다고 주장하지 않는다.

Scenario Manager → CARLA 환경 준비 및 실행 수명 관리

CARLA Adapter → Ego State Provider / Ground Truth Observation Provider

Route Provider → 미리 정한 waypoint(경로를 구성하는 목표점) 경로

Ego State + Observations + Route → World State Assembler → Behavior Planner → Motion Target → Controller → Safety Guard → CARLA Adapter → 차량 제어

Logger / Evaluator는 각 단계의 상태·명령·사건·결과를 기록한다.

## 역할과 실제 구현

발표 도식의 배지·선 표기는 [발표 자료 기록 방침](docs/PRESENTATION_EVIDENCE_PLAN.md)을 따른다. 아래 M0 구현 경계와 별도1A 진단 adapter를 구분하고, WorldState 자료형 구현을 실제 Assembler 완성으로 표시하지 않는다. ROS2/SR와 본체 제어 연결은 실제 검증 전까지 설계 표기다.

| 모듈 | 역할 | M0 |
|---|---|---|
| Scenario Manager | 설정, 서버 수명, 생성/정리, tick 책임 | 계획 |
| Adapter / providers | CARLA 객체를 자료형으로 변환, 자기 상태와 주변 관측 분리 | Protocol과 명시적 NotImplementedError |
| Route Provider | 검증 경로 제공 | RouteProgress 자료형만 |
| World State Assembler | frame/시간/유효성 맞춰 상태 조합 | WorldState 자료형만 |
| Behavior Planner | 모든 속도 제약을 함께 반영 | 작은 순수 함수 decide |
| Controller | 목표를 steer/throttle/brake로 변환 | 미구현, Pure Pursuit/PID 제안 |
| Safety Guard | 명령 범위·지연·누락 대응 | ControlCommand 범위 검사만, 실행 계층 미구현 |
| Logger / Evaluator | 실제 실행 기록과 성공 판정 | 기본 수치 함수만, 주행 logger 미구현 |

Pure Pursuit는 앞쪽 경로점을 향해 조향하는 방법, PID는 속도 오차와 그 누적/변화를 사용하는 제어기다. 이번에는 둘 다 구현하지 않았다. 작은 모듈에서 시작하고 독립 서비스나 ROS2 node를 과도하게 만들지 않는다.

## 자료형과 단위

`types.py`의 frozen dataclass는 필드 이름을 명시하고 생성 후 수정하지 않는 데이터 묶음이다. Stamp는 source, timestamp_s, frame, valid를 담는다. 입력 source는 ground_truth/sensor/mock, 계산 출력은 derived다. 각 입력의 원래 Stamp는 WorldState 안에 보존한다.

- EgoState: Point 위치, 양의 전진 speed_mps, yaw_rad, Stamp.
- LeadVehicleObservation: exists, on_route, 범퍼 간 경로 거리 gap_m, lead-ego 상대속도, Stamp. 존재하지 않으면 거리/상대속도 None이고 on_route=false. 관측 실패는 valid=false.
- TrafficSignalObservation: relevant, 상태, ego 앞 범퍼~정지 경계 거리, Stamp. 통과한 경계는 음수. 기둥까지의 거리가 아니다.
- RouteProgress: 다음 목표점, [0,1] 진행률, finished, Stamp. 완료 주장은 progress=1과 일치해야 한다.
- WorldState: 위 네 입력과 조합 시각. 경로 원본은 향후 Route Provider가 보관한다.
- MotionTarget: 목표점, 목표 속도, 즉시 0 속도 여부, 대표 Behavior, 모든 판단 이유, Stamp.
- ControlCommand: steer [-1,1], throttle/brake [0,1], Stamp. 양의 throttle/brake 동시 요청은 거부한다.

내부 거리 m, 속도 m/s, 시간 s, 각도 rad. 경로 지도 좌표는 오른손 기준 x/y 수평·z 위쪽, yaw는 +x에서 +y 방향 양수. 차량 기준 x 전방/y 좌측/z 위. CARLA 좌표로부터 초기 제안 변환은 y 부호 반전, yaw 부호 반전 및 degree→rad다. 조향 부호도 adapter에서 변환한다. 실제 지도 원점 및 ROS frame_id/TF(좌표계 간 변환 정보)는 M1/M2에서 검증하고 고정한다. 현재 변환은 문서 설계이며 실행 검증되지 않았다.

## 판단 함수의 한계

0.5 s 초과 지연, 미래 시각/frame, 유효성 실패, 필수 수치 누락은 EMERGENCY_STOP 목표를 만든다. 관측 유효성 검사 후 FINISHED는 0 속도다. 일반/앞 차량/신호 속도 상한을 계산해 최소값을 선택한다. 대표 Behavior는 최소 상한에 해당하고 reasons는 모든 제약을 보존한다. 동률은 목록 순서대로 선택하므로 대표 이름만으로 활성 제약을 해석하지 않는다.

초기 정책 상수: 정지 간격 3 m, 시간 간격 1.5 s, 정지선 여유 2 m, 계산용 감속 2 m/s². 모두 mock 검증용 제안이며 합격 기준/실제 제동 성능이 아니다. 신호의 sqrt(2*a*거리) 상한과 단순 추종 상한은 동역학·지연·제어기 튜닝을 대신하지 않는다. 노란불은 보수적 정지 제약으로 취급한다. 갑작스러운 장애물에 대한 실차 안전은 주장하지 않는다.

가장 가까운 actor를 단순 전방 대상으로 선택하지 않는다. 같은 차로/경로와 진행 방향, 차량 크기를 적용하는 선택 로직은 M1 이후 adapter/provider 책임이다. Ground Truth는 시뮬레이터가 알려 주는 정답 정보로 센서 인식이 아니다. 인식 확장 시 같은 관측 인터페이스에 sensor source를 공급한다. 날씨만 바꾼 Ground Truth 시험으로 악천후 인식 강건성을 주장하지 않는다.

ROS2는 이 핵심을 감싸는 통신 계층으로 추가하고 직접 연결 기준 버전을 보존한다. 실제 컴퓨터 시간과 시뮬레이션 시간을 혼합하지 않는다. tick 주체는 연결 방식 확정 시 하나로 정한다.
