# M3-B2D — Radar startup velocity validity offline foundation

**M3-B2D Radar startup velocity validity offline foundation PASS.**

**Actual Radar longitudinal relative-speed accuracy = NOT_VERIFIED.**

M3-B2B actual raw sensor bring-up PASS / Actual Front RGB/Radar raw Shadow collection verified 유지. M2 COMPLETE/별도 Town04 mild curve 실제1회 PASS 유지. B2D는 pure offline 정책이며 live ingress/adapter에는 아직 연결하지 않았다. 실제 Perception/association/relative-speed conversion/Behavior 구현 또는 검증을 의미하지 않는다.

## 1. Checkpoint / 변경 범위

B2C 승인 문서4개(STATUS/NEXT_ACTIONS/DEVELOPMENT_LOG/B2C 보고서)만 `b961e3ab20c5e5eeb4d5316db317415afc82e3f1` — `Record M3-B2C Radar startup velocity analysis`로 commit/push했다. remote main 일치/staged0 확인. DECISIONS는 당시 B2C 변경이 없어 해당 checkpoint에 포함하지 않았다.

이번 신규 파일:

- `src/autonomy/m3_radar_startup.py`: 기존 B1 collector를 감싼 명시적 opt-in 오프라인 boundary.
- `tests/test_m3_radar_startup.py`: 신규39개 unittest.
- `tests/fixtures/m3_b2b_startup_radar.json`: 실제 첫5packet/202detections의 경량 fixture(44,364bytes), 출처/hash 포함.
- 본 보고서와 STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG 최소 갱신.

기존 raw validator/bridge/collector/ingress/adapter/runner/M3-A/Controller/Localization/Route 및 기존 테스트 수정0. 새로운 모듈·fixture·문서는 사용자 검토 전 미commit/미push. raw 전체/log/이미지는 Git에 추가하지 않는다.

## 2. B2C 근거와 원인 불확실성

성공 run `m3b2b-20260922-front-empty-geometry-03`의 첫 frame13461/time18.691299077123404s에40개2122.156005859375~3070.813720703125m/s가 있었다. packet2–20은0부근, 이후 최대절댓값6.127133m/s. bridge는 값 그대로 복사한다. Startup position-reference transient가 strongest hypothesis지만 measurement transform/서버 PrevLocation 미기록으로 root cause는 **NOT_CONFIRMED**다. 이 분석·역사 원본은 바꾸지 않는다. [B2C 상세](M3_B2C_RADAR_VELOCITY_REVIEW_2026-09-22.md).

## 3. 세 가지 validity 분리

| 계층/필드 | 의미 | 첫 실제 packet |
|---|---|---|
| raw_packet_valid | 기존 B1의 ACCEPTED/PAIRED인가; identity/source/time/geometry/duplicate 등 기존 계약 | true |
| raw_velocity_field_valid | raw velocity가 finite numeric인가; 정확도 보증 아님 | true |
| geometry_usable | accepted raw의 depth/angle 구조 사용 가능; 물체/거리 정확도 보증 아님 | true |
| startup_eligible | startup predecessor 조건만 통과했는가 | false |
| reason | 거부/보류 또는 좁은 범위의 통과 이유 | STARTUP_NO_PREDECESSOR |

`RAW_INVALID`는 기존 B1 rejection을 받았을 때이며 원래 `raw_rejection_reason`을 따로 남긴다. 예를 들어 duplicate도 처리상 raw accepted가 아니지만 finite field 여부와는 구분된다. `raw_velocity_field_valid=None`은 empty/malformed 구조 등 검사할 field가 없다는 뜻이다. Empty accepted measurement는 sensor 계산이 수행됐다는 predecessor 후보가 될 수 있지만 target 없음/속도 정확도/Perception 성공을 생성하지 않는다.

raw의 velocity/source/frame/timestamp/depth/azimuth/altitude를 변경하지 않는다. 첫 packet 삭제/0 rewrite/clamp/filter/magnitude threshold는 없다.

## 4. 채택한 no-predecessor 규칙

현재 packet이 B1에서 accepted이고, **같은 generation에서 이미 accepted된 Radar measurement 중 현재보다 frame과 timestamp가 모두 작은 측정**이 있어야 `STARTUP_ELIGIBLE`이다. 없으면 `STARTUP_NO_PREDECESSOR`다. predecessor stamp를 진단에 남긴다.

보관하는 earliest accepted stamp는 선행 측정의 존재를 증명하는 충분한 witness다. 반드시 직전 frame일 필요는 없다. gap이 있다고 CARLA 내부 속도 계산 실패로 가정하지 않으며 새로운 연속성/age/latency 임계값도 만들지 않는다. Startup 통과와 downstream freshness/association/geometry conversion/accuracy는 별도다.

이번 정책은 첫 packet이 본질적으로 항상 나쁘다는 선언이 아니다. 같은 generation의 과거 측정을 아직 보지 못한 경우 속도 파생값 생성을 보류하는 보수적 경계다. 첫 callback을 놓쳤다면 관측한 첫 측정도 보류할 수 있다.

## 5. Session / generation identity

`RadarGeneration(session_reference, sensor_id, config_reference)`가 기존 B1 sensor/config identity를 재사용한다. 실제 config reference에는 run ID/kind/actor ID가 포함된다. 별도의 전역 warm-up 상태는 없다.

생성·재생성·world reload마다 **새 RadarStartupCollector instance**를 생성해야 한다. 이전 instance는 finish 후 재사용하지 않는다. 새 instance의 predecessor는 항상None이며 actor ID가 재사용돼도 history를 가져오지 않는다. 다른sensor/config packet은 기존 B1 규칙으로 reject한다. 동일 identity를 잘못 재사용한 채 기존 instance까지 유지하는 호출자 오류를 자동으로 감지하는 simulator 연동은 이번 범위가 아니다.

## 6. Arrival order와 measurement order

B1은 bounded history 내 out-of-order arrival을 accepted할 수 있으므로 global 측정 순서의 완결을 기다리지 않는다. 새 계층도 raw 수신/순서를 재정렬하거나 timestamp/frame을 다시 붙이지 않는다.

예: 도착순서 frame102 →100 →101:

| 도착 측정 | 당시 accepted된 더 작은 frame | 판정 |
|---|---|---|
| 102 | 없음 | STARTUP_NO_PREDECESSOR |
| 100 | 없음(102는 후행 측정) | STARTUP_NO_PREDECESSOR |
| 101 | 100 | STARTUP_ELIGIBLE |

나중에100이 왔다고 과거102 판정을 eligible로 바꾸지 않는다. 이는 완전한 batch 정렬보다 일부 측정을 더 보수적으로 보류하는 최소 streaming 정책이다. 모든5frame의120개 arrival permutation을 검증했다.

**늦은 RGB pairing:** Radar accepted 시점의 결정을 per-frame으로 보관하고 RGB가 나중에 도착해도 `pair_velocity`에 원래 결정을 돌려준다. 최초 Radar가 나중에 pairing됐다는 이유로 새 predecessor를 소급 적용하지 않는다. Raw pair는 geometry용으로 계속 전달되지만 후속 velocity 사용자는 원래 pair decision을 확인해야 한다.

pending decision은 B1의 pair/evict/finish와 함께 제거되며 Radar rolling history에 bounded된다. 추가 상태는 earliest stamp1개와 bounded decision 목록뿐이다. Duplicate reject/invalid packet은 predecessor를 갱신하지 않는다.

## 7. M3-A 호환성과 데이터 흐름

```text
Raw RGB/Radar packet
  → existing B1 validation / raw pairing
  → B2D startup validity diagnostics (offline, explicit opt-in)
  → future association / geometric conversion / freshness checks [NOT_IMPLEMENTED]
  → future longitudinal relative-speed observation [NOT_VERIFIED]
  → M3-A WorldState
```

기존 M3-A의 exists=True 관측은 gap과 longitudinal speed가 모두 필요하다. Geometry만 있는 partial 관측을 정상 lead로 넣기 위해 타입을 넓히지 않았다. **파생 관측 생성을 보류**하는 최소 방식을 채택한다. raw geometry는 별도 보존하고, 향후 생산자는 `ObservationEvidence.invalid_reason=STARTUP_NO_PREDECESSOR`로 사유를 유지할 수 있다. 기존 assemble_world는 이런 evidence를 거부한다. invalid를 absence로 바꾸는 것도 허용되지 않는다.

새 모듈은 WorldState/MotionTarget/Behavior/relative_speed_mps를 생성하지 않는다. 현재 huge startup velocity가 lane-relative WorldState로 자동 전달되는 경로는 없다. 반대로 호출자가 사유를 숨겨 정상 evidence로 꾸미는 오류까지 인증하는 프레임워크는 아니며 기존 source/lineage 경계와 동일한 한계다.

## 8. 실제 fixture / 원본 replay

fixture는 원본 첫5packet의 named tuple을 그대로 복사했고 source file SHA256 및 run ID를 기록했다. 작은 JSON 하나로 결과 폴더가 없는 환경에서도 unittest가 실행된다.

- 첫 packet40개: raw accepted, finite fields true, geometry usable, startup false. 모든 tuple/큰 값/순서/frame/time 보존.
- 둘째~다섯째: 같은 generation/lower accepted predecessor 존재로 startup true; 값 변경0.
- 새generation 첫packet: 다시startup false.
- 큰 finite velocity가 나중 packet에 주어져도 magnitude clamp 없이 startup 조건만 판정한다. 따라서 `eligible=accurate`로 해석하면 안 된다.

저장된 전체914 RGB/Radar packet을 추가 오프라인 replay한 결과:

| 항목 | 결과 |
|---|---:|
| Radar packets / detections | 457 / 19,606 |
| STARTUP_NO_PREDECESSOR | 1 (frame13461) |
| STARTUP_ELIGIBLE | 456 (frame13462부터) |
| same-frame pairs | 457 |
| paired Radar의 원래 판정 | 보류1/eligible456, 동일 |
| 기존 raw accepted/paired 판정 | 모두 동일 |
| raw tuple 수정/삭제 | 0 |
| pending decision 최고 / finish 이후 | 1 / 0 |

새 판정은 별도 `results/m3/m3b2d-offline-20260922/replay-decisions.jsonl`과 `replay-summary.json`에만 기록한다. Historical runtime `RUNTIME_PASS_PENDING_SERVER_EXIT` 및 별도 실제최종PASS, 앞선 두BLOCKED를 모두 그대로 둔다.

## 9. 테스트 결과

| 실행 | collection / executed / PASS | 시간 | exit |
|---|---:|---:|---:|
| 신규 B2D unittest | 39 / 39 / 39 | 0.019s | 0 |
| Radar geometry regression | 23 / 23 / 23 | 0.001s | 0 |
| B2B recovery diagnostics | 33 / 33 / 33 | 0.099s | 0 |
| B2B bring-up offline | 23 / 23 / 23 | 0.050s | 0 |
| B2A ingress/shutdown/drain | 66 / 66 / 66 | 0.040s | 0 |
| B1 raw collector | 61 / 61 / 61 | 0.022s | 0 |
| M3-A WorldState | 50 / 50 / 50 | 0.012s | 0 |
| final capture | 15 / 15 / 15 | 0.299s | 0 |
| coordinates / Localization / Shadow | 59 / 59 / 59 | 합계0.140s | 0 |
| 관련 회귀 합계(신규39 제외) | **330 / 330 / 330** | — | 0 |
| Windows Python3.12.14 전체 | **693 / 693 / 693** | 5.752s | 0 |
| WSL Ubuntu22.04.5/Python3.10.12 전체 | **693 / 693 / 693** | 39.548s | 0 |

기존654+신규39=693. 이번 최초 실패0, 테스트 기대값을 바꿔 통과시킨 사례0. B2C 전용 기존 test module은 없으므로 actual B2C fixture regression과 전체 원본 replay로 연결한다. 모든 실행 로그·환경·source hash는 `results/m3/m3b2d-offline-20260922/`에 보존한다. 이번 actual CARLA/API/sensor actor/detector 설치0, WSL은 오프라인 unittest만 실행했다.

## 10. 보존 확인

종료 전 SHA256 재조회: 기존 source/테스트111파일, 이전654 PASS 대상109파일, unrelated53파일 모두 불변. 최초BLOCKED16파일/진단BLOCKED16파일/성공42파일은 기존 manifest의 크기와 hash가 모두 일치한다. 새 JSON parse 및 source/fixture hash는 `results/m3/m3b2d-offline-20260922/verification.json`에 기록했다. Raw/역사 보고서에 쓰지 않았고 새 replay는 별도 경로다.

## 11. 남은 불확실성 / 다음 작업 하나

- Startup 원인 자체는 미확정이며 no-predecessor gate가 모든 velocity 이상을 검출하지 않는다.
- `STARTUP_ELIGIBLE`은 속도 정확도·종방향 상대속도·future/stale 최종 관측 유효성의 보증이 아니다.
- 현재 live adapter/ingress는 변경하지 않았다. 새 경계의 실제 integration은 NOT_RUN이다.
- 457packet 실제 원본의 first→second transition과 offline boundary 검증에는 기존 evidence로 충분하다. 전환만 다시 보기 위한 actual bring-up을 요구하지 않는다. 향후 실제 Perception 연결 검증과 속도정확도 평가는 별도 단계다.

**다음 Perception 단계의 첫 구현 작업 하나: 저장된 Front RGB를 입력으로 하는 최소 차량 후보 검출 Shadow 인터페이스를 오프라인으로 구현한다.** 모델/알고리즘·설치 범위는 착수 시 먼저 확정하며 이번에는 시작하지 않는다. Radar association/gap/longitudinal conversion/Behavior는 자동으로 묶지 않는다.
