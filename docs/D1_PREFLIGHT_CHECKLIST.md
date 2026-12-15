# D1 1차 설치 전 체크리스트
작성: 2026-09-10. D1 우선 후보, 최종 확정 아님. 이번 요청은 조회/계획만이며 설치·설정 변경 승인이 아니다.
상세 후속 검증과 D2 조건: [D1 검증 계획](D1_VALIDATION_PLAN.md).
조회 수치/출처/해시: [메타데이터](D1_PREFLIGHT_METADATA.json).

## 판정
설치 범위·배포파일·위치·재부팅/설정 범위를 검토할 수 있게 정리했다. 설치 완료/호환성 PASS가 아니다.
현재 D:에서 1차 예산을 잡을 여지는 있다. C:는 여유가 적으므로 WSL 기본 스왑을 그대로 쓰는 계획은 보류한다. CARLA의 정확한 해제 크기와 Linux 패키지 추가량은 후속 승인 후 실행 직전 확인 항목으로 남긴다.
설치 전 검토의 완료와 실제 설치의 진행 허용을 구분한다. 크기가 미확정인 항목은 아래 단계별 한도에서 중단할 수 있도록 계획한다.

## 실제 재조회
2026-09-10 22:45 +09:00: C:27.28 GiB, D:161.45 GiB 여유. 이전28.37/166.27보다 각각1.09/4.82 GiB 감소; 원인 조사나 파일 삭제는 하지 않았다.
VirtualMachinePlatform 및 Microsoft-Windows-Subsystem-Linux 기능 모두 CIM InstallState2(Disabled). 앞선 WSL 미설치 응답과 일치하며 BIOS 가상화 활성/하이퍼바이저 존재가 이 기능들의 활성화를 의미하지 않는다.
CARLA 기본 TCP2000/2001 대기 프로세스0개; 이는 방화벽 허용이나 연결 성공 판정이 아니다.
D:\CARLA\0.9.16, D:\CARLA-downloads, D:\WSL\Ubuntu-22.04는 현재 없음. 폴더 생성/쓰기 가능성을 시험한 것은 아니다.
현재 사용자 .wslconfig 없음. Windows TEMP는 C:.
VC++ x64 런타임 v14.51.36247.00 설치됨. CARLA 런타임 충족 여부는 실제 서버 실행 전까지 미확정.
일반 PATH에는 WindowsApps python 별칭만 확인; 실행 가능한 일반 Python 설치로 세지 않음.
기존 번들 Python3.12.14 x64 실행 확인(exit0). Windows 진단용으로 이 실행기에 기반한 별도 가상환경을 제안한다. 번들 자체에 pip 설치/수정은 하지 않는다.

## 1차 설치 목록과 공식 크기
| 항목 | 버전/플랫폼 | 확인한 다운로드 크기 | 위치/역할 |
|---|---|---:|---|
| CARLA Windows ZIP | 0.9.16 x64 | 7,812,252,810 bytes =7.276 GiB | D:\CARLA-downloads에서 보관, D:\CARLA\0.9.16에 해제 |
| WSL 공식 MSI | 2.7.13 x64 | 258,985,984 bytes =246.99 MiB | 설치파일 D:, WSL 엔진/Windows 구성요소는 시스템 위치 사용 |
| Ubuntu WSL 이미지 | 22.04.5 amd64 | 360,684,292 bytes =343.98 MiB | 가상 디스크 D:\WSL\Ubuntu-22.04 |
| CARLA Linux Python wheel | 0.9.16 cp310 | 34,199,760 bytes =32.62 MiB | WSL Ubuntu Python3.10 가상환경 |
| CARLA Windows Python wheel | 0.9.16 cp312 | 5,037,190 bytes =4.80 MiB | D:\CARLA\client-check 가상환경 |
| Ubuntu Python3.10/venv/pip 등 | Jammy 공식 저장소 | 추가 전송량 미확정 | Ubuntu 이미지에 포함된 것 확인 후 필요한 패키지만. 설치 전 apt 모의 계산으로 용량 기록 |

확인된 파일 합계8,471,160,036 bytes=7.889 GiB. Linux 패키지 업데이트·추가 의존성·OS 기능 추가량은 별도다. 추가량 미확정 상태로 전체 전송량을 확정하지 않는다.
크기는 설치 전 다시 확인. MSI는 Microsoft 서명, Ubuntu/클라이언트는 공식 SHA256를 후속 다운로드 파일과 대조. GitHub API의 SHA256는 이번에 파일을 직접 해시한 결과가 아니다.
CARLA ZIP: 공식 릴리스 링크/HTTPS HEAD 크기 확인. 이번에 제작사 공개 SHA256는 확보하지 못함. 후속 다운로드 후 로컬 SHA256는 버전 식별용으로 기록하고 압축 무결성을 검사한다.
CARLA 소스 MIT 라이선스 확인; 배포 패키지의 엔진/지도/의존성 고지는 압축 목록과 해제본에서 확인하여 보존. 패키지 전체가 MIT라고 단정하지 않는다. 재배포는 1차 범위 아님.
Windows Python3.10.11 설치파일 크기도 조사했으나 추가 설치 후보에서 제외: 기존3.12.14와 cp312 wheel을 진단용으로 사용할 수 있음. 프로젝트 본체/Humble/SR Python3.10 방침은 유지한다.
Windows3.12와 WSL3.10은 동일 Python 조건 대조가 아니다. Windows 성공/WSL 실패가 나오면 런타임/바이너리 차이를 원인 후보로 분리한 뒤 네트워크 경계 비호환 여부를 판단한다.

## 설치 위치·디스크 예산
공식 파일 크기와 아래 작업 예산을 구분한다. 1차는 ROS2/SR와 본체 경로 추종 설치/구현 전의 연결 진단 범위다.
| D: 항목 | 계획 예산 GiB |
|---|---:|
| 위 공식 다운로드 파일 | 8 |
| CARLA 해제 공간 | 40 (미확정 예산) |
| Ubuntu/Python/기본 패키지와 캐시 | 15 |
| Windows 진단 가상환경 | 1 |
| WSL 스왑 | 4 |
| 최소 로그 | 2 |
| 임시파일 | 10 |
| 추가 여유 | 10 |
| 합계 | 90 |

D:161.45-90=71.45 GiB가 계산상 남음. 설치 크기 실측이나 상한 보장이 아니다.
C:에는 WSL 엔진/기능/설치 캐시를 위해 최대6 GiB의 1차 예산을 제안:27.28-6=21.28 GiB. 실제 시스템 추가량은 미확정.
기존 작업 기준 C:20 GiB/D:25 GiB 잔여를 유지. 이 기준은 프로젝트 운영 제안이고 제품 공식 최소 요구량이 아니다. 단계 시작 전/완료 후 확인하고 예산 초과 예상 시 다음 변경을 멈춘다.
기존 전체 D1 예산110~140 GiB를 그대로 적용하면 D:잔여21.45~51.45 GiB. 상단140은 D:25 GiB 유지 기준에 못 미침. 전체 설치에서는 최대136.45 GiB 안으로 줄이거나 별도 공간 대책을 승인받아야 한다. 1차90 GiB를 전체 D1 비용으로 바꿔 보고하지 않는다.

WSL 기본 스왑은 Windows 메모리의25%(이 PC 약8GB)이고 기본 위치는 TEMP. 현재 C:에서 이 크기와 구성요소 비용까지 사용하면 여유 기준을 침범할 수 있다.
제안할 후속 설정 변경은 .wslconfig의 swap=4GB 및 swapFile=D:\WSL\swap.vhdx (실제 파일 표기는 이스케이프 문법 확인 후 적용). 크기/위치를 D:로 명시하고 RAM/CPU 제한은 이번에 임의로 바꾸지 않는다.
이 설정은 사용자 WSL 전체에 적용됨. 기존 .wslconfig가 생겼다면 재읽어 해당 키만 병합해야 한다. 이번에는 생성/변경하지 않았다.
Ubuntu와 Linux 프로젝트는 같은 D: 가상 디스크 내부이므로 중복 합산하지 않는다. OneDrive 현재 원본과 Git 미추적 파일을 유지한다. 1차에서는 전체 프로젝트 이동 없이 필요한 진단 스크립트만 후속 구현/실행한다.

## 단계별 실행/변경 범위 (모두 미승인·미실행)
### 1A: Windows 기준과 압축 크기 확정
공식 ZIP를 D:로 다운로드한 뒤 압축 파일 목록의 해제 총량을 읽는다. 압축파일+해제본+나머지 예산이 한도에 맞지 않으면 해제하지 않는다.
CARLA 기본 패키지 해제, 작은 기본 지도/낮은 렌더링 부하로 서버 실행. 기존 Python 기반 D: 진단 가상환경에 carla0.9.16만 추가. PATH/파일 연결/전역 Python은 변경하지 않는다.
현재 VC++ 런타임이 있어 추가 설치는 조건부. 실제 누락 오류와 공식 필요성이 확인되면 정확한 추가 패키지/시스템 영향부터 정리한다. 프리리퀴짓 설치를 무조건 실행하지 않는다.
Windows 같은 호스트에서 버전/지도/snapshot을 조회해 서버 자체의 기준을 확보. 실패하면 WSL 설치로 넘어가기 전에 원인을 분리.

### 1B: WSL2 엔진과 Ubuntu22.04
Microsoft의 공식 MSI 기반 방법을 우선 계획: 정확한 x64 MSI 설치, VirtualMachinePlatform 활성화, 재부팅 후 상태 확인.
WSL1용 선택 기능까지 일괄 활성화하는 것은 기본 계획에 넣지 않는다. 선택한 WSL 배포 방식에서 실제 필요한 기능만 적용.
MSI/Windows 기능 활성화는 관리자 권한 필요. 재부팅은 사용자가 작업을 저장한 뒤 직접 수행하도록 계획하며 자동 재부팅하지 않는다. 한 번을 계획하되 실제 추가 필요 여부는 설치 결과를 따른다.
Ubuntu 최초 실행 전에 D: 스왑 위치 설정. 공식22.04.5 이미지를 이용해 D: 위치를 명시한다. 실제 설치된 WSL의 --help에서 .wsl 파일 설치와 --location 옵션 지원 확인 후 실행한다. 지원하지 않으면 공식 import 대안의 정확한 절차를 다시 검토하고 임의로 C:에 설치하지 않는다.
Ubuntu 사용자명은 추정하지 않는다. 필요한 비밀번호는 사용자가 로컬 창에서 직접 입력하며 대화/문서/로그에 수집하지 않는다.
Ubuntu22.04 x86_64 및 WSL2 확인, 시스템 Python3.10/venv/pip 확인. 필요한 apt 설치량을 모의 계산한 후 승인 범위 안에서 설치. 현재는 apt 업데이트/설치도 실행 안 함.

### 1C: 최소 경계 연결 시험
WSL 내부 별도 Python3.10 환경에 carla0.9.16. 처음에는 ROS2/SR를 설치하지 않음.
서버와 client 버전 일치→지도/snapshot 조회→단일 차량 생성/제어/다음 frame 상태 확인→작은 스트림 수신→정리.
NAT의 Windows host 주소와 TCP2000/2001 확인. 포트가 현재 비어 있다는 사실은 방화벽 허용 증거가 아님.
필요하면 실제 CARLA 실행파일/포트/WSL 출발지에 한정한 Windows 방화벽 규칙을 제안하고 적용 전 값을 기록. 방화벽 전체 해제/광범위 공개 허용은 범위 밖.
미러 네트워크는 기본 변경에 포함하지 않고 NAT에서 재현되는 문제를 진단한 후 전환 조건에 따라 검토한다.
300 tick x3회·고정0.05s 및 timeout/정리/복구는 D1_VALIDATION_PLAN.md의 후보 기준을 따른다. 단일 tick·자기 actor만 정리·world 설정 복원, 명령/관측 frame과 시뮬레이션 시각 기록.
통과해도 M1 직접 경로 추종이나 ROS2/OpenSCENARIO 완료로 보고하지 않는다.

## 체크 상태
- [x] 프로젝트 경로/Git/문서 확인, 기존 M0 유지.
- [x] 공식 CARLA/WSL/Ubuntu/클라이언트 파일과 다운로드 크기 확인.
- [x] 실제 디스크/기능/포트/경로 중복 조회.
- [x] C: 스왑 영향과 필요한 관리자/재부팅/방화벽 범위 정리.
- [x] D1 실패 시 Windows 기준과 비교하고 D2 전환 조건 유지.
- [ ] 설치/대용량 다운로드 승인 (이번 요청으로 승인되지 않음).
- [ ] 승인된 다운로드 후 ZIP 해제 크기·무결성/배포물 고지 확인.
- [ ] 설치 전 현재 C:/D: 용량 재조회 및 Linux 패키지 추가량 계산.
- [ ] 실제 Windows/WSL 연결·제어·스트림/반복 시험.

## 조회 실패와 검증
CARLA ZIP의 중앙 목록만 Range로 읽어 해제 크기를 파악하려 했으나206 Partial Content 대신200 OK 수신. 헤더 단계에서 중단/연결 해제했으며 본문 전체를 읽거나 파일로 저장하지 않았다. 명령 exit1. 원인은 이번 조회 경로에서 Range가 존중되지 않은 것까지 확인; 서버/중간 캐시 중 어느 쪽인지는 미확정. 맹목 재시도하지 않고 해제 크기는 미확정으로 남겼다. D1 실행 호환성 실패가 아니다.
그 외 로컬 조회/HEAD/API/Python 버전 확인은 exit0. WindowsApps 별칭을 실제 Python으로 실행하지 않았다. 공식 문서/작은 메타데이터만 조회, 설치 파일 저장·설치·설정 변경 없음.
이번에는 문서와 JSON만 작성. 단위테스트/CARLA/ROS2/SR NOT_RUN. 종료 시 재읽기·JSON 파싱·코드/설정 파일 SHA256 변화 없음으로 문서 변경을 검증한다.

## 공식 출처
- [CARLA0.9.16 릴리스](https://github.com/carla-simulator/carla/releases/tag/0.9.16)
- [CARLA 패키지 요구사항](https://carla.readthedocs.io/en/0.9.16/start_quickstart/)
- [CARLA 소스 라이선스](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/LICENSE)
- [WSL2.7.13 릴리스](https://github.com/microsoft/WSL/releases/tag/2.7.13)
- [Microsoft Ubuntu 배포 목록](https://raw.githubusercontent.com/microsoft/WSL/master/distributions/DistributionInfo.json)
- [Ubuntu22.04 공식 배포](https://releases.ubuntu.com/jammy/)
- [CARLA Python 파일 메타데이터](https://pypi.org/pypi/carla/0.9.16/json)
- [WSL 설치/오프라인 설치/재부팅](https://learn.microsoft.com/en-us/windows/wsl/install)
- [WSL 기본 명령/설치 위치](https://learn.microsoft.com/en-us/windows/wsl/basic-commands)
- [WSL 스왑 기본값](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)
- [Windows 선택 기능 상태값](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-optionalfeature)


## 2026-09-10 후속 실제 결과
사용자가1A만 승인하여 다운로드·해제·Windows 내부 연결 진단 완료(PASS). docs/D1_1A_RESULT.md 참조. 해제 크기18.066GiB확정.1B/1C및WSL/시스템설정 변경은 미승인·미실행. 위 '미승인/미실행' 표는 작성당시 상태로 보존하며 이번1A실제결과는 별도 기록.
