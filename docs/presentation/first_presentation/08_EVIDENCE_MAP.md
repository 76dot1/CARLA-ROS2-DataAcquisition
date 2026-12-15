# 발표 주장과 실제 근거 지도

[ACTUAL] 아래 값은 기존 실제 보고서와 Urban의 경량 assessment/서버 receipt를 읽어 대조했다. 오늘 actual·재추론·raw 전역 재분석은 하지 않았다. 원본 result의 `PASS_PENDING_SERVER_EXIT`는 바꾸지 않고 assessment+정상 서버 종료를 결합한 최종 판정을 사용한다.

## 본편에서 기억할 숫자 — 다섯 묶음

| 주장 | 값/단위 | 의미·중요성 | 증명하지 않는 것 | 근거 |
|---|---|---|---|---|
| 지정 회전 완주 | GT yaw 변화 **90.371193°** | 연결 차선으로 진출한 한 번의 좌회전 | 임의 교차로·곡선 앞차 FOLLOW | Urban R8 |
| B 경계 수정 실제 확인 | source5191→control5192, age **.050000000745s** | activation 전 cache가 identity/freshness 검사 후 소비됨 | 0 latency·일반 실시간·미래 frame 사용 | R8 / U2 |
| 정상 B RED 정지 | hold **1.000000015s**, 관측 여유 **1.997490m**, final sensor/GT0 | 정상 STOP_SIGNAL로 기존 정지 기준 충족 | endpoint 정지·일반 exact0 품질 | R8 / U1 |
| 통로·안전·완료 기록 | body corridor min **+.444629m**, collision/control INVALID/ABORT **0/0/0** | 해당 run 허용 통로와 control 계약 | raw 관측 invalid0·모든 환경 안전 | R8 / U1 |
| 정직한 한계 | request20 / GT max **22.040094km/h**, B UNKNOWN **8cycle** | 정확한 속도 상한·색 연속성 미보장 공개 | overshoot 해결·UNKNOWN 없음 | R8 / U1 |

모두 `m3urban-20261002-ego-only-02`의 값이다. 본편에는 반올림해 “90.37° / 0.05s / 약2m / +0.445m / 22.04km/h”로 쓰고 원 단위·정의와 run ID를 각주에 남긴다.

## 단계별 실제 증거와 표현 범위

| 기능·run ID | 대표 값 | 왜 중요한가 | 한계 / 보고서 |
|---|---|---|---|
| M1 final-20260915-N1 / N2-retry1 / N3 | speed MAE .101526/.208881/.151641m/s; 정상3/3 | 제어 기준선 반복 | GT 기반·거의직선 약90m. R1 |
| M1 offset±.5 / ctrlc-02 | 편차2/2, 보완후 실제 중단 PASS | 회복·종료를 정상주행과 별도 검증 | ctrlc-01 FAIL 삭제 금지. R1 |
| M2 제한 주행·m2c6-20260921-sensor-dropout-abort-01 | N0정상3/3·편차2/2, N1세seed3/3; C6 frame25046 loss→ABORT | 센서 자기 상태·안전중단 | C6 runtime ABORTED지만 fault 시험 PASS; 전체 fault 검증 아님. R2 |
| curve-20260921-Town04-N0-02 | yaw27.568035°, lateral RMSE .017424399m | 기존 조향의 완만곡선 actual | no junction·90°가 아님. R3 |
| m3d2-20260927-stopped-lead-04 | normal hold2.850000042s, normal last .038634559m/s | ABORT 없이 앞차 정지 대응 | <=.2m/s 기준 PASS, normal exact0 아님. R4 |
| m3signal-20260929-control-01 | RED margin1.997588m / GREEN 재출발 후 final margin.745649m | RGB RED/GREEN 정상 제어 | 두 시점의 여유를 혼동하지 않음; 2m/s cap. R5 |
| m3combined-20260930-lead-signal-02 (384) | GREEN 보호2s / restart2.165743m; min GTgap2.982772 / final3.266706m | GREEN 해제 후에도 lead 제약 유지 | final sensor.055545 / GT.035078m/s; exact0 아님. R6 |
| m3combined-20260930-red-moving-lead-512-01 | lead506/506, 독립신호제한7sample/.300s, normal REDhold6.20s | 움직이는 lead보다 RED cap이 실제 제한 | partial bbox·과거7289/7153 원본 부재, global512 채택 아님. R7 |
| m3urban-20261002-ego-only-02 | Ahold12.10s→90°→B 정상정지 | 관측·전환·제어의 연속 통합 | ego-only, endpoint NOT_EXERCISED. R8 |

[ACTUAL] GREEN combined의 command647/647/647는 STARTUP4+NORMAL643, Urban은825/825/825로 STARTUP4+비STARTUP821이다. 시도·정상 반환·완료 cycle을 각각 뜻한다. finally brake는 정상 cycle에 합산하지 않는다. GREEN384와 RED512의 서로 다른 source/config 결과를 합쳐 “같은 detector 설정에서 모든 조합”이라고 말하지 않는다.

## Urban 세부 수치 — 질의응답용

| 항목 | 실제 값 | 정의/주의 |
|---|---|---|
| A RED hold | frame4743–4985,243sample,12.100000180s | sample 수×.05가 아닌 첫/끝 timestamp 차이 |
| A retire | frame5012 | 이후 B 관측 시작; 아직 B control 비관련 |
| turn entry/exit | frame5078/5210 | origin 진행기준; B activation은 front bumper 기준이라 더 빠를 수 있음 |
| B static/session | XODR461 / actor44 / group42,43,44 | 해당 세션 identity, 다음 세션 재binding |
| B source | frame5191,time43.79810494929552s,YELLOW | activation과 RED정지의 색을 혼동하지 않음 |
| B source age | .05000000074505806s | simulation clock 차이 |
| monotonic | produced/insertion/consume 각22022.906s | 동일 clock 해상도 값; 비용0 보장 아님 |
| B pre-control | 179cycle에서 B signal cap없음/GREENcount0 | 관측 cache가 제어에 영향0 |
| B pre-observation | initial OUT_OF_VIEW invalid132; first valid source5144 UNKNOWN | control INVALID0과 다른 분모 |
| B control UNKNOWN | 8cycle / SAFETY_STOP | 색 미확정 안전정지; 숨기지 않음 |
| B hold | frame5310–5330,21sample,1.0000000149011612s | 정상 STOP_SIGNAL·최종 signal binding |
| final sensor/GT speed | 0 / 0m/s | 해당 run 실제 관측 |
| sensor/GT max | 22.0193493530 /22.0400940097km/h | request20; OPEN ISSUE |
| corridor minimum | +.44462918045932875m | GT 차체 꼭짓점과 승인 통로 기준; 정지선 여유와 다름 |
| command | 825 attempts /825 returns /825 completed | 정상 반환과 물리 반응은 별도 |
| normal sim/wall | .7997659340865713 | 화면 FPS NOT_MEASURED |
| endpoint | NOT_EXERCISED_B_RED_STOP_COMPLETED | endpoint 잔여~9.310701m; 종점 정지 PASS가 아님 |
| 종료 | owned135–140 absence; 독립 post actor0; serverPID2152 exit0 | 당시 receipt, 현재 PID 의미로 재사용 금지 |

## B boundary: FAIL을 남기는 이유

[ACTUAL] original `m3urban-20261002-ego-only-01`: control frame13919, front progress가 B activation을 넘는 첫 cycle에서 sample missing→ABORT. 마지막13918 RGB 전체 원본이 없어 “당시 미리 봤으면 어떤 색이었을지”는 실제 검증할 수 없다.13919의 나중 저장 YELLOW를13918 관측으로 소급하지 않는다.

[CODE][OFFLINE] 수정은 A retire 후 B 관측/cache를 먼저 허용하되, activation 전에는 cap·GREENcount 영향0으로 두는 것이다. identity/age/future/missing 계약과 policy를 완화하지 않았다. 당시 핵심28 PASS/지도 의존1 SKIP였으며 오늘 재수행하지 않았다.

[ACTUAL] corrected02:

| control frame | front_s m | cache source | source time s | control relevance | 실제 결과 |
|---|---:|---:|---:|---|---|
|5190|82.881815425|5189|43.698104947805405|None|TURN, B cap없음|
|5191|83.022511230|5190|43.74810494855046|None|YELLOW cache, B cap없음|
|5192|83.163236131|5191|43.79810494929552|461|fresh YELLOW 소비, missing 아님|
|5193|83.303703415|5192|43.84810495004058|461|계속 정상 제어|

activation 위치83.139991892m.5192에서 signal cap8.741492m/s보다 curvature cap2.847207m/s가 작아 TURN이 유지됐다. 뒤의 RED STOP_SIGNAL 정상정지까지 확인한 것이 최종 근거다. 단지 “메서드 호출 성공”만으로 PASS한 것이 아니다.

## 보고서와 로컬 원본 링크

| ID | versioned/경량 보고서 | 원본 또는 경량 평가 경로 |
|---|---|---|
| R1 | [M1 최종](../../M1_FINAL_VALIDATION_2026-09-15.md) | [발표 evidence index](../../evidence/m1-final-2026-09-15/index.html) |
| R2 | [M2 완료](../../M2_COMPLETE_2026-09-21.md) | 보고서의 N0/N1/C6 개별 run 참조 |
| R3 | [Town04 mild curve](../../CURVE_SMOKE_RETRY_2026-09-21.md) | 보고서의 curve-20260921-Town04-N0-02 receipt |
| R4 | [D2 no-catch-up](../../M3_D2_NO_CATCH_UP_2026-09-27.md) | [경량 assessment](../../M3_D2_NO_CATCH_UP_ASSESSMENT_2026-09-27.json) |
| R5 | [Signal checkpoint](../../M3_SIGNAL_CHECKPOINT_2026-09-29.md) | [assessment](../../M3_SIGNAL_CONTROL_ASSESSMENT_2026-09-29.json) |
| R6 | [Combined checkpoint](../../M3_COMBINED_CHECKPOINT_2026-09-30.md) | [corrected assessment](../../M3_COMBINED_CORRECTED_ASSESSMENT_2026-09-30.json) |
| R7 | [RED512 checkpoint](../../M3_RED512_CHECKPOINT_2026-10-01.md), [actual 보고](../../M3_COMBINED_RED_512_2026-09-30.md) | [로컬 run](../../../results/m3/m3combined-20260930-red-moving-lead-512-01/) |
| R8 | [Urban corrected actual](../../M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md), [원본 boundary 보고](../../M3_URBAN_B_BOUNDARY_2026-10-02.md) | [로컬 run](../../../results/m3/m3urban-20261002-ego-only-02/) |
| U1 | [최종 assessment](../../../results/m3/m3urban-20261002-ego-only-02-checks/assessment.json) | 수치·판정, 원본 result 보존 |
| U2 | [B 경계 rows](../../../results/m3/m3urban-20261002-ego-only-02-checks/b-activation-cycles.json) | frame5188–5196 control 기록 |
| U3 | [source manifest](../../../results/m3/m3urban-20261002-ego-only-02-checks/source-manifest.json), [invocation](../../../results/m3/m3urban-20261002-ego-only-02-checks/invocation.json) | actual 실행과 Git 기준점 대응 |
| U4 | [server receipt](../../../results/m3/m3urban-20261002-ego-only-02-server/server-observation.json), [정상 종료](../../../results/m3/m3urban-20261002-ego-only-02-checks/server-close.json) | actual server ExitCode0과 ports 확인; 서로 다른 receipt 필드 구분 |

로컬 results 링크는 GitHub에서 열리지 않을 수 있다. 코드·설정·경량 보고서만 Git 저장, 원본은 로컬 보존이라는 역할에 맞는 구조다. 발표 공유본에는 raw 전체를 복사하지 않고 필요한 도표·대표 이미지의 출처와 한계를 붙인다. 이번에는 시각자료를 새로 가공하지 않았다.
