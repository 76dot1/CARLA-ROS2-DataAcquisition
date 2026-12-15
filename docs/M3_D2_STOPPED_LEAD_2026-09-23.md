# M3-D2 stopped-lead actual response — 2026-09-23

**M3-D2 SENSOR-BASED STOPPED-LEAD RESPONSE FAIL.** Runtime terminal state는 **ABORTED**다. 실제 실행1회, 자동 재시도/튜닝/후속 기능 실행 없음. 기존 sustained FOLLOW PASS는 유지한다. Production car-following performance NOT_VERIFIED.

## Checkpoint / 기존 수식

Sustained FOLLOW 코드·테스트·경량 결과·문서11개를 `a079634a8a9b248522e2c05473a9ab8d825137fb` (`Record sustained sensor-based FOLLOW validation`)로 commit/push했다. raw/unrelated 제외, local main=origin/main 및 staged0 확인 후 D2를 시작했다.

기존 `behavior.decide()`는 sensor ego speed + estimated relative speed로 lead speed를 추정하고, room=max(0,gap−3), cap=min(room/1.5,sqrt(lead_speed²+4×room))을 사용한다. room=0이면 target0/stop_required가 되어 기존 Controller가 full brake를 적용한다. 따라서 stationary lead stop을 표현할 수 있는 구조다. gap>3에서는 아주 작은 양의 목표로 접근할 수 있으며 유한 시간 내 실제 정지는 이번 시험이 검증해야 할 부분이다.

Behavior/Controller/Localization/Route/stop rule, freshness0.25s, confidence0.10, support6, P10 gap, eligible velocity median은 변경하지 않았다.

## 고정 시나리오

- Run `m3d2-20260923-stopped-lead-01`; CARLA0.9.16/Town02/road12 lane−1/ego·lead MKZ2020/ClearNoon/N0 seed2042.
- Ego request20km/h, lead15km/h, initial requested gap10.0m, actual **9.997270922m**.
- Observation18.0s 계획. Lead는 window+7.0s까지15km/h, 이후 **1m/s²** 선형 감속, +11.166667s에 request0, 이후 정지 유지. 재출발 없음.
- 기존 lead constant-velocity scenario actuator의 요청값을 simulation clock으로만 변경한다. 0 요청 이후 constant velocity 해제/brake1. 실제 감속·정지는 별도 GT로 평가한다. GT gap/speed는 ego Behavior 입력에 전달하지 않는다.
- 감속 직전 sensor-only 연속 FOLLOW≥2초를 확인하는 precondition은 PASS였다(기존 진입+4.55s). 실패 시 시간 연기나 scenario repair 없이 중단하도록 했다.
- Plan의 상대 제동거리 비교 및 실제 map 연속성 preflight PASS. 계획값은 안전 보장/실차 기준이 아니다.
- 18초를 수용하도록 detector/association 기록 상한만128→256으로 늘렸다. Radar same-frame history64, raw budget200MiB, 알고리즘은 유지한다.

## 오프라인 및 변경 범위

신규 `m3_stopped_lead.py`는 고정 lead 시간표뿐이다. Adapter/runner에 scenario actuator 및 pre-finalization stop 평가를 추가했다. `m3_single_lead.py`에는18초와 고정5개 대표frame만 추가했다. `run_m3_detector_shadow.py`는 D2 고정조건 및 정상 FOLLOW 정지와 종료제동의 판정을 구분한다. `test_m3_stopped_lead.py`5개 추가.

신규·관련 **18/18**, M3 regression **669/669**, Windows 전체 **1067/1067 PASS**, 모두exit0. WSL 전체 unit suite는 재실행하지 않았으며 actual은 기존 WSL CUDA환경이었다. 최초 offline 실패 없음. 실제 실패 후 코드·설정 수정 없음.

## 실제 결과와 실패 경계

| 항목 | 결과 |
|---|---:|
| FIRST sensor FOLLOW | window+0.150s, frame3021 |
| 지속 FOLLOW 시작 | window+4.550s, frame3109 |
| FOLLOW / CRUISE cycles | 128 / 82 |
| Startup WAITING / invalid abort cycle | 3 / 1 |
| 마지막 정상 지속 FOLLOW | 122주기, 6.050000090s |
| 감속 구간 valid control cycles | 73 |
| Detector processed / valid lead records | 105 / 105 |
| Control VALID_LEAD records | 210 |
| ABORT | frame3231, sim17.145608772s, window+10.650000159s |
| ABORT reason | STALE_OR_FUTURE_LEAD_OBSERVATION (실제는 stale) |
| 사용된 관측 | frame3226, sim16.895608768s |
| ABORT age | **0.2500000037252903s** |
| 정상 control age | 0.050000001–0.200000003s |
| 감속 중 target range | 2.605646–4.795049m/s |
| 감속 시작→마지막 정상 ego GT speed | 4.422537→2.030642m/s |
| 감속 시작→마지막 정상 lead GT speed | 4.167485→0.623160m/s |
| ABORT 순간 ego / lead GT speed | 2.002419 / 0.562244m/s |
| Estimated gap range | 6.908469–14.050519m |
| GT gap range (정리정지 포함) | 6.285480–13.999729m |
| Final / minimum GT gap | **6.295465 / 6.285480m** |
| Collision / GT fallback / stale reuse | 0 / 0 / 0 |
| Localization INITIALIZING / READY / INVALID | 1 / 238 / 0 |
| Lead control freshness INVALID | **1** |

`types.Stamp.fresh()`의 비교는 `0 <= now−stamp <= max_age_s`다. 현재 simulation timestamp에서5frame 간격은0.2500000037252903s이고0.25s보다3.725ns 크다. 경계 초과 때문에 같은cycle target0/EMERGENCY_STOP 및 throttle0/brake1/steer0이 적용됐다. Future stamp는 아니다. 값을 완화하거나 결과를 PASS로 재해석하지 않았다.

Frame3228 detection도 최종 drain에 보존되어 있으나 ABORT 판단 시에는 소비되지 않았다. Frame3226 enqueue98.579077/end98.600131, frame3228 enqueue98.833093/end98.891938(monotonic seconds), 후자 inference58.739ms. Scheduler error/eviction/superseded0. 제어는3226관측을3227~3231까지 사용했고 freshness가 막았다. Frame3228의 publication completion-reference는3229로 기록되어 있다. Callback 전달·publication·control consumption 사이 정확한 지연 원인은 **미확정**이다. 단순히 float 오차만 고치면 해결된다고 결론내리지 않는다. 후속은 저장된 timing 자료의 읽기 전용 진단이며 이번에 수정하지 않았다.

## 정지의 원인 구분

계획한 lead request0(+11.166667s) 전에 ABORT됐다. 따라서 **원래 완만한 감속 프로파일에 의한 lead 완전 정지와 그 이후 FOLLOW 정지는 미검증**이다.

- ABORT 즉시 ego full brake 및 scenario lead 정리제동.
- Lead≤0.2m/s: frame3232, window+10.700s; exact GT0: frame3244, window+11.300s.
- Ego≤0.2m/s: frame3235, window+10.850s; exact GT0: frame3252, window+11.700s.
- Ego Sensor/GT stop hold 각 **1.000000015s PASS**, final speed0. 이는 **ABORT 안전정지**이며 정상 FOLLOW stop 성공으로 세지 않는다.
- 정상 FOLLOW response stop 평가의 sensor/egoGT/leadGT hold는 모두0/FAIL이다. 18초 관측 완료 및 후반 overlay3개는 중단으로 미확보했다. 확보된 overlay2개는 원본 보존.

## Lifecycle / evidence / Git

Fresh process/port0 → PID22468 시작 → explicit Town02 load → independent async/null/rendered/actor0 → prepare sync/0.05 → 1회 run → ABORT 정지 → close/independent Town02 async/null/rendered/actor0 → server exit0(20:48:39 KST). Settings/weather/spectator복원·owned actor absence PASS. 최종 process/port0 확인.

Raw22개/livefinal=ledger=inventory=actual **81,100,800bytes**; 전체60파일 **100,424,797bytes**, budget200MiB 이내. Detector/sensor drain/no-stray/hash PASS. Stop된sensor unsubscribe경고는 원console에 보존했다. Runtime `no_invalid=true`는 GNSS/IMU readiness에 대한 값이며 lead freshness INVALID1을 숨기지 않는다. 공용 evaluator의 stale FOLLOW NOT_RUN문구/일반 termination설명도 원본 보존하고 실제 runtimeABORTED·cycle별명령으로 해석한다.

Source150hash는 실행 전후 동일. Sustained63/firstFOLLOW63/correctedB4G63 hash 전부 불변. 이번 원본60파일 manifest와 별도 metrics/final-assessment를 저장했다. 원result는FAIL/ABORTED 그대로다. D2 새변경·결과는 미commit/미push, staged0, unrelated보존, Notion미수정.

근거: `results/m3/m3d2-20260923-stopped-lead-01/`의 result.json, run/evaluation.jsonl, scheduler-events.json, detections.jsonl, independent-post.json. 별도 `results/m3/m3d2-20260923-preparation/`의 plan.json, metrics.json, control-timeline.csv, final-assessment.json, run-manifest.json, 회귀로그. 서버 lifecycle은 같은run의 `-server/` 디렉터리.

## 결론 / 다음 하나

목표속도 감소와 실제 감속은 확인했으나 정상 stopped-lead response는 **FAIL/미완료**다. 안전 stale ABORT가 동작한 것과 stopped-lead test 실패를 분리한다. 기존 sustained FOLLOW와 M2 완료는 유지한다.

**Lead-vehicle 기능 전체의 M3 1차 완료 처리는 아직 불가.** 다음 기능 진행은 보류하고, 다음 행동 하나는 **저장된 frame3226–3231의 observation 전달·소비 시점과0.25초 freshness 경계 진단**이다. 자동 수정·재주행 없음.
