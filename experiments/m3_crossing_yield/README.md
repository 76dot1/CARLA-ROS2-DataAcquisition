# M3 교차차량 양보 — 독립 오프라인 후보

재개69 지시 D절에 따라 M4 준비 장애 종료 후 구현했다. **기본 DISABLED, 운영 Adapter import 0, 실제 인지·CARLA·주행 NOT_RUN**이다. 기존 `src/autonomy`·M4 manifest·Controller·Behavior·센서 코드는 수정하지 않는다.

## 구현한 기능

- `CrossingObservation` / `CrossingTrack`: source/frame/simulation time, 센서 출처, 지도 충돌구역 및 좌표계 ID, 객체 중심/차체 반크기/평면 속도/위치 불확실성, coverage·가림·자유공간 근거와 검토 시간 범위.
- `occupancy_interval`: 고정 지도 좌표의 사각 충돌구역과 차량 footprint의 제한된 등속 예측 교집합. x/y 각각 진입·이탈 시각을 계산한 뒤 `[0, horizon]`과 교차한다. 정지 객체·경계 접촉·반대방향·다른 측면 통로를 구분한다.
- `CrossingYield.evaluate`: YIELD→HOLD→RELEASE 또는 UNKNOWN/FAULT. 위험 시 기존 목표속도와 `sqrt(2*a*max(0, stop_gap-buffer))` 중 최솟값을 사용한다. 목표점과 기존 lead/signal 이유를 유지한다. 경계 통과·invalid·stale·시계역행/중복·관측 공백은 FAULT latch로 자동 재개하지 않는다.
- 위험이 사라졌다는 사실만으로 해제하지 않는다. 신선한 전체 관측·가림 없음·별도 자유공간 근거·충분한 horizon·정지 상태에서 연속 clear 유지가 있어야 RELEASE한다. 빈 검출만 있으면 UNKNOWN/정지. 해제 뒤 관측 소실도 즉시 정지하며 다시 clear hold가 필요하다.
- 원시 Radar radial velocity를 x/y 속도로 사용하지 않는다. 속도 추정이 없거나 종류가 잘못되면 UNKNOWN. GT/MOCK source는 정상 관측 입력으로 거부한다.

## 사용 범위 및 미검증

`offline_enabled=True`는 합성 검사만을 위한 명시적 선택이다. 해당 인자는 차량 실행 권한이 아니며 이 모듈에는 apply_control/ROS/CARLA 경로가 없다. `MotionTarget` proposal과 기존 Controller의 로컬 계산까지만 연결했다.

테스트의 `.1s freshness / 4s horizon / 1s clear hold / 2m/s² 감속 / 2m buffer / .2m/s 정지`는 명시적인 합성 예시다. 실제 승인·튜닝 값이 아니다. 등속·사각 footprint 예측은 가속/회전/인지 오차 전파를 재현하는 차량 모델이 아니며 실제 제동 거리/안전성 보장이 없다. stop_gap은 경로를 따른 ego 앞 범퍼~지도 정지경계 거리이며 실제 adapter에서 sensor EgoState와 지도 기준으로 생성해야 한다. GT 주입을 허용하지 않는다.

**실제 센서 producer, 지도 conflict-zone binding, Cartesian 속도 신뢰성, free-space 증거, 실제 ODD 검증은 미구현/미검증이다.** 문자열 free_space_evidence가 실제 근거를 인증하는 것은 아니다. 운영 연결 전에 독립 producer 계약과 근거 검증이 필요하다. 과거 M3 lane-change CLEAR NOT_READY를 이 모듈로 우회하지 않는다.

## 검증

`D:\CARLA\client-check\Scripts\python.exe -X utf8 -B -m unittest discover -s experiments/m3_crossing_yield -p test_crossing_yield.py -v`

재개69 첫 실행 **26 PASS**, CARLA/ROS/모델 추론0. 원본 로그: `results/analysis/2026-10-12-m4-system-integration/resume-69/m3-crossing-tests-01.log`.
합성 입력은 Source.SENSOR 형식 계약을 검사하지만 실제 센서 자료가 아니다. `offline-demo.json`은 손으로 지정한 독립 입력에 대한 계산 추적이며 새로운 차량 궤적/주행 성능이 아니다.

다음 최소 기능 작업: 같은 관측/충돌구역 분리 구조에 **비신호 횡단보도 단일 보행자 점유·이탈 확인**을 별도 계약으로 추가하고, 이후 교차차량 센서 producer를 연결한다. 보행자를 선행차 슬롯에 넣거나 미검출만으로 횡단 종료를 선언하지 않는다. 측후방 차선변경은 기존 risk producer와 CLEAR NOT_READY를 유지한다.
