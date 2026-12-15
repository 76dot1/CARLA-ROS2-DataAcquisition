# M3-D sustained sensor-based FOLLOW — 2026-09-23

**M3-D SUSTAINED SENSOR-BASED FOLLOW PASS.** 실제 CARLA 실행은 정확히 1회다. 연속 FOLLOW 109주기에서 first-to-last simulation timestamp 기준 **5.400000080s**를 확보했다. 5초는 이번 통합 관찰 목표이며 production 성능 기준이 아니다.

Sensor-based FOLLOW의 M3 1차 통합 검증은 완료로 처리할 수 있다. **Production car-following performance = NOT_VERIFIED.** 여러 seed/반복 재현성은 M5 repeated evaluation으로 미룬다. 이번 결과는 앞차 정지 대응이나 모든 추종 조건을 검증한 것이 아니다. M2 COMPLETE 유지, M3 전체 완료 선언 없음.

## Checkpoint와 변경 범위

첫 M3-D 코드/테스트/경량 기록 12개를 `55aa52588380983f637e2435a0cd0156714ba627` (`Record first sensor-based FOLLOW closed-loop validation`)로 commit/push했다. local main=origin/main, staged 0 확인 후 진행했다. B4G corrected PASS와 original FAIL 기록을 보존했다.

이번 미커밋 변경은 `m3_single_lead.py`, `m3_detector_adapter.py`, `run_m3_detector_shadow.py`의 시나리오 gap/window 전달, 10초용 대표 캡처 시점, sustained 판정 및 `test_m3_sustained.py`에 한정된다. 8초/12m first-FOLLOW 기본값과 기존 Shadow 기본값은 유지했다. 10초 시험은 CRUISE 존재를 강제하지 않고 FOLLOW 진입 및 연속 5초를 판정한다.

Behavior/Controller/Localization/Route tracking, lookahead/gain, detector, P10 gap, eligible radial-velocity median, support≥6는 변경하지 않았다. stop allowance 3m, headway 1.5s, deceleration 2m/s², freshness 0.25s 유지. 신규 sustained 4 + 기존 FOLLOW 9 = **13/13 PASS**, Windows 전체 **1062/1062 PASS**, exit0. WSL 전체 unit suite는 이번에 재실행하지 않았다. 실제 client/inference는 기존 WSL CUDA 환경에서 실행했다.

## 사전에 고정한 조건과 PASS 의미

- Run: `m3d-20260923-follow-sustained-01`
- CARLA 0.9.16 / Town02 / road12 lane−1 / ego·lead MKZ2020 / ClearNoon / N0 seed2042.
- Ego request 20km/h, lead request 15km/h, requested bumper gap 10.0m (기존 tolerance ±0.5m).
- Observation 10.0 simulation seconds, synchronous20Hz, Camera20Hz/detector nominal10Hz.
- RF-DETR raw threshold0.05, association0.10, temporary support6/P10/median 유지.
- Minimum spawn gap 9.5m는 기존 transient6.123m/s, lead15km/h, latency0.25s, decel2m/s²로 계산한 planning allowance 약4.446m보다 크다. 이는 계획상 비교이며 실차 안전 보장이 아니다. Map 기반 경로 연속성 검사도 PASS했다.
- 실제 sensor-only FOLLOW, 연속 약5초 이상, stale/invalid 없음 또는 안전 처리, 무의미한 mode chatter 없음, target 변화와 실제 반응, collision0, 안전 간격 유지 및 lifecycle 정상. 결과 후 임계값/시나리오 변경이나 재시도 없음.

## 실제 결과

| 항목 | 측정값 |
|---|---:|
| Actual initial bumper gap | 9.997270922m |
| Observation duration | 10.000000149s |
| INITIALIZING / READY (전체 run) | 1 / 233 |
| Observation cycles | 200 |
| Startup waiting/brake / CRUISE / FOLLOW | 3 / 82 / 115 |
| Processed valid lead / absence / invalid | 99 / 0 / 0 |
| Control VALID_LEAD / startup WAITING | 197 / 3 |
| First FOLLOW entry | frame5786, sim6.008595161s (window+0.150000002s) |
| Sustained FOLLOW entry | frame5874, sim10.408595227s (window+4.550000068s) |
| Sustained FOLLOW last | frame5982, sim15.808595307s |
| Sustained FOLLOW cycles / first-to-last duration | 109 / 5.400000080s |
| CRUISE↔FOLLOW transitions | 2; sustained block 내0 |
| Estimated gap (control observations) | 9.643770–14.050519m |
| GT gap (observation window) | 9.615986–13.999729m |
| Minimum GT gap (정지 포함 전체 run) | 9.586025890m |
| Final GT gap | 9.588026339m |
| Estimated relative speed | −1.524766–4.165556m/s |
| Target speed (startup WAITING 제외) | 4.429180–5.555556m/s |
| Target speed (FOLLOW) | 4.429180–5.500183m/s |
| Actual ego speed (window) | 0–5.722082m/s |
| Actual lead speed (window) | 0–4.167503m/s |
| Actual ego speed (sustained FOLLOW) | 3.583429–5.722082m/s |
| Ego−target range (sustained FOLLOW) | −1.409238–+0.385142m/s |
| Control observation age | 0.050000001–0.150000002s (<0.25s) |
| Stale / unexpected INVALID / GT fallback / collision | 0 / 0 / 0 / 0 |
| Sensor / GT stop hold | 1.000000015 / 1.050000016s |
| Final GT speed | 0m/s |

연속 시간은 sample 수×0.05로 대체하지 않았다. 109주기 command exposure는 약5.45초지만 실제 관측 first-to-last는5.40초다.

Mode 순서는 startup WAITING3 → FOLLOW6 → CRUISE82 → FOLLOW109다. 초반 lead가 출발하고 ego가 가속하기 전 gap이 커져 frame5792에서 estimated gap11.589m로 CRUISE가 됐다. 다시 접근하면서 frame5874의 gap11.250m에서 FOLLOW로 들어갔다. 기존 진입 경계 약11.333m와 일치하며 반복 chatter가 아니다. WAITING→FOLLOW까지 포함하면 state 변화는3회다.

Sustained 진입 시 target5.500183m/s/ego5.111156m/s에서 마지막 target4.429180m/s/ego4.287874m/s로 바뀌었다. Frame5884에는 target5.060442m/s, ego5.222296m/s, throttle0/brake0.108039가 실제 적용됐다. 즉 sensor 관측에 따른 목표와 차량 반응이 모두 있다. 다만 sustained 구간 최대 undershoot1.409238m/s가 관측되어 정밀한 속도 추종이나 장기 안정성을 주장하지 않는다. Startup 정지 상태를 포함한 전체 FOLLOW의 큰 음의 속도 오차와 이 값을 구분한다.

Same-frame evaluator: selected GT overlap99/99, support14–46점. Gap bias/MAE0.019357m, RMSE0.020701m, P950.032346m, max0.050791m. Relative-speed MAE0.028051m/s, P950.120467m/s, max0.218543m/s. GT는 평가·기존 안전 감독에만 사용하고 Behavior의 lead 입력은 sensor-only다. Signal perception은 이번 시나리오에서 비활성이다.

## 세션·저장·정리

Process/port0 → 전용 PID24656(15:36:17 KST) → fresh snapshot → explicit Town02 load → independent Town02 async/null/rendered/actor0(15:36:55) → prepare sync/0.05 → run → close → independent Town02 async/null/rendered/actor0(15:37:30) → 정상 서버 종료 exit0(15:38:09). 최종 CARLA process0/port2000–2002 listener0.

Runtime23/23 checks PASS. RGB/Radar264/264, detector processed99. Raw22개, live final counter=ledger=inventory=actual **81,100,800bytes**; 전체 run63파일 **104,280,619bytes**, 200MiB 이내. Final drain, hash, no-stray, owned actor exact-ID absence, settings/weather/spectator 복원 PASS. 정상 관측 종료 후 안전 정지이며 Route completion으로 기록하지 않는다.

Stop된 sensor를 다시 unsubscribe했다는 경고4개는 원본 console에 보존했다. 최종 callback active0/drain 및 actor absence 검증은 PASS다. 공용 evaluator의 고정 `follow_control=NOT_IMPLEMENTED / NOT_RUN` 문구는 이번 실제 모드와 불일치한다. 원본은 고치지 않았으며 `result.condition.follow_control=true` 및 cycle별 `follow`/실제 applied command, 별도 assessment가 실행 증거다.

첫 FOLLOW63파일, original B4G63파일, corrected B4G63파일 hash 전부 불변. 실행 직전 저장한 source/test/config108파일 hash도 실행 후 일치했다.

## 근거와 한계

로컬 evidence: `results/m3/m3d-20260923-follow-sustained-01/`의 result.json, run/evaluation.jsonl, control-cycles.jsonl, sensor-lead-observations.jsonl, independent-post.json 및 overlays/00005981.png. 별도 분석: `results/m3/m3d-sustained-20260923-preparation/`의 plan.json, metrics.json, control-timeline.csv, final-assessment.json, run-manifest.json, scenario-tests-final.log, regression-final.log. 원본 runtime는 `RUNTIME_PASS_PENDING_SERVER_EXIT`, 서버 종료 후 별도 final assessment에서 최종 PASS로 확인했다.

새 시나리오 코드/테스트와 이번 결과는 미commit/미push이며 Notion 수정 없음. 실제 추가 run 없음.

다음 기능 하나: **센서 기반 앞차 정지 대응**의 최소 검증 범위를 검토한다. 이번 주행 끝의 시나리오 종료 정지는 lead-stop Behavior 검증을 대신하지 않는다. 구현/실행은 후속 승인 후 진행한다.
