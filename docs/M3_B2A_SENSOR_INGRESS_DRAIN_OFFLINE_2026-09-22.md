# M3-B2A callback / ingress / shutdown-drain 오프라인 기반

작성: 2026-09-22 KST. **M3-B2A callback / ingress / shutdown-drain offline foundation PASS**.

**Actual Front RGB/Radar CARLA collection = NOT_RUN**. Actual perception/detector/association NOT_IMPLEMENTED, actual Camera/Radar timing tolerance NOT_YET_DEFINED. M2 COMPLETE와 Town04 mild curve 실제1회 PASS는 그대로 유지한다.

## 기준점과 이번 범위

사용자 승인에 따라 B2 사전 계약 문서·NEXT_ACTIONS·DEVELOPMENT_LOG 3개만 `ace8edc8cc6b566780f8e0088e7c5006d0a8d36e` (`Record M3-B2 actual sensor connection preflight`)로 commit/push했다. staged 검사 통과 및 local main=remote main 확인 후 구현했다. B2A 코드/테스트/문서는 **미commit·미push·staged0**, 사용자 검토 대기다. unrelated modified1/untracked52와 과거 raw는 제외·보존했다.

이번 구현은 fake measurement/writer와 실제 Python thread를 이용한 오프라인 연결 경계다. CARLA import/API/actor 생성, sensor.stop RPC, 이미지 encoding/disk writer, detector/model, WorldState 연결, GT evaluator, association, lane-change는 구현하거나 실행하지 않았다. 기존 M1/M2/M3-A/B1 파일을 수정하지 않았다.

## 구조 / 파일

```text
measurement callback
  → FrontCallbackBridge / extract_packet
  → ShadowIngress (count + raw-byte admission credits)
  → single consumer / published simulation clock
  → existing FrontShadowCollector
  → pair + per-packet metadata / raw Radar fields
                      ↘ selected RGB → bounded SelectedEvidence → writer receipt
```

| 파일 | 책임 |
|---|---|
| src/autonomy/m3_sensor_bridge.py | duck-typed RGB/Radar 추출, 원 Stamp/별도 arrival time, immutable payload |
| src/autonomy/m3_shadow_ingress.py | thread-safe admission, published tick, consumer, lifecycle, in-flight/drain |
| src/autonomy/m3_evidence_handoff.py | 선택 frame window, 개수/byte 예산, bounded writer handoff/receipt |
| tests/test_m3_shadow_ingress.py | 신규66개 단위/동시성 통합 테스트 |

세 production 모듈은 자체 thread를 시작하지 않는다. future adapter가 callback/consumer/기록·RPC 실행 주체를 소유한다. 반환된 metadata/pair를 저장하는 책임도 caller에 있으며 무한히 모아 두는 것을 허용한다는 뜻이 아니다. 이번 모듈에는 자동 PASS verdict나 실제 수집 성공을 선언하는 기능이 없다.

## Callback / 출처 / 시간

Bridge는 config에서 고정한 sensor_id/config_reference를 전달하고 SENSOR source를 확인한다. RGB의 실제 width/height/fov와 BGRA bytes 길이, Radar detection의 수/유한값/범위는 기존 B1 검사로 검증한다. RGB는 원 mutable buffer를 복사하여 immutable bytes로 만들고, Radar는 `(depth, azimuth, altitude, velocity)`의 프로젝트 raw tuple로 변환한다. 빈 Radar packet은 raw 수신으로만 남기며 의미론적 ‘앞차 없음’으로 변환하지 않는다.

원 measurement frame/timestamp는 그대로 Stamp에 둔다. callback 진입 시 `arrival_monotonic_ns`, enqueue/consume ns는 별도로 남기며 기존 B1 호환을 위해 arrival seconds도 전달한다. ns와 simulation seconds를 빼서 sensor latency라고 하지 않는다. extractor 내부의 stamp 기반 clock은 **structural validation 전용**이며 실제 미래 frame 허용 근거가 아니다. consumer에서 독립적으로 publish된 SimulationClock에 대해 B1이 다시 검사한다. `SensorData.transform`이나 GT 위치는 읽지 않는다.

Callback은 queue 공간·tick publication·writer를 기다리지 않는다. 짧은 admission lock 아래 credit만 예약하고, 추출은 lock 밖에서 실행한다. image encoding, detector, B1 mutation, disk write는 callback에 없다. 실제 callback 비용/메모리 복사 시간은 미측정이다.

## Ingress와 B1 history의 차이

Ingress는 callback→consumer의 짧은 전달 버퍼다. queued뿐 아니라 **추출 중인 callback과 consumer 처리 중 packet까지** packet/byte credit을 점유한다. RGB는 width×height×4, Radar는 최대 detection 수×16bytes를 추출 전 예약하고 실제 수로 줄인다. 실패/처리 후에는 credit을 반환한다. Radar가 빈 배열이라 payload0bytes여도 packet1개를 점유한다.

byte는 알려진 raw payload 기준이다. Python object overhead/동시 native buffers/전체 RSS를 상한으로 보장하지 않으며 실제 capacity는 후속 운영 결정이다. 최대 packet 자체를 담을 수 없는 설정은 constructor에서 거부한다. queue가 넘치면 sensor kind/frame/sequence/reason을 남기고 `INGRESS_PACKET_OVERFLOW` 또는 `INGRESS_BYTE_OVERFLOW`로 session failure를 latch한다. 이는 대기·silent drop 후 계속 성공 처리하는 정책이 아니다. bounded recent event ring 외 전체 진단은 caller가 기록해야 한다.

B1 history는 늦은 counterpart와 same-frame pair를 기다리는 별도 bounded 보관이다. ingress overflow와 B1 history eviction은 다른 사건이며 각각 capacity/진단을 유지한다. 선택 영상 writer 대기 버퍼도 별도 count/byte cap이 있다. 전체 메모리 운영예산에는 이 세 계층 모두를 포함해야 한다.

## Consumer / tick publication

`consume_one()`만 B1 push를 수행한다. 최초 consumer thread identity를 유지하고 동시에 호출하면 거부한다. B1 REJECTED/exception이나 handoff failure는 상위로 전파·latch하며 정상 수집을 계속하지 않는다. matched pair와 RGB metadata/Radar raw를 caller에 반환한다. selected image는 **pair가 없어도** writer handoff로 전달한다.

callback이 tick return 전에 오면 queue에 원 frame 그대로 남는다. consumer만 Condition으로 bounded publication wait를 한다. timeout은 명시적 실패이며 임의 최신 frame을 생성하지 않는다. tick registry는 bounded이며 해당 frame의 tick request-monotonic 기준이 있으면 B1 MeasurementTick에 연결한다. 없으면 reference 없음으로 남긴다. 다음 frame 동안 이전 Camera가 도착해도 원 measurement frame에 대해 pair한다. actual age/skew tolerance를 새로 고정하지 않았다.

## Lifecycle / final-frame / in-flight

```text
CREATED → start → ACCEPTING
  → request_stop(last published SimulationClock) → SEALING
  → bounded late admission
  → mark_sensor_stop_requested (marker only)
  → seal → SEALED
  → wait_quiescent (Condition notification)
  → consume_one until queue drained
  → collector.finish
  → selected evidence.finish(writer)
  → FINISHED
```

`request_stop`은 마지막 published frame/time과 같은 final boundary만 받는다. SEALING에는 그 경계 이하 packet을 monotonic deadline 안에서 받는다. `accepted_late`, `AFTER_FINAL_FRAME`(frame 또는 time 초과), `LATE_WINDOW_EXPIRED`, `AFTER_SEAL`을 구분한다. after-final/after-seal 거부는 정상 evidence에 포함하지 않으며 진단에 남긴다. 실제 운영에서 허용 가능한 tail rejection 범위/판정은 아직 정하지 않았다.

늦은 admission window는 최대 허용기간이며 실제 sensor.stop 요청 시점에 명시적으로 조기 seal할 수 있다. stop marker는 실 RPC 성공 증거가 아니다. 실제 adapter가 stop 결과/오류를 별도로 보존해야 한다. seal 전에 이미 admitted된 callback은 seal 후 변환이 끝나더라도 final boundary 이내이면 queue로 전달할 수 있다. **active callback count가0이 되기 전에는 finish하지 못하므로** queue-empty 경쟁을 막는다. admission 전에 거부된 호출은 거부 metadata만 남기며 queue/collector/writer를 바꾸지 않는다.

`wait_quiescent`는 busy wait 없이 Condition.wait_for를 쓰며 timeout은 latch된 실패다. queue/active/consumer credit이 남았거나 failure이면 finish를 거부한다. finish 재호출도 명시적으로 거부한다(비멱등). collector finish 뒤 writer failure가 나면 FINISHED로 승격하지 않는다. 실패 pending packet을 조용히 버리거나 성공 summary를 만드는 recovery API는 없다. 실제 fault cleanup/partial actor startup/stop RPC exception은 future adapter 책임이다.

## Evidence handoff / budget

명시적인 inclusive measurement-frame windows를 받는다. metadata/Radar raw는 전 packet consumer 반환값에 남기고 RGB raw는 지정 window만 writer에 전달한다. max_images, cumulative raw-byte budget, pending images/bytes를 각각 제한한다. 전체200MiB 중 **RGB에 할당된 몫**을 caller가 지정하며200MiB 초과 policy는 거부한다. metadata/Radar/preview 등까지 포함한 실제 총 disk budget은 이번에 구현한 raw handoff counter와 별개다.

`selected_image_count / selected_payload_bytes / rejected_by_budget / rejected_by_handoff`를 기록한다. 중간 writer drain이 cumulative 예산을 초기화하지 않는다. fake writer receipt의 frame/len/SHA256을 원 payload와 비교하여 독립 acknowledgment를 확인하고 written count/bytes를 증가시킨다. 잘못된 receipt/예산/queue 초과는 실패다. expected selected frames와 missing count도 반환하므로 입력0개가 accounting상0=0이어도 selection 완료로 숨기지 않는다.

최종 accounting은 선택된 raw bytes와 writer acknowledgment 일치다. **PNG/inventory/filesystem 무결성·실제 파일 저장 PASS가 아니다**(`actual_file_integrity=NOT_VERIFIED`). 기존 M2 final capture ledger·capture 기준은 변경하지 않았다. 장차 실제 raw writer/ledger/inventory/파일 합계 비교와 전체 예산을 연결해야 한다.

## 오프라인 검증

순서대로 신규 → B1/M3-A/관련 sensor·capture → Windows 전체 → WSL 전체를 실행했다. 신규 첫60 PASS 후 동시 callback credit 보존, publication reference, 빈Radar packet credit, quiescence timeout, marker 재호출, finish 이후 callback 거부6개를 추가하여 최종66 PASS. **실패0**. 전체는 기존509+신규66=575이며 기존 테스트 기대값은 수정하지 않았다.

| 범위 | 결과 | 로그 (results/m3/m3b2a-offline-20260922/) |
|---|---|---|
| 최초 신규 | 60/60 PASS, 0.026s, exit0 | new-tests-01.log |
| 최종 신규 | 66/66 PASS, 0.043s, exit0 | new-tests-final.log |
| B1 61 + M3-A 50 + sensor/capture/Behavior 관련144 | 255/255 PASS, 1.047s, exit0 | related-tests.log |
| Windows Python3.12.14 전체 | 575/575 PASS, 6.071s, exit0 | windows-tests.log |
| WSL Ubuntu22.04.5 / Python3.10.12 전체 | 575/575 PASS, 37.363s, exit0 | wsl-tests.log |

신규: `python -m unittest test_m3_shadow_ingress -v` (PYTHONPATH=src+tests).
관련: `python -m unittest test_m3_shadow_collector test_m3_world test_m2_coordinates test_m2_localization test_m2_shadow test_m2_readiness test_final_capture test_m1_capture_interrupt test_behavior -v`.
전체: Windows/WSL 각각 `python scripts/run_tests.py`. 로그의 기존 주행/READY 문구는 fake 기반 회귀 출력이며 actual CARLA 실행이 아니다.

요청34개 의미는 bridge13, ingress22, shutdown17, evidence14의66 tests에 포함된다. 실제 Python thread/Event/Condition으로 callback-before-publication, 늦은 이전 frame, active callback 중 seal, queue-empty premature finish 금지, quiescence timeout, 동시20packet pair1회/credit 반환을 검증했다. 도착시간/원 Stamp·GT 회피·NaN/malformed·count/byte overflow·B1 오류전파·window별 저장·unpaired 저장·writer receipt 오류·최종drain을 함께 확인했다.

기존 보호 파일149개(기존 코드/테스트/config와 unrelated 포함) 및 B1 source/test3개 SHA256 불변을 확인했다. 로그·최종 source hash/환경은 같은 results 디렉터리 `verification.json`에 남긴다. 큰 raw/evidence는 생성하지 않았다. 이번에는 CARLA/API/actor/모델/Notion 작업0이다.

## 첫 actual empty-road bring-up 전 남은 결정 하나

**B2A를 검토하고, 첫 actual empty-road Front RGB/Radar 수집의 운영 계약과 adapter 연결 범위를 확정한다.** Town02 기존 sensor-only ego/주변차량0/Front RGB+Radar raw Shadow 방향을 유지한다.

아직 확정할 항목: 실제 ego/mount/spec·actor attributes, count/byte/history/timeout caps, 정지 확인 및 선택 frame windows, run deadline, tick request/return publication 연결, sensor.stop/부분 시작 실패 cleanup, raw writer·ledger·총200MiB 검사·독립 post snapshot. 이 값들을 테스트 fixture의1초/0.1초/4×2 image 크기에서 가져오지 않는다. 실제 Camera/Radar 지연 분포와 성능 tolerance는 NOT_YET_DEFINED다. actual callback/RPC/파일/메모리 성능이 검증된 것으로 표현하지 않는다.
