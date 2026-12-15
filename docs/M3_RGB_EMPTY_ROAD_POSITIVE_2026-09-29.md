# Empty-road Front RGB positive control — 2026-09-29

**EMPTY-ROAD FRONT RGB POSITIVE CONTROL PASS.** Actual은 fresh session 1회만 수행했다. Run `m3rgb-20260929-empty-road-positive-01`. 차량 정지 상태의 제한된 10 simulation seconds 수집 baseline이며, 장기 안정성이나 신호 기능 검증은 아니다. M2 COMPLETE 및 lead-vehicle LIMITED FIRST INTEGRATION COMPLETE 유지.

## 실제 성공 경로 선택과 차이

기준은 `m3b2b-20260922-front-empty-geometry-03`: 실제 RGB/Radar 457/457, same-frame457, cleanup/restoration/post actor0/server exit0 PASS. 보고서 `M3_B2B_GEOMETRY_BRINGUP_2026-09-22.md`, source checkpoint `e445899367b7bfcbbf70b809bdb7e4ac455a4e3e` 및 당시 started/source hash/server plan을 대조했다.

이번 경로는 `EmptyRoadRgbAdapter → M3FrontAdapter → M2ControlAdapter → M1Adapter`다. SignalRecoveryAdapter를 사용하지 않는다. 기존 B2B의 camera/Radar blueprint·mount·spawn·listen, callback bridge, bounded ingress, single consumer, RawWriter, sensor finalization을 재사용한다. Camera1280×720/FOV90/sensor_tick0/lens_k0/lens_kcube0, mount(1.5,0,2), rotation0. Radar도 기존 H30/V10/range60/1500pps/mount를 유지한다. Sensor IDs: ego135/collision136/GNSS137/IMU138/RGB139/Radar140.

`config/m1_route.json`은 당시 SHA256 `dcec9ac5084b65726de91851fa648e6c70096749e1ca9b805bdf53646cb76171`와 동일하다. Town02 road12/lane-1, 기존46point route; 신규 route 생성/신호 target/ROI/global freeze/신호 색상 변경 없음. 원래 B2B spectator-follow는 ON으로 유지했다. 신호 작업의 no-follow mitigation을 재사용하지 않았다.

동일 canonical launcher 인수: `/Game/Carla/Maps/Town02 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash`. Renderer override·추가 stdout flags 없음. 실제 RHI는 UNVERIFIED/RECORD_ONLY이며 D3D12라고 추정하지 않는다. 현재 Windows Python3.12.14, CARLA client/server0.9.16. 과거 artifact에서 정확한 Python executable/version은 미기록이므로 완전 동일 환경이라고 주장하지 않는다.

차이: 과거 static30+20km/h 주행 대신 stationary startup30+observation200. 현재 승인된 no-catch-up TickPacer 사용; 과거 startup의 별도 sleep/주행 전 mount 승인 대기는 stationary override에서 제외. M3FrontAdapter의 원래 startup 부분만 `complete_front_startup()`으로 분리했고 기본 B2B body는 유지했다. 첫-image writer 추가는 sole consumer hook에서 실행한다. callback에 PNG 처리/RPC를 추가하지 않았다. PNG preview는 종료 후 저장된 BGRA에서 생성했다. 현재 M1 tick hook/route gate 및 M3 packet hook 등의 과거 대비 diff는 checks에 별도 보존했다. Reset/checkout 없음.

## Offline 및 source provenance

신규4/4, 관련 front-bringup/recovery/ingress/collector/pacing 포함195/195 PASS. 실제 callback bridge→ingress→consumer→RawWriter 경로에서 첫 frame 수신 뒤 강제 예외를 주어 BGRA 원본, frame/time, FAIL result.json 보존을 확인했다. CARLA actual과 mock 회귀는 별도다. 기존 route46/46 offline gate PASS. Full Windows/WSL suite는 미실행.

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb` + 미커밋 변경; 실행 전 source manifest184개 SHA256 고정, 종료 후184/184 불변. 기존505파일 비교에서 문서 갱신 전 변경은 승인된 `m3_front_adapter.py` 하나뿐이었다. 과거 B2B evidence 및 unrelated 보존.

## Actual timeline / 수집

- 기존 PID8144 종료 receipt 확인, 직전 CARLA process0/ports2000–2002 listener0 확인.
- Fresh server PID17084, UTC 생성 `2026-09-29T12:40:31.7205127Z`. 처음 실제 map Town10HD_Opt여서 Town02 explicit load1회. 독립 async/null/rendered/actor0 baseline 확인. Offline 검사를 실제 client run 대신 세지 않는다.
- Runner 시작21:41:26.444553 KST, 종료21:41:48.977471 KST, exit0.
- Base settling20/20: frames15766–15785.
- Sensor startup30/30: frames15786–15815.
- Observation200/200: frames15816–16015; boundary elapsed29.40512754768133→39.405127696692944, **10.000000149011612 simulation s**.
- RGB callbacks230/valid230, Radar230, same-frame pairs230. Observation RGB200/200. Missing/gap/duplicate/out-of-order/rejection0. Last returned tick16015. RGB source range15786–16015.
- Observation tick-request interval min/mean/max **62/62.5/63ms**, <50ms0. Fixed simulation step.05와 실제 wall-clock 요청 간격은 구분한다. Catch-up burst 없음.
- First raw frame15786, simulation time27.955127526074648, 1280×720 BGRA8 **3,686,400bytes**, SHA256 `963a1ee5e31ad3be0c56ed3da3f36341a564d5bbeb91dfe1b10c130b348bbe3c`. First-valid-image 보존은 selected offset을 기다리지 않는다.
- 첫 원본: `../results/m3/m3rgb-20260929-empty-road-positive-01/first-image/00015786.bgra`; preview `first-image/first-preview.png`; frame/time/hash receipt `first-image/first-receipt.json`. 시각 확인: 전방 도로 장면이며 blank 아님. 신호색 정확도 평가는 하지 않음.
- 기존 selected22장81,100,800bytes 및 first1장3,686,400bytes 보존. 각 inventory/actual size/hash 일치. 230장 전체를 raw로 보존한 것은 아니며 전체230 frame의 payload 검증/metadata를 보존했다.

## Cleanup / OS shutdown

Collision0, worker error0. Stop/seal/drain PASS, queued/occupied/active callbacks0. Drain 중 accepted_late1은 final frame boundary 안에서 수용됐으며 미처리 queue가 아니다. RGB/Radar/GNSS/IMU/collision/ego destroy 모두 true, owned absence PASS. Settings/weather/spectator restoration PASS. Independent post Town02/async/null/rendered, vehicle/walker/sensor actor0.

정상 종료 확인 중 첫 신원 string 비교는 PowerShell JSON의 자동 DateTime 변환 때문에 거부됐다. 종료 요청은 없었으며 UTC ticks 비교로 동일 신원을 재확인했다. `.CloseMainWindow()`는 false여서 메시지를 보내지 못했다. 실제 PID17084 UnrealWindow에 WM_CLOSE1회(21:46:14.0766637 KST), launcher가 **exit0**을21:46:15.4148794에 확인했다. 임시 close handle의 exit_code null을 정상0으로 채우지 않았으며 launcher receipt를 최종 근거로 사용했다. 강제 종료0, 포트2000–2002 listener0, 새 crash directory0. 다른 프로세스 종료 없음.

Runner 원본 result의 `COLLECTION_PASS_PENDING_SERVER_EXIT_AND_IMAGE_REVIEW`는 덮어쓰지 않는다. Preview 및 서버 종료 확인을 합친 최종 판정은 `../results/m3/m3rgb-20260929-empty-road-positive-01-checks/final-assessment.json`에 별도 PASS로 기록했다.

## 한계 / 다음 한 가지

이 실행 구성을 **제한된 stationary Front RGB 개발 known-good baseline**으로 보존한다. 과거 Shadow/prepare/road15 FAIL 및 crash/hang 원인은 소급 재판정하지 않는다. 과거 signal location의 문제 해결이나 renderer 내부 원인 확정은 아니다. 신호 ROI/HSV/RED stop/GREEN restart actual은 미검증이다.

다음 수정 대상은 환경 재설치/renderer 탐색이 아니라 **이 B2B 기반 known-good RGB 경로에 필요한 최소 신호 통합 seam을 검토하는 것**이다. 이번에 신호 기능 추가/두 번째 actual은 하지 않았다. Git staging/commit/push/Notion0. Handoff는 로컬 갱신만 한다.
