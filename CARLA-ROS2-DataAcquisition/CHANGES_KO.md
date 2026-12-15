# 변경 사항 (76dot1 fork)

- 원본: [SywlAchmd/CARLA-ROS2-DataAcquisition](https://github.com/SywlAchmd/CARLA-ROS2-DataAcquisition) (asujaykk/Self-Driving-Car-CARLA-ROS2의 fork)
- 이 fork에서 추가하거나 수정한 부분만 아래에 정리함
- 검증 환경: Ubuntu 22.04, ROS 2 Humble, CARLA 0.9.16, RTX 3060, Town01

## 추가/수정 기능

모두 `src/collision_avoidance_system/collision_avoidance_system/collision_monitor_control.py`에 들어 있다. 원본 파일의 AEB 로직은 그대로 두고, 그 뒤에 아래 기능을 덧붙였다.

| 기능 | 방식 | 로그 |
|---|---|---|
| 신호등 정지 | CARLA API(GT)로 `ego.is_at_traffic_light()`와 신호 상태를 확인하고, 빨간불이면 속도 명령을 0으로 보냄 | `RED LIGHT: STOP` / `GREEN LIGHT: GO` |
| 회전 구간 감속 | `/carla/hero/waypoints` 경로에서 앞 40 m 안의 방향 변화가 30°를 넘으면 12 km/h로 제한. 직진은 교차로여도 감속하지 않음 | `TURN: SLOW 12 km/h` / `TURN: CLEAR` |
| 출발 가속 개선 | 속도 명령을 `현재 속도 + 1 km/h`에서 `현재 속도 + 10 km/h`로 변경 | - |

회전 감속을 넣은 이유: 브리지의 `carla_ad_agent/local_planner`는 조향을 P 제어만으로 하고, 속도에 비례해 먼 지점을 목표로 잡는다. 그래서 50 km/h로 회전에 들어가면 코너 안쪽 난간을 긁거나 반대 차선으로 넘어갔다.

## 추가 스크립트 (`tools/`)

| 파일 | 용도 |
|---|---|
| `start.sh` | 남은 프로세스를 정리한 뒤 CARLA, 스택(master_launch), RViz를 순서대로 실행. `TRAFFIC_LIMIT=off ./start.sh`로 실행하면 NPC 없이 켬 |
| `stop.sh` | CARLA, ROS 2, RViz 프로세스 전부 종료 |
| `spawn_pedestrian.py [TRIGGER] [AHEAD]` | ego 앞 AHEAD m 지점에 보행자를 세우고, ego가 TRIGGER m 안에 오면 길을 건너게 함. 예: `python3 spawn_pedestrian.py 45 45` |

`start.sh`, `stop.sh`는 `~/carla_project` 폴더 구조를 기준으로 작성했다(원본 README의 `CARLA_PROJECT_ROOT`).

## 브리지 패치 (ika-rwth-aachen/carla-ros-bridge v0.9.16)

원본 README에 적힌 패치 두 개를 브리지 소스에 직접 적용해야 한다. 브리지는 이 저장소에 포함되지 않는다.

1. `carla_ros_bridge/src/carla_ros_bridge/camera.py`: `numpy.bool`을 `numpy.bool_`로 변경
2. `carla_ros_bridge/src/carla_ros_bridge/bridge.py` 437번 줄: `if carla_world.get_map().name != parameters["town"]:`을 `if not carla_world.get_map().name.endswith(parameters["town"]):`로 변경

## 확인된 동작 (2026-11-24)

- 좌우회전: 회전 구간 12 km/h, 난간 충돌 없음
- 정지: 목표 지점 도착, 앞 장애물(AEB)
- 신호등: 빨간불 정지, 초록불 출발
- 보행자: 건너는 보행자 앞에서 정지(`spawn_pedestrian.py`)

## 남은 작업

- 차선 변경 (Town01은 방향당 1차선이라 Town03이나 Town05가 필요)
- 신호등과 회전 판단은 GT 기반이며, 카메라 인식이 아님
