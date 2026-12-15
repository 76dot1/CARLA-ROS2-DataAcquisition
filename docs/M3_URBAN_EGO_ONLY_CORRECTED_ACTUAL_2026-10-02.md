# Urban ego-only corrected actual — 2026-10-02

## 최종 판정과 검증 범위

**m3urban-20261002-ego-only-02 — URBAN EGO-ONLY LIMITED ACTUAL PASS**

Source checkpoint: `4613276a88ec9794520aaa08860a603aaa9d2f43`. Fresh CARLA session과 runner를 정확히1회 실행했고, 실행 전후 source/config/test **282파일 SHA256 변경0**을 기록했다. 실행 중 수정·튜닝·재시도는 없었다. 이번 문서 checkpoint는 추가 actual·모델 추론·기능 구현 없이 저장된 근거만 정리한다.

단일 Town02 지정 경로에서 ego-only 연속 동작을 검증했다. `lead_enabled=False`이며 앞차 actor, Traffic Manager, autopilot, RF-DETR, 좌측 연구센서는 사용하지 않았다. 기존 front RGB·GNSS/IMU와 자체 Behavior/Controller를 사용했다. Front Radar는 기존 paired collector lifecycle용이고 이번 판단 입력이 아니다. 자연 신호 주기, 신호 mutation0, 기본 launcher/renderer override 없음, dynamic spectator-follow ON, no-catch-up pacing, inclusive0.25s freshness, distinct fresh GREEN2를 유지했다.

실제 흐름은 **직선 → A RED 정상정지 → GREEN2 재출발 → A 통과 → junction188/road224의90° 좌회전 완주·road8 진출 → B activation 후 fresh 관측 소비 → B RED 정상정지**다. B 사전관측은 A retire 직후부터 회전 중에 이미 진행되었으며, 회전 완료 후에 처음 시작한 것이 아니다.

## 실제 수치

|항목|저장 evidence에 따른 결과|
|---|---|
|A RED hold|frame4743–4985,243sample, **12.100000180s**|
|A 정지선 여유|관측 거리 최소1.996409m|
|A 통과/retire|frame5012, GREEN2 확인 후 통과|
|좌회전|진입frame5078, 진출frame5210, 최종 GT yaw 변화 **90.371193°**|
|회전속도|sensor 진입11.719291 / 최저7.704162 / 진출11.255479km/h|
|B activation control|frame5192, front progress83.163236131m; activation83.139991892m|
|소비한 B source|**frame5191 / time43.79810494929552s**, YELLOW|
|B source age|**0.050000000745s**|
|B identity|static XODR461 / 이번 session actor44 / group[42,43,44]|
|B RED hold|frame5310–5330,21sample, **1.000000015s**|
|B 정지선 여유|관측 거리 **1.997490m**; 실제 차체 간 최단거리나 별도 GT 거리로 부르지 않음|
|최종 속도|sensor0 / GT0m/s — 이번 종료 시 관측 사실|
|요청속도|20km/h|
|최고속도|sensor **22.019349** / GT **22.040094km/h**|
|전체차체 corridor 최소 여유|**+0.444629m**|
|GT actor-origin 최대 횡이탈 절댓값|0.627586m; 차체 corridor 여유와 정의가 다름|
|collision / control INVALID / ABORT|**0 / 0 / 0**|
|명령 시도 / 정상반환 / 완료 cycle|**825 / 825 / 825**; finally 안전제동은 집계 밖|
|정상 simulation/wall 비율|**0.799765934**|
|시뮬레이션 관측시간|41.250000615s|
|전체 runner wall time|68.781s, 준비·정리 포함|
|tick request interval|min/mean/max62/62.5/63ms,50ms 미만0|
|화면 FPS|**NOT_MEASURED**|
|endpoint stop|**NOT_EXERCISED**; B RED 정상정지가 이번 정상 종료 조건|
|최종 endpoint 잔여거리|9.310701m; 정지한 origin progress99.829306m|

GT는 평가·소유권·안전감독 범위이고 신호색 판단 입력으로 쓰지 않았다. 이번 session에서 XODR467/461을 다시 조회하고 road/lane·stop/lamp geometry·group을 reference와 대조했다. A actor33/group[31,32,33], B actor44/group[42,43,44]는 과거와 숫자가 같지만 과거 ID를 가정해 재사용한 것이 아니다.

## B boundary: 원본 실패와 corrected actual을 분리

**ego-only-01은 FAIL 그대로 보존한다.** 당시 control13918 front_s83.137833은 activation 직전이었다. control13919 front_s83.278365에서 B가 relevant가 됐지만 sample이 없어 MISSING_OR_STALE_RELEVANT_SIGNAL로 ABORT했다. 최종 signal log의13919 YELLOW를 원래 control에 있었다고 소급하지 않는다. 원본13918 RGB가 없어 그 당시의 B 가시성을 재구성하지 못한 한계도 유지한다.

수정본은 A retire 후 observer target을 다음 bound B로 전환하고, control relevance와 무관하게 B를 미리 관측/cache한다. activation 전에는 신호 cap을 적용하지 않고 GREEN 확인도 제어 권한으로 누적하지 않는다. activation 이후 target static/session actor identity·source/pose·freshness 검사를 통과한 B만 소비한다. A 관측 fallback이나 timestamp 갱신, freshness 유예는 없다.

|corrected control|B cache source / source time|front_s(m)|relevance / 제어결과|
|---|---|---:|---|
|5190|5189 /43.698104947805405, UNKNOWN|82.881815425|None, signal cap=None, TURN/curvature|
|5191|5190 /43.748104948550460, YELLOW|83.022511230|None, signal cap=None, TURN/curvature|
|5192|5191 /43.798104949295520, YELLOW|83.163236131|B461 relevant, fresh sample age.050000000745 정상소비|
|5193|5192 /43.848104950040580, YELLOW|83.303703415|정상 소비 계속|

source5191의 produced/insertion/control-consume monotonic은 모두 **22022.906s**다. 동일 clock 해상도 내에 기록됐다는 뜻이며 처리시간0 또는 일반 실시간 보장이 아니다. simulation age와 monotonic elapsed는 별개다. activation 전 `signal.stamp`는 non-relevant 출력의 현재시각일 수 있으므로 원 RGB source는 cache의 pose_stamp 및 signal-frames와 대조했다.

B 관측은 source5012부터 시작했다.132개 OUT_OF_VIEW_ROI invalid 이후 source5144에서 valid UNKNOWN,5158에서 첫 valid GREEN을 얻었다. activation 전179controlcycle에서 signal cap=None, GREEN count0이었다. 초기 가시성 부족을 A sample로 대체하지 않았다. activation 직후 signal cap8.741492m/s보다 curvature cap2.847207m/s가 낮아 TURN을 유지했고, 이후 B RED가 최종 제한이 되어 STOP_SIGNAL 정지했다. 즉 활성화 즉시 STOP_SIGNAL mode가 된 것은 아니다.

**B boundary = OFFLINE FIX VERIFIED → 이번 corrected LIMITED ACTUAL PASS에서 실제 동작 확인.** 모든 경로·가시성에서의 성공으로 일반화하지 않는다.

## UNKNOWN과 안전정지를 숨기지 않는다

825cycle의 mode는 STARTUP4/CRUISE290/STOP_SIGNAL389/TURN132/SAFETY_STOP10이다. SAFETY_STOP은 A GREEN1 확인대기2cycle와 **B UNKNOWN8cycle**(5224,5230,5232,5234,5243–5246)이다. 이들은 control INVALID/ABORT와 다르며 분류오류0·부드러운 제어 품질을 의미하지 않는다.

B 원관측319개: invalid UNKNOWN132, valid UNKNOWN26/GREEN26/YELLOW50/RED85. A 준비중 invalid1도 따로 존재한다. 따라서 control INVALID0을 전체 원관측 invalid0으로 쓰지 않는다. 소비 cache 최대 age는0.050000000745s였다.

RGB/Radar 각각855callbacks, collector received/enqueued/consumed1710, worker_error=None. 첫 전체 RGB는 `first-image/00004476.bgra`(frame4476/time8.048104416579008,1280×720 BGRA8)로 보존됐다. 기존 sparse 저장만 수행해 모든 이벤트의 전체 RGB가 있는 것은 아니다. 다른 frame 이미지로 대체하거나 미실행 overlay를 만들지 않았다.

## 종료와 최종 판정 근거

Runner client exit0. Sensor drain, owned actor135–140 destroy/absence, settings/weather/spectator/map restoration PASS. Independent post의 vehicle/walker/sensor는 각각0이다. 서버 PID2152의 executable/UTC 생성시각/port ownership을 종료 직전 확인하고 WM_CLOSE를 **1회** 보냈다. 강제 종료0. Canonical launcher supervisor **ExitCode0**, ports2000–2002 released.

- Runner 시작/완료: 2026-10-02 14:06:22.663078 /14:07:31.445877 KST.
- Server executable: D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe.
- 생성시각 UTC: 2026-10-02T05:05:39.2599979Z.
- WM_CLOSE:14:08:15.1260992 KST; supervisor exit0:14:08:16.7773527 KST; port 확인:14:08:16.9543774 KST.
- `server-close.json`의 별도 Process.ExitCode=null은 원본 그대로다. Exit0은 supervisor의 `server-observation.json`에서 확보했다.

원본 result.json의 **PASS_PENDING_SERVER_EXIT는 수정하지 않았다.** 최종 판정은 checks/assessment.json과 정상 server exit/port receipt를 결합한 것이다. 원본 결과를 편집하여 PASS를 만들지 않았다.

## Git 보존과 로컬 evidence

기능 source 기준은4613276a88ec9794520aaa08860a603aaa9d2f43이며, 이번 validation checkpoint는 보고서/관련 상태구간만 추가한다. 약1.65GB temporal evidence, RGB/Radar/BGRA, 대용량JSONL/server logs, weights/env, CHATGPT_HANDOFF, unrelated 파일은 Git에 추가하지 않는다.

로컬 원본 경로(저장소 root 기준):
- `results/m3/m3urban-20261002-ego-only-02/`: result.json, control.jsonl, signal-frames.jsonl, signal-ticks.jsonl, tick-requests.json, pre/post, body-supervision, raw.
- `results/m3/m3urban-20261002-ego-only-02-checks/`: assessment.json, b-activation-cycles.json, source-manifest.json/source-after.json, authorization/invocation, client-exit/server-close/window-visible.
- `results/m3/m3urban-20261002-ego-only-02-server/server-observation.json`: 실제 exit0.
- 원본FAIL: `results/m3/m3urban-20261002-ego-only-01/` 및 checks/server siblings.

이번 문서 작성에서는 위 경량 결과의 값과 hash receipt를 대조했으며 실제 시험·전체 테스트·모델 추론을 반복하지 않았다. 문서가 원격에 보존된 것과 모든 raw가 원격 백업된 것은 다르다.

## 남은 한계와 이번 개발 종료

이번 결과는 단일 Town02 지정 경로의 **LIMITED ACTUAL PASS**다. M3 전체 완료, production/general urban driving,30km/h, multi-seed/weather/traffic robustness는 미검증이다. lead_enabled=False이며 curve lead perception은 **RESEARCH / PAUSED**다. endpoint stop은 **NOT_EXERCISED**다.

GT max22.040094km/h overshoot는 **OPEN ISSUE / not tuned**. B UNKNOWN8cycle 및 SAFETY_STOP, 화면FPS NOT_MEASURED를 유지한다. 최종 속도0은 이번 run의 사실이며 일반적인 완전정지 품질 보장이 아니다.

이번 checkpoint로 urban ego-only 기능개발을 종료하고 사용자 판단을 기다린다. overshoot/UNKNOWN 튜닝, endpoint 재시험, 추가 urban actual, curve lead 연구 재개,30km/h 시험을 자동으로 시작하지 않는다. 다음은 별도 사용자 결정에 따른 프로젝트 전체 최종 정리·평가표·발표/보고서 준비다.
