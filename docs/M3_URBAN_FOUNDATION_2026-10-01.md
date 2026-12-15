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

## 2026-10-01 추가 — urban sensor / curved measurement

한 개의 도시 전용160° Camera/Radar 후보와 same-frame surface projection / interval Doppler prototype을 추가했다. 기존 기본값·live 동작은 변경하지 않았다. 기하 시야는 조건부 확보되지만16–20m support/검출 성능은 미검증이고, 선택 경로 회전 진입/중간에서 속도 UNOBSERVABLE을 유지한다. gap_m은 뒷범퍼 식별 없이 채우지 않는다. 신규14개 Windows/WSL, 기존 관련63개 WSL PASS(중복 합산 없음). actual/추론/commit/push0. 자세한 수치·가정·다음 조건은 [측정 보고서](M3_URBAN_MEASUREMENT_2026-10-01.md)를 따른다. 이전 foundation 결과와 actual 역사는 유지한다.
