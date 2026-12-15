# A 방향 호환성 조사
확인일: 2026-09-10. 공식 릴리스, 버전별 소스/문서, 배포 파일 메타데이터를 읽었다. 설치·다운로드 실행·빌드·서버 연결은 하지 않았다. 아래 우선순위는 조사자의 제안이며 버전/OS 채택 결정이 아니다.

## 결론과 후보
우선 검증 후보는 UE4 CARLA 0.9.16 서버/클라이언트 + Python 3.10 + ROS2 Humble + ScenarioRunner v0.9.16 + OpenSCENARIO XML 1.0이다. Ubuntu 22.04 x86_64를 이 후보의 실행 환경으로 검토할 근거가 있다. 전체 조합을 공식 인증하거나 우리 장비에서 검증한 자료는 확보하지 못했다.

| 후보 | 조합과 연결 | 근거 | 미검증/부담 |
|---|---|---|---|
| A1 우선 검증 제안 | 위 0.9.16 조합, 기존 설계의 Python CARLA adapter를 ROS2 Python 통신 계층(rclpy)으로 감쌈 | 서버/SR 버전 대응, Python3.10 배포 파일, Humble Jammy 지원 [S1~S6] | 우리 통신 계층은 미구현. rclpy·SR 의존성 공존, 상태/명령 송수신, 차량 반영, 시간·좌표 변환은 미검증 |
| A2 연결 방식 대안 | 같은 0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0, CARLA native ROS2 활용 | 0.9.16 태그에 --ros2 실행과 센서 활성화 예제 존재 [S7] | Humble 메시지 빌드, 필요한 자기 상태/신호/앞 차량 정보, 명령 수신 범위와 실제 제어 확인 필요. Ground Truth Python 입력을 모두 대체한다고 보지 않음 |
| A3 이전 버전 대안 | CARLA0.9.15 서버/클라이언트 + Python3.10 + Humble + SRv0.9.15 + XML1.0 검토, ROS2는 A1 방식 | CARLA/SR 대응표와 cp310 wheel 존재 [S2,S8] | SR0.9.15의 NumPy1.18.4/OpenCV4.2.0.32 등 오래된 고정 의존성 [S9]. Python3.10에서 설치·실행 가능성 미검증, 의존성 조정 필요 여부가 커서 우선순위 낮음 |

A1은 이미 ARCHITECTURE.md에 있는 핵심 로직을 감싸는 통신 계층의 구체 후보다. 공식 완제품 bridge가 아니다. A2의 native는 CARLA 내부 ROS2 기능, 별도 ros-bridge는 외부 연결 프로그램으로 서로 다르다. A1/A2 중 어느 것도 채택/구현하지 않았다.

## 근거를 읽는 방법
- 문서 명시: 개별 프로젝트가 특정 대응 관계를 명시.
- 배포 파일 확인: wheel(컴파일된 Python 설치 파일) 이름을 웹에서 확인. 설치 성공을 뜻하지 않음.
- 교차 추론: 여러 조건의 공통 범위를 골라 후보를 제안.
- 실제 확인: 모든 후보의 CARLA/ROS2/SR 실행은 NOT_RUN.
M0 25개 테스트 PASS는 기존 순수 Python 증거만 유지한다.

## Python과 OS의 교집합
Humble REP-2000에는 Ubuntu22.04 amd64/arm64 Tier1, Ubuntu Jammy Python3.10.4 기준이 기록돼 있다. 이는 최초 배포 기준이며 정확히 3.10.4를 설치하라는 뜻이 아니다. 지원 기간은 2022년5월~2027년5월이다. 조교 권장과 공식 지원은 구분한다. Windows10도 Tier1이지만 Python 기준이3.8.3으로 달라 Jammy 조합을 Windows11에 그대로 옮길 수는 없다. [S5,S6]

CARLA0.9.16 PyPI에는 cp310/cp311/cp312의 Windows amd64와 Linux x86_64 wheel이 있다. Linux cp310은 manylinux_2_31 표기다. CARLA0.9.15에는 cp310 Windows/Linux wheel이 있으며 Linux는 manylinux_2_27이다. ARM 서버/클라이언트 조합의 근거는 이번에 확보하지 않았다. [S3,S8]

SRv0.9.16 requirements는 NumPy1.24.4, NetworkX3.4.2 등을 고정한다. NumPy1.24.4 공식 지원은 Python3.8~3.11, NetworkX3.4.2는 Python>=3.10이다. 따라서 두 패키지와 CARLA wheel의 교집합은3.10/3.11이며 Humble Jammy 기준을 함께 고려하면3.10이 유력하다는 추론이다. 전체 의존성 해결이나 rclpy와 공존 성공은 아직 확인하지 않았다. 고정되지 않은 matplotlib 등도 있으므로 태그만 고정해 완전 재현된다고 주장하지 않는다. [S4,S10,S11]

현재 M0 번들 Python3.12.14는 그대로 보존한다. CARLA cp312 wheel이 있어도 SR 의존성 전체를3.12로 실행 가능하다고 판단하면 안 된다. 향후 승인된 별도 환경에서3.10 검증이 필요하다.

## 별도 ros-bridge를 바로 붙이지 않는 이유
공식 ROS2 설치 안내는 Ubuntu20.04/Foxy 중심이고 CARLA>=0.9.11을 언급한다. 반면 현재 master의 CARLA_VERSION은0.9.13이다. 이 자료만으로 Humble+CARLA0.9.15/0.9.16 지원을 확정할 수 없다. exact tag/commit 선정, 의존성·메시지 빌드, 버전 검사와 실행 검증이 필요하다. 버전 문자열만 바꾸는 것을 호환 해결로 보지 않는다. 기존 bridge 사용은 추가 검증 조건부 대안이다. [S12,S13]

0.9.16 native 예제는 센서를 ROS에 활성화하고 autopilot과 world.tick을 사용한다. 이 예제 존재는 우리 판단·제어의 ROS2 실행 증거가 아니다. 예제 자체를 우리 시나리오 실행기와 동시에 돌리면 tick 소유권도 검토해야 한다. UE5 문서의 토픽/제어 설명을 UE4의 검증된 기능 목록으로 복사하지 않았다. [S7]

## OpenSCENARIO 범위와 우리 기능
OpenSCENARIO는 시나리오를 표현하는 형식이고 ScenarioRunner는 이를 CARLA에서 실행하는 도구다. 프로젝트 JSON 설정은 이를 대신하지 않는다.

SRv0.9.16의 지원표는 XML1.0의 일부 요소를 지원한다. TrafficSignalStateAction은 Story에서 지원하지만 Init에서는 미지원이고, RoadNetwork의 TrafficSignals도 미지원이다. ControllerAction은 사용자 Python controller 연결을 요구하며, ActivateControllerAction은 autopilot 동작과 관련된다. 이 차이를 고려해 신호 변경 시점과 직접 제어 소유권을 검증해야 한다. 모든 XML 요소/다른 표준 버전이 지원된다는 뜻이 아니다. [S14]

우리 목표에 대한 후속 검증 계획:
- 일반 주행: SR의 초기 장면/종료 조건과 우리 경로 추종 제어 연결.
- 전방 차량: 대상 차량 시나리오 동작과 ego의 직접 판단·제어 분리.
- 신호: 지원되는 신호 동작과 실제 지도 신호 연결 확인. 신호 actor 선택 위치를 ego 정지선 거리로 사용하지 않음.
- 최소1개 XML1.0 시나리오부터 실제 실행. 세 시나리오 전체를 표준화했다고 미리 보고하지 않음.
- M1 직접 연결 기준을 보존. M2/M4 통합 시 tick 주체 하나, 시뮬레이션 frame/시간, actor 생성·정리, 명령 주체 충돌, timeout을 검증.
- 충돌/신호 위반/경로·속도 오차의 프로젝트 지표 정의를 유지. 실행기의 기본 성공 판정이 우리 평가 기준과 일치하는지도 검토.
이 항목은 계획이며 시나리오 파일이나 실행 결과를 생성하지 않았다. OpenSCENARIO2.0은 별도 형식/실행 경로로 이번 후보에서 선정하지 않았다.

## 장비와 남은 결정
CARLA0.9.16 quickstart는 Ubuntu20.04/22.04 및 Windows10/11과 전용 GPU 권장을 제시한다. 하지만 같은 페이지에0.9.15 최신 표기/예제가 남아 있어 버전 설명을 무조건 믿지 않고 태그와 실제 wheel을 대조했다. [S1,S15]
기존 로컬 기록은 Windows11, Intel Arc130V, RAM약15.54GiB이고 전용/공유 VRAM 구분이 미확정이다. 이 정보만으로 실행 적합성을 확정하지 않는다. 이번에 하드웨어를 다시 측정하지 않았다.

학교 대여 PC의 CPU 아키텍처, GPU 모델/전용 VRAM, RAM, 여유 디스크, OS와 설치 권한, 사용 가능 기간을 먼저 확보한다. 장비가 정해진 뒤 위 후보의 실행 가능성을 검토하고 버전/OS/설치 방법 제안 → 승인 → 실제 검증으로 진행한다. Windows 서버와 Linux 클라이언트 분리, WSL, Docker 등은 네트워크/GPU/시계 검증 부담을 포함한 미선정 대안이다. UE5 조합은 버전이 맞는 SR 실행 근거를 이번 조사에서 확보하지 못해 보류하며 UE4와 문서를 혼용하지 않는다. 최종 센서 인식 범위·제출일·평가 세부·AI 규정의 미정 상태도 유지한다.

## 공식 출처
모두 2026-09-10 웹 확인. 코드를 복사해 프로젝트에 통합하지 않았다. 링크의 master/humble 및 문서 페이지는 바뀔 수 있으므로 설치 계획 시 재확인하고 실제 채택 commit/패키지 목록을 고정해야 한다. 실행 파일이나 wheel은 내려받지 않았다.

- S1 [CARLA0.9.16 릴리스](https://github.com/carla-simulator/carla/releases/tag/0.9.16): 서버 릴리스/태그.
- S2 [SRv0.9.16 README](https://raw.githubusercontent.com/carla-simulator/scenario_runner/v0.9.16/README.md): CARLA와 SR0.9.16/0.9.15 대응.
- S3 [CARLA0.9.16 PyPI](https://pypi.org/project/carla/0.9.16/): wheel 목록.
- S4 [SRv0.9.16 requirements](https://raw.githubusercontent.com/carla-simulator/scenario_runner/v0.9.16/requirements.txt): 고정/미고정 의존성.
- S5 [ROS REP-2000](https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-2000.rst): Humble 지원 OS/기간/Python 기준.
- S6 [Humble Ubuntu deb 설치 문서 원본](https://raw.githubusercontent.com/ros2/ros2_documentation/humble/source/Installation/Ubuntu-Install-Debs.rst): Jammy 패키지 제공. docs.ros.org 직접 페이지는 접근 차단되어 공식 저장소 원본으로 확인.
- S7 [0.9.16 native 안내](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/PythonAPI/examples/ros2/README.md), [예제 소스](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/PythonAPI/examples/ros2/ros2_native.py): UE4 --ros2와 센서/autopilot/tick.
- S8 [CARLA0.9.15 PyPI](https://pypi.org/project/carla/0.9.15/): cp310 배포.
- S9 [SRv0.9.15 requirements](https://raw.githubusercontent.com/carla-simulator/scenario_runner/v0.9.15/requirements.txt): 이전 의존성 고정값.
- S10 [NumPy1.24.4 릴리스 노트](https://numpy.org/devdocs/release/1.24.4-notes.html): 해당 릴리스 Python 지원. devdocs 내 과거 릴리스 항목을 읽은 것으로 최신 NumPy 채택 근거가 아님.
- S11 [NetworkX3.4.2 PyPI](https://pypi.org/project/networkx/3.4.2/): Python>=3.10.
- S12 [ROS bridge ROS2 설치](https://carla.readthedocs.io/projects/ros-bridge/en/latest/ros_installation_ros2/): Foxy 중심 안내.
- S13 [bridge master CARLA_VERSION](https://raw.githubusercontent.com/carla-simulator/ros-bridge/master/carla_ros_bridge/src/carla_ros_bridge/CARLA_VERSION):0.9.13.
- S14 [SRv0.9.16 OpenSCENARIO 지원표](https://raw.githubusercontent.com/carla-simulator/scenario_runner/v0.9.16/Docs/openscenario_support.md): XML1.0 지원/제한.
- S15 [CARLA0.9.16 quickstart](https://carla.readthedocs.io/en/0.9.16/start_quickstart/): OS/하드웨어 권장과 오래된 표기의 혼재.

라이선스: 이번에는 문서 조사와 직접 작성한 요약만 추가했다. 전체 배포물/지도/의존성/재사용 예제의 라이선스와 재배포 조건 점검은 실제 채택 전에 남아 있다.

## 집 데스크톱 실행 환경 선택안 (2026-09-10)
출처: 사용자 제공 사양. 이 세션에서 해당 데스크톱에 접속하거나 실측하지 않았다. 기존 노트북 환경 기록을 대체하지 않는다.
Ryzen5 7500F / RTX4060Ti 8GB / RAM32GB / Windows11 Pro64비트 / 여유 디스크 약300GB(추정).
판단: 제한된 UE4 CARLA 프로젝트 개발용으로 합리적인 후보이며 학교 장비 확보가 선행 조건일 필요는 없다. 성능 수치나 실제 주행 성공을 보장하는 판정은 아니다.
CPU/RAM은 현재 소규모 시나리오를 시도할 만하다는 공학적 판단이다. GPU의 보고된8GB는 CARLA 문서의 VRAM 권장량에 해당하나 모델별 공식 인증/벤치마크를 확인한 것은 아니다. 큰 지도·여러 고해상도 센서·최고 품질에서 여유 있다고 단정하지 않는다. 낮은 렌더링 부하와 필요한 지도/센서부터 실제 검증한다.
약300GB가 실제 여유라면 패키지 기반 초기 개발에 활용할 만하나 압축파일+해제본+Linux환경+로그의 합계는 미산정이다. 설치 대상 드라이브의 실제 여유와 SSD 여부를 확인한다. 공식 약20GB는 CARLA 항목이며 전체 프로젝트 예산이 아니다. Unreal 소스 빌드는 제안하지 않는다.

### 실행 환경 비교
| 선택안 | 배치 | 이점 | 부담/미검증 |
|---|---|---|---|
| D1 Windows 유지 시 우선 시험안 | Windows11에서 CARLA0.9.16 서버, WSL2 Ubuntu22.04에서 Python3.10·Humble·SRv0.9.16·자체 코드 | Windows GPU 렌더링과 Linux ROS2 환경을 분리. Linux 내부에서 ROS2 통신을 모음 | WSL2(Windows 안에서 Linux를 실행하는 환경) 설치/가상화 상태 미확인. Windows 서버↔Linux CARLA client 연결, 방화벽, 서버 주소, timeout, 시간 동기 검증 필요. 전체 조합 공식 검증 아님 |
| D2 통합 환경의 단순성을 우선할 때 | Ubuntu22.04 x86_64에서 전 구성 실행 | Humble 공식 Ubuntu 환경, OS 경계 통신 감소 | Ubuntu 부팅 환경과 NVIDIA 드라이버 구성이 필요. 듀얼 부팅/별도 디스크 등 방식 미선정. OS/디스크 변경은 별도 승인 |
| D3 Windows만 사용 | Windows CARLA+Python으로 M1 직접 연결 | M1 초기 서버/제어 확인 경로 | Humble Windows 배포의 Python 기준과 프로젝트3.10/SR 조합을 추가 조사해야 함. M2~M4까지의 권장 완성 환경으로 보지 않음 |

조건부 제안: Windows를 유지하고 싶다면 D1의 작은 연결 시험을 우선 계획한다. Linux 직접 부팅이 편하고 허용된다면 D2가 통합 경계를 줄인다. 사용자 OS 선호를 추측하지 않으며 둘 다 아직 채택/설치하지 않았다.
WSL 안에서 CARLA GPU 렌더링까지 실행하는 구성은 이번 우선안이 아니다. Microsoft의 CUDA/ML 지원을 CARLA의 Unreal 렌더링 보증으로 해석하지 않는다. Docker도 현재 추가하지 않는다.
WSL 기본 NAT에서는 Linux에서 Windows host 주소를 사용해야 할 수 있고, 지원되는 미러 네트워킹은 localhost 사용을 도울 수 있다. 실제 Windows/WSL 버전 및 설정 확인 전 주소/네트워크 방식을 확정하지 않는다. 방화벽 전체 해제를 해결책으로 삼지 않는다.

### 버전/ROS2 연결 제안
기존 A1 후보 유지: UE4 CARLA 서버0.9.16 + 같은 버전 Python client + Python3.10 + ROS2 Humble + ScenarioRunner v0.9.16 + OpenSCENARIO XML1.0의 지원 요소.
패치 버전/ROS 패키지/전체 의존성 고정은 실제 환경 선정 후 수행한다. Humble은 권장 후보에서 출발한 제안이며 채택 확정 아님. Python3.12 M0 증거는 유지하되 통합환경 검증으로 세지 않는다.
ROS2 연결은 기존 CARLA adapter 주변의 작은 rclpy 통신 계층을 우선 제안한다. 상태 발행 → ROS2를 통해 판단·제어 입력 전달 → 명령 수신 → adapter의 CARLA 제어 반영을 실제 검증해야 한다. 단순 모니터링 토픽만으로 M2 완료로 보고하지 않는다.
D1에서는 이 ROS2 경로와 SR/우리 코드를 Linux 안에 두고 CARLA Python API 연결만 Windows 경계를 넘기는 배치를 제안한다. native ROS2를 Windows↔WSL 경계에 추가로 붙이는 방식은 이번 우선안이 아니다. CARLA native와 별도 ros-bridge 대안의 기존 미검증 조건은 유지한다.
M1은 직접 Python 연결 기준을 먼저 확보한다. 이후 M2에서 ROS2 명령 경로를 검증하고 M4에서 SR을 통합한다. 시나리오 실행기와 우리 프로그램의 tick(시뮬레이션 한 단계 진행) 주체/ego 제어권은 하나로 정하고 frame·시뮬레이션 시간·지연을 확인한다. XML 지원 제한과 실제 stop line 사용 원칙은 기존 조사 그대로다.

### 다음 확인과 권한
설치/OS 변경 허용 여부와 사용 기간은 사용자가 별도 명시하지 않은 항목이다. 다시 학교 장비 문의나 소유자 확인을 필수 과제로 만들지 않는다. 그렇다고 이번 검토를 설치/OS 변경 승인으로 해석하지 않는다.
다음 학생 행동은 데스크톱에서 읽기 전용 환경 점검을 위한 프로젝트 폴더를 연결하고 요청하는 것이다. 현재 세션 경로가 그 데스크톱이라고 추측하지 않는다. 점검에서는 OS 빌드·GPU/드라이버·RAM·디스크 실제 여유/종류·기존 WSL 버전/배포판·가상화 상태를 필요한 범위에서 확인한다. 비밀번호/키 수집이나 시스템 변경은 하지 않는다.
그 결과와 OS 선호를 바탕으로 D1/D2를 선택한 뒤 구체 설치 계획과 승인을 분리한다. 장비 대여 문의는 현재 다음 행동에서 제외한다.

### 재확인한 공식 출처
확인일2026-09-10. 이전 S1~S15의 버전/의존성 근거를 함께 적용한다.
- https://carla.readthedocs.io/en/0.9.16/start_quickstart/ : Windows11/Ubuntu22.04, 전용GPU/8GB VRAM 권장, 패키지 시작 방법. 이 페이지의0.9.15 표기 혼재 한계 유지.
- https://raw.githubusercontent.com/ros2/ros2_documentation/humble/source/Installation/Ubuntu-Install-Debs.rst : Ubuntu22.04 Humble 패키지.
- https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-2000.rst : Humble 지원 플랫폼, Python 기준.
- https://raw.githubusercontent.com/carla-simulator/scenario_runner/v0.9.16/README.md : CARLA0.9.16 대응.
- https://learn.microsoft.com/en-us/windows/wsl/networking : NAT/미러 모드의 Windows↔Linux 연결 차이.
- https://learn.microsoft.com/en-us/windows/wsl/tutorials/gpu-compute : WSL GPU 계산 안내의 범위. CARLA 렌더링 인증 근거로 사용하지 않음.
실행/설치/드라이버 변경/벤치마크/단위테스트 재실행: 모두 NOT_RUN. 외부 코드 재사용 없음.
