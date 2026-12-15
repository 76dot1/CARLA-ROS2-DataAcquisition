# M4 ROS2 Humble 설치·실제 DDS 통신 검증

**설치 PASS, 실제 두 프로세스 DDS 통신 PASS. CARLA–ROS2 통합 NOT_RUN, M4 전체 미완료.** 합성 센서 데이터가 실제 rclpy/Fast DDS를 통해 기존 코어에 도달하고 제어명령이 돌아오는 통신 계층만 검증했다. 실제 차량 적용 경로는 없다.

## 1. 환경 및 설치 변경

WSL2 Ubuntu-22.04(실제22.04.5/amd64), Python3.10.12. 사용자 승인 후 해당 배포판만 변경했다. sudo 비대화형 확인은 암호 요구로 실패했고, 암호를 수집하지 않았다. 승인된 설치를 `wsl -d Ubuntu-22.04 -u root`로 수행했으며 기본 사용자/권한 설정은 바꾸지 않았다. DDS 프로세스는 기존 일반 사용자로 실행했다.

- 공식 `ros2-apt-source` 1.3.0~jammy 등록. GitHub release asset digest와 다운로드 SHA256 일치: `110b9a462d55252decb8b7c816f61c2ba0d9890ce5fb93ac504e97cae5860d76`.
- apt 목록 갱신 후 모의 설치: 신규300, 기존4 업데이트, 삭제0. systemd/udev 변경0, 충돌0, 전체 upgrade0. 승인 용량 상한 확인 후 `--no-remove --no-install-recommends`로 다운로드 전용→다운로드 없이 설치 순서로 수행했다.
- 실제 신규 **301개(저장소 패키지1 포함)**, 기존4 업데이트, 삭제0. 전체 명세/이전·이후 버전은 `installation-summary.json`, `packages-before.tsv`, `packages-after.tsv`에 있다.

| 주요 패키지 | 실제 설치 버전 |
|---|---|
| ros-humble-ros-base | 0.10.0-1jammy.20260908.101203 |
| ros-humble-rclpy | 3.3.22-1jammy.20260907.213431 |

필수 의존성으로 libssl3 3.0.2-0ubuntu1.21→1.30, libc6 2.35-0ubuntu3.13→3.15, libexpat1 2.4.7-1ubuntu0.7→0.9, libsqlite3-0 3.37.2-2ubuntu0.5→0.8이 갱신됐다. ros-base가 요구하는 도구/개발 라이브러리도 포함되지만 Desktop/RViz나 별도 ros-dev-tools를 선택 설치하지 않았다. 사후 dpkg audit 빈 결과·exit0.

| 용량 | 결과 및 의미 |
|---|---|
| ROS/의존 .deb 다운로드 | **70,911,610 bytes**, 계획304개 archive와 실제 캐시의 이름·크기 일치, apt Fetched70.9MB |
| 저장소 .deb | **4,538 bytes** |
| apt 목록 다운로드 | **31.7MB**, apt 표시 반올림 값. 합계 약102.6MB이며 HTTP 헤더/소규모 GitHub API 전송까지 계측한 값은 아님 |
| 설치 패키지 순증 | **309,515,264 bytes ≈295.18MiB**, 실제 설치 전후 dpkg Installed-Size 합계 차이. 3GiB 상한 이내 |
| /opt/ros/humble 실제 할당 | 113,545,216 bytes. Ubuntu 의존 라이브러리는 이 디렉터리 밖에도 설치되므로 전체 순증과 다름 |

캐시 전체82,131,110bytes에는 이전부터 있던 archive가 있어 이번 다운로드량으로 세지 않았다. apt 목록/캐시 전체 크기도 모두 이번 순증으로 해석하지 않는다. Windows CARLA·Python3.12·레지스트리·방화벽·다른 WSL 배포판 및 쉘 시작 파일 변경0.

## 2. 실제 시험 구조

`scripts/check_m4_dds.py`가 소유한 두 자식 프로세스를 사례별로 새로 시작했다. **시험 전체는 1회, 독립5사례/프로세스10개**다. 각 사례에서 session과 Baseline Controller 상태가 새로 생성된다.

```text
A: 합성 GNSS/IMU → 기존 SensorEgoProvider → WorldState + SimulationClock
   → rclpy publish → 실제 DDS → B: 기존 thin Node subscribe
   → 기존 decide → Baseline Controller.step → MotionTarget/ControlCommand
   → rclpy publish → 실제 DDS → A: subscribe 및 direct Baseline 대조
```

양쪽 `rmw_fastrtps_cpp` 확인. `ROS_DOMAIN_ID=42`, `ROS_LOCALHOST_ONLY=1`, `PYTHONDONTWRITEBYTECODE=1`을 해당 프로세스에만 적용했다. Reliable/KeepLast1/Volatile QoS 유지. 실제 전송은 DDS이며 UDP와 공유 메모리 중 어떤 매체를 이용했는지 별도 패킷 측정은 하지 않았다. 두 프로세스 간 통신을 같은 프로세스 함수 호출이나 mock으로 대체하지 않았다.

입력은 **합성임을 명시**: GNSS/IMU fixture→SensorEgoProvider의 DERIVED EgoState, 합성 lead/signal/route는 MOCK, envelope synthetic=true. GT 입력 없음. 순번은 frame으로 대조한다. 독립 simulation clock을 전달하며 .05초 간격으로 24개 정상 frame을 보냈다. 오류 사례별 준비2개를 포함하면 정상 출력 비교는 총32개다.

## 3. 실제 결과

| 사례 | B/A PID | 실제 결과 |
|---|---|---|
| 정상 | 372/373 | **24/24** 순서 있는 입력의 MotionTarget·ControlCommand가 같은 입력을 넣은 기존 직접 계산과 완전 일치 |
| INVALID | 396/397 | Ego valid=false → INVALID_SOURCE_OR_STAMP, 이후 정상 자료를 재전송해도 정지 유지 |
| STALE | 420/421 | 허용 age를 넘긴 신호 Stamp → STALE_INPUT, 이후 정상 자료에도 정지 유지 |
| 누락 | 444/445 | World만 보내고 대응 Clock 누락 → MISSING_OR_TIMEOUT, 두 메시지를 다시 보내도 정지 유지 |
| Publisher 종료 | 470/471 | A가 실제 종료한 뒤 B가 timeout 감지, 정지 출력14개 확인 |

WorldState 메시지 **38/38**, SimulationClock **37/37**의 발행·수신 원문이 각각 순서까지 일치했다. 여기에는 오류/복구 시도도 포함되며 정상 출력32개와 구분한다. position/speed/yaw, frame/timestamp/source/validity, 기존 nullable 필드를 바꾸지 않았다.

Publisher 종료 사례: 마지막 정상 출력→첫 timeout 출력 **0.244159699s**, publisher shutdown 기록→timeout **0.192917798s**. 기존 timeout .2초 + timer .05초 + 스케줄링 영향을 받은 실측이다. 센서 freshness에는 simulation time, 통신 소실에는 수신측 Python monotonic을 사용했다. 이 한 실행으로 최대 지연 보장이나 실차 안전성을 주장하지 않는다.

오류 이후 기록된 명령은 모두 throttle0/brake1/stamp.valid=false, 기록된 적분 상태0. 동일 node에서 유효 자료를 다시 보내도 자동 가속하지 않았다. 새 사례의 첫 PI 적분은 새 Baseline의 저장 입력 재계산과 일치(0.07777777971853338)했다. 이 값은 첫 step **후**의 값이고 초기 적분0을 직접 기록한 값은 아니다. 발행 프로세스 종료 후 새 publisher 프로세스를 다시 붙이는 별도 사례는 수행하지 않았으며, 통신 복구 차단은 누락→정상 메시지 재전송 사례에서 실제 확인했다.

10개 자식 프로세스 모두 exit0, 사후 해당 PID 존재0 및 domain42 관련 UDP listener0. full brake 메시지는 통신상 정지 의도이며 차량 제동 실행이 아니다. 외부 actuator/하위 수신기는 향후 자체 watchdog을 유지해야 한다.

## 4. 변경 코드와 최초 오류

- 추가 `scripts/check_m4_dds.py`: 제한된 실제 DDS 시험 진입점·합성 센서 peer·기존 node 실행·명령 대조·소유 프로세스 종료·원본 기록.
- 수정 `src/autonomy/adapters/ros2_node.py`: 선택적 `event_sink`, 수신/출력 기록 함수 연결. 실제 wire·수신 monotonic·PI 상태를 기록하며 정책·출력 계산·watchdog 기준은 변경하지 않았다. 기본 event_sink=None이다.
- 기존 Controller/Behavior/types/localization/ros2_contract/ros2_thin 및 M3 코드·설정·테스트 변경0. Node 연결의 기존 오프라인16개 회귀 PASS/exit0.

최초 사전 실행은 ROS setup을 source한 뒤 PYTHONPATH를 프로젝트 경로로 덮어써 `ModuleNotFoundError: rclpy`, exit1이었다. **DDS 프로세스 생성 전 오류**이며 설치 실패가 아니다. source된 경로에 프로젝트 경로를 추가하도록 호출만 수정했다. 재설치하지 않았고 실패 기록은 `dds-precheck-01.txt`에 보존했다.

PowerShell stdin의 마지막 CR이 실행 폴더명 말미에 붙었다. 실제 시험 결과 내용과 JSON의 원래 session은 바꾸지 않고, 완료 후 양쪽 절대경로가 증거 폴더 안인지 검증하여 새 결과 폴더명만 `dds-01`로 정규화했다. 이어진 사후 검사에서 첫 출력이 항상 초기 적분0이라고 가정한 assertion이 실패했다. 첫 메시지가 시작 timer보다 빨리 오면 첫 출력은 PI step 후이므로 새 Baseline 재계산 비교로 바로잡았다. 이는 기준 완화나 DDS 재실행이 아니며 첫 오류와 수정 이유를 각각 보존했다.

## 5. 재개 명령 및 근거

다음은 **ROS 환경이 준비된 WSL shell 내부**에서의 호출 형식이다. 실행에는 새로운 비어 있는 결과 경로가 필요하며 이번 완료 후 재실행하지 않는다.

```bash
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=42 ROS_LOCALHOST_ONLY=1 RMW_IMPLEMENTATION=rmw_fastrtps_cpp
export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
python3 -B scripts/check_m4_dds.py --folder results/analysis/<new-run>/dds-01
```

근거 폴더 `results/analysis/2026-10-12-m4-dds-actual/`: 설치 전후 명세·apt 로그·용량 gate·`installation-summary.json`, 소스 manifest, `dds-01/summary.json`, 사례별 core/peer JSONL·프로세스 종료기록, `wire-and-process-check.json`, `cleanup.json`, 최초 오류·실행 메모. raw 데이터를 성공으로 수정하지 않았다.

## 6. M4 남은 범위와 다음 작업

이번 완료는 **ROS2 통신 계층 실측 검증**이다. 센서 데이터의 의미는 합성이며 실제 CARLA 센서 성능은 검증하지 않았다. 현재 node는 M3 신호 fresh GREEN2, 관련성, 곡률/종점 제한, 차체/GT 독립 안전감독을 통합하지 않았다. CARLA 연결·실제 차량 적용은 열지 않았고 M4 전체 완료가 아니다.

다음은 ScenarioRunner/OpenSCENARIO의 설치/버전/최소 실행 구조를 읽기 확인하고, CARLA 비의존 코어–시나리오 인터페이스를 정리하는 작업으로 넘어갈 준비가 됐다. 이후 CARLA 서버 안정성 확보·별도 승인 실제 통합→환경A/B 미완료 기능 순서를 유지한다. 이번에는 그 작업을 추가로 시작하지 않는다.

V1·과거 actual·미커밋 M3/M4 보존, HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce`, commit/push/Notion0. 속도제어 PAUSED, C1~C3 성능FAIL/C4 actual 미검증/overshootOPEN, 최종 A/B·35km/h·90% 목표 불변.
