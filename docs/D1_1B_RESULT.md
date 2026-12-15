# 1B 실제 진행 결과 — 재부팅 대기

2026-09-11 11:14~11:17 +09:00. 사용자가 1B 설치, VirtualMachinePlatform, D: 스왑4GB를 명시 승인. 재부팅은 사용자 직접 수행. 1C/ROS2/ScenarioRunner/방화벽 변경 제외.

## 완료된 작업
- 공식 WSL2.7.13 x64 MSI와 Ubuntu22.04.5 amd64 WSL 이미지를 D:\WSL\downloads에 다운로드. curl exit0.
- MSI258,985,984bytes / SHA256 a3505a50f4cc585551d11d9de824ba4375448d7a68f2e71d3fb315fa986fc754.
- Ubuntu360,684,292bytes / SHA2564499c4fe257f2fc83145b429ce211a0a43fd590e70d6261ede616210947d9f8f.
- 두 SHA256 공식 기록 일치. MSI Authenticode Valid 및 Microsoft Corporation 서명 확인.
- 기존 .wslconfig 부재 재확인 후 C:\Users\thk0631\.wslconfig 생성. [wsl2], swap=4GB, swapFile=D:\\WSL\\swap.vhdx. 저장 내용 재읽기 확인. 스왑 파일은 아직 생성되지 않았으며 실제 적용 검증은 재부팅 후 WSL 최초 실행에서 확인한다.
- scripts/install_1b_windows.ps1 작성 및 PowerShell 구문 검사 PASS. 파일 SHA256 f6f2adcda10a9d602d86d59bf9b5ca45edee4d1974cbd7976f0d778def0403e1.
- 현재 토큰 ADMIN=False이므로 Start-Process -Verb RunAs -WindowStyle Hidden으로 승인된 관리자 설치 실행. 관리자 helper PID17620.
- msiexec /i D:\WSL\downloads\wsl.2.7.13.0.x64.msi /qn /norestart REBOOT=ReallySuppress /L*v D:\WSL\downloads\1b-msi.log → exit0.
- dism /Online /Enable-Feature /FeatureName:VirtualMachinePlatform /All /NoRestart /English → exit3010(성공·재부팅 필요). Windows 기능 상태 Enabled, 로그 작업 성공. 재부팅 완료를 의미하지 않는다.
- C:\Program Files\WSL\wsl.exe 파일 제품 버전2.7.13.0 확인.

## 실제 상태와 한계
1B 전체 완료 아님. WSL 엔진 설치/기능 변경 완료, 사용자 재부팅 대기. Ubuntu는 다운로드·해시 검증만 완료했으며 배포판 설치/등록/사용자 생성/Python 준비는 NOT_RUN.
D:\WSL\Ubuntu-22.04 및 D:\WSL\swap.vhdx는 아직 없음. Ubuntu 설치를 C:에 대신 실행하지 않았다. WSL1 기능 활성화, 방화벽 규칙/미러 네트워크/드라이버/ROS2/SR/1C/CARLA 실행 없음. 자동 재부팅 명령 없음.
시작 C:약65.33/D:135.763 GiB, 마감 C:64.258/D:135.184 GiB. 예산과 잔여 기준 충족. 시스템 사용량 변화 전체를 설치 파일 크기와 동일시하지 않는다.

## 재부팅 후 이어갈 작업 (기존 1B 승인 유효)
1. 사용자가 작업 저장 후 Windows 다시 시작. 설치 helper를 다시 실행하지 않는다.
2. 실제 부팅 시각, WSL version/status, VirtualMachinePlatform 상태 확인. 현재 사용자 .wslconfig와 디스크 공간 재확인.
3. 설치된 wsl --help에서 --from-file/--location/--no-launch 지원 및 조합을 확인하고 검증된 Ubuntu 이미지로 D:\WSL\Ubuntu-22.04에 설치. 옵션 미지원 시 공식 import 절차 검토; 기존 배포판/폴더가 생겼다면 중복 설치 중단.
4. 사용자명을 추정하지 않고 사용자 선택을 확인. Ubuntu 초기 비밀번호는 사용자가 로컬에서 직접 입력, 수집/저장하지 않음.
5. Ubuntu22.04 x86_64/WSL2/Python3.10 확인. 필요한 venv/pip를 apt 모의 계산 후 기존 승인·공간 예산 안에서 준비. 전체 업그레이드 제외.
6. 실제 배포판 가상 디스크와 스왑의 D: 배치·4GB 적용을 검증하고 1B 결과 갱신. 1C 실행은 별도 승인 전 착수하지 않는다.

## 증거
관리자 원본 D:\WSL\downloads\1b-admin-result.json 및 프로젝트 사본 docs/D1_1B_WINDOWS_RESULT.json. MSI/기능 로그는 D:\WSL\downloads\1b-msi.log와1b-feature.log. 원본 다운로드/로그 유지. 코드 본체 변경 없음, 기존 unittest/CARLA/ROS2/SR 재실행 NOT_RUN. 설치 helper 구문 검사 및 결과/설정 재읽기로 검증.

## 2026-09-11 재부팅 후: Ubuntu·Python·일반 계정 준비
실제 LastBootUpTime 11:20:50.5+09:00, VMP InstallState1(Enabled), WSL2.7.13.0/status exit0. 설치 전 배포판 없음(exit4294967295). WSL help가 옵션을 출력하면서 exit4294967295 반환, 한국어 표시 깨짐은 ASCII 옵션/등록 정보와 실제 결과로 보완.
Ubuntu 이미지 공식 SHA256 재일치, 대상 부재 확인 후 wsl --install --from-file D:\WSL\downloads\ubuntu-22.04.5-wsl-amd64.wsl --location D:\WSL\Ubuntu-22.04 --name Ubuntu-22.04 --version 2 --no-launch 실행 exit0. Lxss BasePath D:\WSL\Ubuntu-22.04, Version2 확인. Ubuntu22.04.5 x86_64, Python3.10.12.
apt-get update 목록47.7MB. apt-get --assume-no --no-install-recommends install python3-venv python3-pip에서 다운로드11.2MB/추가10.1MB, 신규6·필수 Python 의존성 갱신5·삭제0·138개 미갱신 확인. assume-no exit1은 의도된 중단. 예산 확인 후 -y로 같은 패키지 설치 exit0. 전체 업그레이드 없음. 최초 dpkg-query 미설치 패키지 exit1은 설치 전 상태이다.
python3 3.10.12/pip22.0.2/venv·ensurepip import PASS, dpkg --audit 출력 없음. D:\WSL\swap.vhdx 존재 및 Linux swapon SIZE4294967296bytes(4GiB) 활성. 동적 스왑 VHDX 파일 Length37,748,736bytes는 논리용량4GiB와 다르다. Ubuntu ext4.vhdx 측정 당시1,790,967,808bytes. C:63.705/D:133.481GiB(사용자 venv 생성 전).
사용자 선택 taeho 수신 후 adduser --disabled-password --gecos 빈값 및 기본 WSL 일반 그룹 adm,cdrom,sudo,dip,plugdev 추가. wsl --manage Ubuntu-22.04 --set-default-user taeho 성공. 실제 기본 whoami taeho. /home/taeho/.venvs/carla-project를 해당 계정으로 생성, Python3.10.12/pip22.0.2/pip check PASS(exit0), 소유권 taeho:taeho.
passwd taeho만 실행하는 로컬 대화형 창 PID25384를 열었다. 비밀번호 수집/로그/해시 조회 없음. 최초 상태 조회 L(잠김)로 아직 로컬 입력 대기, 후속 P 확인 전 전체 완료로 표시하지 않는다.
로컬 문서 기록 명령에서 따옴표 구문 오류(exit1)가 한 번 발생했고 해당 명령은 실행되지 않았다. here-string으로 수정하여 기록. 설치 실패와 구분한다.
1C/CARLA/ROS2/SR/방화벽·미러 네트워크/전체 프로젝트 복제 미실행. 본체 src/tests/config 수정 없음. 일반 계정 환경 검증은 수행했으며 프로젝트 unittest/CARLA는 NOT_RUN.


## 2026-09-11 1B 최종 완료
로컬 비밀번호 입력 후 passwd --status taeho가 P(설정됨)를 반환(exit0). 비밀번호 문자열이나 해시를 읽지 않았다. 이전 L 상태는 입력 대기 당시 기록. WSL2/Ubuntu22.04/Python3.10/사용자venv/pip/기본 일반 사용자/D:배포판과4GiB스왑 활성 검증 모두 완료. 마감 C:63.739/D:133.419GiB. 1B PASS,1C·ROS2·SR·CARLA 실행 NOT_RUN 및 방화벽 변경 없음. 본체 폐루프 완료나 D1 최종 확정으로 해석하지 않는다.
