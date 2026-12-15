# 1B 승인 전 재점검 — 2026-09-11

## 결론
현재 1B 설치는 공간 기준상 보류. 설치·다운로드 파일 저장·시스템 설정 변경은 수행하지 않았다. D1 우선 후보/최종 확정 보류 유지. 1A PASS는 보존한다.

## 실측과 조회
11:03 +09:00 CIM 실측: C: NTFS 여유21.790 GiB, D: NTFS 여유135.763 GiB. 지난 1A 마감27.23/136.00보다 각각 약5.44/0.24 GiB 감소. 감소 원인은 조사하지 않았으며 자동 삭제하지 않았다.
VirtualMachinePlatform 및 Microsoft-Windows-Subsystem-Linux: InstallState2(비활성). Ryzen5 7500F 가상화 펌웨어 활성, HypervisorPresent=true. D:\WSL, D:\WSL\Ubuntu-22.04, 사용자 .wslconfig 없음. wsl --status exit50, --list --verbose exit1. 미설치 응답이며 출력 인코딩 깨짐이 있어 기능/경로 증거와 함께 해석했다.
첫 sandbox CIM 조회는 접근 거부. 동일 읽기 전용 조회를 제한 밖에서 수행해 exit0으로 확인했다. 최초 복합 명령 exit0은 각 CIM 성공을 의미하지 않는다. Git main/no commits/untracked, 조회 범위 .git lock 없음.

## 단계 구분 정정
원본 체크리스트 기준 1B는 WSL2 엔진·Ubuntu22.04·기본 Python 환경 준비, 1C는 Linux carla wheel과 Windows↔WSL 연결·제어·센서 스트림 검증이다. 앞선 Notion 요약에서 경계 연결을 1B로 표현한 것은 부정확하다. 1B만 승인해도 1C·방화벽 변경까지 승인된 것이 아니다.

## 향후 1B 승인 대상 변경
1. 공식 WSL2.7.13 x64 MSI 다운로드·Microsoft 서명/해시 검증·설치. 엔진/서비스/커널 및 설치 캐시는 Windows 시스템 위치에 추가될 수 있다. D: MSI 저장으로 C: 점유가 없어지지는 않는다.
2. 관리자 권한으로 VirtualMachinePlatform 기능 활성화. WSL1용 선택 기능 일괄 활성화는 기본 범위에서 제외. 재부팅 필요 예상, 자동 재부팅하지 않고 사용자가 작업 저장 후 직접 수행.
3. D:\WSL 폴더와 사용자 프로필 .wslconfig 생성. [wsl2] swap=4GB, swapFile=D:\\WSL\\swap.vhdx 제안. 모든 해당 사용자 WSL2 배포판에 적용된다. 실제 실행 직전 기존 파일 유무 재확인. RAM/CPU 제한은 추가하지 않는다.
4. Ubuntu22.04.5 amd64 공식 이미지를 D:에 저장하고 D:\WSL\Ubuntu-22.04에 설치. ext4.vhdx는 Linux 파일을 담는 가변 크기 가상 디스크다. 설치된 WSL --help에서 파일/위치 옵션 확인 후 진행, 지원 불일치는 C: 임의 설치 대신 중단·대안 검토.
5. Ubuntu 최초 사용자 생성. 사용자명은 사용자 선택, 비밀번호는 로컬 창에서 직접 입력하고 수집하지 않는다. Ubuntu22.04/WSL2/Python3.10 확인, 필요한 venv/pip 패키지만 설치 전 apt 모의 계산으로 크기 확인. 전체 업그레이드는 기본 범위 제외.
6. 설치 완료 조건: 배포판 WSL2 표시, Ubuntu22.04 x86_64, 가상 디스크 D: 위치, 스왑 위치/크기, Python3.10 및 venv 준비, C:/D: 잔여 기준 충족. CARLA 연결 성공은 1C에서 별도 검증.

Windows 방화벽 규칙/미러 네트워크, GPU 드라이버/CUDA, ROS2/SR, 프로젝트 전체 복제, GitHub 생성/push, 파티션/OS 변경은 1B 기본 범위 밖이다. 가상화 기능 및 WSL의 가상 네트워크 생성은 1B 설치의 시스템 영향에 포함된다.

## 추가 공간 예산 (현재 여유에서 차감)
완료된 CARLA 압축본·해제본·Windows venv는 현재 D: 여유에 이미 반영됐으므로 다시 차감하지 않는다.

| 드라이브/항목 | 추가 예산 GiB |
|---|---:|
| D: MSI+Ubuntu 다운로드 | 1 |
| D: Ubuntu/Python/기본 패키지·캐시 | 15 |
| D: WSL swap | 4 |
| D: 설치 임시 공간 | 10 |
| D: 불확실성 예비 | 10 |
| D: 1B 합계 | 40 |
| C: 엔진/기능/설치 캐시·임시 공간 | 6 |

D:135.763-40=95.763 GiB → 기존25 GiB 잔여 기준 통과.
C:21.790-6=15.790 GiB → 기존20 GiB 잔여 기준 미달.
C: 최소26 GiB 확보가 필요하며 현재 약4.210 GiB 부족. 실제 설치 직전에도 재측정한다. 26 GiB는 계산상 경계라 다른 앱 사용량 증가를 감안한 추가 여유가 바람직하다. 기준을 임의로 낮추거나 공간 정리를 자동 실행하지 않는다.
예산은 보수적 프로젝트 작업 한도이며 공식 설치 요구량/실제 설치 크기 보증이 아니다. WSL 미설치 상태에서는 apt 의존성별 실제 추가량을 확정할 수 없다. 예산 초과 또는 잔여 기준 침범 예상 시 후속 변경 중단.
1C용 Linux wheel/최소 로그 등은 별도 후속 예산으로 산정한다. ROS2/SR·대량 센서 데이터·전체 D1 비용은 위40 GiB에 포함하지 않는다.

## 다운로드 크기 재확인
WSL2.7.13 x64 MSI:258,985,984bytes. GitHub 릴리스 API 조회, prerelease=false, SHA256 a3505a50f4cc585551d11d9de824ba4375448d7a68f2e71d3fb315fa986fc754.
Ubuntu22.04.5 WSL amd64:360,684,292bytes. 공식 HEAD HTTP200. 합619,670,276bytes, 약0.577 GiB. 파일 본문 저장/로컬 해시 검증은 미실행. OS/apt 추가 전송량 별도.

## 출처 및 검증
- https://learn.microsoft.com/en-us/windows/wsl/install (MSI·VirtualMachinePlatform·재부팅)
- https://learn.microsoft.com/en-us/windows/wsl/basic-commands (설치 위치와 상태 확인)
- https://learn.microsoft.com/en-us/windows/wsl/wsl-config (전역 설정·swap/swapFile)
- https://api.github.com/repos/microsoft/WSL/releases/tags/2.7.13
- https://releases.ubuntu.com/jammy/ubuntu-22.04.5-wsl-amd64.wsl

2026-09-11 공식 문서/API/HEAD 읽기 조회. 시스템 CIM 재조회 및 메타데이터 명령 exit0. 코드 변경 없음, 단위테스트/CARLA/WSL 실제 Linux 실행/ROS2/SR NOT_RUN. 문서만 갱신했다.

## 2026-09-11 11:12 +09:00 공간 확보 후 재확인
사용자 공간 확보 완료 알림 후 Get-PSDrive C,D 읽기 조회(exit0). C:65.337 GiB(70,154,866,688bytes), D:135.763 GiB(145,774,198,784bytes). 기존 1B 추가 예산 C:6/D:40 GiB 차감 시 C:59.337/D:95.763 GiB로 잔여 기준20/25 GiB 모두 통과. 이전 C: 공간 부족 보류 사유 해소. 실제 설치 크기 확정이나 설치 승인은 아님. WSL 기능은 이번에 재조회하지 않았으며 이전 비활성 기록과 구분. 설치·설정·삭제·이동·CARLA 실행 없음.
