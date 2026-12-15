# 2026-10-11 최신 — 직선 PI 추종오차 분석·차기 정책 설계 완료

저장 baseline-05/candidate-05의1,119개 명령(stamp 포함)을 기존 Controller로 차이0 재현했다. 직접 기록과 재구성 P/I를 구분한다. 최초 해제4.50초에는 이미 GT21.278332km/h였다. I1.800760 해제로 PI가 동일 입력의+.195756(throttle)에서−.128381(brake)로 바뀐다. 이후 재축적·재해제8.65/12.60초가 확인됐다. 의미 있는 전환5회 전체를 분석했으며4.95초 throttle.002003의 strict전환은 기존.01기준에서 제외되는 이유도 남겼다.

시간창 도달후10.5초 중 목표미달7.00→9.05초. GT MAE의 초과구간기여−.327675보다 미달기여+.768555가 커서 총+.440880 악화됐다. ±.5km/h 누적체류는.25→.45초로 소폭 개선됐으나1초정착은 둘 다없다. 모든 안정성지표가 악화됐다고 단정하지 않는다. 센서구간평균과 급격한GT변화가 확인됐으며 엔진/기어·액추에이터 지연의 독립 기여는 미확정이다.

추천1개: 목표 접근·상승 추세에서 양의 적분 유입을 억제하고 잔량을 연속 감소시키는 opt-in 정책. 수학적 설계만 작성했으며 새 정책 구현·파라미터/Kp/Ki튜닝·새속도궤적 검증은 없다.20km/h 기존기준 우선 통과 후25→30→35 단계별 기준을 사전 확정한다.35도달·안정성 NOT_VERIFIED.

분석 무결성/오차기여8개 재합성 일치, 국소6검사PASS·exit0. CARLA서버/Client/RPC/주행·모델추론·설치·Git변경명령·Notion0. 기존소스/설정/평가기/raw 보존, 상태문서는 원문 바이트를 보존해 누적한다. 기본Baseline/후보1미채택·성능FAIL/양쪽기능PASS, Urban후보종합D, Overshoot·ROI OPEN, M3전체/M4/M5미완료 유지. remote main NOT_VERIFIED.

보고서: docs/M3_PI_TRACKING_CAUSE_AND_NEXT_POLICY_2026-10-11.md. 분석·CSV·그래프·검사·보존근거: results/analysis/2026-10-11-pi-tracking-cause/.

재개 시 보고서4절의 설계 및 최소변경지점,6절의검증계획을 읽는다. compare_plans가후보1이름에고정된점도 반영해야 하며 기존평가기준을완화하지 않는다. 새정책 수치와 실제성능은 미확정이다.

---

# 2026-10-11 최신 — 직선 PI 실제 비교 확보 / 후보 성능 FAIL

**VALID_COMPARISON / Baseline·Candidate FUNCTIONAL_PASS / CANDIDATE_FAIL / SERVER_EXIT_PASS.** 실행 보조 연결을 수정하고 유효한 baseline-05/candidate-05 한 쌍을 확보했다. 종료 조건 A에 따라 추가 실행 없이 종료한다.

15초 GT 최고속도 22.165569→21.827316km/h, GT >20 지속시간 3.500000→1.450000초로 줄었고 최초 목표 도달은 모두4.5초다. 목표 도달 이후 공간·시간×센서·GT×MAE·RMSE 8개 비교는 모두 악화됐다. 15초 GT 추종 MAE1.454916→1.895795 / RMSE1.554276→2.096513km/h, 의미 있는 가속·제동 전환0→5, 센서 목표 경계 통과13→6이다. 후보는 최고21km/h·시간창초과1초·경계2회 기준 일부와 추종8개 기준에 실패했다. 기본 Controller Baseline/후보 미채택 유지, 한 쌍으로 통계적 강건성 주장 없음.

서버3/4회, Runner2/4회(Baseline1/Candidate1), 확인된 인프라 재시도1, 성능 재시도0, 강제종료0. 첫 baseline-04는 새 창 helper의 로컬/UTC 시각 비교 오류로 주행 전 차단됐다. 정확한 소유권 확인과 WM_CLOSE로 정상 종료한 뒤 UTC 비교를 수정하고18PASS/0FAIL/0ERROR/0SKIP·exit0을 확인했다. 두 실제 주행은 동일 frozen312소스를 사용했다. 각 Runner/서버/supervisor exit0, 마지막 관련 프로세스·포트0.

두 실행 collision/controlINVALID/ABORT/SAFETY_STOP 각0, 명령 Baseline549/549/549·Candidate570/570/570, 차체최소여유 각1.076416m. 종점 센서/GT거리 약0.248262/0.248739m, 속도0/0m/s를21표본1.000000015초 유지, cleanup/복원PASS. 실제 주행화면·sparseRGB·로그 연결 보존, 전체영상이라고 주장하지 않는다.

추가: scripts/invoke_m3_pi_session.ps1, scripts/m3_pi_session.py, scripts/m3_pi_window.ps1, tests/test_m3_pi_session.py. 기존308소스·설정·평가기·테스트 불변. 초기 import ERROR와 exit전달 FAIL, 첫actual 창오류 원본·수정 전 소스·재시도 결정을 보존했다. 상태문서5개는 종료 시 누적, 과거 원문 바이트 보존. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03 유지; remote main NOT_VERIFIED. Git변경명령·설치·보안변경·튜닝·Notion 없음.

과거 Urban Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 및 pair-01/02/03 차단 원본은 그대로다. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지.

보고서: docs/M3_PI_STRAIGHT_SESSION_REPAIR_ACTUAL_2026-10-11.md. 근거: results/m3/m3pi-20261011-straight-pair-04-checks/ 및 baseline-05/candidate-05 raw·checks·server, results/analysis/2026-10-11-pi-session-repair/. 최종 보존 대조: 해당 analysis의 preservation-after.json.

재개 지점: 유효 비교 완료 상태다. 서버/Runner가 종료되어 있고 남은 실행 예산으로 재시도하지 않는다. 다음은 사용자가 선택할 저장 로그 분석이며 과거 실제 승인을 재사용하지 않는다.

아래는 이번 작업 이전 원문을 그대로 보존한 이력이다.

---

# 2026-10-11 최신 — 직선 PI pair-03 사전검사 차단 / 서버 미시작

**BLOCKED_PRECHECK / NOT_EXERCISED / NOT_RUN.** 이번 서버·준비 호출부/관찰기·Client/RPC·Baseline/Candidate Runner/주행·actor/tick·재시도는 각각 0회다. 이번 관찰 준비 답변은 받았으며 사용자 미응답으로 멈춘 것이 아니다.

소스·설정·스크립트·테스트 308개와 고정 준비 호출 템플릿, 직전 산출물 manifest 1,242개가 모두 일치했다. 그러나 기존 pair-02 supervisor/owned_window/runner_console/invoke_once는 -02 경로가 코드에 고정돼 있고, server_precheck도 과거 준비 결과 경로를 읽는다. 새 -03의 감독·정상 종료·RPC/콘솔 전체 연결은 고정되지 않았다. 직전 오프라인 검증은 준비 호출 경계의 검증이며 전체 실행 생명주기 완료로 확대하지 않는다.

사용자 승인문 2·13·15절의 미검증 변경 시 시작 금지와 새 helper 작성/수정 금지에 따라 **서버 시작 전에 중단**했다. 준비 caller/observer 자체의 새 실패나 RPC timeout/PI 오류가 아니다. 즉석 경로 치환·보조 코드 작성·준비 관찰 재호출 없이 실제 파일/계약을 조사했다. 기존 124 PASS와 Launcher 26 assertions는 과거 오프라인 결과이고 이번 재실행은 없다.

Windows 호스트 사전 OS 조회에서 관련 프로세스 0/포트 2000–2002 비점유, 기존 Python 3.12.14 64bit/설치 CARLA 메타데이터 0.9.16/PowerShell 7.6.5를 확인했다. 초기 제한 셸 CIM 접근 오류와 호스트 읽기 성공을 분리 기록했다. carla import/RPC 0. 실제 창·센서·속도·평가창·Endpoint/cleanup은 NOT_EXERCISED이며 서버/Runner exit는 미생성으로 해당 없음이다.

시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 파일 131/staged 0/lock 0. Git 가시 650개·선정 근거 1,807개·소스 308개를 고정했고 변경은 신규 보고서와 상태문서 5개 누적 및 새 감사 자료뿐이다. 문서의 이전 전체 바이트·기존 FAIL/PASS/result는 보존한다. 최종 수치는 새 preservation-after.json에 기록한다.

과거 pair-01/02 BLOCKED, RPC 진단 PASS, Urban Baseline Endpoint PASS, Urban Candidate 기능 PASS/성능 NOT_EVALUATED/종합 D를 유지한다. 기본 Controller Baseline/후보 미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체/M4/M5 미완료, remote main NOT_VERIFIED다. 코드/설정/테스트/helper·Git 이력·설치·시스템·Notion 변경 0.

**다음 한 가지 제안:** 과거 helper 원본을 보존하고 Run ID/경로 입력과 새 준비 gate 소비를 연결한 전체 생명주기 호출을 오프라인 구현·통합검증한다. 현재는 제안뿐이며 미구현·미승인이다. 추가 actual이나 튜닝을 시작하지 않는다.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_03_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-03-checks/`. 아래 과거 원문은 전체 바이트를 보존한다.

---

# 2026-10-11 최신 — 준비 관찰기 실제 호출 경계 오프라인 검증 A

**A — OFFLINE ACTUAL INVOCATION PATH VERIFIED.** 실제 pair-02 호출 명령을 기록에서 확보하여 수정 전 오류를 재현했다. 독립 pwsh -NoProfile -File은 PASS였고, 실제 상위 구조의 & observer.ps1은 Write-M3NewJson 오류를 재현했다. 진단 복사본에서 함수가 이미 정의되어 있어도 closure 안에서는 Get-M3LiveSnapshot 조회가 먼저 실패하고 실패 저장의 Write-M3NewJson 조회가 다시 실패함을 확인했다. 과거 actual 최초 예외는 저장되지 않아 PRIMARY_ERROR_NOT_RECOVERABLE로 유지한다.

신규 scripts/invoke_m3_pi_preparation.ps1이 독립 PowerShell -File 실행과 인자 전달, stdout/stderr·exit 수집, JSON 파싱 및 준비 게이트를 담당한다. observer는 최초 오류를 저장 전에 stderr로 보존하고 2차 기록 오류를 분리하도록 catch만 보강했다. 포트 enum·PID·신원·fatal/crash·240/300초·Live OS 수집 및 제어·설정·평가기·launcher 정책은 변경하지 않았다. 부모 안에서 observer를 직접 &로 호출하지 않는다.

이번 최종 고유 검사 **124 PASS / FAIL·ERROR·SKIP 각 0 / exit 0**: 신규 통합 32 + 확정 명령 전체 1 + 기존 관찰기 66 + 관련 연결 25. 별도 launcher 1 script/26 assertions PASS는 합산하지 않는다. 첫 통합 26 PASS/6 FAIL은 테스트 명령 인용 오류·메타데이터 안전검사 오탐이며 당시 소스와 로그를 보존하고 테스트만 수정했다. 과거 553개는 재실행하지 않았다.

저장 OS 관측의 244.2390523초 준비 판정을 상위 gate.json까지 확인했으며 새 서버 성공이 아니다. Live 분기는 OS 읽기·시계 대역을 둔 격리 복사본으로 검사했다. 이번 서버·Client·RPC·actor·tick·주행·추론 각각 0회. 과거 pair-02 BLOCKED_PRECHECK/NOT_EXERCISED/NOT_RUN/SERVER_EXIT_PASS는 그대로다.

정확한 다음 호출 명령·SHA256·cwd·로그·게이트·검사 ID는 results/analysis/2026-10-11-pi-preparation-invocation-offline/next-actual-invocation-verified.json 및 .ps1.txt에 고정했다. 신규 Baseline/Candidate -03 경로 충돌 없음 확인. 템플릿은 실행 승인이 아니며 실제 시작 전 소스/경로와 사용자 준비를 재확인한다. 실제 상위 명령도 임의로 간소화하지 않는다.

기본 Controller Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합 D, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. 기존 원문·실패 폴더 보존, Git 변경 명령·설치·시스템 변경 없음.

보고서: docs/M3_PI_STRAIGHT_PREPARATION_INVOCATION_OFFLINE_2026-10-11.md. 근거: results/analysis/2026-10-11-pi-preparation-invocation-offline/. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 128/staged 0/lock 0. 최종 보존 대조는 preservation-after.json에 기록한다. 아래 과거 원문을 전체 바이트로 보존한다.

인계: 상위 준비 진입점은 scripts/invoke_m3_pi_preparation.ps1. 이 파일이 자식 observer를 독립 -NoProfile -File로 실행하고 gate.json까지 검사한다. exit 0만으로 후속 진행하지 않는다. 준비 게이트와 RPC_VERIFIED는 별개이며 이번 결과는 오프라인이다. source-manifest-after.json 308개와 새 invocation template을 사용한다.

---

# 2026-10-11 최신 — 준비 관찰기 반영 actual pair-02 / 호출 오류로 BLOCKED_PRECHECK

**서버 1회 / 준비 관찰기 LIVE 1회(exit 1) / 실제 Client·RPC·Runner·actor·tick·Baseline/Candidate 주행 각각 0회.** 검증된 scripts/observe_m3_pi_preparation.ps1을 사용했으나 Write-M3NewJson 함수를 찾지 못하는 오류로 중단했다. Codex가 검증된 독립 pwsh -File 대신 현재 PowerShell 안에서 & script.ps1으로 호출한 차이를 확인했다. 파일 해시뿐 아니라 실제 호출 문맥까지 일치시키지 못한 실행 연결 문제다. 호출 범위와 오류의 인과관계, 저장 실패 이전의 최초 예외는 추가 오프라인 재현이 필요하다. RPC timeout/서버 기동 실패/PI 오류로 분류하지 않는다.

준비 조건을 우회하거나 수정·재시도하지 않았다. 소유 서버 PID 14512 / Supervisor 25348, 생성 UTC 11:42:03.2519712Z. 실패 후 최초 기록된 LISTEN은 11:42:43.1833061Z(생성 후 약 39.9313초)이며 실제 포트 개방 순간을 의미하지 않는다. 240초 준비 관찰 미완료, 실제 지도·차체·센서 READY·주행 기능 NOT_EXERCISED. 원본 준비 폴더에 관측 JSON이 없으며 stderr와 외부 종료 코드 1을 보존했다.

WM_CLOSE 1회 / 강제종료 0 / 자동재시도 0. 서버 exit 0, Supervisor exit 0, 종료 후 관련 프로세스 0·포트 0 확인. **실험 유효성 BLOCKED_PRECHECK / 기능 NOT_EXERCISED / 후보 성능 NOT_RUN / 서버 SERVER_EXIT_PASS.** Candidate는 NOT_RUN_BASELINE_GATE_FAILED다. 속도·도달시간·오차·진동·종점 및 세 평가창의 실제 자료가 없어 평가기/비교 그래프를 생성하지 않았다.

시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 127/staged 0/lock 0. 최종 검증 소스·설정·스크립트·테스트 306개 일치와 새 helper manifest를 확인했다. 기존 제어·설정·평가기·launcher 변경 없음. 이전 91개/553개 PASS와 과거 actual 원본은 보존하고 이번 LIVE 호출 성공으로 확대하지 않는다. 최종 보존 대조는 새 pair-02-checks/preservation-after.json에 있다.

Controller 기본 Baseline/후보 미채택, 기존 Urban Baseline Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D 유지. Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료, 원격 main NOT_VERIFIED, OneDrive Cloud OUT_OF_SCOPE. Git 변경 명령·설치·튜닝·Notion 갱신 없음.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_RETRY_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-02-checks/`, `m3pi-20261011-straight-baseline-02-checks/`, `m3pi-20261011-straight-baseline-02-server/`, `m3pi-20261011-straight-candidate-02-checks/`. 아래 과거 원문은 전체 바이트를 유지한다.

인계: 관찰기 source 해시는 같아도 actual invocation은 계획과 달랐다. BASE/preparation-actual-invocation.json에 실제 도구 명령을 실행 후 채록했다. startup-failure.json조차 없으므로 stderr/exit 1을 실패 근거로 사용한다. 오류 코드를 지금 수정하거나 관찰기/서버를 다시 실행하지 말고 다음 오프라인 작업 승인을 기다린다.

---

# 2026-10-11 최신 — 준비 관찰기 정규화 수정 / A OFFLINE PREPARATION OBSERVER FIX VERIFIED

저장 OS State=2(System.Int64)를 문자열 Listen과 비교한 원본 오류를 재현했다. 실제 TCP enum 메타데이터로 정규화하는 재사용 코드 `scripts/observe_m3_pi_preparation.ps1`와 신규 검사 `tests/test_m3_pi_preparation.ps1`를 추가했다. 과거 results 안의 start_session.ps1/os_check.ps1은 수정하지 않았다. 원본값과 정규화 결과를 함께 남기고 포트·PID·프로세스 신원·fatal/crash·240/300초 정책을 유지한다.

최종 신규 고유 66개 + 관련 연결 회귀 고유 25개 = 91개 PASS, FAIL/ERROR/SKIP 각 0, 두 프로세스 exit 0. 기존 launcher 1개 스크립트의 assertion 26개 PASS/exit 0은 합계에 더하지 않는다. 초기 재현 추출/테스트 ID/명령 경로 오류 로그도 보존했다. 이전 553개 PASS는 역사적 결과이며 이번에 재실행하지 않았다.

저장 19개 생명주기 관측을 검사했고 실제 공유 루프·CLI Replay는 startup 관측 13개에서 서버 생성 후 244.2390523초에 SERVER_PROCESS_READY_FOR_RPC_PROBE/exit 0을 반환했다. 최초 기록된 LISTEN은 생성 후 20.9641708초이며 정확한 포트 개방 순간으로 해석하지 않는다. PORT_LISTEN_CONFIRMED와 준비 완료, 실제 RPC_VERIFIED는 별개다. 이번 RpcStatus는 NOT_VERIFIED다.

이번 서버 시작·실제 Client·RPC·actor·tick·주행 각각 0회. 이전 파일럿 BLOCKED_PRECHECK/NOT_RUN과 관찰기 exit 1, 서버 정상 종료 원본을 보존한다. 기존 Endpoint actual PASS, Candidate Urban 기능 PASS/성능 NOT_EVALUATED/종합 D, 이전 RPC PASS 및 이전 실패는 변경하지 않는다. Controller 기본 Baseline/후보 미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3 전체·M4/M5 미완료 유지. 원격 main NOT_VERIFIED.

보고서: `docs/M3_PI_STRAIGHT_PREPARATION_OBSERVER_OFFLINE_2026-10-11.md`. 근거: `results/analysis/2026-10-11-pi-preparation-observer-offline/`. 시작 HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified 12/untracked 124/staged 0/lock 0. 최종 변경·해시 대조는 해당 근거의 preservation-after.json에 기록한다. 아래 과거 원문은 바이트 단위로 보존한다.

인계 핵심: 새 진입점은 scripts/observe_m3_pi_preparation.ps1이다. 다음 호출 계획은 근거 디렉터리 next-actual-call-plan.json에 있다. 기존 launcher/Runner/SessionObserver/Controller를 변경하지 않았다. Live 수집은 미실행이고 CLI Replay로 동일 루프를 검증했다. 이전 실제 승인을 재사용하지 않는다.

---

# 2026-10-11 최신 — 연결 수정 반영 파일럿: 준비 관찰 보조 코드 오류 / BLOCKED_PRECHECK·NOT_RUN

**서버1회 / Baseline0회 / Candidate0회 / 실제Client·RPC·actor·tick·주행 각각0. 자동재시도0.** 이번 actual 승인을 받고 새 소스304개 manifest와 환경을 대조한 뒤 Baseline용 서버를 시작했지만, Codex가 이번에 작성한 준비 관찰 보조 스크립트의 자료형 비교 오류로 실행 전 중단했다. 직접 원인은 CONFIRMED_EXECUTION_HELPER_PORT_STATE_SERIALIZATION_MISMATCH다.

포트는 실제로 생성 후20.964초부터 PID27432 소유 LISTEN이었다. OS JSON의 State=숫자2를 관찰기가 문자열 Listen과 비교해 ready=False로 잘못 처리했다. “포트가 열리지 않았다”는 진행 안내는 오류였으며 사용자에게 정정했다. 새 CARLA RPC timeout이나 Runner/PI 실패가 아니다. 저장 원본·열거형 확인으로 원인을 검증했고 실패 코드를 고쳐 재시도하거나 과거 판정을 PASS로 바꾸지 않았다.

준비 관찰은 300초 한도 도달로 exit1. 기존 WM_CLOSE 정상 종료1회 후 서버 exit0 / Supervisor exit0 / 관련 프로세스0 / 포트해제를 확인했다. 강제종료0. 실제 지도·차체·센서READY·제어·평가창·종점은 NOT_EXERCISED이며 서버 정상 종료를 기능 PASS로 대신하지 않는다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED, 후보 성능 NOT_RUN. 속도·추종 수치나 비교 그래프는 자료가 없어 생성하지 않았다.

기존 생산 소스·설정·테스트304개, 기준·평가기 해시 유지. 과거553개 PASS는 저장 검증이며 이번 신규 PowerShell 관찰기까지 검증했다는 뜻이 아니다. 이전10/11 RPC PASS·E/NOT_RUN·오프라인A,10/10 RPC timeout,Endpoint PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 과거 RPC timeout 직접원인 NOT_CONFIRMED. Controller기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4/M5미완료, 원격main NOT_VERIFIED 유지.

보고서: `docs/M3_PI_STRAIGHT_ACTUAL_PAIR_2026-10-11.md`. 근거: `results/m3/m3pi-20261011-straight-pair-01-checks/` 및 `straight-baseline-01-checks/`, `straight-baseline-01-server/`, `straight-candidate-01-checks/`. 시작 main/8f9914a86d1f831563b457260b7f434609dbcb03, modified12/untracked123/staged0/lock0. 과거 원문은 아래에 그대로 보존한다.

인계 주의: startup 로그의 listener=False는 실제 포트 부재가 아니었다. 이번 보고서와 saved-port-observation-replay.json을 먼저 읽고 원본 오류를 보존한다. 사용자의 첫 준비답변은 받았지만 주행직전 화면확인 단계에는 도달하지 않았다.

---

# 2026-10-11 최신 — 직선 PI 연결 인자 오프라인 검증 A / actual NOT_RUN

**A — OFFLINE CONNECTION WIRING VERIFIED.** 새 승인 범위인 오프라인 수정·회귀검증만 수행했다. `--host`, `--port`, `--connect-timeout` 전체 지정/전체 생략을 지원하고, 같은 설정을 pre snapshot → 상속된 Adapter.connect → post snapshot에 전달한다. 공용 SessionObserver에 port/RPC timeout opt-in만 추가했다. 옵션 생략 시 기존 localhost:2000, snapshot 상한30초 / connect10초, 호출 순서와 예외 처리 유지. CarlaAdapter.connect·Controller·JSON·신호·센서·tick·cleanup 시간제한은 불변이다.

기존 직선35 PASS 후 신규25 검사에서 테스트의 잘못된 로그 키 참조로 ERROR1/exit1을 발견했다. `motion_target`을 실제 `target`으로 고친 뒤 신규25 PASS/exit0, 기존 회귀528 PASS/exit0. 고유 **553 PASS / FAIL0 / ERROR0 / SKIP0**이며 35개 중복 및 반복 실행을 합산하지 않았다. 첫 오류 로그 보존. Baseline 저장167개 명령/timestamp 재현 PASS, 두 JSON 차이는 적분정책 하나, 기준·평가기 SHA256 불변이다. 이번 결과는 합성 입력/외부 경계 대역의 오프라인 검증이며 속도 개선이나 실서버 연결 성공이 아니다.

생산 코드 수정은 `scripts/run_m3_pi_straight.py`, `src/autonomy/adapters/m1_session_adapter.py` 두 파일, 신규 테스트는 `tests/test_m3_pi_connection.py`다. 명시적 모드의 요청값·전달값·관측 적용값·adapter 보고 endpoint를 구분하고 실제 네트워크 검증은 NOT_VERIFIED로 둔다. pre 실패의 post 미실행 사유와 connect/prepare/주행/cleanup/저장/post 예외를 보존하며 주소 우회 재시도는 없다.

서버/실제Client/실제RPC/actor/tick/주행 각각0. Git stage/commit/push 등·설치·튜닝·추론·Notion·OneDrive 설정 변경0. HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, 원격main NOT_VERIFIED 유지. 과거10/11 RPC PASS와 E·NOT_RUN,10/10 timeout,Endpoint actual PASS,Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D 보존. 기본Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료 유지.

보고서: `docs/M3_PI_STRAIGHT_CONNECTION_OFFLINE_2026-10-11.md`. 새근거: `results/analysis/2026-10-11-pi-straight-connection-offline/`의 before/backup/시험로그/verification-summary/preservation-after/output-manifest. 기존 원문은 아래에 그대로 보존한다.

인계 시 이번 보고서와 최종 보존 대조를 먼저 읽는다. 연결 옵션은 실행환경 인자이며 PI 비교 변수나 새 Core 기능이 아니다. 실제 주행을 시작하지 말고 새 승인을 기다린다.

---

# 2026-10-11 최신 — 직선 actual 승인 후 정적 사전검사 차단 / E·NOT_RUN

**E — BLOCKED_PRECHECK / NOT_RUN.** 사용자가 Baseline1회→유효성/안전/정리 게이트 통과 시 Candidate1회, 서버최대2개를 새로 승인했으나, 시작 전 연결 계약 대조에서 차단했다. 이번 서버/Client/RPC/runner/actor/tick/실제주행은 각각0회다. Candidate는 CANDIDATE_NOT_RUN_BASELINE_GATE_FAILED이며 이유는 Baseline 실행 전 공통사전검사 차단이다. 실제 안전·기능 FAIL이나 새RPC timeout으로 분류하지 않는다.

승인 조건은 Windows호스트의 127.0.0.1:2000/timeout30초다. 실제 runner의 pre/post snapshot은 localhost 고정(50/126행), adapter는 a.connect() 무인자(53행)여서 상속된 CarlaAdapter.connect의 localhost:2000/10초를 사용한다. CLI는 config/output/actual-authorized만 있고 JSON에 연결키가 없으며 미정의키를 거부한다. 기존 보조 실행기도 이를 바꾸지 않는다. localhost와127.0.0.1의 동등성을 가정하거나 factory/monkey patch로 몰래 변경하지 않았다.

사용자 승인문3절의 “코드·설정 변경이 필요한 경우, 승인 없이 수정하지 말고 BLOCKED_PRECHECK로 보고” 조건을 적용했다. 서버OS/240초관측/LIVE_PRECHECK·센서READY·화면준비·actual은 진행하지 않았다. 사용자 관찰준비도 요청하지 않았다. 실제 성능자료가 없어 그래프/속도/오차/종점 성공을 만들지 않았다.

최종 오프라인 tests-04-final/result.json에 기록된 source/config/script/test303개와 현재 SHA256은 전부 일치한다. 과거35PASS/exit0는 저장결과 확인이며 이번재실행이 아니다. 두 JSON의 값 차이는 controller_integral_policy 하나다. 기준파일SHA bbad24ab2ce7c10f1e18209a46d4fa58489802ed824f411292f96cf84752535c, 평가기SHA 51b740f2034dc2e4d6132da5f5f99484e3760e7d16d4e10fe8d142bee9f90d92 유지.

10/11 RPC_READ_ONLY_PASS/SERVER_EXIT_PASS는 유지하며 근본원인은 NOT_CONFIRMED다. 과거10/10 직선실패원본, Baseline Endpoint PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D 보존. 기본Controller Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료, 원격main NOT_VERIFIED, OneDrive클라우드 OUT_OF_SCOPE 유지.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked120/staged0/lock0. Git가시639파일·소스303개·선정증거192개 대조와 문서5개 이전바이트 보존을 수행한다. 새근거는 results/m3/m3pi-20261011-straight-pilot-checks/에만 기록하며 actual/server폴더는 만들지 않았다. 코드/설정/기존테스트 변경0, 설치/튜닝/Git변경명령/Notion0.

[연결 차단 근거·미실행 항목·파일 보존·최소 수정안](docs/M3_PI_STRAIGHT_ACTUAL_PILOT_2026-10-11.md)

**다음 행동 하나:** 직선 runner에 명시적 host/port/connect timeout 전달과 전후 snapshot 동일host 사용을 위한 최소 오프라인 수정·회귀검증만 승인할지 검토한다. 공용 기본값·cleanup/tick timeout·제어/센서/평가기준을 유지하는 구체안은 보고서7절에 있다. 현재 미승인으로 수정하지 않았으며, 수정 후 actual도 새 소스해시와 함께 다시 확인받는다. 추가실행 없이 멈춘다.

---

# 2026-10-11 최신 — 단일 버전 RPC A: 읽기 전용 PASS / 서버 정상 종료

**RPC_READ_ONLY_PASS / SERVER_EXIT_PASS.** 새 사용자 승인에 따라 m3rpc-20261011-version-only-01 전용 서버1회·Client1회·get_server_version1회만 수행했다. 차량/센서생성0, tick0, 실제주행0, 자동재시도0. 과거 RPC timeout 직접 원인은 NOT_CONFIRMED, 재발방지 NOT_VERIFIED이며 이번 조건의 연결 확인과 구분한다.

Windows호스트 D:/CARLA/client-check/Scripts/python.exe, Python3.12.14 64bit, 실제 carla 경로 D:/CARLA/client-check/Lib/site-packages/carla/__init__.py. 기존 Default launcher/CaptureLogs 고정, 서버·검사 동일호스트 실행문맥, 127.0.0.1:2000/timeout30초. 서버PID17376/생성UTC03:49:32.2885748, Supervisor24172, 생성후241.505906초에 요청하여 client/server0.9.16 응답. 포트2000 최초관측은 생성후11.589752초이며 정확한 Listen 전환시각은 아니다. OS타임라인48개·fatal/GPU패턴0·기존CrashContext메타정보동일.

원본 monotonic 응답시간0.0초는 GetTickCount64 해상도15.625ms의 한계이며 지연0을 뜻하지 않는다. UTC기록간격3.001ms에는 파일쓰기/처리가 포함되므로 순수RPC시간으로 제시하지 않는다. 수치보정을 위해 재호출하지 않았다. 과거 실패와 주소·실행문맥·대기조건이 동시에 달라 직접 원인을 확정하지 않았다. 공용소스·설정·제어정책 변경0.

소유신원 재확인 뒤 WM_CLOSE1회, 서버EXIT_OBSERVED/ExitCode0, Supervisor/Client프로세스exit0, 03:53:37.3051100UTC 관련프로세스0/포트2000–2002해제 확인. 강제종료0. 지도조회/변경·world API·actor·TrafficManager·실제주행은 하지 않았다. RPC PASS를 센서READY/Endpoint/PI성능 PASS로 확대하지 않는다.

Baseline Endpoint actual PASS, Candidate Urban 기능PASS/공식성능NOT_EVALUATED/종합D, 기존직선파일럿BLOCKED_PRECHECK/NOT_RUN 및 Baseline·Candidate actual각0회 유지. 기본Controller Baseline/후보미채택, Overshoot·신호ROI OPEN ISSUE, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5미완료. GitHub원격main NOT_VERIFIED, OneDrive클라우드 OUT_OF_SCOPE.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked119/staged0/lock0. 기존Git가시638개·source/config/script/test303개·선정증거143개를 시작해시와 대조한다. 문서5개의 이전바이트를 보존하며 새 결과만 누적한다. 실제시험원본/과거PASS·FAIL은 변경하지 않는다. 새진단 전용스크립트는 results/diagnostics/m3rpc-20261011-version-only-01-checks/ 안에만 있으며 기존테스트재실행·설치·튜닝·Git stage/commit/push·Notion0.

[단일 요청·실행환경·시각·원인등급·종료·보존 결과](docs/M3_PI_STRAIGHT_RPC_DIAGNOSTIC_RESULT_2026-10-11.md)

**다음 행동 하나:** 새 공통 사전검사와 직선 Baseline1회→안전/자료조건 충족 시 Candidate1회의 최대한쌍 actual 파일럿을 별도로 승인할지 검토한다. 실제지도/차체/physics/센서READY/초기조건/관찰준비/단일tick/정리 검증과 기존고정평가기준을 유지해야 한다. 이번승인으로 주행을 시작하지 않으며 자동후속작업 없이 멈춘다.

---

# 2026-10-10 최신 — 직선 PI RPC 기존 기록 분석·진단계획만 완료

**PLAN_ONLY / NOT_EXECUTED. RPC 장애 NOT_RESOLVED / NOT_VERIFIED, 직접 원인 NOT_CONFIRMED.** 이번 사용자 승인은 저장 기록·현재 소스 조사와 계획 문서 작성뿐이다. 서버 시작·CARLA import·Client 생성·RPC·actual·모델 추론·테스트 재실행은 각각 0회다. 코드·설정·환경·Git 이력 변경 없이 문서와 보존 감사만 작성했다.

직전 Endpoint 재검증은 사용자가 다시 보낸 임시폴더/Endpoint 오프라인 승인에 따른 별도 작업이었다. 동일29개=28PASS/1SKIP, Endpoint포함72개=71PASS/1SKIP, FAIL/ERROR0, exit0 기록을 유지하며 이번에 재실행하지 않았다. 해당 재검증은 RPC 연결을 확인한 일이 아니며 별도 새 RPC 진단 결과는 확인되지 않았다. 과거 실제 실행 승인/관찰 준비 답변은 재사용하지 않는다.

실패 파일럿은 첫 get_server_version(localhost:2000)에서 timeout30000ms/검사exit1. 지도 조회·spawn·tick·두 주행 이전이며 서버PID8984의 WM_CLOSE/exit0/포트해제는 별도 성공이다. B의 서버/검사 실행 문맥 차이와 서버 준비/응답성이 원인 후보지만 확정하지 않았다. A/B는 Windows Python3.12.14 64bit·동일실행파일을 사용했고 로그 수집 옵션은 달랐다. A의 저장 성공precheck 첫server_version은 생성후234.077초, B는 요청 시작시각/간격 미기록이다. A의 서버 최초 요청시각 또는 필수 준비시간을 뜻하지 않는다.

권장 후속 범위는 새 소유서버 최대1회 → Windows호스트 D:/CARLA/client-check/Scripts/python.exe, 127.0.0.1:2000, timeout30초, get_server_version1회 → 신원 재확인/WM_CLOSE 정상종료·포트해제다. 기존 launcher/옵션을 보존하고 생성후240초/준비한도300초의 수동 OS관측 계획을 제안한다. 기존 snapshot 검사기는 world/map까지 호출하므로 사용하지 않는다. 재연결/지도/actor/tick/주행은 제외하며 현재 미승인이다. RPC결과와 서버정리를 나눠 기록하고 종료미검증은 SERVER_EXIT_FAILURE가 우선한다.

Baseline Endpoint actual PASS, Candidate Urban 기능PASS/성능NOT_EVALUATED/종합D, 직선파일럿BLOCKED_PRECHECK/두actual0회, 기본Controller Baseline/후보미채택, Overshoot·ROI OPEN, Curve Lead RESEARCH/PAUSED, M3전체·M4·M5 미완료를 유지한다. 원격main NOT_VERIFIED, OneDrive OUT_OF_SCOPE, 설치/튜닝/commit/push/Notion0.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked118/staged0/lock0. 기존Git가시637파일·소스303개·선정증거143개를 시작해시와 대조하며 누적문서4개의 이전바이트를 보존한다. 감사근거는 results/analysis/2026-10-10-rpc-diagnostic-plan-01/preservation-after.json이다. 과거PASS/FAIL/result는 수정하지 않는다.

[실패단계·A/B/C 비교·단일 진단절차·판정·Git 보존 계획](docs/M3_PI_STRAIGHT_RPC_DIAGNOSTIC_PLAN_2026-10-10.md)

**다음 행동 하나:** 보고서를 검토한 뒤 새서버최대1회+버전RPC1회+정상종료만 승인할지 결정한다. 승인 전 자동 시작하지 않으며 이번 계획은 구현/연결 성공 기록이 아니다.

---

# 2026-10-10 최신 — Endpoint 현재 구현 오프라인 재검증 완료

사용자가 재요청한 범위는 임시폴더 ERROR12 재확인과 Endpoint 종료 조건 분리의 오프라인 구현·검증까지다. 현재 종료 분리는 이미 구현돼 있어 재구현/되돌리기 없이 새 검사만 수행했다. **동일29개=28PASS/FAIL0/ERROR0/SKIP1, Endpoint 포함72개=71PASS/FAIL0/ERROR0/SKIP1, 각각 exit0.** 29개 ID가 원 로그와 완전 일치하며 과거ERROR12 전부 이번PASS다. 29개는72개에 포함된다. SKIP1은 이전과 같은 명시적 설치 지도 검사다.

프로젝트 내부 새 격리 TEMP/TMP/TMPDIR를 검사 프로세스에만 지정했다. 과거 실패 temp 경로는 없어 정확한 ACL 원인은 여전히 미확정이며 시스템 기본 temp를 복구했다고 주장하지 않는다. Windows 권한·전역환경·OneDrive 설정 변경0. CARLA/ROS2/모델 import를 차단했고 시도0, **이번 서버/Client/주행/추론0**이다.

기본 b_stop은 기존 B RED 종료와 fallback을 보존한다. endpoint는 명시적 전용 설정이며 B 정지만으로 성공하지 않는다. fresh GREEN2/신호 통과 뒤 정상 종점 제동, 센서·GT 각각평면/잔여거리≤0.5m, 속도≤0.2m/s, 연속시각≥1s, 차체·명령 적용·정리/복원을 모두 요구한다. 관련Endpoint22개 테스트PASS. GT 제어 대체, gain/감속/HSV/freshness 변경0. 기능 source/config/test303개 모두 작업 전과 동일하며 새 설계 변경은 없다.

기존10/10 Baseline Endpoint actual PASS와 후보Urban 기능PASS/성능NOT_EVALUATED/종합D,10/2제한PASS·01FAIL,10/3DEMO를 보존한다. 직선PI의RPC precheck BLOCKED/두 주행0회도 그대로이며 이번 재검증으로 해결되지 않았다. 기본Controller는Baseline,overshoot/ROI OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료다.

HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`, 시작modified11/untracked117/staged0/lock0. 원격main NOT_VERIFIED/OneDrive OUT_OF_SCOPE,commit/push/설치/튜닝/Notion0. 기존636개파일·별도증거82개와 과거FAIL/원테스트10개 해시를 대조한다. 문서4개는 이전바이트를 보존해 누적하고 기능파일은 수정하지 않았다.

보고서: [Endpoint 재검증](docs/M3_URBAN_ENDPOINT_OFFLINE_RECHECK_2026-10-10.md). 새 검사근거: `results/resume/2026-10-10-endpoint-offline-recheck-02/`의 `same-29/result.json`, `endpoint-72/result.json`, `contract-review.json`, `preservation-after.json`.

**지금 사용자 행동 하나:** 재검증 보고서와 추가actual 단일 시나리오 계획을 검토한다. 기존Endpoint actual이 존재하므로 추가 실행은 별도회귀이며 최초검증으로 되돌리지 않는다. RPC연결·실제지도·센서·차체·새세션/화면 확인은 별도승인 뒤 진행할 선행조건이다. 이번 요청은 RPC진단이나 actual승인이 아니며 자동 후속작업 없이 멈춘다.

---

# 2026-10-10 직선 PI 파일럿 사전검사 중단 — BLOCKED_PRECHECK / NOT_RUN

이번 최대 Baseline 1회 + Candidate 1회 승인은 공통 검사에서 중단했다. **Baseline 실제 주행 0회 / Candidate 실제 주행 0회**다. 준비용 전용 CARLA 서버 1회 시작 후 첫 `get_server_version()`에서 30초 RPC timeout(exit 1)이 발생했다. 차량·센서 생성/지도 변경/world.tick/runner/양의 throttle은 0회다. Candidate는 `NOT_RUN_BASELINE_GATE_FAILED`, 후보 성능은 NOT_RUN이다. 원인은 NOT_CONFIRMED이며 서버와 검사기의 실행 환경 차이를 우선 진단해야 한다.

303개 소스·설정·테스트 SHA256이 최종 오프라인 검사와 일치하고 설정 차이는 적분 정책 하나다. 기존 528개 고유 테스트 범위/최종35 PASS/저장167명령 회귀는 이전 오프라인 근거이며 이번 재실행이 아니다. 실제 차체·physics·센서 READY·초기조건과 고정 평가창은 미검증/미실행으로 유지한다.

서버 PID8984를 실행파일·생성시각·포트 소유권으로 확인하고 WM_CLOSE 1회로 정상 종료했다. 서버 exit0, 관련 프로세스0/포트 해제 확인. 강제종료·재시도·추가 주행 없음. `src/scripts/config/tests` 변경0, 기존 근거/미커밋 작업/과거 판정 보존. HEAD main `8f9914a86d1f831563b457260b7f434609dbcb03`; 원격 main NOT_VERIFIED, OneDrive OUT_OF_SCOPE.

10/10 Baseline Endpoint PASS와 후보 Urban 기능 PASS/공식 성능 NOT_EVALUATED/종합D를 유지한다. 기본 Controller는 Baseline, Overshoot/신호 ROI OPEN, 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료다. 속도·추종·제동 개선 효과에 대한 새 실측 결론은 없다.

**다음 행동 하나:** 차량 주행 없이 새 소유 서버1회 + 동일 호스트 실행 환경에서 읽기 전용 localhost RPC 진단1회 + 정상 종료만 승인할지 검토한다. 자동 반복·설치·제어 수정은 포함하지 않는다. 진단 뒤 직선 주행 재개는 별도 확인한다. 현재 승인으로 자동 재개하지 않는다.

상세: [신규 보고서](docs/M3_PI_STRAIGHT_PILOT_2026-10-10.md). 증거: `results/m3/m3pi-20261010-straight-pilot-checks/final-assessment.json`, `preservation-after.json`; 형식은 새 직선 파일럿 판정이며 과거 Urban 재판정이 아니다.

---

# 2026-10-10 최신 — 직선 PI 비교시험 오프라인 구현·검증 완료 / actual NOT_RUN

Town02 road12/lane-1/section0/junction-1, 정규 s25→145의 241점·120.005856088m 경로를 로컬 carla.Map으로 검사했다. 해당 road 신호 항목0, dense 0.25m 연결·전체 차체 계획 검사 최소여유1.075906274m, 지도경사0, 기존 곡률 cap20km/h 유지. 40.1m 측정 종료 뒤79.905856088m가 남고 기존 endpoint cap 시작은109.467790245m다. 실제 actor·stop waypoint·차량 물리·센서 준비는 LIVE_PRECHECK_REQUIRED다.

기존 Controller/Behavior/Localization/ROI/HSV/GREEN2/freshness/Urban runner/성공설정 수정0. 시험 전용 source5·script2·config4·test/support5를 추가했다. 같은 runner/공용 Controller에서 controller_integral_policy의 baseline 또는 release_positive_on_target만 선택한다. GT는 평가·중단 감독에만 쓴다. source/route/criteria/실제 물리/초기 상태의 쌍 조건을 검사하며 Controller를 독립 초기화한다.

측정 원점은 첫 정상 양의 throttle 적용 cycle의 센서 진행량/시뮬레이션 timestamp다. 상대0~40.1m 공간창, 고정0~15초 보조창/10~15초 후기창을 분리했다. ZOH 시간 가중 오차·초과시간·도달·명령 전환, 새 Baseline 대비8개 추종 비교를 구현했다. 21km/h는 후보 성능 기준이며 Baseline 중단/clamp가 아니다. 미도달은 성능 FAIL, 교란/누락은 조건 미성립으로 구분한다. 종점 정상정지와 finally 안전제동·cleanup을 분리하고 partial/pending을 보존한다.

관련 회귀527개 고유ID PASS/FAIL0/ERROR0/SKIP0/exit0, 중복8 ID는 한 번만 실행. 마지막 시험 전용 기록 보강 후 신규35PASS/exit0. 최종 범위는 기존493+신규35=528개 고유ID이며 재검사를 중복 합산하지 않는다. Baseline 기존 첫171행 중167명령/stamp 회귀 일치, 실제 SensorEgoProvider→Controller와 GT 분리 검사. 합성2개462행씩의 저장→평가기 연결에서 미도달을 의도대로 FAIL 처리. 이 합성 결과는 실제 주행/성능 PASS가 아니다. 프로세스 전용 내부 TEMP 사용, Client 생성 시도0/실제연결0/actual0/추론0/설치0/튜닝0/stage·commit·push0/Notion0.

기존 A 분석B·초기13=GREEN1 3+UNKNOWN10·35355 이전119명령 동일, Baseline Endpoint actual PASS, 후보 Urban 기능PASS/공식 성능NOT_EVALUATED/종합D 유지. 후보 기본값 미채택, overshoot와 ROI 관측 OPEN ISSUE, curve lead RESEARCH/PAUSED, M3전체/M4/M5 미완료. 35km/h와 IN_ODD90%는 미달성 최종목표, 대표환경 A/B2개, 본 반복 횟수는 파일럿 이후 확정이다.

시작HEAD main/8f9914a86d1f831563b457260b7f434609dbcb03, modified11/untracked99/staged0/lock0. 재사용300파일 사본·SHA와 이전 복구manifest를 이용하고 대용량raw 전체를 재복사/재해시하지 않았다. 원격main NOT_VERIFIED, OneDrive OUT_OF_SCOPE. 이번 폴더의 단계별 완료·최종 보존receipt와 각 테스트 ID/소스 해시를 보존한다.

**다음 승인 한 가지:** 새 기준(15초 보조창·시간 가중 오차·0.01 유의 명령)을 검토한 뒤 **새 직선 Baseline1→후보1의 최대 한 쌍 actual 파일럿**. 각 독립 세션/초기화/출력경로/종료증거, Baseline 안전·자료 실패면 후보NOT_RUN, 자동 보충0/튜닝0/Urban 자동실행0. 지금은 미승인이므로 실제 실행하지 않는다.

[파일별 구현·계산식·지도·회귀·파일럿 계획](docs/M3_PI_STRAIGHT_OFFLINE_2026-10-10.md)

---

# 2026-10-10 최신 — 초기 A 신호 오프라인 분석 복구·완료 / 원인 분석 B

사용자가 전원 종료를 알린 뒤 기존 분석 파일 57개와 입력·소스·기존 근거 1,103개를 확인했다. 누락·예상 밖 변경·손상 발견 0, JSON 19개 파싱 및 그림 4개/자산 20개 읽기 검증 완료. 기존 명령 재구성·픽셀 계산·그래프를 다시 실행하지 않았다. 저장되지 않았던 최종 보고서와 다음 실험 설계안, 이번 상태 기록·종료 감사를 새로 완성했다. 21:10:56 KST 새 환경 확인에서 Python/CARLA 프로세스와 TCP/UDP 2000–2002 점유 0. 과거 서버 receipt를 전원 종료 증거로 사용하지 않았고 OneDrive 동기화는 NOT_VERIFIED다.

**원인 분석 B — 부분 확인.** 초기 안전정지 13개는 GREEN1 확인 대기 3개(35245/35262/35280), 유효 RGB UNKNOWN 10개(35257–61/35275–79)다. 모두 fresh/valid, A XODR467/actor33, 목표0·throttle0/brake1. RGB source는12개이며, source35277을 두 번 소비해 control35279의 age는0.10초다. 같은 frame BGRA가 있는 UNKNOWN 4개 source/5개 제어 표본에서는 ROI 내부 녹색 지지 부족을 재현했다. source35274는1/112<1%,35275–77은ROI 안0/밖7개 녹색 픽셀로 ROI 아래의 전구를 놓쳤다. 첫 UNKNOWN source35256–60의 픽셀이 없고 정확한 카메라 pitch/roll·독립 GT 신호 위상도 없어 배경 원인은 미확정이다. threshold/ROI/GREEN2 정책을 변경하지 않았다.

저장 입력의 신호→판단→제어 재구성은 Baseline1691행/Candidate1956행의16개필드와 일치했다(STARTUP 제외 Controller3639호출). 후보 입력→Baseline 명령의 첫 차이는35355, 그 이전119호출은 동일하며 초기13표본은 모두 그 이전이다. 따라서 초기 안전정지를 후보 적분 해제의 직접 결과로 볼 근거가 없다. 이는 저장 궤적을 고정한 명령 비교이며 새로운 실제 궤적 예측이 아니다.

첫 정상 throttle 뒤0.45초에 연속 비교 구간이 끊겼다. 안전정지 명령 ZOH합0.65초와 실제 도달시간 차이1.45초를 동일시하지 않는다. **기존 actual 기능 PASS / 공식 성능 NOT_EVALUATED / 종합 D 유지.** GT최고21.668653km/h>21, 도달5.95초, MAE1.914301/RMSE2.119610km/h를 보존한다. 분석 B와 actual D를 구별한다. Baseline 기본값·후보 미채택·overshoot OPEN·곡선 lead RESEARCH/PAUSED·M3전체/M4/M5 미완료, 기존 PASS/FAIL 원본을 유지한다.

다음 실험의 **미승인 설계 제안**은 신호 없는 직선의 Baseline/Candidate 속도시험과 기존 Urban Endpoint 기능 회귀를 분리하는 것이다. 새 대표 평가환경을 추가하지 않는다. 정확한 직선 위치는 미검증이며, 새 시나리오·설정 구현과 actual 실행은 하지 않았다. 다음 승인 요청 하나는 이 전용 시험의 오프라인 시나리오·설정·검증 구현이며 Controller/Behavior/HSV 정책 수정·튜닝·CARLA 접속/주행은 제외한다.

이번 전체 분석 및 복구의 신규 CARLA/Client/tick/actual·추론·설치·기능 코드/설정 변경·튜닝·commit/push·Notion은0이다. 복구 검사는 새 결과 경로에 기록했다. 과거 분석도구 진단 실패 로그3개와 차트 생성 실패 로그1개도 그대로 보존했고, 이를 전원 종료 손상이나 actual 실패로 재분류하지 않았다.

[13표본 전체·복구 근거·그림·비교실험 설계·보존 감사](docs/M3_URBAN_PI_INITIAL_A_SIGNAL_SAFETY_STOP_ANALYSIS_2026-10-10.md)

---

# 2026-10-10 최신 — PI 후보 1 actual 1회 완료 / 기능 PASS·비교실험 D

**종합 D — BLOCKED / NOT_EXERCISED(효과검증 불완전)**. 실행 전 차단이 아니라 승인된 `m3urban-20261010-endpoint-pi-release-01`을 실제1회 완료했다. **주행 기능은 PASS**: A RED32.200000480s→GREEN2→좌회전90.020774841°→B RED28.600000426s→GREEN2/B통과→Endpoint정지. 차체최소여유0.443397767m,종점센서/GT각평면거리약0.247589114m·잔여약0.247589107m,속도0/0m/s·21표본1.000000014901s. 명령1956/1956/1956,collision/관측적색위반/controlINVALID/ABORT0,cleanup/복원/runner·server exit0/포트해제 확인.

속도 비교 사전조건인 ‘첫 정상throttle부터 연속 초기CRUISE’가 신호 안전정지로 끊겼다. 첫throttle35236/t78.058678258,최초GREEN1정지35245(+0.45s),추가UNKNOWN/GREEN1정지35257–62·35275–80로 초기13표본이다. 기준/시작점을 사후 변경하지 않아 제어성능 공식항목은 NOT_EVALUATED/NOT_COMPARABLE. 초기중단은 첫적분해제35355(+5.95s)보다 앞이므로 후보PI분기의결과라고단정할수없다.

전체 실제 GT/센서 최고21.668653260/21.666138482km/h로21상한도초과. 참고공간구간(고정연속구간대체아님)에서는 Baseline→Candidate GT>20 ZOH1.85→0.40s,도달4.50→5.95s,MAE1.396892→1.914301/RMSE1.514676→2.119610km/h. 전체주행초과ZOH는1.85→0.80s. 정상CRUISE명령전환0→2/불필요brake0,안전정지포함초기전환8·1초최대4. 후보개선성공/순수인과효과/후보채택으로해석하지않는다.

후보 옵션이 실제Controller로 전달되는27개오프라인검사와 설치지도1개PASS,기존465PASS당시파일일치 확인(465전체를이번에재실행한것아님). 실제후보1952명령과Baseline1687명령을각원본센서입력으로재구성해수치·stamp차이0. PI내부값은직접로그아닌재구성이다. actual전후source/config/test/script287파일변경0,평가기준SHA동일,코드·gain·HSV·경로·속도cap·로깅변경0.

전체SAFETY_STOP30=A UNKNOWN15/A GREEN대기6/B UNKNOWN8/B GREEN대기1. raw신호invalid134는사전관측등의무효자료이며controlINVALID0과구분한다. 중대센서고장주입NOT_EXERCISED. 실제증거50파일/124,432,444bytes,기존sparseRGB만보존;전체영상/FPS미측정을녹화나측정완료로표현하지않는다.

서버1개PID18584/UTC2026-10-10T06:03:54.3570154Z,runner1회PID3076/06:06:07.695517→06:08:20.309476UTC,WM_CLOSE1회/강제종료0. 자연신호/기존renderer/NO_CATCH_UP·dt0.05유지. 관련포트와서버프로세스해제. 재시도·Baseline재실행·튜닝·설치·commit/push·Notion0. 과거PID/승인은재사용하지않았다.

HEAD8f9914a86d1f831563b457260b7f434609dbcb03,시작modified11/untracked97/staged0/lock0,remote main NOT_VERIFIED. 시작937파일및이번raw해시보존검사를수행한다. 과거Baseline Endpoint actual PASS,10/2제한PASS,10/3DEMO,원본FAIL,curve lead RESEARCH/PAUSED유지. 기본Controller는Baseline,overshoot OPEN,M3전체/M4/M5미완료다.

**다음 행동 하나:** 이번저장로그로초기A신호UNKNOWN/GREEN2 안전정지13표본의원인을오프라인분석할지사용자검토. 그원인을분리하기전추가actual이나gain/신호threshold수정을자동진행하지않는다.

[고정기준·실제시간순서·정량비교·그래프·보존·다음행동](docs/M3_URBAN_PI_INTEGRAL_RELEASE_ACTUAL_2026-10-10.md)

---

# 2026-10-10 최신 — 후보 1 PI 적분 해제 오프라인 검증 완료 / actual 승인 대기

**A — OFFLINE CANDIDATE VERIFIED.** Controller 기본은 기존 Baseline이며 명시적 `release_positive_on_target`에서만 error≤0/양의 저장적분을 현재 PI 계산 전에0으로 해제한다. Kp/Ki·±2·포화저장·조향·센서·신호·속도프로파일·경로·Endpoint·cleanup은 유지했다. 새 Endpoint 설정은 정책 한 키만 다르고 기존 성공 설정/기존 테스트 원문은 변경하지 않았다. runner는 선택 정책을 config 보조 기록/result/control row에 남긴다.

기본 Controller가 과거 세 실행의3341명령과 stamp를 **차이0으로 정확히 재현**한 뒤 후보 명령을 비교했다. 각 실행의 센서 목표초과36표본에서 throttle36→0, 원본 peak4673/29855/59014의 throttle0.033736361/brake0 → 후보0/0.326263639. 최초 목표 도달 전 명령 동일. 각87명령 변화(초기80/첫 신호 감속7); 목표미달50표본의 throttle 최대0.36 감소, 목표미달 후보brake0. 10/10 곡률176/Endpoint128/SAFETY_STOP24표본의 명령 차이0, 정지요구 해제15회 명령 동일. 과거 속도 궤적은 고정입력이므로 새 최고속도·overshoot 개선·후보 Endpoint actual은 **NOT_VERIFIED**다.

최종 관련28모듈 **465PASS/0FAIL/0ERROR/0SKIP, exit0**(신규27/기존438). 최초검사는462메서드/461PASS/1SKIP와 로컬Map setUpClass ERROR1,exit1이었다. 분석용 carla import 전면차단이 원인으로, 기존 테스트를 제외하지 않고 로컬Map만 허용·Client생성차단한 새 검사에서 모두 통과했다. Client생성시도0/실제연결0. 프로젝트내 프로세스 전용TEMP 사용, 시스템/전역환경 변경0. 첫FAIL기록 보존.

초기 가속↔제동 직접전환0→5(1초최대2), 합성 target±0.01m/s 교대20입력에서19전환(작은출력≤0.00559). 보상제거 후 가속저하·경계진동·음의적분 잔류는 actual에서 확인할 위험이며 추가 gain/필터/히스테리시스 변경은 하지 않았다.

10/10 Endpoint **수정 전 Baseline actual PASS**,10/2제한PASS,10/3DEMO,과거FAIL을 보존한다. 실제22.040094km/h overshoot OPEN,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료 유지. 이번 CARLA서버/Client연결/tick/주행·추론·설치·튜닝·commit/push·Notion0. 기존 로컬지도 API 검사와 actual을 구분한다.

시작HEAD8f9914a86d1f831563b457260b7f434609dbcb03,modified10/untracked94/staged0/lock0,실제GitHub main NOT_VERIFIED. 시작890파일SHA256·Controller/기존수정runner/문서원문 사본을 새 `results/analysis/2026-10-10-pi-integral-release-offline/`에 보존했다. 기능2파일과문서6파일의의도한누적외기존자료보존은 preservation-after.json에 기록한다. 이전 실제/분석 산출물은 덮어쓰지 않는다.

**다음 행동 하나:** 동일Town02/20km/h/ego-only/자연신호/기존Endpoint에 후보1만 켠 actual1회 승인 여부 검토. 과거10/10을보존Baseline으로비교하며 별도Baseline재실행/자동재시도는 제안하지 않는다. GT/센서peak≤21.0,GT>20 ZOH≤1s,도달≤5s,기존tracking악화없음,불필요제동0/진동기준,신호·차체·Endpoint·cleanup기준을 실행 전에 고정하는 상세계획을 작성했다. 이것은 최종성능요구 변경이나 actual 승인 획득이 아니다.

[구현·검사·명령 비교·위험·단일 actual 제안](docs/M3_URBAN_PI_INTEGRAL_RELEASE_OFFLINE_2026-10-10.md)

---

# 2026-10-10 최신 인계 — Overshoot 원인 분석 완료 / 다음 승인 대기

저장된10/2 공식·10/3 DEMO·10/10 Endpoint 원본에서 최고속도를 각각 다시 계산했다. 세 실행 모두 sensor22.019349353/GT22.040094010km/h이며 peak frame4673/29855/59014, simulation time17.898104563/16.847237658/53.603907123s다. 첫throttle 이후8.150000121s, 경로s38.003513427m가 같고 초기482행의 위치·속도·명령 패턴도 일치한다. 서로 다른 원본 해시와 이후 신호 대응 차이를 확인했으므로 보고서 숫자 재사용이 아니다. 동일 N0/초기조건에 따른 초기 동작 일치이며 전체 주행의 통계적 재현성 주장은 하지 않는다.

peak 최종target은20km/h였다. 당시 재구성 P−0.308511707보다 I기여+0.342248067이 커서 throttle+0.033736361/brake0이었다. 양의 적분 잔량으로 목표초과 중에도 가속명령이 남는 현상은 CONFIRMED. 적분범위±2/포화 시 저장 억제가 있으므로 무한windup이나 anti-windup 부재는 원인으로 확정하지 않는다. 차량 동역학과 GNSS50ms 구간 차분속도의 영향은 SUPPORTED_HYPOTHESIS이며 기여량·특정 수정 효과는 미검증이다. 센서 frame/time 정합과 원측정 재생을 확인했고 GT를 제어 입력으로 대체하지 않았다.

초기CRUISE의 GT>20은3구간/37표본, 최대초과2.040094010km/h(10.200470%), 평균초과1.157058847km/h. 관측span 합1.700000025s / 다음tick까지 표본을 유지하는 ZOH 근사1.850000028s를 구별한다. 재구성 명령3341개 불일치0, 원측정 재생 READY속도3440개 차이0, frame/time 검사 통과. PI 내부값은 직접로그가 아닌 재구성이다. 그래프5개/CSV/입력67파일SHA256/검사 로그를 새 `results/analysis/2026-10-10-urban-speed-overshoot/`에 보존했다.

이번은 **분석 완료 / 개선 미구현 / overshoot OPEN**. Endpoint ego-only 단일actual PASS,10/2 제한PASS,10/3DEMO,원본FAIL을 그대로 유지한다. B UNKNOWN19/SAFETY_STOP24는 별도 관측 문제이며 신호 정책을 수정하지 않았다. M0/M1/M2 정의범위 완료, M3전체/M4/M5 미완료, curve lead RESEARCH/PAUSED,35km/h 미달성 목표를 유지한다. CARLA server/client/tick·actual·추론·설치·production/gain/설정 변경·commit/push·Notion 모두0.

기준HEAD8f9914a86d1f831563b457260b7f434609dbcb03, 시작 modified10/untracked93/staged0/lock0, 실제GitHub main NOT_VERIFIED. 이번 시작585파일 해시(기존3실행과FAIL raw 포함)를 기록했다. 원본`results/m3/`는읽기전용,분석은별도폴더다. PI초기0/previous_target=None/기존dt/STARTUP우회·정지·target감소리셋을 재생했고 신호·GT를 대체입력으로 넣지 않았다. 최초 INITIALIZING None처리 분석오류와 그래프조향축 초안은 보존하고 분석/표시만 바로잡았다.

다음은 후보1의양의적분잔량해제(e≤0) **오프라인 구현 승인 여부** 하나다. 구현·actual을 이미 승인받았다고 해석하지 않는다. 원인 등급, 부작용, 수치기준 제안과 정확한 승인요청은 [상세 보고서](docs/M3_URBAN_SPEED_OVERSHOOT_ANALYSIS_2026-10-10.md)에 있다. source/config/test/scripts 변경0을 최종 preservation-after.json에서 확인한다. 과거 NOT_RUN/미승인 문구는 당시 기록이다.

---

# 2026-10-10 최신 인계 — Endpoint 단일 actual PASS / 다음 지시 대기

승인된 `m3urban-20261010-endpoint-01` 실제 주행 **1회 PASS(Town02 ego-only 단일 범위)**. A RED20.900000311s → GREEN2/재출발 → 약90.040352° 좌회전 → B RED26.500000395s → GREEN2/통과 → 종점 정지 완료. B 정지로 조기 종료하지 않았다. 종점 sensor/GT 평면거리 각각0.249176072m, 잔여거리0.249176010m, 최종속도0/0m/s, 연속정지1.000000014901s(21표본). collision/control INVALID/ABORT/관측된 적색위반0, 명령1691/1691/1691, 차체 최소여유+0.443895296m. 정리/복원 정상, runner/server exit0, 관련 포트 해제 확인. 원본 PASS_PENDING_SERVER_EXIT는 수정하지 않고 별도 assessment로 PASS를 판정했다.

요청20km/h 대비 sensor max22.019349353/GT max22.040094010km/h **overshoot OPEN** 유지. SAFETY_STOP24=A UNKNOWN2+B UNKNOWN19+GREEN1대기3이며 원관측 invalid도 별도 존재한다. 안전정지 시 throttle0/brake>0, 중대 센서고장 주입시험은 NOT_EXERCISED. 이 결과는 속도목표·반복성·M3전체 완료가 아니다. curve lead RESEARCH/PAUSED 및 M4/M5 미완료 유지.

기존 설치 지도 검사를 이번에1PASS/0SKIP(exit0)로 실행했다. 경로213점/109.140007249m, 정상 종점정지와 차체 조건 양립 확인. 마지막72개71PASS/1SKIP 이후 source/config/test/scripts285파일 변경0이며 전체72개를 이번에 재실행한 것은 아니다. 시작400파일 원본 보존,6문서에만 누적기록. 기존 FAIL/10월2일PASS/10월3일DEMO는 그대로다. 기능코드/config/test/정책/renderer 변경0, 추가actual0/모델추론0/설치0/튜닝0/commit0/push0/Notion0.

이번 직접 승인에 따른 서버1개(PID12052,UTC2026-10-10T04:42:26.8473072Z)/runner1회(PID24276)만 실행했다. 초기 지도Town10HD_Opt는 actor0 확인 후 기존 prepare_town02 절차로 같은 서버에서Town02를 준비했다. runner 전 화면 표시와 새 PID 신원을 확인했고 자연 신호주기/단일tick을 유지했다. 실행13:47:03.562414–13:48:59.343934 KST. server WM_CLOSE1회/강제종료0, supervisor exit0와포트해제. 이 세션의 PID/actor/frame을 다음 세션에 재사용하지 않는다.

원본 `results/m3/m3urban-20261010-endpoint-01/`, 전후manifest/assessment/receipt는 동명의`-checks/` 및 `-server/`. 기존 sparse RGB만 저장됐고 종점 전체RGB/영상은 새로 저장되지 않았다. 화면 표시를 영상 녹화로 표현하지 않는다. 285코드/config/test/scripts 변경0; 시작400파일의 기존부분 보존·6문서누적 확인을 preservation-after.json에 기록한다. HEAD8f9914a86d1f831563b457260b7f434609dbcb03,remote main NOT_VERIFIED. 추가실행/수정/튜닝을 시작하지 않고 다음 지시를 기다린다.

다음 제안 하나는 **20km/h overshoot 저장 로그 기반 원인 분석**의 사용자 검토다. [상세 실제 결과](docs/M3_URBAN_ENDPOINT_ACTUAL_2026-10-10.md). 아래는 과거 인계이며 당시 NOT_RUN/미승인/다음 행동을 현재 상태나 권한으로 재사용하지 않는다.

---

# 2026-10-10 최신 인계 — Endpoint 오프라인 구현 완료 / actual 승인 전

- 현재 실제 저장소는 `C:/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex`. 시작 main/HEAD/local main/origin 추적참조는 `8f9914a86d1f831563b457260b7f434609dbcb03`, modified9/untracked88/staged0/lock0. 실제 GitHub main은 NOT_VERIFIED 유지하며 이번에 재조회하지 않았다. 작업 전392개 관련 파일 해시와 runner 원본 사본을 저장했다.
- 사용자가 동일29개 재검사와 Endpoint 오프라인 구현을 이번 대화에서 승인했다. 프로젝트 내부 격리 temp를 검사 프로세스에서만 지정해 **28PASS/0FAIL/0ERROR/1SKIP(exit0)**. 이전ERROR12 전부 이번에는 통과했고 기존 결과를 덮어쓰지 않았다. 과거 sandbox temp 경로는 현재 조회되지 않아 정확한 ACL 원인은 미확정이다. 시스템 권한·전역 환경변수·OneDrive 설정 변경0.
- 기능 변경은 `run_m3_urban_ego.py:execute`, 신규 `m3_urban_completion.py`, 신규 `m3_urban_ego_endpoint.json`, 신규 `test_m3_urban_endpoint.py`다. 기존 config·모든 기존 테스트·GNSS/IMU/WorldState/ROI/HSV/activation/freshness/GREEN2/Controller/속도제약/adapter cleanup은 보존했다.
- 기존 설정의 B-stop은 원래 판정과 endpoint fallback까지 유지한다. 새 Endpoint는 명시적 모드이며 B RED 정지는 관측 기록일 뿐 성공이 아니다. A/B 통과, 정상ENDPOINT 제동, 센서와평가GT 각각의 평면거리/경로잔여거리≤0.5m, 속도≤0.2m/s ≥1s 연속, 정상 명령 적용과 차체검사를 요구한다. GT는 평가 전용이며 target/command로 되돌리지 않는다.
- Endpoint timeout 원인은 B획득 전/통과 대기/종점위치 미충족/정상정지 미확립/hold 미충족으로 구분한다. 예외·ABORT는 primary traceback과 secondary cleanup 오류를 남긴다. 정지 달성 후에도 collision/worker/cleanup/restoration 실패는 FAIL이다. 최종 actual PASS에는 별도 server exit0/포트 해제가 필요하다.
- 최종 **72개=71PASS/0FAIL/0ERROR/1SKIP(exit0)**: 기존Urban29+신규Endpoint22+M1 9+M2정지시간12. 첫 구현 검사에서 새 테스트의 tuple/JSON 비교 오류로11메서드 실패(하위21event)가 있었고 새 비교만 수정했다. 실패 로그와 당시 코드 사본 보존. 선택적 설치 지도 SKIP은 실제 도로/차체/종점 검증 미완료라는 한계다.
- **OFFLINE VERIFIED / ACTUAL NOT_RUN**. 공식10/2 ego-only-02 LIMITED ACTUAL PASS(B정지까지),원본01FAIL,10/3DEMO를 유지한다. 기존 endpoint actual NOT_EXERCISED,overshootGT22.040094km/h OPEN,B UNKNOWN8/SAFETY_STOP,curve lead RESEARCH/PAUSED,M3전체/M4/M5미완료다. 현재 목표2환경/정상IN_ODD90%/파일럿 후 반복수 확정도 변경하지 않았다.
- actual/server/Client/world/tick/모델추론/설치/튜닝/commit/push/Notion0. 원래 미커밋 작업과 과거 증거를 삭제하지 않았다. 감사 폴더는 `results/resume/2026-10-10-endpoint-offline/`, 이전 baseline-check는 그대로다. 작업 후 해시/변경 경계는 `preservation-after.json`에 기록한다.
- 다음 한 가지는 **Endpoint actual 단일 실행계획 검토**다. 기존Town02/20km/h/ego-only/자연신호로 A→좌회전→B RED대기/GREEN2→종점·정리까지1회 제안. 지도/corridor/새manifest/전용session/단일tick/벽시계중단·서버종료/새출력경로를 실행 전 확인해야 한다. 이번 오프라인 승인으로 actual을 실행하지 않는다.

[변경 파일·검사 원문·정확한 판정·실제1회 계획](docs/M3_URBAN_ENDPOINT_OFFLINE_2026-10-10.md). 아래는 과거 인계이며 승인 대기/ERROR 잔존 등의 표현은 당시 상태다.

---

# 2026-10-10 최신 인계 — 재개 점검과 로드맵 제안 / 구현 승인 대기

- 실제 작업 경로: `C:/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex`. ZIP project/나 bundle로 덮어쓰지 않았다. main/HEAD/local main/로컬 origin/main은 `8f9914a86d1f831563b457260b7f434609dbcb03`. source checkpoint4613276a…와 validation 문서6468719b…를 구분한다. staged0,진행 중 Git작업/lock0. 현재 remote main은 `ls-remote` 이름조회 오류(exit1)로 NOT_VERIFIED다.
- 시작 modified8/untracked87,95개 전부ZIP project/와 원바이트 동일. 시작 집합에 인계 후 새 변경/출처 불명 변경 없음. 과거·관련·진단 자료를 일괄 stage하지 않았다. source checkpoint→HEAD는 문서11개 변경. 선택한60개 실행·설정·테스트·launcher는 actual manifest와 같고 현재 기능파일도 보존한다. 이후 이번 점검 문서와 감사결과만 추가/누적한다.
- 기존 성공: M0/M1/M2 정의 범위 완료,직선lead 제한 통합,signal/Combined 제한actual,공식 `m3urban-20261002-ego-only-02` LIMITED ACTUAL PASS. Urban은 lead OFF로 A RED12.10s→GREEN2→yaw90.371193°→B RED1.000000015s,collision/controlINVALID/ABORT0,명령825/825/825,server exit0/포트해제다. 원본01 FAIL과02 result의PASS_PENDING_SERVER_EXIT를 그대로 두고 별도assessment/serverreceipt를 함께 읽는다. 10/3은DEMO/VIDEO_CAPTURE_REPRODUCTION이며 OBS저장/화질 미확인이다.
- 현재 한계: endpoint NOT_EXERCISED,요청20 대비GT max22.040094km/h overshoot OPEN,B UNKNOWN8cycle/SAFETY_STOP,curve lead RESEARCH/PAUSED,M3전체/M4/M5 미완료,30/35km/h·다중seed/날씨/교통 미검증. PI이지PID가 아니며GT는 평가·로그·별도안전감독용이다.
- 실행코드 확인: 센서Ego/RGB→UrbanSignalSample/cache→WorldState→constrained_target/decide→Controller→상속된CarlaAdapter.apply_control. B 관측/activation 분리와source/frame/time/identity/freshness 검사 유지. endpoint 감속코드는 있지만runner가B RED정지에서먼저끝난다. Combined의직선거리/속도·scenario 전제로곡선lead를완료처리할수없다.
- 재개검사 실제 결과: WindowsPython3.12.14의 허용된 작은 집합1회,import53/JSON4/route213점109.140007249m/실제apply_control계약확인. 테스트29=**16PASS/0 assertionFAIL/12ERROR/1SKIP,exit1**. ERROR12는sandbox AC/Temp하위WinError5;runner/JSON/adapter/Bcache 일부가미완료다. optional설치지도검사는명시활성화안해SKIP. 전체PASS아님. 프로젝트내새폴더2개쓰기/읽기진단은성공했지만원인확정/재검사해결보장아님. 테스트재실행/ACL변경없음.
- 재개 차단 여부: 자료상 기준보존 확인,임시폴더환경오류로오프라인실행검증 일부미완료. actual준비완료로판정하지않는다. WSL/perception재구성·CARLA서버/Client/world/tick·모델생성/추론/튜닝/설치/commit/push/Notion0. 기능코드/config/기존테스트변경0. OneDrive설정/계정도범위밖이다.
- 최신 사용자 목표: **같은코어의2환경(A도시/B다차선),정상IN_ODD≥90%,반복수는파일럿후본평가전확정**. collision0/적색위반0/중대고장후불안전지속0별도,clear35km/h미달성목표. 제한된단일보행자까지Core유지,LiDAR제외,센서수/배치·Town15미확정. 과거3환경/99%/100회문구는과거안이다. 이는 발표 후 새 범위가 확정됐다는 의미가 아니라, 사용자가 이번 대화에서 현재 목표를 재확인한 것이다.
- 10/8 피드백은사용자전달:긍정적평가와구현량/실제수행/팀원능력/약속이행확인. 화자특정금지. 다른팀질의응답평가방향은추론이며공식신규필수아님. 사용자내부완성목표12/10에맞춰초기외부호환성점검,기능별관측/판단검증,최종평가일정을제안했으며구현승인은아니다.
- **다음 권장 한 가지:** ERROR12를프로젝트내임시경로로한정재확인후endpoint종료경로분리의오프라인구현. 기존B-stop/config/신호안전정책유지,신규endpoint모드에서B정지만으로성공금지,종점거리/신호통과/센서·GT연속정지/실패·cleanup검증. actual은오프라인결과와계획검토후별도승인. 아직기능수정착수하지않았다.

상세 파일·함수·입출력·완료기준·3역할 교차검토·12/10 일정: [재개 보고서](docs/DEVELOPMENT_RESUME_2026-10-10.md). 감사 원본은 `results/resume/2026-10-10-baseline-check/`에 있다. 다음 사용자 행동은 endpoint 오프라인 범위 승인 여부 결정 하나다. 과거 실행/설치/push 승인과 아래 next action은 재사용하지 않는다.

---

# 2026-10-06 — 전체 개발 이력 Work 인계 패키지

새 Work가 처음부터 현재까지 이어 읽도록 `results/work_handoff/20261006_project_history/`와 `results/work_handoff/20261006_CARLA_PROJECT_FULL_HANDOFF.zip`을 구성했다. 루트 `00_READ_ME_FIRST.md` → guide01–06 → 필요한 원문 순서다. 확보된9/10~10/6 사용자/공개 답변·진행1563메시지와 첨부55개, 전체 main80commit bundle, 현재 코드/config/tests/docs·미커밋 차이, 실행 텍스트 근거·발표v1/v2를 포함한다.9/10이전 대화 원문은 복원했다고 주장하지 않고 초기 문서·Git으로 보완한다. 전체 raw픽셀/영상·환경·weights는 제외 목록과 로컬 위치를 남겼다.

공식 Urban ego-only-02 LIMITED ACTUAL PASS와10/3 VIDEO_CAPTURE_REPRODUCTION을 구분하고 과거FAIL·curve lead RESEARCH/PAUSED·overshoot OPEN ISSUE를 유지한다. 최신 발표는10/5 v2/19장/10월8일이며35km/h·3환경·100회+·99%는 향후목표다. OBS파일/화질 NOT_VERIFIED, PPT Gate Pending 유지. 새 기능개발·actual·모델추론·튜닝·설치·commit/push·Notion0, staged0. 이번 검사는 인계파일 복사/링크/해시/ZIP 및 Git bundle의 보존 검사다.

포함파일·출처·제외목록·검증결과는 패키지 inventory에 있다. 초기 작업사본의 해당4문서도 history/document_snapshots_before_handoff에 보존한다. 과거 명령은 새 실행승인이 아니며 OneDrive는 OUT_OF_SCOPE다.

다음 Work에는 ZIP과 `01_START_NEW_WORK.txt`를 전달한다. 새actual이나PPT제작은 자동 시작하지 않고 사용자가 지정하는 다음 작업을 기다린다. 아래는 이전 원문이다.

---

# 2026-10-03 OBS 촬영 재현 완료 — DEMO / VIDEO_CAPTURE_REPRODUCTION

- Run: `m3urban-20261003-ego-only-video-01`. 사용자 `OBS 준비 완료` 확인 후 기존 runner **1회** 실행, 자동 재실행0. 목적은 기존 성공 장면의 촬영 재현이며 새 validation 범위가 아니다.
- **DEMO FUNCTIONAL PASS / 목표 sequence REPRODUCED**: 직선 → A RED 정상정지 **12.400000185s**(frame29925–30173) → distinct GREEN2 후 재출발(frame30182) → A 통과 → junction188/road224 좌회전 완주·road8 진출 → B 사전관측/활성화 → B RED 정상정지 **1.000000015s**(30504–30524). 최종 yaw 변화 **90.443542°**, B 정지선 여유 **1.997663m**, 최종 sensor/GT속도0. Endpoint NOT_EXERCISED.
- B boundary: 제어 관련성 활성화 전 사전관측180cycle에서 signal cap 없음·GREEN count0·제어 영향0 확인. activation frame30382/time43.197238050s가 **source30381/time43.147238050s**, age **0.050000000745s**, static461/session actor44의 fresh YELLOW를 소비. produced/insertion/consume monotonic 모두8876.359s(기록 분해능 안에서 같음); source identity/freshness 검사를 거친 실제 경계. 전후9cycle은 `-checks/b-activation-cycles.json`에 보존.
- 제어 frame29688–30524, command 시도/정상반환/완료 **837/837/837**. STARTUP4, CRUISE299, STOP_SIGNAL394, TURN130, SAFETY_STOP10. B UNKNOWN7cycle을 INVALID/ABORT와 구분한다. Collision0 / control INVALID0 / ABORT0. 최소 차체 corridor margin **+0.441739m**.
- 요청20km/h; sensor 최대 **22.019349km/h**, GT 최대 **22.040094km/h**. 기존 overshoot OPEN ISSUE 그대로, 튜닝0. 정상구간 sim/wall **0.799753934**, 화면 FPS NOT_MEASURED. 자연 신호 mutation0, detector/model inference0, lead_enabled=False, 기존 수집/제어/curvature/HSV/freshness 유지.
- runtime source baseline `4613276a88ec9794520aaa08860a603aaa9d2f43`, 현재 문서 HEAD `8f9914a86d1f831563b457260b7f434609dbcb03`. 실행 전후 기존 성공 source/config/scripts/tests **282개 SHA256 일치 / 변경0**. 기능 코드/config/test 변경0; 추가 회귀0; commit/push/Notion0; staged0.
- runner exit0, sensor pipeline/drain/owned actor absence PASS, settings/weather/spectator/map 복원 PASS; independent post vehicle/walker/sensor 각각0. 전용 server **PID29612**, 생성UTC `2026-10-02T19:22:09.8652068Z`, canonical exe `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`. identity 재확인 후 **WM_CLOSE1회**, force0. 04:28:55 KST launcher receipt **server exit0**, ports2000–2002 released. close 핸들의 exit_code null은 그대로 보존하고 실제 exit0 근거는 `-server/server-observation.json`이다.
- CARLA UnrealWindow visible과 기존 live console panel 실행 확인. 사용자가 OBS 준비를 확인했지만 **OBS 녹화 파일/화질/실제 저장 성공은 NOT_VERIFIED**. REPRODUCED는 주행 로그가 입증하는 장면 순서이며 영상 파일 검증과 구분한다.
- 로컬 원본: `results/m3/m3urban-20261003-ego-only-video-01/`; 실행/판정: 동일명 `-checks/assessment.json`, `runtime.log`, `source-manifest.json`, `invocation.json`, `server-close.json`; 서버 receipt: 동일명 `-server/`. 첫 전체 RGB `first-image/00029658.bgra`, frame29658/time6.997237511s 보존. 원본 result의 `PASS_PENDING_SERVER_EXIT`는 변경하지 않고 서버 exit0 결합 판정은 별도 assessment에 저장.
- 후처리 평가 JSON 저장 후 터미널 출력만 cp949에서 em dash 인코딩 오류가 났다. 저장된 assessment를 UTF-8 출력으로 다시 읽어 검증했다. runner/서버 오류가 아니며 actual 재실행0.
- 기존 공식 `m3urban-20261002-ego-only-02` LIMITED ACTUAL PASS 및 과거 FAIL/raw **UNCHANGED**. 이번 시연으로 production/30km/h/curve lead/M3 전체 완료를 주장하지 않는다. 기존 제외 modified/untracked와 발표 초안은 보존했다.
- 다음 행동: 사용자가 OBS 녹화 파일에서 원하는 장면이 저장됐는지 확인. 두 번째 촬영/기능개발은 별도 승인 전 실행하지 않는다.

---

# 2026-10-03 정정된 synchronization audit — 최종 완료

**A — ALL INTENDED PROJECT STORES VERIFIED AND SYNCHRONIZED**

- 확인시각: 2026-10-03T00:22:46.337936+09:00. 남은 저장 불확실성: **NONE** (사용자가 지정한 저장소 역할·범위 기준).
- 최종 Git/GitHub SHA: `8f9914a86d1f831563b457260b7f434609dbcb03`. branch main, HEAD = local main = origin/main = 실제 GitHub main. fresh fetch/ls-remote exit0, staged0, lock0. 새 commit/push0: versioned 문서 11개의 현재 결론이 이미 일치해 불필요한 commit을 만들지 않았다.
- 저장소별 검증: Local Git PASS / GitHub PASS / project docs PASS / Notion PASS / CHATGPT_HANDOFF PASS / local raw evidence PASS.
- OneDrive: **OUT_OF_SCOPE — project directory happens to reside under a OneDrive-named filesystem path, but OneDrive cloud synchronization is not an intended project store and is not required for project preservation.**
- 이전 `SYNC VERIFICATION BLOCKED`와 B 판정은 OneDrive를 필수 저장소로 잘못 포함했던 당시 감사 기록이다. 프로젝트 저장 실패가 아니며 아래 원본 기록을 보존한다. 그 안의 OneDrive 실행·로그인 요청은 이번 사용자 정정으로 철회되었고 현재 지시가 아니다. 이번 OneDrive 실행/로그인/계정연결/cloud 조회/설정변경0. 과거 process0/account0은 blocker가 아니다.
- Notion 프로젝트 루트+하위16페이지를 재조회했다. 루트의 OneDrive 현재 문구를 OUT_OF_SCOPE로 정정하고,02/03/04의 `최신 후속(2026-09-13)`를 `보존된 과거 후속 기록 — 2026-09-13`으로 바꿨다.06 과거 인계 제안 및 루트9/15 진단 제목도 당시 기록으로 구분했다. 총5페이지 수정 후 실제 재조회, child16 유지, 과거 본문·native page links 보존.01 목표/04 다음 단계의 현재 의미는 최종 urban 상태와 일치한다.
- Git 원격 commit 객체의 README/PROJECT/안내00–03/STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG/최종actual보고서 11개를 확인했다. 상태4문서의 최신 구간은 로컬과 정확히 같고 기존 과거 연구 구간의 미commit 차이는 보존했다.
- `m3urban-20261002-ego-only-02` 로컬 result/checks/server 핵심 receipt 존재 확인만 했다. raw 수정·재분석·재해시·업로드0. raw는 의도적으로 Git 제외이며 전체 원본 원격 백업을 뜻하지 않는다.
- 기존 unrelated/modified/untracked82파일은 이번 handoff 갱신 직전 모두 동일함을 확인했다. 이후 이 handoff만 갱신; raw와 handoff 미commit. Audit: `results/m3/state-sync-audit-20261002/AUDIT.md`, `corrected-scope-20261003-local.json`, `corrected-scope-20261003-notion.json`.
- 확정 상태 불변: urban ego-only LIMITED ACTUAL PASS; original01 FAIL preserved; B boundary 실제 확인; endpoint NOT_EXERCISED; GT22.040094km/h overshoot OPEN ISSUE/not tuned; B UNKNOWN8cycle/SAFETY_STOP; curve lead RESEARCH/PAUSED; M3 전체 완료 아님. 기능개발 종료/전체 평가표·발표·보고서 준비 단계.
- 이번 actual0 / model inference0 / tuning0 / 기능 코드 변경0 / 테스트 재실행0. 추가 작업은 자동 시작하지 않고 사용자 결정을 기다린다.

---

# 2026-10-03 최신 저장 검증 — SYNC VERIFICATION BLOCKED

- 전체 저장 완료 A 판정 **아님**. 이전 B 감사는 아래 역사 기록으로 보존한다.
- OneDrive local: OS 조회 process0 / registered account-root0. 정상 sync engine 및 pending/error 확인 미충족. OneDrive 경로 존재만으로 cloud sync 완료를 주장하지 않는다.
- OneDrive cloud: onedrive.live.com 탐색 중 microsoft.com 이동을 자동 승인 검토가 별도 도메인 승인 미확인으로 차단. 인증·anchor 파일 비교 미완료. 우회0.
- Local HEAD/tracking origin/main8f9914a86d1f831563b457260b7f434609dbcb03, staged0. 이번 fresh remote/Notion hierarchy/전체 stale문구 재감사는 아직 미완료다. 직전 PASS를 이번 검증으로 재사용하지 않는다.
- 사용자에게 OneDrive 실행·해당 계정 로그인/동기화 연결 준비와 Microsoft 공식 로그인/안내 도메인 접근 승인을 요청하고 대기한다. 비밀번호/OTP 수집하지 않는다.
- Audit: results/m3/state-sync-audit-20261002/AUDIT.md에 중단 section 추가, blocked-20261003.json. 과거 기록 보존, 이 handoff 미commit.
- 기능개발 중지/다음은 전체 평가표·발표·보고서 준비라는 확정 의미 불변. 기존 urban LIMITED ACTUAL PASS/원본01 FAIL/한계 불변. 이번 actual0/inference0/tuning0/code0/commit·push0.

---

# 최신 상태 저장소 동기화 감사 — 2026-10-02

**B — SYNCHRONIZED EXCEPT EXPLICITLY UNSUPPORTED/UNVERIFIED STORE**. 미확인은 OneDrive cloud sync completion이며, 경로만으로 cloud backup 완료를 주장하지 않는다.

- 최신 문서 checkpoint `8f9914a86d1f831563b457260b7f434609dbcb03` 정상push. local main=origin/main=실제 GitHub main, staged0. Validation checkpoint6468719/source4613276 불변. actual·추론·튜닝0.
- 기존 최종actual 보고서·STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG는 이미 최신으로 수정하지 않았다. README/PROJECT/팀원 안내00–03은 M3미착수 상태가 남아 최신요약6문서만 추가commit했다. 이전 본문과 미commit unrelated82파일은 보존했고 이 handoff만 추가 갱신한다.
- Notion 기존 프로그래밍프로젝트(parent3ce5985bbc7d81969642dac929cfc928) 및 목표01/다음단계04 총3페이지 stale→현재상태 갱신·재조회 완료. 신규페이지/DB생성·이동·개인페이지수정0. 과거FAIL/일일기록보존.
- Local raw3디렉터리존재, 원본result PASS_PENDING_SERVER_EXIT 불변, assessment+server exit0/ports=[] receipt 확인. raw/handoff는 Git제외. 전체raw재해시없음.
- 최종 inventory/일치여부/변경/잔여차이 표: `results/m3/state-sync-audit-20261002/AUDIT.md`. Working분류: 같은경로 working-classification.json.
- 현재 의미: urban ego-only LIMITED ACTUAL PASS; original01 FAIL preserved; Bboundary실제확인; endpoint NOT_EXERCISED; GT22.040094km/h overshoot OPEN ISSUE; BUNKNOWN8cycle/SAFETY_STOP; curvelead RESEARCH/PAUSED; M3전체완료아님. 기능개발종료/전체평가표·발표·보고서준비단계. 추가개발·actual승인아님.

---

# 최신 checkpoint — 2026-10-02 / Urban ego-only validation 종료

- Checkpoint: `6468719b17422f3c27cc511a8636a1cff6305159` — `Record corrected urban ego-only limited actual pass`.
- 정상 push 완료: local main = origin/main = 실제 원격 main. staged0 확인.
- 포함: 최종 actual 보고서와 STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG의 이번 관련 구간, 총5파일/132줄 추가. 소스·설정·테스트 변경0이며 actual 당시282파일 SHA256과 현재 파일도 일치한다.
- `m3urban-20261002-ego-only-02` = **URBAN EGO-ONLY LIMITED ACTUAL PASS**. A RED 정지/GREEN2 재출발→90° 좌회전·road8 진출→B pre-observation cache/fresh consume→B RED 정상정지 확인. B boundary 수정은 이번 제한된 actual에서 동작 확인. 원본 ego-only-01 FAIL 보존.
- endpoint NOT_EXERCISED, overshoot22.040094km/h OPEN ISSUE/not tuned, B UNKNOWN8cycle/SAFETY_STOP, FPS NOT_MEASURED 유지. lead_enabled=False, curve lead RESEARCH/PAUSED, M3 전체·production·30km/h·다중seed/weather/traffic 완료 아님.
- 상세 보고서: `docs/M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md`.
- 로컬 원본: `results/m3/m3urban-20261002-ego-only-02/`, `-checks/`, `-server/`. 원본 result PASS_PENDING_SERVER_EXIT는 그대로이고 assessment와 server exit0/port receipt를 결합한 최종 PASS다. raw 전체 원격 백업을 뜻하지 않는다.
- checkpoint 확인 receipt: `results/m3/urban-final-checkpoint-20261002/`. 기존 제외 파일78개는 변경 없이 확인했고, 이 handoff만 checkpoint 정보로 갱신한다. Raw/unrelated/weights/env/이 handoff는 commit 제외.
- 이번 작업 추가 actual0 / 모델 추론0 / 튜닝0. 기존 종료 receipt만 확인했으며 새 CARLA 접속·실행 없음.
- **Urban ego-only 기능개발 종료. 차단 사항 없음.** 사용자 결정 전 추가 actual/overshoot·UNKNOWN 튜닝/endpoint 시험/curve lead 연구/30km/h 시험을 시작하지 않는다. 다음은 별도 결정에 따른 프로젝트 전체 최종 정리·평가표·발표/보고서 준비다.

아래는 기존 당시 기록이며 과거 승인·next action을 새 실행 승인으로 재사용하지 않는다.

---

# 최신 actual — corrected ego-only urban LIMITED ACTUAL PASS

## 결과와 범위

**m3urban-20261002-ego-only-02 — URBAN EGO-ONLY LIMITED ACTUAL PASS**. 승인된 fresh session/runner 정확히1회, 재시도0, 코드/설정/threshold/gain 변경0. 기준checkpoint4613276a88ec9794520aaa08860a603aaa9d2f43. source/config/test 전후SHA256 변경0/staged0. commit/push/Notion0, 문서는handoff만갱신. 기존01 FAIL과모든과거PASS/FAIL보존. curvelead RESEARCH/PAUSED 그대로; M3전체/production/30km/h/앞차포함회전FOLLOW/다중seed·날씨검증 아님.

실제흐름: 직선가속 → A RED 정상정지 → GREEN2 재출발/A통과 → junction188/road224 좌회전 완주/road8진출 → B사전관측 cache 및 activation시fresh YELLOW소비 → B RGB RED 정상STOP_SIGNAL정지 → 정상정리. B RED 종료조건을 만족해endpoint까지는진행하지않았다.

CARLA창은 새PID2152의 executable/creation/portownership확인 후 UnrealWindow visible 확인하고 runner시작. visible panel PID24144에서10cycle마다 실제계산값출력. OS visible 확인과사용자가모든장면을직접보았다는확인은별개다.

## A–J 실제 판정

|항목|이번 실행 근거|
|---|---|
|A 직선|요청20km/h, sensor최대22.019349/GT최대22.040094km/h. overshoot OPEN ISSUE 유지/튜닝0. 직선CRUISE261cycle GT평균15.929908km/h, 정지포함직선568cycle GT평균8.297227km/h|
|B Signal A|XODR467 새조회actor33/group[31,32,33], geometry/reference일치. 정상RED정지frame4743–4985/243sample/12.100000s, 관측stop여유최소1.996409m. GREEN2 후frame5012 retire|
|C 좌회전|route junction s65.499995–83.139992m. 진입frame5078, road8진출기준origin s83.287582/frame5210. finalGT yaw변화90.371193°. sensor회전진입11.719291/최저7.704162/진출11.255479km/h. 승인된한경로완주만검증|
|D B pre-observation|A retire후source5012부터관측시도/cache. 초기132개OUT_OF_VIEW invalid. source5144에서유효UNKNOWN,5158에서첫색GREEN. pre-relevance179controlcycle에서signal cap=None/green count0, 제어영향0|
|E B activation소비|activation83.139991892m, frame5192 front83.163236131m에서relevant461. source5191/time43.79810494929552의YELLOW를age0.050000000745s로사용. cache actor44/static461 확인|
|F B handling|fresh YELLOW제약→RGB RED에따른STOP_SIGNAL. activation순간signal cap8.741492m/s보다curvature2.847207m/s가작아TURN유지. UNKNOWN8cycle은기존SAFETY_STOP으로구분|
|G B RED stop|frame5310–5330, sensor/GT<=.2m/s 연속1.0000000149s/21sample. 정상STOP_SIGNAL/최종bindingsignal. 최종sensor/GT둘다0m/s, 관측stop여유1.997490m|
|H endpoint|NOT_EXERCISED_B_RED_STOP_COMPLETED. 최종origin s99.829306m, endpoint잔여9.310701m. endpoint정지성공으로계산하지않음|
|I safety|collision0/제어INVALID0/ABORT0. 전체차체corridor최소여유+0.444629m; GT actor-origin 최대횡이탈절댓값0.627586m. 서로다른정의. 명령825시도/825반환/825완료|
|J lifecycle|drain/owneddestroy135–140/absence/settings/weather/spectator/map복원PASS, 독립post vehicle/walker/sensor각0. 정상WM_CLOSE1회, launcher실제exit0, ports2000–2002해제/force0|

정상STOP_SIGNAL389/CRUISE290/TURN132/SAFETY_STOP10/STARTUP4=825. 비STARTUP821. SAFETY_STOP은A GREEN1확인대기2cycle(4986–4987), B UNKNOWN8cycle(5224,5230,5232,5234,5243–5246)이며INVALID/ABORT와다르다. 장면연속성은확인했지만분류UNKNOWN이0이거나매끄러운제어품질까지보장하지않는다.

## B boundary 핵심 timeline / source 의미

|control frame|front_s|관측cache source/time|control relevance|RGB/age|결과|
|---|---:|---|---|---|---|
|5190|82.881815425|5189 /43.698104947805405|None|UNKNOWN /.050000000745|TURN/curvature, signalcap없음|
|5191|83.022511230|5190 /43.74810494855046|None|YELLOW /.050000000745|TURN/curvature, signalcap없음|
|5192|83.163236131|5191 /43.79810494929552|461|YELLOW /.050000000745|fresh B정상소비, missing아님|
|5193|83.303703415|5192 /43.84810495004058|461|YELLOW /.050000000745|정상계속|

Bsource5191 sensorpose도동일frame/time의derived. produced=22022.906, cache insertion=22022.906, control consume=22022.906 monotonic seconds. 차이0으로기록되지만clock해상도내동일값이며계산비용0/즉시처리보장을뜻하지않음. 실제source age는simulationclock의.05s로별개다. activation직전source5190의produced/insertion/consume=22022.843; source5191은preactivation pose를가지고5192control전에cache되어소비됐다. source시각을currentcontrol로갱신하지않았다.

activation이전의 `signal.stamp`는RouteSignals가만드는nonrelevant현재시각stamp이므로원RGBsource로해석하면안된다. 위표는cache와같은frame을갖는pose_stamp 및 signal-frames를대조했다. `b-activation-cycles.json`에는5188–5196의전체controlrow를그대로보존했다.

source5012 B관측시도는OUT_OF_VIEW_ROI로invalid이며A값으로대체하지않음. source5144/time41.448104914 validUNKNOWN/ROI[7,331,19,363]; source5158/time42.148104925 validGREEN/ROI[196,333,206,363]. activation전GREEN이GREEN2권한으로전이하지않음. B관측총319: invalidUNKNOWN132, validUNKNOWN26/GREEN26/YELLOW50/RED85. A관측invalid1은startup준비시pose부재/기록이며제어INVALID아님. activecontrolINVALID0과원관측invalid133을혼동하지않는다.

## 시간·센서·원본

control frame4506–5330, simulation관측41.250000615s, 정상구간sim/wall0.799765934배. runner전체wall68.781s는prepare/cleanup포함. 화면FPS NOT_MEASURED. tick interval874개 min/mean/max62/62.5/63ms,50ms미만0. no-catch-up유지. 소비cacheage최대.050000000745s.
RGB855/Radar855callbacks, collector received/enqueued/consumed1710,worker_error=None. GNSS/IMU Ready로825cycles; 센서raw는원run아래보존. frontRadar는collector용/판단입력아님, detector/lead/TM/좌측센서없음.
첫원RGB `first-image/00004476.bgra`, frame4476/time8.048104416579008,1280x720/BGRA8, SHA256175e7be29e2360c6ba89adbcd9ab553cf16643a85a8f52782624c4ee009f7df4. 전이대표fullRGB추가capture/새overlay는구현하지않았으며기존sparse writer와control/signal로그만보존. 원본이미지가없는cycle을다른frame으로대체하지않음.

## 실행·종료 receipt

시작14:06:22.663078KST/runner완료14:07:31.445877, clientexit0 14:07:31.665782. serverPID2152, `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`, creationUTC2026-10-02T05:05:39.2599979Z. 종료직전identity재확인, WM_CLOSE14:08:15.1260992KST 1회. canonical supervisor실제ExitCode0/14:08:16.7773527; ports[]/14:08:16.9543774. close receipt의별도Process.ExitCode=null은원본대로유지,0은launcher관측에서확보.
신호actor33/44가과거와수치상같아도freshworld에서XODR/geometry/group을다시조회한결과다. 과거ID를가정한입력아님. 자연주기mutation0.

원본 `results/m3/m3urban-20261002-ego-only-02/result.json`의 **PASS_PENDING_SERVER_EXIT를변경하지않았다**. 서버exit0/cleanup/판정을합친최종근거는 `...-checks/assessment.json`. 기타 `...-checks/b-activation-cycles.json`, source-manifest/source-after,authorization,window-visible,invocation,runtime.log,client-exit,server-close; `...-server/server-observation.json`.

## 다음 판단

B boundary 수정은이번limitedactual에서정상동작했다. 원본01FAIL은그대로. 이번범위에서90도회전/B REDstop확인; endpoint는미실행이다. 직선overshoot22.040094km/h와B UNKNOWN안전정지는명시적한계. 다음권한은자동생기지않으며사용자결과검토대기. 별도승인전overshoot튜닝/추가actual/연구재개하지않음.

---
## 이전 checkpoint와 FAIL/오프라인 이력 원문 보존

# 최신 checkpoint — corrected ego-only actual 직전 / 실행 승인 대기

- **4613276a88ec9794520aaa08860a603aaa9d2f43** — `Integrate urban ego-only drive and fix next-signal observation boundary` 단일commit, 기존origin/main 정상push 완료. 실제remote main=local main=origin/main 확인, staged0. force/remote변경/reset/clean/stash0.
- 선별15파일: ego-only config2, shared urban lead-disabled 연결, urban control/adapter/runner, tests2, 보고서3, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG 관련구간4. 정확한 목록은 아래. 기존 route/validator/B2B/Natural 의존성은 이미HEAD에 있으며 snapshot47모듈 import로 확인했다. 과거isolation/DX11/연구파일을 재추가하지 않았다.
- 별도 HEAD archive+선별snapshot에서 **핵심14 PASS/exit0**,47모듈 import/참조config3 load PASS. 도시raw/BGRA 없이 실행. 이전28PASS/1SKIP와 합산하지 않는다. 실제센서성능PASS 아님. 지도검사/전체suite/추론/replay/actual은 재실행하지 않았다.
- 현재상태: original `m3urban-20261002-ego-only-01` **FAIL** 보존. B boundary **A/OFFLINE FIX VERIFIED**. **corrected actual NOT_RUN**. frame13918 RGB 부재로 실제 B pre-observation 가시성 미검증;90°완주/B정상handling/endpoint 미검증. GT22.040094km/h overshoot OPEN ISSUE. curve lead RESEARCH/PAUSED. M3전체완료 아님.
- 초기branch main/HEAD0d5dee73/staged0 확인. 직전fix 전체post-hash manifest가 없으므로 모든파일의 어제이후 byte동일성을 주장하지 않는다. 실제manifest와 보존경계/현재diff/검사로 관련상태를 확인했고 설명되지않은 추가기능변경은 찾지못했다. 이번새checkpoint가 재현기준이다.
- 제외한기존변경78개는 작업전후 SHA256동일 확인(이 handoff 최신내용 추가 전). 공유상태문서는 HEAD+이번관련구간만 index에 넣었으며 unrelated working hunks는 그대로 남는다. 이후handoff만 최신정보prepend. raw/약1.65GBtemporal/weights/환경/autosave/DAILY_PROGRESS/과거isolation/handoff 미commit. 원격은코드·설정·경량문서 보존이며 전체raw백업아님.
- 세부재개명령·외부환경·한계: docs/M3_URBAN_LIVE_CHECKPOINT.md 및 docs/M3_URBAN_EGO_ONLY_2026-10-02.md. 기존 Windows D:/CARLA/client-check/Scripts/python.exe + 외부CARLA0.9.16, ego-only는RF-DETR/WSL/weights불필요. canonical HEAD launcher default와 실제defaultargs동일; 제외된DX11옵션 필요없음. 새run/PID/target재확인·OS창표시/정상종료는별도승인actual때 수행.
- 이번 actual0/model inference0/tuning0/Notion0. CARLA서버시작0. 이전exit0receipt는과거근거로유지. 단일commit/push만승인범위대로수행.
- 로컬검증receipt: results/m3/urban-live-checkpoint-20261003/ (폴더label은식별자). selection, snapshot, tests, imports-config, excluded-preservation, completion 보존. Git줄바꿈LF정규화는기능차이아님. 상태문서EOF공백2경고는비기능적이며그대로기록; 추가cosmeticcommit없음. 초기snapshot의results디렉터리부재assert는기존tracked경량results때문에실패해도시raw/BGRA부재검사로정정. 보존receipt의초기기본encoding오류는UTF-8로수정해검증완료. 실제코드/시험수식수정없음.

## 포함파일
- config/m3_urban_ego_only.json
- config/m3_urban_signal_reference.json
- src/autonomy/m3_urban.py
- src/autonomy/m3_urban_ego.py
- src/autonomy/adapters/m3_urban_ego.py
- scripts/run_m3_urban_ego.py
- tests/test_m3_urban_ego.py
- tests/test_m3_urban_boundary.py
- docs/M3_URBAN_EGO_ONLY_2026-10-02.md
- docs/M3_URBAN_B_BOUNDARY_2026-10-02.md
- STATUS.md
- NEXT_ACTIONS.md
- docs/DECISIONS.md
- docs/DEVELOPMENT_LOG.md
- docs/M3_URBAN_LIVE_CHECKPOINT.md

## 다음 한 단계

별도 사용자 승인 후 **corrected ego-only 도시주행 fresh actual1회**. 현재 checkpoint 완료만으로 실행하지 않는다. overshoot수정/인지연구재개/추가actual 자동진행없음.

---
## 이전 handoff 원문 보존

# 최신 handoff — B 관측 준비/제어 관련성 분리, OFFLINE FIX VERIFIED

# M3 Urban B pre-observation boundary — 2026-10-02

## 판정: A — OFFLINE FIX VERIFIED

`m3urban-20261002-ego-only-01`은 FAIL 그대로다. 이번 판정은 관측 준비와 제어 relevance(현재 제어에 적용할 관련성)를 분리한 코드/안전경계의 오프라인 검증이다. corrected actual, 실제 B pre-observation의 가시성/안정성 PASS는 아니다. CARLA server/Client RPC/actual/모델추론/튜닝/commit/push/Notion0, staged0.

## 원인과 수정 전 재현

실제 사용한 adapter/control 원본을 results/m3/urban-b-boundary-20261002/*-before.py에 보존했고 actual source-manifest SHA256과 둘 다 일치한다. 그 코드로 새 regression을 먼저 실행했다. 실제 front_s와 simulation timestamp를 사용하되, 센서 출력은 명시적인 합성 YELLOW로 제공했다. 원래 drain_observer의 source-pose activation gate가 이를 폐기하여 N+1 control은 실제와 같은 MISSING_OR_STALE_RELEVANT_SIGNAL/ABORT/brake1이었다. `before.log` exit1은 이 의도된 수정 전 실패다. GT 색/pose로 분류하거나 원본 control을 소급 수정하지 않았다.

|경계|source/control time|front_s|원본|수정 후 합성 관측 regression|
|---|---|---:|---|---|
|13918|43.497667696327s|83.137833134|B source를 activation 전에 폐기, TURN|B YELLOW source13918을 target461/actor44 cache에 저장; 제어 relevant=None, signal cap=None|
|13919|43.547667697072s|83.278364749|B relevant, sample 없음, ABORT|source13918, age0.050000000745s 소비; abort=None, YELLOW 신호 제약 계산|

B activation=83.139991892m는 변경하지 않았다. N+1 image가 없는 조건에서 기존 N sample을 사용하는 것이며 one-tick grace나 timestamp 갱신이 아니다.

**STOP_SIGNAL 명칭 주의:** 활성화 위치에서 신호 cap은 약8.715111m/s이고 request는5.555556m/s이므로 기존 Behavior는 CRUISE를 선택하며 signal_stop_limit 이유를 기록한다. 실제 곡선 profile이면 curvature도 제한한다. 사용자가 제시한 ‘즉시 STOP_SIGNAL’ 문구를 만족시키려고 수식을 바꾸지 않았다. 별도 동일정책 가까운 위치에서 신호가 최저 cap이 되면 STOP_SIGNAL인 것을 검사했다.

## 최소 구현

- `src/autonomy/adapters/m3_urban_ego.py`: active_index는 기존 runner가 RouteSignals retirement index로 갱신한다. index0이면A, retire후index1이면B 하나만 분석한다. source의 activate_s gate만 제거. 활성화 이전에도 다음 target의 ROI/classification을 수행하고 cache에 보관한다. 메타/pose 부재도 signal_sample(None pose)로 명시적 invalid를 기록한다. ROI out-of-view/UNKNOWN을 이전A/이전유효값으로 대체하지 않는다.
- `src/autonomy/m3_urban_ego.py`: 공용 SignalSample을 바꾸지 않고 도시 전용 UrbanSignalSample에 static target identity, session actor ID, cache insertion monotonic을 추가. control은 이 타입·static/actor ID·ROI·pose/source 일치 검사를 거친 관측만 RouteSignals에 전달한다. activation 전에는 RouteSignals가 non-relevant를 반환하므로 B 색이 Behavior/cap/GREEN count에 영향을 주지 않는다.
- cache 로그에는 source frame/time, pose stamp, RGB color/valid/error, produced monotonic, insertion monotonic을 저장. control row에는 observation_target/control_relevant_target, cache identity/actor, produced/insertion/consume monotonic을 추가. simulation time과 monotonic은 섞지 않는다. callback/추가RPC/tick/sleep 없음. signal-frames/control JSONL의 기존 writer를 사용한다.
- 공용 RouteSignals/HSV/freshness inclusive0.25s/Behavior/Controller/runner/control_sensor_step/route/corridor/profile/설정은 actual manifest hash와 동일. 기존 early-cycle+pre-control drain 순서도 그대로다.

## 검사

Windows 실제 client Python에서 `PYTHONPATH=src;tests`, `python -B -m unittest test_m3_urban_boundary test_m3_urban_ego test_m3_urban -v`: 총29개 중 **28 PASS / 설치 지도검사1 SKIP / exit0**. `tests-final.log` 보존. 전체 suite/설치지도 validator 재검증은 필요 없어 생략.

신규5 test method 내부 subcase: N/N+1 real drain/control, activation 전 색별 control효과0, A-only/missing/static/actor/GT-source/pose mismatch/stale/future/ROI invalid reject, inclusive .25 fresh, UNKNOWN 안전정지, distinct GREEN1/동일frame재소비/새GREEN2, pose missing invalid JSON 기록. 기존 A GREEN2→retire→B count초기화, 실제 runner startup/normal/상속apply_control/JSONL/정상·실패 cleanup도 PASS. 합성 센서 출력을 사용한 것은 실제 색 인지 성능 검증이 아니다.

초기 검사 선택 glob이 연구 모듈까지 포함해69개를 로딩했고 Windows numpy 부재로 lateral/surface import2오류가 있었다. 설치·연구 수정 없이 대상3모듈로 좁혔다. 초기에는 즉시STOP_SIGNAL이라는 잘못된 test기대와 B fixture가 A identity를 쓰는 문제도 검출되어 실제 계약에 맞게 fixture/기대를 고쳤다. 이 로그는 initial-after.log에 보존하며 최종PASS와 합치지 않는다. 테스트중 runtime 신호 정책 튜닝은 없었다.

## 실제 saved timeline replay — 한 번, 픽셀 재분류와 분리

`results/m3/urban-b-boundary-20261002/replay.py` → `saved-timeline.json`. result/assessment FAIL, tick746개, source/config 근거를 읽었다. 실제 sensor-derived ego pose로13914–13919를 시간순으로 control에 넣고, 당시 존재가 입증되지 않은 B sample은 넣지 않았다. 13914–13918 TURN/nonrelevant,13919 missing/ABORT 재현. A retirement13737 및 전후 구조도 기록. 13919 뒤 control은0개다.

RGB 원본은 가장 늦은 것이13703이다. A retire13737 이후, 특히13918/13919의 원 RGB가 없다. 따라서 **실제13918 B ROI/classification 재생은 NOT_RUN**이다. 13919 저장YELLOW를13918의 입력으로 넣지 않았다. 13919 B YELLOW/valid/ROI[522,334,530,363]가 signal-frames에 있지만 control 미소비이고, 완료/삽입시각은 원본에 없어 NOT_RECORDED다. 새 telemetry는 미래실행용이며 과거시각을 만들어 채우지 않았다. 합성 regression의 source13918 YELLOW는 테스트 조건이지 actual 색의 주장도 아니다.

원본 control/signal/ticks/result/pose JSONL의 전후 SHA256 유지. saved-timeline에 해시 기록. 실제 source image가 없는 상황에서 자동 관측의 안정성까지 검증했다고 하지 않는다.

## 남은 조건과 다음 한 행동

OFFLINE FIX VERIFIED 후 사용자 검토 대기. 실제 B 가시성/UNKNOWN 분포/processing age 및 연결된 전체90°/두 번째신호 종료는 후속 승인 actual에서만 확인 가능하다. 현재 실행권한은 없다.

직선 GT최고22.040094km/h overshoot는 **별도 OPEN ISSUE**. 요청20km/h 상한 준수 PASS가 아니며 이번에는 gain/throttle/lookahead/braking/속도profile 변경0. 기존75.286°/collision0/bodymargin+0.443895m는 그대로,90°완주 미검증. 수정된 seam 때문에 과거FAIL을 PASS로 바꾸지 않는다.


---
## 아래는 이전 실제/준비 기록 — 원문 보존

# 최신 actual — 2026-10-02 URBAN EGO-ONLY FAIL / B activation missing observation

## 이번 실행과 최종 판정
- Run `m3urban-20261002-ego-only-01`, fresh actual **정확히 1회**, runner exit1. **FAIL**을 원본 result.json 그대로 보존한다. 재시도/수정/튜닝/모델추론/commit/push/Notion0. 이번 수정 문서는 이 handoff뿐이다. 직전 LIVE_READY는 당시 오프라인 준비 판정이며 이번 actual PASS가 아니다.
- 연구 checkpoint `0d5dee73e12009b3255bcfd6e84f3e332c3d849d` + 미커밋 urban live. 실행 전후 src/config/scripts/tests 281파일 SHA256 변경0, staged0. 기존 unrelated 보존. 기존 M2/lead 제한적 완료/GREEN384/RED512 및 시연 PASS 유지, 곡선 lead 연구 PAUSED 유지.
- 실제 창 PID15904 UnrealWindow visible 확인 후 visible PowerShell panel PID31444에서 runner 실행. OS foreground request는 false였으나 IsWindowVisible=true였다. 사용자가 각 장면을 실제 보았는지 별도 확인받지는 않았다. 화면 표시와 기능 판정은 별개.
- 기본 canonical launcher, renderer override 없음/RHI RECORD_ONLY, 자연 신호 mutation0, dynamic follow ON, no-catch-up, .05s. Lead/TM/autopilot/vehicle detector/left sensor 없음. front Radar는 기존 collector용만 유지.

## 사용자가 본 흐름과 검증 범위
직선 가속 → A RED에서 정상 STOP_SIGNAL 정지 → fresh GREEN2 재출발 → A 통과/retire → 좌회전 일부 진행 → B 활성화 첫 cycle에서 관측 없음으로 brake1 ABORT. B 정상 대응, 90도 전체 회전/road8 완전 진출, B RED 정지, endpoint 정지는 완료하지 못했다.

|항목|실제 근거|
|---|---|
|직선20km/h|도달했으나 GT최고22.040094km/h로 overshoot. CRUISE262cycle 평균GT15.772713/sensor15.727246km/h. 신호정지를 포함한 직선576cycle 평균GT8.176886/sensor8.169330km/h. sensor최고22.019349km/h. 20km/h 상한 준수 PASS 아님|
|A467|새 actor33/group[31,32,33], 정적 binding PASS. RED 정상 정지248sample/연속12.350000s, 관측 정지선 최소여유1.996409m. 이는 GT 여유가 아닌 source-derived 거리. GREEN2 후 재출발/통과|
|A 과도 안전정지|첫GREEN1 대기1cycle, 재출발 중 UNKNOWN2cycle+재GREEN1 대기1cycle, 총 SAFETY_STOP4. 정상RED 정지와 분리|
|회전|junction route s65.499995–83.139992m. 진입frame13804, sensor11.803419km/h/GT11.710242km/h. 회전구간 최저sensor7.691163/GT7.692136km/h. 마지막GT9.838475km/h. yaw변화75.286209°, ego origin s80.888376이므로90°완료/진출속도 미측정|
|B461|새 actor44/group[42,43,44], 정적 binding PASS. 제어에서 acquisition false. 저장 signal-frames에는 frame13919 YELLOW1개 있으나 제어에는 미소비. 정상B handling PASS 아님|
|B RED / endpoint|B RED NOT_EXERCISED, endpoint stop false/NOT_EXERCISED. 마지막 origin 잔여28.251632m, B stop까지front여유20.988290m|
|안전|collision0, relevant observation INVALID1, ABORT1. 최대 GT actor-origin lateral 절댓값0.627135m; 제어cycle 전체차체 최소corridor margin+0.443895m. 두 값은 정의가 다름|
|명령|시도696/정상반환696/완료696. STARTUP4, 비STARTUP692(ABORT1 포함), 정상 비STARTUP 비ABORT691. mode CRUISE262/STOP_SIGNAL310/SAFETY_STOP4/TURN115/ABORT1. finally brake는 집계 밖|

## 실패 timeline 및 다음 설계 판단 근거
- control frame13224–13919. 첫 simulation time8.797667179s, 마지막43.547667697s.
- A STOP_SIGNAL 시작13399/time17.547667310; GREEN1 13709/time33.047667541; GREEN2 13710; UNKNOWN13724–13725; GREEN2 재확인13727; A retire13737/time34.447667561, front_s52.365841 > A stop52.318105.
- 회전 진입13804/time37.797667611, curvature 제한.
- **마지막 정상13918/time43.497667696**: origin s80.752379, front_s83.137833로 B activate83.139992 바로 전; signal_id=None, TURN/curvature, sensor2.724908m/s.
- **실패13919/time43.547667697**: origin s80.888376, front_s83.278365로 B활성화. samples에 사용 가능한 B가 없어 signal valid=false, source RGB/time/age=None, green_count0, ABORT `MISSING_OR_STALE_RELEVANT_SIGNAL`. target0, throttle0/brake1/steer0 명령 정상반환. GT position(42.194363,-196.580170,0.215306), yaw-1.828059rad. 센서2.727251m/s/GT2.732910m/s. safety brake 이후 정지를 정상 B정지로 집계하지 않는다.
- 저장 signal-frames **13919**: B YELLOW, ROI[522,334,530,363], pixel RED2/YELLOW20/GREEN0, observation valid=true. 그러나 control 동일frame은 B미관측. 이 로그는 assembly/consume monotonic 시점을 기록하지 않아 정확한 완료 시각은 NOT_RECORDED. shutdown/drain 포함 최종 로그에 존재한다는 사실만 확인. classification failure 또는 긴 stale age로 단정하지 않는다.
- 코드 `UrbanEgoAdapter.drain_observer`는 packet source pose의 front_s가 activate_s 미만이면 B분석 자체를 건너뛴다. control은 현재ego front_s로 관련성 활성화 후 즉시 fresh B를 요구한다. 실제 통상 source age는1tick이고 마지막정상source는activation전이다. **관측 준비 조건과 control relevance 활성화 경계가 맞물리는 문제**가 확인된다. missing과stale 통합 reason이지만 이번실제는 age수치가 있는 stale 아닌 missing이다. 이 turn에서 수정하지 않았다.
- 다음 한 작업 후보: 이 경계를 saved timeline+offline runner regression으로 재현하고 B 사전관측 준비와 실제 관련성 활성화를 분리할 최소 연결 검토. freshness완화/UNKNOWN→GREEN/기존A GREEN전이는 금지. 아직 수정/actual 승인 아님.

## 센서·시간·원본 증거
- RGB726/Radar726 callback, collector received/enqueued/consumed1452, dropped/failure없음, quiescent=true/queued0. 696개control의 sensor localization값 사용, GNSS/IMU runtime failure없음(개별 raw는 sensors). 소비된 신호514cycle의 age최대0.050000000745s; B missing은null이며0으로 대체하지 않는다.
- signal-frames A RED513/GREEN27/UNKNOWN2, B YELLOW1. RGBcallback 수와 신호 분류/제어소비 수는 서로 다름.
- tick interval745개 min/mean/max62.000/62.625503/156.000ms, <50ms0. STARTUP 제외 첫/마지막tick 기준 sim34.5500005s/wall43.281s=0.798272배. 원 result는 ABORT 때문에 normal ratio완료필드 미기록; checks에서 tick clock으로 사후 계산했다. 전체runner wall59.844s는prepare/cleanup 포함. 화면FPS NOT_MEASURED.
- 첫 fullRGB `results/m3/m3urban-20261002-ego-only-01/first-image/00013194.bgra` frame13194/time7.297667157,1280x720 BGRA8/SHA256 b82a8b64bfd72e061aa016aca02b9c5f4ac8d1a68595240275e114a33ac4044c.
- samples fullRGB frame13223,13703 보존. 각 이벤트의 control frame은 위 표/assessment에 있지만 회전/B/endpoint 대표 fullRGB는 미저장(기존480tick sparse writer 및 B전 활성화 gate). 다른frame으로 대체/합성하지 않았다. 이는 evidence coverage 한계다.

## lifecycle와 보존 위치
- drain/worker/owned actor destroy135–140/absence PASS, collision0, settings/weather/spectator/map restoration PASS. independent post vehicle/walker/sensor 각0. secondary_errors=[]/worker_error=None.
- 새전용 PID15904 path `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`, creation UTC2026-10-01T16:00:21.7000664Z. 종료직전 path/creation/port2000ownership 재확인,01:04:49.8226441KST WM_CLOSE **1회**, force0. canonical supervisor 실제 **exit0**01:04:50.9053542KST; ports2000–2002 listener0. close-handle exit_code null은 원본 유지하며 supervisor의ExitCode0을 최종 근거로 사용.
- 원본: `results/m3/m3urban-20261002-ego-only-01/` (result/control/signal-frames/tick-requests/body-supervision/pre/post/first-image).
- checks: `results/m3/m3urban-20261002-ego-only-01-checks/assessment.json`, source-manifest/source-after, window-visible, invocation, runtime.log, client-exit, server-close. server receipt: `results/m3/m3urban-20261002-ego-only-01-server/server-observation.json`.
- post-analysis receipt 최초 PowerShell Count 접근 오류는 서버종료 뒤 해시receipt 작성시에만 발생했고 배열Count로 수정하여 changed0 확인. 실제 source/actual 재수행 없음.
- 모든 이전 PASS/FAIL·raw·unrelated 그대로. 이번 도시주행 전체FAIL, M3완료아님, 연구/control_valid=False 변경없음. 추가자동실행 없이 사용자 판단 대기.

---
## 아래는 이전 시점의 handoff — 당시 LIVE_READY/actual0 기록을 보존

# 최신 handoff — 2026-10-02 연구 checkpoint push / EGO-ONLY LIVE READY / actual0

# Ego-only 도시주행 live 연결 — 오프라인 준비

**URBAN_EGO_ONLY_LIVE_READY**: 기존 설치 환경에서 첫 실제 시험을 시도할 코드·오프라인 경계 준비가 됐다는 뜻이다. 도시90° 좌회전/두 신호 actual PASS가 아니다. 이번 CARLA server/Client RPC/actual/모델추론/설치/Notion0. 사용자가 화면을 보며 별도 승인하기 전 서버·runner를 시작하지 않는다.

## 연구 checkpoint와 범위

`0d5dee73e12009b3255bcfd6e84f3e332c3d849d` — 기존 main `6cc37db18153d567f232840220f7b2f2a9b4cacc` 위 도시 연구78파일 선별 보존/push. local main=실제 origin/main 확인, staged0. raw RGB/Radar 약1.65GB, results 전체, CHATGPT_HANDOFF, unrelated/autosave/DAILY_PROGRESS, 모델/환경, 이전 signal isolation 및 launcher 실험 변경은 제외했다. 공유 상태 문서는 HEAD에 연구PAUSED 요약만 추가한 별도 index 내용을 사용했고 원 working tree의 과거 구간은 보존했다. 미전송 commit에서 LF 정규화 후 최종 SHA를 확정했으며 raw/소스 기능 변경이 아니다. 최초 push 자동검토는 첨부 승인을 인식하지 못했으나 원문57–58행을 재확인한 후 승인되어 일반 push 완료. force/remote 변경0.

연구코드·보고서는 재현 가능한 범위로 보존했다. 별도 HEAD archive+선별 snapshot에서 raw 없이 Windows 핵심15검사 PASS, WSL urban/image/split12모듈 import와6개 config JSON 로딩 PASS. 연구 전체 replay/추론은 반복하지 않았다. `results/m3/urban-checkpoint-20261002/selection.json`, `selection-manifest.json`, `git-lf-manifest.json`, `snapshot/`에 선별 근거. 경량 결과는 각 M3_URBAN 보고서에 수록; raw를 원격 백업한 것은 아니다.

curve lead perception = **RESEARCH / PAUSED**, oracle-width C, control_valid=False, production FOLLOW 연결 아님. 이를 실패로 재판정하지 않고 core ego-only 시연의 선결조건에서 제외했다. 기존 M2 COMPLETE/앞차 제한적 완료/GREEN384·RED512·사용자 RED512 시연 LIMITED ACTUAL PASS, 과거 FAIL 및 RenderThread exact root cause NOT_CONFIRMED 유지.

## 실제 연결

| 파일 | 연결 |
|---|---|
| `config/m3_urban_ego_only.json` | lead/detector/left sensors 명시 disabled,20km/h,120s 상한,기존HSV 참조 |
| `config/m3_urban_signal_reference.json` | split-static-02의 stop/lamp 전체 정적 기하와 원본 hash. 과거 actor33/44는 재사용하지 않음 |
| `src/autonomy/m3_urban_ego.py` | binding 검증, RouteSignals→WorldState(lead=None)→기존 Behavior/Controller, profile/cap/panel |
| `src/autonomy/adapters/m3_urban_ego.py` | SignalControlAdapter→Natural→B2B lifecycle 재사용, 새 세션 binding, 승인corridor 전체차체 감독, same-frame RGB HSV |
| `scripts/run_m3_urban_ego.py` | 초기 제동→관측 기반 연속주행→B 정상RED정지 또는 endpoint, 명령/판정/실패/cleanup/result |
| `tests/test_m3_urban_ego.py` | 실제 runner/상속 apply_control/저장/실패/target 전환 및 설치지도 경계 |
| `src/autonomy/m3_urban.py` | constrained_target에 기본True 유지 lead_enabled 인자, panel의 명시 DISABLED 표시만 추가 |

이 live 구현 변경은 **미commit/미push**다. checkpoint는 연구 보존만이다. 기존 Controller/Behavior/Localization gain·수식, 직선 P10/median/selector·기본384 및 성공 config는 변경하지 않았다. lead=None과 BehaviorConfig(lead_enabled=False)는 시나리오 기능 비활성화이며 GT 없음→sensor absence라는 가짜 관측이 아니다. RF-DETR/curve estimator/TM/autopilot 호출0. 전방RGB+GNSS/IMU를 사용하고, 전방Radar30°/1500pps는 기존 B2B paired ingress 수명주기를 재사용하기 위해 유지하되 판단에는 입력하지 않는다. 좌측 연구센서0.

## 경로·신호·속도

기존213point/109.140007m: road5/lane1 → XODR467 → road224/lane1/junction188 좌회전 → road8/lane1 → XODR461 → junction76 전 endpoint. 후보 route 원본은 변경하지 않았다. 로컬 설치 Town02.xodr를 carla.Map으로만 로딩하고 live prepare가 호출할 validator를 검사했다. source/export/후보 hash 모두 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`, canonical오차0/연결2.

새 world에서 get_opendrive_id로 두 actor를 다시 찾고, stop road/lane/s/xyz와 lamp8vertices 전체를 reference와 정확 비교한다. group IDs는 새 값으로 기록한다. missing/ambiguous/기하차이/잘못된route/제동여유 부족은 spawn/주행 전에 차단한다. 정적 binding은 신호색 입력이 아니다. 색/state/timing/freeze setter0, GT 신호색 판단입력0.

| 신호 | 실제 stop의 route s | activation의 front s | 저장기하 기반 activation RGB ROI |
|---|---:|---:|---|
| A /467 |52.318105m|0m|(663,345,669,359)|
| B /461 |104.266655m|83.139992m|(607,330,614,358)|

ROI는 이상적 경로 sensor pose로 투영한 기하 결과이며 실제 색 인식/가림 검증은 NOT_RUN. landmark s를 stop으로 쓰지 않았다. B 활성 시 stop까지21.126663m,20km/h 수식상 요구 `2+v²/4+.25v=11.104938m`보다 크다. 이는 실제 제동 성능 보장이 아니다. B RED 정지 목표는 front102.266655m/origin약99.826753m. endpoint 정지는 origin108.890007m/front약111.329909m로 서로 다르다. 신호 제한·endpoint 제한 및 실제 final target을 각각 기록한다.

RouteSignals는 A만 관련인 동안 A RGB를 요구하고, fresh distinct GREEN2로 실제 front가 A stop을 넘었을 때 retire한다. A retire 후 B activate 전에는 map상 관련 신호 없음이며 A ROI를 요구하지 않는다. B는 자체 새 source/GREEN2부터 시작한다. .25s inclusive freshness 유지; relevant missing/stale는 INVALID/ABORT 안전 경로다. fresh UNKNOWN/첫GREEN1은 기존 Behavior 안전정지이며 정상 RED 정지로 합산하지 않는다.

직선상한20km/h, 곡률 sqrt(1/k) cap 최소10.249946km/h 및 기존1.5m/s² 역방향 braking profile. final=min(요청,곡률,신호,endpoint); gain 조정0. 회전 후에도 다음 신호/endpoint 여유 내에서만 재가속한다.30km/h 제외.

## junction supervisor

prepare는 기존 urban canonical/successor validator를 호출한다. runtime은 모든8개 차체 corner를 승인된 route strip(road5/224/8의 기록된 lane 폭)에 투영해 여유<0이면 ABORT한다. 교차로 바깥의 다른 lane/road 또는 다른 junction은 거부한다. 교차로 안에서는 CARLA 전역 nearest waypoint가 겹치는 connector road200 등을 반환할 수 있어, 그 임의 connector 폭을 사용하지 않고 **승인 road224의 명시적 corridor**로 판정한다. junction 검사를 전부 비활성화하거나 road200을 승인 목록에 추가하지 않았다.

독립 로컬 지도 검사에서 기존 nearest-road equality는 이상적213자세의2D corner852개 중66개를 거부했다. 명시적 corridor와junction188 gate는 이상적213자세에서 모두 통과했고 외부 corner를 거부했다. 이는 동적 steering overshoot 검증이 아니다. GT 차체 위치는 안전감독에만 사용하며 sensor localization을 보정하지 않는다. 외부 차량/보행자/다른 relevant signal도 중단한다.

## 실행·판정·표시

기존20 settling+30 센서 startup 제동과 추가4 control STARTUP cycle을 구분한다. detector warmup은 없고, 다음RED를 기다리는 강제 phase도 없다. 이후 RGB 기반 A RED면 STOP_SIGNAL/정지, GREEN2면 진행·좌회전·B 접근. B RED 정상정지(sensor/GT≤.2m/s 연속≥1s)면 종료하고, GREEN 통과 시 기존 endpoint 정상정지≥1s에서 종료한다. B RED가 없으면 `b_red_stop=NOT_EXERCISED`; B acquisition/handling과 endpoint만 평가한다.120s내 미완료는 실패/미완료로 보존하며 자동재시도0.

기존 panel을 control 반환 후10cycle마다 콘솔에 표시한다. sensor speed/final target km/h, 관련ID/RGB color, 모든cap, 최종제한이유 및 동률, STARTUP/CRUISE/STOP_SIGNAL/TURN/ENDPOINT/ABORT를 실제 계산값으로 표시한다. display 예외는 별도 secondary error이며 명령 불변. 센서 영상에 UI를 그리지 않고 callback에 UI/PNG/RPC를 추가하지 않는다. CARLA spectator 화면과 콘솔 panel은 별도 창이다. 서버 카메라 창에는 새 bbox/HUD가 없다.

단일 tick/기본renderer/no-catch-up/dynamic spectator-follow ON/자연신호 mutation0. source frame/time·pose/age, steering/throttle/brake·시도/반환/완료cycle, GT별도평가, body margin, first raw/주기표본 및 기존200MiB budget을 유지한다. normal simulation/wall ratio는 따로 기록하며 screen FPS는 NOT_MEASURED. ratio 분모가 측정 불가0이면 None으로 남긴다. cleanup/drain/독립post 후 runner 판정은 PASS_PENDING_SERVER_EXIT이며 실제 server exit0/ports receipt를 붙이기 전 최종 actual PASS가 아니다.

## 오프라인 확인

기존 Windows CARLA client Python으로 신규14+관련10 = **24 PASS, exit0**, `results/m3/urban-ego-preparation-20261002/tests-final.log`. 무제한 Mock이 아니라 제한된 actor/world 대역, 실제 runner execute/Controller/상속 apply_control/JSON writer를 사용한다. startup/normal/actuator 실패 primary 보존·cleanup, panel 실패 명령 불변, A→B, stale/missing, cap/B정지-종점 구분, wholegeometry오류·새actorID, 실제 RGB drain의 source/target 분리, real adapter constructor, 설치 local map prepare/corridor를 검사했다. 합성 vehicle 호출 통과는 실제 조향/인지 PASS가 아니다.

초기 테스트에서 native tuple과 JSON list의 직접 비교 fixture3개 실패를 JSON round-trip 비교로 바로잡았다. 빠른 합성 loop에서 monotonic 해상도 때문에 elapsed0이 가능해 정상결과 저장 전 나눗셈 오류1개를 검출했고 ratio None 처리로 수정했다. 제어 정책 변경 아님. 연구 surface/temporal/lateral/oracle 검사·RF-DETR·전체suite는 재실행하지 않았다.

## 다음 사용자 승인 후 실행 절차 — 지금 실행하지 않음

환경: 기존 Windows Python `D:/CARLA/client-check/Scripts/python.exe`, CARLA0.9.16. 모델/weights/WSL perception 환경이 이 ego-only 판단 경로에는 필요하지 않다. canonical launcher `scripts/start_m1_town02.ps1` 기본 인자(override 없이)를 사용한다. 실행마다 새 run/server 디렉터리, source/config manifest, 현재 process/port2000–2002와 저장공간을 확인한다.

1. 사용자 화면 준비 및 fresh actual1회 승인 후 전용 서버를 시작한다. 기본 launcher의 Hidden 창은 해당 새 PID의 경로/UTC생성시각/launcher ownership을 대조한 뒤 기존 OS ShowWindow 방식으로 표시한다. RED512-view-01의 창 표시 receipt는 절차 참고이며 PID/handle은 재사용하지 않는다. 창 표시가 안 되면 runner를 먼저 시작하지 않는다.
2. 사용자가 함께 볼 Windows 터미널에서 아래 runner를 실행한다. 수동운전/두 번째 tick client/추가 spectator loop를 실행하지 않는다.

```powershell
& D:/CARLA/client-check/Scripts/python.exe -u -B scripts/run_m3_urban_ego.py results/m3/<NEW_RUN_ID> --config config/m3_urban_ego_only.json
```

3. runner 터미널 Ctrl+C는 BaseException 경로에서 중단 기록→안전제동→cleanup/post/result를 시도한다. RPC timeout/서버 crash 상황에서 정상 정리를 보장한다는 뜻은 아니다. CARLA 창을 임의로 닫는 것을 중단 방법으로 쓰지 않는다.
4. runner 종료 후 새 전용 서버 identity를 다시 확인하고 기존 WM_CLOSE 정상종료/launcher exit receipt/port release를 확인한다. 잔존하면 보고하며 과거 force-kill 승인을 재사용하지 않는다. 실패 후 수정·재actual 자동 수행0.

미해결 구현 blocker는 현재 확인되지 않았다. 실제 fresh binding, 신호 가시성/HSV 품질,90° steering 및 localization/corridor, latency/서버 정상종료는 **다음 승인된 actual의 검증 항목**이다. 신호 B의 RED 여부는 자연주기에 달려 있어 보장하지 않는다. 연구재개·FOLLOW·새기능 확대 없이 사용자 승인 대기.


---
이전 기록: 작성 당시 상태로 보존. 연구 후속 지시는 PAUSED 결정으로 대체되며 자동실행 권한이 아니다.

# 최신 handoff — evaluator-only 차폭 대조 완료 / C / 영상 구현 중단

# 차폭만 정확하다고 가정한 평가 대조 — 결론 C

## 결정과 범위

차폭만 바꿔도 기존 큰 위치 오류가 남고, 동일 표본의 평균 오차는 악화했다. 사용자가 정한 중단 조건에 따라 **자동 RGB 후면/폭 관측기와 형상 유지 구현은 수행하지 않았다**. 다음 우선순위는 선택된 rear/side 면과 공통 heading의 일관성이다. 폭 범위·mask threshold·예측시간을 조정하는 후속 작업은 제안하지 않는다.

입력은 `results/m3/m3urban-20261001-temporal-surface-01`과 `results/m3/urban-lateral-20261001`이다. 정상200시각/400영상은 같은20초의 두 방향 자료이며 독립200시험이 아니다. 기존 baseline, surface fitting, detector 출력, 원본은 변경하지 않았다. 결과는 별도 `results/m3/urban-oracle-width-20261001/{records,summary}.json`에 보존했다.

## 구현과 GT 격리

`scripts/diagnose_m3_oracle_width.py`는 evaluator 전용이다. 저장 상태의 선택 sensor/candidate/model identity를 먼저 고정하고, 기존 face 수/score 순서 및 same-frame side donor 변환을 재현한다. 원 point IDs, heading, rear offset a, side offset b, sign을 보존한다. 기존 width로 원 xy가 1e-7m 이내 재구성되고 heading이 일치하는지 확인한 뒤 **width만** 저장 bbox 값 1.8367133140563965m로 바꾼다. GT로 후보나 표면을 재선택하지 않는다.

공통 단위축 u/v에서 `u·r=a`, `v·r+sign*w/2=b`, 따라서 `r=u*a+v*(b-sign*w/2)`이다. 차폭 변화는 v 방향 위치만 바꾸며 u 방향 후면 offset이나 heading을 고치지 않는다. rear-center를 같은 Route.project로 투영하여 gap/lateral을 비교한다. actor origin lateral과 혼용하지 않는다. GT rear-center는 기존과 같은 저장6DoF pose와 bbox local rear-center로 계산한다.

이 가상 대조는 **ORACLE_WIDTH_DIAGNOSTIC**이며 GT width/reference를 사용한다. 기존 sensor-only/제어 GT입력0 기록을 이 대조에 적용하지 않는다. 저장 bbox 폭이 Radar 근사 표면 사이의 유효 폭과 같다는 보장은 없다. 이 결과는 완벽한 영상 폭 관측기의 성능 예측도 아니다.

## A/B/C 비교

| 구분 | 계산 | 상태 |
|---|---|---|
| A | 기존 free-lateral 출력 | 불변 baseline |
| B | 현재 두 면과 heading 고정, 평가 bbox 폭만 대입 | 164/200 평가 |
| C | 실제 자동 영상 경계와 형상 유지 | NOT_RUN: 대조의 이득 미확인으로 중단 |

36시각은 미평가: 현재 side 없는 rear1(frame1441), SIDE_PARTIAL23, PREDICTED11, AMBIGUOUS1(frame1493). 오래된 면을 현재 측정으로 대입하지 않았다. 아래 수치는 A/B에서 동일한164표본이다. 기존 rear165 전체 통계와 표본 수가 다르다.

| 동일164표본 | A baseline | B oracle width |
|---|---:|---:|
| gap bias / MAE (m) | +0.104490 / 0.104490 | +0.125980 / 0.125980 |
| gap 최대 절대오차 (m) | 0.317219 | 0.329476 |
| rear-center lateral bias (m) | +0.050605 | -0.068128 |
| lateral MAE (m) | 0.082967 | 0.100005 |
| lateral 최대 절대오차 (m) | 0.515493 | 0.525397 |

gap 개선4/악화159/동일1, lateral 개선63/악화101/동일0, 각각 미평가36. 방향은 고정했으므로 방향 개선은 없다.

| frame / 선택 sensor,candidate,model | gap 오차 A→B (m) | lateral 오차 A→B (m) | 고정 heading 오차 |
|---|---:|---:|---:|
| 1513 / 143,0,1 | +0.185796→+0.182236 | +0.515493→+0.308793 | -11.756019° |
| 1757 / 143,0,0 | +0.162479→+0.175643 | +0.257142→+0.083338 | -3.590883° |
| 1771 / 143,0,5 | +0.182920→+0.251029 | -0.278617→-0.525397 | +9.799228° |

1513은 lateral이 일부 개선되어도0.309m가 남는다. 1757은 lateral 개선과 gap 악화가 함께 발생한다. 1771은 둘 다 악화한다. 1513/1757의 기존 파생 overlay `analysis/temporal-left-1513.jpg`, `analysis/temporal-left-1757.jpg`를 사람이 확인했다. 이는 시각 진단이며 새 자동 후면 경계 추출 성공이 아니다.

## 폭으로 해결되지 않는 잔차

평가 rear-center를 선택 면에 대입한 잔차는 다음과 같다.

| frame | u·r_ref-a (m) | v·r_ref+sign*w_GT/2-b (m) |
|---|---:|---:|
| 1513 | -0.179698 | -0.299456 |
| 1757 | -0.181440 | -0.069834 |
| 1771 | -0.089437 | +0.576602 |

164표본에서 첫 잔차 절대평균0.107361m/최대0.286663m, 0.15m 초과32개; 둘째 절대평균0.115321m/최대0.576602m, 초과46개다. 이는 **bbox 기반 평가 참조와 선택 표면 모델의 일관성 잔차**이며 원 Radar fitting point residual과 다르다. 실제 mesh/범퍼, 평면화, sensor pose, 공통 heading/면 선택이 기여할 수 있다. 어느 하나를 정확한 물리적 원인으로 확정하지 않는다. 다만 폭만 바꾸는 것으로 해결되지 않는 불일치는 확인됐다.

## 검사·비용·보존

기존 WSL `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`에서 `python -m unittest tests.test_m3_oracle_width -v`: **4 PASS, exit0**. 직선 width 영향, 회전/부호, 오래된 면 미사용과 현재 두 면 요구, invalid width 및 실제 JSON 저장/재로딩을 검사했다. 대조 script 실행도 exit0. 전체 tracker replay, surface fitting, RF-DETR 추론은 실행하지 않았다.

200행 계산 루프0.059134s, records JSON 저장0.013866s. 입력 읽기/초기화 및 기존 detector·surface·state 생성 비용을 포함한 전체 인지 지연이 아니다. 기존 상태 갱신 평균72.2ms/최대280.3ms는 detector/surface fitting 제외 비용이며 그대로 남는다. 기존 surface 최대약259ms와 최적화 미완료 한계도 유지한다.

기존 `control_valid=False`, `velocity=None`, `width_identified=False`, `identity_confirmed=False`, 공식 유효구간0/확정선택0을 유지한다. 실제 영상 형상 관측 수·재획득·형상 유지 성능은 NOT_RUN이다. actual/모델추론/설치/live/commit/push/Notion0, staged0. 기존 성공/실패와 unrelated 변경을 보존한다.

**최종 C: 폭을 알아도 표면·방향 모델의 불일치가 주요하게 남음.** 다음 검토 하나는 현재 선택된 rear/side의 면 종류와 공통 방향을 독립 근거로 판별하는 관측 조건이다. 이번 작업에서는 이를 새로 구현하거나 추가 수집하지 않았다.


---
이전 기록(당시 결과, 변경하지 않음)

# 최신 handoff — 자유 횡위치 오프라인 구현·200시각 replay 완료 / B

# 자유 횡위치·부분 표면 갱신 — 오프라인 2026-10-01

## 결론 B

시간 정보를 사용해 일부 gap 오류와 centered 가정의 탈락은 줄였지만 **중심·폭·방향의 모호성이 크게 남는다**. 새 실제 상태 출력까지 구현·평가했다. 검토 문서만 작성한 결과가 아니다. 모든 출력 `control_valid=False`, velocity=None, width_identified=False, identity_confirmed=False. 기존 temporal-surface-01 수집 COMPLETE/분석B, rear150/200 및 이전 결과는 불변이다. Actual/모델추론/설치/센서변경/live/commit/push/Notion 모두0. staged0.

입력은 `results/m3/m3urban-20261001-temporal-surface-01` 정상200시각/400영상/단일20초 움직임이다. 서로 독립200실험이 아니다. 저장 전체 적격후보·원point·same-frame sensor ego pose와 표면 fit를 재사용했다. RF-DETR402회·surface 최적화·pose격자는 다시 실행하지 않았다. GT는 새200시각 출력과 cost 파일을 닫은 뒤 평가에서만 접근했다. 원 ticks 파일의 evaluator 필드는 추정기로 전달하지 않았다.

## 상태와 관측식

내부 기준은 world x/y-left의 **후면중심 r=(x,y)**. actor origin이나 차체중심이 아니다. 상태는 수치 후면중심 대안, heading, width 대안, route s/lateral, last_rear_time/last_side_time/state_time을 가진다. 속도는 미식별(None); 작은 운동모델은 위치의 마지막값 유지와 최대2m/s 이동가능 반경이다. side 부분 갱신 때도 plane-parallel 위치는 과거 정보에만 의존한다. rear 없는 좌표 출력은 기존과 같은 .30s까지만 허용하며 live .25s 정책은 불변이다.

u=(cosθ,sinθ), v=(-sinθ,cosθ):

- rear plane: **u·r=a**
- visible side plane: **v·r+sign·w/2=b**
- rear+side의 Jacobian은 2×3, rank2. `δr=−sign·v·δw/2`가 같은 두 면을 설명한다. 이 미식별 관계를 공분산 축소로 숨기지 않았다.
- 측면은 중심 횡위치 그 자체가 아니다. 회전 중 u/v는 route 축과 다르므로 측면 갱신도 path gap에 영향을 줄 수 있다.

차폭 상한2.2m, 길이4–5.5m, .15m 평면오차 가정은 유지한다. 폭 하한은 채택 rear점의 실제 폭 span/측면 offset과 기존 오차 가정으로 얻는다. actual GT 차량 크기로 좁히지 않는다. 폭 구간 끝/중간3개(후면만이면 중심 위치 끝/중간까지 최대9개)를 출력용 수치 대안으로 전개한다. road 차로 반폭2m+기존 오차.15m에 대해 길이4/5.5m의 차체 표본을 검사한다. ±.25를 .4로 넓히는 방식을 쓰지 않았다. 이는 연속 swept-body 증명이나 가능한 자세 전체 탐색이 아니다. 미검사 폭/자세를 불가능으로 배제하지 않는다.

대표값은 남은 수치 대안의 가운데 항목이며 **실측 차폭/후면중심 확정값이 아니다**. 경계에서 일부 대안이 탈락하면 대표가 비대칭일 수 있다. 형태의 시간불변성까지 식별한 모델도 아니다: 매 rear에서 폭 대안을 다시 구성하고, side-only에서는 이전 폭 대안을 유지한다. 이 제한은 현재 B 판정의 일부다.

## 실제 surface 재검증과 대응

`src/autonomy/m3_urban_lateral.py`의 observations/initial_family/LateralTrack:

- raw sensor origin·azimuth/altitude/depth를 기존 rebuild로 다시 변환한다. 같은 source/point ID를 검증하고, 기존 저장 fit의 plane·잔차·가시성·면별 support를 사용한다.
- optimizer 미완료, support<6, 가까운 미설명점, 원점 반대편 비가시면, .15m 초과 잔차/가시성 실패를 유지한다. 한 면당6점으로 바꾸지 않는다.
- `SIDE_ROUTE_WIDTH_ASSUMPTION_CONFLICT`는 더 이상 route중심 고정으로 판정하지 않는다. 대신 자유 중심/폭 대안의 실제 support 폭·유한 면·도로 차체 조건을 검사한다. 원래 reason도 surface-inputs에 남긴다.
- 동일 sensor/source의 동일 point집합만 중복 계산을 피한다. 다른 센서 support는 합산하지 않는다.
- 각 후보의 local fit들을 보존하고 면 식별 수 우선/같으면 기존 residual score로 임시 대표를 고른다. 대안 gap 범위를 별도로 남기며, 최저 점수 해를 유일해로 부르지 않는다.
- 양 센서는 heading20° 이내, 공통 world anchor에서 동일 면 offset 차이≤.30m(2×.15), 차체 크기로 설명 가능한 표면 patch일 때만 잠정 대응한다. gap 유사성만으로 합치지 않는다. translation invariant 비교다.
- 공유 ego/model 오차 때문에 역분산 평균/독립 공분산 축소를 하지 않는다. 한 주요 관측을 갱신에 쓰고 다른 센서는 일치 확인을 한다. rear-only와 side-only가 일치하면 공통 방향으로 면을 연결할 수 있다.
- 과거 family와 .6m+2m/s×dt, heading20° gate를 사용한다. side 갱신은 법선 성분만 바꾸고, rear 시각은 보존한다. 상충 후보가 남으면 AMBIGUOUS. local bbox 번호는 추적 ID가 아니다. track_id1–4는 정보 단절 후 재초기화된 **잠정 구간 번호**다.

이 정보만으로 동일 actor 정체성/영속 폭이 증명되지는 않는다. 같은 방향 local 대안 사이 heading/폭 차이가 여전히 남고, 대표 선택이 오차를 만들 수 있다.

## 한 번의 고정 replay 결과

정책/source manifest를 먼저 저장하고 전체200시각을 한 번 처리했다. 이후 GT 오차를 보고 기준·폭·시간한계를 튜닝하지 않았다. 추가 계산은 저장 선택면의 centered 대조와 평가뿐이다.

|새 상태|시각 수|숫자 출력|gap MAE /max abs m|rear-center lateral MAE /max abs m|heading MAE /max abs °|
|---|---:|---:|---|---|---|
|REAR_UPDATE|165|165|.104034 / .317219|.083074 / .515493|2.917106 /11.756019|
|SIDE_PARTIAL|23|23|.088898 / .151168|.064337 / .205543|2.185395 /8.891972|
|PREDICTED|11|11|.089443 / .223088|.053365 / .205543|1.952905 /4.978004|
|AMBIGUOUS|1|0|미출력|미출력|미출력|
|LOST|0|0|—|—|—|

숫자199/200을 rear측정199나 제어유효199로 세지 않는다. rear165는 새 자유상태의 현재 면에 의한 갱신 수이며 기존150/200을 덮어쓰지 않는다. centered로 탈락했던 fit의 재검토와 source선택 차이가 포함되므로 15증가 전체를 tracking 효과라고 부르지 않는다. 모든200시각에서 폭/identity 미식별을 유지한다.

두 센서가 잠정 일치한62시각; frame1493은 front/left 후보0의 면 기하 상충으로 AMBIGUOUS·출력없음. 새로운 실제 물체2개가 있다고 단정하지 않는다. 3시각 연속 rear미갱신 최대(frame1639/1641/1643, timestamp span.20s/명목.30s)가 있었고 side/예측으로 구분했다. track 재초기화4구간이며 재획득 신뢰성 검증은 아니다.

## 지정 사례와 기준점 차이

이전 최대 .381m는 **actor origin lateral**이었다. 이번 동일 200시각 GT rear-center lateral 범위는 **−.334172~+.351731m**이며 actor origin 범위 −.000018~+.380774m와 다르다. 기록된 pitch/yaw/roll과 local bbox로 rear-center를 만든 뒤 같은 route 투영으로 비교했다. bbox reference이지 mesh 최단거리 정답은 아니다.

|구간/사례|새 결과|핵심 근거/한계|
|---|---|---|
|0–3.90s|rear35/side5, MAE .065769m|front rear와left side를 공통 좌표에서 비교. 모든 시각을 rear로 채우지 않음|
|front 마지막 rear 이후8.2–19.9s|rear89/side18/pred11|left 관측과 이전 정보 이용; 영속 identity 확정 아님|
|11.9–12.4s 기존 양쪽 결측6시각|rear2/side3/pred1, MAE .136884m|centered 탈락면 재검토로 rear 일부 회복, 나머지 부분/예측 그대로|
|frame1757|gap14.249684 vsref14.087205 →+.162479m|기존+.354364보다 작지만 rear lateral .608036 vs .350894 →+.257142m|
|19.3–19.9s 기존 결측7시각|rear2/side2/pred3, MAE .061856m|.70s 예측연장 아님. 새 rear 시점 사이에만 제한적 부분/예측|

frame1757 동일 면을 설명하는 폭.776220 /1.488110 /2.2m의 후면 lateral은 .962964 /.608036 /.253054m다. gap 표본14.222801–14.290729m가 모두 실제 reference14.087205보다 높다. 좁아 보이는 gap family조차 보장구간이 아님을 보여준다. 다른 local fit까지 포함한 대안 범위14.187665–14.498446m도 정답 포함을 보장하지 않는다.

frame1513은 오히려 악화: 이전 gap오차+.054325m → 새+.185796m; rear lateral 실제−.037857 vs 추정+.477637m, 오차+.515493m, 방향오차−11.756°. actor-origin lateral+.195672m와 비교해 오류를 작게 보이지 않는다. frame1731 새rear gap+.317219m는 이전 미출력으로, 미출력 회복을 정확도 개선이라고 일괄 표현할 수 없다.

수치 width family 폭 평균1.118860m/max1.888153m. 차폭과 중심의 미식별성이 크게 남는다. 작은 gap 오차만으로 평면 위치/형상이 식별됐다고 부르지 않는다.

## 기존/동일면 대조

- 기존 front우선/없으면left 실측 baseline와 새 출력이 모두 있는149시각: 기존MAE .113975/max.354364 → 새MAE .098780/max.253353m. **선택/대응 차이도 포함**된다.
- 동일 새 선택 표면에서 route중심 제약만 다시 적용한 작은 대조: rear165 중 centered로 계산가능105, 나머지60은 centered 조건 불성립. 공통105에서 centered MAE **.087913** /max.270571 → free **.087777** /max.253353m. 전체 큰 개선 주장은 근거가 없다.
- 주관측 방향 변경9회. gap 변화의 절대최대.151317m; 같은 시각 실제 reference 변화 제거 후 오차변화 절대최대.070151m. transition-evaluation에 모두 기록. 카메라 간 물체 identity handoff가 증명된 것은 아니다.

## 비용·검사

원point 재구성/저장면 재검증 .158859s, 새 상태/대안 도로 투영14.439978s(200시각 평균72.200ms, 최대280.336ms), 파일쓰기 .300802s, 전체 replay14.996633s. 이는 저장 detector/fit 이후 비용이다. 기존 surface fitting 합16.494120s/max258.980ms, 1638초기화 중85미완료, 기존 Nano 비용은 별도 의존성으로 남는다. CARLA 동시부하 real-time/freshness 검증은 아니다.

WSL 신규7+기존SurfaceTrack4 =11 PASS. 독립 직선 식/rank, side parallel 미식별/재등장, width-center 다중조합, 가까운 별도면/센서상충, 원점이동/90°부호, source순서, 미래변경 prefix불변, rear timestamp보존, centered 탈락의 raw재검증/near미설명점거부, 실제JSON/GT없는 입력을 확인했다. 전체suite/재추론/actual0. 기존 코드·raw·표면/track baseline은 변경하지 않았다.

## 다음 결정

**B**. Live 연결을 막는 것은 숫자 출력 빈도만이 아니다: 차폭–rear-center gauge(같은 면을 설명하는 다중조합), 잘못된 local heading 해, 부분관측 중 이동/identity 미식별과 계산지연이다. 예측시간이나 lateral 범위를 늘려 해결하지 않는다.

다음 필요한 정보 하나는 **센서에서 관측한 rear의 좌우 끝점/전체 폭 근거**다. 같은 측면 offset에 대해 center와width를 분리하려면 한 개의 독립적인 폭/반대쪽 경계 제약이 필요하다. 단순 detector bbox 폭은 가림·원근·부분bbox 때문에 곧바로 실측 폭이 아니다. 이번에는 해당 기능을 구현하거나 새 actual을 승인받은 것으로 처리하지 않는다.

코드: `src/autonomy/m3_urban_lateral.py`, `scripts/replay_m3_urban_lateral.py`, `scripts/evaluate_m3_urban_lateral.py`, `scripts/compare_m3_lateral_constraint.py`, `tests/test_m3_urban_lateral.py`.
새 결과: `results/m3/urban-lateral-20261001/{policy.json,surface-inputs.jsonl,observations.jsonl,evaluation.json,summary.json,constraint-comparison.json,constraint-summary.json,transition-evaluation.json,cost.json}`. Checks/source manifest와11검사 log는 `results/m3/urban-lateral-20261001-checks/`.


---
이하 과거 당시 기록 보존

# 최신 handoff — 시간 연속 수집 완료 / 분석 B

이번 승인 범위의 fresh actual1회·저장분석 완료. 추가 실행 없이 대기. main 6cc37db18153d567f232840220f7b2f2a9b4cacc, 미커밋 작업 보존, commit/push0, staged0.

# 시간 연속 표면 수집·대응 — 2026-10-01

## 판정

`m3urban-20261001-temporal-surface-01`: **수집 COMPLETE / 서버 exit0**. Fresh actual 정확히1회, 재실행0. 분석 결론은 **B — 측정은 되지만 단절과 명목 경로 중심 가정의 편향 때문에 연결 불충분**이다. 자율주행/FOLLOW 성공이 아니다. ego는 관측 중 실제 속도0, NPC만 물리적으로 이동했다. 모든 새 관측은 `control_valid=False`, `velocity=None`, 대상 identity 미확정이다. 공식 유효구간0·확정선택0과 이전 성공/실패를 유지한다.

## 사전 고정 조건과 실제 움직임

Town02 기존 canonical urban route(road5→junction188/road224→road8), ego 기존 entry progress59.999995m 고정. NPC 초기 progress72m는 수집용 교차로 내부 배치이며 신호 통과 검증이 아니다. TM에 단일 NPC만 등록, 경로72→86m 지정, 차선변경 금지, physics 유지. 요청1m/s는 `set_desired_speed(...,3.6)`으로 전달한다. [CARLA0.9.16 MotionPlanStage.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/trafficmanager/MotionPlanStage.cpp#L124)의 `/3.6f` 단위 변환을 확인했다. world.tick 소유자는 기존 adapter 하나다. ego autopilot0, 매 tick pose 변경0, 신호 mutation0.

계획: startup30ticks 뒤 initial hold2s / NPC 이동 최대12s / 종료 제동 최소6s. progress84 또는 이동예산 종료 시 제동, progress86·속도2m/s·전차체 경로거리1.85m 감독. local Map/실제 validator로213점·2전환 확인. 이상적 차체의72–86m 최대 lateral1.312295m. 두 센서 중 공통 수평 시야가 없는 위치0/141이나, 이는 실제 반사/검출 보장이 아니다. 2m 제동여유는 계획상의 여유이며 실제 최소 감속 보장이 아니다.

|관측 기준 시각|명령 phase / ticks|실제 lead progress|
|---|---|---|
|0–1.95s|INITIAL_HOLD /40|71.999989→71.999989m|
|2.00–13.95s|MOVE /240|71.999989→79.042536m|
|14.00–19.95s|FINAL_HOLD /120|79.066420→79.066186m|

앞차 실제 이동 약7.066m, 최고속도1.718763m/s. 요청속도와 실제 속도를 동일시하지 않는다. 실제 exact0 최초 종료 hold 시각14.60s. 계획상의84m까지 도달했다고 쓰지 않는다. ego startup 최대0.013390m/s, 관측400ticks에서는0m/s. 앞차 lateral −0.000018→0.380789m: 이전 ±0.25m 중심 prior 밖의 실제 자료가 포함되며 이 사례를 숨기거나 GT로 추정값을 보정하지 않는다.

## 수집 완결성과 lifecycle

기존 front RGB90°/Radar30°1500pps, left yaw−45° RGB90°/Radar80°3500pps, mount·1280×720·20Hz 센서 설정 불변. 기본 renderer/no override, dynamic spectator ON, no-catch-up .05s. PairCapture 생성 seam으로 이번 run에만10Hz 저장/201장·metadata16MiB를 전달했다. 공용200MiB/기본3장 설정은 유지한다. Callback은 복사/admission만 수행하며 PNG/모델/RPC 없음.

|방향|RGB/Radar callback|정상 원본|startup 원본|예정 누락|동일frame Radar+valid sensor pose|
|---|---:|---:|---:|---:|---:|
|front|430/430|200|1|0|200/200|
|left|430/430|200|1|0|200/200|

첫 source1369, 정상1399–1797(정확히2frame 간격), 마지막 tick1798. 관측20s/200시각/400영상이며 독립400장면이 아니다. 최초 BGRA 포함402장, 원본1,481,932,800bytes. RawWriter hash/ledger/audit PASS, queue/저장 오류0. 분석 포함 약1.65GB로2GiB 이하. 센서 ego pose와 evaluator-only transform(pitch/yaw/roll), local bbox, world vertices, 속도/angular velocity/route/lateral을 분리 보존했다.

ego135/lead139, RGB140/142, Radar141/143, GNSS137/IMU138, ego collision136/lead collision144. Collision0, pair drain·owned destroy·actor absence·settings/weather/spectator 복원·독립 post PASS. PID31756 경로/생성시각을 대조하고 WM_CLOSE만 사용했다. close helper 자체 exit code는 null이지만 canonical launcher의 별도 `server-observation.json`에서 **ExitCode0**을 확보했다. 포트2000–2002 비어 있음. 강제종료0. 이전 split-static-02의 비정상 exit 기록은 불변이다.

## 고정 기준선과 causal 대응

`m3_urban_surface.py` 수식/prior/.15m 잔차/면 span.30m/support6/6초기화·120평가 한계는 변경하지 않았다. 원 BGRA402장에 기존 Nano 생성384/predict512/FP32/동일weights를1회 적용했다. 정상400영상의 전체 적격3641후보를 raw→surface 처리하고 baseline 파일을 먼저 닫은 뒤 시간순 대응했다. GT-best 선별이나 GT 추적 입력은 없다.

`SurfaceTrack`은 방향별로 분리된 작은 causal 대응이다. 위치 gate=.6m+2m/s×경과시간, 방향20°, 유지상한.30s를 실행 전 config에 고정했다. 동일 source의 정확히 같은 point 집합만 계산 재사용한다. bbox index/point index를 영속 ID로 사용하지 않는다. 복수 rear 후보 또는 불일치 후보가 남으면 AMBIGUOUS. 이번 자료에서는 AMBIGUOUS0이나 identity 확정은 아니다. 측면 일치 비교는 공통 world anchor에 대한 평면 offset을 사용한다(원점 의존 plane 상수 직접 비교 금지). 이 좌표 불변성 보완은 정책/GT 튜닝이 아니다.

rear가 없으면 side를 기록하거나 제한된 zero-order hold(마지막값 유지)만 PREDICTED로 반환한다. 측면만 볼 때 gap=None이며 rear timestamp를 갱신하지 않는다. `last_full_rear_measurement_time`/`last_any_surface_time`/state time은 별도다. .30s는 진단용 예측한계이고 live .25s freshness를 바꾼 것이 아니다. Front/left를 단일 track으로 병합하지 않았다. 센서 간 identity handoff는 미구현·미검증이며 동시시각 비교만 한다.

## 실제 관측 결과

|방향 /200표본|MEASURED_REAR|SIDE_ONLY|PREDICTED|LOST|실측 gap MAE /max abs|예측 MAE /max abs|
|---|---:|---:|---:|---:|---|---|
|front|70|0|9|121|.047029 / .178500m|.038215 / .084702m|
|left|103|77|7|13|.153884 / .354364m|.135648 / .242690m|

실측 bias front+.045494m/left+.153884m. 정상200시각 중 어느 방향이든 rear150(75%), 둘 다 rear23, 둘 다 rear없음50. 예측16영상은 이150에 합산하지 않았다. 선택된173출력 bbox의 evaluator IoU .737546–.838107, .5미만0: 이번 자료에서 명백한 다른 가까운 bbox 선택 증거는 없지만 actor 정답이 Radar에 있는 것은 아니다. 공식선택0은 유지한다.

방향별 실측 episode front6/left28, 간헐 복귀 front5/left27. 이를 영속 대상 재식별 PASS라고 부르지 않는다. front 마지막 rear=관측8.10s/frame1561, 이후8.20–19.90s 118표본 미측정. left 마지막 rear19.20s/frame1783. 양쪽 rear없는 연속 최대7표본은19.30–19.90s/frame1785–1797(표본 timestamp span .60s; nominal coverage .70s). 그 전 양쪽 결측11.90–12.40s/frame1637–1647은6표본. 전체22개 결측 episode는 assessment에 모두 보존했다. Left 초기0–3.90s에는 rear없고 주로side만 있으며 그때front가rear를 제공했다.

동시 rear23시각의 방향간 gap차 평균.038273m/max.122442m. 이는 방향전환 전후 실제 object identity 연속성 검증이 아니다. 프레임별 기준선의rear수와 대응후실측수가 같으며, tracker가 측정 성공률을 늘렸다고 주장하지 않는다.

실패/편향 사례:
- frame1639/left 후보0 raw24: 측면11–15점이 남지만 rear1–3점/span최대.277m로 기존.30m 조건 미달. SIDE_ONLY, rear값 생성 안 함.
- frame1757/left: gap14.441569m vs 6DoF bbox rear reference14.087205m, **+0.354364m**. actual lateral.380682m. 여러 local fit은 width/route 가정 충돌, 두 fit만 통과했다. 최적화 성공과 정확성을 구분해야 한다.
- frame1797/left raw22: rear3/side13인 해는 SIDE_ROUTE_WIDTH_ASSUMPTION_CONFLICT, 다른 해는 rear span.117m 미달. 마지막 구간은 눈에 차량이 있어도 rear 측정이 없다.
- Left lateral≤.25m 30출력 MAE.100781m, >.25m 73출력 MAE.175707m. 연관은 관측됐지만 lateral만이 오차 원인이라는 인과증명은 아니다.

평가를 두 종류로 보존: 기존 yaw-only `evaluation.json`, 새 기록된 pitch/yaw/roll/local bbox로 만든 `evaluation-6dof.json`. 위 표는 후자다. GT bbox rear center를 같은 Route.project로 비교했고, mesh 표면/차체최단거리는 아니다. GT는 baseline/tracking 저장 뒤에만 평가했다.

## 비용·검사·한계

Nano402회 forward [1,3,512,512]/float32 확인. 입력384기본/모델생성384 불변. detector 처리합15.175788s, 평균37.751ms, 최댓값2.486434s(첫 cold 호출 포함). frozen raw→표면 합16.494120s; 방향별 표본평균 front28.271ms/left54.199ms, 최대247.595/258.980ms. 동일point집합 중복 제외 optimizer1638시도 중85미완료. 해당 모델을 정상해로 승격하지 않았다. causal 대응400회 합.007125s, baseline JSON.584043s, replay 전체18.102599s. 기존 이미지 분석기의 association/JPEG/IO 개별 시간은 **NOT_RECORDED**이며 새 추론을 반복해 채우지 않았다. 추론만의 시간을 전체인지 지연으로 부르지 않는다. CARLA 동시부하 freshness 보장 없음.

검사: Windows 수집경계+기존split10 PASS(실제 Town02준비→spawn 경계, single TM start/stop, progress stop, cleanup 예외, source cadence/원본 writer, default budget); WSL causal4 PASS(timestamp 순서/expiry/동일point 재사용/가까운 대안 보존/side timestamp/실제JSON). 합성 검사는 실제 인지 검증과 구분한다. 새 서버 추가/추가actual/센서변경/튜닝/commit/push/Notion0, staged0.

현재 결론B. 다음 한 가지는 **저장된 시간연속 rear/side로 차체 횡방향 위치를 별도 상태로 식별할 수 있는지 검토**하는 것이다. 명목 route 중심선 고정이 필요한지와 측면-only 동안 rear를 실제로 유지할 근거가 있는지를 확인해야 한다. 이번에 이를 구현하거나 live FOLLOW로 연결하지 않는다. 정지자료의 과거2미출력도 소급 PASS하지 않는다.

## 파일과 재개 정보

- config: `config/m3_urban_temporal_candidate.json`; runner `scripts/run_m3_urban_temporal.py`; adapter `src/autonomy/adapters/m3_urban_temporal.py`.
- 수집 seam: `m3_urban_static.py:create_pair`, `m3_split_collection.py:PairCapture` 명시적 저장예산/offset override.
- 분석: 기존 `analyze_m3_urban_static.py` → `scripts/replay_m3_urban_temporal.py` → `scripts/summarize_m3_temporal.py`; tracking `src/autonomy/m3_urban_temporal.py`.
- run root `results/m3/m3urban-20261001-temporal-surface-01`; 원본 `temporal/{front,left}/images/*.bgra`, inventory; Radar packets/ticks/sensor-configs/actors.
- 파생 영상 `analysis/temporal-front-1399.jpg`, `analysis/temporal-left-1639.jpg`, `analysis/temporal-left-1797.jpg`를 직접 시각 확인했다. 차량이 실제 보인다는 시각평가를 자동 rear식별과 혼동하지 않았다.
- `temporal-analysis/{baseline,tracking}.jsonl`, `evaluation-6dof.json`, `assessment.json`, `scenes.json`, `timeline.png`.
- `...-checks/{source-manifest,geometry,os-preflight,server-close}.json`, tests.log/track-tests.log/analysis.log/replay.log. `...-server/server-observation.json` exit0 원본.
- WSL `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`, 기존 Nano weights SHA d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d. 결과폴더는 exclusive create이므로 같은 명령 재실행 금지. 다음 actual 승인으로 이 문서의 명령/계획을 재사용하지 않는다.


---
이하 이전 당시 기록(소급 재판정 없음)

# 최신 결과 — 2026-10-01 원 Radar 가시표면 prototype: 제한된 A

저장32자세 lookup 없이 raw polar→기존sensor좌표변환→visible rear/side bounded soft_l1 fitting→조건부rear gap 구현. 대표straight6037/front+middle7855/left 전체후보에서성립하여나머지18영상한번확장.20영상/10장면/5배치/188후보,actual/추론/설치/센서변경/tracking/live/commit/push/Notion0. 공식유효구간0·확정선택0/control_valid=False유지. velocity=None.

|장면 / 유효근거 방향|후보(대상확정 아님)|raw→채택(후면/측면)|새 gap m|참조 대비 오차 m|기존 archive gap m / 상태|
|---|---|---|---|---|---|
|straight6017/front|[0, 13, 26]|53→32 (29/3)|7.342418|+0.042415|5.729385|
|straight6037/front|[0, 14]|45→35 (34/1)|7.344204|+0.044201|3.896052|
|entry6927/출력 없음|—|—|None|통계 미포함·누락 명시|근접 미설명점 + 측면만 식별|
|entry6947/left|[0]|20→14 (4/10)|11.458282|+0.071284|AMBIGUOUS|
|middle7855/left|[0]|66→49 (28/21)|7.437947|+0.055782|4.847536|
|middle7875/left|[0]|70→53 (37/16)|7.447348|+0.065183|5.232225|
|difficult8790/left|[0]|41→26 (3/23)|20.019236|+0.019251|AMBIGUOUS|
|difficult8810/출력 없음|—|—|None|통계 미포함·누락 명시|측면만 식별 / 폭·route 가정 충돌|
|exit9704/front|[0]|53→33 (28/5)|7.338633|+0.038631|5.729399|
|exit9724/front|[0, 21]|45→35 (34/1)|7.343226|+0.043225|3.896066|

8/10장면 임시수치,2미출력(entry6927/difficult8810).12후보수치/176없음(171지원<6+5모델미식별).8장면bias/MAE+.0474965m,max과대/abs+.0712842m,min+.0192506,과소0.未출력2개는이통계제외를명시.기존/새둘다수치인6장면MAE2.438946→.048240m.중복bbox독립증거아님/GT-best선택0.기존archive/FAIL/공식0결과는보존.

핵심가정:rear plane은원점에서보이는면을측정하되rear-center는그면과명목route중심선교차. 이는rear센터실측/기존차체중심±.25와동등하지않음;곡선offset오차미전파.폭2.2/길이5.5는최대선분domain이지측정치아님.면별2점+span.30m의진단식별/총support6,미보정.15m잔차,headingroute±10°.3angle×2depthseed(두번째heading warm-start),max_nfev120/시도,300점상한.72고유local시도중6미완료,전역성없음.가시성은flattened ray first intersection,actual3Dmesh/pitch/roll미확인.같은면fit이같은actor임을증명하지않음.

실패:entry6927 rear해는가까운미설명IDs30/102/130/133때문에보류,나머지는side만. difficult8810 rear해는side-route폭가정충돌,나머지는side만. difficult8790c8/41은surface지원1–5로미출력,전체c0만rear3/side23조건부값.잘못된near값을‘보수적안전’이라부르지않음.原候補/제외ID/잔차/경쟁해/jacobian모두저장.

비용raw→관측 .765346s/20영상;fit후보 min/median/max .029606/.048658/.137221s,JSON합.551946s/PNG2개.068148s별도.파일parsing/evaluator제외.실시간freshness보장아님.신규WSL13검사PASS(.850s,exit0);front90/Radar30/1500·생산기본불변. staged0,원본/unrelated유지.요약cp9492오류는UTF-8수정으로해결/수식fitting재실행0. CARLA설치metadata0.9.16와공식Radar.cpp확인;Client/RPC0.

자료: docs/M3_URBAN_SURFACE_2026-10-01.md, src/autonomy/m3_urban_surface.py, scripts/replay_m3_urban_surface.py. results/m3/urban-surface-core-20261001 및 urban-surface-full-20261001/{observations,evaluation,summary,source-summary}.json/|장면 / 유효근거 방향|후보(대상확정 아님)|raw→채택(후면/측면)|새 gap m|참조 대비 오차 m|기존 archive gap m / 상태|
|---|---|---|---|---|---|
|straight6017/front|[0, 13, 26]|53→32 (29/3)|7.342418|+0.042415|5.729385|
|straight6037/front|[0, 14]|45→35 (34/1)|7.344204|+0.044201|3.896052|
|entry6927/출력 없음|—|—|None|통계 미포함·누락 명시|근접 미설명점 + 측면만 식별|
|entry6947/left|[0]|20→14 (4/10)|11.458282|+0.071284|AMBIGUOUS|
|middle7855/left|[0]|66→49 (28/21)|7.437947|+0.055782|4.847536|
|middle7875/left|[0]|70→53 (37/16)|7.447348|+0.065183|5.232225|
|difficult8790/left|[0]|41→26 (3/23)|20.019236|+0.019251|AMBIGUOUS|
|difficult8810/출력 없음|—|—|None|통계 미포함·누락 명시|측면만 식별 / 폭·route 가정 충돌|
|exit9704/front|[0]|53→33 (28/5)|7.338633|+0.038631|5.729399|
|exit9724/front|[0, 21]|45→35 (34/1)|7.343226|+0.043225|3.896066|.md/tests-final.log. 原split-static-02센서자료그대로. middle7855-surface.png·straight6037-surface.png는GT없는파생도식,앞의것직접확인.

다음필요정보하나:시간연속의같은rear/side 대응.근접잔여점의대상관계와side만보일때rear유지근거를검증할수있어야함.현재정지자료결과로tracking/live FOLLOW를승인하지않음.이번작업은완료했고후속수집/구현은시작하지않고대기.과거server exit0미충족/두신호binding세션제한도그대로.

추가 source guard 확인: 저장188후보 전부 sensor ID/source/frame과 재구성world좌표 동일 PASS(source-guard-verification.json), fitting 재호출0. 첫 확인은 결과폴더 inspect.py가 Python 표준 inspect를가려 import실패했으며, 같은검사를 Python -I로실행해해결했다. 이진단도구오류는센서/표면모델실패가아니며actual0.

---

# 최신 결과 — 2026-10-01 영상 결합 임시 관측 / 결론 B

저장20영상/10장면/5배치,전체188후보에서 자동 watershed 기본mask+고정seed4변화와 Radar 공통자세 archive를 결합했다. CARLA/모델추론/설치/센서변경/live/commit/push/Notion0. 공식 유효구간0·확정선택0 유지, 모든 임시출력 control_valid=False/velocity None/REAR_NOT_IDENTIFIED.

32개 저장자세(17후보) 전부 평가했지만 과거 feasible35,740개 전체는 저장되지 않았다. 미저장 자세/연속영역/부분집합 미해결. 새로운 격자생성0. source identity/point IDs 유지, GT는 출력저장 후 evaluator만.

후보ON 출력14/미결정3/없음171; 영상ON7/3/10. 같은장면 반대방향은합산하지 않는다. sensor-only 대상 확정0. 아래는 실제 자동 archive대표이며 제어선택이 아니다.

|배치/source/방향|자동 대표 후보|영상OFF → ON 임시gap(m)|GT rear-gap 참조(m)|ON 오차(m)|경쟁/미결정|
|---|---|---|---|---|---|
|straight/6017/front|c0:p0|5.729385 → 5.729385|7.300002|-1.570617|c0:p0=5.729/Δscore0.0000; c13:p0=5.729/Δscore0.0000; c26:p0=5.729/Δscore0.0000; c0:p1=7.471/Δscore0.2578; c13:p1=7.471/Δscore0.2578; c26:p1=7.471/Δscore0.2578|
|entry/6927/left|c0:p0|9.559763 → 미결정|11.386998|미결정|c0:p0=9.560/Δscore0.0000; c0:p1=11.701/Δscore0.0229|
|middle/7855/left|c0:p0|4.847536 → 4.847536|7.382165|-2.534630|c0:p0=4.848/Δscore0.0000; c0:p1=7.612/Δscore0.0559|
|difficult/8790/left|c0:p1|미결정 → 미결정|19.999985|미결정|c0:p1=20.242/Δscore0.0000; c0:p0=18.689/Δscore0.0010; c8:p1=20.278/Δscore0.0774; c41:p1=20.278/Δscore0.0965; c41:p0=15.415/Δscore0.6310; c8:p0=15.415/Δscore0.7125|
|straight/6037/front|c0:p0|3.896052 → 3.896052|7.300002|-3.403951|c0:p0=3.896/Δscore0.0000; c14:p0=3.896/Δscore0.0000; c0:p1=7.515/Δscore0.1728; c14:p1=7.515/Δscore0.1728|
|entry/6947/left|c0:p1|9.128904 → 미결정|11.386998|미결정|c0:p1=11.701/Δscore0.0000; c0:p0=9.129/Δscore0.0430|
|middle/7875/left|c0:p0|5.232225 → 5.232225|7.382165|-2.149940|c0:p0=5.232/Δscore0.0000; c0:p1=7.628/Δscore0.2409|
|difficult/8810/left|c0:p0|20.202730 → 20.202730|19.999985|0.202744|c0:p0=20.203/Δscore0.0000; c11:p0=20.203/Δscore0.0000|
|exit/9704/front|c0:p0|5.729399 → 5.729399|7.300001|-1.570602|c0:p0=5.729/Δscore0.0000; c0:p1=7.471/Δscore0.2148|
|exit/9724/front|c0:p0|3.896066 → 3.896066|7.300001|-3.403935|c0:p0=3.896/Δscore0.0000; c21:p0=3.896/Δscore0.0000; c0:p1=7.515/Δscore0.1768; c21:p1=7.515/Δscore0.1768|

핵심: difficult8790 c41 gap15.414944→20.277861, error−4.585041→+.277875; c8도같은遠pose 지지(score margin .635127). donor0 공유라 독립증거아님. 전체source는 c0 18.688554/20.241891 점수차.001016로 미결정. entry6927/6947도 영상ON 미결정, middle7855는−2.534630m, straight6037/exit9724는 약−3.40395m 오류가남음. 동일 양쪽출력13후보 MAE2.274871→1.943551m(중복bbox포함,독립scene통계아님); ON최대abs3.403951m/과대+.277875m.

mask136donor 중43영향보류,17witness후보 seed minIoU.994746, 대표순위변화0. 안정mask가 정확gap은 아님. 규칙: residual/.15 + quality×mean(미포함비+좌우관측경계차이)/2, 8높이/폭/지면 끝값과5seed 평균, tie.05 사전고정/GT조정0. nuisance 범위겹침·mesh/가림·미보정.15오차 유지. 큰상자빈공간은벌점없음, 좌우정합soft penalty만. 가까운 별도후보는보존/identity확정안함.

비용합: mask읽기+추가민감도6.379s / 투영점수1.685s / PNG·영상별JSON12.664s; source조립.000339s. 기존mask추출·pose생성(.103–1.283s/후보)·최종aggregate저장비용별도. end-to-end/live보장아님. 관련고유15검사PASS(최종신규9 tests.log), staged0. 정상종료 receipt 재시험0; split-static-02 exit0미충족그대로.

신규파일: src/autonomy/m3_image_observation.py, scripts/replay_m3_image_observation.py, scripts/summarize_m3_image_observation.py, tests/test_m3_image_observation.py. 기존 extract에 default0 seed_offset만추가. 상세 docs/M3_URBAN_IMAGE_OBSERVATION_2026-10-01.md. 실제표/출력 results/m3/urban-image-observation-20261001/; 대표 mask difficult-8790-left-d0-seed0.png, 대표실패 overlay middle-7855-left-c0-representative.png(직접시각확인,선택에는사용안함). 원RGB는 기존 urban-image-probe(-full)-20261001 및 split-static-02 원본 유지.

**다음 결정: 차량 후면/방향의 영상 대응 정보 하나가 필요.** 정지사진 mask threshold/point-only격자 반복으로 돌아가지 않는다. 이번에 그기능구현/추가actual하지 않았고 대기한다. 기존 성공범위, 두신호static actor33/44의세션한정성, 과거FAIL 보존.

---

# 최신: 자동영상영역 prototype 완료 — 제한된 A / gap·rear 미확정

# 자동 RGB 영역·저장 자세 평가 — 2026-10-01

**A — 자동 영상 정보가 특정 가설 구분에 실제 도움. 보장구간/후면 식별/live FOLLOW 준비 완료 아님.** 공식 유효구간0·sensor-only확정선택0, 기존외곽·수치gap범위 그대로 유지. actual/새센서/모델추론/격자재탐색/학습/다운로드/Controller/live/commit/push/Notion0.

## 사람이 확인한 원본과 알고리즘 입력 분리

straight6017/front,entry6927/left,middle7855/left,difficult8790/left의 전체원본PNG를 직접 열었다. 사람시각평가: 모두전체차체가frame안에있고straight는후면,entry/middle은후측면,difficult는작은후측면이다. 차체와직접겹치는다른차량은보이지않지만차량/나무그림자,밝은도로,연석/담장배경이있다. difficult는후면픽셀이적다. 이것은수동진단이지자동후면관측이아니다. 수동mask/GTbbox/후면점입력0.

자동입력은원RGB와저장된전체적격detector후보35개(대표4장),이후188개(20장),저장point identity·공통자세만이다. GT-best선택0/GT입력0. 원source/frame/time과sensor별intrinsic/extrinsic보존. 첫4개는개발자료로독립holdout아님. 유용성이확인된후같은방법으로나머지16장에1회적용했고첫4개추출결과는재사용했다.20영상/10동일frame scene/5배치다.

## 도구·한 가지 추출법

기존WSL perception환경과Windows client환경에는cv2/OpenCV가없었다(ModuleNotFoundError). 새설치대신기존SciPy1.15.3 ndimage.watershed_ift 사용. RGB Sobel gradient를고정스케일로uint8변환,detector 기반중앙ellipse를foreground seed,ROI2pixel테두리를background seed로초기화했다. Radar점seed0,모델변경0,frame별threshold조정0.

부분bbox의90%이상을포함하는기존적격bbox중가장큰것을문맥donor로사용하고각축max(8px,15%)만큼여유를둔다. 중앙ellipse반경은donor가로/세로의5%. 이는가까운물체들을합치는규칙이아니며identity_proven=False다. 문맥bbox가다른물체를포함할가능성은남는다. 원영상좌표로mask/경계를복원하고ROI잘림을따로기록했다. 영역비율<1%는EXTRACTION_COLLAPSED,>85%는BACKGROUND_LEAK_SUSPECT라는진단값이며검증된품질threshold아님.

전체188후보/중복ROI재사용후136추출: REGION_CANDIDATE_UNVERIFIED120,EXTRACTION_COLLAPSED16. ROI잘림14. 120개가차량정답mask라는뜻아님. 대표차량영역은자동으로차체대부분을포함했지만,사람검토에서straight연석/도로경계일부혼입,entry/middle 창문·지붕/바퀴일부누락,difficult작은윤곽누락이보였다. 자동상태가후보라고해도이한계를함께보존한다. 모든결과 REAR_NOT_IDENTIFIED,occlusion UNKNOWN.

## 자세 비교의 의미와 새 진단 가정

z=0 footprint와mask IoU를비교하지않는다. 저장된실행가능공통자세의3D직육면체8꼭짓점을해당camera로투영하고그convex hull 안에 **자동mask픽셀이얼마나포함되는지** 계산한다. mask가상자안에있기만하면상자빈공간·지붕형태차이는벌점주지않는다. silhouette IoU/실제mesh정답/불가능증명아님.

기존폭2.2m는실측값이아니다. 각저장pose·길이·동일point residual에서가능한최소폭을유도하고그폭/2.2m두끝값을비교했다. 새진단높이범위1.2–2.2m,도로면z=0±.15m를명시했으며GT에서가져오지않았다. 저장camera pose는yaw-only이고pitch/roll미확인이다. 두높이×두도로면×두가능폭=8끝값민감도검사이며연속범위전부를증명하지않는다. 높이·도로면가정을넘는실제조건은미평가다. 가려져서mask에없는픽셀은벌점주지않지만mask오분류를해결하는occlusion모델은없다.

## 핵심A — difficult8790 후보8

자동mask3346pixels,donor0. 같은seed/방법의결과로:

|저장자세 gap|mask coverage 끝값 범위|폭2.2/높이2.2/z+.15에서누락|누락pixel범위|
|---|---|---|---|
|15.414944m|30.155–41.482%|1958px|x606–688,y390–422|
|20.277861m|74.836–98.984%|34px|x745–749,y398–409|

동일민감도조합에서먼자세점수가44.680–58.099 percentage points높았다. 대표큰상자조합차이57.501pp. 관측차체의영상왼쪽영역을가까운자세가대량놓치며먼자세는대부분포함한다. 끝값조합에서순위역전없음. 하지만mask/높이/도로면/가림가정밖에서도확정불가능이라고판정하지않았다. 나머지미탐색pose제거0,간격범위축소0. 실제수치탐색/후면식별문제는별개다.

## 핵심B — 전체bbox와부분bbox

difficult8790 후보8의원bbox point10개는후보0의41개와10/10동일ID를공유한다. 두bbox는포함관계이고자동ROI donor0을공유하며20.278m자세가자동차체영역과더잘맞는다. 이는같은차체의일부검출이라는설명을지지한다. 그러나mask동일성은donor재사용으로만들어진것이므로독립증거가아니다. point공유도동일actor증명이아니고근접별도물체가능성을강제로없애지않는다. live중복합치기/selector정책변경0.

## 전체 결과표

아래는sensor-only원index순첫후보를대표로표시한것이며GT-best/확정선택이아니다. 모든후보의추출상태/초기화/score/시간은all-candidates.csv와records.json에있다. 자동area는그림자/배경을포함할수있다.

|source/direction|후보/ROI donor|자동영역 px / 잘림|저장자세 gap→coverage 범위|gap변경|
|---|---|---|---|---|
|straight6017/front|0/13|11520 / False|5.729m→67.9–100.0%; 7.471m→73.5–100.0%|없음|
|entry6927/left|0/0|12309 / False|9.560m→74.1–97.9%; 11.701m→79.6–100.0%|없음|
|middle7855/left|0/0|14509 / False|4.848m→69.2–93.8%; 7.612m→80.6–100.0%|없음|
|difficult8790/left|0/0|3346 / False|18.689m→77.6–100.0%; 20.242m→85.4–100.0%|없음|
|straight6037/front|0/14|11536 / False|3.896m→58.7–100.0%; 7.515m→76.8–99.9%|없음|
|straight6017/left|0/0|1010 / True|지원 자세 없음|없음|
|straight6037/left|0/15|570 / True|지원 자세 없음|없음|
|entry6927/front|0/0|8831 / False|지원 자세 없음|없음|
|entry6947/front|0/0|10208 / False|지원 자세 없음|없음|
|entry6947/left|0/0|12313 / False|9.129m→70.1–94.8%; 11.701m→79.6–100.0%|없음|
|middle7855/front|0/0|5191 / True|지원 자세 없음|없음|
|middle7875/front|0/0|5426 / True|지원 자세 없음|없음|
|middle7875/left|0/0|12999 / False|5.232m→77.0–95.7%; 7.628m→86.4–100.0%|없음|
|difficult8790/front|0/0|4420 / True|지원 자세 없음|없음|
|difficult8810/front|0/0|4364 / True|지원 자세 없음|없음|
|difficult8810/left|0/11|4544 / False|20.203m→65.2–100.0%; 20.203m→65.2–100.0%|없음|
|exit9704/front|0/0|11835 / False|5.729m→66.1–100.0%; 7.471m→73.0–100.0%|없음|
|exit9724/front|0/21|11868 / False|3.896m→57.1–100.0%; 7.515m→74.3–99.9%|없음|
|exit9704/left|0/0|2011 / True|지원 자세 없음|없음|
|exit9724/left|0/17|855 / True|지원 자세 없음|없음|

straight/entry/middle의많은자세coverage범위는겹친다. 모든거리모호성이해결됐다고하지않는다. difficult8810의기존1개격자해20.202730m는coverage가좋아도정확단일해/폭0보장으로승격하지않았다. 후면자동식별0,공식유효구간0/확정선택0유지.

## 시간·검사

원RGB1280×720 기준실제1회처리. ROI시간 min/median/max .006/.027/.082ms,unique영역추출5.363/6.955/15.020ms. 저장두자세의8조합평가+overlay/PNG저장은535.803/594.042/628.968ms/candidate. **마지막시간에는artifact IO가포함돼있으며순수투영계산시간은별도NOT_RECORDED**다. 수치pose search는다시하지않았고,기존.103–1.283초검색을live매관측구조로연결하지않았다. 별도benchmark/전체성능시험없고livefreshness보장아님.

기존WSL에서새경계6/6 PASS:부분bbox문맥/identity비확정,ROI잘림·원좌표복원,방향별투영/intrinsics,상자빈공간비벌점·빈mask미평가,가능폭계산,실제JSON writer/재로딩·GT없는입력. 테스트로그는대표4장결과폴더tests.log. 새모듈m3_image_region.py와probe/render경로만추가했으며기존센서·정책·제어불변.

## 다음판단·보존

결론A는특정저장자세의분석용순위구분에한정된다. 다음필요기능한가지는 **자동영역의부분누락·배경혼입을판단하는품질/신뢰도표현**이다. 검증되지않은mask를즉시hardgate로바꾸지않는다. 후면방향이나제어gap을측정했다고하지않으며point-only격자정밀화로돌아가지않는다.

대표원본/자동mask/region overlay/pose비교이미지: results/m3/urban-image-probe-20261001/. 예 difficult-8790-left-original.png, difficult-8790-left-donor0-mask.png, difficult-8790-left-donor0-region.png, difficult-8790-c8-pose0.png 및pose1.png. 원본4장과대표자동영역overlay4장,핵심후보8의두가설비교이미지를직접열어확인했으며시각검토와자동계산을구분했다. 후속16장자료/전체기록은 results/m3/urban-image-probe-full-20261001/. 원본raw/기존외곽/pose기록/성공설정/unrelated불변,기존serverexit0미충족보존. commit/push/Notion0,staged0.


---

# 최신: 공통 자세 비교 완료 / 보장구간0·확정선택0 유지

# 공통 차체 자세 계산 비교 — 2026-10-01

**기존 외곽 근사의 과대포함 확인 + 평면 포함 모델의 실제 모호성 확인. 전역 경계는 미확정.** 기존 유효구간0/sensor-only 확정선택0 유지. actual/모델추론/tracking/속도추정/live FOLLOW/Controller수정/commit/push/Notion 모두0.

## 고정 범위와 방법

원본188후보/20영상/10동일frame scene/5배치를 유지했다. 먼저 straight6017/front,entry6927/left,middle7855/left,difficult8790/left의 전체35후보를 계산했다. 독립holdout이 아닌 개발자료다. 근사 과대포함 근거가 있어 같은 방법으로 나머지16영상만1회 확장했고 대표4개 결과는 재계산하지 않고 가져왔다.

기존 policy hash 불변: 길이4–5.5m,폭≤2.2m,경로 중심이탈≤.25m,heading±10°,point+pose 평면오차≤.15m(미보정),corridor/support6/class/confidence 유지. 고정 탐색 하나: 기존cell midpoint × lateral5(간격.125m) × heading9(2.5°) × 길이7(.25m). cell간격≤.25m. 후보당50000자세/10초 상한. width는2.2m로만 검사: 포함모델에서 폭증가는 가능성을 추가하며 rear center를 바꾸지 않으므로 더좁은폭만으로 생기는 새rear해는없다. 폭을실측했다는뜻아님.

하나의공통center/heading/length/width에 대해 모든점의 **직사각형까지 유클리드거리≤.15m**를 동시에 확인했다. 점마다별도차체pose를주지않았다. 측정오차는각점의bounded discrepancy로 취급하며 공통오차통계는없다. 박스표면/정확한이미지silhouette 제약은추가하지않았다. 동일actor반사증명아님.

rear center=center−L/2·heading을 직접계산하고 기존 global unique_projection의 동일polyline최근접s로투영했다. 기존Route.project의 국소hint탐색을새branch선택수단으로사용하지않고기존ambiguity/endpoint검사를보존했다. GT는계산이끝난뒤평가만한다.

## A/B/C 해석

A는기존외곽구간(ego위치오차포함). B는공통자세witness가발견된center cell에한해기존rear disk구간의합집합외곽을낸 **진단값**이다. B는미탐색cell이불가능하다고증명한구간이아니다. C는직접rear투영의찾은최소/최대이며명목sensor ego front기준이다. 별도 numerical_plus_ego_outer_m에는기존ego오차외곽을더했다. 아래 C와 A의폭차이를disk근사제거만의정확한기여도로분해하지않는다. 격자누락·ego오차범위차이도있다.

모든연속격자사이/길이·heading·offset사이영역과support부분집합은미탐색이다. 기존maximal집합에서해가없어도어떤support6부분집합도불가능하다고판정하지않는다. 기존A외곽과source/point IDs/후보별bbox를그대로보존한다. 큰먼점군때문에작은가까운가설을삭제하지않는다.

## 결과

17후보에서가능자세발견(동일기하중복재사용후12계산),총91665자세검사/35740가능자세. 후보당.103–1.283초,예산초과0,정해둔격자미방문0. 그러나연속영역/부분집합은미해결이며전역성없음. 171후보는원support부족/기존무효조건으로수치범위없음.

|source/candidate|A 외곽|B 공통자세 cell의 disk|C 직접투영 탐색범위|C 폭|가능/검사|참조|시간 s|
|---|---|---|---|---|---|---|---|
|straight6017/front/0|2.293–11.577|3.126–10.744|5.729–7.471|1.742|1670/6615|7.300|0.489|
|straight6017/front/13|2.293–11.577|3.126–10.744|5.729–7.471|1.742|1670/6615|7.300|0.489|
|straight6017/front/26|2.293–11.577|3.126–10.744|5.729–7.471|1.742|1670/6615|7.300|0.489|
|entry6927/left/0|5.862–15.934|6.758–15.031|9.560–11.701|2.141|1208/5670|11.387|0.257|
|middle7855/left/0|0.795–11.945|1.868–11.172|4.848–7.612|2.765|2431/7560|7.382|0.681|
|difficult8790/left/0|15.214–24.217|16.088–23.551|18.689–20.242|1.553|1082/5985|20.000|0.363|
|difficult8790/left/8|11.847–24.384|12.688–23.551|15.415–20.278|4.863|6609/11340|20.000|0.988|
|difficult8790/left/41|11.847–24.384|12.688–23.551|15.415–20.278|4.863|6766/11340|20.000|0.956|
|straight6037/front/0|0.626–11.577|1.293–10.744|3.896–7.515|3.619|5192/9765|7.300|1.283|
|straight6037/front/14|0.626–11.577|1.293–10.744|3.896–7.515|3.619|5192/9765|7.300|1.283|
|entry6947/left/0|5.199–15.934|6.279–15.031|9.129–11.701|2.572|1913/6615|11.387|0.391|
|middle7875/left/0|1.256–11.945|2.248–11.172|5.232–7.628|2.395|2007/6930|7.382|0.685|
|difficult8810/left/0|16.760–24.384|17.597–23.551|20.203–20.203|0.000|1/3465|20.000|0.103|
|difficult8810/left/11|16.760–24.384|17.597–23.551|20.203–20.203|0.000|1/3465|20.000|0.103|
|exit9704/front/0|2.293–11.577|3.126–10.744|5.729–7.471|1.742|1669/6615|7.300|0.527|
|exit9724/front/0|0.626–11.577|1.293–10.744|3.896–7.515|3.619|5192/9765|7.300|1.200|
|exit9724/front/21|0.626–11.577|1.293–10.744|3.896–7.515|3.619|5192/9765|7.300|1.200|

표의가능횟수는격자점개수이고확률/독립표본수가아니다. 중복기하재사용후합계만상기총량에포함했다. 188개전체표는 results/m3/urban-common-pose-full-20261001/TABLE.md,상세잔차/identity/대안/시간/예산은records.json. 기존수집원본은수정하지않았다.

## 실제로 남는 모호성과 수치 실패

다음두공통자세는difficult8790 후보8의동일9개지지점을모두설명한다. gap차이4.862916m가실제로존재한다. 이것은평면포함모델의모호성근거이지두배치가동일RGB/mesh반사를만든다는증명이아니다.

|source/candidate|center x,y|offset|yaw rad|L/W|최대 잔차|rear gap|
|---|---|---|---|---|---|---|
|difficult8790/8|42.153391,-196.386178|0.250|-1.840572|5.5/2.2|0.103083|15.414944|
|difficult8790/8|42.100979,-200.718037|0.250|-1.745245|4.75/2.2|0.114747|20.277861|

각자세의모든point별local좌표/잔차와rear세계좌표가저장됐다. 대표4개에원본RGB의파생PNG를만들었고원본변경0. magenta/cyan은두자세의z=0지면footprint,노랑은원detector bbox다. fitted silhouette나실제3D차체높이판정이아니다. difficult8790에서부분bbox는차량후면일부만포함하며,점포함만으로허용된가까운차체가설은영상전체차체윤곽과다를수있음을보여준다.

**difficult8810 후보0/11은같은기하에서가능격자자세1개뿐**,C=[20.202730,20.202730]m. yaw-only근사참조19.999985m를포함하지않고하한이.202744m크다. 폭0의정확한해가아니라분해능/모델로아직범위를구분하지못한Case C다. 추가세분화하지않았다. 명목C참조포함15/17,ego오차외곽을붙인진단17/17. 이를구간보장/정확도로승격하지않는다. pitch/roll/mesh오차미정량한계유지.

## 후보 선택과scene 단위

공식인증구간0/확정선택0유지. 수치범위+ego오차를마치구간처럼넣어보는 **what-if만** 기존strict selector에적용하면SELECTED5/AMBIGUOUS5/INVALID10. 선택정책완화0,live입력0. 5개선택은entry2,middle2,exit9704 하나이고이것을검증된sensor-only선택5로세지않는다. 중복bbox나서로다른point집합의중첩을같은물체로합치지않았다.

20영상중10영상에witness가있고,10동일frame scene모두최소한한방향에는witness가있다. 반대방향10개무효를10scene전체관측실패라고하지않는다. 반대로공식valid입력은아직모든scene에서미확보다. 양쪽Radar합산0.

## 검사와보존

기존WSL환경에서신규7+관련점군15=**22/22 PASS**,exit0. 독립직선해석,L자회전rear투영,점별가능하지만공통상자불가,4m간격차두실행가능자세,예산1회강제중단·외곽보존,작은가까운지지보존,corner유클리드잔차,기존writer/default를검사했다. 첫실행은테스트의3.9999999999999982==4 엄격비교하나실패;assertAlmostEqual로바로잡고통과. 계산정책/물리오차tolerance변경0. 이검사는실제인지성능PASS가아니다.

실행도구: src/autonomy/m3_urban_pose_search.py, scripts/compare_m3_urban_poses.py, config/m3_urban_pose_search.json, tests/test_m3_urban_pose_search.py, 파생표시 scripts/render_m3_urban_pose_comparison.py. 기존point정책/계산/replay hash불변확인. 전체suite/재추론/새actual/대용량재감사없음. 원본exit0미충족유지;이분석을위해서버종료확인을재실행하지않았다.

## 다음정보 하나

같은가정의더정확한계산으로줄일부분은확실히있으나,작은부분bbox에서도4.863m차공통자세가실제로남으므로무한격자세분화만으로해결되지않는다. 다음에필요한정보는 **영상에서관측되는전체차체윤곽과가시후면의위치 대응** 하나다. bbox가정확한silhouette이라고조용히가정하지말고별도관측/모델로확인해야한다. 이번에는이정보추출·추적·제어를구현하지않는다. 일반적인더정밀한구간계산을다음과제로남기지않는다.


---

# 2026-10-01 점군·조건부 간격 replay 완료 — B / 제어에 너무 불확실

main6cc37db18153d567f232840220f7b2f2a9b4cacc, staged0, commit/push/Notion0. 추가actual0/모델추론0/센서변경0/live FOLLOW0. split-static-01 FAIL 및02수집완료·서버exit−1073741510(exit0미충족)그대로. 아래과거next-action은현재승인이아니다.

이번 실제 구현·고정목록·가정·실패사례·표·다음결정을 상세보고서와 동일하게 아래에 남긴다. 원본188후보 전체를 계산했으며 GT-best는 사후진단용이다. 조건부계산이 가능해도 sensor-only 확정선택0/20,유효구간0이라는 결론을 생략하지 않는다.

# 도시주행 점군 선별·조건부 간격구간 — 2026-10-01

**결론 B: 계산은 가능하지만 제어에 너무 불확실.** 실제 계산/replay 완료. 추가 CARLA actual0, 모델추론0, 센서변경0, live FOLLOW 연결0, commit/push/Notion0. 기존 split-static-01 FAIL, split-static-02 수집완료 및 서버 exit−1073741510(exit0 미충족)을 그대로 보존한다.

## 입력·기존 분기

저장 analysis/samples.jsonl에는 detector 전체출력과 각 적격 bbox의 raw point ID/값/ego좌표가 있다. eligible index 집합과 support 계산 후보 집합의 동일성을 검사했다. GT-best만 남은 자료가 아니다. 정상20 images=5배치×2시각×2방향, 동일-frame scene10개/독립배치5개. Startup10개는 plan.json에 제외목록으로 기록했다. 188개 vehicle/confidence≥.10 후보를 전부 처리했다. raw.05/class mapping/support6 불변.

각 방향 raw Radar packet/frame/time과 저장 point를 자기 센서 extrinsic으로 재구성하여 비교했다. front/left support 합산0. 센서 기반 ego pose만 사용하고 모든후보 계산과 sensor-only 선택 이후 GT평가를 추가했다. 현재시각으로 timestamp를 갱신하지 않았다.

기존 surface()는 모든 bbox점에 unique_projection을 호출하며 한 점이라도 corridor 밖이면 후보 전체를 즉시 거부한다. 전역 최근접 거리>2m, endpoint clipping, 떨어진 branch의 근접 tie를 각각 검사한다. 그 뒤 support6/positive progress/5.5m extent를 확인한다. 기존 baseline188개: SURFACE_NOT_REAR8 / SUPPORT_BELOW_6 156 / OUTSIDE_ROUTE_CORRIDOR24. 저장 dict와 완전일치 assert PASS. 원본 INVALID는 수정하지 않았다. replay에는 최초실패 이후 점까지 projection s/lateral/distance/segment/unclipped_u/reason과 원ID/world좌표를 남겼다.

## 선택한 한 가지 구현과 가정

도시 분석 전용 m3_urban_points.py: **경로를 따라 놓인 차체 외곽 가설(point-envelope)**. config/m3_urban_point_selection.json의 기준은 GT오차 replay 전에 고정했다.

- 물리차체 길이4.0–5.5m, 폭≤2.2m의 제한된 sedan prior.
- 중심의 경로 이탈≤.25m, heading은 해당 route tangent±10°.
- point+sensor-pose 평면오차≤.15m라는 미보정 가정. 검증된 센서 정확도 아님.
- center cell≤.25m, 각 cell은 한 route segment 안. corridor half-width2m/support6 유지.
- cell 위치/heading 가능성을 포함하도록 rectangle을 팽창시킨 바깥 근사로 호환점 집합을 만든다. 측면점을 rear가 아니라는 이유로 버리지 않는다.
- 최대support 하나 대신 서로 포함되지 않는 maximal 집합 모두를 보존. 여러 support6 집합이면 MULTIPLE_BODY_HYPOTHESES. 작은 가까운 잔여점이면 UNRESOLVED_NEARER_SUPPORT. 먼 소수점도 별도가설/제거이유/원ID 보존.
- bbox 후보 선택은 가장가까운 유효구간이 다른구간과 엄격히 분리될 때만 허용. overlapping intervals/해결되지 않은 후보/다른bbox의 가까운 support5를 무시하고 먼 후보를 고르지 않는다. GT IoU나 최대support/추가confidence 순위 없음.

바깥 rectangle 호환은 **정확한 한 차체 pose가 모든점을 설명한다는 충분조건이 아니다**. 평면 필요조건만 검사하고 z는 finite만 검사한다. 위치·회전 상관을 풀지 않아 가능성을 과대포함한다. 동일 actor 반사 증명도 아니다. corridor 밖점 제거는 현재경로 support 제외이며 주변장애물 없음 판정이 아니다. 잘못된 branch/endpoint는 filter로 숨기지 않고 거부한다.

## 거리 정의·구간 계산

surface clearance=P10(반사점 path s−sensor ego 앞범퍼중심 path s). rear gap/차체 최단거리와 다르다. interval 대상은 **앞차 뒷범퍼중심의 경로 투영 s−ego 앞범퍼중심의 경로 투영 s**다. 차체전체 점유span이나 최단차체거리로 주장하지 않는다. gap_m=None, velocity=UNOBSERVABLE/None, follow_ready=False.

기존5.5m를 곡선 arc-length 상한으로 쓰지 않았다. 이번5.5는 물리길이 상한이다. 각center cell·길이·heading·offset·오차가 허용하는 rear-center 위치를 disk로 바깥감싼다. p의 route거리가 d이고 q가 p의 반경r 안이면 q의 최근접 route점은 p에서 d+2r 이내라는 삼각부등식으로 route 선분-원 교차를 계산한다. 곡률 cosine 나눗셈이나 전방X 이름변경이 아니다. 여러 route branch/endpoint 가능성이 남으면 거부한다.

모든 가능한 cell의 rear 구간은 합집합외곽으로 남기고 ego front오차도 구간으로 뺀다. 대안가설을 교집합해 좁히지 않는다. 분석용 유용성 기준은 폭≤5.5m(최대차체길이 하나)로 사전고정했다. production/safety threshold가 아니며 GT결과에 맞춰 좁히지 않았다.

## 전체 결과

- Sensor-only 확정선택0/20: AMBIGUOUS10, INVALID10. valid absence로 표현하지 않는다.
- 188후보 중 support부족171, 계산구간17은 모두 INTERVAL_TOO_WIDE. 유효구간0.
- corridor-only 진단: SURFACE_NOT_REAR15 / SUPPORT_BELOW_6 171 / MIXED_SUPPORT_EXTENT2. corridor통과를 단일차체증명으로 부르지 않는다.
- 제거기록41회는 모두 OUTSIDE_ROUTE_CORRIDOR. 중복bbox의 동일point가 포함돼 고유물리점41개라는 뜻이 아니다. **이번 실제자료에서 새차체검사가 corridor 내부점을 추가제거한 사례는 없다.** 안쪽 먼배경·작은가까운점군의 위험경계는 합성검증만 했다.
- 외곽구간17/17이 근사참조 포함, lower>reference0. 그러나 폭7.623527–12.536564m, 하한보수성3.239677–8.152713m. 무효구간의 포함률이지 selector 성공률이 아니다.
- difficult8790의 낮은IoU bbox index8/41(.168/.149)도 support9/8로 남고 [11.847,24.384]m를 만든다. 부분bbox 대안문제 미해결. 확정선택0이므로 실제 false-near/먼배경 선택0이나 올바른선택 성공도0.
- 직선/진출도 더넓어졌다: straight6017 기존[5.887,7.304]→새[2.293,11.577]m. 공용직선코드는 불변이며 새처리가 더좋다고 주장하지 않는다.

아래 support/interval은 **GT-best 사후진단 열**이다. sensor-only selection은 별도이며 전부 미확정. 모든188후보의 상세표는 all-candidates.csv, 원점·가설은 replay.jsonl이다.

|setup/frame/direction|sensor-only selection|GT-best diagnostic only|support raw→adopted|baseline|new reason|interval m|reference / contains|
|---|---|---|---|---|---|---|---|
|straight/6017/front|AMBIGUOUS:None|13|53→53|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[2.293, 11.577]|7.300 / True|
|straight/6037/front|AMBIGUOUS:None|14|45→45|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[0.626, 11.577]|7.300 / True|
|straight/6017/left|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|
|straight/6037/left|INVALID:None|15|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|
|entry/6927/front|INVALID:None|0|4→0|OUTSIDE_ROUTE_CORRIDOR|SUPPORT_BELOW_6|-|11.387 / None|
|entry/6947/front|INVALID:None|0|4→0|OUTSIDE_ROUTE_CORRIDOR|SUPPORT_BELOW_6|-|11.387 / None|
|entry/6927/left|AMBIGUOUS:None|0|26→24|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[5.862, 15.934]|11.387 / True|
|entry/6947/left|AMBIGUOUS:None|0|20→19|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[5.199, 15.934]|11.387 / True|
|middle/7855/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.382 / None|
|middle/7875/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.382 / None|
|middle/7855/left|AMBIGUOUS:None|0|66→61|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[0.795, 11.945]|7.382 / True|
|middle/7875/left|AMBIGUOUS:None|0|70→68|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[1.256, 11.945]|7.382 / True|
|difficult/8790/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|20.000 / None|
|difficult/8810/front|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|20.000 / None|
|difficult/8790/left|AMBIGUOUS:None|0|41→39|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[15.214, 24.217]|20.000 / True|
|difficult/8810/left|AMBIGUOUS:None|11|48→47|OUTSIDE_ROUTE_CORRIDOR|INTERVAL_TOO_WIDE|[16.76, 24.384]|20.000 / True|
|exit/9704/front|AMBIGUOUS:None|0|53→53|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[2.293, 11.577]|7.300 / True|
|exit/9724/front|AMBIGUOUS:None|21|45→45|SURFACE_NOT_REAR|INTERVAL_TOO_WIDE|[0.626, 11.577]|7.300 / True|
|exit/9704/left|INVALID:None|0|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|
|exit/9724/left|INVALID:None|17|0→0|SUPPORT_BELOW_6|SUPPORT_BELOW_6|-|7.300 / None|

## 평가와 검증 범위

참조는 명목gap 대신 저장된 각frame ego/lead yaw·position·평가bbox location/extent로 앞/뒷범퍼중심을 만들고 같은 route projection으로 계산했다. straight7.300002 / entry11.386998 / middle7.382165 / difficult19.999985 / exit7.300001m. pitch/roll 미저장으로 exact6DoF 오차는 미정량. Radar hit actor나 정확한mesh 반사면 정답도 없다. 따라서17개포함이 일반적 안전bound 증명이 아니다.

기존 WSL Ubuntu-22.04 /home/taeho/.venvs/m3-perception-rfdetr/bin/python에서 최종 **29/29 PASS**(신규15+기존측정14),exit0. 최초신규12검사와 중복합산하지 않는다. corridor밖배경/안쪽먼배경/작은가까운+큰먼점군/두차체/side-only/support5·6/identity·frame·좌표·branch/길이로설명불가/독립L자s=30+y/해석적원교차/후보중첩/가까운별도support5/누락속도/실제exclusive JSON writer·재로딩/default불변을 검사했다. 합성입력은 역산기와별개 직교좌표로 작성했다. 실제인지성능 PASS가 아니다.

첫 replay 실행은 Python경로 /home/tae 오타로 실행전exit1. /home/taeho 기존환경으로 바로잡았으며 renderer/data 실패아님. 최종replay exit0. 문서생성 첫 시도도 Windows 기본문자셋의 TABLE 읽기오류로 쓰기전 중단되어 UTF-8 명시로 수정했다. 실제결과/모델재추론과 무관하다. 원본실행manifest13파일 불변확인. 전체suite/영상재추론/새sweep/대용량재해시 없음.

## 결정과 다음 한 작업

**B**: rear 위치를 제한할 차체자세·표면 정보부족과 외곽근사 보수성이 겹쳐 제어에는 너무넓다. 다음은 저장자료에서 정확한 차체가능pose 제약으로 외곽근사 보수성과 실제관측부족을 분리하는 한 작업으로 좁힌다. 근거없이 heading/오차/차체prior를 줄이지 않는다. 이동actual/tracker/속도추정/Controller/live FOLLOW 준비완료가 아니다.

static-bindings.json의467→actor33,461→actor44는 해당세션값이며 새세션 재대응필요. RGB신호/live binding PASS로 승격하지 않는다. 기존서버exit0 미충족은 별도보존하고 이번분석을 위한 새서버0.

산출물: config/m3_urban_point_selection.json, src/autonomy/m3_urban_points.py, scripts/replay_m3_urban_points.py, tests/test_m3_urban_points.py. 최종 results/m3/urban-point-replay-final-20261001/의 plan/replay/summary/TABLE/all-candidates/receipt. 중간 replay와 WSL tests.log는 results/m3/urban-point-replay-20261001/에 보존. 원본수집디렉터리에는 쓰지 않았다.


---

# 2026-10-01 split-static-02 수집·분석 완료 — 종료 exit0 미충족

이번 승인 actual은 fresh session 1회 / 고정 배치 5회로 종료했다. 추가 실행하지 않는다. main 6cc37db18153d567f232840220f7b2f2a9b4cacc, staged0, commit/push/Notion0. 기존 split-static-01은 Town02 준비 연결 누락 FAIL 그대로다. 아래 이전 next-action은 당시 기록이며 현재 승인이 아니다.

## 수정·오프라인 근거
scripts/run_m3_urban_static.py가 기존 SessionObserver.snapshot(prepare_town02=True)를 재사용한다. 최초 snapshot의 점유/설정을 검사한 후 필요한 경우 한 번 Town02를 준비하고, 실제 준비 후 map을 재검증한다. 새 adapter는 준비 후 world에 연결하며 복원 기준도 prepared Town02이다. 새 map helper/validator 완화 없음. tests/test_m3_split_baseline.py 6개와 기존 split collection 5개, Windows client Python에서 11/11 PASS(exit0). 실제 runner 진입점/SessionObserver와 제한된 transport 대역으로 wrong-map→new-world→첫 spawn 경계, already Town02, load 실패, 잘못된 post map, occupied world를 검사했다. 수정 전 연결 누락을 메모리 source 변형으로 재현했으며 working tree reset 없음. 이 검사는 실제 센서 성능 검증이 아니다.

## 실제 고정 수집
Run m3urban-20261001-split-static-02, 13:56:15.746533–13:57:08.714470 KST. 초기 Town10HD_Opt→기존 load_world(Town02) 1회→5배치. 전방 RGB90°/Radar30°1500pps/mount 그대로, 좌측 CARLA yaw−45° RGB90°/Radar80°3500pps; 합계5000pps. 160° 후보와 직선 기본 P10/median/selector/Behavior 불변. 각 base20/startup30/정상관측40 ticks, 차량 정지, TM/autopilot/주행/신호 mutation0. 배치마다 새 소유권과 history. 수집 frame straight5978–6047, entry6888–6957, middle7816–7885, difficult8751–8820, exit9665–9734. RGB700/Radar700 callbacks. 각 방향70회; 첫 pose INITIALIZING은 제외하고69 READY. 정상40ticks의 ego/lead GT속도는 모두0. 원본 3장×2방향×5배치=30장, hash/raw audit 확인.

## 실제 영상 분석과 측정 한계
서버 종료 후 기존 WSL RF-DETR Nano 생성384, 동일 weights, predict512 FP32로 저장30장만 각각1회 분석했다. 실제forward [1,3,512,512], 원영상 bbox1280×720 유지. raw.05/association.10/vehicle class/support6 불변. 첫 startup10장과 정상20장을 구분했다. 처리시간 min14.32/median15.37/max1105.60ms(첫 cold call); GPU kernel 단독시간이나 live 두카메라 freshness 보장이 아니다.

정상 표본2개씩의 평가용 GT-best overlap candidate support:

|배치|front|left|주된 관측|
|---|---|---|---|
|straight|53,45|0,0|front 전체차체|
|entry|4,4|26,20|left 전체차체|
|middle|0,0|66,70|left 전체차체, front 부분잘림|
|difficult 20m|0,0|41,48|left 전체차체, front 부분잘림|
|exit|53,45|0,0|front 전체차체|

GT-best는 사후 평가용이며 runtime bbox 선택에 GT를 넣지 않았다. 후보별 계산은 GT 대응 전에 수행. 평가 GT bbox는 저장된 yaw/위치 기반 근사이며 pitch/roll 포함 exact6DoF IoU가 아니다. car/truck class 변동도 존재한다. 각 Radar는 자기 pose/camera로만 연결했고 양쪽 support를 합산하지 않았다.

직선/진출 surface clearance 약7.314–7.316m, 조건부 rear interval 예 [5.8874,7.3043], [4.0693,7.3067]m. gap_m은 None/SURFACE_NOT_REAR 유지. 회전 entry/middle/difficult의 left 표본은 OUTSIDE_ROUTE_CORRIDOR로 모두 INVALID: support26/20 중2/1,66/70 중5/2,41/48 중2/1점이 corridor 밖. 이 점들은 평가 GT box 근접 범위도 벗어나 배경 혼입과 일치하지만 hit actor 정답을 확보한 것은 아니다. 필터를 새로 넣거나 점을 제거해 재판정하지 않았다. long-gap은 rear-like5+4에 비해 side-like30+39로 측면 정보가 많다. 분류는 근사 GT box plane 근접성이지 mesh 반사면 확정이 아니다. 이동속도·tracking handoff NOT_EVALUATED, 관측불가 속도를0으로 채우지 않음.

## 정적 신호 binding
읽기 전용: XODR467→actor33/group[31,32,33], stop road5/lane1/s12.681889, lamp box1. XODR461→actor44/group[42,43,44], stop road8/lane1/s7.662141, lamp box1. world vertices/좌표는 static-bindings.json. 색/timer/freeze setter0. RGB 신호 성능은 검증하지 않았고 config null을 자동 live binding으로 승격하지 않았다.

## 종료 판정
배치별 drain/cleanup/owned absence 및 prepared baseline 대비 settings/weather/spectator 복원 PASS. 독립 post Town02 async/null/rendered actor0. PID24944, 생성 UTC2026-10-01T04:55:48.4643207Z, canonical CarlaUE4-Win64-Shipping.exe 신원 확인 후13:57:49.925305 WM_CLOSE.13:57:50.224020 launcher 실제 exit −1073741510(0xC000013A), exit0 아님.13:57:50.372814 프로세스 종료/포트2000–2002 해제, 강제종료0. close receipt의 exit_code=null과 launcher 실제 code를 구분한다. 이 코드만으로 RenderThread crash라 단정하지 않는다.

STATIC COLLECTION COMPLETE / SAVED SAMPLE ANALYSIS COMPLETE / SENSOR UTILITY LIMITED POSITIVE EVIDENCE. NORMAL SERVER EXIT0 NOT_MET. 전체 정상 lifecycle PASS 및 자율주행 PASS가 아니다. 원본 result COLLECTION_COMPLETE_PENDING_POST_AND_SERVER_EXIT는 그대로, checks/assessment.json에 결합 판정. 최종 evidence136,905,217B<200MiB, 실행 manifest13파일 불변. 원본01·160°·기존성공·unrelated 보존.

## 다음 판단과 재개 위치
좌측 센서 후보는 실제 영상/Radar 확보에 유용하다. 다음 한 작업은 저장 자료에서 배경 혼입을 포함한 보수적 간격구간의 single-body 가정·유효조건을 검증하는 것. tracker와 제어를 동시에 새로 만들지 않으며 현재 INVALID interval을 FOLLOW에 바로 넣지 않는다. 실제 두카메라 동시 freshness/이동속도/연속tracking 및 live urban adapter/TM 연결은 미검증이다. 추가 actual 승인 없음.

상세 docs/M3_URBAN_SPLIT_STATIC_02_2026-10-01.md. 수집 results/m3/m3urban-20261001-split-static-02/, 평가 analysis/{summary.json,samples.jsonl,point-diagnostics.json}, 원본 <setup>/<front|left>/images/*.bgra. 대표 middle-left-7855와 difficult-left-8790 overlay/원본PNG는 analysis/. manifest/tests/종료는 -checks/, -server/, urban-split-baseline-fix-20261001/tests.log. 코드 run_m3_urban_static.py / analyze_m3_urban_static.py, actual/API를 추가 호출하지 않고 자료로 재개한다.

---

# 2026-10-01 방향분할 정지 수집 session01 FAIL — 실제 센서 성능 미평가

main `6cc37db18153d567f232840220f7b2f2a9b4cacc` 유지. 기존 성공/실패 보존. 이번 요청은 수집·분석까지 완료하지 못했다.

새 후보: 전방 RGB90°/Radar30°1500pps/mount 그대로 + 좌측 CARLA yaw−45° RGB90°/Radar80°3500pps, 합계5000pps. 기존 최대좌측방위76.506°와전방끝15°에서축을선정. config/m3_urban_split_candidate.json. 기존160° profile은 삭제/변경하지 않았고 GEOMETRIC_CANDIDATE/ACTUAL_UNVERIFIED로만 유지한다.

이상적 기하:7.3–20m에서 적어도 한 카메라 전체차체 coverage,20m 최소 best-full bbox높이48.49px(160°단일8.55px). 3m는13/192pose에서두카메라모두부분잘림;20m는4/158pose에서방향별예상support최댓값도6미만(최소4.79). 실제 support/검출/가림은 미평가. 원본90°영상을가공해새시야로만들지않음.

새 PairCapture는 기존 B2B ShadowIngress/bridge/writer를 방향별 독립 재사용. 각32packet/96MiB ingress, 고정history, 별도identity/source, 전용consumer. 최대3원본/camera/setup(첫유효+arm40/60),5setup총30장110,592,000B 및metadata/overlay여유합산173,506,560B<200MiB. Callback추론/PNG/RPC0. Live selector/Behavior/straight P10/median 및곡선surface/interval/UNOBSERVABLE계약불변.

Windows 핵심+관련51/51 PASS(신규5+association36+writer10). 최초 없는 test_m3_raw_writer 이름으로1 import error가 있었고 실제 RawEvidenceTests로 바꾼 최종51PASS를 근거로 한다. 중요누락: snapshot을대역으로한실패저장test는 실제launcher후Town02준비경계를확인하지못했다.

Actual run `m3urban-20261001-split-static-01`: fresh server1/runner1,배치0/5,actor생성0,수집0. PID4044생성13:39:41.669849KST. 13:40:08runner시작→최초snapshot의실제map Town10HD_Opt(client/server0.9.16)→expectedTown02 preflight ValueError. direct cause는 기존 성공 baseline.py의 prepare_town02=True 연결누락. Launcher map argument만으로Town02를보장하면안된다. 서버/render/센서성능실패가아니다. 원본result FAIL, secondary compare-map error도보존. 원본영상없어WSL모델추론/overlay0. 신호467/461binding NOT_RUN. 배치전환/속도/tracking모두NOT_EVALUATED.

Post13:40:12.869544:Town10HD_Opt async/null/rendered actor0. actor cleanup/복원경로는생성·변경전실패로NOT_EXERCISED. PID4044경로·생성UTC신원확인후13:40:43.567481 WM_CLOSE,강제종료0. Launcher13:40:43.921190 EXIT_OBSERVED code−1073741510(0xC000013A), **exit0아님**. close receipt exit_code=null과혼동금지. 13:40:44.066201종료/ports2000–2002해제. 조회한Saved/Crashes에이번시각새artifact없음,RenderThread로분류하지않음.

고정배치계획은straight(s20,gap7.3),entry(s60,11.333),middle(s70.266,7.3),long-gap(s60,20),exit(s85.14,7.3). long-gap은global worst-support배치라고주장하지않는다. 각base20/startup30/observation40계획이며실행은0. 교차로최근접Map조회가road232를고르는겹침은canonical224주소확인으로분리기록했다.

다음 한 작업: 이전 성공 Town02 baseline 준비를 연결하고 잘못된 초기map에서의 준비→검증 경계를 offline regression으로 확인한다. 이후 새actual은별도승인. 이번 실패후수정·재실행하지않았으며자동후속없음. 실제자료없이 tracking/보수gap제어 중어느쪽을개발할지결론내리지않는다.

상세: docs/M3_URBAN_SPLIT_STATIC_2026-10-01.md. 원본 results/m3/m3urban-20261001-split-static-01/,manifest/종료는대응-checks/-server/,geometry/tests는results/m3/urban-split-preparation-20261001/. 실행manifest대상불변,기존raw/unrelated보존,staged0,commit/push/Notion0. 아래과거기록은당시관측으로유지한다.

---

# 2026-10-01 도시주행 센서 후보 / 곡선 관측 오프라인 결과

기준 main `6cc37db18153d567f232840220f7b2f2a9b4cacc` 유지. 기존 urban foundation 및 실제 PASS/FAIL 보존. **PARTIAL OFFLINE, URBAN LIVE NOT_READY**.

후보 하나: `config/m3_urban_sensor_candidate.json`, RGB1280×720 HFOV160°, Radar160°/10°/60m/5000pps, 기존 고정 mount 유지. 공용 직선90°/30°/1500pps와 P10/median/live selector/Behavior 수정0. 선택한 road5→224/junction188 좌회전→road8의 이상적 차체 시야3–20m는 확보했으나16–20m에서 예상 support<6 구간이 있고 최소 bbox 약10×9px다. 실제 검출·반사 성능 NOT_RUN.

신규 `m3_urban_profile.py`는 JSON→실제 attribute-writing/projection/ROI 경계를 제공한다. `m3_urban_measurement.py`는 같은 frame의 센서 ego pose와 Radar hit를 route arc-length에 투영하여 P10 **surface clearance**와 조건부 rear-gap interval을 계산한다. 반사점을 뒷범퍼로 단정하지 않아 gap_m=None/gap_valid=False. 몸체 경로 extent5.5m는 설정 가정이다.

속도는 route-tangent Doppler interval 방식 하나를 구현했다. 센서 mount 회전 이동을 연속 pose에서 계산하고, 미확인 target center의 가능한 접선 전체를 고려한다. poor LOS/넓은 interval/누락/부적격은 UNOBSERVABLE 또는 INVALID이며0으로 대체하지 않는다. 실제 선택 경로 합성 s60/s70에서는 각각 속도/ego-axis interval이 넓어 UNOBSERVABLE, s79/s90은 조건부 valid였다. path relative와 ego-axis relative는 별도다. 공식 Radar.cpp는 target actor GetVelocity를 사용하며 회전 표면 속도 항을 추가하지 않는다. live FOLLOW 연결은 하지 않았고 offline 연결은 SAFE_HOLD다.

새14개 Windows/WSL PASS(exit0). 기존 관련63개 WSL PASS; 이전76개 로그는 신규13+기존63이며 최종14와 중복 합산하지 않는다. 실제 반사/검출/연속 FOLLOW 검증이 아니다. 자료: `results/m3/urban-measurement-20261001/`의 geometry-final, curve-synthetic-examples, 테스트 로그, receipt. 상세 수식·범위·공식 source·재개 명령: `docs/M3_URBAN_MEASUREMENT_2026-10-01.md`.

남은 핵심: 회전 시 rear-surface/center 불확실성을 줄이거나 검증된 보수적 계약을 마련해야 gap/velocity를 FOLLOW에 연결할 수 있다. 두 신호 실제 actor/stop/lamp binding과 live urban adapter/TM 연결도 여전히 남는다. null geometry는 그대로다. 다음 작업 하나는 이 곡선 측정의 rear/center 불확실성 해결 범위를 정하는 것. 추가 actual은 승인하지 않았으며 자동 실행하지 않는다.

이번 CARLA 서버/Client RPC/actual/모델추론/TM/설치/commit/push/Notion=0. staged0. raw/unrelated 및 이전 기록 보존. 아래 과거 기록은 당시 상태다.

---

# 연속 시내주행 첫 후보 — 지도/오프라인 연결 준비

기준 main `6cc37db18153d567f232840220f7b2f2a9b4cacc`. **PARTIAL OFFLINE FOUNDATION; actual 준비 완료 아님.** 서버/Client RPC/tick/actor/추론/설치/commit/push/Notion 모두0. `carla.Map`은 설치된 Town02.xodr를 로컬에서 파싱한 객체이며 서버 world가 아니다.

`m3combined-20261001-red512-view-01` LIMITED ACTUAL PASS, 이전 GREEN384/RED512 PASS, M2 COMPLETE, 앞차 제한적 통합 완료는 유지한다. 과거 FAIL과 RenderThread exact root cause NOT_CONFIRMED 유지. 이번 합성 입력 검증을 실제 인지/90° 조향 성공으로 승격하지 않는다.

## 1. 선택한 한 경로

`config/m3_urban_town02_candidate.json`:

| 단계 | canonical road/lane | 진행/구성 |
|---|---|---|
| 직선 | road5 / lane+1 | s65에서 감소, 서쪽 진행, junction 전 약65m |
| 신호 A | XODR signal467 | road5 landmark s5.66995; road224 signalReference도467, turnRelation=Left |
| 좌회전 | road224 / lane+1 / junction188 | s감소; 전체 방향 변화+90.031227°(내부 y-left 좌표), 북쪽 진출 |
| 진출 직선 | road8 / lane+1 | s28.38 부근에서 감소; 두 번째 교차로76에 진입하지 않음 |
| 신호 B | XODR signal461 | road8 landmark s0.782319; 다음 연결92/131의 signalReference461 |
| 경로 끝 | road8/lane1/s2.788789034 | 두 번째 junction 전 종료, 추가 회전 없음 |

최종213점/109.140007249m. junction 구간 경로거리 약65.50–83.14m. 설치지도 해시는 후보 JSON의 `xodr_sha256`. 시작 내부좌표(117.700897,-187.606201), yaw -3.142051rad. 도로별 s와 전체 route progress는 다른 값이다. 각 .5m Waypoint.next 이동은 XODR 주소 진행량이며, 곡선 차선 중심선 길이는 이를 단순 합산하지 않고 실제 좌표로 계산했다.

초기 탐색의 road19→358→7 우회전은 최소반경4.30m로 더 급해서 최종 후보로 채택하지 않았다. 최종 후보 좌회전 최소반경8.106588m, 최대곡률0.12335646/m. 다른 차량/보행자/횡단 교행/비보호 교행 규칙/차선변경은 이번 첫 ODD에서 제외한다. 좌회전 상대방 신호 보호를 검증한 것이 아니며, 앞으로 전용 빈 world에 ego+소유 lead 두 대만 허용하는 감독이 필요하다.

**신호 ID467/461은 XODR ID이지 새 세션 actor ID가 아니다.** lamp 실제 bbox, stop waypoint, actor/group 대응은 이 지도만으로 확정하지 않았다. 후보의 actor_id/stop_route_s/lamp_world_points는 null로 남겼다. landmark s를 정지선으로 대용하지 않았다. road5 반대 lane의 과거 actor28 설정도 재사용하지 않는다. 실제 정지선 결합 후 B의 정상 STOP_SIGNAL 정지가 endpoint 정지보다 먼저 성립하는지 재확인해야 한다. 현재 끝점에서 전면범퍼까지 약0.349m의 도로끝 여유는 이상적 중심선 자세의 계산이며, 실제 종료 감독 기준 확정은 아니다.

## 2. 기존 실제 검증과 재사용 분류

| 분류 | 파일/함수 | 연결과 한계 |
|---|---|---|
| 그대로 재사용 | `route.py:Route.project/at`, `controller.py:Controller.step` | 다점 경로/기하 lookahead 조향/PI 속도. road ID 자체에 의존하지 않음 |
| 그대로 재사용 | `behavior.py:decide`, `controller.py:endpoint_target` | FOLLOW·RED/YELLOW·종점 cap 최소값. 수식/gain 수정0 |
| 그대로 재사용 | `m3_signal_control.py:signal_sample`, `m3_signal_shadow.py:sensor_roi`, HSV policy | 선택된 하나의 실제 lamp ROI 색 판정; 다중 target 관리는 별개 |
| 그대로 재사용 | `m3_front_adapter.py`, `m3_signal_natural.py`, `m3_combined_adapter.py:control_sensor_step` | 단일 RGB/Radar 수집, 첫 원본 보존, early/pre-control consume, GNSS/IMU, pacing/drain 기본 구현 |
| config로 가능 | 새 경로와 segment speed profile, NPC 지정 path | 기존 성공 config를 덮지 않음. lamp bindings가 채워졌다는 뜻 아님 |
| 작은 연결 추가 | `m3_urban.py:RouteSignals/curvature_profile/constrained_target/panel` | 아래 오프라인 계약 구현. 기존 RED 강제대기 phase를 가져오지 않음 |
| 작은 연결 추가 | `m3_urban_cycle.py:run_offline_cycles` | 실제 Controller→상속 apply_control→writer 오프라인 경계. live runner/센서 adapter는 아직 없음 |
| 새 로직/실제 검증 필요 | `CarlaAdapter.lane_margin`, `validate_prepared_route` 연결 | 기존은 junction을 즉시 거부. 새 corridor gate는 별도 구현했지만 live 차체 감독은 아직 기존 거부 유지 |
| 새 로직/실제 검증 필요 | `m3_sensor_lead.py:select_lead`, P10/median | 회전 FOV/경로 간격/속도 관측 문제; 직선 추정기 그대로 연결 금지 |

Town04 실제 근거: `docs/CURVE_SMOKE_RETRY_2026-09-21.md`, run `curve-20260921-Town04-N0-02`. road45/lane-4,127.57773m,heading27.568°,max curvature0.00465932/m,20km/h,nonjunction. lateral RMSE0.0174244m/max0.0257650m,steer max0.0169784(normalized),cruise MAE0.392691m/s. 새 후보는 곡률 약26.5배,90° junction이며 이 PASS 범위 밖이다.

현재 lookahead는 신호 제어에서 `4 + .3*speed_mps`m. Controller는 wheelbase/max steer를 prepare physics에서 받고 steering[-1,1]과 throttle/brake[0,1]로 제한한다. 별도의 jerk/가감속 rate limiter는 없다. turn10.25km/h에서 lookahead약4.85m이고, radius8.11m의 단순 bicycle 필요 steering약0.338rad(기본max0.7로 나누면0.483)는 정적 검토일 뿐 실제 모서리 깎임/포화/overshoot 검증이 아니다. 새 Controller나 gain을 만들지 않았다.

## 3. 실제 추가 코드와 동작

`scripts/prepare_m3_urban.py`는 local Map의 next(.5) 중 승인한3개 lane/junction corridor 하나만 따라간다. 기존 `canonical_signal_target`으로 주소→canonical 좌표를 생성한 후 JSON으로 저장·재로딩한다. `adapters/m3_urban_route.py:validate_urban_route`가 canonical 위치/heading/폭/section/junction/s, next 연결, corridor 순서/종점을 검사한다. 위치0.15m/heading0.001rad/폭0.05m의 기존 수치 유지. 불연속/임의 junction/숫자 변조/종점 변조 거부. 기존 M1 gate는 변경하지 않았고 이 경로를 계속 거부함을 테스트했다. 동적 차체 corridor 검사나 모든 지도 일반화 검증은 아니다.

`RouteSignals`: 명시된 activation/stop route progress가 있는 target만 처리. 아직 관련 있는 target의 missing/stale/잘못된 ID는 invalid UNKNOWN. fresh 서로 다른 GREEN2가 있는 경우에만 전면의 stop boundary 통과를 수락하고 이전 target을 retire한다. 다음 target activation 전에는 지도상 관련 신호 없음이며, 지나간 A의 ROI를 요구하지 않는다. B activation부터 B의 새로운 RGB/GREEN2가 필요하다. 뒤로 큰 progress 이동은 새 세션을 요구한다. stop_s는 반드시 실제 static stop binding에서 채워야 한다. 신호가 바뀌기 직전에 법적으로 진입한 상황, 전면/후면 통과 구간의 상세 junction commitment 등은 실제 연결에서 추가 검증 대상이다.

`curvature_profile`: 20km/h 상한, 설계 lateral acceleration1m/s²에서 sqrt(a/k) cap을 계산하고 1.5m/s² 역방향 제동 envelope로 회전 전에 미리 낮춘다. 이 값은 **후보 계획값**이며 차량 gain/검증된 comfort 기준이 아니다. `constrained_target`은 기존 decide/endpoint_target 결과에 곡률 cap을 추가한다. 표시용 cap은 요청속도에 모두 잘라 동률로 만드는 대신 실제 활성 cap을 계산해 GREEN/넉넉한 앞차를 제한 원인으로 오표기하지 않는다.

`panel`: sensor km/h·target km/h·신호 ID/예측색·앞차 존재/gap·각 cap·동률 원인·mode를 문자열로 만든다. 모델 RGB/callback/actuator 수정0. live HUD는 아직 연결되지 않았으며 offline 출력 경계만 검증했다. 실사용에서는 control 반환 후 낮은 빈도 출력/최신값 전달, display 오류는 별도 진단으로 처리해야 한다. 화면 FPS는 이번에 측정하지 않았다.

`run_offline_cycles`: 서버 시작 기능이 없는 유한한 합성 입력 harness. STARTUP 후 phase 강제대기 없이 NORMAL. 실제 Controller와 adapter.apply_control 경로를 사용하고 시도/반환/완료를 구분해 JSONL/result에 저장. exception 시 기존 emergency_brake/close 시도, primary/secondary 분리. display exception은 명령을 바꾸지 않는다. `straight_lead_guard`는 예상 앞차 상실과 아직 검증되지 않은 곡선 추정치를 안전 실패로 구분한다. 이는 도시주행을 끝까지 수행하는 완성 runner가 아니다.

## 4. 회전 중 앞차의 정량적 차단 조건

기존 Radar30°(±15°),vertical10°,range60m; Camera90°(±45°),1280×720. 센서 mount는 기존 `front_specs`에서 Radar=ego front+.1m, RGB=(1.5,0,2). 현재 mkz 실제 `body-identity.json`의 앞2.439901829/뒤2.452479839/half-width0.918365180m를 사용했다.

중심선 접선으로 차량이 정확히 따라간다는 이상적 정적 sweep에서 차체 네 모서리와 승인 lane centerline 간 최소 폭 여유약0.753279m. 동적 횡오차/건물/occlusion/curb geometry는 포함하지 않았다. 두 차량 중심 경로차를 gap+전후 overhang으로 둔 **명목 경로 간격** 계산이다. 회전 중 실제 범퍼 전체의 최단거리와 같다고 주장하지 않는다.

| 명목 gap | 후면 중심 최대방위각 | Radar±15° 밖 sample/검토sample | 양 후면 모서리도 밖 | forward clearance−명목 path gap 최소 |
|---|---:|---:|---:|---:|
|3m|29.591°|23/45|13|−0.220m|
|5m|36.053°|24/49|18|−0.736m|
|8m|44.827°|28/55|23|−2.178m|
|11m|54.402°|31/61|29|−4.706m|

sample은 실제 frame이 아니라 경로 위치 표본. 후면이 밖이어도 측면 반사가 하나도 없다는 증명은 아니지만, 기존 support≥6와 동일 대상을 안정적으로 유지한다는 근거는 아니다. 3m로 좁혀도 해결되지 않고 headway 여유도 줄므로 임의 축소하지 않는다. RGB 중심이45° 근처라 bbox 일부 절단도 예상되지만 실제 lamp/lead occlusion은 NOT_VERIFIED.

raw radial=`dot(v_lead−v_sensor, LOS)`, 기존 relative-speed 계약=`dot(v_lead−v_ego, ego forward)` 및 경로 접선 관련 의미를 구분해야 한다. 회전 시 두 접선/LOS가 다르고 sensor mount 회전속도도 영향 가능하다. 단일 radial 값만으로 일반적인 target velocity vector를 복원할 수 없다. P10을 곡선 s gap으로 이름만 바꾸거나 median에 임의 cosine 보정을 넣지 않았다.

**큰 미해결 사항**: 현재 센서를 유지한 이90° 회전에서 안정적 follow를 보장할 수 없다. 다음 최소 기술 작업은 선택 경로에서 측면을 포함한 Radar-visible support/측정 가능성을 정하고, 필요하면 명시적인 시야 확장과 route-projected gap/velocity 계약 범위를 결정하는 것이다. 확대 FOV는 이후 별도 변경·승인이며 이번에는 구현하지 않았다. tracking을 추가해도 관측 불가능한 구간을 GT/무조건 absence로 채울 수 없다. 지원되지 않는 추정은 안전정지하되, 이를 연속주행 성공으로 계산하지 않는다.

## 5. 속도·신호·종료 계획

| 항목 | 직선20km/h | 확장30km/h |
|---|---:|---:|
|속도m/s|5.5556|8.3333|
|RED cap의 정지선거리 `2+v²/4`|9.716m|19.361m|
|.25s 관측 지연 동안 이동량(별도)|1.389m|2.083m|
|endpoint cap 거리 `.25+v²/3`|10.538m|23.398m|
|정지 앞차에 대한 현재 수식 gap `3+max(1.5v,v²/4)`|11.333m|20.361m|

수식상 거리이며 실제 제동거리 보장이 아니다. Controller 응답/센서오차/위치오차 여유는 별도. 초기 직선65m는 가속·접근 설계 공간을 제공하지만 가속 실제값을 가정해 도달속도를 보장하지 않는다. 회전 후보2.847207m/s=10.249946km/h. 20→회전까지 profile 감속거리약7.59m,30→회전약20.45m. 두 번째 신호 실제 stop 위치/ROI 획득거리 확인 전, 짧은 진출로에서20까지 재가속을 강제하지 않는다. 30km/h는 배제된 확장값으로, 충분한 신호 가시거리/제동여유/관측지연 및 tracking 검증 후에만 검토한다.

자연 신호주기 우선. 준비/warm-up 뒤 실제 RGB와 경로로 진행, RED 전용 다음RED 대기 phase는 사용하지 않는다. 첫 교차로에 이미 진입한 target은 retire하고 두 번째는 activation 거리 이전 정적 관련 없음으로 구분한다. activation은 junction exit 및 실제 braking visibility가 모두 성립해야 한다. 아직 두 stop/lamp가 없으므로 activation 숫자를 임의로 config에 넣지 않았다.

TM lead가 A를 통과했지만 ego는 RED로 남는 상황에서는 앞차가 빠져나가 인지 범위를 벗어날 수 있다. 자연 신호 불확실성 때문에 두 차량이 항상 같은 GREEN에 들어간다고 약속하지 않는다. 이때 expected lead loss를 valid absence로 바꿔 통과시키지 않는다. 시간표를 ego에 주입하지 않고, 필요시 향후 scenario-owned lead의 대기/재합류 계획을 별도 정의해야 한다. 현재 요청 범위 안에서 구현하지 않았다.

자연 주기가 너무 길어질 경우 미래 선택안은 그룹 전체의 충돌 없는 green/yellow/red 고정 timing과 원상복원이다. 동시에 모순된 GREEN을 강제하거나 예정시간으로 ego를 제어하지 않는다. 이번에는 timing query/mutation도0.

정상 주행 성능 기록은 phase별 `Δsimulation/Δmonotonic`, tick request interval, detector duration, perception age를 사용한다. 화면 FPS는 renderer/화면 별도 측정이며20Hz physics나 simulation/wall 비율을 FPS로 보고하지 않는다. step.05/no-catch-up 유지; 배속으로 속도감을 만들지 않는다.

## 6. NPC와 ego 제어 소유권

설치 CARLA0.9.16 class binding에서 `set_path`, `set_route`, `set_desired_speed`, `auto_lane_change`, `set_synchronous_mode`, `set_random_device_seed`, `ignore_lights_percentage`, `set_hybrid_physics_mode` 존재/signature 확인. **TM 서버 생성/등록/RPC는0**. API 사용 근거: [공식0.9.16 Python API](https://carla.readthedocs.io/en/0.9.16/python_api/#carlatrafficmanager). 속도값은 [0.9.16 MotionPlanStage.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/trafficmanager/MotionPlanStage.cpp#L124)의 target velocity /3.6 변환도 대조했다.

다음 live adapter에서 소유 lead 하나만 전용 TM port에 등록하고 canonical `set_path`로 좌회전 진출 lane까지 지정한다. set_route(['Left'])는 topology 검증 보조 대안이며 두 경로 방식이 서로 덮어쓰지 않도록 하나를 선택한다. auto_lane_changeFalse, random_left/right0, ignore_lights0, hybridFalse+physicsTrue, world와 TMsyncTrue, seed2042. lead requested straight20km/h/turnprofile을 단위변환하여 전달하며 actual TM 속도는 별도 평가한다. ego set_autopilot 호출은0이어야 한다.

앞차의 TM 신호준수는 NPC 환경 구현이며 우리 RGB 인지를 적용한 성과가 아니다. TM은 내부 제어, ego는 sensor WorldState→기존 Behavior/Controller. world tick 소유자는 기존 runner 하나. 종료시 lead autopilot등록해제·소유 actor정리·TM sync해제·world복원, 전용 TM 소유권을 검증해야 한다. path 소진 후 무작위 진행을 막는 경로끝 감독/lead정지 및 실제 path 확인은 live adapter의 필수 미구현 항목이다. 기존 lead의 constant_velocity 경로를 TM과 동시에 켜지 않는다.

## 7. 검증과 정확한 남은 범위

최종 WindowsPython3.12 환경 **55/55 PASS(exit0)**. 신규16(순수offline10+설치지도6), 기존 관련39(일부 모듈이 import하는 FollowTests 포함). 중간실행을 합산하지 않는다. `results/m3/urban-foundation-20261001/boundary-tests-final2.log`. 신규 처음9개 중4개는 시험fixture의 clock 리터럴과 JSON tuple/list 비교 때문에 실패했다. 실제 snapshot와 같은 timestamp를 사용하고 JSON round-trip 비교로 고친 뒤 PASS; runtime freshness threshold 변경0. 이후 표시 cap이 cruise에 잘려 가짜 동률이 될 수 있어 active raw cap 표시로 수정하고 GREEN 비제한 regression을 추가했다.

새 검증: A→B GREEN 초기화, 누락/진짜stale/역행/RED통과 거부; curve profile 사전감속과signal/endpoint동률; 회전앞차불가/상실safe; 표시예외의명령불변; 실제 inherited apply_control 변환/STARTUP·NORMAL/JSONL/명령예외·FAIL result; 설치지도canonicalJSON재로딩/연결/종점/변조거부/legacy거부. 기존 성공 Combined runner 첫cycle/원래 apply오류재현/실패저장,signal/lead/Behavior 회귀 포함. WSL전체/Windows전체/모델추론/actual 미실행.

실제 시연 전 필수 사항은 다음 세 묶음이다.

1. **회전 앞차 관측 가능성 및 curved gap/relative-speed 계약 해결.** 지금은 straight metrics guard로 막으며 실제 연속 FOLLOW 불가.
2. **두 signal static actor/stop/lamp 결합 및 activation/visibility 검사.** 이후 별도 승인된 서버 검사가 필요; 현재 landmark는 대체 정지선이 아님.
3. **live urban adapter 연결**: 위 target manager/profile + B2B/Natural collector, 승인junction의 전체차체/경계감독, TM lead 등록·path끝·cleanup, 단일tick, 비차단panel. 현재의 single-target identity check/junction reject/constantlead를 그대로 실행하면 실패한다. 이를 완성했다고 보고하지 않는다.

즉20km/h actual은 **아직 준비되지 않음**. 30km/h는 추가 가시거리·제동·latency·조향검증 필요. 다음 행동 하나: 선택한 좌회전에서 센서가 제공할 수 있는 앞차 측정 범위와 곡선 관측 계약을 먼저 확정한다. 다음 actual 승인으로 간주하지 않는다.

추가된 파일은 새 urban module/route gate/generator/config/tests와 이 보고서다. 기존 생산 Controller/Behavior/Localization/추정기/성공 config 수정0. STATUS/NEXT/DECISIONS/DEVELOPMENT_LOG/handoff는 앞에 최신 상태 또는 뒤에 누적으로 기록한다. main HEAD 유지/staged0,원본raw와unrelated보존. Handoff는commit하지 않는다.


---

이하 과거 handoff 원문(당시 관측/승인):

# RED512 사용자 관찰 시연 — LIMITED ACTUAL PASS (2026-10-01)

Run `m3combined-20261001-red512-view-01`, 사용자 “화면 준비됐어, 시작해” 승인 후 fresh actual **정확히1회**, retry0. main `6cc37db18153d567f232840220f7b2f2a9b4cacc`. 서버/runner/모델은 승인 전 미실행. 새 기능/튜닝/해상도 비교/전체회귀/설치/commit/push/Notion0. 이번 actual 모델호출은 warmup10+정상522=532회로, “추론0” 작업이 아니다.

## 화면 표시와 기능 판정 분리

Canonical launcher는 Hidden으로PID18360을 생성했다. 경로 D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe, UTC생성2026-09-30T15:22:57.7156630Z/포트소유권을launcher receipt와대조. 동일PID의실제CarlaUE4창(handle99616982)을OS ShowWindow로복원하고foreground 요청. 00:24:19KST visible=true; desktop창목록/실제렌더화면도확인한뒤runner시작. 다른프로세스/renderer/quality/센서설정변경0.

실행중기존dynamic spectator-follow의차량후방3D화면을확인했다. 센서RGB/검출bboxoverlay와다른관찰화면이다. 새GUI/HUD/카메라/녹화/제어클라이언트0,world.tick과ego제어는runner하나. 사용자관찰을위한시연과창표시확인은YES. 사용자가실제로어느구간을보았는지는별도확인미수신(PENDING_USER_CONFIRMATION);창표시만으로기능PASS판정하지않았다. UI관측은control loop를중단하지않음.

## 같은 성공 구성

기존WSLperception환경/RF-DETRNano생성384/weights SHA d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d. 명시 --detector-input512,실제forward[1,3,512,512] FP32 532회,원영상1280×720 bbox. source/config/test214개SHA실행전후동일. raw .05/association .10/support6/P10/median/HSV/.25inclusive/GREEN2/nominal10Hz/latestframe불변. road15/lane1 gap8m,ego2m/s,leadFAST1→SLOW.2×16s→제동. 기존제어·인지route/120s상한/기본renderer/no-catch-up/Natural mutation0 유지. invocation/source-manifest는checks에고정.

## 실제 동작 timeline

- 총runtime52.250000779simulation seconds, command시도/정상반환/완료각1045. STARTUP703 / NORMAL342, safetycycle0. 초기modelwarmup과GREEN대기hold는RED성공으로계산하지않음.
- GREEN2 source28364/46.774214383 → consume28365/46.824214384,leadFAST시작. Ego는STARTUPhold. 이후lead의이전자연GREEN선행통과실제확인.
- 다음RGB RED source28624/59.774214577 → consume28625/59.824214578,13.000000194s시간창내. Ego정상접근/leadSLOW시작.
- 독립신호감속 witness28821–28827 /69.624214724–69.924214728,연속7sample/.300000004s,lead실제변위.060058538m/속도약.245624m/s. Signalcap1.954717→1.297179,leadcap2→1.968380,endpoint2. 신호cap이독립지배하며egoGT1.964468→.830645m/s,sensor1.966252→1.288759로감속. 단지RED와움직이는lead가동시에있었다는판정아님.
- 정상STOP_SIGNAL연속정지28842–28966 /70.674214739–76.874214832,125samples/6.200000092s. 기존sensor/GT≤.2m/s≥1s기준. Startup/UNKNOWN/ABORT/finally제동미합산.
- lead예정제동 source28944/consume28945 @75.824214816,RED후16s. 별도종료hold1.050000016s. 최종sensor/GT/lead속도0m/s. 이번관측이며GREEN384과거잔여속도/일반exact0품질을덮지않음.
- GTgap min5.589118m/final6.562417m,ego정지선min/final1.997512m. 도로끝/전체차체감독통과. Collision0/GTdecision0/신호mutation0/freshnessINVALID0/ABORT0.

## 센서·성능·한계

RGB/Radarcallbacks각1075,detector522/522,앞차exists522/522,supportmin6/median42/max62. detectorfailure/superseded/skippedbusy/resultseviction0,pending0. worker전처리+추론+후처리시간mean33.415ms/P5028.336/P9555.952/max71.865ms;GPU커널단독시간아님. leadage max.150000002s,signalage max.050000001s. 일반실시간보장아님.

동일source평가522개: gapMAE.017598/RMSE.018322/P95.026532/max.049213m. relativespeedMAE.002255/RMSE.023844/P95.001490/max.490061m/s로일부큰오차가남음;PASS기준을사후변경하지않고production속도추정검증으로확대하지않음. GTIoU≥.3 522/522,≥.5 519/522,≥.7 507/522. 최저IoU.410025 source28679는부분bbox/support17/gaperror+.031037m. 원본없는7289/7153회귀미검증유지.

상실없음,lossbundle0(미발생),capacity4/원본peak14,745,600B,trace/observererror0. 정상event7/첫전체RGB보존,raw디렉터리144,555,078B<200MiB. 첫RGB frame27892와원timestamp/ledger는result.first_image 및first-image디렉터리에있음. 실제추가overlay생성0.

## 종료·판정·Git

Runnerexit0,오류없음. drain/owned135–142 absence/설정·날씨·spectator복원PASS,독립postTown02async/null/rendered actor0. 00:26:52KST기존WM_CLOSE정상종료,launcher00:26:53.799454KST exit0. close-receipt exit_code=null은그대로이고exit0근거는server-observation.json. ports2000–2002해제,강제종료0/잔존서버없음.

원본result.json의PASS_PENDING_SERVER_EXIT불변. checks/assessment.json에서서버exit0를결합한 **LIMITED ACTUAL PASS**. 화면표시/사용자관찰확인은별도필드. M2 COMPLETE,앞차제한적완료,신호단독/기존GREEN384/RED512 PASS유지;M3전체완료/production채택아님. 과거FAIL/RenderThreadexactcauseNOT_CONFIRMED보존.

실행원본은 `results/m3/m3combined-20261001-red512-view-01/`,검증·invocation·windowreceipt·assessment는동일이름`-checks/`,launcher종료근거는`-server/`. 로컬에만보존. 소스변경0/214hash불변/staged0/commitpush0. 관련기록과handoff만갱신하고unrelated는보존한다.

다음행동하나: 사용자가CARLA창에서관찰한구간을확인한다. 자동추가실행없음.

---
# RED512 selective checkpoint 완료 — 2026-10-01 KST

오늘 마무리 **완료**, 차단 사항 없음. 추가 CARLA actual0 / 모델 추론0 / 해상도 비교0 / 튜닝0 / Notion0. 아래 과거 actual 결과와 이번 checkpoint 검증을 구분한다. 다음 actual/새 기능의 자동 승인은 없다.

## 새 Git 기준과 보존 범위

- 코드·설정·테스트: `1fc71c28681ddbdbaf3104c1758e2769bd76775d` — Preserve RED scenario diagnostics and explicit 512 detector input (16파일).
- 보고서·상태 관련 구간·경량 근거: `6cc37db18153d567f232840220f7b2f2a9b4cacc` — Record limited RED512 validation and reproducible checkpoint (20파일).
- 지정 origin `https://github.com/thk0631/Programming-Project.git`에 정상 push. 실제 `ls-remote` main = local main = `6cc37db18153d567f232840220f7b2f2a9b4cacc`, staged0. remote변경/force/merge/reset/clean/stash 없음.
- 최종 working tree modified8 / untracked73. STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG는 관련 RED 구간만 index로 선별했고 unrelated 구간을 working tree에 유지했다. 나머지 preexisting 파일은 시작 hash와 byte 동일(이 handoff 갱신 직전 확인). Handoff는 계속 untracked이며 원격에 포함하지 않았다.
- RED scenario·확장 인지route·phase/evaluator/adapter/runner·준비분석·selector/association trace·scheduler completion observer·bounded source 보관/lead-loss bundle·m3_detector_input 및 explicit512·관련tests를 함께 포함했다. 마지막 override 파일만 떼어낸 checkpoint가 아니다. 실패isolation/DX11/B3B5/autosave/DAILY_PROGRESS/raw/weights/env 제외.

## 실행 원본 대응과 독립 검증

실행 source/config/test214개가 시작 시 현재 파일과 SHA256 동일. 선별 Git snapshot `8f996af139f3b50e21142b14c127b9fae7231786`에서 실제 RED runner 로컬 import closure57개는 모두 실행본과 내용 동일(LF/CRLF는 표현 차이). manifest중16개는 제외 파일/제외변경: 옛 RGB isolation/recovery, B3B5 및 launcher DX11/logging 옵션 등이며 runtime closure에 없다. 전체214개가 Git byte동일이라고 주장하지 않는다. 기본 launcher 실제 argv는 성공 계획과 동일하고 override/logging옵션은 사용하지 않았다.

별도 snapshot에 원래 untracked/raw results를 복사하지 않고 Windows 기존 Python에서 한 번 실행: **52/52 PASS**. 집합은 test_m3_detector_input / test_m3_combined_red.RedTests / test_m3_combined_runner / test_m3_rfdetr / test_m3_lead_loss_evidence. 실제 runner startup/normal, inherited apply_control/명령변환, JSONL/result/차량예외·안전처리, default384/override512의 warmup+normal 연결, RED phase·독립제한, 진단ON/OFF 동일성·상실원본 보관을 포함한다. 모델/서버는 제한된 대역이므로 actual 인지 재검증 아님. config참조4개 존재, runtime results import0. 테스트 자체가 만든 임시 결과와 과거 raw를 구분한다.

기존 WSL52 PASS 로그 보존/확인. 과거 Windows52는 당시 보고서 기록이며 별도 원시 Windows 로그는 checks에 없었다. 이번 snapshot52를 소급한 로그로 쓰지 않는다. 환경별52를 고유104로 합산하지 않는다. 전체suite/WSL반복/installed-map LocalMapTests/원영상 replay/20장 추론/60회 benchmark/외부 CARLA는 이번에 미실행.

## 승인된 성과와 한계

M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 신호단독 LIMITED ACTUAL PASS 유지.

- GREEN384: m3combined-20260930-lead-signal-02, 시도/반환/완료647, STARTUP4/NORMAL643. GREEN 정지앞차 보호2.000s, 센서판단 재출발2.165743m. minGTgap2.982772/final3.266706m; finalsensor.055545/GT.035078m/s. 기존정지기준충족이지만exact0아님.
- RED512: m3combined-20260930-red-moving-lead-512-01, 앞차506/506 유지. 독립신호감속 witness13112–13118, 7samples/.300000004s, 실제lead변위.060058538m. signalcap1.954717→1.297179가lead2→1.914515/end2보다작고egoGT1.964468→.830645. 정상STOP_SIGNAL hold13133–13257의6.200000092s, 예정lead제동후별도hold1.05s. minGTgap5.589118/final6.562417, 정지선여유1.997512m. 최종sensor/GT0은 이번 관측일 뿐 GREEN기록/일반완전정지품질을 대체하지 않음.
- 공용default384/모델construction384 유지. 요청512가 실제forward[1,3,512,512] FP32에 적용됐고 RGB1280×720/bbox원좌표 유지. M3전체완료/production512/일반실시간/다중seed·날씨·가림 robustness 아님. 부분bbox 잔존;7289/7153원본부재로해당512회귀 NOT_VERIFIED.

## 실패부터 성공까지 필요한 해석

RED01: GREEN2후6s, source10419→control10420 fresh valid absence에서 ABORT. STARTUP636/NORMAL0, 원본영상/탈락trace부족, RED기능 NOT_EXERCISED. Diagnostic02: GREEN2후3.8s source11696→11697 fresh(.05s) validabsence. STARTUP536/NORMAL0, 원본4source확보. Association4후보중3개support0, 부분car30 support4<6; 전체차체bench.544455/truck.087856<.10. route/gap검사전탈락이며freshness/renderer실패 아님.

저장20장384/512비교: 같은Nano생성384에predictshape만변경. 384core4 exact재현,512source11696 car.695022/support30으로복구. 정상12장관측유지하지만부분bbox/empty오검출남음;핵심4는개발자료이지holdout아님. 512 actual은기존정책유지한 단일실행에서506/506유지 및 RED 독립제한까지 확인했다. 과거 두FAIL을 재판정하지 않으며 RenderThread exact root cause NOT_CONFIRMED는 별도다.

원본 result.json은 **PASS_PENDING_SERVER_EXIT 그대로**. 최종 판정은 서버exit0를 합친 checks/assessment.json의 LIMITED ACTUAL PASS. 두 자료를 혼합하여 원본을 수정하지 않았다.

## 실행 환경·재개 위치·로컬 의존성

실행법: `docs/M3_RED512_CHECKPOINT_2026-10-01.md`. 기존WSL Ubuntu22.04 Python3.10.12 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`; 외부CARLA0.9.16/RF-DETR1.10.1/torch2.10.0+cu128/RTX4060Ti. weights `/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth`, SHA d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d.

재개 형식(새실행승인 아님):
`PYTHONPATH=src /home/taeho/.venvs/m3-perception-rfdetr/bin/python -B scripts/run_m3_combined_red.py results/m3/<NEW_RUN_ID> --host <CURRENT_WINDOWS_HOST> --weights /home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth --scenario config/m3_combined_red_scenario.json --detector-input 512`

제어route config/m3_combined_road15_route.json, 인지route config/m3_combined_red_perception_route.json. .05/.10/support6/P10/median/.25inclusive/GREEN2/nominal10Hz/latestframe 그대로. 기본launcher/rendereroverride0/dynamicfollowON/no-catch-up/신호mutation0. Host/PID/actor/output은새세션값으로확인. 준비분석script는로컬XODR와과거GREEN/signal결과가필요하지만runtime은이를import하지않음. 과거resolution분석replay에는로컬raw가필요.

원격: 코드/config/tests/보고서와 `docs/evidence/m3_red512_2026-09-30/` 경량근거. 로컬raw: `results/m3/m3combined-20260930-red-moving-lead-512-01/`, `-checks/`, `-server/`; comparison은 `results/m3/resolution-comparison-20260930/`. 전체실행데이터 원격백업 완료라는 뜻이 아니다. 원본result/비교plan·provenancehash불변 확인;대용량전역재해시없음. Snapshot/선별구간/검사/completion은 `results/m3/red512-checkpoint-20261001/`.

기존 PID20312 정상 exit0/owned135–142 absence/복원/postactor0/ports해제 receipt 확인. OS최종당시관측은2026-09-30 23:54:02KST process0/ports0이며현재시각의새OS검사로표현하지않음. CARLA/RPC 재접속0. 잔존차단을나타내는새근거없음. 새강제종료권한없음.

다음 행동 하나: checkpoint와검증범위를검토한뒤후속작업을별도로지정한다.
다음 시작 문장: “main / 6cc37db18153d567f232840220f7b2f2a9b4cacc와 최신 handoff/checkpoint 문서를 확인하고, GREEN384·RED512의 제한된 PASS를 유지한 채 다음 승인 범위만 진행한다.”

---
이하 이전 실제 실행 기록 원문(덮어쓰지 않음):

# RED + 움직이는 앞차 / detector512 — LIMITED ACTUAL PASS (2026-09-30)

Run `m3combined-20260930-red-moving-lead-512-01`. Fresh server/actual **1회**, 자동 retry0. 이번512 구성·Town02 road15/lane1·기존 acceptance에서만 **LIMITED ACTUAL PASS**. M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 신호단독/GREEN통합 제한적PASS 유지. M3전체완료/production detector·selector 채택/일반실시간/다중seed·날씨 검증 아님. 과거 RED actual 두 FAIL과 과거 RenderThread exact cause NOT_CONFIRMED 유지.

## Runtime 연결 및 실행 provenance

- HEAD `471bf103610304c0f7cc41d445372a1e00e27396` + 기존 미커밋진단코드 + 이번최소연결. `source-manifest.json` 214개 source/config/test 고정, 실행후전부불변. 직전diagnostic 소스와 변경5파일 및 신규2파일; config 모두동일. weightsSHA `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d` 재확인.
- **기본384/모델생성384/이번요청512/실제적용[1,3,512,512]·float32를 구분.** 같은 RFDETRNano(resolution=384), predict(shape=(512,512)), batch1 FP32 eager. 공용default384는shape인자를생략해기존동작유지. RGB1280×720/HSV·ROI그대로, bbox재scale0, 새CUDA동기화0. 기존predict후synchronize는유지; 새forward검사는tensor shape/dtype와counter만기록하고target_sizes GPU→CPU복사를하지않음.
- `src/autonomy/m3_detector_input.py`: 명시적384/512 및실제forward검사. `m3_detector_adapter.py`: 동일backend/warmup 경로로override전달, model_record입력provenance. `m3_combined_red_adapter.py`: run별값전달. `scripts/run_m3_combined_red.py`: `--detector-input 512` → 실제adapter연결. results분석스크립트import0. 기존controller/localization/behavior/estimator변경0.
- WSL Ubuntu-22.04 기존perception venv/RF-DETR1.10.1/torch2.10.0+cu128/동일weights. 서버CARLA0.9.16 기본launcher·renderer override0, RHI UNVERIFIED RECORD_ONLY. Natural signal mutation0, dynamic spectator-followON, no-catch-up, nominal10Hz/latest-frame, confidence.05/.10/support6/P10/median/controlfreshness inclusive.25/GREENdistinct2 유지. Shadowhistory max_age3.2는기존값이며실제제어freshness를대체하지않음.
- 실행명령 원본: checks/invocation.json. `scripts/run_m3_combined_red.py <NEW_OUTPUT> --host <현재gateway> --weights /home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth --scenario config/m3_combined_red_scenario.json --detector-input 512`. **재개명령은설명용이며새actual승인이아님.**

## 실행 전 핵심 검사

신규5개: default384 / RED실제runner512→실제load/backend/warmup10+normal호출 / source stamp·원영상bbox·JSON / 잘못된shape·FP16 fallback거부 / 최하위차량예외와FAIL저장·안전·cleanup / CLI wiring경계. 모델·외부actor는제한된test double이고실제apply_control/Behavior/Controller/writer는재사용. 이는오프라인연결검증이며실제인지성능아님.

Windows·실제WSL환경 **관련고유52/52 각각PASS**, 두환경합쳐104고유테스트라고하지않음. 실제모델추론은actual startupwarmup10와runtime506으로**516회**;20장/60회benchmark재실행없음. 초기테스트실패: 새double의중복front폴더생성과기존진단double의새keyword 미수용. 모두서버전fixture만보완, WSL초기실패로그보존. 새로운기능튜닝없음. 사후Windows에Pillow가없어overlay는기존WSLPillow를재사용했으며설치0/추가추론0.

## 실제 준비 및 timeline (simulation time; wall-clock과분리)

- PID20312, exe D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe, 생성UTC2026-09-30T14:44:52.4359481Z. 시작전OSprocess0/ports0; 독립Town02 async/null/rendered/actor0 PASS. Current target34/group[34,35,36] 실제재확인. 기존ID를가정하지않음.
- Actor: ego135/collision136/GNSS137/IMU138/lead139/lead-collision140/RGB141/Radar142. 초기gap8.000000m. 정확설정 road15/lane1, ego상한2m/s, FAST1m/s→SLOW.2m/s×16s→계획제동. 12.5–13.25s 시간창/최대120s불변.
- Warmup: 정지중simulation clock frame12243에서10회512, 정상통계별도. 이후control1014cycle /50.700000755 simulation s. STARTUP672/NORMAL342, command시도/정상반환/완료 각각1014. Safety-cycle0. Finally안전제동은정상cycle미합산.
- GREEN2: source12655 @47.027678903 → consume12656 @47.077678904, FAST요청. 앞차는GREEN중53.827679005에선통과.
- 다음freshRED: source12915 @60.027679097 → consume12916 @60.077679098. GREEN2대비13.000000194s로기존시간창내. ego정상접근시작, lead SLOW요청. startup hold를RED정지성공으로계산하지않음.
- **신호독립제한 witness**: frame13112–13118 /69.877679244–70.177679248, 연속7sample/0.300000004s, 앞차실제변위0.060058538m/속도약.245624m/s. Signal cap1.954717→1.297179m/s, lead cap2.000000→1.914515, endpoint cap2.000000. 신호cap이둘보다작으며 egoGT1.964468→.830645m/s, sensor1.966252→1.288759. 기존deceleration witness qualified=True. 전체moving+signal-dominant124cycle을연속124cycle의단일감속성공으로부풀리지않음. 두번째13sample구간은qualified=False로그대로보존.
- frame13119의일시적저속1sample후반등은지속정지로계산하지않음. 정상STOP_SIGNAL정지연속구간은 **13133–13257 /70.927679259–77.127679352,6.200000092s**, sensor/GT≤.2m/s. 기존≥1s기준최초확인은RED_HOLD event13153 @71.927679274.
- 계획제동: source13235/consume13236 @76.077679336, RED후16.000000238s. 앞차계획제동후별도종료hold약1.050000016s. END13257 @77.127679352. 정상접근거리17.565748m. 최종sensor/GT모두0m/s(이번관측사실이며일반exact0성능보장아님).

## 관측·동시부하·선택오류 검토

- 실제forward **516/516** shape512/FP32통과; warmup10 /정상detector506. model-warmup.json은10회시점의불변기록, result.model은최종516회로구분.
- RGB1044/Radar1044, raw consumer2088/2088·queue0·activecallback0·drain성공. Detector eligible/scheduled/processed506/506/506; 실패0/superseded0/skippedbusy0/results eviction0, finalpending0/peakpending1. bounded scheduler event로그1001개discard는의도된event ring통계이며추론result상실아님.
- 기존detector timing(전처리+추론+후처리/검증 worker구간)은 **mean24.890386 /P5020.626099 /P9552.273529 /max60.438006ms**, 표본506. GPU커널단독시간과동일하지않음. CARLA동시부하에서측정한관측age: 앞차max.150000002235s, 신호max.050000000745s. 정상freshness/INVALID/ABORT0. 초기12244–12246의MISSING_LEAD_OBSERVATION3cycle은STARTUP제동이며stale위반아님. 일반실시간보장으로확장하지않음.
- 전체tick1064, request interval 최소50.031443ms,평균65.658748ms,max12594.869034ms,<50ms0. 최대값은정지상태model load/warmup경계포함으로정상제어추론max와구분. no-catch-up유지.
- LeadVehicleObservation **506/506 exists/on_route**, support min9/median42/max63. 같은source Camera/Radar/GT frame/time확인 후506개비교. GT는사후평가만, runtime선택변경0.
- gap error bias/MAE **.017702256m**, RMSE.018585512, P95.027248707,max.060015282. max오차source12867: estimate18.533362/GT18.473346m,IoU.933793. 상대속도 bias.000399693/MAE.002623821/RMSE.015836755/P95.004444987/max.235480976m/s. adjacent gap max.185098m.
- Stored GTego transform+rigid Camera mount+GTlead vertices로동일source bbox를사후projection. Geometric IoU≥.3 506/506,≥.5 501/506,≥.7 484/506,최소.385353. 최저12799는부분bbox/candidate51/conf.104831/support12/gaperror+.022098m. 전체차체bbox항상유지라고쓰지않음. 가용506개에서큰false-near재발은관측되지않았으나7289/7153원본없는과거회귀까지검증했다고하지않음.
- 정상run의선택bbox/confidence/support/trace요약은506개저장. 전체rawclass출력/fulltrace는상실시bundle에만보존하는기존정책이므로모든506개selected raw class를복원했다고하지않음. 대표동일source12791/13153은실제원본+선택bbox+GTbbox+실제Radar overlay 저장,13153앞차/RED시각확인. 원본없는worst source에가짜overlay생성안함.

## 안전·원본·진단·종료

- MinGTgap **5.589118m**, final **6.562417m**. Ego정지선min/final **1.997512m**,ego route endpoint잔여min **1.500688m**. Lead전차체 minOpenDRIVE s(road끝여유) **2.253103m**,frontmax9.459208m로10.5m상한내. lead stop-line margin최소-9.459208m는승인된선행차선통과이며ego침범이아님. Collision0/GTdecision0.
- 진단ON, capacity4/peakRGB14,745,600B/eviction502. 상실없어loss=None/saved0/missing0/secondary0/observer·traceerror0. **미발생failure bundle을4개완료라고쓰지않음.** 정상event7장모두저장. 최초전체RGB12214 @24.977678575,3,686,400B,hash `fa7f763b628c1f59a69cef8d73db6c7962170115b139e678d7bd63687dc4219d`,즉시저장receipt/hash확인. Runtime디렉터리143,934,529B <200MiB.
- Sensor/detector drain PASS, owned135–142 destroy/absence PASS, settings/weather/spectator/map복원PASS. 독립post Town02 async/null/rendered/actor0 PASS. 신호setter0이라상태를강제복원하는mutation없음.
- 종료직전PID/전체경로/UTCcreationidentity일치.23:47:18.611780KST 정상WM_CLOSE, canonical supervisor23:47:19.871273 **exit0**. close-receipt의임시Process exit_code=null은null그대로이며0근거는server-observation. ports2000–2002해제, 강제종료0. Runtimeerrors0, crash/timeout0. 잔존차단없음.

## 결과 파일 / Git / 다음 행동

`result.json`의PASS_PENDING_SERVER_EXIT는불변원본으로유지하고, 정상server exit까지합친최종판정은checks/assessment.json의LIMITED ACTUAL PASS로별도저장했다. source/config manifest214개불변, 기존original RED33개기록hash불변. 원본과unrelated삭제/overwrite없음. 분석스크립트는checks에만추가; live 정책/기본값튜닝없음. commit/push/Notion0, staged0. 최종 main/HEAD 유지, modified14/untracked86, index.lock없음. 실행후source214개 불변; 기존파일중요청된상태문서4개와handoff만사후갱신. 최종OS CARLAprocess0/listener0.

- 실행원본: `results/m3/m3combined-20260930-red-moving-lead-512-01/`
- source/invocation/tests/assessment/same-source-evaluation/overlay/종료receipt: 동일이름 `-checks/`
- launcher소유권/exit0: 동일이름 `-server/`
- 보고서: `docs/M3_COMBINED_RED_512_2026-09-30.md`

다음 행동 하나: 사용자가이번512구성의제한된actual PASS와한계를검토하고선별checkpoint여부를결정한다. **자동추가actual/해상도비교/production승격/다음기능진행없음.**

---

이하 이전 기록(당시 판정 보존):

# RF-DETR Nano 384 → 512 offline comparison — A: 후속 actual 후보

2026-09-30. CARLA server/Client/RPC/actual **0회**. 실제 저장 영상 모델 추론 **198회**. live 기본384 및 confidence/support6/P10/median/route/안전 정책 수정0. commit/push/Notion0. 원본 historical FAIL/PASS 유지; RED actual PASS 아님.

## 실행 방식과 provenance
- main `471bf103610304c0f7cc41d445372a1e00e27396` + 기존 미커밋 소스. 이 작업의 production/config/test 변경0. 분석 코드·테스트·산출물은 `results/m3/resolution-comparison-20260930/`에 별도 보존.
- WSL Ubuntu-22.04 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`, RF-DETR1.10.1, torch2.10.0+cu128, RTX4060Ti. Nano 동일 weights SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`. 두 프로세스에서 각각 hash 확인. batch1/FP32/eager; 모델 순차 실행; 새 설치/다운로드/학습 없음. 네트워크 socket.connect 금지 audithook.
- 같은 RFDETRNano(resolution=384) 구성에서 공식 predict(shape=(384,384)) 또는 (512,512)만 변경. 원본1280×720 BGRA→기존RGB 변환→공식 전처리; 384 결과를 512로 키우지 않음. forward 직전 모든91회/해상도에 [1,3,384,384] 또는 [1,3,512,512], FP32 assertion 통과. postprocess target_sizes는 [720,1280]; 출력 bbox 재스케일 없음.
- 설치 detr.py predict: shape 정의2359–2362, shape 검사2446, 원size기록2561–2562, resize2605–2608, postprocess target2665. `installed-predict.txt` 참조. dinov2_with_windowed_attn.py356–414의 공식 위치인코딩 bicubic 보간(FP32/align_corners=False) 및455 호출 재사용. weights.py622–624의 공식 checkpoint load와 보간 사용; 사용자 측 state-dict 제거/구조 수정/재초기화 없음. 같은 기본384 model construction이며 입력shape만 차이. 일반 초기backbone 안내를 새 weights 교체로 해석하지 않음.
- source/config/data/weights 대응은 provenance.json 및 사전 고정 plan.json. FOLLOW/B4G config/m1_route.json hash는 두 과거 plan과 일치. GREEN은 combined road15 route, core는 원 bundle에 저장된 실제 perception route 그대로. GT는 replay 입력에 넣지 않음.

## 고정 자료와 검증 범위
- 모델 실행 전20장 고정: core11690/11692/11694/11696; GREEN12236/12291/12298/12305; FOLLOW5811/5817/5823/5829; B4G7163/7169/7175/7181; empty15795/15850/15857/15864. 추가그룹은 가용 원본의 first/1⁄3/2⁄3/last 사전선정.
- 핵심4는 failure 개발자료이고 독립 holdout 아님. 16장 Radar/pose/route 완비 → 실제 기존 association/selector replay. empty4는 RGB_ONLY → 차량후보/시각검토까지만. 반복추론은 독립 이미지로 합산하지 않음.
- false-near7289와7153 전체 원본 BGRA NOT_AVAILABLE. 따라서 해당 이상치에 대한512 detector 회귀는 NOT_VERIFIED. 다른 정상 B4G4장을 대체 성공증거로 쓰지 않음.
- 같은 source Camera/Radar frame/time 유지. replay clock=source+0.05s로 geometry/selection을 비교; 이는 새모델 실제 runtime freshness 검증이 아님. 현재 저장 replay의 max_age3.2s 사용은 geometry 분석 호출 설정이며 live inclusive0.25s를 바꾸지 않음.

## 384 baseline 및 핵심4
- 당시 core4 raw class/confidence/bbox와 새384 출력 **모두 exact equal**. 최대 score차0, bbox차0. 실제 동일trace/선택 재현;11696 valid absence 및 support4 탈락 재현. 따라서512 효과를 baseline 비재현과 혼동하지 않음.
|source|입력|raw/vehicle/assoc≥.10|실제 선택 class/confidence|support|exists/on_route|gap m|relative m/s|
|---|---:|---|---|---:|---|---:|---:|
|core-11690|384|206/31/7|truck / 0.104170|29|True/True|11.391193|0.953609|
|core-11690|512|180/30/8|car / 0.762458|34|True/True|11.393084|0.953551|
|core-11692|384|209/42/12|truck / 0.117585|37|True/True|11.498989|0.953654|
|core-11692|512|175/36/9|truck / 0.249408|38|True/True|11.499498|0.953648|
|core-11694|384|232/48/13|car / 0.383228|27|True/True|11.594917|0.953123|
|core-11694|512|182/32/7|car / 0.675553|27|True/True|11.594917|0.953123|
|core-11696|384|219/31/4|없음|0|False/False|—|—|
|core-11696|512|172/29/9|car / 0.695022|30|True/True|11.691243|0.953663|

- 11696 384: 전체차체 관련 bench.544455, 같은 bbox truck.087856<.10; car30.136312은 상단 부분만 포함하여 support4<6, 다른 적격차량3개는 support0. 최종없음. 새512: 전체차체 car0.695022 bbox[593.924561,378.833496,685.060730,455.787384], support30 → 기존 nearest P10 selector가 실제 index0 선택. truck25.139515도 전체차체이며 threshold통과. bbox 선택에 GT/수동선택 없음. 차체 bench혼동 감소를 시각확인했지만 전체scene bench출력이 모두 제거됐다는 뜻 아님.
- 512 frame11692는 가장 높은 confidence car가 아니라 기존 nearest-gap 규칙에 의해 truck.249408 선택. 기존 알고리즘 그대로임을 유지. 각후보의 bbox/원class/지원점/탈락조건은 각 frame.json 및 trace, 전체요약은 frame-comparison.csv.

## 부작용 / 가용 evaluator 결과
- 기존 core 정상3/3과 외부 정상12/12 관측 유지. 외부12장 gap 변화 최대 약0.004926m. 명확한 새 false-near 선택/관측상실은 이 자료에서 관측되지 않음. 전체class/bbox일관성 보장은 아님.
- GT가 있는 FOLLOW+B4G8장: 384→512 gap MAE0.034541→0.034479m, max0.080987→0.085913m; relative-speed MAE0.026036→0.026062m/s. GT IoU≥.5는8/8→8/8, ≥.7은7/8→6/8. minIoU .654542→.577711.
- 부정적 변화: FOLLOW5817 IoU .886807→.577711 (512에서 차체하단bbox 선택, support23→20); B4G7169 IoU .825964→.628244 (support12→9). 둘 모두 실제앞차와 겹치며 gap오차 각각.022070/.038836m로 유지. bbox 안정성 개선을 일괄 주장하지 않음.
- empty의 confidence≥.10 차량후보수 [1,1,1,1]→[1,0,0,0]. 384의 car는 좌측원경,512첫장 truck.134454 bbox[575.262146,341.795135,616.832520,373.303619]는 시각적으로 원경건물/도로변 영역을 포함하는 오검출. 후보수감소가 모든FP개선은 아님. 이4장은 동일프레임 sensorpose가 없어 selector/false-lead 결과 NOT_EVALUATED. GT라벨없는 나머지후보를 모두FP로 단정하지 않음.
- 384/512 각각 정상반복60/60 rawhash와selection이 해당 첫accuracy출력과 exact일치. 정확도는 각source 첫출력만사용; 좋은반복을 골라보고하지않음.

## 동일조건 시간/메모리
- 해상도별 first1 + warm10 + 첫accuracy20 + 정상측정60 =91호출. A=기존전처리+모델+후처리+bbox검증, CUDA synchronize 전후. B=저장Radar/pose association+selector. A60/B48 (empty12반복은B없음). PNG/JSON저장은별도20. 모델을 동시상주시켜 비교하지않음.
|구간 (ms mean/P50/P95/max)|384|512|
|---|---|---|
|A|21.047/15.718/49.037/52.367|21.283/20.092/27.207/51.230|
|B|3.239/3.149/4.702/5.730|3.068/3.248/3.801/4.493|
|warmup|16.732/15.075/21.019/21.658|32.538/34.971/47.720/50.707|
|file_png_write_ms|243.691/244.387/253.390/254.567|250.487/246.396/260.266/313.836|

- CPU model load384/512:2.086836/2.192132s; transfer .198643/.188341s; first inference1249.164/800.035ms. 첫호출은 process/cache/순서영향이 있어512초기화가 더빠르다고 판단하지않음.
- GPU peak allocated384/512=168,234,496/186,234,368 bytes; reserved195,035,136/226,492,416 bytes (정상60측정구간). CPU process lifetime maxRSS1,955,209,216/1,963,417,600 bytes (load포함, GPU와분리). OOM없음.
- 512 A median은15.718→20.092ms로 증가. A P95는이번표본에서낮지만 측정변동/순서가있으므로512가본질적으로빠르다고주장하지않음. 측정Amax양쪽<100ms는후속검증근거이며, CARLA동시부하/nominal10Hz/observation age≤.25s/실시간보장은미검증. 파일IO 약250ms는추론구간에포함하지않고별도로공개.

## 분석 실행 오류 / tests / 보존
- 첫384 시도: Windows경로구분자 때문에 inference0에서분석기중단. 다음384-run: route의yaw메타데이터를Point에넘긴TypeError, 추론16회후중단. analysis path표준화 및runtime와같이xyz만읽도록수정; 결과별디렉터리그대로보존. 모델/OOM/renderer/actual실패아님. 완료38491+51291+부분16=실제모델198회. 추가추론안함.
- 최초test의tuple/list표현비교실패는JSON표현정규화로만수정; 수치/geometry비교를완화하지않음. 최종 핵심경계5개Windows5/5,WSL5/5 PASS(동일5개를고유10개라하지않음). 자료hash/source stamp/원config/all16context/live384검사. production모듈변경없어전체suite재실행안함.
- 새분석source는 compare.py/replay_helpers.py/test_boundaries.py/summarize.py/visuals.py/prepare_resolution_comparison.py. provenance.json에hash. 20원영상/core4bundle hash불변; before.json의기존수정·미추적파일모두불변(handoff갱신전확인). 과거결과overwrite없음.

## 결론과 다음 행동
**A — 512 후속 actual 후보로 추천.** 실패source의실제차체선택복구, 정상관측유지, 가용GTgap/속도결과와측정비용이근거. 다만부분bbox/새empty오검출, false-near7289원본부재,소규모개발자료라는제약을명시. production detector/selector 검증이나 RED actual PASS 아님.
다음 행동 하나: 사용자 승인 후 동일 RED 시나리오에서 실제모델입력512만변경한 fresh actual1회를검토한다. 현재 live384유지,이턴자동actual없음. support/confidence/안전/시나리오유지. 다음실행에서는same-source원본보존과독립age/새false-near/빈도로오검출통과여부를관측해야함.

Evidence: plan.json, provenance.json, summary.json, frame-comparison.csv; 384-complete 및512-complete 각각원source별JSON/overlay. `512-core-11696-detail.png`는원본동일source의표시용crop이며모델입력crop아님. 512-contact.png/384-contact.png 및empty-detail로시각확인. 원본raw는기존results에그대로.

최종 Git 확인: main/471bf103610304c0f7cc41d445372a1e00e27396 유지, staged0, modified14/untracked83, index.lock없음. 시작시 existing 파일hash 대비 변경은 요청된 CHATGPT_HANDOFF.md 하나뿐. 원격조회/push없음. production/config/live default 변경0. 새 분석자료는 ignored results 아래 로컬 보존. 종료 차단사항 없음; 다음 actual은 별도 승인 필요.

---

이하 이전 작업 기록(당시 관측/판정 보존):

# RED lead-loss diagnostic actual — FAIL / 진단 bundle 확보 및 분석 완료

Run `m3combined-20260930-red-moving-lead-diagnostic-02`, fresh actual **1회**, 자동 재시도0. main `471bf103610304c0f7cc41d445372a1e00e27396` + 승인된 진단 소스. 이번 production/config/test 수정0, 정책 tuning0, commit/push/Notion0, staged0. 실행 전212개 source/config/test SHA256 고정 및 종료후 전부 불변. 기존 Windows/WSL208 PASS 로그 확인, 동일 전체 집합 재실행 안 함. 원본 red-moving-lead-01 FAIL 및 그 JSON/JSONL33개 hash 불변. 기존 M2·앞차·신호단독·GREEN 통합 제한적 PASS 유지. M3 전체 완료 아님.

## 실제 timeline와 판정

- 새 전용 PID17120, executable D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe, 생성UTC2026-09-30T05:36:04.8619714Z. 기본launcher/renderer override없음, RHI UNVERIFIED RECORD_ONLY. 독립baseline Town02 async/null/rendered/actor0 PASS. 기존 WSL perception환경/weights, B2B Natural lifecycle, spectatorON/no-catch-up/자연신호 mutation0 유지.
- config는 이전 actual과 byte hash동일. road15/lane1, gap8m, ego상한2m/s, FAST1m/s→RED SLOW.2m/s/16s제동 계획 불변. support6/confidence.10/P10/median/freshness inclusive.25/GREEN2/상실ABORT 불변.
- GREEN2 source11620/47.013079681s → consume11621/47.063079681s에 FAST 시작.
- 실패 source11696/50.813079737s → control11697/50.863079738s, cycle536, phase LEAD_GREEN. GREEN2 consume 후 **3.800000057s**. 같은번호·6초 실패를 기대하지 않았으며 새session이다.
- 실패 observation age **0.050000000745s**, stamp/coverage valid, detector SUCCESS/nonempty, 최종 exists=false/on_route=false. 기존 RED_EXPERIMENT_LEAD_UNOBSERVED로 command 시도 전 안전중단. **freshness/renderer/RED 제어 실패 아님**.
- command 시도536/반환536/완료536, STARTUP536/NORMAL0. RED 접근·독립cap 지배·정상감속·정지·SLOW16s예정제동 = NOT_EXERCISED. EgoGT속도0이며 startup hold를 RED정지로 인정하지 않는다. GTgap8.000000–11.677314m, ego정지선여유19.563262m, lead GT종방향속도0–1.045852m/s.

## bundle 완결성과 실제 route

진단 defaultON 실제 확인. 실패11696/직전valid11694/이전11692·11690 전체4source BGRA+JSON 저장. 각 RGB3,686,400bytes, 원본 SHA256과writer receipt 전부일치. source/control을 혼동하지 않았고 source10419 원본의 소급복원도 아님. metadata가 source별512KiB미만이며 missing/secondary/scheduler observer/association sink error 모두0. peak RGB payload14,745,600bytes, eviction264회. 직전valid는보호, 실패pin 우선순위 유지. Python전체RSS/실시간 보장은아님. 기존대표이미지재배정 안에서 run전체119,826,695bytes <200MiB. 첫원본 저장·정상event도유지.

실제 selector가 기록한 확장인지route35points/32.719038593m/hash `0509aebe1a99b8c73436847d40c522b18783660aec767644adc8c14ce1315c9b`; 제어route19.066435095m/hash `86f42b14f3407b657418679c3b30299d315f1630ab71aac821a8f2ee053eb19b`. lane half width2m. Bundle에 실제 points/config/sensor/Camera-Radar-pose동일source시각 보존. max_age3.2s는기존Shadowhistory한계이며 실제controlfreshness.25s를대체하지않는다.

## 실제 후보표와 직접 원인

|source|raw출력|vehicle후보(.05)|association(.10)|전체Radar|최종|
|---|---:|---:|---:|---:|---|
|11690|206|31|7|57|선택성공|
|11692|209|42|12|62|선택성공|
|11694|232|48|13|47|candidate0 선택/support27|
|11696|219|31|4|49|적격0/valid absence|

실패source11696 실제 selector branches:

|frame-local index|class/confidence|bbox xyxy(px)|실제support|첫탈락|
|---|---|---|---:|---|
|26|car/.144294|621.549,359.904,642.106,372.947|0|NO_RADAR|
|29|car/.137740|612.288,358.627,629.951,372.631|0|NO_RADAR|
|30|car/.136312|602.081,382.194,683.295,413.039|4<6|INSUFFICIENT_SUPPORT|
|45|car/.107999|616.410,364.644,636.211,375.605|0|NO_RADAR|

4개 후보 모두 gap/relative speed/route projection은 NOT_EVALUATED. route rejection0. Candidate30 원 point refs24/25/35/48, geometry valid/velocity eligible, ambiguity false. Depth11.681468–13.075420m, radial.952425–.953507m/s. 기준 변경 없음.

직전11694 선택candidate0: confidence.383228, bbox594.989,385.433,684.571,454.101, support27, P10gap11.594917m, median.953123m/s. route lateral−.084756m/distance.084756m ≤2m, 모두PASS. 같은 index를 영속 물체ID로 해석하지 않는다.

### 입력이 발생한 원인: 확인된 범위

두 source의 전체 RGB를 실제로 열었다. 앞차는 모두 중앙 앞에 보이며 명확한 전체 가림은 관측되지 않았다. 실패 car30은 차체 상부만 감싸며 다수의 하부 Radar 투영점은 bbox 밖이었다.

저장 raw 출력에서는 차체 전체에 가까운 상자가 **bench**로 분류됐다: raw0 confidence .544455/raw11 .205430. vehicle class mapping 대상이 아니다. 같은 상자의 **truck raw69 confidence .087856**은 vehicle 후보이지만 association .10 미만으로 제외됐다. raw0/69의 bbox595.589,393.791,683.985,453.847에는 동일frame 기하 분석으로29 Radar점이 들어간다. depth11.581748–12.342041m, radial .951217–.954070m/s. 이 계산은 분석용이며 부적격 후보를 runtime 판단에 되넣지 않았다. 전체 Radar49점을 candidate30 support4와 혼동하지 않는다.

A. **직접 원인 확정**: class/confidence 통과4개 bbox의 support0/0/4/0으로 적격후보0이 됐고 기존 안전중단이 작동했다.
B. **상위 원인 관측**: 전체 차체 상자의 class/confidence 및 남은 car bbox 범위가 변했다. 단순 Radar 전체 부족이나 route 길이 문제가 아니다. 모델이 왜 이런 출력을 냈는지(입력 축소/외관/도메인 차이 등)는 NOT_CONFIRMED. 과거10419도 같은 원인이었다고 단정하지 않는다.

## 동일 config replay와 영상

4source 모두 저장 VehicleShadowResult부터 실제 production association을 다시 실행하여 filter trace/association 완전 일치. 그 결과로 SensorLeadFrame을 구성하고 실제 selector 반환값/전체trace도 완전 일치했다. GT입력0/새 RF-DETR 추론0. 원 Radar값은 같은frame association의 raw detection을 원래 순서로 복원했으며 arrival monotonic은 이 순수 계산에서 사용하지 않는다. Replay clock은 valid의 기록 measurement_age와 실패control-source차로 구성했고 측정stamp는 바꾸지 않았다. 별도 selector를 구현하지 않았다.

로컬원본: `results/m3/m3combined-20260930-red-moving-lead-diagnostic-02/lead-loss/00011696.bgra`, `00011694.bgra` 및 동일이름 JSON 포함4source.
파생영상: `results/m3/m3combined-20260930-red-moving-lead-diagnostic-02-checks/11696-original.png`, `11694-original.png`, 각각 `-overlay.png`/`-detail.png`. 각 영상에는 해당source의 bbox/Radar만 표시했다. cyan=bbox내부, magenta=외부. 원BGRA 불변, GTbbox 대입없음. 전체표·hash는 bundle-analysis.json/assessment.json. Windows 분석환경에 Pillow가 없어 기존 WSL 환경으로 처리했으며 설치0. 분석스크립트 최초 constructor 인자 순서 오류를 수정한 뒤 offline replay완료; actual 실패와 별개다.

## 진단 처리시간과 종료

실패frame scheduler enqueue→start 약 .057ms, processing25.895ms(backend내22.578ms), publication age0. result ready→assembly시작13.802ms, assembly4.788ms(진단직렬화 포함구간, 단독 내역 미측정). 실패관측age .050s; 전체control 최대lead age .200000003s/signal age .050000001s. freshness 초과가 아니다. ON/OFF actual비교는 하지 않았으므로 진단부하0 또는 일반실시간 보장을 주장하지 않는다.

RGB/Radar callbacks각567, lead observations268중267exists/1absence. 기존 안전제동→cleanup→bundle쓰기. collision0,8개 owned actors destroy/absencePASS, unexpected0, front/detector drain오류0, settings/weather/spectator복원PASS, 독립post Town02/async/null/rendered/actor0. 14:37:49.918KST identity 재확인 후 전용PID17120의3개window에 정상WM_CLOSE1batch, 강제종료0. supervisor14:37:51.273에 **exit0** 확인. 새Process handle의 exitnull과 구분한다. OS최종 CARLA프로세스0, ports2000–2002 listener0.

## 다음 최소 후보 하나 — 미구현·미실행

**저장 source를 이용한 detector 입력 해상도384→512 단독 비교**를 다음 후보로 제안한다. 전체 차체의 vehicle class/confidence를 유지하지 못한 입력을 확인했으므로 support완화나 absence무시 대신 detector bbox의 개선 가능성을 먼저 평가한다. 효과는 미확인이다. 부작용은 추론시간·GPU메모리 증가, freshness .25s 제약 악화, false positive/bbox 변동이다. 별도 승인 후 동일weights/이미지/threshold로 class·bbox·support와 latency를 비교하고 기존 false-near 회귀도 확인해야 한다. 이번에는 채택·구현·새 추론·재actual 모두 하지 않았다.

승인 actual1회를 소진했고 추가actual0. 안전종료 완료, 잔존서버 없음. 다음 행동은 이 한 가지 후보의 오프라인 비교 범위를 검토하는 것이다. 자동 진행하지 않는다.

---

# 앞차 상실 진단·source 원본 보존 — OFFLINE VERIFIED

갱신: 2026-09-30T14:19:18.199601+09:00. main `471bf103610304c0f7cc41d445372a1e00e27396`; commit/push/Notion0, staged0. **이번 CARLA actual0회, 실제 모델 추론0회**. 이전 기록은 당시 관측으로 그대로 보존한다.

## 원본 FAIL과 재분석 한계

`m3combined-20260930-red-moving-lead-01` = FAIL 유지. source10419를 control10420에서 소비하며 RED_EXPERIMENT_LEAD_UNOBSERVED 안전중단. age 약0.050000001s, stamp/coverage valid, detector 정상/nonempty이나 최종 exists=false/on_route=false. freshness/renderer/RED 제어 실패가 아니다. 실제 앞차 소실이나 route rejection도 확정하지 않는다.

GREEN2 소비10300/47.455363534s → 실패10420/53.455363624s =6.000000089s. 마지막 완료control10419; command 시도/반환/완료636, STARTUP636/NORMAL0. lead 진행5.876093m, lead front 정지선 전0.794769m. gap8.000000–13.876033m, ego GT hold0, ego 정지선 여유19.563262m. RED 접근/감속/정지 NOT_EXERCISED. detector318 정상 nonempty, 선택317/absence1, RGB/Radar각667. collision0, cleanup/복원/post actor0/server exit0 유지. M2·앞차·신호 단독·GREEN 통합 제한적 PASS 유지.

|source|전체 RGB|detector 원후보/출력|same-frame Radar|sensor ego|association|최종 selector|
|---|---|---|---|---|---|---|
|10413|NOT_SAVED|NOT_SAVED|49점|저장됨|NOT_SAVED|저장됨|
|10415|NOT_SAVED|NOT_SAVED|54점|저장됨|NOT_SAVED|저장됨|
|10417|NOT_SAVED|NOT_SAVED|53점|저장됨|NOT_SAVED|candidate24/bbox 등 저장됨|
|10419|NOT_SAVED|NOT_SAVED|49점|저장됨|NOT_SAVED|valid absence 저장됨|

근거: 원본 front/packets.jsonl, signal-ticks.jsonl, sensor-lead-observations.jsonl, 이미지 inventory와 전체 JSON/JSONL 확인. `results/m3/red-lead-loss-diagnostics-20260930/input-availability.json`에 상세 기록. scenario/front config 및 source/config manifest는 존재하지만 당시 실제 selector route runtime hash는 NOT_SAVED. 소스 연결과 고정 config는 runtime attestation을 대신하지 않는다. 네 frame 모두 입력 불완전으로 전체 association/selector replay는 수행하지 않았다. 부분 inventory 분석이며 다른 영상/새 추론으로 대체하지 않았다. support/route/후보 중 구체적인 탈락 원인은 UNKNOWN.

## 실제 분기 진단과 route 연결

- m3_radar_camera.py의 기존 validity/confidence 필터 분기에서 후보 index/class/confidence/bbox 및 통과/탈락을 optional sink에 전달한다.
- m3_sensor_lead.py::select_lead(...,trace=None)의 기존 검사 순서와 short-circuit를 유지한다. 실제 Radar point 참조, ambiguity/eligibility/support count, 계산한 P10/median, route projection/기준/결과, tie/farther 선택 이유를 기록한다. 앞 단계에서 탈락해 실행하지 않은 값은 NOT_EVALUATED. 입력 후보 없음은 NO_SELECTOR_INPUT_CANDIDATES이며 raw detector empty와 구분한다.
- m3_detector_adapter.py::consume_sensor_lead는 source당 기존 selector 한 번만 호출하고 동일 결과를 진단한다. 기존 observation/후보 순서/동률 처리 불변. compact stage summary와 기존 selection diagnostics도 종료 파일에 보존한다.
- 실제 RED configure → parent configure → consume → selector를 통과하는 테스트에서 확장 인지 Route 객체/points hash 전달을 확인했다. 짧은 control route/endpoint는 불변이다. 이것을 과거 run의 runtime hash 확인 또는 짧은 route 원인 확정으로 표현하지 않는다.
- Camera/Radar/pose source frame/time, session/sensor/config, 원 ScheduledResult(raw detector outputs/candidates 포함), association, 실제 route points/hash를 연결한다. GT bbox/actor/gap은 진단 입력에 추가하지 않는다.

## 상실 bundle과 예산

새 m3_lead_loss_evidence.py는 최근 completed source 최대4개의 immutable RGB 참조를 유지한다. scheduler publication hook은 참조만 전달하고 callback에서 PNG/RPC/IO/추론을 하지 않는다. active/pending 입력은 기존 scheduler 상한을 따른다. 직전 valid source를 보호하며 나머지 오래된 entry는 퇴출한다.

RGB retained payload 최대14,745,600bytes, encoded metadata frame당512KiB/총2,097,152bytes. 이 수치는 payload/직렬화 metadata 예산이며 Python 전체 RSS나 일반 실시간 보장은 아니다. disk reserve16,859,136bytes를 기존 정상 RGB5장분18,432,000bytes에서 재배정했다. 정상 sample max10→5, 저장 간격480→1200; 센서/detector 주기 변경이 아니라 대표 evidence 빈도 변경이다. event7장과 기존200MiB 상한 유지.

runner에서 기존 require_observed_lead 예외 직전 실패source F와 직전 valid를 우선 pin한다. control F+1의 최신 이미지를 대신 저장하지 않는다. 작은 참조 확보 → 기존 safety brake → close/cleanup → bundle finalization 순서이며 추가 tick/다음 이미지 대기 없음. 기존 RawWriter로 `<run>/lead-loss/<source:08d>.bgra` 전체 원본 및 동일 source `.json`을 배타 생성한다.

RGB 저장 receipt를 metadata write보다 먼저 기록한다. metadata 초과/비직렬화 값/이미지 또는 trace IO 실패는 secondary_errors/missing으로 남고 primary lead-loss를 덮지 않는다. 퇴출/누락 source는 SOURCE_NOT_RETAINED이며 다른 frame으로 대체하지 않는다. default=str/unknown 필드 삭제 없음. observer/sink 오류도 별도 기록한다. 기존 confidence/support6/P10/median/route/corridor/freshness/HSV/GREEN2/상실 ABORT/Behavior/Controller/Localization 유지.

## 오프라인 검증

신규 tests/test_m3_lead_loss_evidence.py **13개** 포함, 고유 ID 기준 관련 **Windows208/208 PASS, 기존 WSL perception환경208/208 PASS**. 같은 집합을416개로 합산하지 않는다. 로그·ID·실행 스크립트는 `results/m3/red-lead-loss-diagnostics-20260930/`의 windows-regression.txt, wsl-regression.txt, 각 test-inventory.json, run_tests.py. Windows D:/CARLA/client-check/Scripts/python.exe, WSL Ubuntu-22.04 /home/taeho/.venvs/m3-perception-rfdetr/bin/python. 실제 모델이 아닌 명시적 backend 대역이다. 전체 suite/새설치 없음.

확인 경계:
1. trace ON/OFF 동일 selected/exists/on_route/gap/속도/source/예외 및 Route.project 호출 횟수. short-circuit 뒤 NOT_EVALUATED.
2. nonempty detector이나 전체 후보 탈락, support5 reject/6 accept, route/geometry/velocity/미매칭/동률 분기.
3. 실제 scheduler thread의 immutable packet 참조 전달, source당 selector 한 번.
4. 실제 RED runner + 상속 apply_control 변환 + 기존 RawWriter/JSON 경로. source2006 상실을 control2007이 소비할 때 source2006/직전 valid2005 저장, 2007로 대체하지 않음. 브레이크·cleanup 후 writer 실행, FAIL result 재로딩 확인.
5. 확장 인지 route가 실제 selector까지 전달되며 control route 불변.
6. RGB/trace write 예외에도 primary 보존, 실패 cycle 완료 집계 제외, secondary 저장 오류 기록. metadata budget/타입/퇴출 경계도 확인.

최초 신규8개 중1개는 테스트 기대 route 길이 소수 리터럴과 계산값 마지막 자리 차이였다. actual config 계산 기준으로 fixture만 고쳤고 production tolerance/선택 기준은 변경하지 않았다. 초기 new-tests-first.txt 보존, 최종 기준은 위208개 로그다. Handoff 작성 중 Python tzdata 부재로 첫 문서 작성이 실행 전 실패했고, 새 설치 없이 KST 고정 UTC+09:00 표기를 사용했다. 테스트/actual 결과와 무관하다.

## 보존과 재개

원본 JSON/JSONL33개 SHA256 불변. 원본 inventory194개/109,757,443bytes. 기존 STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG/과거 보고서와 unrelated는 이번 작업에서 변경하지 않았다. 이전 미커밋 파일 중 RED runner/adapter/test3개와 Handoff만 이번 범위에서 갱신; 그 외 새 진단 module/test 및 production 연결 변경. raw 삭제/교체 없음. Git diff --check PASS(기존 LF/CRLF 경고 별개), HEAD 불변, staged0. preservation-check.json 참조.

**다음 행동 하나:** 진단 bundle이 준비된 동일조건 actual1회 실행 승인 여부를 검토한다. 이번에는 실행하지 않았다. 다음 상실에서 어떤 후보가 어떤 값으로 어느 조건에서 탈락했고 그 source의 영상/Radar가 무엇인지 확인할 수 있다. 저장/수신/퇴출 한계는 명시적으로 남긴다. 이번 OFFLINE VERIFIED는 실제 원인 확정·RED actual PASS·runtime 지연 보장을 뜻하지 않는다.

---

# 최종 종료 확인 — 2026-09-30 13:37 KST

Actual1회 FAIL 보존, 추가actual0/실패후runtime수정0. main/471bf103610304c0f7cc41d445372a1e00e27396, staged0, modified9/untracked81. 실행source138개 hash불변, 비교한기존working파일89개 중 허용문서외 내용변경0. Commit/push/Notion0. OS현재CARLA프로세스0/2000–2002listener0, 전용서버supervisor exit0. 완료receipt: results/m3/m3combined-20260930-red-moving-lead-01-checks/completion.json 및 os-final.json. 다음actual 자동실행금지.

---
# RED + moving lead actual — FAIL / 2026-09-30

Run `m3combined-20260930-red-moving-lead-01`. Fresh server/session/runner actual **1회**, 자동 retry0. 시작13:30:30.574 KST, runtime/finalization 종료13:31:20.888, 정상 서버종료13:32:53.740. **Failure layer = CRITICAL_LEAD_OBSERVATION_LOSS**. GREEN 선행 이동 중 fresh sensor-only 선택이 valid absence로 바뀌어 require_observed_lead가 ABORT. RED 기능/제어식/renderer 실패로 확정하지 않는다. **RED 독립제한·moving-lead 동시구간·정상 RED 감속/정지 = NOT_EXERCISED**.

M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 신호단독 LIMITED ACTUAL PASS, 기존 GREEN+정지앞차 보호/재출발 LIMITED ACTUAL PASS 유지. 모든 과거 FAIL 유지. M3 전체완료 아님.

## 실행 전 확인·최소 변경

main/471bf103610304c0f7cc41d445372a1e00e27396 + 로컬 RED 준비본. Windows와 **실제 WSL perception환경 각 고유75/75 PASS**, 두 환경을150개 고유테스트로 합산하지 않는다. 최초 Windows83 집계는 import된 중복집합 포함, 이후 명시적 클래스/ID로75개 실행. 이전 Windows75와 이번75도 새75개라는 뜻이 아니다. 첫 WSL shell quoting 실패는 Python실행 전 오류였으며 actual/테스트 실패가 아니다. 전체suite/새설치/새plant식별 없음.

핵심은 실제 runner startup/normal, 상속 apply_control/변환/writer/failure, GREEN2→RED→16s제동, RED미도착 상태에서도13.25초초과감독, valid absence/stale안전경로. 앞차0.2m/s를 정지로 오인하지 않도록 예정제동 phase 이후에만 최종hold 인정.

Actual 전 evaluator를 고정: **3개 이상 연속sample / ≥0.10s** 동안 strict signalcap<lead/endpoint, 유효fresh 관측, 실제 lead종방향속도>0.05m/s 및 전진변위>0.005m, ego sensor/GT속도와 target의 감소. 이는 단일 잡음표본 배제용 관측근거이지 production성능기준이 아니며 정지hold1초를 감속gate에 적용하지 않는다. 실제결과를 보고 완화하지 않았다. 구간시작/끝frame·시각·각cap 저장구조는 준비됐으나 이번actual 해당구간0.

GREEN2/RED source·consume simulation시각과 lead명령monotonic시각 분리. 실제 MKZ local bbox8corner를 과거성공값과 exact비교하고 초기gap검사 추가; 준비통과. 전체corner road15/lane1/nonjunction 및 margin/제동예산감독 유지. 추가event7장/선택sample10장으로 기존4+13과 **합계bytes동일** 재배정. Event는 trigger와 실제소비image frame을 따로기록하며 다른frame bbox합성 금지.

수정은 RED전용 evaluator/adapter/runner/tests 4개, 기존Controller/Behavior/Localization/estimator/shared운용코드 변경0. Scenario/perceptionroute/기하준비script 해시는 이전manifest와동일. 실행직전 src/scripts/config **138파일SHA256 manifest**, 실행후 차이0. WSLPython3.10.12/CARLA0.9.16/RF-DETR1.10.1/torch2.10.0+cu128, 기존weights d8d6b9ee…7440d, 설치0. Defaultlauncher/spectatorON/no-catch-up/자연주기mutation0/RHI UNVERIFIED RECORD_ONLY 유지.

## 실제 timeline — simulation과 monotonic 분리

- Detector window anchor frame9783, simulation21.605363149s.
- GREEN2 source frame10299/47.405363534s → consume frame10300/47.455363534s.
- Lead FAST 명령: 같은consume frame/time, monotonic112.895555283→112.895640776, 정상반환. 요청1m/s, 실제속도와 구분.
- 마지막완료 frame10419/53.405363623s, ego여전히STARTUP hold.
- **실패 cycle636/frame10420/53.455363624s**: 신호source10419, leadsource10419 둘다53.405363623s, age0.050000001s. 새lead `exists=false,on_route=false,gap=null,relative_speed=null`, stampvalidTrue, coverage_validTrue/invalid_reasonNone.
- GREEN2소비→중단 **6.000000089s**, 다음RED미도달. 12.5–13.25초 시간가정은 이번에 위반되지도 검증되지도 않았다. FAST이후SLOW/STOP명령0. GREEN정지선통과도 아직미도달.
- phase.update에서 require_observed_lead가 예외 발생하여 실패cycle명령시도False; finally ego긴급제동과lead close제동/정리 수행. 마지막636개명령 시도/반환/완료636, **STARTUP636 / NORMAL0**. finally제동을 완료cycle에 합산하지 않는다.

|control frame|sim time|signal source / age(s)|lead source / age(s)|lead exists|lead longitudinal m/s|lead front vs line m|
|---|---:|---|---|---|---:|---:|
|10414|53.155363619|10413 / 0.050|10413 / 0.050|True|1.045426|-1.043320|
|10415|53.205363620|10414 / 0.050|10413 / 0.100|True|0.954078|-0.994659|
|10416|53.255363621|10415 / 0.050|10415 / 0.050|True|1.045426|-0.943374|
|10417|53.305363622|10416 / 0.050|10415 / 0.100|True|0.954078|-0.894714|
|10418|53.355363622|10417 / 0.050|10417 / 0.050|True|1.045426|-0.843429|
|10419|53.405363623|10418 / 0.050|10417 / 0.100|True|0.954079|-0.794769|
|10420|53.455363624|10419 / 0.050|10419 / 0.050|False|실패cycle 평가 전|실패cycle 평가 전|

직전lead source10417는 gap13.807571m/relative speed0.953502m/s, candidate24/bbox[600.978,387.084,679.390,443.084]. Source10419 detector ready monotonic119.408723599→assembly119.420160559–119.420304812, latency약11.437ms. **freshness 초과가 아니다.** Detector318/318 successful nonempty이지만 차량후보가 있다는 것과 적격lead가선택됐다는것은 다르다. 318개lead관측 중317exists/1absence.

원인확정 한계: 저장lead기록은 최종selection/evidence만보존하고 candidate별support/route탈락diagnostics를 포함하지 않는다. failedframe전체RGB와candidate 원본도 선택저장대상이 아니었다. 따라서 support부족/경로필터/후보bbox변화/가림을 임의확정하지 않는다. 추가추론/replay/수정/실행0. GT로관측을대체하거나absence를실제앞차없음으로해석하지 않았다.

## 실제 수치·범위

- 마지막완료까지lead전진 **5.876093m**, 종방향속도0–1.045852m/s. Leadfront는정지선전0.794769m. 예정0.2m/s구간/16s제동 미실행.
- Ego GT속도0–0, 선여유 **19.563262m** 일정. 이것은startup정지이며 정상RED정지위치/hold/최종속도로 인정하지 않는다. ABORT제동후최종차속 NOT_RECORDED.
- 최소/마지막완료GTgap **8.000000/13.876033m**. 전체차체 최소road s 12.507089m, 최소횡lane여유1.068116m. 마지막완료전geometry위반0.
- 완료cycle 신호age최대0.050000001s, lead최대0.150000002s. criticalabsence1, freshnessINVALID0, collision0, GTdecision0. 일반safe-cycle콜0이나 **finally안전개입있음**을구분한다.
- RGB/Radar callback667/667, detectorprocessed318, failed0/superseded0/skippedbusy0. 실제인지두경로는동작했으나 lead연속유지FAIL.
- 첫raw frame9754/20.155363128s 즉시보존·무결성PASS. `first-image/00009754.bgra`, preview `first-image/first-preview.png`.
- Event FAST trigger/image10300 보존. Detectorstride가해당evenframe을처리하지않아 association-events=[]; 다른frameoverlay를만들지 않았다. 아직발생하지않은crossing/RED/hold/brake/종료successevent를가짜로채우지 않았다. 총원본결과bytes **109,757,443** <209,715,200.

## Lifecycle / OS 종료

Collision조회정상0, detector drainPASS(worker_aliveFalse), sensor finalizationPASS, owned actor없음/예상외dynamic actor없음. Settings/weather/spectator복원PASS, 독립post Town02 async/null/rendered actor0. 자연신호 mutation0; 동적색상동일성복원을주장하지 않는다.

전용PID14300, `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`, createdUTC2026-09-30T04:29:44.6124198Z. 첫종료신원비교는PowerShell JSON날짜자동형변환때문에중단되어메시지0; 원UTC문자열유지로경로/생성시각exact재확인후 WM_CLOSE를해당PID의3개window에한batch전달, 강제종료0. 서버supervisor receipt **exit0**, 현재listener2000–2002없음. OS정리와runtimeFAIL은독립이다.

`detector-shutdown.json`의 inherited `actual_shadow=NOT_RUN`필드는이번actual상태를갱신하지않는scheduler기본metadata다. 원본수정없이 위callback/processed/frames근거로실제실행318건을명시한다.

## 보존과 다음 결정

원본result/statusFAIL및raw불변. 기존성공/실패삭제0, 실제실패후runtime소스수정0. Commit/push/Notion0, staged0. Handoff는로컬만갱신. 테스트·환경·manifest·assessment·종료receipt는 `C:/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex/results/m3/m3combined-20260930-red-moving-lead-01-checks/`, raw는 `C:/Users/thk0631/OneDrive/Desktop/2026-2-2/프로그래밍프로젝트-Codex/Codex/results/m3/m3combined-20260930-red-moving-lead-01/`.

**다음 행동 하나:** critical lead-loss frame10419의 후보별 탈락근거가 누락된 범위를 확인하고, 진단기록만 최소 보완할지 승인받는다. Support/freshness/route/HSV tuning이나다음actual은자동수행하지 않는다. 이번결과만으로단일순간absence를허용하도록정책을완화하지 않는다.


---
이하는 과거 관측/준비 기록이며 현재 실행승인이 아니다.

# CURRENT HANDOFF — RED offline foundation / 2026-09-30

최종 확인: main/471bf103610304c0f7cc41d445372a1e00e27396, staged0, modified9/untracked80. 기존 unrelated 파일내용불변, 신규RED source7개 로컬미커밋. git diff --check 통과(기존파일 LF/CRLF 경고만). Actual/Client/RPC0, source manifest와 completion은 results/m3/combined-red-offline-20260930/에 보존.

# road15 RED + moving lead — 최소 오프라인 준비 / 2026-09-30

기준 `471bf103610304c0f7cc41d445372a1e00e27396`. 기존 GREEN 통합 LIMITED ACTUAL PASS와 과거 FAIL 유지. 새 서버/Client/RPC/actor/tick/추론0, commit/push/Notion0.

**GEOMETRY: FEASIBLE** (등록 차체·경로·제동 가정 범위). **TIMING: FEASIBLE_WITH_ASSUMPTIONS**. **OFFLINE CONNECTION: VERIFIED**. **ACTUAL: NOT_RUN**. 준비 완료는 actual 성공/보장 또는 실행 승인이라는 뜻이 아니다.

## 선택한 단일 시나리오

정지 ego와 기존 초기8m gap/lead pose에서 자연 비GREEN→fresh distinct GREEN2를 관측하고 lead1m/s 출발. 관측된 다음 fresh RED에서 ego 정상 제어를 해제하고 lead0.2m/s로 전환, 그 후16s 이동하고 brake1로 종료한다. ego 요청상한2m/s, Behavior/Controller/Localization/P10/median/support6/HSV/freshness.25/센서/lifecycle/pacer/renderer는 그대로다. 모든 준비 hold는 STARTUP이며 정상 RED 정지에 합산하지 않는다. Lead 정지 후 양 차량의 기존≤.2m/s≥1s 확인까지 관측하며 최대120s.

GREEN2부터 다음RED까지12.5~13.25s 범위 밖이면 scenario assumptions FAIL/안전중단. 이 값은 자연GREEN10s+YELLOW3s와 센서 경계 지연에 근거한 **새 scenario 시간창**이며 freshness를 바꾼 것이 아니다. GT색/미래전환시각은 ego 입력에 사용하지 않는다. 현재 sample이 fresh RGB RED인 뒤에만 ego 출발한다. 녹색동안 lead의 선통과는 evaluator에서 따로 확인하고, 선을 아직 넘지 않았는데 RED가 되면 PASS하지 않는다.

## 좌표·차체·도로 근거

설치 Town02.xodr SHA256 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`와 local carla.Map만 사용. stop s11.7158635, road15/+1 진행은 감소s, junction242 경계s0. 진행축 기준 선이전 front 음수/선이후 양수, ego distance d는 선이전 양수. 경로 누적거리 q는 ego초기중심0에서 진행방향 증가한다. s, q, 범퍼 위치는 혼용하지 않는다.

차체는 성공run의 실제8개 corner(길이4.892382m, 폭1.836713m)를 사용했다. Lead 초기중심s20.823481, 앞범퍼 선전6.670862m/뒷범퍼 선전11.563255m. Lead 고정yaw90.077835°와 차선변화를 반영해0.05m 이동마다 전체8corner의 road15/lane1/nonjunction와 lane 여유 검사. 최대계획 이동16.45m=13.25×1+16×.2, 추가제동예산.25m를 더한16.70m에서도 전체차체 road15 유지(도로끝까지 최소 약1.683m). 검사범위의 횡방향 최소여유1.054m. 등록 허용범위 rear≥−11.8m/front≤10.5m, 차체corner road s/lane margin≥.25m. 중심만 검사하지 않는다.

실제 성공lead 요청1m/s의 마지막 이동속도.954044m/s, 제동후추가이동.022049m를 참고했다. 이번.2m/s 제동을 실제검증한 것은 아니며 .25m는 보수적 **계획 예산**이다. runtime은 움직이는차의 front+.25≤10.5를 감독하고 초과시안전중단한다. 빠른 실제속도/지연으로 예산을 넘으면 계획실패이며 감독을 완화하지 않는다.

Ego config/m3_combined_road15_route.json은 byte변경0. 누적길이19.0664m, 종점중심은 선전2.9367m. 인지 route만 기존 prefix전부+road15/+1 canonical s1까지 확장한다. 이 확장은 ego tracking/endpoint/실제주행허용을 넓히지 않는다. Whole-dict prefix, road/lane/section/nonjunction/order/connectivity, 기존 전체route gate를 runtime loader 뒤에 검사. Local 검사는 등록된 stop1개를 사용했고 다른 신호의 전부열거는 이후 fresh runtime에서 기존 gate가 담당한다.

## 상대 시간표 — 계획값, 실제 주행 결과 아님

t=lead 출발(GREEN2)0, 다음RED r≈t13. ego front는 선전 음수, cap열은 lead/signal/endpoint/최종(m/s). 표의 위치는 요청속도 명목 lead와 **기존 신호단독 실제 ego 궤적을 대입한 비교**다. 예측용 GT로 runtime 제어를 보정하지 않는다.

| 단계 | 상대 시각/trigger | ego front | lead front / rear | gap | lead front→road 끝 | cap / 실제 제어 구분 |
|---|---|---:|---:|---:|---:|---|
| lead 출발 | t0, 비GREEN→fresh GREEN2 | −19.563 | −6.671 / −11.563 | 8.000 | 18.387 | 준비 hold0; 정상cap평가 미사용 |
| lead 선통과 | t≈6.671 (실제.954라면≈6.99) | −19.563 | 0 / −4.892 | 14.671 | 11.716 | ego 준비hold0 |
| ego 출발·lead 저속전환 | fresh RED, r0 (t≈13) | −19.563 | 6.329 / 1.437 | 21.000 | 5.387 | 2 / 2 / 2 / 2 |
| RED 독립감속 개입 | r≈9.80 | −2.955 | 8.289 / 3.397 | 6.352 | 3.427 | 2 / 1.955 / 2 / 1.955 |
| ego 연속정지hold 완료 | r≈11.85 | −1.998 | 8.699 / 3.807 | 5.804 | 3.017 | 1.870 / 0 / 1.937 / 0 |
| lead 이동 종료·제동 | r16 | −1.998 | 9.529 / 4.637 | 6.634 | 2.187 | 2 / 0 / 1.937 / 0 |
| 양차 종료hold | r≥17, 실제 정지 확인 | 약−1.998 | 제동coast별도측정 | 별도측정 | 별도측정 | 정상RED정지 유지; exact0요구추가없음 |

Ego 정지의 첫≤.2 crossing 약r10.15는 일시 crossing이며 연속1s hold 완료r11.85와 구분한다. Nominal에서는 앞차가 움직이고 ego>.2인 독립감속 표본19개=.95s, 정지hold완료 후lead이동여유4.15s다. 기존관측RED창32.25s라면 r17 종료까지15.25s 여유지만 다음 세션 같은창을 보장하지 않는다. RED가 먼저 끝나면 UNKNOWN/green brake로 성공을 대신하지 않고 종료한다.

## 소수 후보와 불확실성

Slow .1/.2/.3m/s만 비교. .1은 공간은넓지만 앞차제한이 더오래개입하고 저장궤적과목표속도가달라진다. .3은 preRED13.25s+16s+제동.25의 총이동18.30m로 승인body범위초과. .2를 선택했다.

명목.2에서는 기존 신호단독 궤적에 실제 SignalControl/Behavior/Controller를 적용한 target차이0이다. 궤적을1/2초 늦춘 가정에도 hold완료12.85/13.85s로 lead종료16s전이다. 그러나 실제lead .954m/s를 적용하면 목표속도차이최대.118726m/s, 더보수적인 fast12.5s×.95/slow.15/ego2s지연 조합에서는.596726m/s이다. 후자의 고정궤적상독립감속은r12.55부터.30s만 남는다. **이 경우 원래ego궤적이그대로나온다고볼수없다.** 명목실현가능성과모델오차여유를분리하며 general real-time/동역학보장없음.

추가 단순 선형plant 식별 시도는 brake 계수 부호가 비물리적이고 residual RMSE1.514m/s²라 채택하지 않았다(plant-fit.json). 새모델/필터/튜닝으로 확대하지 않음. 최종TIMING은조건부로만평가하며 actual에서 lead실제진행/감속/시야/지연을측정해야한다.

## 시야·관측 실패

기존카메라기하와차체로340개저장궤적표본을확인: lead/lamp ROI340/340, leadcorner최대방위각8.731°, lamp8corner ray의lead cuboid가림0. 이는정적직선·차체상자근사이며 실제RGB빛/픽셀가림·Radar반사6점·detector검출성능보장이아니다. 새 inference 없음.

RED 전용 require_observed_lead는 source/freshness/coverage검사에 더해 exists/on_route를필수로요구한다. 기존selector의valid absence를고치지않고, 이한대존재시험에서는가림/경로이탈/support부족/후보소실을 RED_EXPERIMENT_LEAD_UNOBSERVED로구분한다. GREEN 출발후 missing/stale/UNKNOWN은중단·finally안전제동·FAIL보존. GT대입/lead비활성/CRUISE대체없음. critical상실의안전정지는정상RED성과에합산하지않는다.

## 구현·오프라인 경계

신규파일만 추가: config/m3_combined_red_scenario.json, config/m3_combined_red_perception_route.json, src/autonomy/m3_combined_red.py, src/autonomy/adapters/m3_combined_red_adapter.py, scripts/run_m3_combined_red.py, scripts/prepare_m3_combined_red.py, tests/test_m3_combined_red.py. 기존 GREEN runner/adapter/설정과공용Behavior/Controller/selector변경0.

RED subclass는전체차체감독/소유lead phase순서/정적인지route만연결한다. 기존ego선.25/gap.5/collision/예상밖actor/기본road15lane1검사는유지한다. GREEN기본lead 선전감독은기존파일그대로이며 RED에서만 승인corridor로대체했다. Existing B2B/Natural lifecycle와상속apply_control유지.

신규10 + 관련회귀 총75개 고유test PASS(exit0, Windows로컬). 실제execute startup/normal·상속명령변환·JSONL/result·최하위명령예외/FAIL·cleanup, phase2GREEN/12.5~13.25/16초종료, 부재/stale/support, 인지route분리, JSONroundtrip/fullgate/잘못된identity/order거부, 전체body경계를검증했다. scripted sensor/actor이지 실제인지성능검증아님. LocalMapTests는설치carla와Town02.xodr, bodytest/분석은로컬원본evidence가필요함; 그외핵심은CARLA서버없이실행. 전체suite/WSL/actual없음.

최초실패는테스트대역에서다른클래스의super()포함메서드를붙인TypeError, 이후메모리Enum/tuple과JSON재로드dict직접비교assertion이었다. 테스트대역/비교만정정했고원로그유지. 처음numpy가없는것을확인후설치하지않고표준Python으로참고분석했으며비물리적fit는불채택.

## 다음 actual 전 조건과 재개 위치

별도승인후에만 새runID/freshserver/process-port0/정적target·전체gate·natural timing·실제차체·budget 확인. 실제RGB앞차/Lamp/support유지와제동은NOT_VERIFIED. Source manifest고정, 이전run덮어쓰기금지. 후보는현재준비범위내동작만하므로조건부족이면FAIL/BLOCKED보존, 자동속도/감독변경·교차로확장·재시도금지.

Offline 재현: `PYTHONPATH=src;tests`로 `python -B -m unittest test_m3_combined_red test_m3_combined_runner test_m3_combined test_m3_signal_control test_m3_signal_natural test_m3_sensor_lead`; local-map/config/기록계산은 `python -B scripts/prepare_m3_combined_red.py`(새RED후보만재생성,기존GREEN불변). 실제runner위치는scripts/run_m3_combined_red.py이며기존WSL perception/weights필요. 이번에는실행하지않았다.

근거: results/m3/combined-red-offline-20260930/{feasibility.json,preparation-final.txt,regression-final.txt,test-inventory.json,tests-first.txt,tests-diagnostic.txt,tests-second.txt,tests-third.txt,plant-fit.json}. Raw원본/results과unrelated보존,staged0.

**다음 행동 하나:** 조건부계획의속도/시간·관측한계를검토하고, 이config로fresh actual최대1회를별도승인할지결정한다.

---
이하는 이전 작업 기록이며 현재승인/설정으로 재사용하지 않는다.

# CURRENT HANDOFF — RED 조합 설계만 검토 / 2026-09-30

HEAD main `471bf103610304c0f7cc41d445372a1e00e27396` 유지. staged0, 기존 unrelated 보존. 이번에는 문서6개만 갱신; source/config 변경0, 테스트0, CARLA/API/모델추론/commit/push/Notion0. 과거 GREEN+정지앞차 보호/재출발 LIMITED ACTUAL PASS 및 originalFAIL 유지.

핵심 교정: 같은 SHA Town02.xodr XML 확인 결과 road15/lane1의 stop s=11.7158635, junction242 경계s=0. 따라서 lead가 선을 5.892m 넘는다고 곧바로 junction 내부인 것은 아니다. road15 내부 f≈9~10m 후보를 우선검토하며 이것도 기존 lead 선전유지 범위 확대여서 구현/실행승인 아님. ego d2에서 gap=d+f−4.892, leadcap2를 확보하려면 f≥8.892. ego route는 유지 가능 후보(endpointcap≈1.939 vs signal0).

실제 코드 장벽: run_m3_combined.py:65 lead_margin≤.25이면ABORT; m3_combined_adapter.py:98 road15/lane1이탈검사. 짧은 ego route를 인지에도 쓰므로 선이후 lead는 m3_sensor_lead.py:84 finite-route distance 검사에서 제외될 수 있음. lead 시나리오 경계교체와 인지용 static corridor 분리만 최소수정후보, 아직구현0. valid no-candidate absence는 가림/부족support/route rejection도 포함하므로 실제대상없음이라고 보장못함. missing/stale는 기존ABORT, GT보정금지. critical RED구간에서 lead관측이상실되면 combinedPASS근거부족으로 구분.

자연주기 등록값10/3/2초를 ego RED창2초로 해석하지 않는다(저장run관측RED 최소23.85초). 기존1m/s lead는 stopline6.671초/선후8.892m까지15.563초(가속무시), ego d19.563→3은최소8.282초. release/hold를임의확정하지않고 이동+freshRED+signalcap지배+정지hold시간창을 다음준비에서입증해야함. actual READY아님.

junction이필요해지면 XODR상 road15/+1 →242/277/+1(18m직선연결)→14/+1 후보;245곡선제외. lane-centerline/차체/steering/교차교통/가림 검증전이며 별도범위승인필요.

최신 설계/변경목록/판정로그/다음시작문장은 docs/M3_COMBINED_RED_PLAN_2026-09-30.md. 다음행동은 road15내 lead선후이동+인지corridor+시간창 오프라인 준비범위 승인 검토 하나. 이전 handoff의 다음명령을 현재 actual승인으로 사용하지 않는다.

---
아래는 이전 작업 당시 기록이다.

# CURRENT HANDOFF — 오늘 선별 checkpoint / push 완료 — 2026-09-30T00:34:42.469116+09:00

## 오늘 종료 결과

- 코드/config/tests commit: `a1957ab754907a48497c87316a898763b2f4cb81` — Integrate sensor lead and RGB signal control. 미커밋 CombinedAdapter와 shared SignalControl/Natural 연결까지 포함한 9파일.
- 문서/경량 근거/다음 RED 설계 commit: `471bf103610304c0f7cc41d445372a1e00e27396` — Record combined validation and RED scenario plan. 11파일, 공유 상태문서는 관련 구간만 선별.
- 실제 `git ls-remote origin refs/heads/main` = local main = origin/main = `471bf103610304c0f7cc41d445372a1e00e27396`. 승인된 기존 Programming-Project 저장소에 정상 push; force/remote변경 없음. staged0, modified8/untracked73는 의도적으로 보존. 기존 파일 삭제0/예상 밖 내용변경0 확인.
- 오늘 actual/API/server-start/model-inference/tuning/새기능/Notion 모두0. 오늘 마무리 차단 사항 없음. 후속 actual은 자동 시작하지 않는다.

## 보존한 성공과 한계

`m3combined-20260930-lead-signal-02` LIMITED ACTUAL PASS. M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 신호단독 LIMITED ACTUAL PASS 유지. GREEN+정지앞차 보호2.000초 및 앞차 이동후 sensor-only재출발2.165743m ACTUAL PASS. RED+움직이는앞차 OFFLINE_ONLY; M3전체완료 아님.
command시도647/정상반환647/완료cycle647, STARTUP4/NORMAL643. 최소GTgap2.982772m, 최종3.266706m. 항상3m이상 유지한 것이 아니다. 최종sensor속도0.055545m/s/GT0.035078m/s; 기존≤0.2m/s≥1s 정지기준 충족과 exact0미달을 구분한다. 과거 combined01 FAIL 및 모든 RenderThread FAIL은 변경/재판정하지 않았다. 과거 RenderThread source-level 원인 NOT_CONFIRMED; 현재 운용 성공과 구분.

## checkpoint 독립성 / 재개

실행source203/203 일치와 기존 Windows59/WSL59 기록 확인(같은 집합이라118개가 아님). 별도 Git archive snapshot에서 `test_m3_combined_runner`, `test_m3_combined`, `test_m3_signal_control`, `test_m3_signal_natural` **32/32 PASS 한 번**. 원본M3results와 제외untracked 없이 실제startup/normal loop, 상속apply_control/명령변환, 조합제약, JSONL/result, 실패보존 검증. 로컬import closure53과 config4 확인. LF/CRLF 표현차이만 있으며 normalized text/AST/JSON내용 동일. 전체suite/WSL반복검사 없음.
상세 provenance: `docs/M3_COMBINED_CHECKPOINT_PROVENANCE_2026-09-30.json`. 초기snapshot 준비검사에서 기존 HEAD의 M1 경량results5개 때문에 results폴더부재 assertion은 실패했지만, 해당자료를 사용하지 않는 독립검사로 확인한 사실도 기록했다. 새링크 누락0; 기존 STATUS/NEXT의 과거 M1/M2 로컬미추적자료 링크13개는 이전부터 있던 범위외 사항으로 유지.
환경 및 실제 재개명령 위치: `docs/M3_COMBINED_CHECKPOINT_2026-09-30.md`의 환경/재개절. 통합actual은 기존 WSL perception Python/RF-DETR/CUDA/외부weights + Windows CARLA 필요. 신호단독 Windows환경만으로 보장하지 않는다. 문서명령은 기존GREEN 성공구성의 재현형식이며 RED실행 승인/완성안이 아니다.

## 로컬 evidence / 제외 보존

raw: `results/m3/m3combined-20260930-lead-signal-02/`, 원본FAIL: `results/m3/m3combined-20260929-lead-signal-01/`, 각 `-checks/`, `-server/`. 기존 source/evidence manifest 및 해시검증receipt 재사용, 대용량 전체재해시 반복 없음. snapshot/test로그/완료receipt: `results/m3/combined-checkpoint-20260930/`.
Git에는 코드·설정·테스트·경량assessment·보고서만 push했다. 모든 실행데이터의 원격백업이 아니다. RGB/Radar/ROI/raw로그/crash/weights/환경, 실패isolation/DX11, B3B5/autosave/DAILY_PROGRESS, 공유문서의 unrelated구간과 이 HANDOFF는 제외·로컬보존.
기존 서버 PID7556 정상exit0와 포트해제receipt를 확인했다. 이는 당시 종료근거이며 현재 OS의 새로운 실시간 점검은 수행하지 않았다. 확인용 CARLA/API실행0.

## 다음 RED 조합 시험의 핵심 판단

`docs/M3_COMBINED_RED_PLAN_2026-09-30.md`에 1페이지 설계메모 보존. 현배치에서 둘 다 정지선 앞에 남으면 lead길이4.892m+gap약3m만으로 ego정지선거리≥7.892m인 반면 신호가 요청2m/s보다 제한적이려면 거리<3m이므로 FOLLOW가 먼저 제한한다. 현배치를 그대로 RED시험으로 추천하지 않는다.
대안은 앞차가 이전 자연GREEN에 먼저 통과하고 ego가 다음RED를 보는 배치다. ego정지여유2m/gap3m라면 lead앞부분이 선너머약5.892m까지 나가야 하므로 앞차교차로진입, 경로연장/가림/대상상실/자연주기window/endpoint분리 검토와 범위승인이 필요하다. 오늘 구현/실행하지 않았다.
필요로그는 freshRGB RED, 독립source/age, lead/signal/endpoint각cap과최종이유, signalcap의실제지배, 정상STOP_SIGNAL감속/정지. startup/UNKNOWN/ABORT/endpoint정지를 대체근거로 쓰지 않는다.
다음 시작 문장: “RED+움직이는 앞차 시험을 위해 앞차가 이전 GREEN에 먼저 교차로를 통과하는 단일 시나리오의 최소 범위와 실행 조건을 검토하고 승인한다.”

---
아래는 이전 작업 당시의 기록이다. 이전 HEAD/미커밋 수치/다음행동을 현재 상태 또는 실행 승인으로 재사용하지 않는다.

# CURRENT HANDOFF — combined corrected LIMITED ACTUAL PASS / 2026-09-30T00:14:31.119590+09:00

최종 Git: main / `6589a31f27644ee75eea5732bd1a9fa83ba8440e`, staged0, modified10/untracked82. source203/203, 새run/server204/204hash불변. 과거combined01 42개 및신호성공331개해시불변. Commit/push/Notion0.

# 앞차 + RGB 신호 corrected 통합 — LIMITED ACTUAL PASS (2026-09-30)

## 최종 범위

Run `m3combined-20260930-lead-signal-02`, fresh actual/server session **정확히1회**, 자동retry0. `GREEN + 정지 앞차 보호 = ACTUAL PASS`, `앞차 이동 후 sensor-only 재출발 = ACTUAL PASS`. 기준 HEAD `6589a31f27644ee75eea5732bd1a9fa83ba8440e`. M2 COMPLETE·앞차 LIMITED FIRST INTEGRATION COMPLETE·신호단독 LIMITED ACTUAL PASS 유지. M3전체완료 아님.

원본 `m3combined-20260929-lead-signal-01`은 FAIL 그대로다. 그 run은 frame11435 첫startupcycle에서 없는 `apply()`를 호출해 command/log 이전중단, completedcycle0. 원래 없던 age/command를 원본에 소급추가하지 않았다. 원본runner bytecopy는 이번checks/original-runner.py에보존하고 원본source manifest의hash와일치를확인했다. 원본runtime/server42개·이전signal성공331개 해시불변.

## 정확한 코드 수정

`scripts/run_m3_combined.py:74`의 명령 경로를 `a.apply_control(command)`로 고쳤다. 실제 contract는 CombinedAdapter → SignalControlAdapter → NaturalSignalAdapter → EmptyRoadRgbAdapter/M3FrontAdapter → M2ControlAdapter → CarlaAdapter의 상속경로이며 `CarlaAdapter.apply_control`에서 ControlCommand타입, 현재frame/timestamp freshness를 검사하고 CARLA steer=-internal steer / throttle·brake그대로 변환한다. 반환값은 기존과같이 사용하지 않는다. 별칭apply/getattrfallback/runner직접vehicle명령/예외무시 없음.

그 외 runner startup/normal/finalization 호출을 기존 성공signal runner와대조했다. PNG audit/preview 예외를 기존성공runner처럼errors에남겨result.json을완료하도록finally경계를맞췄다. Controller/Behavior/Localization/adapters/estimator/config값은 이번turn에서변경없다. 원본202source와비교할때기존파일차이는runner1개, 신규파일은test_m3_combined_runner.py1개뿐이다.

매cycle 명령 전 row를메모리에서구성하고 기존JSONL에한번기록한다. `control_mode=STARTUP/NORMAL/ENDPOINT`, 계산command와관측age, `command_call.method/attempted/returned/exception`, `cycle_completed`를구분한다. 호출실패는해당row를JSONL및result.failed_command_cycle에보존후예외를다시올린다. 성공호출647과완료cycle647은 실제차량반응을단독증명하는지표가아니며, 아래GT속도/거리로따로평가했다. Finally emergency brake는정상cycle/호출수에합산하지않는다. default=str/필드삭제/범용serializer추가없음.

## Offline regression: 실제 runner 경계

`tests/test_m3_combined_runner.py`3개는 실제 `execute()`/loop/Behavior/Controller/상속된apply_control/명령변환/파일writer를사용한다. CombinedAdapter의서버/모델/관측/actor외부의존성만명시적ScriptedAdapter/Vehicle로대역화했다. `apply_control` Mock없음, 없는apply를허용하는무제한Mock없음. Fixture속도/위치는스크립트이며실제인지/동역학성능검증아님.

1. 수정전현재소스로첫startupcycle을실행해동일AttributeError를실제로검출했다. `original-regression-failure.txt`에1testFAIL로그보존. working tree reset/checkout 없음.
2. 수정후startup hold→freshGREEN/lead→normal command→합성정지/이동/종료까지실제loop를통과. throttle/brake일치, 비영steer에대한부호반전, 정상JSONL/result저장확인. module code의호출만apply로되돌린in-memory mutant도FAIL검출.
3. cycle2의최하위Vehicle.apply_control에예외주입. 시도3/반환2/완료2, JSONL3행중실패행의command/age/exception보존, primaryfailure유지, finally safetybrake/cleanup/resultFAIL검증.

최초수정후test에서는tuple/list와Enum의메모리dictionary를JSON재로드값과직접비교한assertion오류2개가있었다. 검사만표준JSONroundtrip 비교로정정했다(생산serializer우회없음). 그로그도보존했다. 최종Windows/실제WSLperception 각각관련**59/59 PASS**. 동일집합이므로고유118개로합산하지않음. 전체suite미실행.

## 동일조건 준비와 provenance

기존 WSL Ubuntu-22.04 Python3.10.12 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python`, CARLA0.9.16, RF-DETR1.10.1/384/FP32 eager, torch2.10.0+cu128, torchvision.25.0+cu128, CUDAavailable. 기존weight SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`. 설치/다운로드/환경변경0. 바로전combined01과같은환경이며더이전신호단독Windows3.12.14와는다르다.

Source/config203 SHA256을실행전에고정하고종료후203/203확인. `config/m3_combined_road15_{route,scenario}.json`, static target/HSV는원본과byte동일. Road15/lane1, initialgap8m, egocap2m/s, lead1m/s×2.5s, max120simseconds. 기존geometry/JSONreload/fullgate근거유지, runtimegate도통과. B2B/Natural singleRGB/listen/soleconsumer, nominal10Hz/same-frameRadar, confidence.10/raw.05/support6/P10/eligiblemedian, inclusive.25s와GREENdistinct2 모두동일. Natural signal mutations0, GT는소유권·평가·안전감독만. No-catch-up/dynamicfollowON, 기본launcher/renderer override없음/RHI UNVERIFIED RECORD_ONLY.

## Actual timeline와명령

- 00:05:02 KST process0/ports0、새 run directory없음. 전용PID7556 생성00:05:13.2255288KST. 최초독립snapshot→필요Town02load1회→async/null/rendered/actor0. 신규actor는실제setup기록에서확인: ego135/collision136/GNSS137/IMU138/lead139/leadcollision140/RGB141/Radar142. 과거ID를입력으로가정하지않음.
- Settling20 + Front startup30, RF-DETRwarmup10. 첫rawRGB frame12227/sim21.39901002496481, 1280×720 BGRA8/3,686,400B 즉시저장. SHA256 `ca45f36f26682d811c18984483a048ad9f4cb70ac51e1f2566680f130663356b`.
- 첫명령정상반환 frame12257/sim22.89901004731655. ControlmodeSTARTUP4cycles: 3개MISSING_LEAD준비대기와1개valid입력arminghold. phaseAPPROACH표시는마지막holdcycle에먼저바뀌므로phase카운트STARTUP3과mode카운트4를혼동하지않음.
- 첫NORMAL frame12261/sim23.099010050296783. 실제정상초기CRUISE/FOLLOW접근. FOLLOW첫frame12302/sim25.149010080844164, 센서속도1.612245/GT1.616167m/s. Sensor/GT≤.2첫FOLLOW frame12380/sim29.049010138958693; 이후지속정지근거확보. UNKNOWN/첫GREEN확인대기1cycle은정상앞차보호로계산하지않음.
- GREEN+lead정지보호 frame12735/sim46.799010403454304부터, LEAD_MOVE전환 frame12775/sim48.799010433256626까지**2.0000000298023224s**. GREEN_LEAD_HOLD phase40행+전환경계sample. 모두NORMAL/FOLLOW/freshGREEN2이상. 신호cap2/endpointcap2, 앞차cap및최종target0..0.0009116343515464346m/s. 38행brake1, frame12761/12762의미세throttle.000509604/.000517808도보존한다. GTspeed0..0.002183360979m/s, harnessoverride0. 따라서GREEN이신호제한만해제하고앞차제한을해제하지않음을실제확인했다. 완전한zero-command만있었다고쓰지않음.
- lead사전정의이동개시frame12775. Ego≥1m sensor/GT재이동확인frame12832/sim51.649010475724936, 당시egoGT.834669m/s. 최종재이동sensor2.165743466370/GT2.165743466368m.
- 최종frame12903/sim55.19901052862406, 관측32.350000482052565s. 완료647cycles=STARTUP4+NORMAL643, API시도647/반환647/명령예외0/safetycycle0. Behavior통계CRUISE41/FOLLOW601/EMERGENCY_STOP5(초기hold4+GREEN확인대기1;ABORT아님). endpoint제한정지없음.

## 수치와제한

| 지표 | 실제결과 |
|---|---|
| RGB/Radar callbacks | 677 / 677 |
| Detector scheduled/processed/positive | 323 / 323 / 323 |
| Same-frame association | 323/323 SUCCESS |
| Detector failure/superseded/evicted | 0/0/0 |
| GT gap min/max | 2.982771799 / 8.000000187m |
| sensor gap min/max | 2.991022284 / 8.018044434m |
| final GT gap | 3.266705635m |
| min ego / lead stop-line margin | 12.380887037 / 4.214696699m |
| max lead / signal source age | .150000002235 / .050000000745s |
| normal INVALID/freshnessABORT/stale reuse/GTdecision | 0/0/0/0 |
| collision / signal mutations | 0 / 0 |
| final sensor / GT ego speed | .055545345 / .035078369m/s |

최종 정지는기존`센서와GT속도≤.2m/s 연속≥1s`의제한된normalFOLLOW정지다. Exact0/productioncarfollowing은미검증. GREENhold와재출발PASS를endpoint/UNKNOWN/ABORT로대체하지않았다. RED+움직이는lead actual0frame이므로**OFFLINE_ONLY**. 여러신호/날씨/seed/차량·가림·교차로통과·일반실시간/production estimator/selector는미검증.

## 종료와시각증거

FrontFINISHED/failurenull/quiescent/activecallbacks0/queued0/occupied0/reservedbytes0, detectordrainPASS. Owned8개 exactdestroy+postabsencePASS, unexpectedactor0. Settings/weather/spectator restoration PASS, independentpostTown02/async/null/rendered/actor0. 00:07:36.7166424KST PID7556path+UTCcreationidentity검증후정상WM_CLOSE, supervisor00:07:38.2557436 EXIT_OBSERVED **exit0**. Ports2000–2002해제. Forcedtermination0. 단독closeProcess객체exitnull과supervisor실제exit0구분.

`result.json`의당시`PASS_PENDING_SERVER_EXIT`는덮어쓰지않았다. 별도`...-checks/assessment.json`에serverexit까지포함한LIMITEDACTUALPASS를기록한다. Runtime evidence+파생review총128,551,167B<209,715,200B. Callback안PNG/inference추가0. 원본과대표4장이모두실제동일run에존재한다.

- `review/00012736.png`: GREEN_LEAD_HOLD, same-frame선택bbox/Radarpoints/신호ROI.
- `review/00012776.png`: LEAD_MOVE시작, same-framebbox/Radar/ROI.
- `review/00012261.png`, `review/00012833.png`: 해당framedetector미처리, RGB/ROI만표시. 다른framebbox를끼워넣지않음.
- 이미지/원본은 `results/m3/m3combined-20260930-lead-signal-02/` 아래. Rendererrootcause는계속NOT_CONFIRMED.

## 다음행동하나

**이번제한된동시통합PASS와정지기준/미검증범위를검토한뒤관련변경의선별checkpoint범위를승인한다.** 추가actual/튜닝/새기능자동진행없음. Commit/push/Notion0, staged0, unrelated/autosave/raw/historicalFAIL보존, handoff미commit.


---
# HISTORICAL HANDOFF — 과거 FAIL/당시판정 보존

# CURRENT HANDOFF — combined first actual FAIL / 2026-09-29T23:45:31.532888+09:00

최종 Git: main/HEAD `6589a31f27644ee75eea5732bd1a9fa83ba8440e`, staged0, modified tracked10/untracked80. Commit/push0, remote 조회/변경없음. Source202/202, 이번 runtime/server evidence42/42, 과거 signal control evidence331/331 SHA256불변. 이전unrelated/autosave/handoff/raw는보존.

# M3 combined lead + signal — first actual FAIL / 2026-09-29

## 판정과 범위

`m3combined-20260929-lead-signal-01 = FAIL — integration runner actuator API binding defect`.
이번 actual/server session **1회**, 재시도0, 실패 후 기능 수정0, commit/push/Notion0. M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 단일신호 LIMITED ACTUAL PASS는 유지한다. M3 전체완료 아님. 이전 RenderThread exact root cause NOT_CONFIRMED도 유지한다. 이번 서버 crash/timeout은 없었으며 과거 renderer 실패와 합치지 않는다.

## 직접 원인과 테스트 누락

`scripts/run_m3_combined.py:64`의 `a.apply(command)`가 존재하지 않는 메서드를 호출했다. 실제 inherited API는 `src/autonomy/adapters/m1_adapter.py:145`의 `apply_control(command)`이고 기존 성공 `scripts/run_m3_signal_control.py:77`도 이를 사용한다. `AttributeError: 'CombinedAdapter' object has no attribute 'apply'`가 첫 startup control cycle에서 발생했다. **이번에 새로 작성한 runner 연결 오류다.** Sensor/HSV/estimator/Behavior 성능 실패로 해석하지 않는다.

첫 cycle은 command 적용 뒤에 control JSONL을 쓰도록 되어 있어 `control.jsonl`은 0줄이다. `result.cycles`도 미기록이며, 0회 completed control cycle과 구분한다. Normal controller command 적용0, 초기/종료 safety brake는 적용됐다. 실제 command/age/constraint cap을 로그에 없는 값으로 보충하지 않는다.

관련 unit/regression은 Windows349/349, 실제 사용할 WSL349/349 모두 PASS였으나 **runner 첫-cycle actuator API까지 실행하는 regression이 없었다.** 순수 조합, adapter 상속, 정상 mocked close/실제 파일 writer, 첫 원본 후 강제 예외 FAIL persistence를 검증했지만 전체 정상 runner 경계는 누락됐다. 이 PASS를 actual 통합 보장으로 표현하지 않는다. 처음 Windows 검사에는 새 close-test의 observer 파일 미종료와 잘못 지정한 `test_m3_relative_speed` 모듈명 오류2개가 있었다. 테스트에서 finish_observer를 호출하고 실제 파일명 `test_m3_relative_speed_analysis`로 정정한 후349 PASS. 최초 실패로그도 보존했다. 과거run 영상을 섞은 simultaneous replay는 하지 않았다. 전체suite는 미실행.

## 재사용과 최소 연결

- `CombinedAdapter`는 SignalControlAdapter → NaturalSignalAdapter → EmptyRoadRgbAdapter/M3FrontAdapter 수집/lifecycle을 재사용한다. SignalRecoveryAdapter는 사용하지 않는다.
- 카메라1/listen1, RGB1280x720/FOV90, Radar30/10deg/range60/1500pps, GNSS/IMU, collision 유지. Sole ingress consumer가 검증한 immutable RGB를 기존 신호 bounded queue와 DetectorBridge에 전달한다. Callback에 inference/HSV/RPC/PNG 추가 없음.
- 기존 RF-DETR Nano384 FP32 eager load/warmup10, nominal10Hz/stride2/latest-frame, same-frame Radar, confidence.10/raw.05/support6/P10/eligible median을 재사용한다. startup velocity eligibility 유지.
- SignalControl 기본 lead_enabled=False는 보존하고 통합에서 True. 두 source의 timestamp/frame은 따로 유지하며 inclusive.25s를 독립검사한다. 미준비/invalid와 valid absence를 구분. 기존 Behavior min-constraint, endpoint_target, Controller 수식/gain 불변. GREEN distinct2 유지. 각 cap은 진단값으로 분리하지만 이번 실제cycle의 cap 로그는 NOT_RECORDED.
- Natural의 차량검사는 ego와 정확히 등록한 scenario lead1대만 허용한다. 예상밖 차량/보행자/collision 보호 유지. Actor ID는 소유권/평가만, ego 후보선택·gap·속도에는 사용하지 않는다.
- GT body-gap/line/lane는 평가와 기존 안전감독에만 사용. Scenario lead의 사전정의 움직임은 별도 환경제어이며 ego MotionTarget 입력 아님.

## 환경 및 고정 준비

HEAD `6589a31f27644ee75eea5732bd1a9fa83ba8440e`, uncommitted source202 SHA256을 실행 전에 고정, 실행 후202/202 동일. Manifest `results/m3/m3combined-20260929-lead-signal-01-checks/source-manifest.json`. config/route/target/HSV hash도 포함.

이번 client는 기존 설치 WSL Ubuntu-22.04 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python` Python3.10.12, CARLA0.9.16, RF-DETR1.10.1, torch2.10.0+cu128, torchvision.25.0+cu128, CUDA available. 신호단독 성공의 WindowsPython3.12.14와 **다르다**. 새 설치/다운로드0. Weight `/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth`, SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d` 확인. Host gateway172.29.80.1. 기본launcher/renderer override없음, RHI UNVERIFIED/RECORD_ONLY, dynamic follow ON, no-catch-up, natural signal mutations0.

Road15/lane1의 새 canonical route JSON 생성→reload→local XODR full gate PASS. 실제 정적 MKZ 차체길이4.892381668m 기반 initial bumper gap8m, lead1m/s×2.5s 사전고정. 정적 앞차 정지선여유6.670880m→명목4.170880m, ego 예상최종여유12.063262m. Ego cap2m/s, max120simulation seconds. 기존 signal endpoint가 앞차 정상정지를 대신하지 않도록 여유 확보. 101예상ego poses에서 ROI in bounds, 정적 lead roof 위 lamp sightline 계산; 실제 이동구간 occlusion은 미검증. Geometry 근거 `...-checks/geometry.json`.

RGB 저장계획 최대35 full images + bounded ROI486 + metadata60MiB reserve =199,901,184B <200MiB. Signal queue8, pose64, Radar64, detector result1240, ingress32/96MiB, evidence queue4;170MiB runtime reserve guard. 실제 run dir13,067,841B. 원본 첫RGB 즉시보존 유지.

## 실제 failure timeline (KST / simulation clock 구분)

1. 23:39:27 OS CARLAprocess0/ports0. 23:39:53.6183623 전용PID19948 시작. Canonical executable `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`.
2. 독립 최초 snapshot은 Town10HD_Opt. async/rendered/actor0 검증 후 명시적 Town02 load1회. 23:40:26.712770 baseline Town02/async/null/rendered/actor0 PASS. 추가session 없음.
3. Static signal registration/route gate, ego+sensor prepare 성공. 20 settling ticks11385–11404. Front sensor startup30 ticks11405–11434. Ego135, ego collision136, GNSS137, IMU138, lead139, lead collision140, RGB141, Radar142; 전체owned8.
4. 첫 RGB frame11405, sim20.40739606320858s, BGRA8 1280×720 3,686,400B. `first-image/00011405.bgra`, SHA256 `9e56e2cf3fe3170e703d4848425beb2af8343ccbbbc24d8d2c415bd165d5f579`. 첫receipt/inventory/hash PASS. PNG는원본에서파생한preview이며원본대체아님.
5. RF-DETRload3.033198s + 실제 first image warmup10 완료. Warmup은성능측정/normal control 아님. 모델준비중 simulation paused+brake; frame11434→11435 tick request12.643233s는walltime model준비구간을포함.
6. Detector observation anchor frame11434/sim21.857396084815264. 첫 loop tick11435/sim21.907396085560322 반환. GNSS/IMU 기반pose READY, RGB signal RED row 기록. Detector 첫 frame은 stride상 NOT_SCHEDULED; scheduled/processed0, assembly0, LeadVehicleObservation0.
7. 첫 startup cycle에서 `a.apply(command)` AttributeError. 주행/normalFOLLOW/GREENhold/leadmotion 이전. Runtime attempted tick1, completed controlcycle0, control JSONL0줄. Log/write보다 exception이앞서므로 control age/command/cap NOT_RECORDED. Pipeline freshness fail이아님.
8. Finally emergency brake→detector seal/drain→lead/collision destroy→base sensors/ego cleanup→settings/weather/spectator restore→independent post actor0. Result finished23:40:59.406474, statusFAIL. cleanup/복원PASS를runtimePASS로바꾸지않음.
9. 23:41:49.2171086 경로+UTCcreationticks 일치 확인 후 PID19948 owned windows에 정상WM_CLOSE. Launcher supervisor23:41:50.9989883 EXIT_OBSERVED exit0. 포트2000–2002 모두해제. Forcedtermination0. Close-receipt의null exit는신규Process객체값, 실제exit0근거는`server-observation.json`이다.

## 실제 확보 / 미수행

- RGB31/Radar31 callbacks, frames11405–11435. Signal rows31: UNKNOWN1/RED30. 첫이미지의 앞차와 lamp가 시각적으로 보임; detector accuracy 근거는아님.
- Tick51(20settle+30startup+1attempt), intervals min.050107246/mean.3022890395/max12.643233077s, <50ms0. Warmup포함전체통계, 제어주기보장아님.
- Initial GT gap8.0000001867m, 첫attempt ego stop margin19.5632616644m/lead6.67086233685m. 주행최소gap/재이동거리/동적accuracy가아님.
- Normal approach/FOLLOWstop/GREEN+stoppedlead2s/leadmove/restart ≥1m = **NOT_EXERCISED**. RED+moving lead = **OFFLINE_ONLY**.
- Collision0, GTdecision0, signalmutations0. Front ingress FINISHED:received/enqueued/consumed62, queued0,activecallbacks0,workerdrainPASS. Detectorfinished workerfalse/failurenull, normalprocessed0.
- Owned8 exactdestroy+absencePASS, unexpectedactor0; settings/weather/spectator/postPASS, normalserverexit0/ports0.
- No bbox/Radar combined overlay can be claimed: detectorprocessed0. Firstraw+ROI+sensor logs preserved.

## 보존 및 다음 행동 하나

Original result/errors/raw/evidence는 overwrite하지 않았다. Current failed source는 자동수정하지 않아 `a.apply` 오류가 아직남아있다. Checkpoint의 과거 signal evidence331/331 hash불변, 이번source202/202 hash불변, raw manifest 별도보존. Source/runner/config/tests는미커밋, 이전unrelated/autosave/raw보존. Handoff도미commit.

**다음 행동 하나: runner 호출을 기존 `apply_control()` 계약에 맞추고 첫 정상 cycle의 실제 adapter 메서드 경계를 실행하는 최소 offline regression으로 검증한다.** 이번turn에서는 수정/추가actual을하지않았다. 새로운actual은이결과검토와후속승인전자동실행하지않는다. 이번실패는모델/HSV/estimator튜닝·renderer탐색의근거가아니다.

Evidence root: `results/m3/m3combined-20260929-lead-signal-01/`; separate assessment/source/geometry/tests/close: `results/m3/m3combined-20260929-lead-signal-01-checks/`; launcher: `results/m3/m3combined-20260929-lead-signal-01-server/`.


---
# HISTORICAL HANDOFF — 아래는 이전 관측/승인 기록

# CURRENT HANDOFF — signal LIMITED ACTUAL PASS checkpoint pushed / 2026-09-29

## 이번 작업의 완료 결과

사용자 승인 `m3signal-20260929-control-01` 성공 구성을 필요한 미커밋 의존 코드까지 선별 보존했다. **이번 작업 CARLA/server/API/actual0회**, 기능구현/튜닝/Notion0. Commit 두 개를 기존 `https://github.com/thk0631/Programming-Project.git` origin/main에 정상 push했다. Remote 변경/force/reset/clean/stash 없음.

1. `a29a45dd3ca512372d8633b2d5b351e408b05959` — Preserve RGB-derived signal stop and restart integration. 코드/config/tests22파일.
2. `6589a31f27644ee75eea5732bd1a9fa83ba8440e` — Record limited RGB signal stop and restart validation. 문서/상태/경량provenance10파일.

실제 `git ls-remote origin refs/heads/main` = local main = origin/main = `6589a31f27644ee75eea5732bd1a9fa83ba8440e`. staged0. 현재 modified tracked8/untracked73은 제외한 역사·실험·unrelated 구간이며 보존한다. Handoff는 이 갱신을 포함해 미추적/미commit 상태다.

## 성공 실행과 checkpoint의 관계

Actual 성공 source194/194 SHA256과 raw evidence331/331 해시를 먼저 확인했다. Import closure40모듈은 모두 선별snapshot에 있으며 성공run과 Python구문구조(AST)동일. 그중2개 byte정확일치,38개 Git LF 대 working-tree CRLF/최종빈줄 차이만 존재한다. classifier 끝빈줄 하나 제거는 기능변경이 아니다. Natural test의 target참조만 ignored results→versioned config로 옮겼다. Production명령/수식/threshold/gain은 그대로다.

`config/m3_signal_road15_static_target.json`은 road15-rgb-02 checks/offline/corrected-target.json, `config/m3_signal_road15_control_route.json`은 control-01 checks/control-target.json을 원본변경없이 복사했다. JSON전체필드/수치 정확일치. Git줄바꿈정규화에 따른 SHA차이는 `docs/M3_SIGNAL_CONTROL_PROVENANCE_2026-09-29.json`에 원본/저장blob 각각 기록. HWND Hidden기본실행만launcher에선별; DX11/CaptureLogs실험옵션은 제외. 따라서 checkpointlauncher에는 `-Renderer`/`-CaptureLogs`를 붙이지 않는다. Engine기본인자/실제성공render운용의미는 동일, RHI UNVERIFIED/RECORD_ONLY 유지.

## 검증과 의존성

선별 Git index tree `fae7730bed3fd2c202928623d6279628d4a0f0a8`를 별도 archive snapshot으로 풀고 원본results/제외untracked없는 경로에서 Python관련258/258 PASS, launcher23 fake assertions PASS(exit0). Fake PID123은테스트double이며 실제서버생성0. Test는 실제constructor/RawWriter/첫원본후예외FAIL보존을포함. 기존260/52/16 PASS로그는확인만했고중복집합으로합산하지않았다. 전체Windows/WSL/actual/replay재실행없음.

Runtimeimport/config완결, 성공설정JSON정확일치. 새문서link모두유효. 기존 HEAD STATUS/NEXT_ACTIONS 역사본문의 미추적문서향13links는 이번범위밖으로남겨GitHub에서는미해결일수있음. 실패adapter/recovery실험/추가RGBcollection모듈과 B3B5, autosave, raw/crash/model은제외. 문서는관련성공3단계와상태구간만stage했으므로 workingtree와commit문서가전체동일하다는뜻은아니다.

실행에는 외부 Windows Python3.12.14/CARLA0.9.16설치가필요, model/RF-DETR은이신호경로에불필요. 저장소만으로unit test가능. 과거1200frame영상replay에는로컬원ROI/metadata가필요해raw없이는재현불가. 후속actual은새승인후독립baseline/정상종료포함해진행해야하며이번checkpoint로추가실행승인을추정하지않는다. 상세절차와명령은 `docs/M3_SIGNAL_CHECKPOINT_2026-09-29.md`.

## 승인 범위 / 상태 구분

M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지. 신호수집/이동ROI/REDstop/GREENrestart는단일접근로 LIMITED ACTUAL PASS이고 M3전체완료아님. 초기hold618cycles·첫GREEN확인대기1cycle·normalREDstop·endpoint정지는별도다. RED정지여유1.997588m(criterion≤.2m/s≥1s,이후20.40s유지), GREEN distinct2후1.251861m재출발, finalendpoint여유.745649m/속도0. Final여유를RED정지여유로혼동하지않는다.

B2B/Natural lifecycle, dynamicfollowON, no-catch-up, mutation0, 고정HSV, inclusive.25s, GREEN2 유지. 교차로통과/앞차+신호동시/다중신호/날씨/반복성/production/일반real-time미검증. 과거FAIL원본/판정그대로, 운용복구와 RenderThread exactrootcause NOT_CONFIRMED를분리한다.

최종보존검사: 성공evidence331개/기존historical evidence1303개SHA불변. 승인범위밖기존파일변경0. raw원본삭제/덮어쓰기0. 상세로컬검사기록 `tmp/signal-checkpoint-20260929/`는Git제외.

## 포함 파일

Code/config/tests:
- `src/autonomy/types.py`
- `src/autonomy/behavior.py`
- `src/autonomy/adapters/m1_adapter.py`
- `src/autonomy/adapters/m3_front_adapter.py`
- `src/autonomy/adapters/m3_rgb_positive.py`
- `src/autonomy/adapters/m3_signal_natural.py`
- `src/autonomy/adapters/m3_signal_route.py`
- `src/autonomy/adapters/m3_signal_control_adapter.py`
- `src/autonomy/m3_signal_color.py`
- `src/autonomy/m3_signal_control.py`
- `scripts/run_m3_rgb_positive.py`
- `scripts/run_m3_signal_natural.py`
- `scripts/run_m3_signal_control.py`
- `scripts/analyze_m3_signal_natural.py`
- `tests/test_m3_rgb_positive.py`
- `tests/test_m3_signal_natural.py`
- `tests/test_m3_signal_route.py`
- `tests/test_m3_signal_control.py`
- `config/m3_signal_hsv_temporary.json`
- `config/m3_signal_road15_static_target.json`
- `config/m3_signal_road15_control_route.json`
- `scripts/start_m1_town02.ps1`

Documents/light evidence:
- `docs/M3_RGB_EMPTY_ROAD_POSITIVE_2026-09-29.md`
- `docs/M3_SIGNAL_B2B_NATURAL_2026-09-29.md`
- `docs/M3_SIGNAL_CONTROL_2026-09-29.md`
- `docs/M3_SIGNAL_CHECKPOINT_2026-09-29.md`
- `docs/M3_SIGNAL_CONTROL_ASSESSMENT_2026-09-29.json`
- `docs/M3_SIGNAL_CONTROL_PROVENANCE_2026-09-29.json`
- `STATUS.md`
- `NEXT_ACTIONS.md`
- `docs/DECISIONS.md`
- `docs/DEVELOPMENT_LOG.md`

## 다음 행동 하나

**Checkpoint 결과 확인 후 다음 M3 검증 범위를 사용자가 결정한다.** 이번 turn은여기서종료, actual/튜닝/새기능자동진행없음.

---
아래는 이전 작업의 원문 기록이다. 과거 next-action은 현재 승인이 아니다.

# CURRENT HANDOFF — RGB-derived RED stop / GREEN restart LIMITED ACTUAL PASS

# M3 RGB-derived RED stop / GREEN restart — 2026-09-29

**M3 SIGNAL RGB-DERIVED RED STOP / GREEN RESTART — LIMITED ACTUAL PASS.**
Run `m3signal-20260929-control-01`, actual **1회만**, 추가/retry0. M2 COMPLETE, lead-vehicle LIMITED FIRST INTEGRATION COMPLETE 유지. 교차로 통과·앞차 결합·production 신호 주행 완료를 주장하지 않는다.

## 기준과 실행 범위

Known-good `m3signal-20260929-b2b-natural-01`의 source/config/manifest 및 실제 RED/GREEN 이미지를 확인하고 재사용했다. Windows Python3.12.14/CARLA0.9.16, canonical Default launcher(렌더러 override 없음; RHI UNVERIFIED/RECORD_ONLY), Town02 road15/lane1, 현재 대응 target34, ClearNoon/N0 seed2042, fixed_delta .05/no-catch-up, dynamic spectator-follow ON. NaturalSignalAdapter→M3FrontAdapter의 기존 callback/ingress/sole consumer/RawWriter/lifecycle, RGB1280×720 FOV90 mount(1.5,0,2), Radar/GNSS/IMU 설정 유지. SignalShadow/Recovery lifecycle 사용0. Freeze/state/time/reset setter0; 자연 주기만 사용.

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`; 실제 source는 미커밋 변경을 포함하므로 HEAD만으로 재현하지 않는다. checks/source-manifest.json의194파일 및 route SHA256으로 고정했고 종료 후194/194 불변. 이전 natural run 원본 및 unrelated 파일 해시 불변. Commit/push/Notion0, staged0.

## 실제 변경

- `m3_signal_color.py`: 기존 offline classify 순수 함수를 그대로 분리해 offline/online 공용. `config/m3_signal_hsv_temporary.json` 고정.
- `m3_signal_control.py`: frame F RGB + frame F sensor-derived pose의 dynamic ROI/관측, 현재 앞범퍼 거리, freshness, distinct GREEN2, 기존 Behavior/Controller 연결.
- `m3_signal_control_adapter.py`: 기존 natural sole-consumer hook, early/precontrol consume, 정확히 등록한 신호 한 개의8m empty-road exclusion만 예외. 나머지 canonical route 검사·other signal/traffic/collision 보호 유지.
- `m3_signal_natural.py`: 기본값 유지 hook, 제어 시험에 한해 저장 stride/budget 옵션. 인식 ROI는 저장 상한으로 잘라내지 않음.
- `m1_adapter.py`: 기본 검사를 그대로 호출하는 override seam. `types.py`/`behavior.py`: `lead_enabled=False`에서만 명시적 None 허용. 기본값 True는 기존 의미/검사를 유지. Fake SENSOR absence를 만들지 않음.
- `run_m3_signal_control.py`, `tests/test_m3_signal_control.py` 추가. Controller/Localization/Route tracking 수식과 gain, STOP_SIGNAL 제동 수식 변경 없음.

## 고정 관측/제어 정책

S≥.5/V≥.3; hue RED[330,30] wrap, YELLOW[30.001,65], GREEN[65.001,170]; 최소1pixel 및 ROI비율.01. 색 지원이0개/여러개면 UNKNOWN. 원 natural policy 그대로이며 actual 결과로 재튜닝0.

Camera frame/time과 동일 pose frame/time을 보존. image-time 거리와 current sensor front-bumper 거리를 별도 필드로 저장하고 색상 timestamp를 현재시각으로 갱신하지 않음. Source lineage는 Front SENSOR→DERIVED observation. Produced/consumed monotonic과 simulation clock 분리. Freshness inclusive .25s는 기존 FOLLOW의 부동소수 경계 처리만 사용; 의미 있는6tick stale는 INVALID. 초기 준비/주기 대기는 hold이며 정상 RED정지가 아니다. Arming후 missing/stale/future/source/pose 위반은 brake/ABORT. 유효 ROI의 UNKNOWN은 기존 보수적 정지. GREEN2는 서로 다른 fresh image frame이어야 하며 중간 RED/YELLOW/UNKNOWN/invalid가 초기화한다.

GT label은 bracketed client-cached get_state 읽기만 evaluator에 저장하며 exact server 적용 시각 독립 입증은 아니다. GT pose/state/timing을 ROI/classifier/arming/명령에 넣지 않는다. GT는 기존 safety 및 실제 정지/거리 평가에 사용. 요청상한2m/s는 새 overspeed guard가 아님.

## Route/정지 경계 구분

기존9점 수집 route(끝이 정지선14m 전)는 보존. 같은 road15/lane1의 canonical s generator로 시험 route를 연장해 실제 JSON round-trip/runtime loader/full gate 검증. Route19.066435m, stop_world=(189.68159485,169.37458801,0), stop_s=11.71586352, 앞범퍼 offset2.43990183m. 시작 앞범퍼 여유19.563262m, STOP_SIGNAL buffer2m. 물리 route 종점 여유약.5m; 기존 endpoint limiter가 남은.25m에서0을 요청하므로 예상 종료여유약.75m. RED정지보다 종점제한이 먼저 개입하지 않도록 분리했고 GREEN후1m 공간 확보. 전구간201pose ROI projection 통과, 최대 crop12032bytes. 저장은5frame stride/16KiB crop, 제한된 full samples/events; 인식에는 full ROI 사용.

## Offline와 실제 영상 replay

신규 signal-control 핵심8tests 포함 관련260/260 PASS, 공유 route/M1경계52/52 PASS, 최종 연결16/16 PASS(집합 중복 있으므로 합산 고유test수로 주장하지 않음). 실제 constructor/RawWriter 첫 원본 수신 후 강제예외/FAIL persistence PASS. 첫 테스트 명령은 없는 `test_controller` module 지정으로 loader error1이 있었고 수정된 명령260PASS; 최초 로그도 보존.

저장 natural-01 실제1200frame 고정policy replay: ROI1200/1200 일치, RED920/Y61/G219, label1200/1200 일치. 과거 제외25transition도 모두 처리(RED10/GREEN10/YELLOW5,25/25). GT로 skip하지 않음. Replay는 정지 영상 기반 연결 검사이며 moving plant 재현이 아님. 별도 fake plant에서 신호정지/재출발/endpoint, GREENdistinct, stale/missing/future, 동일frame pose, 현재/image거리, evaluator불변, 명시적 lead disabled를 검증. 실제성능 근거와 구분한다.

## Actual timeline — simulation time

Fresh server PID16020 생성22:42:24 KST; 초기 독립 Town10HD_Opt async/null/rendered/actor0 확인 후 explicit Town02 load1회. Runner22:43:29.506~22:45:02.463 KST. Actor ego135/collision136/GNSS137/IMU138/RGB139/Radar140. Startup30과 settling20는 관측 성공과 분리.

| 단계 | control frame | sim time(s) | 근거 |
|---|---:|---:|---|
| 첫 전체 RGB 원본 |18211|27.369642321|BGRA3,686,400bytes 즉시 저장|
| 자연주기 대기 시작 |18241|28.869642343|강제 hold, 정상 RED정지 아님|
| RGB GREEN 이후 새 RED로 arming |18859|59.769642804|시작 여유19.563262m|
| RED 감속 예 |19060|69.819642954|target1.392991m/s, sensor1.740419m/s, 여유2.485106m|
| 정상 RED 정지 기준 충족 |19096|71.619642980|sensor/GT≤.2m/s 연속≥1s, endpoint이유 없음|
| GREEN 첫 source19503 소비 |19504|92.019643284|distinct1, 기존 UNKNOWN 보수정지로 확인 대기|
| GREEN 두 번째 source19504 소비 |19505|92.069643285|distinct2, 신호 제한 해제|
| 재이동≥1m 확인 |19533|93.469643306|sensor/GT 실제 이동1.001968m|
| 정상 endpoint hold 완료 |19566|95.119643331|ABORT0, final speed0|

총control1326 cycles/66.300000988simulation s,120s상한 이내. WAIT618/APPROACH237/RED_HOLD409/RESTART28/ENDPOINT34. EMERGENCY_STOP619 중618은 초기대기,1은 첫GREEN 확인대기이며 safety ABORT가 아니다. STOP_SIGNAL449/CRUISE258.

RED정지 인정 시 GT gap1.997587973m, sensor속도.000915527m/s, GT속도.000251302m/s. 인정 후 RED_HOLD20.400000304s, gap1.997511679~1.997587973m, 잔여 이동약.000076294m; 이 구간 GT speed는 이후0에도 도달했다. Criterion PASS를 일반 standstill품질 보장으로 확대하지 않는다.

GREEN해제→최종 sensor이동1.251861271m/GT1.251861271m. 전체최소/최종 GT 정지선여유.745649198m. Final sensor/GT속도0. 최대 sensor속도1.967167057/GT1.968425971m/s. 정상 RED정지·재출발·endpoint는 각각 독립 flag와 로그를 남겼으며 종료 finally brake를 성공판정에 사용하지 않았다.

## 수집/시각/시간/안전

RGB/Radar1356/1356 same-frame pairs, 누락/거절/중복0. 첫 startup frame은 pose INITIALIZING으로 UNKNOWN1이며 control arming전; 나머지1355 ROI in-bounds, RED1030/GREEN264/YELLOW61, 평가label1355/1355일치. Control 중 UNKNOWN0/INVALID0/ABORT0/stale reuse0/GTdecision fallback0/collision0. 이동중 ROI가 실제lamp를 따라감; RED_HOLD/GREEN재출발 대표전체원본 및 overlay 직접 열어 확인.

최대 source age .050000000745s(1tick), 최대 produced→consumed monotonic .063s. Tick1376(prepare20+startup30+control1326), 요청간격1375개 min/mean/max .062/.062500364/.063s, <50ms0. OS monotonic 해상도/스케줄링을 포함한 관측이며 tick duration0기록을 실제0latency 보장으로 해석하지 않음. Control 전환 UNKNOWN없음; GREEN첫확인만 Behavior에 UNKNOWN으로 보수매핑하며 raw색상은GREEN그대로.

첫 원본 `first-image/00018211.bgra`, SHA256 `760ae74931954cd2cac9da1b4ed3026ee24ff0fc3bbb21d5a29a1baad3680121`. 접근18860/REDhold19097/재출발19506/종점19534의 전체BGRA는 events에, ROI표시PNG는 visuals에 저장. 감속19070은 원ROI crop+제어로그 보존, 해당시점 전체이미지는 NOT_SAVED(사후복구/대체하지 않음). 예산 때문에 전체video를 저장하지 않음.

Raw inventory32개 모두 실제byte/hash검증PASS; 첫원본ledger=inventory=actual3,686,400bytes. 전체실행 evidence 약141.4MB(<200MiB), 마지막 크기/해시는 checks/evidence-manifest.json 참고. Pipeline FINISHED,2712received/enqueued/consumed, active/queue0, error0, drainPASS.

## 종료와 역사 보존

Own135~140 destroy/absencePASS, settings/weather/spectator복원PASS, 독립 post Town02 async/null/rendered vehicle/walker/sensor0. 정상 WM_CLOSE22:45:39.446KST, canonical supervisor22:45:41.141에서PID16020 **exit0**; ports2000–2002listener0, CARLAprocess0, 새CrashArtifact0, 강제종료0. 임시OS process handle exitcode는null이라 그값을0으로 채우지 않았고 launcher의 실제exit0을 사용했다.

원본 result의 PASS_PENDING_SERVER_EXIT를 overwrite하지 않고 checks/assessment.json에 서버종료 포함 최종PASS를 별도로 기록. 과거 Shadow/prepare/RGB/road15 FAIL은 전부 원본그대로이며 RenderThread/root cause는 여전히NOT_CONFIRMED. 이번PASS는 단일Town02낮시간 접근로의 제한된 첫 통합이며 교차로통과/다중신호/야간우천/반복seed/일반real-time/production성능은 미검증.

## 다음 행동 하나

**이번 제한된 RED stop/GREEN restart PASS 결과와 변경 범위를 사용자 검토 후 선별 checkpoint한다.** 현재는commit/push0, 추가actual0. 자동으로 교차로통과나lead결합을 진행하지 않는다.

## 원본 근거

- `results/m3/m3signal-20260929-control-01/result.json`, `control.jsonl`, `signal-frames.jsonl`, `front/shutdown.json`, `post.json`
- `results/m3/m3signal-20260929-control-01-checks/assessment.json`, `source-manifest.json`, `frozen-plan.json`, `route-roi-preflight.json`, `replay-summary.json`, regression logs, `final-os.json`
- `results/m3/m3signal-20260929-control-01-server/server-observation.json`


최종 Git/보존 확인: main HEAD ef35b7533a1157d5beb89fada2f5000e8d6258eb 불변, staged0, modified tracked12/untracked91. 기존1,753파일 대조에서 의도한 소스5개와 기록5개 외 변경0; 실행 source194개 불변. 실제run evidence331파일/141,403,819bytes(200MiB미만),32개 raw inventory hash/byte검사PASS. 원격변경/commit/push/Notion없음. checks/final-preservation.json 및 evidence-manifest.json 참조.


---
아래는 과거 원문 기록이며, 과거 next-action은 현재 승인이 아님

# CURRENT HANDOFF — B2B signal natural-cycle RGB PASS / 2026-09-29

# B2B-based natural-cycle signal RGB — 2026-09-29

Run **`m3signal-20260929-b2b-natural-01`**, fresh actual **1회**, stationary only. 차량 주행/RED stop/GREEN restart/두 번째 actual 없음. M2 COMPLETE 및 lead-vehicle LIMITED FIRST INTEGRATION COMPLETE 유지.

| 판정 | 결과와 범위 |
|---|---|
| B2B-based signal-scene RGB acquisition | **PASS** — 정상 관측1200/1200, 60.000000894 simulation s |
| Natural-cycle color data collection | **PASS** — RED920/YELLOW61/GREEN219, 신호 setter0 |
| Signal ROI | **PASS** — 관측1200/1200 in-bounds, 대표 실제 lamp와 시각 정렬 확인 |
| Temporary HSV policy | **PASS, 같은 run 시간 분할만** — calibration587/587, holdout588/588 기록 label 일치 |
| Lifecycle/cleanup | **PASS** — owned absence, 복원, post actor0, server exit0, ports0 |

색상 label은 frame F의 snapshot 앞뒤를 확인한 CARLA client-cached `get_state` 읽기다. 서버 내부 state 적용 시각을 독립 입증하지 않았으므로 **exact same-frame server GT**라고 주장하지 않는다. 이전 신호 crash/hang의 exact root cause는 NOT_CONFIRMED다.

## 기준 원본 확인과 구현 경계

직전 `m3rgb-20260929-empty-road-positive-01`의 result/assessment/source manifest184개/config/launcher, 첫 원본 `00015786.bgra`와 preview를 직접 확인했다. 관측200/200·총230/230·10.000000149s·exit0 일치, 전체 전방 도로 장면 정상. 성공 당시 실행 명령·source/config 및 evidence hash를 새 checks/known-good-manifest.json에 고정했다. 기존 파일을 덮어쓰지 않았다.

실제 경로: **NaturalSignalAdapter → EmptyRoadRgbAdapter → M3FrontAdapter → M2ControlAdapter**. 기존 prepare/tick/camera+Radar spawn/listen/callback/ingress/collector/RawWriter/drain/close를 그대로 상속한다. SignalShadowAdapter/SignalRecoveryAdapter lifecycle 사용 없음. 공용 M1/M2 기존 파일 수정0. 새 파일은 `m3_signal_natural.py`, `run_m3_signal_natural.py`, `test_m3_signal_natural.py`, 종료 후 오프라인 utility `analyze_m3_signal_natural.py`다.

기존 sole consumer의 validated immutable packet을 받는 hook만 추가했다. callback은 바꾸지 않았다. 첫 raw는 inherited hook에서 즉시 저장하고, 이후 immutable payload 참조를 max8 packet queue로 전달한다. 새 observer가 ingress 데이터를 먼저 가져가지 않는다. Main runner는 same-frame sensor EgoState/label을 보존한64frame metadata와 연결하고 준비된 packet만 drain한다. image wait로 유일 tick을 막지 않는다. HSV는 actual 종료 후 수행한다. 센서 listener 중복 등록/두 번째 RGB 없음.

유지: Windows `D:/CARLA/client-check/Scripts/python.exe`3.12.14, CARLA client/server0.9.16, canonical launcher Default, Low/window1280×720/nosound/NoSplash/port2000, renderer override0. 실제 RHI는 UNVERIFIED/RECORD_ONLY. RGB1280×720/FOV90/mount(1.5,0,2)/sensor_tick0/lens_k0/kcube0, Radar 기존range60/FOV30×10/1500pps/mount 유지. GNSS/IMU N0 seed2042, dt.05, no-catch-up TickPacer, **직전 성공 경로의 dynamic spectator-follow ON** 유지. 단위 tick 주체 runner1개.

변경: road12 empty-road에서 **기존 corrected road15/lane1 정적 입력**으로 변경; 관측200→1200; read-only target/group/state observer 및 sensor-pose ROI/pixel 저장 추가. 신호 생성/새 접근로 탐색/teleport/재장착 없음. 공용 안전 검사를 비활성화하지 않고 매 tick 예상 밖 vehicle/walker 및 다른 relevant signal을 별도 확인했다.

## 실행 전 고정과 검증

Target: `results/m3/m3signal-20260929-road15-rgb-02-checks/offline/corrected-target.json`, SHA256 `ba464ef9f7b83a1002f403e23e9614b33d9984456fbbaf6e8dbb9cc4678159b3`. local installed carla.Map에서 JSON→동일 full validator9/9→실제 constructor 경계 PASS, Client/RPC0. Runtime은 실제 map 전체 stop waypoints로 재검사하고 road/lane/stop position/s/lamp geometry가 일치하는 정확히1개 신호를 새로 대응시켰다. ID34는 결과이며 과거ID를 가정해 찾지 않았다.

Actual 전 신규 natural4 + 기존 positive4 =8/8; 관련 전체227/227 PASS. 지연 RGB 원 frame/label 유지, 누락label UNLABELED, 잘못된 ROI를 absence/GREEN으로 취급하지 않음, 실제 bridge/consumer/writer의 첫 원본 후 강제예외→FAIL JSON 보존, inherited capture 경로 및 mutation 금지검사 포함. 전체 Windows/WSL suite 미실행. 종료 후 분석 split/색상 ambiguity 핵심2/2 추가 확인.

Source manifest187개 실행 전 고정, 종료 후187/187불변. HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb` + 미커밋 새 코드, commit/push0. 오프라인 analysis utility는 actual 후 추가했으므로 actual manifest에 포함됐다고 쓰지 않는다.

## 고정 저장·분할 정책

First raw1 + 기존 B2B selected22 + observation120tick마다 full10 + 각 색상 구간6번째 frame 대표 최대색당1(총3) = full raw 최대36장. ROI는 frame당 최대4096bytes, 초과/화면밖/pose누락을 명시하고 full RGB 성공과 분리한다. 기존 metadata24MiB, observer8MiB, sensor/log16MiB, preview8MiB allowance 포함 사전상한 **196,468,736bytes <200MiB**. 원본 sample 주기는 결과를 보고 변경하지 않았다.

분할: 연속 동일 label 구간마다 첫5ticks transition 제외 → 나머지 앞 floor(n/2) calibration/뒤 holdout. 누락 frame은 새 segment, UNLABELED 제외. Hue bands RED330→30(순환), YELLOW30.001→65, GREEN65.001→170; saturation/value 각각 .3/.5/.7의9조합만 calibration에서 비교. 최소1pixel 및 ROI1% support, 다색지원/지원없음 UNKNOWN. Calibration balanced accuracy 최대, 동률은 사전열거순서; holdout1회 평가/재조정0. 각색cal/hold10개 이상 필요 조건도 사전 고정했다.

## Actual timeline / 원본

- 실행 직전 CARLAprocess0/ports0. 새PID11808, UTC생성2026-09-29T13:06:48.5346601Z. 처음Town10HD_Opt 확인 후 Town02 explicit load1; async/null/rendered/actor0.
- Runner22:07:54.987723→22:09:20.261277 KST, exit0. Registered signal34/group[34,35,36], 각frozen=false, green10/yellow3/red2s 읽기. freeze/state/timing/reset setter **0**; 종료에도 신호 setter0. 자연 state 변화는 복원실패가 아니다.
- Ego135/collision136/GNSS137/IMU138/RGB139/Radar140. Base settling20, sensor startup30, observation1200 완료.
- RGB first18845/time31.29313573613763; last20074/time92.74313665181398. Startup18845–18874, observation18875–20074. 관측 시작 boundary32.74313575774431→92.74313665181398 = **60.00000089406967s**.
- RGB callbacks1230/valid1230, Radar1230, paired1230, 관측RGB1200/1200. Missing/gap/rejected/duplicate0, workererror0. 첫 startup frame INITIALIZING이라 ROI없음1, 하지만 원본은 저장. 전체in-bounds1229; 관측in-bounds1200/1200.
- Request interval62/62.5/63ms(min/mean/max), <50ms0. Fixed simulation.05와 wall-clock 간격을 구분한다.
- 첫 원본 `first-image/00018845.bgra`, 3,686,400bytes, SHA256 `548867d853a108febc907eabe80fad9fac3a15d30cfdd187071b41c6781401ae`. 첫preview 정상 road15 전방 장면 직접 확인.
- raw inventory: first1/3,686,400bytes + inherited22/81,100,800 + sample13/47,923,200, 모두 actual size/hash 일치. 1230장 전체 full raw 저장 아님. ROI1229장의 원 무손실BGRA와 전체 metadata 보존.
- Analysis preview 포함 실제 evidence **149,898,874bytes**, 200MiB 이내(최종 assessment는 별도 checks).

## 자연 주기 / 시각 검토 / HSV 결과

| label | frame 구간 | frame 수 |
|---|---|---:|
| RED |18875–19149|275|
| GREEN |19150–19349|200|
| YELLOW |19350–19410|61|
| RED |19411–20055|645|
| GREEN |20056–20074|19|

관측 합계 RED920/YELLOW61/GREEN219, UNLABELED0. Startup RED30을 포함한 runner총합RED950과 혼동하지 않는다. Transition25 제외, calibration587/holdout588.

Sensor GNSS/IMU pose에서 ROI **[694,333,702,363] (8×30)**. GT pose로 위치 보정 없음. 대표 full/crop: RED18994/YELLOW19354/GREEN19155. Overlay는 실제 신호 lamp 외곽과 정렬되며 crop에서 위 RED, 가운데 YELLOW, 아래 GREEN 점등을 직접 확인했다. 처음 이미지 및 `analysis/*-overlay.png`, `*-crop.png`, 확대 `*-crop6x.png`는 원본 derivative임을 구분한다.

Calibration만으로 임시 **S≥0.5,V≥0.3** 선택. S.3 조합은 Y/G에서 다색지원 UNKNOWN이 많았으며 calibration에서 제외된 선택안이다. Holdout 결과를 보고 threshold를 다시 조정하지 않았다.

| 색상 | calibration 일치/자료 | holdout 일치/자료 |
|---|---:|---:|
| RED |455/455|455/455|
| YELLOW |28/28|28/28|
| GREEN |104/104|105/105|
| 전체 |587/587|588/588|

모두 기록된 snapshot-bracketed 평가 label에 대한 일치다. **같은 run/고정장면 시간 분할**, 독립 장면·독립 run generalization 아님. 특히 transition25는 분류율 분모에서 제외했다. Frozen hue/support와 선택된 S/V는 **temporary**, production calibration은 NOT_VERIFIED다.

## Lifecycle / 역사 / 다음 결정

Collision0/crash0/timeout0/새crashartifact0. 기존 sensor stop/seal/drain PASS; 2460packets consumed, accepted_late1 final-boundary 안 처리, pending/active0. Owned actors135–140 destroy true, absence PASS. World settings/weather/spectator 복원PASS, independent Town02/async/null/rendered/vehicle-walker-sensor actor0. 신호 상태 자체는 자연 주기이므로 복원대상 아님.

PID/경로/UTC생성시각을 원본과 대조 후22:10:09.118530 KST 실제 UnrealWindow에 WM_CLOSE1회. Launcher22:10:10.5335146에 **exit0** 확인, ports2000–2002 released. 강제종료0, 다른 프로세스 종료0. Runner 원본 `COLLECTION_PASS_PENDING_SERVER_EXIT_AND_IMAGE_REVIEW`는 보존하고 최종분리판정은 checks/final-assessment.json에 기록했다.

과거 empty-road PASS 및 Shadow/prepare/road15 모든FAIL/운영체제 종료 이력 불변. 이번 성공으로 과거 freeze/renderer/spectator 원인을 확정하지 않는다. 여러 변수가 과거실패대비 달라졌으므로 인과결론 불가.

다음 행동1개: **이 B2B 기반 수집과 임시 HSV를 TrafficSignalObservation에 연결하는 최소 RED stop/GREEN restart 준비 범위를 검토한다.** Actual closed-loop, 이동 중 ROI/신호상태 전환 제어, production/다중교차로/날씨강건성은 아직 NOT_VERIFIED. 이번 승인 actual1회 소진, 추가 실행/commit/push/Notion 없음.

근거 root: `results/m3/m3signal-20260929-b2b-natural-01{,-checks,-server}`. Frozen plan/source manifest/known-good manifest/offline tests/runtime target/frames/result/server receipts/analysis assessment/final assessment를 보존한다. CHATGPT_HANDOFF는 본 상세기록을 최상단에 포함하고 과거 next-action을 현재 승인으로 재사용하지 않는다.


---
# HISTORICAL HANDOFF — 아래 당시 상태와 next-action은 현재 승인 아님

# CURRENT HANDOFF — Empty-road Front RGB actual PASS

# Empty-road Front RGB positive control — 2026-09-29

**EMPTY-ROAD FRONT RGB POSITIVE CONTROL PASS.** Actual은 fresh session 1회만 수행했다. Run `m3rgb-20260929-empty-road-positive-01`. 차량 정지 상태의 제한된 10 simulation seconds 수집 baseline이며, 장기 안정성이나 신호 기능 검증은 아니다. M2 COMPLETE 및 lead-vehicle LIMITED FIRST INTEGRATION COMPLETE 유지.

## 실제 성공 경로 선택과 차이

기준은 `m3b2b-20260922-front-empty-geometry-03`: 실제 RGB/Radar 457/457, same-frame457, cleanup/restoration/post actor0/server exit0 PASS. 보고서 `M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md`, source checkpoint `e445899367b7bfcbbf70b809bdb7e4ac455a4e3e` 및 당시 started/source hash/server plan을 대조했다.

이번 경로는 `EmptyRoadRgbAdapter → M3FrontAdapter → M2ControlAdapter → M1Adapter`다. SignalRecoveryAdapter를 사용하지 않는다. 기존 B2B의 camera/Radar blueprint·mount·spawn·listen, callback bridge, bounded ingress, single consumer, RawWriter, sensor finalization을 재사용한다. Camera1280×720/FOV90/sensor_tick0/lens_k0/lens_kcube0, mount(1.5,0,2), rotation0. Radar도 기존 H30/V10/range60/1500pps/mount를 유지한다. Sensor IDs: ego135/collision136/GNSS137/IMU138/RGB139/Radar140.

`config/m1_route.json`은 당시 SHA256 `dcec9ac5084b65726de91851fa648e6c70096749e1ca9b805bdf53646cb76171`와 동일하다. Town02 road12/lane-1, 기존46point route; 신규 route 생성/신호 target/ROI/global freeze/신호 색상 변경 없음. 원래 B2B spectator-follow는 ON으로 유지했다. 신호 작업의 no-follow mitigation을 재사용하지 않았다.

동일 canonical launcher 인수: `/Game/Carla/Maps/Town02 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash`. Renderer override·추가 stdout flags 없음. 실제 RHI는 UNVERIFIED/RECORD_ONLY이며 D3D12라고 추정하지 않는다. 현재 Windows Python3.12.14, CARLA client/server0.9.16. 과거 artifact에서 정확한 Python executable/version은 미기록이므로 완전 동일 환경이라고 주장하지 않는다.

차이: 과거 static30+20km/h 주행 대신 stationary startup30+observation200. 현재 승인된 no-catch-up TickPacer 사용; 과거 startup의 별도 sleep/주행 전 mount 승인 대기는 stationary override에서 제외. M3FrontAdapter의 원래 startup 부분만 `complete_front_startup()`으로 분리했고 기본 B2B body는 유지했다. 첫-image writer 추가는 sole consumer hook에서 실행한다. callback에 PNG 처리/RPC를 추가하지 않았다. PNG preview는 종료 후 저장된 BGRA에서 생성했다. 현재 M1 tick hook/route gate 및 M3 packet hook 등의 과거 대비 diff는 checks에 별도 보존했다. Reset/checkout 없음.

## Offline 및 source provenance

신규4/4, 관련 front-bringup/recovery/ingress/collector/pacing 포함195/195 PASS. 실제 callback bridge→ingress→consumer→RawWriter 경로에서 첫 frame 수신 뒤 강제 예외를 주어 BGRA 원본, frame/time, FAIL result.json 보존을 확인했다. CARLA actual과 mock 회귀는 별도다. 기존 route46/46 offline gate PASS. Full Windows/WSL suite는 미실행.

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb` + 미커밋 변경; 실행 전 source manifest184개 SHA256 고정, 종료 후184/184 불변. 기존505파일 비교에서 문서 갱신 전 변경은 승인된 `m3_front_adapter.py` 하나뿐이었다. 과거 B2B evidence 및 unrelated 보존.

## Actual timeline / 수집

- 기존 PID8144 종료 receipt 확인, 직전 CARLA process0/ports2000–2002 listener0 확인.
- Fresh server PID17084, UTC 생성 `2026-09-29T12:40:31.7205127Z`. 처음 실제 map Town10HD_Opt여서 Town02 explicit load1회. 독립 async/null/rendered/actor0 baseline 확인. Offline 검사를 실제 client run 대신 세지 않는다.
- Runner 시작21:41:26.444553 KST, 종료21:41:48.977471 KST, exit0.
- Base settling20/20: frames15766–15785.
- Sensor startup30/30: frames15786–15815.
- Observation200/200: frames15816–16015; boundary elapsed29.40512754768133→39.405127696692944, **10.000000149011612 simulation s**.
- RGB callbacks230/valid230, Radar230, same-frame pairs230. Observation RGB200/200. Missing/gap/duplicate/out-of-order/rejection0. Last returned tick16015. RGB source range15786–16015.
- Observation tick-request interval min/mean/max **62/62.5/63ms**, <50ms0. Fixed simulation step.05와 실제 wall-clock 요청 간격은 구분한다. Catch-up burst 없음.
- First raw frame15786, simulation time27.955127526074648, 1280×720 BGRA8 **3,686,400bytes**, SHA256 `963a1ee5e31ad3be0c56ed3da3f36341a564d5bbeb91dfe1b10c130b348bbe3c`. First-valid-image 보존은 selected offset을 기다리지 않는다.
- 첫 원본: `../results/m3/m3rgb-20260929-empty-road-positive-01/first-image/00015786.bgra`; preview `first-image/first-preview.png`; frame/time/hash receipt `first-image/first-receipt.json`. 시각 확인: 전방 도로 장면이며 blank 아님. 신호색 정확도 평가는 하지 않음.
- 기존 selected22장81,100,800bytes 및 first1장3,686,400bytes 보존. 각 inventory/actual size/hash 일치. 230장 전체를 raw로 보존한 것은 아니며 전체230 frame의 payload 검증/metadata를 보존했다.

## Cleanup / OS shutdown

Collision0, worker error0. Stop/seal/drain PASS, queued/occupied/active callbacks0. Drain 중 accepted_late1은 final frame boundary 안에서 수용됐으며 미처리 queue가 아니다. RGB/Radar/GNSS/IMU/collision/ego destroy 모두 true, owned absence PASS. Settings/weather/spectator restoration PASS. Independent post Town02/async/null/rendered, vehicle/walker/sensor actor0.

정상 종료 확인 중 첫 신원 string 비교는 PowerShell JSON의 자동 DateTime 변환 때문에 거부됐다. 종료 요청은 없었으며 UTC ticks 비교로 동일 신원을 재확인했다. `.CloseMainWindow()`는 false여서 메시지를 보내지 못했다. 실제 PID17084 UnrealWindow에 WM_CLOSE1회(21:46:14.0766637 KST), launcher가 **exit0**을21:46:15.4148794에 확인했다. 임시 close handle의 exit_code null을 정상0으로 채우지 않았으며 launcher receipt를 최종 근거로 사용했다. 강제 종료0, 포트2000–2002 listener0, 새 crash directory0. 다른 프로세스 종료 없음.

Runner 원본 result의 `COLLECTION_PASS_PENDING_SERVER_EXIT_AND_IMAGE_REVIEW`는 덮어쓰지 않는다. Preview 및 서버 종료 확인을 합친 최종 판정은 `../results/m3/m3rgb-20260929-empty-road-positive-01-checks/final-assessment.json`에 별도 PASS로 기록했다.

## 한계 / 다음 한 가지

이 실행 구성을 **제한된 stationary Front RGB 개발 known-good baseline**으로 보존한다. 과거 Shadow/prepare/road15 FAIL 및 crash/hang 원인은 소급 재판정하지 않는다. 과거 signal location의 문제 해결이나 renderer 내부 원인 확정은 아니다. 신호 ROI/HSV/RED stop/GREEN restart actual은 미검증이다.

다음 수정 대상은 환경 재설치/renderer 탐색이 아니라 **이 B2B 기반 known-good RGB 경로에 필요한 최소 신호 통합 seam을 검토하는 것**이다. 이번에 신호 기능 추가/두 번째 actual은 하지 않았다. Git staging/commit/push/Notion0. Handoff는 로컬 갱신만 한다.


---
# HISTORICAL HANDOFF — 아래 당시 기록의 상태와 next-action은 현재 승인 아님

# CURRENT HANDOFF — failed dedicated server OS termination, 2026-09-29

**전용 PID8144 종료 확인 / OS ports2000–2002 해제 확인.** 아래 과거 “PID8144 생존”은 그 시각의 관측이며 현재 상태가 아니다. 원본 run/result/raw evidence/과거 보고서는 수정하지 않았다.

## 승인 범위와 신원 대조

사용자가 `m3signal-20260929-road15-rgb-02`의 해당 프로세스 하나에 한해 기존 강제 종료 금지를 해제했다. 정상 WM_CLOSE(2026-09-29 20:50:26.635091 KST)가 이미 실패했으므로 반복하지 않았다. 새 CARLA server/client 접속, world.tick, 실제 시험은 모두0회. 소스 수정/테스트/commit/push/Notion도0회.

- PID: **8144**.
- Executable: `D:\CARLA\0.9.16\CarlaUE4\Binaries\Win64\CarlaUE4-Win64-Shipping.exe`.
- Launcher 원본 UTC 생성 시각: **2026-09-29T11:47:38.0283413Z** (KST20:47:38.0283413).
- 최초 현재 확인21:12:55.3128889 KST 및 종료 직전 process handle의 경로/UTC 생성 시각이 원본 `server-started.json`과 일치. 별도 원본 process-identity.json의 PID/경로도 일치.
- 생성시각 비교는 기존 `scripts/run_m1_session.py::parse_server_created_at`를 재사용했다. 표시 KST 문자열을 새로 파싱하지 않았다. .NET UTC round-trip의 소수점7자리 보존.
- 종료 전 ports2000/2001/2002의 소유자는 모두8144. 정상 종료 요청 원본 참조와 stdout 마지막35줄을 새 종료 디렉터리에 보존했다.

## 실제 종료와 확인

- **2026-09-29 21:13:42.6383119 KST**, 검증한 동일 `System.Diagnostics.Process` 객체/유지한 handle에 **Kill() 1회**.
- Process-name 전체 종료/자식 트리 종료/다른 PID 종료 없음. GPU reset/서비스 재시작/재부팅 없음.
- 최대30초 대기 한도, 21:13:43.0006388 KST에 **TERMINATED** 확인.
- 실제 retained process handle의 **ExitCode = -1 (0xFFFFFFFF)**. 정상 exit0으로 표현하지 않는다.
- `PidPresentAfter=false`, ports2000–2002의 listener **0**, 다른 PID 소유 listener도 없음.
- Forced termination used = **YES**, calls=**1**, error=null.

## 과거 CARLA 판정과 구분

`road15-rgb-02 runtime=FAIL`, `CARLA actor cleanup=FAIL`, `signal/settings/weather/spectator restoration=NOT_VERIFIED`, `in-session post actor absence=NOT_VERIFIED`를 그대로 유지한다. OS 프로세스 소멸은 과거 actor 정리/신호 복원의 증명이 아니다. 누락된 RGB 전체 원본을 복구하거나 다른 이미지로 대체하지 않았다. M2 COMPLETE와 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지.

종료 receipt: `results/m3/m3signal-20260929-road15-rgb-02-os-termination/termination-receipt.json`.
직전 identity/원본 비교/로그 tail/원본 파일 hash와 보존 검증도 같은 디렉터리에 있다. Handoff 외 기존 working-tree 파일은 수정하지 않았다. STATUS/NEXT_ACTIONS의 이전 생존 문구 역시 당시 기록으로 남겨 두었으며 이번 최신 종료 상태는 이 handoff와 receipt가 우선한다.

## 다음 기술 작업 — 이번 승인으로 실행하지 않음

**과거 성공한 empty-road Front RGB 경로의 현재 동작 확인.** 그 실행 전에는 첫 유효 RGB 전체 원본을 즉시 exclusive 저장하도록 해야 한다. 추가 actual 실행은 별도 승인 대상이며 이번 OS 종료 요청으로 자동 진행하지 않는다.

---
# HISTORICAL HANDOFF — 원본 보존, 과거 생존/next-action은 현재 상태·승인이 아님

# CURRENT HANDOFF — 2026-09-29 road15 / actual attempts exhausted

최신 결과와 잔존 PID8144 상태를 먼저 읽는다. Fresh session2/2 소진, 자동 추가실행/commit/push없음. 과거 next-action은 현재 승인이 아니다.

# Road15 canonical generation / actual RGB recovery — 2026-09-29

**수치 경계 수정 및 offline/server full route gate PASS. 운용 가능한 지속 RGB 수집 구성은 아직 확보하지 못했다.**

승인된 fresh session 최대2회를 모두 사용했다. 첫 실행은 이번에 추가한 pre-prepare map 초기화 누락으로 FAIL, 수정 후 두 번째 실행은 실제 RGB 4개 frame 연결 후 서버 RPC timeout으로 FAIL. 추가/양성대조 세션은 실행하지 않았다. M2 COMPLETE / 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지. 과거 FAIL/PASS/BLOCKED와 raw evidence는 그대로다.

## 1. 실제 수치 변환 경계와 최소 수정

공식 CARLA0.9.16 [client Map.cpp](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/LibCarla/source/carla/client/Map.cpp)의 `Map::GetWaypointXODR`는 `float s`를 받는다(54–62행). 설치 binding의 `__doc__`도 C++ `(unsigned int,int,float)` signature다. 이는 JSON 숫자 반올림 결함이 아니라 Waypoint.next의 double s를 client XODR float 인자로 넘기는 경계다. `struct.pack/unpack('f')`로 변환한 33.71586351993748은 실제 반환 33.71586227416992와 정확히 같다.

`src/autonomy/adapters/m3_signal_route.py::canonical_signal_target`를 **생성 경계에서만** 사용한다. 요청 address로 `get_waypoint_xodr`를 1회 호출하고 반환 waypoint의 s/road/lane/section/pose/yaw/width/junction을 함께 저장한다. requested_s/canonical_s/delta는 `route_generation`에 별도 기록. 원 target/lamp/stop geometry는 deepcopy로 보존한다. 입력 수정/반복 투영/round/road15 예외 없음.

`SignalRecoveryAdapter.inspect_target`의 생성 결과에도 같은 방식을 적용한다. Runtime은 동결 JSON을 `load_target`으로 읽고 **입력 그대로** 진단과 전체 검사를 먼저 한다. 새 inspect 결과와 정적 metadata 전체 비교 후 session-local signal ID만 치환한다. route를 새 후보로 바꾸거나 검사 중 자동 보정하지 않는다. 전체 gate는 freeze/spawn보다 먼저 실행된다.

공용 `route_map_validation.py`는 변경하지 않았다: S tolerance1e-6m, canonical position0.15m/heading0.001rad/width0.05m 그대로. section/junction일치·next 연결·진행방향·정지 경계를 signal 전용 검사에서 추가 확인한다. OpenDRIVE s는 lane1 진행 방향에서 감소하며 route 누적 주행거리와 구분한다.

| index | requested OpenDRIVE s (m) | canonical s (m) | canonical−requested (m) |
|---:|---:|---:|---:|
| 0 | 33.715863519937479 | 33.715862274169922 | -1.2457675566679427e-06 |
| 1 | 32.715863519937479 | 32.715862274169922 | -1.2457675566679427e-06 |
| 2 | 31.715863519937482 | 31.715864181518555 | 6.6158107259184362e-07 |
| 3 | 30.715863519937486 | 30.715864181518555 | 6.6158106903912994e-07 |
| 4 | 29.715863519937489 | 29.715864181518555 | 6.6158106548641626e-07 |
| 5 | 28.715863519937493 | 28.715864181518555 | 6.6158106193370259e-07 |
| 6 | 27.715863519937496 | 27.715864181518555 | 6.6158105838098891e-07 |
| 7 | 26.7158635199375 | 26.715864181518555 | 6.6158105482827523e-07 |
| 8 | 25.715863519937503 | 25.715864181518555 | 6.6158105127556155e-07 |

## 2. 오프라인 통합 검사

`check_m3_signal_route.py`: 설치된 Town02.xodr → local carla.Map → generator → **실제 runner JSON writer** → **실제 runtime loader** → 공용 `validate_route_map`와 signal 추가 검사를 통과했다. Client/RPC=0. 9/9 road15/lane1/section0/non-junction/width4m. Canonical address/position residual0, lane1의 감소 s/앞방향 순서/1m 연결 유지. 정지 boundary longitudinal start/end = 22.00316351391643 / 14.003156136914518m; stop lamp 물리 geometry 미변경. 오프라인은 선택된 stop boundary, 실제 runtime은 전체 traffic light의 stop waypoints로 기존8m gate도 확인했다.

기존 recovery03 config는 point0 canonical lane/s/junction/width 오류를 그대로 재현. wrong road, lane, 의미 있는 s+1m, position+0.3m, section, junction, 순서 변경은 모두 FAIL; 잘못된 입력은 검사 후에도 불변. 총8 rejection checks PASS.

- CARLA package0.9.16 / Windows Python3.12.14.
- XODR SHA256 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`.
- Corrected target SHA256 `ba464ef9f7b83a1002f403e23e9614b33d9984456fbbaf6e8dbb9cc4678159b3`.
- 최초 관련 route/signal89/89 PASS, 실제 첫 오류 수정 후90/90 PASS(exit0). Full Windows/WSL suite 반복 없음.
- 첫 오류를 놓친 이유: runner unit test는 route method를 mock했고 local Map full gate는 통과했지만 실제 adapter.connect 초기화 경계까지 연결하지 않았다. 이후 **real connect → mock world + actual local Map → real full preflight** 통합 확인 추가. 이 추가 오프라인 검사는 실제 서버 호출이 아니다.
- 기존 exclusive sensors child ownership, method/property bool telemetry, 실제 writer/failure finally, RHI UNKNOWN RECORD_ONLY, default RGB spawn/listen, bounded frame/time joins 포함.

## 3. Actual1 — m3signal-20260929-road15-rgb-01

PID13840, server start20:44:33.414225 KST. Fresh process/ports0; 초기Town10HD_Opt → Town02 explicit load1; async/null/rendered/actor0. Runner20:45:38.778583–20:45:45.000046, exit1.

`a.connect()` 후 `a.route_diagnostics(target)`가 `_road_map`에 접근했으나 기존 M1은 prepare 안에서만 그 변수를 생성한다. **AttributeError — 이번 사전검사 연결의 초기화 누락**이다. Local route 데이터 문제/renderer 결과가 아니다. Signal freeze0, actor0, settling0, runtime0, RGB0. Cleanup/독립postsettings/weather/view/actor0PASS; global_signal_restoration의 빈 배열ok는 신호 미조작(N/A)이다. Normal WM_CLOSE20:46:39 부근, serverexit0/ports0.

사용자 승인 분기 B 적용: `SignalRecoveryAdapter.connect`가 base connect 후 같은 world의 map을 미리 확보하도록 최소 수정. 새 회귀 및 실제 연결경로 오프라인 gatePASS 뒤에만 남은 fresh session을 시작했다. 첫 결과는 FAIL 그대로 보존한다.

## 4. Actual2 — m3signal-20260929-road15-rgb-02

PID8144, server start20:47:38.028341 KST. 동일 Windowsclient/canonicallauncher/Low1280×720/nosound/DX11요청/-dx11. 초기Town10HD_Opt → Town02 explicit load1, baseline async/null/rendered/actor0. RHI startup은 UNVERIFIED/RECORD_ONLY. Camera1280×720/FOV90/mount(1.5,0,2)/lens_k0/lens_kcube0/default postprocessing 그대로, no-follow/no-catch-up dt.05, stationary brake. Controller/Behavior/Localization/HSV/Phase schedule 변경 없음.

| 경계 | 실제 관측 |
|---|---|
| 20:48:35.492802 | runner 시작 |
| before freeze | runtime9점 full route PASS; 모든 s residual0/position error0, offline동일. 입력 JSON을 재생성하지 않음 |
| static target | road15/lane1/actor34/group[34,35,36] exact geometry PASS |
| signal setup | 전체24 state/timing/frozen 저장 후 global freeze, RED command |
| base prepare | settling20/20, frame12750–12769, follow skipped |
| full prepare | ego135/collision136/GNSS137/IMU138/RGB139, parent135/alive/listening true/listen1 |
| acquisition | 4ticks12770–12773, simulation29.77722953259945–29.927229534834623s |
| first RGB | frame12770/time29.77722953259945s, callbackmonotonic46103.718s |
| color phase | RED offsets0/1의 2ticks12774–12775까지 return |
| last returned tick | frame12775/time30.02722953632474s, request/return monotonic46103.906s |
| next tick | PhaseA RED offset2의 world.tick(10) timeout. 반환 frame 없음. 12776은 예상 다음 frame이며 관측값이 아니다 |
| finally | actor destroyfalse, view/settings복원timeout, independent postserver_version30s timeout |
| 20:49:41.594311 | result.json FAIL저장, runnerexit1 |

GNSS/IMU same-frame pair 6/6(12 callbacks), missing/duplicate/out_of_order/callback_error0, unconsumed0. RGB callbacks5, frame12770–12773의 4개만 원 frame/time과 연결했다. pending12774는 finish_camera에서 frame ID만 기록했으므로 평가 image 수에 포함하지 않는다. 첫 frame은 localization INITIALIZING으로 ROI 없음. 나머지 3frame은 sensor-derived READY pose로 ROI[694,333,702,363](8×30)를 계산했다. GT는 각 source frame의 평가 RED label로만 사용했다.

성공 tick26회(settling20+runtime6), request interval min/mean/max62/62.52/63ms, <50ms0. 실패 tick은 성공 timing 배열에 없으므로 해당 duration은 추정하지 않는다.

### 수집 / ROI / 분류의 별도 판정

- **Actual RGB reception observed = YES**: 유효 payload 길이와 원 frame/time을 확인한 4frame.
- **Sustained RGB / color collection = FAIL / INCOMPLETE**: PhaseA 이미지 RED/YELLOW/GREEN=0/0/0.
- **ROI = in-bounds projection3frame, full-frame visual alignment NOT_VERIFIED**. Classifier 성공을 뜻하지 않는다.
- calibration/holdout 각각0. HSV calibration/classification NOT_RUN. RED stop/GREEN restart NOT_RUN.
- **Raw full-frame PNG / overlay = NOT_SAVED**: 기존 writer는 PhaseA offsets15/35/55에만 PNG를 저장하며 그 시점에 도달하지 못했다. 받은 payload는 메모리에서 처리했으며 `frames.jsonl`에는 3frame의 실제 ROI RGB값과 pose가 남았다. Full image는 복원할 수 없다. 이 증거 저장 한계를 명시한다.
- `-checks/recorded-roi-pixels-12773.svg`는 저장된 240개 RGB pixel을 12배 표시한 파생 그림이다. 원본 full-frame/overlay가 아니다. 3frame은 ACQUISITION/excluded이므로 calibration 자료로 바꾸지 않는다.
- inventory 빈 배열, final_capture_file_count0, final_capture_bytes0. 빈 inventory를 evidence 성공으로 판정하지 않는다.

### Server / cleanup 중간 관측

20:50 당시 새 crash artifact 없이 PID8144가 살아 있으나 RPC는 응답하지 않았다. 정상 WM_CLOSE만 요청했다. stdout 마지막 줄은 `g.TimeoutForBlockOnRenderFence = 300000`이다. 이 줄만으로 RenderThread crash나 원인을 확정하지 않는다. 최종 관측은 아래에 별도로 기록한다.

Collision은 마지막 cached 기록0이며 timeout 이후 상태는 미확인이다. destroy135–139 모두false, cleanupFAIL. signal_restore_errors가 비어 있어도 비동기 setter 요청만으로 복원이 검증됐다고 볼 수 없다. 전체24 signal / settings / weather / spectator / owned actor absence / post actor0는 **NOT_VERIFIED**다.

## 5. 해석과 다음 설계 판단

Canonical s 생성 수정은 offline/server 양쪽에서 확인됐지만 renderer 해결책은 아니다. Road15에서 실제 RGB를 받았지만 몇 frame 후 RPC가 끊겼으므로 **운용 복구 PASS가 아니다**. 두 번째 세션을 Python harness 수정 재검증에 사용했으므로 historical empty-road positive control은 이번에 NOT_RUN이다. 세 번째 서버를 시작하지 않는다.

잔존 서버의 종료가 먼저다. 종료가 확인된 뒤의 기술 후보는 **B2B 등 과거 성공 empty-road Front RGB 경로를 현재 환경에서 재사용하는 stationary positive control1회**다. 같은 signal road15 반복, 임의 target 변경, no-listen 세분화, HSV 조정, driver 설치를 진행하지 않는다. 다음 수집에서는 첫 유효 RGB도 exclusive 저장하여 초기 실패 시 원본 이미지 부족을 피할 필요가 있다. 이번 actual 후 source에는 그 변경을 추가하지 않았다. 후속 실행은 별도 승인 대상이다.

## 6. 보존과 변경 범위

HEAD/main `ef35b7533a1157d5beb89fada2f5000e8d6258eb`, staged0, commit/push/Notion 없음. Source manifest172개 actual 전후 SHA256 일치, 과거 signal evidence329개 SHA256 일치. M2/lead 이력과 unrelated 파일을 삭제·변경하지 않았다. 최종 modified tracked8, untracked75.

이번 코드 변경은 새 `m3_signal_route.py`, `check_m3_signal_route.py`, recovery adapter의 generator/prepare 전 map 초기화/전체 gate, runner의 UTF8 loader/동결 입력 route 유지/freeze 전 검사, 관련 tests다. Shared route validator, M1/M2, camera 설정, TickPacer, Controller는 이번에 수정하지 않았다. 이미 미커밋이던 launcher/다른 adapter/문서를 함께 stage하지 않았다.

근거 경로는 `results/m3/m3signal-20260929-road15-rgb-01{,-checks,-server}`와 `...-02{,-checks,-server}`다. 각 원본 result/stdout/tick/frame/canonical 진단/source 및 config hash/offline gate/test log를 보존한다. 과거 next-action은 현재 승인이 아니다.

## 7. 최종 종료 관측 — 2026-09-29 20:55:07 KST

**두 번째 서버 PID8144는 정상 WM_CLOSE 요청에도 아직 종료되지 않았다.** `HasExited=false`; ports2000/2001/2002 모두8144소유. Server exit코드는 **NOT_OBSERVED**, port release **FAIL / NOT_COMPLETED**. Windows `Responding=true`는 window/process 상태이며 CARLA RPC 정상이라는 뜻이 아니다. RPC timeout과 별도로 적는다. 새 CrashContext/minidump directory는 없어 이번 실패를 과거 RenderThread Assert/access violation과 동일 signature로 분류할 근거가 없다. Exact render/source trigger **NOT_CONFIRMED**.

Actual1 serverexit0은 확인됐고 Actual2는 잔존한다. 이번 승인에는 강제 프로세스 종료가 제외되어 있어 force kill은 하지 않았다. 정상 종료 요청을 숨기거나 종료PASS로 채우지 않는다. PID8144 종료/port release가 확인되기 전 어떠한 새 서버도 시작하면 안 된다.

**현재 가장 가까운 행동 하나: 잔존한 이 전용 PID8144의 종료 방식(제한적 강제 종료 포함 여부)을 사용자가 결정한다.** 종료가 확인된 이후의 기술 후보만 historical-success empty-road Front RGB positive control이며, 이번 승인으로 자동 진행하지 않는다. Actual예산2/2소진. Full Signal Shadow / HSV / RED-GREEN control은 실행하지 않았다.

최종 재확인 2026-09-29 20:57:56 KST: PID8144 생존, ports2000/2001/2002 점유, server exit observation 파일 없음. 정상 종료/port release는 여전히 미완료다.


---
# HISTORICAL HANDOFF — preserved, not current authorization

# CURRENT HANDOFF — RHI record-only recovery, 2026-09-28

아래 최신 결과가 우선한다. 이번 승인 actual2회 소진, 추가 실행 없음. 과거 next-action은 현재 승인이 아니다.

# Signal RGB recovery — RHI record-only, 2026-09-28

**RGB 복구 미달성. 이번 요청의 fresh session 2회 모두 사용했고 추가 실행하지 않았다.**

`rgb-recovery-02 = FAIL — server RenderThread Assert / Pure virtual function`.
`rgb-recovery-03 = FAIL — route-map canonical s preflight`.

과거 `rgb-recovery-01 = BLOCKED / RHI UNVERIFIED`는 별도 승인·별도 시도이며 그대로 보존한다. M2 COMPLETE 및 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지. Signal RGB/HSV/RED stop/GREEN restart 성공을 주장하지 않는다.

## 정책 변경과 최소 수정

사용자의 새 지시에 따라 RHI 미확인 hard gate를 **RECORD_ONLY**로 바꿨다. `scripts/run_m3_signal_recovery.py`의 `ACTUAL_RHI_UNVERIFIED` 예외를 제거하고 requested/observed/verification을 원본 그대로 result와 scenario에 기록한다. Launcher/호출 경로에 같은 hard gate가 남아 있지 않음을 검색 확인했다. 서버 연결/초기화 오류, actor/port 소유권, output exclusive creation, route validation은 유지한다.

신호 대상은 새 session의 inspect 결과와 정적 metadata 전체를 비교한다. Session-local `signal_id`만 정적 비교에서 제외하고 실제 선택된 ID를 새 `selected-target.json`에 저장한다. Road/lane/좌표/s/lamp geometry/기타 static field는 exact comparison, container normalization만 적용한다. 수치 tolerance를 바꾸지 않았다.

기존 recovery adapter/queue16/history64/최대40 acquisition ticks/RED60-YELLOW60-GREEN60/transition5/calibration5–31/holdout32–59를 재사용했다. Camera spawn/listen ON, GNSS/IMU 유지, no-follow/no-catch-up/.05s/stationary brake. RGB default/config/mount/lens, Controller/Behavior/Localization/route gate 수정 없음. GT는 scenario/evaluator만 허용. New framework, 설치, 추가 detector 없음.

이전 테스트 source115 SHA256 모두 일치 확인 후 변경했다. 신호 관련 **64/64 PASS, exit0** (기존60 + 신규4): UNKNOWN이어도 main/prepare/collection/writer 정상, UNKNOWN을 VERIFIED로 바꾸지 않음, UNKNOWN에서 접속/prepare 실패 보존, session ID와 정적 geometry 분리. 기존 실제 writer·실패 finally·동일frame·exclusive output·method/property·RGB default regression 포함. 전체 Windows/WSL 반복 없음.

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb` / main. 각 run의 `-checks/source-before.json`에 source115 hash, approved-config 및 실제 프로세스 명령행을 보존했다. 두 actual 사이 코드 변경 없음. Commit/push/staging/Notion 없음.

## 공통 실행 구성

Windows Python3.12.14/CARLA0.9.16, canonical Shipping executable. 실제 PID 명령행에 `-dx11`, 상충 `-dx12` 없음. Windowed1280×720/Low/nosound/Hidden launch 및 stdout/stderr/log 인자 유지. Actual RHI startup declaration은 두 실행 모두 미확인. DLL 로드로 확정하지 않는다.

각 fresh server는 처음 Town10HD_Opt였고 기존 observer로 Town02 explicit load **각1회**, 그 뒤 async/null/rendered/actor0를 확인했다. Runtime 전 대상 참조를 새로 확보했다. 최초 성공/실패 RGB 설정 전체 비교는 직전 [보고서](M3_SIGNAL_RGB_RECOVERY_2026-09-28.md)의 결과를 재사용하며 다시 튜닝하지 않았다.

## Attempt 1 — `m3signal-20260928-rgb-recovery-02`

### 시간순 evidence (KST)

| 시각/경계 | 실제 결과 |
|---|---|
| 12:51:43.677672 | Fresh PID14632 시작, process/port0 확인 후 canonical launch |
| 12:52:39.734031 | Runner 시작. Static target road5/lane-1/actor28 일치 |
| Signal setup | group [28,29,30]. 전체24 traffic lights의 state/timing/frozen baseline 저장, global freeze 요청 |
| Base prepare | settling20/20, frames11630–11649, follow OFF |
| Full prepare | ego135/collision136/GNSS137/IMU138/RGB139. RGB parent135/aliveTrue/listeningTrue, listen1 |
| Runtime1 | frame11650, sim25.11438362672925s, GNSS+IMU pair 수신, RGB0 |
| Runtime2 | frame11651, sim25.164383627474308s, GNSS+IMU pair 수신, RGB0 |
| Runtime3 | world.tick(10) timeout. RGB max40 window 중 2tick만 완료; FIRST_RGB_NOT_RECEIVED40tick 만료와 구분 |
| 12:53:45.585708 | Runner FAIL result 정상 저장, exit1. Cleanup/post도 실패 기록 |
| 12:54:10.225487 | 소유 UnrealWindow에 정상 WM_CLOSE 전송. 강제 종료 없음 |
| 오류 창 | `Pure virtual function being called while application was running (GIsRunning == 1).` 기록 |
| 12:54:50.091685 | 증거 저장 후 오류 dialog에 정상 WM_CLOSE |
| 12:54:50.293286 | 새 CrashContext 생성. XML+minidump는 읽기 전용 |
| 12:56:50.539322 | Supervisor가 server **exit3** 관측 |
| 12:57:46.048631 | CARLA process0, ports2000–2002 해제 확인 |

RGB callback0 / image0 / valid payload0 / first RGB frame,time 없음. RED/YELLOW/GREEN 자료0/0/0, selected 이미지와 ROI overlay 없음. GNSS/IMU missing/duplicate/out-of-order/callback_error0, raw4 measurements=2pairs. Color phase 진입 전 failure다.

### 실패 계층과 renderer evidence

새 artifact: `UE4CC-Windows-853DDDFA4D4FA1D96060D49B6DC1B161_0000`.

- CrashType **Assert**, ErrorMessage **LowLevelFatalError Line475 / Pure virtual function being called**.
- Crashed thread **RenderThread 1**, thread ID8712.
- PCallStack 첫 executable offsets `+0x2e63aac`, `+0x2e62c5d`, `+0x1bcb3a6`; source-level 함수 추정하지 않음.
- **GameData `RHI.RHIName = D3D11`**가 crash 후 확보됐다. Startup `UNVERIFIED` 기록을 덮어쓰지 않고 `renderer-postcrash.json`에 확인 시점과 근거를 별도 기록한다. 단순 `-dx11`/DLL 기반 주장이 아니다.
- 과거 null EXECUTE/READ access violation과 이번 **pure-virtual Assert**를 같은 exception으로 합치지 않는다. 일부 module offset이 겹쳐도 exact root cause=NOT_CONFIRMED.
- Startup/material log에는 `M_BuildingMaterial`의 non-external Texture2D sampler 경고가 있다. 이것을 crash 원인으로 확정하지 않는다.

이 시도는 Python serializer/ownership/RHI gate 실패가 아니다. RGB spawn/listen 이후 서버 RenderThread failure로 acquisition이 중단됐다. Color classifier는 아직 실행되지 않았다.

### Cleanup 한계

Destroy139/138/137/136/135 모두 false, cleanup tick/restore_view/restore_settings RPC timeout. Post independent server_version RPC도30초 timeout. 따라서 owned absence/global signal/settings/weather/spectator restoration은 **미확인/실패**다. `signal_restore_errors=[]`는 async 요청에서 즉시 예외가 없었다는 의미일 뿐 global restore PASS 증거로 사용하지 않는다. 강제 종료 없이 서버 자체 crash exit3 후 process/ports0만 확인했다.

## Attempt 2 — `m3signal-20260928-rgb-recovery-03`

첫 시도의 실제 server/render failure와 종료·포트 해제 후 승인된 **scene-only bypass**를 선택했다. 저장 candidate15개 중 road5 제외, 기존 B4F 실제 RGB 시작점까지 거리로 비교했다. 가장 가까운 후보 actor34/road15/lane1은67.731580m, 차순위 actor35는87.233077m, actor30은90.981613m.

사전 config `-03-checks/selected-static-target.json`:

- start CARLA xyz `(189.70018005371094,147.37142944335938,0)`.
- Internal yaw `-1.572154805266946 rad`, width4m, 9 route points.
- stop `(189.6815948486328,169.3745880126953,0)`.
- lamp world geometry8vertices를 파일에 고정. 같은22m approach 생성 방식, stationary brake.
- 동일 client/camera/DX11 요청/no-follow/수집 코드. Session-local target34, group [34,35,36].

| 시각/경계 | 결과 |
|---|---|
| 12:58:17.540938 | Fresh PID9200 시작 |
| 12:59:11.873869 | Runner 시작, static whole-geometry match PASS, 전체24 signals 저장/freeze |
| Base prepare preflight | `Route map mismatch: point 0: canonical lane/s/junction/width` |
| 결과 | Ego/sensor spawn0, settling0, runtime0, RGB listen/callback0. Renderer RGB boundary NOT_EXERCISED |
| 12:59:18.290539 | FAIL 저장, runner exit1. Cleanup/restoration PASS |
| 12:59:58.551949 | 정상 WM_CLOSE |
| 13:00:00.087728 | Server **exit0** 관측 |
| 13:00:19.220783 | Process0/ports released |

전체24 signal baseline/post 값 일치, settings/weather/spectator 복원 및 독립 post Town02/async/null/rendered/actor0 PASS. 새 crash artifact0. Actual RHI는 이 session에서 **UNVERIFIED** 유지; 첫 서버의 D3D11 값을 두 번째로 전이하지 않는다.

### 서버 종료 후 offline 진단

설치 `Town02.xodr`로 local `carla.Map`을 만들었다. **Client/RPC/서버 실행 없이** 기존 gate를 그대로 호출해 같은 failure를 재현했다. XODR hash `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`.

Point0 stored s `33.71586351993748m`, canonical returned s `33.71586227416992m`, 차이 `-1.2457675566679427e-6m` = **-1.245768µm**. 기존 S_TOLERANCE_M=`1e-6m`를 넘는다. Returned road15/lane1/nonjunction/width4는 일치한다. Point1도 같은 차이, 나머지7개는 약0.661581µm다. 상세 `offline-canonical-diagnosis.json`.

따라서 현재 evidence에서 특정 geometry/identity 이탈보다 canonical s 숫자 왕복 경계가 직접 rejection을 설명한다. Runtime의 실제 rejected target 세부값은 로그에 없으므로 이 수치는 **동일 설치 지도 기반 offline 재현값**으로 구분한다. 이번에 tolerance/route/position을 고치지 않았다.

대체 후보는 stop/topology 조건과 static geometry 일치로 골랐지만 **full canonical route gate를 server 시작 전에 통과시키지 못한 준비 부족**이 있었다. 그 결과 두 번째 예산은 RGB boundary에 도달하지 못했다. 두 번째 실패 후 추가 세션으로 보충하지 않았다.

## 독립 최종 판정

| 항목 | Attempt1 / recovery02 | Attempt2 / recovery03 |
|---|---|---|
| 서버 기동 | PASS | PASS |
| 서버 runtime | RenderThread Assert / FAIL | route preflight 종료, RGB 운영 NOT_RUN |
| RHI requested | dx11 | dx11 |
| RHI observed | 초기UNVERIFIED → crash artifact D3D11 | UNVERIFIED |
| RGB acquisition | FAIL, callback0 | NOT_REACHED |
| RGB frame/time 정합 | NOT_EVALUATED | NOT_EVALUATED |
| ROI / color data / HSV | NOT_RUN / 0·0·0 / NOT_RUN | NOT_RUN / 0·0·0 / NOT_RUN |
| Cleanup / restoration | FAIL / UNVERIFIED | PASS |
| Server exit / ports | exit3 / released | exit0 / released |

대표 원본 이미지/ROI overlay 경로는 **없다**. Calibration/holdout를 GT label이나 합성 이미지로 대체하지 않았다. Empty rows에서 원본 `evaluator_label_matches=true`가 나오더라도 실제 정합 PASS로 해석하지 않는다. 별도 assessments에 NOT_EVALUATED로 명시했다.

**현재 바로 신호 개발을 이어갈 수 있는 실제 RGB 운용 구성은 아직 확보하지 못했다.** DX11 요청만으로 이 scene의 crash가 해소되지 않았으며, 다른 scene의 RGB 동작은 아직 미검증이다. 원래 road5 결함 해결/렌더 root cause 확정/Full Signal PASS를 주장하지 않는다.

## 보존 및 다음 행동 하나

각 run 원본 result/metadata/raw-sensors/empty image inventory/tick log/source manifest/commandline을 보존했다. `.dmp`는 원본 위치에서 읽기 전용, Git 제외. 과거 recovery01 및 모든 이전 signal FAIL/PASS도 그대로다. 이번 실제2회 이후 추가 실행/수정후 재실행 없음. No commit/push/Notion, staged0, unrelated 보존.

다음 행동 하나: **road15 대체 접근로의 canonical s 직렬화 왕복 경계를 offline에서 최소 보완하고, 전체 route preflight를 실행 전 통과시키는 것**. 아직 수정하지 않았으며 실제 재수집에는 새 승인이 필요하다. RHI 확인만을 위한 새 서버나 driver/engine 설치를 제안하지 않는다.

검산 완료: 과거 evidence250개 hash 불변, 이번 source115개 실행 전후 불변. `-02-checks/integrity.json` 참조.


---
# HISTORICAL HANDOFF — 이하 모든 next-action/승인은 당시 기록

# CURRENT HANDOFF — RGB recovery attempt, 2026-09-28

이 절이 최신 판정이다. 아래 HISTORICAL 구역의 다음 행동/승인 문장은 현재 승인이나 자동 실행 지시가 아니다. 추가 actual은 실행하지 않는다.

# Front RGB recovery attempt — 2026-09-28

**BLOCKED — ACTUAL RHI UNVERIFIED. RGB 수집 복구는 달성하지 못했다.**

Fresh server/session은 승인된 최대 2회 중 **1회** 시작했다. 시험1의 renderer 확인 단계에서 중단했고 시험2는 실행하지 않았다. RGB/HSV/신호 제어를 PASS로 기록하지 않는다. M2 COMPLETE와 앞차 LIMITED FIRST INTEGRATION COMPLETE는 유지한다.

## 1. 승인 범위 / 실행 provenance

- Attempt ID: `m3signal-20260928-rgb-recovery-01`.
- HEAD: `ef35b7533a1157d5beb89fada2f5000e8d6258eb`, main. Commit/push/Notion/staging 없음.
- Source SHA256: `results/m3/m3signal-20260928-rgb-recovery-01-checks/source-before.json` (115 files).
- 고정 config: 같은 checks 폴더 `approved-config.json`.
- 실제 서버 기록: `results/m3/m3signal-20260928-rgb-recovery-01-server/`.
- 판정: checks의 `assessment.json`, `rhi-evidence.json`.
- Windows Python3.12.14/CARLA0.9.16. Canonical Shipping executable와 Low/1280x720/windowed/nosound/RPC2000 유지, 실행 인자에 `-dx11`만 renderer 선택으로 추가. `-dx12` 없음.
- 추가 진단 인자: `-log -stdout -FullStdOutLogOutput -FORCELOGFLUSH -abslog=...`. stdout/stderr redirection. Background helper launch는 Hidden으로 실행했으며, 렌더 옵션 자체를 no-rendering으로 바꾸지 않았다. 이전 visible launch와의 차이도 숨기지 않는다.

## 2. 실제 성공 RGB 경로와 비교

비교 기준은 B4F 실제 성공 `m3b4f-20260923-single-lead-gap-velocity-01/front/config.json`, 당시 server-plan, 현재 adapter, 최근 no-listen02 prepare metadata다. 비교 결과는 checks의 `camera-comparison.json`에 보존했다.

| 항목 | 기존 Front RGB 성공 | Signal 경로 / 이번 준비 |
|---|---|---|
| Requested attrs 전체 | 1280×720, FOV90, sensor_tick0, lens_k0, lens_kcube0 | 동일 6개 |
| Actual attrs 전체 | 당시 RGB actor 기록 | no-listen02 RGB actor 기록과 차이 **0개** |
| Postprocess/lens | 실제 attrs에 enable_postprocess_effects=true 등 기록 | 전체 비교에서 차이 없음; 이번에 변경 없음 |
| Mount / rotation | (1.5,0,2)m / (0,0,0)° | 동일 |
| Spawn/attachment | spawn_actor, attach_to ego, default attachment | 동일 API, 명시 attachment override 없음 |
| Prepare 순서 | base settling → GNSS/IMU → lead hook → RGB/Radar | base settling → GNSS/IMU → RGB; Radar/lead 없음 |
| Sync | .05s | .05s 유지, no-catch-up TickPacer |
| Buffer | callback → bounded ingress/history/worker, static30tick warmup | 기존 Signal exact-current-image blocking queue; 새 recovery는 queue16 + metadata history64, nonblocking read |
| 위치/신호 | single-lead 주행 장면, signal freeze 없음 | road5/lane-1 target28, stationary, group freeze 호출의 global 부작용 반영 |
| View | 기존 lead adapter의 view 경로 | dynamic follow OFF, baseline save/restore 유지 |
| Server executable/quality | 동일 Shipping 경로, Low/1280×720 canonical flags | 동일; 이번만 explicit DX11 요청 |
| Actual historical RHI | B4F server-plan에 실제 RHI 기록 없음 | crash들의 D3D12 근거와 성공 B4F의 RHI를 혼동하지 않음; 이번도 active RHI 확정 실패 |
| Client | B4F Windows detector 구조와 기존 client path | Windows Python3.12.14/CARLA0.9.16 사용; 당시 모든 Python 패키지 binary 동일성까지 확인한 것은 아님 |

즉 camera 속성 차이를 발견하여 수정한 작업이 아니다. 성공한 Front adapter의 제한된 frame-history 원칙만 사용했고, Radar/검출기/앞차 framework를 가져오지 않았다. 기존 `SignalShadowAdapter.image()`의 최대2초 exact-current-frame 대기는 남겨두되 이번 별도 recovery runner에서는 호출하지 않는다. 이미지를 기다려야 다음 tick을 진행하는 구조를 피하면서 source frame/time은 보존한다.

## 3. 공식 외부 API 의미 확인

공식 tag **0.9.16** 소스 기준이며 설치 Shipping binary와 exact build/commit 동일성은 미확인이다.

- [SceneCaptureSensor.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/SceneCaptureSensor.cpp#L514): BeginPlay의 render target InitCustomFormat, TextureTarget/설정, **UpdateContent/Activate (L537–538)**는 listen 여부와 별개다. No-listen을 render-resource initialization 없음으로 해석할 수 없다.
- [Sensor.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Sensor.cpp#L54): Tick L60–76의 client-listening 검사/return은 별도 경로다.
- [TrafficLight.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/TrafficLight.cpp#L48): Freeze L48–51은 **FreezeAllTrafficLights**를 호출한다. 과거 group [28,29,30] save/freeze 반환은 그 세 신호만 얼렸다는 뜻이 아니다. 과거 원본 결과는 보존하되 global frozen-state 복원 범위가 입증되지 않았던 한계를 별도 명시한다.
- [InertialMeasurementUnit.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/InertialMeasurementUnit.cpp#L28): 초기 두 위치0/이전dt=max; L99–118에서 현재·두 이전 위치의 이차 미분 후 history update. No-listen02 GNSS 위치와 .05s로 두 번째 가속도를 계산하면 yaw-only 근사 `[-36868.225417,-76620.886008,-75.154177]`, raw는 `[-36868.222656,-76620.882813,-75.154182]`다. 초기 history 과도값과 강하게 일치하며 물리 폭주/렌더 crash 원인 증거가 아니다. Full pitch/roll 재현은 아니며 계산 파일 `imu-initial-history-analysis.json` 보존.

## 4. 최소 수정 및 offline 검증

- `scripts/start_m1_town02.ps1`: default renderer 인자 유지, 이번 run에만 DX11 선택 + 로그 수집 옵션. 상충 DX12 인자 없음. 정상 process lifetime 감독 유지.
- `src/autonomy/adapters/m3_signal_recovery.py`: 기존 RGB spawn/listen·GNSS/IMU·no-follow 재사용. 모든 traffic-light baseline을 **첫 freeze 전** 저장하고 global frozen-state + state/timing 복원/검증. Mixed frozen baseline은 임의 복원하지 않고 거부. 기존 adapter의 global contract를 전역 변경하지 않는 recovery 전용 subclass.
- `src/autonomy/m3_signal_collection.py`: bounded64 history, exact source frame/time join, 중복/누락 history/time/payload 오류를 분리. 현재 색상으로 지연 이미지를 재라벨하지 않음.
- `scripts/run_m3_signal_recovery.py`: actual RHI evidence를 먼저 요구. 최대40 acquisition ticks → RED/YELLOW/GREEN60씩, 첫5 transition, 기존 calibration27/holdout28씩 분리. PhaseB 없음. Final drain 최대 wall1s/추가 simulation tick 없음. 이미지 budget200MiB, selected 3장/color와 ROI, 실제 JSON writer/실패 finally 경로.
- `tests/test_m3_signal_recovery.py`, `tests/test_m1_launcher.ps1`: 변경 경계 검사.

신호 suite **60/60 PASS**, exit0: 기존53 + 신규7. 신규에는 real main/metadata/JSON의 정상·prepare예외·runtime예외, source label join/잘못된 frame 거부, global freeze scope, 실제 collector+PNG/inventory까지 포함한다. 서버 동작은 double이며 실제 CARLA 검증과 구분한다. 기존 suite가 root+sensors exclusive ownership, method/property telemetry, RGB 기본 spawn/listen을 함께 커버한다.

Launcher **26 assertions PASS**, 실제 process 생성 없는 offline test. Command: `D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p test_m3_signal*.py` (PYTHONPATH=src), `tests/test_m1_launcher.ps1`. 전체 Windows/WSL suite는 실행하지 않았다. Broad serializer/default=str/overwrite/threshold tuning 없음.

## 5. 실제 attempt timeline (KST)

| 시각 / 단계 | 관측 |
|---|---|
| Launch 전 | CARLA process0, ports2000–2002=0, launcher blockers0 |
| 12:29:54.978474 | Fresh PID19460 시작, DX11+로그 인자 |
| 12:29:55–58 stdout | LogMemory와 r.* quality console 값. 선택 RHI/device 선언은 없음 |
| RHI 확인 | d3d11.dll/dxgi.dll 로드, D3D12 DLL 없음. 동시에 d3d9/OpenGL32도 로드. DLL 존재만으로 active RHI라 확정하지 않음 |
| 로그 검사 | stdout 확보, stderr 확보. 요청한 Unreal.log 없음, 설치/LocalAppData Saved/Logs의 해당 파일 없음 |
| 중단 판정 | **ACTUAL_RHI_UNVERIFIED**. prepare/actor spawn 전에 중단 |
| 독립 snapshot | fresh map Town10HD_Opt / async / null / rendered / vehicle0 walker0 sensor0. Town02 load 미실행 |
| 12:31:34.205479 | CloseMainWindow=False: Hidden window여서 MainWindowHandle0 |
| 12:32:05.313135 | PID19460의 exact UnrealWindow에 정상 WM_CLOSE 전송 성공; 강제 종료 없음 |
| 12:32:07.292419 | launcher가 **server exit0** 관측 |
| 12:32:17.370515 | CARLA process0, ports2000–2002 해제 확인 |

독립 snapshot 읽기만 했고 world/map/weather/view/state를 변경하지 않았다. Actor cleanup 대상 없음; signal/settings/weather/spectator restoration은 **N/A (미변경)**이지 실제 prepare restoration PASS가 아니다.

종료 stderr에는 secondary-server I/O cancellation/socket error가 있었고 stdout에 secondary disconnect가 기록됐다. 이것을 숨기지 않는다. 서버 exit0 및 새 crash artifact0이며, runtime timeout이나 RenderThread crash로 분류하지 않는다. Raw log는 보존했다.

시험2의 전제는 **시험1 actual RHI와 prepare PASS 후 유사 render crash**였다. 이번에는 RHI 미확인이므로 시험2를 실행하지 않았다. 남은 한 session 예산을 같은 설정의 로그 재시도에 전용하지 않았다.

## 6. 계층별 최종 결과

| 계층 | 판정 |
|---|---|
| SERVER/RENDER RECOVERY | **BLOCKED / active RHI UNVERIFIED**. 서버 시작/읽기RPC/정상 종료는 가능했지만 RGB 복구 증거 없음 |
| RGB ACQUISITION | NOT_RUN. RGB actor0, callback0, first frame/time 없음 |
| SIGNAL ROI | NOT_RUN, 대표 이미지 없음 |
| STATIONARY COLOR DATA | NOT_RUN. RED0/YELLOW0/GREEN0 |
| TEMPORARY HSV POLICY | NOT_RUN; calibration/holdout data 없음 |
| CLEANUP/RESTORATION | 독립 actor0, owned actors 없음, mutation0/restoration N/A, serverexit0/portsreleased |

실제 수집 runner는 renderer gate 때문에 호출하지 않았다. Base settling0 / runtime0 / signal freeze0 / GNSS/IMU/RGB spawn0. “카메라를 켰는데 이미지0” 실패로 해석하지 않는다. 기존 render crash의 재현 여부도 이번에 시험하지 않았다.

## 7. 보존 / 다음 결정

과거 signal/prepare/isolation evidence **224개 SHA256 불변**, 실행 source manifest **115개 불변**을 최종 확인했다. Original FAIL/PASS 변경 없음. 현재 main/HEAD 유지, modified tracked8/untracked70/staged0. 이번 tracked 변경은 launcher/test와 상태문서4개뿐이며, 기존 m3_signal_adapter 및 unrelated daily 기록은 시작 시 내용 그대로다. Raw/weights/unrelated/autosave/handoff staging 없음. 검산: checks/final-integrity.json.

**지금 바로 signal RGB 개발을 이어갈 수 있다고 실제 확인된 구성은 아직 없다.** 다음 행동 하나는 **이 Shipping 패키지에서 active RHI를 입증할 수 있는 읽기 전용 확인 방법을 확정하는 것**이다. 새 launch/추가 actual은 자동 진행하지 않는다. 원인 추적 확대·설치 없이 확인 방법이 없는 경우, 별도 사용자 결정 없이는 RHI gate를 낮추지 않는다. Exact render root cause=NOT_CONFIRMED, DX12 원인 확정 아님. Offline collector/global restoration 변경은 actual NOT_RUN이다.


---
# HISTORICAL HANDOFF — 아래 기록과 next-action은 당시 상태이며 현재 승인이 아님

# M3 RGB spawn/no-listen retry02 — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL**

Run `m3signal-20260928-rgb-spawn-no-listen-02`; actual exactly1. Failure layer CARLA/Unreal RenderThread, not telemetry. No repair/retry, no Full Shadow/HSV/control.

## Provenance / setup

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`; source manifest sibling `...-02-checks/source-before.json`, all source hashes unchanged postrun. No new source changes or tests this turn; preceding offline53/53PASS approved. No commit/push/stage. Historical191/191 hashes unchanged including original no-listen01FAIL/runtime0.

Windows Python3.12.14/CARLA0.9.16, canonical fresh PID19420 start11:24:31.585862 KST, same render flags/DX/client/pacer10s timeout. Process/ports/client0 before start. Fresh Town10HD_Opt; existing explicit Town02 load1 then independent async/null/rendered/actor0. Same road5/lane-1 target28/static whole-dict equality PASS; group28/29/30 save/query/freeze returned. Saved states Red/Green/Red, frozenFalse, timing red2/yellow3/green10. Same start pose/blueprint/weather.

## Durable preparation evidence

`prepare-metadata.json` saved successfully using fixed rgb_telemetry, plain numeric/boolean fields. Ego135/collision136/GNSS137/IMU138/RGB139. RGB parent135, aliveTrue, listeningFalse, listen_calls0, callbacks0. Actual production1280x720/FOV90/sensor_tick0/lens_k0/lens_kcube0, mountx1.5/z2 attached to ego. enable_rgbTrue/listen_rgbFalse; no callback queue/no image()/image consumption. No added per-tick camera-alive RPC; alive verified before runtime only.

Settling20/20 frames14375–14394, skipped20; request intervals19 min62/mean62.473684/max63ms, <50ms0. Full prepare returned. Prepare independent observer limitation (frame0 snapshot/empty actor arrays) remains preserved; not interpreted as absence or elapsed time.

## Runtime / failure timeline

- Runner started11:25:24.101532 KST.
- RED command returned before runtime.
- Runtime tick1 frame14395, simulation24.892165437340736s, request/return12310218000000ns; GNSS137+IMU138 same-frame callbacks.
- Runtime tick2 frame14396, simulation24.942165438085794s, request/return12310281000000ns; same-frame pair2. Interval63ms; prepare→tick1 interval2078ms includes existing prepare observation. No <50ms interval among returned ticks.
- Tick3 `world.tick(10)` timed out10000ms. No returned frame/monotonic completion record for this failed tick; do not fabricate frame14397 as returned. runtime2/20, not1-second completion.
- New crash dump header11:25:31 KST (seconds precision), directory created11:25:31.812382. Exact RPC→crash causal timing unresolved.
- FOLLOW_VIEW_SKIPPED22=20+2; dynamic spectator RPC0. Listen0/callback0 maintained in rows/final result. No RGB stream client handling.
- Collector acquired2 same-frame pairs; no missing/duplicate violation in recorded rows. Frame14396 IMU accelerometer contains large raw values [-36868.22265625,-76620.8828125,-75.15418243408203]; retained without normalization or causal claim. GNSS/IMU transport pairs are not claimed as normal Localization performance.
- Finally attempted cleanup; five destroy returns false; restoration RPC2s timeouts; independent post30s timeout. Result saved FAIL11:26:31.889383, native runner exit1. Telemetry/failure persistence fix actually worked.

## New crash signature / comparison

Raw directory `UE4CC-Windows-B77D80304BBC043D090C09AC8D4288CE_0000` in CARLA Saved/Crashes, read-only; not copied/staged. RenderThread1 / thread21564. Exception0xC0000005, **EXECUTE address0**, parameters[8,0], RIP0, RSP0x2529e7c908. RIP is in no module; first named PCallStack return frame is CarlaUE4+0x2e63aac (do not call this the fault RIP). No symbols/function guesses.

Compared by module-relative offsets (ASLR bases ignored):

| Prior | PCallStack | Crashed-thread stack | Exception |
|---|---|---|---|
| Shadow01 PID14900 RenderThread3 | old18/new19, first7 same; first divergence zero-based7; common15 | 8/8 identical | same null EXECUTE/RIP0 |
| Prepare02 PID24496 RenderThread2 | same as Shadow01 comparison | 8/8 identical | same null EXECUTE/RIP0 |
| Shadow03 PID3824 RenderThread2 | old18/new19, common17, first divergence0 | old26/new8, first8 same | old READ0x1e30d0168/RIP Carla+0x2e63aa9, differs |

Thus similar RenderThread access-violation family, NOT identical full stack signature. New PCallStack19:
Unknown+0; Carla+2e63aac,2e62c5d,1bcb3a6,1bc1c3a,1bcdc62,1839834,1b97dee,1b980e7,1b43cb8,1b67870,1071cfa,1071f9e,22c58d2,22c6493,120e07b,120bce1; KERNEL32+2cdf7; ntdll+7ee4c.
Full parsed stack/context/hashes in checks/crash-comparison.json.

## Lifecycle outcome

Collision events recorded0; no completed safety performance claim. CleanupFAIL, destroy139/138/137/136/135 false, owned absence NOT_VERIFIED. Signal restore call errors[] but post check unavailable: signal restoration NOT_VERIFIED. Settings/weather/spectator restoration NOT_VERIFIED; independent postactor0 unavailable, not inferred from OS exit.

CloseMainWindow accepted11:27:12.597970 after runner ended. Crashed process lingered without a window. Later guarded termination was considered/requested, but Get-Process found PID already absent, so **Stop-Process was NOT executed**. Supervisor recorded own exit **-1073741819 / 0xC0000005 at11:28:18.545346**, not normalexit0. OS11:28:51.480467 process0/ports0. No restart.

## Decision / next action

**Active listen is NOT NECESSARY for reproduction**: a similar render crash happened with actual RGB actor present, listen0/callback0/no image consumption. Camera creation/render-resource initialization becomes a stronger candidate in this scenario; this does not prove it is the root cause or exclude freeze/location/renderer interactions. Exact source-level trigger NOT_CONFIRMED. The earlier RGB-absence1PASS and no-listen01harnessFAIL remain as recorded.

Next action ONE: review a read-only comparison of the RGB actor creation/render-resource initialization path and choose the next single-variable isolation scope. No further actual automatically authorized/executed. Full RGB Shadow/HSV/RED-GREEN remains NOT_RUN.

Evidence root `results/m3/m3signal-20260928-rgb-spawn-no-listen-02/`: prepare-metadata, result, runtime2 rows, tick/follow, sensor logs, separate assessment. Checks and server records in corresponding sibling directories. Handoff/doc/status updated only; unrelated preserved.


---
# Previous handoff preserved

# RGB no-listen telemetry fix — 2026-09-28

**RGB NO-LISTEN TELEMETRY FIX = OFFLINE VERIFIED**

## Historical failure remains

`m3signal-20260928-rgb-spawn-no-listen-01` remains FAIL. RGB139 spawned/listen0/callback0, settling20/20 frames13880–13899, runtime0/20. New harness telemetry stored `camera.is_listening` bound method in `rgb_before_runtime.listening`. Initial prepare-metadata write failed before RED/runtime; caught exception remained in result while offending field also remained, so final result.json serialization failed again. Server exited0/postactor0, no new crash; render reproduction NOT_EVALUATED, not a no-listen actual PASS. Prior source-level render trigger remains NOT_CONFIRMED. Missing original result.json is not recreated.

## Minimal change

`SignalShadowAdapter.rgb_telemetry()` reuses `m1_adapter.listening(sensor)` unchanged: property→bool; callable→call→bool. Exception/unavailable propagates to runner's existing FAIL path as traceback text. Method is never published into result.

Telemetry converts actor/parent IDs and counters to int, alive to bool (callable if applicable), listening through existing helper. Parent absence is None. Attribute dictionary is accepted only with str keys/values; unknown objects raise explicitly, never default=str/stringify/drop. Builder must finish before `result['rgb_before_runtime']` assignment, so failure does not publish partial bad telemetry.

Runner uses saved primitive parent/listening values for attachment/listening guard too; fixes the second implicit truthiness-of-method bug. Existing strict `json.dumps(..., allow_nan=False)` remains. No global serializer fallback.

Finally now catches cleanup exceptions into `cleanup.ok=False` plus traceback, and catches auxiliary follow/tick-file write errors individually so final result write is reached. Final result remains strict; actual storage failure on result.json itself cannot be guaranteed away and is not hidden. No shared M1/M2, spawn/listen/blueprint/mount, renderer/map/freeze/pacer, sensor schedule, Controller/Behavior/ROI/HSV changes.

## Offline regression

New **6/6**, all signal **53/53 PASS**, exit0.
Command: `PYTHONPATH=src; D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p test_m3_signal*.py`.
Log: `results/m3/signal-no-listen-telemetry-fix-offline/tests.log`.

Tests call actual runner main, actual production telemetry builder, actual strict writer and temporary files, with only CARLA operations replaced offline. Tests are self-contained (static target read fixture; no dependency on raw historical evidence).

1. Method-shaped is_listening=False: prepare-metadata exists, JSON parse PASS, boolean false/numeric IDs, forced exception before runtime still writes FAIL result.
2. Property-shaped equivalent: same result.
3. Inject prepare-metadata OSError: runtime not called; safe/close/post and final FAIL result preserved with serialized error and valid metadata.
4. Diagnostic method raises: no partial rgb_before_runtime field, explicit error, final FAIL result exists.
5. Cleanup raises after forced runtime-boundary error: both primary and cleanup tracebacks preserved, final result exists/cleanup false.
6. Unexpected attribute object rejected explicitly, final failure persists without broad string conversion.

First run53PASS; fixture independence refinement followed by final53PASS. No failing tests. Full Windows/WSL suite not run (shared contracts unchanged). **CARLA/API actual=0**, no client/server start, no inference, no Notion, no commit/push/staging.

## Readiness and next action

Same RGB spawn/no-listen actual1 is ready for a separately approved retry, with no claim it will avoid render failure. Offline validation only. Next action ONE: review this fix and approve or defer exactly one unchanged-condition actual retry. No automatic actual.

Modified code: `src/autonomy/adapters/m3_signal_adapter.py`, `scripts/run_m3_signal_rgb_no_listen.py`; new test `tests/test_m3_signal_telemetry.py`. Status/next/decisions/development log and uncommitted handoff updated. Historical evidence hashes unchanged; unrelated preserved.

Historical protected files: 191/191 SHA256 unchanged.


---
# Previous handoff preserved

# M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION — 2026-09-28

**M3 SIGNAL RGB-SPAWN-NO-LISTEN ISOLATION FAIL**

Failure layer: newly added harness telemetry serialization. Server/render failure NOT observed. Runtime isolation window NOT_EXERCISED. Actual attempted exactly1; no repair/retry or Full Shadow continuation.

## Source provenance / implementation

Base HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`. No new checkpoint/commit/push; source SHA256 manifest `results/m3/m3signal-20260928-rgb-spawn-no-listen-01-checks/source-before.json` fixed before actual and all hashes unchanged afterward. Staged0.

`src/autonomy/adapters/m3_signal_adapter.py`: default `enable_rgb=True, listen_rgb=True`. Isolation passes True/False: same RGB blueprint attributes/mount/spawn/ego attachment, returns before callback definition/listen. No callback queue allocated; image() explicitly rejects this mode; finish_camera returns without queue wait. Shared M1/M2 code untouched. Existing shared close still calls sensor.stop; CARLA logged a nonfatal not-listening warning for RGB139.

New `scripts/run_m3_signal_rgb_no_listen.py` copies previous20-tick stationary isolation flow with RGB expected1, listen/callback expected0. Added pre-runtime telemetry parent/alive/listening/attributes. Tests extended `tests/test_m3_signal_rgb_absence.py`.

## Offline tests and coverage gap

`PYTHONPATH=src; D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p test_m3_signal*.py`: **new2 / total47 PASS**, exit0. Production default RGB listen preserved. No-listen production prepare chain on doubles spawned ego/collision/GNSS/IMU/RGB; GNSS/IMU listen retained, RGB listen0;20 settling ticks/no dynamic follow/no added sleep. Runtime-window function test20 passed without queue/image consumption.

**Tests did not exercise main() prepare-metadata JSON serialization against the actual method-shaped is_listening binding.** Offline PASS must not be presented as actual isolation PASS. No fullsuite/WSL needed or executed.

## Actual setup

Run `m3signal-20260928-rgb-spawn-no-listen-01`. Dedicated fresh server PID15896, start10:59:05.471436 KST; unchanged canonical launcher/renderer flags, Windows Python3.12.14/CARLA0.9.16. Prelaunch process0/ports0/related clients0. Fresh Town10HD_Opt; existing Town02 load1, independent baseline Town02/async/null/rendered/actor0. Town02 road5/lane-1 target28 and full static metadata comparison passed, same start/config/group query+freeze prepare path. Group target expectation28/29/30 unchanged, actual saved group values were lost with result.json serialization failure.

## Failure timeline / exact call path

1. Static preflight and signal setup returned; existing base prepare ran20 settling ticks **13880–13899**. Request intervals19: min62 / mean62.473684 / max63ms, <50ms0. FOLLOW_VIEW_SKIPPED20, dynamic spectator RPC0.
2. ControlTap/SensorTap initialized and GNSS137/IMU138 spawned/listen configured (`sensors/sensor-settings.json`). RGB blueprint configured, camera139 spawned with attach_to ego, `listen_rgb=False` returned before listen. Camera139 existence supported by cleanup warning `attempting to unsubscribe ... sensor wasn't listening: Actor139(sensor.camera.rgb)`.
3. a.prepare returned, runner constructs rgb_before_runtime with `listening=a.camera.is_listening`. **The installed CARLA binding exposes Sensor.is_listening as function, not property**; bound method was put in result dictionary. Actor.is_alive is property. Confirmed after run by import-only class inspection, no client/API connection.
4. `write(out/'prepare-metadata.json',result)` invokes json.dumps and fails `TypeError: Object of type method is not JSON serializable`. This is before prepare-snapshot, RED command and runtime_window. First traceback was caught into result.errors but not persisted.
5. Finally safe/cleanup/post observer execute. RGB stop warning is nonfatal. `post.json` saved at **11:00:03.662523 KST**.
6. Final `write(out/'result.json',result)` encounters the same still-present method object and fails again. Console traceback shows runner line80 → write line10 → JSON TypeError. Native exit1 recorded **11:00:03.6946109**. Neither prepare-metadata.json nor result.json exists. Do not fabricate either as original runtime evidence.
7. Normal CloseMainWindow accepted11:00:46.902870; server supervisor **exit0 at11:00:48.312738**. OS after11:01:02.848511: process0/ports0/new crash directories0.

## Recorded / unrecorded values

- RGB139 spawn confirmed; listen0 by executed no-listen branch and warning; callback0 by no registration (final counter JSON NOT_SAVED). Client image/queue consumption NOT_RUN; queue absent.
- GNSS137/IMU138; actual runtime pairs0, collector callbacks0, raw file empty. Settling precedes their spawn. No false claim of received callbacks.
- Ego/collision spawned by completed base prepare; exact IDs **NOT_RECORDED** in durable metadata (do not infer135/136 from expected numbering).
- RGB attached via production spawn `attach_to=self._vehicle`; runtime parent ID/alive boolean were collected in memory but **NOT_SAVED**, independent verification not claimed.
- Runtime **0/20**, stationary RED command **NOT_REACHED**, planned1s window NOT_RUN. No runtime frame range. No RGB image, HSV, Phase A/B or signal driving.
- Crash0 / timeout0 observed; no new crash artifact/signature. Cannot claim targeted render crash was non-reproduced over the planned window because that window never ran.

## Cleanup/restoration evidence limits

Post observer: Town02/async/null/rendered, vehicles0/walkers0/sensors0; snapshot14763. Offline comparison of saved preflight/post confirms settings/weather/view/map restored (errors0).

Per-actor destroy return values and cleanup report existed only inside unserializable result and were not saved; mark **NOT_RECORDED**, not an invented full cleanup PASS. Final actor absence independently confirmed. Signal restoration was attempted in close and subsequent query path exists, but actual values/check verdict not saved → **NOT_VERIFIED**. No extra live query or retry added to recover it.

Separate `assessment.json` records this forensic failure and verified post/exit facts; it does not replace missing original result or change FAIL to PASS.

## Interpretation / next action

This is **a harness telemetry bug introduced in this task**, not signal classifier failure and not evidence that RGB camera existence requires/does not require active listening to trigger crash. Camera actor was created, but planned20 runtime ticks were not exercised. Camera existence vs active capture question remains **UNRESOLVED**. Previous render-crash exact root cause remains **NOT_CONFIRMED**.

Next action ONE: minimum callable/property normalization for telemetry using existing adapter `listening(sensor)` semantics plus JSON serialization regression with method-shaped real-binding doubles and failure finalization coverage. No algorithm/scene/threshold/renderer change. Do not rerun actual until separately approved; no fix performed after this actual FAIL.

Historical Shadow01FAIL/Prepare01FAIL/Prepare02FAIL/Prepare03PASS/Shadow02FAIL/Shadow03FAIL/RGB-absencePASS all retained; **72/72 historical hashes unchanged**. Raw dump/evidence/handoff/unrelated not staged. No Notion.

Evidence root `results/m3/m3signal-20260928-rgb-spawn-no-listen-01/`; console/native exit/source/hash/OS in sibling `...-checks/`; server supervisor in `...-server/`.


---
# Previous handoff preserved

# M3 SIGNAL RGB-ABSENCE ISOLATION — 2026-09-28

**M3 SIGNAL RGB-ABSENCE ISOLATION PASS**

Run `m3signal-20260928-rgb-isolation-01`; actual exactly 1; no retry/repair/full Shadow continuation.

## Source / single-variable scope

Base HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`. Optional new checkpoint was not created; uncommitted source was frozen with `results/m3/m3signal-20260928-rgb-isolation-01-checks/source-before.json` SHA256 manifest. Post-run source hashes all unchanged. No commit/push/staging/Notion.

`SignalShadowAdapter(folder, *, enable_rgb=True)` preserves production RGB ON. Only this runner passes `False`: inherited CarlaAdapter/M2ControlAdapter prepare still creates ego/collision/GNSS/IMU; return occurs before RGB blueprint/spawn/listen. `front_bumper` local geometry read precedes the optional RGB block. Shared M1/M2 code unchanged. Output stays runner-owned root / tap-owned exclusive `sensors/`.

Changed runtime implementation files: `src/autonomy/adapters/m3_signal_adapter.py`, new `scripts/run_m3_signal_rgb_absence.py`; new tests `tests/test_m3_signal_rgb_absence.py`.

Signal target/route/spawn/group freeze/weather/render flags/client/pacer/10s timeout unchanged. Dynamic follow remains OFF; baseline spectator save and restoration ON. Runtime is stationary RED, 20 ticks only. No RGB/Radar/RF-DETR/HSV/Phase B/signal-control/Localization evaluation added. GNSS/IMU same-frame collection uses original ControlTap. Existing inherited brake=1 remains; each runtime tick reissues safe brake. No throttle driving command.

## Offline validation

Command: `D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p 'test_m3_signal*.py'`, `PYTHONPATH=src`.

New 3/3; total signal 45/45 PASS, exit0. Tests exercise production Signal→M2→Carla prepare chain against server doubles (no CARLA import/API): ego/collision/GNSS/IMU spawn/listen, RGB spawn0 when disabled, default RGB spawn/listen preserved, 20 settling ticks and skipped follow20, only initial spectator get, no added sleeps. Runtime test checks exact20 advances/pairs, RED once, no image call/no replacement sleeps. Full Windows/WSL suite not run (not required). No initial failing test.

## Fresh session / environment

Windows Python3.12.14 / CARLA0.9.16; dedicated PID14964 started 10:34:34.007243 KST. Canonical `scripts/start_m1_town02.ps1 -Mode Start`; identical render/default DX settings, no renderer change.

Prelaunch 10:34:23.588504 KST: CARLA process0, ports2000–2002 listener0, related Python/ScenarioRunner/ROS client0. Initial restricted process-detail query was access-denied, then approved read-only OS query confirmed baseline; no inference from denied query.

Fresh actual map Town10HD_Opt; existing explicit Town02 load once. Independent Town02 baseline 10:35:12.060796: async/null/rendered/actor0. No settings repair. Canonical args unchanged: Town02 command argument, windowed1280x720, qualityLow, nosound, RPC2000, NoSplash.

Static target matches whole normalized dictionary exactly; candidates for actor28=1. Road5/lane-1; identical lamp geometry and route, start `(92.082756,191.594452,0.5)` CARLA coordinates, yaw0.026263°.

Group order `[28,29,30]`; saved Red/Green/Red, frozenFalse each, red2/yellow3/green10 seconds. Existing setup queries and freeze(True) returned for all; no individual RPC begin/end timestamps in this runner. Target RED command returned before runtime tick1. Post queries equal saved state/timing/frozen values.

## Actual chronology and measurements

- Runner started 10:35:26.778164 KST; result finalized 10:35:38.933589.
- Ego135, collision136, GNSS137, IMU138; RGB actor0 (not spawned), callback0; no replacement camera.
- Base settling **20/20**, frames **13255–13274**; full non-RGB prepare returned.
- Settling request intervals (19): min62 / mean123.368421 / max1219ms; <50ms0. Long interval preserved, not explained as a new root cause.
- Prepared independent observer has snapshot frame0/timestamps0 and empty actor arrays despite actual sensor creation. This is an observation limitation; not used for runtime duration or cleanup success, and not repaired. Actual tick/callback evidence is authoritative for the runtime interval.
- Final settling→runtime request interval2078ms (includes existing prepare observer work); no causation claim.
- Runtime **20/20**, frames **13275–13294**, fixed dt0.05, nominal1.0 simulation second.
- GNSS/IMU same-frame pair **20/20**, callbacks40; timestamps24.710302889347076→25.66030290350318s. First-to-last is 19 intervals/0.950000014156s, not full20-tick duration.
- Runtime request intervals (19): min62 / mean62.473684 / max63ms; <50ms0.
- `FOLLOW_VIEW_SKIPPED`40 = settling20 + runtime20; dynamic spectator get/set0. Initial save/cleanup restoration RPCs remain.
- Collector duplicate/out-of-order/missing/callback-error0, unconsumed0, pending0. Each row records frame/timestamps/request-return/wait/interval/pair/RGB-zero evidence and is flushed to runtime.jsonl.
- Collision0; no RPC exception, crash or timeout. Native runner exit0.

## Cleanup, restoration and server

Destroy138/137/136/135 true; existing close checks exact owned IDs absent from world enumeration and snapshot. Cleanup.ok true; settings/weather/view/map restored. Signal group saved==post-restoration query including all timings and frozen state, no errors. Independent post 10:35:38.930522: **Town02 / async / null / rendered / vehicle0 / walker0 / sensor0**, nonzero snapshot frame14064. Settings/weather/view comparison PASS.

Normal CloseMainWindow sent10:36:31.430591, acceptedTrue; supervisor observed **exit0 at10:36:32.902663**. OS after10:36:42.448530: process0/ports0/new crash directories0. No new XML/minidump, so crash-signature comparison N/A. A first shutdown identity check rejected before sending close due to DateTime re-parsing; read-only process/path/start-time recheck and exact UTC ticks matched, then normal close was sent once. No force termination/restart.

## Interpretation / limitations

Render crash was **not reproduced in one otherwise-matched run with Front RGB sensor absent**. RGB camera/render-capture path becomes a stronger suspect. Exact root cause **NOT_CONFIRMED**. Single short run and timing changes prevent a causal/necessity proof. Do not claim RGB caused prior crashes, root cause resolved, or full RGB Shadow ready/PASS.

Shadow01 FAIL(RenderThread3/null execute), Prepare01 FAIL(structural comparison), Prepare02 FAIL(RenderThread2/null execute), Prepare03 CandidateA PASS, Shadow02 FAIL(output ownership), Shadow03 FAIL(RenderThread2/non-null read) all remain unchanged. Historical58/58 hashes unchanged. RGB acquisition/HSV/RED stop/GREEN restart remain NOT_RUN; M2 COMPLETE and limited first lead integration unchanged.

## Evidence / next action

Run evidence: `results/m3/m3signal-20260928-rgb-isolation-01/` including immutable runner `result.json`, per-tick `runtime.jsonl`, `tick-timings.json`, `follow-view.json`, sensors records, pre/post snapshot, and separate final `assessment.json` (server exit included).
Checks/source/historical manifests: sibling `m3signal-20260928-rgb-isolation-01-checks/`; server logs: sibling `m3signal-20260928-rgb-isolation-01-server/`.

Next action ONE: review/approve a possible **RGB spawn but no listen** single-variable isolation to distinguish camera creation from active capture. It was NOT implemented/executed. Do not rerun Full Shadow automatically.


---
# Previous handoff preserved

# ChatGPT Handoff — Latest Project State

Updated2026-09-28KST after exactly1authorized Shadow03. **FAIL: server RenderThread crash after successful sensor prepare; no RGB received.**

# M3 Traffic-Signal RGB Shadow03 — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** Exactly one actual run, no retry, no repair, no further isolation. Ownership fix works through actual ControlTap/GNSS/IMU/RGB construction, but server RenderThread crash occurred before the first RGB was received. Actual RGB/ROI/HSV calibration/holdout remain NOT_RUN. No RED/GREEN control used.

## Source checkpoint / frozen scope
Actual source checkpoint **ef35b7533a1157d5beb89fada2f5000e8d6258eb**, `Fix signal Shadow output ownership and disable dynamic follow`, pushed main before run; local/remote equal and staged0. Ten selected files/hunks: SignalShadowAdapter,run_m3_signal_shadow,two no-follow/ownership tests,two Shadow02/ownership reports,four status document signal hunks. Raw/handoff/B3B5/autosave/unrelated excluded. Partial patch line endings normalized before applying; working evidence not rewritten. No runtime source modifications after checkpoint; manifest verifies all tracked src/scripts/config hashes unchanged after actual. Prior offline new4/signal42/M3regression727PASS source verified unchanged; no unnecessary test repeat or WSL/fullsuite.

Same WindowsPython3.12.14/CARLA0.9.16,canonical launcher/renderflags,Town02 road5/lane-1,target28,group[28,29,30],same static geometry/startpose/stopboundary,N0seed2042,ClearNoon,sync.05,no-catch-up TickPacer. RGB1280x720/FOV90/mount(1.5,0,2),same calibration/holdout/PhaseB plans. No HSV thresholds/Controller/Behavior/Localization/ROI/schedule changes. Dynamic follow stays disabled throughout signal tick path; initial spectator save and independent observer reads/final restoration remain.

## Actual directory / prepare result
Run **m3signal-20260928-shadow-03-no-follow**. Runroot absent at OSprecheck; runner exclusively created root and selected/. ControlTap/SensorTap exclusively created sensors/ using original exist_ok=False, containing raw-sensors.jsonl,shadow.jsonl,collector.json,sensor-settings.json. raw-sensors contains exactly one GNSS and one IMU record. shadow.jsonl is empty: ControlTap.collect does not call SensorTap.observe writer and main failed before rows append. Empty shadow.jsonl is not successful observation evidence.
Static whole-target comparison passed; setup/group save/freeze returned without exception. Saved group order28/29/30,statesRed/Green/Red,frozenFalse,timingsred2/yellow3/green10each. Setup per-RPC exact timestamps NOT_RECORDED.
Ego135/collision136;GNSS137/IMU138;RGB139 (RGB ownership confirmed from spawn path and cleanup destroy139, not in returned pre-RGB sensor_ids metadata). ControlTap/SensorTap constructors PASS. GNSS/IMU spawn+listen PASS. FrontRGB spawn+listen PASS. Full SignalShadowAdapter.prepare RETURN confirmed by environment assigned and prepare-snapshot.json subsequently written. Actual delivery of RGB is a different condition: no image received.
Base settling20/20:frames12692–12711. Runtime first sensor tick12712 returned. FOLLOW_VIEW_SKIPPED21(total20settling+1runtime);dynamic follow RPC0 by no-opoverride and telemetry. Settling request intervals19:min62/mean62.526316/max63ms,<50ms0. Last settling→runtime request2093ms includes postprepare/newObserver work; no causal blocking-source attribution. No addedticks/retries/sleeps and no general realtime guarantee.

## Failure timeline (KST, separate monotonic clock)
|Time / clock|Evidence|
|---|---|
|10:18:08.291368|OSprecheckprocess0/ports0/newrunrootabsent|
|10:18:13.430472|Fresh dedicated server PID3824 started; same canonical command|
|Before run|FreshTown10HD_Opt→existingexplicitTown02load1회→independentasync/null/rendered/actor0|
|10:19:13.659581|Actual runner entry|
|Monotonic8337703000000ns|20th settlingtick12711 request/return,follow skipped|
|Before10:19:21.216903|Fullsensorprepare returned; independent prepare snapshot written|
|10:19:21.216903|prepare snapshot Town02/sync.05/rendered. IMPORTANT: this observer reports actor lists empty despite spawned IDs and subsequent real GNSS/IMU callbacks; retain as discrepant observation, not proof of absence. It is not post-cleanup evidence. Exact explanation unconfirmed.|
|Monotonic8339796000000ns|First runtime tick12712 returned;follow skipped;GNSS/IMU callbacks delivered frame12712/time25.049542002379894s,collector accepted both|
|10:19:21 (dump header seconds);10:19:21.451936 directorycreation|New Unreal crash artifact created. Cannot order subsecond crash precisely relative to client reads from coarse dump time.|
|First RGB receive boundary|mainline42 adapter.image(frame12712)→rgb.get(timeout up to2s)→_queue.Empty. Exact exception KST NOT_RECORDED. No RGB image/row saved. RED scenario command was issued before runtime tick; evaluator label never reached.|
|10:19:25.514735|Canonical supervisor recorded serverexit3|
|After first failure|cleanup stop/destroy/restore attempts;restoreview/settings2stimeouts;postObserver30stimeout|
|10:20:11.307209|FAIL result saved; native runnerexit1|
|10:20:15.628651|OSprocess0/ports0,newcrashdirectory1. No normal-close request/restart because server already exited.|

Raw collector counts duplicate/outoforder/missing/callbackerror0;callbacks2,unconsumed0,pending0. This only verifies that first GNSS/IMU pair, not camera or overall sensor pipeline. estimate status not persisted on failing first cycle; no inferred READY success. Phase A never acquired a usable frame; Phase B not entered.

## New crash compared only with two authorized historical signatures
New artifact: LocalAppData/CarlaUE4/Saved/Crashes/UE4CC-Windows-605205224A614351A2FCF1B8C8C7EB5F_0000. XML/dump read-only,notcopied/staged. Thread RenderThread2/id20096. Exception0xC0000005, **READ** parameters[0,0x1e30d0168]. Exceptioninstruction/RIP **0x7ff7b5bd3aa9**, executablebase0x7ff7b2d70000 → **CarlaUE4+0x2e63aa9**. RSP0xf25c03c8f0. Do not confuse instructionaddress with accessedaddress0x1e30d0168.
HistoricalA/B: threadRenderThread3/2,exception0xC0000005,EXECUTEparameters[8,0],RIP/address0,firstPCallStackUnknown0,firstnamedCarlaUE4+0x2e63aac.
New PCallStack18 frames vs18old;13common module/offset tuples,8/18same-index matches. Top oldUnknown0vsnewCarla+2e63aa9 differs. Firstnamed offsets differ by3bytes; next2e62c5d,1bcb3a6,1bc1c3a,1bcdc62,1839834 match. Oldmiddle1bde1e1,1bb6b3e,1bc6d16 replaced by new1b97dee,1b980e7,1b43cb8,1b67870. Tail1071cfa,1071f9e,22c58d2,22c6493,120e07b,120bce1,KERNEL32+2cdf7,ntdll+7ee4c matches. ASLRmodulebasesdiffer;relativeoffsetused.
Crashed-threadCallStackold8 vsnew26: first8module/offsetentriesmatch,thennew18framescontinue. These may include exception handling; not independent original-unwind proof. No symbol/functions invented. Fullparsedframe/base/address/offset/context/hashcomparison in -checks/crash-comparison.json.
Classification: **similar render-thread crash, NOT identical recorded signature**. Dynamic spectator-follow was absent and a render-thread crash still occurred. This does not prove the old exact signature recurred, nor identify RGB/freeze/map/observer/renderer/client as cause. Exact source-level trigger remainsNOT_CONFIRMED. No furtherroot-cause investigation performed.
XMLSHA25628ced7ebf2022ed88559fd4ad0c94067529263bbd11eaac275ff8ad85189cd4b;dumpSHA256c45ce875f80b587b2a75c36dbe6e1c650b1fef88ea34fc01d0d24f211f863274.

## Requested collection / calibration fields
PhaseA actualRED/YELLOW/GREEN0/0/0;calibration0/holdout0;ROIvalid/clipped/missing/width/height/area NOT_MEASURED;PhaseB0/stoplinedistancerangeNOT_MEASURED. PNG0/inventory0/rows0 preserved. RGB sensor creation is actual verified here; actual RGB frame acquisition NOT_VERIFIED. No representative frame exists. HSV state/background distributions NOT_RUN;TemporaryColorPolicy INSUFFICIENT_EVIDENCE;holdoutcorrect/UNKNOWN/wrong NOT_RUN,not zero-error success. SignalobservationageNOT_MEASURED;GNSS/IMUsameframe preserved. No online freshness/HSV/temporal changes. No calibration attempted with empty evidence or synthetic substitutes.
GT state only scenario/evaluator by source;gt_decision_input0 but signal observation/control path not exercised. No PhaseB driving,basebrake/finalsafe attempted. Collisionlogempty0,but no completed driving/safestopvalidation.

## Failure lifecycle / final status
Camera finish stop called,drain listempty;activeRGBdelivery/drain success NOT_VERIFIED. destroy139/138/137/136/135 allFalse after server failure. CleanupFAIL;view/settingsrestoretimeout;weather/grouprestore calls lack independent confirmation;signal_restore_errors empty does NOT prove restoration. Post30stimeout,postactor0/restoration NOT_VERIFIED. OSprocess/ports0 after crash cannot substitute for in-session cleanup. Serverexit3,not normalexit0. ResultFAIL retained.
Ownershipbug no longer blocked actual; no historical FAIL regraded. Historical43/43evidencehashesunchanged. Runtime sourcehashesunchanged;no source edits after checkpoint. M2COMPLETE/leadlimitedfirstintegrationunchanged. Staged0/main==origincheckpoint;reports/status/handoffnewworkuncommitted,rawexcluded,Notion0.

Next ONE: user review of this distinct crash at first RGB acquisition and decision on a narrowly scoped next isolation; do not automatically retry, tune, switch renderer/map/client or proceed RED/GREENclosed-loop. TemporaryHSVusableNO;closed-loopreadinessNO.


---
# Historical handoff preserved

# ChatGPT Handoff — Latest Project State

Updated2026-09-28KST after offline-only output ownership fix. Shadow02 historical FAIL unchanged.

# Signal sensor-output ownership fix — 2026-09-28

**SIGNAL SENSOR-OUTPUT OWNERSHIP FIX = OFFLINE VERIFIED.** CARLA/API actual0. No commit/push/Notion/WSL or full suite. Historical Shadow02 remains FAIL; no repair-and-rerun.

## Original failure and minimal change
Runner main creates run root and selected/. SignalShadowAdapter previously passed that root to M2ControlAdapter.__init__, which stores self.folder. After base prepare20ticks, M2ControlAdapter.prepare calls real ControlTap(self.folder,provider); inherited SensorTap.__init__ mkdir(parents=True,exist_ok=False) fails on existing root with WinError183. GNSS/IMU spawn loop and RGB spawn had not been reached.

Only production change this turn: SignalShadowAdapter.__init__ now calls super().__init__(folder/'sensors'). Name follows existing run_m2_closed_loop.py output/'sensors' convention. No shared M1/M2/SensorTap code changed; M2 default folder argument remains exact caller value. Signal prepare-smoke still writes telemetry at runner root using its own folder argument and bypasses sensor preparation. Dynamic follow mitigation, pacer, target/ROI/colors, sensor config, PhaseA/B, Controller/Behavior unchanged.

Ownership:
- run root and selected/: runner owns; existing directories allowed when adapter constructed.
- <run-root>/sensors/: real ControlTap/SensorTap exclusively creates; must not exist.
- sensors/raw-sensors.jsonl, shadow.jsonl, collector.json, sensor-settings.json: inherited writers all use the child.
- root rows/result/inventory/selected images: runner output paths unchanged.

Global mkdir(exist_ok=False) retained. No deletion, overwrite allowance, existing evidence reuse or broad exist_ok=True change.

## Tests (all offline, exit0)
New4/4; signal-related42/42; M3 regression727/727. No initial unexpected test failure. Logs in results/m3/m3signal-20260928-output-ownership-fix/.
1. Existing root passed to unchanged M2 default reproduces FileExistsError; sibling bytes unchanged.
2. Existing root+selected+sibling evidence, missing sensors child: SignalShadowAdapter.prepare → actual M2ControlAdapter.prepare → real georeference/provider → real ControlTap/SensorTap constructors PASS. Only base CARLA prepare/world actors are test doubles; tap/provider/filesystem are NOT mocked. Real GNSS/IMU callback-like data through push/collect produce two raw records; close emits collector callback_count2; sensor-settings.json points to Town02. All4 sensor files under sensors; root sibling bytes unchanged.
3. First full construction then second same child: FileExistsError expected; original sensor evidence bytes preserved and no sensor spawn reached on second call.
4. Preexisting child with raw sentinel: reject and preserve every file byte.
This covers the actual directory constructor chain absent from prior tick-only mock tests. It does not claim actual sensor callbacks/renderer/RGB have succeeded.

## History / readiness
OriginalShadow01FAIL(RenderThread),prepare01FAIL(structure),prepare02FAIL(RenderThread),prepare03CandidateAPASS,Shadow02FAIL(directory) all preserved. Protected evidence43/43 hashes unchanged. Historical reports unmodified. Prior rendered crash exact trigger remains NOT_CONFIRMED; no diagnosis expansion.
Same Full Signal RGB Shadow1회 is ready for separately approved actual revalidation of this correction, subject to the existing fresh process/port/map baseline. It is not an actual PASS guarantee; RGB/HSV/RED-GREEN remain NOT_RUN, and STOP_SIGNAL actual control remains outside scope.
Next ONE: review this fix and authorize one same-scenario Full Signal RGB Shadow if desired. No actual this turn.

## Git / files
HEAD main8f9bad58ea9f0706cdb238027fb26fc30fcba056 unchanged, staged0. This turn changed production adapter one constructor argument+comment, added tests/test_m3_signal_output_ownership.py, this report and current-state/log/handoff updates. Previous uncommitted FullShadow mitigation/runner/timing changes retained; not newly attributed to ownership fix. Raw/handoff/unrelated preserved; no commit/push.


---
# Historical handoff — preserved

# ChatGPT Handoff — Latest Project State

Updated 2026-09-28 KST after authorized Full Signal Shadow actual1회. **FAIL: harness directory ownership; server normal. No actual retry.**

# M3 Traffic-Signal RGB Shadow 02 — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL.** Actual attempt exactly 1; no automatic retry, repair-and-rerun, or further isolation. Failure layer: signal harness output-directory ownership. Direct cause: FileExistsError / WinError183 in SensorTap construction. Server crash = NO. Actual RGB / Phase A/B / HSV / holdout = NOT_RUN. This is not a signal color/perception failure.

## Checkpoint and preserved scope
Checkpoint **8f9bad58ea9f0706cdb238027fb26fc30fcba056**, `Preserve signal Shadow failures and prepare isolation evidence`, committed/pushed 16 selected files/hunks before any Full Shadow changes. Included two signal runners, two adapters, signal geometry/schedule module, two tests, five historical signal/prepare reports and signal-only hunks in STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG. Excluded CHATGPT_HANDOFF, raw results/crash artifacts, B3B5 code/docs/hunks, autosave/DAILY_PROGRESS, models and unrelated files. Initial partial patch rejected due CRLF; normalized patch line endings and applied the same hunks. Working files were not rewritten for staging. Main and remote main equal checkpoint; staged0. Subsequent Full Shadow changes/results are uncommitted.

Historical state preserved: original Shadow RenderThread3 FAIL; prepare01 container comparison FAIL; structural fix offline PASS; prepare02 RenderThread2 FAIL; CandidateA prepare03 PASS. Old crash PCallStack18/18 and crashed-thread8/8 identical remains recorded, trigger NOT_CONFIRMED; spectator caused crash NOT_PROVEN. User-approved operational mitigation: no dynamic spectator-follow for signal experiments. No further prepare/server root-cause investigation this turn.

## Implemented mitigation and offline verification
SignalShadowAdapter overrides follow_view as an in-memory FOLLOW_VIEW_SKIPPED record only. Inherited base tick calls that override during base settling and sensor advances (Phase A/B/stop). No spectator-only ego pose/local forward/get/set RPC, replacement RPC, extra tick or sleep. Base initial spectator save and close restoration unchanged. TickPacer timing is recorded without modifying pacing. Runner adds exact frozen target/container comparison using the existing helper, measurement/assembly/evaluator timing fields and final follow/tick/group records; target, ROI projection, Localization, Controller, Behavior and scenario remain unchanged.
Three new no-follow tests cover 20+180+80 ticks, sensor advance frame/time, and delegation to original cleanup. Signal tests38/38 and M3 regression723/723 PASS (exit0), no full Windows/WSL suite. These mock tests did NOT exercise actual ControlTap construction with an already-created runner output root; this coverage gap allowed the folder ownership defect to remain. The offline PASS is not an actual sensor prepare PASS.

## Frozen scenario and actual timeline
Run **m3signal-20260928-shadow-02-no-follow**. Same WindowsPython3.12.14/CARLA0.9.16, canonical launcher/unchanged render flags, no client/DX/map/target change. Precheck01:24:43.143693KST: process0/listener0. Dedicated server PID17384 start01:24:53.998686KST. Port2000/2001/2002 owned by17384. Fresh map Town10HD_Opt then existing explicit Town02 load once; independent Town02 baseline01:25:37.250782 async/null/rendered/actor0. No settings repair.
Town02 road5/lane-1 actor28, group order[28,29,30]. Whole target exact normalized equality passed before setup. Start world(92.082756,191.594452,0), spawnz+.5, yaw.026263deg; static stop(114.082748,191.604538,0), start22m beforestop/endpoint14m beforestop. Planned N0/seed2042,ClearNoon,sync20Hz,RGB1280x720/FOV90/mount(1.5,0,2),PhaseA60ticks each RED/YELLOW/GREEN,exclusion5/calibration27/holdout28perstate,PhaseB80ticks/4s/2m/s,existingendpointlimiter. These are planned conditions, not completed observations.

|Time / order|Observed evidence|
|---|---|
|01:25:50.276535 KST|Runner started, preflight normal, exact static target gate passed|
|Before settling|Group state/timing/frozen queried and saved; all three freeze calls returned without exception. Saved labels28Red/29Green/30Red, frozenFalse each, red2/yellow3/green10s. No per-RPC KST setup telemetry in this Full adapter.|
|Settling|20/20 ticks14573–14592, FOLLOW_VIEW_SKIPPED20, runtime dynamic spectator RPC0. First request/return12604468000000ns; last12605656000000ns. Do not convert monotonic values into invented KST times.|
|After base prepare returned|MapGeoReference and SensorEgoProvider construction passed, then ControlTap(self.folder,self.provider) failed before sensor actor loops. Exact failure KST NOT_RECORDED.|
|01:25:57.871334 KST|Independent post snapshot Town02/async/null/rendered/vehicle0/walker0/sensor0|
|01:25:57.874356 KST|Result written FAIL; nativeexit1 receipt01:25:57.902145|
|01:26:40.922803 KST|Server normal exit0 observed by canonical launcher|
|01:27:16.625620 KST|OS check process0,ports0,newcrashdirectories0|

Tick intervals19: min62/mean62.526316/max63ms,below50ms0. Pacer unchanged; no general real-time claim. Ego135/collision136 are confirmed by cleanup destroy IDs. No GNSS/IMU/RGB actors created. Base settling prepare completed; full M2/Signal prepare did not return, so environment assignment and prepare-snapshot.json were not reached.

## Exact failure path / first cause
1. scripts/run_m3_signal_shadow.py: main creates `out` and `out/selected` with exist_ok=False.
2. It constructs `SignalShadowAdapter(out)`; SignalShadowAdapter passes the same root to M2ControlAdapter.
3. SignalShadowAdapter.prepare line51 calls M2ControlAdapter.prepare.
4. Base CarlaAdapter.prepare completes ego/collision spawn and20settling ticks.
5. M2ControlAdapter.prepare line66 calls ControlTap(self.folder,self.provider).
6. ControlTap inherits SensorTap.__init__; m2_shadow_adapter.py line23 calls folder.mkdir(parents=True,exist_ok=False).
7. The same runner root already exists -> FileExistsError WinError183.
8. Exception reaches runner -> statusFAIL -> camera finish(no camera),actor cleanup,restoration,independent post,normal server close.

This folder ownership mismatch already existed in original Full Shadow harness. Earlier crashes occurred before this boundary; CandidateA prepare-only calls CarlaAdapter.prepare directly and never constructs ControlTap. Therefore prepare-only PASS did not cover the failed integration. It is neither a RenderThread recurrence nor HSV/ROI failure. No directory correction was applied after actual; no reattempt.
Suggested next ONE: separate the sensor tap output into a new child directory while retaining exclusive creation/no overwrite, and add a regression using a real temporary runner root and ControlTap construction. Do not broadly replace exist_ok=False withTrue, delete/reuse old evidence, or restart CARLA automatically. This is a proposed offline harness fix, not implemented here.

## Required measurements / limitations
PhaseA acquired RED/YELLOW/GREEN0/0/0; calibration0/holdout0; PhaseB0;rows0;PNG0/inventory0. ROI valid/clipped/missing ratios,area,stop-distance range NOT_MEASURED. Empty counts are not successful validation. Actual HSV distributions NOT_RUN,temporary ColorPolicy INSUFFICIENT_EVIDENCE (not calibrated),per-state holdout correct/UNKNOWN/wrong NOT_RUN. No representative image exists. No signal observation timing/age distribution exists; only prepare tick timings are available. No online freshness policy added. No RF-DETR/Radar/neural model/temporal filtering/signal-controlled motion.
GT state remains evaluator/scenario-only by source design. Actual signal/ROI/motion path was not reached, so GT decision input0 is not proof of actual perception success. PhaseA color commands themselves NOT_RUN; group save/freeze/restore were executed.

## Safety / lifecycle
Safe brake used for base settling and finalization. No PhaseB driving. Collision0. Camera drain empty because camera never created; active RGB stream drain NOT_EXERCISED. destroy136/135True;ownedactorabsenceTrue;cleanupPASS. Settings/weather/view/map restorationPASS,viewposition/angleerrors0. Signal restoration noerrors; post independent read confirmed group statesRed/Green/Red,frozenFalse,timings2/3/10 each (state may subsequently advance naturally). Post actor0. NormalcloseMainWindowTrue,serverexit0,portsreleased. No new Unreal artifact,so no new signature comparison needed. Original31protected evidence hashes unchanged.

## Final / next boundary
**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL — harness directory ownership defect after successful base prepare.**
Temporary HSV policy usable? NO,actualimage0. RED stop/GREEN restart ready? NO. No change to existing M2COMPLETE/leadlimitedfirstintegration status. Next action only: minimal sensor-output directory separation + offline construction regression for this harness. Another actual requires user review/approval.
Evidence: results/m3/m3signal-20260928-shadow-02-no-follow (originalresult,rows,inventory,follow-view,tick-timings,post,signal-post,assessment); sibling -checks (tests/nativeexit/process/baseline/hashrecords), -server (start/exit receipts). Raw and handoff not staged. Commit/push only pre-run checkpoint,subsequent work uncommitted.


---
# Historical handoff (preserved, superseded current-next-action statements)

# ChatGPT Handoff — Latest Project State

Updated2026-09-28KST. Candidate A actual exactly1 completed; final PASS. No additional run authorized/executed.

# M3 Signal Prepare Isolation A — 2026-09-28

**M3 SIGNAL PREPARE ISOLATION A PASS.** Actual prepare attempt exactly1; no retry, no Full RGB Shadow continuation. Perception actual/HSV/RED stop/GREEN restart remain NOT_RUN.

## Single changed variable and offline verification
Only PrepareSmokeAdapter.tick in src/autonomy/adapters/m3_signal_prepare_smoke.py replaces the settling self.follow_view() call with FOLLOW_VIEW_SKIPPED telemetry. The spectator-only ego pose/local forward/get_spectator/set_transform block is not entered. Baseline spectator save and close restoration remain inherited and unchanged. No added runtime RPC/tick/sleep; no target/number tolerance/config/controller change. Existing runner unchanged. New test simulates20iterations: follow0,skip20,worldtick20,snapshot20,only40worldcalls,no extra sleep; production TickPacer unchanged. Signal tests35/35 and pacing8/8 PASS,exit0. Prepare subset9 tests included. Full Windows/WSL suites not run,not needed for this isolated override.

## Actual environment and timeline (KST)
Run m3signal-20260928-prepare-03-no-follow. Python3.12.14 AMD64 / CARLA client-server0.9.16. Precheck01:14:17.967368:CARLA/client/related process0,listeners2000-2002zero. Canonical start_m1_town02.ps1 once;dedicatedPID2772 start01:14:45.292052. Same executable, Town02 launcher argument,windowed1280x720,qualityLow,nosound,RPC2000,NoSplash. No renderer/DX option changed; D3D12 is inherited existing default, this run's renderer initialization log was not independently located/verified. All three ports owned by2772 before actual.
Fresh01:15:25.359940 observedTown10HD_Opt/async/null/rendered/actor0. Existing explicitTown02 preparation once. IndependentTown02baseline01:15:31.995477 async/null/rendered/actor0. No settings repair.
Static preflight01:15:34.156451 PASS:exactly1candidate,actor28/road5/lane-1,stop_s61.383682250976584,8lampvertices,whole target container-normalized match, numeric tolerance0.
Groupquery01:15:34.159488 returned ordered[28,29,30]. StatesGreen/Red/Red,each frozenFalse,red2/yellow3/green10seconds. All queries and3freeze(True) calls SUCCESS; raw BEGIN/SUCCESS/monotonic records inrpc.jsonl. SameClearNoon,sync.05,substeps,10s timeout,TickPacer/basebrake. Spawn ego135/collision136. No GNSS/IMU/RGB/Radar created. Startpose x92.082756,y191.594452,z.5,yaw.026263deg.

## Settling results
20/20ticks and iterations complete,frames8670–8689 inclusive;every snapshot matches frame,dt0.05000000074505806. FOLLOW_VIEW_SKIPPED20,settling spectatorget/set0,ego pose for follow0. BaseprepareSUCCESS01:15:35.365330. Tick intervals19 samples:min62ms/mean62.473684ms/max63ms;below50ms0. Rawrequest/return/pacerwait retained. Timerresolution means zero recorded call elapsed is not proof of zero work; no general realtime guarantee.

## Lifecycle
Native runner exit0. Ego135/collision136 destroyTrue,exactownedabsenceTrue,collision0,cleanupPASS. Settings/weather/spectator/map restorationPASS;viewposition/angleerrors0. Signal restore noerrors. Additional independent read-only signal postcheck confirmed[28,29,30] statesGreen/Red/Red,frozenFalse,timing2/3/10each. No additionaltick/mutation in postcheck; this observation cannot guarantee an unfrozen dynamic state remains fixed afterward.
IndependentSessionObserverpost01:15:37.467474 Town02/async/null/rendered/vehicle0/walker0/sensor0. Snapshot identifier/frame/timestamps preserved infresh/baseline/postJSON.
NormalcloseMainWindowTrue. ServerlauncherEXIT_OBSERVED/exit0at01:16:37.220218. OSpost01:17:15.228518 CARLA/clientprocess0,portsreleased,newcrashdirectories0. No timeout/crash/exception inactual;no new signature to compare.
First OSclose wrapper guard rejected comparison before issuing any close request because PowerShell JSON auto-converted the timestamp; comparing UTCticks+executable resolved wrapper identity check. One actual run/one actual close request,no serverrestart. This bookkeeping issue did not affect settling or simulate another trial.

## Interpretation and preserved history
Identical crash was not reproduced in one otherwise-matched prepare isolation with settling spectator-follow removed. Spectator/view-follow path becomes a stronger suspect; timing change remains a confound; exact root cause NOT_CONFIRMED. PASS does not prove spectator-follow necessary or sufficient for crash, nor does it prove spectator RPC caused the prior crash.
OriginalShadowFAIL(RenderThread3/0xC0000005@0),prepare01FAIL(containerstructuraldefect;prepareNOT_EXERCISED),prepare02FAIL(RenderThread2/sameexception) remain unchanged. Priorrecordedsignature PCallStack18/18,crashedthread8/8match remains. Historicalfiles22/22SHA256unchanged. Originalsmoke/offlinefixnotregraded.
Next ONE: user review of this isolation result and decision on a separately authorized Full Signal RGB Shadow with settling-follow omission retained. Do not automatically run it or CandidateB/C. Additional sensors/calibration require the next explicit scope; this prepare-only result is not perception readiness validation by itself.

## Evidence/Git
results/m3/m3signal-20260928-prepare-03-no-follow:rpc.jsonl,result.json,assessment.json,fresh.json,baseline.json,post.json,signal-post.json,frozen-config.json.
Sibling -server/server-started.json/server-observation.json; -checks/signal-tests.log,pacing-tests.log,os-before.json,os-after.json,server-identity.json,native-exit.json,server-close.json,protected-before.json.
HEAD78dc12d838ac53719c04a2b4812f6ce91f11b2c5 unchanged;staged0,commitNO,pushNO,NotionNO. Rawandhandoffuncommitted,unrelatedpreserved. M2COMPLETE/leadlimitedfirstintegrationunchanged.


---
# Historical handoff — preserved

# ChatGPT Handoff — Latest Project State

Updated2026-09-28KST after read-only crash diagnosis. Current turn actual0/code0/test0; prior Shadow FAIL preserved. Only this handoff changed.

## 1. 현재 단계

Original Shadow andprepare02FAIL preserved; identical recorded stack/exception signature confirmed,source-level triggerunknown. Next isolation selected CandidateA spectatorfollowOFF,notimplemented/executed. Signalperceptionunverified.

## 2. 이번 요청

Read-only two crash stack/exception comparison and ONE nextvariable design. No actual/code/test/Git/Notion;onlyhandoffupdate.

## 3. 실제로 수행한 일

## Latest read-only stack comparison — 2026-09-28

User authorized only read-only two-crash stack/context/RPC comparison and selection of ONE next isolation variable. No CARLA/API/code/config/test/commit/push/Notion operations. Only CHATGPT_HANDOFF.md updated. Both historical actual FAILs and prepare01 serialization FAIL preserved. Signal RGB/HSV/RED-GREEN NOT_RUN.

**Classification: identical recorded crash signature / exact triggering cause NOT_CONFIRMED.** This does not assert proven identical source-level cause. XML PCallStack18/18 and IsCrashed thread CallStack8/8 tuples(module,base,relative offset) identical. First divergence NONE in all recorded entries. Top PCallStack Unknown+0; first named frameCarlaUE4+0x2e63aac identical. Thread snapshot topntdll+0x161c44 identical. PCallStack contains15consecutive CarlaUE4 frames,thenKERNEL32/ntdll; thread listcontains2CarlaUE4 frames plusWindows/C runtime modules. No named Renderer DLL/frame or freeze/spectator symbol present; renderer functionality may be linked into executable, but no function inferred. The two XML stack representations are kept separate: thread snapshot may reflect exception handling; it is not independently proven to be the original exception unwind. No debugger/symbol install or custom reliable unwind claim.

### Full PCallStack frames (both crashes)
|#|Module (A=B)|Base (A=B)|Reported address = base+offset (A=B)|Relative offset (A=B)|Symbol|
|---|---|---|---|---|---|
|0|Unknown|0x0000000000000000|0x0000000000000000|0x0|NOT_PRESENT|
|1|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64f863aac|0x2e63aac|NOT_PRESENT|
|2|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64f862c5d|0x2e62c5d|NOT_PRESENT|
|3|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64e5cb3a6|0x1bcb3a6|NOT_PRESENT|
|4|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64e5c1c3a|0x1bc1c3a|NOT_PRESENT|
|5|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64e5cdc62|0x1bcdc62|NOT_PRESENT|
|6|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64e239834|0x1839834|NOT_PRESENT|
|7|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64e5de1e1|0x1bde1e1|NOT_PRESENT|
|8|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64e5b6b3e|0x1bb6b3e|NOT_PRESENT|
|9|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64e5c6d16|0x1bc6d16|NOT_PRESENT|
|10|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64da71cfa|0x1071cfa|NOT_PRESENT|
|11|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64da71f9e|0x1071f9e|NOT_PRESENT|
|12|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64ecc58d2|0x22c58d2|NOT_PRESENT|
|13|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64ecc6493|0x22c6493|NOT_PRESENT|
|14|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64dc0e07b|0x120e07b|NOT_PRESENT|
|15|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64dc0bce1|0x120bce1|NOT_PRESENT|
|16|KERNEL32|0x00007ffa54ea0000|0x00007ffa54eccdf7|0x2cdf7|NOT_PRESENT|
|17|ntdll|0x00007ffa55bc0000|0x00007ffa55c3ee4c|0x7ee4c|NOT_PRESENT|

### Full crashed-thread CallStack frames (both crashes)
|#|Module (A=B)|Base (A=B)|Reported address = base+offset (A=B)|Relative offset (A=B)|Symbol|
|---|---|---|---|---|---|
|0|ntdll|0x00007ffa55bc0000|0x00007ffa55d21c44|0x161c44|NOT_PRESENT|
|1|KERNELBASE|0x00007ffa53250000|0x00007ffa5326be9f|0x1be9f|NOT_PRESENT|
|2|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff64dc053a0|0x12053a0|NOT_PRESENT|
|3|CarlaUE4-Win64-Shipping|0x00007ff64ca00000|0x00007ff6503a4ee2|0x39a4ee2|NOT_PRESENT|
|4|VCRUNTIME140|0x00007ffa3b270000|0x00007ffa3b28a9c0|0x1a9c0|NOT_PRESENT|
|5|ntdll|0x00007ffa55bc0000|0x00007ffa55d2631f|0x16631f|NOT_PRESENT|
|6|ntdll|0x00007ffa55bc0000|0x00007ffa55c84035|0xc4035|NOT_PRESENT|
|7|ntdll|0x00007ffa55bc0000|0x00007ffa55d25c5e|0x165c5e|NOT_PRESENT|

These addresses are arithmetic reconstructions from XML-reported module bases/offsets; absent symbols remain NOT_PRESENT. They are not disassembly or independently unwound return addresses.

### Exception stream / AMD64 context

|Field|Original PID14900|Prepare02 PID24496|
|---|---|---|
|Crashed thread|RenderThread3 /11196|RenderThread2 /5880|
|Exception code|0xC0000005|0xC0000005|
|Exception address|0x0|0x0|
|NumberParameters/parameters|2 / (8,0)|2 / (8,0)|
|Context RIP|0x0|0x0|
|Context RSP|0x7c0a17cba8|0xf39513ce18|
|Context size/flags|1232 /0x10005f|1232 /0x10005f|
|SystemInfo architecture|9 (AMD64)|9 (AMD64)|
|Module containing RIP|NONE in module list|NONE in module list|

Exception parameters indicate execute access at address0, rather than identifying a valid module instruction atRIP. Stack pointer differs per process/thread, as expected; no causal deduction from it. Server module base0x7ff64ca00000,size0x59bc000,PE timestamp1757964013 same in both dump module lists. No source function/symbol available.

### RPC/time boundary

Original: latest persisted baseline00:21:50.521766 frame114063 before prepare. Control-flow proves tick/snapshot/ego pose completed before get_spectator timeout, but exactiteration/frame/RPC timestamps NOT_RECORDED. XML mtime00:21:52.9810232;dump embeddedtimestamp00:21:53;exit3 observation00:22:15.1899289. No exact first exception time.
Prepare02: tick5432/spectatorgetsetSUCCESS01:01:06.735918;5433/getsetSUCCESS01:01:06.789107;5434/tickreturn+snapshot+ego pose/forward completion01:01:06.851279;get_spectatorBEGIN01:01:06.851279;dumpembeddedtimestamp01:01:07 (1-second precision);serverexit3 observed01:01:09.539103;get_spectatortimeout01:01:16.852458. Two fulliterations plus thirdtickreturned;freeze28/29/30callsreturnedbeforeprepare. Crash occurred around/after recorded spectator boundary; ordering alone does not show spectator CAUSED crash. Set_transform in iteration3 NOT_RUN;prior2setcalls had returned.

### Candidate comparison and choice

A — remove prepare settling spectator follow get/set as ONE named path: highest immediate relevance to repeated boundary/renderthread crash. Same Windows client/map/target/freeze/actors/20ticks/pacer. Can test whether wholefollowpath is necessary, cannot distinguishget vsset. Removing code also changes work timing, a potential confound; keep pacer and add no compensating sleeps.
B — omit freeze(True): setup differs from known-goodD2 but no freeze symbol/path in stacks. Successful freeze calls do not prove harmlessness, but evidence linkage currently weaker. Notselected.
C — keep get_spectator,skip repeatedset_transform: morefine-grained query-vs-view-change split; usefullaterifAimplicatespath. Notselectednow; do not combine withA. The variant 'setonce' would require decidingwhichview/when; avoid introducing it concurrently.

**Selected: Candidate A — spectator follow OFF during only the20settlingiterations.** Selection reflects strongest observedboundary and userpreferredscope; not a root-cause conclusion. No implementation performed.

### Proposed next actual (NOT_EXECUTED / approval required)

Unchanged: sameWindowsPython3.12.14/CARLA0.9.16,canonicalfreshserver/renderflags/DX,explicitTown02ifneeded,road5/lane-1/target28/startpose/staticmetadata,no numeric tolerance,group28/29/30query/save/freeze(True),ClearNoon,sync.05,sameego+collision,20ticks/no-catchup,10sRPCtimeout,normalcleanup/signal+worldsettings/weather/viewrestore/independentpost/serverexit. NoGNSS/IMU/RGB/Radar/noHSV/noFullShadow.
Exactlyone changedvariable: skip the settling follow_view block each iteration (ego.get_transform/localforward/get_spectator/set_transform that exist only to follow spectator), record FOLLOW_VIEW_SKIPPED without replacementRPC. Baseline spectator save and final restoration remain; do not globally disable spectator APIs. If retaining ego pose diagnostic instead is desired, decide before implementation, notmidrun; defaultskipwholefollow_viewisminimalno-op override.
Requiredtelemetry: preflightsemanticmatch,exactgroupIDs/order/state/timing/freezeBEGIN/SUCCESS/EXCEPTION,spawnIDs,iteration1..20,tickBEGIN/RETURN/frame/pacerrequestreturnintervalwait,snapshotframe/dt,FOLLOW_VIEW_SKIPPED count20,baseprepare return,cleanup/restoration/postactor0,serverPID/exit/ports/crashartifacts. Never extra tick/retry/sleep to improve result. Definition ofPASS includeswhole20iterationandlifecycle,not just no crash.
PASS interpretation: previouscrashnotreproducedinoneprepareisolationwithspectatorfollowremoved;view/followpathstrongersuspect,timingconfoundingpossible,notresolved. FAIL same signature: spectatorfollow notnecessaryforthisreproduction;freeze/location/renderpathsremain. FAILdifferentsignature:separateincident. Exactly1actualwithnewrunID,noautoretry/fullshadowevenifPASS.
Implementation/targetedofflinechecknotyetdone, so execution design selected but runnable changedcode NOT_READY. NextONE: user review/approval of CandidateA minimal no-op instrumentation change + oneprepare-only isolation. No further stack discovery claimed.

Crash files remained read-only in LocalAppData/CarlaUE4/Saved/Crashes:
A UE4CC-Windows-86DD379D41014EF0AE0DFBAB59866008_0000: XMLsha256af69fbe459564bac17cf57fe7994c8f89e9b9e4c57d527574bccf452eeb443ed;dumpsha256e8b452af71c76dc7afb9a4e40e387f97c4171a2a393538147dd2551314f8e13b.
B UE4CC-Windows-7BE6608D460C245534CFF5B85BA748A2_0000: XMLsha2562ac1ecd5f76f36070788f82034fd24ac298260ac3cdb73bf7202fd4244229e72;dumpsha2561d0c2726996892935d8841fa4330b29558dbaa814184f61cc210ee04c074ef33. No raw copies/Gitstage.

### All material below describes earlier work

# M3 signal prepare-only retry02 — 2026-09-28

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL.** One actual attempt, no retry. Static normalization succeeded; same-class Unreal render-thread access violation reproduced during base prepare without GNSS/IMU/RGB/Radar. Exact trigger NOT_CONFIRMED; not a signal perception failure.

Run m3signal-20260928-prepare-02. WindowsPython3.12.14 AMD64/CARLA0.9.16 existing client-check, same canonical launcher/window1280x720/Low rendering flags. DedicatedPID24496 start01:00:35.392644KST. Fresh map observed and explicitTown02 preparation via existing observer,async/null/rendered/actor0 preflight. No client/DX/view/spawn/freeze configuration change. Existing normalized comparator unchanged; only preflight result logging added. Prior16 core testsPASS; no new fullsuite.

## Static target and signal setup
Candidate count1,semantic whole-target comparisonPASS,actor28/road5/lane-1/stop_s61.383682250976584/lamp vertices8. Numeric tolerance0,container-only normalization.
01:01:06.701682 preflightPASS. targetget01:01:06.703228, group query return01:01:06.706321, ordered **[28,29,30]**. Member28 stateGreen,29Red,30Red; all queried frozenFalse; each red2s/yellow3s/green10s. All individual queries and freeze(True) calls returnedSUCCESS, logged BEGIN/SUCCESS with monotonic/KST. Client return is not independent proof of each asynchronous server-side mutation. No phase color setter reached.

Ego135 and collision136 spawned, as identified from cleanup IDs and base order. No extra sensor created. SameClearNoon/sync.05/substeps/pacer/basebrake/20tick intent. No extra tick/retry/sleep in telemetry; regular cleanup still uses inherited lifecycle ticks.

## Iteration/RPC results
|Iteration|tick frame|snapshot dt|spectator get/set|
|---|---|---|---|
|1|5432|0.05000000074505806|bothSUCCESS,01:01:06.735918|
|2|5433|0.05000000074505806|bothSUCCESS,01:01:06.789107|
|3|5434|0.05000000074505806|getBEGIN01:01:06.851279→EXCEPTION01:01:16.852458;setNOT_RUN|
|4–20|NOT_RUN|NOT_RUN|NOT_RUN|

Thus tick returns3, fully finished settling iterations2/20 (not20/20). Base prepare did not return. Last completed tick frame5434; ego.get_transform and local forward-vector completion recorded before failed get_spectator. Last complete spectator cycle frame5433. Snapshot/actor transform may be cached, not all API completions imply new server RPC acknowledgements.

Pacer request interval two samples62/63ms: min62/mean62.5/max63ms; <50ms0. Only two intervals, not general realtime verification. Request/return/wait/raw clocks all in rpc.jsonl. Windows monotonic measurements have finite observed resolution; zero elapsed values are not proof zero work.

## Crash comparison
PreviousPID14900: RenderThread3/thread11196,0xC0000005,address0x0;dump00:21:53,exit3 observed00:22:15.189929.
NewPID24496: **RenderThread2/thread5880**,0xC0000005,address0x0;dump header01:01:07;exit3 observed01:01:09.539103. New crash directory UE4CC-Windows-7BE6608D460C245534CFF5B85BA748A2_0000 under LocalAppData/CarlaUE4/Saved/Crashes. XML/minidump read only, hash/size in assessment.json; not copied/staged. Different thread index but same rendering-thread exception class/address. Causality spectator/freeze/Windows/GPU remainsNOT_CONFIRMED. Cannot resolve whether spectator query initiated crash or encountered already-failing server solely from this timeline.

## Lifecycle / interpretation
Native runner exit1 at01:01:58.950183. Cleanup destroy136/135 false,cleanup/view/settings RPC timeouts,cleanupokFalse. Signal restore calls reported no error but no independent confirmation. Post snapshot30s timeout; settings/weather/view/group restoration and postactor0 NOT_VERIFIED. No active CARLA/Python or2000–2002listener in subsequent OS read; that does not turn cleanup intoPASS. Server normalexit0 FAILED(actualexit3). No forced termination/restart.

Original ShadowFAIL,prepare01 structuralFAIL and offlinefixPASS remain unchanged/hashesverified. This run actually entered the original prepare boundary, so same-class crash recurrence is supported, not merely speculation. Perception sensors/inference/HSV are excluded from the trigger path. Full RGB Shadow readinessNO.

Next ONE: read-only compare the two crash stacks with this RPC boundary to define a single-variable prepare isolation proposal; do not automatically disable spectator/freeze or change renderer/client. Further actual requires user approval.

GitHEAD78dc12d838ac53719c04a2b4812f6ce91f11b2c5,staged0,commit/pushNO,raw/handoffuncommitted,unrelatedpreserved. M2/leadlimitedintegration unchanged. Evidence: results/m3/m3signal-20260928-prepare-02/{rpc.jsonl,result.json,assessment.json,native-exit.json}; sibling-server/server-observation.json.

### Older work below is historical

# Prepare-smoke static target structure fix — 2026-09-28

**PREPARE-SMOKE HARNESS FIX = OFFLINE VERIFIED.** CARLA/API actual0; no commit/push/Notion.

Only the whole-dict comparison in scripts/run_m3_signal_prepare_smoke.py now normalizes both operands through normalize_json_structure in adapters/m3_signal_prepare_smoke.py. Tuple/list recursively become lists; dict keys and all values retained; scalars unchanged. No numeric tolerance, rounding, field removal, target/map/road/lane/ROI changes. Existing candidate count==1 requirement remains. Python scalar equality semantics otherwise unchanged.

New6 regression cases + existing2 prepare tests =8PASS. JSON dumps/loads test first proves old native equality FAIL then normalized equality PASS without input mutation. Nested containers PASS;1.001 and1.0000000000000002 vs1.0, stop coordinate difference, actor/road/lane/transform difference, missing/extra key, sequence order changes all rejected. Scalar values retained. Signal-related total34/34PASS exit0; M3 regression719/719PASS exit0. No full Windows/WSL suite, no actual. Test outputs in results/m3/m3-signal-structure-fix-20260928/.

m3signal-20260928-prepare-01 remains FAIL: setup/freeze/spawn NOT_RUN,settling0/20,previous RenderThread path NOT_EXERCISED. m3signal-20260928-shadow-01 remains FAIL with confirmed RenderThread3 access violation0x0, trigger NOT_CONFIRMED. Original evidence and unrelated file hashes unchanged. Offline fix does not retrospectively pass either run or establish crash non-reproduction.

Same-condition prepare-only1회 can be considered for separately approved revalidation; server/client/target baseline still must pass and no success guarantee. Full Signal RGB Shadow not yet ready. Next one action: approve/review one unchanged-condition prepare-only actual retry. No retry executed in this task.

### Earlier work below is historical, not this turn

# M3 signal prepare-only smoke — 2026-09-28

**M3 SIGNAL PREPARE-ONLY SMOKE FAIL — harness static-target preflight error.** This is a different incident from the previous RenderThread crash. One dedicated server and one runner invocation; actual prepare attempts0, settling0, no automatic retry. Original Shadow FAIL/hash unchanged.

Run: m3signal-20260928-prepare-01. Server PID8900 started00:49:12.932032KST, canonical Town02 launcher/window1280x720/Low/no-sound/RPC2000, same rendering flags. Existing Windows D:/CARLA/client-check Python3.12.14 AMD64/CARLA0.9.16. Fresh Town10HD_Opt async baseline; explicit Town02 load once, baseline async/null/rendered/actor0. No client/render/map/target/spawn/pacer configuration tuning.

New telemetry-only adapter calls CarlaAdapter.prepare directly (bypasses M2 GNSS/IMU and signal RGB prepare), same pacer and tick/view logic. Logs BEGIN/SUCCESS/EXCEPTION monotonic/KST/seq/iteration, group queries, pacer timing, snapshot/frame, vehicle pose and spectator get/set. Tests10/10 with pacer; relatedM3 regression713/713PASS. Those tests missed the runner's JSON-vs-native static metadata comparison. No subsequent code fix/test/rerun after actual failure.

First failure scripts/run_m3_signal_prepare_smoke.py:20, `match[0] != target`. inspect_target emits lamp_world_points as list of tuples; json.loads historical target is list of lists. Even numerically identical coordinates compare unequal. This is a concrete harness comparison defect introduced in this task. Runtime does not persist fresh candidate list, so other numeric differences cannot be excluded; it is not evidence that CARLA changed the physical target. Never change map/target to bypass it.

Signal setup NOT_RUN; exact group IDs/order/state/timing/freeze NOT_RECORDED. Intended target28/road5/lane-1 only. No ego/collision/GNSS/IMU/RGB/Radar created. No sync change,20 settling iterations0/20, last successful settling tick/frame NOT_RECORDED, spectator settling get/set NOT_RUN, base prepare return false. rpc.jsonl empty because stop occurred before instrumented path. Native runner exit1 recorded. No HSV/ROI/PhaseA/B.

Independent post00:49:47.515220KST Town02/async/null/rendered/actor0; settings/weather/view identical to baseline. Cleanup is no-owned-actors success, not a validation of spawned-actor destruction. No signal freeze to restore. CloseMainWindow requested solely PID8900; supervisor observed normal exit0 at00:50:16.763279KST and RPC ports released. No new crash directory; latest remains old PID14900 RenderThread artifact. Old crash non-reproduction is NOT_ESTABLISHED because target prepare boundary was never exercised.

Existing Signal offline foundation PASS; original Shadow FAIL preserved; actual RGB/HSV/RED-GREEN NOT_RUN. M2 and lead approved statuses unchanged. New3code/test files + this report/status/handoff uncommitted; HEAD remains78dc12d838ac53719c04a2b4812f6ce91f11b2c5, staged0, no commit/push/Notion.

Next ONE: review minimal structural normalization of static-target geometry comparison plus a JSON/native round-trip regression test, then separately approve prepare-only1회. No Full RGB Shadow readiness yet. Do not silently relabel this run PASS or retry it.


### Earlier diagnosis and Shadow attempt (historical)

### 2026-09-28 read-only prepare/server diagnosis — current authoritative update

Request: preserve original signal Shadow FAIL, distinguish first RPC failure from cause, compare D2 run04 and inspect server crash artifacts; no CARLA/API/rerun/test/code/config/Notion/Git mutation. Only this handoff updated. Original run hash manifest verified unchanged. Main=78dc12d838ac53719c04a2b4812f6ce91f11b2c5; no lock seen; existing modified5/untracked61 preserved.

**Case B: server-side Unreal RenderThread crash evidence FOUND. Exact initiating cause remains unresolved; concrete harness bug NOT_CONFIRMED.** This supersedes the previous report's limited search/no-artifact statement, without rewriting its historical result. No HSV/ROI conclusion: GNSS/IMU/RGB creation not reached.

Crash artifact directory: `C:/Users/thk0631/AppData/Local/CarlaUE4/Saved/Crashes/UE4CC-Windows-86DD379D41014EF0AE0DFBAB59866008_0000/`.
- CrashContext.runtime-xml 36,029 bytes, mtime00:21:52.9810232 KST; embedded ProcessId14900, SecondsSinceStart322, CrashType Crash, UE4 4.26.2-0, ErrorMessage `Unhandled Exception: EXCEPTION_ACCESS_VIOLATION 0x0000000000000000`. IsAssert/IsEnsure false.
- Thread list explicitly marks **RenderThread 3 / thread11196 / IsCrashed=true**; GameThread19732 and RHIThread7796 are not marked crashed.
- UE4Minidump.dmp 591,929 bytes, mtime00:21:53.1582969; binary header timestamp00:21:53 KST. Exception stream independently thread11196,code0xC0000005,address0x0,parameters(8,0). No symbols/debugger installed; raw module offsets do not identify source function. Do not assert spectator caused it.
- XML SHA256 AF69FBE459564BAC17CF57FE7994C8F89E9B9E4C57D527574BCCF452EEB443ED; dump SHA256 E8B452AF71C76DC7AFB9A4E40E387F97C4171A2A393538147DD2551314F8E13B. Files read only, not copied into repo/Git.
- Runtime reports D3D12; this is context, NOT evidence of driver/device-removed failure. Application log00:15–00:25 returned no events; System13 events only Hyper-V-VmSwitch, no Display/nvlddmkm/WHEA. WER ReportArchive/Queue and CrashDumps: no matching time-window file. No Unreal Saved/Logs found at install/local locations. CrashReportClient ini exists but is configuration, not a crash explanation. Launcher has no stdout/stderr redirection (start_m1_town02.ps1:45–48), so server stdout/stderr NOT_RECORDED; runtime.log is client output.

Timeline KST:
1. Server created00:16:29.9177982,PID14900.
2. Fresh read-only snapshot00:17:53.268687 Town10HD_Opt async/null/rendered/actor0,frame14296; explicit Town02 load once,post00:17:59.850980 frame15577. Snapshot id is NOT episode ID.
3. Run entry00:21:48.424607; last persisted baseline00:21:50.521766 Town02 async/null/rendered/actor0,frame114063,simulation235.1167681105435.
4. Candidate/scenario saved about00:21:52 based on file times ONLY. connect gets current world; inspect_target static queries; setup_signal queries actor28/group and saves state/frozen/times then freeze(True); no state/timing setters before prepare. Group member IDs, order, exact RPC timestamps NOT_RECORDED (do not guess28–31 from map layout).
5. Base prepare sets sync/.05/rendered/ClearNoon, validates route,spawns ego135/collision136,physics lookup,brake1,enters20 settling ticks. Traceback proves an iteration reached tick→follow_view; which of1..20, returned frame/timing NOT_RECORDED. At least one world.tick returned, snapshot frame/dt checks passed, vehicle.get_transform/get_forward_vector returned. get_snapshot/get_transform may be cached; do not label them all independent server RPC acknowledgements. Last successful tick is logically the failing iteration's _request_tick, numeric frame unknown. Last persisted frame114063 is BEFORE prepare, not last successful tick.
6. First observed exception world.get_spectator10s timeout at m1_adapter.py125. This call's set_transform was not reached in that iteration. Exact exception/timeout-start time NOT_RECORDED. XML crash recorded00:21:52.981, dump00:21:53 demonstrates server abnormal well before supervisor exit receipt; cannot order first RPC dispatch vs crash at millisecond precision.
7. cleanup destroys136/135 false,cleanup tick/view/settings/requery timeouts. Signal restore setters returned no Python exception but no independent confirmation; not proof of successful application.
8. Supervisor observed exit3 at00:22:15.1899289 (~22s after dump); NOT exact crash instant. Result finish00:22:44.911497 after post snapshot30s timeout. Process/port0 later is not cleanupPASS.

Differential vs known-good D2 run04 (only pre-failure differences):
A client: current existing WindowsPython3.12.14 MSC1944 AMD64/64bit,carla0.9.16,cp312-cp312-win_amd64,import D:/CARLA/client-check/Lib/site-packages/carla/__init__.py. D2 plan/result records WSLPython3.10.12 /home/taeho/.venvs/m3-perception-rfdetr/bin/python,carla0.9.16. Windows environment is not inherently unproven: docs/D1_1A_RESULT.md documents actual Town02 Windows MKZ2020 140ticks acceleration/stop/settings restore PASS in same environment; not equivalent signal/render scenario, not M3 perception verification. Current environment check was import/metadata only, no client/API.
B location: signalstart world(92.082756,191.594452,0.5),road5/lane-1,yaw0.026263deg vs D2spawn(136.501373,105.449432,0.5),yaw-179.961029deg. Scene/view differs; no collision/spawn failure evidence.
C signals: current group freeze before sync/prepare is new; D2 no group freeze. Save queries and freeze only; RED command inside collection loop after prepare never reached. Signal close state/timing restore setters are AFTER first failure. freeze isn't proved causal; exact group unavailable.
D adapters: SignalShadowAdapter.prepare:42–43→M2ControlAdapter.prepare:61–62→CarlaAdapter.prepare:52–105. Current subclass adds no settings/view before base call; setup_signal is runner-level before prepare. D2 M3DetectorAdapter→M3FrontAdapter.prepare:118–120→sameM2→samebase. Both captureFalse. Front lead spawn and detector frontend occur AFTER base, so excluded from pre-failure differential.
E spectator: both same inherited m1_adapter.tick:107–114, follow_view:120–125, once per settling tick. Current base saves spectator before spawn as D2 does. No duplicate follow_view or extra tick introduced by signal override found.
F/G ticks: both20settling ticks, same TickPacer at exact world.tick request, same≥50ms no-catch-up. Signal _request_tick:11 discards returned timing dict; D2 _request_tick:65–69 records it. D2 front/shutdown.json first prepare tick5406 FRONT_NOT_ARMED,request84950997905ns/return84953392435ns; signal lacks equivalent log. Scheduling policy same, instrumentation differs.
H static setup: signal queries all lights stop waypoints/light boxes,previous/next/staticvertices, selects target before prepare. D2 inspects fixed route and loads/warmups RF-DETR outside this signal path. No evidence of stale World: Town02 load in prior observer client; runner later connects/currentget_world and targetget_actor afterwards; no reload in runner. Same cached pre-load reference not used. Cannot prove absence of all server internal faults.

Source references: scripts/run_m3_signal_shadow.py:23–34; adapters/m3_signal_adapter.py:11,35–43,68–75; adapters/m2_control_adapter.py:61–65 (GNSS afterbase); adapters/m1_adapter.py:52–125; adapters/m3_front_adapter.py:118–122; adapters/m3_detector_adapter.py:65–69. Base expected map/emptytraffic/settings/route conditions passed far enough to spawn. No confirmed concrete client prepare-order/precondition bug; no code fix or tests performed.

Judgment: observed failure layer now narrowed from unknown exit3 to Unreal render-thread access violation. It is still not established as a GPU driver bug, spectator API bug, freeze bug, or Windows client bug. Root trigger unresolved. Do NOT apply speculative DX11/offscreen/driver/map/ROI changes. Preserve dump in place and use source-symbol analysis if available without installs; simplest next approved actual isolation remains **prepare-only smoke1회**, same freshserver/Town02/target/freeze/ego+collision/20ticks/spectator; NO RGB/GNSS/IMU/phaseA/B. Add only per-RPC begin/end/frame and group-ID logging in that future approved preparation; no functional mitigation claimed. Full signal Shadow rerun not ready. Prepare-only is a proposed isolation step, NOT executed/approved by this diagnosis.

Next action ONE: review/approve the same-condition prepare-only smoke1회 with minimal preparation telemetry. This is not new HSV work. No actual/restart/repair/model/Notion/commit/push this turn; only handoff updated.


### Prior actual attempt report (historical; artifact search superseded above)

# M3 traffic-signal Front RGB Shadow — 2026-09-28

**M3 TRAFFIC-SIGNAL RGB SHADOW FAIL — prepare RPC timeout / server exit3.** Actual attempt1, Phase A/B0, RGB0, control observation rows0. RED stop/GREEN restart NOT_RUN. No retry, repair, threshold change, model inference, Notion update. M2 COMPLETE / lead LIMITED FIRST INTEGRATION COMPLETE unchanged.

## Checkpoint / implementation

Signal foundation checkpoint **78dc12d838ac53719c04a2b4812f6ce91f11b2c5**, `Add traffic-signal RGB observation foundation`, 7 files commit/push. Main=origin/main;staged0. Foundation module/test/report and four status docs signal hunks only. Initial partial staging patch failed due line endings, normalized LF and applied successfully; unrelated hunk excluded. Raw/handoff/autosave/B3B5 excluded.

New uncommitted files: `src/autonomy/m3_signal_shadow.py`, `src/autonomy/adapters/m3_signal_adapter.py`, `scripts/run_m3_signal_shadow.py`, `tests/test_m3_signal_shadow.py`. Existing Controller/Behavior/Localization/Route algorithms unchanged. Pure transform accepts static lamp world vertices + sensor-derived ego + fixed mount; it does not accept evaluator signal state. Flat straight approach assumption; world y-right/internal y-left conversion explicit. Same-frame/time check before projection. ROI clipped/missing is not absence. Static stop boundary and existing Route front-bumper projection reused. Actual colors never feed motion. Evaluator labels are only written to rows after the fixed-motion command. Signal group timing/state/frozen values saved for restoration.

New9 + existing signal17 =26/26 PASS; M3 regression711/711 PASS exit0. World→camera mount/projection, same-frame, GT ego rejection, transition exclusion schedule, missing/clipped ROI, RGB extraction covered. These tests do not establish actual actor lifecycle or real image color accuracy. No full Windows/WSL suite rerun. Existing WSL project venv import checked only; actual client used existing Windows `D:/CARLA/client-check` CARLA0.9.16, no install. Windows client reuse differs from prior WSL detector runs; no evidence establishes it as failure cause.

## Frozen scenario / selected approach

Run **m3signal-20260928-shadow-01**. Town02, road5/lane-1, target light actor28. Read-only selection examined all24 lights; simple candidates stored in candidates.json, selected single stop waypoint / single lamp box, nonjunction same-lane straight8m route. Preferred road5 based on inspected long straight approach; no target change during attempt. Visual overlap suitability remains UNVERIFIED because no image was collected.

Static stop waypoint: OpenDRIVE s61.383682250976584; CARLA world(114.082748,191.604538,0). Start s39.383682250976584,world(92.082756,191.594452,0), yaw0.026263deg. Endpoint s47.383682250976584,world(100.082756,191.598114,0). Thus route starts22m before stop and ends14m before stop before subtracting front bumper. Existing map validator's8m stop-boundary exclusion remains unchanged. Static lamp actor transform/world box vertices preserved in selected-target.json; housing uses get_light_boxes/get_world_vertices, not dynamic color.

Planned Phase A: 60ticks/3s per RED,YELLOW,GREEN; first5ticks transition excluded; offsets5–31 calibration,32–59 holdout. Phase B: GREEN fixed,80ticks/4s,2m/s request,existing Controller/endpoint limiter; then safe stop max5s, sensor+GT≤0.2m/s21samples. Fixed6m sensor stop-boundary safety margin would abort, not signal-driven braking. Front RGB1280x720/FOV90/every-frame/mount(1.5,0,2), N0/seed2042,ClearNoon,sync20Hz,no-catch-up pacer. No synthetic HSV policy used online. Planned ROI pixels each frame +12 selected PNGs, no unlimited raw image capture.

## Failure timeline (KST)

|Time|Evidence/event|
|---|---|
|00:16:29.917798|Canonical launcher started dedicated PID14900, ports initially free|
|00:17:53.268687|Independent fresh snapshot Town10HD_Opt/async/null/rendered/actor0;frame14296,snapshot identifier12124515755101142892 (NOT episode ID)|
|00:17:59.850980|Explicit Town02 load once then independent Town02/async/null/rendered/actor0;frame15577,snapshot identifier12724253795086532729|
|00:21:48.424607|Run entry, preflight snapshot verified again before prepare|
|00:21:52 approximately|Static candidate/target/scenario saved; signal group freeze before prepare; actual_attempts1|
|prepare settling|Base M1 prepare spawned ego135/collision136, then20 settling ticks. tick→follow_view→world.get_spectator raised10s timeout. No exact failing frame or server stall onset recorded|
|cleanup|destroy136/135 false, cleanup tick timeout, view/settings restore timeout, settings requery unavailable|
|00:22:15.1899289|Launcher observed server exit code3; no agent restart/forced kill/manual termination inferred|
|00:22:44.911497|Result saved FAIL; independent post RPC also timeout30s|

Main exception: run main→SignalShadowAdapter.prepare→M2ControlAdapter.prepare→CarlaAdapter.prepare line104→tick line113→follow_view line125→get_spectator timeout. M2 GNSS/IMU creation occurs after base prepare, RGB after M2 prepare: neither was reached. No perception/calibration failure can be inferred from this attempt. Root cause of server exit3 NOT_CONFIRMED. No engine log found at the two usual LocalAppData/installation Saved/Logs locations checked. No broad OS/GPU root-cause search or repair performed.

PowerShell command wrapper ended0 after printing tail; Python return expression is1 for FAIL, but native exit code was not separately persisted: native exit receipt NOT_RECORDED. Do not equate wrapper0 with run PASS. Original result remains FAIL. Server supervisor exit3 is directly recorded.

## Required results

- Phase A RED/YELLOW/GREEN frames0/0/0; Phase B0; PNG0; rows0.
- ROI valid ratio/area/clipping/missing: NOT_MEASURED (not zero-error success).
- Actual HSV distributions / temporary ColorPolicy / holdout correct-UNKNOWN-wrong-color: NOT_RUN; policy INSUFFICIENT_EVIDENCE.
- Sensor stop-line distance / timing age: NOT_MEASURED. Only static route margin exists.
- GT decision input0 by path design; no actual image-derived observation or motion cycle to validate isolation online.
- Collision list empty during prepare, but no completed safety validation. Safe stop/drain collection NOT_VERIFIED; camera was never created.
- Cleanup FAIL; restoration NOT_VERIFIED; independent post actor0 NOT_VERIFIED. Signal restore calls reported no error but full independent restoration was unavailable.
- Server exit3, not normal exit0. Subsequent OS query found no CARLA/Python process and no2000–2002 listener. Process disappearance is not proof that in-session cleanup/restoration succeeded.

Original result/rows/inventory preserved; SHA256 manifest stored outside run directory. Preexisting unrelated content hash changes0. New harness/report/status/handoff uncommitted. Only foundation checkpoint was pushed.

## Next action

**Diagnose the prepare-stage spectator RPC timeout/server exit3 from retained evidence before another actual approval.** No automatic retry. Temporary HSV usability and RED/GREEN closed-loop readiness remain NOT_VERIFIED/NO. Do not tune ROI/colors based on a zero-image failure.

Evidence: `results/m3/m3signal-20260928-shadow-01/`, `results/m3/m3signal-20260928-shadow-01-server/`, `results/m3/m3-signal-shadow-20260928-prep/` (fresh/town02/static geometry/regression/runtime/assessment/hash manifest).


## 4. 코드/설정

New m3_signal_shadow.py, adapters/m3_signal_adapter.py, scripts/run_m3_signal_shadow.py, test_m3_signal_shadow.py. Existing algorithms unchanged. These are uncommitted, run source unchanged after attempt. Fixed schedule/color-independent movement; original FAIL unchanged.

## 5. 테스트

26/26 signal+geometry tests, M3 regression711/711PASS(exit0). Actual client lifecycle failed despite unit PASS; no production or actual ROI claim. Full suites NOT_RUN.

## 6. Actual CARLA

Exactly1 fresh server PID14900 and1 prepare attempt. RGB/GNSS/IMU collection not reached; ego135/collision136 spawned; zero observation cycles. No second attempt. Server exit3; actor cleanup/restoration not verified. Previous D2 actual details below are history only.


이번 요청에서는 0회. 아래는 이번에 checkpoint한 기존 D2 PASS 실행 정보이며 오늘 새로 실행한 것이 아니다.


Town02/N0/seed2042/ClearNoon, ego/lead MKZ2020 same lane road12/lane−1. Initial requested gap10m / actual9.997270922m. Ego20km/h, lead15km/h. Lead request decel+7s at1m/s² to0, observation18s, no restart. FOLLOW3m/1.5s/2m/s² unchanged. GT decision/fallback0.

Read-only process check initially hit sandbox access denial; elevated confirmed check found Windows CARLA/project Python/ports0. WSL listed OS Python services only, no project client. Fresh canonical launcher once, PID19728. Start2026-09-27 23:40:41.409667 KST. Fresh snapshot→explicit Town02→independent baseline23:41:25.644644 KST confirmed async/null/rendered/actor0. Camera preview visually checked; no mount changes. No setting repair/retry.

Runtime all28 checks true, no errors. Front stream unsubscribe warnings occurred during termination, but destroy results, exact actor enumeration, drain and independent post all PASS; warnings are preserved in console log. Independent post Town02/async/null/rendered/actor0. Normal close requested23:42:48.2126471 KST, launcher EXIT_OBSERVED/exit0 at23:42:49.3860169. Process/ports0 independently confirmed23:43:25.4217355. CloseMainWindow caller's ExitCode was null; authoritative exit0 is launcher server-observation.json. No restart or further run.

Runtime result.json 원상태는RUNTIME_PASS_PENDING_SERVER_EXIT이고 내부run.status=COMPLETED_WINDOW다. 서버종료후별도 final-assessment.json에서전체PASS를판정했다. 원result를덮어쓰지않았다.



## 7. 핵심 수치

Signal phaseA/B frames0,PNG0,HSV samples0. Metrics NOT_MEASURED. Existing D2 metrics preserved as historical approval:


아래 수치는 기존 D2 run04의 immutable 결과다. 사용자가 제한된 1차 통합 완료로 승인했다.


|Scope|Intervals|min/mean/P50/P95/max(ms)|<50ms|Sim elapsed / wall elapsed(s)|RTF|
|---|---:|---|---:|---|---:|
|All prepare/control/stop|431|50.025766 /122.635147 /50.086010 /55.575924 /31002.543650|0|21.550000321 /52.855748446|0.407713465|
|Control loop incl. final stop|381|50.025766 /50.458991 /50.084396 /50.111752 /181.968698|0|19.050000284 /19.224875429|0.990903705|
|Observation window|360|50.027617 /50.481438 /50.084639 /50.111927 /181.968698|0|18.000000268 /18.173317562|0.990463090|

RTF=simulation elapsed / wall request elapsed between the same endpoints. All-session31s gap includes preparation/visual-review/model-warmup pause and is not a control stall statistic. Preparation average alone would hide local behavior.

Largest observation interval: frame5664 request129.010145297→frame5665 request129.192113995 (181.968698ms). Next requests5666/5667/5668/5669:129.242209707/129.292344120/129.342408964/129.392482538s, intervals50.095712/50.134413/50.064844/50.073574ms. Simulation advances.05s each. **No post-stall catch-up burst observed; all exact intervals≥50ms.** Monotonic domain differs from simulation/KST. This does not identify the old230ms stall root cause or guarantee every future run.

Observation18.000000268s completed. Processed179, control valid lead357, startup waiting3, FOLLOW275/CRUISE82 (observation phase only), no freshness INVALID. Maxage0.150000002235s; 5tick0/≥6tick0. GNSS/IMU localization INVALID0, collision0, GTfallback0. Sensor-only target reflects lead deceleration.

|Measure|Result|
|---|---|
|Lead first≤0.2m/s after decel|+11.050000165s/frame5678,0.162342m/s|
|Lead exact0|+11.650000174s/frame5690|
|Ego first≤0.2m/s under FOLLOW|+14.950000223s/frame5756,0.193442m/s|
|Final continuous normal sensor+GT hold|+15.100000225→17.950000267s,2.850000042s each|
|Ego exact0 before finalization|NOT_REACHED; normal last0.038634559m/s|
|MotionTarget during decel→last normal|4.794361472→0.104557220m/s, not exactly0|
|Ego speed at same endpoints|4.420659782→0.038634559m/s|
|Lead speed at same endpoints|4.167484756→0m/s|
|Estimated gap range|3.156835829–14.050519394m|
|Entire GT gap range|min3.136827358–max13.999728692m|
|Final GT gap|3.136949250m|
|Observation ego/lead GT speed range|0–5.722081643 /0–4.167502724m/s|
|Target speed range with valid lead|0.104557220–5.555555556m/s|

The first≤.2 sample and final continuous hold start differ; no first-sample-only stop claim. Existing evaluator requires sensor/GT≤.2 continuously≥1s before window-end braking; actual normal hold2.85s passed. Exact zero was not achieved under normal FOLLOW; final GT0 and the additional1.000000015s sensor/GT hold occur after intentional window-end braking. Do not mislabel that zero as normal FOLLOW exact standstill. No ABORT occurred and acceptance was not changed after seeing the result.

Control-sample-weighted assembly elapsed min/mean/P95/max0.806842/2.788584/4.640383/6.436808ms; result-ready→control min/mean/P95/max4.108863/56.389442/118.335323/225.082970ms. Repeated use of one observation appears in multiple control samples; these are not independent inference samples. Simulation freshness stayed≤.15 despite occasional wall latency. Raw detector/callback/assembly/consume diagnostics remain available.

정지해석: lead exact0는+11.65s. Ego는+14.95s에처음≤.2, 최종연속hold는+15.10~17.95s(2.85s). 이hold는window-end brake 전에sensor-only FOLLOW로달성했다. Exact0미도달로남기는것과사전정의≤.2 기준PASS는양립한다. 잔여creep를후속튜닝할지이번에결정/실행하지않는다.



## 8. 실패 원인

Confirmed client location=prepare tick→spectator get10s timeout; confirmed server exit3. Full server root cause unresolved. No evidence blaming HSV/controller. Prior D2 failure timeline preserved:


현재 신호 offline 테스트의 fixture 기대값 오류는 수정 후PASS. 실제 이미지의 신호상태 정확도는 측정하지 않았다. 아래 D2 실패 진단은 역사로 보존하며 run04 PASS로 삭제/재판정하지 않는다.


**이번actual verdict는PASS. 다음은이전세FAIL의historical timeline이며현재NOT_VERIFIED판정으로읽지않는다.** Run01수치경계+delay,run02실제6tick지연,run03earlyconsume작동하지만6tick지연이었다. 아래미확정원인은이번PASS만으로해결됐다고하지않는다.


### 세 번의 실패를 구분한 요약

| Run | 직접 trigger / 확인된 계층 | 수정·후속 결과 |
|---|---|---|
| `m3d2-20260923-stopped-lead-01` | Control3231/source3226, age0.250000003725s =5ticks. 실제 전달 지연으로 관측이 오래 유지됐고 inclusive0.25s의 수치 표현 경계가 잘못 거부됨 | Float boundary 국소 수정. Original FAIL/ABORTED 유지 |
| `m3d2-20260923-stopped-lead-02` | Control1634/source1628, age0.300000004470s =6ticks. 진짜 stale(허용 age 초과), safe ABORT 정상 | 완료 결과가 다음 tick 전에 있었지만 tick/수집 뒤에만 consume하던 순서 문제 확인. 전체316.517ms blocking 원인은 미확정 |
| **retry03** | **Control4408/source4402, 같은6tick stale**. Early consume은 작동했으나 다음 source4404 결과가 abort보다31.544920ms 늦음 | 추가 수정·재시도 없음. 정상 stopped-lead response NOT_VERIFIED |

### Run01: 수치 경계와 실제 delivery delay는 동시에 있었다

Age는 `current simulation timestamp − observation measurement simulation timestamp`다. `17.14560877159238 − 16.89560876786709 = 0.2500000037252903s = 5 × 0.05000000074505806s`였다. Nominal 0.05s의 float32 표현을 5회 누적한 차이이며, 단순 binary64 뺄셈 오차만이 아니다.

| Control frame | Sim timestamp(s) | 사용 source | Age(s) |
|---|---:|---:|---:|
|3226|16.895608767867|3224|0.100000001490|
|3227|16.945608768612|3226|0.050000000745|
|3228|16.995608769357|3226|0.100000001490|
|3229|17.045608770102|3226|0.150000002235|
|3230|17.095608770847|3226|0.200000002980|
|3231|17.145608771592|3226|0.250000003725 → INVALID|

RGB3227 arrival-since-tick **186.784807ms**, 이후 ingress까지 약9.540ms. 다음 eligible3228 inference는 **58.739ms**, queue/start/end monotonic98.833093/98.833199/98.891938이었다. Odd frames는 정상10Hz cadence 제외지만, cadence만으로5tick 유지를 설명할 수 없다. 결과 생성→관측 assembly→control consume의 정확한 monotonic 시각은 이 run에서 **NOT_RECORDED**였다. Final drain에3228 결과가 있다는 사실로3231 이전 control에 도착했다고 소급하지 않는다. 해당 구간 packet/association 손상 근거는 없고 superseded/skipped_busy/failure0이었다.

수정은 공유 Stamp나 freshness 숫자를 바꾸지 않고 FOLLOW-local timestamp 검사에만 적용됐다. Frame delta0~5에서 `ticks × abs(float32(0.05)−0.05) + 제한된 ULP 허용량`만 보정한다. ULP는 표현 가능한 실수 사이 간격이며, 추가 항은1ps 상한이다. 기록된5tick 허용량은 약**3.725297446ns**. 0.250001s 또는6tick0.30s는 여전히 INVALID다. Frame-only 판정은 가변dt/시각불연속/session reset을 age와 동등시할 수 없어 채택하지 않았다.

### Run02: 316.517ms가 정확히 뜻하는 것

아래 wall time은 같은 client의 **monotonic seconds(되돌아가지 않는 경과시간 시계)**이며 simulation seconds와 별개다. Run 간 monotonic 절대값도 비교하지 않는다.

| 사건 | Monotonic(s) | 의미 |
|---|---:|---|
|Control1629 consume|141.079560805|Source1626 사용|
|Detector1628 ready|141.090803516|다음 tick 전에 결과 존재|
|Tick1630 시작|141.118885270|Ready보다28.081754ms 늦음|
|Radar1630 ingress consume|141.127263337|그 전에 world tick·spectator·GT snapshot/front publication 완료|
|Observation1628 assembly 시작|141.407320583|Ready→시작 **316.517067ms**|
|Assembly 종료 / control1630 consume|141.410184822 /141.410357609|Assembly2.864239ms, 이후 consume0.172787ms|
|Control1633 consume|141.491580206|Source1628 age0.250000003725 허용|
|Control1634 consume/ABORT|141.509858876|Source1628 age0.300000004470 거부|
|다음 source1630 ready|141.515705078|ABORT보다5.846202ms 늦음|

**여러 완료 control cycle이 큐 결과를 반복해서 무시한 구조는 아니었다.** 다음 cycle1630 자체가 consume 지점에 늦게 도착했다. Ready→assembly316.517ms를 하나의 queue wait, lock stall, world.tick wait 또는 GPU 연산 시간으로 단정할 수 없다. RGB1630 arrival delay287.333381ms와 inference99.627716ms도 실측됐다. Source1630은 종료 처리에서만 조립됐다.

이 때문에 cycle 시작에 poll을 추가했고 기존 pre-control poll은 유지했다. 완료된 결과를 먼저 사용할 기회는 확보했으나 다음 inference를 빨리 끝내거나 모든 latency를 제거하는 수정은 아니었다.

### Retry03: 실제 control timeline — frame4402–4408

Observation window 시작 frame4194/sim7.725120380520821. Source4402의 measurement time은 **18.125120535492897 simulation seconds**로 끝까지 유지됐다.

|Control frame|Simulation timestamp(s)|Used source|Age(s)|Early consume start→end, monotonic(s)|Pre-control consume start→end, monotonic(s)|Freshness validation entry, monotonic(s)|결과|
|---|---:|---:|---:|---|---|---:|---|
|4402|18.125120535493|4400|0.100000001490|73.864482636→73.864771466|73.872556518→73.872714235|73.872737617|FOLLOW|
|4403|18.175120536238|4402|0.050000000745|73.914465165→74.146409029|74.153744871→74.153974048|74.153993694|Early source4400→4402, FOLLOW|
|4404|18.225120536983|4402|0.100000001490|74.157407751→74.157612321|74.164663623→74.164884627|74.164906001|FOLLOW|
|4405|18.275120537728|4402|0.150000002235|74.169276094→74.169433018|74.175764685→74.175969286|74.175987276|FOLLOW|
|4406|18.325120538473|4402|0.200000002980|74.180983647→74.181184333|74.194947068→74.195238126|74.195262662|FOLLOW|
|4407|18.375120539218|4402|0.250000003725|74.199991382→74.200087468|74.208472881→74.208763026|74.208789138|5tick 허용, FOLLOW|
|4408|18.425120539963|4402|0.300000004470|74.213202434→74.213588012|74.221527485→74.222089796|74.222116249|INVALID→EMERGENCY_STOP/ABORT|

4408의 control-consumed 진단 시각은74.222112615, validation-entry는74.222116249다. 두 시각을 같은 이벤트로 취급하지 않는다. Early poll은 advance 전이므로 reference frame은control frame−1, pre-control poll은current control frame이다.

### Retry03: detector ready → assembly → consumption

|Diagnostic|Source4402|다음 Source4404|
|---|---:|---:|
|RGB arrival after tick request(ms)|14.485286|17.009899|
|Detector wrapper duration(ms)|29.612550|71.535072|
|Result ready monotonic(s)|73.911259808|74.253657535|
|Early consume start(s)|73.914465165|74.264474774, ABORT 후|
|Ready→early start(ms)|3.205357|10.817239, ABORT 후|
|Assembly start(s)|73.915719743|74.265836391|
|Assembly end(s)|74.146274362|74.269043971|
|Early consume end(s)|74.146409029|74.269184511|
|Ready→early end(ms)|235.149221|15.526976, ABORT 후|

Source4402는 ready 이후3.205357ms 만에 early consume에 들어갔다. 그러나 assembly 구간의 wall elapsed는 **230.554619ms**였다. 이 값은 순수 계산시간이라고 확정할 수 없으며 OS 스케줄링/GIL/lock/공유 자원 대기 등 어느 요인인지 분리 계측되지 않았다. 새 source4404 ready는 실패 control consume보다 **31.544920ms 뒤**였고, control4410의 early consume에서 ABORT 후 반영됐다. 이를 정상 제어 성공으로 세지 않는다.

Early consume 성공 사례도 존재한다: control4199에서 source4196→4198, result ready63.714442208 → early start63.714522516(0.080308ms 후) → end63.718387008. 따라서 “early consume이 호출되지 않았다”는 설명은 틀리다.

### 확인된 blocking 가능 경로와 증거 한계

- Main cycle의 world.tick, spectator RPC, GT snapshot, GNSS/IMU collect(최대2초 wait), raw GNSS/IMU JSON write/flush가 pre-control consume 앞에 있었다. Early consume은 이들 앞에 새 기회를 만들었다.
- Adapter assembly는 bridge RLock과 scheduler Condition을 거친다. 같은 호출에서 새 결과들을 처리하고 latest를 선택한다. Selector 자체에는 inference/RPC/disk write가 없지만, lock 획득·각 내부 연산 시간은 별도로 기록되지 않았다.
- Background ingress worker의 callback/packet JSON write·flush와 selected raw evidence drain, bridge 공유 lock 경로가 있다. 순수 worker 일이므로 main에 영향 없다고 단정할 수도 없다.
- Control log/평가/감독은 command 뒤지만 다음 cycle 진입을 지연시킬 가능성이 있다. 구간별 duration 없이 원인으로 확정하지 않는다.
- Run02 문제 frame 부근에는 기록된 nvidia-smi sample 호출이 없었다. Preview/overlay는 준비/종료 작업이고 정상 제어 전 PNG encoding이316ms를 만들었다는 증거는 없다.
- 지연 뒤 catch-up 진행으로 simulation이 wall time보다 빠르게 전진하는 구간이 보고됐다. Run02 control1630→1634는0.20 simulation seconds를99.501267ms wall time에 진행했다. Retry03 표도 두 시계의 분리 검토에 필요한 시각을 남긴다. 현재 pacing 정책 변경은 승인·구현하지 않았다.

**Failure layer:** perception delivery/assembly와 control freshness 통합 계층. **Direct trigger:** source4402가6ticks old가 되어inclusive0.25s를 실제 초과. **Observed evidence:** 두 poll 모두4402 유지,4404 ready는decision 이후, same-cycle safe brake. **Not caused by:** 이번 직접 trigger는 float-only 경계 오류가 아니며, gap-estimator 수식 오류나 FOLLOW gain 실패로 판정할 근거도 없다. **Root cause NOT_CONFIRMED:** run02 전체316.517ms 지연의 단일 원인, retry03 assembly230.554619ms의 내부 원인, upstream sensor/GPU/OS와의 정확한 인과관계.



### 이번 run04로 추가 확인된 것

Local catch-up을제거한후exact요청간격431개전부≥50ms,관측최대181.968698ms 지연뒤50ms간격재anchor,age최대3ticks(.150000002s)였다. Normal FOLLOW stop criterion을만족했다. 이전run03과달리tick요청자체시각을기록했으며cycle-start proxy가아니다. 다만한번의실행비교로OS/GPU/assembly지연의근본원인이모두규명됐다고주장하지않는다. Run02 316.517ms와run03 230.554619ms의내부원인은여전히미확정이다.

실행준비CIMsandbox권한거부는elevatedread로해결후baseline확인했다. Post-run분석KeyError는nestedtimestamp접근수정으로해결했으며runtimefailure아님. Frontunsubscribe경고는console보존했고drain/destroy/enumeration/post복원PASS와구분했다.



## 9. 검증된 것

Foundation checkpoint main/origin78dc12d;26/711offlinePASS;static Town02 target and baseline verified. Actual image perception NOT_VERIFIED. Prior lead limited integration remains approved.

## 10. 미검증

All actual signal ROI/color/HSV holdout/RED stop/GREEN restart remain unverified. Cleanup and post actor0 also not verified because server unavailable. Production lead limits/exact0/general realtime remain unchanged.

## 11. Historical evidence

No historical result overwritten. Current run original hashes in prep/run-original-hashes.json. Preexisting unrelated file hashes unchanged. D2 run01/02/03 FAIL,run04PASS maintained.

## 12. Git

main=origin/main=78dc12d838ac53719c04a2b4812f6ce91f11b2c5, foundation7files pushed, staged0. New harness/tests/report/status/handoff uncommitted. Raw/autosave/B3B5/unrelated excluded.

## 13. Evidence

docs/M3_SIGNAL_SHADOW_2026-09-28.md; results/m3/m3signal-20260928-shadow-01/; sibling -server/; results/m3/m3-signal-shadow-20260928-prep/. Original result FAIL/runtime.log preserved. Native Python exit not separately recorded; PowerShell tail wrapper0 not testPASS. Server receipt exit3.

## 14. 핵심

Offline PASS does not prove actual simulator lifecycle. Zero RGB cannot calibrate HSV or assess projection. Do not convert server disappearance to cleanupPASS.

## 15. 미해결

Server exit3 root cause, signal restore/post world state unavailable, actual ROI visual suitability, real HSV distributions, policy/holdout,signal freshness and actual control all unresolved.

## 16. 다음 행동 하나

Review/approve CandidateA: settling-only spectatorfollowOFF with allotherconditionsunchanged,thenoneprepare-onlyisolation. Notimplemented/notexecutedthisturn.

## 17. 다음 판단 주의

Do not retry/tune after failure. Do not classify empty samples asPASS. Preserve original. No Notion. This handoff not committed. Prior D2/lead limitations remain. Actual client here used existing WindowsCARLA0.9.16 venv, unlike prior WSL detector runs; causal role unproven.

