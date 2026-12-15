# 방향분할 센서 후보 / 정지 수집 session01 — FAIL

기준 main `6cc37db18153d567f232840220f7b2f2a9b4cacc` + 기존 미커밋 urban foundation. 기존 GREEN384/RED512/시연 LIMITED ACTUAL PASS 유지. 이번 수집은 자율주행 검증이 아니다.

**실제 session은 1회 시작했으나, Town02 baseline 준비 누락으로 첫 preflight에서 FAIL. 배치 0/5, actor 생성0, RGB/Radar 수집0, 모델 추론0. 센서 후보의 실제 성능은 NOT_EVALUATED.**

## 1. 후보와 기존 결과의 구분

기존 `m3_urban_sensor_candidate.json`의 단일160° 후보는 파일 그대로 보존한다. GEOMETRIC_CANDIDATE / ACTUAL_UNVERIFIED이며 공용 기본값이나 성공 구성으로 승격하지 않는다. 새로운 `config/m3_urban_split_candidate.json`만 방향분할 연구 후보다.

| 센서 | mount (CARLA x/y/z) | yaw | HFOV/VFOV | RGB / pps |
|---|---|---:|---|---|
| Front RGB | 기존 (1.5,0,2) |0°|90° / 기존 종횡비|1280×720|
| Front Radar | 기존 (static front+0.1,0,0.8) |0°|30°/10°|1500pps|
| Left RGB | (1.5,0,2) |−45°|90° / 기존 종횡비|1280×720|
| Left Radar | (static front+0.1,0,0.8) |−45°|80°/10°|3500pps|

좌측 축은 이전 route/body 최대 방위각76.506°와 기존 전방 Radar 끝15° 사이의 중간45.753°를5° 단위45°로 정했다. Radar half-FOV40°는 좌측5–85°를 담당하여 전방과5–15°가 겹치고 최대 차체 방위각에 약8.49° 여유를 준다. Camera는 좌측0–90°, 전방과0–45°가 겹친다. 많은 조합 탐색은 하지 않았다. CARLA yaw−45°는 ego x-forward/y-right에서 왼쪽이며 내부 y-left 변환 테스트로 부호를 확인했다. runtime GT 바라보기/회전0.

각90° camera의 fx=fy=640px, 기존160° 후보112.849px보다 중심 픽셀 밀도5.67배다. 센서 identity/config/mount는 방향별 별개다. Radar 총5000pps=250 ray/tick: 전방75, 좌측175. 한 물체 support를 두 Radar끼리 더하지 않는다. 발사 수가 실제 반사점 수를 보장하지 않는다.

## 2. 기하 결과와 고정 배치

기존 saved route road5/+1→road224/+1/junction188→road8/+1 및 MKZ 차체 prior 재사용. 2048개 고정-seed 광선/pose로 공식 Radar endpoint 분포와 이상적 불투명 box 교차를 계산했다. 센서 반사재질·환경 가림·검출기는 포함하지 않았다.

| 명목 gap | pose수 | 두 카메라 모두 전체 차체를 못 담는 pose | 두 카메라 모두 전체 차체를 담는 pose | 두 방향 중 더 큰 예상 support의 최솟값 |
|---:|---:|---:|---:|---:|
|3m|192|13|0|49.69|
|7.3m|183|0|21|15.09|
|11.333m|175|0|25|10.14|
|16m|166|0|30|6.92|
|20m|158|0|34|4.79|

모든 pose에 공통 camera/radar hit가 하나 이상인 방향은 있었지만20m의4 pose는 어느 방향도 예상 support6에 못 미쳤다. 3m 근접 차체는 부분 잘림이 남아 전체차체 coverage PASS가 아니다. 명목 gap은 경로 center spacing에서 차체 길이를 뺀 합성 배치값이며 실제 bumper 최단거리와 같다고 하지 않는다.

7.3/11.333/16/20m에서 전체차체를 담는 방향 중 가장 큰 bbox 높이의 경로상 최솟값은130.49/85.28/60.61/48.49px.160° 단일 후보의23.01/15.04/10.69/8.55px보다 개선된 기하 수치이나 실제 detector 성능은 미평가다. 11.333/16/20m에서 두 방향 모두 예상 common hit가 있는 pose는24/23/24개이며 route progress 범위는 각각52.50–81.62/49.00–81.01/45.50–81.01m이다. 범위의 모든 pose가 연속 overlap이라고 단정하지 않는다. frame-local 관측의 기하 overlap이지 tracking handoff 검증이 아니다.

사전 고정 배치(실제 실행0):

| 배치 | ego route s / nominal gap | Front bbox W×H, 예상 support | Left bbox W×H, 예상 support |
|---|---|---|---|
|straight|20.000 /7.3m|142.66×130.49,56.07|잘림,0.77|
|entry|60.000 /11.333m|244.29×94.23,5.57|275.66×109.09,30.76|
|middle|70.266 /7.3m|잘림,0|237.51×140.97,79.81|
|difficult|60.000 /20m|잘림,0|161.76×60.52,47.42|
|exit|85.140 /7.3m|142.66×130.49,56.07|잘림,0.77|

`difficult`는 전방만으로 관측 불가인 장거리 회전 배치다. 전체 sweep의 최소support pose를 고른 것은 아니므로 최악support 대표라고 주장하지 않는다. 각 배치는 새 actor/sensor generation, 기존 base settling20 + sensor startup30 + observation40 ticks로 계획했다. 신호대기/성능대기 연장이나 pose runtime 탐색은 없다.

로컬 Map canonical route validator213점 PASS. 교차로 중간의 일반 get_waypoint는 겹치는 road232/−1을 반환했지만 canonical 저장 road224/+1의 근처 표본과0.1813m 이내 일치했다. 일반 최근접 조회로 승인 route identity를 덮지 않았다. `map-check.json`에 두 조회값 모두 남겼다.

## 3. 최소 구현과 검사

- `src/autonomy/m3_split_collection.py`: 방향별 기존 ShadowIngress/FrontCallbackBridge/RawWriter 재사용. 각32 packet/96MiB ingress, 고정 history16/16, max detection256, 전용 consumer. Callback은 admission/copy만 수행. PNG/RPC/추론0. 센서별 첫 유효 RGB + arm+40/+60 저장, 최대3장. Radar raw/source frame/time은 각 방향 packets.jsonl에 보존. startup velocity eligibility는 generation별 첫 packet 제외.
- `src/autonomy/adapters/m3_urban_static.py`: 기존 M2/B2B prepare·GNSS/IMU·pacer·spectator·cleanup 경로 재사용. 방향별 actor/config, static mount, listener1회. 부가 sensor/lead 소유권 cleanup. 새 배치마다 provider/collector/history 새 객체. sensor-derived pose와 GT 평가자료는 별도 필드. GT pose로 sensor 누락을 채우지 않음.
- `scripts/run_m3_urban_static.py`: 사전 고정5개 정지 배치, 정상/실패 result 저장, 실패 후 다음 배치/재시도 없음. 기존 live selector/Behavior/P10/median/measurement prototype 변경0.
- `scripts/prepare_m3_urban_split.py`, candidate config 및 `tests/test_m3_split_collection.py` 추가.

핵심+관련 **51/51 Windows PASS(exit0)**: 신규5, association36, 기존 RawEvidence10. 실제 ingress 다중 stream/identity, 좌표부호, strict actor API construction/listen/destroy, history reset, 실제 RawWriter 및 강제예외 후 원본/FAIL result 보존, default 불변. 실제 모델·서버 동작을 mock PASS로 표현하지 않는다. 최초 시험 명령은 존재하지 않는 test_m3_raw_writer 모듈명을 지정해1 import error; 실제 존재하는 RawEvidenceTests로 수정한 실행이51PASS다.

**검사 누락:** runner 실패저장 테스트는 session snapshot을 대역으로 대체하여, canonical launcher가 실제 Town02를 로드하지 않았을 때 필요한 baseline 준비 경계를 검증하지 못했다. 이 때문에51PASS를 actual 준비 완결로 해석한 것은 잘못이었다.

예산: 2camera×5setup×3×1280×720×4 =110,592,000B raw. metadata30MiB + analysis/overlay30MiB를 더해173,506,560B <200MiB. 기존22장 writer를 병행하지 않았다. 원본이 없으므로 이번 PNG/overlay/model analysis도 생성0.

## 4. Actual failure timeline

Run `m3urban-20261001-split-static-01`, fresh server session1회, runner invocation1회, 실제 배치0/5.

| KST | 사실 |
|---|---|
|13:39:41.669849|canonical launcher 전용 PID4044 생성, Default renderer, 기존 flags|
|13:40:08.594432|runner 시작|
|첫 snapshot|client/server0.9.16, 실제 map Town10HD_Opt|
|preflight|validate_snapshot(expected Town02) → Session version/map mismatch|
|13:40:12.869544|post snapshot: Town10HD_Opt, async/null/rendered, vehicle/walker/sensor 모두0|
|13:40:12.873641|FAIL result 저장, 설정/actor 변경 단계 미진입|
|13:40:43.567481|경로/생성시각 신원 일치 후 기존 WM_CLOSE 요청|
|13:40:43.921190|launcher EXIT_OBSERVED, code −1073741510 =0xC000013A|
|13:40:44.066201|프로세스 종료 확인, 포트2000–2002 listener없음|

실행파일 `D:\CARLA\0.9.16\CarlaUE4\Binaries\Win64\CarlaUE4-Win64-Shipping.exe`. 강제 종료0. 종료 receipt의 exit_code=null은 그대로이며 실제 code 근거는 launcher server-observation.json. **exit0이 아니므로 정상 exit0 PASS를 쓰지 않는다.** 조회한 Saved/Crashes 경로에서 이번 시각의 새 artifact는 발견되지 않았다. RenderThread crash 증거 없이 map preflight 실패를 renderer failure로 묶지 않는다.

직접 원인: 이전 성공 시연의 `...red512-view-01-checks/baseline.py`는 첫 snapshot 이후 필요한 경우 `SessionObserver.snapshot(..., prepare_town02=True)`를 실행했다. 이번 runner는 launcher의 map argument만 믿고 이 준비 단계를 누락했다. 기본 launcher 자체를 수정하지 않았으며 실제 지도 확인 gate는 올바르게 실패했다. 이후 cleanup compare도 동일 expected-map validation에서 실패한 secondary error를 원본 result에 보존했다.

실제 actor 생성0이므로 actor destroy/drain/복원은 NOT_EXERCISED, 변경되지 않은 world의 actor0 snapshot만 확인했다. 두 신호 static binding NOT_RUN. 수신·검출·support·표면분포·속도·tracking 모두 NOT_EVALUATED. 과거 RenderThread root cause NOT_CONFIRMED 유지.

## 5. 결론과 다음 하나

방향분할은 픽셀 크기와 기하상 좌회전 시야를 개선하는 후보지만 **실제 영상/Radar 지지를 얻을 수 있는지는 이번에 답하지 못했다.** 실패 원인은 센서 성능이 아니라 실행 준비 harness다. 원본 FAIL/result/source manifest를 보존했고 수정 후 두 번째 actual을 실행하지 않았다. 서버 종료 후 분석할 저장 영상도 없어 WSL 모델 추론0.

다음 한 작업은 기존 성공 baseline 준비를 정확히 연결하고 Town10HD→Town02 준비/검증 경계의 오프라인 regression을 추가하는 것이다. 그 뒤의 새 actual은 별도 승인 대상. 이번 결과만으로 tracking 또는 보수적 간격 제어 중 하나를 선택할 실측 근거는 없다. surface clearance/조건부 rear interval/UNOBSERVABLE 의미는 유지하며 속도를0으로 채우지 않는다.

원본: `results/m3/m3urban-20261001-split-static-01/`; manifest/종료: 대응 `-checks/`, `-server/`; geometry/test/map 자료: `results/m3/urban-split-preparation-20261001/`. Source manifest 대응파일은 실행 후 불변. 기존160° profile/기존 성공 config/unrelated/raw 보존. commit/push/Notion0,staged0. 이번 전체 요청은 **실제 수집·분석 미완료**로 종료한다.
