# 최신 오프라인 진단 — D2 completed-result handoff

**D2 critical-path ordering fix offline verified; actual revalidation NOT_RUN.** 1628 결과는 다음 tick1630 시작28.082ms 전에 이미 완성됐지만 기존 runner는 tick/수집 후에만 관측을 조립했다. 316.517ms는 생성→assembly 시작 구간이며 단일 lock/IO 원인은 미확정이다. FOLLOW cycle 입구에 완료 결과 poll을 추가하고 기존 제어 전 poll도 유지했다. timestamp/source/freshness0.25s 불변. 신규2/관련96/M3 677PASS. run01 FAIL(float경계+delay)/run02 FAIL(6tick실제지연)/sustainedFOLLOW PASS 유지. Checkpoint faab0df push 완료, 새 순서 수정은 미commit. [진단](docs/M3_D2_CRITICAL_PATH_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 실제 결과 — corrected D2 실제 지연으로 안전 중단

**M3-D2 CORRECTED SENSOR-BASED STOPPED-LEAD RESPONSE FAIL / runtime ABORTED.** Corrected actual1회 `m3d2-20260923-stopped-lead-02`. Frame1633/source1628 age0.250000003725s는허용됐고,1634의6ticks/0.300000004470s는정상INVALID→ABORT. RGB1630 arrival287.333ms,다음결과는abort보다5.846ms늦어실제pipeline지연이다. FOLLOW123/CRUISE87,정상lead/ego정지NOT_REACHED;ABORT후stop hold1s/collision0/GTfallback0/cleanup복원actor0/serverexit0. Original60hash보존. Freshness checkpointbf15cfd push완료,관련94/Windows1073PASS. 추가완화·재시도없음. SustainedFOLLOW PASS유지,stopped-leadNOT_VERIFIED/M2 COMPLETE. [보고서](docs/M3_D2_CORRECTED_STOPPED_LEAD_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 오프라인 결과 — D2 freshness 경계

**D2 freshness boundary offline correction verified.** Frame3226→3231은5ticks이고age0.250000003725s는5×float32(0.05)다. 기존inclusive0.25s 경계의수치구현문제를국소수정했다. 단RGB3227 arrival186.8ms/ingress지연 및3228추론58.7ms도실측되어순수FLOAT_BOUNDARY로단정하지않는다. Timestamp기준/약3.725ns표현오차만허용,0.30s완화없음. 신규포함관련19/M3 674PASS,원60hash불변. OriginalD2FAIL/ABORTED·stopped-leadNOT_VERIFIED·sustainedFOLLOW PASS유지. CARLA/commit/push/Notion0. [진단](docs/M3_D2_FRESHNESS_DIAGNOSIS_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 실제 결과 — M3-D2 stopped-lead response

**M3-D2 SENSOR-BASED STOPPED-LEAD RESPONSE FAIL / runtime ABORTED.** Actual1회 m3d2-20260923-stopped-lead-01. Lead 감속 중 window+10.650s/frame3231에서 frame3226 관측age0.250000003725s가 기존0.25s를 초과해 INVALID→ABORT. Target4.795→2.606m/s/ego4.423→2.031m/s 감속은 확인했으나 lead정지 및 정상FOLLOW정지는 미완료다. Final/minGTgap6.295465/6.285480m,collision0,ABORTbrake1/stop hold1s,drain/cleanup/복원actor0/serverexit0. 새로운gain/threshold조정·재시도없음. [원인·원본·수치](docs/M3_D2_STOPPED_LEAD_2026-09-23.md).

Sustained FOLLOW는 승인된 actual PASS로 유지한다. 현재ODD lead detection verified, gap/relative speed Shadow verified, sensor-only observation 및 CRUISE→FOLLOW/sustained actual verified; production car-following NOT_VERIFIED. Undershoot/여러seed반복은M5로유보. Sustained checkpoint a079634 push완료;D2새변경미commit. Lead-vehicle 전체1차완료는 아직 보류, M2 COMPLETE 유지.

---
아래는 이전 기록이다.

# 최신 실제 결과 — M3-D sustained FOLLOW

**M3-D SUSTAINED SENSOR-BASED FOLLOW PASS.** Actual1회, requested gap10m/실제9.997271m, observation10.000000149s. CRUISE82/FOLLOW115/startupwait3; 최장 연속FOLLOW109주기/5.400000080s. Validlead99/99, age최대0.15s<0.25s, stale/INVALID/GTfallback/collision0. 최소GTgap9.586026m, target4.429180–5.555556m/s. Stop/drain/cleanup/settings-weather-spectator복원/actor0/serverexit0. 신규·관련13/Windows전체1062PASS. 기존Behavior/Controller/Perception 불변; first-run checkpoint55aa525 push완료. 이번시나리오·결과 미commit.

FOLLOW의 M3 1차 통합 완료로 처리 가능; **production car-following NOT_VERIFIED**. Sustained구간 undershoot최대1.409238m/s를 숨기지 않는다. 반복seed검증은M5로유보. M2 COMPLETE/M3전체미완료. [보고서](docs/M3_D_SUSTAINED_FOLLOW_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 실제 결과 — M3-D first FOLLOW

**M3-D FIRST SENSOR-BASED FOLLOW CLOSED-LOOP PASS.** Actual1회8초,CRUISE120→FOLLOW37cycles(frame6152/elapsed6.15s),validlead79/79,controlvalid157+startupwait3,stale/invalid/collision0. 기존Behavior/Controller불변,target5.5556→4.9144m/s,egoFOLLOW시작5.1608→마지막4.4198m/s. 정지포함minGTgap10.209499m,stop/drain/cleanup복원actor0/serverexit0. 신규9/전체1058PASS,원B4G두run126hash불변. B4Gcheckpoint e2cbbd7 push완료;M3-D미commit. FOLLOW37주기/undershoot관측으로production/장기안정성미검증. [보고서](docs/M3_D_FIRST_FOLLOW_2026-09-23.md).

---
아래는 이전기록이다.

# 최신 실제 결과 — B4G corrected Shadow

**M3-B4G CORRECTED SENSOR-ONLY LEAD OBSERVATION SHADOW PASS.** Support6만runtime추가,actual1회8초/valid79/absence0/invalid0. GapMAE0.027588/RMSE0.036261/P950.071404/max0.139268m,relativeMAE0.033143m/s,maxgapjump0.530523m. 355candidate reject/GT overlap79;collision0/cleanup복원actor0/serverexit0. 관련651PASS,original63hash보존. Temporary support6 actual1회/production NOT_VERIFIED/FOLLOW NOT_RUN. Local checkpoint0068794;push자동승인차단/새변경미commit. [보고서](docs/M3_B4G_CORRECTED_SENSOR_ONLY_LEAD_2026-09-23.md).

---
아래는 이전 기록이다.

# 최신 오프라인 결과 — B4G minimum support 추천

**Temporary Shadow minimum Radar support = 6 (offline recommendation).** Baseline/≥2~6만저장79frame재생. ≥6은validlead79/absence0/overlap79유지,frame7289오차−3.832208→+0.017353m. GapMAE0.028157/RMSE0.039953/P950.066222/max0.210600m. Frame7153은lanefilter없이기존정상선택유지. 신규7포함관련135PASS,original63hash불변. Gate는analysisutility에만존재/runtime미연결/correctedactual NOT_RUN/production NOT_VERIFIED. Duplicate suppression 및point-level lane relevance는insufficient로runtime미적용. OriginalB4GFAIL/M2 COMPLETE/B4F PASS유지.

[분포·2~6비교·추천한계](docs/M3_B4G_MIN_SUPPORT_2026-09-23.md).

---
아래는 이전 분석 기록이다.

# 최신 오프라인 결과 — B4G point-level lane relevance

**point-level lane relevance insufficient.** 기존lane폭4m/±2m와sensorEgoState/Route projection만재사용한79frame비교. Frame7289 nearhit의route offset−0.763361m는corridor내부여서유지되고far-tail만제거돼P10오차−3.832208→−4.579127m로악화. Frame7153에도새6.435956m오차발생. Filter MAE0.165463/RMSE0.889480m,correctedselector미선정/actual준비보류. 신규5포함관련133PASS,original63hash불변,production/CARLA/inference/commitpush0. Duplicate suppression=rejected as fix. Original B4G FAIL/M2 COMPLETE/B4F PASS유지.

[점별5+15표·79frame비교](docs/M3_B4G_POINT_LANE_REPLAY_2026-09-23.md).

---
아래는 이전 분석 기록이다.

# 최신 오프라인 결과 — B4G duplicate suppression 비교

**Duplicate suppression 0.3/0.5/0.7 replay 완료; 유효한 corrected selector 미선정.** 저장79frame baseline 전체selection동일 재현. 문제candidate10과GT-bestcandidate1의bbox IoU0.047401, 다른모든candidate와도max0.080552여서세threshold모두문제후보유지. Gap maxerror3.832208m해소실패,corrected actual준비보류. 신규8/관련275PASS,productionselector/P10/median변경0,CARLA/inference0. OriginalB4GFAIL/인프라20/20PASS/원run63hash보존. Temporary corrected selector=INSUFFICIENT_EVIDENCE, production=NOT_VERIFIED. M2 COMPLETE/B4F PASS유지.

[79frame비교·원인·범위](docs/M3_B4G_DUPLICATE_REPLAY_2026-09-23.md).

---
아래는 이전 실제 실행 기록이다.

# 최신 실제 결과 — M3-B4G sensor-only lead Shadow

**M3-B4G SENSOR-ONLY LEAD OBSERVATION SHADOW FAIL.** Actual1회/8.000000119s/79 same-frame, valid lead79/absence0/invalid0. GT bbox overlap79/79이지만 frame7289의 혼합 Radar 지지 후보 선택으로 gap max error3.832208m/maxjump3.951513m; 안정적인 lead 선택 PASS 아님. Gap MAE0.075827/RMSE0.432960m, relative-speed MAE0.033145m/s. Runtime infrastructure20/20·collision/INVALID/fallback0·stop/drain/cleanup/restoration/postactor0/serverexit0은 PASS이며 원본 status를 덮어쓰지 않았다. 신규15/관련267/WindowsWSL1011 PASS. B4Fcheckpoint f6165c7 push완료; B4G미commit/staged0. Production estimators NOT_VERIFIED / FOLLOW NOT_RUN. M2 COMPLETE 및 curve1회PASS 유지.

[실패 frame·수치·GT 격리·원본 보존](docs/M3_B4G_SENSOR_ONLY_LEAD_2026-09-23.md).

---
아래는 이전 단계 기록이다.

# 최신 실제 결과 — M3-B4F gap + relative-speed Shadow

**M3-B4F ACTUAL GAP + RELATIVE-SPEED SHADOW PASS.** Actual1회/8.000000119s/79 Camera=Radar=exact GT. P10 gap MAE0.027558/RMSE0.033897/P950.064769/max0.114139m; median relative-speed MAE0.033151/RMSE0.052912/P950.104473/max0.207109m/s, 부호79/79. Same-frame ego/lead GT velocity 벡터 평가 전용 기록. Collision/INVALID/GTfallback0, Sensor/GTstop1.000000015/1.050000016s, drain/cleanup/restoration/postactor0/serverexit0 PASS. 신규9/관련252/WindowsWSL996 PASS. B4Echeckpoint2a58354 push완료; B4F미commit. Production추정기NOT_VERIFIED/FOLLOW NOT_RUN, M2 COMPLETE유지.

[전체 결과·세션·범위](docs/M3_B4F_ACTUAL_GAP_RELATIVE_SPEED_2026-09-23.md).

---
아래는 이전 단계 기록이다.

# 최신 상태 — M3-B4E relative-speed offline 검증

**M3-B4E minimal relative-speed interpretation offline validation PASS.** 저장 B4D corrected 79 frame만 분석. Temporary gap=P10 유지; temporary relative-speed=eligible bbox raw radial velocity median. Scalar proxy MAE0.033187/RMSE0.052929/P950.104485/max0.207110m/s, 부호79/79. 실제 순간 GT velocity vector 미저장: scalar proxy와 position-derived interval reference를 분리했으며 production=NOT_VERIFIED/actual relative-speed Shadow=NOT_RUN. 신규11/관련243 PASS(exit0), CARLA/inference/Notion0. B4D checkpoint17e3307 main push 완료, B4E미commit.

[수치·GT 한계·원본 보존](docs/M3_B4E_RELATIVE_SPEED_2026-09-23.md).

---
아래는 이전 단계 기록으로 보존한다.

# 최신 실제 결과 — B4D corrected gap Shadow (2026-09-23)

**M3-B4D CORRECTED ACTUAL GAP SHADOW PASS.** 새6m/s speed guard만제거(다른숫자교체없음),동일ego20/lead15조건actual1회8.000000119s완료. Processed79/GT79/Radar79/네후보79유효. Gapinitial29.997273→final26.182461m,min26.182461/max33.373403m. Collision/INVALID/GTfallback0,Sensor/GTstop1.000000015/1.050000016s,drain/cleanup/restoration/postactor0/serverexit0PASS.

Minimum은frame9030에서−0.772536m과소추정/maxjump1.201775m으로채택보류. **Temporary Shadow 추천=P10 longitudinal clearance**(MAE0.027550/RMSE0.033880/P950.064769/max0.114139m),production=NOT_VERIFIED. 같은run평가용GT-bestbbox기준이며제어/leadselection연결없음. Originalgap-01FAIL/ABORTED/45frame기록62개hash보존. 관련102/WindowsWSL976PASS,이번수정3source파일만,미commit/staged0/Notion0. [전체비교·근거](docs/M3_B4D_CORRECTED_GAP_2026-09-23.md).

---
아래는최초FAIL및이전상태로보존한다.

# 최신 실제 결과 — M3-B4D gap Shadow (2026-09-23)

**M3-B4D ACTUAL GAP SHADOW FAIL / runtime ABORTED / actual1회.** 이번에추가한ego>6m/s safety supervisor가4.600000069s/frame15701에서6.028863942m/s를감지해중단. 당시gap30.255255m/collision0/INVALID0/association정상으로gap부족실패가아니다. 기존B4B성공run도max6.109467m/s였으므로기존과도응답을고려하지못한이번harness준비조건오류다. 기준수정·재주행없음.

Same-frameGT/association45/45확보. 부분minimumMAE0.019951/RMSE0.025612/P950.052585/max0.078689m이나30m이상거리만확보되어temporary=INSUFFICIENT_EVIDENCE/production=NOT_VERIFIED. Cleanup/restoration/independentactor0/serverexit0PASS; 실제1s정지유지는미검증. 신규8포함관련102/Windows·WSL976PASS. B4Ccheckpoint2852c7bpush완료;B4D변경미commit/staged0. M2 COMPLETE/B4B PASS유지. [보고서](docs/M3_B4D_ACTUAL_GAP_2026-09-23.md).

---
아래는B4D실행전기록이다.

# 최신 상태 — M3-B4C minimal gap offline calibration (2026-09-23)

**INSUFFICIENT_EVIDENCE — same-frame GT gap 0/79, temporary estimator 미선정.** 기존79frame의 min/P10/P25/median clearance는79/79 계산 가능하나 lead 3D GT가 저장되지 않아 정확도 bias/MAE/RMSE/P95/max는 미측정이다. Initial29.997m를79frame GT로 재사용하지 않았다. UNIQUE-only1/79. 계산 기반 신규18/M3관련570/Windows·WSL각968 PASS(exit0). Actual CARLA/새 inference0. [결과와 누락 근거](docs/M3_B4C_GAP_CALIBRATION_2026-09-23.md).

B4B checkpoint `2f5faef37a4fa2067418d92bc0d04d95b5f57146` push완료. B4B actual association PASS 유지; B4B57/B3B4원본55/unrelated53 hash불변. B4C 미commit/미push/staged0. M2 COMPLETE/curve1회PASS 유지. Actual gap Shadow 및 production gap estimator 미검증.

---
아래는 B4C 분석 전 기록이며 미commit/다음 행동 표현은 당시 상태다.

# 최신 실제 결과 — M3-B4B Radar-camera association (2026-09-23)

**M3-B4B ACTUAL RADAR-CAMERA ASSOCIATION SHADOW PASS.** Actual1회 / processed79 / same-frame Radar79 / missing0. GT-visible79 중 best positive-IoU candidate79개 모두 Radar evidence 있음(79/79); IoU≥0.5의73frame도73/73. 단 lead-matched bbox 내부824point 중822ambiguous/2unique로, production identity/gap/relative speed 정확도 검증은 아니다. Candidate0.10/raw0.05 유지.

B4A checkpoint `85c79796380bb689a85e595e5d1d99f2b9ae2ba9` push/localremote일치. 신규시험0, 기존950 Windows/WSL sourcehash일치. Runtime18/18 PASS/exit0; INITIALIZING1/READY191/INVALID0/GTfallback0/collision0. Sensor/GT stop1.000000015/1.050000016s. Front/detector drain·새livecleanup exactowned8개absence·restoration·independentactor0·serverexit0. 원run57/기존B3B4원본55/unrelated53hash불변. M2 COMPLETE/curve1회PASS 유지. [수치·해석·overlay](docs/M3_B4B_ACTUAL_ASSOCIATION_2026-09-23.md). 이번결과미commit/미push/Notion0.


---
아래는 B4B 이전 기록이다.

# 최신 상태 — M3-B4A minimal association (2026-09-23)

**M3-B4A minimal Radar-camera association offline foundation PASS. Actual Radar-camera association Shadow = NOT_RUN.** Same-frame / polar→Cartesian / 정적 Radar→Camera 투영 / bbox 내부·겹침 AMBIGUOUS / bounded Radar64frame / B2D 원 startup eligibility 보존을 구현했다. Association 입력만 confidence0.10, detector raw0.05 유지. 기존 runner의 선택형 `--association` 및 final drain 로그 연결까지 mock 검증했다.

신규36/M3관련552/Windows·WSL각950 PASS(exit0). GT 독립성 추가 fixture의 session 이름 차이 실패1개를 테스트에서 수정했고 최초 실패 로그를 보존했다. B3B4 원본55/unrelated53 hash 불변. M2 COMPLETE/curve1회PASS 유지. gap/상대속도/clustering/Behavior/과거 replay 없음. 미commit/미push/staged0, CARLA/API0. [최소 구현·검증·다음 actual 연결](docs/M3_B4A_MINIMAL_ASSOCIATION_2026-09-23.md).


---
아래는 B4A 이전 기록이다.

# 승인된 B3B4 상태 / B3B5 offline analysis 진입 (2026-09-23)

- Original B3B4 runtime/overall verdict = **FAIL** (internal window state COMPLETED_WINDOW와 구분).
- Corrected cleanup re-audit = **PASS**.
- B3B4 infrastructure verdict = **CORRECTED PASS**.
- Positive vehicle detection observed = **YES**, visible processed79/79.
- New cleanup verifier actual CARLA validation = **NOT_RUN**.
- Production detector accuracy = **NOT_VERIFIED**.

B3B4 구현+cleanup 보완 코드/tests11개 checkpoint `3b72885323d6d558e08b4e09e7d0f566c648479a` push 완료. 원본FAIL/report/manifest/evidence55개와 unrelated53개는 보존한다. 다음 승인 범위는 저장된79frame/4795candidate의 B3B5 confidence·unmatched candidate 분석이며, CARLA/새 inference/production threshold 적용은 하지 않는다.

---
아래는 checkpoint 이전 기록이다.

# 최신 해석 — M3-B3B4 cleanup corrected offline re-audit (2026-09-23 KST)

**Original overall FAIL preserved; corrected cleanup / infrastructure re-audit PASS.** 원본 `m3b3b4-20260923-single-lead-01` 55/55 hash 불변. 독립 post enumeration의 owned8개/잔존0, detector·sensor drain, intentional stop, collision0, restoration/server exit0를 재확인했다. lead139/child140 destroy bool은 원본에 직접 저장되지 않아 당시 실행 source/error log에 근거한 추론임을 명시한다.

새 cleanup은 action과 world enumeration을 분리하고 독립 post도 요구한다. 신규30/M3관련483/lifecycle134/Windows·WSL각881 PASS, corrected audit25/25 PASS(exit0). **새 live cleanup verification actual CARLA = NOT_RUN**, 이번 API/재주행0. Actual positive detector79/79 관측은 유지하되 후보4795개의 FP/threshold 및 production accuracy는 미검증이다. 원본FAIL 보고서/JSON은 덮어쓰지 않았다. [상세·한계·증거](docs/M3_B3B4_CLEANUP_REAUDIT_2026-09-23.md).

M2 COMPLETE / curve1회PASS 유지. 새 변경 미commit/미push, staged0, unrelated 보존.

---
아래는 원본 실행 당시 FAIL 기록이며 그대로 보존한다.

# 최신 실제 결과 — M3-B3B4 single-lead detector Shadow (2026-09-23 KST)

**M3-B3B4 SINGLE-LEAD DETECTOR SHADOW FAIL. Positive vehicle detection observed = YES.** Actual1회, warmup10회와8.000000119s 관측/안전정지 완료. RGB/Radar 각222frame 정상수신, window159RGB /eligible79/processed79/superseded0/failure0. GT VISIBLE79/positive79. INITIALIZING1/READY191/INVALID0/GTfallback0/collision0. 정확도/production confidence·IoU PASS는 아니다.

전체FAIL 직접 조건은 신규lead cleanup 확인의 `get_actor(id) is None` 결과(`lead_absent=false`)다. 기존 actor cleanup·Front/detector drain·settings/weather/view restoration은PASS, 별도SessionObserver는Town02/async/null/rendered/actor0을 실제확인했다. CARLA0.9.16의actor-description cache를 생존검사로 오해한 경로가 source-supported 원인후보다. 원본FAIL을 바꾸거나 actual재시도/수정하지 않았다. 전용PID25676 정상종료exit0/port0.

신규40/관련453/Windows·WSL전체각851 PASS 후 한 번만 실행. Perception venv에carla0.9.16만추가/project venv불변. B3B3문서 `b86c42c9b29c28dbc118e922e64d64e65321829f` commit/push완료; B3B4코드·결과미commit/staged0. M2 COMPLETE/curve1회PASS 유지. [사전기준·실행수치·실패분석](docs/M3_B3B4_SINGLE_LEAD_SHADOW_2026-09-23.md).

---
아래는 B3B4 전 설계 상태로 보존한다.

# 최신 설계 — M3-B3B3 single-lead Shadow runner preflight (2026-09-23 KST)

**설계 정리 완료; unified environment import preflight BLOCKED: perception venv에 carla 미설치. Actual single-lead vehicle detection Shadow = NOT_RUN.** 동일 source의 프로젝트/torch/torchvision/rfdetr import 및 CUDA 가시성은 확인했고, 추가 의존성은 carla0.9.16 한 개로 좁혔다. 설치/모델 생성·추론/CARLA/API/새테스트0. A안 단일process, exact lead allowlist, actual static RGB warm-up10회, GT2D projection/동일frame평가, bounded 결과저장/종료를 설계했으며 아직 미구현이다.

기존90m Route를 사용하는 첫 detector 관측은 lead가 road12 끝까지 진행하는 문제를 피하도록8초 window를 추천한다. 90m 완주나 FOLLOW 검증이 아니며 실행 전 사용자 검토 대상이다. B3B2 코드 `7fb7622c7c62592535db74b6be58f6d8fea29f99`, 문서 `aa0ad72c8335a7c5beba28bcd30a1910f090c8c3` commit/push 완료, 기존41/446/Windows·WSL811 PASS sourcehash일치. 새 B3B3 문서는 미commit/미push. [설계·환경·시나리오 제약](docs/M3_B3B3_SINGLE_LEAD_SHADOW_RUNNER_PREFLIGHT_2026-09-23.md).

---
아래 B3B2 미commit 표현은 당시 기록이다.

# 최신 구현 — M3-B3B2 detector scheduler offline foundation (2026-09-23 KST)

**M3-B3B2 detector scheduling/latest-frame offline foundation PASS. Actual single-lead vehicle detection Shadow = NOT_RUN.** Camera every-frame20Hz는 그대로 두고 armed measurement frame 기준 stride2의 nominal10Hz eligibility, 단일 비동기 worker와 pending1개 latest-frame 교체, 원 frame/time 보존, bounded 결과/진단, warm-up 분리 및 제한시간 shutdown/seal을 구현했다. 실제 adapter 연결·association·production confidence 확정은 하지 않았다.

신규41/41, 관련446/446, Windows Python3.12.14·WSL Ubuntu22.04.5/Python3.10.12 전체각811/811 PASS(exit0). fake backend 오프라인 검증이며 actual CARLA 동시 처리율을 증명하지 않는다. B1은 pairing 후 payload를 제거하므로 향후 Radar frame F association에는 별도 bounded retention이 필요하다. 첫 actual 환경은 perception venv runner+worker(A안)를 추천하며 아직 설치·연결하지 않았다.

B3B1 코드 `d2de46fed046038d8f6764b45b837841968c0cd8`, 문서 `4360cfed610404f036d38c0fb0bf0bbd6e23ec87` commit/push 완료. 새 B3B2는 미commit/미push·staged0. M2 COMPLETE/curve1회PASS/B2B raw actualPASS 유지. 이번 CARLA/API/모델다운로드/실제추론/Notion0. [정책·테스트·환경 비교](docs/M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md).

---
아래 B3B1 미commit 및 scheduler 미구현 표현은 당시 상태다.

# 최신 검증 — M3-B3B1 RF-DETR Nano offline benchmark (측정 2026-09-22 / 기록 09-23 KST)

**RF-DETR Nano offline inference benchmark PASS. CARLA vehicle detection accuracy NOT_VERIFIED.** 별도 WSL Python3.10.12 venv에 rfdetr1.10.1/torch2.10.0+cu128/vision0.25.0+cu128를 설치하고 공식Nano weight1개를 검증했다. RTX4060Ti CUDA:0 FP32 actual inference, 기존 empty-road BGRA22/22장→B3A conversion PASS, 총105calls/exception0. 실제 input384×384, bbox원1280×720/frame/time보존. CARLA/API/new scene/Behavior/Notion0.

신규22/관련424/Windows·WSL전체각770/770 PASS(exit0). 22장×2 steady 전체 평균24.200/P95 50.042/max58.044ms, 최초1517.785ms, peak allocated160.441MiB/reserved186MiB. collection threshold0.05에서 차량후보253개와 배경 오탐 확인; production confidence NOT_DEFINED. CARLA 동시 VRAM/20Hz 성능·positive detection accuracy는 미검증이며 production detector 확정은 아니다.

B3B0 Markdown4개 checkpoint `9e939361c2600a5ec62b5c5f68dcb450ed61ebf1` commit/push 완료. B3B1 코드/통합script/테스트/기록은 미commit·미push·staged0. 기존source114/unrelated53/과거B2Bevidence74개 hash불변, 기존 project venv freeze불변. M2 COMPLETE/curve1회PASS/B2B raw actualPASS 유지. [환경·수치·최초 보조 실패·오탐·한계](docs/M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md).

---
아래 B3A 및 이전 NOT_RUN/미commit 문구는 당시 기록이다. B3A checkpoint는 코드107c1c8b071dfb6d909d6f6fa07a23d7df53d902 / 문서9d4c932a68dd5fda717ce48949de930c3df25de1로 보존됐다.

# 최신 구현 — M3-B3A Front RGB 2D 차량 후보 인터페이스 (2026-09-22)

**M3-B3A Front RGB vehicle-candidate detection interface offline foundation PASS.** 기존 Camera raw 계약을 재사용하고 immutable BGRA→별도 RGB/BGR, 원영상 bbox/identity/frame/time, 명시적 class/confidence, SUCCESS/FAILURE와 정상 후보0 구분을 구현했다. fake backend 신규55/관련369/Windows·WSL전체각748/748 PASS(exit0). 저장된 실제BGRA22개는 shape/channel/hash만 확인했으며 detector를 호출하지 않았다.

**Actual vehicle detector inference = NOT_IMPLEMENTED / NOT_RUN.** 실제 성능/association/gap/speed/Behavior/live 연결은 미검증이다. Actual Radar longitudinal relative-speed accuracy=NOT_VERIFIED, B2D offline PASS/B2B actual raw PASS/M2 COMPLETE/curve1회PASS 유지.

B2D 코드 `f970486a0a1b044b86ba4b1d09960417d47134ce`, 문서 `66d818b76a3ba6d5eb150446f1b44d636aaf2737` commit/push 완료. B3A는 미commit/미push·staged0, 이번CARLA/API/모델설치·다운로드/Notion0. [계약·검증·한계](docs/M3_B3A_VEHICLE_DETECTION_INTERFACE_OFFLINE_2026-09-22.md).

---
아래는 B2D 최초 보고 당시의 기록이며 미commit 표현은 당시 상태다.

# 최신 구현 — M3-B2D Radar startup validity 오프라인 기반 (2026-09-22)

**M3-B2D Radar startup velocity validity offline foundation PASS.** 기존 raw packet/finite velocity/geometry 유효성과 startup-derived eligibility를 분리했다. 같은 session·sensor·config에서 더 작은 frame/time의 accepted Radar measurement가 없으면 STARTUP_NO_PREDECESSOR로 파생 관측을 보류한다. 첫 raw packet 삭제·clamp 없음, 늦은 RGB pairing에도 원래 판정을 유지하고 재생성 시 새 instance로 초기화한다.

신규39/관련330/Windows Python3.12.14·WSL Ubuntu22.04.5/Python3.10.12 전체각693/693 PASS(exit0). 실제 원본457 Radar packet replay에서 첫1개 보류/후속456개 eligible, raw 판정·값 불변. **Actual Radar longitudinal relative-speed accuracy = NOT_VERIFIED.** live ingress 연결/실제 B2D 통합은 NOT_RUN이며 Perception/association/Behavior 미구현이다. 기존 B2B actual raw PASS/M2 COMPLETE/curve1회PASS 유지.

B2C 문서 checkpoint `b961e3ab20c5e5eeb4d5316db317415afc82e3f1` commit/push 완료. 이후 B2D는 미commit/미push·staged0, 이번 CARLA/API/actor0·Notion0. [규칙·검증·한계](docs/M3_B2D_RADAR_STARTUP_VALIDITY_2026-09-22.md).

---
아래는 B2C 분석 당시의 기록이며 미구현/미commit 표현은 당시 상태다.

# 최신 분석 — M3-B2C Radar startup velocity 의미 검토 (2026-09-22)

**M3-B2B ACTUAL RAW SENSOR BRING-UP PASS 유지. M3-B2C Radar startup velocity semantics reviewed offline; root cause unconfirmed.** 성공 기록4개는 `7babf32245993e134a3ca314052c2cbeadace02b`로 commit/push했다. 기존457 Radar packet/19,606detections 분석에서 수천 m/s는 frame13461/time18.691299077123404s의 첫40개에만 존재한다. 이후456packet 범위 -6.127133~0.000980m/s. 정지GNSS/phase와 공식 위치차분 구현은 startup transient 가설을 지지하지만 Radar measurement transform/서버 PrevLocation 미기록으로 원인 확정 불가.

Raw 필터/값변경/추가actual/API/WSL/새테스트/Perception 구현 없음. Velocity만 startup validity를 분리하는 방향은 **제안**이며 미구현이다. 이번 분석 문서/파생자료는 미commit/미push. M2 COMPLETE/curve1회PASS 유지. [B2C 분석·분포·근거](docs/M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md).

---
아래는 B2B 성공 당시의 기록이다.

# 최신 실제 검증 — M3-B2B raw Shadow bring-up PASS (2026-09-22)

사용자 승인 후 성공 run의 경량 보고/상태만 `Record M3-B2B actual raw sensor bring-up` checkpoint로 보존한다. 아래 미commit 표현은 최초 보고 당시 상태다. 다음 단계는 원본만 읽는 M3-B2C Radar startup velocity 의미 분석이며 구현/실제 재실행은 포함하지 않는다.

**M3-B2B ACTUAL RAW SENSOR BRING-UP PASS. Actual Front RGB/Radar raw Shadow collection verified.** `m3b2b-20260922-front-empty-geometry-03` 실제1회에서 Camera view/ego sensor control426cycles,Front각457accepted/457pairs/19,606Radar detections/정상FINAL을 검증했다. raw depth>60m303개 모두 forward range검사PASS,reject0. BGRA22개81,100,800bytes 집계일치/cleanup·독립Town02 async/null/rendered/actor0 복원/전용serverexit0. 두 과거BLOCKED 원본 유지.

Radar 계약 코드 `7c9e76faa6cd350c0677f6fa9add6124373bc76c`, 문서 `e445899367b7bfcbbf70b809bdb7e4ac455a4e3e` push 완료. 기존654 PASS sourcehash일치 확인, 이번 suite재실행 없음. 새 actual결과 미commit/미push. 첫 Radar packet velocity 과도값은 원본 보존·원인미확정으로 별도 기록한다. detector/신호인지/association/gap/longitudinal relative speed/환경센서Behavior는 미검증이며 이번 PASS로 확대하지 않는다. M2 COMPLETE/curve1회PASS 유지. [실제 수집 결과](docs/M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md).

---
아래는 actual 재검증 전의 기록이다.

# 최신 오프라인 보완 — M3-B2B-V Radar depth 계약 (2026-09-22)

**M3-B2B Radar depth validation contract corrected and offline verified.** CARLA0.9.16의 radial depth와 forward range를 구분하여 전방 성분 상한 검사로 수정했다. actual tuple regression 포함 신규23/관련307/Windows·WSL전체각654/654 PASS(exit0). 진단/PARTIAL/cleanup 경로 및 제어·측위·경로·센서 사양 변경 없음.

**Actual Front RGB/Radar raw collection remains NOT_VERIFIED.** 두 실제 BLOCKED/제어0 원본은 그대로 보존한다. 이번 actual/API/actor0, 미commit/미push·staged0. M2 COMPLETE/curve1회 PASS 유지. [새 계약과 검증](docs/M3_B2B_RADAR_DEPTH_CONTRACT_2026-09-22.md).

---
아래는 새 계약 적용 전의 실제 진단 기록이다.

# 최신 실제 진단 — M3-B2B diagnostic rerun BLOCKED (2026-09-22)

**M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN.** 승인된 진단 재실행1회 `m3b2b-20260922-front-empty-diagnostic-02`에서 static frame14316의 Radar depth60.1226119995m가 기존 range60m contract를 위반했다. 제어0회. primary/raw tuple·PARTIAL·callback38/38 보존, 이전 TypeError 재발 없음. 정상 FINAL 미완료 및 secondary finalization 항목2개는 유지한다. actor 제거/독립 Town02 async/null/rendered/actor0 복원 PASS, 전용server exit0.

코드 checkpoint `41ff4357e1bdc48cd39a7fa83ebcf26d482bc2d6`, 첫 BLOCKED/복구 문서 `390a974ce89aa0cd01530582b91a6e49bc2ee39a` push 완료. 기존 Windows/WSL631 PASS source hash 일치 확인; 새 테스트 실행 없음. 이번 rerun 결과는 미commit/미push. 최초 원본 불변, validator/사양 변경 없음. M2 COMPLETE/curve1회 PASS 유지. [진단 재실행 보고](docs/M3_B2B_DIAGNOSTIC_RERUN_2026-09-22.md).

---
아래는 진단 재실행 전까지의 기록이다.

# 최신 구현 — M3-B2B-R 오프라인 진단/실패 종료 보완 (2026-09-22)

**M3-B2B recovery diagnostics and failure-finalization offline foundation PASS.** Radar 거부 field/value/index·원 frame/time의 strict-JSON 진단, primary/secondary failure 구분, 정상 FINAL과 실패 PARTIAL 및 cleanup 의미 분리를 구현했다. 기존 packet-level 거부·범위 기준·mount/spec/queue/window/제어 알고리즘 유지. 신규33/33, B2A66/B1 61/M3-A50 및 관련회귀, Windows/WSL전체각631/631 PASS(exit0).

**Actual Front RGB/Radar raw collection remains NOT_VERIFIED.** 최초 frame17892의 offending value는 미기록이라 여전히 미확정. 최초 BLOCKED/제어0/secondary TypeError 원본 보존. 이번 CARLA/API/재실행0, commit/push0, staged0. [복구 결과](docs/M3_B2B_RECOVERY_2026-09-22.md). M2 COMPLETE/curve1회 PASS 유지.

---
아래는 최초 B2B actual 시도 결과이며 판정을 변경하지 않는다.

# 최신 실제 시도 — M3-B2B Front raw bring-up BLOCKED (2026-09-22)

**M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN.** Front RGB/Radar actor 생성·각19 callback, 각18 packet/18 pair 수신 후 정지 준비 frame17892에서 INVALID_RADAR_DETECTION으로 중단했다. 제어0회/재시도0회. 거부값 세부 field는 미기록이며 원인 미확정. collector finalization 미완료와 후처리 TypeError를 보존했다. actor 제거/독립 Town02 async/null/rendered/actor0 복원 성공, 전용 server exit0. 인지 검증 PASS가 아니다.

B2A checkpoint 코드 `f538f21b1ef496fcfacb0e99dd9a675e1c6b0d76`, 문서 `1dfd2d2450abe8f9628e49c39357b19db72729a9` push 완료. 이후 B2B 신규23/관련321/Windows·WSL전체각598 PASS 뒤 실제 시도1회. B2B 코드·문서·결과는 미commit/미push. M2 COMPLETE/curve 실제1회 PASS 유지. [B2B 결과와 실패 경계](docs/M3_B2B_RAW_BRINGUP_2026-09-22.md).

---
아래 B2A 시점의 NOT_RUN/미commit 문구는 당시 기록이다.

# 최신 구현 상태 — M3-B2A callback/ingress/drain 오프라인 기반 (2026-09-22)

**M3-B2A callback / ingress / shutdown-drain offline foundation PASS**

순수 Python bridge, count/byte bounded ingress, 단일 consumer, final-frame/late-window, in-flight callback quiescence, 선택 RGB writer handoff/accounting을 구현했다. 신규66/66·B1/M3-A/관련255/255·Windows Python3.12.14 및 WSL Ubuntu22.04.5/Python3.10.12 전체각575/575 PASS(exit0). 기존 M1/M2/M3-A/B1 알고리즘·기대값 변경 없음. **Actual Front RGB/Radar CARLA collection = NOT_RUN**; 실제 actor/RPC/파일 writer·detector/association 미구현, actual Camera/Radar timing tolerance NOT_YET_DEFINED. fake writer receipt 검증을 실제 파일 저장 PASS로 표현하지 않는다. [B2A 결과](docs/M3_B2A_SENSOR_INGRESS_DRAIN_OFFLINE_2026-09-22.md).

B2 문서3개 checkpoint `ace8edc8cc6b566780f8e0088e7c5006d0a8d36e` push 완료. 이후 B2A 변경은 미commit/미push·staged0으로 사용자 검토 대기다. M2 COMPLETE 및 Town04 mild curve 실제1회 PASS 유지.

---
아래는 B2A 이전 단계의 기록이다.

# 최신 구현 상태 — M3-B1 raw Shadow collector 오프라인 기반 (2026-09-22)

**M3-B1 Front RGB/Radar raw Shadow collector offline foundation PASS**

원 frame/timestamp와 별도 arrival time, same-frame late pairing, bounded history/퇴거·중복·공백복구 진단, image persistence 분리를 순수 Python으로 구현했다. 신규61/61·관련255/255·Windows Python3.12.14 전체509/509·WSL Ubuntu22.04.5/Python3.10.12 전체509/509 PASS(exit0). 추가 경계검토 중1 FAIL은 B1 시간순서 보존 scalar로 보완했고 원 실패 로그를 보존했다. **Actual Front RGB/Radar CARLA collection = NOT_RUN**, actual perception NOT_RUN/NOT_IMPLEMENTED, actual timing tolerance NOT_YET_DEFINED. M3-A/M2/Curve 결과 유지. [B1 결과](docs/M3_B1_SHADOW_COLLECTOR_OFFLINE_2026-09-22.md). B0 문서 checkpoint push 완료. B1 결과는 사용자 승인되었고 코드 checkpoint d2a1bf6081b07330c6d65d95a49dc89be04a3c34 push 완료, 문서/상태는 별도 checkpoint로 보존한다.

---
아래는 M3-B1 이전 단계의 기록이다.

# 최신 구현 상태 — M3-A 오프라인 기반 (2026-09-21)

**M3-A observation contract and lane-relative WorldState offline foundation PASS**

신규50/50, 관련187/187, Windows Python3.12.14 전체448/448, WSL Ubuntu22.04.5/Python3.10.12 전체448/448 PASS. 기존 자료형과 Behavior를 재사용하는 별도 조립 경계에서 부재/실패·차선 slot·출처/GT 격리·명시적 age/skew 정책을 검증했다. **Actual RGB/Radar perception = NOT_RUN / NOT_IMPLEMENTED**; 실제 runner 연결/차선변경 판단은 미구현이다. M2 COMPLETE와 Town04 mild curve 실제1회 PASS 유지. [M3-A 상세](docs/M3_A_OFFLINE_2026-09-21.md).

---
아래는 M3-A 구현 전까지의 공식 상태 및 이력이다.

# 공식 현재 상태 — M2 정의 범위 완료 (2026-09-21)

**M2 — Sensor-based Ego-State / Localization closed-loop validation COMPLETE**

사용자 승인된 별도 상태: **CURVE SMOKE PASS — actual CARLA curved-road closed-loop validation completed once**. **Actual mild curved-road driving: verified once on Town04.**

최신 별도 Curve Smoke(2026-09-21 22:20 KST): **CURVE SMOKE PASS**, `curve-20260921-Town04-N0-02` 실제1회. 정적검사를 road/lane/s canonical XODR 중심선 비교로 수정(0.15m 유지), Windows/WSL398/398 PASS 후 기존61점/기존Controller·Localization·Route로 주행했다. lateral RMSE0.017424m/max0.025765m,endpoint0.248094m,Sensor/GT정지각1.000000015s,충돌0. 292PNG/125,533,392bytes 최종집계·cleanup/독립복원PASS,전용server exit0. M2완료유지/M3미착수/추가주행0. [새 결과](docs/CURVE_SMOKE_RETRY_2026-09-21.md). 아래 첫시도FAIL/NOT_RUN은 당시 기록으로 보존한다.

별도 확장 Curve Smoke(2026-09-21): **CURVE SMOKE FAIL — prepare / Route map mismatch; actual driving NOT_RUN**. Town04 road45/lane-4,127.578m/27.568도 후보를 정했지만 차량 생성 전 기존 지도 왕복조회 거리검사에서 중단됐다. 실행 진입1회/제어0회/재시도0회. cleanup/독립복원PASS,전용서버exit0. M2 완료 상태와 과거결과는 유지한다. [별도 보고](docs/CURVE_SMOKE_RESULT_2026-09-21.md).

사용자가 C6 결과와 현재 M2 완료 범위를 승인했다. Town02 약90m 거의 직선/20km/h에서 GNSS+IMU sensor-derived 폐루프 N0 정상3/3, N0±0.5m2/2, N1서로다른seed3/3, 단일 GNSS packet loss의 INVALID→ABORT 안전중단을 실제 검증했다. C6 runtime ABORTED / test PASS18/18, GT정지1.000000015s,충돌0. 새 live final counter는 C6에서73장/33,537,084bytes 실제일치 PASS,cleanup/복원/전용server정상종료PASS.

| 단계 | 공식 상태 |
|---|---|
| M0 | ✅ 완료 |
| M1 | ✅ GT-based Route/Controller validation |
| M2 | ✅ Sensor-based Ego-State / Localization closed-loop validation |
| M3 | ⬜ Signal / lead / Route-driven lane-change Perception & Behavior 설계, 구현 전 |
| M4 | ⬜ ROS2 / OpenSCENARIO 미완료 |
| M5 | ⬜ repeated evaluation / reproducibility / final submission 최종마감 전 |

M5 관련 반복시험/기록은 누적해 왔으나 최종제출단계 완료는 아니다. 현실GNSS성능/heading noise/모든fault/일반 곡선·일반도로/실차/Level3는 주장하지 않는다. 최초C1 FAIL,retry01의0.95초,C5 R3 runtimePASS/최초auditFAIL/재감사PASS와 PID11004 원인미확정세션사건을 보존한다.

N1±0.5m,별도M2 Ctrl+C,curve,N2 actual closed-loop,multiple dropout types는 **out of M2 completion requirement / optional·future extension**이다. NOT_RUN 사실을 완료로 바꾸지 않으며 M2 마감의 미충족 필수요건으로 다루지 않는다.

2026-09-21 후속 사용자 결정으로 **GNSS+IMU 유지 + 전방 RGB + 전·좌·우·후방 Radar**를 M3 기본 설계로 채택했다. Route 수행용 인접 1개 차선변경과 이후 좌/우회전·moderate traffic은 최종 Core, 단일 차선 roundabout은 Strong Goal(필수 아님)이다. **Planned / M3 구현·실제 검증 NOT_RUN**이며 사양·알고리즘·gap 기준은 미정이다. 다음 구현 후보는 M3-A 관측/WorldState 계약의 오프라인 기반 하나다. 이번에는 문서만 갱신했다. [새 설계](docs/M3_SCOPE_MULTI_RADAR_2026-09-21.md), [M2 공식 마감](docs/M2_COMPLETE_2026-09-21.md).

---
아래는 당시 기록이며 소급 변경하지 않는다.

# 현재 상태 — M2-C6 실제 센서 가용성 상실 안전중단 PASS (2026-09-21)

**M2-C6 sensor availability loss → INVALID/ABORT actual CARLA validation PASS**

**new live final capture accounting actual CARLA validation PASS**

N0/seed2042에서 정확히1회 실행. READY99회 후 cycle101 GNSS packet1개 차단 → 같은 cycle INVALID→ABORT, GT fallback0. 고정 throttle0/brake1/steer0 적용 후 GT 연속정지1.000000015s/최종0m/s/충돌0. runtime ABORTED와 safety test18/18 PASS를 구분하며 정상 완주 FAIL 표기를 그대로 보존한다.

신규12/12,Windows/WSL369/369 PASS. 실제 live final counter/ledger/inventory/PNG가73장·33,537,084bytes로 일치, final drain/JSON/cleanup/settings/weather/spectator복원 PASS. 독립post Town02/async/null/rendered/actor0, 전용PID25964 정상종료exit0/포트해제. 추가주행0,commit/push/Notion0.

C5 N1 3-seed3/3 PASS 및 R3 최초audit FAIL/재감사PASS,PID11004 원인미확정session사건 보존. M2 전체 완료는 사용자 검토 대기다. 별도 M2 Ctrl+C NOT_RUN/optional,N1편차optional,곡선현재범위밖. [실제 결과](docs/M2_C6_SENSOR_LOSS_2026-09-21.md).

---
아래는 작성 당시 기록이며 소급 변경하지 않는다.

# 현재 상태 — C5 선별 checkpoint 보존 (2026-09-21)

**M2-C5 N1 synthetic-noise sensor closed-loop 3/3 PASS across distinct seeds**. M2 전체 완료는 아직 확정하지 않는다.

R3 original runtime `FIRST_RUN_PASS` / original auxiliary audit `FAIL` / corrected offline re-audit `PASS`를 모두 보존한다. **new live final capture counter actual CARLA validation = NOT_RUN**. PID11004 unexpected sync·복구 불일치·UI hang 후 수동 종료는 원인 미확정 session incident이며 성능 FAIL과 분리한다.

9/17 검증 코드·테스트 87개 해시 일치와 기존 15/15·72/72·Windows/WSL357/357·재감사48/48 PASS 기록을 읽어 확인했다. 새 테스트·WSL·CARLA 실행 없이 코드 checkpoint `bcfedb58bdf5084ad43fbb1ba03c2b6daa27a916`를 commit/push했다. 코드·결과 문서는 별도 checkpoint로 보존한다. 다음은 **M2 완료 기준 검토 및 추가 검증 필요 여부 결정**이다. [선별 기록](docs/M2_C5_CHECKPOINT_2026-09-21.md).

---
아래는 작성 당시 기록이며 소급 변경하지 않는다.

# 최신 상태 — C5 final-capture 오프라인 재감사 완료 (2026-09-17)

**M2-C5 N1 synthetic-noise sensor closed-loop 3/3 PASS across distinct seeds**

R1 seed2042 / R2 seed3042 / R3 seed4042를 확정한다. R3 원본 runtime FIRST_RUN_PASS 및 최초 auxiliary audit FAIL은 그대로 보존했다. cycle byte와 final-drain byte 집계를 분리한 corrected offline re-audit48/48 PASS, PNG/inventory225/225·최종107,143,770bytes·budget PASS·종료 이후 frame0·원본hash불변을 확인했다.

신규15/15,관련72/72,Windows/WSL357/357 PASS. R3 당시 live final counter는 미기록이므로 재감사 장부는 불변PNG에서 오프라인 재구성한 값임을 명시한다. 새 live counter/finalizer는 **실제 CARLA NOT_RUN**, 이번 접속/주행0. M2 전체 완료 아님. 이전 session incident는 원인 미확정으로 분리 유지한다. commit/push/Notion 없음. [재감사 보고](docs/M2_C5_FINAL_CAPTURE_REAUDIT_2026-09-17.md).

---
아래는 당시 기록을 보존한다.

# 최신 상태 — C5 R3 전용 세션 실행 / 사후 감사 보류 (2026-09-17)

R1(seed2042), R2(seed3042)에 이어 R3(seed4042)를 **실제 1회** 수행했다. R3 runtime `FIRST_RUN_PASS`, Sensor/GT 연속 정지 1.000000015s/1.050000016s, Entry Gate·주행·PNG/inventory·cleanup·복원 PASS. 그러나 사후 감사 39개 중 `final_drain_no_extra_bytes` 1개 FAIL: 종료 frame8100 PNG 1장(480,477 bytes)이 final drain에서 저장돼 마지막 cycle의 `capture_bytes`와 최종 합계가 다르다. **C5 전체 3/3 최종 PASS는 아직 확정하지 않는다.** 원본 runtime PASS와 audit FAIL 모두 보존.

SessionObserver snapshot id/frame/time 관측만 보완; 신규3/3, Windows/WSL342/342 PASS. Controller/Localization/Route/Gate 불변. 전용 CARLA PID29180은 독립 사후 async/null/rendered/actor0 확인 후 정상 종료(exit0), 포트 해제. 추가 주행·수정 재시도·commit/push·Notion 없음. M2 전체 완료 아님.

기존 PID11004 unexpected sync/in-place recovery 불일치 및 21:07KST UI hang 후 사용자 수동 종료는 별도 session incident(원인 미확정)로 유지. 상세: [R3 보고서](docs/M2_C5_R3_ISOLATED_2026-09-17.md).

---
아래는 당시 기록을 보존한다.

# C5 재개 확인 — 2026-09-17 15:35:53

시작 상태 sync=true / fixed_delta=.05가 유지되어 준비 FAIL. 추가 주행0, R2/R3 NOT_RUN. 기존 audit/Windows·WSL339 PASS 코드 해시 불변 및 local/remote8fa8e16 일치 확인. 설정을 변경하지 않았으며 원인 주체는 미확정이다.

---
아래는 당시 기록을 보존한다.

# M2-C5 준비 차단 / R2·R3 NOT_RUN — 2026-09-17

C4 checkpoint 8fa8e16 정상FF push 및 local/remote일치. audit/seed13 PASS, Windows/WSL339/339 PASS. 실제R2준비에서Town02/actor0이나sync=true,delta=.05확인→시작검사FAIL. 추가주행0,설정변경0,원인미확정. 기존N1 R1 PASS만유지. M2-C5 3/3 PASS아님. docs/M2_C5_N1_BLOCKED_2026-09-17.md 참조.

---
아래는 당시 기록을 보존한다.

# C4 결과 승인 / C5 실행 준비 — 2026-09-17

C4 N1 첫 주행 PASS 유지. audit 범위 수정 및 seed 전달 준비 검증 완료: Windows/WSL339/339 PASS. C5 R2 seed3042 / R3 seed4042는 사전 고정, 현재 NOT_RUN. 상세 docs/M2_C5_PREFLIGHT_2026-09-17.md.

---
아래는 당시 기록을 보존한다.

# 최신 상태 — M2-C4 N1 최초 센서 폐루프 (2026-09-17)

**M2-C4 first N1 synthetic-noise sensor closed-loop run PASS; repeated N1 validation NOT_RUN**

- N1 canonical B2 설정·holdout Gate 재확인,seed2042는C2와동일. profile전달/허용목록/표기만최소연결,Windows/WSL333/333 PASS.
- actual1회/exit0,INITIALIZING1/READY434/invalid0/GTfallback0. 순항MAE0.396179m/s,횡RMSE0.001206m,종점0.249077m,충돌0.
- Sensor정지1.000000015s/GT1.350000020s,PNG227/107705888bytes,저장·cleanup·복원PASS,잔존actor0.
- 보조역사해시검사는승인된m2_readiness profile변경1건으로FAIL. 원본검사를보존하고읽기대조로raw증거불변/실행후코드불변을확인. [상세](docs/M2_C4_N1_FIRST_RUN_2026-09-17.md).
- N1한번의가능성확인뿐이며반복/heading잡음/실제fault/Ctrl+C/곡선미검증. M2전체완료아님. commit/push/Notion0.

---
아래는당시상태기록을그대로보존한다.

# 최신 안내 — 팀 공유 milestone / C3 보존 (2026-09-17)

**M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS 유지. M2 전체 완료 아님.**

- C3 관련9파일 checkpoint `aeed1e0c351b356d04559e85859a25e681fc2c8f` / `M2-C3 validate N0 lateral offset recovery`, 정상FF push 후 local/remote main 일치.
- Windows/WSL326/326 PASS 로그와 시험 당시 코드·테스트 해시 일치를 확인했다. 이번 안내 작업에서 코드/테스트 수정·테스트 재실행·CARLA/WSL 실행·Notion수정0.
- README와 docs/00~06에 팀원용 안내 계층을 추가했다. 기존 상세 기록/FAIL/PASS/원본을 보존하고,새 clone에 로컬 raw 증거가 없다는 한계를 명시한다.
- 현재 요약은 [CURRENT_STATUS](docs/03_CURRENT_STATUS.md),처음 읽기는 [START_HERE](docs/00_START_HERE.md).
- 다음 기술 검증: **N1 synthetic noise 조건에서 정상 offset0 sensor closed-loop 1회**. 아직 NOT_RUN. 현재 N0 고정 진입점의 최소 연결 범위와 중단 조건을 먼저 확인해야 한다. 이번에는 구현·실행하지 않았다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — M2-C3 N0 ±0.5m 복구 2/2 PASS (2026-09-17)

**M2-C3 N0 ±0.5m sensor closed-loop recovery 2/2 PASS**

- C2 경량5파일 checkpoint1940813 / normal FF push 완료. C2 checkpoint의 실행코드는77c3523과 동일.
- offset0 고정 진입점을 기존 spawn-offset 기능에 최소 연결한 뒤 관련38/Windows326/WSL326 PASS. Controller/Route/Localization/평가/센서설정 불변. 두 실제run 동일 코드,각1회PASS/exit0,재시도0.
- 실제 GT와 sensor 초기 ±0.5m를 별도 확인. 5초 이내 band 진입/연속1초 이상/완주까지 유지. sensor·GT 독립 정지≥1초,충돌0,저장·cleanup·복원PASS,잔존actor0.
- C3 변경/결과 미commit·미push. 최초FAIL/retry01/C2 원본해시 보존. N1/N2/fault/Ctrl+C/곡선/Notion0. M2 전체완료 아님.
- [상세 비교·수치](docs/M2_C3_N0_OFFSET_VALIDATION_2026-09-17.md). 다음1개: C3 결과를 검토하고 N1 진입 전 위험과 다음 검증 범위를 결정한다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — M2-C2 N0 반복 센서 폐루프 3/3 PASS (2026-09-17)

**M2-C2 N0 sensor closed-loop repeated validation 3/3 PASS**

- checkpoint `77c3523a49637405115e2685adc1b1aacfa2e7c0` 코드/조건 유지. 기존 retry02=R1 보존 후 R2/R3를 각각1회 실행하여 둘 다 PASS/exit0. 추가 실행2회,재시도0.
- 각 INITIALIZING1/READY426/invalid0/GTfallback0,progress89.760490m/segment44/427cycle. Sensor·GT 각각1.0000000149011612초 정지.
- 세 run의 순항MAE0.394492799m/s,횡RMSE0.001288763m,종점0.248092725m,최종속도0/충돌0. N0 고정조건 내 핵심 run 간 변동0,현실환경 일반화 금지.
- 각 PNG223/목록일치/200MiB이내/JSON저장/cleanup/복원PASS/잔존actor0. R2→R3 상태비교PASS,새 process·provider·hint·timer,센서ID분리확인.
- 최초FAIL/retry01FAIL/R1PASS 원본 해시 보존. 이번commit/push/Notion0,실행코드변경0. [비교 보고서](docs/M2_C2_N0_REPEATED_VALIDATION_2026-09-17.md).
- 다음1개: N0 3/3 결과를 검토하고 다음 센서 폐루프 검증 범위 하나를 결정한다. ±편차/N1/fault/Ctrl+C 자동진행 없음. M2 전체완료 아님.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 N0 retry02 elapsed-time 실제 검증 PASS (2026-09-17)

**M2-C1 N0 retry02 PASS with elapsed-time stop validation; repeated validation NOT_RUN**

- checkpoint17파일 `77c3523a49637405115e2685adc1b1aacfa2e7c0`, normal FF push/local remote일치. Windows/WSL322/322재확인. unrelated/과거run증거제외.
- 실제retry02정확히1회/exit0/종합RETRY_PASS. INITIALIZING1/READY426/invalid0/GTfallback0,progress89.760490m,segment44,427cycle종료.
- sensor와독립GT각각21샘플·**1.0000000149011612s**,elapsed기준충족후종료. speedMAE0.394493m/s,lateralRMSE0.001289m,endpoint0.248093m,finalspeed0,collision0.
- PNG223/inventory223/105,231,063bytes,저장/cleanup/복원PASS,잔존actor0,Town02/async/rendered유지. finalizer기존큐drain은유지되며추가bytes0.
- 최초FAIL472개/retry01원본236개보존. 이번결과·보고서는미commit/미push,Notion0,추가주행0. [상세](docs/M2_C1_RETRY02_2026-09-17.md).
- 다음1개: retry02결과를검토하고동일N0반복검증범위를결정한다. M2전체완료가아니다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 elapsed-time 정지 기준 통합 (2026-09-17)

**M2-C1 elapsed-time stop criterion integrated and offline validated; actual retry NOT_RUN**

- sensor EgoState timestamp 연속≥1초로 종료, 독립 GT elapsed 평가. 기존 threshold/종점/Controller/Localization/Route/센서 조건 유지.
- 신규12개 포함 정지·semantics32/32, recovery22/22, Windows322/322, WSL collection322/실행322 PASS(exit0).
- retry01 재평가: sensor/GT 모두20샘플·0.9500000141561031초 → 새 stop-duration FAIL. 과거 runtime/assessment 원본 수정0. 최종검사719/720 동일, 기존 서버 감시로그1개에 종료 관측 append(원인 미확정). 최초 FAIL472개/실제 retry 원본 동일.
- 실제 CARLA 접속/재주행0, commit/push/Notion0. [상세 보고](docs/M2_C1_STOP_DURATION_INTEGRATION_2026-09-17.md).
- 다음1개: elapsed-time 통합 결과를 검토한 뒤 동일 N0 조건 실제 C1 retry 1회의 범위를 승인한다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 validation semantics 오프라인 보완 (2026-09-17)

**M2-C1 retry physical run preserved; validation semantics corrected offline; repeated validation NOT_RUN**

- 같은 raw에서 합산만 순차 누적으로 바꾸면 Windows 결과도 WSL 저장값과 정확히 일치함을 확인. 지표 재계산은 abs_tol1e-15/rel_tol1e-14, 재계산 진행률만 abs_tol1e-13m. frame/status/failure kind/기록 control 등은 exact 유지.
- elapsed-time 정지 후보 StopDuration 구현·오프라인 검증 완료. 현재 live C1의 20샘플 종료 조건은 아직 변경하지 않음. 후보의 실제 경로 채택/연결은 후속 검토 사항.
- retry01의 sensor/GT 정지20샘플 duration0.950000014s, 뒤따르는 raw 없음. 20샘플 PASS 및 연속1초 미충족을 구분. 과거 runtime FIRST_RUN_PASS/assessment FAIL은 변경하지 않음.
- 신규20/20, Windows310/310, WSL Ubuntu22.04.5/Python3.10.12 310/310 PASS. 양쪽 후처리·legacy replay PASS. 실제 CARLA 접속/재주행0, commit/push/Notion0.
- [상세 보고](docs/M2_C1_VALIDATION_SEMANTICS_2026-09-17.md). 최초472개 및 retry 기록을 합친720파일 보존 대조.
- 다음1개: elapsed-time 후보를 M2-C 센서 종료 및 독립 GT 평가에 연결하는 최소 변경 범위를 검토한다. 실제 재주행은 아직 하지 않는다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 N0 retry01 실행 종료 / 사후 검증 미완료 (2026-09-17)

**M2-C1 N0 retry runtime PASS preserved; postrun verification incomplete; repeated sensor closed-loop validation NOT_RUN.**

- 실제 retry1회, 코드/조건 변경0. raw top-level FIRST_RUN_PASS, run COMPLETED, exit0. sensor READY425/426, invalid0, GT fallback0. progress89.760490m/segment44,426cycle에서 sensor termination.
- 20cycle 정지 기준 PASS, 종점0.248093m, 속도0, 충돌0. PNG223/inventory223/105,133,083bytes, 예산·저장·cleanup·독립 복원 검사 PASS. Town02/비동기/렌더링 및 actor잔존0.
- 보조 Windows 사후 재계산의 exact float 비교가 실패(최대차2.78e-16, 판정 항목은 동일). 코드 수정/재실행 없이 1차 진단 후 중지. 정지20cycle의 명목1s와 실제 첫/마지막 관측span0.95s를 구별하며 연속≥1s 실측은 확인하지 못함.
- 종합 retry-assessment는 FAIL/POSTRUN_VERIFICATION_INCOMPLETE. raw 주행 PASS를 덮어쓰거나 Controller 실패로 분류하지 않음. recovery 오프라인 완료와 최초 FAIL472개 해시는 유지.
- 서버1회 시작(PID23632), 추가 주행/재시도0. commit/push/Notion0. [이번 실행 보고](docs/M2_C1_RETRY01_2026-09-17.md).
- 다음1개: 사후 수치 비교 오류와20주기정지/연속1초실측의 판정 차이를 검토한다. 추가 주행·코드 수정은 아직 수행하지 않는다.

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 recovery 오프라인 검증 완료 (2026-09-17 최종 후속)

**M2-C1 first run FAIL preserved; termination/evidence recovery offline validated; retry NOT_RUN**

- 보조 probe만 JSON 직렬화 후 비교로 수정. 순서·길이·값·status·failure kind를 유지하며 production/설정/기존 테스트75파일 해시 불변.
- probe PASS → recovery8/8 PASS → Windows290/290 PASS → WSL Ubuntu22.04.5/Python3.10.12 290/290 PASS, 모두exit0.
- raw replay는426cycle/frame6643에서 sensor progress89.760490m,20cycle 정지 종료. GT evaluator hint399회 변경에도 sensor control trace와 종료 결과 동일. 종료 이후 save_images 호출0.
- 과거 PNG 중 종료 프레임까지223장/105,422,026bytes(200MiB 이내). 새 촬영은 없음. 과거 cleanup 및 before/after 복원 결과를 출처와 함께 저장했고 probe top-level JSON 생성/parse/전체 값 비교 PASS. 실제 카메라 queue drain·물리 종료/복원 재검증은 NOT_RUN.
- 최초 FAIL 보호472파일 해시 모두 일치. 최초450PNG와 예산초과/중단 기록은 그대로. 과거 probe 실패도 보존.
- 자료: results/m2/m2c1-recovery-20260917-03 및 [누적 recovery 보고](docs/M2_C1_RECOVERY_2026-09-17.md).
- 실제 CARLA 실행/접속0, commit/push/Notion0. **다음1개: M2-C1 최초 FAIL의 termination/evidence 복구 결과를 검토한 뒤, 동일 N0 조건의 C1 retry1회를 수행한다. 이번 작업에서는 실행하지 않았다.**

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 recovery 회귀 PASS / 추가 replay 검증 중단 (2026-09-17 후속)

**M2-C1 first run FAIL preserved; Windows/WSL 290/290 PASS; baseline raw replay PASS; supplemental replay probe incomplete; retry NOT_RUN.**

- 이전 실패5개는 recovery 테스트 기대값/JSON 비교만 수정하여5/5 PASS. recovery 신규8/8, Windows Python3.12.14 및 WSL Ubuntu22.04.5/Python3.10.12 각각290/290 PASS, exit0.
- 기존 실행 코드·설정56파일 해시 불변. 원본 보호 manifest472개 해시 모두 일치, 최초 run FAIL 유지.
- 기본 raw replay:426cycle, sensor progress89.760490m, 종점거리0.248093m,20cycle 정지, COMPLETED. 원본 제어명령과 최대차6.35e-13. 실제 재주행 결과가 아님.
- 추가 GT hint 교란 replay도426cycle 종료 및 sensor control trace 동일. 그러나 보조 검증 코드가 메모리 tuple/저장 JSON list를 직접 비교해 실패(exit1). 후속 촬영 호출 중단·top-level 저장 probe assertion은 NOT_RUN. 자동 수정/재실행 없이 중지하므로 recovery 전체 완료로 표시하지 않는다.
- 자료: results/m2/m2c1-recovery-20260917-02. 실제 CARLA 실행/접속0, commit/push/Notion0.
- **다음1개: 추가 replay 보조 검증의 직렬화 비교 오류와 미검증 assertion부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

---
아래는 당시 상태 기록을 그대로 보존한다.

# 최신 상태 — C1 recovery 미완료 / 종료 인계 (2026-09-17)

**최초 C1 FAIL 보존. termination/evidence 수정 저장, Windows285/290 PASS·5 FAIL. WSL/replay NOT_RUN. actual retry NOT_RUN.**

- sensor 종료는 C0 sensor hint, GT평가는 독립 hint를 사용하도록 보완. 예산초과 controlled FAIL 및 사후 중단 top-level JSON 저장 경로 추가.
- 새 테스트의 정확한0 기대1건·JSON tuple/list 비교4건에서 실패해 추가 수정/재시험 없이 중지. 기존282개 PASS. Localization/2D/Controller/Route/Gate 불변.
- 최초 FAIL 원본·보고서 등472개 해시 일치, PNG450/inventory450/JSON parse 확인. 새 자료는 results/m2/m2c1-recovery-20260917-01에 분리.
- CARLA PID26344 정상 종료(exit0), 감시프로세스 종료, WSL은 Stopped. 실제 재주행/추가 API접속0회.
- commit/push/stash/Notion/설치 없음. main/c783acb 기준 유지.
- [Recovery 인계 보고](docs/M2_C1_RECOVERY_2026-09-17.md).
- **다음1개: 현재 recovery 실패/미검증 지점부터 재개한다. 실제 C1 retry는 아직 수행하지 않는다.**

---
아래는 과거 상태 기록이다.

# 최신 상태 — M2-C1 최초 N0 시험 FAIL (2026-09-17)

**M2-C1 first N0 sensor closed-loop attempted once; FAIL; repeated validation NOT_RUN.**

- C0 Windows/WSL268/268 PASS 후 관련16파일 checkpoint c783acb223831e1967a336135d5fae248cbfcb41 및 정상FF push/remote일치. 과거 C0 WSL NOT_RUN은 후속 검증으로 해소됨.
- C1 신규14개 포함 Windows/WSL282/282 PASS 후 실제 N0 센서제어1회. INITIALIZING1/READY880, invalid0, GT fallback 없음. 실제 종점거리.248093m/속도0/충돌0.
- 새 C1 종료·GT로그 투영의 segment hint 누락: progress18m에 고정되어 종료조건 불성립. 촬영 지속→200MiB 예산초과로 run FAIL. 중단 요청 SIGINT는 cleanup 후 PNG검사에 도착해 outer결과저장누락. 이후 코드수정/재주행0.
- cleanup/settings/weather/spectator 및 독립 after비교 PASS. Town02/async/rendered/자기actor잔존0. 원본·450PNG·실패 보존.
- C1 미commit/미push. Controller/Route/M1/C0 provider/readiness/Gate 불변.
- 다음1개: C1 종료·기록 hint 및 사후 결과 저장의 최소 수정안 검토.
- [첫 실행 보고](docs/M2_C1_FIRST_RUN_2026-09-17.md) / [작은 증거](docs/M2_C1_EVIDENCE_2026-09-17.json).

---
아래는 당시 상태 기록으로 보존한다.

# 최신 상태 — M2-C0 Closed-loop Readiness Implementation (2026-09-17)

**M2-C0 closed-loop readiness implemented; actual sensor closed-loop NOT_RUN.**

- M2-B2 관련16파일만 `67cf6a750c32f65d1fb3ac22ce57aed5bdaf9dce` checkpoint 및 정상FFpush 완료. Windows/WSL228/228 재확인 후 기존 unrelated 변경을 제외했다.
- 실제 Localization은 수평2D 차분 속도로 전환. z 위치와 원 timestamp/frame, 초기화·유효성 계약 유지. 과거3D 결과·B2 Gate 수치/파일 불변.
- READY Gate 및 offline control dry-run 구현. INITIALIZING은 출발 금지, 첫 invalid는 같은 cycle에 INVALID→ABORT, 정상센서 복귀 후에도 ABORT 유지. stale EgoState cache/GT fallback/가짜환경관측 없음.
- 기존 M1과 같은 throttle0/brake1/steer0 제동 후보만 생성. 실제 apply_control/CARLA 접속0회. 기존 Controller/Route/M1 runner·adapter/평가·경로·M1 테스트는 수정하지 않았다.
- 신규40개 포함 Windows **268/268 PASS**. WSL은 요약 명칭 수정 전 **267/267 PASS**. 최종268은 자동승인검토 `Selected model is at capacity`로 명령 실행 전 차단되어 **NOT_RUN**, 우회/재시도 없음.
- 최초 조건은 Town02/기존90m/20kmh/빈 도로/GNSS+IMU/동기20Hz/every-frame/N0. N1은 N0 반복 후 별도 승인, N2 제외. 실제 월드·센서 제동·정리 접합은 후속 미검증 항목이다.
- 현재 C0는 미stage/미commit/미push, Notion·설치·CARLA 조작 없음. 다음1개: 변경 없는 현재 코드로 WSL 최종268회귀 확인.
- [구현 보고](docs/M2_C0_READINESS_2026-09-17.md) / [검증 증거](docs/M2_C0_OFFLINE_EVIDENCE_2026-09-17.json).

---
아래는 M2-B2 완료 당시 기록이며 그때의3D/미커밋 상태를 소급 수정하지 않는다.

# 최신 상태 — M2-B2 Robustness Shadow / Gate Freeze (2026-09-17)

**M2-B2 robustness shadow and M2-C entry gate validation 수행 완료. M2-C 진입 제안 CONDITIONAL. 센서 폐루프 및 M2 전체 완료 아님.**

- M2-B 독립14파일 checkpoint `0d1e94dd46f37c893f0eff8c71ab89b5ac12b9ab`, 정상 FF push 및 remote 일치. 당시 Windows/WSL 각각216/216 PASS. unrelated 변경은 제외했다.
- N0 기존 원본 재사용, N1/N2 calibration 정지·주행 각1회, seed1042 holdout N0 +.5m/N1 -.5m/N2 0m 각1회. 새 실제7회(정지2+GT제어5), sensor제어0회. 수집·GT주행·cleanup·복원 모두 성공, collision0, 자기actor 잔존0, Town02 유지.
- 한국시간00:03:02에 Entry/Completion 기준 별도 freeze 후 holdout 평가1회씩. **추천2D 기준 N0/N1 PASS, N2 위치·속도 FAIL**. Holdout speed MAE .019052/.066697/.593770m/s. threshold 재조정·재시험 없음.
- 2D baseline 추천. 현재 provider는3D 그대로이며 2D 선택 구현/회귀와 M2-C READY·invalid·abort 경로가 선행되어야 한다. N2 및 실제 heading noise/현실 GNSS/곡선은 검증범위 밖.
- Windows/WSL 최종 오프라인228/228 PASS, 신규12개 포함. 오류주입10종 상태차단/속도기준 재초기화 PASS. Controller 민감도는 한단계 분석이며 종점 부근 취약 가능성을 남겼다.
- M2-B2 변경은 미stage/미commit/미push, Notion·설치 없음. Controller/Route/기존M1runner·adapter/평가/localization/경로 불변. M0/M1 완료범위와 모든 과거 기록 유지.
- [최종 보고](docs/M2_B2_ROBUSTNESS_2026-09-17.md) / [전 조건 실측 표](docs/M2_B2_MEASUREMENTS_2026-09-17.md) / [고정 기준](config/m2_entry_gates_v1.json).

---
아래는 M2-B 완료 당시 기록이며, 당시 미정/미커밋 상태를 소급 수정하지 않는다.

# 최신 상태 — M2-B 실제 센서 수집·Shadow 검증 완료 (2026-09-16)

**M2-B actual GNSS/IMU capture and shadow validation completed. M2-C sensor closed-loop NOT_RUN; M2 전체 완료 아님.**

- M2-A 전용16파일 commit `9e6b800974f523308204367d9240f43cb545cc35`, 정상 fast-forward push 후 remote main 일치 확인. 기존 일일문서31줄/STATUS 야간2줄/untracked43파일은 제외했다.
- WSL Ubuntu22.04.5/Python3.10.12: M2-A39/전체196 PASS. M2-B 최종 전체 **216/216 PASS**. Windows 전체216 PASS도 확인.
- Town02 정적6위치 교차검증 PASS. 실제 GNSS/IMU 수집: 정지01 누락으로 FAIL 보존 → sensor_tick=0.0 매frame 설정 → 정지02 100쌍 계약PASS → **M1 GT제어 Shadow 정상주행1회 완료**.
- Shadow: GNSS/IMU430쌍, READY429/초기화1, 누락·중복·역순0, 20Hz. 위치RMSE8.382039e-10m, 기존3D speed MAE.018451548m/s, max.507483724m/s. **무잡음·거의 평탄한90m 개발자료이며 현실 측위 성능을 뜻하지 않는다.**
- 기존 GT 주행 PASS: cruise MAE.102470148m/s, 횡RMSE.001073284m, 종점.247238221m, 최종속도0, collision0, 촬영225장. 차량/모든자기센서 cleanup·settings/weather/spectator 복원 PASS, Town02/false/null/rendered/잔존actor없음.
- Sensor EgoState는 평가로그 전용. Controller/Route/Behavior/기존adapter/평가/config/M2-A estimator 불변; runner는 기본M1을 보존한 선택적adapter주입만 추가. M0/M1 과거완료범위 유지.
- Performance Gate와2D/3D선택은 미확정. 센서추가후 실제Ctrl+C·유잡음·다중조건·센서제어는 NOT_RUN. M2-B 변경은 미커밋/미push, 설치·Notion수정 없음.
- 다음1개: **M2-C 성능 Gate·운영조건·별도검증 데이터 계획 결정**. [실제 결과/실패/재현 보고](docs/M2_B_SHADOW_2026-09-16.md).

---
아래는 M2-B 수행 전 기록을 그대로 보존한다.

# 최신 상태 — M2-A 오프라인 기반 구현 (2026-09-16 후속)

체크포인트 전 추가 확인: 기존 WSL Ubuntu22.04.5/Python3.10.12에서도 신규39/39·전체196/196 PASS, exit0. 기본 sandbox E_ACCESSDENIED 후 승인된 권한으로 실행했으며 소스 수정 없음. 아래 WSL NOT_RUN은 최초 구현 당시 기록이다. 실제 센서 검증은 아직 NOT_RUN.

**M2-A sensor contract/offline foundation implemented; actual CARLA sensor validation NOT_RUN.**
- M0/M1 완료 결과 유지. M2 전체 완료·Perception 완료가 아니다.
- M2는 GNSS+IMU 자기 상태/측위 폐루프 범위로 확정. 실제 RGB/LiDAR 환경 인지와 Behavior 연결은 M3.
- 센서 계약·정적 좌표/yaw/장착 변환·차분 속도·sensor EgoState·별도 GT observer 구현. 실제 수집/주행 harness는 아직 없음.
- Windows Python3.12.14 신규 **39/39**, 전체 **196/196 PASS**, exit0. WSL Python3.10 및 실제 CARLA 센서 시험은 NOT_RUN.
- Contract Gate 채택. 성능 수치/노이즈/반복 수는 미정이며 Shadow 분석 후 최종 폐루프 시험 전에 freeze.
- 다음1개: 정적 지도 변환 교차검증과 첫 센서 capture/Shadow 준비 범위 정리. 설치된 Town02와 좌표 프로파일 일치는 아직 미검증.
- Controller/Route/Behavior/기존 adapter·runner/평가/config·기존 tests 불변. commit/push·Notion 수정 없음.

[구현과 시험 기록](docs/M2_A_OFFLINE_2026-09-16.md). 아래는 이번 구현 전의 상태 기록이다.

---


# 최신 상태 — M1 완료 보존 / M2 센서 기반 최소 폐루프 설계 (2026-09-16)

- **실제 검증:** M0 완료. M1은 Town02 약 90m 거의 직선·20km/h·Ground Truth 기반 Route/Controller 폐루프 검증이다. 정상 3/3, 초기 ±0.5m 편차 2/2, 촬영 보완 후 실제 Ctrl+C 1/1 PASS를 유지한다.
- **현재 기준점:** 문서 갱신 시작 시 main HEAD는 `ba576cbe718f010590ea700585cfaf87afd84424`다. 기존 `c9ca5d5` 및 정상 반복 `c237fd0` 이력과 실패 결과를 보존한다.
- **우리 설계 결정:** M2 이후는 Sensor-first. 기본 목표는 센서 기반 인지·판단·제어 → ROS2 → OpenSCENARIO / ScenarioRunner → 평가·재현성 마감이다. Level 3-like는 Stretch Goal, Autoware는 핵심 범위 밖이다.
- **현재 다음 단계:** **M2 센서 기반 최소 폐루프 설계 — 센서 입력 계약 및 최소 검증 기준 확정.**
- **미구현:** 실제 센서 기반 Perception / Localization과 sensor-derived WorldState 경로. 기존 RGB 촬영과 충돌 센서가 이 계층의 구현을 의미하지 않는다.
- **미검증:** 곡선 경로, 실제 신호·전방 차량 대응, ROS2, OpenSCENARIO, ODD/Takeover/Fallback. M1 완료를 전체 자율주행 완료로 표현하지 않는다.
- **후보/미정:** GNSS+IMU·RGB·LiDAR의 선택과 순서, 인지 알고리즘, 반복 횟수, ODD 수치. 반복 10회는 확정 기준이 아니다.

이번 작업은 승인된 로컬 문서 갱신만 수행한다. 코드·설정 변경, CARLA/WSL/테스트 실행, 설치, commit/push, Notion 수정은 하지 않는다. 기존 85/85 등 테스트 수치는 과거 실행 결과이며 이번에 다시 실행한 결과가 아니다.

근거 구분과 상세 계획: [9/16 로드맵](docs/ROADMAP_SENSOR_FIRST_2026-09-16.md), [M2 계약 초안](docs/M2_SENSOR_CONTRACT_PLAN.md). 실제 M1 수치와 소스 버전별 검증 경계는 [M1 최종 보고](docs/M1_FINAL_VALIDATION_2026-09-15.md)를 유지한다.

---

# 2026-09-15 마감 상태와 후속 관측 — 과거 원문 보존

아래는 기존 기록이며 이번 문서 전환으로 삭제하거나 수정하지 않는다. 당시의 다음 단계 표기는 현재 NEXT_ACTIONS의 9/16 항목으로 이어진다.


# 최신 상태 — M1 정의 범위 검증 완료 (2026-09-15)

23:32 야간 읽기 확인(cutoff 2026-09-15T23:32:02+09:00): main/HEAD ba576cbe718f010590ea700585cfaf87afd84424, 시작 시 staged/unstaged0·untracked43·Git lock0. 기존 Notion의 같은 커밋 정상 push 완료 기록을 확인했다(이번 원격 재조회/commit/push 없음). 새 주행 결과는 없지만 로컬 서버 관찰 파일에 PID7764의20:13:17 EXIT_OBSERVED, ExitCode=-1073740791이 추가되어 있었다. 종료 사유·주체는 이 파일만으로 미확정이며 crash/사용자 종료로 단정하지 않는다. 별도 PID23936의 사용자 종료 사실과 구분한다. M1의18:25:34 복원 PASS는 유지하며 현재 서버 생존을 추정하지 않는다. 상세 docs/DAILY_PROGRESS_2026-09-15.md 야간 후속. 이번 자동화는 읽기와 Markdown/Notion 기록만 수행했다.

M1 정의 범위 검증 완료: 정상3/3·초기 ±0.5m 편차2/2·실제 Ctrl+C1/1 PASS. Town02 약90m 거의 직선 경로·20km/h·Ground Truth·capture=true 범위이며 전체 자율주행 프로젝트 완료가 아니다. 곡선·신호·앞차·ROS2·OpenSCENARIO는 미검증이다.

사용자 수동 ctrlc-02의 outer PASS/run INTERRUPTED/interrupt_check PASS/errors[] 확인. 로그141개·정상 PNG80장/목록80개 일치, evidence·cleanup·독립 restoration PASS, 충돌0. 마지막 사후 관측 Town02/false/null/rendered/자기 actor 없음. ctrlc-01의 핵심 중단 PASS·PNG90/목록89 outer FAIL은 보존한다. 실제 중단 시도2회 중 보완 후 필수검증1/1 PASS다.

원본 재계산: ±편차 모두1.750000s 진입, +19.35s/-19.30s 완주까지 유지. 정상/편차5회 기존 평가와 일치. 신규19/전체85개 오프라인 PASS는 직전 작업 기록이며 이번 재실행 없음. 정상·편차는 보완 전 코드, Ctrl+C02는 보완 후 코드 검증이라는 경계를 유지한다. Controller/PID·Route·평가·config 불변. 상세 [최종 보고](docs/M1_FINAL_VALIDATION_2026-09-15.md), [발표 자료](docs/evidence/m1-final-2026-09-15/README.md).

이번 마감은 기존 증거 읽기·CSV/그래프·문서·선별 백업이며 추가 CARLA/WSL 실행·기능 수정 없음. 이전 known-good c9ca5d5와 정상3/3 c237fd0을 보존한다. 아래 기록은 각 시점의 상태다.

# 과거 상태 — Ctrl+C 촬영 일관성·사후 복원 보완 / 오프라인85개 PASS (2026-09-15)

현재 main 기준 c237fd0을 보존하고 승인된 촬영 파일/목록 중단 처리와 evidence 실패 후 restoration 독립 확인만 수정했다. 신규19/19 및 기존66개 포함85/85 PASS(WSL Python3.10.12, exit0). 실제 CARLA 재시험/접속/서버 조작/설치/commit/push 없음. Controller/PID·Route·Behavior·주행 평가·config·합격 수치는 유지했고 runner는 촬영 목록 전달 두 곳만 변경했다. 상세 docs/M1_CTRLC_CAPTURE_FIX_2026-09-15.md.

사용자 수동 manual-20260915-ctrlc-01: INTERRUPTED/핵심중단·제동호출·cleanup PASS, 로그161개/PNG90장/목록89개, 02326678.png 미등록으로 outer FAIL. runner 내부 복원 PASS이나 outer 사후 복원 조회는 evidence 오류 때문에 미실행이었다. 기존 FAIL 결과는 그대로 보존하며 Ctrl+C 전체1/1 PASS로 인정하지 않는다. 새 코드의 실제 검증은 NOT_RUN. 정상3/3 기존 증거와 수동 -0.5m PASS 결과는 보존하며 -0.5m 원본 횡오차 재계산/공식 편차 기록 마감은 이전 보류 항목이다. M1 전체 미완료.

# 과거 상태 — -0.5m 서버 준비 PASS 후 주행 명령 승인 차단 / NOT_RUN (2026-09-15 17:38 KST)

세 번째 사용자 승인 요청에서 기존코드불변 및 현재서버API읽기1회PASS(exit0): Town02/false/null/rendered/차량센서없음. initial JSON저장. 이어진 주행명령은 Selected model is at capacity 자동승인검토오류로실행전거부되어 runner/차량센서생성/주행0,성능미측정. 이전두차단은읽기도0이지만이번읽기조회는실행됐다는차이를보존한다. 추가시도/코드설정변경/commit/push없음. 정상3/3·편차1/2·-0.5m NOT_RUN·Ctrl+C0/1 유지.

# 과거 상태 — -0.5m 준비 명령 자동 승인 검토 차단 / 주행 NOT_RUN (2026-09-15)

후속 재개 승인에서도 동일한 자동 승인 검토 모델 용량 오류가 실행 전에 재발했다. 이번 후속 요청 CARLA접속/주행0이며 추가시도 없이 NOT_RUN 유지. 프로젝트/CARLA/Controller/Route/WSL 실패로 분류하지 않는다. 정상3/3·편차1/2·Ctrl+C0/1 유지.

정상3/3 및+0.5m PASS 소스/설정/테스트 해시 동일 확인. WSL의 CARLA 읽기 명령이 실행 전 자동 승인 검토에서 Selected model is at capacity 오류로 거부됐다. 셸 종료코드나 CARLA/Controller 오류가 아니며 현재서버미조회, CARLA접속/주행0, 새CSV/실측JSON미생성. 재시도/우회/코드설정수정/commit/push없이중지. 상세 docs/M1_OFFSET_MINUS05_PREPARATION_BLOCKED_2026-09-15.md. 정상3/3·편차1/2·실제Ctrl+C0/1 유지.

# 과거 상태 — +0.5m 편차 복구1회 PASS (2026-09-15 17:25 KST)

정상3/3 기준점 c237fd0 코드/설정/합격기준 유지. 기존Town02서버에서 final-20260915-offset-plus05 20km/h/capture=true 실제1회PASS(exit0). 최초샘플+0.500000m, |횡오차|≤0.25m 최초관측1.750000s, 완주21.1s까지19.35s 연속유지. 내부개발기준PASS(수업공식기준아님). MAE0.14514310511102238m/s, 횡RMSE0.12935524464351458m, 종점0.2483868629910594m, 최종속도0/1초정지/충돌0. 226PNG·JSON·로그저장/cleanup/설정날씨시점복원PASS. 종료Town02/false/null/rendered. 전체횡오차CSV와복귀요약저장. 상세 docs/M1_OFFSET_PLUS05_2026-09-15_RESULT.md.

정상3/3, 편차1/2(+0.5m만), 실제Ctrl+C0/1. -0.5m/중단/최종증거마감미완료·곡선미검증. 코드수정/재시도/추가주행/commit/push없음. M1전체완료아님.

# 과거 상태 — N3 정상1회 PASS / 정상 반복3/3 PASS (2026-09-15 16:28 KST)

기존 서버 API 준비 Town02/false/null/rendered/actor부재 PASS 후 설정 덮어쓰기·지도재로드 없이 final-20260915-N3 정상1회PASS(exit0). 20km/h/기존경로/편차0/capture=true, MAE0.15164052227183447m/s, 횡RMSE0.0011465962358197634m, 종점0.24880615989319976m, 최종속도0/1초정지PASS, 충돌0. 226PNG/108069587bytes, 주행일치211장. JSON/로그저장·cleanup·설정/날씨/시점복원PASS. 종료Town02/false/null/rendered/actor부재. N1/N2/N3 코드·config일치 및 기존사전기준3/3 PASS. 상세 docs/M1_N3_2026-09-15_RESULT.md.

기존N2 준비FAIL/설정변화미확정은보존. 코드·파라미터수정/추가시험/서버시작/commit/push 없음. ±0.5m/실제Ctrl+C 미실행, 곡선미검증, M1전체완료아님. N3 이후추가주행없이중지.

# 과거 상태 — 새 서버 N2 재시도 정상1회 PASS (2026-09-15 16:20 KST)

사용자 정정: PID23936의16:06:28 종료는 작업 관리자를 통한 사용자 직접 종료다. crash/원인 미확정 종료로 추적하지 않는다. N1 종료false/null→이전N2 준비true/0.05 변화는 별도 미확정 유지.

production32파일/직접 테스트 N1 해시 유지, 고정 서버1회 시작PID7764. 최초Town10HD_Opt/false/null/rendered 확인 후 기존 Town02 load1회, 준비 후false/null/rendered 확인, 20km/h/편차0/capture=true N2 주행1회PASS(exit0). 실행ID final-20260915-N2-retry1. MAE0.20888095843919868m/s, 횡RMSE0.0011308887633574897m, 종점0.24749022318909206m, 최종속도0,충돌0. 227PNG/108152964bytes, 주행일치212장. 저장/cleanup/설정·날씨·시점복원PASS, 종료Town02/false/null 유지. 추가시도/코드·설정파일 수정/설치/commit/push 없음. 상세 docs/M1_N2_RETRY1_2026-09-15_RESULT.md. 정상2/3PASS, 이전 준비FAIL 보존, N3/편차/중단미실행, M1미완료.

# 과거 상태 — N2 설정 차이 원인 미확정 / 현재 서버 조회 timeout (2026-09-15 16:12 이후)

N1 종료 후 별도 API 관측 false/null과 N2 준비 true/0.05 차이를 확인했다. 현재 진입점의 N1 cleanup 이후에는 true를 적용하는 경로가 없으며 N2는 runner/지도로드0. 변경 주체는 기존 증거로 미확정. 현재 CARLA 프로세스 없음, 기존PID23936 종료관측16:06:28/exit1, 현재 API 읽기1회는 server_version에서30초 timeout/exit1. 현재 settings 미확인. 조건 미충족으로 코드·설정 수정/회귀 시험/N2 재시도/서버 시작·재시작/commit/push 없이 중지. production32파일 N1 해시 동일. 상세 docs/M1_N2_SETTINGS_DIAGNOSIS_2026-09-15.md. 정상1/3 PASS 유지, M1 미완료.

# 과거 상태 — N2 준비 FAIL / 주행 NOT_RUN (2026-09-15 15:27 KST)

N1 당시 production32파일/직접 테스트 해시 유지 후 N2 직접 진입점1회 실행(exit1). API/버전/Town02/actor부재 관측 성공, 기존 validate_snapshot에서 synchronous_mode=true로 차단(ValueError: Session must be asynchronous and rendered). N1 종료 관측은 false/null, N2는 true/0.05였다. 변경 주체/원인 미확정. 주행/차량센서생성0, 지도로드0, 재시도0. 결과 results/m1/final-20260915-N2/recovery-result.json 보존. 코드·설정 변경/테스트/서버 조작/commit/push 없음. 상세 docs/M1_N2_2026-09-15_RESULT.md. 정상1/3 PASS 유지, 이후 시험 중지. M1 전체 완료 아님.

# 과거 상태 — 최종 정상 N1 1회 PASS (2026-09-15 14:48 KST)

오프라인 66/66 PASS 코드 유지 후 final-20260915-N1 정상1회 PASS(exit0), 재시도0. 20km/h/기존 약90m 경로/편차0/capture=true. 초기 Town10HD_Opt에서 Town02 API load1회 후 지도 확정·기준 저장·주행·결과 저장·정리·복원 모두 PASS. MAE 0.10152602990836657m/s, 횡RMSE 0.0010950958758172919m, 종점0.24943991342758715m, 최종속도0, 충돌0. 225장/107181859bytes 저장, 주행과 frame/시각 일치210장. 차량·센서 부재 및 settings/weather/spectator 복원, Town02 유지 확인. 실행 전후 production32파일 및 직접 진입점 테스트 해시 동일. 코드 수정/설치/시스템 설정 변경/commit/push 없음. 상세 docs/M1_N1_2026-09-15_RESULT.md.

M0 완료 유지. M1 최종 정상1/3 PASS이며 N2/N3·편차±0.5m·실제 Ctrl+C는 NOT_RUN. M1 전체 완료 아님. 이번 승인 범위 N1만 수행하고 추가 주행하지 않았다.

# 과거 상태 — 테스트 stat 대역 보완 후 오프라인 66/66 PASS (2026-09-15)

이번 코드 수정은 tests/test_m1_direct_recovery.py의 용량 초과 테스트 대역뿐이다. 실제 stat_result를 바탕으로 대상 PNG의 st_size만201MiB로 바꾸고 디렉터리/다른 파일 stat은 그대로 반환한다. 단독1/1 PASS(0.006s,exit0) 후 기존 WSL 관련66/66 PASS(7.701s,exit0). production(src/config/scripts)는 작업 전후 SHA256 전체 일치. 이전 오류 기록은 보존하며 이번 CARLA/N1/설치/시스템 변경/commit/push 없음. 실제 최종 검증은 여전히 NOT_RUN.

# 과거 상태 — 최종 진입점 보완 후 오프라인 시험 오류로 중지 (2026-09-15)

known-good main c9ca5d5 보존. 직접 진입점/관련 테스트2파일에 촬영·편차·수동 중단 구분과 증거 확인을 보완했다. Controller/Route/runner/평가/경로/합격 수치 불변. WSL 관련66개 시험 중65개 성공/1개 오류(exit1): 용량 초과 테스트의 Path.stat Mock이 st_mode 정수를 제공하지 않아 pathlib.glob에서 TypeError. 전체 회귀 PASS 아님. 실패 후 수정/재시험 없이 중지했으며 N1/N2/N3/편차/Ctrl+C 전부 NOT_RUN, CARLA 조회·시작·접속0. 상세 docs/M1_FINAL_ENTRY_OFFLINE_2026-09-15.md. commit/push/설치/시스템 변경 없음.

# 과거 상태 — 직접 주행 경로 복구 시험 1회 PASS (2026-09-14 22:52 KST)

23:30 기록 후속: 사용자 별도 승인으로 known-good c9ca5d5911b29b2323f18b3c79f614fb42ef0069를 GitHub main에 정상 push한 기록을 확인했다(origin/main reflog 23:23:47 KST, 앞선 원격 재조회 해시 일치). 현재 로컬 HEAD/origin/main도 동일하다. 이번 자동화는 원격 재조회·push·코드 수정·새 테스트·CARLA 실행 없이 문서만 갱신했다. 상세 docs/DAILY_PROGRESS_2026-09-14.md의 후속 절 참조. 최종 M1 검증 상태는 아래와 동일하다.

후속 계획 정리: 정상 최종0/3·편차0/2·실제 수동 중단0/1을 남은 검증으로 유지한다. 복구 PASS를 최종 N1에 합산하지 않는다. 현 복구 진입점의 촬영off/편차0/정상 판정 고정 때문에 최종 검증용 최소 연결 준비가 먼저 필요하다. docs/M1_REMAINING_AFTER_DIRECT_RECOVERY.md에 정리했으며 이번에는 문서만 변경, 코드/테스트/WSL/CARLA/서버 조회·조작/commit/push 없음.

M0/1A/1B/1C 완료 유지. M1 직접 복구 시험 direct-recovery-20260914-01은 PASS이며 최종 N1과 구분한다. 신규 Python 진입점/관련 테스트 2파일 추가, 기존 Controller/Route/runner/평가/합격 기준/서버 시작 스크립트는 변경하지 않았다. WSL Python 관련 오프라인17개 PASS(exit0). 기존 서버/포트 없음 확인 후 고정 시작 스크립트로 서버PID19024 시작1회, Python 복구 실행1회(exit0). Town10HD_Opt → load_world('Town02') 1회 → Town02 확인 → 기준 상태 저장 → 20km/h 동일 경로/capture=false → 현재 runner → 결과/복원 확인 모두 통과했다.

속도 MAE 0.14895135197661208m/s, 종점 거리0.2494585287075275m, 최종속도0, 충돌0,420샘플. 결과 저장/자기 actor 삭제/설정·날씨·시점 복원 PASS. 마지막 관찰 Town02 유지. 재시도0, 최종 N1/설치/시스템 설정 변경/commit/push 없음. 상세 docs/M1_DIRECT_RECOVERY_2026-09-14.md 및 results/m1/direct-recovery-20260914-01/recovery-result.json. 반복 안정성과 최종 M1 완료는 아직 주장하지 않는다.

# 과거 상태 — 준비 명령 변수 충돌로 N1 미실행 (2026-09-14)

현재 구현의 실제 N1 승인 후 코드40파일 비교와 Windows 환경조회 다음, 진단 $mode='NEW'가 dot-source한 시작 스크립트의 Mode ValidateSet(PlanOnly,Start)와 충돌했다(exit1). Codex 진단 명령 구성 오류이며 프로젝트 코드 오류로 확정하지 않는다. 서버 신원검사/WSL/CARLA 연결/지도로드/주행/새서버시작에 도달하지 않았다. 사용자 실패 즉시 중지 조건대로 재시도0, 코드/설정 변경·설치·commit/push 없음. 상세 docs/M1_N1_MODE_PREFLIGHT_BLOCKED_2026-09-14.json. Town02 준비 로직의 실제 검증과 N1은 NOT_RUN 유지.

# 과거 상태 — Town02 API 준비 구현·오프라인 검증 PASS (2026-09-14)

adapter/세션호출/테스트3파일만 변경. 현재 Town02면 로드0, 아니면 load_world('Town02') 최대1회 후 새 지도 확인, 확정 뒤 기준 상태 저장. 실패 시 runner/차량/센서 생성 차단. 종료 관찰은 읽기 전용이며 다른 지도로 복귀하지 않는다. Windows/WSL Python 전체119개 PASS, PowerShell120+23검사 PASS. 나머지 코드37파일 불변. 실제 CARLA/서버조작/N1/설치/설정변경/commit/push 없음. 상세 docs/M1_TOWN02_API_PREP_RESULT.md, 다음 코드 기준 docs/M1_TOWN02_API_PREP_EVIDENCE.json의 new_baseline_sha256. N1 NOT_RUN 유지.

# 과거 상태 — CARLA 연결 성공, 실제 지도 불일치로 N1 주행 전 중지 (2026-09-14)

준비 통과 후 새 서버PID27484를 Town02 인수로1회 시작. Windows 관리 세션1회 실행/종료 코드1. Windows→WSL 및 CARLA API 읽기는 성공했고 양쪽 버전0.9.16, 실제 지도는 Town10HD_Opt였다. Town02 조건 불일치로 before_snapshot 단계 중지: 주행/차량생성/촬영0, N1 NOT_RUN, 세션FAIL. 22:15:47 KST 사후 서버 신원PASS. 서버는 마지막 관찰 지도 Town10HD_Opt로 유지하며 지도전환/재시작/추가시험 없음. 코드40파일 유지, 설정변경/설치/commit/push 없음. 원본 results/m1/n1-fresh-20260914-01/session/worker/session-result.json 및 windows-session-result.json. 시작 인수의 지도 미반영 원인은 미확정이다.

# 과거 상태 — 기존 서버 PID2008 부재로 N1 준비 차단 (2026-09-14)

-S를 제외한 준비 재개 승인 후, 코드40파일/출력 경로 확인 통과. Get-Process -Id 2008에서 프로세스 없음/종료 코드1로 중지했다. WSL 호출0/CARLA 접속0/주행0/N1 NOT_RUN. 서버 부재 시 중지 조건을 적용하여 새 서버 시작·추가 조회·재시도 없음. 서버 소멸 시점/원인 및 다른 서버 존재 여부는 조사하지 않았다. 코드/설정 변경·설치·commit/push 없음. 상세 docs/M1_N1_SERVER_ABSENT_2026-09-14.json.

# 과거 상태 — N1 준비 명령의 -S 옵션으로 차단 (2026-09-14)

사용자 기존 서버 재사용/정상1회 승인 후 준비 확인에서 코드40파일 및 Get-M1ServerEvidence 통과. 이어진 진단 Python 명령에 Codex가 잘못 추가한 -S 옵션 때문에 site 초기화가 생략되어 carla 패키지 메타데이터 조회가 PackageNotFoundError/종료 코드1로 실패했다. 실제 운영 스크립트에는 이 -S 옵션이 없다. 패키지 제거/설치 손상으로 단정하지 않는다. 실패 시 중지 조건에 따라 재시도 없이 종료. Windows 세션 관리 실행0/CARLA 접속0/주행0/N1 NOT_RUN. 서버 시작·종료·재시작·코드/설정 변경·설치·commit/push 없음. 상세 docs/M1_N1_SITE_PREFLIGHT_BLOCKED_2026-09-14.json. 다음에는 실제 운영과 동일한 Python 옵션으로 준비 명령을 구성해야 한다.

# 과거 상태 — 기존 Windows 서버 신원 비교 PASS (2026-09-14)

22:03:40 KST 읽기 조회에서 기존 시작 기록과 현재 PID2008·생성 시각 2026-09-14T12:22:54.1647760Z·실행 경로·포트2000 소유자(PID2008)가 일치했다. 새 PowerShell7의 실제 Get-M1ServerEvidence 종료 코드0. 시작 기록 해시도 조회 전후 유지. 서버 조작·CARLA 접속·WSL 호출·N1·코드/설정 변경·설치·commit/push 없음. 실제 지도/API 응답/주행은 미검증이며 N1 NOT_RUN. 상세 docs/M1_WINDOWS_SERVER_IDENTITY_2026-09-14.json. 이번 PASS는 조회 시점의 서버 신원에 한정한다.

# 과거 상태 — Windows→WSL 호출 사전 점검 PASS (2026-09-14)

Windows 서버 확인 분리 구현 후, 새 PowerShell 7.6.5/RemoteSigned에서 파일 로딩·구문 검사 통과. 기존 Ubuntu 22.04.5/Python 3.10.12의 읽기 진단과 한글·공백·리터럴 인수 전달은 종료 코드 0. 코드 40파일은 직전 구현 및 Windows/WSL 간 해시 일치. 공간 C59.16/D133.01/WSL953.35 GiB로 기준 충족. 첫 진단 문자열 구성 오류(exit1)는 명령만 고쳐 통과. 서버 조회·CARLA import/접속·N1·코드/설정 변경·설치·commit/push 없음. N1 NOT_RUN. 상세 docs/M1_WINDOWS_CALL_PREFLIGHT_2026-09-14.md 및 JSON. 다음 후보는 별도 승인된 기존 서버 신원 읽기 확인이다.

# 과거 상태 — Exec format 직접원인 WSLInterop 부재 확인 (2026-09-14)

읽기진단에서성공환경WSLInterop등록존재/실패환경항목부재확인. 실패환경단순출력·check_server·절대경로모두errno8,binfmt마운트/status는정상. 등록소실의근본원인미확정(systemd-binfmt조건skip만기록). 이전호출방식만의설명정정. 상세 docs/WSL_INTEROP_REGISTRATION_DIAGNOSIS_2026-09-14.md 및JSON. 서버조작/CARLA접속/N1재시도/코드설정설치commitpush없음,38파일불변.

# 최신 상태 — 새서버 실행 중에도 Exec format 차단 (2026-09-14)

사용자 새시작 승인 후PID2008 서버1회시작/포트2000확인. 셸경유 세션1회는powershell.exe Exec format/exit1.21:23:46서버응답확인,따라서CARLA종료만으로오류설명불가. API/주행0,N1 NOT_RUN. 서버유지/38파일불변/추가시도없음. 상세 docs/M1_N1_REOPEN_RESULT_2026-09-14.md.

# 최신 상태 — 기존 서버 재사용 준비 Exec format 오류 (2026-09-14)

기존PID22860/생성시각/경로/포트일치,38파일해시/환경/공간통과. 세션명령1회가 check_server의PowerShell실행에서Errno8 Exec format error/exit1. API접속/runner/주행0,N1 NOT_RUN. 새서버시작/종료/재시작/재시도없음. 이전단순호출성공과이번파일실행실패차이원인미확인. 상세 docs/M1_N1_EXEC_FORMAT_BLOCKED_2026-09-14.md. 코드/설정/설치/commit/push없음.

# 최신 상태 — 기존 서버 재사용 N1 범위 정리 (2026-09-14)

docs/M1_N1_EXISTING_SERVER_RESUME_SCOPE.md 작성. 마지막PID22860의 영수증과 현재소유권이 일치할 때만 재사용 제안. 서버없음/불일치/다른점유는 중지, 새시작/종료/재시작 제외. 새38파일 해시 일치, 실제서버현재조회/CARLA접속/조작/N1재시도 없음. 준비통과시 정상1회/성공후Town02유지 계획이며 아직 실행승인 아님.

# 최신 상태 — 시각 처리2파일 수정·Python3.10 검증 완료 (2026-09-14)

실제7자리 입력 ValueError/exit1 재현 후 UTC초+7자리정수 비교 구현. WSL Python3.10.12 전체105개 OK/12.202초/exit0, Windows105개 OK/2.959초/exit0. 승인2파일만 변경/나머지36파일 불변. 상세 docs/M1_TIMESTAMP_FIX_RESULT.md, 새해시 M1_TIMESTAMP_FIX_EVIDENCE.json. 서버조회/조작/CARLA접속/N1재시도/설치/설정/commit/push없음. 기존서버현재상태 미조회, N1 NOT_RUN.

# 최신 상태 — 서버 시각 최소 수정·회귀 시험안 정리 (2026-09-14)

docs/M1_TIMESTAMP_FIX_PLAN.md 작성. 예정 변경2파일(run_m1_session.py/test_m1_session.py), UTC초+7자리 소수부 정수로 정밀도 보존 비교 제안. PID/경로/포트 검사 유지, 실제Windows7자리 입력과 Python3.10 T01~T12 회귀 및 전체시험 계획. 이번 코드수정/시험/WSL명령/CARLA조작/N1재시도 없음.38파일 불변, 기존 서버 현재상태 미조회.

# 최신 상태 — N1 서버 시작 후 시각 형식 오류로 차단 (2026-09-14)

Town02 인수로 서버1회 시작 PID22860/포트2000 확인. 세션 명령1회 exit1: Python3.10 datetime.fromisoformat이 Windows7자리 소수초 문자열 거부. server_check 단계라 API접속/차량생성/주행0, N1 NOT_RUN.21:03:30 PID Responding=true, 실제 지도 NOT_VERIFIED, 종료/재시작 없음.38파일 불변. 상세 docs/M1_N1_TIMESTAMP_BLOCKED_2026-09-14.md 및 results/m1/n1-20260914-01. 다음은 CARLA 없는 시각처리 수정안 검토.

# 최신 상태 — PowerShell 호출 방식 진단 완료 (2026-09-14)

wsl --exec basename만 exit1 재현. 절대경로/Ubuntu셸/기존가상환경Python subprocess는 고정문자출력 exit0. 앞선 N1 차단은 준비 점검 호출 방식에서 발생, 실제 프로젝트 subprocess 방식은 기본 실행 성공. 이번 문제만으로 코드/설정 변경·설치 불필요 판단. 실제 서버 조회권한/판정/Town02/N1은 미검증. 상세 docs/WSL_POWERSHELL_PATH_DIAGNOSIS_2026-09-14.md 및JSON.38파일 불변, CARLA/N1재시도/설정/설치/commit/push 없음.

# 최신 상태 — N1 재개 준비 중 Windows 명령 경로 차단 (2026-09-14)

허용된 권한으로 Ubuntu 시작/22.04.5/Python3.10.12/carla0.9.16/주소/공간 확인 통과. 기존 서버·포트0,38파일 해시 일치. wsl --exec powershell.exe 직접 실행이 execvpe/No such file or directory(exit1)로 실패하여 추가 시도 없이 중지. CARLA시작0/접속0/주행0/N1 NOT_RUN. 셸 command -v에서는 경로가 발견되어 진입 방식 차이 원인 미확인. 상세 docs/M1_N1_INTEROP_BLOCKED_2026-09-14.md 및JSON. Ubuntu는 시작했지만 종료/재조회하지 않음. 코드/설치/설정/commit/push 없음.

# 최신 상태 — WSL 조회 권한 경계 진단 완료 (2026-09-14)

동일 wsl --list --verbose가 제한환경 exit4294967295/E_ACCESSDENIED, 샌드박스 밖 exit0으로 비교 확인. Ubuntu-22.04 Stopped/WSL2 등록 확인, WslService는 기존 Running. 도구 실행 권한 경계 관련 열거 실패로 좁힘. 정확한 내부 접근 검사/배포판 실행 건강성 미검증. WSL/CARLA 시작·접속/설정변경/설치/N1재시도/코드수정/commit/push 없음. 상세 docs/WSL_ACCESS_DIAGNOSIS_2026-09-14.md 및JSON. N1 NOT_RUN 유지.

# 최신 상태 — N1 준비 차단 (2026-09-14)

PlanOnly에서 기존 CARLA/포트 점유0, C/D 공간 기준 및38파일 해시 통과. WSL 목록 조회 Wsl/EnumerateDistros/Service/E_ACCESSDENIED로 사용자 조건에 따라 추가 시도 없이 중지. CARLA 시작0/접속0/주행0/WSL시작0, N1 NOT_RUN. WSL 권한 오류의 발생 계층 미확인. 상세 docs/M1_N1_PREPARATION_BLOCKED_2026-09-14.md 및JSON. 코드/설정/설치/commit/push 없음. M1 최종 미완료.

# 최신 상태 — N1 실제 실행 승인 범위 정리 (2026-09-14)

docs/M1_N1_APPROVAL_SCOPE.md 작성. 기존 WSL 시작+새 Town02 서버 최대1회+준비 통과 시20km/h 최종 정상 첫1회만 제안. 기존 서버/포트 점유 시 무조작 차단, 성공 후 Town02 열람 유지, 실패 시 추가 시도/재시작 없음. 현재 실행 승인 아님. 기존33파일 및 준비5파일 해시 일치, 이번 문서만 변경. CARLA 실행/접속·WSL기동·테스트·코드수정·설치·commit/push 없음.

# 최신 상태 — Town02 준비 구현·오프라인 검증 완료 (2026-09-14)

승인 신규5파일 구현, Python92개(기존63+신규29) OK/2.177초, PowerShell23검사 PASS. 기존33파일 C해시 동일, Controller/경로/평가/기존 runner 유지. 상세 docs/M1_TOWN02_PREFLIGHT_RESULT.md 및 TEST_EVIDENCE.json. 실제 CARLA/WSL기동/접속/설치/commit/push 없음. Town02 직접 시작/실제 Ctrl+C/최종6회 미검증, M1 최종 미완료. 다음 실제 실행 범위 별도 확인.

# 최신 상태 — Town02 실행 전 준비안 구체화 (2026-09-14)

docs/M1_TOWN02_PREFLIGHT_PLAN.md 작성. 신규5파일(Windows 시작/세션 실행/읽기 adapter/시험2개)과 P01~P12를 제안했으며 미구현. 기존 본체 유지, Town02 직접 시작/실제 Ctrl+C 전달은 미검증. 실제 수동 중단 상태 INTERRUPTED와 자동주입 EXPECTED_INTERRUPT를 구분하도록 문서 정정. 문서만 갱신, 코드/설정/테스트 실행/CARLA 접속/설치/commit/push 없음. M1 최종 미완료.

# 최신 상태 — 2026-09-14 D0 반영·Town02 전용 운영 계획

D0에서 C 서버 PID33056의18:52:06 crash(EXCEPTION_ACCESS_VIOLATION, 주소0) 확인. 정확한 실패 API/근본 원인은 미확인. docs/M1_TOWN02_OPERATION_PLAN.md에 전용 Town02 시작·주행별 정리/설정/날씨/시점 복원·종료 지도 재로드 생략 계획을 정리했다. 아직 운영 적용/실행 승인 아님. C 주행 PASS/세션 FAIL/RECOVERED 보존. 남은 최종 정상3회·편차2회·수동 중단1회 및 증거 마감, 곡선 미검증. 지도 왕복 진단은 필수 선행에서 제외하고 필요 시 별도 검토. 이번 문서만 갱신, 코드/설정/테스트 실행/CARLA/설치/commit/push 없음. main HEAD fa7a84e 유지, 기존 미커밋 보존.

# 최신 상태 — 2026-09-14 C 복원 실패 기존 증거 분석·종료 방침 제안

docs/M1_MAP_RESTORE_ANALYSIS.md 작성. 객체 정리 후 복원 구간의 timeout/서버exit3은 확인되지만 호출별 기록이 없어 정확한 실패 API·근본 원인은 미확인이다. 기존 문서의 'load 단계' 표현을 이 한계로 보완. Town02 전용 세션에서 주행별 정리/시점 복원 후 불필요한 종료 지도 재로드를 생략하는 방침을 제안(미적용). 다음은 D0 기존 로그 보강, 필요 시 별도 승인된 빈 월드 왕복1회 D1. 이번에는 기존 파일 읽기·문서 작성만 했고 CARLA 접속/시험·코드 수정·설치·commit/push 없음. C PASS/세션 FAIL/RECOVERED 기록 보존.

# 과거 상태 — 2026-09-14 C 주행 PASS·세션 복원 FAIL·재시작 복구 완료

승인된10km/h 촬영 주행1회 PASS(exit0):724표본, 속도MAE0.043415m/s, 종점0.249504m, 충돌0, 객체 정리/주행 설정·시점 복원 PASS. PNG377장171.43MiB 확보·362장 주행 frame/시각 일치. 이후 Town10HD_Opt 지도 복원에서30초 timeout 및 서버exit3으로 최초 세션 FAIL. 서버1회 재시작 후 추가 주행 없이 저장된 시작 지도·설정·날씨·시점 복구 RECOVERED(exit0). 최초 실패를 덮어쓰지 않음. 상세 docs/M1_C_2026-09-14_RESULT.md 및 SUMMARY.json. 마지막 확인 서버PID2408, 원인 미확인. 최종 반복/설치/commit/push 없음, 본체 코드 불변. 다음은 지도 전환 실패와 세션 종료 방침 검토이며 M1 최종 완료 아님.

# 과거 상태 — 2026-09-14 M1 C 전 보강·회귀 시험 완료

승인 범위 소스3개(runner/Adapter close/CLI) 보강·신규 시험2파일 추가. 수정 전47개 중 실패5/오류2를 대역으로 재현, 수정 후 최종63개 PASS/0.775초/exit0. 지연 충돌·정리/저장 실패를 최종 FAIL에 반영하고 진단/입력 검사 및 중단 구분 검증. Controller/경로/평가 수치/기존 테스트/과거 결과 보존. 실제 CARLA/WSL 실행·설치·commit/push 없음. 상세 docs/M1_PRE_C_FIX_RESULT.md 및 시험 증거 JSON. 다음은 B 읽기 준비 확인 범위 검토, C 실측 미실행·M1 최종 미완료.

# 과거 상태 — 2026-09-14 M1 C 전 보강안 구체화

docs/M1_PRE_C_FIX_PLAN.md에 지연 충돌 최종 판정·진단 유효성 조건·정리/저장 실패 처리·CLI 입력/종료 코드와 회귀 시험 R01~R14를 제안했다. 예정 소스3개/신규 테스트2개, Controller/경로/평가 기준 보존. 이번에는 문서만 작성했고 코드/테스트 실행/CARLA/설치/commit/push 없음. 기존34개 PASS는 A 당시 결과. 다음은 이 계획의 구현 범위 확인이며 B/C는 아직 보류한다.

# 과거 상태 — 2026-09-14 M1 재개 A 확인 완료

기존 Windows 번들 Python으로 scripts/run_tests.py 실행:34개 PASS,0.233초,exit0. 코드/설정/기존 테스트 수정·CARLA 실행·설치·commit/push 없음. runner/CLI 직접 시험 공백, finally에서 새 충돌 수신 시 PASS 유지 가능 경로, 진단 증거 기록과 판정 조건의 차이, 정리/결과 저장 예외 및 실제 인자 기록 보완 항목을 정적 검토로 확인했다. 실제 장애 재현은 하지 않았다. 상세 docs/M1_RESUME_A_RESULT.md. A 조사 완료지만 B/C로 자동 진행하지 않으며, 최소 수정/회귀 시험안 구체화를 다음으로 권장한다. M1 최종 미완료 유지.

# 과거 상태 — 2026-09-14 M1 재개 범위 정리

사용자가 복원 이력을 확인했다. docs/M1_RESUME_SCOPE.md에 CARLA 없는 준비 검증 → 실행 조건 고정 →10km/h 개발 확인 →20km/h 정상3회 →편차2회 →중단1회 →증거 마감 순서를 제안했다. 다음은 A(기존 단위 시험·미검증 변경 검토)부터 권장하며 아직 실행하지 않았다. 거의 직선 범위와 곡선 미검증, 수동 중단과 예외 주입, 지도 복원 범위를 구분했다. 코드/설정/테스트/CARLA/commit/push 없이 문서만 정리. M1 최종 미완료 상태 유지.

# 과거 상태 — 2026-09-14 M1 개발 이력 복원·개발 일시 중단

M0 완료 / 1A PASS / 1B PASS / 1C PASS 유지. **M1 최소 본체 구현·개발 시험 진행, 최종 M1 완료 아님.** 현재 코드·Git diff·원본 결과·이전 도구 기록을 대조했다. 10km/h는 주행 로그723개가 있으나 결과 JSON 저장 실패; 20km/h 첫 개발 시험은 순항 MAE0.501891m/s와 시점 복원 FAIL, 수정 후 개발1회는 MAE0.147175m/s·종점0.249642m·정리 PASS. 별도 의도적 접촉 센서 진단 PASS는 정상 주행 성공으로 합산하지 않는다.

최종 정상3회/편차±0.5m/중단 시험/성공 실행의 저장 렌더링 증거는 미완료. 현재 runner는 마지막 주행의 해시와 다르고, 이후 스크립트·테스트 보강도 있어 현재 코드 전체 검증 완료로 보고하지 않는다. 당시31개/32개 unittest PASS는 이전 도구 출력으로 확인, 현재34개 시험의 실행 기록은 없다. 원래 지도 최종 복원과 초기 서버 종료 원인 미확인. 상세 [M1 개발 이력 복원](docs/M1_DEVELOPMENT_RECONSTRUCTION_2026-09-14.md), [사후 증거 목록](docs/M1_HISTORY_EVIDENCE_2026-09-14.json).

이번 작업은 읽기 감사·문서 정리만 수행. 소스/설정/시험 원본 수정, unittest 재실행, 추가 CARLA 시험, 설치/시스템 변경, commit/push 없음. HEAD fa7a84e 유지, M1 변경은 로컬 미커밋. 현재는 사용자 이력 검토가 우선이며 자동으로 개발을 재개하지 않는다. 아래 미착수 표기는 해당 시점의 과거 상태다.

# 과거 상태 — 2026-09-13 M1 최소 범위·합격 기준 v1 작성

docs/M1_MINIMUM_PLAN.md에 실제 고정 경로 추종·종점 정지·원본 로그·렌더링 증거 범위와 제안 합격 기준을 구체화했다. 경로80~120m/순항20km/h, 횡오차RMSE≤0.5m·최대≤1m, 순항속도MAE≤0.5m/s, 종점1m/속도0.2m/s 이하1초 유지, 정상3회+편차2회+중단1회 제안. 수치는 시험 전 목표이며 미달성/NOT_RUN. 실제 경로 좌표는 미확인. M0/1A/1B/1C 완료, M1 구현·실행 미착수 유지. 이번 문서만 수정, 기존 렌더링 서버 조작·설치·코드·테스트·push 없음.

# 과거 상태 — 2026-09-13 렌더링 창 열람

사용자 요청으로 기존 CARLA0.9.16을 보이는1280×720/Low 창으로 실행(PID10672). API exit0: Town10HD_Opt, frame640, no_rendering_mode=False. 실제 창 캡처에서 도시 렌더링 확인. 사용자가 볼 수 있도록 서버를 실행 상태로 남겼다. 새 차량 제어/M1 실행은 하지 않았으며 설치·시스템 설정 변경 없음. 다음 시험 전 기존 서버 확인 후 중복 실행하지 않는다. 빨간 항목은 정확한 문구가 특정되지 않아 개별 판정 보류; 최근 CRLF 경고와 과거 해소된 실패를 구분해 설명. 이번 기록 로컬, push 없음.

# 과거 상태 — 2026-09-13 작업 환경 정정·M1 계획 재개

사용자 전달: 월요일~수요일에도 원격제어로 데스크톱 사용 가능. 이전 사용 불가 전제를 정정하며 문제 해결 항목에는 기록하지 않는다. 원격제어 자체의 성능/연결을 이번에 시험한 것은 아니다. M0/1A/1B/1C 완료, M1 직접 경로 추종 미착수 유지. 다음은 기존 Windows CARLA+WSL Python에서 M1 최소 구현 범위·검증 기준 구체화. 이번에는 계획 재확인과 문서 정정만 수행, 코드/설치/CARLA 실행/commit/push 없음.

# 과거 상태 — 2026-09-13 노트북 인계 게시 완료

사용자가 승인한16개 파일만 ca5518f 커밋으로 생성하고 origin/main push exit0. 사전 원격 main은 f1c04a3으로 로컬과 일치했다. 앞선 HTTPS helper 오류는 허용된 실행 환경에서 조회하여 해소했으며 설치/설정 변경 없음. M0 완료 / 1A PASS / 1B PASS / 1C PASS / M1 직접 경로 추종 미착수 유지.9/16까지 노트북 작업 예정. 다음은 노트북에서 최신 main과 필수 문서를 확인하고 실제 Python으로 작은 테스트부터 검증하는 일이다. 전체 프레임/PNG·CARLA/WSL은 Git 제외·데스크톱 로컬 보존. 이 완료 기록도 승인된 파일 안에서 후속 커밋으로 게시한다.

# 과거 상태 — 2026-09-13 노트북 인계 준비·커밋/push 확인 대기

**M0 완료 / 1A PASS / 1B PASS / 1C PASS / M1 직접 경로 추종 미착수.** 사용자는9/16까지 데스크톱을 사용할 수 없어 노트북에서 이어가기로 결정했다. 현재는 Git 인계 정리만 승인, 새 M1 기능/설치 없음. README의 오래된1C 미실행 표기를 수정했다. 전체1C 프레임 JSON과 results 원본은 로컬 보존·Git 제외, 작은 D1_1C_SUMMARY.json으로 결과/설정/원본 해시를 인계한다. 상세 docs/GIT_HANDOFF_REVIEW.md. stage/commit/push 미실행, 사용자 검토 대기. 원격 조회 exit128(HTTPS helper 부재), 현재 원격 HEAD 미확인.

# 과거 상태 — 2026-09-13 Notion 정리·장비 이동 결정 대기

Notion 과목 아래 진행 총정리05/장비 이동 판단06 작성 및 재조회, 허브와 과거02~04 후속 링크 갱신. 상세 docs/HANDOFF_2026-09-13.md. M0/1A/1B/1C 완료 유지, M1 미착수. 다음 작업 중심(데스크톱 실제 M1 vs 노트북 문서/Python) 사용자 선택 대기. 1C/발표 방침은 아직 미커밋, results 원본22개 약2.32MiB는 별도 인계 대상. 오늘 원격 Git 조회는 HTTPS helper 부재로 실패하여 최신 원격 상태 미확인. 새 개발/시뮬레이션/설치/설정 변경/commit/push 없음.

# 과거 상태 — 2026-09-12 1C 최소 연결 시험 PASS

사용자 승인으로 WSL Python carla0.9.16 설치 및 Windows↔WSL 실제 제어·카메라 시험 완료. 300tick×3회, 의도적50tick 중단 정리, 서버 재시작 후300tick PASS. 초기 설정 문자열 비교 FAIL1회는 보존하고 실제 설정 속성 비교로 수정·재검증했다. 기존 단위 테스트25개 PASS. RGB 이미지16장/프레임 로그 확보, GUI 영상은 미확보. 서버 종료, 방화벽/시스템 설정 변경 없음. D1 우선 유지·최종 확정 보류, M1/ROS2/SR 미실행. 상세 docs/D1_1C_RESULT.md 및 D1_1C_EVIDENCE.json. 이번 변경은 로컬이며 commit/push 없음. 아래는 과거 기록이다.

# 과거 상태 — 2026-09-12 발표용 시각자료 기록 방침 반영

사용자 제안에 따라 docs/PRESENTATION_EVIDENCE_PLAN.md에 우선순위·M0~M5 확보 시점·렌더링 촬영·영상/로그 연결·실패/결측 보존·설계/구현/검증 구분을 기록했다. 기존 AGENTS/PROJECT/ARCHITECTURE/TEST_PLAN에 연결. 현재1C는 논의·실행 보류, M0/1A/1B 완료 유지. 이번은 문서 변경이며 도식/영상/GUI/그래프 제작·CARLA 실행·설치·설정 변경 없음. 현재 발표용 주행 영상 확보 증거 없음. 이번 변경은 로컬이며 commit/push하지 않았다.

# 최신 상태 — 2026-09-12 GitHub 첫 코드 업로드 완료

비공개 저장소 https://github.com/thk0631/Programming-Project 에 코드·설정·진행 기록·실제 검증 증거54개 파일을 업로드했다. 사용자가 만든 초기 커밋2768862를 보존하고 첫 코드 커밋7ee5301을 추가, git push exit0. origin/main 추적 설정 완료. 작성자는 기존 원격 커밋의 thk0631 및 GitHub noreply 이메일을 확인해 이 저장소에만 설정했다. 전역 작성자 변경 없음. 업로드 전25개 테스트 PASS, 설치 파일·수업 원본 제외 확인. 현재 M0/1A/1B 완료·1C 미실행은 유지. 자동/지속 업로드는 설정하지 않았으며 후속 작업의 로컬 변경은 별도 커밋과 push가 필요하다.

# 과거 기록 — 2026-09-12 GitHub 첫 업로드 준비

사용자가 비공개 저장소 생성 및 현재 프로젝트 첫 커밋 업로드를 승인했다. 요청 이름 Programming Project는 GitHub 저장소명 Programming-Project로 정규화할 계획. 계정 로그인 대기이며 저장소 생성·커밋·push는 아직 하지 않았다. 로컬 작성자 정보와 remote 없음. 업로드 전 단위 테스트25개 PASS(0.219초), 토큰/개인 키 대표 패턴 검사 발견 없음(완전한 비밀 정보 부재 보증은 아님). README에 1A/1B 결과를 반영하고 MSI/WSL/VHD 제외 규칙 보강. GitHub 로그인 후 계정·저장소 중복 여부를 확인해 이어간다. 지속 자동 업로드는 설정하지 않았다.

# 최신 상태 — 2026-09-11 1B 완료

재부팅 후 Ubuntu22.04.5 x86_64를 D:\WSL\Ubuntu-22.04에 WSL2로 설치(exit0). WSL2.7.13/VMP활성, D:4GiB스왑 실제 활성, 기본 일반 사용자 taeho(UID1000) 및 로컬 비밀번호 설정 상태P 확인. 비밀번호 수집 없음. /home/taeho/.venvs/carla-project의 Python3.10.12/pip22.0.2/pip check PASS, 사용자 소유권 확인. 마감 C:63.739/D:133.419GiB. 1B 완료,1C 미승인·미실행. ROS2/SR/방화벽 변경 없음. D1 최종 확정 보류. 상세 docs/D1_1B_RESULT.md. 아래는 과거 기록이다.

# 최신 상태 — 2026-09-11 1B 재부팅 대기

1B 승인에 따라 WSL2.7.13 설치 exit0, VirtualMachinePlatform 활성화 exit3010(재부팅 필요). D: 스왑4GB 설정 저장, 실제 적용은 WSL 실행 후 검증 예정. Ubuntu22.04.5 이미지는 D: 다운로드·공식 SHA256 검증 완료, 배포판 설치는 아직 미실행. 사용자 직접 재부팅 후 기존 승인 범위로 계속한다. 1B 전체 완료 아님. 마감 C:64.258/D:135.184 GiB. 상세 docs/D1_1B_RESULT.md 및 D1_1B_WINDOWS_RESULT.json. 1C/ROS2/SR/방화벽 변경 없음, D1 최종 확정 보류.

# 최신 상태 — 2026-09-11 11:12 공간 기준 통과

C:65.337/D:135.763 GiB 재측정. 1B 예산 차감 후59.337/95.763 GiB로 잔여 기준 모두 통과. 공간 부족 보류 사유 해소, 1B 설치 승인은 대기. 사용자 공간 확보 알림을 설치 승인으로 해석하지 않음. 상세 docs/D1_1B_PREAPPROVAL.md 후속 기록 참조. 설치/시스템 변경 없음.

# 최신 상태 — 2026-09-11 1B 승인 전 재점검

[1B 변경 항목과 공간 예산](docs/D1_1B_PREAPPROVAL.md) 작성. C:21.790/D:135.763 GiB 실측. 추가 예산 C:6/D:40 GiB 적용 시 C:15.790으로 기존20 GiB 잔여 기준 미달 → 설치 보류. C: 최소26 GiB 필요(현재 약4.210 GiB 부족). WSL 기능 비활성, 배포판 위치/.wslconfig 없음. 1B는 환경 설치, 연결 시험은1C로 구분. 설치/설정 변경 없음, D1 최종 확정 보류.
# 최신 기록 — 2026-09-11 Notion 상세 문서화 완료

기존 Notion 「내 대시보드 / 대학생활 / 수강과목 / 프로그래밍프로젝트」 아래 상세 문서 4개(목표·설계, 호환성·실측·공간 예산, 개발 연대기·1A 실패/최종 결과, 다음 단계·D2 전환·GitHub 기록 운영)를 작성했다. 과목 페이지의 진행 현황·다음 할 일·개발 로그도 갱신하고 2026-09-07 기록과 과목 속성은 보존했다.

[Notion 진행 기록](https://app.notion.com/p/3ce5985bbc7d81969642dac929cfc928)

실행 근거는 2026-09-10 기록이며 이번에 하드웨어를 재측정하거나 CARLA를 재실행한 것은 아니다. 1A PASS와 두 차례 삭제 판정 FAIL, 미실행 WSL/ROS2/SR를 구분했다. D1은 우선 선호이며 최종 확정 아님. 1B 설치·재부팅·시스템 변경은 미승인 상태를 유지한다. GitHub 생성/commit/push 없음.

# 최신 상태 — 2026-09-10 23:04 D1 1A 완료

사용자 승인한1A만 수행:공식 CARLA0.9.16 ZIP 다운로드/해제, D:격리 Python3.12.14+carla0.9.16, Windows 내부 실제 연결·차량 가속/정지·정리·설정 복원 PASS. docs/D1_1A_RESULT.md 및 JSON 증거 참조. ZIP7.276GiB, 해제18.066GiB, 마감 C:27.23/D:136.00GiB 여유. 시험 서버 종료.
초기2회 삭제 판정 FAIL 보존. snapshot/차량목록과 get_actor 조회 차이를 실측해 판정 수정 후 최종exit0. 실제 Town02에서140개 연속frame, 이동0.501m, 최종0m/s. 이는 사전 정의 제어명령 연결 진단이며 M1 직접 경로추종 완료 아님. M0 단위테스트25개PASS/exit0. WSL/ROS2/SR 및1B/1C NOT_RUN, 미승인. D1최종 확정 아님. 아래 과거 NOT_RUN 표기는 이1A 실측 결과와 구분.

# 최신 상태 — 2026-09-10 D1 1차 설치 전 점검

D1 우선 후보 유지, 최종 확정/설치 승인 없음. docs/D1_PREFLIGHT_CHECKLIST.md와 D1_PREFLIGHT_METADATA.json에 설치 목록·공식 크기·변경 범위·미확정 항목 기록. 재조회 C:27.28 GiB/D:161.45 GiB, VirtualMachinePlatform/WSL 선택 기능 비활성, 기본 포트 대기0. WSL MSI/Ubuntu/양쪽 client 포함 확인 다운로드7.889 GiB(추가 apt/OS 전송 별도). D:1차90 GiB/C:6 GiB 예산 제안 및 D:스왑4GB 제안; 실제 설치 크기 상한 보장 아님.
CARLA ZIP Range 조회가200으로 반환되어 헤더에서 중단(exit1). 해제 크기는 승인 후 ZIP 목록으로 확인할 미확정 항목. 설치/설정 변경/프로젝트 복제 없음. 코드와 테스트 변경 없음, CARLA/ROS2/SR/단위테스트 NOT_RUN. 다음 행동은 체크리스트 검토 후 1A 착수 승인 여부 결정. 아래 과거 계획의 여유 수치/다음 행동은 이 항목으로 갱신.

# 최신 상태 — 2026-09-10 D1 우선 검증 계획

M0 완료 유지, M1 실제 실행 미착수. 같은 대화에서 집 데스크톱 사양과 디스크/드라이버/WSL 미설치를 실측 확인했다. C:28.37 GiB, D:166.27 GiB 여유는 그 시점 값이다. 사용자는 D1을 우선 선호하되 최종 확정하지 않고 중대한 Windows↔WSL CARLA 문제 확인 시 D2 전환 검토를 요청했다.
설치 위치·최소 연결/제어/반복 검증·D2 전환 조건을 docs/D1_VALIDATION_PLAN.md에 기록. 설치/설정 변경 승인 없음. 이번 변경은 문서만이며 단위 테스트/CARLA/ROS2/SR는 NOT_RUN. 다음은 1차 설치 범위와 실제 용량을 확인하는 승인 전 체크리스트 작성.
아래는 보존한 과거 기록이며 '장비 실측/선호 대기'는 이 최신 항목으로 갱신한다.

# 현재 상태

계획 갱신 2026-09-10T18:18:13.423939+09:00: M0 완료 유지, M1 호환 후보 조사 완료, 실행 장비/조합 선정 대기. A 방향과 조교 답변을 문서에 반영했다. 기존 단위 테스트 증거를 보존하고 실제 주행·ROS2·OpenSCENARIO는 NOT_RUN이다.

마지막 코드 검증: 2026-09-06 23:57:53~23:57:56 +09:00. 문서 포함 마감 검사: 2026-09-07 00:00:26 +09:00.

후속 확인: 2026-09-07. 학생 제공 PowerShell 화면에서 `Ran 25 tests in 0.382s`, `OK`와 프롬프트 복귀를 확인. 화면에 종료 코드와 실행 시각은 표시되지 않아 별도로 추정하지 않았다. M1 준비 사항 정리 완료, 실제 구현/설치는 미착수.

**M0 완료: 로컬 파일 생성, 환경 점검, 순수 Python 테스트 PASS. M1~M5 미착수.**

## 완료

- 연결된 빈 로컬 Codex 폴더를 루트로 사용. 기존 프로젝트/저장소/미커밋 변경은 시작 시 없었음. 타 작업자 파일/lock 흔적은 확인 범위 내 없었음. 동시 실행 작업 전체를 조사한 것은 아님.
- 요청 문서·코드·JSON·scripts·tests·results 구조 생성. 기존 코드 삭제나 덮어쓰기 없음.
- 자기 상태/관측/경로/목표/명령 자료형, 제약을 결합하는 작은 behavior 함수, 수치 지표, 설정 검증, adapter 명시적 미구현 처리.
- 수업 PDF31쪽 텍스트 및 관련 페이지 시각 확인. PPTX 원본은 발견 못함. 필수 도구와 예제, 일정 눈금과 발표 설명을 구분해 기록.
- Windows/CPU/RAM/GPU/디스크 조회. 일반 PATH와 Codex 번들 Python/Git를 구분. 설치 조합은 미선정.
- 로컬 Git main 초기화. 커밋 없음, 신규 파일은 untracked(아직 이력에 넣지 않은 파일). remote 없음. 작성자/전역 설정/push 없음.
- .gitignore의 원본 수업자료·비밀 파일·대용량 결과/실행 파일 제외 확인.

## 검증 증거

실행기 Python3.12.14: `C:\Users\thk06\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`

| 실행 | 결과 |
|---|---|
| -X utf8 -S scripts/run_tests.py | PASS: 25 tests, failures0/errors0/skipped0, exit0 |
| 같은 테스트 실행기를 프로젝트 밖에서 절대 경로로 호출 | PASS: 25 tests, 0.559 s, exit0 |
| -X utf8 scripts/doctor.py | PASS: root_read_write=true, exit0; CARLA 적합 판정은 아님 |
| -X utf8 scripts/check_config.py --draft | PASS: 초안 구조 유효, exit0 |
| -X utf8 scripts/check_config.py | EXPECTED_BLOCK: 미설정 지도/경로/spawn/검증 표시 및 신호/앞 차량 설정, exit2 |
| Git status/check-ignore/remote | PASS: main/no commits, 무시 규칙 적용, 원격 없음 |
| 실제 CARLA/ROS2/OpenSCENARIO 통합 | NOT_RUN |
| 학생 본인 PowerShell 재실행 (2026-09-07 이미지 확인) | PASS: 25 tests, 0.382 s, OK; 종료 코드 미표시 |

정확한 명령·작업 경로·출력·종료 코드·검증한 코드/설정 SHA256는 `docs/m0_verification.txt`에 저장했다. `docs/m0_environment.json`은 그 시점 환경 스냅샷이며 이후 문서 추가분은 당시 Git 목록에 없을 수 있다. 현재 코드 식별은 커밋 대신 이 해시 목록을 사용한다.

## 미완료/제약

CARLA 서버 설치 위치/실행 적합성, 검증 지도/경로/좌표, controller/Safety Guard 실행부, logger/evaluator, ROS2, OpenSCENARIO 실제 실행 전부 미완료. results에는 README만 있고 실제/가짜 주행 결과가 없다.
GPU 명칭8GB와 CIM 메모리 약2GiB 불일치, 초기/후속 디스크 여유 변화 원인은 미확정. 일반 PATH의 Python/Git 부재는 번들로 M0를 진행했으므로 M0 차단이 아니다. 큰 설치/시스템 변경을 하지 않았다.

## 요구사항 확인 상태

사용자 전달 조교 답변 수신 및 직접 구현 목표 확인 완료. 기본 추진 방향 A: CARLA + Python 직접 구현 + ROS2 + OpenSCENARIO. 목표와 스택 방향을 선택한 것이며 호환 버전·OS·설치 방식이나 실제 통합 성공을 확정한 것은 아니다.
초기 Ground Truth 판단·제어 검증은 긍정 답변, Humble은 권장이다. CARLA 서버/클라이언트/Python 조합, ROS2 연결 방식, ScenarioRunner/OpenSCENARIO 지원 조합, OS/설치 방식, 실행 장비, 최종 센서 인식 및 Ground Truth 사용 범위, 실제 제출 날짜·평가 세부 사항·AI 사용/공개 규정은 미정이다. 수치 합격 기준도 미정이다. 이전 학교 문의 전송과 학생 테스트 재실행은 완료된 과제다. 설치 없는 A 호환 후보 조사는 완료했다. 다음은 실행 장비 정보를 확보한 뒤 조합/OS를 선정하는 일이다.

## 2026-09-07T00:32:15.711296+09:00 후속 마감 검사

코드/설정18개 해시 일치, 변경 문서5개 재읽기 통과. Git main/no commits, remote/lock 없음. 문서만 변경하여 이번 세션 unittest 재실행은 NOT_RUN. 학생 이미지 PASS는 위에 별도 기록.

## 2026-09-08T09:21:06.413366+09:00 프로젝트 경로 변경 확인

현재 루트: `C:\Users\thk06\OneDrive\Desktop\2026-2-2\프로그래밍프로젝트-Codex\Codex`. 이전 상위 폴더 이름이 프로그래밍프로젝트-Codex로 변경됨. 이 경로를 명시한 터미널 실행과 문서 쓰기/재읽기로 접근을 확인했다. 세션의 기본 작업 경로는 여전히 이전 위치여서 명시적 workdir가 필요했다. 새 경로가 세션의 기존 쓰기 허용 목록에 반영되지 않아 이 문서 갱신 명령에 한정한 권한 승인을 사용했다. 앱의 기본 경로나 지속 권한 설정을 변경한 것은 아니다.

README/NEXT_ACTIONS/ENVIRONMENT의 현재 경로를 갱신했다. 과거 m0_environment.json/m0_verification.txt의 경로는 당시 증거로 유지. 기존 코드/설정 18개 해시 일치. 코드 변경 없음, 단위 테스트 및 CARLA 실행은 이번 작업에서 NOT_RUN.

마감 검증 2026-09-10T18:18:13.911399+09:00: 문서13개 쓰기/재읽기 PASS. M0 코드/설정18개 해시 일치, 소스/스크립트/테스트/설정/과거 증거 변경 없음. 새 테스트 실행 없음.

## 2026-09-10T18:31:11.177759+09:00 호환 후보 조사

공식 출처 비교를 docs/COMPATIBILITY_RESEARCH.md에 저장. 0.9.16/Python3.10/Humble/SRv0.9.16/XML1.0을 우선 검증 후보로 제안했으며 채택하지 않았다. native ROS2와 자체 통신 계층, 이전0.9.15의 제약을 분리했다. 코드/설정18개 기존 해시 일치. Git main/no commits, 신규 파일 untracked, 확인 범위 lock 없음. 단위 테스트 재실행 및 CARLA/ROS2/SR 실행 NOT_RUN. 설치 없음.

## 2026-09-10T19:20:54.365739+09:00 집 데스크톱 검토

M0 완료 유지. 집 데스크톱 제공 사양 기반 실행 환경 선택안 작성 완료, 실측/채택 대기. 현재 다음 행동은 해당 데스크톱에서 프로젝트 폴더를 연결해 읽기 전용 점검 요청. 학교 장비 문의는 선행 조건 아님. D1 Windows+WSL2, D2 Ubuntu 단일환경 비교 및 기존 A1 버전/통신계층 제안 유지. 코드/설정18개 해시 일치, 문서만 갱신, 테스트/통합실행 NOT_RUN.
