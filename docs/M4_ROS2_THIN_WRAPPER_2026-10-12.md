# M4 ROS2 Thin Wrapper — 최소 구현 및 오프라인 검증

**완료:** 기존 코어 자료형의 엄격한 메시지 변환, 프레임 결합·시간 감시·오류 정지 Adapter, 선택적 rclpy Node 구현. 핵심 **30 PASS / FAIL0 / ERROR0 / exit0**. **실제 ROS2/DDS 왕복 NOT_RUN, CARLA–ROS2 통합 NOT_RUN.** M4 전체 완료가 아니다.

## 1. 로컬 환경 확인

- Windows 작업 Python `D:/CARLA/client-check/Scripts/python.exe`: Python3.12.14, `rclpy/std_msgs/rosgraph_msgs` 모듈 없음. 현재 PATH에 `ros2` 없음, ROS_DISTRO/AMENT_PREFIX_PATH/COLCON_PREFIX_PATH 없음.
- C:/dev/ros2, C:/opt/ros, D:/ros2는 존재하지 않음. 다른 임의 설치 경로까지 전수 조사한 것은 아니다.
- WSL 등록 `Ubuntu-22.04`, WSL2. 처음에는 Stopped. 제한 환경 목록 조회 E_ACCESSDENIED 후 승인된 읽기 조회 성공. 배포판을 읽기 점검하기 위해 시작했으며 내부 `command -v ros2`, `/opt/ros/*` 모두 결과 없음, Python3의 rclpy 모듈 검색 None. 패키지·전역 환경 변경 없음.
- 따라서 **확인한 Windows/WSL 환경에서 ROS2 사용 불가**. 새 설치는 수행하지 않았다. 근거 `results/analysis/2026-10-12-m4-ros2-thin-wrapper/environment.json`.

## 2. 구조와 계약

```text
GNSS/IMU → 기존 SensorEgoProvider → EgoState
                               ↓ 기존 관측·경로와 조합 (합성 안전 공간 생성 금지)
WorldState → encode → std_msgs/String world_state → decode
시뮬레이션 단일 tick 소유자 → SimulationClock → simulation_clock
                               ↓ 동일 frame/time 결합
ThinCore → 기존 decide → MotionTarget → 기존 Baseline Controller.step
                               ↓
motion_target / control_command / status publish
                               ↓
현재 실제 차량 Adapter 연결 없음 (actuator_bound=false)
```

위 통신 실선은 **코드 구현·합성/대역 검사** 수준이다. DDS 전송 및 실제 CARLA 연결은 NOT_RUN이다. 실제 센서 인지의 성능을 검증한 도식이 아니다.

`std_msgs/msg/String` 안에 버전 명시 JSON을 넣는 최소 프로토콜이다. 새 IDL 패키지 빌드 없이 기존 nullable 값·열거형·정수 frame·double 시각을 그대로 왕복한다. 전문 ROS 메시지 표준이나 범용 프레임워크로 규정하지 않는다. 향후 typed message 전환은 별도 범위다.

| 기존 자료형 | 전달하는 데이터 |
|---|---|
| EgoState | position x/y/z(m), speed(m/s), yaw(rad), Stamp 전체. roll/pitch를 새로 만들어 넣지 않음 |
| WorldState | EgoState+lead/signal/route와 각각의 Stamp. Ego만 받고 앞차 없음·GREEN·CLEAR를 채우지 않음 |
| MotionTarget | target Point 또는 null, speed, stop_required, behavior, reasons, Stamp. 전체 경로는 기존 Route 책임이며 여기는 현 제어 목표점 |
| ControlCommand | steer/throttle/brake 정규화 값 및 Stamp. 동시 가속·제동 및 범위 위반 거부 |
| SimulationClock | tick 소유자의 simulation timestamp_s/frame. WorldState 자신의 시각으로 freshness를 판정하지 않음 |

공통 envelope는 schema=`autonomy.thin.v1`, coordinates=`project_right_handed_m_rad_left_positive_steer`, session, synthetic, kind, payload. 프로젝트 오른손 좌표·좌회전 양수 steer를 보존하고 CARLA 부호/TF/ENU 변환을 하지 않는다. session이 다르거나 synthetic 구분이 다르면 거부한다. 이것은 우발적인 실행 혼용 방지이며 발행자 신원 인증은 아니다. 실제 센서 producer의 신뢰·출처 보장은 기존 Adapter 책임이다.

## 3. 구현 파일·안전 경계

- `src/autonomy/ros2_contract.py`: `encode/decode`. 기존 dataclass 필드/타입 재사용, 필드 누락·추가/중복 JSON key/NaN·Infinity/잘못된 bool·enum/좌표·세션 불일치 거부. invalid Stamp를 valid로 복구하지 않는다.
- `src/autonomy/adapters/ros2_thin.py`: `ThinCore.step`, `MessageBridge.receive/poll/wire_result`. 기본 SENSOR/DERIVED 허용, GT 거부. MOCK은 명시적 synthetic 모드만 허용. lead 기본 활성 그대로; 범위 누락은 기존 Behavior가 정지한다.
- `src/autonomy/adapters/ros2_node.py`: `create_node/main`. ROS import 지연으로 일반 코어·검사는 ROS 없이 실행. 입력 2개, 출력 3개. QoS(메시지 전달 정책)는 RELIABLE/KEEP_LAST1/VOLATILE, 기본 단일 executor. tick을 생성하거나 CARLA Client를 만들지 않는다. [공식 Node 예제](https://github.com/ros2/examples/blob/humble/rclpy/topics/minimal_publisher/examples_rclpy_minimal_publisher/publisher_member_function.py), [rclpy QoS 정의](https://github.com/ros2/rclpy/blob/humble/rclpy/rclpy/qos.py)를 확인했다.
- `tests/test_ros2_thin.py`: 아래 경계 검사. 기존 테스트·코어·M3 코드 수정 없음.

Ego와 World의 frame/time은 독립 SimulationClock과 정확히 일치해야 한다. 다른 관측의 freshness는 기존 BehaviorConfig.max_age_s=.5를 그대로 재사용하고 미래 frame/time은 차단한다. Controller 내부 target freshness .1 및 기존 검사를 그대로 수행한다. 이 통신 계층이 기존 producer의 더 엄격한 센서 freshness를 완화하는 것이 아니다.

최초 dt=.05s, 이후 실제 simulation 시각 차를 사용한다. frame+1 및 .001≤dt≤.2를 요구하며, 누락/역행/재생은 자동 따라잡기하지 않고 정지한다. QoS depth1로 frame이 빠지는 경우도 성능을 위해 감추지 않고 차단한다. 상대적인 양자화 없이 Python float·int를 보존한다.

ROS callback 순서 차이는 최신 clock/world 한 쌍으로 결합한다. 첫 입력 전 WAITING_INPUT은 invalid/full brake이며 discovery 대기를 허용한다. 첫 입력 이후 또는 마지막 정상 결합 후 **단조 증가 벽시계 .2초 초과**면 MISSING_OR_TIMEOUT으로 정지 고정한다. .05초 timer가 확인하므로 실제 통지 지연은 executor 일정에 영향을 받으며 hard real-time 보장은 아니다. 시뮬레이션 시간이 멈춰도 통신 소실을 검출하고 OS 시각을 센서 시각으로 대체하지 않는다.

오류 시 throttle0/brake1, target stop_required, stamp.valid=false와 원인을 발행하고 PI 상태를 폐기한다. 같은 세션에서 정상 자료가 다시 와도 자동 재개하지 않는다. 이 명령은 **긴급정지 의도와 오류 통지**이며 정상 주행 명령으로 적용하면 안 된다. 수신측은 자체 watchdog·validity·current frame 검사 후 기존 안전 정지 경로를 호출해야 한다. 노드 사망/통신 단절이면 stop 메시지 자체가 전달되지 않을 수 있으므로 수신측 감시는 필수다.

**기존 Safety Guard, M3 fresh GREEN2/신호 관련성/곡률·종점 cap/차체 감독은 이 최소 Node로 이식되지 않았다.** 해당 로직과 실제 actuator는 건드리지 않았고 연결도 열지 않았다. 향후 실제 연결은 이 감독과 속도제약의 순서 및 stop 경로를 유지한 별도 통합이 전제다. Node의 정상 `CORE_OUTPUT_ONLY`는 차량 적용 승인이나 M3 운영 준비 판정이 아니다.

## 4. 검증 결과와 재현

- 첫 신규 검사14 PASS. 코드 검토에서 ROS discovery 대기와 통신 소실의 구분을 확인하고, 시작 대기 및 SensorEgoProvider→wire→core 검사를 보강했다. 실패를 숨기거나 기존 기준을 수정한 이력 없음.
- 최종: 신규16 + 기존 Behavior11 + 기존 Controller 핵심3 = **30 PASS, FAIL0, ERROR0, SKIP0, exit0**.
- 정상 codec 손실 없음, 잘못된 frame/time/source/validity·GT·기본 MOCK·세션 혼입 차단, stale/future/누락/중복/역행·clock정지 처리, 초기 대기, 정상 신호/앞차/종점 정지, 연속6입력의 direct Baseline 명령·적분 상태 동일 확인.
- 합성 GNSS/IMU 2쌍에서 기존 SensorEgoProvider가 만든 DERIVED EgoState를 변환해 기존 Controller 출력까지 확인. 센서 producer 실제 수신 시험은 아니다.
- Node factory의 실제 callback 등록→수신→publish 호출은 ROS 테스트 대역으로 검사. **rclpy/DDS 실전송 PASS로 표현하지 않는다.**

실행한 Windows 명령(프로젝트 루트, 임시 경로는 검사 하네스에서 프로젝트 내부 지정):

```powershell
$env:PYTHONPATH='src;tests'
& D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest test_ros2_thin test_behavior test_m1.M1Tests.test_steering_recovers_both_sides test_m1.M1Tests.test_brake_and_invalid_target test_m1.M1Tests.test_pi_does_not_discard_integral_on_small_overspeed
```

실제 최종 실행은 위 동일 suite를 `unittest.TextTestRunner`로 구성해 UTF-8 `tests-final.txt`에 저장한 하네스였다. 근거 폴더 `results/analysis/2026-10-12-m4-ros2-thin-wrapper/`: before.json, environment.json, tests-first.txt, tests-final.txt, after.json. 기존 프로젝트 전체 회귀는 재실행하지 않았다.

## 5. 다음 최소 단계

1. 별도 승인으로 ROS2 실행 환경 하나를 확정한다. 이미 등록된 Ubuntu22.04/WSL2에서 Humble의 최소 ros-base+rclpy+std_msgs와 RMW 런타임을 사용하는 안을 우선 검토한다. 현재 Windows Python3.12에 rclpy만 pip 설치하면 된다고 가정하지 않는다. CARLA bridge/Autoware/GUI/새 차량 모델 설치는 필요 없다. 패키지 설치·저장공간·지원 Python 및 DDS 로컬 통신을 설치 전 확인한다.
2. ROS 환경 활성화 후 프로젝트 src를 PYTHONPATH에 두고 `python3 -m autonomy.adapters.ros2_node --session <새ID> --synthetic`로 노드 실행. 이 명령은 **이번 NOT_RUN**이다. `/m4_synthetic/world_state`, `/m4_synthetic/simulation_clock`에 같은 session/synthetic=true의 합성 WorldState/Clock을 encode해서 발행한다. 기본 실제 경계는 `/m4/`이며 synthetic 자료를 거부한다.
3. 실제 ROS 발행자·구독자로 정상 왕복→Controller 출력→정지/STALE/INVALID/누락→수신 중단을 검사한다. 오류마다 새 session/node를 사용한다. 단순 문자열 echo가 아니라 위 typed codec의 입출력·시각·stop를 대조하고 executor/프로세스 종료도 기록한다. CARLA 없이 먼저 완료한다.
4. ScenarioRunner/OpenSCENARIO의 버전·파일·연계 계약 준비를 이어가되 실제 CARLA 실행은 별도 승인한다. M4 ROS 통신과 ScenarioRunner 통합 완료를 구분한다.
5. 서버는 [덤프 준비안](CARLA_CRASH_CAPTURE_PREPARATION_2026-10-12.md)의 적용 범위 승인 후 증거 수집 준비→별도 승인 정지 Radar→실제 관측/안전 근거 확보 이후 차선변경 순서. 원인 미확정 추가 프로세스 차단 유지.

이번 실제 CARLA/Client/RPC·DDS 실행/설치/레지스트리 변경/commit/push/Notion0. V1·실험 원본·기존 미커밋 M3 구현 보존. HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce`. 속도제어 PAUSED, C1~C3 실제FAIL, C4 actual 미검증, overshootOPEN, 최종 A/B·35km/h·90% 목표 불변.
