# M3-B2 — Actual Front RGB/Radar connection preflight contract

2026-09-22 KST. **문서 기반 연결 사전 계약 검토 완료. 실제 환경 preflight PASS가 아니다.** Actual Front RGB/Radar CARLA collection = NOT_RUN, actual perception = NOT_RUN / NOT_IMPLEMENTED, actual sensor timing tolerance = NOT_YET_DEFINED.

B1 코드/테스트 checkpoint **d2a1bf6081b07330c6d65d95a49dc89be04a3c34**, B1 문서/상태 checkpoint **dcb2dea33f7af51fa6cf1505873ac9db3a7f6f31**를 정상 push하고 local/remote main 일치·staged0을 확인했다. 기존61/255/Windows509/WSL509 PASS 로그와 B1 source hash가 일치했다. **이번에는 테스트·WSL·CARLA/API·actor·설치·코드 변경을 수행하지 않았다.** B2 문서는 미commit/미push로 검토 대기한다.

## 1. 기존 코드에서 확인한 연결점

| 근거 | 실제 구현과 이번 설계의 경계 |
|---|---|
| [m3_shadow_collector.py](../src/autonomy/m3_shadow_collector.py):128,136–238,240–268 | push/finish/summary가 같은 Lock을 사용. 동시 insert와 pair 한 번 반환은 오프라인 검증됨. packet 검증·history 검색·퇴거도 lock 안에서 하므로 callback이 무조건 즉시 끝난다는 보장은 없음 |
| [test_m3_shadow_collector.py](../tests/test_m3_shadow_collector.py):390,412 | finish 반복 호출과 concurrent duplicate pair-once 검증. 실제 CARLA stop 경쟁·외부 ingress·writer drain을 검증한 것은 아님 |
| [m1_adapter.py](../src/autonomy/adapters/m1_adapter.py):52–105 | baseline 저장→sync/.05→Route 검사→ego/충돌센서→brake→20 tick. 이 20 tick을 B2 collection 시작 이후처럼 소급하지 않음 |
| [m2_control_adapter.py](../src/autonomy/adapters/m2_control_adapter.py):61–111 | super.prepare 이후 GNSS/IMU 생성. ControlTap은 현재 frame만 받는 엄격한 M2 정책. Front 지연 입력은 별도 수집기로 연결 |
| [m1_adapter.py](../src/autonomy/adapters/m1_adapter.py):228–289 | close는 센서 stop/destroy→ego destroy→actor 부재 확인용 tick→weather/view/settings 복원→충돌 큐 drain. Front writer/ingress quiescence를 대신하지 않음 |
| [final_capture.py](../src/autonomy/final_capture.py):77–90 | final drain 이후 ledger/inventory/files 집계 원칙을 재사용. [capture_evidence.py](../src/autonomy/capture_evidence.py)의 현 PNG 검사는640×360 전용이라720p/BGRA writer로 그대로 재사용하지 않음 |
| [m2_closed_loop.py](../src/autonomy/m2_closed_loop.py):175–188 | 타 차량/보행자/관련 신호는 supervisor 중단, sensor stop이 정상 종료. 이 보호를 해제하지 않음 |

첫 actual 범위는 **Front RGB1 + Front Radar1 raw collection / timing characterization**이다. M3-B 내부 후속 B3에서 detector/association Shadow를 다룬다. 좌/우/후 Radar·M3-A WorldState 실제 연결·Behavior는 아직 포함하지 않는다.

## 2. Callback bridge의 책임

추천 경로: **CARLA callback → bounded ingress queue → 단일 collector consumer → B1 raw packet/pair → 별도 metadata/selected-image writer**. 모두 향후 구현이며 이번에는 코드가 없다.

callback 진입 즉시 같은 client process의 `time.monotonic_ns()`를 기록한다. 작은 admission lock으로 session generation/config, 상태, callback sequence, active-callback count를 확인한다. 이 lock 안에서 CARLA RPC/영상복사/쓰기/collector 호출을 하지 않는다. 원 frame/timestamp·규격을 추출하고 RGB bytes를 수명 독립적으로 복사하거나 Radar point를 immutable tuple로 변환한 뒤 put_nowait로 전달하고 finally에서 active count를 줄인다.

callback 안에서 PNG/JPEG 인코딩·디스크 쓰기·detector inference·clustering·GT 조회·WorldState assembly·sleep/queue 여유 대기는 금지한다. 원 CARLA SensorData 객체나 world transform을 collector 밖으로 넘기지 않는다. 변환 자체는 공짜가 아니므로 RGB copy/byte bound와 Radar detection bound를 먼저 검사하고 callback 소요시간을 기록한다. 예외가 발생하면 error counter/reason을 남기고 정상 raw packet을 합성하지 않는다.

session/config prefix+actor ID/type은 callback closure에서 주입한다. payload가 자기 identity를 임의 선택하지 못하게 한다. 이전 session의 late callback은 bridge에서 거부한다. B1의 config reference 검증과 새 collector/session 원칙을 유지한다.

## 3. Thread-safety / 두 후보 비교

| 구조 | 장점 | 제한 |
|---|---|---|
| A callback→B1 직접 push | 외부 queue가 없고 단순; 현재 Lock이 collector state를 보호 | 다른 callback/summary와 lock 경쟁, Radar 검증/history 검색 시간 발생, 반환 pair를 callback에서 어디로 보낼지 추가 경계 필요 |
| B 작은 ingress→단일 consumer | callback이 collector/IO를 기다리지 않음, 모든 제출 결과를 한 소비자가 기록, 종료 drain 경계 명확 | queue cap/overflow/admission/worker 종료와 시간 registry가 별도 필요 |

**B를 추천한다.** ingress는 callback→consumer 이동을 위한 짧은 queue, B1 history는 서로 다른 시각에 도착한 동일-frame counterpart를 기다리는 frame window다. 역할이 다르며 영상 복사본을 각 계층에서 새로 만들지 않는다. pair를 무제한 output queue에 쌓지도 않는다. queue.put_nowait도 짧은 내부 lock은 사용할 수 있으므로 lock-free라고 부르지 않는다.

consumer가 B1 push/finish/summary를 소유한다. summary를 매 callback마다 복사하지 않는다. B1의 Lock을 제거하거나 새 global lock으로 모든 작업을 감싸지 않는다. ingress full은 해당 sequence/frame의 overflow를 기록하고 raw collection infrastructure failure로 처리한다. callback 안에서 기존 packet을 조용히 버리거나 GT로 제어를 대체하지 않는다. tick 주체가 controlled stop/cleanup을 수행한다.

queue slots뿐 아니라 payload bytes, 동시에 복사 중인 callback 수/bytes, B1 pending bytes, writer queue bytes를 합친 명시적 memory cap이 필요하다. 구체 queue/window/cap 수치는 offline 부하 fixture와 실제 attachment 직전 운영계약에서 정하며 실제 perception timing tolerance와 혼동하지 않는다.

## 4. Clock domain과 callback 순서

| 값 | 의미 |
|---|---|
| measurement frame / timestamp_s | 원 CARLA simulation 측정; 수정 금지 |
| arrival_monotonic_ns | callback 진입 직후 client monotonic; 원 정수도 envelope/log에 보존 |
| B1 arrival_monotonic_s | 위 ns / 1e9, 같은 clock origin. UTC/KST와 직접 혼합하지 않음 |
| ingress admission sequence | admission lock에서 부여한 총순서; timestamp와 불일치하면 숨기지 않음 |
| B1 CollectionResult.sequence | consumer가 collector에 제출한 순서. callback→copy→enqueue 순서가 뒤집힐 수 있어 앞 sequence와 별도 기록 |
| tick request / return monotonic | 단일 tick 주체가 기록하고 반환된 frame/simulation time과 연결하는 registry |

실제 measurement 생성의 client wall timestamp는 알 수 없다. optional MeasurementTick은 해당 frame과 연결된 tick-request client monotonic 기준이며 arrival−request는 **tick 요청 이후 도착 간격**이지 순수 네트워크/GPU latency가 아니다. registry가 없으면 None/NOT_MEASURED다. sensor.timestamp와 time.monotonic을 빼지 않는다. CARLA platform_timestamp도 검증 없이 Python monotonic과 같은 origin으로 취급하지 않는다.

**callback이 tick 반환보다 먼저 올 수 있는 경쟁:** packet을 ingress에 보존하고 tick 주체가 해당 simulation snapshot을 publish한 뒤 consumer가 push한다. B1에 아직 publish되지 않은 frame을 즉시 주입하여 FUTURE_MEASUREMENT로 오판하지 않는다. bounded wait/timeout은 consumer 경계에서 관리하며 callback이나 tick 주체가 Camera 현재 frame을 기다리며 simulation을 정지시키지 않는다. 실제 미래/불일치 또는 registry timeout은 별도 실패다. clock을 packet에 맞춰 가짜로 앞당기지 않는다.

B1 age는 소비 당시 최신 publish된 simulation time−원 측정 time이다. queue wait와 collection 후 처리시간은 client monotonic끼리 계산한다. 동일-frame pair ratio가 높아도 실시간 latency0/WorldState freshness PASS를 뜻하지 않는다.

## 5. RGB/Radar 후보와 mount 확정 절차

| 항목 | RGB 후보 | Radar 후보 |
|---|---|---|
| CARLA ego-local translation | (1.5,0,2.0)m | (x_front+0.10,0,0.8)m |
| pitch/yaw/roll | 0/0/0° | 0/0/0° |
| 주요 spec |1280×720, horizontal FOV90° | horizontal30°/vertical10°,range60m,1500pps |
| requested tick |0.0 |0.0 |

후보는 [B0 설계](M3_B0_FRONT_SENSOR_SHADOW_DESIGN_2026-09-22.md) 그대로이며 이번에 production 값으로 hardcode하지 않는다. 실제 ego blueprint 및 bounding_box의 local center/extent/rotation을 저장한다. **x_front는 local box8개 corner를 box rotation/translation으로 ego 좌표에 옮긴 뒤 max(x)**다. vehicle.get_transform()의 world pose로 매 frame 보정하지 않는다. box 회전이0일 때만 center.x+extent.x로 단순화할 수 있다.

box만으로 hood/roof mesh와 실제 가림을 증명할 수 없다. 절차는 정적 geometry 확인→조건부 mount 승인→한 번 센서 생성→requested/actual attrs 및 transform을 immutable config로 저장→brake 유지한 정지 frame 수신→전방 도로/hood·roof 가림/하늘 과다·Radar 자기 차체 hit 검토다. 이 검토 결과는 `mount_preflight` evidence로 별도 남긴다. 미충족이면 정상 주행 전 BLOCKED로 종료하고 같은 run 안에서 몰래 reposition하지 않는다. 후보 mount를 이미 실측 확정됐다고 기록하지 않는다.

빈 도로에서 먼 신호등 판독 가능성이나 lead coverage까지 검증됐다고 주장하지 않는다. RGB distortion/postprocess/exposure 값, Radar seed/지원 attrs는 실제 blueprint에서 확인·기록한다. Camera/Radar 자체를 N0 무오차 센서라고 부르지 않는다. N0는 기존 GNSS/IMU 운영조건이다.

## 6. Immutable session/config metadata

session ID/generation, code SHA, server PID/start time, client/server version, map/OpenDRIVE hash, snapshot id/frame/timestamps, baseline/settings/prepared settings, ego blueprint/static bbox, 모든 센서 actor ID/type/role/parent, requested+actual attributes/tick, rigid local transforms와 단위, image encoding/intrinsics, Radar buffer layout, GNSS/IMU profile/seed를 저장한다. **WorldSnapshot.id는 snapshot identifier**이지 episode ID가 아니다.

ingress/history/writer 정책, memory/file budget, 선택 frame/window와 startup/measurement/tail/cleanup 단계 정의도 run 전에 저장한다. 실제 ID와 attrs를 얻은 뒤 config를 한 번 seal하고 packet은 session-qualified config reference를 사용한다. mount 검사·state 전이는 별도 append-only lifecycle 기록이며 immutable config를 덮어쓰지 않는다. CARLA 객체/동적 GT transform은 production metadata 구조에 넣지 않는다.

## 7. Canonical startup 제안

1. 기존 fresh-session-per-run 절차: process/port baseline 확인→검증된 launcher로 전용 server→최초 independent snapshot→필요한 경우에만 explicit Town02 preparation→Town02/async/null/rendered/actor0 재조회. unexpected baseline은 자동repair하지 않는다.
2. 출력 경로 충돌/예산/코드·고정조건 검사. B2 ingress/history/writer와 lifecycle 소유권 구조를 만들되 아직 packet을 받지 않는 상태로 둔다.
3. 기존 M2 prepare를 재사용할 경우 original settings/weather/view 저장, sync/.05 적용, ego/충돌센서와 초기20 tick 이후 GNSS/IMU가 준비된다. **이 구간은 FRONT_NOT_ARMED**로 기록한다. 순서만 바꾸려고 M2 prepare를 리팩터링하지 않는다.
4. sync가 유지되고 tick 주체가 잠시 정지한 경계에서 ego static geometry 확인→Front 두 actor spawn→각 spawn 직후 소유권 등록→actual attrs/ID/config seal→B1 collector+bridge consumer armed→두 listen 등록. metadata 실패/부분 spawn/listen 실패도 이미 소유한 actor를 cleanup한다.
5. 양쪽 등록 완료 frame F_arm을 기록하고 F_arm 이후 수집을 시작한다. 최초 callback 이전 frame 공백도 외부 frame registry에서 startup gap으로 보고한다. B1의 첫 packet 이전을 추론하지 않는 missing counter만으로 이를 숨기지 않는다.
6. 동일 단일 tick 주체로 brake 유지 정지 관측/장착 preflight→GNSS/IMU READY 확인→승인된 raw-collection 정상 구간. Front raw는 제어 입력이 아니다. warmup과 측정 구간을 구분하며 실제 제어는 기존 SENSOR EgoState→Route/Controller를 유지한다.

단순히 기존 M2 CLI에 capture 카메라를 바꾸면 B2가 되는 것은 아니다. 기존 평가·이미지 validator가640×360 및 M2 성공조건을 가정하므로 향후 얇은 B2 orchestration/result writer가 필요하다. 제어 알고리즘은 재사용하고 M2 결과 스키마를 인지 완료로 재명명하지 않는다.

## 8. Stop 의미와 shutdown/drain 계약

CARLA0.9.16 `Sensor.stop()` 문서는 listening 중단을 뜻한다. 공식 `ServerSideSensor::Stop`은 unsubscribe 후 listening bit를 끄며, `Simulator::UnSubscribeFromSensor`는 stream unsubscribe로 전달한다. 읽은 경로에는 **우리 Python callback의 active count나 queue/writer를 join하는 보장**이 없다. 이를 `stop 반환 = 모든 pending callback 완료`로 해석하지 않는다. TCP 소스도 callback 실행 경로와 socket Stop을 구분한다. 실제 late-callback 거동은 향후 측정 대상이다. [Sensor API](https://carla.readthedocs.io/en/0.9.16/python_api/#carlasensor), [ServerSideSensor.cpp](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/LibCarla/source/carla/client/ServerSideSensor.cpp), [Simulator.cpp](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/LibCarla/source/carla/client/detail/Simulator.cpp), [stream TCP Client.cpp](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/LibCarla/source/carla/streaming/detail/tcp/Client.cpp).

종료는 bridge 상태 **RUNNING→DRAINING→SEALED→FINALIZED**로 관리하는 제안이며 새 차량 safety state machine이 아니다.

1. 정상 구간 종료/safety stop 완료 후 **새 driving/control tick 중지**, 마지막 simulation frame F_end/time과 센서별 last-seen을 고정한다. 실패 시 기존 safe command 경로를 먼저 사용한다.
2. DRAINING에서 이미 측정된 frame≤F_end의 늦은 callback을 한정 wall 시간 동안 허용한다. queue가 순간 비었다고 drain 완료로 보지 않는다. stop RPC/대기를 admission lock 안에서 호출하지 않는다.
3. Front sensor.stop을 요청한다. stop 동안 진입한 callback도 기존 admission 규칙으로 계수한다. 다음 SEALED 전환은 짧은 lock 아래 원자적으로 처리한다. SEALED 이후 callback은 collector/writer에 들어가지 않고 별도 late-rejected counter만 증가시킨다.
4. 이미 admitted된 active callback0을 유한 시간 기다린 뒤 ingress consumer가 입장 완료 packet을 끝까지 처리한다. 입장 sequence/완료/변환실패/overflow를 대조한다. timeout이면 성공으로 넘어가지 않고 partial result와 lifecycle FAIL을 보존한다.
5. accepted raw packet마다 전체 metadata/Radar 로그, 선택 RGB는 pair 여부와 무관하게 writer에 전달한다. **collector.finish 전에 selected unpaired 영상도 전달**해야 한다. collector.finish는 남은 frame 요약과 참조 해제일 뿐 파일 저장이 아니다. 더 이상 push하지 않음을 보장한 후 finish한다.
6. writer queue drain/join 및 ledger/inventory/actual files 검증. 최종 bytes/count는 여기서 계산하며 마지막 control cycle 값으로 대체하지 않는다.
7. Front 소유 actor를 destroy하고 성공 여부를 기록한다. 이후 기존 M2 close로 GNSS/IMU/충돌/ego 정리, settings/weather/spectator 복원을 수행한다. 부분 실패 시에도 소유권 registry를 유지하고 중복 destroy/다른 actor 삭제를 피한다.
8. base close의 actor 부재 확인 tick은 **cleanup tick**이며 raw/주행 frame에 포함하지 않는다. SEALED 상태가 유지되어야 한다. independent post snapshot으로 Town02/async/null/rendered/actor0 및 복원을 확인한다.
9. callback/consumer/writer 최종 counters와 late rejection, cleanup/post-state를 모아 top-level JSON을 원자 저장·재parse한다. 전용 server 종료/port 해제를 기록한다. 결과가 실패해도 partial JSON/원본은 보존한다.

**GPU final frame 주의:** Camera는 수 frame 지연될 수 있어 wall-clock 대기만으로 모든 마지막 frame이 반드시 오지는 않는다. 이번 계약은 숨은 추가 world.tick을 넣지 않는다. 분석용 raw window를 주행 종료보다 앞에 두고, 이후 이미 계획한 정상 주행/종점 정지 구간을 배달 여유로 활용하는 안을 추천한다. 마지막 observation frame의 unpaired/tail gap은 그대로 보고하며 모든 frame 수신을 주장하지 않는다. 선택 window가 미완료면 required evidence 실패다. 별도 정지 flush tick이 필요해지면 다음 승인/사전정의 항목이며 자동 추가하지 않는다. [CARLA GPU sensor 지연 설명](https://carla.readthedocs.io/en/0.9.16/adv_synchrony_timestep/).

## 9. Camera 저장 방식 / 200MiB 예산

| 후보 | 장점 | 제한 |
|---|---|---|
| 전체 run PNG/JPEG sampling | 긴 구간 개관, 저장량 제한 | 시간 연속성 부족, JPEG는 색/픽셀 손실; raw 검증 원본 대체 불가 |
| 짧은 연속 window raw BGRA/무손실 PNG | 같은-frame 연속 분석·원본 보존, byte 상한 계산 가능 | 전체 run 영상은 없음, window 밖 분석 불가 |
| every Nth frame | 단순 deterministic 선택 | 사이 frame 누락/색 변화 진단을 대표하지 못함 |

**첫 시험은 사전 지정한 짧은 연속 분석 window의 raw BGRA 보존을 추천한다.** 장착 확인용 정지 원본도 총 RGB 저장 장수 안에 미리 배정하고 별도 phase로 표시한다. Camera/Radar metadata와 Radar raw는 전체 수집 구간에 남긴다. window 밖 RGB도 callback→B1에는 유한 수명 bytes로 전달하되 consumer가 metadata 기록 후 참조를 해제한다. 저장되지 않은 이미지를 나중에도 존재하는 reference로 위장하지 않는다.

1280×720×4 = **3,686,400bytes/frame (3.515625MiB)**. 매20Hz 전체 저장은73,728,000bytes/s이며200MiB가 약2.84초 분량이다. **총40장 이하 후보**는147,456,000bytes =140.625MiB, 나머지59.375MiB를 Radar/metadata/선택 preview 및 포맷 overhead 여유로 남긴다. 장수는 운영 예산 제안이지 인지 성능 threshold가 아니다. 정확한 정지/연속window 배정과 시작 frame, run 최대길이는 실제 실행 전에 정한다.

raw BGRA는 dimensions/encoding을 명시한 원 byte 파일+index/hash로 저장하고 선택적 사람이 볼 PNG는 파생물로 분리한다. PNG만 원본으로 선택한다면 무손실 round-trip과720p 검증기가 필요하며 압축이 항상 작아진다고 가정하지 않는다. preview/기존 chase 카메라 중복 전체 촬영은 첫 시험 기본안에서 제외한다. 기존 PNG ledger 의미를 유지하되 새 raw writer에서 독립 commit-byte ledger와 파일 합계를 검증하는 최소 연결은 아직 없다.

200MiB 이내 실제 최종 evidence 합계와 memory cap은 별개다. count/byte credit을 encode/write 전 예약하고 초과는 controlled failure다. 단순히 filesystem 합을 live counter에 복사하지 않는다. metadata도 전체 run이 무한정 길어지지 않도록 run deadline/byte limit을 사전에 둔다.

## 10. 첫 actual scenario 추천과 safety

**Option1 empty-road bring-up을 먼저 추천한다.** Town02 기존 약90m/20kmh/offset0/N0 GNSS+IMU sensor control, 주변 차량/보행자/관련 신호 없음으로 Front actor 설정·raw 수신·시간·저장·cleanup을 분리한다. Radar 반환점이0일 수도 있으며, 빈 배열 packet 수신과 무수신을 구분한다. 앞차 검출/거리·상대속도 정확도를 이 실행의 질문으로 삼지 않는다.

Option2 lead1대는 의미 있는 반사점/영상 객체 확보에 유리하지만 현재 M2는 타 차량을 거부하므로 별도 scenario actor whitelist와 M3 runner가 필요하다. B3의 후속 후보로 둔다. 허용 actor는 시험에서 생성·등록한 lead ID 한정이며 다른 차량/보행자/충돌/ego sensor invalid/예상 밖 신호/timeout/경로이탈 보호는 유지한다. GT는 평가/중단 전용이며 Front raw가 없어져도 GT EgoState fallback을 만들지 않는다. 이번에는 어느 runner도 구현하지 않았다.

## 11. Actual diagnostics와 infrastructure 기준 후보

run 단계별 total simulation frames(초기20/arming/정지mount/측정/종점tail/cleanup 구분), RGB/Radar callback/accepted count, paired/unpaired, duplicate/arrival역순, frame gap/opened/recovered/unresolved, startup prefix/tail gaps, ingress overflow·byte peak·queue wait·eviction, late-after-seal, 변환오류를 기록한다. 원 sensor↔ego frame/time, arrival ns/admission/consumer sequence, tick registry, B1 age/skew 및 bounded sample discarded도 보존한다. 전체 분포는 per-packet 로그에서 산출하며 B1 최근 sample만으로 전체 분포라고 쓰지 않는다.

아래는 **실행 전 채택할 infrastructure PASS 제안**이며 실제 검증 결과/새 수치 성능 Gate가 아니다.

- 의도한 Front 두 actor/config 생성, requested/actual metadata 저장, mount 사전검토, callback/valid raw 실제 수신. 유효 packet/pair 표본이0이면 성공이 아니라 미검증이다.
- malformed/source/config 오염0, GT source 유입0, 원 stamp 재표기0, duplicate의 정상 이중처리0. 관측된 duplicate 수 자체는 진단값과 구분한다.
- bounded memory 준수, local queue overflow/조용한 drop0, 모든 callback의 처리·거부·오류 accounting 일치.
- 선언한 selected evidence window 저장/무결성/최종 ledger=inventory=files·예산 이내, 결과 JSON 존재/parse. window 밖 raw를 저장했다고 주장하지 않음.
- 기존 sensor-only 주행/safety 보호 유지, collision0, cleanup/restoration·독립 post actor0·전용server 종료.

pair ratio, actual arrival latency/age/skew, sensor가 생성·전달하지 않은 startup/tail frame의 비율에는 아직 hard threshold를 두지 않는다. 인지 정확도/실시간 WorldState freshness는 B2 infrastructure PASS와 별개다. incomplete evidence/cleanup failure를 sensor 특성이라는 이유로 PASS 처리하지 않는다.

## 12. 실제 CARLA 전에 필요한 최소 offline 보완

다음은 이번에 미구현/미시험이며 **별도 후속 구현 제안**이다.

1. fake CARLA-like measurement→raw packet bridge: bytes 수명, ns clock/identity/frame/encoding, malformed/GT 회피 검사.
2. bounded ingress/admission generation gate/단일 consumer: overflow accounting, reversed enqueue/arrival 순서, callback-before-tick-publication 처리, pending registry bound.
3. shutdown coordination: callback 진입↔seal 경쟁, stop exception, late callback, in-flight timeout, selected unpaired writer 전달, finish 이후push0, partial-start 실패 cleanup.
4. 선택window writer stub 및 budget/ledger: last pending image 포함,720p/BGRA 무결성, write failure/예산초과, 재parse. 기존640×360 검사/기존 M2 알고리즘은 그대로 둠.

**다음 구현 작업 하나: callback bridge + bounded ingress + shutdown/drain coordinator의 순수 Python 오프라인 기반을 구현·검증한다.** 이 경계가 없으므로 현재 상태에서 actual Front actor 생성으로 바로 진행하지 않는다. 실제 actor/runner 연결, mount 최종값, 운영 cap/window/deadline은 그 결과와 사용자 승인 후 확정한다.
