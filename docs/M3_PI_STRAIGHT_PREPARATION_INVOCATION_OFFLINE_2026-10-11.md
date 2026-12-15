# M3 직선 PI 준비 관찰기 호출 경계 — 오프라인 검증

2026-10-11 KST. **A — OFFLINE ACTUAL INVOCATION PATH VERIFIED.**

실제 실패 명령의 상위 호출 구조에서 수정 전 오류를 재현했다. 검증된 독립 PowerShell 실행을 고정하는 상위 호출부를 추가하고, 결과 JSON·프로세스 종료 코드·오류·후속 단계 허용/차단까지 오프라인으로 검증했다. 이번 CARLA 서버·실제 Client·RPC·차량/센서·tick·주행·추론은 각각 0회다.

근거 디렉터리: `results/analysis/2026-10-11-pi-preparation-invocation-offline/` (이하 OUT). 과거 pair-02의 실제 판정은 **BLOCKED_PRECHECK / NOT_EXERCISED / NOT_RUN / SERVER_EXIT_PASS** 그대로다.

## 1. 실제 실패 명령과 검증된 명령

실제 명령은 `results/m3/m3pi-20261011-straight-baseline-02-checks/preparation-actual-invocation.json`의 command 필드에서 확보했다. 계획 명령으로 바꾸지 않았다. 핵심은 다음과 같다.

```powershell
$ErrorActionPreference='Stop'
# 실제 기록에 있는 $taskRoot/$checks/$server 설정 뒤
& ./scripts/observe_m3_pi_preparation.ps1 -Mode Live -ActualAuthorized ...
$observerExit=$LASTEXITCODE
# 외부 종료 receipt 저장
exit $observerExit
```

이전 CLI 검사는 `pwsh -NoProfile -File <observer> -Mode Replay ...`였다. 이번 재현은 전자에 대해 저장된 상위 명령 본문을 그대로 읽어 안전한 새 출력·저장 입력 경로와 Replay 모드만 치환하고 `pwsh -Command`로 실행했다. 후자는 기존 `-NoProfile -File` 인자 형태를 유지했다. 새 옵션을 추가한 뒤 과거와 같다고 표현하지 않는다.

이번 도구 셸에서 관측한 실행파일은 `C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe`, 버전은 7.6.5다. 현재 도구 셸은 -Command이고 -NoProfile이 없는 것을 확인해 상위 재현에 그대로 사용했다. 과거 실제 실패 기록에는 외부 셸의 버전/프로세스 인자 전체가 없으므로 그 당시 Profile 상태까지 동일했다고 소급 확정하지 않는다. 재현마다 실제 argv/cwd/PID/선별 PowerShell 환경과 새 출력 목록을 남겼다.

## 2. 함수 선언·참조·스코프 분석

수정 전 사본은 OUT/backup/scripts/observe_m3_pi_preparation.ps1이다.

| 항목 | 확인 내용 |
|---|---|
| Write-M3NewJson 선언 | 같은 파일의 함수 선언. 외부 dot-source/import 불필요 |
| 정의 조건 | 함수 정의에 조건 분기 없음. CLI 인자 바인딩/상단 기본 설정 오류가 없으면 진입점 전에 정의됨 |
| 호출 지점 | CLI의 `$save` ScriptBlock(실행할 코드 묶음), 루프에서 raw/판정/성공/실패 JSON 저장 시 사용 |
| Live 읽기 | `$read` ScriptBlock에서 같은 파일의 Get-M3LiveSnapshot을 이름으로 조회 |
| 콜백 생성 | 두 콜백은 GetNewClosure로 별도 실행 문맥을 가짐. 부모 스크립트의 함수 이름이 자동으로 모두 전달되는 구조가 아님 |
| 원본의 별도 Job/Runspace | Job/Runspace 생성 없음. 독립 -File 여부와 closure의 함수 조회 경계가 핵심 |
| PSScriptRoot/PWD | 원본 관찰기는 PSScriptRoot에 의존하지 않으며 전달된 경로를 사용. 동일 cwd에서도 실패/성공이 갈렸음 |
| 오류 정책 | ErrorActionPreference=Stop. 원본은 실패 기록 저장에서 다시 예외가 나면 최초 오류를 stderr로 별도 보존하지 못함 |

재현 진단에서는 콜백 생성 직전 **WriterDefined=true / ReaderDefined=true**였다. 따라서 함수 선언 누락이나 import 누락으로 해석하지 않는다. 같은 파일에서 직접 보이는 함수가 closure 내부에서는 조회되지 않는 경계를 확인했다. `&` 자체가 항상 실패한다는 주장은 아니다. **이 관찰기의 이름 기반 함수 조회를 포함한 closure와 자식 스크립트 범위의 조합**에서 재현됐다.

원본 Replay의 상위 호출에서는 먼저 저장 콜백의 Write-M3NewJson 조회가 실패하고 실패 저장도 실패한다. Live 분기 진단 복사본에서는 **Get-M3LiveSnapshot 조회 실패 → 이를 기록하려던 Write-M3NewJson 조회 실패** 순서가 확인됐다. 진단 복사본은 OS 수집 함수 본문과 시계를 저장 Fixture(시험용 입력)로 교체하고 stderr 진단만 추가했다. CARLA/실제 OS 포트 조회로 재현하지 않았다.

과거 actual의 stderr에는 마지막 저장 함수 오류만 남아 있다. 이번 재현에서 본 첫 오류를 과거 원본에 새로 채우지 않는다. **과거 실제 최초 예외: PRIMARY_ERROR_NOT_RECOVERABLE.** 재현 환경의 함수 조회 문제는 CONFIRMED이며 과거 실행의 미기록 예외 복구와 구분한다.

## 3. 수정 전 재현 결과

| 새 출력 폴더 | 입력/호출 | 종료 코드 | 결과 |
|---|---|---:|---|
| before-file-replay | 수정 전 실제 소스 / 독립 -NoProfile -File / 저장 timeline | 0 | 준비 JSON 정상 |
| before-actual-upper-replay | 수정 전 실제 소스 / 저장된 실제 상위 구조 / Replay | 1 | Write-M3NewJson 조회 오류 재현 |
| before-file-live-fixture | 진단 복사본 / 독립 -File / Live 읽기·시계 대역 | 0 | 준비 JSON 정상, Fixture 읽기 함수 진입 |
| before-actual-upper-live-fixture | 진단 복사본 / 실제 상위 구조 / 같은 대역 | 1 | Get-M3LiveSnapshot 최초 오류, Write-M3NewJson 2차 오류 |

재현 실행은 reproduce.py, 각 폴더의 invocation.json/execution.json/stdout/stderr에 보존했다. 상위 명령의 PowerShell 리디렉션 로그와 Console.Error의 외부 stderr가 별도 파일이므로 모두 확인했다. 진단 최초 오류는 before-actual-upper-live-fixture/stderr.log, 마지막 Write-Error는 preparation.stderr.log에 있다. 과거 실패 폴더에는 새 JSON을 쓰지 않았다.

## 4. 최소 변경 파일

| 파일 | 변경과 이유 |
|---|---|
| scripts/invoke_m3_pi_preparation.ps1 (신규) | 파일럿 상위 준비 호출부. 지정 pwsh.exe의 -NoProfile -File로 정확한 observer를 독립 실행하고 JSON/exit를 읽어 게이트 결정 |
| scripts/observe_m3_pi_preparation.ps1 | 실패 catch에서 최초 오류 메시지·ErrorId·Stack을 보존하고 저장 전 stderr 출력. 저장도 실패하면 2차 오류를 별도 출력하고 실패 유지. 정상 정책/콜백 구조 변경 없음 |
| tests/test_m3_pi_preparation_invocation.py (신규) | 실제 프로세스·상위 호출·인자·JSON·오류/차단 경계 32개 통합검사 |
| 이 보고서 및 상태문서 5개 | 원문 보존 후 결과 누적 |

원인에 맞춰 **첫 번째 권장 방향인 호출 방식 정합성**을 선택했다. 전역 함수/Profile/ExecutionPolicy에 의존하도록 고치지 않았다. 원본 observer를 부모 안에서 직접 `& observer.ps1`로 실행하는 방식은 지원 진입점으로 사용하지 않는다. 새 상위 호출부가 검증된 독립 프로세스 경계를 책임진다. Live OS 수집 구현, 포트 enum 해석, PID/경로/생성시각, fatal/crash, 240/300초, 제어/센서/평가/launcher는 그대로다.

상위 호출부는 shell 문자열을 조립해 실행하지 않고 ProcessStartInfo.ArgumentList로 인자를 전달한다. 공백·한글 경로와 다른 작업 폴더를 검증했다. 부모에서 받은 경로를 먼저 절대경로로 확정하고 자식 cwd는 프로젝트 루트로 고정한다. 출력은 새 디렉터리만 허용한다. 비동기 stdout/stderr 읽기로 두 스트림을 수집하고 실제 자식 PID/exit를 기록한다. 자식의 비정상 exit 37도 부모까지 37로 전달하는 검사를 통과했다.

실패 JSON은 PrimaryError를 포함한다. 실패 JSON 저장도 실패하면 PREPARATION_PRIMARY_ERROR와 PREPARATION_RECORDING_ERROR가 구분되어 stderr에 남고 PREPARATION_DOUBLE_FAILURE로 실패한다. 성공처럼 처리하거나 빈 함수로 우회하지 않는다.

## 5. 실제 호출부 통합검증

검증한 전체 경로:

```text
파일럿 상위 명령
 → invoke_m3_pi_preparation.ps1
 → 지정 pwsh.exe -NoProfile -File observe_m3_pi_preparation.ps1
 → 관측/결과 JSON + stdout/stderr + 실제 exit
 → 상위 호출부의 JSON 파싱·필수 필드/상태/신원/시간 검사
 → gate.json의 AllowRpcProbe true 또는 false
 → 테스트 대역 표시만 기록 (실제 RPC 없음)
```

자식 exit 0만으로 허용하지 않는다. passive-ready.json 존재·정상 JSON·ExitCode 0·SERVER_PROCESS_READY_FOR_RPC_PROBE·적절한 Scope·RpcStatus NOT_VERIFIED·준비 bool·소유 포트·PID/경로/생성시각·240 이상 300 미만을 함께 확인한다. 부모는 PREPARATION_GATE_PASS/AllowRpcProbe=true 또는 BLOCKED_PRECHECK/false를 기록한다. 결과가 없거나 잘못되면 exit 0을 실패로 바꾼다. 최종 gate 저장 자체 실패도 exit 1이다.

저장 timeline은 원래 startup-12 시각 `2026-10-11T10:56:09.6899224+00:00`, 생성 후 **244.2390523초**에서 준비 판정을 반환한다. 새 서버의 준비시간이 아니다. Live 분기 테스트는 격리한 코드 복사본의 OS 읽기와 시계를 Fixture로 바꾼 것이며 실제 Live 수집 성공으로 표시하지 않는다.

마지막으로 확정 invocation template의 **실제 명령 문자열 전체**를 새 출력에 복제해 Replay/Fixture 경로만 치환하고 한 번 더 실행했다. `m3_pi_invocation.exact_frozen_template_offline`에서 외부 명령 → 상위 호출부 → 독립 관찰기 → JSON 파싱 → 게이트까지 exit 0을 확인했다. 원래 명령과 치환된 명령은 각각 next-actual-invocation-verified.ps1.txt 및 template-verification/exact-offline-command.ps1.txt에 있다.

## 6. 검사 수·실패 기록

| 이번에 실제 실행한 최종 검사 | PASS | FAIL/ERROR/SKIP | exit |
|---|---:|---|---:|
| 신규 상위 호출 통합검사 | 32 | 각 0 | 0 |
| 확정 명령 전체 재검증 | 1 | 각 0 | 0 |
| 기존 준비 관찰기 회귀 | 66 | 각 0 | 0 |
| 기존 연결 회귀 | 25 | 각 0 | 0 |
| 합계: 고유 ID | **124** | 각 0 | 모두 0 |
| 별도 기존 launcher 검사 | 1 script / 26 assertions | 실패 0 | 0 |

launcher assertion 26개는 124개에 합산하지 않았다. 기존 91개 중 66+25는 **이번에 실제 다시 실행한 결과**이고 이전 기록을 가져와 합산한 것이 아니다. 과거 553개는 재실행하지 않았다. 전체 ID/중복 검사 및 소스 해시는 verification-summary-final.json과 각 result.json에 있다.

첫 integration-01은 32개 중 26 PASS / 6 assertion FAIL / ERROR 0 / SKIP 0 / exit 1이었다. 테스트가 매개변수 이름까지 문자열로 인용하여 PowerShell이 위치 인자로 해석한 문제와, Get-Command의 enum 메타데이터 조회까지 실제 OS 조회로 오인한 테스트 안전검사 오탐이었다. 테스트 코드만 수정했고 당시 소스와 실패 로그를 그대로 보존했다. integration-02의 최종 32개는 모두 PASS다. 테스트를 제외하거나 생산 정책을 완화하지 않았다.

부정 검사에는 함수 누락, 잘못된 observer/의존 파일/매개변수, 다른 cwd, 비정상 자식 종료 및 종료 코드 전달, 숫자/문자 Listen, 잘못된 TCP 상태, 타 소유 PID, PID 재사용 신원 불일치, 미개방 포트, 관측 누락, 300초 상한, 출력 생성 실패, 직렬화 실패, JSON 누락/손상/필드 누락/exit 불일치, 1차+2차 오류, 최종 gate 저장 실패가 포함된다.

실행 명령은 기존 Python의 `-B -X utf8`로 OUT/run_integration.py integration-02, OUT/verify_template.py, OUT/run_python_regression.py connection-regression test_m3_pi_connection을 사용했다. 기존 PowerShell 테스트는 `pwsh -NoProfile -File tests/test_m3_pi_preparation.ps1 -OutputDirectory <OUT/observer-regression>` 및 `pwsh -NoProfile -File tests/test_m1_launcher.ps1`이다. exact argv와 원본 stdout/stderr를 각 근거에 남겼다. Python 연결 회귀의 실제 Client 생성 시도도 0이다.

## 7. 다음 actual용 유일한 준비 호출 명령

**실행 권한이 아닌 검증된 계획**이다. 축약 없이 다음 파일을 사용한다.

- OUT/next-actual-invocation-verified.json: 실행파일·전체 argv·cwd·로그 경로·결과 파싱 경로·SHA256·게이트·검사 ID.
- OUT/next-actual-invocation-verified.ps1.txt: 실제 사용할 명령 원문.

PowerShell은 위 7.6.5 경로, 외부 호출은 `pwsh -NoProfile -File <프로젝트>/scripts/invoke_m3_pi_preparation.ps1 ...` 한 가지로 고정했다. 상위 호출부가 내부 observer를 같은 독립 -File 방식으로 실행한다. Codex가 이를 직접 `& observe_m3_pi_preparation.ps1`로 단축하지 않는다.

| 항목 | 고정 값 |
|---|---|
| 새 Baseline ID | m3pi-20261011-straight-baseline-03 |
| 새 Candidate ID | m3pi-20261011-straight-candidate-03 |
| 새 준비 출력 | 해당 checks/preparation-invocation/ |
| 자식 stdout/stderr | observer.stdout.log / observer.stderr.log |
| 자식 종료 코드 | observer-exit.json, 외부 프로세스 코드도 수집 |
| 관찰기 결과 | preparation/passive-ready.json |
| 상위 게이트 | gate.json: 외부 exit 0 + 자식 exit 0 + PREPARATION_GATE_PASS + AllowRpcProbe true |
| caller SHA256 | 5d0704611fb2a8b8065e2b66d18499458e11840768b4d6537cc6926b250e59a5 |
| observer SHA256 | 8469428b5c6445aea085f5b850790a5a1399c89916a516186b70ed5df9ae212a |

두 ID의 raw/checks/server 경로가 기존 원본과 충돌하지 않음을 확인했다. 실제 날짜/새 실행 전 경로 충돌 및 소스 manifest는 다시 확인해야 한다. 경로를 예약했다는 것은 폴더 생성이나 실행을 했다는 뜻이 아니다. 향후 실행용 목록은 기존 306개와 새 호출부·테스트를 포함한 308개다. 미래 actual 전에 검사한 형태를 유지하고 필요한 실행 보조 도구도 manifest에 포함해야 한다.

후속 실제 절차는 새 사용자 관찰 준비 확인 → 기존 canonical 서버 → **이 호출 템플릿** → 게이트 통과 후 별도 RPC/지도/차체/센서 검증 → 화면·주행 준비 최종 확인 → Baseline 최대 1회 → 안전·자료·종점·cleanup·서버/감독 종료·포트 해제 게이트 → 통과 시 독립 Candidate 최대 1회다. 이번 상위 호출부는 서버나 RPC/Runner를 자동 실행하지 않는다. Baseline 실패 시 Candidate NOT_RUN, 수정 후 즉시 재실행·보충 실행 금지, 기본 정책 자동 채택 금지를 유지한다.

## 8. 원본 보존과 남은 한계

원본 306개 중 변경한 기존 생산 파일은 준비 관찰기 1개뿐이다. Controller/Behavior/Localization/센서/PI 정책·gain/JSON/경로/평가기/launcher는 그대로다. 기존 테스트 66개 파일도 변경하지 않았다. 상태문서 5개는 이전 전체 바이트를 보존한 채 최신 결과만 누적한다. 최종 감사 수치는 아래에 기록한다.

기존 pair-02의 빈 preparation 디렉터리에 관측/실패 JSON을 새로 쓰지 않았다. 이전 FAIL/BLOCKED, Urban Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D를 유지한다. 기본 Baseline/후보 미채택, Overshoot/ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료, 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE다. Git reset/clean/stash/checkout/stage/commit/push, 설치·시스템/전역 설정 변경은 하지 않았다.

직접 `& observer.ps1` 방식 자체의 closure 구조를 모두 재설계하지 않았다. 실제 표준 진입점이 그 문맥에 의존하지 않도록 호출 경계를 고정한 해결이다. PowerShell/소스/호출 방식이 바뀌면 이번 결과를 그대로 확대 적용하지 않는다. OS 접근 권한, 실제 RPC 응답, 센서 READY, 차량 주행은 다음 승인된 actual에서 따로 확인할 항목이다.

## 9. 다음 한 가지 승인 요청

**이번 검증된 호출 템플릿을 그대로 사용하는 새 Baseline 최대 1회 → 모든 안전·자료·정리 게이트 통과 시 새 Candidate 최대 1회 파일럿**을 제안한다. 기존 남은 횟수나 과거 준비 답변은 재사용하지 않는다. 이번에는 오프라인 검증과 문서화에서 멈추고 새 승인을 기다린다.

## 최종 보존 감사

OUT/preservation-after.json: HEAD/main 불변, modified 12 → 12, untracked 128 → 131, staged 0, lock 0, Git 가시 파일 647 → 650. 기존 파일 변경은 observer 1개와 상태문서 5개뿐이며 새 파일은 호출부·통합검사·이 보고서 3개다. 삭제/예상 밖 변경 0. 기존 소스 306개 중 observer를 제외한 305개는 해시 동일, 현재 308개 final manifest와 작업 파일 차이 0이다.

기존 observer SHA256은 `103c1587224cf81c72ec54e886855f8dd1f067e9bf67a8b26d336b77a33ae0ed`이며 백업을 보존했다. 변경 diff는 observer-change.diff다. 기존 근거 목록 481개 중 수정 가능한 현재 observer·누적 문서 5개를 제외한 **475개 SHA256 동일**을 확인했다. 상태문서 5개의 이전 전체 바이트도 보존했다. 과거 actual 실패 preparation 폴더는 여전히 비어 있고 어떠한 사후 결과 파일도 채워 넣지 않았다. 최종 새 산출물 해시 목록은 OUT/output-manifest.json이다.
