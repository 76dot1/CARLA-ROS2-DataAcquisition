# 2026-09-21 일일 진행상황 — M2 완료·곡선 1회 PASS·M3 설계

## 날짜 / 조회 기준
- 정리 대상: **2026-09-21 KST**, 읽기 cutoff **2026-09-21T23:31:42.2064811+09:00**. 야간 기록 전용 자동화다.
- AGENTS.md, PROJECT.md, STATUS.md, NEXT_ACTIONS.md, staged/unstaged diff, 오늘 commit, 아래 원본 JSON/기존 시험로그를 읽었다. 실행일은 파일 수정시각이 아닌 started_at/finished_at·보고서·commit 내용으로 대조했다.
- 같은 날짜 DAILY_PROGRESS/NOTION pending 로컬 파일은 없었다. 이전9/14~9/17 일일기록은 보존한다.
- 현재 branch main / HEAD **5510e41623f5b45f8ba08700232763c024642f16**. 9/14 known-good c9ca5d5911b29b2323f18b3c79f614fb42ef0069는 과거 기준점이며 현재 HEAD가 아니다.
- 이번에는 원격 Git 재조회·staging·commit/push·CARLA/API·WSL·새 테스트·설치·기능 수정이 없다. 현재 실행 중인 CARLA/OS process도 미조회이며 과거 server 종료 기록을 현재 생존 확인으로 바꾸지 않는다.

## 오늘의 목표 / 실제 작업
낮 개발 작업은 C5 경량 checkpoint, C6 실제 단일 안전중단 검증과 M2 공식 마감, 팀원 GitHub 문서, 별도 Town04 curve 준비 실패→정적검사 의미 개선→실제1회 PASS였다. 늦은 작업은 M3 최종 목표와 RGB+Multi-Radar 설계 문서 갱신이었다. **이번 야간 작업은 기존 증거의 날짜별 정리뿐**이다.

## A. 실제 검증됨 — 오프라인과 CARLA 분리
### 기존 오프라인 로그 확인
- C6: 신규12/12, Windows369/369, WSL369/369 PASS, exit0. 로그: results/m2/m2c6-20260921-offline/new-tests.log, windows-tests.log, wsl-tests.log. 전체 로그 말미 Ran369 / OK 확인.
- Curve 개선: 신규22/22, curve포함29/29, 관련143/143, Windows398/398, WSL398/398 PASS, exit0. results/curve/curve-20260921-canonical-preflight-audit/tests-new.txt, tests-related.txt, tests-windows.txt, tests-wsl-authorized.txt. 전체 말미 Ran398 / OK 확인.
- 이 숫자는 **오늘 낮 실행된 기존 시험 결과**다. 야간 새 실행0. 기존 함수의 mock 단위 PASS가 실제 신호/차선변경 성공을 뜻하지 않는다.

### 실제 CARLA — C6, 1회
- ID: m2c6-20260921-sensor-dropout-abort-01. 원본 result 시각 **10:35:21.048231~10:35:45.623694 KST**.
- Town02 / 약90m 거의직선 / 20km/h / offset0 / N0 / seed2042 / GNSS+IMU / sync20Hz / every-frame / capture=true.
- INITIALIZING1, READY99 후 cycle101/frame25046에서 provider 전달 GNSS packet1개 차단. 원래 센서 수신/raw는 보존했다.
- MISSING_MEASUREMENT→INVALID→ABORT, 같은 cycle. GT fallback0/stale reuse0. throttle0/brake1/steer0 실제적용 확인25회.
- **runtime ABORTED / safety test18/18 PASS / exit0**. 의도한 안전중단이며 정상 Route 완주 PASS로 바꾸지 않는다.
- 보호정지 최종 GT speed **0m/s**, GT 연속정지 **1.0000000149011612s**, collision0.
- 정상 제어 구간의 참고값: cruise MAE0.2435752090289931m/s(표본1개, 정상 cruise 성능 판정용으로 부족), lateral RMSE0.0015277180397990713m/max0.0031853704937001236m. 정상 samples 마지막 endpoint69.36897114217045m/final speed5.7991307645845485m/s는 **fault 전 값**이며 보호정지 최종값이 아니다. 보호정지 최종 endpoint는 이번 한정 조회에서 미확인.
- PNG/inventory73/73, final bytes33,537,084, live counter=ledger=inventory=실제PNG PASS,200MiB이내. 부분로그/JSON/cleanup/settings/weather/spectator복원 PASS.
- 10:35:46 독립post Town02/async/null/rendered/actor0, 전용server10:36:23 exit0 기록. **새 live final capture counter 실제PASS는 C6부터**다.
- 근거: docs/M2_C6_SENSOR_LOSS_2026-09-21.md; results/m2/m2c6-20260921-sensor-dropout-abort-01/result.json, run/result.json, safety-assessment.json; results/m2/m2c6-20260921-audit/.

### 실제 CARLA — 별도 Town04 curve
- 최초 ID curve-20260921-Town04-N0-01, **11:58:52.743959~11:58:53.385128 KST**. prepare/Route map mismatch FAIL, actual driving NOT_RUN, 차량생성/제어/sample/PNG0. 환경 준비검사 실패이며 Controller 곡선주행 FAIL이 아니다.
- 후속 ID **curve-20260921-Town04-N0-02**, **22:17:45.272990~22:20:17.165534 KST**, CURVE SMOKE PASS / exit0 / 실제주행1회.
- Town04 road45/lane-4,61점,127.577729933m,총heading27.568035051도 / N0/seed2042/20km/h/offset0/GNSS+IMU/sync20Hz/every-frame/capture=true.
- INITIALIZING1/READY564/INVALID0/GTfallback0/감독개입0. 준비부터READY0.100000001s,첫수신기준0.050000001s.
- cruise speed MAE **0.392691375m/s**, 전구간 명령목표대비 MAE0.581287845m/s. lateral RMSE **0.017424399m**, max **0.025765017m**.
- steering abs mean/P95/max **0.008409583/0.012267951/0.016978365**(정규화 명령). endpoint **0.248093863m**, final GT speed **0.000141449m/s**, final sensor speed0.000457769m/s.
- final sensor progress127.329652116m/segment59,termination step564/frame16504. Sensor/GT stop 각각 **1.000000014901s**,collision0.
- PNG/inventory **292/292**, bytes **125,533,392**. final counter/ledger/inventory/files PASS,JSON 저장/cleanup/settings/weather/spectator/독립복원 PASS,200MiB이내.
- 마지막PNG16503,마지막control16504. 매control-frame 촬영 요구는 없었으며 마지막cycle와 동일PNG는 없음. 종료후stray0 기록을 이 사실과 함께 보존한다.
- 22:20:13 및22:21:03 독립post Town04/async/null/rendered/vehicle0/walker0/sensor0. 전용server22:22:09 정상exit0,22:22:34 포트해제 기록.
- 근거: docs/CURVE_SMOKE_RESULT_2026-09-21.md, docs/CURVE_SMOKE_RETRY_2026-09-21.md; results/curve/curve-20260921-Town04-N0-01/ 및 -02/result.json,run/result.json; results/curve/curve-20260921-canonical-preflight-audit/analysis.json,independent-post.json,tests-*.txt.
- 오늘 이 근거 범위의 실제 제어시험은 **C6 1회 + curve 성공1회 = 2회**. 최초 curve의 준비 진입1회/control0은 별도이며 실제 주행으로 세지 않는다. 야간 실행은0회다.

## 실패와 원인 / 과거 결과와 오늘 결과 구분
- Curve 목적: 기존 Controller/Localization으로 동일완만곡선 확인. 마지막성공은 M2 제한범위와 C6. 최초실패단계 prepare,직접오류 Route map mismatch. 빈capture/샘플없음 후처리오류는 차량생성 전 중단의 후속 결과다.
- 후속61점 분석: same road/lane61/61, Euclidean/along-track max약0.512542m, cross-track max약0.000650m, heading diff max약0.136822도. 기존nearest 역조회 sampling 차이와 canonical 중심선오류를 구분했다. 단순0.15m확대 없이 같은road/lane/s 비교로 개선, 별도실제1회PASS. 기존FAIL 원본은 유지한다.
- C5 N1seed2042/3042/4042 3/3은 **9/17 실제 결과**이며 오늘3회 새실행이 아니다. R3 original runtime FIRST_RUN_PASS / original auxiliary audit FAIL / corrected offline re-audit PASS 모두보존. 오늘은 C5 checkpoint와 C6의 live counter 실제검증이 추가됐다.
- PID11004 unexpected sync·in-place recovery불일치·UI hang/9월17일21:07수동종료는 원인미확정 engineering incident다. N1성능FAIL/새curveFAIL과 섞지 않는다.
- WSL E_ACCESSDENIED는 기존curve로그상 시험시작전권한차단→동일회귀승인후398PASS. 프로젝트 테스트FAIL로세지않는다.
- M3 문서 commit은 직전 대화에서 자동승인심사가 첨부승인을 인정하지 않아 차단했다고 보고됐다. **Git에는 새commit 없음/staged10개가 남아 있음**을 확인했다. 기술코드/시험실패가 아니며 자동화에서 재승인·재시도하지 않는다.

## B. 구현됐으나 해당 실제 통합 검증은 안 됨
기존 Behavior의 FOLLOW/STOP_SIGNAL·복합속도제약과 WorldState 타입은 구현·단위시험 이력이 있으나 실제 환경센서 Perception과 연결한 신호/앞차 제어는 미검증이다. Lane-change/교차로 회전은 기존 curve1회 성공으로 검증됐다고 부르지 않는다.

## C. 계획·미확정 / 현재 위치
- M0✅ M1✅ M2✅, 별도Town04 mild curve actual1회PASS. **M3 구현 전**.
- 미커밋 설계의 기본방향: 기존GNSS+IMU + FrontRGB + Front/Left/Right/RearRadar. 전방Shadow→신호/앞차→측후방Shadow→Route-driven 인접1개차선변경→결합검증(M3-A~G).
- Core는 직선/곡선/앞차/신호/Route요구차선변경/좌우회전/moderate traffic/목적지. 단일차선roundabout은Strong(필수아님),고밀도/복잡gap은Stretch. 사용자후속설계이며 조교공식요구로소급하지않는다.
- 모델/직접학습/해상도/FOV/Radar사양·장착/association/허용지연/gap·TTC/밀도/반복수/roundabout방식은미정. SideRGB/LiDAR는근거후재검토. 근거: staged docs/M3_SCOPE_MULTI_RADAR_2026-09-21.md 및 docs/DECISIONS.md。
- M4 ROS2/OpenSCENARIO, M5 기능별 반복과최종통합은계획. 현실GNSS/headingnoise/모든fault/일반도로/실차/Level3를주장하지않는다.

## 오늘 변경 파일 / Git
- 오늘확인commit: bcfedb5 C5 accounting/observer, ba748a8 C5기록, a3886e6 C6harness/tests, 0a52b1d M2완료, 7cb3217/c82fa2e 팀온보딩, 1aa201d curve preflight, 5510e41 curve결과.
- 낮 실행코드 변경은 C6의fault harness와curve route-map validation 연결 등이다. Locator/Controller/Route tracking을 이번 야간에서 수정하지 않았다. 상세diff/근거는 각 checkpoint/report를 따른다.
- 현재 staged10개는 README,PROJECT,STATUS,NEXT_ACTIONS,docs/00_START_HERE,01_PROJECT_OVERVIEW,03_CURRENT_STATUS,DECISIONS,DEVELOPMENT_LOG,M3_SCOPE_MULTI_RADAR_2026-09-21 (모두Markdown). staged +212/-22. 별도unstaged는 docs/DAILY_PROGRESS_2026-09-15.md의과거9/15야간후속31줄,기존untracked51개.
- 이번 기록은 이 DAILY_PROGRESS 파일과 필요시Notion pending만 추가한다. 기존staged 문서/STATUS/NEXT_ACTIONS를 다시 편집하지 않는다.
- 시작시Git lock/merge/rebase/cherry-pick marker없음. staging된파일과활성수정가능범위를보존하며 새로운동시변경을발견하면쓰기중단.
- 보안 한정검사: tracked/index235경로,5MiB초과0,JSONL0,선별기존PNG2개. 비밀키·일부토큰패턴검사에서검출파일0(완전보장아님). 위험확장자/인증파일명후보0. results는선별작은JSON/README가추적돼있고전체raw는무시된다.
- .gitignore의results/설치물/환경/비밀파일제외유지. PNG일반확장자·swap은전역제외가없어향후명시적선별필요. 민감값출력/수집/ignore수정없음. 큰원본과개인파일을무조건추가하지않는다.
- 9/14 known-good와현재HEAD는서로다르다. origin/main은로컬참조만조회하며이번원격검증은미수행이다.

## 다음 작업 하나 / Commit 권장 여부
**가장 가까운 행동: staged M3 설계 Markdown10개의 commit/push 직접 승인 여부를 확인한다.** 구현후보는 M3-A 관측/WorldState 오프라인기반이지만 이번승인대기를건너뛰지않는다.
Commit **보류**: 자동승인차단/사용자확인대기. 기존새테스트근거는없고설계문서에는문서검토만적용한다. 추천범위는해당10개Markdown뿐이며raw/unrelated/야간일일기록은섞지않는다. 후보메시지: Refine M3 perception and route-driven lane-change scope. 자동commit/push0.

## Notion 반영
같은날 기존 M2 공식마감 페이지를 조회했다: https://app.notion.com/p/3e25985bbc7d81b1aa7eeba716cefbaf (부모: https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928).
오전M2완료기록을덮어쓰지않고이번야간후속을누적하는대상이다. 반영결과는아래후속에기록한다. 신규중복페이지는생성하지않는다.

### 23:35 KST 반영 확인

- 같은 날짜의 기존 Notion 페이지 끝에 야간 기록을 추가했고, 실제 페이지를 다시 읽어 cutoff 시각·curve 실행 ID·주요 수치·398/398 기존 회귀 기록·M3 미구현·staged 10개 상태가 반영됐음을 확인했다. 페이지 수정 시각은 2026-09-21 23:35:25.231 KST다.
- 오전 M2 완료 기록과 과거 실패 기록은 유지했다. 부모 페이지 변경, 중복 페이지 생성, Notion 반영 대기 파일 생성은 하지 않았다.
- 종료 점검에서 HEAD는 `5510e41623f5b45f8ba08700232763c024642f16`, staged 10개, 기존 unstaged tracked 1개를 그대로 유지했다. untracked는 기존 51개에 이 일일 기록 1개가 추가되어 52개다. 로컬 `origin/main`과 차이는 0/0이며 원격 네트워크 검증은 하지 않았다.
- Git index SHA-256은 시작과 종료 모두 `4DC78E68FE66F1917B90000C095BF81C2496C143DC78576CD71FBF1FACED31A0`으로 동일했다. Git lock 및 진행 중 merge/rebase/cherry-pick 표식은 없었다.
- 이번 자동화에서 변경한 로컬 파일은 이 Markdown 하나다. 코드 수정·새 테스트·CARLA 접속/주행·WSL 기동·staging·commit·push는 모두 0회다.
