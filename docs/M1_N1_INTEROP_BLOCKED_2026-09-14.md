# N1 재개 준비: Windows 명령 연동 확인 차단 — 2026-09-14

**CARLA 서버 시작0회 / 접속0회 / 주행0회, N1 NOT_RUN.** 사용자 승인대로 실패 후 다른 명령/경로로 추가 시도하지 않았다.

## 통과한 준비

- 기존 launcher PlanOnly 종료0: CARLA 프로세스0,2000~2002 포트 점유0, CanStart=true.
- 기존33파일+준비5파일 해시 일치. main HEAD fa7a84e, 기존 미커밋 유지, 최상위 .git lock 없음.
- 허용된 실행 권한으로 기존 Ubuntu-22.04를 시작하여 Ubuntu22.04.5/Python3.10.12/carla 패키지0.9.16 확인. CARLA Python 패키지는 importlib.metadata로 버전만 확인했고 서버에 접속하지 않음.
- Windows gateway172.29.80.1. 여유: WSL root1,023,933,652,992bytes, C63,909,404,672bytes, D143,067,525,120bytes. 준비 공간 기준 통과.
- Ubuntu /bin/sh 안의 command -v powershell.exe는 /mnt/c/WINDOWS/System32/WindowsPowerShell/v1.0//powershell.exe를 반환.

## 실패한 명령과 해석 경계

명령: `wsl.exe -d Ubuntu-22.04 -u taeho --exec powershell.exe -NoProfile -NonInteractive -Command "Get-Date -Format o"`

종료1: `WSL (296 - Relay) ERROR: CreateProcessCommon:818: execvpe(powershell.exe) failed: No such file or directory`.

앞선 셸 안에서는 경로가 발견됐지만 wsl --exec의 이름만 지정한 직접 실행은 실패했다. 이 차이는 실행 진입 방식/경로 해석을 확인할 단서다. PowerShell 설치 파일이 없거나 WSL Windows 연동 전체가 고장났다고 확정할 수 없다. 실제 세션 wrapper의 Python subprocess에서 같은 오류가 발생하는지는 아직 시험하지 않았다. 절대 경로/셸 경유/동일 Python 경유 대조는 실패 후 추가 시도 금지로 수행하지 않았다.

이 오류는 이전 제한환경의 E_ACCESSDENIED와 다르다. 이번 WSL 시작/조회는 허용된 실행 권한에서 성공했다. 서버 준비를 더 진행하지 않았고 CARLA 시작 출력/서버 영수증/run 결과는 생성하지 않았다.

## 변경·남은 상태

Ubuntu 배포판은 이번에 실제 시작했다. 종료 명령을 실행하지 않았으며 이후 계속 실행 중인지 별도 재조회하지 않았다. CARLA 실행/접속·설정 변경·설치·코드 수정·시험 재시도·commit/push 없음. 진단 요약/상태 문서만 기록했다.

다음 후보는 별도 승인된 WSL→Windows 명령 실행 경로의 읽기 전용 비교다. N1 자동 재개나 새 설치/설정 변경의 근거가 아니다. 기존 정상 시험 횟수는 소모하지 않았으며 준비 차단 이력으로 보존한다.
