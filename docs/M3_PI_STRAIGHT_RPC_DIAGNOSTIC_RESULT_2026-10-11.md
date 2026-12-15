# M3 직선 PI — CARLA 버전 RPC 단일 진단 결과

2026-10-11(KST). 세션 **m3rpc-20261011-version-only-01**.

**A — RPC_READ_ONLY_PASS / 생명주기 SERVER_EXIT_PASS.** Windows 호스트에서 승인된 단일 버전 요청에 0.9.16 응답을 받았고 서버 정상 종료·포트 해제를 확인했다. 과거 timeout의 직접 원인은 **NOT_CONFIRMED**, 재발 방지는 **NOT_VERIFIED**다. 실제 주행을 하지 않았으며 과거 파일럿 BLOCKED_PRECHECK / NOT_RUN은 변경하지 않는다.

## 1. 실제 실행 수량과 승인 경계

| 항목 | 이번 실행 |
|---|---:|
| CARLA 전용 서버 시작 | 1 |
| Client 객체 생성 시도 / 완료 | 1 / 1 |
| get_server_version RPC 호출 | 1 |
| 차량·센서 actor 생성 | 0 |
| Client의 world.tick / wait_for_tick | 0 / 0 |
| Baseline / Candidate 실제 주행 | 0 / 0 |
| WM_CLOSE 요청 / 강제종료 | 1 / 0 |
| 자동 재시도·주소 변경·추가 서버 | 0 |

사용자가 10월 11일 첨부한 단일 진단 승인을 사용했다. 과거 실제 주행 승인과 관찰 준비 답변은 재사용하지 않았다. 로컬 CARLA import는 환경 사전검사와 실제 요청 프로세스에서 수행했으며 import 횟수를 Client 생성 횟수로 계산하지 않는다. 서버 자체의 내부 시뮬레이션 진행은 있었을 수 있지만 Client가 tick을 호출한 적은 없다. world/map/actor/센서/차량 제어/Traffic Manager/설정 변경 API는 호출하지 않았다.

공용 source·runner·Controller·config·기존 테스트는 변경하지 않았다. 새 결과 디렉터리 안에만 단일 요청, OS 관측·감독, 소유 창 정상 종료용 스크립트를 작성했다. 스크립트 정적 구문 검사 exit 0, Python AST에서 Client와 get_server_version 호출 지점 각각 1개, 금지 API 호출 0개를 확인했다. 기존 오프라인 시험은 재실행하지 않았다.

## 2. 환경 및 준비 결과

서버 시작 전 Windows 호스트 OS 검사에서 기존 CARLA/Python/CrashReport 프로세스와 관련 TCP 연결 0을 확인했다. canonical launcher의 실행파일·지도 파일 존재 및 C 22GiB/D 25GiB 최소 여유 조건을 통과했다. 새 checks 디렉터리에서 원자적 신규 파일 기록을 확인했고 기존 server 디렉터리는 없었다. 접근 거부를 빈 결과로 처리하지 않았다.

| 항목 | 실제 관측 |
|---|---|
| 서버 PID / 생성 UTC | 17376 / 2026-10-11T03:49:32.2885748Z |
| 생성 KST | 2026-10-11 12:49:32.2885748 |
| 실행파일 | D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe |
| 서버 작업폴더 | D:/CARLA/0.9.16 |
| Supervisor PID | 24172; 서버 ParentPid와 대조 |
| 실행 사용자 | 호스트의 현재 Windows 사용자와 서버 GetOwner 결과 일치. 원문은 diagnostic-attempt.json 및 os-timeline.jsonl에 저장; 사용자 변경 없음 |
| 도구 실행 문맥 | 서버·요청 모두 require_escalated Windows 호스트. 관리자/UAC 토큰 검증과 동일한 뜻은 아님 |
| Python | D:/CARLA/client-check/Scripts/python.exe, 3.12.14, MSC v.1944, 64 bit AMD64 |
| 실제 carla import | D:/CARLA/client-check/Lib/site-packages/carla/__init__.py |
| 로컬 패키지 버전 | 0.9.16 |
| 요청 대상 / timeout | 127.0.0.1:2000 / 30.0초 |
| Python 경로 관련 변수 | PYTHONHOME, PYTHONPATH, VIRTUAL_ENV 모두 null. 전체 환경변수 수집·변경 없음 |
| 포트 2000 LISTEN 최초 관측 | 03:49:43.8783263 UTC, 생성 후 약 11.589752초 |
| RPC 요청 시작 | 03:53:33.794480 UTC / 12:53:33.794480 KST |
| 생성→요청 경과 | 241.505906초, 승인된 240–300초 구간 안 |
| OS 타임라인 | 시작 전·준비·요청 전후·종료 전후 총 48개 관측 |
| startup 오류/CrashContext | 지정 fatal/GPU 오류 패턴 0; 관측한 두 CARLA Saved/Crashes 경로의 기존 24개 파일 메타정보가 전후 동일 |

LISTEN 시각은 최초 OS **관측** 시각이며 포트가 실제 열린 정확한 순간은 아니다. 준비 중 관측된 listener는 0.0.0.0:2000–2002, 소유 PID 17376이다. 소유 창만 표시했고 Visible=true / Minimized=false였다. 포트·정상 창을 RPC 성공으로 대신하지 않고 240초 이후 실제 버전 응답을 따로 확인했다. 검사 전후의 프로세스 신원, 실제 CommandLine, 사용자, SessionId, 포트 소유자를 타임라인에 보존했다.

canonical launcher는 수정 없이 Default renderer, windowed 1280×720, Low, nosound, RPC2000, NoSplash와 **기존 CaptureLogs 옵션**을 사용했다. B 실패 파일럿과 같은 옵션 한 가지로 고정했으며 실행 도중 변경하지 않았다. 새 출력경로만 다르다.

```text
scripts/start_m1_town02.ps1 -Mode Start -InstallRoot D:/CARLA/0.9.16 -Renderer Default -CaptureLogs -OutputDirectory <새 session-server 절대경로>
```

실제 서버 인자: `/Game/Carla/Maps/Town02 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash -log -stdout -FullStdOutLogOutput -FORCELOGFLUSH -abslog="<새 session-server>/Unreal.log"`.

**지도는 조회하지 않았다.** Town02 인자를 실제 지도 확인으로 바꾸지 않는다. server stdout 2864 bytes, stderr 0 bytes를 보존했으며 지정한 Unreal.log는 생성되지 않았다(MISSING).

## 3. RPC 결과와 응답시간의 한계

정상 응답 `0.9.16`, 로컬 클라이언트 패키지 `0.9.16`, 호환성 MATCH. timeout/예외/재호출 0. `rpc-result.json`에 Client 생성 완료 1과 RPC 호출 시도 1을 분리했고, 호출 전 `client-created.json`에는 RPC 0을 기록했다. 중복 방지 sentinel 및 실제 요청 직전 receipt를 보존했다.

| 시간 기록 | 값 |
|---|---|
| 요청 시작 UTC | 2026-10-11T03:53:33.794480+00:00 |
| 요청 완료 UTC | 2026-10-11T03:53:33.797481+00:00 |
| 원본 monotonic elapsed | **0.0초** |
| 실행 후 동일 Python의 단조 시계 정보 | GetTickCount64(), 해상도 0.015625초 |
| UTC 시작/종료 기록 간격 | 0.003001초 |

**0.0초는 실제 지연이 0이라는 뜻이 아니다.** 이 Python의 단조 시계가 짧은 응답시간을 분해하지 못했다. UTC 기록 간격 약 3.001ms에는 요청 시작 receipt 파일 저장과 결과 처리도 포함되므로 순수 RPC 응답시간이라고 부르지 않는다. 원본 수치를 수정하거나 정밀 측정을 위해 두 번째 RPC를 보내지 않았다. 연결 응답 성공은 확인됐지만 정밀 latency(응답 지연) 측정은 미완료다. 시계 구현/해상도는 실행 후 로컬 표준 라이브러리 조회임을 assessment에 명시했다.

Python 실행 명령은 `D:/CARLA/client-check/Scripts/python.exe -B -X utf8 <checks>/rpc_once.py request-once`다. 실행 핸들의 PID 13348과 Python 스크립트 내부 PID 25092는 각각 그대로 기록했다. 가상환경 실행 과정의 부모·자식 계보를 별도 증거 없이 단정하지 않는다. 이 차이를 Client 생성 2회로 해석하지도 않는다. 요청 스크립트 실행 증거는 sentinel 1개·생성 receipt 1개·결과 1개이며, 이후 관련 Python 프로세스는 0이다. Client 프로세스 감독 exit 0 및 스크립트 exit 0을 보존했다.

## 4. 과거 실패와 비교 및 원인 등급

| 항목 | 과거 B: 10/10 직선 파일럿 | 이번 C: 10/11 단일 RPC |
|---|---|---|
| Python | 동일 Windows 경로·3.12.14 64bit | 동일, 실제 import 경로 추가 기록 |
| 서버/검사 실행 문맥 | 서버 require_escalated / 검사 use_default sandbox | 모두 Windows 호스트 require_escalated |
| 주소 | localhost:2000 | 127.0.0.1:2000 |
| 시작→요청 간격 | NOT_RECORDED | 241.505906초 |
| 로그 옵션 | CaptureLogs 켬 | 같은 옵션, 새 경로 |
| 요청 결과 | 첫 get_server_version 30000ms timeout, exit 1 | 단일 응답 0.9.16, exit 0 |
| 정확한 당시 import 경로 | 실패 프로세스에서 미기록 | carla/__init__.py 실제 경로 기록 |
| 종료 | WM_CLOSE / 서버 exit 0 / 포트 해제 | WM_CLOSE / 서버·감독 exit 0 / 포트 해제 |
| 차량 주행 | Baseline/Candidate 각 0 | Baseline/Candidate 각 0 |

A 성공 Endpoint 환경도 같은 Windows Python 경로·버전이었다. A의 서버는 CaptureLogs가 없었고 이번 B/C에는 있다. A 저장 성공 precheck의 첫 버전 event는 생성 후 약 234.077초, elapsed 약 2.031초였지만 더 앞선 지도 검사가 있었으므로 서버 최초 RPC 시각이나 필수 준비시간을 뜻하지 않는다. A·B·C를 통제된 반복 성능시험으로 비교하지 않는다.

| 등급 | 결론 |
|---|---|
| CONFIRMED | 이번 고정 조건에서 버전 RPC 1회 정상 응답과 정상 서버 종료가 가능했다. 과거 첫 버전 timeout 역시 보존된 사실이다. |
| SUPPORTED_HYPOTHESIS | 과거 제한 실행 문맥과 loopback 접근, 서버 준비/응답성 차이가 영향을 줬을 가능성은 남아 있다. 이번 성공은 호환되는 환경에서 연결 가능함을 보여준다. |
| NOT_VERIFIED | 대기시간·IPv4 명시·실행 문맥 중 어느 것이 과거 직접 원인인지, 당시 localhost 주소 해석·import 위치·보안 토큰 차이, 재발 방지 여부. |
| REJECTED — 강한 일반화만 | “이 설치/Python 조합은 버전 RPC에 항상 응답할 수 없다”, “CaptureLogs를 켜면 반드시 timeout이다”라는 보편 주장은 이번 반례로 기각한다. 간헐적 영향까지 배제하는 것은 아니다. |

**직접 원인 CONFIRMED는 없다.** 준비시간·주소·실행 문맥을 각각 독립적으로 바꾼 비교시험을 하지 않았다. 따라서 “240초 기다려 해결됐다”, “샌드박스가 원인이었다”, “이제 재발하지 않는다”라고 결론 내리지 않는다. PI·gain·신호·센서·주행 경로는 이번 진단에서 실행하지 않았으므로 성능 개선 결론을 추가하지 않는다.

## 5. 종료·증거·Git 보존

12:53:35.0046082 KST에 PID 17376·실행파일·생성 UTC·Supervisor 부모 관계·사용자·포트 소유권을 재확인한 뒤 소유 UnrealWindow handle 4852268에 WM_CLOSE 1회(ActionResult=true)를 보냈다. 다른 창/프로세스에는 종료 요청을 보내지 않았다.

- 서버 감독 `server-observation.json`: 12:53:36.7993375 KST, EXIT_OBSERVED, 실제 서버 ExitCode=0.
- `supervisor-exit.json`: 03:53:36.8206950 UTC, Supervisor PID 24172, ExitCode=0. 외부 프로세스 핸들에서도 0 확인.
- `os-after-close.json`: 03:53:37.3051100 UTC, 관련 CARLA/Python/CrashReport 프로세스 0, TCP2000–2002 연결/점유 0.
- 기존 CrashContext 메타정보 동일, 지정 fatal/GPU 오류 패턴 0. 강제종료·추가 서버·재시도 없음.
- 전체 감독 명령의 exit 0과 RPC 프로세스 exit 0을 구분해 보존했다. 종료 코드 null을 0으로 보충하지 않았다.

새 원본은 `results/diagnostics/m3rpc-20261011-version-only-01-checks/` 및 `-server/`에 있다. checks의 `approval.txt`, `before.json`, `diagnostic-attempt.json`, `os-precheck.json`, `launcher-preflight.json`, `python-preflight.json`, `supervisor-start.json`, `os-timeline.jsonl`, `os-before-rpc.json`, `python-request-environment.json`, `client-created.json`, `rpc-request-started.json`, `rpc-result.json`, `rpc.stdout.log`, `rpc.stderr.log`, `client-process-observation.json`, `server-window-close.json`, `supervisor-exit.json`, `os-after-close.json`, `diagnostic-result.json`, `assessment.json`을 보존했다. supervisor/stdout/stderr와 서버의 plan/started/observation도 별도로 있다. 원본 stderr가 비어 있는 정상 결과를 오류 누락으로 채우지 않는다.

시작 HEAD/main `8f9914a86d1f831563b457260b7f434609dbcb03`, modified 11 / untracked 119 / staged 0 / lock 0. Git 가시 기존 파일 638개, 소스·설정·테스트 303개, 선정된 기존 증거 143개를 시작 SHA256과 대조한다. 이번 보고서 1개와 결과 디렉터리의 진단 전용 파일을 추가하고 STATUS/NEXT_ACTIONS/DEVELOPMENT_LOG/DECISIONS/CHATGPT_HANDOFF 5개 문서의 기존 바이트를 보존해 결과만 누적한다. 최종 대조 근거는 checks의 `preservation-after.json` 및 `output-manifest.json`이다. 전체 대용량 raw를 복제/전수검사했다는 의미는 아니다.

기존 Endpoint PASS, Candidate Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합 D, 과거 직선 파일럿 BLOCKED_PRECHECK/NOT_RUN을 변경하지 않는다. 기본 Controller Baseline/후보 미채택, Overshoot·신호 ROI OPEN ISSUE, Curve Lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료를 유지한다. GitHub 원격 main NOT_VERIFIED, OneDrive 클라우드 OUT_OF_SCOPE. Git stage/commit/push/reset/clean/stash, 설치·환경/방화벽·튜닝·Notion 변경은 없다.

## 6. 다음 단일 승인 제안

**다음 요청은 새 공통 사전검사와 직선 Baseline 1회 → 조건 충족 시 Candidate 1회의 최대 한 쌍 actual 파일럿을 별도로 승인할지 검토하는 것이다.** 이번 승인으로 시작하지 않는다.

그 승인에는 새 세션/원본 경로·소유 서버·실행 문맥·관찰 준비 확인, 실제 지도/빈 actor/geometry·차체·physics, GNSS/IMU READY, 초기조건·Controller 초기화·단일 tick 주체·정상 정리 검증이 필요하다. version-only PASS로 이들을 대체하지 않는다. source/config/평가기준 해시와 정책 차이 1개를 재확인하고 기존 고정 평가창·PASS/FAIL 기준을 유지한다. Baseline의 안전 또는 자료 조건이 실패하면 Candidate는 NOT_RUN으로 남기며 자동 재시도/보충·튜닝은 제외한다.

이번에 확인한 것은 단일 읽기 전용 연결과 정상 종료뿐이다. 주행 재개 전 다시 연결/준비가 실패하면 그 사실로 중단하고 과거 승인·이번 RPC 성공을 근거로 검사를 생략하지 않는다.
