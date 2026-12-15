# M3 RGB-derived RED stop / GREEN restart — 2026-09-29

**M3 SIGNAL RGB-DERIVED RED STOP / GREEN RESTART — LIMITED ACTUAL PASS.**
Run `m3signal-20260929-control-01`, actual **1회만**, 추가/retry0. M2 COMPLETE, lead-vehicle LIMITED FIRST INTEGRATION COMPLETE 유지. 교차로 통과·앞차 결합·production 신호 주행 완료를 주장하지 않는다.

## 기준과 실행 범위

Known-good `m3signal-20260929-b2b-natural-01`의 source/config/manifest 및 실제 RED/GREEN 이미지를 확인하고 재사용했다. Windows Python3.12.14/CARLA0.9.16, canonical Default launcher(렌더러 override 없음; RHI UNVERIFIED/RECORD_ONLY), Town02 road15/lane1, 현재 대응 target34, ClearNoon/N0 seed2042, fixed_delta .05/no-catch-up, dynamic spectator-follow ON. NaturalSignalAdapter→M3FrontAdapter의 기존 callback/ingress/sole consumer/RawWriter/lifecycle, RGB1280×720 FOV90 mount(1.5,0,2), Radar/GNSS/IMU 설정 유지. SignalShadow/Recovery lifecycle 사용0. Freeze/state/time/reset setter0; 자연 주기만 사용.

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb`; 실제 source는 미커밋 변경을 포함하므로 HEAD만으로 재현하지 않는다. checks/source-manifest.json의194파일 및 route SHA256으로 고정했고 종료 후194/194 불변. 이전 natural run 원본 및 unrelated 파일 해시 불변. Commit/push/Notion0, staged0.

## 실제 변경

- `m3_signal_color.py`: 기존 offline classify 순수 함수를 그대로 분리해 offline/online 공용. `config/m3_signal_hsv_temporary.json` 고정.
- `m3_signal_control.py`: frame F RGB + frame F sensor-derived pose의 dynamic ROI/관측, 현재 앞범퍼 거리, freshness, distinct GREEN2, 기존 Behavior/Controller 연결.
- `m3_signal_control_adapter.py`: 기존 natural sole-consumer hook, early/precontrol consume, 정확히 등록한 신호 한 개의8m empty-road exclusion만 예외. 나머지 canonical route 검사·other signal/traffic/collision 보호 유지.
- `m3_signal_natural.py`: 기본값 유지 hook, 제어 시험에 한해 저장 stride/budget 옵션. 인식 ROI는 저장 상한으로 잘라내지 않음.
- `m1_adapter.py`: 기본 검사를 그대로 호출하는 override seam. `types.py`/`behavior.py`: `lead_enabled=False`에서만 명시적 None 허용. 기본값 True는 기존 의미/검사를 유지. Fake SENSOR absence를 만들지 않음.
- `run_m3_signal_control.py`, `tests/test_m3_signal_control.py` 추가. Controller/Localization/Route tracking 수식과 gain, STOP_SIGNAL 제동 수식 변경 없음.

## 고정 관측/제어 정책

S≥.5/V≥.3; hue RED[330,30] wrap, YELLOW[30.001,65], GREEN[65.001,170]; 최소1pixel 및 ROI비율.01. 색 지원이0개/여러개면 UNKNOWN. 원 natural policy 그대로이며 actual 결과로 재튜닝0.

Camera frame/time과 동일 pose frame/time을 보존. image-time 거리와 current sensor front-bumper 거리를 별도 필드로 저장하고 색상 timestamp를 현재시각으로 갱신하지 않음. Source lineage는 Front SENSOR→DERIVED observation. Produced/consumed monotonic과 simulation clock 분리. Freshness inclusive .25s는 기존 FOLLOW의 부동소수 경계 처리만 사용; 의미 있는6tick stale는 INVALID. 초기 준비/주기 대기는 hold이며 정상 RED정지가 아니다. Arming후 missing/stale/future/source/pose 위반은 brake/ABORT. 유효 ROI의 UNKNOWN은 기존 보수적 정지. GREEN2는 서로 다른 fresh image frame이어야 하며 중간 RED/YELLOW/UNKNOWN/invalid가 초기화한다.

GT label은 bracketed client-cached get_state 읽기만 evaluator에 저장하며 exact server 적용 시각 독립 입증은 아니다. GT pose/state/timing을 ROI/classifier/arming/명령에 넣지 않는다. GT는 기존 safety 및 실제 정지/거리 평가에 사용. 요청상한2m/s는 새 overspeed guard가 아님.

## Route/정지 경계 구분

기존9점 수집 route(끝이 정지선14m 전)는 보존. 같은 road15/lane1의 canonical s generator로 시험 route를 연장해 실제 JSON round-trip/runtime loader/full gate 검증. Route19.066435m, stop_world=(189.68159485,169.37458801,0), stop_s=11.71586352, 앞범퍼 offset2.43990183m. 시작 앞범퍼 여유19.563262m, STOP_SIGNAL buffer2m. 물리 route 종점 여유약.5m; 기존 endpoint limiter가 남은.25m에서0을 요청하므로 예상 종료여유약.75m. RED정지보다 종점제한이 먼저 개입하지 않도록 분리했고 GREEN후1m 공간 확보. 전구간201pose ROI projection 통과, 최대 crop12032bytes. 저장은5frame stride/16KiB crop, 제한된 full samples/events; 인식에는 full ROI 사용.

## Offline와 실제 영상 replay

신규 signal-control 핵심8tests 포함 관련260/260 PASS, 공유 route/M1경계52/52 PASS, 최종 연결16/16 PASS(집합 중복 있으므로 합산 고유test수로 주장하지 않음). 실제 constructor/RawWriter 첫 원본 수신 후 강제예외/FAIL persistence PASS. 첫 테스트 명령은 없는 `test_controller` module 지정으로 loader error1이 있었고 수정된 명령260PASS; 최초 로그도 보존.

저장 natural-01 실제1200frame 고정policy replay: ROI1200/1200 일치, RED920/Y61/G219, label1200/1200 일치. 과거 제외25transition도 모두 처리(RED10/GREEN10/YELLOW5,25/25). GT로 skip하지 않음. Replay는 정지 영상 기반 연결 검사이며 moving plant 재현이 아님. 별도 fake plant에서 신호정지/재출발/endpoint, GREENdistinct, stale/missing/future, 동일frame pose, 현재/image거리, evaluator불변, 명시적 lead disabled를 검증. 실제성능 근거와 구분한다.

## Actual timeline — simulation time

Fresh server PID16020 생성22:42:24 KST; 초기 독립 Town10HD_Opt async/null/rendered/actor0 확인 후 explicit Town02 load1회. Runner22:43:29.506~22:45:02.463 KST. Actor ego135/collision136/GNSS137/IMU138/RGB139/Radar140. Startup30과 settling20는 관측 성공과 분리.

| 단계 | control frame | sim time(s) | 근거 |
|---|---:|---:|---|
| 첫 전체 RGB 원본 |18211|27.369642321|BGRA3,686,400bytes 즉시 저장|
| 자연주기 대기 시작 |18241|28.869642343|강제 hold, 정상 RED정지 아님|
| RGB GREEN 이후 새 RED로 arming |18859|59.769642804|시작 여유19.563262m|
| RED 감속 예 |19060|69.819642954|target1.392991m/s, sensor1.740419m/s, 여유2.485106m|
| 정상 RED 정지 기준 충족 |19096|71.619642980|sensor/GT≤.2m/s 연속≥1s, endpoint이유 없음|
| GREEN 첫 source19503 소비 |19504|92.019643284|distinct1, 기존 UNKNOWN 보수정지로 확인 대기|
| GREEN 두 번째 source19504 소비 |19505|92.069643285|distinct2, 신호 제한 해제|
| 재이동≥1m 확인 |19533|93.469643306|sensor/GT 실제 이동1.001968m|
| 정상 endpoint hold 완료 |19566|95.119643331|ABORT0, final speed0|

총control1326 cycles/66.300000988simulation s,120s상한 이내. WAIT618/APPROACH237/RED_HOLD409/RESTART28/ENDPOINT34. EMERGENCY_STOP619 중618은 초기대기,1은 첫GREEN 확인대기이며 safety ABORT가 아니다. STOP_SIGNAL449/CRUISE258.

RED정지 인정 시 GT gap1.997587973m, sensor속도.000915527m/s, GT속도.000251302m/s. 인정 후 RED_HOLD20.400000304s, gap1.997511679~1.997587973m, 잔여 이동약.000076294m; 이 구간 GT speed는 이후0에도 도달했다. Criterion PASS를 일반 standstill품질 보장으로 확대하지 않는다.

GREEN해제→최종 sensor이동1.251861271m/GT1.251861271m. 전체최소/최종 GT 정지선여유.745649198m. Final sensor/GT속도0. 최대 sensor속도1.967167057/GT1.968425971m/s. 정상 RED정지·재출발·endpoint는 각각 독립 flag와 로그를 남겼으며 종료 finally brake를 성공판정에 사용하지 않았다.

## 수집/시각/시간/안전

RGB/Radar1356/1356 same-frame pairs, 누락/거절/중복0. 첫 startup frame은 pose INITIALIZING으로 UNKNOWN1이며 control arming전; 나머지1355 ROI in-bounds, RED1030/GREEN264/YELLOW61, 평가label1355/1355일치. Control 중 UNKNOWN0/INVALID0/ABORT0/stale reuse0/GTdecision fallback0/collision0. 이동중 ROI가 실제lamp를 따라감; RED_HOLD/GREEN재출발 대표전체원본 및 overlay 직접 열어 확인.

최대 source age .050000000745s(1tick), 최대 produced→consumed monotonic .063s. Tick1376(prepare20+startup30+control1326), 요청간격1375개 min/mean/max .062/.062500364/.063s, <50ms0. OS monotonic 해상도/스케줄링을 포함한 관측이며 tick duration0기록을 실제0latency 보장으로 해석하지 않음. Control 전환 UNKNOWN없음; GREEN첫확인만 Behavior에 UNKNOWN으로 보수매핑하며 raw색상은GREEN그대로.

첫 원본 `first-image/00018211.bgra`, SHA256 `760ae74931954cd2cac9da1b4ed3026ee24ff0fc3bbb21d5a29a1baad3680121`. 접근18860/REDhold19097/재출발19506/종점19534의 전체BGRA는 events에, ROI표시PNG는 visuals에 저장. 감속19070은 원ROI crop+제어로그 보존, 해당시점 전체이미지는 NOT_SAVED(사후복구/대체하지 않음). 예산 때문에 전체video를 저장하지 않음.

Raw inventory32개 모두 실제byte/hash검증PASS; 첫원본ledger=inventory=actual3,686,400bytes. 전체실행 evidence 약141.4MB(<200MiB), 마지막 크기/해시는 checks/evidence-manifest.json 참고. Pipeline FINISHED,2712received/enqueued/consumed, active/queue0, error0, drainPASS.

## 종료와 역사 보존

Own135~140 destroy/absencePASS, settings/weather/spectator복원PASS, 독립 post Town02 async/null/rendered vehicle/walker/sensor0. 정상 WM_CLOSE22:45:39.446KST, canonical supervisor22:45:41.141에서PID16020 **exit0**; ports2000–2002listener0, CARLAprocess0, 새CrashArtifact0, 강제종료0. 임시OS process handle exitcode는null이라 그값을0으로 채우지 않았고 launcher의 실제exit0을 사용했다.

원본 result의 PASS_PENDING_SERVER_EXIT를 overwrite하지 않고 checks/assessment.json에 서버종료 포함 최종PASS를 별도로 기록. 과거 Shadow/prepare/RGB/road15 FAIL은 전부 원본그대로이며 RenderThread/root cause는 여전히NOT_CONFIRMED. 이번PASS는 단일Town02낮시간 접근로의 제한된 첫 통합이며 교차로통과/다중신호/야간우천/반복seed/일반real-time/production성능은 미검증.

## 다음 행동 하나

**이번 제한된 RED stop/GREEN restart PASS 결과와 변경 범위를 사용자 검토 후 선별 checkpoint한다.** 현재는commit/push0, 추가actual0. 자동으로 교차로통과나lead결합을 진행하지 않는다.

## 원본 근거

- `results/m3/m3signal-20260929-control-01/result.json`, `control.jsonl`, `signal-frames.jsonl`, `front/shutdown.json`, `post.json`
- `results/m3/m3signal-20260929-control-01-checks/assessment.json`, `source-manifest.json`, `frozen-plan.json`, `route-roi-preflight.json`, `replay-summary.json`, regression logs, `final-os.json`
- `results/m3/m3signal-20260929-control-01-server/server-observation.json`


최종 Git/보존 확인: main HEAD ef35b7533a1157d5beb89fada2f5000e8d6258eb 불변, staged0, modified tracked12/untracked91. 기존1,753파일 대조에서 의도한 소스5개와 기록5개 외 변경0; 실행 source194개 불변. 실제run evidence331파일/141,403,819bytes(200MiB미만),32개 raw inventory hash/byte검사PASS. 원격변경/commit/push/Notion없음. checks/final-preservation.json 및 evidence-manifest.json 참조.
