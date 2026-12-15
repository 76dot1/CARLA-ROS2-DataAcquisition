# 신호 없는 직선 PI 비교시험 — 오프라인 구현·검증

작성일: 2026-10-10. **OFFLINE IMPLEMENTED / STATIC MAP VERIFIED / ACTUAL NOT_RUN.**

기존 Controller·Behavior·Localization·ROI/HSV·GREEN2·freshness·Urban runner와 성공 설정을 수정하지 않고 전용 시험 구조를 추가했다. 기존 적분 정책 `baseline`과 후보 `release_positive_on_target`을 같은 runner에서 선택한다. 합성 입력과 설치된 로컬 Map만 사용했으며, CARLA 서버 실행·Client 생성/접속·world.tick·actual은 0회다.

이 문서의 지도 위치와 새 평가 정의는 실제 파일럿 승인 시 검토할 제안이다. 단위검증 완료가 실제 속도 성능 PASS를 뜻하지 않는다. 대표 평가환경은 A 도시형/B 다차선의 두 개를 유지한다. 이 직선은 제어 알고리즘 시험조건이다.

## 이전 판정과 이번 변경 경계

- 초기 A 원인 분석 B — 부분 확인, 초기 13표본=GREEN1 대기 3+RGB UNKNOWN 10, frame 35355 이전 119개 명령 동일이라는 저장 분석을 유지한다. 이번에 그 전체 분석을 다시 실행하지 않았다.
- 10/10 Baseline Endpoint actual PASS, 후보 Urban 기능 PASS / 공식 속도성능 NOT_EVALUATED / 종합 D 유지. Controller 기본은 Baseline이며 후보를 채택하지 않았다.
- Overshoot와 신호 ROI 관측 문제는 각각 OPEN ISSUE다. 곡선 lead RESEARCH/PAUSED, M3 전체·M4·M5 미완료를 유지한다. 35km/h와 정상 IN_ODD 성공률 90%는 최종 목표이지 달성 수치가 아니다.
- 기존 기능 파일 변경 0. 신규 기능·설정·테스트 파일 16개와 이 보고서를 추가하고, 기존 상태문서 5개에만 원문을 보존하며 누적한다.

## 추가 파일과 실제 호출 관계

|파일|주요 함수·역할|
|---|---|
|`src/autonomy/m3_pi_straight.py`|`validate_plan`, `compare_plans`, `make_control`, `MeasurementWindow.observe`, `initial_gate`, `measurement_interference`. 시험 계약과 측정창|
|`src/autonomy/adapters/pi_straight_map.py`|`build_document`, `validate_geometry`. 서버 없는 정적 지도·방향·연결·차체 검사|
|`src/autonomy/adapters/pi_straight_adapter.py`|`StraightPIAdapter`, `physics_record`. 기존 GNSS/IMU·Front 수집·pacing·명령변환·cleanup을 상속하고 시험 전용 검사 추가|
|`scripts/run_m3_pi_straight.py`|`load_inputs`, `execute`. 독립 Controller 생성, 단일 시도, 명령/측정/종점/정리 기록|
|`src/autonomy/m3_pi_metrics.py`|`window_metrics`, `evaluate_rows`, `evaluate_folder`, `compare_runs`. 새 직선 원본만 평가|
|`scripts/evaluate_m3_pi_straight.py`|두 새 실행 폴더에 동일 평가기를 적용하고 새 평가 파일 생성|
|`src/autonomy/pi_trial_io.py`|`TrialWriter`, `write_json_new`. 원본을 덮어쓰지 않는 JSON/JSONL 저장|
|`config/m3_pi_straight_route.json`|241개 정규 지도 주소와 경로, 차체 계획 제원|
|`config/m3_pi_straight_baseline.json`, `config/m3_pi_straight_candidate.json`|정책 선택 한 키만 다른 실행 설정|
|`config/m3_pi_straight_criteria.json`|실제 실행 전 검토할 계산 정의·숫자 기준 고정|
|`tests/pi_straight_support.py`|합성 센서 상태·제한된 외부 객체 대역; 차량 동역학 모델 아님|
|`tests/test_m3_pi_straight.py`|설정·runner·Controller·실제 명령변환·writer·실패/정리 연결|
|`tests/test_m3_pi_metrics.py`|손계산 가능한 ZOH·오차·경계·미도달·명령 전환 검사|
|`tests/test_m3_pi_straight_map.py`|설치 지도와 실제 `carla.Map` 로컬 파싱 검사|
|`tests/test_m3_pi_boundaries.py`|실제 SensorEgoProvider 연결, GT 분리, 물리 제원 기록, Baseline 명령 회귀·쌍 조건|

```mermaid
flowchart LR
  S[GNSS/IMU] --> L[기존 SensorEgoProvider]
  L --> U[기존 UrbanEgoControl]
  M[정적 신호 부재 검사] --> U
  U --> C[기존 Controller: 정책만 선택]
  C --> A[기존 명령 변환과 차량 적용]
  A --> W[새 실행 로그]
  G[GT 평가·도로 경계·환경 감독] --> W
  G --> X[위반 시 중단]
  W --> E[공간창·시간창 평가]
```

그림은 구현과 오프라인 연결 검증 범위다. 실제 폐루프 성공을 표시하지 않는다. GT 속도는 Controller나 Localization에 전달하지 않는다. 시험의 `lead=None`은 명시적 비활성 설정이고, 신호는 유효 GREEN으로 조작하지 않는다. 신호가 없는 정적 경로에 한해 기존 빈 `RouteSignals` 관리자가 `relevant=False/state=UNKNOWN`을 반환한다. 별도 GT 환경 감독은 예상 밖 차량·보행자·관련 신호 발견 시 중단만 할 수 있다.

## 지도·차선·정지 공간

설치 파일: `D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town02.xodr`.
SHA256: `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`.

|항목|로컬 Map 검사 결과|
|---|---|
|도로/차선/section/junction|road 12 / lane -1 / section 0 / junction -1|
|정규 OpenDRIVE s|25.0→145.0m, 증가 방향, 같은 차선 내부|
|경로 표본/평면 길이|0.5m 간격 241점 / 120.005856088m|
|시작 내부 좌표|x=156.498641968, y=-105.436973572, z=0m; yaw=-3.140913281rad|
|방향과 연결|0.25m 간격에서 `next(0.25)` 연결과 road/lane/section 일치 확인|
|경로 분류|완전한 수학적 직선이 아닌 매우 완만한 직선 구간. 총 heading 변화 절댓값 합 약 0.323715°|
|높이/기울기|지도 표본 z 변화 0m, 최대 절대 종단 기울기 0. 로컬 지도 기준이며 실제 차량 pitch/접지와 별개|
|곡률 속도제한|기존 `curvature_profile` 최소값 5.555555556m/s, 20km/h를 낮추지 않음|
|도로 폭/차체 최소 횡방향 여유|4m / 1.075906274m|
|40.1m 뒤 잔여 길이|79.905856088m|
|기존 종점 cap이 20km/h를 낮추기 시작하는 진행량|109.467790245m|
|이상적인 최종 정지 중심 목표|경로 끝 0.25m 전, 약 119.755856m|
|도로 시작~초기 뒷범퍼 여유|약 22.547520m|
|경로 종점~도로 끝, 앞범퍼 포함 여유|약 29.260414m. 정지 목표는 이보다 0.25m 앞|

[지도 후보 조사](../results/analysis/2026-10-10-pi-straight-offline/map-survey.json), [최종 기하 검사](../results/analysis/2026-10-10-pi-straight-offline/geometry-check.json).

road 12의 전체 `signals`에 signal/signalReference가 없음을 XML에서 확인했다. 선택 구간은 다른 road나 교차로로 넘어가지 않는다. 초기 조사표의 단순 yaw 범위는 ±180° 표현 경계 때문에 360°처럼 보일 수 있다. 최종 검사는 각도 차이를 감싼 실제 변화량과 기존 곡률 함수를 사용한다.

차체는 기존 Endpoint actual의 `front/config.json`에 기록된 8개 local corner를 사용했다. 각 0.25m 지점에서 8개 모서리의 도로·차선·section·junction·폭을 확인했다. 이는 중심선을 따라 놓인 **계획 자세** 검사다. 실제 차량의 편향·roll/pitch·접지·bbox는 LIVE_PRECHECK_REQUIRED다. 새 adapter는 실제 bbox를 대조하고 매 tick 전체 모서리를 검사한다. 여유<0이면 기존 방식대로 중단하며, 최종 주행 합격 여유는 전체 기록에서 ≥0.4m다. 중앙점만으로 PASS하지 않는다.

실제 준비에서는 현재 모든 신호 actor의 stop waypoint를 수집한다. road12/lane-1에 하나라도 있거나 경로점 근처 8m에 정지선이 있으면 차단한다. 이것은 신호를 삭제하거나 무시하는 예외가 아니다. 로컬 검사에서 이 실제 actor 조회는 수행하지 않았다.

## 평가 시작·공간창·시간창·종점 구분

**0m 정의:** 최초 정상 CRUISE 양의 throttle 명령이 성공적으로 반환된 cycle의 센서 경로 진행량을 `s0`로 저장한다. 거리 평가값은 `sensor_progress−s0`이며 spawn/route 원점과 무조건 같다고 가정하지 않는다. 출발 gate에서 센서/GT 위치가 route 원점 0.05m 이내, 각 속도≤0.2m/s, 각 yaw가 출발 방향 0.5° 이내인지 확인한다.

**t0 정의:** 위 cycle의 GNSS/IMU 기반 상태와 평가 GT가 공유하는 frame의 시뮬레이션 timestamp다. 해당 상태는 명령을 보내기 전에 관측한 상태다. 명령의 요청/반환 monotonic 시각과 성공 플래그를 따로 남긴다. CARLA 내부에서 실제 actuator에 적용된 서브스텝 시각을 직접 측정했다고 부르지 않는다.

**주 공간창:** 최초 throttle부터 센서 상대 진행량 40.1m를 처음 넘는 상태까지다. 경계 표본은 직전 ZOH 구간을 닫는 데 사용하며 그 표본의 새 명령/속도로 다음 구간을 추가하지 않는다. 위치를 선형 보간해 가상의 40.1m 도달시각을 만들지 않는다. 따라서 마지막 held 구간은 실제 40.1m 통과 뒤 첫 관측 시각까지 포함할 수 있고, 넘친 거리와 센서/GT 상대 진행량을 기록한다. GT 진행량은 독립 평가이며 제어·종료 경계에 공급하지 않는다.

**시간 보조창:** `t0~t0+15.0초`, 후기 오차 창은 `[t0+10,t0+15)`로 고정했다. 이는 과거 8.15초/38.0035m 최고속도 직후 끝나는 40.1m 창의 짧은 후속 관측을 보완한다. 두 정책의 공간창 길이는 같아도 시간은 다르므로 같은 시간의 응답도 함께 본다. 새 실제 승인에서 이 추가 정의를 검토해야 한다. 15초가 모든 장기 진동/정착을 증명한다는 뜻은 아니다.

20km/h를 처음부터 15초 유지해도 이동거리는 약 83.333m다. 선택 경로의 종점 cap 시작 109.468m까지 약 26.134m가 더 있다. 이는 계획 계산이며 과속에 대한 보장은 아니다. 실제로 15초 이전 cap이 개입하면 비교 조건이 깨진 것으로 기록하고 중단한다. 결과를 보고 시간/거리를 자동 연장하지 않는다. 느린 가속의 시작점을 옮기지도 않는다.

**종점:** 공간창이 끝나도 주행을 종료하지 않는다. 같은 경로를 따라 시간창까지 기록하고 기존 `endpoint_target`의 `sqrt(3*max(remaining−0.25,0))` 제한과 기존 PI로 감속한다. `EndpointCompletion(required_signals=0)`을 재사용해 센서/GT 각각 종점 평면거리≤0.5m, 잔여거리 절댓값≤0.5m, 속도≤0.2m/s를 연속 관측 1초 이상 유지해야 한다. 정상 endpoint target=0/stop_required, throttle=0/brake>0, 명령 적용 완료와 차체 조건도 필요하다.

정상 정지 판정 후 finally에서 하는 긴급제동은 별도 필드이며 정상 정지를 대신할 수 없다. 측정 이후 종점 제동은 속도시험 지표에 포함하지 않는다. 측정 중 안전제동/신호·곡률·종점 cap 개입은 삭제하지 않고 교란/실패로 보존한다.

## 두 정책의 동일 조건

두 JSON의 정규화 차이는 문자열 키 `controller_integral_policy` 한 개다. run_id는 설정 안에 넣지 않고 새 출력 폴더 이름으로 기록한다. 형식을 boolean으로 바꾸지 않았다. `compare_plans`는 seed·경로·renderer·시간 한도 등을 추가로 바꾸면 거부한다.

매 실행 `make_control`이 실제 공용 Controller를 새로 만든다. integral=0, previous_target=None을 기록한다. gain, 적분 한계, 포화·목표감소·정지 초기화, 조향, 기존 target 제한식은 전혀 바꾸지 않았다. 이전 차량/제어기 상태를 다음 정책에 넘기지 않는다.

N0/seed2042 GNSS/IMU와 기존 SensorEgoProvider, 4개 제어 startup cycle, 기존 Front RGB/radar 수집·초기화 및 단일 소비자, 기존 화면 follow와 10-cycle 콘솔 표시, dt0.05/NO_CATCH_UP을 두 시험에 동일하게 적용한다. Front는 수집 부하·증거용이며 detector와 신호 ROI 추론은 실행하지 않는다. Urban과 같은 정책의 인지 시험이라고 해석하지 않는다. Autopilot/강제속도/주행 중 teleport 호출을 추가하지 않았다.

실행은 source manifest, 경로·평가기준 해시, 실제 물리 제원 전체의 공개 데이터 필드, bbox, wheelbase/최대조향, settings/weather/버전, 초기 센서/GT 상태를 남긴다. 쌍 평가에서 공통 항목 일치와 초기 위치 차이≤0.05m, yaw 차이≤0.5°, 속도 차이≤0.05m/s, Controller 초기 상태를 검사한다. 실제 센서 attributes·준비 로그·collector 오류·callback 수·부하는 별도 결과 파일로 보존하고 파일럿 전후 검토한다. 같은 seed만으로 동일 궤적이나 실제 부하의 완전 일치를 보증하지 않는다.

## 평가 수식과 판정

[검토할 고정 기준](../config/m3_pi_straight_criteria.json)은 `PROPOSED_FOR_ACTUAL_REVIEW_NOT_ACTUAL_APPROVAL`이다. 과거 Urban 평가 파일을 수정하지 않았다.

구간별 표본 i의 속도오차는 `e_i=3.6*v_i−20` km/h다. 가중치는 다음 실제 timestamp까지의 길이 `w_i`이며, 시간창 마지막 구간은 15초 경계에서 자른다. `MAE=sum(|e_i|w_i)/sum(w_i)`, `RMSE=sqrt(sum(e_i²w_i)/sum(w_i))`다. 마지막 실제 관측 뒤의 시간을 만들어 더하지 않는다. 이 방식은 **ZOH(다음 표본까지 현재 값을 유지하는 계산)**이며 과거 Urban의 표본 평균 정의와 다르므로 수치를 섞지 않는다.

|항목|새 직선의 명시적 정의|
|---|---|
|최고속도/초과량|각 창의 실제 held 표본에서 센서/GT 각각 max, `max(0,peak−20)`|
|초과시간/구간|센서/GT 각각 `v*3.6>20`인 ZOH 길이와 연속 에피소드. 두 창을 합산해 이중 집계하지 않음|
|도달시간|최초 각 센서/GT 표본 `v*3.6≥20`의 timestamp−t0. 보간 안 함|
|가속 포함 오차|각 전체 창의 시간 가중 MAE/RMSE|
|가속 과도 구간|t0~최초 GT 목표 도달. 미도달이면 관측창 전체|
|도달 뒤 추종오차|각 창의 최초 GT 도달~끝에서 센서/GT 각각 계산. 미도달이면 미정의|
|후기 오차|고정 10~15초 구간. 이 구간이라는 이유만으로 정착했다고 부르지 않음|
|정착 진단|센서/GT 둘 다 ±0.5km/h 안에서 연속 실제 관측 1초. 없으면 NOT_CONFIRMED. 필수 성능 gate로 승격하지 않음|
|불필요 제동|센서·GT 모두≤19.5km/h인 정상 측정 표본에서 brake>0. 에피소드 0개 요구|
|정상 과속 보정 제동|센서>20km/h인 brake>0 표본. 불필요 제동과 분리|
|그 외 제동|위 둘에 속하지 않는 제동을 별도 기록하여 누락하지 않음|
|작은 명령 변화|엄격한 >0 전환도 기록. 유의한 직접 교대는 인접 throttle≥0.01↔brake≥0.01이며 중립은 연결을 끊음. 이는 새 **평가 전용** 기준으로 제어 출력에 deadband를 넣지 않음|
|진동 기준|각 창에서 유의한 교대의 `[t,t+1s)` 최대<4회, 센서≥20의 진입·이탈 경계 합≤2회|
|자료 결함|중복·누락·역행 frame/time, 불법 source/valid/stamp, 비유한 수, 명령 미적용은 INVALID. 삭제/보간/재시작으로 통과시키지 않음|

후보의 절대 기준은 **공간창과 15초 창 각각** 센서/GT peak≤21km/h, GT 초과 ZOH≤1초, 최초 GT 도달≤5초, 불필요 제동0, 위 진동 기준이다. 표현 오차 때문에 dt/시간 경계 검사에만 최대 1μs를 사용하며 속도 기준을 완화하지 않는다. 센서 도달시간도 별도로 보고한다.

추종오차 ‘악화 없음’은 새 쌍의 **각 창·센서/GT·MAE/RMSE 모두** 소수6자리 반올림 후 후보≤새 Baseline으로 정의했다. 총8개 비교다. 과거 Urban의 1.396892/1.514676을 새 직선 Baseline으로 재사용하지 않는다.

세 판정은 독립이다.

1. **자료/조건:** 유효성, 두 고정 창 완료, 목표20 유지, 동일 조건을 검사한다. 교란은 NOT_COMPARABLE/NOT_EVALUATED 원인을 남긴다.
2. **주행/종료:** 전체 차체·collision·invalid·중단·명령 적용·정상 endpoint·cleanup·복원과 새 서버 종료 증거가 필요하다. runner는 서버 종료 전 `FUNCTIONAL_PASS_PENDING_SERVER_EXIT`까지만 기록한다.
3. **후보 성능:** 유효한 시험에서 목표 미도달은 FAIL이다. 느린 주행 때문에 거리창을 끝내지 못했어도 정상 15초 관측에서 미도달이 확인되면 별도 성능 FAIL을 남긴다. 정착 미확인은 진단에 명시하며 ‘정착 성공’ 주장을 금지한다.

Baseline이 22km/h를 관측해도 비교자료를 자동 무효화하지 않는다. 21km/h를 새 clamp나 Baseline 조기 중단 기준으로 넣지 않았다. 안전·센서·도로·시간 제한은 별개다. 후보 비교가 통과해도 실제 scope에서는 서버 종료 미확인 상태를 표시하며, 합성 검사에는 `OFFLINE_SYNTHETIC_PASS`를 사용한다. 자동 채택은 없다.

## 저장·실패·재개

새 output 폴더는 `exist_ok=False`로 생성한다. 기존 output으로 다시 실행하면 준비 전에 거부한다. 정상 로그는 `control.jsonl.partial`에 기록·flush하고 완전 파싱한 뒤에만 `control.jsonl`로 확정한다. JSON은 `.pending`에 쓰고 fsync/파싱 후 확정한다. 실패한 partial/pending을 삭제하거나 덮어쓰지 않는다.

명령 시도/반환/완료를 따로 세고, 적용 예외가 생긴 cycle도 가능한 범위에서 기록한다. 주 오류와 cleanup/저장 등 부수 오류를 분리한다. 최종 result 저장 실패도 API 반환 status를 FAIL로 바꾸고 별도 save-failure receipt를 최선 노력으로 남긴다. 디스크 자체에 전혀 쓸 수 없으면 파일 보존을 보증할 수 없으므로 호출자가 반환 오류를 기록해야 한다.

timeout·KeyboardInterrupt·예외 시 finally에서 긴급제동·자기 actor cleanup·설정 복원 검사를 한다. 재시도 루프는 없다. 사전조건 실패/저장 실패를 빈 결과 PASS로 바꾸지 않는다. 기본 CLI는 파일 검증만 하고 `--actual-authorized`가 없으면 Client를 만들지 않는다. 이 플래그는 사용자의 별도 실제 실행 승인을 대체하지 않는다.

작업 디렉터리: [오프라인 증거](../results/analysis/2026-10-10-pi-straight-offline/). 작업 전 재사용 코드/설정/테스트/문서 300개를 사본과 SHA256으로 보존했다. 이전 복구 manifest를 참조했고 무관한 대용량 raw 전체를 복사·재해시하지 않았다. `01-geometry-complete`~`05-report-complete`의 작은 단계 기록에 입력/소스/출력 해시를 남긴다.

## 실제 검사 결과와 한계

|검사|결과|
|---|---|
|첫 신규 검사|28 PASS, 이후 경계 확장34 PASS; 각 FAIL/ERROR/SKIP0, exit0|
|관련 전체 회귀 `regression-01`|527개 고유 ID PASS, FAIL/ERROR/SKIP0, exit0. 중복 ID 8개는 한 번만 실행|
|마지막 시험 전용 코드 검사 `tests-04-final`|35 PASS, FAIL/ERROR/SKIP0, exit0. 물리 제원 전체 기록·적용시각·독립 GT 진행량·합성 판정 표기 보강 후 검사|
|중복 없는 최종 범위|기존493+신규35=528개 고유 ID. 마지막35개를527개에 단순 가산하지 않음|
|Baseline 저장 명령 회귀|기존 endpoint-01의 첫171행 중 STARTUP4개 제외167명령/stamp 재현. 전체 과거 분석 재실행 아님|
|실제 Localization 연결|합성 GNSS/IMU→기존 SensorEgoProvider→기존 Controller 연결, GT 속도 변경에도 적용 명령 동일|
|명령·저장·평가기 연결|462행씩 합성2개를 독립 새 폴더에 보존. 19.8km/h 미도달 자료를 의도대로 성능 FAIL로 판정|
|Client 경계|Map 검사와 테스트 프로세스에서 Client 생성 함수를 차단, 시도0/접속0/actual0|
|환경|기존 Python3.12.14; 프로세스 전용 프로젝트 내부 TEMP/TMP/TMPDIR. 전역 권한·환경설정 변경0|

[전체 고유 ID와 회귀 로그](../results/analysis/2026-10-10-pi-straight-offline/regression-01/result.json), [최종 신규 검사](../results/analysis/2026-10-10-pi-straight-offline/tests-04-final/result.json), [합성 연결 증거](../results/analysis/2026-10-10-pi-straight-offline/synthetic-rehearsal/receipt.json).

회귀 콘솔의 `Session save failed: disk full`은 기존 `test_m1_session.py`의 저장 실패 주입 검사 메시지다. 이번 실제 디스크 오류나 테스트 실패가 아니다. 원문 로그를 보존했다. 합성2개 기록은 중간 CLI 연결 검증 소스 manifest를 포함하며, 마지막 소스의 연결은 `tests-04-final`에서 재검증했다. 기존493개의 공용 코드·테스트는 전체 회귀 이후 변경하지 않았다.

실행 명령은 `D:/CARLA/client-check/Scripts/python.exe -B -X utf8 results/analysis/2026-10-10-pi-straight-offline/run_tests.py ...`이며 정확한 모듈 목록/고유 ID/소스 해시는 각 receipt에 있다. 모델 추론·환경 설치·실제 주행·Git stage/commit/push/reset/clean/stash·Notion 갱신은 하지 않았다.

**LIVE_PRECHECK_REQUIRED:** 실제 현재 actor/정지선, CARLA map hash/버전, 차량 bbox·모든 물리 필드 직렬화와 일치, GNSS/IMU/Front 실제 attributes와 준비 상태, 시작 자세·속도, 실시간 callback/저장 부하, 센서/GT 차체 경계, 새 세션 소유권·서버 정상 종료/포트 해제. 로컬 Map PASS나 합성 시험이 이 항목을 대신하지 않는다.

## 다음 actual 파일럿 — 제안, 현재 미승인

단일 승인 요청은 **새 직선 Baseline 1회 → 후보1 1회의 최대 한 쌍**이다. 새 15초 보조창, 시간 가중 오차, 0.01 유의 명령 기준을 포함한 이 고정 기준과 위치를 먼저 검토한다.

1. 실행일을 사용해 `results/m3/m3pi-YYYYMMDD-straight-baseline-01`과 `...-candidate-01`, 별도 checks 폴더를 미사용 경로로 고정한다. 승인된 소스/설정/평가기준 해시를 두 run 전에 기록한다. 기존 Urban actual을 Baseline으로 대신 쓰지 않는다.
2. Baseline부터 실행한다. 새 소유 세션을 확인하고 Town02 준비, 빈 actor/지도·정지선 검사, 독립 spawn/센서 초기화/Controller 초기 상태를 검증한다. 서버는 한 번에 하나만 운용한다. runner 최대1200 ticks(제어 관측60초), wall180초이며 자동 연장하지 않는다.
3. 정상 종료·자료 완전성·안전·복원·서버 exit0·포트 해제를 확인한다. Baseline의 후보 성능 기준 미달(예:22km/h)만으로 두 번째를 막지는 않는다. 공통 안전·자료·환경 오류이면 후보는 NOT_RUN으로 남기고 원인 검토 없이 강행하지 않는다.
4. 다음 실행은 새로 준비한 세션·새 actor·새 provider·새 Controller를 사용한다. 실제 초기조건과 물리/센서 설정을 재확인하고 같은 runner에서 정책 한 키만 후보로 바꾼다. 두 번째도 별도 서버 종료 receipt를 남긴다. 라이브 물리 데이터를 동일하게 기록하지 못하면 비교를 차단한다.
5. 실패·미평가를 포함한 모든 시도와 0/1 유효 쌍을 보고한다. 보충 실행·성공할 때까지 반복·사후 창 변경·튜닝은 금지한다. 한 쌍은 통계적 강건성이나 최종 성공률90% 근거가 아니다. 본 반복 횟수는 파일럿 시간·분산을 검토한 뒤 본평가 전에 정한다.

기존 후보 Urban 기능 PASS는 유지한다. 직선 결과 이후 Urban 회귀 추가 실행이 필요한지는 별도 판단하며 이번 파일럿에 자동 포함하지 않는다. 실제 실행의 벽시계 시간·새 최고속도·정착 여부는 NOT_MEASURED/NOT_VERIFIED다.

## 최종 보존 확인

[최종 보존·검사 종합 receipt](../results/analysis/2026-10-10-pi-straight-offline/final-preservation.json)에 시작/종료 Git 목록, 재사용 300파일의 변경, 이전 분석/복구 manifest 대조와 최종 테스트 ID를 기록한다. 승인된 상태문서 누적 외 기존 파일 변경이나 원본 손실을 허용하지 않는다. GitHub 원격 main은 NOT_VERIFIED, OneDrive는 OUT_OF_SCOPE이며 이번 로컬 작업을 막는 사유로 사용하지 않았다.

현재 단계는 **시험 구조의 오프라인 완성**이다. 실제 주행 승인 전 여기서 멈춘다.
