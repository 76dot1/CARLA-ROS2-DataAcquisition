# M3 직선 PI — 준비 관찰기 수정 반영 새 파일럿 결과

2026-10-11 KST. 세션 `m3pi-20261011-straight-pair-02`.

**실험 유효성 BLOCKED_PRECHECK / 주행 기능 NOT_EXERCISED / 후보 성능 NOT_RUN. 서버 정상 종료 SERVER_EXIT_PASS.**

이번에는 수정된 준비 관찰기 파일을 사용했지만 `Write-M3NewJson` 함수를 찾지 못하는 오류로 exit 1이 발생했다. Codex가 실제 호출을 검증된 독립 `pwsh -NoProfile -File ...` 대신 현재 PowerShell 명령 안에서 `& ./scripts/observe_m3_pi_preparation.ps1 ...`로 실행한 차이가 있다. 검증된 파일 해시만 확인하고 **실제 실행 문맥까지 일치시키지 못한 실행 연결상의 문제**다. 이 호출 범위 차이가 오류를 일으킨 인과관계와 저장 오류 이전의 최초 예외는 이번 실행만으로 완전히 확정하지 않는다.

준비 게이트를 우회하거나 보조 코드 수정·재실행을 하지 않았다. 실제 RPC·Runner·주행은 모두 시작하지 않았고, 이번 소유 서버를 WM_CLOSE 1회로 정상 종료했다. 새 RPC timeout, CARLA 서버 기동 실패 또는 PI 제어 성능 실패로 분류하지 않는다.

근거: `results/m3/m3pi-20261011-straight-pair-02-checks/` (PAIR), `results/m3/m3pi-20261011-straight-baseline-02-checks/` (BASE), `results/m3/m3pi-20261011-straight-baseline-02-server/` (SERVER), `results/m3/m3pi-20261011-straight-candidate-02-checks/` (CAND).

## 1. 실제 실행 횟수

| 항목 | 횟수/결과 |
|---|---|
| 서버 시작 | Baseline용 1 / Candidate용 0 |
| 수정 준비 관찰기 LIVE 호출 | 1 / exit 1 |
| 실제 Client 생성·RPC | 각각 0 / NOT_VERIFIED |
| Baseline Runner·실제 주행 | 각각 0 |
| Candidate Runner·실제 주행 | 각각 0 |
| 차량·센서 actor 생성, Client world.tick | 각각 0 |
| WM_CLOSE 정상 종료 요청 | 1 |
| 강제종료·자동 재시도·보충 실행 | 각각 0 |

서버 자체의 내부 처리와 Client의 tick 호출을 구분한다. 환경 확인의 carla import는 Client 생성이 아니다. Python CLI 설정 검증은 `--actual-authorized` 없이 실행하여 CONFIG_VALID_ONLY_NO_CLIENT를 반환했다. 과거 91개/553개 PASS를 다시 실행하거나 이번 actual 성공 근거로 대체하지 않았다.

이번 사용자 준비 답변은 “이번 실행을 관찰할 준비가 됐습니다”다. 이전 준비 답변을 재사용하지 않았다. 준비 실패로 화면 표시·주행 직전 두 번째 확인 단계에 도달하지 못했다.

## 2. 준비 관찰 및 연결

### 사전검사

- branch main / HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`.
- 시작 modified 12 / untracked 127 / staged 0 / lock 0. Git 가시 파일 646개와 기존 근거 429개 해시를 기록했다.
- 직전 최종 검증의 소스·설정·스크립트·테스트 **306개** 모두 일치. 새 준비 관찰기와 신규 테스트 포함.
- 두 JSON의 값 차이는 controller_integral_policy 한 항목뿐이다. 정책은 baseline / release_positive_on_target이며 나머지 설정은 동일하다.
- Windows Python `D:/CARLA/client-check/Scripts/python.exe`, 3.12.14 / 64bit, 실제 carla 패키지 0.9.16 및 import 경로 확인. PYTHONHOME/PYTHONPATH/VIRTUAL_ENV는 null이었다.
- OS 사전검사: CARLA/관련 Python/CrashReport 프로세스 0, 포트 2000~2002 관련 연결 0. C 여유 약 33.55GiB / D 약 181.67GiB로 launcher 조건 통과. 새 경로 기록 가능.
- canonical `scripts/start_m1_town02.ps1`을 변경하지 않고 Default renderer / 기존 CaptureLogs 옵션을 유지했다. 실행파일·지도 파일 존재 확인. 실제 지도 조회는 별도 미실행이다.
- 새 supervisor/창 종료/Runner 호출/RPC 사전검사 보조 파일은 경로를 새 -02로 바꾸고 준비 receipt 경계를 새 상태명으로 연결했다. 과거 실패 디렉터리의 `start_session.ps1`과 `os_check.ps1`은 복사하거나 실행하지 않았다. 공용 코드 변경은 없다.
- 새 보조 파일의 Python AST·PowerShell 구문 검사 exit 0, 신규 helper manifest 고정. 실제 PowerShell 호출 방식의 범위 차이는 이 정적 검사로 검증되지 않았다.

### 실제 시간순서

| 사건 | UTC / 근거 |
|---|---|
| 서버 생성 | 11:42:03.2519712Z / PID 14512 / Supervisor 25348 |
| 관찰기 실패 종료 기록 | 11:42:17.8883159Z / preparation-exit.json, exit 1 |
| 실패 후 별도 OS 읽기 관측 | 11:42:43.1833061Z / os-after-observer-failure.json |
| 이번 최초 기록된 소유 LISTEN | 위 OS 관측, 생성 후 약 39.9313초 / 2000~2002, PID 14512 |
| WM_CLOSE 요청 | 11:42:44.0524795Z / server-window-close.json, ActionResult true |
| 서버 종료 | 11:42:45.4839662Z / EXIT_OBSERVED / ExitCode 0 |
| Supervisor 종료 | 11:42:45.4946409Z / SupervisorExitCode 0 |
| 종료 후 OS 확인 | 11:43:04.6522476Z / 관련 프로세스 0, 포트 0 |

최초 LISTEN은 **기록된 관측 시각**이며 실제 개방 시각을 의미하지 않는다. 준비 관찰기의 정상 타임라인이 저장되지 않았으므로 이전 replay의 20.964초/244.239초를 이번 측정값으로 사용하지 않는다. 실패 후 OS 수집은 중단·정리를 위한 읽기 관측이며 준비 관찰기 재시도가 아니다.

서버 실행파일은 `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`. PID·경로·UTC 생성시각·부모 PID를 대조했다. 창은 숨겨진 상태였고 주행 전 화면 확인은 미실행이다. 기존 정상 종료 보조 코드로 해당 서버의 UnrealWindow 하나에만 WM_CLOSE를 보냈다. 강제종료하지 않았다.

### 오류 원본과 호출 경계

BASE/preparation.stderr.log의 핵심 원문:

```text
The term 'Write-M3NewJson' is not recognized as a name of a cmdlet, function, script file, or executable program.
```

BASE/preparation/는 생성됐지만 내부 관측 JSON과 passive-ready.json/startup-failure.json은 하나도 저장되지 않았다. 표준출력은 비어 있으며 표준오류와 외부 종료 코드 1을 보존했다. 실패 receipt 저장 경계가 앞선 오류를 가렸을 가능성이 있으므로 최초 오류가 반드시 이 저장 함수였다고 단정하지 않는다.

원래 계획 및 오프라인 CLI 검사는 다음 형식이었다.

```text
pwsh -NoProfile -File scripts/observe_m3_pi_preparation.ps1 -Mode Live -ActualAuthorized ...
```

이번 실제 도구 명령은 이미 실행 중인 PowerShell 안에서 다음 형식으로 호출했다.

```powershell
& ./scripts/observe_m3_pi_preparation.ps1 -Mode Live -ActualAuthorized -ReceiptPath ... -SupervisorReceiptPath ... -BeforePath ... -OutputDirectory ...
```

전체 실제 인자·명령 원문은 BASE/preparation-actual-invocation.json에 **실행 후 도구 기록에서 채록**했다. 계획 명령과 실제 명령을 같은 것으로 표기하지 않는다. 파일 해시는 같아도 PowerShell의 함수 유효 범위가 달라질 수 있다. 새 관찰기의 GetNewClosure 기반 저장/Live 읽기 콜백과 호출 범위의 상호작용은 다음 오프라인 분석 후보다. 이번 승인으로 수정하거나 오류 재현을 위한 두 번째 관찰기를 실행하지 않았다.

기존 66개 검사의 실제 CLI Replay는 독립 -File 진입을 사용했다. Live 검사는 승인 없는 실행 차단을 확인했으며 실제 OS 수집 성공을 검증한 것은 아니었다. 따라서 그 PASS는 보존하되 이번 호출 문맥 전체가 검증됐다고 확장하지 않는다. 별도 inline 실행 명령까지 사전 manifest와 통합검사로 고정하지 못한 점을 다음 작업에서 보완해야 한다.

### 단계별 결과

| 단계 | 이번 결과 |
|---|---|
| PORT_LISTEN_CONFIRMED | 실패 후 OS 원본에서 소유 LISTEN 확인. 준비 관찰기 성공 receipt 없음 |
| SERVER_PROCESS_READY_FOR_RPC_PROBE | 미충족 — 240초 관찰 전 오류 종료 |
| RPC_VERIFIED | NOT_VERIFIED / 실제 RPC 0 |
| LIVE_PRECHECK_PASS | NOT_EXERCISED |
| SENSOR_READY | NOT_EXERCISED |
| ACTUAL_FUNCTIONAL_RESULT | NOT_EXERCISED |

고정 연결 계획은 127.0.0.1:2000 / 30초였지만 실제 pre/Adapter/post에 적용한 결과는 없다. 서버 버전 RPC, 지도, 정지선/Actor, 실제 차체 물리, 센서 Mount·READY, 초기 상태는 검증하지 못했다.

## 3. Baseline 실제 결과

Baseline Runner를 호출하지 않았으므로 첫 throttle, 공간 0~40.1m, 시간 0~15초, 후기 10~15초 창 모두 미확보다. 속도·오차·진동·경로·종점·명령 적용 결과는 NOT_MEASURED다. 차량/센서 생성·world 변경이 없어서 주행 cleanup/복원을 실제 통과한 것으로 기록하지 않는다.

PAIR/baseline-gate.json은 BASELINE_GATE_FAILED, 원인은 PREPARATION_OBSERVER_FUNCTION_RESOLUTION_ERROR다. Baseline overshoot 때문이 아니라 준비 단계 실패 때문에 후보를 차단했다. 서버 생명주기 성공은 주행 기능 성공을 대신하지 않는다.

## 4. Candidate 실제 결과

**NOT_RUN_BASELINE_GATE_FAILED.** Candidate 서버·Runner·주행 각 0회다. CAND에는 계획 명령과 NOT_RUN 기록만 남겼다. Candidate raw/server 경로는 만들지 않았다. 후보 최고속도·도달시간·오차·제동·진동·종점 수치는 없으며 과거 Urban 수치를 대입하지 않는다.

## 5. 정량 비교와 최종 판정

실험 유효성 **BLOCKED_PRECHECK**, 기능/안전 **NOT_EXERCISED**, 후보 성능 **NOT_RUN**이다. 비교 가능한 raw가 없어 기존 평가기를 호출하지 않았고 그래프나 가상 성능 수치를 생성하지 않았다. 후보가 기존 Baseline보다 개선되는지 이번 시도로는 답할 수 없다. CANDIDATE_FAIL이나 VALID_COMPARISON으로 기록하지 않는다.

기본 Controller Baseline/후보 미채택, 기존 Baseline Urban Endpoint actual PASS, Candidate Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합 D를 유지한다. Overshoot·신호 ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료, 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE다.

## 6. 원본 보존 및 실행 환경

| 파일 | SHA256 |
|---|---|
| scripts/observe_m3_pi_preparation.ps1 | 103c1587224cf81c72ec54e886855f8dd1f067e9bf67a8b26d336b77a33ae0ed |
| tests/test_m3_pi_preparation.ps1 | 8ec8e8658ab5a7d01523651d2203742de8aefb54c35ce79c18c0d928156874f7 |
| config/m3_pi_straight_criteria.json | bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c |
| src/autonomy/m3_pi_metrics.py | 51b740f2034dc2e4d6132da5f5f99484e3760e7d16d4e10fe8d142bee9f90d92 |
| scripts/evaluate_m3_pi_straight.py | 87e658bcab656df4ad62177e37ed63e7cf4a412dac94e41026965174f7d7fd77 |

Runner·Adapter·전체 JSON·launcher를 포함한 상세 해시는 PAIR/source-manifest-before.json, 이번 비관찰 보조 코드는 execution-helper-manifest.json에 있다. 서버 시작 후 코드를 변경하지 않았다. 원본은 before/backup과 최종 preservation-after.json/output-manifest.json으로 대조한다.

준비 실패 원본, 이전 BLOCKED_PRECHECK, 이전 오프라인 A, 과거 RPC_READ_ONLY_PASS와 Urban 결과는 수정하지 않는다. Git stage/commit/push/reset/clean/stash, 설치, 제어 gain/PI/ROI/평가기준 변경은 하지 않았다.

최종 보존 감사는 이 문서 끝에 누적한다.

## 7. 다음 한 가지 승인 요청

**준비 관찰기의 실제 호출 경계를 CARLA를 시작하지 않는 오프라인 환경에서 재현·수정·검증하는 작업**을 제안한다. 이번 `& script.ps1`과 검증된 `pwsh -File`을 같은 저장 입력으로 비교하고, Live의 OS 읽기를 테스트 대역으로 바꾸어 콜백의 함수 조회와 실패 receipt를 검증한다. 먼저 기존 검증된 호출 방식을 정확히 지키는 것으로 해결되는지 확인하고 필요한 최소 변경만 검토한다.

새 CARLA/RPC/Runner 실행·PI 조정은 포함하지 않는다. 호출 전체의 오프라인 검증이 끝나기 전에 actual 재승인을 먼저 요청하지 않으며, 이번 보고 후 멈춘다.

## 최종 보존 감사

PAIR/preservation-after.json 확인 결과: HEAD·main 불변, modified 12 → 12, untracked 127 → 128, staged 0, lock 0, Git 가시 파일 646 → 647. 기존 가시 파일 중 승인된 상태문서 5개만 최신 기록을 앞에 누적했고 이전 전체 바이트는 그대로 보존했다. 새 가시 파일은 이 보고서 1개이며 삭제·예상 밖 변경은 0이다.

검증된 생산 소스·설정·스크립트·테스트 306개와 이번 보조 파일 6개의 SHA256 차이 0이다. 시작 시 선정 근거 429개 중 상태문서 5개를 제외한 424개는 해시 차이 0, 해당 문서 5개는 이전 원문 바이트 보존을 확인했다. 과거 결과 디렉터리에 쓰지 않았다. 이번 checks/server 원본과 문서·소스 해시는 새 output-manifest.json에 기록한다. 정상 종료 확인 뒤 추가 CARLA/RPC/관찰기/Runner 실행은 하지 않았다.
