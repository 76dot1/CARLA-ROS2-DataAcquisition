# 방향분할 정지 센서 수집02 — 실제 자료 확보 / 종료코드 별도 제한

2026-10-01, main `6cc37db18153d567f232840220f7b2f2a9b4cacc` + 미커밋 urban 작업. 원본 `m3urban-20261001-split-static-01` FAIL/exit−1073741510 보존. 기존 M2 COMPLETE, lead/단독신호/통합 GREEN384·RED512 LIMITED ACTUAL PASS 유지. 이번은 정지 센서 연구이며 주행/FOLLOW 성공이 아니다.

**수집 5/5 및 고정 영상30/30 분석 완료. 좌측 센서가 회전 배치의 실제 앞차 영상/Radar support를 보완했다. 곡선 gap 제어 연결은 아직 불가. 서버는 종료/포트 해제됐지만 exit−1073741510이므로 정상 exit0 PASS가 아니다.**

## 1. 준비 수정과 회귀

`scripts/run_m3_urban_static.py:execute`에서 기존 `SessionObserver.snapshot(..., prepare_town02=True)`를 연결했다. 초기 snapshot은 initial.json에 저장하고 초기 지도 이름으로 버전/actor0/async/rendered 및 fixed_delta=null을 검사한다. Town02가 아니면 기존 helper로 단1회 준비; 이미 Town02면 reload0. 준비된 snapshot을 prepared.json/pre.json으로 저장하고 Town02 gate를 통과한 뒤 adapter를 새로 만들고 connect한다. 복원 비교 기준은 준비된 Town02이며 초기 Town10HD가 아니다.

기존 helper는 occupied world를 거부하고 load 반환 world의 지도/actor/settings/weather/view/snapshot을 다시 읽는다. 이전 world 참조를 계속 사용하거나 새 load 구현을 복제하지 않았다. Timeout/retry/fallback 없음. launcher 소유권은 실행 직전 기존 Assert-M1Identity로 PID/경로/UTC 생성시각을 확인했다.

Windows 실제 수집 Python에서 **11/11 PASS**: 신규 baseline6 + 기존 split5. 서버 transport만 명시적인 대역으로 두고 실제 entrypoint/SessionObserver/validator/writer/adapter를 첫 spawn 경계까지 실행했다. 설치 local carla.Map으로 canonical validation도 수행했다. spawn 경계에서 의도된 예외를 주입한 것은 actual 생성 성공 시험이 아니라 첫 경계 도달 증거다.

- Town10HD→load1→새 Town02 world→첫 spawn 경계.
- 초기Town02→load0→첫 spawn 경계.
- load예외/잘못된 반환지도→spawn0,primary FAIL JSON.
- occupied 초기 world→load0/spawn0.
- 메모리에서 준비 호출을 제거한 수정 전 형태→map mismatch/spawn0으로 회귀 검출.
- 기존 독립 stream/첫 raw/실패 저장/cleanup/default 검사 유지.

기존 run01 source는 `results/m3/urban-split-baseline-fix-20261001/runner-before.py`에 복사 보존했고 working tree reset/checkout을 하지 않았다. 새로운 수집 framework·센서 변경0.

## 2. 동일 구성과 실제 실행

Run `m3urban-20261001-split-static-02`. fresh server1회/runner1회,5개 배치 모두 수행. 전방90°RGB/30°Radar1500pps/mount 유지; 좌측 yaw−45°RGB90°/Radar80°/10°3500pps 유지. 총5000pps. 기본 renderer/no-catch-up/dynamic spectator ON, 신호 mutation0,TM0,autopilot0. 160° 후보는 GEOMETRIC_CANDIDATE/ACTUAL_UNVERIFIED로 별도 보존.

PID24944, 생성13:55:48.464321KST. Runner13:56:15.746533→13:57:08.714470. 실제 initial `Town10HD_Opt`, prepared/post `Town02`. baseline-events에 load_world1회와 준비 후 재조회가 남는다. 고정 config hash는 run01과 같고 source manifest 대상은 실행 후 불변.

| 배치 | config ego route progress / nominal gap m | sensor frame 범위 | 실제 base/startup/observation |
|---|---|---|---|
|straight|19.999994 /7.3|5978–6047|20/30/40|
|entry|59.999995 /11.333333|6888–6957|20/30/40|
|middle|70.266349 /7.3|7816–7885|20/30/40|
|difficult(long-gap)|59.999995 /20|8751–8820|20/30/40|
|exit|85.140007 /7.3|9665–9734|20/30/40|

Progress는 route 누적거리, OpenDRIVE s 아님. 배치마다 actor/sensor/provider/history를 새로 만들었다. 배치 사이 frame 증가를 연속 주행/추적으로 해석하지 않는다. 관측40tick 동안 GT ego/lead speed는 각 배치 모두0. 초반 각 pose INITIALIZING1/READY69; 첫 표본은 startup이므로 거리 유효성 분석에서 제외했다. 첫 Radar의 큰 startup velocity는 raw 보존/velocity_eligible=false이며 측정값0으로 덮지 않았다.

각 방향 RGB70/Radar70 callbacks,5배치 합계 RGB700/Radar700. 각 카메라 첫 유효 원본+고정 arm40/60을 저장하여30 BGRA 원본. 모델추론은 서버 종료 후 저장30장에만1회씩: startup10/정상표본20 구분. 같은 방향·같은 frame/time의 Radar만 association했고 두 Radar support를 합산하지 않았다.

## 3. 실제 검출과 support

기존 WSL Python3.10.12/CARLA0.9.16/RF-DETR1.10.1/torch2.10.0+cu128/torchvision0.25.0+cu128. 기존 weights SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d` 확인. Nano 생성384, predict512, 실제 forward `[1,3,512,512]`/FP32 30회, 원영상1280×720 좌표. raw0.05/association0.10 및 car/motorcycle/bus/truck→VEHICLE mapping/support6 불변. 새 설치/다운로드/학습/재추론0.

아래는 **정상 관측 구간의 고정 표본2장씩**, 평가용 GT bbox와 가장 겹치는 *이미 계산된 sensor candidate*의 통계다. 모든 후보의 bbox/support/surface 결과를 먼저 센서만으로 계산한 뒤 GT IoU를 추가했다. 이 평가용 후보 선택은 runtime selector나 융합 규칙이 아니다.

| 배치 | Front visibility / IoU | Front support | Left visibility / IoU | Left support |
|---|---|---:|---|---:|
|straight|전체 /0.831–0.832|53,45|부분잘림 /0.630–0.637|0,0|
|entry|전체 /0.859–0.863|4,4|전체 /0.786–0.787|26,20|
|middle|부분잘림 /0.816–0.817|0,0|전체 /0.762–0.763|66,70|
|long-gap|부분잘림 /0.926–0.931|0,0|전체 /0.842–0.864|41,48|
|exit|전체 /0.798–0.832|53,45|부분잘림 /0.643–0.651|0,0|

GT projection은 저장된 ego yaw/position + static mount를 사용한 yaw-only 근사다. ego pitch/roll은 저장되지 않아 exact6DoF bbox IoU라고 하지 않는다. visibility는 frustum/잘림 분류이며 가림 oracle이 아니다. 대표 middle/long-gap 좌측 영상에서 앞차 차체가 실제로 보이며 전방 middle은 영상 왼쪽에서 잘린 것을 직접 확인했다.

평가 후보 class/confidence: straight front truck0.126–0.141; entry left car0.949; middle left car0.951; long-gap left car0.927 또는 truck0.150; exit front car0.916 또는 truck0.107. 같은 MKZ의 car/truck 중복·부분 bbox가 남는다. 이를 production 정확도나 안정된 영속 ID로 해석하지 않는다. 모든 후보 및 bbox 좌표는 analysis/samples.jsonl에 보존했다.

기존160° 단일 후보 대비 실제 비교 촬영을 한 것은 아니다. 90° 방향분할의 실제 자료를 얻었으며 이전160° 결과는 여전히 기하 계산만이다. 정지 표본만으로 camera 간 이동 handoff/추적·회전 속도·live freshness를 검증하지 않았다.

## 4. 표면과 거리 제한

원본 point를 각 Radar 자기 mount로 ego/world에 변환한다. 거리 계산은 센서 ego pose만 사용하며 GT로 보정하지 않는다. 기존 surface/조건부 interval 의미를 유지했다. 첫 startup10장은 SENSOR_POSE_NOT_READY로 gap을 계산하지 않는다.

정상 straight/exit front: P10 surface clearance 약7.314–7.316m. 조건부 rear interval은 표본별 약[5.887,7.304]m 또는[4.069,7.307]m. 여전히 `gap_m=None`, 실제 rear bumper 점추정이나 제어 안전구간 보장이 아니다. L5.5m single-body extent prior, 동일 물체 support 가정이 필요하다.

회전 entry/middle/long-gap 좌측은 support가 충분해도 **OUTSIDE_ROUTE_CORRIDOR**. 전체 support중 경로2m 밖의 점이 각각2/26·1/20,5/66·2/70,2/41·1/48이었다. 이 점들은 GT 확대차체 근접 평가에서도 모두 차체 밖이었다. Background 혼입과 일치하는 근거이나 Radar에는 hit actor ID가 없으므로 개별 표면 정답이라고 확정하지 않는다. 이번에 그 점을 제거해 추정기를 통과시키거나 필터를 새로 채택하지 않았다.

GT yaw-only box plane 근접 평가(±0.3m 확대 box, 평가 전용):

- entry left: rear-like3+3, side-like16+13.
- middle left: rear-like31+37, side-like29+27.
- long-gap left: rear-like5+4, side-like30+39.

이는 가장 가까운 GT box plane 분류로 실제 mesh/material 반사면의 확정 판정이 아니다. 특히 long-gap은 측면 정보가 많아 surface clearance를 rear gap으로 단정하면 위험하다. 속도는 이번 분석에서 NOT_EVALUATED이며0으로 채우지 않았다.

결론: 좌측 센서 후보를 유지할 실제 근거는 확보했다. 다음은 새 tracker를 동시에 만들기보다 **보수적 간격구간 연결 쪽으로 범위를 좁히되, 저장 자료에서 배경 혼입·single-body 가정 및 유효구간 조건을 먼저 검증**하는 것이 필요하다. 지금 interval을 FOLLOW에 바로 넣지는 않는다. 이번에 필터/제어/추적을 구현하지 않았다.

## 5. 원본·표시·비용·신호 binding

원본은 `<run>/<setup>/<front|left>/images/*.bgra`와 frame/time/SHA256 inventory. 모든30장 hash 확인, 각 collector raw audit PASS. 대표 무손실 원본 파생본 `analysis/middle-left-7855-original.png`, `analysis/difficult-left-8790-original.png`. 대응 jpg는 같은 source camera의 overlay: 노랑 detector candidates, 초록 평가 GT bbox, 빨강 해당 방향 Radar projection. 다른 카메라 bbox를 섞지 않았다.

수집 종료 전123,111,954B, 분석 후에도200MiB 이내(최종 receipt 참조). 모든 방향별 첫 RGB와 고정 표본 저장. 30장 backend 처리시간 min14.32ms/median15.37ms/max1105.60ms(첫 cold call). 별도 warmup/benchmark는 하지 않았다. 이 시간은 전처리/추론/후처리 호출 시간이며 GPU kernel 단독 또는 두 카메라 live freshness 보장이 아니다. 원본 writer는 callback 밖 consumer에서 수행했다.

읽기 전용 static binding:

| XODR | 실제 actor | group order | 실제 stop waypoint | lamp boxes |
|---|---:|---|---|---:|
|467|33|31,32,33|road5/lane1/s12.681889|1|
|461|44|42,43,44|road8/lane1/s7.662141|1|

stop xyz와 lamp world vertices는 static-bindings.json. 이전 landmark s를 대체 정지선으로 사용하지 않았다. 신호 setters/freeze/timer0; static binding 확보만이며 이번 RGB 신호 인식/제어 검증이 아니다. canonical urban config의 null을 자동 실행용 설정으로 승격하지 않았다.

## 6. 종료와 정확한 판정

각 setup drain/cleanup/owned absence PASS. 최종 독립 post Town02 async/null/rendered vehicle/walker/sensor0. 준비된 baseline 대비 settings/weather/spectator복원PASS. collision 기록 없음. 표본/추론 source를 재stamp하지 않았다.

13:57:49.925305KST 소유 PID24944 신원 대조 후 기존 WM_CLOSE 요청,13:57:50.224020 launcher EXIT_OBSERVED code **−1073741510(0xC000013A)**.13:57:50.372814 프로세스종료/ports2000–2002 해제. 강제종료0. close receipt exit_code=null과 launcher실제 code를 구분한다. 정상 exit0으로 채우지 않고, 이 code만으로 RenderThread crash라고도 하지 않는다. 별도 엔진 진단으로 확대하지 않았다.

- STATIC COLLECTION: COMPLETE,5/5 setups.
- SAVED SAMPLE ANALYSIS: COMPLETE,30/30.
- DIRECTION-SPLIT SENSOR UTILITY: LIMITED POSITIVE EVIDENCE.
- NORMAL SERVER EXIT0: NOT_MET.
- URBAN DRIVING / TRACKING / CURVED FOLLOW: NOT_RUN.

원본 result의 COLLECTION_COMPLETE_PENDING_POST_AND_SERVER_EXIT는 수정하지 않는다. 별도 checks/assessment.json에서 수집·분석·종료 상태를 결합한다. 전체 lifecycle 정상 PASS나 자율주행 PASS로 올리지 않는다. 추가 session/튜닝/설정변경0. commit/push/Notion0,staged0. 기존 raw/성공구성/160°후보/unrelated 보존.
