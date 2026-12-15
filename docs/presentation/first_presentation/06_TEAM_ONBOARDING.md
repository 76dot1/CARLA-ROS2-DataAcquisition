# 팀원 학습 자료

[INFERENCE] 아래 시간은 **학습용 제안**이다. 수업 발표 시간이나 팀원의 현재 수준을 뜻하지 않는다. 처음 참여하는 사람도 같은 단어로 설명할 수 있도록 단계별로 읽는다.

## Level 1 — 5분 이해

**0–1분: 무엇을 만드는가.** CARLA라는 자동차 시뮬레이터에서 센서가 측정한 정보를 직접 처리해 자동차를 조종한다. 미리 정해진 길과 시나리오 안에서 관측·판단·제어가 실제로 연결되는지 확인한다. CARLA가 대신 운전하는 autopilot 시연이 아니다.

**1–2분: 구조.** Sensor/Adapter는 시뮬레이터와 연결한다. EgoState는 내 차의 위치·방향·속도다. Perception은 앞차·신호를 관측한다. WorldState는 이 판단 재료를 묶는다. Behavior는 목표속도와 이유를 정한다. Controller는 목표를 steering/throttle/brake 명령으로 바꾼다. 움직인 차량을 다시 센서가 읽으면 폐루프다. [CODE: 05 §1]

**2–3분: 어디까지 됐는가.** [ACTUAL] 거의 직선에서 자기 상태·경로추종, 직선 앞차 대응, RGB 신호 대응과 조합을 검증했다. 가장 최근에는 앞차 없는 Town02 지정 경로에서 A RED 정지→GREEN 재출발→90° 좌회전→B RED 정지를 확인했다. 이를 LIMITED ACTUAL PASS라고 한다.

**3–4분: 하지 못한 것.** [PROJECT-DOC] 곡선 앞차 연구는 PAUSED, M3 전체는 미완료다. 30km/h·다중 날씨·일반 교통·차선변경은 이 성공에 포함되지 않는다. ROS2/OpenSCENARIO actual 통합도 미완료다. 요청20km/h보다 순간속도가 높았고, B UNKNOWN 시 안전정지가 있었다.

**4–5분: 이번 발표의 목적.** [ORIENTATION] 계획 발표에서는 필요성·목표·설계·일정·역할을 설명한다. 이미 얻은 결과는 계획의 현실성을 보여주는 근거다. 지금 자료를 준비하는 단계에서 새 주행은 하지 않는다.

자기 확인: “프로젝트 한 문장”, “도시 run에 앞차가 있었나?”, “왜 전체 완료라고 못 하나?”를 각 한 문장으로 답한다. 정답은 **센서 기반 직접 판단·제어 / 없었다 / 검증 조건이 제한됐다**다.

## Level 2 — 20분 이해

| 시간 제안 | 주제·읽을 곳 | 이해해야 할 연결 | 구두 확인 |
|---|---|---|---|
| 0–3분 | 센서, 05 §4–6 | GNSS 위치·IMU yaw, RGB 의미/색, Radar 거리·radial speed | RGB가 거리를 직접 측정한다고 말하지 않는가 |
| 3–6분 | Localization, 05 §4 | sensor pose와 GT pose 분리, 위치 차분 속도, 초기화·누락 | 첫 sample에서 속도를 어떻게 처리하나 |
| 6–9분 | Perception, 05 §5–6 | 같은-frame association, ROI projection, freshness와 UNKNOWN | 검출이 늦게 오면 왜 못 쓰나 |
| 9–12분 | Behavior, 05 §7 | GREEN은 출발 명령이 아니라 신호 제한 해제; lead cap 유지 | GREEN+앞차 정지이면 무엇이 제한하나 |
| 12–14분 | Controller, 05 §2–3 | 목표속도와 실제속도, PI와 조향 기하 | 왜 20 요청인데22.04가 나왔나 |
| 14–17분 | Scenario·증거, 08 | GT M1, sensor M2, GREEN384/RED512, Urban leadOFF 분리 | 다른 run의 장면·수치를 섞지 않는가 |
| 17–20분 | 실패·실험, 08 B boundary | 관측 준비와 control activation을 분리, FAIL 보존 | activation 전 cache가 왜 제어하지 않나 |

### 작은 사고 실험

1. **[CODE] GREEN이어도 앞차 gap이3m 이하:** lead cap0이므로 출발하면 안 된다. GREEN은 모든 제약을 제거하지 않는다.
2. **[CODE] B의 RGB가 activation 전에 들어옴:** cache 가능, B signal cap과 GREEN count는 아직 영향0. activation 후 identity/age를 검사해 사용한다.
3. **[CODE] detector는 성공했지만 source가6tick 오래됨:** 현재 시각을 새 timestamp로 쓰지 않고 INVALID/안전중단한다.
4. **[ACTUAL] 차량이 마지막에0m/s:** normal STOP_SIGNAL인지 finally brake인지 확인해야 한다. D2의 normal 잔여속도와 Urban의 normal0은 다른 근거다.
5. **[CODE] UNKNOWN인데 packet은 정상:** 입력 자체 INVALID와 구분하며 관련 신호에서 안전정지한다.

최소 Level2 통과 기준: 시스템을 종이에 한 줄로 그려 설명하고, 위 다섯 사례를 답하며, 08에서 수치 한 개의 run·정의를 찾을 수 있다. 실제 sensor 성능 시험을 새로 하라는 뜻이 아니다.

## Level 3 — 발표자 수준

순서: [05 기술 설명](05_TECHNICAL_BRIEFING.md) → [07 코드 지도](07_CODE_MAP.md) → [08 근거](08_EVIDENCE_MAP.md) → [10 Q&A](10_QA_BANK.md) → [11 리허설](11_REHEARSAL_CHECKLIST.md).

발표자는 다음을 자료 없이 풀어 말할 수 있어야 한다.

- `sqrt(2ad)`가 target cap 계산이고 실제 brake 값이 아닌 이유; lead의 headway cap과 결합되는 방식.
- PI의 P/I, 포화·적분 제한; Pure Pursuit 계열 조향의 wheelbase/lookahead/부호.
- 같은-frame 공간 정합과 freshness 시간 계약의 차이.
- 정적 map/신호 ID와 session actor, RGB 색과 GT 색의 차이.
- 정상 판단, GT 안전 감독, 사후 평가의 정보 경계.
- original urban01 실패와 corrected02의 source5191→control5192가 무엇을 검증했는지.
- B pre-observation invalid132, control UNKNOWN8, control INVALID0은 왜 모순이 아닌지.
- 제한된 PASS·미실행 endpoint·overshoot·curve lead paused를 동시에 설명하는 법.

심화 답변은 수식을 먼저 외우기보다 **입력→가정→계산→출력→실제 근거→한계** 순서로 말한다. 모르면 “현재 자료로 확인되지 않았다”와 어떤 근거가 더 필요한지를 구분한다.

## 용어 12개

| 용어 | 쉬운 뜻 |
|---|---|
| Adapter | CARLA API와 내부 데이터 계약 사이의 변환·정리 경계 |
| frame / timestamp | simulation 단계 번호 / 측정 시각 |
| freshness | 제어 시점에 관측이 얼마나 오래됐는지 검사하는 조건 |
| GT | 시뮬레이터가 제공하는 정답/평가 정보 |
| cap | 목표속도를 제한하는 값 |
| ROI | 영상에서 특정 신호를 읽을 관심 영역 |
| P10 / median | 하위10% 분위 위치 / 중앙값 |
| ODD | 검증하거나 허용하기로 한 운용 조건의 범위 |
| actual / offline | 실제 CARLA 실행 / 저장자료·합성·단위 계산 |
| ABORT | 정상 실행을 실패로 중단하고 안전 처리하는 상태 |
| source identity | 어느 센서·대상·frame에서 온 정보인지 |
| checkpoint | 재현 기준으로 고정한 Git 코드·설정·문서 상태 |

## 팀 운영과 역할

[ORIENTATION] 세 사람이 같은 환경의 빌드·실행·디버깅을 학습하고 PR 기반으로 협업하는 것이 수업 방향이다. [PROJECT-DOC] 현재 확인한 문서와 Notion 루트에는 이름별 확정 분담표가 없어 **ROLE_ASSIGNMENT_REQUIRED**다. Git author, 계정명, 문서 작성 흔적을 학생의 이름·능력·개인 기여로 추정하지 않는다.

[INFERENCE] 설명 담당·근거 검수 담당·구성/요구사항 담당을 제안하되, 모두 Level2를 이해한다. 과거 실제 기여와 앞으로의 발표 준비 역할을 분리해 작성한다. AI 보조와 외부 pretrained 모델 사용도 직접 구현 범위와 구분해 공개 방식을 확인한다. 사람의 숙달 상태는 아직 NEEDS_STUDY/NOT_ASSESSED이며 자료가 있다는 이유로 READY로 체크하지 않는다.
