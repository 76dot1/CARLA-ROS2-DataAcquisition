# M2-C6 — GNSS 입력 가용성 상실 실제 안전중단 검증

**M2-C6 sensor availability loss → INVALID/ABORT actual CARLA validation PASS**

**new live final capture accounting actual CARLA validation PASS**

실제 실행은 `m2c6-20260921-sensor-dropout-abort-01` 정확히 1회다. 시험 판정 PASS / runtime terminal state ABORTED / CLI exit 0을 구분한다. M2 최종 완료는 사용자 검토 대기이며 M3를 시작하지 않았다. C5 N1 서로 다른 seed 3/3 PASS 및 과거 FAIL/session incident는 그대로 유지한다.

## 1. 기존 계약과 최소 변경

- 기존 `SensorEgoProvider.update()`는 GNSS/IMU 누락을 MISSING_MEASUREMENT로 거부하고 EgoState를 제공하지 않으며 속도 baseline을 폐기한다. stale·duplicate·out-of-order·future·invalid numeric은 각 계약 오류로 거부한다.
- 기존 ReadinessGate는 READY 이후 첫 invalid에서 같은 cycle에 INVALID→ABORT, 이후 ABORT를 유지한다. 자동 재초기화나 오래된 EgoState 재사용은 없다. 기존 brake_candidate는 throttle0/brake1/steer0이다.
- `src/autonomy/adapters/m2_fault_adapter.py`: 원본 수신 뒤 provider 전달 직전 GNSS packet 한 개를 제거하는 시험 전용 경계와 실제 적용 control 재조회만 추가했다. 원본 GNSS는 로그에 남는다.
- `scripts/run_m2_sensor_loss.py`: 기존 drive와 결과 저장/cleanup을 재사용한다. 기대한 ABORT 후에만 최대 100tick/5 simulation초 동안 고정 제동을 유지하며 GT로 물리 정지를 관찰한다. 이 구간에는 Localization/Controller를 호출하지 않는다.
- `scripts/run_m2_closed_loop.py`: 선택적 driver 인자와 기본 drive 호출 선택 두 줄만 변경했다. 일반 실행 기본값은 동일하다.
- `tests/test_m2_sensor_loss.py`: 주입·같은-cycle ABORT·적용 command·정지 timeout·GT 독립·evidence 불일치의 12개 오프라인 검증.
- Localization, 2D estimator, Controller, Route, 센서 설정 정의, 정상 주행 합격 기준 및 elapsed-time stop 기준은 변경하지 않았다.

## 2. 결과 전에 고정한 조건과 기준

[사전 계획](M2_C6_SENSOR_LOSS_PLAN_2026-09-21.md)의 SHA-256은 실행 전 audit/before.json에 저장됐다. 현재도 동일하다.

Town02 기존 약90m 거의 직선 Route,20km/h,offset0,GNSS+IMU,N0 no-noise,seed2042,20Hz/every-frame,2D estimator,capture=true. availability loss만 확인하기 위해 N1 noise를 추가하지 않았다.

첫 수집을 1로 세어 cycle101에서 GNSS 하나만 차단한다. 앞서 INITIALIZING1회/READY99회 및 fault 직전 실제 속도≥1m/s가 필요하다. 시점을 실행 결과에 맞춰 바꾸지 않았다. 같은 cycle 누락 검출/INVALID→ABORT, GT fallback0, 고정 제동, 5초 이내 GT speed≤0.2m/s 연속1초, 충돌0, 저장/최종 집계/cleanup/독립 복원/전용 서버 종료를 사전에 요구했다. sensor 정상 종점 정지를 이번 비정상 종료의 합격 기준으로 사용하지 않는다.

GNSS 센서 actor 고장이나 전송망 장애를 직접 재현한 것은 아니다. 실제 센서 packet의 provider 입력 availability loss 한 종류를 시험했다. stale·다른 fault 유형의 실제 시험은 추가하지 않았다.

## 3. 오프라인 회귀

| 범위 | 결과 | 실행 환경/로그 |
|---|---:|---|
| 신규 | 12/12 PASS | Windows Python, new-tests.log |
| Windows 전체 | 369/369 PASS | Python3.12, windows-tests.log |
| WSL 전체 | 369/369 PASS | Ubuntu22.04.5/Python3.10.12, wsl-tests.log |

로그 경로: `results/m2/m2c6-20260921-offline/`. 모두 exit0, collection과 실행 수 확인 후 실제 시험에 진입했다. 추가 실제 주행이나 결과 후 tuning은 없다.

## 4. 전용 세션 준비와 종료 (KST)

- 실행 전 CARLA process0/2000~2002 listener0, 관련 프로젝트 client0 확인.
- 기존 `scripts/start_m1_town02.ps1` canonical launcher 1회. PID25964,시작10:33:04.511257. executable/command/port owner는 audit/server-identity.json에 보존.
- 최초 독립 snapshot 10:34:25.218553: **Town10HD_Opt / async / null / rendered / actor0**. launcher 지도 인수를 실제 지도로 오인하지 않았다.
- 기존 SessionObserver의 `prepare_town02=True` 경로로 Town02 load 1회 후 독립 재조회. settings repair 없음.
- preflight 10:35:20.569115: **Town02 / async / null / rendered / actor0**. 기존 adapter가 주행용 sync/.05를 적용했다.
- 독립 post 10:35:46.841887: **Town02 / async / null / rendered / actor0**, settings/weather/spectator 원상 복원.
- 10:36:22.076069 정상 창 종료 요청,10:36:23.216321 종료 확인. launcher ExitCode0, process absent, RPC listener0. 이후 CARLA API에 다시 접속하지 않았다.

| 관측 | snapshot identifier | frame | elapsed_seconds | delta_seconds | platform_timestamp |
|---|---:|---:|---:|---:|---:|
| fresh | 9922414351470295640 | 13961 | 68.57676817849278 | 0.004146300256252289 | 16786463.1195446 |
| Town02 preflight | 6056023739184018708 | 24550 | 3.312648728489876 | 0.0033015012741088867 | 16786518.4869094 |
| independent post | 6056023739184018708 | 26330 | 15.367911238223314 | 0.002618197351694107 | 16786545.889669 |

snapshot identifier를 episode ID라고 부르지 않는다. 전체 관측 원본은 `results/m2/m2c6-20260921-audit/`에 있다. 과거 PID11004 원인 미확정 사건은 이번 정상 세션 성공으로 해결됐다고 표현하지 않는다.

## 5. 실제 전이와 물리 정지

| 항목 | 관측 |
|---|---|
| 실제 시험 | 1회, 자동 재시도0 |
| fault 이전 | INITIALIZING1회 → READY99회, actual SENSOR control99회 |
| 마지막 READY | frame25045, sensor speed5.796058417m/s / GT speed5.799130765m/s |
| 주입 | cycle101 / frame25046 / simulation10.485472418367863s |
| 주입 경계 | 실제 GNSS 수신(raw 보존) → delivered GNSS=None, IMU frame25046 유지 |
| 검출/전이 | MISSING_MEASUREMENT → INVALID,ABORT 같은 cycle |
| fault 후 | 유효 sensor EgoState 없음, GT fallback0, stale 재사용0 |
| safe command | throttle0 / brake1 / steer0, 물리 tick 후 applied readback25회 모두 일치 |
| 제동 관측 | 25tick / ABORT 후1.2500000186264515s |
| GT 정지 시작/끝 | 10.735472422093153 / 11.735472436994314s |
| GT 정지 유지 | 1.0000000149011612s,21samples,최종속도0m/s |
| trial terminal frame | 25071 |
| 충돌 | 0 |

GT는 고정 brake 유지 중 정지 관찰/평가에만 사용한다. GT 기반 경로 추종을 재개하거나 GT 값으로 안전 command를 조정하지 않는다. fault 이후 brake 관측 동안의 capture는 사전 계획대로 허용되며, **trial 종료 frame 이후** 추가 capture가 0이다.

## 6. Evidence와 판정의 의미

| 독립 집계 | bytes / count |
|---|---:|
| live final_capture_bytes/file_count | 33,537,084 / 73 |
| subsystem 누적 counter | 33,537,084 |
| completed-image ledger | 33,537,084 / 73 |
| inventory | 33,537,084 / 73 |
| 실제 PNG | 33,537,084 / 73 |

200MiB=209,715,200bytes 이내, final frame 포함, 종료 후 stray frame0. final drain 후 finalizer 및 저장된 ledger를 이용한 독립 재감사 모두 PASS. counter origin은 `LIVE_COMPLETED_IMAGE_COMMITS`다. C5 R3의 과거 NOT_RUN 표기를 바꾸지 않고 **C6에서 처음 실제 live counter PASS**를 기록한다.

- `result.json`, `run/result.json`: ABORTED, errors=[] 유지.
- `safety-assessment.json`: test_verdict PASS,18/18 checks, JSON round-trip 및 독립 final-capture audit PASS.
- 일반 정상 주행 evaluation.pass=false와 localization_gate.overall=false는 원본 그대로다. 의도된 누락/ABORT와 미완주를 정상 주행 PASS로 바꾸지 않는다. 기존 localization Gate의 `cleanup` 항목은 cleanup_ok/restoration_ok뿐 아니라 `capture_status==COMPLETED`를 요구하므로 여기서는 false다. 실제 lifecycle은 별도 cleanup.ok=true/restoration.ok=true/독립post로 확인한다.
- 부분 samples99개/control-cycles101개/safety-stop25개/raw-sensors252개/shadow126개 정상 JSONL parse. run.evaluation의 final speed는 fault 이전 정상 주행 마지막 값이며 실제 보호 정지 최종값은 `safety_stop.final_speed_mps=0`다.
- 차량 및 GNSS/IMU/RGB/collision sensor 삭제 성공, settings/weather/spectator 복원 PASS, post actors0.

## 7. 보존 및 현재 Git

`audit/final-preservation.json`: 실행 전 source/test/config85개 불변, 과거 보호 evidence2359개 불변, R3 evidence267개 불변, unrelated52개 불변. 새 run87파일 SHA-256 manifest를 저장했다. run/audit/server JSON24개 parse 및 JSONL 유효성을 확인했다.

branch main / HEAD `ba748a8e8690cc8ba05c4daf082f66b79b8831a4` 유지. 이번 변경과 증거는 미commit/미push, staging하지 않았다. 원본 PNG/log는 로컬 results에 보존한다. Notion 수정0.

## 8. 범위와 다음 행동

사용자가 C5 checkpoint 이후 M2 종료 범위를 좁혔다. 이전 추가 검증 후보 문서는 당시 제안으로 보존한다. 별도 M2 Ctrl+C는 NOT_RUN/optional(M1 실제 이력 + M2 정상 lifecycle 반복 + 이번 sensor ABORT lifecycle), N1 ±0.5m는 optional, curve는 제한된 M2 범위 밖이다. 추가 정상 live-counter 시험도 하지 않는다.

이번 한 종류의 N0 packet-drop 결과를 모든 센서 고장·heading noise·실차 안전 보장으로 일반화하지 않는다. M2 최종 완료 여부는 아직 선언하지 않는다.

**다음 작업 하나: C6 결과를 검토하고 현재 정의 범위에서 M2 최종 완료 여부를 결정한다.**
