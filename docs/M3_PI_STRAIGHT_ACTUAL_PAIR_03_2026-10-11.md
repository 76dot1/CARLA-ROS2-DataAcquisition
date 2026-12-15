# M3 직선 PI pair-03 — 파일럿 사전검사 결과

2026-10-11 KST. **BLOCKED_PRECHECK / NOT_EXERCISED / NOT_RUN. 서버 시작 전 중단.**

준비 관찰 호출 템플릿과 생산 소스는 검증본 그대로다. 그러나 기존 직선 파일럿의 서버 감독·창 표시/정상 종료·RPC 사전검사·Runner 콘솔/실행 보조 파일은 이전 `-02` 경로에 묶여 있다. 새 `-03` 입력·출력과 새 준비 게이트까지 연결된 기존 실행 경로를 확인하지 못했다. 이번 승인문 2·13·15절은 미검증 수정이 필요하면 서버를 시작하지 말고 보고하며 새 helper 작성/수정을 금지한다. 따라서 이번에는 서버를 시작하지 않았다.

직전 오프라인 작업에서 검증한 것은 준비 호출 경계다. 전체 실행 생명주기까지 새 Run ID로 재사용 가능하게 고정하지 못한 **실행 준비의 누락**이며 사용자 관찰 준비 미응답이나 CARLA/RPC/PI 실패가 아니다. 사용자에게 추가 실행 승인을 먼저 요구하지 않고 기존 파일·가능한 입력·정상 종료 경계를 확인한 뒤 중단했다. 보조 도구의 경로 문자열을 즉석 치환하거나 다른 언어의 새 실행 보조 코드로 우회하지 않았다.

근거: `results/m3/m3pi-20261011-straight-pair-03-checks/`(이하 CHECKS). Baseline/Candidate `-03`의 raw/checks/server 6개 디렉터리는 만들지 않았다. 새 pair-03 공통 검사 폴더만 생성했다.

## 1. 실행 수량

| 항목 | 이번 횟수 |
|---|---:|
| CARLA 서버 시작 | 0 |
| 준비 상위 호출부 / Live 관찰기 실행 | 0 / 0 |
| 실제 Client 생성 / RPC | 0 / 0 |
| Baseline Runner / 실제 주행 | 0 / 0 |
| Candidate Runner / 실제 주행 | 0 / 0 |
| 차량·센서 actor 생성 / Client tick | 0 / 0 |
| WM_CLOSE / 강제종료 / 자동 재시도 | 0 / 0 / 0 |

환경 조회용 Python만 사용했다. CARLA 패키지의 설치 메타데이터를 읽었으며 carla import·추론은 하지 않았다. 코드 테스트·기존 124개 테스트·Launcher 26 assertions도 이번에는 재실행하지 않았다. 새 검사는 파일/해시/계약/OS의 읽기 전용 사전검사다.

## 2. 준비 관찰기 및 연결

### 검증본 대조

- branch main / HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`.
- 시작 modified 12 / untracked 파일 131 / staged 0 / lock 0. 기본 `git status --short`의 untracked 항목은 디렉터리 묶음 때문에 119개이며, 실제 파일 수 131과 구분한다.
- `src/scripts/config/tests`의 현재 파일 집합 308개 및 SHA256 모두 직전 source-manifest-after.json과 일치. 새 파일·누락·내용 차이 0.
- 직전 오프라인 output-manifest 1,242개 파일도 전부 일치. 기존 Git 가시 파일 650개와 선정 근거 1,807개를 새 before.json에 고정했다.
- 고정 PowerShell 실행파일·버전 7.6.5 일치. Python은 `D:/CARLA/client-check/Scripts/python.exe`, 3.12.14 / 64비트, 설치 CARLA 배포판 메타데이터 0.9.16. 실제 서버 버전 응답은 NOT_VERIFIED.
- 두 설정 차이는 `controller_integral_policy`: baseline → release_positive_on_target 하나뿐이다. Controller·설정·평가기·합격 기준·Launcher·관련 테스트는 변경하지 않았다.

| 대상 | 확인한 SHA256 |
|---|---|
| 상위 invoke_m3_pi_preparation.ps1 | 5d0704611fb2a8b8065e2b66d18499458e11840768b4d6537cc6926b250e59a5 |
| observe_m3_pi_preparation.ps1 | 8469428b5c6445aea085f5b850790a5a1399c89916a516186b70ed5df9ae212a |
| 저장 .ps1.txt 파일 바이트 | e8ac06e84d744d09d53749b2d496eb27d3e3b16b39b7dc44a495b3a1a58ffc38 |
| JSON 내부 명령 문자열 UTF-8 | 2a84945a07184ba86697b8668c45d024877199c1a128d6de908d328e37eb8bfd |

파일은 CRLF, JSON 내부 명령은 LF 줄바꿈이므로 마지막 두 해시는 서로 다른 대상을 나타낸다. 파일 바이트는 이전 output-manifest 값과 일치하고, 명령 문자열은 plan.command_sha256 및 .ps1.txt의 읽은 텍스트와 일치한다. 템플릿 변조나 코드 변경으로 분류하지 않는다. 원본을 수정하지 않고 CHECKS/verified-inputs/에 그대로 복사했다.

### 차단한 구체적 연결 경계

아래 파일은 `results/m3/m3pi-20261011-straight-pair-02-checks/` 아래 기존 파일이며 실행하지 않았다.

| 파일 / 위치 | 실제 코드와 필요한 연결 |
|---|---|
| supervisor.ps1:1,4–5 | Policy만 받으며 checks/server가 `-$Policy-02`로 고정. 새 -03 supervisor/server 기록 경로를 전달할 입력이 없음 |
| owned_window.ps1:1,4–5,9 | Policy/Action만 받으며 -02 server-started.json으로 PID·경로·생성시각을 검증. 새 -03 서버에 기존 WM_CLOSE 절차를 적용할 receipt/output 입력이 없음 |
| server_precheck.py:10–13 | -02 출력·과거 source manifest를 사용하며 `preparation/passive-ready.json`만 읽음. 새 `preparation-invocation/gate.json` 및 하위 결과 경로와 연결되지 않음 |
| runner_console.ps1:1,4,7,11–12 | -02 console-ready/start-run.flag/runtime/exit와 같은 폴더의 invoke_once.py를 사용 |
| invoke_once.py:7–16 | -02 raw/checks/source manifest/final-preflight/user-ready/baseline gate 고정 |

기존 `scripts/start_m1_town02.ps1`은 새 OutputDirectory를 받을 수 있고, 직선 Runner도 새 output과 명시적 연결 옵션을 받을 수 있다. Launcher나 Runner 자체의 새 결함을 발견한 것으로 확대하지 않는다. 다만 이 두 CLI만 직접 실행해서 별도 감독·정상 종료·콘솔·게이트 연결 누락을 건너뛰지 않았다. 확인한 이전 RPC/Urban/직선 창 종료 스크립트도 각각 과거 receipt에 고정돼 있다. `run_m1_windows_session.ps1`은 서버 종료 도구가 아니다.

기존 -02 receipt를 -03에 복사하거나 과거 입력 경로를 덮어쓰는 방식은 허용하지 않는다. PowerShell 파일을 만들지 않고 inline 명령이나 다른 언어로 같은 보조 코드를 새로 작성하는 우회도 하지 않았다. 이번 작업에서 준비 호출 자체의 인자·옵션·scope·240/300초 정책은 변경/실행하지 않았다.

### OS 사전검사와 단계별 상태

이번 사용자 준비 답변은 **“이번 실행을 관찰할 준비가 됐습니다”**다. 과거 답변은 재사용하지 않았다. 서버 시작 전 차단하여 실제 화면 표시 및 주행 직전 두 번째 확인에는 도달하지 않았다.

제한된 도구 셸의 최초 CIM(Windows 프로세스 조회) 호출은 접근 불가로 exit 1이었다. 동일 승인 범위의 Windows 호스트 읽기 검사에서는 정상 조회됐다. 이는 실제 CARLA 시도·RPC 실패 또는 automatic retry가 아니며 sandbox-os-query-error.json에 따로 남겼다. 자동 승인 검토 거절은 없었다.

저장 OS 관측 UTC `2026-10-11T12:20:35.0476741+00:00`: CARLA/관련 Python/CrashReport 프로세스 0, 포트 2000–2002 관련 연결 0. C 여유 약 33.53GiB / D 약 181.67GiB로 Launcher의 22/25GiB 기준 이상, 기존 서버 실행파일/Town02 지도 파일 존재. 새 공통 검사 폴더 기록 성공. Launcher 실행과 CARLA 실제 지도 조회는 하지 않았다.

| 단계 | 이번 판정 |
|---|---|
| PORT_LISTEN_CONFIRMED | NOT_EXERCISED — 서버 미시작, 사전 포트 비점유만 확인 |
| SERVER_PROCESS_READY_FOR_RPC_PROBE | NOT_EXERCISED |
| 준비 상위 gate.json / 관찰 시각 / exit | NOT_RUN / 없음 / 해당 없음 |
| RPC_VERIFIED | NOT_VERIFIED, 요청 0 |
| LIVE_PRECHECK_PASS | NOT_EXERCISED |
| SENSOR_READY | NOT_EXERCISED |
| ACTUAL_FUNCTIONAL_RESULT | NOT_EXERCISED |

고정 연결 계획은 127.0.0.1:2000 / timeout 30초다. 소스의 pre snapshot → Adapter.connect → post snapshot 전달은 검증본 그대로지만 이번 실제 적용·응답은 없다. 과거 244.239초 Replay 또는 RPC PASS를 이번 관찰로 대체하지 않았다.

## 3. Baseline 결과

실제 주행 NOT_RUN / 기능 NOT_EXERCISED. 첫 throttle, 0–40.1m·0–15초·10–15초 창, 최고속도·도달시간·MAE/RMSE(평균 절대오차/평균 제곱근 오차), 실제 초기 차체·physics·센서 READY는 모두 미측정이다. Collision/INVALID/ABORT도 주행하지 않았으므로 안전 PASS나 주행 중 0건으로 판정하지 않는다. Endpoint/cleanup/복원은 NOT_EXERCISED.

`BASELINE_VALID_FOR_COMPARISON`을 부여하지 않았다. Baseline 게이트는 미실행이며 Candidate는 `CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED`. Baseline 속도 성능 때문에 중단한 것이 아니다.

## 4. Candidate 결과

Candidate 서버·Runner·주행 모두 0 / 성능 NOT_RUN. 계획된 정책 차이는 release_positive_on_target 한 키이며, 최고속도·도달시간·추종오차·제동·진동·안전 결과는 없다. 기본 Controller는 Baseline을 유지하고 후보를 채택하지 않았다.

## 5. 정량 비교

| 항목 | Baseline | Candidate |
|---|---|---|
| GT/센서 최고속도·overshoot | 미측정 | 미측정 |
| GT >20km/h ZOH 시간·목표 도달시간 | 미측정 | 미측정 |
| 공간/시간/후기 MAE·RMSE | 미측정 | 미측정 |
| 명령 전환·진동·불필요 제동 | 미측정 | 미측정 |
| Endpoint·안전·cleanup | NOT_EXERCISED | NOT_EXERCISED |

실험 유효성은 BLOCKED_PRECHECK다. 좋아지거나 악화된 항목을 산출할 실제 자료가 없어 평가기를 실행하거나 빈 그래프·합성 속도 자료를 만들지 않았다. Candidate FAIL도 PASS도 아니다.

## 6. 보존·종료

이번 변경은 이 신규 보고서, 상태문서 5개의 결과 누적, CHECKS의 감사 자료뿐이다. 소스·설정·기존 테스트·실험 helper 수정 0, 기존 근거 삭제/덮어쓰기 0을 종료 해시 비교로 확인한다. 전체 before/source/configuration/template/helper 리뷰와 뒤의 preservation-after.json을 근거로 한다.

Runner/Server/Supervisor는 생성하지 않았으므로 exit code는 **해당 없음(null)**이다. 0으로 만들거나 SERVER_EXIT_PASS를 부여하지 않는다. 최종 OS 검사에서 관련 프로세스·포트가 없는지 다시 기록한다. 실행하지 않은 상태를 정리 성공으로 대체하지 않는다.

이전 pair-01 포트 상태 비교 오류 BLOCKED, pair-02 PowerShell 함수 조회 오류 BLOCKED와 두 실행의 actual 각 0회는 그대로다. 이전 읽기 전용 RPC PASS, Urban Baseline Endpoint actual PASS, Urban Candidate 기능 PASS / 성능 NOT_EVALUATED / 종합 D를 유지한다. Overshoot·신호 ROI OPEN ISSUE, Curve Lead RESEARCH/PAUSED, M3 전체/M4/M5 미완료, remote main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE다. Git stage/commit/push/reset/clean/stash/checkout, 설치·환경 변경·튜닝·Notion 갱신은 하지 않았다.

## 7. 다음 작업 — 실행 생명주기 연결의 오프라인 정리 1건

**기존 helper의 Run ID/경로 입력화와 새 준비 gate 소비 경계를 오프라인으로 구현·통합검증**하는 작업 하나만 제안한다. 현재 미승인이므로 이 보고서는 구현 제안이며 코드는 작성하지 않았다.

구체 범위는 위 5개 보조 파일의 과거 원본을 보존하고, 프로젝트 scripts 쪽에 재사용 가능한 실행 경계를 만드는 것이다. Run ID/Policy·server/checks/raw 경로·source manifest를 명시적으로 받아 서로 일치하는 새 경로만 허용한다. 서버 감독 receipt/실제 exit, PID·실행파일·생성시각 재검증 후 기존 WM_CLOSE, 화면 표시와 사용자 준비 기록, 단일 Runner 실행 기록을 동일 실행 ID로 연결한다. RPC 사전검사는 새 상위 gate와 하위 passive-ready의 경로·상태·신원을 함께 검증해야 한다. 검증된 준비 caller/observer와 Launcher, Controller/설정/평가기에는 변경이 필요하지 않다.

완료 기준: Baseline/Candidate의 두 새로운 ID를 넣은 동일 전체 실행 구조에서 (1) 기존 폴더 불변 및 경로 충돌 차단, (2) 새 신원·준비 gate·사용자 준비·Baseline gate 누락 시 실행 차단, (3) 실제 사용할 PowerShell 호출 형식의 인자/한글·공백/cwd/stdout/stderr/exit 전달, (4) 오류 시 재시도 없음·종료 실패 시 Candidate 차단을 테스트 대역으로 검사한다. 서버/프로세스/RPC/창은 오프라인 대역만 사용하고 실제 호출 횟수 0을 증명한다. **준비 관찰 호출 1개뿐 아니라 시작→준비→RPC 연결 경계→콘솔→정상 종료까지 실제 사용할 전체 호출 템플릿과 해시를 함께 고정**해야 한다.

이 작업의 승인만 요청하며 actual 파일럿 재개·추가 실험·PI 튜닝을 자동 진행하지 않는다. 현재 승인에서 남은 횟수를 보충 실행에 사용하지 않는다.

## 최종 보존 대조 완료

CHECKS/preservation-after.json: HEAD/main 불변, modified 12 → 12 / untracked 파일 131 → 132 / staged 0 / lock 0, Git 가시 파일 650 → 651. 기존 파일의 변경은 승인된 상태문서 5개뿐이며 각 문서의 이전 전체 바이트를 보존했다. 신규 Git 가시 파일은 이 보고서 1개다. 소스/설정/스크립트/테스트 308개 SHA256 차이 0, 선정 근거 1,807개 중 누적문서 5개를 제외한 1,802개 SHA256 동일, 기존 파일 삭제·예상 밖 변경 0. 과거 pair-02의 빈 preparation 폴더에도 결과를 채워 넣지 않았다. 기존 실패 폴더의 파일 집합도 동일하다.

최종 OS 관측 UTC 2026-10-11T12:22:32.7948316+00:00에서 관련 프로세스 0 / 포트 연결 0을 확인했다. 새 Baseline/Candidate -03 raw/checks/server 6개 경로는 모두 여전히 없다. 기록/검증 명령의 최종 exit 0은 문서·보존 감사의 성공이며 CARLA actual PASS가 아니다. 실제 실행용 helper를 생성·수정하지 않았고 보존 기록을 위한 읽기/해시/문서 저장만 수행했다. 새 결과물 해시는 CHECKS/output-manifest.json에 있다.
