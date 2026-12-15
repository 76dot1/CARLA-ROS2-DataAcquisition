# M3-D first sensor-based FOLLOW closed-loop — 2026-09-23

**M3-D FIRST SENSOR-BASED FOLLOW CLOSED-LOOP PASS.**

정확히 실제1회. M2 COMPLETE 및 B4G original FAIL/corrected PASS 이력 유지. Production car-following 검증 완료가 아니며 추가 실행/튜닝/Perception heuristic/Notion 없음.

## Checkpoint

Corrected B4G 관련10파일을 `e2cbbd70ee331d274796d8b5ed5658fbd3773332` (`Record corrected sensor-only lead Shadow validation`)로 commit/push. Local main=origin/main,staged0 확인. Source2/tests1/report1/경량summary+manifest2/상태4 포함. Raw/unrelated/B3B5 부분은 제외. Original B4G actual FAIL과 corrected PASS, temporary support6/production NOT_VERIFIED 보존.

## 기존 규칙과 최소 연결

기존 `behavior.decide`/BehaviorConfig 그대로: cruise20km/h, standstill3m, headway1.5s, deceleration2m/s². Lead speed=max(0,ego sensor speed+relative_speed), room=max(0,gap−3), cap=min(room/1.5,sqrt(lead_speed²+4room)). Cruise보다 cap이 작으면 FOLLOW. 20km/h 진입gap≈11.333m.

새 `m3_follow.py`는 sensor-derived EgoState와 typed LeadSelection으로 legacy WorldState→기존 decide→MotionTarget→기존 Controller를 연결한다. Route projection/lookahead4+.3speed/endpoint cap 재사용. 기존 M3-A의 명시적 ObservationTimingPolicy 사용; 이번 범위에 signal Perception이 없어 신호 없음은 카메라 인식으로 위장하지 않고 scenario-disabled 입력으로 기록한다. `assemble_world`의 signal sensor coverage를 가짜로 만들지 않는다.

GT lead ID/gap/bbox/velocity가 selector/Behavior/Controller 입력에 없음. Same-frame sensor EgoState와 RGB/Radar observation lineage 유지. 명령을 먼저 기록·적용한 후 evaluator가GT를 읽는다. 기존 충돌/경로 안전감독은 별도 유지한다. GT stop은 평가·종료 확인 전용.

Timing: B4G publication maxage≈0.10s + detector0.10s + control0.05s = temporary0.25s. 기존 Behavior maxage0.5s보다 엄격한 입력 경계. 측정 timestamp 재라벨링 없이 같은 observation을 재사용. 첫 관측 전0.25s 이내 WAITING은 brake1; 이후missing/stale/invalid는 validabsence로바꾸지않고 latched ABORT+safe brake+intentional stop. 실제 stale0이며 이 분기는 offline 검증이다.

12m GT gap guard는 기존 Shadow의 무조건cruise용으로 FOLLOW진입11.333m를원천차단하므로 FOLLOW모드에서만 제외. 새임의숫자guard로교체하지않음. 초기gap12m로 scenario만변경하고 ego20/lead15/8초유지. 기존정지여유3m+보수적속도envelope6.123m/s에서0.25초closing+2m/s² 상대감속거리 합계는초기min11.5m보다작음. 이는계획검토이지제동성능보장이아님.

## 변경 및 offline 검증

- New: src/autonomy/m3_follow.py, tests/test_m3_follow.py.
- Integration: src/autonomy/adapters/m3_detector_adapter.py, src/autonomy/m3_detector_run.py, scripts/run_m3_detector_shadow.py.
- Follow모드 플래그,12m spawn조건,latest typed selection,readiness→Behavior single Controller.step,cycle로그,GT평가를연결했다. 기존Shadow모드는보존.
- 신규9/9 PASS: freshlead→FOLLOW, absence→CRUISE, stale/invalid safe latch, GT거부, gap/relative 전달, originalstamp 재사용, startupwait, 기등록Behavior/Controller출력, runner명령적용-before-GT.
- Windows 전체1058/1058 PASS(exit0), 최초8/1057 PASS 후 runner 통합test1개 추가로9/1058. 테스트실패없음. 이번 WSL전체suite는재실행하지않음; actual은기존WSL CUDA환경에서실행.

## Actual 조건과 lifecycle

Run `m3d-20260923-follow-01`, Town02 road12/lane−1, ego/lead MKZ2020, requestedgap12m/actual11.997271m, ego cruise20/lead15km/h, N0/seed2042/ClearNoon. RGB20Hz,nominal detector10Hz,control20Hz,association0.10/raw0.05, P10/eligiblemedian/support6 그대로.

Fresh process/port0→기존launcher PID10868 15:08:08KST→freshasync→explicitTown02 load1회→independentbaseline15:08:47 Town02/async/null/rendered/actor0→prepare/mountimage검토→8.000000119s→intentional stop→drain/close→independentpost15:09:21 동일baseline→WM_CLOSE 정상serverexit0 15:10:16→process/port0. 추가run0.

## 관측과 실제 제어

| 항목 | 값 |
|---|---|
| INITIALIZING / READY | 1 / 193 cycles |
| Active window | 160 control cycles / 8.000000119s |
| Waiting brake / CRUISE / FOLLOW | 3 / 120 / 37 cycles |
| 첫 유효 관측 | frame6032, elapsed0.150000002s |
| CRUISE→FOLLOW | frame6152, simulation12.189898267s, window elapsed6.150000092s |
| FOLLOW 유지 | 37cycles 약1.85s (첫~마지막 sample간1.80s) |
| Processed Camera/Radar/GT | 79/79/79 |
| Valid observations / absence / invalid | 79/0/0 |
| Control 유효lead / 전체window | 157/160=98.125%; 나머지3은초기관측대기 |
| 최초관측후 유효율 | 157/157=100% |
| 실제 control age | 0.050000001~0.150000002s |
| Sensor estimated gap | 10.371568~16.057390m |
| GT gap (active window) | 10.343772~15.999596m |
| GT gap (정지 포함 최소 / 마지막) | 10.209499 / 10.212362m |
| Estimated relative speed | −1.877327~+4.165682m/s (target−ego) |
| Cruise request / 마지막 FOLLOW target | 5.555556 / 4.914378m/s |
| FOLLOW target 범위 | 4.914378~5.549950m/s |
| Ego GT speed 전체관측범위 | 0~6.047990m/s |
| FOLLOW 시작 / 종료직전 ego GT speed | 5.160781 / 4.419796m/s |
| FOLLOW ego GT speed 범위 | 3.565289~5.745459m/s |
| Collision / unexpectedINVALID / GTfallback / stale reuse | 0/0/0/0 |
| Sensor / GT stop duration | 1.000000015 / 1.000000015s |
| Final GT speed | 0m/s |

Frame6156부터target감소에따라 실제brake명령이발생하고6159~6165사이GTspeed5.666→5.087m/s로감속했다. 이후6169에서3.565m/s undershoot 및throttle회복이관측됐다. 이를안정적인장기추종성능으로과장하지않는다. Run도중gain/threshold변경없음.

Same-frame 관측평가: gapMAE0.021182/RMSE0.023024/P950.035309/max0.057795m; relativeMAE0.045458/P950.147250/max0.226338m/s. GT overlap79/79,minimumselectedsupport17. 이번근거리시나리오에서의성공이지모든차량/거리/가림검증이아님.

## Evidence와 원본 의미

Runtime22/22 checks PASS. RGB/Radar224/224; raw22개/livefinal=ledger=inventory=actual81,100,800bytes,200MiB이내. Drain/hash/final boundary/no-stray/cleanup/settings-weather-spectator복원PASS. Independent actor0. Original B4G63/correctedB4G63 hash불변. 실행전 source/test/config hash불변.

주의: 공용 `sensor-lead-summary.json` evaluator에이전고정문구 `follow_control=NOT_IMPLEMENTED / NOT_RUN`이남아있다. 이번actual의사실과불일치하는metadata이며원본은수정하지않았다. `result.condition.follow_control=true`, cycle별FOLLOW/MotionTarget/appliedcommand, 별도final-assessment가이번실행판정근거다. 다음문서/metadata정리에서분리할사항이다.

로컬근거: results/m3/m3d-20260923-follow-01/{result.json,run/control-cycles.jsonl,run/evaluation.jsonl,sensor-lead-observations.jsonl,independent-post.json}, results/m3/m3d-20260923-preparation/{plan.json,metrics.json,final-assessment.json,control-timeline.csv,run-manifest.json,new-final-tests.log,regression-final.log}. Derived timeline은INITIALIZING/STOPPING에서Behavior MotionTarget이생성되지않았음을null/NOT_USED로보존하고새값을만들지않는다.

대표실제프레임: results/m3/m3d-20260923-follow-01/overlays/00006187.png (FOLLOW구간). 발표용판단은같은run의cycle수치와연결하며그림만으로GT입력/추종을주장하지않음.

## 판정과 다음 행동 하나

**First integration PASS**, production car-following / 장기안정성/반복성 NOT_VERIFIED. FOLLOW가37주기만관측됐으므로향후지속구간·반복검증은필요하지만이번결과만으로gain튜닝을자동시작하지않는다.

다음 행동 하나: 기존gain을유지한FOLLOW 지속·반복검증의최소범위를결정한다. 이번M3-D코드·결과는미commit/미push,Notion미수정.
