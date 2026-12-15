# M3-B0 — Front RGB + Front Radar Shadow 설계 / 사전 검토

2026-09-22 KST. 시작 main/local/remote `c413a3cfe9a961dfcb1e560394dc26f4fb7c1960` 일치, staged0. M3-A offline foundation PASS, 실제 Camera/Radar tolerance NOT_YET_DEFINED, 실제 RGB/Radar perception NOT_RUN / NOT_IMPLEMENTED를 유지한다. **이 문서는 추천 설계이며 실제 환경 preflight PASS나 센서 설치 승인이 아니다.**

현재 사실은 repository와 기존 결과에서, CARLA 의미는 공식 0.9.16 문서/소스에서 확인했다. 아래 수치 추천은 실측 성능이나 확정 합격 기준이 아니다. 코드/테스트/설정 변경, CARLA/API, WSL, 모델 설치, 새 테스트, commit/push, Notion 작업은 하지 않았다.

## 1. 기존 구조와 재사용 경계

- [m1_adapter.py](../src/autonomy/adapters/m1_adapter.py): `prepare()`의 capture 카메라는 차량 기준 CARLA 좌표 (-7,0,3.5)m, pitch=-15°, yaw/roll=0°, 640×360, sensor_tick=0.1s. FOV는 코드에서 설정하지 않으며 공식 RGB 기본값은 90°다. 기존 실행의 camera 실제 attribute 덤프가 없는 경우 FOV90 실측으로 기록하지 않는다.
- 카메라는 뒤에서 ego를 보는 chase evidence용이다. 전방 차량/신호 픽셀 크기·ego 차체 가림·시점이 인지에 부적합하다. 큐/저장/최종 ledger 개념은 재사용하되 **Front RGB actor는 별도**로 계획한다. 기존 chase 센서를 이동시키거나 인지 source로 재명명하지 않는다.
- [config/m1_route.json](../config/m1_route.json): ego는 vehicle.lincoln.mkz_2020. 기존 C6 run/result의 wheelbase=2.86046875m. 확인한 C6/curve 결과에는 차체 bounding-box local center/extent/rotation이 저장돼 있지 않아 wheelbase만으로 앞 범퍼/지붕 위치를 계산할 수 없다.
- [m2_shadow_adapter.py](../src/autonomy/adapters/m2_shadow_adapter.py), [m2_control_adapter.py](../src/autonomy/adapters/m2_control_adapter.py): GNSS/IMU는 차량 원점, rotation0으로 장착하며 N0/N1에서 sensor_tick=0.0. [PlanarMount](../src/autonomy/sensor_coordinates.py)는 yaw-only, x전방/y좌측/z상방이고 기존 보정값은 0이다. M3 카메라 pitch나 Radar extrinsic을 이 GNSS 보정에 섞지 않는다.
- 현재 M1/M2 adapter는 예상 외 차량/보행자 및 관련 신호를 거부한다. route_map_validation도 정지 경계 8m 이내 route를 거부한다. 따라서 **센서 두 개만 붙여 기존 run을 그대로 호출하는 것으로 Lead/Signal Shadow가 되지 않는다.** 기존 회귀 조건을 완화하지 않고, 승인된 scenario actor와 신호 접근을 다루는 별도 M3 Shadow orchestration 설계가 필요하다.
- [m3_world.py](../src/autonomy/m3_world.py)는 ego/lead/signal을 필수로 요구하며 좌/우 생략은 None이다. 첫 Lead-only 기록에서 신호 인지가 없다는 이유로 유효한 signal absence를 만들지 않는다. 먼저 observation 단위 로그를 남기고 필수 관측이 실제로 갖춰진 경우에만 조립한다. 실측 tolerance 전에는 완성 WorldState PASS를 주장하지 않는다.

M3-B는 Front RGB1 + Front Radar1만 대상으로 하며 좌/우/후 Radar는 M3-E다. 신호/앞차 인지 결과는 Shadow 로그·평가에만 쓰고 차량 제어에는 전달하지 않는다. ego는 기존 GNSS/IMU→Route/Controller 경로를 유지하는 안을 권장한다. NPC 제어는 시험 설정 전용, GT 감독 개입은 별도 중단으로 표시한다.

## 2. Front 장착/spec 추천 — 아직 실제 적용하지 않음

위치는 ego actor 원점 기준 CARLA x전방/y우측/z상방, m. 회전은 CARLA pitch/yaw/roll, degree다. **장착 수치는 geometry 확인 후 첫 실제 실행 전에 고정할 후보**이며 결과를 보고 몰래 조정하지 않는다.

| 항목 | Front RGB 추천 | Front Radar 추천 |
|---|---|---|
| type | sensor.camera.rgb | sensor.other.radar |
| mount | (1.5,0,2.0)m | (x_front_static+0.10,0,0.8)m |
| pitch/yaw/roll | 0/0/0° | 0/0/0° |
| 해상도 | 1280×720 | 해당 없음 |
| horizontal FOV | 90° | 30° |
| vertical FOV | 위 종횡비의 pinhole 계산 약58.7° | 10° |
| range | 광학 가시성에 따름; 인지 유효거리 TBD | 60m |
| points_per_second | 해당 없음 | 1500 |
| sensor_tick | 0.0, 매 simulation frame 요청 | 0.0, 매 simulation frame 요청 |
| simulation | synchronous fixed delta0.05s, tick 주체 하나 | 동일 |

`x_front_static`은 ego의 **정적 local bounding-box corners**에서 max(x)로 구한다. local 회전이 없다는 확인 없이 center.x+extent.x로 단정하지 않는다. 실제 값은 아직 미기록/TBD이며 이번에는 조회하지 않았다. 이는 자기 차량 제원이지 매 frame GT ego 위치가 아니다. Radar를 차체 앞쪽에 두는 목적은 자기 차체 가림을 피하는 것이며 +0.10m는 장착 여유 후보다. z0.8m는 차량 후면을 향하고 10° vertical FOV는 과도한 노면 반사를 줄이려는 첫 설계안이다. 낮은 물체/굴곡 coverage 보장은 아니다.

RGB x1.5/z2.0은 전방 지붕 근처에서 hood/차체 가림을 줄이면서 신호를 위로 잘라내지 않도록 수평으로 보는 후보다. 지붕/범퍼 실측, 맑은 낮 첫 정지 이미지의 ego occlusion과 신호 크기를 확인한 뒤 사용해야 한다. 1280×720은 기존 evidence보다 가로세로2배로, 차량 검출과 작은 신호 ROI의 원본을 확보하기 위한 절충이다. 90°는 한 전방 센서로 차선 주변과 신호를 함께 담기 위한 추천이며 먼 신호 판독 보장은 아니다. 예를 들어 가상 0.2m 표적이 40m에 있으면 pinhole상 약3.2pixel뿐이다(실제 CARLA lamp 치수 아님).

차량 detector는 원본에서 모델 입력 크기로 resize/letterbox하고 변환을 기록한다. 신호 색 판정은 가능한 원본 ROI를 사용한다. evidence preview는 동일 원본의 640×360 축소본으로 만들 수 있고 평가 원본을 대체하지 않는다. 초기 B의 전방 관측에는 chase 카메라가 필수는 아니다.

카메라 projection 초기 후보는 lens_k=0/lens_kcube=0 등 왜곡을 명시적으로 끄고 postprocess 효과를 단순화한 조건이다. exposure/gamma 등 실제 지원 attribute와 적용값을 모두 덤프하고 고정해야 한다. 지원 확인 없이 선택값을 적용하거나, FOV만으로 왜곡이 없다고 가정하지 않는다. 향후 postprocess 조건 변화는 별도 실험이다. 공식 sensor 속성/단위 근거: [0.9.16 Sensors](https://carla.readthedocs.io/en/0.9.16/ref_sensors/).

Radar1500pps/20Hz는 frame당 약75개의 **시도 ray** 규모이며 실제 반환점 수는 hit에 따라 달라진다. 60m는 20km/h의 첫 제한적 직선 Shadow 범위를 위한 추천, 30°는 전방 차로에 측정 밀도를 남기려는 선택이다. 실제 유효거리·누락률은 측정 대상이다. N0는 GNSS/IMU 조건이며 RGB/Radar의 완전 무오차를 뜻하지 않는다. Radar seed attribute 지원 여부와 기본 난수 상태는 설치된 blueprint 확인 후 기록하고 존재를 추정하지 않는다.

## 3. 좌표계 / image projection

| 공간 | 계약 |
|---|---|
| Camera image | u우측/v아래, 좌상단 원점, pixel, 원본 W/H; BGRA 원본과 모델 RGB 구분 |
| Radar local / ego CARLA local | x전방/y우측/z상방; 극좌표 angle rad, depth m |
| Camera optical | X우측/Y아래/Z전방 |
| CARLA world | x/y/z 원 좌표, CARLA yaw/rotation convention |
| 프로젝트 world/ego | x전방 기준, y부호 반전: (x,-CARLA_y,z), yaw=-CARLA_yaw(rad) |
| Route/lane | 호길이 s[m], 왼쪽 lateral positive, 진행방향 tangent; road/lane/s 주소와 별개 |

Radar point를 r=depth, a=azimuth, e=altitude라 하면 local Cartesian 후보는 `(r cos(e) cos(a), r cos(e) sin(a), r sin(e))`다. 오른쪽 점이 y+, 위쪽이 z+인지 초기 오프라인 축 시험 및 실측 projection에서 확인한다.

동일 원 측정 frame의 rigid attachment라면 **동적 world pose 없이** `p_cameraUE = inverse(T_ego_camera) × T_ego_radar × p_radar`로 옮긴다. T는 저장한 정적 장착 행렬이며 spring-arm을 사용하지 않는 안이다. optical 좌표는 `(Y_UE,-Z_UE,X_UE)`. pinhole `fx=fy=W/(2 tan(HFOV/2))`, cx=W/2, cy=H/2; u=fx X/Z+cx, v=fy Y/Z+cy, Z>0 및 영상 범위 조건을 검사한다. 추천1280/FOV90에서는 fx=640pixel이다. crop/resize/letterbox 및 distortion 변환을 동일하게 적용해야 box와 비교할 수 있다. [공식 projection 예제](https://carla.readthedocs.io/en/0.9.16/tuto_G_bounding_boxes/)의 축/K 의미를 참고하되 예제의 GT actor transform은 센서 경로로 가져오지 않는다.

첫 association은 저장된 **동일 sensor frame의 camera/radar pair**를 우선 사용한다. 서로 다른 시각을 그냥 정적 extrinsic으로 겹치지 않는다. 후속 temporal association은 sensor-derived ego pose history로 자차 운동을 보정해도 움직이는 표적 자체의 운동 오차가 남으므로 별도 설계다. 지금은 GT pose 보정이나 target GT 궤적 보간으로 해결하지 않는다.

같은-frame 영상 투영과 달리 world/route 관련성에는 sensor EgoState의 pose를 사용한다. 기존 EgoState는 yaw-only여서 pitch/roll 동역학에 의한 원거리 map ROI 오차가 남는다. 첫 조건은 평탄한 직선이며 이를 IMU 완전 자세추정 완료로 표현하지 않는다.

## 4. raw / derived / evaluation 로그 계약

아래 파일명은 **새로 구현할 schema 제안**이며 아직 collector는 없다.

| 경로 | 최소 기록 |
|---|---|
| metadata.json | run/session ID, code SHA, CARLA version/map, seed/조건, static map hash, ego static geometry, sensor role/actor ID/type, requested+actual attributes, mount 행렬/좌표계/단위, K/distortion/preprocess, raw capture window/예산 |
| sensor_raw/front_rgb/index.jsonl + images/ | sensor ID, frame, simulation timestamp, width/height/FOV, encoding BGRA8, 원본 ref/hash/bytes, callback 순서·arrival_monotonic_s, 누락/저장상태 |
| sensor_raw/front_radar/ | ID/frame/timestamp/arrival; packet별 detections 배열 및 각 depth_m/azimuth_rad/altitude_rad/velocity_mps, 원 float32 buffer ref/hash/byte order/필드 순서 |
| sensor_ego/ | GNSS/IMU raw origins, EgoState timestamp/frame/pose/speed, validity; evaluation GT 혼합 금지 |
| perception_shadow/ | image ref, raw radar packet/point indices, detector box/class/score, relevant lane/route 근거, association 상태/이유, rear-surface proxy, derived gap/speed, coverage/validity, 모든 MeasurementOrigin |
| timing/ | simulation snapshot/tick event, callback·processing start/finish monotonic, emission 당시 simulation time/frame, 대표 stamp, 원 센서 age/skew, dropped/pending/out-of-order/duplicate counts |
| evaluation_gt/ | 동일 측정 frame의 실제 lead ID/pose/box/속도/gap, 실제 signal state/정지 위치/collision, 평가 정답 label 및 가림 판정; perception 입력 금지 |
| assessment.json / result.json | contract/data-integrity/lifecycle와 perception 분포를 분리, 근거파일·표본수·미측정, final byte/file counters, cleanup/restoration |

Radar raw buffer는 공식 구조상 velocity/azimuth/altitude/depth 순서의 float32이므로 직렬화 metadata에서 명시한다. 필드 이름의 `altitude`는 높이 m가 아닌 elevation angle rad다. [RadarData.h](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/LibCarla/source/carla/sensor/data/RadarData.h).

`SensorData.transform`은 실제 world transform이므로 production raw DTO의 pose로 사용하지 않는다. 저장이 필요하면 evaluation_gt 전용에 둔다. callback은 raw 복사/식별/queue만 수행하고 ML이나 전역 latest-state overwrite를 하지 않는다. sensor actor ID는 출처 식별용이며 GT target actor ID와 다르다.

### 데이터량과 evidence 보존

1280×720 BGRA는 frame당3,686,400bytes, 20Hz에서 초당73,728,000bytes다. 200MiB를 무압축으로 약2.84초에 채울 수 있으므로 장시간 full raw 저장을 기존 예산 안에서 가능하다고 약속하지 않는다. **첫 capture는 고정된 짧은 분석 window와 보수적인 frame 상한(예:40장, 무압축 약140.6MiB)을 권장**하고 시작/끝 frame과 전체 저장 예산은 실행 전 확정한다. 필요 시 원 화소를 복원 가능한 lossless PNG로 보존하며 JPEG/MP4는 원 평가데이터를 대체하지 않는다.

로그 metadata와 Radar 원본은 전 구간, RGB 원본은 사전 명시한 분석 window를 보존하는 안이다. 원 영상이 없는 구간은 coverage/분석 대상 밖으로 기록하고 검출률 분모를 몰래 줄이지 않는다. 첫 성능 분석은 원본이 있는 window에 한정하고 충분한 표본 확보는 이후 별도 설계다. chase는 기본 제외해 중복 촬영 예산을 아낀다. 압축률 실측 전 장시간 PASS를 주장하지 않는다.

예산/queue 초과는 명시적 controlled failure 또는 incomplete capture이며 조용히 파일을 버리고 성공 처리하지 않는다. 완료 image ledger·inventory·실제파일·live final bytes/count를 final drain 이후 비교하고 종료 후 stray frame 및 pending 유실을 기록한다. GPU 지연 때문에 종료 frame의 영상을 받기 위한 추가 tick이 필요한지는 후속 capture 설계에서 다루며, 숨은 주행 cycle을 만들지 않는다.

## 5. 차량 detector 대안

다음 비교는 설계 판단이며 이 환경에서 측정한 정확도/부하는 아니다.

| 후보 | 검출 기대/취약점 | 설치·GPU | 직접 구현/발표 | GT 의존/수업 적합성 |
|---|---|---|---|---|
| Pretrained 2D detector | 차종·배경 변화에 고전 규칙보다 유리할 후보; CARLA domain/small/far/occlusion은 미검증 | ML runtime/weights 필요, 계산량 모델별 차이 | 모델 사용과 직접 기여(전처리·association·시간·거리·평가)를 구분 | GT 입력 불필요, 추천 기본안 |
| 고전 영상처리 | 고정 배경·차량 색에 과적합하기 쉬움, 일반 차량 shape 검출 부담 | 상대적으로 작음 | 규칙 설명은 쉽지만 예외 처리 직접 구현 많음 | GT 불필요, 제한 debug baseline |
| Semantic/instance sensor | CARLA label을 얻어 비교하기 좋음, 실제 RGB 검출 능력이 아님 | 별도 렌더링/actor·저장 비용 | 평가 label 생성 기여 | simulator 정답 성격, evaluation/debug만 |

**추천: 경량 pretrained 2D vehicle detector 계열**로 좁히고 모델 이름/weights/version/license/input size/device는 TBD다. 학습은 첫 단계에 넣지 않는다. [TorchVision 공식 모델 문서](https://docs.pytorch.org/vision/stable/models.html)는 사전학습 detection 모델과 입력/전처리를 제공하지만 현재 장비의 실행속도나 CARLA 정확도를 보장하지 않는다. 이 작업에서는 모델 생성/다운로드도 하지 않았다.

## 6. 신호: relevant ROI 선택과 색상 판정을 분리

| 후보 | 장점 | 실패 가능성/범위 |
|---|---|---|
| 정적 Route/map에 연결한 제한 ROI + HSV/color | 한 직선 신호 시나리오에서 작은 직접 구현, 색상 근거를 설명 가능 | 정적 lamp 위치/route 관련성 metadata 필요, pose·가림·작은 pixel·노출 변화에 취약 |
| pretrained traffic-light detector + color | 위치를 영상에서 찾는 확장성 | 모델 설치/검증 추가, 검출 box만으로 ego 관련 신호가 결정되지 않음 |

**첫 Signal Shadow는 정적 stop-line/lane/lamp anchor로 ROI를 제안하고 RGB 화소로 색을 판단하는 안**을 권장한다. 정적 lamp anchor를 지원 map에서 확보할 수 없거나 projection이 불안정하면 detector 후보로 돌아가야 한다. anchor는 한번 검토한 정적 map 자산이며 매 frame GT bounding box/신호 actor transform으로 ROI를 추적하지 않는다. 정지선 거리는 정적 stop boundary와 sensor EgoState 앞 기준점으로 계산한다.

HSV는 hue/saturation/value로 색을 분리하는 고전 영상처리다. red hue wrap-around, brightness/saturation, lamp 면적/형상, 다중 색·가림·작은 ROI를 처리하고 불명확하면 UNKNOWN/invalid를 남긴다. 수치 임계값은 training/calibration 원본에서 결정하고 별도 평가 frame에서 검사한다. 읽기 근거: [OpenCV HSV inRange](https://docs.opencv.org/4.x/da/d97/tutorial_threshold_inRange.html). 신호가 예정상 RED라는 scenario 지식은 classifier에 전달하지 않는다.

## 7. Radar-camera association 후보

동일 원 frame → extrinsic/optical/K projection → 원본 좌표 vehicle box 안의 후보점 → lane/height/depth 및 radial consistency로 작은 cluster → association 결과 순서다. box padding/cluster 간격/min-points/신뢰도는 TBD다. 한 점이 복수 box에 들어가거나 여러 깊이 cluster가 경쟁하면 ambiguous다.

| 대표값 | 장점 | 위험 |
|---|---|---|
| nearest point | 단순, 가까운 표면 후보 | 노면/다른 물체/이상점 하나에 취약 |
| box 전체 median | 단일 이상점 영향 완화 | 전경·후경을 섞으면 물체 사이 허구의 거리 |
| 일관된 cluster의 robust representative | 오연결·산포를 함께 진단 | 최소 cluster 검증 필요 |

**추천은 유일하게 지지되는 cluster를 선택한 뒤 median 기반 representative와 산포를 기록**하는 안이다. nearest와 전체median은 같은 raw에서 비교 진단으로 남길 수 있다. 다중 후보/점 부족/box 없음/영역 미관측을 valid absence로 바꾸지 않는다. 0점 Radar packet만으로 앞차 없음을 증명할 수 없다. 정지 차량도 대상이므로 velocity0 반사점을 일괄 제거하지 않는다.

## 8. raw range → gap

Radar ray hit를 static mount로 ego에 옮기고 sensor pose로 프로젝트 world에 배치한 뒤 **독립 sensor route projection hint**로 s를 계산한다. ego front reference도 ego 정적 geometry와 sensor pose로 s_ego_front를 계산한다.

`gap_surface_proxy = s_associated_rear_surface_proxy - s_ego_front`를 raw range와 별도로 남긴다. cluster median은 자동으로 rear bumper가 아니며 차체 측면·유리·노면 반사일 수 있다. 실제 rear reference 추정과 geometry bias가 검토될 때까지 `gap_m` 유효한 최종 관측으로 승격하지 않는다. 작은 명시적 차체/표면 보정 후보는 calibration과 별도 평가로 검증하되 대상의 GT 길이/ID/매frame offset을 production 보정에 넣지 않는다.

GT 평가에는 같은 timestamp의 box corners와 독립 route projection으로 `GT bumper-to-bumper gap`을 계산한다. raw depth / surface proxy / derived gap / GT gap을 합치지 않는다. 음수 추정이나 겹침을 조용히 0으로 clamp하여 free gap처럼 보이게 하지 않는다.

## 9. raw radial velocity → longitudinal relative speed

0.9.16 `Radar.cpp`는 ray hit 방향 단위벡터 n과 `(target velocity - radar-origin velocity)`의 내적을 반환한다. 따라서 멀어질 때 양수, 접근할 때 음수라는 **소스 기반 해석**이다. 문서의 짧은 'towards' 설명만으로 부호를 반대로 정하지 않는다. 실제 정지 표적/직진 ego 관측으로 부호를 재확인해야 한다. [공식 Radar.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L179).

단일 ray 속도만으로 완전한 상대속도 벡터를 복원할 수 없다. 첫 평탄·직선·동일방향 lead에서는 표적이 lane tangent t 방향으로만 이동한다는 제한 가정 아래 다음 후보를 비교한다.

`target_long_speed ≈ (v_radial + n·v_radar_sensor_derived) / (n·t)`

`relative_long_speed ≈ target_long_speed - ego_long_speed`

Radar origin 속도는 ego sensor velocity와 `omega × mounting_offset`을 고려한다. 기존 sensor yaw/history와 IMU rate로 표현 가능성을 검토하되 pitch/roll·차선변경이 있는 경우의 완전 운동추정은 하지 않는다. 직선 동축/회전0에서만 raw radial≈relative longitudinal이다. n·t가 작거나 횡방향 움직임이 있으면 나눗셈 결과를 정상 관측으로 내보내지 않으며 angular/geometry validity 수치는 TBD다. **n·t를 곱하는 것과 나누는 것을 혼동하지 않는다.**

raw radial / derived longitudinal / GT target−ego longitudinal을 같은 측정 frame에서 비교한다. GT radar-origin 운동을 사용한 radial reference는 평가 전용이다. 범위는 차량의 선형 운동이며 ray hit body의 복잡한 회전 속도 모델을 실물 Radar 수준으로 주장하지 않는다.

## 10. 시간 정합 Shadow — 성능 threshold를 아직 고정하지 않음

20Hz/every-frame 요청이 callback의 동시 도착을 보장하지 않는다. CARLA는 GPU 카메라가 수 frame 늦게 도착할 수 있음을 설명한다. [동기화 문서](https://carla.readthedocs.io/en/0.9.16/adv_synchrony_timestep/).

GNSS/IMU current-frame 제어 큐와 Camera/Radar history 큐는 분리한다. 기존 M2 SensorTap의 current-frame pair 대기/지난frame 폐기를 Camera에 복사하면 늦은 정상 영상을 잃을 수 있다. 첫 B는 단일 tick 주체가 유한 기간 제어하고 callback은 원 frame을 저장하며, 별도 history에서 동일-frame association을 사후 수행하는 안을 권장한다. 현재 frame camera를 받을 때까지 다음 tick을 무조건 막는 방식도 피한다.

기록할 시점은 (a) raw simulation measurement (b) callback monotonic (c) processing 시작/종료 monotonic (d) 방출 당시 simulation frame/time이다. wall-clock monotonic에서 simulation timestamp를 직접 빼지 않는다. camera/radar age는 방출 simulation time−원 timestamp, processing latency는 finish−start, callback latency는 대응 tick의 client monotonic 근거와 함께 기록한다. 각 분포를 섞지 않는다.

camera↔radar, ego↔camera, ego↔radar skew/frame lag, newest 대표 stamp뿐 아니라 **oldest contributor age**도 보고한다. 오프라인에서 과거 ego와 frame을 맞췄다고 live latency0이라고 기록하지 않는다. 실시간으로 사용했을 때의 emission age를 별도로 재구성한다. raw 수집의 queue capacity/wall timeout은 운영 상한이고 perception freshness 합격 수치가 아니다.

M3-A 조립 시 대표 stamp는 최신 원 측정, origins는 모든 기여 센서다. 실측 tolerance 미정인 초기 Shadow는 age/skew를 계산하고 조립 여부는 NOT_EVALUATED로 남길 수 있다. 임의로 큰 tolerance를 넣어 PASS로 만들지 않는다. calibration 자료를 분석해 허용치와 기존 Behavior.max_age_s 호환성을 정한 뒤 이후 holdout/폐루프 전에 freeze한다.

## 11. GT 경계와 첫 시나리오

GT writer는 sensor 경로와 별도 namespace/queue/file이다. GT lead ID·box·gap·speed·신호색은 오프라인 평가 join에만 쓰며 association 후보 선택, signal ROI 동적 보정, raw gap 보정으로 역유입시키지 않는다. RGB/Radar metadata의 world transform도 같은 제한을 적용한다. 정적 map과 ego 제원은 허용하지만 scenario가 지정한 lead ID는 evaluator만 안다. Semantic actor는 첫 기본 구성에 넣지 않으며 필요 시 별도 평가 승인 대상으로 둔다.

**첫 Lead Shadow 후보:** Town02의 검증된 평탄 직선, ego 목표20km/h/N0/GNSS+IMU, 같은 lane lead1대 일정20km/h, 초기 실제 gap 약30m를 시험 설정에서 확보한다. startup 차이는 평가 로그에 기록하고 첫 분석 window는 사전 지정한 안정 구간으로 제한한다. 다른 교통/관련 신호/앞차 감속·정지는 넣지 않는다. ego가 아직 추종 판단을 하지 않으므로 첫 단계에서 느린 lead를 장시간 따라가며 닫히는 간격을 만들지 않는다. route 길이·lead spawn·window·시간제한은 정적 geometry 검토 후 실행 전에 확정하고 supervisor 개입은 정상 Shadow 성공과 구분한다. negative 상대속도 범위는 이후 별도 조건이 필요하며 같은속도 한 번으로 일반 속도오차를 검증하지 않는다.

**첫 Signal Shadow 후보:** lead 없는 단순 직선의 관련 신호1개를 선정하고 고정 RED와 GREEN 자료를 각각 구분한다. 처음에는 정지 관측으로 ROI/color를 확인하고, 접근 capture는 예컨대 정지선50→30m 같은 사전 구간에서만 실시한 뒤 정적 route endpoint로 신호 전에 정지하는 방식을 검토한다. 구체 route/거리/실행수는 아직 TBD다. RED 통과나 자동 GREEN 재출발을 Shadow 성공으로 요구하지 않으며 실제 STOP_SIGNAL 폐루프는 M3-C다. Signal snapshot GT를 제어조건으로 사용하는 우회도 하지 않는다.

두 시나리오는 **아직 실행 승인/횟수 확정이 아닌 후보**다. 기존 lifecycle 소유 actor 등록·오류정리·최종저장·독립복원은 재사용 우선, scenario actor 관리/신호 원상복원은 별도 설계가 필요하다. fresh-session-per-run, 최초 snapshot→필요 map준비→독립 async/null/rendered baseline→preflight→run→cleanup/독립 post→서버종료 정책을 유지한다. unexpected baseline은 자동repair하지 않는다.

## 12. Shadow 지표와 판정의 수준

| 분야 | 지표/분모 |
|---|---|
| Vehicle detection | 평가 가능한 원본 frame의 lead 검출률, TP/FP/FN, precision/recall, 거리별/가림별 분리; raw 없는 구간/누락률 별도 |
| Association | GT로 사후 채점한 올바른 box↔radar cluster 비율, ambiguous/no-hit/실패율; 매칭 기준 TBD |
| Gap | 유효 pair의 MAE/RMSE/P95/max/bias, surface proxy와 보정 후 분리, 전체 대비 valid ratio |
| Speed | 상대 종방향 속도 MAE/bias/P95/max, raw radial 오차와 분리, 접근/동속 구간별 표본수 |
| Timing | sensor age/oldest age, camera-radar/ego skew, frame lag, processing latency, callback 순서/누락/중복/역순 |
| Signal | relevant selection accuracy, 색 confusion matrix, state accuracy, UNKNOWN율, missed율, age; UNKNOWN을 분모에서 숨기지 않음 |
| Capture/lifecycle | 원본 ref/hash/byte/count, final drain, queue overflow, collision, cleanup/settings/weather/spectator, 독립 post-state |

정확도/거리/속도/시간의 production PASS threshold는 **NOT_YET_DEFINED**다. raw capture/contract/lifecycle의 완전성과 perception의 수치 분포를 별도 보고하고, 결과를 보고 동일 평가자료에 맞춰 threshold를 만들지 않는다. Ground-truth box projection도 실제 가시성을 완전히 대체하지 않으므로 첫 제한 자료의 FP/FN label은 저장 원본을 확인한다.

## 13. TBD와 다음 구현 작업 하나

TBD: ego local box/roof 확인 및 최종 mounts, camera lens/exposure actual attributes, sensor IDs/Radar seed 지원, detector weights/version/license/device, signal 정적 anchor/ROI, cluster/box/geometry 기준, rear-reference 보정, 수신 queue/timeout/window/예산, 실제 시나리오 경로·실행수, calibration/holdout 및 production tolerance. 이 문서의 추천치를 이미 실측된 사양이나 최종 성능 Gate로 기록하지 않는다.

**다음 첫 구현 작업 하나: Front RGB/Radar raw packet·장착 metadata·원 frame/timestamp를 보존하는 독립 Shadow collector의 오프라인 기반을 구현한다.** 기존 M2 제어 수집기와 분리한 bounded queue/history·로그 계약부터 구현·검증하고, 실제 actor 연결은 그 결과와 본 설계 검토 후 별도 승인 범위에서 진행한다. 이번 B0에서는 구현하지 않았다.
