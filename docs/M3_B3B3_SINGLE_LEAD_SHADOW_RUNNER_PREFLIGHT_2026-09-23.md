# M3-B3B3 — single-lead detector Shadow runner preflight / minimum connection design

**Design review completed; unified environment import preflight BLOCKED by missing CARLA client in perception venv.**

**M3-B3B2 detector scheduling/latest-frame offline foundation PASS 유지. Actual single-lead vehicle detection Shadow = NOT_RUN.** RF-DETR Nano는 Primary candidate이며 production detector/production confidence 승인과 다르다. 이번에는 B3B2 checkpoint, source/환경 조사, 문서 설계만 수행했다. CARLA server/API/actor/model 생성/actual inference/설치/다운로드/새 테스트/Notion0. B3B3 설계와 아래 수치는 actual 실행 승인이 아니라 다음 offline 구현의 추천 계약이다.

## 1. B3B2 checkpoint와 현재 기준점

| 분류 | 포함 / 처리 |
|---|---|
| A 코드/테스트 | src/autonomy/m3_detector_scheduler.py, tests/test_m3_detector_scheduler.py |
| B 문서 | STATUS.md, NEXT_ACTIONS.md, docs/DECISIONS.md, docs/DEVELOPMENT_LOG.md, docs/M3_B3B2_DETECTOR_SCHEDULER_OFFLINE_2026-09-23.md |
| C 제외 | 기존 unrelated modified1/untracked52, autosave/raw/weights/venv/results 전체 |

- 코드: `7fb7622c7c62592535db74b6be58f6d8fea29f99` — `Add M3-B3B2 latest-frame detector scheduler` (2files/777insertions).
- 문서: `aa0ad72c8335a7c5beba28bcd30a1910f090c8c3` — `Record M3-B3B2 detector scheduling validation` (5files/181insertions).
- 각각 staged list/diff/stat 및 cached check exit0 후 commit/push. Local/remote main 일치, staged0 확인.
- `results/m3/m3b3b2-scheduler-20260923/final-preservation.json`의 7개 변경파일과 기존117source/53unrelated hash 일치 확인. 신규41/관련446/Windows811/WSL811은 기존 collected=executed/exit0 기록을 읽었다. 이번에 suite를 재실행하지 않았다.
- 아래 B3B3 문서/환경 조사 결과는 미commit/미push다. M2 COMPLETE, mild curve 실제1회PASS, B2B raw actualPASS 유지.

## 2. A안 환경: 실제 조사와 설치 계획을 구분

2026-09-23 00:57:12~00:57:19 KST 두 WSL venv에서 import와 package metadata/CUDA 가시성을 조회했다. 소켓 연결 금지 audit hook, Python `-B`, HF offline 설정을 사용했다. Model instance/weights load/predict 및 carla.Client 생성 없음. 조회 process exit0은 결과 저장 성공이며 통합환경 PASS가 아니다.

| 항목 | carla-project | m3-perception-rfdetr |
|---|---|---|
| Python / ABI |3.10.12 / cpython-310-x86_64-linux-gnu|동일|
| CARLA Python client |0.9.16 import PASS|**ModuleNotFoundError**|
| 프로젝트 adapter/scheduler/RF-DETR 경계 |동일 working tree에서 import PASS|동일 working tree에서 import PASS|
| torch / torchvision |미설치|2.10.0+cu128 / 0.25.0+cu128 import PASS|
| rfdetr |미설치|1.10.1 import PASS|
| numpy / Pillow |미설치|2.2.6 / 12.3.0 import PASS|
| CUDA |해당 ML package 없음|available=true, 1device, RTX4060Ti, total8,585,216,000bytes, runtime12.8|
| unified import verdict |미충족: ML 부재|**BLOCKED: carla 부재**|

현재 project venv 배포판은 carla0.9.16/pip22.0.2/setuptools59.6.0 세 개뿐이다. core와 기존 renderer PNG writer는 stdlib를 사용한다. perception venv에 필요한 최소 추가 package는 **carla==0.9.16 하나**다. 설치된 CARLA WHEEL tag는 `cp310-cp310-manylinux_2_31_x86_64`, Requires-Dist 없음. Ubuntu22.04/Python3.10과 맞는 후보지만 **perception venv 실제 native import/동시 실행은 설치 후 별도 검증 대상**이다.

설치 계획: 승인 후 공식 [CARLA0.9.16 배포 metadata](https://pypi.org/pypi/carla/0.9.16/json)에서 동일 CPython3.10 Linux wheel/size/hash를 고정하고 perception venv에만 설치한다. project venv 전체 복제, torch 교체, editable install, 시스템 CUDA 변경은 필요하지 않다. 설치 전후 두 환경 package 목록을 비교하고 추가된 carla 외 변경이 없음을 확인한다. 이번 설치0.

환경 증거: `results/m3/m3b3b3-preflight-20260923/{carla-project-environment,m3-perception-rfdetr-environment,carla-installed-metadata}.json`. 이전 benchmark 환경의 설치버전과도 대조한다. GPU 가시성은 concurrent VRAM/성능 검증이 아니다.

## 3. One working tree / import-only preflight 설계

[pyproject.toml](../pyproject.toml)은 Python>=3.10, dependencies=[]이며 source 실행을 명시한다. Build/install workflow가 검증된 package라고 가정하지 않는다. 기존 [run_m3_front_shadow.py](../scripts/run_m3_front_shadow.py):11~12 및 [benchmark_m3_rfdetr.py](../scripts/benchmark_m3_rfdetr.py):21~22의 `ROOT/src` 삽입 방식을 그대로 사용한다. 두 venv가 같은 repository의 절대 __file__을 가리킨다는 것을 이번 조회로 확인했다. `pip install -e .` 도입 없음.

추천 import-only helper는 다음을 하나의 strict JSON에 기록한다(아직 재사용 helper를 구현하지 않음).

1. KST/UTC, sys.executable/version/SOABI, repo HEAD·dirty source hashes, 각 모듈 __file__.
2. carla / autonomy adapter·scheduler / torch / torchvision / rfdetr import 결과와 version.
3. CARLA wheel tag 및 package version. native client version과 server version은 **이 단계 NOT_QUERIED**; 실제 서버 단계에 별도 확인한다.
4. CUDA available/device/runtime/VRAM, ML version/weight path·SHA256(읽기만). CPU fallback 금지.
5. 모두 충족해야 exit0/PASS. missing dependency는 BLOCKED/비0; 일부 import만 성공한 것을 전체PASS로 처리하지 않는다. model load/inference/network/actor 생성 분기 없음.

현재 ad-hoc 조회는 위 항목 중 설치 상태를 조사했으며 runnable actual runner가 준비됐다는 뜻이 아니다.

## 4. Runner 책임 / 최소 연결점

```text
one Python process in perception venv — proposed
main: session + sole tick + existing sensor ego control + independent supervisor
  GNSS/IMU → existing Localization/Readiness/Route/Controller → ego control
  Front callbacks → existing bounded ingress → sole raw consumer
                                                ├─ Radar raw writer (no fusion)
                                                └─ accepted RGB → scheduler mailbox
                                                                     ↓
                                                           single RF-DETR worker
                                                                     ↓
                                                   bounded results/events → writer
evaluation-only: same-frame GT lead/ego/camera geometry → GT JSONL / offline IoU
```

Detector output에는 control/Behavior/WorldState feedback 연결이 없다. Actor objects는 adapter에만 남기고 scheduler/evaluator core에는 immutable 숫자 자료만 전달한다. Main만 tick하며 consumer/inference/writer는 tick하거나 settings를 바꾸지 않는다.

| 기존 source 위치 | 확인한 상태 / 필요한 최소 확장(미구현) |
|---|---|
| m3_shadow_ingress.py:233~280 `consume_one` | raw 검증 성공 후 metadata만 반환하며 accepted unpaired RGB payload가 공개되지 않음. 선택적 accepted RGB handoff를 이 경계에 추가. Radar pair 대기 금지; callback inference 금지 |
| m3_front_adapter.py:72~103 `_consumer` | raw JSONL/evidence drain만 함. 명시적 non-inference hook으로 scheduler.submit 연결. scheduler 예외는 primary/secondary failure로 보존 |
| m3_front_adapter.py:105~185 `prepare` | ego/front sensors/static capture/view review가 한 함수에 묶임. optional static-ready hook에서 lead 배치·warm-up·arm 준비. 기존 B2B 기본동작은 변경하지 않음 |
| m2_control_adapter.py:96~104 `evaluation_snapshot` | 모든 other vehicle ID를 반환. M3 전용 wrapper에서 등록한 lead만 별도 분류 |
| m2_closed_loop.py:175~181 | any other_vehicles/walkers/relevant_signal은 ABORT. 기본 gate를 끄지 말고 M3 traffic view에 unexpected ID만 전달하고 전체 ID/허용 ID도 독립 기록 |
| m3_detector_scheduler.py `results/events/summary` | bounded snapshot API만 있고 지속 저장용 atomic drain/sequence 없음. 작은 atomic output-drain/sequence 경계가 필요. 누락을 숨기는 polling 금지 |
| m1_adapter.py:228~287 `close` | sensor와 ego만 소유. lead를 sensor list에 넣지 말고 M3 소유 actor 등록/파괴/잔존확인 추가 |

기존 `drive()`를 통째로 복사하지 않는다. 기존 control cycle 함수를 재사용하는 M3 전용 orchestration과 default-off hook을 우선하며 unit regression으로 M2 기본 경로 불변을 증명해야 한다. 실제 hook/module 명칭은 구현 시 최소 범위로 정한다.

## 5. Lead allowlist와 GT 경계

Fresh baseline은 여전히 vehicle/walker/sensor0이어야 한다. M1 prepare의 initial `Existing traffic` 검사 이전에 lead를 만들면 안 된다. Ego/base prepare 후 명시적으로 생성한 lead의 exact ID + type_id + session generation + role을 등록한다. 같은 role 문자열이나 wildcard만으로 허용하지 않는다.

M3 supervisor의 `unexpected_vehicles = actual_vehicle_ids - {owned_ego_id, registered_lead_id}`. 원래 actual ID 목록과 excluded ID를 함께 기록한다. Registered lead 실종/다른 actor로 교체/진행차로 이탈/정면 충돌위험도 별도 scenario failure로 처리하며 allowlist가 lead와의 충돌 허용을 뜻하지 않는다. Walker·unexpected vehicle·관련신호·collision·ego lane/progress·sensor INVALID/ABORT 보호는 유지한다. GT 감독 개입은 **정상 주행을 계속하는 fallback이 아닌 stop/abort만** 가능하다.

GT evaluator는 exact lead를 알지만 candidate schema에 GT actor ID를 붙이지 않는다. 평가 레코드만 run/session/F로 join한다. Ego 제어에 lead GT gap/speed/box를 넣지 않는다.

## 6. 추천 exact single-lead scenario와 도로 길이 제약

이번은 **설계 추천값**이며 설치/actual run 승인과 다르다.

| 항목 | 추천 |
|---|---|
| 지도/route |Town02, 기존 config/m1_route.json 약90m geometry 그대로, road12/lane-1, ego 시작 OpenDRIVE s=45m|
| ego |vehicle.lincoln.mkz_2020, offset0, 정지 시작, 기존 target20km/h, 기존 GNSS+IMU N0/seed2042|
| lead |동일 blueprint 1대, 같은 lane/진행방향, 다른 교통/보행자0|
| 초기 gap |ego 앞 bbox 끝~lead 뒤 bbox 끝의 lane 방향 간격 **30.0m**. center distance와 구분해 둘 다 metadata 기록|
| lead motion |정적 준비 중 brake hold. driving epoch부터 local forward20/3.6m/s constant-velocity 시나리오 actor; autopilot/TM 미사용. active 관측 구간에서 감속/정지/차선변경 없음|
| 환경/센서 |ClearNoon/daytime/dry, sync0.05s, 기존 front RGB1280×720/FOV90°/tick0, Radar30°×10°/60m/1500pps/tick0 그대로|
| detector |Nano weight/B3B1 preprocessing 유지, CUDA FP32/384, collection0.05, 명시적 ARM frame stride2, raw Camera20Hz|
| moving observation window |**첫 READY로 출발하는 simulation 시점부터8.0s**. 그 뒤 시험 종료를 위한 safe stop/drain. 기존90m geometry를 사용하나 이번 추천은90m 완주 검증이 아님|
| 종료 구분 |`SHADOW_WINDOW_COMPLETE`와 센서 `ABORT`를 분리. 수집 종료 후 ego throttle0/brake1/steer0, GNSS/IMU/GT로 안전정지 및 기존1s hold 확인. Lead constant velocity 해제/제동은 관측 종료 후 teardown에서만 수행|

8초 제안 이유는 결과를 보고 골라낸 시간이 아니라 저장된 정적 지도 제약이다. `results/m2/m2b-20260916-map-01/Town02.xodr` road12는 length176.700315812m/junction=-1, successor road16이다. Ego route는 s45~135m다. B2B 기록 Lincoln local bbox x는 -2.452479839~2.439901829m. 같은 두 차의 bumper gap30m라면 lead center 시작은 대략 s79.892381668m. Lead는20km/h에서8초 뒤 s124.336826113m로 기존 거의직선 구간에 남지만, 약17.425428146초 뒤 road12 끝에 도달한다. Entire ego90m completion 동안 같은 단순도로가 유지된다고 가정할 수 없다.

실제 spawn은 위 근사좌표를 하드코딩하지 않고 현재 map waypoint/lane tangent와 실제 static bbox로 계산·검증한다. 저장된 xodr와 새 서버의 map/source 일치, both endpoints/body corners 및 lead의 전체8초 sweep가 비junction/동일lane인지 확인한다. 이번에는 map API를 호출하지 않았으므로 **actual spawn/continuation preflight NOT_RUN**이다. 90m 완주까지 lead를 계속 앞세우려면 추가 road/교차로 구간 조사가 필요하므로 첫 최소 detector Shadow에는 추천하지 않는다. 이8초 범위 역시 사용자 검토 대상이며 몰래 기존 route completion PASS로 대체하지 않는다.

CARLA의 [constant velocity API](https://carla.readthedocs.io/en/0.9.16/python_api/#carla.Actor.enable_constant_velocity)는 local velocity를 유지하며 실제 값은 근사값이다. 따라서 command20km/h를 GT actual20km/h로 간주하지 않고 lead actual speed/lane trajectory를 기록한다. 이것은 scripted target 조건이고 자율 앞차 제어 검증이 아니다. Lead actor의 미세 heading/physics drift 및 stopping distance는 actual 미검증이다.

## 7. Warm-up / clocks / 시작 순서

1. 환경 preflight/weight hash → process/port0 → fresh server1회 → independent snapshot → 필요시 Town02 명시적 load1회 → async/null/rendered/actor0 재조회. Unexpected sync는 repair 없이 BLOCKED.
2. Base prepare가 sole owner로 sync 적용, ego/GNSS/IMU/front sensors 준비 후 lead 생성·등록. 정적 두 차량 brake hold. Raw B2 수집/콜백처리는 계속 유지.
3. 동일 pipeline에서 accepted static RGB 한 장 Fw와 GT evaluation snapshot 확보, mount/lead view 확인. Inference와 CARLA wait를 callback에서 실행하지 않음.
4. Model load 후 **고정 warm-up10회**를 same worker에서 동일 Fw로 수행(B3B1의10회와 같음). static actual RGB는 실제 shape/color/preprocessing을 검증할 수 있어 우선; synthetic은 포맷 단위시험에는 유용하지만 실제 렌더링/장착 확인을 대신하지 못한다.
5. Warm-up 동안 tick을 멈춘 sync world에서 기다려도 wall시간으로 sensor timestamp를 바꾸지 않는다. Simulator frame 정지가 stale 시간을 늘렸다고 가정하지 않는다. 실제 scene motion 없음; GPU load/latency는 warm-up 전용 통계다.
6. 완료 후 brake 상태에서 필요한 fresh GNSS/IMU frame을 소비하고 raw clock을 따라잡는다. Warm-up에 쓴 옛 센서를 새 frame으로 위장하지 않는다. M2 readiness 초기화는 기존 provider 정책 그대로.
7. Driving epoch A를 명시적으로 기록하고 scheduler.arm(A). Raw static/warmup frame은 Shadow detector 성능분모에서 제외. 첫 READY 이전 ego는 기존 brake 정책, 이후 ego sensor control과 lead motion 시작.

설계 wall budget 추천: load60s, warm-up30s, active drain5s. 최초inference 약1.5s라는 기존 측정에 여유를 준 운영 제한이며 actual latency 합격수치가 아니다. Native load/inference stall은 같은 process thread로 강제 취소할 수 없으므로 timeout 시 PARTIAL/실패를 먼저 저장하고 외부 실행관리자가 fresh session을 정리하도록 한다. 성공으로 처리하거나 CPU/model/resolution을 바꾸지 않는다. 후속 offline 구현에서 timeout 값·failure persistence를 고정하고 검증한 뒤 actual 승인받는다.

Scheduler clock writer는 **raw consumer 하나**로 제한한다. Main은 매 tick의 immutable current SimulationClock을 작은 최신값 공유 경계로 제공하고, consumer가 `publish_clock`/`submit`을 같은 순서로 사용한다. Main과 consumer가 각각 scheduler clock을 갱신해 이전 frame을 제출하는 race를 만들지 않는다. Pending image는 active1+pending1, 새 eligible로 교체되면 원 frame의 SUPERSEDED를 기록한다. Radar arrival을 eligibility 조건으로 삼지 않는다.

실제 predictor callable 안에서 CUDA device/FP32/eval 상태를 확인하고 worker thread 내부에 `torch.inference_mode()`를 적용한다. Main thread context가 worker로 전달된다고 가정하지 않는다([PyTorch2.10 thread-local 설명](https://docs.pytorch.org/docs/2.10/generated/torch.autograd.grad_mode.inference_mode.html)). B3B1처럼 완료된 CPU bbox 변환 및 필요한 CUDA synchronization까지 elapsed 측정 범위에 포함하며 kernel enqueue 시간만 inference latency로 보고하지 않는다. scheduler core에는 torch import를 추가하지 않는다.

## 8. GT 2D bbox evaluator: A안 추천, 아직 미구현

| 후보 | 이점 | 한계 / 이번 선택 |
|---|---|---|
| A actor3D bbox→image projection |추가 sensor 불필요, 같은 Camera geometry로 IoU자료 확보|amodal box/가림·lens오차 고려 필요. **추천**|
| B semantic instance evaluator-only |픽셀 가림/instance mask 평가에 유리|추가actor·렌더부하·동기화·evidence 필요. 첫 최소시험 제외|
| C scenario visibility window |구현 최소|그 window의 후보가 실제lead인지 알 수 없고 FP/FN/IoU 부족. 보조진단만|

[CARLA 공식 bbox 설명](https://carla.readthedocs.io/en/0.9.16/tuto_G_bounding_boxes/)의 static bbox corners→world→Camera inverse transform→optical `(y,-z,x)`→intrinsic K 구조를 따른다. K의 focal은 width/[2tan(hFOV/2)], principal point는 image center다. **여기서는 CARLA 좌표를 사용하고 프로젝트 y 부호반전을 중복 적용하지 않는다.**

GT adapter는 main의 world snapshot F에서 lead/ego transforms와 frame/time을 숫자로 복사한다. Camera pose는 rigid mount와 snapshot F ego transform으로 계산하고, Camera measurement.transform을 평가전용으로 복사할 수 있으면 같은 F에서 교차확인한다. 현재 FrontCallbackBridge는 sensor transform을 의도적으로 읽지 않으므로 GT 정보를 raw perception packet에 넣지 않는다. CARLA sensor data의 [transform은 measurement 생성 시각의 pose](https://carla.readthedocs.io/en/0.9.16/python_api/#carla.SensorData)다. GPU Camera callback 지연 때문에 **최신 actor.get_transform()으로 지난 이미지F를 평가하지 않는다.**

Pure evaluator 입력: session/F/time, lead actor ID·type, lead world pose, bbox local pose/extent, camera pose, sensor/config ID, width/height/FOV, ego-relative position. 숫자 객체만 사용한다. Bbox local rotation/location도 적용한다. Near-plane z=0.05m를 수치적 projection boundary 후보로 두고8corners+12edges를 clip한다. 모든 corner가 뒤면 BEHIND_CAMERA; 교차 edges는 plane intersection 추가, 분모0/음수 억지projection 금지. 투영 envelope와 image rectangle 교집합을 따로 보존하고 degenerate/면적0은 NON_EVALUABLE. Partly outside는 clipped=true/면적비를 기록한다. Near-plane 값은 거리 성능 gate가 아니다.

`geometrically_in_fov`와 `visible`을 구분한다. Box projection만으로 건물/ego hood 등에 가려지지 않았음을 증명할 수 없다. 첫 empty-road/단일lead는 selected overlay 원영상의 visibility review를 붙이고 가림/애매한 frame은 UNKNOWN_OCCLUSION/NON_EVALUABLE로 남긴다. Camera lens/postprocess 실제 attributes도 기록; pinhole amodal bbox를 pixel-perfect visible mask라고 부르지 않는다.

## 9. Matching / age / bounded evidence

Matching은 **동일 session·Camera config·frame F**의 valid result와 GT box만 사용한다. VEHICLE candidate 각각의 IoU/원 confidence/raw class와 max-IoU candidate index를 평가 JSONL에 기록한다. Canonical IoU/confidence threshold는 **NOT_DEFINED**이므로 자동 TP/FP/FN precision/recall을 확정하지 않는다. Low collection0.05 이상 출력, GT lead와 background를 같이 보존하고 이후 calibration한다. IoU>0 하나만으로 detector 정확도 PASS를 만들지 않는다.

시간 정의:
- `processing_duration_s = inference_end_monotonic - inference_start_monotonic`; scheduler end-to-end(B3A 변환 포함)와 backend-only duration을 이름으로 구분한다.
- `queue_wait_s = start_monotonic - enqueue_monotonic`.
- `simulation_age_at_publication_s = last_published_sim_time - camera_measurement_sim_time`, frame age도 함께. Last published clock이 worker가 안 가장 최근 **관측값**임을 명시한다.
- Writer/main이 결과를 읽을 때의 `age_at_observation_s`와 reference F/time도 별도 기록한다. Consumer publication lag를 숨기지 않는다. 서로 다른 clock끼리 빼지 않으며 아직 **decision latency가 아니다**.

Persistence 제안:
- `run.json`: scenario/config/source/dependency/weights hashes, session server PID/start/snapshot metadata, phases, budget.
- `detector-events.jsonl`: sequence, source frame/time, phase/status/reason, monotonic; 미실행/교체/취소/실패를 empty검출과 구분.
- `detector-results.jsonl`: 원Camera sensor/config/F/time, SUCCESS/FAILURE/reason, timing/age, raw_detection_count, candidate_count, bounded raw wrapper outputs `{bbox,raw_class_id/raw_label,confidence}`, candidates `{bbox,category,confidence,raw_detection_index}`, backend/weight/policy reference. Raw tensor/logits 저장 없음.
- `lead-gt.jsonl` 및 `detector-gt-comparison.jsonl`: 평가전용 actor ID와 F별 pose/box/visibility/IoU. Candidate에는 actor ID를 주입하지 않음.
- `summary.json`: Camera raw 및 driving기간 제출분모, eligible/scheduled/processed/empty/detected/superseded/cancelled/failed/unfinished, all persisted durations의 mean/P50/P95/max, 후보 수, final ledger/inventory/bytes, cleanup/restoration/PARTIAL. Scheduler의 recent P95를 whole-run P95로 오표기하지 않음.

Result persistence는 atomic drain 또는 sequence/cursor로 정확히1번 기록한다. Writer가 늦으면 bounded queue 초과를 explicit failure로 남기고 result history에서 이미evicted된 값을 복구한 척하지 않는다. GT numeric history도 frame별 제한(추천256frames=12.8s sim 범위), output queue128records, raw detections1000/frame 및 JSON record256KiB 상한을 구현 전 고정한다. 누락된 exact F는 MISSING_GT_HISTORY이며 최신 GT로 대체하지 않는다. Radar는 raw collection만 유지하고 **이 단계에는 Radar association cache를 추가하지 않는다**.

Overlay 추천은8초 window의 상대시간0/2/4/6/8초에 **사전 지정한 eligible frame 5개**다. 해당frame이 superseded/실패면 NO_DETECTOR_RESULT를 명시한 raw/GT view로 남기고 좋아 보이는 다른frame으로 교체하지 않는다. Detector box/label/confidence와 GT projected box를 색/범례로 분리한다. 별도 static mount preview1장. Raw selection은 static2장+각overlay anchor와 다음frame 총10장=최대12BGRA(44,236,800bytes)로 명시; 예전 B2B22장 조건은 변경하지 않고 새runner policy로 구분한다. Active result 뒤늦게 완료돼도 같은 raw frame을 써야 한다.

총200MiB 상한 유지. 추천 분할: raw48MiB, overlay12MiB, detector/GT metadata48MiB, 기존raw sensor/control logs64MiB, final/lifecycle reserve28MiB. 실제 완료write ledger=inventory=파일합과 count를 검증한다. Final drain 포함한 byte가 기준이며 예약공간초과도 controlled failure다. 용량·frame 선택은 실행 결과에 맞춰 늘리지 않는다.

## 10. 종료 / VRAM / PASS 의미

정상8초 관측 종료 또는 오류에서 새 detector scheduling 즉시 중지→pending취소→ego/lead 시험종료 안전명령→GNSS/IMU+GT 정지확인(기존1초hold 의미 유지)→front final boundary/no new tick→late callback/stop/seal→raw drain, active detector boundedjoin→결과/overlay finalization→owned lead/sensors/ego 정리→settings/weather/spectator복원→독립 snapshot→fresh server 종료 순서다. Detector는 관측boundary 이후 새 inference를 시작하지 않으며 raw sensor의 물리정지 구간은 phase로 구분한다. Detector timeout이 actor cleanup/top-level PARTIAL 저장을 막지 않도록 finally를 분리한다.

GPU 계획: server시작전, renderer/static준비후, model-load후, warm-up후, 주행중wall1Hz 대표값, 종료후에 `nvidia-smi` total used/free 및 제공되는 process정보를 기록한다. Process VRAM이 WSL에서 N/A면 그대로 남긴다. Torch peak allocated/reserved는 load/warm-up과driving을 분리해 기록하고 CARLA 메모리로 오해하지 않는다. CUDA OOM/driver/device error/RPC timeout/worker stalled 발생 시 실패 보존·안전중단, 같은run에서 해상도/model/precision/속도/seed 변경 또는 자동 retry 금지. 8GB 동시 여유와 실제 processing rate는 아직 NOT_VERIFIED.

First Shadow infrastructure PASS 추천(offline 검증 후 actual 실행 전 freeze):
1. Unified imports/nativeversion/weight/CUDA/baseline PASS, one tick owner, 원 source/frame/time 불변, GT fallback0.
2. 기존 GNSS/IMU READY control이 실제 관측구간에 동작, unexpected INVALID0, collision0, unexpected actors0. Registered lead만allowlist, 속도/차로 시나리오 유지.
3. Static warm-up 완료 후만 arm; active≤1/pending≤1, counter identity, 원frame result, failure0/worker 종료/drain정상. Superseded 자체는 FAIL 아님; hard actual10Hz 달성률은 없음.
4. 실제 expected-visible lead frame의 valid CUDA vehicle output>0, exact-frame GT projection/비교자료와 **lead를 제대로 표시한 overlay 최소1개의 시각 검토** 확보. Background 후보만 있으면 positive-observation PASS 아님. Manual visibility/overlap review를 confidence calibration이나 accuracy certification으로 표현하지 않음.
5. 시험 종료 safe stop·GT1초hold, result/strictJSON/선택증거/final counter/budget/cleanup/restoration/독립post actor0/serverexit PASS. 90m route-completion 조건은 이8초 detector infrastructure 시험에 적용했다고 주장하지 않음.

세 부분 `infrastructure_verdict`, `positive_observation_verdict`, `accuracy_status=NOT_VERIFIED`를 구분하고 앞두조건 모두PASS일 때만 첫 detector Shadow PASS. Valid GT/positive 비교자료가 없으면 INCONCLUSIVE/FAIL을 별도 기록한다. B3B1 empty-road low-threshold 오탐과 B2B 두BLOCKED 등 과거 결과는 그대로 유지한다.

## 11. Actual 전에 필요한 최소 offline 구현과 미결정 항목

1. **다음 작업 하나:** unified environment preflight + M3 single-lead runner의 offline 연결 구현. 승인 범위에서 CARLA0.9.16 client 설치가 먼저 필요하며 실제 run은 별도 승인한다.
2. 내부 최소 목록: import-only helper, exact lead ownership/allowlist/cleanup, static-ready warm-up hook, acceptedRGB handoff/clock owner, bounded scheduler output drain/writer, pure GT projection+same-frame numeric cache,8초scenario 종료/안전정지/평가,선택overlay/최종budget/PARTIAL evidence. 범용object tracker/framework 불필요.
3. Offline 검증: extra/wrong lead ID 차단, 기존M2 gate불변, warm-up 동안control진입금지, backendstall이tick소유권변경안함, clock race/GTsameframe, bbox 앞/뒤/near-plane/부분화면/가림unknown, writeroverflow/eviction, seed/선택frame재현, timeout때top-level결과보존/cleanup, 기존Windows·WSL전체 회귀. **이번에 새 test 실행0**.
4. 아직 미결정: production confidence/IoU match threshold, accuracy/FP/FN gate, actual result-age/tolerance, actual10Hz 달성률, concurrent GPU margin. 운영용warm-up10/load60/warm30/drain5/8초window/storage상한은 본문 추천안으로 구현 전에 검토·고정할 것.

GT 기반 bbox는 Perception이 아니고, Radar raw 수집은 fusion이 아니며, sensor ego가 달리는 동안 detector가 관측만 한다. FOLLOW/신호Behavior/gap/relative-speed/차선변경 구현은 포함하지 않는다. B3B3 설계는 미commit·미push·staged0으로 사용자 검토를 기다린다.
