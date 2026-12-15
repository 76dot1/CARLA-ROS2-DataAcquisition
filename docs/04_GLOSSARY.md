# 용어와 프로젝트 표기 사전

기준: **2026-09-21 / M2 완료**. 이 문서가 팀 안내에서 사용하는 표기와 용어의 기준이다. 과거 보고서의 명칭·판정은 당시 기록으로 보존하며, 여기의 현재 정의로 소급 변경하지 않는다.

## 1. M-series — 큰 milestone

M은 Milestone, 즉 프로젝트의 큰 개발·검증 단계다. 번호가 올라갔다고 이전 실패 기록을 지우는 것은 아니다.

| 표기 | 의미 | 현재 |
|---|---|---|
| M0 | Project / pure-Python foundation | ✅ 완료 |
| M1 | GT-based Route / Controller validation | ✅ 정의 범위 완료 |
| M2 | Sensor-based EgoState / Localization closed-loop validation | ✅ 정의 범위 완료 |
| M3 | Signal / Lead-Vehicle Perception & Behavior | ⬜ |
| M4 | ROS2 / OpenSCENARIO | ⬜ |
| M5 | Repeated evaluation / integrated final validation | ⬜ |

현재 체계는 면담 후 바뀐 로드맵이다. 9/15 이전 문서의 옛 M2 번호 등은 당시 계획으로 읽는다.

## 2. M2 내부 subphase와 checkpoint

| 표기 | 의미 |
|---|---|
| M2-A | Sensor contract / offline Localization foundation: 입력 계약·좌표·기본 추정의 오프라인 기반 |
| M2-B | Actual GNSS/IMU Shadow validation: 실제 센서를 GT와 비교, 센서값으로 운전하지 않음 |
| M2-B2 | Synthetic-noise robustness / Entry Gate: 잡음 영향·진입 기준 검증 |
| M2-C 계열 | Actual sensor-derived closed-loop validation: 실제 센서 제어의 준비부터 반복·안전중단 검증까지 |
| M2-C0 | Readiness: 실제 센서 폐루프 전에 상태·중단 경로 준비 |
| M2-C1 | 최초 실제 센서 폐루프, termination/evidence 문제와 recovery·retry |
| M2-C2 | N0 정상조건 반복 3/3 |
| M2-C3 | N0 ±0.5m 초기 횡편차 복구 2/2 |
| M2-C4 | N1 synthetic-noise 최초 실제 폐루프 |
| M2-C5 | N1 서로 다른 seed 3/3 반복 |
| M2-C6 | GNSS packet loss → INVALID/ABORT → 실제 안전정지 |

**C0~C6는 M0~M5와 같은 수준의 milestone이 아니다.** C0는 실제 주행 전 준비였으며, 나머지 숫자도 성공 횟수가 아니라 작업 단계를 식별한다.

## 3. N-series — sensor noise profile

N은 개발단계가 아니라 시험조건이다. 현재 [canonical profile](../src/autonomy/shadow_profiles.py)은 N0/N1/N2다.

| 표기 | 의미와 해석 |
|---|---|
| N0 | Deterministic / no-noise integration condition. 잡음 없는 baseline, 좌표·시간·연결 검증용 |
| N1 | Low synthetic noise. 프로젝트가 정한 낮은 합성 잡음 조건 |
| N2 | Stress synthetic noise. 단순 추정기의 한계 확인용; Shadow에서 Gate 미달, 실제 폐루프 NOT_RUN |
| Seed | 잡음 난수 생성의 초기값. C5는 2042/3042/4042, amplitude는 같고 seed만 다름 |
| R1/R2/R3 | 특정 비교 집합의 실행 순번. 별도의 noise profile이나 큰 milestone이 아님 |

`M2-C5 N1` = M2 센서 기반 주행의 C5 반복검증에서 N1 synthetic-noise 조건을 사용했다는 뜻이다.

`M2-C3 N0 ±0.5m` = 무잡음 조건에서 고정 Route를 그대로 두고 차량만 좌우 0.5m 옮겨 출발해 복구를 검증한 시험이다.

과거 M1 보고서의 N1·N2·N3는 **정상 반복 실행 이름**이다. 여기서 정의한 M2 noise profile과 혼동하지 않는다. 현재 센서 잡음 조건에 N3를 새로 정의한 것이 아니다. 같은 seed만으로 완전 재현을 보장하지 않으며 synthetic noise는 현실 GNSS 정확도나 compass heading 잡음 보장이 아니다.

## 4. 시스템과 데이터

| 용어 | 이 프로젝트에서의 의미 |
|---|---|
| CARLA | 가상 도로·차량·센서를 제공하는 운전 시뮬레이터. 실제 사용 버전 0.9.16 |
| Ground Truth / GT | 시뮬레이터가 알고 있는 정답 위치·속도 등. M1 제어 입력, M2-C에서는 독립 평가·로그와 중단 전용 감독에 사용 |
| GNSS | 위성항법 위치 센서 계열. CARLA에서는 위도·경도·고도를 받음 |
| IMU | 가속도·각속도 등을 측정하는 관성 센서. CARLA compass를 현재 yaw 계산에 사용 |
| Ego / EgoState | 우리가 제어하는 자기 차량 / 위치·속도·방향·측정 시각·출처·유효성을 담는 내부 자료형 |
| Sensor-derived | 센서 원시 측정값에서 계산된 상태. EgoState 출처는 DERIVED이며 원천은 GNSS/IMU SENSOR |
| Localization | 자기 위치·속도·방향 추정. 현재 정적 지도 좌표 변환·2D GNSS 차분속도·compass 방향을 사용 |
| Perception | 환경 센서에서 신호·앞차 등 주변 상황을 해석하는 인지 계층. M3 실제 구현 대상 |
| WorldState | 자기 상태와 주변 관측을 모아 판단에 전달하는 내부 자료형 |
| Behavior / Decision | 관측을 보고 순항·추종·정지 등의 행동과 속도 제약을 결정. 기존 규칙 코드와 M3 실제 센서 연결은 별개 |
| MotionTarget | Controller에 전달하는 목표 속도·경로 관련 목표. 가속·조향 액추에이터 명령 자체와 구별 |
| Controller | 자기 상태와 목표를 받아 조향·가속·제동 명령을 계산하는 제어기 |
| Adapter | CARLA 객체와 프로젝트 내부 자료형을 변환하는 경계 |
| Route | 따라갈 정적 경로. M2 실제 검증은 Town02 거의 직선 약 90m; 별도 Town04 완만한 곡선 약127.6m 실제1회 PASS |
| Scenario | 초기조건·신호·앞차·기상 등 사건과 조건. 미래 정보를 Behavior에 정답으로 주는 통로가 아님 |
| Yaw / heading | 수평면에서 차량이 향하는 방향. 내부 단위 rad |
| Along-track / cross-track | 경로 진행 방향 / 경로의 좌우 횡방향 성분. 단순 점 사이 거리와 구별 |

## 5. 검증·상태·증거

| 용어 | 이 프로젝트에서의 의미 |
|---|---|
| Shadow Mode | GT가 실제 제어를 맡고 센서 추정값은 기록·비교만 하는 시험 |
| Closed-loop / 폐루프 | 명령 → 차량 움직임 → 다음 상태 측정 → 다음 명령으로 이어지는 실제 실행. M1은 GT, M2-C는 센서 추정 상태 사용 |
| Offline / mock / replay | 실제 주행 없는 계산·대역 객체 검증·저장 로그 재분석. 실제 CARLA PASS와 구별 |
| Entry Gate | 첫 센서 제어로 진입해도 되는지 판단하는 고정 계약·성능 기준. 통과 자체가 milestone 완료는 아님 |
| Completion Gate | 실제 실행 후 정의 범위의 완료를 판단하는 기준 |
| Freeze | 평가 전에 기준을 고정하고 결과에 맞춰 다시 바꾸지 않는 것 |
| Calibration / holdout | 방법·기준을 정하는 자료 / 기준 고정 후 별도로 평가하는 자료 |
| INITIALIZING | 정상 센서 상태를 만들 준비 중. 정상 주행 시작 금지 |
| READY | 현재 시각·frame·입력 계약을 만족한 sensor EgoState를 제공할 수 있음 |
| INVALID | 누락·오래된 입력·잘못된 값 등으로 이번 제어 cycle에 정상 상태를 제공할 수 없음 |
| MISSING_MEASUREMENT | 필요한 센서 측정이 전달되지 않았음을 나타내는 계약 위반 이유 |
| ABORT / ABORTED | 주행 중단 요청 / 종료 상태. C6처럼 예상된 중단을 검증한 시험은 runtime ABORTED여도 test PASS일 수 있음 |
| Stale | 허용된 시간보다 오래된 측정. 최신 frame만 붙여 재사용하지 않음 |
| GT fallback | 센서 실패를 GT 입력으로 대체해 운전을 이어가는 우회. M2에서는 금지 |
| Frame / timestamp / tick | 시뮬레이션 단계 번호 / 측정 시각 / 한 단계 진행. 20Hz의 명목 간격은 0.05초 |
| Projection hint | 경로의 어느 선분 근처를 탐색할지 이어 주는 상태. Sensor 제어와 GT 평가가 독립 유지 |
| MAE / RMSE / P95 | 절대오차 평균 / 제곱오차 평균의 제곱근 / 95백분위. 단위와 사전 기준을 함께 봄 |
| Elapsed stop duration | 정지 조건이 연속 유지된 timestamp 차이. 20Hz의 20개 샘플은 약 0.95초 |
| Preflight | 차량 제어 전 환경·경로·증거의 준비 상태 확인 |
| Cleanup / restoration | 자기 차량·센서 정리 / 설정·날씨·시점의 복원. 종료 지도는 실행별 정책에 따름 |
| Final drain / inventory | 종료 때 이미 받은 미저장 이미지를 마저 처리 / 저장된 이미지 목록 |
| Auxiliary audit / re-audit | runtime 결과와 별도로 증거 일관성을 검사 / 원본을 보존한 별도 재감사 |
| NOT_RUN / BLOCKED | 실제 미실행 / 선행 조건 문제로 차단. 자동으로 주행 성능 FAIL을 뜻하지 않음 |
| PASS / FAIL | 해당 실행·검사의 사전 기준을 충족 / 미충족. runtime과 audit, 시험 verdict를 구분 |

## 6. 이후 계획과 협업

| 용어 | 의미 |
|---|---|
| ROS2 | 모듈 간 메시지 통신 등을 위한 기반. M4 실제 통합 계획 |
| OpenSCENARIO / ScenarioRunner | 시나리오 기술 형식 / CARLA에서 시나리오 실행에 사용할 도구. M4 계획 |
| ODD | 시스템이 동작하도록 정한 환경·조건 범위. 감시 기능은 Stretch Goal |
| Level 3-like / Takeover / Fallback | 조건부 자동화와 인계·대체 대응을 다룰 선택 확장. 실제 Level 3 인증을 의미하지 않음 |
| Commit / push / PR | 로컬 변경 묶음 저장 / 원격 저장소로 전송 / 변경 검토 요청. 서로 다른 행위 |

[브리핑으로 돌아가기](00_START_HERE.md) · [현재 상태](03_CURRENT_STATUS.md)
