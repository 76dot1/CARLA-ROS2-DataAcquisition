# CARLA 호출스택 확보 준비 — 설정·실행 미수행

기존 [서버 진단](M3_LANE_SERVER_DIAGNOSIS_2026-10-12.md)의 `ucrtbase.dll / 0xC0000409 / 데이터7`은 종료 기전이며 유발 원인은 UNKNOWN이다. 추가 PID는 서버 자식이나 역할 미확정이다. 보호 게이트·Launcher·실행 인자는 그대로 유지한다. Radar 성능 판정은 NOT_RUN이다.

## 최소 선택안

| 방식 | 적합성 및 다음 승인 내용 |
|---|---|
| WER LocalDumps | 설치가 필요 없는 Windows 기능. `HKLM\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\CarlaUE4-Win64-Shipping.exe`만 대상으로 설정하는 안. 관리자 권한·레지스트리 변경 승인이 필요하다. **파일 이름 기준이지 절대경로나 PID 한정이 아니다.** 같은 이름의 미확정 자식도 대상일 수 있다. CARLA의 자체 충돌 처리와 호환 여부는 미검증이다. |
| ProcDump | 현재 PATH와 확인한 Sysinternals 경로에서 찾지 못했다. 설치/다운로드 없이 즉시 사용 가능하다고 볼 수 없다. 별도 확보 승인 후 소유 서버 PID에만 붙이는 방식은 대상 구분이 더 명확하다. 프로세스 이름 대기나 Launcher 대체 시작은 사용하지 않는다. |

다음에 **WER 앱별 설정 승인**을 먼저 검토하는 것이 최소 설치안이다. 기존 해당 키가 있으면 원래 값을 보존하고 변경 범위·복구값을 확정한 뒤 적용한다. 이번에는 키 조회/생성/수정 및 복구 스크립트 실행 모두 하지 않았다. 자동 디버거와 중복 설정하지 않는다. WER는 자체 crash reporter를 사용하는 앱을 지원하지 않으므로 성공을 보장하지 않는다. [Microsoft LocalDumps 설명](https://learn.microsoft.com/en-us/windows/win32/wer/collecting-user-mode-dumps).

설계값: DumpFolder=`D:\CARLA\diagnostics\dumps\<새 Run ID>`(REG_EXPAND_SZ), DumpType=1(미니덤프, 호출스택 우선), DumpCount=10(REG_DWORD). 동일 폴더를 다음 실행에 재사용하지 않는다. 상한 초과 시 오래된 덤프가 교체되는 기능이 있으므로 첫 충돌 후 즉시 목록·해시와 함께 보존하고 반복 실행하지 않는다. 같은 이름의 자식 덤프와 원서버 덤프는 PID/생성시각으로 구분한다.

미니덤프 크기는 스레드·포함 메모리에 따라 달라 사전 확정 불가다. **예산 제안은 여유 2GiB 이상**이며 예상 실제 크기를 측정한 값은 아니다. 전체 메모리가 필요하면 별도 승인으로 DumpType=2를 검토한다. 그 경우 수 GiB 이상일 수 있고 사용 메모리를 확인해 여유 공간을 다시 산정한다. 이번에 외부 저장 폴더를 생성하거나 ACL을 변경하지 않았다. 실제 적용 전 서버 실행 계정의 새 폴더 쓰기 권한, 디스크 공간, 보존 위치를 확인해야 한다. OneDrive 동기화 밖에 보관하고 덤프는 Git/공개 업로드 대상에서 제외한다.

ProcDump가 추후 확보된 경우의 **미실행 템플릿**은 `procdump64.exe -mm -e -n 1 <새 소유 서버 PID> <새 덤프 폴더>`다. `-e`는 처리되지 않은 예외, `-mm`은 스택을 포함한 미니덤프다. `-i` 전역 설치, `-x` 대체 실행, `-r` 복제, `-k` 강제 종료, `-o` 덮어쓰기, `-e 1` 모든 1차 예외 수집은 이번 최소안에서 제외한다. EULA/접속 권한도 적용 시 확인한다. [Microsoft ProcDump 설명](https://learn.microsoft.com/en-us/sysinternals/downloads/procdump).

## 기존 실행 도구와 다음 근거

1. 새 승인·관찰 준비·Run ID를 확보하고 기존 프로세스/포트 사전검사를 통과한다. 실행 파일은 기존 `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`. 실행 방식·인자·정지 Radar 4장면은 변경하지 않는다.
2. WER안이면 승인된 앱별 설정/출력 폴더를 시작 전에 확인한다. ProcDump안이면 기존 Launcher 영수증의 PID·절대경로·시작시각·부모를 확인한 후 연결하고 attach 성공 로그를 남긴다. 이미 종료됐거나 신원이 다르면 붙이지 않는다. 미확정 추가 CARLA 프로세스는 계속 차단한다.
3. 최소 보존: invocation/source manifest, 시작·종료 영수증과 exit code, stdout/stderr/가능한 Unreal 로그, 원·자식 PID/PPID/경로/명령줄/생성시각 및 조회 실패 상태, 해당 시각 TCP 소유 PID·주소·포트, Application Error/WER 원문과 Report ID, 덤프 목록·크기·SHA256 및 수집기 로그.
4. 비정상 종료면 Runner 진입 금지, 추가 실행 금지. 관련 프로세스·포트 종료와 덤프 저장 완료를 구분해 확인한다. 다음 단계에서 WinDbg 등의 분석 도구와 일치하는 심볼(PDB)을 확보해야 함수 수준 호출스택을 해석할 수 있다. 심볼이 없으면 모듈+주소 수준에 그칠 수 있으며, 덤프 확보만으로 원인 규명을 보장하지 않는다.

**준비 상태:** 방법 설계 완료, 수집 설정 적용 NOT_RUN, 덤프 획득 NOT_RUN. 재실행 준비 완료가 아니다. 서버 생존·기존 RPC 준비 게이트·정리 소유권이 확인된 뒤에만 Radar Runner로 들어간다. 이번 서버/Client/RPC/레지스트리/설치/방화벽 변경 0.
