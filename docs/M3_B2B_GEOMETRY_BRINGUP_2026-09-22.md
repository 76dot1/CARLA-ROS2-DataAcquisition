# M3-B2B — geometry-aware Radar actual bring-up

후속 승인: 이 성공 기록과 관련 상태 문서만 `Record M3-B2B actual raw sensor bring-up` checkpoint 대상으로 선별한다. 아래 미commit/미push 표현은 최초 결과 보고 당시의 기록이며 raw 원본은 Git에 포함하지 않는다.

**M3-B2B ACTUAL RAW SENSOR BRING-UP PASS.**

**Actual Front RGB/Radar raw Shadow collection verified.** 검증 범위는 raw 수신/계약/저장/정상 FINAL/lifecycle 및 기존 ego sensor closed-loop와의 공존이다. vehicle detector, 신호 인식, radar-camera association, gap_m, longitudinal relative speed, 환경센서 기반 Behavior는 여전히 NOT_IMPLEMENTED/NOT_VERIFIED다. M2 COMPLETE 및 mild curve1회 PASS 유지.

## 1. Checkpoint와 실행 범위

| 구분 | SHA / 내용 |
|---|---|
| 코드/테스트 | `7c9e76faa6cd350c0677f6fa9add6124373bc76c` — Align Radar depth validation with CARLA geometry |
| 문서/상태 | `e445899367b7bfcbbf70b809bdb7e4ac455a4e3e` — Record M3-B2B Radar depth contract correction |

코드3개(m3_raw.py/recovery tests/new geometry tests), Markdown6개만 각각 commit/push했다. production 변경은 공유 Radar validator뿐이며 diagnostics/PARTIAL/cleanup, Controller/Localization/Route/사양은 유지했다. 신규23/recovery33/관련307/Windows·WSL각654 PASS 기록과 현재 source/scripts/tests/config109개 hash 일치 확인. 이번 suite 재실행 없음. unrelated modified1/untracked52와 raw evidence 제외.

새 실제 run: **`m3b2b-20260922-front-empty-geometry-03`**, actual attempt1회. static review 이후 실제 ego control까지 수행했다. 추가 재실행·사양 조정·validator 변경·Perception 구현 없음. 이 run 결과와 보고서는 미commit/미push다.

## 2. Fresh session / preflight / 사후 상태

| 시점(KST) | 증거 |
|---|---|
| 14:34:46 | Windows CARLA/관련 client0, RPC2000–2002 listener0; WSL에는 system Python만 존재 |
| 14:35:11.851022 | canonical launcher로 전용 PID29156 시작, port2000/2001/2002 owner29156 |
| 14:35:56.479663 | 최초 실제 Town10HD_Opt / async / null / rendered / actor0 |
| 14:35:59.427642 | 기존 Observer의 explicit Town02 load1회 후 독립 Town02 / async / null / rendered / actor0 |
| 14:36:13.763708 | actual runner 시작; 자체 preflight PASS 후 prepare가 sync20Hz 적용 |
| static phase | Front30tick 수집, 실제 mount-preview 확인/승인 후 기존 ego control 시작 |
| 14:37:08.331741 | 독립 post Town02 / async / null / rendered / vehicle·walker·sensor0 |
| 14:37:08.939996 | runtime result 저장, RUNTIME_PASS_PENDING_SERVER_EXIT |
| 14:37:44.2324297 | 전용 server 정상종료 exit0 관측 |
| 14:37:44.7602594 | PID한정 정상 WM_CLOSE 종료 기록, port release 확인 |

canonical exe/명령/start time/port owner는 audit/server-process.json 및 server/server-started.json에 있다. 별도 launcher/config 변경, baseline repair, server restart는 없었다. 정상 shutdown 후 추가 CARLA API 접속 없음.

Town02 독립 baseline snapshot identifier6585047179243532906/frame7165/elapsed2.816551562398672s. 독립 post snapshot은 같은 identifier/frame13948/elapsed41.72495422139764s. snapshot identifier를 episode ID라고 부르지 않는다. settings/weather 복원 일치, spectator 위치차0.000030517578125m/각도차0°로 기존 복원 gate PASS.

## 3. 실제 sensor configuration / view

Town02 기존 약90m/목표20kmh/offset0/주변차량·보행자0/ego N0 seed2042/GNSS+IMU/20Hz/every-frame/2D speed/elapsed stop1s. Front는 제어 입력 없이 Shadow raw 기록만 한다. presentation chase capture는 기존 B2B 정책대로 꺼져 있다.

| 센서 | actor | 실제 사양 | mount (m), rotation (deg) |
|---|---:|---|---|
| Front RGB | 139 | 1280×720,FOV90°,sensor_tick0,lens_k0/lens_kcube0 | (1.5,0,2.0),(0,0,0) |
| Front Radar | 140 | H30°/V10°,range60m,1500pps,sensor_tick0,noise_seed0 | (2.5399018287658692,0,0.8),(0,0,0) |

requested/actual属性 및 이전 diagnostic run과 mount/사양 동일 확인. arm_after_frame13460, static selected13470–13471, driving selected13520–13539. 사전 window·queue/history/evidence 정책 변경 없음.

**Static Camera view PASS**: 실제 PNG에서 전방 도로·차선표시·수평선이 보이고 방향 정상, hood/roof의 과도한 가림 없음, 이미지 손상 없음. `front/mount-review.json`은 실제 이미지 확인 후 작성됐다. Camera view 승인이 모델 성능 또는 모든 장면 coverage 검증을 의미하지 않는다.

로컬 확인용 이미지: `results/m3/m3b2b-20260922-front-empty-geometry-03/front/mount-preview.png` (static BGRA 파생물).

## 4. 기존 ego closed-loop와 공존

| 지표 | 실제 결과 |
|---|---:|
| INITIALIZING / READY / unexpected INVALID | 1 / 426 / 0 |
| sensor-derived control cycles | 426 |
| GT fallback | 0 |
| sensor route final progress / segment | 89.76099712123823m / 44 |
| endpoint distance | 0.2475853484707225m |
| final GT speed | 0m/s |
| cruise speed MAE | 0.3867694359506176m/s |
| lateral RMSE / max | 0.0011845010626327197 / 0.004362273190166763m |
| Sensor / GT elapsed stop | 각각1.0000000149011612s,21samples |
| collision | 0 |

427 control evaluation rows에서 INITIALIZING1 이후 READY426. 모든 READY control의 input_origin=SENSOR이며 input_ego는 같은 cycle Localization EgoState와 같다. Front raw는 adapter의 별도 ingress/consumer/writer로만 전달된다. frozen Entry Gate, driving gate, Sensor/GT stop 모두PASS. control·GT log와 localization metrics 원본 보존.

## 5. Front 수신 / pairing / bounded history

| 항목 | RGB | Radar |
|---|---:|---:|
| callbacks / accepted | 457 / 457 | 457 / 457 |
| missing gaps / recovered gaps | 0 / 0 | 0 / 0 |
| duplicates / out-of-order | 0 / 0 | 0 / 0 |
| unresolved / pending / finalized unpaired | 0 / 0 / 0 | 0 / 0 / 0 |
| evicted unpaired | 0 | 0 |
| retained stamp history | 16 | 16 |

same-frame pairs457/457=100% 관측. 새 pair-ratio/latency threshold를 만들지 않았다. armed frames13461–13917 전체수신. ingress received/enqueued/consumed 각914, callback diagnostic rows914, silent drop0/rejection0/overflow0. 원 source/frame/timestamp 및 sensor/config identity 일치.

peak ingress1packet/3,686,400bytes, in-flight peak1. 기존 ingress32packet/96MiB 및 history각16 이내다. timing diagnostic samples786개와 pair diagnostic samples329개가 제한128을 유지하기 위해 이전 sample로서 퇴거됐다. 이것은 raw packet 로그 유실이나 unpaired eviction이 아니다. raw metadata는914개 모두 저장됐다. 본 bound는 전체 Python/native RSS 상한 보장이 아니다.

## 6. Radar depth contract 실제 분포

total detections **19,606**, 모든 accepted detection에 고정 geometry contract 재검사PASS. P95는 기존 linear interpolation at0.95*(n-1) 방식이다.

| m | min | mean | P95 | max |
|---|---:|---:|---:|---:|
| raw radial depth | 8.2070245743 | 31.6481371030 | 59.5971231461 | 61.6550178528 |
| sensor-local forward depth | 7.9286052805 | 31.4079314836 | 59.4337237591 | 59.9995654414 |

raw depth>60m detection **303개**, 그중 geometry validator **303/303 PASS**. Radar reject/malformed0. 이전 두 run이 차단됐던18packets보다 긴 static30packets 및 전체457packets가 정상 처리됐다. 이는 contract 검증이며 물체 인식/거리 정확도/상대속도 성능평가는 아니다.

### 별도 raw velocity 관측 — 후속 의미 검토 필요

최초 Radar frame13461의40detections에서 raw radial velocity가 **2122.1560~3070.8137m/s**로 컸다. 이후19,566detections는 **-6.1271328926~0.0009796914m/s**였다. abs100m/s 초과 packet은 첫 frame1개뿐이다(100은 사후 현상 요약용, 합격기준 아님).

원본값은 삭제/필터링하지 않았다. 시작 시점 계산 과도현상 가능성은 있으나 이번에는 원인을 확정하지 않았다. 사전 contract는 finite velocity만 요구했고 raw는 제어에 사용하지 않아 이번 raw infrastructure PASS와 구분한다. raw velocity를 longitudinal relative speed나 추종 제어값으로 사용하기 전 의미 검토가 필요하다.

## 7. Normal FINAL / evidence / lifecycle

- 정상 FINAL summary 존재, PARTIAL=null. ingress FINISHED, collector closed=true, collector_finished=true, failure=null.
- termination final frame13917 고정 → stop/late-window → seal/quiescence → ingress drain → collector/evidence finish → actor cleanup/복원. 추가 simulation tick 없이 종료했고 저장 packet/frame 경계 초과0.
- callback_active/in-flight/remaining callback events/queued packets/reserved payload bytes 모두0.
- 선택 BGRA **22개 / 81,100,800bytes**: live completed counter=ledger audit=inventory=실제 파일 count/bytes/hash 일치. missing selected0, pending writer0, budget rejection0.
- 전체 run directory **90,221,375bytes**,200MiB 이내. static preview 포함. JSON12개 parse 성공.
- 정상 FINAL core evidence의 `actual_file_integrity=NOT_VERIFIED`는 순수 contract 계층의 기존 라벨이다. 실제 writer.raw_audit 및 별도 filesystem 감사는 PASS이며 두 범위를 혼동하지 않는다. 원본 라벨을 수정하지 않았다.
- primary=null,secondary=[],top errors=[]; cleanup/sensor_pipeline_finalization/world_restoration/front_shutdown/종합ok 모두true. actors135–140 제거, 독립 post actor0.
- 콘솔에 이미 stop된 Front actor의 unsubscribe warning4줄이 있다. stop 뒤 공통cleanup의 재정리 경로와 함께 기록하며 예외·잔존 actor는 없었다. warning을 숨기거나 코드 수정하지 않았다.
- actual runner exit0, 전용 server exit0. 원본 runtime result는 `RUNTIME_PASS_PENDING_SERVER_EXIT`로 보존하고, 서버 종료까지 결합한 별도 final-assessment.json이 **PASS**를 기록한다.

## 8. 과거와 비교 / 보존

| 항목 | 첫 B2B | diagnostic-02 | geometry-03 |
|---|---|---|---|
| actual verdict | BLOCKED | BLOCKED | PASS |
| control cycles | 0 | 0 | 426 |
| RGB/Radar accepted | 18/18 | 18/18 | 457/457 |
| pairs / detections | 18 / 710 | 18 / 710 | 457 / 19,606 |
| Camera review | NOT_REACHED | NOT_REACHED | PASS |
| rejection | 값 미기록 | depth60.1226119995>60 | 0 |
| summary | 정상 FINAL 없음 | PARTIAL | 정상 FINAL |
| 후처리 TypeError | 발생 | 없음 | 없음 |
| selected raw | 2 | 2 | 22 |

최초16개와 diagnostic16개 manifest hash 불변, source109개 기존654 PASS hash 불변. 과거 판정을 PASS로 바꾸지 않았다. 새 run manifest 및 독립 감사는 `results/m3/m3b2b-geometry-rerun-20260922-audit/`에, 원본은 `results/m3/m3b2b-20260922-front-empty-geometry-03/`에 분리했다.

## 9. 다음 기술 판단 하나

**저장된 raw Radar의 첫 packet velocity 과도값과 이후 radial velocity의 부호·좌표 의미를 오프라인으로 검토한다.** 이번에는 해당 분석/정책 구현, detector/association/Behavior 또는 추가 run으로 자동 진행하지 않는다. Actual Front RGB/Radar raw Shadow collection verified까지만 인정한다. commit/push 및 Notion은 사용자 결과 검토 전 수행하지 않는다.
