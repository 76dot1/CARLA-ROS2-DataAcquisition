# M3-B3B2 — detector scheduling / latest-frame offline foundation

**M3-B3B2 detector scheduling/latest-frame offline foundation PASS.**

**Actual single-lead vehicle detection Shadow = NOT_RUN.** CARLA vehicle detection accuracy = NOT_VERIFIED. RF-DETR Nano는 Primary candidate이며 production detector/production confidence 최종 확정은 아니다. 이번 작업은 순수 Python fake backend/실제 thread를 사용하는 오프라인 검증이다. CARLA/API/actor/새 모델 다운로드/실제 모델 inference/association/Behavior/Notion 실행은 모두 0이다.

## 1. B3B1 checkpoint와 보존

| 구분 | commit / 포함 파일 |
|---|---|
| 코드 | `d2de46fed046038d8f6764b45b837841968c0cd8` — `Add RF-DETR Nano vehicle detector adapter`: src/autonomy/m3_rfdetr.py, tests/test_m3_rfdetr.py, scripts/benchmark_m3_rfdetr.py |
| 문서 | `4360cfed610404f036d38c0fb0bf0bbd6e23ec87` — `Record RF-DETR Nano offline benchmark`: STATUS.md, NEXT_ACTIONS.md, docs/DECISIONS.md, docs/DEVELOPMENT_LOG.md, docs/M3_B3B1_RFDETR_NANO_BENCHMARK_2026-09-22.md |

기존 신규22/관련424/Windows·WSL770 PASS 로그와 현재 세 source hash, CUDA105calls/exception0/benchmark PASS를 확인한 뒤 각각 선별 stage/diff/check/commit/push했다. 실제 remote main과 local main 일치, staged0을 확인했다. 문서 staged check 최초 exit2는 보고서의 Markdown 줄끝 공백 1곳 때문이었다. 의미 변경 없이 공백만 제거해 재검사 PASS했고, 프로젝트 테스트 실패로 분류하지 않는다. Weights/venv/raw results 및 unrelated modified1/untracked52 제외.

B3B1 low collection threshold0.05의 253개 차량 후보/배경 오탐은 유지한다. 낮은 threshold와 positive GT evaluator 부재를 고려하여 이것만으로 모델 실패/채택 실패를 단정하지 않는다. 새로운 calibration/threshold 결정은 하지 않았다.

## 2. 이번 코드와 경계

- [m3_detector_scheduler.py](../src/autonomy/m3_detector_scheduler.py): nominal cadence, 하나의 inference worker, 최신 대기1개, bounded 결과/진단, warm-up/arm/finish.
- [test_m3_detector_scheduler.py](../tests/test_m3_detector_scheduler.py): ML/CARLA 없이 동작하는 fake backend 오프라인41개.
- 기존 B3A/B2D/B2A/B1/M3-A/Controller/Localization/Route source와 테스트 의미는 변경하지 않았다.

이번에 구현·단위 검증한 경로는 plain `FrontRgbPacket → submit → worker → B3A detect_candidates → ScheduledResult`다. Raw collector에서 반환한 pair.rgb를 연결하는 오프라인 통합 테스트도 포함한다. **실제 M3FrontAdapter consumer에 scheduler를 연결하지는 않았다.** 향후에는 raw validation 이후 accepted RGB를 handoff해야 하며, Camera scheduling이 Radar pair 도착을 반드시 기다리는 설계로 바뀌면 안 된다. 현재 B2A consumer는 unpaired packet의 payload를 공개 반환하지 않으므로 actual runner 설계에서 accepted RGB handoff 지점을 명시해야 한다. 기존 callback에서 직접 inference하지 않는다.

```text
기존 Camera callback → B2A raw ingress (sampling 유지)
                               ↓ 향후 actual consumer handoff: 아직 미연결
                FrontRgbPacket → DetectorScheduler.submit
                                  ↓
                         pending mailbox 0 또는 1
                                  ↓
                          single inference worker
                                  ↓
                   기존 B3A validation / VehicleCandidate
                                  ↓
                    bounded results + counters/diagnostics
```

## 3. Cadence: Camera와 detector rate 분리

Camera `sensor_tick=0`과 simulation20Hz는 그대로다. `SchedulingPolicy(frame_stride=2, fixed_delta_s=0.05, …)`에서 nominal detector10Hz를 계산한다. 정책 필드는 명시적 주입이고 confidence 값은 없다. 현재 actual sensor settings는 수정하지 않았다.

`arm(reference_clock)`가 session-local 기준 frame A를 고정한다. 유효 input F가 `F >= A and (F-A) % 2 == 0`일 때 eligible이다. A=101이면101/103/105, A=200이면200/202/204다. Callback 횟수, 전역 frame의 홀짝, wall-clock 도착 간격을 기준으로 삼지 않는다. 결측 frame이 생겨도 cadence를 뒤로 밀지 않는다. 제출 clock은 실제 측정 시각을 바꾸지 않는다.

accepted input의 frame/time은 엄격히 증가해야 한다. Duplicate/out-of-order는 REJECTED_INPUT이며 최신 pending을 덮지 않는다. 기존 raw 계약의 source/config/shape/finite/future 검사도 유지한다. 비eligible은 NOT_SCHEDULED이고 detector를 호출하지 않는다. 10Hz는 **simulation measurement eligibility**일 뿐 wall-clock 추론 속도나 actual 달성률 보장이 아니다.

## 4. Single-slot latest-frame semantics

submit은 짧은 Condition lock 안에서 metadata/identity/bounds/cadence를 검사하고 immutable raw packet reference만 넘긴다. 픽셀 변환, loader IO, backend inference, 결과 파일 저장, join을 수행하지 않는다. Worker가 처리 중이면 pending 최대1개; 더 새로운 eligible input이 기존 pending을 교체하면 기존 frame에 SUPERSEDED_BY_NEWER event를 남긴다. Active inference는 새 frame 때문에 취소하지 않는다.

따라서 post-warmup scheduler가 직접 보유하는 이미지 작업은 active 최대1 + pending 최대1이다. 1280×720 BGRA라면 작업 raw payload는 최대2×3,686,400 bytes이며, RGB 변환/model allocator/B2A history/backend 자체 메모리는 이 수치에 포함하지 않는다. Loader가 전달한 외부 reference의 생존기간/파일 보존은 actual owner 책임이다. Warm-up payload reference는 warming 종료 시 해제한다.

OS/GIL/네이티브 연산으로 인한 지연까지 제한하는 hard real-time 보장은 아니다. 무제한 FIFO 또는 제출자에게 inference 완료를 기다리게 하는 경로는 없다. SKIPPED_BUSY 정책은 사용하지 않아 counter0이며 busy일 때 latest-frame replacement를 사용한다.

## 5. Frame 상태와 bounded retention

| 상태 | 의미 |
|---|---|
| NOT_SCHEDULED | 비cadence/arm 이전 측정/accepting 외 제출; inference 결과 아님 |
| QUEUED | 유효 eligible frame을 대기 slot에 넣음 |
| PROCESSING | worker가 active 작업으로 가져감 |
| SUCCESS_EMPTY | B3A SUCCESS지만 후보0; 실제 도로가 비었다는 증명 아님 |
| SUCCESS_DETECTED | B3A SUCCESS이고 VehicleCandidate 존재 |
| SUPERSEDED_BY_NEWER | 실행 전 대기 frame이 더 최신 eligible frame으로 교체됨 |
| FAILURE | B3A/backend/출력 검증 실패; empty와 구분 |
| REJECTED_INPUT | source/time/order/config/raw 입력 오류; inference 미실행 |
| CANCELLED_ON_SHUTDOWN | 종료 경계에서 pending 취소 |
| ABANDONED_ACTIVE_INFERENCE | timeout/worker 비정상 종료로 active 결과를 안전하게 받을 수 없음 |

Event/result/duration/warm-up-duration deque마다 명시적 capacity가 있다. 무제한 frame 목록이나 tensor history를 만들지 않는다. 테스트의 event32/result8/duration8 등은 fixture bound이며 production 보존 용량이 아니다. 오래된 records가 밀리면 event_samples_discarded/results_evicted/durations.discarded를 표시하고 lifetime counters는 유지한다. 모든 frame의 영구 로그가 필요하면 향후 runner에서 bounded persistence/budget을 별도로 정해야 한다.

Summary는 제출 Camera 수, eligible/scheduled/processed, empty/detected, superseded, pending cancellation, inference failure, rejected inputs, candidate 총수, 미완료 active frame을 구분한다. `camera_frames`는 ARMED/RUNNING 중 scheduler 제출 횟수이며 callback 전체 count/유일한 accepted frame 수는 B1 raw counters와 함께 읽어야 한다. Warming/pre-arm/종료 이후 제출은 Shadow 통계에서 제외하며 NOT_SCHEDULED를 호출자에게 반환한다.

Duration mean/max는 완료한 B3A call 전체 lifetime 값이고, P50/P95는 **bounded recent samples** 값이다. 전체 run의 정확한 P95라고 표현하지 않는다. Timeout으로 완료하지 않은 active의 duration을 만들어 넣지 않는다. `failed_frames_total`은 완료된 FAILURE와 abandoned active를 합친 값이다.

## 6. 원 measurement와 두 clock domain

결과의 Camera origin/stamp는 B3A로부터 그대로 상속한다. 새로운 completion frame/time을 원 stamp에 붙이지 않는다. Enqueue/start/end/processing duration은 monotonic clock끼리 계산한다. 원 simulation timestamp와 monotonic timestamp를 직접 빼지 않는다.

Owner가 `publish_clock` 또는 submit으로 제공한 마지막 SimulationClock을 completion_reference로 기록한다. 결과의 age_frames/age_simulation_s는 이 reference와 원 stamp 차이다. **자동으로 CARLA current frame을 읽지 않으므로 owner가 clock을 갱신하지 않으면 실제 최신 age를 안다고 주장할 수 없다.** 같은 frame의 timestamp 충돌 및 clock 역행은 거부한다.

41개 테스트 중 지연 frame101의 결과를 reference frame140에서 받는 경우, result origin=101, age=39frames,1.95simulation seconds를 확인했다. 처리 지연만으로 관측을 최신/정상으로 위장하지 않는다. Actual freshness gate/허용 age는 아직 미정이며 association/Behavior에는 연결하지 않았다.

## 7. Warm-up / shutdown lifecycle

`DETECTOR_LOADING → DETECTOR_WARMING → DETECTOR_ARMED → DETECTOR_RUNNING → DETECTOR_DRAINING → DETECTOR_FINISHED`. 실패 시 DETECTOR_FAILED.

모델 로딩은 외부 환경의 책임이다. 준비된 B3A backend를 주입한 뒤 start_warmup을 호출하면 같은 single worker에서 명시적 입력/횟수로 warm-up한다. Warm-up 성공을 기다린 후에만 arm 가능하다. Warm-up 실패 시 sealed FAILED, 재arm/restart 금지. Warm-up 결과는 실제 Shadow 성공률/후보/처리시간 통계에서 제외한다. 실제 RF-DETR warm-up input·횟수는 future runner에서 확정해야 한다. 첫 Shadow는 주행 시작 전에 warm-up을 끝내는 것을 권고한다.

`finish(timeout_s)`는 신규 scheduling 차단 → pending 즉시 취소 → 이미 active로 가져간 작업만 제한 시간 완료 허용 → thread join 확인 → result seal/summary 순서다. Timeout은 호출자가 명시하며 이번에 production 값을 고정하지 않았다. Worker가 pending을 active로 가져가는 lock 경계와 finish 경계가 직렬화되어, 종료 경계 뒤 pending을 새 active로 바꾸지 않는다.

Python thread를 강제로 kill할 수 있다고 가정하지 않는다. 시간초과면 DRAIN_TIMEOUT/FAILED, worker_alive 및 unfinished_frame_at_seal을 남긴다. Active가 나중에 끝나도 결과·성공 카운터/event를 수정하지 않는다. 후속 join에서 worker 종료가 확인되어도 최초 FAILED를 PASS로 소급하지 않는다. Worker 생존 상태는 별도 관측 값이라 나중에 바뀔 수 있다. 무응답 native backend를 안전하게 회수하려면 별도 process 격리가 필요하다.

## 8. 향후 Radar association: frame F 유지

Camera F의 detector 결과에는 **같은 measurement frame F의 Radar**만 대응시켜야 한다. Inference 종료 시점의 최신 Radar를 사용하지 않는다. Frame 일치만으로 timestamp-skew/validity/geometry association이 완료되는 것도 아니다. B2D startup eligibility를 포함한 provenance를 함께 유지해야 한다.

현재 코드 조사:

- [FrontShadowCollector](../src/autonomy/m3_shadow_collector.py)의 pair 반환 시 RGB/Radar pending을 모두 pop한다. `seen`은 중복 검사용 stamp만 유지한다.
- [M3FrontAdapter](../src/autonomy/adapters/m3_front_adapter.py)는 HistoryPolicy(16,16,128,…). 미paired 데이터도 최대15-frame lag 범위를 유지한다(20Hz simulation에서0.75s span).
- **공개 frame-F Radar 조회 API/완료 pair용 retained payload cache가 없다.** 따라서 B1 history가 delayed detector association에 충분하다고 볼 수 없다.

향후 accepted Radar packet 또는 emitted pair와 B2D eligibility를 session/sensor/config/frame key로 제한 보존해야 한다. Result age의 최대 simulation-frame lag 및 callback skew를 측정하고 capacity/expiry를 정한다. 동기 simulation의 wall-clock 실행 속도는20Hz와 같다고 보장되지 않으므로 B3B1 wall latency58ms를 무조건2frames로 환산하지 않는다. 폐기된 F는 MISSING_HISTORY로 처리해야 하고 최신 Radar로 대체하지 않는다. 이번에 cache/association/gap/speed conversion을 구현하거나 기존 B1/B2D를 변경하지 않았다.

## 9. Actual environment A/B 비교

| 항목 | A: perception venv에서 runner + worker thread | B: 기존 runner + 별도 detector process / bounded IPC |
|---|---|---|
| 환경 오염 | 기존 carla-project는 그대로; perception venv에 동일 CARLA client 의존성 검토 필요 | 두 venv 그대로 분리하기 쉬움 |
| 구현량 | 작음; 현재 pure-Python scheduler 경계 재사용 | 큼; message schema/handshake/timeout/process cleanup 필요 |
| 이미지 복사 | immutable bytes reference 공유 가능; 기존 RGB 변환 복사는 별도 | BGRA 전달시10Hz 약35.16MiB/s payload, serialization/copy 추가; shared memory는 관리 구현 필요 |
| 실패 격리 | weak: native crash/GIL/GPU stall가 한 process에 영향 | 상대적으로 강함; worker process 종료/재생성 가능, GPU·OS 자원은 여전히 공유 |
| 재현성 | 하나의 실행환경 freeze + 두 thread lifecycle | 두 환경 freeze + IPC protocol/clock/session identity/bounds 기록 필요 |

**첫 single-lead Shadow에는 A안을 추천하되 아직 채택·설치·실행하지 않는다.** 격리 inference venv에 기존 검증 버전 CARLA client 사용 가능성을 승인 범위 안에서 확인하고, 기존 project venv를 바꾸지 않는 방식이다. 현재 inference venv에 CARLA client를 추가하지 않았다. 증거 입력용 통합부터 작게 확인하고 detector output은 Shadow 로그 전용으로 유지한다. Failure isolation/hard timeout이 핵심 요구가 되는 후속 단계에서는 B안을 재검토한다. 이번에 IPC 구현 없음.

## 10. 오프라인 검증

| 검증 | collected / executed | 결과 |
|---|---:|---|
| 신규 scheduler, 최초 |41/41|PASS exit0,0.156s|
| 미완료 active frame 진단 보완 후 최종 신규 |41/41|PASS exit0,0.152s|
| B3A/B3B1/B2D/B2B/B2A/B1/M3-A + sensor/capture |446/446|PASS exit0|
| Windows Python3.12.14 전체 |811/811|PASS exit0,6.005s|
| WSL Ubuntu22.04.5/Python3.10.12 기존 project venv 전체 |811/811|PASS exit0,40.828s|

신규/회귀 테스트 최초 FAIL0, 기대값 완화0. 최초 신규 PASS 후 timeout의 미완료 active frame 진단을 보강하고 신규→관련→전체 순서로 검증했다. Model/torch/rfdetr 미설치 Windows와 기존 WSL 환경에서 동일하게 통과했다.

포함한 의미:20→10Hz/홀짝anchor/결측cadence, idle비동기, 원stamp/metadata, empty/detected/failure/timeout, pending1개/교체/비eligible 무간섭, 실제100ms 초과 지연 및 최신frame eventual processing, 완료frame분리, warm-up통계제외/arm gate/실패, 종료취소/active완료/timeout/late result seal, bounded 결과/event/duration, duplicate/out-of-order/sourceGT/NaN/future/storage/clock오류, configurable confidence, raw collector20Hz handoff, dependency boundary.

Slow fixture: active101이120ms 이상 지연되는 동안102…201을 제출했다. pending peak1, pending49회 superseded, 실제 처리101과201만 확인했다. 이 수치는 synthetic unit case이며 actual detector10Hz 달성률로 해석하지 않는다.

증거는 로컬 `results/m3/m3b3b2-scheduler-20260923/`의 환경/collection/execution 로그와 최종 source/evidence 보존 검사에 기록한다. 새 B3B2는 미commit·미push·staged0으로 보고한다.

## 11. 미결정 / 다음 작업 하나

Actual 실행 전에 A/B 환경 선택, accepted RGB handoff, warm-up 입력·횟수, drain timeout, retention/persistence 용량, simulation clock publication, 실제 CARLA 동시 latency/VRAM 및 age 정책을 구체화해야 한다. Confidence production threshold는 positive single-lead Shadow에서 actual lead GT/배경FP/raw confidence 분포를 함께 본 뒤 별도 calibration으로 고정한다. 이번 low threshold 결과만으로0.5 등 새 값을 정하지 않았다.

**다음 작업 하나: A안 기반 single-lead detector Shadow actual runner의 최소 연결·실행 전 계약을 설계하고 승인받는다.** 다음 실제 CARLA 시험 목표는 센서기반 ego 제어와 독립된 single-lead RGB candidate Shadow이며, 지금 실행을 승인하거나 시작한 것은 아니다. Association/gap/speed/Behavior로 자동 확장하지 않는다.
