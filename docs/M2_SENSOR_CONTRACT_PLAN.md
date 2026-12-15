# M2 계약 확정과 M2-A 구현 — 2026-09-16 후속

**채택:** GNSS+IMU 기반 EgoState/Localization. 정적 Route·map georeference·장착/차량 제원 허용, spawn 정답 위치/yaw 초기 주입 금지, 동적 GT는 평가/로그 및 별도 감독 전용. 감독 개입은 성공이 아닌 ABORTED/SUPERVISOR_INTERVENTION으로 남길 설계다.

**M2-A 구현:** raw GNSS/IMU 및 원 source/frame/timestamp/validity, 명시적 CARLA0.9.16 정적 좌표 변환, compass/yaw·평면 장착 보정, 두 정상 쌍의 3D 차분 속도, strict 시간 정합과 sensor EgoState, 별도 GT observer. 초기화/오류에서는 ego=None. 실제 CARLA 수집은 NOT_RUN이다.

**Contract Gate:** 원 측정 시각 보존·frame 역행/미래/중복·누락/stale 구분, NaN/inf 거부, 좌표/단위/yaw wrap, GT 비유입, 준비 전 제어 상태 미제공. strict 동일 frame/time 쌍과 명시적 TimingPolicy는 M2-A 기준 구현이다. 테스트용 숫자는 성능 기준이 아니다.

**Performance Gate 미정:** 위치 RMSE/P95/max, 속도 MAE/bias/max, heading·age/latency·valid 공급률·초기화 시간. 첫 Shadow 데이터를 분석한 뒤 최종 폐루프 시험 전에 freeze한다.

실제 환경 인지·Behavior 연결은 M3다. M2는 가짜 관측을 만들지 않고 Route + fixed cruise MotionTarget + Controller 경로를 별도 harness로 연결할 계획이며 오프라인 호환 테스트만 구현했다. 구현 파일/API·오류 정책·좌표 프로파일의 미검증 한계·39/196 PASS 근거는 [M2-A 보고서](M2_A_OFFLINE_2026-09-16.md)에 있다.

---
## 아래는 범위 확정 전 계약 후보 기록


# M2 센서 입력 계약 및 최소 검증 기준 — 설계 초안 (2026-09-16)

**현재 상태:** 실제 센서 기반 Perception / Localization은 미구현이다. 이 문서는 입력 계약(모듈 간 주고받을 값과 의미)을 구체화하기 위한 초안이며, 코드·필드 이름·센서 조합·수치 기준을 확정하거나 구현하지 않는다.

**가장 가까운 작업:** 최소 센서 선택과 GT 경계, 자료형·좌표·시간·오류 정책, 최소 실제 검증 기준을 검토해 확정한다. M1 코드와 실제 검증 결과는 그대로 보존한다.

## 1. 현재 코드에서 출발할 계약

| 현재 위치 | 실제 입력/책임 | M2에서 검토할 연결 |
|---|---|---|
| `src/autonomy/types.py` | Stamp의 source/timestamp_s/frame/valid, EgoState, LeadVehicleObservation, TrafficSignalObservation, WorldState, MotionTarget | 기존 의미를 유지하며 센서 측정 출처와 파생 추정의 유효성을 표현할 추가 계약 검토 |
| `src/autonomy/adapters/m1_adapter.py` | transform/velocity를 읽는 GT 자기 상태, M1 빈 도로 관측 전제, 촬영/충돌 센서 | 새 센서 입력 경로 분리. M1 GT 경로와 발표용 카메라는 기준선으로 보존 |
| `src/autonomy/adapters/base.py` | adapter 연결·자기 상태·관측·제어·종료 경계 | 원시 센서 수집과 내부 값 변환 책임 검토. CARLA 객체 외부 노출 금지 |
| `src/autonomy/runner.py` | 경로/WorldState 조립, 판단·제어·tick·기록·정리 | 새 상태 공급 경로의 연결 지점 검토. 기존 M1 진입점/주행 경로를 먼저 바꾸지 않음 |
| `src/autonomy/controller.py` / `route.py` | 자기 위치·속도·yaw, 목표점/속도, 시각 유효성, 경로 투영 | 센서 추정이 기존 계약을 만족하도록 설계. Controller/Route 성능 변경은 이번 범위 밖 |
| `src/autonomy/behavior.py` | 신호·앞차 제약을 함께 계산하는 순수 판단 | M3에서 실제 sensor-derived WorldState 연결. M0 단위 시험을 센서 폐루프 검증으로 간주하지 않음 |

`Source.SENSOR`가 이미 있다는 사실만으로 센서 주행이 구현된 것은 아니다. 현재 M1 자기 위치·속도·방향은 GT다. 센서 추정은 정답 API 값을 이름만 바꾸어 전달하는 방식이어서는 안 된다.

## 2. 후보 센서와 대체할 정보

| 후보 | 원시 정보 | 대체/보완할 내부 값 | 별도 처리와 미결정 사항 |
|---|---|---|---|
| GNSS | 위도·경도·고도 | EgoState.position | map 지리 기준, 좌표 변환, 초기 정렬, 노이즈, 속도 차분 사용 여부 |
| IMU | 가속도·각속도·compass | EgoState.yaw_rad, 속도/상태 예측 보조 | yaw 기준·부호, 적분 드리프트, 초기 속도, GNSS 등과 결합 방법 |
| RGB | 영상·센서 frame/시각 | 신호 상태·관련성, 앞차/차선의 시각 관측 후보 | 카메라 위치/보정, 인지 방식, 거리와 정지선 추정. 영상만으로 월드 위치·정확한 거리 자동 확보 불가 |
| 일반 LiDAR | 점군·강도 | 앞차 거리·형상·장애물 관측 후보 | 군집화/분류·경로 연관·추적·범퍼 거리 변환. 신호색 인식 대체 불가 |

**미채택 후보:** GNSS+IMU → RGB → LiDAR 순서, LiDAR 추가, 특정 융합/검출 알고리즘. 현재 촬영용 RGB의 저장 성공은 전방 인지 품질의 근거가 아니다. 최소 조합으로 필요한 자기 상태/신호/앞차 정보를 얻을 수 있는지 먼저 비교한다. 모든 센서의 동시 융합은 기본 요구가 아니다.

## 3. 데이터 경계와 자료형 초안

다음 이름은 설명용 후보다. 현재 저장소에 구현된 새 클래스나 확정 API 이름이 아니다.

| 전달 경계 | 자료형 후보 | 필드와 의미의 초안 |
|---|---|---|
| Adapter → 인지/측위 | `SensorSample` | sensor_id/type, 측정 frame·simulation timestamp, source, valid/invalid_reason, 원시 값 또는 로컬 버퍼 참조, 단위·센서 좌표, calibration_id |
| Localization → 상태 조립 | `LocalizationEstimate` | position(m), speed(m/s), yaw(rad), 추정 대상 시각/frame, 원 입력의 sensor_id/frame/시각 목록, valid/이유, 필요 시 불확실성 |
| Perception → 상태 조립 | `PerceptionResult` | 신호 상태/관련성/정지 경계 거리, 앞차 존재/경로 관련성/범퍼 간 거리/상대속도, 관측 범위·원 입력·유효성·미확정 이유 |
| 상태 조립 → Behavior | 기존 WorldState와 관측 자료형을 우선 검토 | 관측과 측위를 분리한 의미 유지. SENSOR와 센서에서 DERIVED된 값의 원 출처 보존. 영상/점군 전체 전달 금지 |
| 독립 GT 수집 → Evaluation | 평가용 정답 기록 | 동일 시각의 위치·속도·방향·신호/객체 정답과 frame. 판단 경로에 주입하지 않음 |

추가 필드를 어디에 둘지, 기존 Stamp를 확장할지 별도 이력 객체를 둘지는 미정이다. 먼저 필요한 의미를 정하고 최소 변경 파일을 제안한다. CARLA 콜백 객체는 adapter 안에서 숫자·배열/버퍼 참조 등으로 변환한다. 대용량 버퍼의 수명·상한·처리 지연 정책도 구현 전에 정한다.

### 기존 관측 의미 유지

- 자기 상태는 주변 대상 관측과 분리한다. 내부 단위는 m, m/s, s, rad다.
- 앞차 `exists=false`는 유효한 범위에서 확인된 대상 없음이다. 데이터 누락이나 처리 실패를 `exists=false`로 바꾸지 않는다. 범위 밖/가림으로 확인할 수 없으면 관측 한계를 기록한다.
- 앞차 gap은 같은 경로·방향을 고려한 ego 앞 범퍼와 선행 차량 뒤 범퍼 사이 거리다. LiDAR의 최근접 점 거리와 자동으로 같다고 보지 않는다. 상대속도는 기존 부호 규칙인 앞차 속도 − 자기 속도를 유지한다.
- 신호는 경로 관련성, RED/YELLOW/GREEN/UNKNOWN과 관측 유효성을 구별한다. 정지 거리는 ego 앞 범퍼에서 정지 경계까지이며 신호 기둥까지 거리가 아니다.
- 기존 자료형의 `valid`만으로 관측 범위/불확실성을 충분히 표현할 수 있는지 검토한다. 무근거 confidence 숫자를 추가하거나 “모름”을 “없음”으로 축약하지 않는다.

## 4. 시간·좌표·유효성 계약

- 센서 측정 시뮬레이션 시각/frame, 수신/처리 시각, 추정 대상 시각은 의미가 다르다. 지연을 측정할 때 혼용하지 않는다.
- 비동기 도착과 센서 주기 차이, 영상의 지연을 고려한다. 서로 다른 센서가 항상 같은 frame으로 도착한다고 가정하지 않는다. tick 주체는 하나로 유지한다.
- 현재 Controller는 입력 freshness와 ego/target의 frame 관계를 검사한다. 측정→상태 추정→제어 시각을 어떻게 연결할지 먼저 결정하며, 검사를 없애거나 이전 관측에 최신 시각을 붙여 해결하지 않는다.
- stale, missing, out-of-order, duplicate, future timestamp, invalid 값을 구분해 기록한다. 큐에서 버릴지 기다릴지, 마지막 유효값을 얼마나 쓸지, 유효성 상실 시 판단을 어떻게 제한할지는 미정이다.
- sensor 좌표 → ego 좌표 → map 좌표의 변환과 장착 위치/방향을 명시한다. CARLA 좌표/compass와 내부 yaw 정의를 비교해 단위·축·부호를 확인한다.
- GNSS 지리좌표와 Route 좌표의 연결, 정지 상태에서 초기 방향/속도 확보, 노이즈·드리프트·초기 수렴 조건은 별도 설계 항목이다.

## 5. GT와 Scenario 정보 경계

**결정된 원칙:** 새 센서 기반 주행에서 동적 GT를 차량 판단의 주 입력으로 계속 사용하지 않는다. GT는 독립 정답 평가 경로로 분리한다. M1 GT 경로는 검증 기준선으로 남긴다.

**다음 설계에서 정할 경계:** 정적 지도/Route, 지도 지리 기준, 센서 장착 보정, 정지선 지도 정보, 초기 위치 정렬, 시험 감독용 중단 조건의 허용 범위. 이 범위가 정해지기 전 완전한 센서 독립 주행을 주장하지 않는다.

피해야 할 우회 유입:

1. 센서 패킷의 simulator world transform을 센서가 추정한 차량 위치로 사용하는 것.
2. actor 위치/속도·traffic light 정답을 Perception 출력으로 이름만 바꾸는 것.
3. semantic 정답 라벨을 자체 검출 결과로 제시하는 것.
4. 센서 결측 때 GT로 조용히 대체하는 것.
5. Scenario의 미래 신호 전환·예정 제동·숨은 대상 정보를 Behavior에 전달하는 것.

Scenario 실행기는 사건의 전체 계획을 알 수 있지만 차량은 그때 도착한 센서 관측과 승인된 정적 Route 정보만 사용하도록 경계를 둔다. 실행 전체 계획은 재현 로그/사후 평가에 보존한다. 감독용 GT 안전 중단을 허용할 경우 동작을 별도로 표시하고 센서 판단 성공으로 계산하지 않는다.

## 6. 최소 검증 기준을 확정할 때 사용할 초안

| 순서 | 필요한 증거 | 아직 결정할 수치/방법 |
|---|---|---|
| 계약 검사 | CARLA 없는 import와 자료형/단위/부호/시간/실패 구분 검증 계획 | 필드/API, 시간 허용치, 유효성 전파 규칙 |
| 실제 입력 확보 | 선택 센서에서 실제 데이터·frame·시각·유효 범위를 기록 | sensor 구성/주기/노이즈/보정, 저장 예산 |
| 독립 비교 | 측위·인지 추정값과 동일 시각 GT 오차/지연/유효 비율 | 정렬 방법, 지표 구간, 오차·지연 기준과 반복 수 |
| 최소 폐루프 | 센서 기반 자기 상태가 기존 Route/Behavior/Controller를 거쳐 실제 차량을 제어 | 경로/초기 조건, M1 기준의 적용 범위, GT 감독 허용 여부 |
| 실패/종료 | 센서 누락/지연·수동 중단의 이유, 부분 로그·자기 actor cleanup·복원 | 시험 자극, 중단 정책, 성공과 성능 실패/준비 실패 분류 |

지표 후보는 위치·속도·yaw 오차, 지연/유효 비율, 기존 주행 오차와 정지/충돌/cleanup이다. 신호·앞차의 상세 인지·행동 성능은 M3에서 확장한다. 수치는 실험 근거와 목표를 정리한 후 실제 판정 시험 전에 고정한다. M1의 기존 수치를 소급 수정하지 않으며 **10회 반복은 후보**다.

GT 차단 검증에서는 같은 센서/Route 입력을 고정하고 평가용 GT나 미래 사건만 바꿔도 판단/명령이 바뀌지 않는지 확인하는 방안을 사용한다. 단위 대역시험만으로 실제 GT 비유입/센서 폐루프 완료를 주장하지 않고 실제 데이터 출처와 실행 로그도 확인한다.

모든 실행은 코드 버전·Route/Scenario·센서 구성·seed·조건·판정 버전과 run_id를 남긴다. PASS/FAIL/NOT_RUN, 미측정, 제외 이유를 구분하고 실패를 삭제하지 않는다. 자세한 시험 초안은 [TEST_PLAN](TEST_PLAN.md)을 따른다.

## 7. 다음 검토에서 확정해야 할 항목

1. 최소 센서 조합과 단계별 도입 범위. GNSS+IMU/RGB/LiDAR의 채택 여부와 순서는 미정.
2. 자기 상태 추정·신호/대상 인지 알고리즘, 정적 지도 허용 범위와 GT 감독 경계.
3. 자료형/API, 좌표·보정·초기화, 추정 시각과 센서 provenance, 현재 Controller 시간 계약의 연결 방법.
4. 관측 없음/실패/가림·유효 영역과 stale/missing/out-of-order 처리, 버퍼·저장 예산.
5. 최소 실제 경로·조건, 측위/인지/주행 지표와 허용오차, 반복 횟수 및 실패/제외 규칙.

ODD 임계값·가중치와 Takeover/Fallback은 Stretch 후보로 남기며 M2 계약의 완료 선행조건으로 만들지 않는다. 선택 결과가 나오기 전 코드·패키지·설치를 확정하지 않는다.

근거와 센서 기술 참고: [9/16 로드맵의 근거 자료](ROADMAP_SENSOR_FIRST_2026-09-16.md#6-근거-자료와-우선순위), [CARLA 0.9.16 센서](https://carla.readthedocs.io/en/0.9.16/ref_sensors/), [시뮬레이션 시간](https://carla.readthedocs.io/en/0.9.16/adv_synchrony_timestep/).
