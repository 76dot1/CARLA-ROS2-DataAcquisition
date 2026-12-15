# Windows–WSL 호출 사전 점검 (2026-09-14)

## 범위와 결과

사용자 승인에 따라 기존 PowerShell 7의 새 프로세스와 기존 WSL Python만 사용했다. 서버 프로세스/포트 조회, CARLA import/API 접속, N1, 설치, 설정 변경, 코드 수정, commit/push는 하지 않았다. 기록 문서만 갱신했다.

- 새 PowerShell 7.6.5: -NoProfile -NonInteractive -Command로 실행, 종료 코드 0. 유효 정책 RemoteSigned. Windows 관리 스크립트 파일을 dot-source(함수만 로딩)하는 데 성공, 구문 오류 0. 관리 함수/Run 진입은 실행하지 않음.
- 기존 Ubuntu 22.04.5 LTS, 사용자 taeho, Python 3.10.12. 인터프리터 /home/taeho/.venvs/carla-project/bin/python.
- 관리 스크립트의 Get-M1WorkerArguments가 만든 배포판/사용자/작업 경로/Python/옵션 접두부를 사용하고, N1 진입점 대신 읽기 전용 Python -c 진단을 전달했다. 실제 Invoke-M1Worker의 로그 리다이렉션 및 -Run 전체 경로는 미검증.
- 한글·공백, 작업/출력/기록 경로, 실행 ID, 호스트, 셸 특수문자 리터럴: 전달 검사 모두 통과, WSL 종료 코드 0.
- CARLA 배포 패키지 메타데이터 0.9.16 확인. carla 모듈은 import하지 않음.
- 코드 40개 파일: 직전 구현 결과와 일치하며 Windows·WSL에서 읽은 해시도 모두 일치. Controller·경로·평가·runner 유지.
- WSL 실측 여유: C 59.16 GiB, D 133.01 GiB, / 953.35 GiB. 기준 C22/D25/WSL2 GiB 통과. / 수치는 가상 파일시스템 여유이며 D 물리 여유와 합산하면 안 됨.
- 기본 경로에서 Windows 호스트 주소 후보 172.29.80.1 확인. 이 주소의 CARLA 접근 가능성은 시험하지 않음.

## 이번 실패와 정정

첫 진단용 중첩 here-string 명령은 출력 없이 종료 코드 1이었다. 진단 명령의 문자열 구성과 Python 접두부 범위를 수정한 뒤 종료 코드 0을 확인했다. 프로젝트 4개 구현 파일은 변경하지 않았다. 첫 시도를 N1/CARLA 실패로 분류하지 않는다.

## 남은 확인과 상태

이번 결과는 호출 경로 사전 점검 PASS이며 N1은 NOT_RUN이다. 서버 현재 생존/신원/포트, 실제 Town02 및 실제 주행은 미검증이다. 다음 후보는 별도 승인된 Windows 읽기 전용 서버 신원 확인이다. 서버가 없거나 기록과 다르면 중지하며 새 시작을 자동 수행하지 않는다. WSLInterop 복구 성공을 의미하지 않는다.

이전 4파일 구현 단계의 110개 Python 시험 및 신규 120개 PowerShell 검사 결과는 대화 도구 출력에 있으며, 이번에는 전체 시험을 재실행하지 않았다. STATUS/NEXT_ACTIONS의 이전 최신 머리말은 이 갱신 이전 상태였으므로 과거 기록으로 보존한다.

상세 수치·해시: M1_WINDOWS_CALL_PREFLIGHT_2026-09-14.json.
