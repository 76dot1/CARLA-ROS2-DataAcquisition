# M4 ROS2 Humble 환경 준비 — 읽기 점검 완료 / 설치 승인 대기

**설치·sudo·저장소 등록·apt update 미수행. 실제 DDS 및 CARLA 통합 NOT_RUN.** 사용자 지시 2절의 사전 승인 경계를 적용한다. 이번은 실제 환경 점검과 WSL Python 호환성 검사까지다.

## 확인한 환경

| 항목 | 실제 확인 결과 |
|---|---|
| 배포판 | 기존 WSL2 Ubuntu-22.04, 실제 OS Ubuntu22.04.5 LTS Jammy |
| 아키텍처·Python | x86_64 / dpkg amd64 / Python3.10.12 |
| 기존 ROS | `/opt/ros` 없음, `ros2` PATH 없음, rclpy 모듈 None, 설치된 ROS/ros2 패키지 없음 |
| apt | Ubuntu 공식 jammy/updates/security/backports, main/restricted/universe/multiverse. ROS 저장소 없음 |
| 패키지 상태 | `dpkg --audit` 빈 결과·exit0, `apt-mark showhold` 빈 결과·exit0 |
| 사전 도구 | curl/ca-certificates/software-properties-common/locales 설치됨, C.UTF-8 사용 중. 재설치나 locale 변경 불필요 |
| 의존성 주의 | systemd/udev/libudev1 설치249.11-0ubuntu3.17, 현재 캐시 후보3.22. Python3 설치/후보 동일. ROS 후보는 저장소 부재로 아직 없음 |
| 실제 저장소 | 해당 WSL BasePath `D:/WSL/Ubuntu-22.04`를 레지스트리 **읽기만** 수행해 확인 |
| 남은 공간 | D: 195,029,471,232bytes ≈181.64GiB. WSL 내부 논리 여유≈944GiB는 실제 호스트 여유와 다르다. 프로젝트가 있는 C:≈32.24GiB |
| 환경 | ROS_DISTRO/AMENT_PREFIX_PATH/COLCON_PREFIX_PATH/ROS_DOMAIN_ID/ROS_LOCALHOST_ONLY/RMW_IMPLEMENTATION 미설정. Linux 임시 UDP 포트32768–60999 |

공식 Humble Debian 패키지는 Ubuntu Jammy에 대응하며 ros-base는 GUI 없는 구성이다. 공식 문서는 초기 Jammy의 systemd/udev 의존성 문제를 주의하도록 한다. 현재 설치가 그 초기 문제 상태라고 단정하지 않으며 **승인 후 최신 메타데이터를 받은 다음 apt 모의 설치 결과로 판단**한다. [공식 Humble 설치 문서 원문](https://github.com/ros2/ros2_documentation/blob/humble/source/Installation/Ubuntu-Install-Debs.rst).

## 승인 요청할 변경 범위

1. **WSL Ubuntu-22.04 내부만**: 공식 `ros2-apt-source` Jammy 패키지로 ROS2 저장소 및 서명 키 등록. 받은 패키지 버전/출처/해시를 기록하고 apt 목록을 갱신한다. 기존 Ubuntu 저장소는 유지한다. [공식 저장소 설정](https://github.com/ros2/ros2_documentation/blob/humble/source/Installation/_Apt-Repositories.rst).
2. `apt-get --simulate --no-install-recommends install ros-humble-ros-base ros-humble-rclpy ros-humble-std-msgs ros-humble-rmw-fastrtps-cpp`로 변경 명세를 먼저 확인한다. 현재는 ROS 메타데이터가 없어 정확한 패키지 수·다운로드/설치 크기를 산출할 수 없다.
3. 동일 명세의 **ros-base + rclpy + std_msgs + Fast DDS 및 필수 의존성**을 설치한다. 이미 의존성으로 포함된 항목은 중복 설치되지 않는다. WSL Ubuntu 의존 패키지의 최소 버전 정합 업데이트가 필요할 수 있으며 systemd/udev 계열도 그 대상인지 명세에서 확인한다. 전체 upgrade/full-upgrade, 패키지 삭제, Desktop/RViz, ros-dev-tools, 새 Python/Conda 환경은 범위 밖이다. 삭제·무관한 패키지 변경·대규모 충돌이 나오면 설치하지 않고 보고한다.
4. **승인 예산 제안:** 다운로드≤1GiB, 추가 설치≤3GiB. 이는 측정 크기가 아니라 상한이며 실제 수치는 모의 계산/패키지 메타데이터 확인 후 기록한다. 초과하면 설치 전 보고한다. apt 캐시·로그와 VHDX 증가 여유까지 호스트 D:에서 확인한다.
5. root 권한은 위 저장소/패키지 작업에만 사용한다. 권한이 없으면 암호를 수집하지 않고 중단한다. Windows CARLA·Python3.12·레지스트리·방화벽·드라이버·전역 개발환경은 변경하지 않는다. `.bashrc`나 시스템 환경파일도 변경하지 않는다.

설치 범위가 승인되면 환경 준비 후 같은 작업에서 두 프로세스 DDS 시험까지 진행할 수 있다. 이번에는 승인 전이므로 위 명령을 실행하지 않았다.

## 현재 코드 호환성

WSL Python3.10.12에서 기존 `test_ros2_thin`, `test_behavior`, `test_m1`의 Controller 핵심3개를 실행했다. **30 PASS / FAIL0 / ERROR0 / SKIP0 / exit0**, 0.102초. Windows Python3.12의 이전 결과와 별개의 실행이다. `-B`로 pycache 생성을 막았고 로그만 프로젝트 내부에 저장했다. 일반 코어와 통신 경계의 Python3.10 호환성을 확인한 것이며, rclpy ABI·DDS 송수신은 아직 NOT_RUN이다.

코드 변경 없음. 기존 watchdog은 첫 입력 이후 또는 마지막 정상 frame 결합 후 monotonic .2초를 넘으면 INVALID/full brake로 정지 고정한다. timer 주기 .05초와 executor 지연의 영향을 받는다. 복구는 새 session/node 및 Controller 초기화를 요구하며 자료 재수신만으로 자동 재개하지 않는다. 실제 DDS 시험에서 그 지연을 측정한다.

근거: `results/analysis/2026-10-12-m4-ros2-environment/`의 before.json, environment-summary.json, wsl-python310-tests.txt, after.json. WSL BasePath 최초 제한 읽기는 권한 거부였으나 승인된 읽기 재조회로 성공했다. sudo나 레지스트리 변경은 없었다.

## 승인 후 실제 DDS 시험 계획

두 프로세스 모두 같은 WSL에서 실행하고 프로세스 한정으로 `/opt/ros/humble/setup.bash`를 source한다. `ROS_DOMAIN_ID=42`, `ROS_LOCALHOST_ONLY=1`, `RMW_IMPLEMENTATION=rmw_fastrtps_cpp`, `PYTHONDONTWRITEBYTECODE=1`, 프로젝트 src의 PYTHONPATH를 지정한다. 선택 domain의 기존 참가자/사용 포트는 실행 전 확인하고 충돌 시 중단한다. DDS가 UDP 또는 공유 메모리를 선택할 수 있으며 특정 매체로 전송됐다고 미리 단정하지 않는다. [domain 설명](https://github.com/ros2/ros2_documentation/blob/humble/source/Concepts/Intermediate/About-Domain-ID.rst), [프로세스 환경 설정](https://github.com/ros2/ros2_documentation/blob/humble/source/Tutorials/Beginner-CLI-Tools/Configuring-ROS2-Environment.rst).

- **프로세스 A:** 합성 GNSS/IMU→기존 SensorEgoProvider→WorldState/Clock 발행, MotionTarget/ControlCommand 실제 구독 및 direct Baseline 계산과 대조. synthetic=true와 새 session을 명시한다.
- **프로세스 B:** 기존 thin Node, 실제 rclpy 구독→기존 Behavior/Controller→결과 발행. actuator 연결 없음. 수신 frame/time/source/validity와 monotonic 시각을 최소 로그에 남긴다.
- discovery 완료 후 dt .05 simulation time의 정상20개 이상을 순서대로 보낸다. 최초명령0개/누락/재정렬을 정상 성공으로 세지 않는다. 입력 및 출력 frame·시각·sequence 대응과 수치/Stamp 보존을 대조한다. 직접 계산은 동일 입력과 dt를 사용한다.
- INVALID·STALE·필수 필드 누락은 각각 새 session의 독립 사례로 주입한다. 정상 가속0·brake1·invalid와 원인, 오류 후 정상 입력을 보내도 재개하지 않는지 확인한다.
- 입력 누락과 **발행 프로세스 종료**를 구분한다. 종료 사례에서는 B가 마지막 정상 수신·timeout 검출·정지 출력 시각을 자체 로그에 기록한다. A가 종료해 결과를 받을 수 없어도 B의 원본으로 timeout과 이후 가속0을 확인한다. 시험 종료 시 남은 B도 정상 종료하고 PID/exit를 기록한다.
- 복구는 새 session과 Controller 상태0에서만 시험한다. 수신측 monotonic과 simulation freshness는 혼용하지 않는다. 정상 명령이 차량에 적용된다는 의미로 해석하지 않는다.

실제 하네스/필요한 최소 로깅은 승인 후 환경이 준비되면 구현한다. 실패 시 원본과 첫 오류를 보존하고 필요한 연결 오류만 수정한다. 설치 충돌이 반복되면 OPEN으로 남겨 장시간 재시도하지 않는다.

**다음 분기:** 통신 시험 통과→ScenarioRunner/OpenSCENARIO 실행 구조 확인→코어/시나리오 인터페이스→CARLA 서버 안정성 확보 후 실제 통합→환경A/B 잔여 기능. 설치가 막히면 CARLA 비의존 시나리오 인터페이스 준비를 다음 작업으로 제안한다. 지금 그 기능을 시작하지 않는다. M4 전체·CARLA 통합·차량 안전 검증은 계속 미완료다.
