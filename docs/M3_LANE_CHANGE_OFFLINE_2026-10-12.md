# 환경 B 첫 차선변경 구현 — 오프라인 결과

## 현재 판정

경로 생성, 관측 계약, 상태 전이, 기존 판단·제어 연결 **오프라인 PASS**. 실제 차선변경 및 측후방 인지 **NOT_READY / NOT_RUN**. 새 기능은 M3 체크포인트 이후의 별도 미커밋 작업이다. 기본 Controller는 Baseline이며 기존 소스·이득·신호·종점 평가기준을 변경하지 않았다.

속도제어는 **PAUSED**다. C1/C2/C3 실제 성능 FAIL, C4 오프라인 완료·actual NOT_VERIFIED, overshoot 및 감쇠 후 anti-windup 위험 OPEN을 유지한다. 최종 목표는 환경 A/B, 35km/h, 정상 IN_ODD 성공률 ≥90%다. 이번 10km/h는 새 기하의 초기 시험 목표이며 달성 속도나 허용 최고속도 판정이 아니다.

## 1. 실제 지도와 경로

- 설치 원본: `D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town06.xodr`.
- SHA256: `a90b613175fa837fdc128ddfaf5ddad25797b128fdbd8cd945974bc21a60496e`.
- Town06 **road40 / section0 / junction−1 / lane−3 → lane−4**, s40→170m. 두 차선 폭 각각3.5m, vectorLane travelDir=forward, 공유 경계 broken / laneChange=both.
- 원본 road 길이470.5800095m, 단일 직선·단일 laneSection·폭/offset 일정·경사/횡경사0, signal/signalReference0. predecessor는 junction1187, successor는 road71이나 시험 경로와 전 차체는 연결부에 도달하지 않는다. 가장 가까운 기록 object는 s181.495m로 종점170m와 차체 범위 밖이다.
- Town02/01의 초기 직선 인접차선 필터에서 적합 구간을 찾지 못했고, Town04 road38은 약6%까지의 경사 때문에 제외했다. 모든 지도에서 모든 가능한 경로를 조사했다는 뜻은 아니다.
- 원본 road40만 추출한 `tests/fixtures/town06_road40.xodr`와 설정에 전체/추출본 hash를 분리해 저장했다. 새 경량 route/config이며 기존 Urban/직선 PI 설정과 독립이다.

| 구간 | OpenDRIVE s | 역할 |
|---|---:|---|
| 준비 | 40→70m | 출발 차선 유지, s60m부터 SAFETY_CHECK |
| 횡방향 이동 | 70→120m | 같은 방향 인접 목표 차선으로 이동 |
| 목표 차선 진입 | 120m | 횡이동/방향 변화율0으로 연결 |
| 안정화 | 120→145m | 목표 차체 포함·중심 오차≤.2m·방향오차≤3°를 연속1초 확인 |
| 종점 여유 | 145→170m | 기존 endpoint_target 적용; COMPLETE와 목적지 정지 성공은 별개 |

좌표는 OpenDRIVE의 오른손 XY=프로젝트 XY다. CARLA 좌표를 비교할 때에만 y/yaw 부호를 반전했다. 로컬 `carla.Map`의 10개 기준점과 인접 lane API를 교차 확인: 최대 평면 오차 **0.000016002m**, 각 위치 road/lane/section/비교차로·인접차선 일치. **Map만 사용했고 Client/world/tick/RPC/서버를 생성하지 않았다.** 근거 `results/analysis/2026-10-12-lane-change-offline/local-map-crosscheck.json`.

횡방향은 `u=clip((s−70)/50,0,1)`, `b(u)=10u³−15u⁴+6u⁵`, `t=1.75−3.5b(u)`다. 양끝 1·2차 미분0이며 yaw와 곡률을 미분에서 계산한다. `Route`에는 .5m 간격261점을 전달한다. 길이 **130.174431m**, 관측 최대곡률 **0.00804232/m**, 10km/h에서 명목 횡가속 약 **0.06205m/s²**다.

차체는 기존 `config/m3_pi_straight_route.json`의 MKZ 정적8모서리를 로컬 프로젝트 좌표로 변환해 사용했다. x범위−2.452480~2.439902m, y폭약1.836713m. 차체를 회전해 두 승인차선 합집합[t=−3.5,3.5]에 .25m 여유를 두고 .1m 간격1301자세에서 검사한다. 반대방향·비인접·주행차선 아님·실선/변경금지·차선 소실·곡선/경사·도로 object 혼입·급격한 곡률·차체 이탈은 거부한다. **이 검사는 명목 기하 표본 검사이며 실제 추종오차를 보장하지 않는다.** 실제 차체 치수/타이어/교통량/안전경계 재확인이 필요하다.

초기10km/h는 낮은 명목 횡가속과 30m 준비/25m 종료 여유를 고려한 한 가지 보수적 목표다. 기존 종점 감속1.5m/s²로 계산한 이상적 제동거리2.572m는 **실측 제동거리가 아니다**. Baseline overshoot가 OPEN이므로 실제 최고속도·정지 여유를 별도로 제한/검증해야 한다. 35km/h 또는25/30km/h 검증으로 확대하지 않았다.

## 2. 코드와 데이터 흐름

| 파일·경계 | 구현 |
|---|---|
| `src/autonomy/lane_change_route.py` — `extract_pair`, `LaneChangePlan`, `load_plan` | 제한된 실제 지도 구간 검증, 5차 경로, 전 차체 포함 여부, 기존 Route 생성 |
| `src/autonomy/lane_change.py` — `SectorObservation`, `LaneChangeObservation`, `assess_safety` | 목표 lane/section·sector·source/frame/time·coverage·판정시간범위·생산자 계약 |
| 같은 파일 — `LaneChangeCoordinator.step` | PREPARE→SAFETY_CHECK→EXECUTE→SETTLE→COMPLETE, HAZARD_STOP/FAULT_STOP, 경로 전달/제동 |
| `config/m3_lane_change_town06.json` / `_route.json` | OFFLINE_ONLY·Baseline·10km/h·위치 구간·차체·지도 증거 / 명목 경로261점 |
| `tools/check_lane_change_offline.py` — `inspect` | 추출본/설치 원본 대조 및 경량 경로 출력; 기존 결과 덮어쓰기 금지 |
| `tests/test_lane_change.py`, `tests/fixtures/town06_road40.xodr` | 합성 입력12검사, 지도 반례·제어 연결·금지 경계 |

기존 `SensorEgoProvider`의 GNSS/IMU→EgoState(DERIVED) 출력을 그대로 받는다. 합성 GNSS/IMU 쌍을 기존 provider에 전달하고 그 EgoState를 새 coordinator에 넣는 검사도 포함했다. 새 측위기나 GT 속도 제어를 만들지 않았다.

`WorldState → 기존 behavior.decide → MotionTarget → 기존 Controller.step → ControlCommand`를 사용한다. 준비 단계에는 출발차선의 경로만 노출하며 CLEAR 이후 연결 경로를 사용한다. 전용 coordinator가 route를 바꾸되 기존 도시 Runner는 변경하지 않았다. 기존 신호/lead 속도 제약과 endpoint_target을 재사용한다. 합성 ego-only fixture의 lead=None은 명시적 테스트 범위이며 실제 앞차 인지 완료를 뜻하지 않는다.

## 3. 안전 관측 및 중단 계약

현재 전방 Radar는 `m3_front_adapter.front_specs`에서 수평30°/수직10°/range60m이고 전방 RGB FOV90°다. 전방 직선 lead의 제한된 실제 검증이 있고 곡선 lead는 RESEARCH/PAUSED다. UrbanStaticAdapter의 전방/좌측 분리 수집 도구는 존재하지만 rear 전체 가시성 및 동적 자유공간 판정의 검증 근거가 아니다. **목표차선 앞·옆·뒤를 함께 보증하는 실제 producer는 없다.**

- TARGET_FRONT, SIDE, TARGET_REAR 세 영역을 모두 요구한다. 각 영역의 CLEAR는 검출 목록이 비었다는 뜻이 아니라 **명시적 가시 범위/여유 평가 결과**다. 한 영역 누락·불완전 coverage·UNKNOWN은 허용하지 않는다.
- 첫 단계에서는 어느 영역이든 OCCUPIED이면 HAZARD로 보수적으로 차단한다. 공격적인 gap acceptance나 TTC 추정 알고리즘은 구현하지 않았다.
- current frame 일치, age≤.1초, valid source/stamp, 목표 lane/section 일치를 검사한다. INVALID·모호함·GT source를 거부한다. 공급자가 평가한 충돌 없는 시간범위는 최소 **28초=(변경50m+안정화25m)/목표속도+1초**를 요구한다. 이는 현재 합성 계약의 요구량이며 실측 radar 보증값이 아니다. 실제 속도가 낮아질 때의 시간범위 갱신과 가려진 차량/접근속도/coverage 평가는 미구현이다.
- 기본 `LaneChangeCoordinator(plan)` 및 `assess_safety`는 **NOT_READY**, 실제 허용 경로가 없다. `offline_synthetic=True`와 `SYNTHETIC_TEST`/MOCK 세 영역을 명시한 테스트만 진행 가능하다. 센서 producer 구현 없이 플래그만 바꿔 실제 실행해서는 안 된다.
- 시작 전 위험은 출발차선 경로에서 throttle0/brake1로 대기한다. EXECUTE/SETTLE 중 위험은 HAZARD_STOP, 관측 오류/경계·방향 위반은 FAULT_STOP에 고정되고 관측이 회복돼도 자동 재개/복귀하지 않는다.
- 이동 중 유효한 자세가 있으면 연결 경로의 횡방향 목표를 Controller에 유지하고 throttle0/brake1을 적용한다. 출력의 `motion_target`은 정지 요구, `control_target`은 제동 중 조향 계산용으로 구분한다. 자세/시계가 무효하면 직전 조향과 full brake를 유지하고 출력 stamp도 무효로 표시한다. **조향0이나 이 방법 자체가 실제로 안전하다는 주장은 하지 않는다.** 실제 긴급제동 중 차체 경계/정지거리 감독과 Runner 종료가 필요하다.
- COMPLETE는 차선 안정화 상태다. 실제 목적지 정지·collision0·명령 적용·cleanup·서버 종료 PASS로 승격하지 않는다.

## 4. 검증과 발견한 오류

최종 **62 PASS / FAIL0 / ERROR0 / SKIP0, exit0**: 신규12 + `test_behavior`, `test_m1`, `test_m3_urban_endpoint`, `test_m3_signal_control` 관련50. CARLA/torch/rfdetr/rclpy import를 차단한 검사 진입점을 사용했다. 명목 위치를 순서대로 제공한 테스트는 차량 모델 없이 출력 연결만 확인하며 제어 출력을 다음 차량 위치로 되먹임하지 않는다.

- 첫 신규10검사는 경계60m의 좌표 역변환이59.999…로 나온 탓에 6개 실패 항목(하위 사례 포함)이 발생했다. 구간 비교에1e−6m 허용오차를 적용했고 같은 사례 통과. 안전 폭이나 기존 평가기준을 완화한 것이 아니다.
- 최초 관련62검사에서는 기본 sandbox 임시폴더의 접근 거부27ERROR, assertion FAIL0, exit1. 프로젝트 내부 프로세스 전용 TEMP/TMP/tempfile 경로로 **동일62검사** 재실행 후 위 최종 통과. 시스템/전역/OneDrive 권한 수정·테스트 제외 없음.
- 초기 오류 로그를 보존했다: `results/checkpoints/2026-10-12-m3-before-multilane/lane-tests-initial.log`, `lane-tests-after-station-fix.log`; 관련 오류 `results/analysis/2026-10-12-lane-change-offline/core-tests.log/json`, 최종 `core-isolated.log/json`.
- 기존 Controller/Behavior/Route/SensorEgoProvider, Urban/PI 설정·평가기 소스는 그대로다. 이전 3339명령 재현 결과를 새 결과로 재계수하지 않았다. 체크포인트 복원62PASS와 이번62PASS는 서로 다른 목적의 검사다.

재현 명령(프로젝트 루트, 설치 불필요):

```powershell
& 'D:/CARLA/client-check/Scripts/python.exe' -X utf8 -B tools/check_lane_change_offline.py --installed-xodr 'D:/CARLA/0.9.16/CarlaUE4/Content/Carla/Maps/OpenDrive/Town06.xodr' --output results/analysis/lane-route-new.json
# tests 내부 tempfile을 프로젝트 안으로 지정한 프로세스에서 실행:
$env:PYTHONPATH='src;tests'
& 'D:/CARLA/client-check/Scripts/python.exe' -X utf8 -B results/analysis/2026-10-12-lane-change-offline/run_tests.py repeat-01 test_lane_change test_behavior test_m1 test_m3_urban_endpoint test_m3_signal_control
```

두 명령은 새 결과 이름만 허용한다. 로컬 run_tests.py는 기존 체크포인트 테스트 진입점을 재사용한 임시 실행도구이며 GitHub raw 백업 대상이 아니다.

## 5. 다음 최소 작업과 실제 시험의 선행조건

1. **관측 producer부터**: 앞·측면·후방 센서 범위·가림/미검출·프레임 대응·차량 크기·접근속도·충돌 예상 시간범위를 정의한다. 검출 없음만으로 CLEAR를 만들지 않고, 실제 검증된 빈 공간과 대상 없음의 차이를 보존한다. 현재 contract의 보수적 OCCUPIED 차단부터 검증한다. 센서 수/배치는 아직 확정하지 않는다.
2. Adapter/Runner 연결: 기존 M2 센서 측위, 단일 tick=.05초/NO_CATCH_UP, 기존 Controller, map/body hash 실확인, 명령 적용 로그, sensor pose와 별도 GT 감독, 충돌/차체/속도/timeout 중단, actor 소유권·world 복원·서버 정리를 재사용한다. 미구현 producer의 NOT_READY를 실제 실행 허용으로 우회하지 않는다.
3. 별도 승인 후 저속10km/h ego-only **추종과 관측을 단계별 검증**한다. 정지 상태에서 센서 coverage/ID/frame을 먼저 확인하고, 실제 차선변경 허용은 producer 검증 뒤에만 한다. CLEAR 주행1회와 앞/옆/후방 위험·누락·stale 차단 사례를 구분한다. 진행 중 오류는 복귀 없이 감속/정지하되 실제 차체 포함·제동거리를 별도로 검사한다.
4. 실제 PASS 기준을 실행 전 확정: 모든 phase와 허용 근거 기록, 승인 차선/전 차체 포함, collision/INVALID/ABORT0, 목표차선 오차/방향·연속1초 안정화, 양속도≤.2m/s 연속1초 endpoint, 명령 적용 및 cleanup/서버 종료/포트 해제. 최고속도 상한과 중단선은 알려진 Baseline overshoot를 반영해 **실행 전 별도 결정**한다. 현재 지도 명목치만으로 정하지 않는다.

이번은 추가 CARLA 실행·센서 배치·속도 튜닝 없이 종료한다. 새 다차선 코드/최종 기록은 체크포인트와 구분해 미커밋 상태로 남긴다.
