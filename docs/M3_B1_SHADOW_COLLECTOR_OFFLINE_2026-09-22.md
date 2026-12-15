# M3-B1 — Front RGB/Radar raw Shadow collector offline foundation

2026-09-22 KST. **M3-B1 Front RGB/Radar raw Shadow collector offline foundation PASS.**

**Actual Front RGB/Radar CARLA collection = NOT_RUN.** Actual perception = NOT_RUN / NOT_IMPLEMENTED. Actual sensor timing tolerance = NOT_YET_DEFINED. M3-A 오프라인 PASS, M2 COMPLETE, Town04 mild curve 실제 1회 PASS는 그대로다. 이번 테스트는 합성 packet/mock 기반이며 실제 CARLA가 아니다.

## 시작점 / checkpoint

시작 main/local/remote는 c413a3cfe9a961dfcb1e560394dc26f4fb7c1960였다. 승인된 B0 설계서·NEXT_ACTIONS·DEVELOPMENT_LOG 3개만 staged diff/check 검토 후 `Record M3-B0 front sensor shadow design`으로 commit/push했다. B0 checkpoint는 **b422422e2e8f3cec172ebbbbbb7d97c78b3dafc3**, local/remote 일치 및 staged0을 확인했다. 아래 B1 변경은 미commit/미push다. 기존 unrelated modified1/untracked52는 포함하지 않는다.

## 구현 범위와 데이터 흐름

새 [m3_raw.py](../src/autonomy/m3_raw.py)는 순수 Python raw packet/정적 metadata 계약, [m3_shadow_collector.py](../src/autonomy/m3_shadow_collector.py)는 bounded history와 동일 measurement-frame pair를 담당한다. [테스트](../tests/test_m3_shadow_collector.py)는 실제 설치/센서 없이 합성 입력을 검증한다.

```mermaid
flowchart LR
  A[향후 RGB/Radar callback 미구현] -.-> B[Raw packet]
  B --> C[FrontShadowCollector]
  C --> D[RawFramePair / diagnostics]
  D -.-> E[향후 Perception / Association 미구현]
  E -.-> F[M3-A observation / assemble_world]
  C -.-> G[별도 evidence persistence 정책 미구현]
```

실선은 이번 오프라인 구현/검증, 점선 연결은 후속 작업이다. collector는 CARLA/GT/WorldState/Controller를 import하거나 호출하지 않는다. 실제 actor/decoder/callback 연결, PNG 저장, 영상 검출, Radar-camera 기하 association, GT evaluator, Behavior와 lane-change는 구현하지 않았다.

재사용한 것은 기존 `Stamp`, `Source`, `SimulationClock`, `stamp_error`, `finite`다. M2 current-frame 전용 pair·stale discard 정책은 복사하지 않았다. 기존 capture writer의 640×360 제한도 확인했으므로 이를 새 720p 원본 writer로 잘못 재사용하지 않았다. M1/M2/M3-A 소스와 기대값은 변경하지 않았다.

## Packet / metadata 계약

| 객체 | 의미 |
|---|---|
| FrontSensorConfig | session 안의 config reference, sensor ID/type, parent ego reference, 정적 mount, requested tick, RGB 또는 Radar spec |
| SensorMount | CARLA ego-local x전방/y우측/z상방, translation m; rotation은 pitch/yaw/roll degree |
| RgbSpec | 원 width/height/horizontal FOV |
| RadarSpec | horizontal/vertical FOV degree, range m, points_per_second |
| FrontRgbPacket | ID/config ref, 원 Stamp, arrival_monotonic_s, width/height/FOV, BGRA8, immutable bytes 또는 opaque image reference 중 정확히 하나 |
| FrontRadarPacket | ID/config ref, 원 Stamp, arrival_monotonic_s, immutable tuple of RadarDetection |
| RadarDetection | depth_m, azimuth_rad, altitude_rad(높이 아님), velocity_mps(raw radial, 종방향 상대속도 아님) |

사양/mount는 호출자가 명시적으로 전달하며 B0 후보 장착값을 production 기본값으로 고정하지 않았다. 같은 ego의 서로 다른 Front RGB/Radar ID/config ref만 허용한다. nonfinite/잘못된 source·ID·참조·프레임·미래값·metadata/영상 길이·Radar 구조/물리 범위 위반은 reason과 함께 REJECTED다. GT/MOCK/DERIVED/문자열 'sensor'는 원 raw SENSOR enum을 대신할 수 없다. 실제 공급자가 GT를 SENSOR라고 거짓 표기하는 경우까지 인증하지는 않는다.

## Measurement와 arrival 시간

- `packet.stamp.frame/timestamp_s`: 원 simulation 측정 시점. 오래된 Camera에도 최신 frame/time을 붙이지 않는다.
- `arrival_monotonic_s`: 향후 callback이 기록할 같은 client clock의 도착 시각. simulation time과 빼지 않는다.
- `CollectionResult.sequence`: collector 제출 처리 순서. packet 도착시각과 따로 보존한다. Lock으로 동시 제출을 직렬화한다. 실제 callback 구현은 아직 없다.
- `push(..., clock=...)`: collection 시점 SimulationClock을 명시한다. age=collection simulation time−원 measurement time, frame lag도 별도다. clock 역행은 거부하며 world reload 뒤에는 새 collector가 필요하다.
- 선택적 `MeasurementTick`은 해당 measurement frame/time과 일치하는 client monotonic 기준이다. 제공됐을 때만 arrival−tick reference를 계산한다. 이를 정확한 sensor transport/GPU latency라고 주장하지 않는다. 없으면 None/미측정이며 0으로 채우지 않는다.
- age/arrival-skew/pair measurement-skew를 서로 구분한다. 실제 freshness 허용치를 적용하지 않았다.

## 동일 frame pairing과 오류 진단

`Radar100 → Radar101 → RGB100`에서 RGB100은 보존된 Radar100과 pair가 된다. 같은 frame은 raw candidate일 뿐, observation의 시간 유효성 PASS가 아니다. 같은-frame timestamp가 서로 다르면 값을 고치지 않고 signed skew를 남긴다. 실제 tolerance 검토는 후속 Shadow 결과가 필요하다.

| 항목 | 동작 |
|---|---|
| duplicate | 동일 sensor/frame을 retained window 안에서 다시 받으면 REJECTED/DUPLICATE_FRAME. 이미 pair가 반환됐어도 한 번 더 반환하지 않음 |
| out-of-order arrival | 해당 sensor의 직전 유효-format callback보다 frame이 낮으면 진단 증가. history 안이면 보존 가능. high-water mark와 구분 |
| arrival timestamp regression | collector 제출 순서에 비해 원 arrival time이 역행하면 별도 진단; 원 시각은 보존 |
| missing_frame_gaps | high-frame 도약/더 이른 첫 packet 발견으로 드러난 내부 공백의 누적 수. 잠정치이며 영구 누락 확정 아님 |
| recovered_gap_frames | history 안에서 늦게 들어와 공백을 채운 frame 수 |
| unresolved_gap_frames | 위 공백−복구. 첫 측정 전/마지막 측정 후/양 센서 완전 무응답까지 판별하는 watchdog은 아님 |
| OUTSIDE_HISTORY | 어느 한 stream에서 이미 퇴거시킨 frame의 late counterpart는 다시 연결하지 않음. 무제한 seen set이 없으므로 오래된 replay를 정확히 duplicate라고 재분류하지 않음 |
| EMPTY Radar | 유효한 raw 빈 packet으로 보존 가능. `exists=False`, gap, 신호 상태 등 semantic 판단을 생성하지 않음 |

## Bounded history / persistence

HistoryPolicy의 RGB/Radar frame 수, 진단 sample 수, image byte 상한, Radar detection 상한은 모두 필수 인자다. 이는 저장 운영 상한이지 실제 성능 Gate가 아니다. 테스트의 작은 값은 production 추천값이 아니다.

각 stream의 최대 측정 frame을 H, frame window를 N이라 하면 floor=max(0,H−N+1)이다. 두 stream의 floor 중 큰 값을 공동 pairing 퇴거 경계로 사용한다. 빠른 stream이 경계를 전진시키면 느린 stream의 counterpart도 더 이상 pair될 수 없으므로 함께 퇴거하고 이유를 반환한다. 보존 stamp/중복 탐지도 bounded이며 pair 반환 직후 collector는 해당 image payload를 해제한다. 큰 frame gap을 개별 frame set으로 펼치지 않는다.

전체 received/accepted/rejected/paired/evicted/finalized counters는 누적한다. timing sample은 bounded 최근 window만 남기며 discarded count를 공개한다. full-run 분포가 필요하면 caller가 매 push 결과를 별도 writer로 저장해야 하며 bounded summary를 전체 분포로 표현하면 안 된다.

수집기 core는 디스크에 접근하지 않는다. bytes는 immutable BGRA8로 길이를 검사하고, image reference는 외부 저장소의 opaque 식별자다. reference의 실제 존재/hash/이미지 무결성은 검사하지 않는다. metadata-only 또는 짧은 raw window 선택·이미지 저장·최종 ledger/budget은 향후 writer의 책임이다. 실제 callback이 만드는 외부 입력 queue에도 별도 상한이 필요하다.

`finish()`는 남은 unpaired frame을 SESSION_END로 반환하고 payload를 비우며 이후 push를 거부한다. 실제 센서 callback 중지/drain 이후 호출하는 책임은 향후 adapter에 있다. finish는 CARLA cleanup/PNG final drain 구현이 아니다.

## 검증 기록 / 발견한 문제

순서대로 신규 → 관련 → Windows 전체 → WSL 전체를 수행했다. 전체509는 기존448+신규61이다.

| 범위 | 결과 | 로컬 로그 (`results/m3/m3b1-offline-20260922/`) |
|---|---|---|
| 최초 신규 | 58/58 PASS, exit0 | new-tests-initial.log |
| 추가 경계 검토 | 60 PASS / 1 FAIL, exit1 | new-tests-review.log |
| 최소 보완 후 최종 신규 | 61/61 PASS, 0.022s, exit0 | new-tests-final.log |
| 관련 Sensor/M3/Behavior/Capture 회귀 | 255/255 PASS, 1.057s, exit0 | related-tests.log |
| Windows Python3.12.14 전체 | 509/509 PASS, 6.014s, exit0 | windows-tests.log |
| WSL Ubuntu22.04.5/Python3.10.12 전체 | 509/509 PASS, 37.634s, exit0 | wsl-tests.log |

추가 검토 FAIL은 `test_time_order_survives_other_stream_retirement`였다. 빠른 Radar가 RGB retained stamp를 퇴거시키면 RGB frame 상승에 timestamp가 역행해도 통과했다. payload/seen history와 별개로 **sensor별 마지막 high-frame 측정 timestamp scalar**를 유지해 고쳤고 신규61 재검증 후에만 전체 회귀로 진행했다. 기존 M2/Localization/Controller 수정 없이 B1 내부만 보완했다. 실패 로그는 보존했다.

61개는 요청20항목 외에 임의 arrival 순열·퇴거/packet 수 보존·고용량 gap·동시 duplicate·session 분리·JSON summary·원본 불변·GT/source/import 격리를 검증한다. `paired + pending + evicted + finalized == accepted`도 확인했다. 회귀 로그의 READY/제어 문구는 기존 mock 테스트 출력이며 실제 CARLA 실행이 아니다.

실행: 신규는 `python -m unittest discover -s tests -p test_m3_shadow_collector.py -v`, 관련은 m3_shadow_collector/m3_world/m2_coordinates/m2_localization/m2_shadow/m2_readiness/final_capture/m1_capture_interrupt/behavior 9모듈, 전체는 Windows·WSL 모두 `python scripts/run_tests.py`. 환경 및 최종 source/log hash는 같은 디렉터리의 verification.json에 별도 보존한다.

## 아직 미검증 / M3-B2 전 결정

1. 실제 ego geometry·Front mounts/spec/지원 attributes와 seed, 첫 정지 이미지 가림 확인 절차.
2. 실제 callback decoder/monotonic 기준·측정 tick reference 연결과 외부 bounded queue/drain 소유권.
3. 실제 RGB 지연·same-frame pair 공급률·Camera/Radar age/skew·history 크기. 실제 timing tolerance NOT_YET_DEFINED.
4. capture window/sampling/image reference/persistence·최종 byte budget 정책. core의 reference 수신 PASS가 이미지 저장 PASS는 아님.
5. 기존 M2 adapter의 타 차량/관련 신호 거부 조건을 보존한 별도 M3 Shadow orchestration과 첫 시나리오의 실행 전 계약.

다음 작업 하나는 **M3-B2 actual Front RGB/Radar attachment 사전 계약(장착/수집·저장 window/종료 순서) 검토**다. 이번에 actual attachment·detector/association·GT evaluator·모델 설치·CARLA·Notion은 수행하지 않았으며 B1 결과는 사용자 검토 전 commit/push하지 않는다.

## 2026-09-22 사용자 승인 후 checkpoint

기존 신규61/관련255/Windows·WSL509 PASS 로그와 현재 source hash 일치를 읽기 확인했다. 새 테스트/WSL/CARLA 실행 없이 코드3개를 d2a1bf6081b07330c6d65d95a49dc89be04a3c34로 commit/push했다. 본 보고서와 STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG는 별도 문서 checkpoint로 보존한다. 위 구현 시점의 미commit/검토 대기 문구는 당시 기록이다. 실제 센서 수집·perception 및 timing tolerance 상태는 변하지 않았다.
