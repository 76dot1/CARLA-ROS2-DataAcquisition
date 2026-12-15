# M3-B2B 실제 Front raw bring-up — BLOCKED (2026-09-22)

**M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN.**

실제 시도는 1회, actual control cycles=0, 자동 수정/재시도=0이다. Front RGB/Radar actor 생성과 정지 raw 부분 수신은 실제 확인했지만 정상 수집·종료 전체를 PASS로 인정하지 않는다. detector/association/Behavior 미구현, actual Camera/Radar timing tolerance NOT_YET_DEFINED. M2 COMPLETE 및 Town04 curve 1회 PASS는 유지한다.

## Checkpoint와 변경 범위

- B2A 코드/테스트: `f538f21b1ef496fcfacb0e99dd9a675e1c6b0d76` — Add M3-B2A sensor ingress and shutdown-drain foundation.
- B2A 문서/상태: `1dfd2d2450abe8f9628e49c39357b19db72729a9` — Record M3-B2A offline validation.
- 두 commit push 후 main/origin/main 일치, staged0. 기존 unrelated modified1/untracked52 제외.
- B2B 신규: `src/autonomy/adapters/m3_front_adapter.py`, `src/autonomy/m3_raw_writer.py`, `scripts/run_m3_front_shadow.py`, `tests/test_m3_front_bringup.py` 및 [사전 운영 계약](M3_B2B_RAW_BRINGUP_PLAN_2026-09-22.md).
- 기존 Controller/Localization/Route/M2 runner 및 B1/B2A 알고리즘 변경 없음. 기존 M2 prepare/drive/close를 재사용하고 Front는 단일 consumer raw Shadow로만 연결. 발표용 chase capture 대신 고정 짧은 Front raw window를 사용했다.
- B2B 코드·결과는 미commit/미push. Notion 수정 없음.

## 오프라인 검증과 실제 실행의 구분

신규23/23, 관련321/321, Windows Python3.12.14 전체598/598(5.629s), WSL Ubuntu22.04.5/Python3.10.12 전체598/598(37.965s) PASS, 모두 exit0. 실제 실행 전 source/plan hash와 실행 후 hash 일치. 검증 로그와 hash: `results/m3/m3b2b-offline-20260922/verification.json` 및 같은 디렉터리의 로그4개. 이 테스트 PASS가 actual Radar 자료의 계약 적합성을 증명한 것은 아니다.

## 실제 세션과 설정

Run ID: `m3b2b-20260922-front-empty-01`.

- 기존 canonical launcher 명령으로 전용 server PID7560, 13:31:21 KST 시작. 실행 전 관련 process/listener0. launcher의 창 표시 방식만 Hidden으로 사용했으며 renderer/실험 설정은 유지했다.
- 최초 독립 snapshot은 Town10HD_Opt/async/null/rendered/actor0. 기존 SessionObserver의 explicit Town02 load를 1회 수행했다.
- 13:32:34.924927 KST Town02/async/null/rendered/actor0 독립 확인. snapshot id5858183262284556657, frame11780. id는 snapshot identifier이며 episode ID로 부르지 않는다.
- 실제 runner preflight도 정상. 13:32:48.781439 시작, 13:32:51.062840 결과 저장. Town02 기존 약90m/20km/h/N0/seed2042/offset0/20Hz/every-frame. drive는 static prepare에서 멈췄다.
- 최초 보조 snapshot 명령은 프로젝트 import 경로 오류로 CARLA API 호출 전에 실패했다. 보조 파일의 root 경로만 수정 후 baseline 조회했다. 별도 서버 시작이나 실제 run 재시도는 아니다.

### Ego 및 실제 센서 구성

Ego `vehicle.lincoln.mkz_2020`, actor135. 정적 bbox local x[-2.452479839,2.439901829], y[-0.918352365,0.918360949], z[0.003706396,1.493983984]m.

| 센서 | 실제 actor | mount (m), rotation (deg) | 요청/실제 일치한 주요 속성 |
|---|---:|---|---|
| Front RGB | 139 | (1.5,0,2.0), (0,0,0) | 1280×720, FOV90°, sensor_tick0, lens_k0, lens_kcube0 |
| Front Radar | 140 | (2.539901829,0,0.8), (0,0,0) | H30°/V10°, range60m,1500pps,sensor_tick0 |

Radar x는 bbox 앞끝+0.10m. Radar의 실제 noise_seed 속성은0이며 N0/seed2042는 기존 GNSS/IMU 조건이다. 전체 blueprint 속성은 원본 `front/config.json`에 보존했다. ROS 관련 blueprint 속성 문자열 존재는 ROS2 실행을 의미하지 않는다.

Static Camera 사전 승인 단계는 **NOT_REACHED**. 준비30tick 도중19번째 armed frame에서 중단했다. 저장된 static frame17884를 별도 audit 디렉터리에서 PNG로 변환해 사후 확인한 결과 전방 도로·수평선은 보이며 hood/roof의 과도한 가림은 보이지 않는다. 이는 실행 중 mount gate PASS를 소급 부여하는 것이 아니다.

## 실제 수신 및 진단 (중단까지의 부분 결과)

| 항목 | 관측 |
|---|---|
| startup | FRONT_NOT_ARMED20ticks, armed_after_frame17873 |
| armed simulation intervals |19(frame17874..17892), 정상 tick 로그는18; 실패 tick은 raise 전에 append되지 않음 |
| tick 로그 총수 |38=unarmed20+static18; 실제 제어0 |
| callbacks |RGB19 / Radar19 |
| ingress |received38 / enqueued36 / consumed36 / rejected2 |
| accepted |RGB18 / Radar18 (frame17874..17891) |
| same-frame pairs |18, accepted RGB 기준100%; 전체 성공률 또는 hard gate가 아님 |
| accepted stream 진단 |duplicate0, out-of-order0, gaps0, recovered0, pending unpaired0 |
| 최종 armed frame17892 |Radar INVALID_RADAR_DETECTION1, RGB SESSION_FAILED1; 정상 부재로 위장하지 않음 |
| bounded ingress |overflow0, peak1packet/3,686,400bytes, 종료 queued0/reserved0 |
| B1 history |eviction events0, 각 retained stamp16; collector finish 미완료 |
| callback in-flight |peak1, 종료active0; quiescent=true |
| callback 진단 로그 |37행/received38, 진단 queue에1개 잔존; 모든 callback 로그 drain PASS라고 할 수 없음 |
| frame/timestamp |accepted36개 원 stamp보존/source SENSOR; frame lag0; 각각 측정 간격0.050000000745s |
| ingress queue wait |동일 monotonic clock 기준 mean0.000846778s, min0.0007009/max0.001250985s |
| Radar raw |accepted18 packets/710detections의 depth/azimuth/altitude/velocity 저장 |

queue wait는 ingress 내부 대기이며 Camera end-to-end latency가 아니다. 서로 다른 simulation/monotonic clock을 빼서 센서 지연으로 표현하지 않았다. after-final/after-seal 거부는0이나 정상 종료 검증은 미완료다.

## Evidence / shutdown / 복원

사전 window는 F+10..11 및 F+60..79,22BGRA frames/81,100,800bytes였다. 실제로 static2개(17883,17884), **7,372,800bytes**만 저장되었다. inventory2개와 실제 파일 크기·SHA256 일치. 계획된 주행20frame 미수집. 중단 원본 디렉터리16개 파일의 총합 **7,586,481bytes**,200MiB 이내. live final accounting/정상 collector summary는 **NOT_COMPLETED**이므로 partial inventory 일치를 전체 PASS로 표현하지 않는다.

`run/result.json`은 prepare FAIL, 최상위 `result.json`은 BLOCKED로 정상 parse된다. 중단 이후 `front_assessment`가 없는 final summary를 참조한 TypeError도 원본에 보존했다. 원본은 재작성하지 않았고 별도 `blocked-analysis.json`에 정리했다.

- sensor stop/seal 및 active callbacks0/queue0 확인. ingress SEALED/failure INVALID_RADAR_DETECTION, collector_finished=false, final=null.
- actor destroy6개 모두 true, 잔존actor0, settings/weather/spectator 복원true. Front finalization 실패 때문에 종합 cleanup.ok=false; 물리 actor cleanup 성공과 구분한다.
- 독립 사후 13:32:50.965566 KST: Town02/async/null/rendered/vehicle0/walker0/sensor0, frame17920. weather/view도 baseline과 일치.
- 숨긴 창이라 CloseMainWindow가false를 반환했다. PID7560 소유 창에만 정상 WM_CLOSE를 보내 종료했고 supervisor exit0, 13:33:53.226930 KST 종료 관측,2000~2002포트0. 강제 kill/서버재시작 없음.
- 충돌 기록0이나 주행을 하지 않았으므로 route completion/속도/정지 성능은 NOT_RUN이다.

## 최초 실패 → 원인 범위 → 현재 상태

1. Radar frame17892가 `raw_packet_error()`의 `INVALID_RADAR_DETECTION` 분기에서 거부됐다. 해당 분기는 detection type, finite numeric, depth0..range60, azimuth[-π,π], altitude[-π/2,π/2]를 함께 검사한다. **어떤 field/value가 실패했는지는 NOT_RECORDED**. 거부된 raw packet은 collector 이전에 차단되어 원 측정값이 evidence에 없다. 센서 고장/거리 초과/float 오차 중 하나로 단정할 근거가 없다.
2. ingress는 session failure로 latch되어 이후 RGB를 SESSION_FAILED로 거부했다. `_consumer`는 failure 시 빠져나갔고 정상 finish summary를 만들지 못했다. 진단 callback1개도 남았다. 이는 shutdown/error 경로의 보완 필요 사항이다.
3. 후처리 `front_assessment`는 final 존재를 가정해 TypeError가 발생했다. 최상위 result persistence 자체는 유지됐다.
4. 실제 run 이후 source/설정/테스트 수정0, 재실행0. 신규 테스트로 이 실패를 고친 상태가 아니다.

**다음 행동 하나:** 거부된 Radar 값의 원인별 진단과 failed-ingress 종료/후처리 보존 경계를 오프라인으로 보완할 범위를 검토한다. detector/association으로 넘어가지 않는다.

## 근거 / 보존

- 원본: `results/m3/m3b2b-20260922-front-empty-01/` (`run/result.json`, `result.json`, `front/config.json`, `front/shutdown.json`, raw images/inventory, packets/callbacks, preflight/independent-post).
- 독립 분석: `results/m3/m3b2b-20260922-audit/blocked-analysis.json`, `run-original-manifest.json`, `posthoc-static-preview.png`, baseline/process/shutdown 기록.
- 서버 supervision: `results/m3/m3b2b-20260922-server/server-observation.json`.
- 보호149개 및 검증한 B2B source/plan hash 모두 불변. B2A 코드/문서만 push했고 B2B와 원본 결과는 로컬 보존한다.
