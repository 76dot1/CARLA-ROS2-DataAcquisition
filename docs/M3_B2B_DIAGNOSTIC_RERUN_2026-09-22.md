# M3-B2B diagnostic rerun — 2026-09-22

**M3-B2B ACTUAL RAW SENSOR BRING-UP BLOCKED; actual driving NOT_RUN.** 승인된 진단 재실행을 정확히 1회 수행했다. 정지 수집 중 Radar contract 거부가 재현됐으며 이번에는 정확한 raw value와 실패 PARTIAL을 보존했다. 정상 FINAL 수집 완료 또는 Perception PASS가 아니다. M2 COMPLETE와 Town04 mild curve 1회 PASS는 유지한다.

## Checkpoint 및 검증 경계

- 코드/테스트: `41ff4357e1bdc48cd39a7fa83ebcf26d482bc2d6` — Harden M3-B2B radar diagnostics and failure finalization.
- 첫 BLOCKED/복구 문서: `390a974ce89aa0cd01530582b91a6e49bc2ee39a` — Record first M3-B2B blocked bring-up and recovery.
- 각각 선별 commit/push. unrelated modified1/untracked52 및 raw evidence 제외.
- 기존 recovery33/B2A66/B1 61/M3-A50/B2B23, Windows/WSL 전체각631/631 PASS 기록과 현재 source hash 일치를 확인했다. 이번 작업에서는 해당 suite를 다시 실행하지 않았다.
- 이번 실제 실행 전후 validator, depth 범위, mount/spec, queue/history/window, Localization/Controller/Route 수정 없음. 재실행 결과와 이 보고서는 미commit/미push.

## 실행 및 세션

Run ID: `m3b2b-20260922-front-empty-diagnostic-02`.

| 시점(KST) | 실제 증거 |
|---|---|
| 실행 전 | CARLA 및 관련 client 없음, RPC 2000–2002 listener 0 |
| 14:05:32.7286225 | canonical launcher로 전용 PID15944 시작 |
| fresh snapshot | 실제 Town10HD_Opt / async / null / rendered / actor0 |
| 14:06:09.513976 | 명시적 Town02 load 1회 후 독립 Town02 / async / null / rendered / actor0 |
| 14:06:30.338673–14:06:32.628632 | prepare가 sync20Hz를 적용하고 정지 수집 중 BLOCKED; 제어0회 |
| 14:06:32.600925 | 독립 post: Town02 / async / null / rendered / actor0 |
| 14:07:29.567896 | 전용 server exit0 관측, port 해제 |

Town02 독립 baseline snapshot identifier `9143403839044861312`, frame5438, elapsed2.4949177615344524s; post identifier 동일, frame14349, elapsed26.075058095157146s. identifier를 episode ID로 부르지 않는다. 사후 API 재접속/추가 재실행 없음.

## 실제 config와 Camera 확인

CARLA0.9.16/Town02/empty-road/주변차량0/보행자0. 기존 ego GNSS+IMU N0, 목표20km/h 계획은 유지했으나 실제 closed-loop 진입 전 중단됐다. Front 센서는 Shadow only다.

| 센서 | 실제 사양 | 장착 translation m / rotation deg |
|---|---|---|
| RGB actor139 | 1280×720, FOV90°, sensor_tick0 | (1.5,0,2.0)/(0,0,0) |
| Radar actor140 | H30°/V10°, range60m,1500pps,sensor_tick0, noise_seed0 | (2.5399018287658692,0,0.8)/(0,0,0) |

config의 requested attributes/mount는 최초 run과 동일하다. Camera 정지 확인은 30 armed tick 완료 전 거부되어 **NOT_REACHED**. 정지 BGRA 2개 저장을 Camera view 승인 PASS로 표현하지 않는다. armed_after_frame14297, 선택 정지 window14307–14308; 주행 window14357–14376은 미도달.

## 정확한 거부값

| 필드 | 값 |
|---|---|
| primary reason / stage | INVALID_RADAR_DETECTION / callback_conversion |
| sensor / config | 140 / m3b2b-20260922-front-empty-diagnostic-02-radar-140 |
| measurement frame / timestamp | 14316 / 25.84365549311042s |
| packet detection count / index | 40 / 38 (0-based) |
| field / reason | depth_m / OUT_OF_RANGE |
| raw depth / configured range | 60.12261199951172m / 60m |
| 초과량 | 0.12261199951171875m |
| azimuth / altitude | -0.11446261405944824rad / -0.0115045215934515rad |
| velocity | 0.0m/s |

해당 rejected packet 전체는 저장되지 않았으므로 packet depth max/P95는 **NOT_RECORDED**다. accepted packet 통계로 대신하지 않는다. 최초 run frame17892의 offending value는 여전히 미기록이며 이번 값으로 소급 대체하지 않는다.

직접 원인은 현재 `depth <= configured range` contract 위반으로 확정했다. 위 tuple의 전방축 투영은59.72523525630811m다. 이전에 확인한 [CARLA0.9.16 Radar.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Radar.cpp)는 ray 종점의 전방 성분에 Range를 쓰고 hit의 방사 거리를 depth로 기록한다. 따라서 range와 radial depth의 의미 불일치가 유력하다. 실제 물체 거리 정확도나 모든 detection의 유효성을 검증한 것은 아니며, 이번에는 contract/threshold를 바꾸지 않았다.

## 최초 시도와 비교

| 항목 | 첫 B2B | 진단 재실행 |
|---|---:|---:|
| failure frame | 17892 | 14316 |
| RGB/Radar callbacks | 19/19 | 19/19 |
| RGB/Radar accepted packets | 18/18 | 18/18 |
| same-frame pairs | 18 | 18 |
| accepted Radar detections | 710 | 710 |
| accepted stream gap/duplicate/out-of-order | 0/0/0 | 0/0/0 |
| ingress overflow | 0 | 0 |
| actual control cycles | 0 | 0 |
| callback diagnostic rows / remaining | 37/1 | 38/0 |
| 정상 FINAL | 없음 | 없음 |
| 실패 PARTIAL | 없음 | 있음 |
| 선택 BGRA 수 / bytes | 2 / 7,372,800 | 2 / 7,372,800 |
| run directory 전체 bytes | 7,586,481 | 7,651,440 |
| final=None 후처리 TypeError | 발생 | 재발 없음 |
| 전체 판정 | BLOCKED | BLOCKED |

재실행 received38/enqueued36/consumed36/rejected2: Radar invalid1 및 session 실패 이후 RGB1. accepted stream의 gap0은 거부된 boundary packet이 정상 처리됐다는 의미가 아니다. peak ingress1packet/3,686,400bytes, overflow0, in-flight peak1. source=SENSOR와 원 frame/timestamp 보존 확인. 시작20 unarmed tick 및18개 정상 정지 tick 기록 후 다음 armed tick에서 실패; driving/control0.

## 실패 종료·evidence·복원

- primary와 raw 진단은 top-level result에 저장됐다. 이전 TypeError는 재발하지 않았고 top-level errors는 빈 배열이다.
- secondary_failures에는 `IngressError: INVALID_RADAR_DETECTION`, `missing finished summary` 두 sensor_finalization 항목이 남는다. secondary0 또는 전체 finalization PASS라고 하지 않는다.
- callbacks 정지/SEALED/in-flight0/queue0/reserved payload0/remaining callback events0. callback38개 모두 기록됐다.
- `PARTIAL` 존재, `final=null`, collector closed=false, evidence finished=false, successful_finalization=false. 실패 summary를 정상 FINAL로 위장하지 않았다.
- BGRA2개 inventory 크기/hash와 실제파일 일치. partial written bytes=inventory bytes=7,372,800. 계획22장 중 정지2장만 저장, 주행20장 미수집. raw JSONL36packet/710 Radar detection 보존.
- result/config/shutdown/post 등 JSON parse 성공. 전체 run7,651,440bytes는200MiB 이내지만 정상 evidence final accounting 완료는 아니다.
- CARLA actor135–140 제거 및 actors_absent=true, collision0, settings/weather/spectator/map 복원·독립 재조회 PASS.
- `carla_cleanup_ok=true`, `world_restoration_ok=true`, `partial_diagnostics_preserved=true`. `sensor_pipeline_finalization_ok=false`, `front_shutdown_ok=false`, 종합cleanup `ok=false`를 그대로 남긴다.
- 서버 PID15944는 정상 WM_CLOSE 종료, exit0. actual runner exit1은 BLOCKED에 대응하며 server 종료 결과와 구분한다.

## 증거 및 다음 판단

- 새 원본: `results/m3/m3b2b-20260922-front-empty-diagnostic-02/`.
- 별도 분석/manifest: `results/m3/m3b2b-diagnostic-rerun-20260922-audit/analysis.json`, `run-manifest.json`.
- 서버 lifecycle: `results/m3/m3b2b-diagnostic-rerun-20260922-server/`.
- 최초 원본: `results/m3/m3b2b-20260922-front-empty-01/`, 최초 manifest의16개 hash 불변 확인.

**다음 기술 판단 하나: CARLA Radar의 radial depth와 configured range 의미를 검토하여 validation contract의 최소 수정안을 결정한다.** 이번에는 수정·추가 실행·detector/association/Behavior·Notion 작업을 하지 않는다. Actual Front RGB/Radar raw collection remains NOT_VERIFIED.

## 종료 확인 — 2026-09-22 14:13~14:14 KST

최초 run16개 및 이번 run16개 manifest hash mismatch0, 기존 보호149개 변경0, 검증 source6개 mismatch0. local main 및 원격 조회 refs/heads/main은 모두390a974ce89aa0cd01530582b91a6e49bc2ee39a, staged0, Git operation/lock0. 소스/scripts/tests/config diff0. 기존 unrelated modified1/untracked52를 보존했고 이번 결과기록으로 STATUS/NEXT_ACTIONS/DEVELOPMENT_LOG 수정3개 및 새 보고서1개만 추가되어 최종 modified4/untracked53이다. raw 결과는 ignored results 경로에 별도 보존한다. Windows CARLA/Python/ScenarioRunner/ROS2 관련 process 및 RPC2000–2002 listener0 확인. 이번 결과를 추가 commit/push하지 않았다.
