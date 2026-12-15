# 예상 질문 44개 — 짧은 답변과 심화 설명

30초 답변은 핵심만 말하는 제안이다. **2분 심화**는 근거·예·한계를 포함해 설명할 문안이며, 발표 속도와 후속 질문에 맞춰 조정한다. 실제 시간은 리허설에서 측정한다. 외운 수치보다 입력→가정→계산→검증→한계를 설명한다. 출처는 [05 기술 설명](05_TECHNICAL_BRIEFING.md), [07 코드](07_CODE_MAP.md), [08 근거](08_EVIDENCE_MAP.md)에 연결된다.

## BASIC

### Q01. 무엇을 만드는 프로젝트인가요?

**30초:** CARLA 센서로 자기 상태와 신호·앞차를 관측하고, 직접 작성한 판단·제어로 차를 움직이는 모듈형 시스템입니다. 지정 시나리오별 성공과 실패를 평가하며 일반 자율주행 완성을 주장하지 않습니다.

**2분 심화:** [CODE] 센서 수집 adapter, EgoState, 주변 관측, WorldState, Behavior, MotionTarget, Controller를 분리했습니다. 카메라에 차량이 보였다는 것만으로 주행 성공은 아닙니다. 그 결과가 같은 frame의 거리와 연결되고, 충분히 신선한 상태로 속도 목표에 반영되어 실제 차량 반응까지 이어져야 합니다. [ACTUAL] 직선 앞차·신호 조합과 별도의 ego-only 도시 경로에서 제한된 근거를 얻었습니다. 두 결과를 합쳐 앞차를 따라 도시를 회전했다고 말하지 않습니다. 현재는 기능 개발을 멈추고 이 구조와 한계를 설명하는 자료를 준비합니다. 근거: 02/05/08.

### Q02. 왜 CARLA인가요?

**30초:** 지도·센서·차량 물리를 제공하면서 ego의 판단과 제어는 Python으로 직접 구현할 수 있기 때문입니다. 정답 상태도 별도 평가에 쓸 수 있어 모듈별 오류를 나누기 좋습니다.

**2분 심화:** [PROJECT-DOC] 처음에는 GT 상태를 이용해 Route/Controller만 시험하고, 이후 GNSS/IMU와 RGB/Radar를 단계적으로 연결했습니다. 이것은 인지와 제어를 동시에 바꾸어 원인을 잃지 않기 위한 선택입니다. [EXTERNAL] CARLA의 동기 모드·고정 timestep은 실행 시간을 통제하는 기능을 제공합니다. [INFERENCE] 다만 실제 센서·타이어·도로와 동일한 것은 아니며 시뮬레이터 crash 같은 기반 환경 문제도 있었습니다. 따라서 CARLA를 사용했다는 사실이 실차 안전을 입증하지 않습니다. 근거: 01/05 §11,08 R1–R2.

### Q03. 이 프로젝트는 왜 필요한가요?

**30초:** 인지·판단·제어를 따로 아는 것과 시간·좌표 계약을 지키며 통합하는 것은 다릅니다. 제한된 환경에서 그 연결과 실패 처리를 직접 구현하고 설명하는 것이 교육적 목표입니다.

**2분 심화:** [INFERENCE] 사회적 측면에서는 위험한 실제 도로 시험에 앞서 실패를 관찰하는 환경이 필요합니다. 기술적 측면에서는 정확한 bbox여도 늦게 도착하면 제어에 부적합하고, GREEN이어도 앞차가 막으면 진행해서는 안 됩니다. 산업적 측면에서는 재현 기록·모듈 경계·한계 공개가 통합 평가의 기본 역량입니다. 이 프로젝트는 사고 감소율이나 양산 경제성을 측정한 연구는 아닙니다. 필요성의 기대 효과와 실제로 측정한 성과를 분리해 설명하겠습니다. 근거: 03 필요성.

### Q04. 기존 autopilot과 무엇이 다른가요?

**30초:** ego의 목표속도·조향·가감속 명령을 자체 Behavior/Controller가 계산합니다. CARLA의 자율주행 기능을 켜서 주행한 결과를 우리 알고리즘 성과로 제시하지 않습니다.

**2분 심화:** [CODE] runner가 단일 tick 주체이며 sensor-derived 상태를 WorldState로 만들고 `apply_control` 계약을 통해 명령을 보냅니다. 환경 차량을 사전 시나리오로 움직이는 일은 ego 판단과 별개의 환경 제어입니다. [ACTUAL] 최신 Urban에는 앞차가 없고 lead_enabled=False입니다. ego를 autopilot이나 BasicAgent로 대체하지 않았습니다. 그렇다고 직접 구현했다는 사실만으로 기존 autopilot보다 좋다고 주장할 비교 결과도 없습니다. 직접 기여는 연결·판단·제어·평가의 책임 경계를 설명하는 데 있습니다. 근거: 05 §1,07.

### Q05. 팀이 직접 구현한 부분과 외부 도구는 무엇인가요?

**30초:** 관측 계약·좌표 연결·대상 선택·신호 ROI/HSV·속도 제한·경로/PI 제어·runner와 평가를 구현했습니다. CARLA 엔진과 pretrained RF-DETR는 외부 도구이며 직접 학습했다고 말하지 않습니다.

**2분 심화:** [CODE] 모듈별 파일은 07에 있습니다. RGB detector 결과는 외부 모델에서 나오지만, Radar와 같은-frame으로 연결해 어떤 후보를 쓰고 오래된 결과를 어떻게 거부할지는 프로젝트 코드입니다. 신호색은 기존 학습 모델을 억지로 확장하지 않고 제한된 ROI/HSV로 처리했습니다. [PROJECT-DOC] AI 보조 개발을 포함한 실제 작업 방식과 학생별 기여는 별도 확인·공개해야 합니다. Git 작성자 이름만으로 개인 기여를 확정하지 않습니다. “직접 구현 범위”와 “각 팀원이 무엇을 했는가”는 다른 질문입니다. 근거: 05/07/12.

### Q06. 지금 어디까지 완료됐나요?

**30초:** M1 제어 기준선과 M2 자기 상태는 정의 범위 완료입니다. 직선 앞차·신호 조합과 Urban ego-only는 제한된 실제 PASS이며 M3 전체 완료는 아닙니다.

**2분 심화:** [ACTUAL] M1/M2는 제한된 반복·편차·중단을 확인했고, 직선 lead는 감속·정지, 신호는 RED 정지/GREEN 재출발을 확인했습니다. GREEN+정지 앞차는384, RED+움직이는 앞차는512 설정의 별도 실제 결과입니다. Urban은 A 대응 후90° 좌회전해 B RED에 멈췄지만 앞차는 없었습니다. endpoint는 해당 run에서 수행하지 않았고 overshoot와 UNKNOWN 안전정지는 남아 있습니다. 연구 수집이나 오프라인 추정을 실제 FOLLOW 성공으로 합산하지 않습니다. 근거: 02 성과행렬.

### Q07. 왜 Camera와 Radar를 같이 쓰나요?

**30초:** RGB로 차량의 의미와 bbox를 얻고 Radar로 거리·시선 방향 상대속도 단서를 얻습니다. 같은 frame과 좌표계로 연결해야 둘을 함께 사용할 수 있습니다.

**2분 심화:** [CODE] Radar만으로 해당 반사가 어떤 차량인지 정하기 어렵고, 현재 RGB detector는 원영상의 2D box를 반환합니다. Radar점을 camera로 투영해 box 안의 support를 세고 class/confidence·경로 관련성을 검사합니다. [INFERENCE] 이는 센서별 장점을 결합하려는 설계이지 모든 배경 혼입을 해결한 융합은 아닙니다. partial bbox나 반사면 변화로 틀린 후보가 생길 수 있어 trace와 actual 평가를 남깁니다. 곡선에서는 거리·속도 정의 자체가 어려워 별도 연구가 필요했습니다. 근거: 05 §5.

### Q08. LiDAR는 왜 사용하지 않았나요?

**30초:** 현재 제한 시나리오에서 RGB/Radar 연결부터 검증하도록 범위를 정했습니다. LiDAR가 불필요하거나 열등하다는 비교 결론은 없습니다.

**2분 심화:** [PROJECT-DOC] 도구 수를 늘리는 것보다 직접 구현과 실패 분석 가능성을 우선했습니다. 센서를 추가하면 데이터량뿐 아니라 좌표 정합·수집·시간·대상 연결·cleanup 책임도 늘어납니다. [INFERENCE] LiDAR의 추가 정보가 곡선 표면 문제에 도움될 가능성은 있지만 현재 실험으로 비교하지 않았습니다. 현재 부족한 정보가 무엇인지 확인하고 비용과 수업 범위를 함께 판단해야 합니다. 발표 준비 단계에서 이를 새 설치나 연구 승인으로 바꾸지 않습니다. 근거: 02 계획대비표,05 §5/11.

### Q09. 왜 GNSS+IMU인가요?

**30초:** 자기 위치는 GNSS, 방향은 IMU compass에서 얻고 연속 위치 차분으로 속도를 구성했습니다. 주변 객체 인지와 분리해 자기 상태부터 센서 기반으로 확인하려는 선택입니다.

**2분 심화:** [CODE] 실제 구현은 EKF나 IMU 가속도 적분 시스템이 아닙니다. 지도 georeference 역변환과 sensor mount 보정을 하고 frame/time이 맞는 pair를 사용합니다. 첫 sample에서는 차분 속도가 없어 INITIALIZING 상태로 기다립니다. [ACTUAL] 무잡음 및 제한된 synthetic-noise·dropout을 검사했지만 현실 GNSS 멀티패스나 모든 heading noise를 검증한 것은 아닙니다. 극소 위치오차가 나온 무잡음 좌표 변환 결과를 현실 측위 정확도로 제시하지 않습니다. 근거: 05 §4,08 R2.

### Q10. 왜 RF-DETR를 선택했나요?

**30초:** 설치·weights·bbox 출력 경로를 고정해 실제 연결을 검증할 수 있는 pretrained Nano를 사용했습니다. 모든 detector 중 최상이라는 비교 근거는 없습니다.

**2분 심화:** [PROJECT-DOC][CODE] raw RGB1280×720와 모델 입력 크기를 분리하고 원영상 bbox 좌표로 후처리합니다. 기본384에서 진단된 실제 실패를 보존한 뒤, 저장자료384/512 비교와 명시적512 actual을 단계적으로 진행했습니다. 모델 생성 자체는384이며512는 predict shape override입니다. [ACTUAL] RED512에서 lead506/506은 해당 시나리오의 결과이지 모델 전체 정확도나 다른 환경 성능이 아닙니다. pretrained 모델과 자체 selector·association의 기여를 나눠 설명합니다. 근거: 05 §5,08 R7.

### Q11. 왜 신호는 HSV인가요? 너무 단순하지 않나요?

**30초:** 첫 범위를 고정 신호 geometry·ClearNoon으로 제한했기 때문에 설명 가능한 간단한 색 분류부터 검증했습니다. production 신호 인식 성능을 주장하지 않습니다.

**2분 심화:** [CODE] 지도는 관련 신호와 lamp 위치를 제공하고 source pose로 ROI를 투영합니다. ROI 내 채도·명도·hue 지지가 하나의 색을 지지할 때만 색을 반환하고 그 외는 UNKNOWN입니다. [ACTUAL] Urban B에서 UNKNOWN8cycle의 안전정지가 실제로 남았습니다. 단순한 방법을 썼다는 것과 불확실성을 숨겼다는 것은 다릅니다. 야간·비·가림·작은 lamp에 대한 일반화는 검증하지 않았으므로 다음 조건으로 확장하려면 별도 자료와 기준이 필요합니다. 근거: 05 §6/10.

### Q12. 이번 계획 발표인데 결과가 이미 있나요?

**30초:** 구현이 먼저 진행된 부분은 선행 proof로 보여 드립니다. 발표의 중심은 여전히 문제·목표·설계·일정·역할이며 “전부 완성했다”는 구성이 아닙니다.

**2분 심화:** [ORIENTATION] 5주차는 계획서와 GitHub,9주차는 중간 영상·코드,15주차는 최종 결과입니다. [INFERENCE] 이번에는 확보한 제한적 근거로 계획의 실현 가능성과 위험 관리 방식을 설명합니다. 이미 한 일을 미래 계획으로 속이지 않고, 아직 안 한 ROS2/SR·다중 조건을 완료처럼 보이지 않게 합니다. 현재 기능은 freeze 상태이고 이후 일정은 자료·재현·평가 정리 중심으로 제안합니다. 공식 발표 시간은 아직 확인되지 않아8/14장 두 구성을 준비했습니다. 근거: 01/04.

## TECHNICAL

### Q13. Route는 어떻게 표현하고 위치를 찾나요?

**30초:** 순서 있는 경로점들을 선분으로 연결하고 누적 길이로 진행거리 s를 정의합니다. ego 위치를 선분에 투영해 진행거리와 횡이탈을 구합니다.

**2분 심화:** [CODE] 선분 투영은 dot product로 비율을 구하고 최근접점 계산에는 clamp를 적용합니다. 최근 segment hint 부근을 찾는 제어용 검색과 전체 경로의 정적 관련성 검사를 구분합니다. 경로 끝에서 진행거리의 외삽과 목표점 clamp도 다릅니다. [INFERENCE] 단순최근접점만 쓰면 교차·평행 경로에서 다른 branch를 고를 수 있어 승인된 corridor·연결을 확인해야 합니다. 이 프로젝트의 Urban은 road5→224/junction188→8로 한정했고 임의 길찾기 구현이 아닙니다. 근거: 05 §2/8.

### Q14. Controller는 Pure Pursuit인가요?

**30초:** 횡제어는 기하 lookahead를 쓰는 Pure Pursuit 계열이고, 종제어는 PI입니다. 목표점의 차량 좌표 횡거리와 wheelbase로 조향각을 계산합니다.

**2분 심화:** [CODE] lookahead는4+.3v m이며 `delta=atan2(2L*y_local,dx²+dy²)` 형태에 작은 분모 하한이 있습니다. 이 각도를 최대 조향각으로 나누고[-1,1]로 제한합니다. 실제 준비에서는 차량 physics에서 wheelbase/steer geometry를 얻습니다. CARLA y-right와 내부 y-left 때문에 최종 steering 부호를 변환합니다. [ACTUAL] 완만곡선과 Urban 회전을 각각 검증했지만 모든 곡률·속도에서 안정성을 증명한 것은 아닙니다. 근거: 05 §2,07 controller/adapter.

### Q15. 왜 PID가 아니라 PI인가요?

**30초:** 현재 코드에는 P=.55, I=.18과 적분 제한이 있고 D항이 없습니다. 단순하고 해석 가능한 속도 피드백을 사용했으며 제어기 간 최적성 비교는 하지 않았습니다.

**2분 심화:** [CODE] error는 target−sensor speed이고 I는 error×dt를 누적합니다. 목표가 떨어지면 양의 적분을 제거하고 포화 상태에서는 적분 저장을 억제합니다. 양의 effort는 throttle, 음수는 brake로 나눕니다. [ACTUAL] 그런데도 요청20에 최고22.04가 관측됐으므로 anti-windup이 완벽한 상한 제어라는 주장은 틀립니다. [INFERENCE] 초기 문서에 PID라는 계획 표현이 있더라도 발표에서는 현재 함수의 PI를 설명해야 합니다. 근거: 05 §3.

### Q16. 앞차 gap은 어떻게 구하나요?

**30초:** 같은-frame bbox에 연결된 Radar점을 ego 좌표로 바꾸고 전방거리의 P10에서 앞범퍼 offset을 뺍니다. 직선용 임시 추정이며 정확한 뒷범퍼 측정이라고 단정하지 않습니다.

**2분 심화:** [CODE] live class/confidence/support6·route 관련성을 통과해야 합니다. Radar 한 점의 depth만 차량 중심 거리로 쓰지 않고 측정 mount를 변환합니다. P10은 극단점 하나에 덜 좌우되도록 한 선택이지만 반사면·배경 혼입 영향을 없애지는 못합니다. [PROJECT-DOC] 곡선에서 X방향 거리, 경로 간격, 표면 clearance, rear-center 간격이 다르다는 점이 연구의 핵심이었습니다. 직선 actual PASS를 곡선 gap 정확도로 확장하지 않습니다. 근거: 05 §5/11.

### Q17. 상대속도는 어떻게 얻나요?

**30초:** 채택 Radar radial velocity의 중앙값을 직선 동일방향 상황의 상대속도로 근사합니다. ego 속도에 더해 lead 속도 후보를 얻으며 곡선에는 그대로 적용할 수 없습니다.

**2분 심화:** [CODE] Radar가 측정하는 것은 시선 방향 성분입니다. 직선에서 비슷한 진행축을 가진다는 제한 아래 `v_lead=max(0,v_ego+v_relative)`를 사용합니다. 회전 중에는 ego·lead 접선과 시선이 달라져 radial 성분 하나로 경로 종방향 속도를 정확히 복원할 수 없습니다. 센서 mount 회전/이동도 고려해야 합니다. [PROJECT-DOC] 연구에서 관측불가 velocity를0으로 채우지 않고 None/UNOBSERVABLE로 남긴 이유가 이것입니다. 근거: 05 §5.

### Q18. 같은 frame association이 왜 중요한가요?

**30초:** 카메라 bbox와 Radar 반사점이 같은 시점의 장면이어야 올바른 공간 연결이 가능합니다. 다른 frame의 pose를 쓰면 움직이는 차나 회전하는 ego에서 투영이 틀어집니다.

**2분 심화:** [CODE] RGB/Radar/ego frame과 timestamp, 센서 identity를 검사하고 각 extrinsic으로 좌표를 옮깁니다. 모델 결과가 늦게 완성돼도 원 source frame은 바꾸지 않습니다. [INFERENCE] “같은 frame의 관측”과 “지금 control에 써도 신선한 관측”은 다른 조건입니다. 같은-frame 연결은 맞아도 ready/consume 지연이 길면 freshness를 위반합니다. 그 경우 결과가 정확해 보이더라도 정상 입력으로 쓰지 않습니다. 근거: 05 §5/10.

### Q19. freshness0.25s는 무엇을 뜻하나요?

**30초:** 제어 시뮬레이션 시각에서 원 측정 시각을 뺀 age가 inclusive .25s 이내여야 한다는 실행 계약입니다. 계산 완료 시각으로 timestamp를 새로 찍어 통과시키지 않습니다.

**2분 심화:** [CODE] .05s step이 float32로 표현되어5tick이 .250000003725s처럼 될 수 있어 그 수치 경계만 처리했습니다. 실제6tick≈.300000004470s는 여전히 INVALID입니다. [ACTUAL] 실제 pipeline 지연과 수치 경계의 과거 FAIL을 따로 보존했습니다. ready/cache/consume monotonic은 전달 지연 진단이고 simulation age와 섞지 않습니다. [INFERENCE] .25s는 이 제한된 시험의 정책이지 모든 속도·환경에서 안전한 최대 지연을 증명한 값이 아닙니다. 근거: 05 §10,08 R4.

### Q20. 왜 GREEN을 두 frame 확인하나요?

**30초:** 한 번의 색 결과만으로 바로 진행 허용하지 않고 서로 다른 fresh source의 GREEN2를 요구합니다. 같은 sample을 두 번 읽어도 count가 늘지 않고 target 전환 시 초기화됩니다.

**2분 심화:** [CODE] `RouteSignals`가 static target별 count와 last_frame을 관리합니다. GREEN1은 제어에서 UNKNOWN처럼 정지시키며 RED/YELLOW/UNKNOWN으로 바뀌면 연속 확인을 다시 시작합니다. activation 전 B의 색은 cache할 수 있지만 control GREEN count에 반영하지 않습니다. [INFERENCE] 이것은 작은 temporal 확인 규칙이지 독립 오류 확률을 제곱해 신뢰도를 계산한 보정 통계 모델이 아닙니다. [ACTUAL] 실제 GREEN1 대기와 B UNKNOWN 안전정지가 별도로 기록돼 있습니다. 근거: 05 §6,08.

### Q21. 신호와 앞차가 동시에 제한하면 무엇이 우선인가요?

**30초:** 고정된 하나의 우선순위로 나머지를 무시하지 않고 적용 가능한 속도 cap의 최솟값을 택합니다. GREEN이어도 앞차 cap은 남고 RED cap이 더 작으면 신호가 제한합니다.

**2분 심화:** [CODE] 요청속도·lead·signal은 Behavior에서, curvature·endpoint는 후속 함수에서 결합합니다. invalid 입력은 먼저 안전 처리하므로 잘못된 관측을 무제한 cap으로 바꾸지 않습니다. 최종값과 같은 모든 binding 이유를 남기고, 단순히 이유 목록에 있다는 것과 실제 최종 제한을 구분합니다. [ACTUAL] GREEN384에서 정지 lead 보호2s와 재출발을, RED512에서 움직이는 lead 중 신호 독립제한7sample을 각각 확인했습니다. 두 run은 설정이 달라 결과를 하나로 일반화하지 않습니다. 근거: 05 §7,08 R6/R7.

### Q22. sqrt(2ad) 식은 무엇이고 실제 제동을 보장하나요?

**30초:** 일정 감속도와 남은 거리의 운동학 관계로 목표속도 상한을 계산합니다. 직접 brake나 실제 감속도를 보장하는 동역학 모델은 아닙니다.

**2분 심화:** [CODE] 신호는 정지선까지 관측거리에서2m buffer를 뺀 room에 deceleration2를 사용합니다. endpoint는 remaining−.25와1.5를 사용합니다. lead는 headway room/1.5와 lead 속도 기반 항을 함께 제한합니다. Controller가 그 목표를 PI로 추종하므로 actuator 지연·포화·overshoot는 별도로 검증해야 합니다. [ACTUAL] 정지 여유 약2m는 관측 결과이며 임의로 새 합격오차를 사후 추가한 값이 아닙니다. 근거: 05 §3/7.

### Q23. 왜20km/h이고 회전은 얼마나 낮아지나요?

**30초:** 제한된 제어·센서 연결을 검증하는 기준 요청속도가20km/h였습니다. 회전은 곡률별 cap과 사전 감속 profile을 적용해 같은 속도를 강제하지 않습니다.

**2분 심화:** [CODE] κ에 대해 `sqrt(1/κ)` cap을 만들고1.5m/s²의 backward envelope로 이전 구간부터 감속 목표를 둡니다. Urban 최소반경은 약8.11m이고 대표 curve cap은 약2.847m/s입니다. [ACTUAL] 회전 진입/최저/진출 sensor 속도는 약11.72/7.70/11.26km/h였습니다. 요청20은 실제20 상한이 아니며30km/h로 확장하면 제동 여유·시야·지연·조향 포화 조건을 다시 검토해야 합니다. 이번에 그 확장 시험은 하지 않았습니다. 근거: 05 §7/8,08.

### Q24. B boundary FAIL의 정확한 원인은 무엇인가요?

**30초:** B가 제어 관련 대상이 되는 첫 순간까지 B 관측 준비가 늦어 sample missing으로 ABORT했습니다. 관측/cache를 미리 하고 실제 control 영향은 activation 이후에만 허용하도록 분리했습니다.

**2분 심화:** [ACTUAL] original01의13919 첫 B activation에서 실패했고13918 RGB 원본은 없어 당시 색은 소급 확정할 수 없습니다. [CODE] corrected는 A retire 후 B를 관측하되 activation 전 cap·GREENcount 영향0을 유지합니다. [ACTUAL] corrected02에서는 source5191 YELLOW가 control5192에서 age.05s로 identity/freshness 검사 후 소비됐습니다. activation 순간에는 curvature cap이 더 작아 TURN이었고 이후 RED 정지까지 완료했습니다. source시각을 현재로 바꾸거나 freshness를 넓힌 수정이 아닙니다. 근거: 08 boundary 표.

### Q25. static signal ID와 actor ID가 왜 다른가요?

**30초:** XODR ID는 지도 신호의 정체성이고 actor ID는 해당 CARLA 실행에서 만들어진 객체 번호입니다. fresh session마다 실제 actor/group과 정적 geometry를 다시 대응합니다.

**2분 심화:** [CODE] 도시 route는467과461을 관련 target으로 지정하지만 시작 시 actor의 OpenDRIVE ID·stop/lamp/route 관계를 reference와 대조합니다. [ACTUAL] corrected02에서 actor33/44였다는 것은 그 세션의 기록입니다. 다른 세션에서 번호가 같다고 가정하면 엉뚱한 신호를 사용할 수 있습니다. 동적 색은 binding 결과에서 가져오는 것이 아니라 RGB를 분류합니다. 그러므로 정적 관련성 사용과 GT 색 사용을 구분해야 합니다. 근거: 05 §6/8.

### Q26. UNKNOWN, INVALID, ABORT는 어떻게 다른가요?

**30초:** UNKNOWN은 유효 영상에서도 색을 못 정한 상태, INVALID는 관측 계약 자체가 무효인 상태, ABORT는 정상 실행을 중단한 결과입니다. 같은 “오류”로 합치지 않습니다.

**2분 심화:** [CODE] 관련 신호 UNKNOWN은 SAFETY_STOP으로 처리할 수 있고 GREEN1 대기도 같은 안전정지 구분에 들어갑니다. missing/stale/identity 불일치 등은 유효 입력으로 대체하지 않고 ABORT 사유가 됩니다. [ACTUAL] Urban에는 B UNKNOWN8cycle과 activation 전 OUT_OF_VIEW invalid132가 있었지만 control INVALID/ABORT는0입니다. 각 통계의 분모와 제어 관련성 시점이 달라 모순이 아닙니다. finally brake로 멈춘 것은 정상 신호 대응 성공에 합산하지 않습니다. 근거: 05 §10,08.

### Q27. no-catch-up pacing은 무엇인가요?

**30초:** 한 tick 처리가 늦어졌다고 다음 tick들을 몰아서 진행하지 않도록 실제 tick 요청 간격을 관리합니다. fixed .05s physics step을 바꾸거나 배속으로 성능을 좋게 보이는 기능은 아닙니다.

**2분 심화:** [CODE] 단일 runner가 tick을 소유하고 request/return/wait/interval을 기록합니다. 모델·전달이 지연될 때 catch-up tick이 몰리면 관측 age가 더 나빠질 수 있어 이 경계를 분리했습니다. [ACTUAL] D2에서 no-catch-up 운용과 기존 freshness를 유지한 제한적 PASS가 있었지만 일반 실시간 보장은 아닙니다. 느리면 wall time이 늘어날 수 있습니다. Urban normal sim/wall≈.799766 역시 화면 FPS와 다른 수치입니다. 근거: 05 §10,08 R4/R8.

### Q28. display panel과 overlay가 제어에 영향을 주나요?

**30초:** panel은 실제 상태·cap·binding을 문자열로 보여주는 관찰용 출력입니다. 모델 RGB에 자막을 그리거나 별도 제어 client를 추가하지 않습니다.

**2분 심화:** [CODE] mode, sensor speed, final target, relevant signal/color, 제한값을 이미 계산한 결과에서 출력합니다. 시나리오에 맞춘 미리 정한 이유를 자막으로 넣지 않습니다. binding이 여러 개면 복수로 표시하고 lead 비활성도 명시합니다. [ACTUAL] OS 창 visible 확인은 실제 사용자가 모든 장면을 봤다는 증거와 다르고 화면 FPS도 미측정입니다. 이번 발표용 파생 그림을 만들더라도 runtime 관측과 후처리 overlay를 구분해야 합니다. 근거: 05 panel/09.

## CRITICAL / CHALLENGE

### Q29. Ground Truth를 어디에 사용했나요?

**30초:** M1은 GT 기반 제어 기준선입니다. M2 이후 정상 판단의 동적 관측은 센서 기반이고, GT는 평가·충돌/통로 안전 감독·완료 판정 등에 사용합니다.

**2분 심화:** [CODE] sensor EgoState를 GT 위치로 보정하거나 lead 후보를 GT ID로 골라 주지 않습니다. 신호 동적 색도 RGB에서 얻습니다. 반면 Urban whole-body corridor는 GT bbox를 사용하고 실제 정지 평가에는 sensor와 GT 속도를 함께 확인합니다. 정적 지도·lamp·stop geometry와 차량 wheelbase도 허용된 입력입니다. 따라서 “GT 사용0”이라는 총괄은 부정확합니다. 정상 의사결정, 안전 중단, 평가/종료의 정보 흐름을 나누어 설명해야 합니다. 근거: 05 §9.

### Q30. 그러면 센서 기반이라고 할 수 있는 이유는 무엇인가요?

**30초:** 정상 목표를 만드는 자기 상태·앞차·신호 동적 정보가 센서 처리 결과이기 때문입니다. 평가용 GT가 별도 존재한다는 사실을 숨기지 않습니다.

**2분 심화:** [CODE] GNSS/IMU로 pose/speed를 만들고, 직선 lead에서는 RGB detector와 Radar로 후보·거리·상대속도를 얻습니다. 신호는 같은-frame sensor pose로 투영한 ROI의 RGB 색입니다. 누락 시 GT fallback으로 이어가지 않고 안전 처리합니다. [ACTUAL] M2 dropout 시험은 이 실패 경계를 실제로 확인한 사례입니다. 다만 Urban은 lead_disabled이므로 그 run에서 앞차 센서 인지까지 검증했다고 말할 수 없습니다. 근거: 05 §4–6/9,08 R2.

### Q31. 22.04km/h overshoot가 있는데 안전하다고 할 수 있나요?

**30초:** 정확20 유지나 일반 안전을 주장할 수 없습니다. 기존 합격 범위의 PASS와 별개로 overshoot를 OPEN ISSUE로 보존했습니다.

**2분 심화:** [ACTUAL] request20, sensor22.019349, GT22.040094가 기록됐습니다. collision0·positive corridor·정상정지를 만족한 해당 시험의 결과는 유지하지만 상한 준수를 새로 충족했다고 하지 않습니다. [CODE] PI의 목표속도 cap은 순간 물리속도의 hard bound가 아니며 actuator와 적분·지연 영향을 따로 봐야 합니다. [INFERENCE] 개선하려면 사전 성능 기준과 변경 범위를 정한 검증이 필요하고, 발표 준비에 묻어 gain을 임의 수정하면 비교 기준을 잃습니다. 이번에는 관측 사실과 열린 문제를 함께 보고합니다. 근거: 05 §3,08.

### Q32. 곡선 앞차 연구는 왜 PAUSED인가요?

**30초:** 회전에서는 시야뿐 아니라 어떤 반사면·방향·후면을 관측했는지가 불확실했습니다. 직선 P10/median을 그대로 쓰거나 연구 출력값을 안전한 제어 입력이라고 할 근거가 부족했습니다.

**2분 심화:** [PROJECT-DOC] 단일 광각 후보, 방향분할 정지 수집, 점군/공통 자세/영상/표면·시간 상태의 순서로 불확실성을 분리했습니다. 정확한 폭을 가정한 evaluator-only 대조에서도 큰 표면·방향 오류가 남아 폭 관측기만 추가해 해결할 문제가 아니었습니다. 연구 출력은 control_valid=False이며 수집 COMPLETE와 FOLLOW 성공을 구분합니다. [INFERENCE] 이를 숨기고 ego autopilot/NPC 주행을 성과로 대체하지 않고 도시 목표를 ego-only로 분리했습니다. 연구를 자동 재개하기보다 확보한 근거를 정리하는 상태입니다. 근거: 02/05 §11,기존 handoff.

### Q33. FAIL을 왜 삭제하지 않았나요?

**30초:** 수정 후 성공해도 과거 실패는 당시 코드·조건에서 나온 사실입니다. 실패 계층과 수정 효과를 평가하려면 원본이 필요합니다.

**2분 심화:** [ACTUAL] combined01의 잘못된 apply 호출, Urban01의 B missing, RenderThread server crash는 서로 다른 계층입니다. 코드 수정 후 새 run은 별도 ID로 저장하고 원본을 PASS로 재판정하지 않았습니다. [INFERENCE] 실패를 빼면 성공률의 분모와 설계 변경 이유가 왜곡됩니다. 오프라인 테스트 통과도 실제 sensor PASS로 바꾸지 않습니다. 발표에서는 전체 연대기를 나열하는 대신 원인·수정·actual 연결이 명확한 B boundary 한 사례를 제시합니다. 근거: 03/08.

### Q34. Urban 결과가 일반화됐다고 할 수 있나요?

**30초:** 아닙니다. Town02의 지정 경로·ClearNoon·ego-only 조건에서 A/B 신호와 한 번 좌회전을 확인한 제한적 actual입니다.

**2분 심화:** [ACTUAL] 차량 진행·신호 관측·제어·정리까지 실제로 이어졌다는 근거는 있습니다. 그러나 다른 지도·날씨·seed·교통·신호 가림·차선변경·30km/h를 포괄하지 않습니다. B RED에서 종료해 endpoint도 미실행입니다. [INFERENCE] 일반화는 조건 분포를 미리 정하고 반복·실패 분모를 포함해 검증해야 합니다. 현재 한 번의 corrected PASS를 통계적인 보편 성공률로 쓰지 않습니다. 근거: 02 ODD/08.

### Q35. weather나 seed 반복은 했나요?

**30초:** M1/M2에는 제한 반복이 있고 M2 N1은 세 seed를 검사했습니다. Urban의 다중 seed/weather/traffic 강건성을 검증한 것은 아닙니다.

**2분 심화:** [ACTUAL] M2 N0 정상3/3·편차2/2, N1 seed2042/3042/4042 3/3을 구분합니다. N1은 정한 synthetic-noise 조건이며 모든 실제 GNSS 문제를 대표하지 않습니다. Urban corrected는 fresh session1회입니다. 동일 seed라도 실행 지연·환경에 따라 완전 동일 결과를 보장할 수 없으므로 config/source/timing을 함께 기록합니다. [INFERENCE] 범위별 반복 수를 적고 서로 다른 시험의 수를 합쳐 전체 시스템 성공률로 만들지 않는 것이 중요합니다. 근거: 08 R1/R2/R8.

### Q36. ROS2는 어디까지 했나요?

**30초:** 통신 계층으로 도입할 계획은 있었지만 현재 센서 폐루프의 핵심은 Python 직접 연결입니다. ROS2 실제 통합 완료라고 말할 근거는 없습니다.

**2분 심화:** [PROJECT-DOC] 초기 스택과 후속 M4 계획에 ROS2가 있고 Humble은 조교 권장으로 기록됐습니다. 이것을 이미 노드·토픽으로 실행 중인 것처럼 소개하면 안 됩니다. [INFERENCE] 현재 내부 타입/adapter 분리는 향후 통신 경계를 만드는 데 도움이 되지만 그것만으로 ROS2 통합이 자동 완료되지는 않습니다. 수업의 최종 기대 범위와 남은 기간을 확인해 최소 연결의 필요성을 별도 결정해야 합니다. 이번 발표 준비에서 설치나 구현을 시작하지 않습니다. 근거: 01/02/12.

### Q37. OpenSCENARIO는 사용했나요?

**30초:** 현재 실제 시험은 자체 JSON scenario와 Python runner를 사용했습니다. ScenarioRunner/OpenSCENARIO actual은 NOT_RUN입니다.

**2분 심화:** [PROJECT-DOC] 반복 가능한 시나리오를 만들겠다는 목표와 표준 도구 통합 계획은 있었지만 구현 실적은 구분해야 합니다. [CODE] 현재 config는 route·속도·phase·종료 조건을 지정하며 표준 OpenSCENARIO 파일을 실행했다는 의미가 아닙니다. [INFERENCE] 향후 통합은 호환 버전·시나리오 하나의 최소 목표와 검증 범위가 필요합니다. 수업 예시 그림의 도구를 전부 현재 사용한 스택처럼 나열하지 않겠습니다. 근거: 01 p29/02.

### Q38. 재현성을 어떻게 확보하나요?

**30초:** run ID, 실행 source/config/weights, 환경, seed·시간 설정과 실제 결과를 연결합니다. 저장소 코드만으로 외부 환경과 모든 raw까지 자동 재현된다고 주장하지 않습니다.

**2분 심화:** [PROJECT-DOC] Urban actual source는4613276이고 최신 문서 HEAD는8f9914a입니다. source/config/test282개 불변 기록과 invocation·server receipt로 실행을 연결합니다. 코드·경량 보고서는 Git, raw는 로컬 results, 상세 재개 정보는 미commit handoff입니다. WSL detector 환경과 Windows ego-only 환경도 구분합니다. [INFERENCE] 같은 seed의 결정론적 재생이나 팀원3인의 독립 재실행은 별도 확인이며 단일 스크립트 존재만으로 끝났다고 말하지 않습니다. 근거: 00/07/08.

### Q39. GitHub는 어떻게 운영했고 팀원은 각각 무엇을 했나요?

**30초:** 프로젝트 단일 저장소에 코드·설정·테스트·경량 문서를 selective checkpoint로 보존했습니다. 이름별 실제 기여·역할표는 현재 확인되지 않아 ROLE_ASSIGNMENT_REQUIRED입니다.

**2분 심화:** [ORIENTATION] PR 기반 협업과 같은 환경의 빌드·실행·디버깅 학습이 수업 방향입니다. [PROJECT-DOC] 실제 이력은 관련 파일 선별 commit/push와 원본 FAIL 보존을 보여주지만 이것으로3인 협업 실적을 추정할 수 없습니다. Git author나 계정명은 역할 증거가 아닙니다. [INFERENCE] 발표 전 과거 기여와 앞으로의 책임을 나눠 사용자/팀이 확정하고 리뷰 경로를 정해야 합니다. AI 보조와 외부 모델 사용도 구분해 설명합니다. 근거: 04 역할표/06/12.

### Q40. 실차로 옮기면 무엇이 달라지나요?

**30초:** 실제 센서 오차·보정·시간 동기·차량 동역학·안전 절차가 크게 달라집니다. 이번 결과는 실차 안전이나 운용 허가를 입증하지 않습니다.

**2분 심화:** [INFERENCE] 시뮬레이터의 이상적인 GNSS/compass·정적 map/lamp geometry·깨끗한 날씨는 현실과 다릅니다. Radar 반사·가림·camera exposure·실제 braking 지연과 제한도 달라집니다. [CODE] 현재 작은 PI/기하 조향과 HSV 정책을 그대로 배포할 수 있다는 검증이 없고 GT 감독도 현실에서 같은 방식으로 사용할 수 없습니다. [ACTUAL] overshoot·UNKNOWN·곡선 lead 불확실성을 이미 제한된 환경에서도 확인했습니다. 따라서 실차는 새 안전·교정·평가 계획이 필요한 별도 범위이며 이번 수업 프로젝트가 이를 완료했다고 하지 않습니다. 근거: 02 ODD/05.

### Q41. 현재 가장 큰 기술적 리스크는 무엇인가요?

**30초:** 넓은 목표에서는 곡선 앞차의 관측 의미와 대상 대응이 큰 미해결 문제입니다. 현재 ego-only 범위에서도 속도 overshoot와 신호 UNKNOWN·조건 일반화가 남아 있습니다.

**2분 심화:** [PROJECT-DOC] 연구 결과 숫자가 나와도 어떤 후면·방향·폭을 측정했는지 불확실하면 control_valid로 승격할 수 없습니다. [ACTUAL] Urban은 이 리스크를 해결했다고 하지 않고 lead를 명시적으로 제외해 검증했습니다. [INFERENCE] 발표에서 한계를 한 줄로 감추기보다 현재 목표와 리스크의 관계를 설명하는 것이 중요합니다. 그렇다고 모든 미검증 항목을 새 개발 목록으로 자동 복귀시키지는 않습니다. 현재 우선순위는 검증 범위·역할·재현·평가 문서의 정리입니다. 근거: 02/12.

### Q42. 최종 발표 전 무엇을 더 해야 하나요?

**30초:** 우선 팀 역할·수업 기대 범위를 확정하고, 기존 결과를 정량 평가표·영상 보유 현황·재현 절차·한계와 연결해야 합니다. 새 기능은 별도 합의 없이는 약속하지 않습니다.

**2분 심화:** [ORIENTATION] 중간은 인지/통합/기본주행 시연과 코드, 최종은 완성 데모·분석·코드/보고서입니다. [INFERENCE] 이미 확보한 actual을 설명 가능한 자료로 정리하고, 각 팀원이 입력·계산·실패·평가를 이해하는지 확인할 필요가 있습니다. 최신 Urban 전체 영상은 현재 보유가 확인되지 않아 제작 방법을 별도 결정해야 합니다. ROS2/SR의 최소 통합 기대치와 AI/라이선스 공개 방식도 확인할 사항입니다. 추가 주행·튜닝·curve 연구는 일정에 자동 넣지 않습니다. 근거: 04 일정/12.

### Q43. collision0, 정지 성공이면 완전 정지·안전이 보장되나요?

**30초:** 아닙니다. 기존 정지 기준은 해당 run에서≤.2m/s를1초 이상 유지하는 것이며 exact0과 다릅니다. collision0도 그 한 실행에서 충돌이 없었다는 뜻입니다.

**2분 심화:** [ACTUAL] D2는 normal hold2.85s였지만 normal 마지막속도 약.0386m/s가 남았습니다. GREEN combined도 sensor.055545/GT.035078m/s였고 최소gap2.982772m이므로 “항상3m 이상”도 틀립니다. Urban은 normal B RED 정지에서 sensor/GT0을 실제 관측했지만 이를 과거 run이나 일반 품질로 전이하지 않습니다. [INFERENCE] acceptance·관측 결과·안전 보장을 나누는 것이 평가의 핵심입니다. ABORT 뒤 safety brake를 normal stop으로 집계하지 않습니다. 근거: 02 목표분류/08.

### Q44. 실제 운용을 복구했으면 RenderThread 원인도 해결됐나요?

**30초:** 운용 가능한 경로를 확보한 사실과 과거 crash의 정확한 원인을 규명한 것은 다릅니다. source-level trigger는 NOT_CONFIRMED로 보존합니다.

**2분 심화:** [PROJECT-DOC] server lifecycle·harness directory·telemetry serialization·perception 성능 실패는 다른 사건입니다. 일부 isolation에서 재현되지 않았다는 것만으로 특정 API나 sensor를 root cause로 확정할 수 없습니다. [ACTUAL] 이후 B2B/Natural 기반의 제한된 성공 운용과 정상 종료 근거가 있습니다. [INFERENCE] 본편에서는 현재 재현 구성과 경계를 설명하고, 전체 crash chronology는 부록으로 둡니다. 이번 자료 준비에서 renderer 옵션·새 실행으로 진단을 재개하지 않습니다. 근거: 03 범위/기존 handoff.

## 답변에서 막히면

“현재 확인된 것은 …입니다. 근거는 … run/코드입니다. …까지는 검증하지 않았습니다. 그 범위는 … 조건을 정한 뒤 별도로 판단해야 합니다.”라는 순서로 답한다. 질문을 피하려고 NOT_RUN을 성공처럼 바꾸거나, 모든 후속 시험을 즉석에서 약속하지 않는다.
