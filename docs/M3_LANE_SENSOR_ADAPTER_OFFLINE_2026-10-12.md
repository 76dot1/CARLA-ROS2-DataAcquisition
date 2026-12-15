# 환경 B — Radar 위험 관측 및 정지 수집 Adapter

## 판정과 변경 범위

**실제 센서 형식의 수집→관측→차선변경 차단→기존 제어 연결을 구현하고 합성 입력으로 검증했다. 실제 수신/센서 배치/차선변경은 NOT_RUN. CLEAR 생성 및 실제 차선변경 허용은 NOT_READY다.** 위험 검출과 UNKNOWN 처리까지가 이번 완료 범위다.

새로운 경로나 속도제어 정책을 만들지 않았다. 기존 Town06 road40/section0/lane−3→−4, s40~170m와10km/h 설정을 그대로 보존했다. Git HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce`, 기존 미커밋 다차선 작업 보존. 이번 commit/push/Notion 갱신 없음. C1~C3 actual 성능 FAIL, C4 actual NOT_VERIFIED, 속도제어 PAUSED, overshoot/anti-windup OPEN, 최종 A/B·35km/h·IN_ODD90% 목표 유지.

## 1. 오른쪽 목표 차선과 센서 배치

로컬 OpenDRIVE 원본 hash와 기존 추출본을 확인했다. road 진행 yaw=−0.00034114rad, 출발차선 t=+1.75m, 목표차선 t=−1.75m이므로 차량 기준 **오른쪽3.5m**다. CARLA 로컬 y는 오른쪽 양수이고 프로젝트 로컬 y는 왼쪽 양수다. 과거 좌측 연구 yaw−45°/FOV80°를 이번 오른쪽 관측에 재사용하지 않는다.

차체는 과거 실제 MKZ 정적 측정에 기반한 기존 설정 그대로다: 앞2.439902m/뒤−2.452480m, 오른쪽 끝0.918360m, 높이 상단1.493984m. 이번 새 actor를 생성하거나 치수를 다시 측정하지 않았다. 향후 prepare에서 실제 정적8모서리와 설정을 .01m 범위로 재확인한다.

| 구성 | CARLA 차체 로컬 위치(x,y,z)m | yaw / 수평·수직FOV / range | 역할 |
|---|---|---|---|
| 기존 전방 Radar | (2.539902,0,.8) | 0° / 30°·10° /60m | 목표차선 먼 전방 일부만; 측면·후방 불가 |
| 기존 전방 RGB | (1.5,0,2) | 0° / 수평90° | 기존 전방 인지; 새 위험 producer의 자유공간 근거로 사용하지 않음 |
| 추가 right_forward Radar | (0,1.018360,.8) | +45° /120°·10° /60m | 오른쪽 전방·측면 |
| 추가 right_rear Radar | (0,1.018360,.8) | +135° /120°·10° /60m | 오른쪽 측면·후방 |

새 센서는 **Radar2개**다. 같은 오른쪽 차체 밖(.1m 여유)에 배치하고 75~105°가 겹치도록 했다. 각각3000 points/s, sensor_tick0이며 실제 수신 개수 보장은 아니다. 기존 FrontSensorConfig/RadarSpec/SensorMount, 측정 추출, 좌표변환 구성요소를 재사용한다. 신규 RGB나 학습 모델은 추가하지 않았다. Radar 반사체를 차량으로 확정 분류하는 기능도 없다.

source lane에 정렬한 ego를 기준으로 전후 x=−50,−20,−5,−2,0,2,5,20,50m, 오른쪽 y=1.75,3.5,5.25m, z=.8m의27점을 검사했다. 기존 전방 Radar5/27, 과거 좌측 Radar0/27, 새 두 Radar 합집합27/27이 **기하상** 시야/거리/자기 차체 가림 검사를 통과했다. 전체 체적·지면·모든 차량 높이/점밀도·다른 차량의 가림을 검증한 것은 아니다. CARLA range의 센서 정면 축 경계와 radial depth를 구분해 기존 raw 계약을 유지했다.

차선변경 중 ego가 목표차선에 들어가면 목표차선 왼쪽 일부가 자기 차체 뒤로 이동한다. 새 배치로 전 구간 가시성을 보증하지 못한다. 실제 occlusion은 UNRESOLVED, coverage_complete=False를 유지한다. 근거: `results/analysis/2026-10-12-lane-sensors-offline/geometry.json`. 설치 MapGeoReference 파싱도 로컬 텍스트로만 확인했다. 이번 CARLA 모듈/Client/RPC/서버는 실행하지 않았다.

## 2. 구현과 실제 데이터 계약

| 파일·함수 | 구현 |
|---|---|
| `config/m3_lane_change_sensors.json` | 위험 수집 전용2 Radar 배치·규격·현재50m 관측구역·age .1초·최대512 detections/packet |
| `config/m3_lane_sensor_collection.json` | 향후 ego 정지 수집용 Town06 road40 lane−3 s60 설정, dt .05, MKZ, 최대600표본; 실행 미승인 |
| `src/autonomy/lane_change_sensors.py` — `sensor_configs`, `in_frustum`, `body_occluded` | 센서 identity와 고정 장착값 결합, 명목 시야와 차체 AABB 가림 검사 |
| 같은 파일 — `LaneRiskProducer.produce`, `_packet` | 원본 측정 유효성·동일 frame EgoState 대응, 목표차선 반사체/불확실성 분류, 위험 게이트 생성 |
| `src/autonomy/adapters/lane_change_sensor_adapter.py` — `RadarCollector` | 기존 FrontCallbackBridge/extract_packet 재사용, 최대16 packet 대기, 중복·역순·미래·overflow·길이 불일치 latch, 원본 오류 frame/time 보존 |
| 같은 파일 — `LaneChangeSensorAdapter` | M2ControlAdapter 상속, 실제 spawn/listen 설정 경계, 관측/판단/기존 Controller 연결, full-brake 정지 수집, 소유 actor 정리 재사용 |
| `src/autonomy/lane_change.py` — `assess_safety` | 기존 합성 허용 경로 보존, 별도 SENSOR_RISK_ONLY의 위험/UNKNOWN/INVALID/STALE 차단 입력 허용; 실제 CLEAR는 계속 불허 |
| `tests/test_lane_change_sensors.py` | raw callback부터 GNSS/IMU provider·Adapter·실제 판단/제어 호출까지 대역 검사12개 |

`FrontRadarPacket` 원본 source=SENSOR/frame/timestamp, sensor_id/config_reference, mounting, 대응 Ego stamp, sensor pose(센서 EgoState+고정장착으로 계산), age, 원본 detections를 PacketEvidence에 보존한다. callback은 SensorData.transform이나 대상 actor identity를 읽지 않는다. GT 위치·속도는 producer의 인자에 없다. 출처 표기는 암호학적 인증이 아니라 콜백 identity 결합과 타입/계약 검사다.

각 반사점은 센서 극좌표→기존 강체 장착 변환→센서 EgoState를 사용한 프로젝트 위치→정적 road(s,t)로 변환한다. ego의 도로방향 차체 투영 범위보다 앞이면 FRONT, 뒤이면 REAR, 겹치면 SIDE다. 목표차선 내부 점은 TARGET_RETURN, 경계±.25m는 BOUNDARY_AMBIGUOUS, 다른 차선은 OTHER_LANE_RETURN으로 구분한다. .25m는 초기 기하 모호 구간이며 검증된 확률 오차가 아니다. 높이·영역 밖 또는 자기 차체에 가리는 반사점도 불확실성을 기록한다.

**거리/속도/TTC:** 제공하는 거리 `point_gap_m`은 반사점과 ego 차체의 종방향 간격이다. 차량 중심/범퍼 간격으로 부르지 않는다. 원시 `radial_velocity_mps`는 그대로 기록할 뿐 차선 진행방향 상대속도로 사용하지 않는다. `longitudinal_relative_speed_mps`와 차량 `ttc_s`는 **항상 None**이다. 차량 정체성·크기·관측점 대응이 검증되지 않았기 때문이다.

진단에만 한정해 단일 반사점이 같은 구역/센서에서3개 연속 frame에 있고 횡좌표 변화≤.2m, 실제dt .001~.1초일 때 점의 종방향 차분 `point_track_rate_mps`를 기록한다. 접근 중이면 점이 ego 경계에 도달할 시간 `point_closing_time_proxy_s`도 별도 기록한다. **이는 차량 상대속도/TTC가 아니고 제어 판단에도 사용하지 않는다.** 단일 점이 같은 차량의 같은 표면이라는 보장은 없으므로 POINT_ASSOCIATION_UNVERIFIED다. 다중점·프레임 누락·구역 변화에는 계산을 해제한다. 대규모 tracking/곡선 lead 연구를 재개하지 않았다.

## 3. 안전 상태와 실제 실행 차단

- CLEAR: 생산하지 않는다. 전 구역이 CLEAR로 조작된 SENSOR_RISK_ONLY 입력이어도 NOT_READY다.
- RISK/OCCUPIED: 목표차선 내 유효 반사점이 있으면 보수적으로 위험. 차량인지 분류하지 않았으므로 도로 물체의 오탐도 가능하다. 후방 차량이 빠른지 확정할 수 없어도 후방 목표차선 반사체 자체로 차단한다.
- UNKNOWN: 빈 검출, 누락, current frame 없음, 가림/경계/다른 차선, 자유공간 근거 부족. 빈 packet의 자료 수신 완결과 공간 coverage는 서로 다르다.
- INVALID: source/identity/config/frame·time/Ego 대응/포맷/FOV 위반, 콜백 중복·overflow 등.
- STALE: 원본 측정 age가 .1초 초과. 과거 packet을 현재 frame으로 다시 찍지 않는다.

유효 위험이 있으면 다른 센서가 부족해도 RISK 근거를 유지하되 각 센서 오류도 함께 기록한다. 모두 차선변경을 차단한다. 실제 Adapter는 `offline_synthetic=False`로 고정하고 MOCK packet/Ego를 거부한다. 기존의 합성 CLEAR 테스트 기능은 실제 Adapter에서 사용하지 않는다.

기존 PREPARE→SAFETY_CHECK→EXECUTE→SETTLE→COMPLETE와 중간 위험 시 경로방향 유지/full brake/중단 latch를 유지했다. 실제 센서 관측만으로 EXECUTE에 진입하는 경로는 없다. 이미 이동 중인 상황의 대역 검사에서도 HAZARD_STOP 및 경로 조향+제동을 확인했지만 실제 안전성은 미검증이다.

Adapter `prepare`는 명시적 LANE_SENSOR_COLLECTION_ONLY/정지 s60/10kmh 주행 아님/MKZ 설정을 요구하고, 지도 lane pair 및 실제 정적 차체·센서 attribute를 재확인하도록 구현했다. 센서는 생성 즉시 기존 `_sensors` 소유 목록에 넣는다. `sample_collection`은 기존 GNSS/IMU 수집의 단일 tick과 NO_CATCH_UP을 재사용하고, 센서콜백 대기는 최대.1초이며 추가 tick하지 않는다. GNSS/IMU 초기화 때 full brake, 준비 후 속도>.2m/s이면 STATIONARY_EGO_MOVED로 중단한다. `apply_control`도 throttle0/brake1 외에는 거부한다. `close`는 collector를 봉인하고 기존 sensor/ego 제거·world/weather/view 복원 경로를 호출한다. 이 실제 정리 결과는 아직 미검증이며 향후 Runner는 try/finally와 기존 서버 소유권 도구를 사용해야 한다.

## 4. 집중 오프라인 검사

최종 **80 PASS / FAIL0 / ERROR0 / SKIP0 / exit0**: 신규12 + 기존 차선변경12 + 직접 관련 M1/Behavior/Radar좌표변환56. CARLA/torch/rfdetr/rclpy import 차단, 프로젝트 내부 TEMP/TMP만 사용했다. 전체 프로젝트 회귀나 과거 raw 재감사를 하지 않았다.

검사에는 방향/27개 시야 표본, source/identity/pose/time, FRONT/SIDE/REAR 위험, 다른 차선/경계/자기 차체 가림, 빈/누락/STALE/INVALID, 후방 접근·이탈의 점 진단, MOCK·조작된CLEAR 차단, callback→Adapter→producer→판단→Controller, 센서 등록/attribute/소유 정리 대역, 실제 SensorEgoProvider를 통과한 sample_collection 호출이 포함된다. 새 실제 센서 데이터 성공은 아니다.

후방 합성 점 −20→−19.5→−19m/.05초에서 점 변화율+10m/s, 점 도달시간1.654752초를 계산했다. 원시 radial 값−999m/s를 넣어도 이를 진행방향 속도로 재사용하지 않았고 차량속도/TTC는 None으로 남았다. 위험 판정은 이 수치와 무관하게 유효 목표차선 반사체에서 발생했다.

첫 검사는33개(기존 테스트 클래스 import로12개 중복 수집) 중 fixture 오류1FAIL이었다. 현재시각 literal .15와 원본3*.05의 부동소수점 차이로 엄격한 future/stale 검사에 걸린 사례다. fixture가 원본 clock을 사용하도록 수정했고 freshness를 완화하지 않았다. 중복 수집도 제거했다. 초기 로그를 보존하고21PASS, 추가 통합 후80PASS를 기록했다. 최종 근거는 `results/analysis/2026-10-12-lane-sensors-offline/final-verified.log/json`; 최초 `initial.log/json`을 덮어쓰지 않았다.

재현: 프로젝트 루트에서 다음 명령을 사용한다. 결과 이름은 새 이름이어야 한다.

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -X utf8 -B results/analysis/2026-10-12-lane-sensors-offline/run_tests.py repeat-01 test_lane_change_sensors test_lane_change test_m1 test_behavior test_m3_radar_camera
```

## 5. 미확정 사항과 다음 실제 센서 전용 시험

아직 실제 sensor actor/readback/packet 수신, 자차·다른 차량 가림, 먼 거리 점밀도/미검출, 반사체의 차량 분류/크기/identity, 신뢰 가능한 차선방향 속도와 차량 TTC, 자유공간 CLEAR, 이동 중 양쪽 시야, 실제 Adapter 정리·서버 종료가 미검증이다. **두 Radar가 명목 시야를 갖는다는 사실로 실제 차선변경 준비 완료를 선언하지 않는다.**

별도 승인 후 첫 시험은 ego를 road40 lane−3 s60에 정지시키고 full brake를 유지하는 **센서 수집 전용**으로 제한한다. `config/m3_lane_sensor_collection.json`과 새 Adapter의 prepare/sample_collection/close를 기존 session/launcher/precheck/cleanup에 연결하는 얇은 실행 진입점을 마련해야 한다. 이번에는 새 실행 CLI나 서버를 호출하지 않았다.

1. 수신 확인: 실제 정적차체/장착 요청/attribute/sensor identity, GNSS/IMU와Radar 원본 frame/time, 최대age, callback개수·누락을 확인한다. 빈 공간의 기대 상태는 UNKNOWN이다.
2. 목표차선 lane−4 전방 s80, 측면 s60, 후방 s40에 소유한 시험차량을 **각각 따로** 배치한다. 명시된 구역에서 반복되는 TARGET_RETURN/RISK와 제동 유지가 관측돼야 한다. GT는 별도 평가 파일에서 반사점이 차량 표면/영역과 맞는지 비교하는 용도로만 사용한다. 생산자가 actor ID를 받지 않는지 재확인한다.
3. 별도 접근 상황: ego는 정지, 후방 시험차량만 승인된 짧은 구간에서 접근한다. 점 추적 진단과 원시 radial을 독립 GT와 비교해 오차·대응 실패를 측정한다. 속도/TTC가 아직 None이면 이를 기능 실패나 성공으로 위장하지 않고 **측정 미구현**으로 기록한다. 목표차량의 정지선·기간·감독 중단조건을 실행 전에 확정한다.
4. 가림/콜백 누락/지연 및 다른 차선 차량을 시험한다. 가림 때문에 위험점이 사라져도 CLEAR가 나오면 FAIL이다. UNKNOWN/INVALID/STALE와 full brake를 유지해야 한다. 안전상태 판정과 센서 검출 성능을 별개로 평가한다.
5. 각 수집은600frame/30초 이내, 충돌/비정상 ego 움직임/collector 위반이면 중단한다. 기존 소유 actor 정리·world 복원·Runner/소유 서버 종료·포트 해제 게이트를 적용한다. 준비되지 않은 센서 관측을 근거로 다음 세션이나 차선변경을 시작하지 않는다.

센서 유효성 확인만으로 차선변경을 허용하지 않는다. 신뢰 가능한 자유공간 근거와 전체 이동 구간 coverage가 마련된 뒤에만 별도 승인으로10km/h 실제 차선변경 시험을 검토한다. 이번 작업은 추가 실행 없이 종료한다.
