# M3 직선 PI — 연결 수정 반영 파일럿 시도 결과

2026-10-11(KST). **BLOCKED_PRECHECK / NOT_RUN. 서버 생명주기 SERVER_EXIT_PASS.**

이번 실패의 직접 원인은 **Codex가 이번 실행을 위해 새로 작성한 준비 관찰 보조 스크립트의 포트 상태 자료형 비교 오류**다. CARLA RPC timeout이나 직선 Runner·PI 제어 실패로 분류하지 않는다. 서버는 실제로 생성 후 약 20.964초부터 포트 2000–2002를 소유한 LISTEN 상태였지만, 관찰기가 준비 상태를 잘못 거부해 300초 준비 한도로 종료됐다. 실제 Client/RPC/Runner/차량/센서/tick/주행은 0회다.

진행 중 “포트가 열리지 않았다”라고 안내한 것은 잘못이었다. 잘못된 관찰기의 출력만 따라 설명한 오류이며, 저장된 OS 원본을 대조한 뒤 사용자에게 정정했다. 원본과 최초 실패는 수정하지 않았다.

## 1. 실제 실행 수량

| 항목 | 실행 |
|---|---:|
| canonical launcher CARLA 서버 시작 | 1 — Baseline용 |
| Baseline Runner / 실제 주행 | 0 / 0 |
| Candidate 서버 / Runner / 실제 주행 | 0 / 0 / 0 |
| 실제 carla.Client 생성·접속 / RPC | 0 / 0 |
| 차량·센서 actor 생성 / Client tick | 0 / 0 |
| 자동 재시도 / 추가 비교 쌍 | 0 / 0 |
| WM_CLOSE 정상 종료 요청 / 강제종료 | 1 / 0 |

서버 자체의 내부 처리와 클라이언트가 world.tick을 호출한 횟수는 별개다. Python 환경 확인용 carla import는 했지만 Client를 만들지 않았다. 사용자에게 이번 관찰 준비를 질문해 “관찰할 준비가 됐습니다” 답변을 받았다. 실제 화면 표시 후 두 번째 주행 준비 확인 단계에는 도달하지 못했다. 과거 준비 답변이나 과거 actual 승인을 재사용하지 않았다.

## 2. 소스·환경 및 연결 사전검사

- branch main / HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`.
- 시작 modified12 / untracked123 / staged0 / lock0. HEAD만으로 실행 코드를 특정하지 않고 Git 가시642파일과 직전 오프라인 source/config/script/test **304개** 해시를 고정했다. 최신 runner, SessionObserver, 신규 연결 테스트를 모두 포함하고 차이0을 확인했다.
- 두 PI JSON의 값 차이는 `controller_integral_policy` 하나. common SHA256 `da14c2807175ec945b585adea15a38650ce89640b9964b8d03856b85cd677af0`.
- 기준파일 SHA256 `bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c`, 평가기 SHA256 `51b740f2034dc2e4d6132da5f5f99484e3760e7d16d4e10fe8d142bee9f90d92` 일치.
- Windows 호스트 검사에서 기존 CARLA/관련 Python/CrashReport 프로세스0, TCP2000–2002 점유0. C 약33.56GiB / D 약181.67GiB 여유, 기존 launcher의 최소 여유조건 통과. 새 경로에 기록 성공.
- `D:/CARLA/client-check/Scripts/python.exe`, Python3.12.14/64bit, carla패키지0.9.16, 실제 import 경로와 PYTHONHOME/PYTHONPATH/VIRTUAL_ENV null 기록. 환경 설치·변경 없음.
- 연결은 `127.0.0.1:2000`, connect timeout30초로 **계획**했고 아래 CLI를 실행 전에 기록했다. 실제 Client를 만들지 않았으므로 pre/Adapter/post 적용값과 서버 버전 RPC 응답은 **NOT_EXERCISED / NOT_VERIFIED**다. 오프라인 PASS를 실제 연결 증거로 재사용하지 않는다.

```text
D:/CARLA/client-check/Scripts/python.exe -u -B -X utf8 <project>/scripts/run_m3_pi_straight.py --config config/m3_pi_straight_baseline.json --output <project>/results/m3/m3pi-20261011-straight-baseline-01 --actual-authorized --host 127.0.0.1 --port 2000 --connect-timeout 30
```

Candidate 계획은 config의 baseline을 candidate로, 출력경로를 candidate-01로 바꾸는 것뿐이다. 두 planned-invocation.json에는 축약하지 않은 절대경로 argv가 보존돼 있고 상태는 NOT_INVOKED다. 실제 invocation.json이나 actual-started.json은 없다.

## 3. 서버 관찰의 실제 시간순서와 확정 원인

| 사건 | 관측 UTC / 근거 |
|---|---|
| 서버 생성 | 10:52:05.4508701Z, PID27432 / Supervisor20196 |
| 최초 OS 관측의 소유 LISTEN | 10:52:26.4150409Z, 생성 후20.964170초, startup-1 |
| 약240초 경과 후 실제 소유 LISTEN | 10:56:09.6899224Z, 생성 후244.239052초, startup-12 |
| 마지막 startup 관측 | 10:56:50.2298629Z, 생성 후284.778992초, startup-14 |
| 관찰 중단 | 다음 20초 간격 검사에서 age≥300을 확인해 예외, startup 관찰 프로세스 exit1 |
| WM_CLOSE 요청 | 19:57:39.2423602 KST, 소유 UnrealWindow6359630, ActionResult=true |
| 서버 종료 관측 | 19:57:39.9901429 KST, EXIT_OBSERVED / ExitCode0 |
| Supervisor 종료 | 10:57:40.0000381Z, SupervisorExitCode0 |
| 종료 후 OS 검사 | 10:58:11.2342703Z, 관련 프로세스0 / TCP2000–2002 점유0 |

서버 실행파일은 `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`다. PID·경로·생성시각·부모 Supervisor와 포트 소유자를 대조했다. canonical launcher를 변경하지 않고 Default renderer, CaptureLogs와 기존 인자를 사용했다. 지정한 Unreal.log는 생성되지 않았고 stdout/stderr를 보존했다. 지정 fatal 패턴0, 과거 CrashContext 메타정보24개 전후 동일이다. 서버 창은 숨겨진 상태였고 화면 도구 목록에서 나타나지 않았다. 준비 게이트가 통과하지 않아 Show/콘솔 표시/주행 직전 확인을 수행하지 않았다. 종료 시에는 사용자 승인문이 지정한 기존 PID 검증 및 WM_CLOSE 정상 종료 절차를 사용했다.

직접 원인: `os_check.ps1`이 Get-NetTCPConnection.State의 열거형 값을 JSON에 숫자 **2**로 저장했다. `start_session.ps1`은 저장 파일을 다시 읽고 `State -eq 'Listen'`으로 비교했다. 숫자와 문자열의 표현이 달라 LISTEN 배열을 빈 것으로 판정했다. 이는 **이번 실행 보조 코드의 결함**이며, 공용 Runner의 연결 인자 전달 코드는 바꾸지 않았다.

로컬 PowerShell 타입 `Microsoft.PowerShell.Cmdletization.GeneratedTypes.NetTCPConnection.State`에서 Listen=2, `(2 -eq 'Listen')=False`, `(2 -eq 2)=True`를 확인했다. 저장된 startup-1~14의 OS 원본에 PID27432 소유 포트2000의 State2가 모두 존재한다. 저장 로그 재생은 새 연결 없이 수행했고 `saved-port-observation-replay.json`, `port-state-enum-proof.json`에 결과를 기록했다. 관찰 스크립트는 원래 실패 상태로 보존하고 재실행하거나 수정해 과거 성공으로 소급하지 않았다.

20초 간격 관찰 때문에 중단 검사는 300초를 지난 다음 루프에서 일어났다. 300초 이후의 준비 확인이나 RPC 허용으로 연장하지 않았다. LISTEN이 확인됐다는 사실도 실제 RPC/지도/센서 준비 성공을 뜻하지 않는다. 이번에는 그 후속 요청을 하지 않았으므로 실제 연결 가능 여부는 미검증이다. 과거10/10 RPC timeout의 직접 원인은 여전히 NOT_CONFIRMED다.

## 4. Baseline과 Candidate 판정

| 항목 | Baseline | Candidate |
|---|---|---|
| 시험 유효성 | BLOCKED_PRECHECK | NOT_RUN |
| 실제 기능·안전 | NOT_EXERCISED | NOT_EXERCISED |
| 실제 지도·차체·physics·센서 READY | 미검증 | 미검증 |
| 첫 정상 throttle·세 평가창 | 미확보 | 미확보 |
| 속도·overshoot·도달시간·MAE/RMSE | NOT_MEASURED | NOT_MEASURED |
| 종점 정상 정지·소유 actor cleanup·world 복원 | NOT_EXERCISED — actor/월드 변경 없음 | NOT_EXERCISED |
| 서버 생명주기 | SERVER_EXIT_PASS | NOT_STARTED |

Baseline의 자료·안전·종점 게이트를 통과하지 못했으므로 Candidate는 **CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED**다. Baseline의 overshoot나 성능이 나빠서 차단한 것이 아니다. 실제 Baseline 자체가 미실행이다. 두 번째 서버나 보충 Baseline을 시작하지 않았다.

최종 **BLOCKED_PRECHECK / NOT_RUN**. 공정한 비교 자료가 없으며 Candidate 성능 PASS/FAIL을 부여하지 않는다. 속도·throttle/brake 그래프도 실제 주행 원본이 없어 만들지 않았다. 정착·진동·정상 감속·동적 차체 여유·충돌/INVALID/ABORT는 측정되지 않았으므로 성공0건으로 포장하지 않는다. 원래 Endpoint/Candidate Urban 판정은 변경하지 않는다.

## 5. 원본과 개발 상태 보존

새 자료는 다음 네 경로에만 기록했다.

- `results/m3/m3pi-20261011-straight-pair-01-checks/`: 승인문, before/backup, source·helper manifest, static/python 검사, 평가기준, 사용자 준비 답변, 저장 포트 재생, 원인 분석·최종 판정·보존 대조.
- `results/m3/m3pi-20261011-straight-baseline-01-checks/`: planned invocation, launcher/OS 검사, passive timeline, 서버 시작 intent, supervisor, startup-failure, WM_CLOSE, 종료 후 증거.
- `results/m3/m3pi-20261011-straight-baseline-01-server/`: 기존 launcher가 만든 plan/started/observation/stdout/stderr.
- `results/m3/m3pi-20261011-straight-candidate-01-checks/`: 계획 명령과 NOT_RUN 기록만. Candidate raw/server 경로는 만들지 않았다.

이번 새 실행 보조 코드는 저장·관측·기존 절차 호출용이다. Python 및 PowerShell 구문 확인은 통과했지만 위 상태값 비교 오류를 발견하지 못했다. 기존553개 오프라인 PASS는 직선 Runner/공용 코드 검사이며 이번에 새로 만든 PowerShell 관찰기의 정확성까지 검증한 결과가 아니다. 이번에553개를 다시 실행하지 않았다. 원본 실패 exit1과 보조 스크립트·manifest를 그대로 보존했다.

공용 소스·설정·테스트304개는 작업 전후 해시 일치. 과거 증거225개와 이전 보고서(E·NOT_RUN 및 오프라인 A 포함)를 보존한다. 문서5개는 이전 전체 바이트를 유지하며 새 결과만 누적한다. 상세 종료 Git 상태·해시 대조는 별도 preservation-after.json과 이 문서 끝에 기록한다. Git stage/commit/push/reset/clean/stash, 설치·튜닝·추론·Notion·OneDrive 설정 변경0. 원격 main NOT_VERIFIED.

기본 Controller Baseline / Candidate 미채택, 기존 Baseline Urban Endpoint PASS, Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4/M5 미완료를 유지한다.

## 6. 다음 승인 요청 하나

**이번 준비 관찰 보조 스크립트의 포트 상태 직렬화·판정 오류를 오프라인에서 수정하고, 저장된 OS 타임라인으로 회귀검증하는 작업**을 제안한다. 숫자/문자열 상태, 다른 PID의 포트, 포트 부재, 준비시간 경계를 명시적으로 검사해야 한다. 실제 서버·Runner 추가 실행이나 PI 변경은 이 제안에 포함하지 않는다. 다음 actual은 수정·검증 결과를 확인한 뒤 별도 승인이 필요하다.

## 최종 보존 대조

HEAD·branch 불변. 시작 modified12/untracked123 → 종료 modified12/untracked124, staged0/lock0. 기존642파일 중 상태문서5개 누적 외 변경0·삭제0, 새 보고서1개 추가. 생산 소스·설정·테스트304개 해시 일치, 선정 과거 증거225개 해시 일치, 상태문서5개 이전 원문 바이트 전체 보존. Git 작업명령 실행 없음.
