# 프로젝트 현재 상태와 목표의 구분

[PROJECT-DOC] 2026-10-03 기준 기능 개발 일시 중지, 전체 평가·발표·보고서 준비 단계. M3 전체 완료가 아니다. 최신 상태는 [PROJECT](../../../PROJECT.md), [STATUS](../../../STATUS.md), [NEXT_ACTIONS](../../../NEXT_ACTIONS.md) 상단과 [Urban 최종 보고](../../M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md)를 따른다.

## 최초 구상에서 현재까지

“최초 계획” 칸은 단일 시점으로 꾸미지 않고 초기 스택 구상과 9/16·9/21 후속 확대를 구분한다. 근거: PROJECT의 날짜별 보존 본문, [센서 우선 로드맵](../../ROADMAP_SENSOR_FIRST_2026-09-16.md), [9/21 범위](../../M3_SCOPE_MULTI_RADAR_2026-09-21.md), [DECISIONS](../../DECISIONS.md).

| 항목 | 초기 계획/후속 목표 | 현재 실제 구현·판정 | 발표 표현 |
|---|---|---|---|
| CARLA / Python | 시뮬레이터와 직접 판단·제어 본체 | 실제 adapter·runner·순수 Python core | 선택한 실행 환경과 직접 구현 범위 |
| ROS2 | 초기 스택 및 후속 M4 통신 계층 | 통합 actual NOT_RUN | 계획에 있었으나 현재 실행 핵심은 Python 직접 연결 |
| OpenSCENARIO | 재현 시나리오 도구 통합 계획 | 실제 통합 NOT_RUN | JSON scenario와 OpenSCENARIO를 같은 것이라 하지 않음 |
| Autoware | 초기 비교/예시 도구 | 핵심 로드맵 제외 | 자체 알고리즘 기여·분석 가능성과 구축 비용 고려 |
| Route / Controller | GT 기반 기본 폐루프부터 | M1 COMPLETE; Town04 완만곡선 및 Urban 지정 회전 별도 실제 근거 | 완만곡선과 90° 회전 검증을 분리 |
| Localization | 9/16 sensor-first 구체화 | GNSS+IMU EgoState M2 COMPLETE | 시뮬레이터의 제한된 자기 상태 검증 |
| 앞차 | 9/21 추종·감속·정지 목표 | 직선 제한적 1차 통합 완료 | 곡선 앞차로 확장하지 않음 |
| 신호 | RGB 동적 색 + 정적 경로 관련성 | 단독 RED/GREEN, Urban 두 신호 제한적 PASS | GT 색으로 제어하지 않음 |
| 복합 제한 | 앞차+신호 동시 계산 | GREEN384 / RED512 각각 LIMITED ACTUAL PASS | 조건·모델 입력 크기를 구분 |
| 도시 경로 | 직선·회전·목적지, 앞차 포함 확대 구상 | lead 없는 지정 경로 좌회전 후 B RED 정지 PASS | ego-only임을 제목에 명시 |
| 차선변경 | 9/21 인접 1개 차선 Core 후보 | actual NOT_RUN | 현재 완료 기능에서 제외 |
| 원형교차로 | 9/21 Strong Goal, 필수 아님 | NOT_RUN | 선택 확장, 자동 복귀시키지 않음 |
| 반복 평가 | 기능별 반복·조건 변화 계획 | M1/M2 제한 반복 수행, Urban 일반 강건성 미검증 | 일부 반복 결과를 전체 시스템으로 전이하지 않음 |
| 다중 날씨 / 30km/h | 확장 검토 | 현재 Urban 미검증 | ClearNoon/요청20km/h의 한정 ODD |
| 관측 계약·freshness·실행 수명관리 | 개발 중 중요해진 설계 | frame/time/validity, safe abort, no-catch-up, evidence 보존 | 추가 도구보다 통합 경계의 정확성 강조 |
| 곡선 앞차 연구 | 실제 회전에 lead를 유지하려는 확장 | 센서 분할·표면·시간상태 연구 후 RESEARCH / PAUSED | 추정 불확실성을 인지하고 범위를 축소한 판단 |

[INFERENCE] 변경 이유는 “이미 다 완성해서 제외”가 아니다. 먼저 제어 오류와 센서 오류를 분리하고, 직선 거리 정의를 회전 중 거리로 오용하지 않으며, 확보한 근거 안에서 완료 범위를 정한 것이다. ROS2/OpenSCENARIO의 향후 수업 적합 범위는 다시 합의해야 한다.

## 성과 행렬

| 기능 | 구현 | Offline | Actual | 현재 판정 | 대표 근거 | 한계 |
|---|---|---|---|---|---|---|
| M0 | 모듈·타입·기초 | 단위검사 | 환경 연결은 후속 단계 | COMPLETE | PROJECT / 코드 | 주행 성과 아님 |
| M1 | GT Route/Control | 있음 | 정상3/3·편차2/2·보완후 중단 | COMPLETE 정의 범위 | M1_FINAL_VALIDATION | 센서 인지 아님; 중단 최초 FAIL 보존 |
| M2 | Sensor EgoState | 계약·noise·fault | N0 3/3·편차2/2·N1 세 seed·dropout | COMPLETE 정의 범위 | M2_COMPLETE | 실제 GNSS 일반 성능 아님 |
| Straight Lead | RGB/Radar/선택/FOLLOW | 관련 회귀 | sustained·stopped lead | LIMITED FIRST INTEGRATION COMPLETE | M3_D2_NO_CATCH_UP | exact0·곡선·다중차 미검증 |
| RGB Signal | ROI/HSV/RED/GREEN2 | 계약·색·제어 | control-01 | LIMITED ACTUAL PASS | M3_SIGNAL_CHECKPOINT | 한 접근로, production 아님 |
| Lead + Signal | 공통 수집·cap 결합 | 조합·runner 검사 | GREEN384 / RED512 | LIMITED ACTUAL PASS 각각 | 두 combined checkpoint | 한 결과를 다른 설정에 전이 금지 |
| Urban Ego-only | 경로·곡률·A/B 전환 | B boundary fix | corrected02 | LIMITED ACTUAL PASS | 최종 Urban 보고 | 앞차 없음·endpoint 미실행 |
| Curve Lead | 측정/표면/시간 prototype | 연구 분석 | 제한 수집만 | RESEARCH / PAUSED | 연구 문서·handoff | control_valid=False, live FOLLOW 아님 |
| ROS2 | 통합 계획 | 핵심 Python 테스트와 별개 | NOT_RUN | NOT_RUN 통합 | PROJECT | 통신 계층 미완료 |
| OpenSCENARIO | 통합 계획 | 자체 JSON과 별개 | NOT_RUN | NOT_RUN 통합 | PROJECT | SR 실행 성과 없음 |
| 30km/h | 확장 검토 | 준비 검토와 actual 구분 | NOT_RUN | NOT_RUN | Urban 보고 | 요청20도 overshoot 있음 |
| multi-weather/seed | 제한 noise 반복 | M2 일부 | M2 N1 세 seed | Urban robustness NOT_RUN | M2 / Urban | 전체 조건 반복 성공률 없음 |
| lane change / roundabout | 계획 | 실제 완료 근거 없음 | NOT_RUN | NOT_RUN | 범위 문서 | 본편 완료목록 제외 |
| 속도 overshoot | 기존 PI 그대로 | 이번 수정 없음 | GT max22.040094 | OPEN ISSUE | Urban 보고 | 정확20 유지 주장 금지 |

## 한 장으로 설명할 ODD

[ACTUAL][PROJECT-DOC] ODD(Operational Design Domain)는 **검증한 운용 조건**이다. 아래는 대표 Urban actual의 범위이며 다른 기능의 실험 조건을 합친 가상 ODD가 아니다.

| 축 | Urban 검증 범위 | 범위 밖 |
|---|---|---|
| 환경 | CARLA 0.9.16, Town02, ClearNoon | 실차·야간·우천·다른 지도 일반화 |
| 경로 | road5/lane1 → road224/lane1/junction188 → road8/lane1 | 임의 목적지·차선변경·우회전·원형교차로 |
| 신호 | 정적 XODR467/461, 자연 주기, 실제 RGB 색 | 모든 교차로·가림·복잡한 신호 관련성 |
| 속도 | 직선 요청20km/h, 곡률별 감속 | 20 상한 준수 보장·30km/h |
| 주변 교통 | ego-only, lead_enabled=False | 앞차 포함 회전·보행자·횡단 교통 협상 |
| 센서 | GNSS/IMU, Front RGB1280×720/90°; Front Radar는 수집 연결 유지 | Urban에서 RF-DETR/앞차 판단이 실행됐다는 주장 |
| 제어/시간 | 자체 Controller, sync .05s, no-catch-up, 관측 freshness .25s | wall-clock 실시간·화면 FPS 보장 |
| 감독 | 충돌/전체차체 corridor·소유 actor 정리 | 실차 안전 인증 |
| 종료 | B RED 정상정지 후 정리 | 이번 run endpoint 정지 |

## 목표·합격 기준·결과는 서로 다르다

| 종류 | 내용 | 근거/주의 |
|---|---|---|
| A 초기 정성 목표 | 모듈형 직접 인지·판단·제어, 시나리오별 설명 가능한 평가 | PROJECT; Level3 자율주행 완성 목표로 읽지 않음 |
| A 계획 속도 | 제한 검증 요청20km/h | 요청값이며 측정 결과가 아님 |
| B M1 사전 acceptance | cruise speed MAE≤.5m/s, 횡 RMSE≤.5m, endpoint≤1m, collision0 | M1 최종 보고에 명시된 당시 기준; Urban에 사후 그대로 덮지 않음 |
| B 정지 acceptance | sensor/GT≤.2m/s 연속≥1s(해당 센서 run 기준); normal path 구분 | exact0 요구와 다름; ABORT/finally brake 제외 |
| B live 관측 계약 | source identity·frame/time·inclusive .25s, distinct fresh GREEN2 | 성능 수치가 아니라 입력 사용 조건 |
| B 도시 완료 | 지정 회전·B 정상 handling, B RED이면 정상정지, cleanup/exit | endpoint는 대안 종료 조건이었으나 실제 미실행 |
| C 관측 결과 | yaw90.371193°, B age.050000000745s, corridor+.444629m, B margin1.997490m | 결과를 미리 정한 허용오차로 바꾸지 않음 |
| C 관측 한계 | 요청20 대비 GT22.040094, B UNKNOWN8cycle, normal sim/wall .799765934 | PASS를 유지하면서 별도 한계 공개 |
| 앞으로의 목표 제안 | 자료·역할·재현 절차·실패와 한계 정리 | 신규 actual/성능 목표 수치는 승인·사전 고정 필요 |

RMSE는 오차 제곱 평균의 제곱근, MAE는 절대오차 평균이다. 정지선 관측 여유, GT 차체 corridor 여유, 차량 간 GT gap은 서로 다른 거리다. 수치 출처와 정의는 [08](08_EVIDENCE_MAP.md)에 모았다.
