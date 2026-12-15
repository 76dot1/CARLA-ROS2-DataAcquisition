# 기술 설명 — 실제 구현에서 질문에 답하기

이 문서는 학습 자료다. **[CODE]는 구현, [ACTUAL]은 실제 시뮬레이션 검증**이며 서로 대체하지 않는다. 파일·함수별 위치는 [07](07_CODE_MAP.md), 수치 출처는 [08](08_EVIDENCE_MAP.md). 아래 식은 현재 함수 본문을 읽어 정리했다. 초기 설계 문서의 PID 계획을 현재 PI 구현이라고 혼동하지 않는다.

## 1. 전체 데이터 흐름과 클래스 경계

| 단계 | 입력 → 출력 | 책임 / 대표 구현 | 분리 이유 |
|---|---|---|---|
| Sensor/Adapter | CARLA callback·world tick → frame/time이 있는 packet | `CarlaAdapter`, `M2ControlAdapter`, `UrbanEgoAdapter` | CARLA 객체를 core로 유출하지 않고 좌표·소유권·정리를 한 경계에서 관리 |
| Localization | 같은-frame GNSS/IMU → `EgoState` | `SensorEgoProvider.update` | 자기 위치·속도와 주변 객체 관측을 분리 |
| Lead perception | RGB 검출+Radar+sensor ego → `LeadVehicleObservation` | `select_lead`, `estimate_gap` | class 의미·거리·경로 관련성을 합치되 GT를 판단 입력으로 넣지 않음 |
| Signal perception | RGB+sensor pose+정적 lamp/stop geometry → `TrafficSignalObservation` | `signal_sample`, `classify` | 지도는 관련성/기하, 영상은 현재 색 |
| World assembly | ego·lead·signal·route·stamp → `WorldState` | `types.py`, Urban/Combined control | 판단 입력의 단위·유효성·출처 계약을 검사 가능하게 함 |
| Behavior | WorldState → `MotionTarget` | `behavior.decide` | 의미 있는 속도 제한·이유를 정하고 actuator와 분리 |
| 제약 결합 | 기본 목표+곡률+종점 → 최종 MotionTarget | `constrained_target`, `endpoint_target` | 앞차/신호/곡률/종점이 동시에 제한 가능 |
| Controller | EgoState+MotionTarget → `ControlCommand` | `Controller.step` | 목표 속도/경로를 steering/throttle/brake로 변환 |
| Adapter 적용 | 내부 ControlCommand → CARLA VehicleControl | `CarlaAdapter.apply_control` | 타입·frame·freshness 검사, steering 부호 변환 |
| 평가·안전·종료 | GT/충돌/명령/관측 기록 → 평가·중단·receipt | runner, `corner_margin`, session lifecycle | 정상 판단의 GT 대체와 평가/감독을 구분 |

[CODE] 폐루프는 명령→차량 움직임→다음 센서→다음 명령이다. callback은 수집하고, 단일 runner가 tick과 ego 명령을 소유한다. 일반 함수가 CARLA actor에 직접 명령하지 않는다. Urban은 `WorldState.lead=None`, `lead_enabled=False`를 명시한다. 이를 유효한 “앞차 없음” 관측으로 위장하지 않는다. 기본 lead_enabled=True의 검사는 유지된다.

## 2. Route와 횡방향 제어

[CODE] [route.py](../../../src/autonomy/route.py)의 Route는 순서 있는 2D 점의 polyline(선분 연결)이다. 선분 길이 `d_i`의 누적으로 경로 진행거리 `s`를 만든다. 위치 p를 선분 a→b에 투영할 때

```
t = dot(p-a, b-a) / |b-a|²
closest = a + clip(t,0,1)(b-a)
s = cumulative_length[i] + t_segment * d_i
signed_lateral = cross(b-a, p-a) / d_i
```

최근 segment hint 부근을 검색하는 일반 `project`와 정적 전체 경로 검사가 쓰는 검색을 구분한다. endpoint 전후에는 progress의 외삽 처리가 있고, 최근접점 거리는 선분에 clamp된다. `Route.at(s)`는 경로 길이 범위로 clamp하고 보간한다. s는 직선거리나 actor ID가 아니다.

[CODE] Urban/Signal 목표점은 현재 진행위치 앞 `lookahead=4+0.3v` m의 경로점이다(v m/s). ego yaw ψ에 대해 목표점 차이 `(dx,dy)`를 ego 좌표로 바꾸면 `y_local=-sinψ dx+cosψ dy`. [Controller](../../../src/autonomy/controller.py)는

```
delta = atan2(2 L y_local, max(dx²+dy², 0.01))
steer = clip(delta / delta_max, -1, 1)
```

L은 wheelbase, delta는 조향각 요구, delta_max는 조향 정규화 값이다. **Pure Pursuit 계열의 기하 lookahead 조향**이며 MPC나 최적화 기반 궤적계획은 아니다. 코드 기본 L=2.85m/delta_max=.70rad와 실제 차량 physics에서 읽는 wheel 위치·최대 조향각을 구분한다. 실제 준비 경로는 wheel 위치의 cm→m 변환과 전륜 조향각을 사용한다.

[CODE] 내부는 x 전방/y 좌측, CARLA는 x 전방/y 우측이다. adapter에서 위치/yaw·센서 pose를 변환하고, 최종 CARLA steer에는 내부 steer의 음수를 쓴다. projection의 sensor-local CARLA 좌표와 core 좌표를 중간에서 다시 뒤집지 않는다. 원본 RGB 위 픽셀 좌표는 오른쪽 u 증가/아래쪽 v 증가다.

[ACTUAL] Town04 완만곡선은 road45/lane-4의 약127.578m, yaw 변화27.568°·20km/h·nojunction 조건이다. 그 결과가 90° 회전 PASS를 뜻하지 않는다. Urban corrected02의 90.371193°는 별도 실제 근거다. [완만곡선 보고](../../CURVE_SMOKE_RETRY_2026-09-21.md).

## 3. 속도 제어는 PI이며 목표속도와 실제속도는 다르다

[CODE] `Controller.step`: `e=v_target-v_ego`, dt 기본 .05s.

```
목표가 이전보다 .05m/s 넘게 내려가면 I = min(0,I)
I_candidate = clip(I + e*dt, -2, 2)
u = 0.55*e + 0.18*I_candidate
-1 < u < 1일 때만 I_candidate를 저장
throttle = clip(u, 0, 1)
brake    = clip(-u, 0, 1)
```

미분 D항이 없으므로 PID라고 부르지 않는다. 적분 제한·포화 시 적분 저장 억제는 누적 과다를 줄이는 anti-windup(적분 포화 방지) 처리다. 이 처리가 모든 overshoot를 없애는 것은 아니다. invalid 또는 stop_required이면 적분을 초기화하고 steer0/throttle0/brake1 명령을 만든다. 일반 감속은 낮아진 속도 목표의 PI 피드백이다.

[INFERENCE] 이 구현은 작고 설명·경계검사가 쉽다는 프로젝트 목적에 맞는다. 다른 제어기보다 최적이라는 비교 실험은 없다. 명시적 jerk(가속도 변화율) 제한이나 차량 지연을 포함한 최적제어는 구현돼 있지 않다.

[ACTUAL] Urban 요청20km/h, sensor max22.019349, GT max22.040094km/h다. 요청값은 순간 실제속도의 hard limit(엄격한 상한)이 아니다. overshoot는 OPEN ISSUE이고 이 발표 준비에서 gain을 바꾸지 않는다.

## 4. GNSS+IMU로 EgoState를 만드는 방법

[CODE] [localization.py](../../../src/autonomy/localization.py)의 `SensorEgoProvider.update`는 같은-frame/time GNSS·IMU 쌍을 검사한다. 센서 identity 변화, 누락, 시간 역행·중복, 비유한 수, 잘못된 cadence 등을 유효 관측으로 통과시키지 않는다.

- GNSS 위경도는 지도 georeference의 제한된 spherical transverse Mercator 역변환으로 지도 위치를 만든다. 실제 차량 GT 위치를 읽어 보정하지 않는다.
- IMU compass에서 내부 yaw를 `wrap(pi/2 - compass - mount_yaw)`로 얻는다. GNSS antenna mount offset을 이 yaw로 회전해 ego 기준점 위치를 복원한다.
- 연속 두 위치의 수평 차분으로 `v=sqrt(Δx²+Δy²)/Δt`를 계산한다. 첫 sample은 INITIALIZING이며 2D 속도에 필요한 다음 sample을 기다린다.
- IMU 가속도를 적분하는 INS/EKF가 아니다. 가속도·gyro packet을 수집했다는 것과 속도 추정에 사용한다는 것은 다르다.
- `Stamp(source,timestamp_s,frame,valid)`로 출처·원 측정시각·frame·유효성을 전달한다. 계산이 끝난 wall time으로 측정 timestamp를 새로 쓰지 않는다.

[ACTUAL] M2는 Town02 제한 직선에서 N0 정상3회·초기편차2회, N1 세 seed, 단일 GNSS dropout 안전중단을 확인했다. 무잡음 좌표 역변환의 작은 오차를 현실 GNSS 정밀도로 해석하지 않는다. [M2 완료](../../M2_COMPLETE_2026-09-21.md).

## 5. 직선 앞차 인지: 검출·거리·선택의 역할

[CODE] Front RGB1280×720, FOV90°와 Radar horizontal30°/vertical10°/range60m/1500pps를 사용한다. Camera mount는 `(1.5,0,2.0)m`, Radar는 ego 앞범퍼보다 .1m 앞·높이 .8m의 기존 설정이다. Sensor profile의 숫자는 구현 선택이며 모든 거리·곡선에서 support를 보장하지 않는다.

[PROJECT-DOC][INFERENCE] “왜 Radar30°인가?”에는 **직선 전방 lead의 제한된 기존 검증 profile**이라고 답한다. 전방 이외를 덜 포함하는 배치는 초기 대상 범위와 맞지만30°가 최적이라는 비교 근거는 없다. [OFFLINE] 도시 foundation의8m gap 기하 사례에서는 lead 후면중심 방위각이 약44.827°로 ±15° Radar 범위를 벗어났다. 이는30°를90° 회전에 그대로 적용할 수 없다는 근거이며 실제 반사 support 수와는 별개다. [기존 기하 근거](../../M3_URBAN_FOUNDATION_2026-10-01.md)의 당시 미실행 상태와 이후 ego-only actual을 구분한다.

RGB detector는 **미리 학습된 RF-DETR Nano**로 vehicle bbox/class/confidence를 얻는다. 직접 학습한 모델이 아니다. 모델 생성 resolution384, 공용 입력 기본384, RED 후속 run은 `predict(shape=(512,512))`만 명시적으로 변경했다. batch1/FP32/eager, 원 RGB1280×720→공식 전처리→원영상 bbox 좌표를 유지하며 두 번 scale하지 않는다. raw 수집 confidence .05와 association .10을 구분한다.

[CODE] Radar의 depth d·azimuth α·altitude β에서

```
p_radar = (d cosβ cosα, d cosβ sinα, d sinβ)
p_camera = T_camera_from_ego * T_ego_from_radar * p_radar
f = width / (2 tan(horizontal_FOV/2))
u = cx + f*Y/X,  v = cy - f*Z/X  (camera X>0)
```

같은 RGB/Radar/ego frame과 timestamp를 맞춘 뒤 bbox 안으로 투영되는 점을 연결한다. **같은 frame은 공간 투영의 전제**이며 detector가 언제 결과를 완성했는지와 다르다. 다른 센서 pose의 점을 그대로 합치면 옆 물체·배경에 잘못 연결될 수 있다.

[CODE] `select_lead`: vehicle class·confidence≥.10, 동일-source 계약, **live minimum support6**, 유한 gap/relative speed, route 진행 방향·차선 관련성을 검사한다. P10(10번째 백분위) 전방 반사거리에서 ego front bumper offset을 뺀 값을 직선용 임시 gap으로 사용한다. 대표점의 route projection으로 앞쪽/차선 범위를 확인한 뒤 적격 후보 중 가까운 양의 gap을 우선한다. 동률 조건에서 confidence/support/index 순서가 쓰인다. 영속 object tracker가 아니며 중복 bbox·false-near(잘못 가까운 후보) 문제를 모두 해결한 것은 아니다.

상대속도는 채택 Radar radial velocity의 median(중앙값)이다. 시선 방향 상대속도를 같은 방향 직선 주행의 종방향 상대속도로 근사하고, Behavior에서 `v_lead=max(0,v_ego+v_relative)`로 쓴다. 회전에서는 두 차량 접선과 시선이 달라져 이 등식의 가정이 깨질 수 있다. P10 전방 X거리를 곡선 arc-length 범퍼간격으로 이름만 바꾸지 않는다.

[CODE] `DetectorScheduler`는 명목10Hz·latest-frame(대기 중 오래된 frame을 최신으로 교체) 정책으로 지연 누적을 줄인다. 오래된 frame을 현재 frame으로 바꾸지는 않는다. 완료 결과를 control cycle 초반과 직전에서 소비하는 개선도 실제 pipeline 지연을 0으로 보장하지 않는다. 내부 assembly의 긴 보관 한도와 live **.25s** freshness를 혼동하지 않는다.

[INFERENCE] RGB는 의미·bbox, Radar는 거리/속도 단서를 제공해 서로 부족한 정보를 보완한다. LiDAR가 나쁘다는 결론이 아니라 현재 과제의 추가 센서·연결 비용을 늘리지 않은 선택이다. RF-DETR 선택은 기존 설치/weights와 실제 검증 경로를 재사용한 결정이며 타 모델 대비 최고 성능을 입증한 것은 아니다.

## 6. 신호 인지와 준비/활성화 경계

[CODE] 정적 map/route는 **어떤 신호가 관련 있고 lamp/stop이 어디 있는가**를 제공한다. 매 source의 sensor-derived ego pose·camera intrinsic/extrinsic으로 lamp geometry를 영상 ROI(관심영역)에 투영한다. 신호의 실제 RED/YELLOW/GREEN은 RGB의 HSV(색상·채도·명도)에서 얻는다. GT traffic-light state를 Behavior에 넣지 않는다.

고정 policy [config](../../../config/m3_signal_hsv_temporary.json): hue는 degree 기준 RED330°–30° wrap, YELLOW30.001°–65°, GREEN65.001°–170°; saturation≥.5/value≥.3, min pixel1/min fraction.01. OpenCV hue0–179와 혼동하지 않는다. 충분한 지지가 있는 색이 정확히 하나일 때 그 색, 없거나 여러 색이면 UNKNOWN이다. 임시 calibration 값이며 야간·비·모든 lamp에 일반화된 값이 아니다.

[CODE] `signal_sample`은 source RGB frame/time과 동일 pose를 사용한다. ROI out-of-view/입력 불일치 등 INVALID와 영상은 정상이나 색을 못 정한 valid UNKNOWN을 구분한다. 관련 신호의 valid UNKNOWN은 SAFETY_STOP, 유효성 계약 위반은 runner의 ABORT 경로로 이어질 수 있다. 신호 비관련 상태를 GREEN으로 바꾸어 만들지 않는다.

`RouteSignals`는 static identity별로 GREEN 확인을 관리한다. 서로 다른 fresh source **2개**가 필요하고 같은 frame 재사용은 증가시키지 않는다. target 변경 시 count/frame을 초기화한다. 아직 activation 전의 B cache는 GREEN 확인 수나 signal cap에 영향0이다. A를 통과한 후 관측 대상은 B로 미리 전환하고, control relevance가 켜질 때 B의 identity/freshness를 검사한다.

[ACTUAL] original urban01은 B activation 첫 cycle에 sample missing→ABORT. corrected02는 source5191/time43.798104949s/YELLOW를 control5192에서 age.050000000745s로 소비했다. B의 관측 시작은 A retire 이후 회전 중이며, activation은 앞범퍼 progress 기준이라 ego origin의 완전한 junction exit보다 먼저다. activation 순간 최종 제한은 curvature였고, 뒤이어 RED의 STOP_SIGNAL 정상정지로 연결됐다. [경계 보고](../../M3_URBAN_B_BOUNDARY_2026-10-02.md), [actual](../../M3_URBAN_EGO_ONLY_CORRECTED_ACTUAL_2026-10-02.md).

## 7. Behavior와 여러 속도 제한

[CODE] 단위는 m, m/s, s, rad다. 속도 cap은 “최대 허용 목표속도”이며 직접 brake 비율이 아니다. `BehaviorConfig`의 standstill gap3m, time headway1.5s, signal buffer2m, deceleration2m/s²를 사용하는 현재 식:

```
room = max(0, gap - 3)
v_lead_est = max(0, v_ego + v_relative)
lead_cap = min(room / 1.5, sqrt(v_lead_est² + 2*2*room))
signal_cap = sqrt(2*2*max(distance_to_stop - 2, 0))  # RED/YELLOW
endpoint_cap = sqrt(2*1.5*max(remaining_route - .25, 0))
```

`decide`가 requested/lead/signal을 합치고 `constrained_target`이 curvature와 endpoint를 추가한다. 적용 가능한 cap들의 최솟값이 최종 속도다. 모든 관측은 먼저 유효성 검사를 거친다. 잘못된 관측을 cap 없음으로 처리해 CRUISE로 풀어 주지 않는다.

곡률 `κ=|wrap(Δyaw)|/Δs`, `v_curve=sqrt(a_lat/κ)`, design lateral accel1m/s², request 이하로 제한한다. 뒤에서 앞으로 `v_i≤sqrt(v_(i+1)²+2*1.5*Δs_i)`를 적용해 회전 전에 감속할 목표 profile을 만든다. 이 수식은 실제 타이어/actuator의 감속·횡가속 보장을 증명하지 않는다.

**독립 제한을 입증하는 법:** 색이 RED였다는 사실만으로 부족하다. 유효 RED+유효 lead에서 signal cap이 lead/endpoint보다 작고, 정상 STOP_SIGNAL 명령·실제 감속/정지가 이어졌는지 본다. GREEN이면 신호 cap이 사라져도 lead cap은 남는다. `binding`은 최종값과 같은 제약을 모두 기록하므로 동률을 하나로 숨기지 않는다. Behavior reasons에 제약이 존재하는 것과 실제 binding은 별개다.

| 표기 | 구현상 의미 |
|---|---|
| CRUISE | 요청/경로 속도 주행; 주변 제약이 최종 binding 아닐 수 있음 |
| FOLLOW | 유효한 앞차 제약이 속도 목표를 제한 |
| STOP_SIGNAL | RED/YELLOW 신호에 대한 정상 제한·감속 |
| TURN | Urban runner의 곡률 제한 mode. 별도 Behavior enum이라고 하지 않음 |
| SAFETY_STOP | 유효 UNKNOWN 또는 GREEN1 확인 대기 등의 안전정지 |
| STARTUP | 센서 준비를 위한 강제 hold. 기능 성공에 합산하지 않음 |
| ENDPOINT | 종점 제한/정지. 이번 Urban은 NOT_EXERCISED |
| ABORT | contract/감독 실패로 정상 주행 중단. 이후 정지를 정상 RED/FOLLOW 성공으로 계산하지 않음 |

## 8. Urban 경로와 정적 신호 ID

[CODE] route213점, 길이109.140007m. 승인 corridor는 `(road5,lane1,no junction) → (road224,lane1,junction188) → (road8,lane1,no junction)`다. junction구간 s65.499995–83.139992m; 최대 |κ|≈.123356m⁻¹, 최소반경≈8.1066m. A stop_s≈52.318105, B≈104.266655, B activation≈83.139992다. 숫자는 [urban config](../../../config/m3_urban_ego_only.json)와 관련 route/reference에서 확인한다.

[INFERENCE] Town02는 기존 지도·수집/lifecycle 근거를 재사용하고 연결된 한 번 좌회전·두 신호를 선택할 수 있었기 때문에 이 실험에 적합했다. 모든 Town02 도로에 대한 성공 주장은 아니다.

[CODE] XODR467/461은 지도 신호 identity이고 CARLA actor ID는 fresh session에서 바뀔 수 있다. 실제 run에서 A actor33/B actor44였지만 다음 세션에서도 같다고 가정하지 않는다. `bind_geometry`가 stop/lamp/route 관계를 reference와 대조한다. 정적 기하를 아는 것과 현재 신호 색을 GT로 읽는 것은 다르다.

Whole-body corridor(차체 전체 허용 통로) 감독은 GT bbox 꼭짓점을 승인된 route strip에 투영한다. ego 중심만 차선 안이라고 PASS하지 않는다. 다만 꼭짓점·정적 통로 모델의 감독이며 mesh 전체 연속 충돌 보장은 아니다. actual minimum+.444629m와 actor-origin lateral은 다른 정의다.

## 9. GT 사용 경계

| 정보 | runtime decision input | safety supervisor | evaluator/reference |
|---|---|---|---|
| M1 ego GT | **사용**: 초기 제어 기준선 | 사용 | 사용 |
| M2/M3 ego 동적 위치·yaw·속도 GT | MotionTarget 입력으로 대체하지 않음 | corridor/비정상 상태 중단에서 사용 가능 | sensor error·실제 속도·완주/정지 판정 |
| lead actor GT pose/speed/bbox | 후보선택·gap/상대속도 보정에 사용하지 않음 | 충돌·사전 승인 시험 감독 | 동일-source gap/속도/오선택 평가, NPC 환경 계획 |
| 신호 현재 GT color | RGB 신호 판단 입력 아님 | Urban active 색을 대체하지 않음 | 수집/평가 단계의 reference와 구분 |
| 정적 map/route/stop/lamp | **허용**: 관련성·거리·ROI geometry | corridor/binding 검사 | 기하 기준 |
| ego 물리 wheelbase·bbox | 차량 기하/센서 mount/앞범퍼 기준 | 차체 corridor | metric 정의 |
| collision sensor | 정상 경로 계획값 아님 | 사건 발생 시 중단 | collision count |
| actor inventory/settings | 목표속도 입력 아님 | 소유권/세션 관리 | cleanup·복원·post actor absence |

[CODE] Urban runner의 B 정상정지 완료 판정에는 sensor와 GT 속도≤.2m/s 연속1s를 함께 확인한다. **GT는 평가와 종료 판단에도 관여한다.** 따라서 “프로그램 어디에도 GT가 없다” 또는 “GT 사용0”으로 총괄하지 않는다. 올바른 표현은 “정상 ego 판단의 동적 관측을 GT로 대체하지 않는다”다. runner의 안전 감독은 GT로 중단할 수 있으나 GT로 안전한 경로/차량 후보를 몰래 선택하지 않는다.

## 10. 시간·안전·종료 계약

[CODE] `age = current_sim_time - measurement_sim_time`. detector ready/cache insertion/consume의 monotonic time은 전달 지연 진단이다. 두 시계를 빼서 관측 age로 만들지 않는다. signal/lead live freshness는 inclusive .25s. `.05`가 float32 시간단위로 전달되며 생긴 5tick 경계 오차만 수치적으로 허용하고, 실제 6tick≈.300000004470s는 계속 INVALID다.

`BehaviorConfig.max_age_s`의 일반 기본값 .5s, Controller/명령의 .1s 검사, signal/lead live의 .25s 검사는 서로 다른 층이다. live runner/control이 .25s로 선행 검증하므로 일반 Behavior 기본값을 근거로 실제 관측 허용치를 .5s라고 설명해서는 안 된다.

| 상황 | 의미/처리 |
|---|---|
| valid absence | 계약상 검사한 대상이 없음. 관측 실패와 구분 |
| missing | 필요한 packet/sample 자체가 없음. 관련 입력이면 안전중단 대상 |
| stale/future/identity mismatch | 원 측정 시각·정체성 계약 위반. 현재 시각으로 덮거나 다른 target로 대체하지 않음 |
| UNKNOWN | 유효 RGB여도 색을 확정 못함; 관련 신호는 안전정지 |
| INVALID | 관측/계약이 무효; 이전 정상값으로 조용히 주행 계속하지 않음 |
| ABORT | 정상 loop 성공을 끝낸 실패 상태; primary error와 명령 시도/반환/완료를 분리 기록 |
| safety brake/finally | 실패·종료 시 정지·정리 시도, 정상 control cycle 성공 수에 합산하지 않음 |

[CODE] Command의 타입·frame/freshness를 adapter에서 다시 검사한다. 센서 drain→소유 actor destroy/absence→settings/weather/spectator 복원→독립 post actor 확인과 전용 서버 정상 종료를 별도 기록한다. actor cleanup PASS와 OS process exit0는 별개다. 임의 모든 CARLA process 강제종료를 안전 절차라고 말하지 않는다.

[ACTUAL] Urban control INVALID0/ABORT0이지만 pre-observation B OUT_OF_VIEW invalid132와 B control UNKNOWN8cycle이 있었다. activation 전 invalid cache를 제어 성공률로 집계하지 않으므로 분모를 명시해야 한다. sim/wall .799765934는 정상 구간의 시뮬레이션 시간/실시간 비율이고 화면 FPS는 NOT_MEASURED다.

## 11. 센서 선택·한계의 공식 배경

[EXTERNAL] CARLA 센서는 frame/timestamp 및 센서별 좌표/측정을 제공한다. 동기 모드와 고정 timestep은 simulation advance를 통제하는 수단이며, 단일 tick 소유자가 중요하다. [공식 센서 문서](https://carla.readthedocs.io/en/0.9.16/ref_sensors/), [공식 동기·시간 문서](https://carla.readthedocs.io/en/0.9.16/adv_synchrony_timestep/).

[EXTERNAL] RF-DETR은 외부 제공 detector이며 프로젝트는 pretrained Nano를 이용했다. 모델의 구조/배포 설명은 [공식 저장소](https://github.com/roboflow/rf-detr)를 참고한다. 외부 benchmark는 우리 CARLA closed-loop 성능의 증거가 아니다.

[PROJECT-DOC][ACTUAL] curve lead 연구에서는 넓은 시야만으로 후면/측면·heading·폭을 식별할 수 없고 반사면/배경/대상 대응의 불확실성이 남았다. 정확한 폭을 가정한 evaluator 대조에서도 큰 표면·방향 오류가 남아 연구를 중지했다. 정지/시간 수집과 offline prototype을 live FOLLOW 성과로 바꾸지 않는다. 현재 도시 경로는 앞차를 인지한 것처럼 꾸민 NPC 시연이 아니라 **앞차 기능을 명시적으로 비활성화한 별도 ego-only 검증**이다.
