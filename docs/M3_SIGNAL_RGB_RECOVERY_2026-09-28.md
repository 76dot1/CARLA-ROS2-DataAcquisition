# Front RGB recovery attempt — 2026-09-28

**BLOCKED — ACTUAL RHI UNVERIFIED. RGB 수집 복구는 달성하지 못했다.**

Fresh server/session은 승인된 최대 2회 중 **1회** 시작했다. 시험1의 renderer 확인 단계에서 중단했고 시험2는 실행하지 않았다. RGB/HSV/신호 제어를 PASS로 기록하지 않는다. M2 COMPLETE와 앞차 LIMITED FIRST INTEGRATION COMPLETE는 유지한다.

## 1. 승인 범위 / 실행 provenance

- Attempt ID: `m3signal-20260928-rgb-recovery-01`.
- HEAD: `ef35b7533a1157d5beb89fada2f5000e8d6258eb`, main. Commit/push/Notion/staging 없음.
- Source SHA256: `results/m3/m3signal-20260928-rgb-recovery-01-checks/source-before.json` (115 files).
- 고정 config: 같은 checks 폴더 `approved-config.json`.
- 실제 서버 기록: `results/m3/m3signal-20260928-rgb-recovery-01-server/`.
- 판정: checks의 `assessment.json`, `rhi-evidence.json`.
- Windows Python3.12.14/CARLA0.9.16. Canonical Shipping executable와 Low/1280x720/windowed/nosound/RPC2000 유지, 실행 인자에 `-dx11`만 renderer 선택으로 추가. `-dx12` 없음.
- 추가 진단 인자: `-log -stdout -FullStdOutLogOutput -FORCELOGFLUSH -abslog=...`. stdout/stderr redirection. Background helper launch는 Hidden으로 실행했으며, 렌더 옵션 자체를 no-rendering으로 바꾸지 않았다. 이전 visible launch와의 차이도 숨기지 않는다.

## 2. 실제 성공 RGB 경로와 비교

비교 기준은 B4F 실제 성공 `m3b4f-20260923-single-lead-gap-velocity-01/front/config.json`, 당시 server-plan, 현재 adapter, 최근 no-listen02 prepare metadata다. 비교 결과는 checks의 `camera-comparison.json`에 보존했다.

| 항목 | 기존 Front RGB 성공 | Signal 경로 / 이번 준비 |
|---|---|---|
| Requested attrs 전체 | 1280×720, FOV90, sensor_tick0, lens_k0, lens_kcube0 | 동일 6개 |
| Actual attrs 전체 | 당시 RGB actor 기록 | no-listen02 RGB actor 기록과 차이 **0개** |
| Postprocess/lens | 실제 attrs에 enable_postprocess_effects=true 등 기록 | 전체 비교에서 차이 없음; 이번에 변경 없음 |
| Mount / rotation | (1.5,0,2)m / (0,0,0)° | 동일 |
| Spawn/attachment | spawn_actor, attach_to ego, default attachment | 동일 API, 명시 attachment override 없음 |
| Prepare 순서 | base settling → GNSS/IMU → lead hook → RGB/Radar | base settling → GNSS/IMU → RGB; Radar/lead 없음 |
| Sync | .05s | .05s 유지, no-catch-up TickPacer |
| Buffer | callback → bounded ingress/history/worker, static30tick warmup | 기존 Signal exact-current-image blocking queue; 새 recovery는 queue16 + metadata history64, nonblocking read |
| 위치/신호 | single-lead 주행 장면, signal freeze 없음 | road5/lane-1 target28, stationary, group freeze 호출의 global 부작용 반영 |
| View | 기존 lead adapter의 view 경로 | dynamic follow OFF, baseline save/restore 유지 |
| Server executable/quality | 동일 Shipping 경로, Low/1280×720 canonical flags | 동일; 이번만 explicit DX11 요청 |
| Actual historical RHI | B4F server-plan에 실제 RHI 기록 없음 | crash들의 D3D12 근거와 성공 B4F의 RHI를 혼동하지 않음; 이번도 active RHI 확정 실패 |
| Client | B4F Windows detector 구조와 기존 client path | Windows Python3.12.14/CARLA0.9.16 사용; 당시 모든 Python 패키지 binary 동일성까지 확인한 것은 아님 |

즉 camera 속성 차이를 발견하여 수정한 작업이 아니다. 성공한 Front adapter의 제한된 frame-history 원칙만 사용했고, Radar/검출기/앞차 framework를 가져오지 않았다. 기존 `SignalShadowAdapter.image()`의 최대2초 exact-current-frame 대기는 남겨두되 이번 별도 recovery runner에서는 호출하지 않는다. 이미지를 기다려야 다음 tick을 진행하는 구조를 피하면서 source frame/time은 보존한다.

## 3. 공식 외부 API 의미 확인

공식 tag **0.9.16** 소스 기준이며 설치 Shipping binary와 exact build/commit 동일성은 미확인이다.

- [SceneCaptureSensor.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/SceneCaptureSensor.cpp#L514): BeginPlay의 render target InitCustomFormat, TextureTarget/설정, **UpdateContent/Activate (L537–538)**는 listen 여부와 별개다. No-listen을 render-resource initialization 없음으로 해석할 수 없다.
- [Sensor.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/Sensor.cpp#L54): Tick L60–76의 client-listening 검사/return은 별도 경로다.
- [TrafficLight.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/TrafficLight.cpp#L48): Freeze L48–51은 **FreezeAllTrafficLights**를 호출한다. 과거 group [28,29,30] save/freeze 반환은 그 세 신호만 얼렸다는 뜻이 아니다. 과거 원본 결과는 보존하되 global frozen-state 복원 범위가 입증되지 않았던 한계를 별도 명시한다.
- [InertialMeasurementUnit.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Plugins/Carla/Source/Carla/Sensor/InertialMeasurementUnit.cpp#L28): 초기 두 위치0/이전dt=max; L99–118에서 현재·두 이전 위치의 이차 미분 후 history update. No-listen02 GNSS 위치와 .05s로 두 번째 가속도를 계산하면 yaw-only 근사 `[-36868.225417,-76620.886008,-75.154177]`, raw는 `[-36868.222656,-76620.882813,-75.154182]`다. 초기 history 과도값과 강하게 일치하며 물리 폭주/렌더 crash 원인 증거가 아니다. Full pitch/roll 재현은 아니며 계산 파일 `imu-initial-history-analysis.json` 보존.

## 4. 최소 수정 및 offline 검증

- `scripts/start_m1_town02.ps1`: default renderer 인자 유지, 이번 run에만 DX11 선택 + 로그 수집 옵션. 상충 DX12 인자 없음. 정상 process lifetime 감독 유지.
- `src/autonomy/adapters/m3_signal_recovery.py`: 기존 RGB spawn/listen·GNSS/IMU·no-follow 재사용. 모든 traffic-light baseline을 **첫 freeze 전** 저장하고 global frozen-state + state/timing 복원/검증. Mixed frozen baseline은 임의 복원하지 않고 거부. 기존 adapter의 global contract를 전역 변경하지 않는 recovery 전용 subclass.
- `src/autonomy/m3_signal_collection.py`: bounded64 history, exact source frame/time join, 중복/누락 history/time/payload 오류를 분리. 현재 색상으로 지연 이미지를 재라벨하지 않음.
- `scripts/run_m3_signal_recovery.py`: actual RHI evidence를 먼저 요구. 최대40 acquisition ticks → RED/YELLOW/GREEN60씩, 첫5 transition, 기존 calibration27/holdout28씩 분리. PhaseB 없음. Final drain 최대 wall1s/추가 simulation tick 없음. 이미지 budget200MiB, selected 3장/color와 ROI, 실제 JSON writer/실패 finally 경로.
- `tests/test_m3_signal_recovery.py`, `tests/test_m1_launcher.ps1`: 변경 경계 검사.

신호 suite **60/60 PASS**, exit0: 기존53 + 신규7. 신규에는 real main/metadata/JSON의 정상·prepare예외·runtime예외, source label join/잘못된 frame 거부, global freeze scope, 실제 collector+PNG/inventory까지 포함한다. 서버 동작은 double이며 실제 CARLA 검증과 구분한다. 기존 suite가 root+sensors exclusive ownership, method/property telemetry, RGB 기본 spawn/listen을 함께 커버한다.

Launcher **26 assertions PASS**, 실제 process 생성 없는 offline test. Command: `D:/CARLA/client-check/Scripts/python.exe -B -m unittest discover -s tests -p test_m3_signal*.py` (PYTHONPATH=src), `tests/test_m1_launcher.ps1`. 전체 Windows/WSL suite는 실행하지 않았다. Broad serializer/default=str/overwrite/threshold tuning 없음.

## 5. 실제 attempt timeline (KST)

| 시각 / 단계 | 관측 |
|---|---|
| Launch 전 | CARLA process0, ports2000–2002=0, launcher blockers0 |
| 12:29:54.978474 | Fresh PID19460 시작, DX11+로그 인자 |
| 12:29:55–58 stdout | LogMemory와 r.* quality console 값. 선택 RHI/device 선언은 없음 |
| RHI 확인 | d3d11.dll/dxgi.dll 로드, D3D12 DLL 없음. 동시에 d3d9/OpenGL32도 로드. DLL 존재만으로 active RHI라 확정하지 않음 |
| 로그 검사 | stdout 확보, stderr 확보. 요청한 Unreal.log 없음, 설치/LocalAppData Saved/Logs의 해당 파일 없음 |
| 중단 판정 | **ACTUAL_RHI_UNVERIFIED**. prepare/actor spawn 전에 중단 |
| 독립 snapshot | fresh map Town10HD_Opt / async / null / rendered / vehicle0 walker0 sensor0. Town02 load 미실행 |
| 12:31:34.205479 | CloseMainWindow=False: Hidden window여서 MainWindowHandle0 |
| 12:32:05.313135 | PID19460의 exact UnrealWindow에 정상 WM_CLOSE 전송 성공; 강제 종료 없음 |
| 12:32:07.292419 | launcher가 **server exit0** 관측 |
| 12:32:17.370515 | CARLA process0, ports2000–2002 해제 확인 |

독립 snapshot 읽기만 했고 world/map/weather/view/state를 변경하지 않았다. Actor cleanup 대상 없음; signal/settings/weather/spectator restoration은 **N/A (미변경)**이지 실제 prepare restoration PASS가 아니다.

종료 stderr에는 secondary-server I/O cancellation/socket error가 있었고 stdout에 secondary disconnect가 기록됐다. 이것을 숨기지 않는다. 서버 exit0 및 새 crash artifact0이며, runtime timeout이나 RenderThread crash로 분류하지 않는다. Raw log는 보존했다.

시험2의 전제는 **시험1 actual RHI와 prepare PASS 후 유사 render crash**였다. 이번에는 RHI 미확인이므로 시험2를 실행하지 않았다. 남은 한 session 예산을 같은 설정의 로그 재시도에 전용하지 않았다.

## 6. 계층별 최종 결과

| 계층 | 판정 |
|---|---|
| SERVER/RENDER RECOVERY | **BLOCKED / active RHI UNVERIFIED**. 서버 시작/읽기RPC/정상 종료는 가능했지만 RGB 복구 증거 없음 |
| RGB ACQUISITION | NOT_RUN. RGB actor0, callback0, first frame/time 없음 |
| SIGNAL ROI | NOT_RUN, 대표 이미지 없음 |
| STATIONARY COLOR DATA | NOT_RUN. RED0/YELLOW0/GREEN0 |
| TEMPORARY HSV POLICY | NOT_RUN; calibration/holdout data 없음 |
| CLEANUP/RESTORATION | 독립 actor0, owned actors 없음, mutation0/restoration N/A, serverexit0/portsreleased |

실제 수집 runner는 renderer gate 때문에 호출하지 않았다. Base settling0 / runtime0 / signal freeze0 / GNSS/IMU/RGB spawn0. “카메라를 켰는데 이미지0” 실패로 해석하지 않는다. 기존 render crash의 재현 여부도 이번에 시험하지 않았다.

## 7. 보존 / 다음 결정

과거 signal/prepare/isolation evidence **224개 SHA256 불변**, 실행 source manifest **115개 불변**을 최종 확인했다. Original FAIL/PASS 변경 없음. 현재 main/HEAD 유지, modified tracked8/untracked70/staged0. 이번 tracked 변경은 launcher/test와 상태문서4개뿐이며, 기존 m3_signal_adapter 및 unrelated daily 기록은 시작 시 내용 그대로다. Raw/weights/unrelated/autosave/handoff staging 없음. 검산: checks/final-integrity.json.

**지금 바로 signal RGB 개발을 이어갈 수 있다고 실제 확인된 구성은 아직 없다.** 다음 행동 하나는 **이 Shipping 패키지에서 active RHI를 입증할 수 있는 읽기 전용 확인 방법을 확정하는 것**이다. 새 launch/추가 actual은 자동 진행하지 않는다. 원인 추적 확대·설치 없이 확인 방법이 없는 경우, 별도 사용자 결정 없이는 RHI gate를 낮추지 않는다. Exact render root cause=NOT_CONFIRMED, DX12 원인 확정 아님. Offline collector/global restoration 변경은 actual NOT_RUN이다.
