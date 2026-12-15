# M3 combined lead + signal — first actual FAIL / 2026-09-29

## 판정과 범위

`m3combined-20260929-lead-signal-01 = FAIL — integration runner actuator API binding defect`.
이번 actual/server session **1회**, 재시도0, 실패 후 기능 수정0, commit/push/Notion0. M2 COMPLETE, 앞차 LIMITED FIRST INTEGRATION COMPLETE, 단일신호 LIMITED ACTUAL PASS는 유지한다. M3 전체완료 아님. 이전 RenderThread exact root cause NOT_CONFIRMED도 유지한다. 이번 서버 crash/timeout은 없었으며 과거 renderer 실패와 합치지 않는다.

## 직접 원인과 테스트 누락

`scripts/run_m3_combined.py:64`의 `a.apply(command)`가 존재하지 않는 메서드를 호출했다. 실제 inherited API는 `src/autonomy/adapters/m1_adapter.py:145`의 `apply_control(command)`이고 기존 성공 `scripts/run_m3_signal_control.py:77`도 이를 사용한다. `AttributeError: 'CombinedAdapter' object has no attribute 'apply'`가 첫 startup control cycle에서 발생했다. **이번에 새로 작성한 runner 연결 오류다.** Sensor/HSV/estimator/Behavior 성능 실패로 해석하지 않는다.

첫 cycle은 command 적용 뒤에 control JSONL을 쓰도록 되어 있어 `control.jsonl`은 0줄이다. `result.cycles`도 미기록이며, 0회 completed control cycle과 구분한다. Normal controller command 적용0, 초기/종료 safety brake는 적용됐다. 실제 command/age/constraint cap을 로그에 없는 값으로 보충하지 않는다.

관련 unit/regression은 Windows349/349, 실제 사용할 WSL349/349 모두 PASS였으나 **runner 첫-cycle actuator API까지 실행하는 regression이 없었다.** 순수 조합, adapter 상속, 정상 mocked close/실제 파일 writer, 첫 원본 후 강제 예외 FAIL persistence를 검증했지만 전체 정상 runner 경계는 누락됐다. 이 PASS를 actual 통합 보장으로 표현하지 않는다. 처음 Windows 검사에는 새 close-test의 observer 파일 미종료와 잘못 지정한 `test_m3_relative_speed` 모듈명 오류2개가 있었다. 테스트에서 finish_observer를 호출하고 실제 파일명 `test_m3_relative_speed_analysis`로 정정한 후349 PASS. 최초 실패로그도 보존했다. 과거run 영상을 섞은 simultaneous replay는 하지 않았다. 전체suite는 미실행.

## 재사용과 최소 연결

- `CombinedAdapter`는 SignalControlAdapter → NaturalSignalAdapter → EmptyRoadRgbAdapter/M3FrontAdapter 수집/lifecycle을 재사용한다. SignalRecoveryAdapter는 사용하지 않는다.
- 카메라1/listen1, RGB1280x720/FOV90, Radar30/10deg/range60/1500pps, GNSS/IMU, collision 유지. Sole ingress consumer가 검증한 immutable RGB를 기존 신호 bounded queue와 DetectorBridge에 전달한다. Callback에 inference/HSV/RPC/PNG 추가 없음.
- 기존 RF-DETR Nano384 FP32 eager load/warmup10, nominal10Hz/stride2/latest-frame, same-frame Radar, confidence.10/raw.05/support6/P10/eligible median을 재사용한다. startup velocity eligibility 유지.
- SignalControl 기본 lead_enabled=False는 보존하고 통합에서 True. 두 source의 timestamp/frame은 따로 유지하며 inclusive.25s를 독립검사한다. 미준비/invalid와 valid absence를 구분. 기존 Behavior min-constraint, endpoint_target, Controller 수식/gain 불변. GREEN distinct2 유지. 각 cap은 진단값으로 분리하지만 이번 실제cycle의 cap 로그는 NOT_RECORDED.
- Natural의 차량검사는 ego와 정확히 등록한 scenario lead1대만 허용한다. 예상밖 차량/보행자/collision 보호 유지. Actor ID는 소유권/평가만, ego 후보선택·gap·속도에는 사용하지 않는다.
- GT body-gap/line/lane는 평가와 기존 안전감독에만 사용. Scenario lead의 사전정의 움직임은 별도 환경제어이며 ego MotionTarget 입력 아님.

## 환경 및 고정 준비

HEAD `6589a31f27644ee75eea5732bd1a9fa83ba8440e`, uncommitted source202 SHA256을 실행 전에 고정, 실행 후202/202 동일. Manifest `results/m3/m3combined-20260929-lead-signal-01-checks/source-manifest.json`. config/route/target/HSV hash도 포함.

이번 client는 기존 설치 WSL Ubuntu-22.04 `/home/taeho/.venvs/m3-perception-rfdetr/bin/python` Python3.10.12, CARLA0.9.16, RF-DETR1.10.1, torch2.10.0+cu128, torchvision.25.0+cu128, CUDA available. 신호단독 성공의 WindowsPython3.12.14와 **다르다**. 새 설치/다운로드0. Weight `/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth`, SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d` 확인. Host gateway172.29.80.1. 기본launcher/renderer override없음, RHI UNVERIFIED/RECORD_ONLY, dynamic follow ON, no-catch-up, natural signal mutations0.

Road15/lane1의 새 canonical route JSON 생성→reload→local XODR full gate PASS. 실제 정적 MKZ 차체길이4.892381668m 기반 initial bumper gap8m, lead1m/s×2.5s 사전고정. 정적 앞차 정지선여유6.670880m→명목4.170880m, ego 예상최종여유12.063262m. Ego cap2m/s, max120simulation seconds. 기존 signal endpoint가 앞차 정상정지를 대신하지 않도록 여유 확보. 101예상ego poses에서 ROI in bounds, 정적 lead roof 위 lamp sightline 계산; 실제 이동구간 occlusion은 미검증. Geometry 근거 `...-checks/geometry.json`.

RGB 저장계획 최대35 full images + bounded ROI486 + metadata60MiB reserve =199,901,184B <200MiB. Signal queue8, pose64, Radar64, detector result1240, ingress32/96MiB, evidence queue4;170MiB runtime reserve guard. 실제 run dir13,067,841B. 원본 첫RGB 즉시보존 유지.

## 실제 failure timeline (KST / simulation clock 구분)

1. 23:39:27 OS CARLAprocess0/ports0. 23:39:53.6183623 전용PID19948 시작. Canonical executable `D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe`.
2. 독립 최초 snapshot은 Town10HD_Opt. async/rendered/actor0 검증 후 명시적 Town02 load1회. 23:40:26.712770 baseline Town02/async/null/rendered/actor0 PASS. 추가session 없음.
3. Static signal registration/route gate, ego+sensor prepare 성공. 20 settling ticks11385–11404. Front sensor startup30 ticks11405–11434. Ego135, ego collision136, GNSS137, IMU138, lead139, lead collision140, RGB141, Radar142; 전체owned8.
4. 첫 RGB frame11405, sim20.40739606320858s, BGRA8 1280×720 3,686,400B. `first-image/00011405.bgra`, SHA256 `9e56e2cf3fe3170e703d4848425beb2af8343ccbbbc24d8d2c415bd165d5f579`. 첫receipt/inventory/hash PASS. PNG는원본에서파생한preview이며원본대체아님.
5. RF-DETRload3.033198s + 실제 first image warmup10 완료. Warmup은성능측정/normal control 아님. 모델준비중 simulation paused+brake; frame11434→11435 tick request12.643233s는walltime model준비구간을포함.
6. Detector observation anchor frame11434/sim21.857396084815264. 첫 loop tick11435/sim21.907396085560322 반환. GNSS/IMU 기반pose READY, RGB signal RED row 기록. Detector 첫 frame은 stride상 NOT_SCHEDULED; scheduled/processed0, assembly0, LeadVehicleObservation0.
7. 첫 startup cycle에서 `a.apply(command)` AttributeError. 주행/normalFOLLOW/GREENhold/leadmotion 이전. Runtime attempted tick1, completed controlcycle0, control JSONL0줄. Log/write보다 exception이앞서므로 control age/command/cap NOT_RECORDED. Pipeline freshness fail이아님.
8. Finally emergency brake→detector seal/drain→lead/collision destroy→base sensors/ego cleanup→settings/weather/spectator restore→independent post actor0. Result finished23:40:59.406474, statusFAIL. cleanup/복원PASS를runtimePASS로바꾸지않음.
9. 23:41:49.2171086 경로+UTCcreationticks 일치 확인 후 PID19948 owned windows에 정상WM_CLOSE. Launcher supervisor23:41:50.9989883 EXIT_OBSERVED exit0. 포트2000–2002 모두해제. Forcedtermination0. Close-receipt의null exit는신규Process객체값, 실제exit0근거는`server-observation.json`이다.

## 실제 확보 / 미수행

- RGB31/Radar31 callbacks, frames11405–11435. Signal rows31: UNKNOWN1/RED30. 첫이미지의 앞차와 lamp가 시각적으로 보임; detector accuracy 근거는아님.
- Tick51(20settle+30startup+1attempt), intervals min.050107246/mean.3022890395/max12.643233077s, <50ms0. Warmup포함전체통계, 제어주기보장아님.
- Initial GT gap8.0000001867m, 첫attempt ego stop margin19.5632616644m/lead6.67086233685m. 주행최소gap/재이동거리/동적accuracy가아님.
- Normal approach/FOLLOWstop/GREEN+stoppedlead2s/leadmove/restart ≥1m = **NOT_EXERCISED**. RED+moving lead = **OFFLINE_ONLY**.
- Collision0, GTdecision0, signalmutations0. Front ingress FINISHED:received/enqueued/consumed62, queued0,activecallbacks0,workerdrainPASS. Detectorfinished workerfalse/failurenull, normalprocessed0.
- Owned8 exactdestroy+absencePASS, unexpectedactor0; settings/weather/spectator/postPASS, normalserverexit0/ports0.
- No bbox/Radar combined overlay can be claimed: detectorprocessed0. Firstraw+ROI+sensor logs preserved.

## 보존 및 다음 행동 하나

Original result/errors/raw/evidence는 overwrite하지 않았다. Current failed source는 자동수정하지 않아 `a.apply` 오류가 아직남아있다. Checkpoint의 과거 signal evidence331/331 hash불변, 이번source202/202 hash불변, raw manifest 별도보존. Source/runner/config/tests는미커밋, 이전unrelated/autosave/raw보존. Handoff도미commit.

**다음 행동 하나: runner 호출을 기존 `apply_control()` 계약에 맞추고 첫 정상 cycle의 실제 adapter 메서드 경계를 실행하는 최소 offline regression으로 검증한다.** 이번turn에서는 수정/추가actual을하지않았다. 새로운actual은이결과검토와후속승인전자동실행하지않는다. 이번실패는모델/HSV/estimator튜닝·renderer탐색의근거가아니다.

Evidence root: `results/m3/m3combined-20260929-lead-signal-01/`; separate assessment/source/geometry/tests/close: `results/m3/m3combined-20260929-lead-signal-01-checks/`; launcher: `results/m3/m3combined-20260929-lead-signal-01-server/`.


최종 Git: main/HEAD `6589a31f27644ee75eea5732bd1a9fa83ba8440e`, staged0, modified tracked10/untracked80. Commit/push0, remote 조회/변경없음. Source202/202, 이번 runtime/server evidence42/42, 과거 signal control evidence331/331 SHA256불변. 이전unrelated/autosave/handoff/raw는보존.
