# M3 직선 PI — 기존 RPC 장애 분석과 단일 연결 진단계획

작성일: 2026-10-10. **PLAN_ONLY / NOT_EXECUTED. RPC 장애는 NOT_RESOLVED / NOT_VERIFIED, 직접 원인은 NOT_CONFIRMED.**

RPC는 클라이언트가 서버에 함수를 요청하고 응답받는 통신이다. 이번에는 저장 기록과 현재 소스만 읽었다. 서버 시작·CARLA import·Client 생성·RPC·차량/센서 생성·tick·actual·모델 추론·테스트 재실행은 모두 0회다. 파일 해시 및 JSON 문서 검사는 Python 표준 라이브러리만 사용했다. 이 문서는 구현 완료나 실행 허가가 아니다.

## 1. 작업 경계와 정확한 실패 단계

직전 사용자 지시는 임시폴더 ERROR 12건 재확인과 Endpoint 종료 조건의 **오프라인 구현·검증만** 승인했다. 당시 이미 존재한 Endpoint 구현을 다시 만들거나 되돌리지 않고 재검증했다. 그 이전 파일럿 보고서의 “다음 RPC 진단”은 제안이었으며 승인이 아니었다. 이전 actual 승인 및 관찰 준비 답변도 새로운 서버/Client 승인으로 재사용하지 않는다.

직전 근거 `results/resume/2026-10-10-endpoint-offline-recheck-02/`에는 동일 29개=28 PASS/1 SKIP, Endpoint 포함 72개=71 PASS/1 SKIP, FAIL/ERROR 0, 각각 exit 0이 있다. 두 집합은 중복되며 고유 72개다. CARLA 등 import 차단과 시도 0, 소스 303개 불변 기록이 있다. 이 작업은 RPC 장애를 검사하거나 해결한 작업이 아니다. 확인한 최신 상태문서와 해당 결과 폴더들에는 별도 새 RPC 진단 결과가 없다. 파일 부재를 PC 전체의 미실행 증명으로 확대하지 않는다.

실패한 파일럿은 `m3pi-20261010-straight-pilot`이다. 실행 명령은 다음과 같이 **과거 receipt에 기록**돼 있다.

```text
D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/m3/m3pi-20261010-straight-pilot-checks/server_precheck.py baseline
```

검사 exit 1. `server_precheck.py:10` → `SessionObserver.snapshot('localhost')` → `src/autonomy/adapters/m1_session_adapter.py:87`의 `client.get_server_version()` → 같은 파일 69행의 호출에서 실패했다.

```text
RuntimeError: time-out of 30000ms while waiting for the simulator, make sure the simulator is ready and connected to localhost:2000
```

Client 생성 시도 1회, 첫 원격 서버 버전 조회 성공 0회. `snapshot`의 전체 예산은 60초이며 각 호출에는 `min(30, remaining)`이 설정된다. 오류 문구로 실제 적용된 버전 조회 timeout 30000ms를 확인한다. 이것은 서버 준비 대기시간 30초라는 뜻이 아니다. 검사기 아래쪽의 별도 `client.set_timeout(10)`은 도달하지 않은 코드다.

`get_world`, 지도 조회/변경, actor 생성, tick, runner, Controller, 양의 throttle 이전에 중단했다. Baseline/Candidate 주행은 각 0회이며 Candidate는 `NOT_RUN_BASELINE_GATE_FAILED`다. 준비된 `invoke_once.py`와 `runner_console.ps1`의 존재는 실행 증거가 아니다.

## 2. 확보된 증거와 시각의 한계

아래 경로는 프로젝트 루트 기준이다. 원본을 수정하거나 과거 판정을 다시 쓰지 않았다.

| 구분 | 파일 또는 범위 | 확인할 수 있는 내용 |
|---|---|---|
| 실패 검사 | `results/m3/m3pi-20261010-straight-baseline-01-checks/precheck-failure.json` | 명령, exit 1, timeout 문구, traceback 위치, 실행 환경, 미실행 범위 |
| 실패 당시 준비 | `results/m3/m3pi-20261010-straight-pilot-checks/before.json`, `server_precheck.py` | Python 메타정보·303개 소스 해시·호출 순서 |
| 서버 실행 | `results/m3/m3pi-20261010-straight-baseline-01-server/server-plan.json`, `server-started.json` | launcher 계획, 인자, 실행파일, PID, UTC 생성시각 |
| startup | 같은 서버 폴더의 `stdout.log`, `stderr.log` | 초기화/렌더 설정 출력, stderr 0 bytes. 지정한 `Unreal.log`는 없음 |
| 서버 신원/종료 | baseline checks의 `server-window-show.json`, `server-window-close.json`, `environment-after.json`; server의 `server-observation.json` | 창·포트 소유권, WM_CLOSE, exit 0, 해제 |
| 최종 파일럿 | pilot checks의 `final-assessment.json`, `preservation-after.json`, `output-manifest.json` | BLOCKED_PRECHECK / NOT_RUN 및 보존 |
| 성공 비교 A | `results/m3/m3urban-20261010-endpoint-01-checks/`의 `before.json`, `server-precheck.json`, `diagnostics.json`, `runner-receipt.json`, `assessment.json`와 대응 server 폴더 | Python·성공 RPC event·actual·정상 종료 |
| 직전 작업 | `results/resume/2026-10-10-endpoint-offline-recheck-02/` | 29/72개 재검증, 실제 실행 0, 기존 원본 보존 |
| 현재 소스 | `scripts/start_m1_town02.ps1`, `src/autonomy/adapters/m1_session_adapter.py` | 실행/timeout 경계. 두 파일의 A·B manifest·현재 SHA256 모두 일치 |

실패 검사 증거는 도구 출력 `f50d81 / eadd51`를 실행 후 전사한 JSON이다. 원래 리다이렉트된 stderr나 전체 원본 traceback 파일은 아니다. traceback의 파일·행과 예외 문구는 있지만, 메모리에 있던 `observer.events`는 실패 후 파일로 저장되지 않았다. 따라서 **요청 시작/종료 UTC, 정확한 측정 소요시간, 서버 생성→요청 간격은 NOT_RECORDED**다. 30초는 설정/예외상의 timeout이고 별도 실측 경과시간이 아니다.

실패 서버의 저장 시각:

| 사건 | 저장 UTC 또는 UTC로 변환한 시각 | 해석 |
|---|---|---|
| PID 8984 생성 | 2026-10-10T13:10:13.1626863Z | 실제 프로세스 생성시각 |
| 창 Show/포트 검사 | 13:11:03.8155827Z | 약 50.653초 후; visible=true, minimized=false, 당시 foreground=false |
| RPC 시작/종료 | NOT_RECORDED | 위 창 검사 시각을 요청 시각으로 대체하지 않음 |
| WM_CLOSE | 13:11:57.9618775Z | 실행파일·PID·생성시각·세 포트 신원 재확인 |
| 서버 exit 0 관측 | 13:11:59.6956044Z | EXIT_OBSERVED |
| 프로세스/포트 해제 확인 | 13:12:17.5883009Z | NoRemainingProcess=true, PortsReleased=true |
| 실패 receipt 작성 | 13:13:05.968449Z | 사후 기록 시각이며 RPC 요청 시각이 아님 |

launcher의 `server-started.json.ObservedAt`은 소스상 프로세스를 만들기 전에 넣은 값이므로 생성 완료 시각으로 쓰지 않는다. 실제 `CreatedAt`을 사용한다. 포트 검사는 Show/Close 시점의 스냅샷이며 RPC 요청 전후 정확한 시점이나 중간 생존 연속성을 증명하지 않는다.

stdout의 타임스탬프가 있는 출력은 13:10:13.502부터 13:10:18.503까지 초기화/렌더 설정을 포함한다. 마지막에는 시각 없는 `Listening at 0.0.0.0:2002`와 `Disconnecting all secondary servers`가 있다. 이 두 줄의 발생 시각은 알 수 없고, 2002 로그는 2000의 RPC 응답 준비를 증명하지 않는다. Show/Close의 2000·2001·2002는 모두 `0.0.0.0`, 소유 PID 8984, State 2(Listen)다. 열린 포트·정상 창·exit 0은 RPC 성공과 다른 사실이다.

## 3. A 성공환경 / B 실패환경 / C 권장환경

A는 Baseline Endpoint actual 성공환경이다. 성공한 서버 버전 event가 있다는 점을 확인했으며, A의 모든 실행 보안 설정을 복원한 것은 아니다. C는 **제안이며 아직 실행하지 않았다.**

| 항목 | A: Endpoint actual | B: 직선 PI 사전검사 실패 | C: 별도 승인 후 단일 진단 |
|---|---|---|---|
| Python 버전·아키텍처 | before.json: 3.12.14, MSC v.1944, 64 bit AMD64 | before.json: 동일; 실패 프로세스 내부 출력은 별도 없음 | 동일 Windows Python 요구, 실제 프로세스의 버전·64비트 기록 |
| 실행파일 | runner receipt: `D:/CARLA/client-check/Scripts/python.exe` | 실패 명령에 동일 절대경로 명시 | 이 경로 고정, 자동 다른 Python 선택 금지 |
| CARLA 버전 | 로컬 distribution 0.9.16, 실제 서버 응답 0.9.16 | 사후 로컬 distribution 0.9.16, 서버 버전 NOT_VERIFIED | distribution/import 위치를 요청 전 기록, 응답 원문 별도 기록 |
| CARLA import 경로 | 당시 `carla.__file__` 별도 receipt 미확인 | 실패 당시 `carla.__file__` 미기록 | 기대 설치영역 `D:/CARLA/client-check/Lib/site-packages/carla/`인지 실제 확인. 경로가 같다고 과거 동일 모듈을 단정하지 않음 |
| 서버 실행파일/작업폴더 | 아래 공통 경로 | 동일 | 동일 |
| 기본 서버 인자/renderer | Town02 요청, windowed 1280×720, Low, nosound, RPC2000, NoSplash, Default | 동일 | 동일, DX11 등 변경 금지 |
| 로그 수집 인자 | CaptureLogs 없음, Stdout/Stderr=null | CaptureLogs 사용, 아래 5개 로그 인자 추가 | B와 같은 기존 CaptureLogs 옵션 고정, 새 출력경로만 사용 |
| host/port | actual runtime에 localhost, 기존 runner/adapter 2000. 별도 성공 precheck JSON 자체의 host 필드는 없음 | 실패 문구·검사 소스: localhost:2000 | `127.0.0.1:2000` 한 주소만 |
| Windows/WSL | Windows Python·Win64 서버 | Windows Python 명령·Win64 서버. WSL 경유 근거 없음 | Windows 호스트에서 실행, WSL·호스트 게이트웨이 미사용 |
| 주소/네트워크 경계 | localhost의 당시 주소 해석 미기록 | localhost의 IPv4/IPv6 해석 및 제한 환경의 loopback 접근 미검증 | 명시적 IPv4 loopback. sandbox와 host가 같은 통신 접근권을 가진다고 가정하지 않음 |
| startup→RPC | 저장된 성공 precheck event의 첫 server_version은 생성 후 약 234.077초; 요청 자체 elapsed_s 약 2.031초 | 요청 시각/간격 미기록 | 아래 고정 준비 절차와 실제 요청 시각을 모두 보존 |
| 실행 권한 | 일반 환경의 프로세스/포트 열람 실패 뒤 승인된 확장 읽기 기록 있음. 성공 RPC 자체의 tool mode/Windows token 미기록 | 서버 require_escalated, 실패 검사 use_default sandbox로 전사됨 | 별도 승인된 Windows 호스트 실행 문맥으로 서버·검사/관측을 맞춤. 불가능하면 차단 |
| 환경변수 | 실패/성공 RPC 프로세스별 원본 snapshot 없음 | 동일 | 필요한 Python 경로 관련 변수만 제한적으로 기록, 전역 변경 없음 |
| 실제 지도 | 최초 Town10HD_Opt → 빈 서버 확인 후 기존 준비 절차로 Town02 | 조회 전 실패, NOT_VERIFIED | 지도 조회/변경하지 않으므로 NOT_VERIFIED 유지 |

공통 서버 실행파일은 `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`, 작업폴더는 `D:/CARLA/0.9.16`이다.

공통 실제 인자 8개:
`/Game/Carla/Maps/Town02 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash`.

B의 추가 인자는 `-log -stdout -FullStdOutLogOutput -FORCELOGFLUSH -abslog="<B server 폴더>/Unreal.log"`이다. launcher 코드가 같아도 A/B 실행 인자는 완전히 같지 않다. B의 기존 launcher invocation은 `./scripts/start_m1_town02.ps1 -Mode Start -OutputDirectory results/m3/m3pi-20261010-straight-baseline-01-server -CaptureLogs`이며 서버 receipt와 일치한다. A의 원래 launcher 명령줄 자체는 독립 receipt로 확인하지 못했지만, 실제 인자와 로그 비활성은 server-started.json에 있다.

A의 PID는 12052, 생성UTC `2026-10-10T04:42:26.8473072Z`다. 성공 precheck event의 server_version 시작은 `13:46:20.923817+09:00`, 종료 `13:46:22.959654+09:00`이다. **234.077초는 저장된 성공 검사 안의 첫 요청까지의 간격이며 서버 최초 RPC까지의 간격이나 필수 준비시간이 아니다.** 그보다 앞선 지도 불일치 검사도 diagnostics에 있으나 정확한 요청 시각은 없다.

`require_escalated`는 도구의 제한 환경 밖 실행 문맥을 뜻하며 Windows 관리자/UAC 권한을 확인한 것과 같지 않다. 사용자 계정·방화벽·토큰·전체 환경변수 차이를 추정하지 않는다.

## 4. 확인된 사실과 원인 후보

| 등급 | 내용 | 근거와 한계 |
|---|---|---|
| CONFIRMED — 현상/단계 | 첫 서버 버전 RPC에서 30000ms timeout, 주행 전 차단 | 오류 receipt 및 해당 소스. **직접 원인 CONFIRMED 항목은 없음** |
| CONFIRMED — 환경 차이 | B의 서버/검사 tool 실행 문맥이 다름; A/B 로그 수집 옵션이 다름 | receipt/launcher 인자. 차이가 원인이라는 뜻은 아님 |
| SUPPORTED_HYPOTHESIS | 제한 실행 환경에서 호스트 loopback 접근에 문제가 있었을 가능성 | B의 다른 실행 문맥과 프로세스/포트 읽기 제한 기록. RPC 차단 정책/네트워크 오류를 직접 관측한 자료는 없음 |
| SUPPORTED_HYPOTHESIS | 포트가 열린 뒤에도 서버 RPC 응답 준비가 안 됐거나 응답성이 나빴을 가능성 | 첫 요청 무응답, B 준비시간 누락, startup 로그 제한. 준비가 늦었다고 확정 불가 |
| NOT_VERIFIED | localhost가 IPv6 등 다른 주소로 해석되었을 가능성 | 당시 주소 해석/소켓 추적 없음. IPv4 listener만으로 IPv6 원인을 확정 못함 |
| NOT_VERIFIED | 모듈 경로·보안 토큰·환경변수·방화벽 또는 로그 수집 옵션의 영향 | 실행파일/버전 일부는 같으나 원인 비교 데이터 없음 |
| 근거 없음 | PI 후보·gain·신호 ROI·GNSS/IMU·경로·차량 physics가 이번 timeout을 일으켰다는 주장 | 관련 주행 코드에 도달하지 않았음 |

C는 Windows 호스트 문맥·명시적 IPv4·준비시간·증거 수집을 고정하는 **연결 가능성 확인**이다. 한 번 PASS하더라도 바뀐 여러 조건 중 어느 하나가 과거 원인이었다고 확정할 수 없다.

## 5. 향후 단일 서버·단일 RPC 절차 — 현재 미승인

**공통 상한:** 새 서버 최대 1회, Client 생성 최대 1회, `get_server_version()` 정확히 1회(사전 차단 시 0회), 주소/timeout 변경·같은 서버 재연결·자동 재시도 0회. 이 횟수는 명시적 API 호출 기준이며 라이브러리 내부 패킷 수를 주장하지 않는다.

1. **승인 및 출력 예약.** 이 계획에 대한 새 사용자 승인을 확인한다. 후보 session ID는 `m3rpc-20261010-version-only-01`이며 미사용인지 다시 확인한다. 이미 존재하면 덮어쓰지 않고 시작 전 차단한다. 새 `results/diagnostics/<session>-checks/` 및 launcher 전용 `<session>-server/`를 사용한다. server 폴더는 launcher가 생성하므로 미리 만들지 않는다. 승인 시각·정확한 명령/작업폴더·계획/소스 해시·count 상한을 기록한다.
2. **접속 없는 사전검사.** 해당 Windows 호스트에서 기존 CARLA 프로세스와 2000–2002 점유/연결, 알려진 프로젝트 Client/runner 중복, canonical launcher의 디스크/설치파일 조건을 읽는다. 접근 거부를 빈 목록으로 취급하지 않는다. 기존 프로세스 정리나 포트 회수를 하지 않는다. Python 경로/버전/64비트·CARLA distribution/import 경로·실행 문맥을 검증한다. 실제 실패 프로세스와 비교 가능하도록 제한된 Python 관련 환경변수만 기록하고 전체 환경/비밀/계정 정보를 수집하지 않는다. CARLA import는 이 후속 승인 작업에서만 하며 Client는 아직 생성하지 않는다.
3. **서버 1회 시작.** 기존 launcher에 `-Mode Start -InstallRoot D:/CARLA/0.9.16 -Renderer Default -CaptureLogs -OutputDirectory <새 절대경로>`를 준다. 현재 launcher·옵션을 바꾸지 않는다. PID·실행파일·UTC 생성시각·인자·stdout/stderr·supervisor를 보존한다. 기록 실패 후 중복 시작하지 않는다.
4. **준비 관측.** 생성 시점부터 **240초 경과 후** 단일 요청을 허용하도록 제안한다. 이는 A의 저장 성공 간격을 참고한 보수적 계획값이며 필수 준비시간의 실측 결론이 아니다. 준비 한도는 생성 후 300초다. 한 번에 최대 5초 간격으로 수동적인 OS 프로세스/포트/로그 상태를 관측하고, 해당 PID의 Unreal 창은 기존 신원 확인 후 표시한다. PID·실행파일·생성시각 일치, 소유 RPC2000 listener, 세 포트의 타인 점유 없음, 정상 창, 알려진 fatal/exit 없음, 증거 기록 가능을 확인한다. 300초까지 조건 미충족/접근 거부/비정상 종료면 RPC 없이 차단한다. TCP 연결 탐침도 추가하지 않는다. 이 조건은 요청 자격이며 RPC READY를 입증하지 않는다.
5. **단일 요청.** Windows 호스트의 위 Python으로 별도 최소 검사기를 1회 실행한다. 그 검사기는 승인 후 작성·정적 검토하고, 원자적 중복 방지 기록을 Client 생성 전에 남긴다. 로컬 import 정보와 시작 증거를 먼저 저장한 뒤 `carla.Client('127.0.0.1', 2000)` 1회 → `set_timeout(30.0)` → `get_server_version()` 1회만 수행한다. UTC와 단조 시계(시스템 시각 변경의 영향을 받지 않는 경과시간용 시계)를 호출 직전/직후 기록한다. 반환 버전 원문 또는 예외 종류·메시지·전체 traceback을 성공/예외 양쪽에서 저장한다. 기록 실패나 중단도 재실행하지 않는다.
6. **연결 종료 및 서버 정상 종료.** 검사 프로세스의 exit/완료를 확인한다. 성공/실패와 무관하게 서버 신원을 다시 확인하고, 기존 검증된 WM_CLOSE 절차로 소유 창에 1회 종료 요청한다. 새 세션 receipt를 쓰며 과거 PID/생성시각을 재사용하지 않는다. 한 번에 5초 이하 관측으로 최대 60초 기다려 supervisor의 `EXIT_OBSERVED/ExitCode=0`, 감독 프로세스 완료, 해당 서버/검사 프로세스 소멸과 2000–2002 해제를 확인한다. 강제종료/재시작은 하지 않는다.
7. **판정 후 종료.** RPC 결과와 lifecycle(시작부터 정리까지의 상태)을 따로 저장하고 아래 기준으로 집계한다. stdout/stderr·예외·종료 receipt·해시를 보존한 뒤 보고하고 멈춘다. 같은 서버에서 localhost/게이트웨이/다른 Python으로 재연결하거나 주행으로 이어가지 않는다.

기존 `SessionObserver.snapshot`과 `server_precheck.py`는 성공 뒤 world/map/actor 조회와 선택적 지도 변경까지 이어지므로 **후속 최소 진단에서 호출하지 않는다**. 현재 `scripts/carla_connection_probe.py` 등 다른 연결 검사기도 승인 범위를 검토하지 않은 채 실행하지 않는다.

금지 호출: `get_world/load_world/reload_world`, `world.tick/wait_for_tick`, `spawn_actor/try_spawn_actor`, 센서·차량 제어, Traffic Manager, 지도·날씨·신호·spectator·world settings 변경. 서버 자체의 내부 시뮬레이션 진행과 사용자가 호출하는 tick을 구분한다. 본 진단은 Client의 tick 호출 0회이며 서버 내부 frame 정지를 보장하는 시험이 아니다.

## 6. 시작 전·실행 중·종료 후 안전 조건

- 시작 전: 이번 진단 승인이 없으면 시작 0회. 다른 프로세스/포트 점유, 불확실한 권한/환경, 증거 저장 불가, 기존 output 존재, 소스 변경 미확인 시 차단한다.
- 실행 중: 소유 서버 신원·로그·작업 상한을 유지한다. Client 생성 실패도 예외 기록 후 종료 절차로 간다. timeout 30초를 늘리거나 재시도하지 않는다. 검사 프로세스가 timeout 이후에도 반환하지 않는 경우 외부 감독 예산 45초에서 이상으로 기록하고 서버 정상 종료 절차를 시작하되, 전체 traceback/exit를 얻었다고 주장하지 않는다. 서버 종료로도 남는 프로세스는 보고하며 추가 종료 권한을 요청한다.
- 정리 중: 신원이 일치하지 않는 서버에 WM_CLOSE를 보내지 않는다. 창 부재, 종료 receipt 누락, nonzero exit, 남은 포트 또는 검사 프로세스는 정상 정리 확인 실패다. 재시도/강제종료 없이 증거와 잔존 상태를 보고한다.
- 종료 후: 코드/설정/테스트/기존 result 해시를 대조한다. 새 진단 결과는 기존 파일럿 판정과 분리한다. 원격 main·OneDrive 상태를 확인했다고 쓰지 않는다.

## 7. 결과 판정 기준

`rpc_outcome`, `lifecycle_outcome`, `version_compatibility`, `overall_status`를 따로 기록한다. 기록이 불완전한 상태를 성공으로 채우지 않는다.

| 전체 판정 | 조건 |
|---|---|
| RPC_PASS | get_server_version 1회 정상 응답, 예외 없음, 검사 정상 완료, 서버 정상 exit 0 및 포트/관련 프로세스 해제 증거까지 확인 |
| RPC_TIMEOUT | 요청을 시작했고 30초 timeout 예외를 기록했으며 서버 정상 종료/해제 확인. 응답 완료가 없다는 사실만으로 정확히 timeout이었다고 추정하지 않음 |
| BLOCKED_PRECHECK | 점유/환경/준비 실패 등으로 get_server_version 요청 0회. 시작된 소유 서버가 있다면 정상 정리 확인 필요 |
| SERVER_EXIT_FAILURE | RPC 성공/timeout/미요청 여부와 관계없이 시작된 서버의 정상 종료 또는 포트/관련 프로세스 해제를 검증하지 못함. 최우선 전체 판정 |

정리 실패이면 `overall_status=SERVER_EXIT_FAILURE`가 우선하지만 원래 `rpc_outcome=PASS/TIMEOUT/NOT_REQUESTED`를 그대로 남긴다. 서버를 시작하지 않고 차단한 경우 정리는 N/A이며 SERVER_EXIT_FAILURE로 만들지 않는다.

timeout 아닌 예외·Client 생성 실패·검사 중단은 위 네 상태에 억지로 끼워 넣지 않고 보조 예외 판정 `RPC_ERROR` 또는 `INCOMPLETE`와 발생 단계를 보존한다. 정상 응답의 버전이 0.9.16과 다르면 연결 응답 여부와 별도로 `version_compatibility=MISMATCH`를 표시하고 주행 재개를 차단한다. RPC_PASS 자체는 통신/정리 판정이며 호환성·지도·센서·주행의 종합 PASS가 아니다.

향후 RPC_PASS가 나와도 과거 파일럿 `BLOCKED_PRECHECK / NOT_RUN`은 바꾸지 않는다. READY, Endpoint 성능, PI 개선 효과, M3 완료로 해석하지 않는다.

## 8. 실패 시 보존할 증거와 재시도 금지

새 checks에 승인 범위, command/argv/cwd, Python·CARLA 로컬 메타정보, 실행 문맥, 서버 PID/생성UTC/실행파일, 사전·요청 직전·요청 직후·종료 후 OS 관측을 저장한다. 요청 시작 receipt를 호출 전에 디스크에 남기며 성공/예외와 무관하게 종료 receipt를 작성하도록 설계한다. 검사 stdout/stderr는 처음부터 새 파일로 저장한다.

준비 시각, 마지막 startup 로그, 실제 timeout, 시작/완료 UTC·경과시간, 반환/전체 traceback, API 호출 횟수, supervisor/server/client 종료 코드, WM_CLOSE 결과, 잔존 프로세스/포트와 파일 해시를 보존한다. `Unreal.log`가 없으면 MISSING, 시각이 없으면 NOT_RECORDED다. 파일을 만들거나 도구 출력을 전사해 원래 원본인 것처럼 채우지 않는다.

첫 요청 실패 뒤 동일 서버·다른 주소·다른 환경·timeout 변경으로 추가 검사하지 않는다. 불완전한 자료와 남은 가설을 보고하고 별도 후속 진단 승인을 받는다.

## 9. 실제 주행시험 재승인 전 확인할 사항

RPC 진단 정상 종료와 원본 증거, 0.9.16 호환성, 소유 프로세스/포트 해제, 이전 설정/소스 보존을 먼저 검토한다. 그 뒤 **별도의 actual 준비/실행 승인**에서 실제 지도·빈 actor 조건·geometry/정지선·차체/physics·GNSS/IMU READY·초기조건·Controller 초기화·관찰 화면·단일 tick 주체·cleanup을 확인해야 한다. 이 점검들을 버전 조회 승인에 포함시키지 않는다.

직선 Baseline/Candidate의 고정 시나리오·평가창·기준 및 설정 차이 1개를 재확인하고 각각 새 세션/출력/상한을 승인받는다. Baseline 실패 시 Candidate 미실행 원칙과 자동 보충 0회를 유지한다. 과거 사용자 관찰 준비 답변을 다시 쓰지 않는다.

상태 유지: Baseline Endpoint actual PASS; Endpoint 오프라인 재검증 PASS와 선택적 지도 검사 SKIP 1; 직선 파일럿 BLOCKED_PRECHECK/NOT_RUN 및 두 actual 각 0회; Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D; 기본 Controller Baseline, 후보 1 미채택; Overshoot/신호 ROI OPEN ISSUE; Curve Lead RESEARCH/PAUSED; M3 전체·M4·M5 미완료.

## 10. 이번 변경 및 Git 보존

시작 HEAD/main은 `8f9914a86d1f831563b457260b7f434609dbcb03`으로 기존 보고와 일치한다. modified 11 / untracked 118(전체 파일 기준) / staged 0 / Git lock 0이었다. 원격 main은 NOT_VERIFIED다. Git fetch/stage/commit/push/reset/clean/stash는 하지 않았다.

추가 문서는 이 계획서 1개다. STATUS.md, NEXT_ACTIONS.md, CHATGPT_HANDOFF.md, docs/DEVELOPMENT_LOG.md에는 이 계획 결과만 앞에 누적하고 기존 바이트를 보존한다. 기존 PROJECT/DECISIONS를 포함한 다른 파일과 소스·설정·테스트는 수정하지 않는다. 구현 설계 변경이 없어 새 구현 결정으로 기록하지 않는다.

보존 감사 경로: `results/analysis/2026-10-10-rpc-diagnostic-plan-01/`. 시작 `before.json`, 문서 4개 이전 바이트 사본, 종료 `preservation-after.json`을 별도로 저장한다. 시작 Git 가시 파일 637개, 소스·설정·테스트 303개, 선택된 기존 원본/검사/manifest 143개의 SHA256을 대조한다. 이 범위 밖의 모든 대용량 raw를 새로 복제/전수검사했다고 주장하지 않는다. 프로그램 시험은 다시 실행하지 않고 파일 보존/문서 형식만 검사한다.

최종 대조 수치는 `preservation-after.json`을 기준으로 한다. 예상 변경은 누적 문서 4개와 새 계획서 1개뿐이며, 현재 과제의 서버/Client/RPC/actual 횟수는 각각 0회다.

**다음 단일 승인 요청:** 이 계획대로 새 전용 서버 최대 1회 + Windows 호스트의 `127.0.0.1:2000` 버전 RPC 1회(timeout 30초) + 소유 서버 WM_CLOSE 정상 종료·증거 확인만 수행할지 확인받는다. 차량 주행·지도 조회·추가 연결·설치·튜닝·Git 변경 작업은 포함하지 않는다. 승인 전 자동 시작하지 않는다.

