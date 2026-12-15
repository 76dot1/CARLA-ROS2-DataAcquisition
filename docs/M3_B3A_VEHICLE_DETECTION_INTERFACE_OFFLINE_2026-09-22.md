# M3-B3A — Front RGB vehicle-candidate detection interface offline foundation

**M3-B3A Front RGB vehicle-candidate detection interface offline foundation PASS**

**Actual vehicle detector inference = NOT_IMPLEMENTED / NOT_RUN**

이번 PASS는 fake backend를 이용한 입력·출력 계약의 오프라인 검증이다. 차량 검출 정확도, 실제 empty-road 차량 부재, RGB/Radar association, gap/relative speed, Behavior, lane change 또는 actual closed-loop Perception 검증을 의미하지 않는다. 기존 B2B raw actual PASS/B2D offline PASS/M2 COMPLETE/Town04 mild curve 실제1회 PASS는 유지한다.

## 1. B2D checkpoint

실제 diff와 기존 신규39/관련330/Windows·WSL693 PASS 기록 및 source hash를 대조했다. B2D 새 source/fixture3개와 기존111 source hash가 일치했다. 기존 unrelated modified1/untracked52 및 대용량 raw evidence는 제외했다.

| 분류 | 포함 | checkpoint |
|---|---|---|
| 코드/테스트 | m3_radar_startup.py, test_m3_radar_startup.py, tests/fixtures/m3_b2b_startup_radar.json | `f970486a0a1b044b86ba4b1d09960417d47134ce` — Add Radar startup velocity validity contract |
| 문서/상태 | B2D 보고서, STATUS, NEXT_ACTIONS, DECISIONS, DEVELOPMENT_LOG | `66d818b76a3ba6d5eb150446f1b44d636aaf2737` — Record M3-B2D Radar startup validity validation |
| 제외 | unrelated/autosave/과거 미추적 파일 및 results raw 전체 | 그대로 보존 |

각 staged 목록/diff/stat/check 확인 후 main으로 정상 push했다. 실제 remote main과 local SHA 일치/staged0 확인. 이번 네트워크 사용은 승인된 Git checkpoint에 한정했으며 모델/패키지 다운로드·온라인 모델 조사는 하지 않았다. B2D 문서의 미commit 표현은 최초 보고 당시의 기록으로 보존한다.

## 2. 이번 변경과 데이터 흐름

신규 파일:

- `src/autonomy/m3_vehicle_detection.py`: 표준 Python dataclass/Protocol 기반 image adapter, detector 경계, 후보 검증, Shadow 결과.
- `tests/test_m3_vehicle_detection.py`: fake backend 신규55개 테스트.
- 본 보고서와 STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG 최소 갱신.

```text
FrontRgbPacket (기존 B1 SENSOR stamp/identity)
  → image_view: raw 계약 + immutable packed BGRA
  → detector_image: 별도 RGB/BGR uint8 buffer (원본 크기 유지)
  → DetectorBackend.detect(image_input) [이번에는 test fake만]
  → DetectionBatch / RawDetection
  → provenance/coverage/bbox/class/confidence validation
  → VehicleShadowResult / VehicleCandidate (2D만)
  → 향후 Radar association [미구현]

GT → 향후 별도 evaluator [이번 미구현]
```

Live adapter/ingress에 연결하지 않았다. 기존 B1/B2A/B2B/B2D/M3-A/Controller/Localization/Route/Behavior/센서 사양·운영계약 변경0. 새 dataclass가 기존 WorldState에 자동 입력되는 경로도 없다.

## 3. Image input contract

기존 `FrontRgbPacket` / `FrontSensorConfig` / `RgbSpec` / `raw_packet_error`를 재사용한다. source=SENSOR, 원 simulation frame/time/validity, camera/config identity, 크기/FOV/encoding/storage/arrival clock을 확인한다. future stamp를 거부하고 과거 frame을 최신 frame으로 다시 쓰지 않는다. 모델별 최종 freshness/latency 임계값은 아직 정하지 않았다.

`CameraMeasurement`에는 sensor_id/config_reference/원 Stamp/width/height/horizontal_fov_deg/원 encoding/image_reference가 있다. `BgraImage`는 **BGRA8, uint8, row-major, stride=width*4, 정확히 width*height*4 bytes**다. 기존 raw 계약대로 padding/다른 stride는 이번에 지원하지 않는다. bytes만 허용하고 bytearray 등 변경 가능한 payload는 거부한다.

Opaque image reference는 자동 디스크 접근하지 않는다. 호출자가 명시적으로 제공한 reference_loader만 raw BGRA bytes를 해결한다. 경로 허용범위/hash/파일 무결성/할당 상한 보장은 loader 책임이며 이 계층은 identity/shape/byte budget을 검사한다. 이번 실제 저장자료 확인용 loader는 inventory/hash를 먼저 검증했다. PNG/JPEG decode, 모델 resize/letterbox/normalization은 미구현이다.

`DetectorImage`는 동일 width/height의 packed RGB 또는 BGR, stride=width*3인 새로운 immutable bytes다. Alpha만 별도 버퍼에서 제외한다. numpy/torch 배열 변환은 모델별 adapter에서 향후 결정한다. 원본 bytes/영상 좌표계/크기를 덮어쓰지 않는다.

## 4. VehicleCandidate와 bbox 의미

최소 필드: bbox_xyxy_px/category/confidence/raw_label/raw_class_id/raw_detection_index/origin/backend/valid. origin에는 원 Camera frame/time과 identity가 포함된다. category는 이번 출력에서 VEHICLE 하나다. depth/gap/relative_speed/lane/lead 여부/GT actor ID는 없다.

BBox는 **원본 영상 픽셀 좌표, top-left(x1,y1), bottom-right(x2,y2), 반열림 [x1,x2)×[y1,y2)**다. 실수 좌표를 보존하고 width/height와 같은 x2/y2도 유효하다. finite numeric, `0<=x1<x2<=width`, `0<=y1<y2<=height`를 요구한다. zero-area/inverted/nonfinite/boolean/out-of-frame은 거부한다.

**이번 선택은 reject.** Clip은 일부 모델의 정상 border box에 편리하지만 원출력 오류나 잘못된 resize 역변환을 숨길 수 있다. 따라서 조용한 clipping을 하지 않는다. 향후 특정 모델의 명시적 clip 정책이 필요하면 모델 adapter 범위에서 원 box와 변환 근거를 별도로 결정해야 한다. 이번에는 NMS/resize/letterbox도 추가하지 않았다.

## 5. 정상 후보0과 실패

| 결과 | 의미 |
|---|---|
| SUCCESS, candidates=0 | backend가 정상 SUCCESS/coverage_valid를 선언했고 유효한 raw 출력이 class/confidence 정책을 거친 뒤 0개. 실제 도로에 차량이 없다는 정확도 보증은 아님 |
| FAILURE | invalid image, 미해결 reference, backend error/TimeoutError, malformed output, provenance/coverage/status 오류, 예산 초과 등. absence가 아님 |

상자/confidence 등 malformed detection이 하나라도 있으면 **전체 batch FAILURE**, 정상 후보도 제어/후속 association용으로 내보내지 않는다. class 미포함 또는 confidence 미달은 정상 필터링이며 FAILURE와 구분한다. 모든 결과는 fresh 반환값이며 마지막 성공 후보 재사용이 없다.

Backend의 일반 Exception은 종류를 이유에 기록하고 FAILURE로 정규화한다. TimeoutError는 BACKEND_TIMEOUT이다. **실제 timeout watchdog은 구현하지 않았으며 멈춘 backend를 강제 중단하지 않는다.** KeyboardInterrupt/SystemExit는 삼키지 않는다. 구성 자체가 잘못되면 생성/호출 시 ValueError로 거부하며 이를 정상 관측으로 만들지 않는다.

## 6. Detector 추상화 / class / confidence

`DetectorBackend.metadata`, `detect(DetectorImage) -> DetectionBatch`를 정의했다. Metadata는 backend_name/model_config_id/device 및 선택 version/weights_identifier다. 실제 모델 또는 가중치는 없다. 단위 테스트는 fake / test-model-config / cpu / test-v1 / no-real-weights로 명확히 구분한다.

Batch는 status/origin/backend/detections/coverage_valid/source/failure_reason을 가진다. 원 image origin 및 선언된 backend metadata와 정확히 같아야 하고 source=DERIVED여야 한다. backend가 resize한 좌표를 반환하는 미래 구현은 먼저 원영상 좌표로 변환해야 이 계약과 맞는다.

`CandidatePolicy`에 reference, raw-label→VEHICLE mapping, confidence_threshold, channel_order, max_image_bytes, max_detections를 모두 명시한다. **production canonical class set/threshold는 미확정**이다. 테스트에서만 car/truck, threshold0.5를 사용한다. person/traffic light/unknown/Car 등 명시되지 않은 label은 제외하며 implicit case conversion/alias는 없다. class ID는 진단 보존용이고 mapping은 명시적 label 기준이다. mapping의 의미 정확성은 모델 선택 시 검토해야 한다.

Confidence는 finite `[0,1]`, threshold 이상을 통과시킨다. 잘못된 confidence를 단순 low-confidence로 감추지 않는다. 경험적 성능 임계값/NMS 기준을 추가하지 않았다.

## 7. Shadow 결과 / 시간 / GT 경계

`VehicleShadowResult`에 status/failure_reason/origin/backend/policy_reference/candidates/raw_detections/diagnostics가 있다. 정상 finite raw detections는 class/confidence로 제외된 것까지 원순서·값을 보존한다. Malformed batch는 안전한 이유·index/count를 남기되 arbitrary object/NaN을 정상 JSON raw 필드로 내보내지 않는다.

Diagnostics: raw_detection_count/candidate_count/rejected_by_class/rejected_by_confidence/rejected_malformed/withheld_due_to_failure/issues. 필터 분류 순서는 구조검사→class→confidence다. malformed 때문에 보류된 정상 후보도 별도 count다. 아직 raw count를 알 수 없는 backend/input failure는 None이며0으로 위장하지 않는다.

Inference start/end monotonic과 processing_duration_s는 **backend 호출 구간만** 나타내며 이미지 변환시간은 제외한다. simulation timestamp/frame과 별도 clock이며 inference 종료시각으로 stamp를 대체하지 않는다. timing 값이 역행/nonfinite이면 실패다. 실제 model latency 또는 timeout 성능 PASS는 아니다.

입력의 선언된 GT/MOCK/DERIVED source를 거부하고 batch의 GT source/다른 frame/time/camera/backend도 거부한다. GT provider/CARLA/model import나 GT 객체 입력은 없다. M3-A와 마찬가지로 source 선언 검증은 고의로 SENSOR/DERIVED로 위장한 데이터의 인증 기능이 아니다. GT 비교·association·거리·종방향속도는 이번에 구현하지 않았다.

## 8. 저장된 실제 B2B 이미지 확인

`m3b2b-20260922-front-empty-geometry-03`의 inventory에 있는 **22개 BGRA, 81,100,800bytes**를 읽기만 했다. 각 파일의 기존 hash/크기/metadata를 확인하고 1280×720, BGRA stride5120 및 RGB/BGR stride3840, 모든 픽셀 channel 순서, 원 frame/time, 원본 불변을 확인했다.

결과: `results/m3/m3b3a-offline-20260922/saved-image-check.json`. **Detector call0 / actual inference0 / CARLA0.** 이 영상의 차량0을 detector가 맞혔다고 주장하지 않는다. 새로운 대용량 영상/변환본은 만들지 않았다.

## 9. 오프라인 테스트

| 실행 | collected / executed / PASS | 시간 | exit |
|---|---:|---:|---:|
| 신규 B3A | 55 / 55 / 55 | 0.008s | 0 |
| B2D | 39 / 39 / 39 | 0.018s | 0 |
| Radar geometry / recovery / B2B | 23+33+23 / 동일 PASS | 0.148s 합계 | 0 |
| B2A / B1 / M3-A | 66+61+50 / 동일 PASS | 0.081s 합계 | 0 |
| capture / coordinates / Localization / Shadow | 15+12+27+20 / 동일 PASS | 0.446s 합계 | 0 |
| 관련 합계(신규55 제외) | **369 / 369 / 369** | — | 0 |
| Windows Python3.12.14 전체 | **748 / 748 / 748** | 5.823s | 0 |
| WSL Ubuntu22.04.5/Python3.10.12 전체 | **748 / 748 / 748** | 40.268s | 0 |

기존693+신규55=748. 최초 실패0/기존 테스트 기대값 변경0. shape/stride/immutable 변환, 실제 source/stamp 보존, single/multiple/empty, exception/timeout normalization, bbox 오류, class/confidence, 진단 count, stale result 미사용, strict JSON, GT 선언 거부를 검증했다. 테스트와 환경 기록은 별도 results/m3/m3b3a-offline-20260922에 보존한다.

## 10. 아직 미검증 / 다음 결정

실제 모델 추론·FP/FN·confidence calibration·차량 class coverage·GPU/라이선스/의존성·resize/letterbox 역변환·실제 timeout/cancellation·성능 예산·live collector 연결은 미검증이다. B2D startup eligibility는 속도 정확도가 아니며 Actual Radar longitudinal relative-speed accuracy=NOT_VERIFIED도 유지한다.

**다음 작업 하나: lightweight pretrained 차량 detector 후보를 비교하고 하나를 선택하기 위한 요구사항을 확정한다.** 먼저 대상 class(승용차/트럭/버스/이륜차 포함범위), 최소 box 크기·주간/거리별 평가자료, 라이선스/직접 구현 범위, CPU/GPU 자원·허용 지연, 모델 입력/원좌표 역변환, 실패/timeout 정책을 정한다. confidence는 모델+CARLA lead Shadow 데이터로 나중에 freeze하며 이번0.5를 채택하지 않는다. 모델 선택·설치·다운로드·실제 추론은 이번에 하지 않았다.

## 11. Git / 역사 보존

B2D checkpoint 이후 B3A 코드는 미commit/미push, staged0으로 검토 대기다. 과거 두BLOCKED/raw actual PASS/B2C 원인미확정/B2D offline 범위를 소급 수정하지 않는다. unrelated/autosave/raw를 stage하지 않았다. 기존 evidence/source/unrelated hash 확인은 별도 verification.json에 기록한다. 이번 Git 네트워크 외 CARLA/API/모델 네트워크/설치/Notion0이다.

종료 전 확인: 기존 tracked source/테스트112파일, B2D source/fixture3개, unrelated53파일, 최초BLOCKED16/진단BLOCKED16/실제성공42파일 모두 SHA256 불변. 새 결과 JSON parse PASS. main HEAD는66d818b76a3ba6d5eb150446f1b44d636aaf2737이며 staged0, modified5(이번문서4+기존daily1), untracked55(이번module/test/report3+기존52), Git lock/진행operation0이다. diff --check exit0. B3A 테스트 이후 실행코드를 다시 변경하지 않았다.
