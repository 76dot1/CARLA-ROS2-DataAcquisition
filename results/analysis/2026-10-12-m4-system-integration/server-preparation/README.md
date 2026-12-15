# M4 서버 준비 — 읽기 확인 및 미실행 변경안

2026-10-12 19:38~19:42 KST에 확인했다. 서버/Client/RPC/센서 시작 0, 방화벽/레지스트리/ACL 변경 0, 외부 dump 폴더 생성 0. Windows CIM의 최초 sandbox 접근 실패는 읽기 권한으로 재조회해 해소했으며 CARLA 장애로 세지 않는다.

## 실제 현재값

- Windows CARLA/CrashReport 프로세스 0, TCP 2000~2002 관련 연결/리스너 0. `windows-readonly.json` 원문 보존.
- WSL Ubuntu-22.04 `wslinfo --networking-mode` = `nat`; eth0 `172.29.86.81/20`; default gateway `172.29.80.1`. Windows `vEthernet (WSL (Hyper-V firewall))`도 `172.29.80.1/20`, interface 33이다. WSL 관련 listener 0. WSL 127.0.0.1은 이번 Windows 서버 주소가 아니다.
- `.wslconfig`에는 swap=4GB/swapFile만 있고 네트워크 override는 없다. `/etc/wsl.conf`는 systemd=true. 어떤 설정도 변경하지 않았다.
- `HKLM\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps`는 존재하나 자체 값 없음. `CarlaUE4-Win64-Shipping.exe` 하위키는 **없음**. AeDebug에는 UserDebuggerHotKey=0만 확인되고 Debugger/Auto 없음.
- ProcDump는 PATH와 C:/Sysinternals, C:/Tools/Sysinternals, D:/Tools/Sysinternals의 procdump64.exe에서 찾지 못했다. 전체 드라이브 검색/설치하지 않았다.
- D: 여유 약195GB, C: 약34.3GB. `D:/CARLA`에 Authenticated Users Modify ACL이 있으며 diagnostics/dumps 폴더는 없다. 실제 서버 계정의 새 폴더 쓰기는 **NOT_RUN**이다.
- 현재 CARLA 실행파일 전용 기존 방화벽 규칙은 TCP/UDP 각1개, Public/Inbound/Allow, local/remote address 및 port 모두 Any다. 기본 Launcher가 만든 과거 listener는 0.0.0.0이었다. 기존 상태는 동일PC만의 접속 제한을 보장하지 않는다. 이는 기존 규칙의 관측이지 보안 사건이나 충돌 원인 판정이 아니다.
- 설치된 DefaultGame.ini에는 IncludeCrashReporter=False가 있다. 이 패키징 값만으로 런타임 자체 예외 처리 부재나 WER 성공을 확정하지 않는다.

## 승인용 구체 변경안 — 실행하지 않음

`scripts/prepare_m4_diagnostics.ps1`에 기본 읽기 전용 Plan, 별도 승인·관리자 검사 후 Apply, 동시 변경을 차단하는 Restore를 준비했다. PowerShell 구문 검사와 **실제 읽기 전용 Plan exit0**만 검증했다. Apply/Restore의 시스템 변경은 NOT_RUN이다.

1. 앱별 WER 키 하나만 새로 추가: DumpFolder(REG_EXPAND_SZ)=`D:\CARLA\diagnostics\dumps\m4sr-20261012-stopped-lead-01`, DumpType(DWORD)=1, DumpCount(DWORD)=2. 전역 LocalDumps/AeDebug를 바꾸지 않는다.
2. 위 새 dump 폴더를 만들며 ACL 변경은 하지 않는다. 관리자 쓰기 확인 후에도 서버 실행 사용자 쓰기 여부를 실제 출발 전에 따로 확인해야 한다. OneDrive 안에 dump를 두지 않고 결과에 목록/크기/해시/경로만 기록한다. 2GiB 이상 여유가 검사 기준이며 미니덤프 실제 크기 예측치가 아니다.
3. 정확한 기존 CARLA TCP/UDP 규칙 이름 두 개만 local=`172.29.80.1`, remote=`172.29.86.81`, localport=`2000-2002`로 좁힌다. Profile/Public, Allow, Enabled, program/protocol/remoteport는 유지한다. 방화벽 해제·새 공개 규칙·포트포워딩·네트워크 모드 변경은 없다. 세션 직전 주소가 바뀌면 재계획하고 중단한다.
4. 적용 전 두 규칙/앱별키의 기대 상태와 ActiveStore/PersistentStore 일치를 검사하고 JSON 백업한다. 이미 앱별키가 생겼거나 규칙이 달라졌으면 덮어쓰지 않는다.
5. 소유 서버·관련 프로세스/포트가 모두 사라진 다음 Restore한다. 이번에 만든 앱별 WER 키만 제거하고, 같은 두 규칙의 주소/포트를 원래 Any로 돌린다. **이 원복은 기존의 넓은 허용 상태를 복구하는 작업이므로 사용자 승인에 원복 범위까지 명시해야 한다.** 다른 설정이나 dump는 삭제하지 않는다. 제3자가 값을 바꿨으면 자동 원복을 거절한다.

WER는 이름별로 적용되므로 같은 실행파일 이름의 미확정 자식도 해당될 수 있다. DumpCount=2는 한 원서버/자식의 가능한 덤프를 보존하는 제한이며 첫 충돌에서 즉시 중단·해시 보존한다. 두 번째 서버를 허용받는다면 별도 Run ID/새 dump 폴더의 계획이 필요하고 이 스크립트의 첫세션 경로를 재사용하지 않는다.

**승인 후 관리자 PowerShell에서만 사용할 명령(현재 미실행):**

```powershell
# RecordDirectory는 신규 경로여야 함. ApprovalId는 이번 사용자 승인 기록 식별값.
& ./scripts/prepare_m4_diagnostics.ps1 -Action Apply -RecordDirectory ./results/analysis/2026-10-12-m4-system-integration/diagnostics-settings -UserApproved -ApprovalId '<이번 승인 식별값>'
# 서버/관련 포트 종료 확인 뒤, 같은 승인에 포함된 원복:
& ./scripts/prepare_m4_diagnostics.ps1 -Action Restore -RecordDirectory ./results/analysis/2026-10-12-m4-system-integration/diagnostics-settings -UserApproved -ApprovalId '<이번 승인 식별값>'
```

WER는 자체 충돌 보고 앱을 지원하지 않으며 덤프 수집을 보장하지 않는다. ProcDump는 현재 없어 무설치 대안이 아니다. 정확한 PID attach 방식은 별도 도구 확보/권한 승인 후 검토한다. 덤프가 있어도 PDB 없이는 모듈+주소 수준일 수 있다. [Microsoft WER](https://learn.microsoft.com/en-us/windows/win32/wer/collecting-user-mode-dumps), [WSL NAT 주소 설명](https://learn.microsoft.com/en-us/windows/wsl/networking).

## 기존 도구 재사용 경계

- `start_m1_town02.ps1 -Mode Start -InstallRoot D:/CARLA/0.9.16 -OutputDirectory <새 서버폴더> -Renderer Default -CaptureLogs`가 검증된 직접 Shipping.exe Launcher다. 부모 supervisor가 WaitForExit하여 종료코드를 기록한다. 실제 시작은 root 담당이며 현재 NOT_RUN.
- `invoke_m3_pi_preparation.ps1 -PowerShellExecutable <pwsh> -Mode Live -ActualAuthorized -ReceiptPath <server-started.json> -SupervisorReceiptPath <supervisor-start.json> -BeforePath <os-before-launch.json> -OutputDirectory <새 preparation-invocation>`를 재사용한다. 내부 observer의 단일 소유 프로세스·경로·부모·생성시각 검사, 240초 이상/300초 미만 준비 한도, 새 crash/fatal 차단 유지. 추가 동명 프로세스를 허용하지 않는다.
- observer는 현재 연결 주소를 기록하되 nonloopback을 자동 차단하지 않는다. M4 상위 도구가 Windows 로컬 주소/포트/소유 server PID와 WSL의 정확한 peer IP 및 runner PID/소켓을 대응시켜 별도로 검사해야 한다. 주소 관찰만으로 방화벽 격리를 대체하지 않는다.
- `m3_pi_window.ps1 -ReceiptPath <새 영수증> -OutputDirectory <checks> -Action Show/Inspect/Close`가 소유 UnrealWindow를 검증하고 Close는 WM_CLOSE만 보낸다. 종료 영수증·supervisor exit0·프로세스/포트 해제까지 확인해야 한다.
- 위 Launcher/observer/window는 Windows RPC를 사용하지 않아 WSL 주소로 방화벽을 좁히는 변경과 충돌하지 않는다. `m3_pi_session.py`의 127.0.0.1 precheck/run, 기존 scope 제한 `invoke_m3_pi_session.ps1`은 M4 실제 실행 경로로 사용하지 않는다.
- 공식 CARLA0.9.16 FCarlaServer::FPimpl은 RPC/streaming/secondary 생성에 port를 전달하며 설정 파서에서 검증된 bind-host 인자를 찾지 못했다. 임의 `-carla-rpc-host`를 만들어 쓰지 않는다. [공식 Server 코드](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Server/CarlaServer.cpp), [설정 파서](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Settings/CarlaSettings.cpp).

## 실행 후 확보할 자료

새 manifest·정확한 argv/서버 영수증/부모·경로·생성시각·명령줄/프로세스·TCP snapshot, stdout/stderr/Unreal.log 존재 여부, Application Error/WER 해당 시간대 원문, dump 목록·크기·SHA256, 정확한 종료코드와 포트 해제를 같은 Run ID로 묶는다. 미확인 추가프로세스·crash 재발이면 원본 보존 후 중단하고 단순 재시작하지 않는다. WER 수집 여부는 서버 종료 여부와 별도로 판정한다.
