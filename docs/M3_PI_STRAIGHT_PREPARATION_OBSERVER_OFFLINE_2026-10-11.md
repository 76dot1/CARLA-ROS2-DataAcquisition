# M3 직선 PI 준비 관찰기 오류 수정 — 2026-10-11

## 판정과 승인 경계

**A — OFFLINE PREPARATION OBSERVER FIX VERIFIED.** 저장 OS 관측과 합성 입력을 사용한 오프라인 결과다. 이번 작업의 CARLA 서버 시작·실제 Client 생성·RPC·actor 생성·tick·주행은 각각 0회다. 새 RPC_VERIFIED 또는 실제 주행 PASS는 없다. 이전 actual 승인의 남은 횟수를 사용하지 않았다.

이번 오류는 `CONFIRMED_EXECUTION_HELPER_PORT_STATE_SERIALIZATION_MISMATCH`이며 새 RPC timeout, 서버 기동 실패, PI Controller 오류가 아니다. 기존 파일럿 `BLOCKED_PRECHECK / NOT_RUN`과 관찰기 exit 1은 그대로 보존한다.

근거 루트: `results/analysis/2026-10-11-pi-preparation-observer-offline/` (아래에서는 OUT). 집계는 OUT/verification-summary.json, 최종 보존 검사는 OUT/preservation-after.json, 파일별 해시는 OUT/output-manifest.json이다.

## 1. 원본 코드와 오류 재현

실제 실패 파일은 `results/m3/m3pi-20261011-straight-pair-01-checks/start_session.ps1`이다. 과거 한 번의 실행을 위해 만든 보조 스크립트이며 canonical launcher가 아니다. 그 스크립트의 OS 수집 경계는 같은 디렉터리의 `os_check.ps1`이다. 둘 다 수정하지 않았고 OUT에 원본 사본을 보존했다.

사용자 문서에서 짧게 적은 baseline 디렉터리의 실제 경로는 `results/m3/m3pi-20261011-straight-baseline-01-checks/`와 `results/m3/m3pi-20261011-straight-baseline-01-server/`다.

원본 파일에서 아래 식을 추출하여 저장된 startup-1 관측에만 적용했다. 원본 시작 스크립트 전체는 실행하지 않았다.

```powershell
$listeners=@($snap.Ports|Where-Object {$_.State -eq 'Listen' -and $_.LocalPort -in @(2000,2001,2002)})
$ready=@($listeners|Where-Object {$_.LocalPort -eq 2000}).Count -eq 1
```

확인된 실제 enum(숫자와 상태 이름을 대응시키는 열거형)은 `Microsoft.PowerShell.Cmdletization.GeneratedTypes.NetTCPConnection.State`다. enum 객체의 ToString()은 Listen, JSON 직렬화 표현은 숫자 2, JSON 복원값은 System.Int64였다. 복원된 숫자에 ToString()을 적용해도 결과는 "2"여서 문제를 해결하지 못한다. 원본 비교식은 False, listener 수는 0, ready는 False였다. 원본 포트는 2000, 소유 PID는 27432였다. 재현 결과는 OUT/before-reproduction.json에 별도로 저장했다.

## 2. 변경 파일·함수와 정규화

새 재사용 코드: `scripts/observe_m3_pi_preparation.ps1`. 과거 results 안의 오류 원본을 덮어쓰지 않았다. 새 테스트: `tests/test_m3_pi_preparation.ps1`.

| 함수/경계 | 내용 |
|---|---|
| Get-M3TcpStateType | Get-NetTCPConnection의 명령 메타데이터에서 실제 enum 형식 확인. Replay에서 OS 포트 조회는 하지 않음 |
| ConvertTo-M3TcpState | 실제 enum 이름/값 대응으로 정규화. 원본값·자료형·정규화 이름·인식 여부 기록 |
| ConvertTo-M3Integer | 포트·PID의 정수 및 숫자 문자열 검증 |
| Get-M3PreparationAssessment | 기존 포트·PID·경로·생성시각·부모 PID·fatal/crash·240/300초 조건을 함께 검사 |
| Invoke-M3PreparationObservation | Live와 Replay가 공유하는 실제 관찰 루프. 원본 관측과 판정 저장, 오류·시간상한·저장 실패 차단 |
| Get-M3LiveSnapshot | 기존 OS 읽기 명령과 오류 정책·fatal 패턴 유지. 이번 작업에서는 호출하지 않음 |
| CLI 진입점 | Replay 기본값. Live에는 명시적 ActualAuthorized 필요. 기존 출력 경로 재사용 거부 |

지원 표현은 실제 enum, 정수, Listen/LISTEN 등 대소문자 차이가 있는 정확한 enum 이름, unsigned decimal 숫자 문자열이다. **숫자 2를 무조건 Listen으로 매핑하지 않는다.** 사용 중인 enum에 정의된 값인지 확인한다. Closed·Established·TimeWait 등 다른 정상 TCP 상태는 Listen으로 인정하지 않는다. null·빈 문자열·미정의 숫자·bool·소수·배열/객체 상태값도 준비 완료로 인정하지 않는다.

Ports/Processes 단일 객체와 배열은 같은 검사를 거친다. 빈 포트 배열은 대기 상태이며 성공이 아니다. 누락/null 필드, 잘못된 숫자형, 중복 대상 listener는 차단한다. 타 PID의 2000~2002 listener, 경로·생성시각·부모 PID 불일치, 프로세스 종료·신원 부족·예상 밖 관련 프로세스도 차단한다. 상태 정규화 뒤에도 기존 소유권·생명주기 검사는 남는다.

## 3. 상태와 시간 계약

| 상태 | 의미 |
|---|---|
| PORT_LISTEN_CONFIRMED | 승인된 서버가 대상 포트 2000을 LISTEN으로 소유한다는 OS 관측 |
| SERVER_PROCESS_READY_FOR_RPC_PROBE | 프로세스 신원, 포트 소유권, 생성 후 240초 이상·300초 미만, fatal/new crash 부재 등 준비 조건 충족 |
| RPC_VERIFIED | 실제 RPC 요청/응답의 별도 검증. 이번 결과에는 없음 |

모든 새 준비 결과의 RpcStatus는 NOT_VERIFIED다. Replay에는 OFFLINE_SAVED_OS_REPLAY 범위를 표시한다. OS 명령 성공 여부는 bool true만 허용한다. 과거 저장 레코드는 오류 시 중단하는 OS 수집 명령이 모두 끝난 후에만 저장되므로 성공으로 해석하며, 새 레코드에 명시된 실패값은 반드시 존중한다.

실제 운용의 20초 관찰 간격 및 240초 최소/300초 상한 정책은 유지했다. 읽기 전후의 시간상한, 역행/중복 관측시각, 입력 소진, OS 예외, 대기 예외, 저장 예외를 검사한다. 원본 관측을 먼저 저장하고 정규화 결과를 별도 저장한다. 성공 receipt 저장이 실패하면 exit 0으로 반환하지 않는다. 실패 receipt까지 저장할 수 없으면 예외가 최상위 exit 1로 전파된다. 새 코드가 서버 시작·RPC·종료를 수행하지 않으므로 기존 cleanup/WM_CLOSE 호출 책임은 외부 실행 절차에 남는다.

## 4. 저장 시간순 관측 및 실제 루프 Replay

저장된 `os-timeline.jsonl`의 19개 레코드로 초기 무점유, 프로세스 등장, LISTEN 지속, 정상 종료, 포트 해제를 검사했다. startup-1~14의 승인 PID LISTEN 관측이 정규화된다. 최초 **기록된** LISTEN은 UTC `2026-10-11T10:52:26.4150409Z`, 서버 생성 후 20.9641708초다. 포트가 실제로 열린 정확한 순간을 의미하지 않으며 관측 사이를 보간하지 않았다.

Live/Replay가 공유하는 Invoke-M3PreparationObservation을 저장 startup 입력으로 실행했다. 13개 관측을 읽고 12회 테스트 대기를 거쳐 startup-12의 원래 시각 `2026-10-11T10:56:09.6899224+00:00`, 서버 생성 후 244.2390523초에 SERVER_PROCESS_READY_FOR_RPC_PROBE를 반환했다. 실제 CLI 자식 프로세스에서도 exit 0과 passive-ready.json을 확인했다. 이는 저장 자료를 다시 판정한 결과이며 그 시각에 실제 RPC가 실행됐다는 뜻이 아니다.

19개 전체 생명주기 검사는 종료 후 상태까지 확인하며, 준비 루프는 준비 성공에서 끝난다. 이 둘을 구분한다. 최종 CLI 근거는 OUT/tests-final/cli-success/, 전체 생명주기 판정은 OUT/tests-final/lifecycle-replay.json이다. 오류 재현 초기 JSON의 시각은 PowerShell 자동 날짜 변환으로 동일 순간의 +09:00 표현이고, 새 Read-M3Json은 DateKind String으로 원래 시각 문자열을 보존한다.

## 5. 오프라인 검증 결과와 실행 명령

실행 디렉터리는 프로젝트 루트, PowerShell은 기존 `C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe`, Python은 기존 `D:/CARLA/client-check/Scripts/python.exe`다. 설치는 하지 않았다.

```powershell
pwsh -NoProfile -File tests/test_m3_pi_preparation.ps1 -OutputDirectory results/analysis/2026-10-11-pi-preparation-observer-offline/tests-final
D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/analysis/2026-10-11-pi-preparation-observer-offline/run_python_regression.py connection-regression test_m3_pi_connection
pwsh -NoProfile -File tests/test_m1_launcher.ps1
```

| 검사 | 결과 | 프로세스 종료 코드 | 근거 |
|---|---|---|---|
| 신규 준비 관찰기 | 고유 66 / PASS 66 / FAIL 0 / ERROR 0 / SKIP 0 | 0 | OUT/tests-final/result.json, tests.jsonl, CLI별 invocation 및 출력 |
| 기존 Python 연결 회귀 | 고유 25 / PASS 25 / FAIL 0 / ERROR 0 / SKIP 0 | 0 | OUT/connection-regression/result.json 및 원본 로그 |
| 기존 launcher 테스트 스크립트 | 1개 스크립트의 assertion 26개 PASS | 0 | OUT/launcher-regression.log, json |

고유 테스트 ID 합계는 **91개 PASS**다. launcher assertion 26개는 이 합계에 더하지 않는다. 연결 회귀에는 실제 carla.Client 생성 차단 장치를 사용했으며 시도/실제 생성 모두 0이다. launcher 테스트의 가상 PID는 테스트 대역 출력이다. 이전 553개 PASS는 역사적 결과로 유지하고 이번에 재실행하거나 새 관찰기 검증 수로 합산하지 않았다.

정상 입력 외에도 모든 다른 enum 상태, 포트/소유권/신원 오류, 단일·배열·빈/누락 JSON, 239/240/299/300초 경계, OS/대기/저장 실패, 실제 CLI 실패 종료와 JSON 일치, 승인 없는 Live 차단, 기존 출력 보존을 검사했다. Live와 Replay가 같은 루프를 호출하고 새 코드에 서버 시작/RPC 호출이 없는 것도 검사했다.

초기 오류도 삭제하지 않았다. 원본 식 추출 첫 시도는 CRLF 처리 오류로 중단되어 reproduction-setup-01-error.log에 남겼다. tests-01은 대소문자만 다른 검사 ID를 중복으로 본 테스트 코드 오류로 3개 PASS 뒤 중단했으며 runner-error.log와 당시 소스 사본을 보존했다. ID를 숫자 인덱스로 구분한 tests-02는 65개 PASS였다. 이후 원본 관측 보존 검사 1개를 추가한 최종 소스로 tests-final 66개를 실행했다. Python 첫 호출의 경로 오타는 테스트 수집 전 exit 1이며 python-regression-launch-01-error.log로 보존했다. 이 초기 중단을 최종 FAIL/ERROR 0 집계로 숨기거나 삭제하지 않았다.

## 6. 소스·근거 SHA256과 보존

| 파일 | SHA256 |
|---|---|
| 원본 start_session.ps1, 변경 전후 동일 | f8b87ca31f69a32e2ea9822721fc5e49902f55b50b6035887dc294b10a454e25 |
| 원본 os_check.ps1, 변경 전후 동일 | ae8bcfafeee8f05833ffc0572aaedf397ed337015d494ce04347c2a878e8482a |
| 새 scripts/observe_m3_pi_preparation.ps1 | 103c1587224cf81c72ec54e886855f8dd1f067e9bf67a8b26d336b77a33ae0ed |
| 새 tests/test_m3_pi_preparation.ps1 | 8ec8e8658ab5a7d01523651d2203742de8aefb54c35ce79c18c0d928156874f7 |
| 기존 config/m3_pi_straight_criteria.json | bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c |
| 기존 scripts/evaluate_m3_pi_straight.py | 87e658bcab656df4ad62177e37ed63e7cf4a412dac94e41026965174f7d7fd77 |

OUT/before.json에 시작 시 Git 가시 파일 643개, 기존 소스·설정·스크립트·테스트 304개, 기존 근거 291개 해시를 저장했다. OUT/source-manifest-after.json에는 기존 304개와 새 관찰기·검사 2개를 합친 306개가 있다. 기존 Controller/PI 정책·gain/Behavior/Localization/설정/Runner/평가기/SessionObserver/canonical launcher/tick/timeout/ROI/GREEN2/freshness/cleanup은 변경하지 않았다. 최종 대조 결과는 아래 보존 감사에 기록한다.

과거 준비 관찰기 exit 1, PID 27432 원본 OS 기록, WM_CLOSE/server exit 0, 이전 RPC_READ_ONLY_PASS, 이전 실패, Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D를 그대로 유지한다. 과거 RPC timeout 직접 원인은 여전히 NOT_CONFIRMED다. Controller 기본은 Baseline, 후보 미채택이며 Overshoot/ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다.

## 7. 남은 실제 검증과 다음 한 가지 승인 요청

제안: **수정된 준비 관찰기를 사용한 새 Baseline 최대 1회 → 안전·자료·정리 게이트 통과 시 Candidate 최대 1회.** 이번에는 실행하지 않으며 새 승인을 받아야 한다.

새 actual 직전에 새 관찰기, 실제 실행 절차 보조 코드, Runner, Controller, 설정, 평가기, launcher를 포함한 manifest(파일별 SHA256 목록)를 다시 고정·대조한다. 기존 출력과 겹치지 않는 run ID를 사용한다. 현재 306개 목록은 준비 자료이며 미래 actual 시작 전 재확인을 대신하지 않는다.

호출 계획은 OUT/next-actual-call-plan.json에 저장했다. 기존 canonical launcher로 승인된 서버를 시작한 뒤 새 관찰기 CLI를 직접 호출한다. 과거 results의 start_session.ps1을 다시 호출하지 않는다.

```powershell
pwsh -NoProfile -File scripts/observe_m3_pi_preparation.ps1 -Mode Live -ActualAuthorized -ReceiptPath <new-server>/server-started.json -SupervisorReceiptPath <new-checks>/supervisor-start.json -BeforePath <new-checks>/os-before-launch.json -OutputDirectory <new-checks>/preparation
```

이는 실행하지 않은 계획용 명령이다. CLI의 Replay 경로로 실제 진입점과 공유 루프를 검증했지만 Live OS 수집과 미래 orchestration 전체를 actual 검증했다고 주장하지 않는다. 다음 승인 뒤 exit 0 및 새 passive-ready.json의 SERVER_PROCESS_READY_FOR_RPC_PROBE를 확인하는 외부 게이트를 사용해야 한다. 이전 상태 문자열이나 이전 준비 receipt를 재사용하면 안 된다.

다음 actual의 남은 단계는 사용자 화면 관찰 준비 재확인 → 준비 관찰 → 별도 RPC/지도 검증 → 센서 READY → 기존 runner의 explicit 127.0.0.1:2000/timeout 30 연결 → Baseline 주행 → 원본 로그·안전·명령 적용·종점·정상 정리 확인이다. 준비 성공만으로 센서 READY나 주행 PASS를 대신하지 않는다. Baseline의 기존 안전·자료·정리 게이트가 실패하면 Candidate NOT_RUN으로 끝내며 자동 재시도하지 않는다. 성능 비교는 기존 기준/평가기 그대로 수행한다. Candidate 채택이나 개선 달성은 두 실행의 유효한 평가자료 이후 별도 판단이다.

## 8. 최종 보존 감사

OUT/preservation-after.json의 최종 대조: HEAD/branch는 main/8f9914a86d1f831563b457260b7f434609dbcb03 그대로다. modified 12 → 12, untracked 124 → 127, staged 0 → 0, lock 0 → 0, Git 가시 파일 643 → 646이다. 원격 main은 NOT_VERIFIED이며 실제 원격과 대조하지 않았다.

기존 파일 중 바뀐 것은 승인된 상태문서 5개뿐이다. 새 Git 가시 파일은 관찰기·테스트·이 보고서 3개다. 기존 소스·설정·스크립트·테스트 304개 및 기존 근거 291개 SHA256 차이 0, 없어진 파일 0, 최종 검사에 사용한 306개 source manifest와 현재 차이 0을 확인했다. 상태문서 5개는 각각 이전 전체 바이트가 현재 문서 뒤에 그대로 남아 있다. Git stage/commit/push/reset/clean/stash는 수행하지 않았다. OUT은 기존 규칙에 따라 Git에서 제외된 별도 근거 디렉터리이며 최종 산출물 해시 목록을 함께 남겼다.
