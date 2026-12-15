# 환경 점검: 2026-09-06

## 현재 조사 전제 (2026-09-10)

기본 추진 방향 A: CARLA + Python 직접 구현 + ROS2 + OpenSCENARIO. 목표와 스택 방향을 선택한 것이며 호환 버전·OS·설치 방식이나 실제 통합 성공을 확정한 것은 아니다.
조교는 Humble을 권장했으며 설치 확정은 아니다. 장비는 사업단/학과 대여 가능 여부 문의를 제안받았고 확보되지 않았다. 필요시 환경을 직접 구축해야 한다는 안내다.
현재 순서: 프로젝트 목표와 직접 구현 범위 확인 → 사용할 소프트웨어 스택 결정 → 각 프로그램의 호환 버전 조사 → OS/실행 환경 결정 → 필요한 설치 승인 → M1 실제 실행.
아래 하드웨어/설치 발견 값은 기존 점검 시점의 기록이다. 이번 작업에서는 환경 재조회나 설치를 하지 않았다.

## 실행 위치와 권한

실제 Windows 호스트의 로컬 폴더:
`C:\Users\thk06\OneDrive\Desktop\2026-2-2\프로그래밍프로젝트-Codex\Codex`

이 폴더를 그대로 루트로 사용한다. carla-autonomy 하위 폴더를 추가하지 않았다. 파일 생성/재읽기 및 터미널 실행을 실제 확인했다. OneDrive 폴더지만 동기화/백업 완료 여부는 확인하지 않았다.
Codex 명령은 같은 PC의 제한된 샌드박스 계정에서 실행된다. 원격 클라우드 프로젝트가 아니다. CIM(Windows 시스템 정보 조회)은 최초 접근 거부 후 승인된 읽기 전용 조회로 호스트 정보를 확인했다. 일반 터미널 PATH(명령을 찾는 경로)와 Codex 번들 실행기를 구분한다.

## 실제 확인값

| 항목 | 관측 | 한계 |
|---|---|---|
| OS | Windows 11 Home, 10.0.26200, 64비트 | 호스트 CIM 및 Python platform |
| CPU | Intel Core Ultra 5 226V, 64-bit / AMD64 | AMD64는 CPU 회사가 아니라 x86-64 아키텍처 이름 |
| RAM | TotalVisibleMemorySize 16,296,636 KiB ≈15.54 GiB | 첫 조회 가용 약3.72 GiB, 시점에 따라 변함 |
| GPU | Intel Arc 130V GPU (8GB) | 명칭의 8GB를 전용 VRAM 실측치로 해석하지 않음 |
| VRAM | CIM AdapterRAM 2,147,479,552 bytes ≈2 GiB | 이름과 불일치; 전용/공유 메모리 및 CARLA 적합성 미확정 |
| GPU driver | 32.0.101.8626 | 변경하지 않음 |
| 디스크 C: | 호스트 재조회 전체467,807,498,240 bytes, 여유165,547,470,848 bytes ≈154.18 GiB | 최초 PowerShell 여유23,252,021,248 bytes ≈21.66 GiB와 다름; 원인 미확정. 다운로드 전 재확인 |
| PowerShell | 7.6.5 | 실행 확인 |
| Python | 번들 3.12.14 | 일반 PATH의 python/py는 발견 못함 |
| Git | 번들 2.53.0.windows.3 | 일반 PATH 및 Program Files 기본 위치에서는 발견 못함 |

Python 실행기:
`C:\Users\thk06\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`

Git 실행기:
`C:\Users\thk06\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\git\cmd\git.exe`

둘 다 M0에서 실제 실행했다. 번들 경로는 앱 업데이트 시 바뀔 수 있다. M0 핵심 코드 요구는 Python>=3.10이며 실행 검증은 3.12.14 하나뿐이다. CARLA Python 호환성까지 의미하지 않는다. 프로젝트 패키지를 pip로 설치하지 않고 src에서 직접 실행한다.

2026-09-07 후속 확인: 학생 제공 Windows PowerShell 이미지에서 위 Python 절대 경로와 run_tests.py 절대 경로를 사용한 실행이 25 tests/0.382s/OK로 끝난 것을 확인했다. 학생 터미널에서도 실행기에 접근 가능하다. 이 화면만으로 일반 PATH의 Python 등록, PowerShell 버전, CARLA 지원 여부는 판단하지 않는다. 이미지에는 종료 코드와 실행 시각이 없다.

## 설치/발견 상태

| 구성 요소 | 확인 범위 | 상태 |
|---|---|---|
| CARLA Python | 현재 번들 Python의 find_spec('carla') | 발견 안 됨 |
| CARLA 서버 | 연결 루트와 제공 정보, 서버 경로 없음 | 설치 여부 UNKNOWN, 연결/실행 NOT_RUN |
| ROS2 | PATH ros2, 현재 Python rclpy | 발견 안 됨, 다른 환경 설치 여부 미확인 |
| Docker | PATH docker | 발견 안 됨, 데몬/다른 설치 위치 미확인 |
| ScenarioRunner | 현재 Python srunner, 프로젝트 파일 | 발견 안 됨, 다른 위치 미확인 |
| NVIDIA 도구 | PATH와 System32 nvidia-smi | 발견 안 됨; GPU는 Intel로 조회됨 |
| 학교 PC/이미지 | 사용자 전달 답변: 사업단/학과 대여 문의, 필요시 직접 환경 구축 | 실제 확보/사양/이미지 미확인 |

전체 PC/환경변수 목록은 수집하지 않았다. 패키지 발견 여부로 서버 설치 여부를 판단하지 않는다. 이번 작업에서 CARLA/ROS2/Docker/드라이버/Python/Git를 설치하지 않았다.

## 이전 조합 조사 기록과 검증 수준 (2026-09-06)

공식 URL/확인일은 SOURCES_AND_LICENSES.md에 기록했다. 아래는 조사 후보이며 조합 전체가 호환된다는 결론이 아니다.

| 후보 | 근거 | 미해결 조건 / 판단 |
|---|---|---|
| 학교 제공 조합 | 당시 검토한 우선 후보; 현재 제공 확약 없음 | 확보 시 A 호환 후보 실행 가능성 자료로 검토 |
| UE4 CARLA0.9.15 + 같은 버전 클라이언트 + ScenarioRunner v0.9.15 | 두 공식 release/tag와 CARLA 버전 문서, SR 대응 릴리스 원칙 확인 | Python>=3.10 wheel/ABI 및 OS 조합 미확인. 0.9.15 quickstart의 오래된 Python 목록을 번들3.12 지원 근거로 사용하지 않음 |
| 위 UE4 후보 + 별도 ROS bridge | bridge 공식 Linux 설치 안내는 Ubuntu20.04/Foxy와 CARLA>=0.9.11 언급 | 현재 채택 권장이 아님. 정확한 bridge tag/ROS 배포판의 현행 지원과 학교 Ubuntu22.04 언급과의 차이를 검증해야 함 |
| UE5 계열 + ROS2 native interface | 별도 UE5 문서에서 서버 --ros2 및 상태/제어 경로 확인 | UE4 후보에 섞지 않음. 태그/OS/GPU/클라이언트/ROS2/ScenarioRunner 조합 전체 미검증 |

CARLA 릴리스 목록에는 0.9.16과 0.10.0 계열도 보였으나 최신 번호를 조합하는 방식으로 선정하지 않았다. Humble 설치 문서는 접근 시 차단 페이지가 반환되어 내용을 확인하지 못했다. ScenarioRunner v0.9.15의 OpenSCENARIO 지원 문서에 접근했지만 실제 사용할 요소/지원 버전은 시나리오 선정 시 표를 대조하여 확정한다. JSON을 OpenSCENARIO 실행 성과로 세지 않는다.

현재 노트북으로 M0 실행 가능은 검증됨. CARLA 적합/부적합은 확정하지 않는다. 확인한 CARLA0.9.15 안내는 GPU 최소6GB/권장8GB, 약20GB 디스크를 제시하지만 GPU 메모리의 종류와 실제 성능을 별도 확인해야 한다. 학교 실습 PC를 우선 대안으로 검토하며 자동으로 WSL/OS/드라이버를 변경하지 않는다.

## 설치 전 순서

프로젝트 목표와 직접 구현 범위 확인 → 사용할 소프트웨어 스택 결정 → 각 프로그램의 호환 버전 조사 → OS/실행 환경 결정 → 필요한 설치 승인 → M1 실제 실행. 목표/A 방향까지 정했으며 다음은 공식 릴리스·태그/버전 문서로 서버·클라이언트·Python·ROS2 연결·시나리오 지원을 조사한다. 이전 후보와 번들 Python을 그대로 채택하지 않는다. 문서상 지원과 실제 검증을 구분하며 설치 명령은 아직 실행하지 않는다.

## 2026-09-10T18:31:11.177759+09:00 설치 없는 호환성 조사

최신 후보 비교는 COMPATIBILITY_RESEARCH.md 참조. CARLA0.9.15 cp310 wheel 존재를 추가 확인했다. SRv0.9.15의 오래된 의존성 제약도 있어 전체 호환 확인은 아니다. 0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0과 Ubuntu22.04 x86_64는 우선 검증 후보이며 OS 채택/설치는 아니다. 번들3.12 M0와 통합용 Python 후보를 구별한다. 이번 하드웨어 재측정/설치/실행 없음.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

집 데스크톱 사양을 사용자에게 전달받음: Ryzen5 7500F, RTX4060Ti8GB, RAM32GB, Windows11Pro64비트, 여유약300GB(추정). 원격/로컬 실측하지 않았으며 기존 노트북 관측값과 구분한다. 개발용 합리적 후보. Windows 서버+WSL2 Ubuntu22.04 클라이언트와 Ubuntu22.04 단일환경을 비교했다. 상세 COMPATIBILITY_RESEARCH.md의 집 데스크톱 절 참조. 장비 대여 문의를 현재 필수 다음 행동에서 제외. 실제 여유/드라이버/WSL 등 점검 후 환경 선택, 설치 없음.
