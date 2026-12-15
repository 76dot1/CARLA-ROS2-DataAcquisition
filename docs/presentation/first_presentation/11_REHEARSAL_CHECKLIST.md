# 이해·리허설 체크리스트

[INFERENCE] READY=자료/설명이 확인됨, NEEDS_STUDY=자료는 있지만 사람이 설명하는지 아직 확인 안 됨, UNRESOLVED=사실·결정 자체가 미확정. 아래 **발표자 상태는 실제 구두 검증 전이므로 READY로 임의 표시하지 않는다.** 문서가 준비됐다는 것과 팀이 이해했다는 것은 다르다.

## 전문가 수준 이해 점검

| 항목 | 자료 상태 | 발표자 현재 판정 | 자료 없이 설명할 질문 | 통과 증거 |
|---|---|---|---|---|
| 입력→출력 흐름 | READY | NEEDS_STUDY | 센서에서 actuator까지 각 타입의 책임은? | 05 §1을 보지 않고 그리기 |
| 센서별 역할 | READY | NEEDS_STUDY | RGB/Radar/GNSS/IMU가 각각 모르는 것은? | 직선/Urban 센서 사용 차이 설명 |
| 좌표계 | READY | NEEDS_STUDY | CARLA y-right와 내부 y-left·pixel축·steer 부호는? | 목표점 왼쪽 사례를 말로 검산 |
| Route/조향 | READY | NEEDS_STUDY | route s와 lookahead·delta 식의 변수는? | 코드와 Pure Pursuit 계열을 연결 |
| 종제어 PI | READY | NEEDS_STUDY | P/I·포화·적분 저장·D 없음은? | 목표속도와 실제속도 차이 설명 |
| cap 결합 | READY | NEEDS_STUDY | GREEN+정지 lead / RED+moving lead에서 최종 이유는? | min cap·복수 binding 설명 |
| Safety | READY | NEEDS_STUDY | missing/stale/UNKNOWN/INVALID/ABORT의 차이는? | B 통계 세 분모 구분 |
| mode | READY | NEEDS_STUDY | TURN은 Behavior enum인가? STARTUP/finally와 normal은? | runner mode와 MotionTarget 구분 |
| 주요 threshold | READY | NEEDS_STUDY | .25s/GREEN2/support6/.05/.10은 어디에 쓰나? | 값뿐 아니라 가정·출처 설명 |
| GT 경계 | READY | NEEDS_STUDY | 판단·감독·평가/종료에서 어떤 GT를 쓰나? | 05 §9 표를 자기 말로 설명 |
| 대표 actual | READY | NEEDS_STUDY | Urban의90.37°·.05s·약2m는 각각 무엇인가? | run/정의/한계를 함께 제시 |
| 대표 FAIL | READY | NEEDS_STUDY | B boundary 원인·수정·검증,13918 원본 부재는? | 미래/다른 frame을 소급하지 않음 |
| 대표 limitation | READY | NEEDS_STUDY | overshoot/UNKNOWN/endpoint/curvelead 상태는? | PASS와 open issue를 동시에 설명 |
| ODD | READY | NEEDS_STUDY | 어느 지도·경로·날씨·교통·속도까지인가? | 02 ODD를1분 이내 설명 |
| 재현·Git | READY | NEEDS_STUDY | code SHA/actual SHA/raw/handoff 차이는? | 원본과 checkpoint를 찾기 |
| 팀 역할/시간 | UNRESOLVED | UNRESOLVED | 누가 설명·검수·발표하며 제한시간은? | 사용자/팀 및 수업 확인 필요 |
| 남은 계획 | 초안 READY | UNRESOLVED | 중간/최종 전에 무엇을 약속할 것인가? | 04/12의 제안을 팀이 확정 |

## 팀원 최소 Level2 확인

- [ ] 프로젝트를30초 안에 설명한다.
- [ ] ego-only와 앞차 포함 실험을 구분한다.
- [ ] world state와 ground truth를 같은 것으로 말하지 않는다.
- [ ] fresh GREEN이어도 lead/curvature가 제한할 수 있음을 설명한다.
- [ ] actual/offline/NOT_RUN의 차이를 설명한다.
- [ ] 08에서 수치 하나의 보고서와 source를 찾는다.
- [ ] 본인이 모르는 항목을 발표자에게 연결하는 방법을 정한다.

## 발표자 리허설 순서 — 새 시험 없이 수행 가능

1. 04 짧은/보통 중 하나를 검토하고 장별 한 문장만 읽어도 Why→What→How→Evidence→Next가 이어지는지 확인한다.
2. 녹화·PPT 제작 없이 구두 설명 시간을 먼저 잰다. 공식 시간 확인 전에는 목표 분수를 수업 요구라고 표시하지 않는다.
3. Q&A에서 BASIC2개·TECHNICAL3개·CRITICAL3개를 섞어 답한다. 수식은 input/assumption/output과 함께 설명한다.
4. 설명 중 찾지 못한 근거는 12에 추가할 후보로 표시한다. 답을 만들기 위해 새 actual이나 임의 튜닝을 시작하지 않는다.
5. 역할/시간 확정 후 장수와 깊이를 조정한다. 이번 패키지 검토가 끝나기 전 자동 PPT 제작은 하지 않는다.

## 최종 내용 검수

- [ ] Orientation p5/p7과 제목·필요성·시나리오·정성/정량 목표·설계·일정·역할·GitHub가 대응한다.
- [ ] 계획 발표인데 이미 전체완성했다는 결론으로 끝나지 않는다.
- [ ] M1 GT / M2 sensor / GREEN384 / RED512 / Urban leadOFF를 구분한다.
- [ ] maxGT22.040094와 B UNKNOWN8·endpoint NOT_EXERCISED를 숨기지 않는다.
- [ ] control INVALID0과 raw pre-observation INVALID132를 혼동하지 않는다.
- [ ] 그래프·이미지·수치가 같은 run/source인지 검수한다.
- [ ] 새로운 diagram은 설계/구현/실제 검증 상태를 표시한다.
- [ ] auto detector 학습·ROS2·OpenSCENARIO·30km/h·curveFOLLOW 완료를 주장하지 않는다.
- [ ] sample수/시간, raw count/control cycle, normal/ABORT/finally를 구분한다.
- [ ] 팀별 실제 기여·AI 보조·오픈소스 라이선스 공개 방식을 확인한다.

## 이번 준비 패키지 자체의 확인

[PROJECT-DOC] 파일13개·링크·수치·금지 표현 대체·44Q&A를 정적 문서 검사 대상으로 삼는다. 기존 전체 회귀/actual/모델 inference는 재실행하지 않는다. 결과는 문서 완결성 검사이며 프로젝트 성능의 새로운 PASS가 아니다. 발표자의 숙달·영상 보유·팀원 독립 재현은 별도 상태다.
