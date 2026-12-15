# B2B-based natural-cycle signal RGB — 2026-09-29

Run **`m3signal-20260929-b2b-natural-01`**, fresh actual **1회**, stationary only. 차량 주행/RED stop/GREEN restart/두 번째 actual 없음. M2 COMPLETE 및 lead-vehicle LIMITED FIRST INTEGRATION COMPLETE 유지.

| 판정 | 결과와 범위 |
|---|---|
| B2B-based signal-scene RGB acquisition | **PASS** — 정상 관측1200/1200, 60.000000894 simulation s |
| Natural-cycle color data collection | **PASS** — RED920/YELLOW61/GREEN219, 신호 setter0 |
| Signal ROI | **PASS** — 관측1200/1200 in-bounds, 대표 실제 lamp와 시각 정렬 확인 |
| Temporary HSV policy | **PASS, 같은 run 시간 분할만** — calibration587/587, holdout588/588 기록 label 일치 |
| Lifecycle/cleanup | **PASS** — owned absence, 복원, post actor0, server exit0, ports0 |

색상 label은 frame F의 snapshot 앞뒤를 확인한 CARLA client-cached `get_state` 읽기다. 서버 내부 state 적용 시각을 독립 입증하지 않았으므로 **exact same-frame server GT**라고 주장하지 않는다. 이전 신호 crash/hang의 exact root cause는 NOT_CONFIRMED다.

## 기준 원본 확인과 구현 경계

직전 `m3rgb-20260929-empty-road-positive-01`의 result/assessment/source manifest184개/config/launcher, 첫 원본 `00015786.bgra`와 preview를 직접 확인했다. 관측200/200·총230/230·10.000000149s·exit0 일치, 전체 전방 도로 장면 정상. 성공 당시 실행 명령·source/config 및 evidence hash를 새 checks/known-good-manifest.json에 고정했다. 기존 파일을 덮어쓰지 않았다.

실제 경로: **NaturalSignalAdapter → EmptyRoadRgbAdapter → M3FrontAdapter → M2ControlAdapter**. 기존 prepare/tick/camera+Radar spawn/listen/callback/ingress/collector/RawWriter/drain/close를 그대로 상속한다. SignalShadowAdapter/SignalRecoveryAdapter lifecycle 사용 없음. 공용 M1/M2 기존 파일 수정0. 새 파일은 `m3_signal_natural.py`, `run_m3_signal_natural.py`, `test_m3_signal_natural.py`, 종료 후 오프라인 utility `analyze_m3_signal_natural.py`다.

기존 sole consumer의 validated immutable packet을 받는 hook만 추가했다. callback은 바꾸지 않았다. 첫 raw는 inherited hook에서 즉시 저장하고, 이후 immutable payload 참조를 max8 packet queue로 전달한다. 새 observer가 ingress 데이터를 먼저 가져가지 않는다. Main runner는 same-frame sensor EgoState/label을 보존한64frame metadata와 연결하고 준비된 packet만 drain한다. image wait로 유일 tick을 막지 않는다. HSV는 actual 종료 후 수행한다. 센서 listener 중복 등록/두 번째 RGB 없음.

유지: Windows `D:/CARLA/client-check/Scripts/python.exe`3.12.14, CARLA client/server0.9.16, canonical launcher Default, Low/window1280×720/nosound/NoSplash/port2000, renderer override0. 실제 RHI는 UNVERIFIED/RECORD_ONLY. RGB1280×720/FOV90/mount(1.5,0,2)/sensor_tick0/lens_k0/kcube0, Radar 기존range60/FOV30×10/1500pps/mount 유지. GNSS/IMU N0 seed2042, dt.05, no-catch-up TickPacer, **직전 성공 경로의 dynamic spectator-follow ON** 유지. 단위 tick 주체 runner1개.

변경: road12 empty-road에서 **기존 corrected road15/lane1 정적 입력**으로 변경; 관측200→1200; read-only target/group/state observer 및 sensor-pose ROI/pixel 저장 추가. 신호 생성/새 접근로 탐색/teleport/재장착 없음. 공용 안전 검사를 비활성화하지 않고 매 tick 예상 밖 vehicle/walker 및 다른 relevant signal을 별도 확인했다.

## 실행 전 고정과 검증

Target: `results/m3/m3signal-20260929-road15-rgb-02-checks/offline/corrected-target.json`, SHA256 `ba464ef9f7b83a1002f403e23e9614b33d9984456fbbaf6e8dbb9cc4678159b3`. local installed carla.Map에서 JSON→동일 full validator9/9→실제 constructor 경계 PASS, Client/RPC0. Runtime은 실제 map 전체 stop waypoints로 재검사하고 road/lane/stop position/s/lamp geometry가 일치하는 정확히1개 신호를 새로 대응시켰다. ID34는 결과이며 과거ID를 가정해 찾지 않았다.

Actual 전 신규 natural4 + 기존 positive4 =8/8; 관련 전체227/227 PASS. 지연 RGB 원 frame/label 유지, 누락label UNLABELED, 잘못된 ROI를 absence/GREEN으로 취급하지 않음, 실제 bridge/consumer/writer의 첫 원본 후 강제예외→FAIL JSON 보존, inherited capture 경로 및 mutation 금지검사 포함. 전체 Windows/WSL suite 미실행. 종료 후 분석 split/색상 ambiguity 핵심2/2 추가 확인.

Source manifest187개 실행 전 고정, 종료 후187/187불변. HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb` + 미커밋 새 코드, commit/push0. 오프라인 analysis utility는 actual 후 추가했으므로 actual manifest에 포함됐다고 쓰지 않는다.

## 고정 저장·분할 정책

First raw1 + 기존 B2B selected22 + observation120tick마다 full10 + 각 색상 구간6번째 frame 대표 최대색당1(총3) = full raw 최대36장. ROI는 frame당 최대4096bytes, 초과/화면밖/pose누락을 명시하고 full RGB 성공과 분리한다. 기존 metadata24MiB, observer8MiB, sensor/log16MiB, preview8MiB allowance 포함 사전상한 **196,468,736bytes <200MiB**. 원본 sample 주기는 결과를 보고 변경하지 않았다.

분할: 연속 동일 label 구간마다 첫5ticks transition 제외 → 나머지 앞 floor(n/2) calibration/뒤 holdout. 누락 frame은 새 segment, UNLABELED 제외. Hue bands RED330→30(순환), YELLOW30.001→65, GREEN65.001→170; saturation/value 각각 .3/.5/.7의9조합만 calibration에서 비교. 최소1pixel 및 ROI1% support, 다색지원/지원없음 UNKNOWN. Calibration balanced accuracy 최대, 동률은 사전열거순서; holdout1회 평가/재조정0. 각색cal/hold10개 이상 필요 조건도 사전 고정했다.

## Actual timeline / 원본

- 실행 직전 CARLAprocess0/ports0. 새PID11808, UTC생성2026-09-29T13:06:48.5346601Z. 처음Town10HD_Opt 확인 후 Town02 explicit load1; async/null/rendered/actor0.
- Runner22:07:54.987723→22:09:20.261277 KST, exit0. Registered signal34/group[34,35,36], 각frozen=false, green10/yellow3/red2s 읽기. freeze/state/timing/reset setter **0**; 종료에도 신호 setter0. 자연 state 변화는 복원실패가 아니다.
- Ego135/collision136/GNSS137/IMU138/RGB139/Radar140. Base settling20, sensor startup30, observation1200 완료.
- RGB first18845/time31.29313573613763; last20074/time92.74313665181398. Startup18845–18874, observation18875–20074. 관측 시작 boundary32.74313575774431→92.74313665181398 = **60.00000089406967s**.
- RGB callbacks1230/valid1230, Radar1230, paired1230, 관측RGB1200/1200. Missing/gap/rejected/duplicate0, workererror0. 첫 startup frame INITIALIZING이라 ROI없음1, 하지만 원본은 저장. 전체in-bounds1229; 관측in-bounds1200/1200.
- Request interval62/62.5/63ms(min/mean/max), <50ms0. Fixed simulation.05와 wall-clock 간격을 구분한다.
- 첫 원본 `first-image/00018845.bgra`, 3,686,400bytes, SHA256 `548867d853a108febc907eabe80fad9fac3a15d30cfdd187071b41c6781401ae`. 첫preview 정상 road15 전방 장면 직접 확인.
- raw inventory: first1/3,686,400bytes + inherited22/81,100,800 + sample13/47,923,200, 모두 actual size/hash 일치. 1230장 전체 full raw 저장 아님. ROI1229장의 원 무손실BGRA와 전체 metadata 보존.
- Analysis preview 포함 실제 evidence **149,898,874bytes**, 200MiB 이내(최종 assessment는 별도 checks).

## 자연 주기 / 시각 검토 / HSV 결과

| label | frame 구간 | frame 수 |
|---|---|---:|
| RED |18875–19149|275|
| GREEN |19150–19349|200|
| YELLOW |19350–19410|61|
| RED |19411–20055|645|
| GREEN |20056–20074|19|

관측 합계 RED920/YELLOW61/GREEN219, UNLABELED0. Startup RED30을 포함한 runner총합RED950과 혼동하지 않는다. Transition25 제외, calibration587/holdout588.

Sensor GNSS/IMU pose에서 ROI **[694,333,702,363] (8×30)**. GT pose로 위치 보정 없음. 대표 full/crop: RED18994/YELLOW19354/GREEN19155. Overlay는 실제 신호 lamp 외곽과 정렬되며 crop에서 위 RED, 가운데 YELLOW, 아래 GREEN 점등을 직접 확인했다. 처음 이미지 및 `analysis/*-overlay.png`, `*-crop.png`, 확대 `*-crop6x.png`는 원본 derivative임을 구분한다.

Calibration만으로 임시 **S≥0.5,V≥0.3** 선택. S.3 조합은 Y/G에서 다색지원 UNKNOWN이 많았으며 calibration에서 제외된 선택안이다. Holdout 결과를 보고 threshold를 다시 조정하지 않았다.

| 색상 | calibration 일치/자료 | holdout 일치/자료 |
|---|---:|---:|
| RED |455/455|455/455|
| YELLOW |28/28|28/28|
| GREEN |104/104|105/105|
| 전체 |587/587|588/588|

모두 기록된 snapshot-bracketed 평가 label에 대한 일치다. **같은 run/고정장면 시간 분할**, 독립 장면·독립 run generalization 아님. 특히 transition25는 분류율 분모에서 제외했다. Frozen hue/support와 선택된 S/V는 **temporary**, production calibration은 NOT_VERIFIED다.

## Lifecycle / 역사 / 다음 결정

Collision0/crash0/timeout0/새crashartifact0. 기존 sensor stop/seal/drain PASS; 2460packets consumed, accepted_late1 final-boundary 안 처리, pending/active0. Owned actors135–140 destroy true, absence PASS. World settings/weather/spectator 복원PASS, independent Town02/async/null/rendered/vehicle-walker-sensor actor0. 신호 상태 자체는 자연 주기이므로 복원대상 아님.

PID/경로/UTC생성시각을 원본과 대조 후22:10:09.118530 KST 실제 UnrealWindow에 WM_CLOSE1회. Launcher22:10:10.5335146에 **exit0** 확인, ports2000–2002 released. 강제종료0, 다른 프로세스 종료0. Runner 원본 `COLLECTION_PASS_PENDING_SERVER_EXIT_AND_IMAGE_REVIEW`는 보존하고 최종분리판정은 checks/final-assessment.json에 기록했다.

과거 empty-road PASS 및 Shadow/prepare/road15 모든FAIL/운영체제 종료 이력 불변. 이번 성공으로 과거 freeze/renderer/spectator 원인을 확정하지 않는다. 여러 변수가 과거실패대비 달라졌으므로 인과결론 불가.

다음 행동1개: **이 B2B 기반 수집과 임시 HSV를 TrafficSignalObservation에 연결하는 최소 RED stop/GREEN restart 준비 범위를 검토한다.** Actual closed-loop, 이동 중 ROI/신호상태 전환 제어, production/다중교차로/날씨강건성은 아직 NOT_VERIFIED. 이번 승인 actual1회 소진, 추가 실행/commit/push/Notion 없음.

근거 root: `results/m3/m3signal-20260929-b2b-natural-01{,-checks,-server}`. Frozen plan/source manifest/known-good manifest/offline tests/runtime target/frames/result/server receipts/analysis assessment/final assessment를 보존한다. CHATGPT_HANDOFF는 본 상세기록을 최상단에 포함하고 과거 next-action을 현재 승인으로 재사용하지 않는다.
