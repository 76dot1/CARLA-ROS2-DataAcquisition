# 실제 코드 위치 지도

[CODE] 2026-10-03 working tree에서 함수 본문과 선언을 확인했다. 여기서 읽는 것은 코드이며 오늘 실행하거나 테스트를 재수행한 것이 아니다. historical source와 현재 문서 SHA는 [00](00_INDEX.md)에서 구분한다.

| 기능 | 파일 | 주요 class/function | 발표자가 알아야 할 것 |
|---|---|---|---|
| 데이터 계약 | [types.py](../../../src/autonomy/types.py) | `Stamp`, `EgoState`, `LeadVehicleObservation`, `TrafficSignalObservation`, `WorldState`, `MotionTarget`, `ControlCommand` | m/mps/s/rad, source/frame/time/valid; 명령과 관측 분리 |
| 경로 | [route.py](../../../src/autonomy/route.py) | `Route.project`, `Route.at`, `Projection` | polyline 진행거리, lateral, 검색 hint·endpoint |
| 행동 판단 | [behavior.py](../../../src/autonomy/behavior.py) | `BehaviorConfig`, `decide` | requested/lead/signal cap, unknown stop, lead_enabled 계약 |
| 조향/속도 | [controller.py](../../../src/autonomy/controller.py) | `Controller.step`, `endpoint_target` | 기하 lookahead, PI, throttle/brake 포화 |
| CARLA 경계 | [m1_adapter.py](../../../src/autonomy/adapters/m1_adapter.py) | `CarlaAdapter`, `internal_pose`, `listening`, `apply_control`, `close` | 파일은 m1이지만 클래스는 CarlaAdapter; 실제 apply 메서드는 apply_control |
| 센서 수집 | [m2_shadow_adapter.py](../../../src/autonomy/adapters/m2_shadow_adapter.py), [m2_control_adapter.py](../../../src/autonomy/adapters/m2_control_adapter.py) | `SensorTap`, `ControlTap`, `M2ControlAdapter` | callback/collector/소유권, 센서 기반 read_ego |
| 자기 상태 | [localization.py](../../../src/autonomy/localization.py) | `SensorEgoProvider.update`, `TimingPolicy` | pair 계약·차분 속도·INITIALIZING/READY/INVALID |
| 좌표·georeference | [sensor_coordinates.py](../../../src/autonomy/sensor_coordinates.py) | `MapGeoReference`, `PlanarMount`, `compass_to_yaw` | map projection과 sensor mount; GT 보정 아님 |
| Front profile | [m3_front_adapter.py](../../../src/autonomy/adapters/m3_front_adapter.py) | `front_specs` | RGB90°/Radar30°와 센서별 mount |
| RGB/Radar 투영 | [m3_radar_camera.py](../../../src/autonomy/m3_radar_camera.py) | `polar_to_local`, `radar_to_camera`, `project_camera` | sensor pose 변환, camera X>0, 원 픽셀 좌표 |
| 직선 gap | [m3_gap.py](../../../src/autonomy/m3_gap.py) | `longitudinal_clearances`, `percentile`, `estimate_gap` | 반사점 P10과 bumper offset; 곡선 gap 아님 |
| 센서-only 앞차 선택 | [m3_sensor_lead.py](../../../src/autonomy/m3_sensor_lead.py) | `SensorLeadFrame`, `LeadSelection`, `select_lead` | same-frame·class/confidence/support·route filter·nearest selection |
| RF-DETR 연결 | [m3_rfdetr.py](../../../src/autonomy/m3_rfdetr.py) | `RFDetrVehicleBackend.detect` | pretrained bbox/class 변환, 학습하지 않음 |
| 입력384/512 | [m3_detector_input.py](../../../src/autonomy/m3_detector_input.py) | `DetectorInput.predict` | 모델 생성384와 실제 predict shape를 구분 |
| 처리 주기 | [m3_detector_scheduler.py](../../../src/autonomy/m3_detector_scheduler.py) | `DetectorScheduler`, `SchedulingPolicy`, `ScheduledResult` | latest-frame 교체·완료 결과, 영구 FIFO backlog 아님 |
| live lead 계약 | [m3_follow.py](../../../src/autonomy/m3_follow.py) | `follow_stamp_fresh`, `SensorFollowControl` | .25s inclusive 5tick 수치 경계와 실제6tick stale 분리 |
| no-catch-up | [m3_tick_pacing.py](../../../src/autonomy/m3_tick_pacing.py) | `TickPacer` | 지연 뒤 tick을 몰아 보내지 않음; 속도 배속 아님 |
| HSV | [m3_signal_color.py](../../../src/autonomy/m3_signal_color.py) | `classify` | 색 지지 하나→색, 그 외 UNKNOWN |
| 신호 sample/control | [m3_signal_control.py](../../../src/autonomy/m3_signal_control.py) | `SignalSample`, `signal_sample`, `SignalControl` | 같은 RGB/pose·ROI·GREEN2·원 source 유지 |
| 신호 수집 lifecycle | [m3_signal_control_adapter.py](../../../src/autonomy/adapters/m3_signal_control_adapter.py), [m3_signal_natural.py](../../../src/autonomy/adapters/m3_signal_natural.py) | `SignalControlAdapter`, `NaturalSignalAdapter` | 자연주기 B2B/Natural 재사용, actor와 sensor 경계 |
| 앞차+신호 연결 | [m3_combined_adapter.py](../../../src/autonomy/adapters/m3_combined_adapter.py) | `CombinedAdapter` | SignalControlAdapter 상속, 같은 RGB fanout, 조기/직전 consume |
| combined runner | [run_m3_combined.py](../../../scripts/run_m3_combined.py), [run_m3_combined_red.py](../../../scripts/run_m3_combined_red.py) | runner의 실행·명령·기록 경로 | 실제 호출 apply_control, 시도/반환/완료 분리 |
| 도시 순수 연결 | [m3_urban.py](../../../src/autonomy/m3_urban.py) | `RouteSignals`, `curvature_profile`, `constrained_target`, `panel` | 신호 retire/activation, 곡률·종점 cap, 관찰용 표시 |
| 도시 신호 계약 | [m3_urban_ego.py](../../../src/autonomy/m3_urban_ego.py) | `UrbanSignalSample`, `cache_signal`, `bind_geometry`, `UrbanEgoControl.step` | static/session identity, B pre-observation과 control relevance 분리 |
| 도시 adapter/감독 | [adapters/m3_urban_ego.py](../../../src/autonomy/adapters/m3_urban_ego.py) | `UrbanEgoAdapter.drain_observer`, `on_tick_snapshot`, `corner_margin` | 정적 binding·원 source·GT corridor 감독 |
| 도시 실행/평가/정리 | [run_m3_urban_ego.py](../../../scripts/run_m3_urban_ego.py) | `execute` | STARTUP/normal, 명령 JSONL, GT 평가·종료, finally cleanup |
| 통계 | [metrics.py](../../../src/autonomy/metrics.py) | `mean_absolute_error`, `root_mean_square_error`, `success_summary` | 분모와 metric 정의, NOT_RUN은 성공 아님 |

## 실제 설정과 경계 테스트

| 파일 | 용도 |
|---|---|
| [m3_urban_ego_only.json](../../../config/m3_urban_ego_only.json) | lead/detector OFF, 요청20, .05s, startup4, stop criterion, route 참조 |
| [m3_urban_town02_candidate.json](../../../config/m3_urban_town02_candidate.json) | 승인된 경로·junction corridor·profile 정보 |
| [m3_urban_signal_reference.json](../../../config/m3_urban_signal_reference.json) | XODR/stop/lamp 정적 reference; session actor 재binding |
| [m3_signal_hsv_temporary.json](../../../config/m3_signal_hsv_temporary.json) | 임시 고정 HSV threshold |
| [m3_combined_road15_scenario.json](../../../config/m3_combined_road15_scenario.json) | GREEN+정지 앞차384 실제 조건 |
| [m3_combined_red_scenario.json](../../../config/m3_combined_red_scenario.json) | RED+움직이는 앞차512 실제 조건; Urban과 다름 |
| [test_m3_urban_boundary.py](../../../tests/test_m3_urban_boundary.py) | activation 전 무제어, fresh B/identity, stale/missing 경계 |
| [test_m3_urban_ego.py](../../../tests/test_m3_urban_ego.py) | 실제 runner의 첫 cycle·명령·정상/실패 저장 경계 |
| [test_m3_urban.py](../../../tests/test_m3_urban.py) | target 전환·곡률 cap·표시·제약 결합 |

[OFFLINE] 위 테스트는 입력 계약·계산·기록 경계를 검증한다. mock actor로 통과해도 실제 RGB 성능이나 실제 회전 성공을 뜻하지 않는다. actual은 별도 run/report에 연결한다. 테스트 개수는 다른 집합/환경 중복을 합산하지 않는다.

## 질문을 받으면 찾는 순서

“왜 멈췄나요?” → control row의 mode/binding → `UrbanEgoControl.step` → `constrained_target`/`decide` → 원 sample source와 age.

“차량에 실제 명령을 보냈나요?” → runner의 attempts/returns/completed → `CarlaAdapter.apply_control` → evaluator의 실제 속도. 반환 성공만으로 차량 반응 성공을 단정하지 않는다.

“센서 관측인가 정답인가요?” → `Stamp.source`와 생성 함수 → adapter 입력 → evaluator 별도 경로. 타입 이름만 믿지 않고 생성 경로까지 확인한다.

“곡선 앞차 연구를 이 시연에서 썼나요?” → `lead_enabled=False`/detector OFF → paused 연구 모듈과 live Urban 경로를 구분한다. 이름이 urban인 모든 연구 파일이 live dependency라는 뜻이 아니다.
