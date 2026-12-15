# M3-B2B-R — Radar rejection diagnostics / failure-safe finalization

**M3-B2B recovery diagnostics and failure-finalization offline foundation PASS.**

**Actual Front RGB/Radar raw collection remains NOT_VERIFIED.**

대상: 최초 `m3b2b-20260922-front-empty-01`의 진단·부분 종료 오프라인 보완. 이번 CARLA/API/actor/재주행/모델/Notion0회. M2 COMPLETE 유지.

## 최초 결과와 변경 분류

최초 B2B는 **BLOCKED / actual driving NOT_RUN / control cycles0**다. frame17892 INVALID_RADAR_DETECTION, RGB19/Radar19 callbacks, accepted18/18,18same-frame pairs와 secondary final-summary TypeError를 그대로 보존한다. Perception 실패나 Radar 성능 FAIL로 재분류하지 않는다.

| 분류 | 현재 파일 |
|---|---|
| 최초 B2B adapter/runner/tests | m3_front_adapter.py, m3_raw_writer.py, run_m3_front_shadow.py, test_m3_front_bringup.py |
| 최초 B2B 경량 기록 | M3_B2B_RAW_BRINGUP_PLAN_2026-09-22.md, M3_B2B_RAW_BRINGUP_2026-09-22.md, 당시 STATUS/NEXT/DEVELOPMENT_LOG 추가분 |
| unrelated/raw/autosave | 기존 modified1/untracked52, results 원본 BGRA/JSONL/실행 JSON 및 과거 결과 |

새 Git checkpoint는 만들지 않았다. 최초9개 소스·테스트·보고서 사본과 hash를 `results/m3/m3b2br-offline-20260922/before/`, `before-manifest.json`에 별도 보존했다. 최초 run16개 파일은 기존 `m3b2b-20260922-audit/run-original-manifest.json` 기준으로 검사하며 rewrite하지 않는다. HEAD는 B2A 문서 checkpoint `1dfd2d2450abe8f9628e49c39357b19db72729a9`다.

## Validator 조건과 호출 경로

`m3_shadow_ingress.py:receive` identity/source 검사 → `m3_sensor_bridge.py:extract_packet` named property 추출 → `m3_raw.py:radar_detection_error/raw_packet_error` → BridgeError → ingress session failure latch. 정상 packet은 이후 단일 consumer/B1 collector로 전달된다.

| 조건 | 현재 규칙 (변경하지 않음) | 상세 오류 |
|---|---|---|
| sensor/config identity | bind된 sensor_id/reference 정확 일치, source SENSOR | INVALID_SENSOR_IDENTITY / INVALID_SOURCE |
| frame/timestamp | 기존 Stamp/SimulationClock 계약 | 기존 stamp_error 결과 |
| detection 수/형식 | bounded count, RadarDetection, packet tuple | RADAR_DETECTION_LIMIT / INVALID_RADAR_PACKET / INVALID_TYPE |
| finite | 네 값 모두 프로젝트 finite numeric, bool·문자열 제외 | NONFINITE / INVALID_NUMERIC_TYPE |
| depth_m | 0 ≤ depth ≤ configured range (현재60m) | depth_m / OUT_OF_RANGE |
| azimuth_rad | −π ≤ azimuth ≤ π | azimuth_rad / OUT_OF_RANGE |
| altitude_rad | −π/2 ≤ altitude ≤ π/2 | altitude_rad / OUT_OF_RANGE |
| velocity_mps | finite signed 값, 별도 속도 상한 없음 | velocity_mps / numeric reason |

검사 함수의 기존 bool 판정과 새 상세 판정을13⁴=28,561가지 값 조합으로 비교했다. 한 detection invalid이면 packet 전체 거부/session failure 유지. 잘못된 detection만 제거해서 정상 packet으로 넘기지 않는다. mount/FOV/range/PPS/queue/evidence window/기존 M2 제어·Localization·Route 변경 없음.

## 공식 CARLA 0.9.16과 비교

[Radar 문서](https://carla.readthedocs.io/en/0.9.16/ref_sensors/#radar-sensor)는 depth=m, azimuth/altitude=rad, velocity=radial speed 및 raw float32 배열 순서를 설명한다. 본 bridge는 buffer 순서 추측 대신 named properties를 읽으므로 필드 순서 혼동을 피한다. altitude는 높이가 아닌 각도다. velocity를 경로 방향 앞차 상대속도로 바꾸거나 평가하지 않는다.

[Radar.cpp 0.9.16](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp#L110-L160)은 전방 Range와 FOV로 계산한 측방 성분을 합쳐 trace endpoint를 만들고 OutHit.Distance를 m로 반환한다. 따라서 **반환 radial depth의 상한이 항상 설정 Range와 같다는 가정은 소스에서 보장되지 않는다**. 현 H30°/V10°에서 trace 길이는 이론적으로 약60/cos15°=62.116571m까지 가능하다(소스로부터의 계산, 실제 offending 값 아님). 이 때문에 depth≤60 내부 규칙이 합법적 edge를 거부할 가능성은 있다. 이번에는 규칙을 유지하고 진단만 추가했다.

frame17892의 offending detection은 기록되지 않았다. range 초과·NaN·각도·다른 형식 중 무엇인지는 미확정이며 위 소스 분석을 과거 원인의 확정 증거로 사용하지 않는다.

## 새 거부 진단

다음 callback conversion reject에는 sensor_id/config_reference, measurement_frame, simulation_timestamp_s, detection_index(0-based), failed_field, failure_reason, offending_raw_value, packet_detection_count, raw_detection의 depth/azimuth/altitude/velocity, configured_range_m을 기록한다. 최초 failure_context는 bounded recent-event 퇴거 후에도 별도로 유지한다.

NaN/+Inf/−Inf는 JSON 숫자가 아닌 `{type: "float", value: "NaN" | "+Inf" | "-Inf"}`로 기록한다. 유한 숫자는 그대로, 비숫자 문자열은128자 제한·truncated 표시, 임의 객체는 type/UNREPRESENTED만 기록하며 __repr__/__str__를 실행하지 않는다. JSON allow_nan=False에서 저장 가능하다. callback에서는 파일 IO를 하지 않는다.

## 부분 종료와 최상위 결과

- 정상 경로는 기존 `final`/FINAL, 정상 finish·writer accounting 의미를 유지한다.
- 실패 경로는 `partial`/PARTIAL, successful_finalization=false다. 정상 summary를 조작해 만들지 않는다.
- 센서 stop/seal → in-flight quiescence → consumer join 이후 failure-only handoff. 남은 미소비 payload는 `discarded_on_failure`와 event로 명시하여 credit을 해제한다. accepted/pair 수는 늘리지 않는다.
- collector received/accepted/pairs, ingress counts/credits/failure_context, callback counts/active/잔여 진단, evidence selected/written/pending/failure를 보존한다. writer를 자동 재시도하거나 pending을 written으로 위장하지 않는다.
- worker 종료 뒤 callback 진단 queue를 파일로 마저 저장한다. failed collector의 finish를 성공 호출한 것처럼 표시하지 않는다.
- 최상위 `primary_failure`는 최초 sensor reason/stage/frame/diagnostic, `secondary_failures`는 후속 assessment/cleanup 오류다.
- final이 없거나 partial만 있어도 front assessment는 passed=false의 부분 결과를 반환한다. 정상 final은 기존 검사 경로를 사용한다.
- lifecycle은 sensor_pipeline_finalization, carla_actor_cleanup, world_restoration, external server lifecycle으로 구분한다. 서버 종료는 runner가 검증했다고 주장하지 않고 EXTERNAL_SUPERVISOR_REQUIRED로 남긴다.
- CARLA cleanup 예외도 sensor partial 기록을 지우지 않는다. 결과 하위 파일 저장 실패는 별도 secondary stage로 기록하여 최상위 결과 저장을 계속 시도한다. 디스크 자체가 쓰기 불가능한 상황의 저장 보장은 주장하지 않는다.

## 변경 파일

기능/진단: `src/autonomy/m3_raw.py`, `src/autonomy/m3_sensor_bridge.py`, `src/autonomy/m3_shadow_ingress.py`, `src/autonomy/adapters/m3_front_adapter.py`, `scripts/run_m3_front_shadow.py`.

신규 테스트: `tests/test_m3_b2b_recovery.py`. 기록: 본 문서, STATUS.md, NEXT_ACTIONS.md, docs/DEVELOPMENT_LOG.md, docs/DECISIONS.md. 최초 raw writer/기존 tests/최초 보고서는 수정하지 않는다.

## 검증 기록

최초 신규31개 중30 PASS/1 ERROR: fake drive가 실제 drive와 달리 run 하위 디렉터리를 만들지 않아 run/result 저장이 FileNotFoundError로 중단됐다. mock 부족으로만 넘기지 않고 해당 디렉터리 생성과 하위 결과 저장의 독립 try/except를 추가했다. 이것은 최초 actual B2B에서 관측된 TypeError와 다른 **오프라인 검증 중 발견한 저장 경계**다. 원 로그 `new-tests-01.log` 보존.

- 최종 신규33/33 PASS(0.103s), normal predicate equivalence 및 cleanup 예외 보존 포함.
- 기존 B2A66/66, B1 61/61, M3-A50/50, B2B23/23 PASS.
- capture15/15, coordinates12/12, localization27/27, shadow20/20 PASS.
- Windows Python3.12.14 전체631/631 PASS(6.638s), exit0.
- WSL Ubuntu22.04.5/Python3.10.12 전체631/631 PASS(39.296s), exit0.
- 실제 CARLA/API/Front actor/재주행0. 실제 raw collection 정상 완료는 **NOT_VERIFIED**.

근거 디렉터리: `results/m3/m3b2br-offline-20260922/`, 최종 source/test/log SHA256 및 Git 목록은 `verification.json`. 최초 run16개, 이전 보호149개 및 before 사본9개 hash 불변. recovery는 미commit/미push, staged0 유지. 최종 tracked modified8/untracked60에는 기존 unrelated modified1/untracked52가 그대로 포함되며 삭제/정리하지 않았다. Git lock/진행 중 operation 없음. 최초 BLOCKED·secondary TypeError 기록을 PASS로 바꾸지 않는다.

## 다음 행동 하나

오프라인 결과 검토 후 **동일 B2B empty-road 진단 재실행1회 승인 여부 결정**. 전체 회귀 PASS를 확인한 뒤에만 권고하며, 본 작업에서는 실행하지 않는다. 현재 엄격한 range 규칙을 유지하므로 재발·BLOCKED 가능성이 남아 있다. detector/association으로 진행하지 않는다.
