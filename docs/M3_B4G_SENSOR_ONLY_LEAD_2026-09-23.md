# M3-B4G — sensor-only LeadVehicleObservation actual Shadow

**M3-B4G SENSOR-ONLY LEAD OBSERVATION SHADOW FAIL.**

Actual 1회, 8.000000119s와 관측 생성·종료 인프라는 성공했다. 하지만 최소 sensor-only nearest-gap 규칙이 한 frame에서 잘못된 bbox/혼합 Radar 지지를 선택해 gap 오차 3.832208m와 인접 변화 3.951513m를 만들었다. 사용자 사전 기준인 안정적 lead 선택 및 B4F 수준에서 크게 벗어나지 않는 gap을 충족했다고 주장하지 않는다. 새로운 숫자 합격 기준을 사후 추가하지 않았고, 자동 수정·재주행·FOLLOW 구현은 하지 않았다.

M2 COMPLETE, Town04 mild curve 1회 PASS, B4F PASS는 유지한다. Production gap/relative-speed estimators는 NOT_VERIFIED다.

## Checkpoint와 변경 범위

- B4F checkpoint: `f6165c7a4e5c9c57b65e793eb8dcf8366c0286d1`, `Record actual gap and relative-speed Shadow validation`; main push 완료, staged 0에서 B4G 시작.
- B4F 선별 11개: `scripts/run_m3_detector_shadow.py`, `src/autonomy/adapters/m3_detector_adapter.py`, `src/autonomy/m3_gap_velocity_shadow.py`, `tests/test_m3_gap_velocity_shadow.py`, B4F 보고서, `docs/evidence/m3b4f-20260923/` final-assessment/manifest, STATUS/NEXT_ACTIONS/DECISIONS/DEVELOPMENT_LOG의 B4F 부분만.
- B4G 새 모듈: `src/autonomy/m3_sensor_lead.py`, 별도 `m3_sensor_lead_evaluation.py`, `tests/test_m3_sensor_lead.py`.
- B4G 연결: `m3_detector_adapter.py`, `m3_detector_run.py`, `run_m3_detector_shadow.py`. 기존 Localization/Controller/Route/Behavior, sensor 설정, P10/median/association은 변경하지 않았다.
- B4G 변경과 결과는 미commit/미push. unrelated/raw/야간 기록 보존, Notion 미수정.

## 사전 고정 sensor-only 규칙

`VEHICLE + confidence >=0.10 + same-frame Radar + finite positive P10 clearance + forward route relevance`에서 최소 gap 선택. Gap 차이 1e-6m 이내는 수치 tie로 보고 confidence, support 수, frame-local detection index 순서로 결정한다. 1e-6m는 거리 선호 범위가 아니라 수치 동률 기준이다.

Route relevance는 기존 Route.project를 그대로 재사용한다. Ego의 짧은 control hint에 lead의 약30m 앞 위치를 가두지 않고 정적 route 전 구간을 검색한다. Sensor EgoState로 ego-local Radar 대표점을 프로젝트 좌표에 변환하고, ego보다 앞 progress/양의 forward x/차선 내 횡오차 및 route distance를 확인한다. 정적 Route 시작점의 map lane 폭은 4m(road12/lane-1)이며 half-width 2m를 사용했다. P10과 동일 순위의 공간 대표점을 사용하고 bbox 안 점을 새로 filtering하지 않는다. 범용 차선 인식/temporal tracker가 아니다.

모든 geometrically valid bbox points를 P10에, startup-eligible velocity만 median에 사용한다. Ambiguity는 버리지 않고 기록한다. 선택이 없고 측정이 정상일 때만 valid absence다. Camera failure, missing Radar, invalid association, stale measurement는 invalid다. 선택은 존재하지만 velocity-ineligible이면 exists/gap은 진단으로 남기되 observation stamp는 invalid이며 valid absence로 바꾸지 않는다.

## GT 경계와 시간

Selector는 `SensorLeadFrame`, sensor `EgoState`, 정적 Route/mount/body geometry만 받는다. GT actor ID/bbox/lead pose/velocity/gap 인자가 없으며 mapping 주입과 GT-source EgoState를 거부한다. Adapter는 association 값을 명시적 센서 타입으로 복사하고 같은 frame의 sensor EgoState history만 읽는다. GT 또는 latest EgoState fallback은 없다.

선택 결과를 `sensor-lead-observations.jsonl`에 먼저 저장한 다음 별도 evaluator가 읽어 GT IoU/gap/velocity를 평가한다. GT가 먼저 수집되어 존재하는 것과 selector에 입력되는 것을 구분한다. GT 안전 감독은 기존 역할 그대로이며 selector에는 feedback하지 않는다. Vehicle 제어는 기존 sensor EgoState cruise이며 새 observation으로 FOLLOW하지 않는다.

Shadow freshness 상한 3.2s는 기존 bounded Radar history 64frame×0.05s에 대응한다. **실제 FOLLOW에 승인된 제어 지연 기준이 아니다.** 이번 선택 시 실제 age는 0.05~0.10s(mean0.060127s)였다.

## 오프라인 검증

| 범위 | 결과 |
|---|---:|
| 신규 selector/evaluator/adapter 경계 | 15/15 PASS |
| B4F/B4E/gap/association/single-lead/startup/M3-A/scheduler 관련 | 267/267 PASS |
| Windows 전체 | 1011/1011 PASS, exit0 |
| WSL 전체 | 1011/1011 PASS, exit0 |

최초 신규14개 PASS 후 GT 접근을 막은 adapter whitelist 통합 검증 1개를 추가했다. 회귀 실패는 없었다. 검증 후 source/test/config hash는 actual 종료까지 불변이다. 실행 전 증거 JSON 생성용 임시 PowerShell→Python stdin 명령 1건의 SyntaxError는 CARLA 실행 전 기록 도구 오류였고 PowerShell JSON 저장으로 해결했다. production/test 실행 실패가 아니다.

## Actual 조건과 세션

- Run: `m3b4g-20260923-sensor-only-lead-01`.
- Town02 / ego·lead MKZ2020 / same lane / initial bumper gap 약29.997m / ego20·lead15km/h / ClearNoon / N0 seed2042.
- Front RGB/Radar 기존 설정, raw detector0.05, association0.10, RF-DETR Nano, synchronous20Hz, observation8s.
- Process/port0에서 canonical launcher 1회. 전용 PID19632, 시작 2026-09-23 13:38:05.986660 KST.
- 13:38:46.036637 fresh snapshot: Town10HD_Opt / async / null / rendered / actor0.
- 기존 경로로 Town02 명시 load1회; 13:38:48.706065 독립 snapshot Town02 / async / null / rendered / actor0.
- Preflight → prepare sync/0.05 → mount 실제 화면 확인 → warm-up → 관측 frame7135~7295, 8.000000119s → 의도적 정지.
- 13:39:22.828287 independent post: Town02 / async / null / rendered / actor0, settings/weather/spectator 복원 PASS.
- 13:40:03.024655 WM_CLOSE 정상 종료 요청, 13:40:03.849985 server exit0. 강제 종료 없음. 13:40:32.349244 Windows CARLA/Python/port0; WSL 프로젝트 client0. 이후 CARLA API 호출 없음.

## 관측 및 오차

| 항목 | 결과 |
|---|---:|
| Processed Camera / same-frame Radar / GT | 79 / 79 / 79 |
| Valid LeadVehicleObservation | 79 |
| Valid absence / invalid | 0 / 0 |
| GT visible / selected bbox positive overlap | 79 / 79 |
| Selected bbox IoU mean / min / max | 0.595989 / 0.092453 / 0.943495 |
| Supporting points min / mean / max | 3 / 9.936709 / 20 |
| Ambiguity frames | 79 |
| Frame-local candidate index 변화 | 72 |

Detection index는 매 frame의 배열 번호로 object ID가 아니다. 72번을 실제 물체 hopping 72회라고 해석하지 않는다. 다만 frame7289의 낮은 IoU bbox 선택과 gap 급변은 실제 선택 불안정 증거다. **79/79 overlap은 79/79 올바른 물체·거리 선택을 의미하지 않는다.**

| 센서 선택 결과 | bias | MAE | RMSE | P95 abs | max abs | max adjacent |
|---|---:|---:|---:|---:|---:|---:|
| P10 gap (m) | -0.026522 | 0.075827 | 0.432960 | 0.083021 | 3.832208 | 3.951513 |
| Eligible radial median (m/s) | 0.014178 | 0.033145 | 0.052917 | 0.104498 | 0.207109 | 1.348099 |

B4F GT-best-bbox gap MAE0.027558/RMSE0.033897/max0.114139m에 비해 이번 sensor-only gap의 최대오차/RMSE가 크게 악화했다. Relative speed는 기존 수준을 유지했다. 같은 B4G frame의 GT-best bbox oracle은 별도 평가 참고이며 센서 결과를 대체하지 않는다.

## 최초 원인 분석 — frame7289

| 항목 | 센서 선택 | 같은 frame 평가용 best-IoU |
|---|---:|---:|
| Candidate index | 10 | 1 |
| Confidence | 0.167716 | 0.310211 |
| GT IoU | 0.092453 | 0.809212 |
| Support count | 5 | 15 |
| P10 gap | 22.677373m | 26.526934m |
| GT bumper gap | 26.509581m | 26.509581m |
| Gap error | -3.832208m | +0.017353m |

선택 bbox의 clearance 점 5개는 약 `[19.689695, 57.481194, 27.579888, 27.158891, 27.351411]m`이다. 가장 가까운19.689695m 점 하나와 다음27.158891m 사이 P10 보간으로22.677373m가 된다. 이 후보가 nearest-gap rule로 우선되었다. 단순 route relevance는 이 혼합 지지를 배제하지 못했다.

가까운 점의 raw velocity=-5.192366m/s, far-tail=-5.205516m/s, 나머지3점은 약-1.0413m/s다. 주변 정적 surface 혼입과 일치하는 양상이지만 raw Radar에는 object identity가 없어 어느 실제 물체의 반사인지 확정하지 않는다. Median은3개의 lead-like velocity에 의해 상대속도 오차0.006802m/s를 유지했다. 최초 실패 계층은 sensor-only candidate selection/support relevance이며, 새 Controller/Localization 고장 증거는 없다.

## Safety / persistence / 원본

Runtime 원본 `RUNTIME_PASS_PENDING_SERVER_EXIT` 및 `COMPLETED_WINDOW`는 그대로 보존한다. 기계적 infrastructure checks20/20은 성공했으나 최종 sensor-selection 성능 verdict는 별도 `final-assessment.json`의 FAIL이다.

INITIALIZING1 / READY191 / unexpected INVALID0 / GT fallback0 / stale reuse0 / collision0. Sensor stop1.000000015s, GTstop1.050000016s, finalGTspeed0.000336836m/s. Stop/drain/cleanup/restoration PASS, owned actor 및 independent post actor0.

RGB/Radar222/222, raw RGB 저장22개 / live final=ledger=inventory=actual81,100,800bytes. Raw integrity·final-boundary·budget PASS, JSON parse PASS. 원run63개 파일 manifest 확보. B4F59개, B4D originalFAIL55개, correctedPASS57개 hash 불변; unrelated hash 불변. 결과를 본 뒤 실행 코드·threshold·P10·median 수정 없음.

## 근거와 다음 행동 하나

- 로컬 actual 원본: `results/m3/m3b4g-20260923-sensor-only-lead-01/`의 result, sensor-lead-observations/evaluation/summary, radar-camera-association, GT, independent-post, raw ledger/inventory.
- 로컬 분석/보존: `results/m3/m3b4g-20260923/`의 plan/source-before-run, 관련/전체 tests, selection-outlier, final-assessment, run-original-manifest, process-baseline/post.
- 서버 증거: `results/m3/m3b4g-20260923-sensor-only-lead-01-server/`.

**다음 행동: 저장된 frame7289의 혼합 Radar 지지를 허용한 sensor-only 후보 선택·route relevance의 최소 보완안을 검토한다.** FOLLOW closed-loop로 바로 넘어갈 준비는 아직 되지 않았다. 추가 actual/추정기 변경/tracker/새 milestone은 자동 시작하지 않는다.
