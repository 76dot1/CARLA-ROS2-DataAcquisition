# Road15 canonical generation / actual RGB recovery — 2026-09-29

**수치 경계 수정 및 offline/server full route gate PASS. 운용 가능한 지속 RGB 수집 구성은 아직 확보하지 못했다.**

승인된 fresh session 최대2회를 모두 사용했다. 첫 실행은 이번에 추가한 pre-prepare map 초기화 누락으로 FAIL, 수정 후 두 번째 실행은 실제 RGB 4개 frame 연결 후 서버 RPC timeout으로 FAIL. 추가/양성대조 세션은 실행하지 않았다. M2 COMPLETE / 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지. 과거 FAIL/PASS/BLOCKED와 raw evidence는 그대로다.

## 1. 실제 수치 변환 경계와 최소 수정

공식 CARLA0.9.16 [client Map.cpp](https://raw.githubusercontent.com/carla-simulator/carla/0.9.16/LibCarla/source/carla/client/Map.cpp)의 `Map::GetWaypointXODR`는 `float s`를 받는다(54–62행). 설치 binding의 `__doc__`도 C++ `(unsigned int,int,float)` signature다. 이는 JSON 숫자 반올림 결함이 아니라 Waypoint.next의 double s를 client XODR float 인자로 넘기는 경계다. `struct.pack/unpack('f')`로 변환한 33.71586351993748은 실제 반환 33.71586227416992와 정확히 같다.

`src/autonomy/adapters/m3_signal_route.py::canonical_signal_target`를 **생성 경계에서만** 사용한다. 요청 address로 `get_waypoint_xodr`를 1회 호출하고 반환 waypoint의 s/road/lane/section/pose/yaw/width/junction을 함께 저장한다. requested_s/canonical_s/delta는 `route_generation`에 별도 기록. 원 target/lamp/stop geometry는 deepcopy로 보존한다. 입력 수정/반복 투영/round/road15 예외 없음.

`SignalRecoveryAdapter.inspect_target`의 생성 결과에도 같은 방식을 적용한다. Runtime은 동결 JSON을 `load_target`으로 읽고 **입력 그대로** 진단과 전체 검사를 먼저 한다. 새 inspect 결과와 정적 metadata 전체 비교 후 session-local signal ID만 치환한다. route를 새 후보로 바꾸거나 검사 중 자동 보정하지 않는다. 전체 gate는 freeze/spawn보다 먼저 실행된다.

공용 `route_map_validation.py`는 변경하지 않았다: S tolerance1e-6m, canonical position0.15m/heading0.001rad/width0.05m 그대로. section/junction일치·next 연결·진행방향·정지 경계를 signal 전용 검사에서 추가 확인한다. OpenDRIVE s는 lane1 진행 방향에서 감소하며 route 누적 주행거리와 구분한다.

| index | requested OpenDRIVE s (m) | canonical s (m) | canonical−requested (m) |
|---:|---:|---:|---:|
| 0 | 33.715863519937479 | 33.715862274169922 | -1.2457675566679427e-06 |
| 1 | 32.715863519937479 | 32.715862274169922 | -1.2457675566679427e-06 |
| 2 | 31.715863519937482 | 31.715864181518555 | 6.6158107259184362e-07 |
| 3 | 30.715863519937486 | 30.715864181518555 | 6.6158106903912994e-07 |
| 4 | 29.715863519937489 | 29.715864181518555 | 6.6158106548641626e-07 |
| 5 | 28.715863519937493 | 28.715864181518555 | 6.6158106193370259e-07 |
| 6 | 27.715863519937496 | 27.715864181518555 | 6.6158105838098891e-07 |
| 7 | 26.7158635199375 | 26.715864181518555 | 6.6158105482827523e-07 |
| 8 | 25.715863519937503 | 25.715864181518555 | 6.6158105127556155e-07 |

## 2. 오프라인 통합 검사

`check_m3_signal_route.py`: 설치된 Town02.xodr → local carla.Map → generator → **실제 runner JSON writer** → **실제 runtime loader** → 공용 `validate_route_map`와 signal 추가 검사를 통과했다. Client/RPC=0. 9/9 road15/lane1/section0/non-junction/width4m. Canonical address/position residual0, lane1의 감소 s/앞방향 순서/1m 연결 유지. 정지 boundary longitudinal start/end = 22.00316351391643 / 14.003156136914518m; stop lamp 물리 geometry 미변경. 오프라인은 선택된 stop boundary, 실제 runtime은 전체 traffic light의 stop waypoints로 기존8m gate도 확인했다.

기존 recovery03 config는 point0 canonical lane/s/junction/width 오류를 그대로 재현. wrong road, lane, 의미 있는 s+1m, position+0.3m, section, junction, 순서 변경은 모두 FAIL; 잘못된 입력은 검사 후에도 불변. 총8 rejection checks PASS.

- CARLA package0.9.16 / Windows Python3.12.14.
- XODR SHA256 `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`.
- Corrected target SHA256 `ba464ef9f7b83a1002f403e23e9614b33d9984456fbbaf6e8dbb9cc4678159b3`.
- 최초 관련 route/signal89/89 PASS, 실제 첫 오류 수정 후90/90 PASS(exit0). Full Windows/WSL suite 반복 없음.
- 첫 오류를 놓친 이유: runner unit test는 route method를 mock했고 local Map full gate는 통과했지만 실제 adapter.connect 초기화 경계까지 연결하지 않았다. 이후 **real connect → mock world + actual local Map → real full preflight** 통합 확인 추가. 이 추가 오프라인 검사는 실제 서버 호출이 아니다.
- 기존 exclusive sensors child ownership, method/property bool telemetry, 실제 writer/failure finally, RHI UNKNOWN RECORD_ONLY, default RGB spawn/listen, bounded frame/time joins 포함.

## 3. Actual1 — m3signal-20260929-road15-rgb-01

PID13840, server start20:44:33.414225 KST. Fresh process/ports0; 초기Town10HD_Opt → Town02 explicit load1; async/null/rendered/actor0. Runner20:45:38.778583–20:45:45.000046, exit1.

`a.connect()` 후 `a.route_diagnostics(target)`가 `_road_map`에 접근했으나 기존 M1은 prepare 안에서만 그 변수를 생성한다. **AttributeError — 이번 사전검사 연결의 초기화 누락**이다. Local route 데이터 문제/renderer 결과가 아니다. Signal freeze0, actor0, settling0, runtime0, RGB0. Cleanup/독립postsettings/weather/view/actor0PASS; global_signal_restoration의 빈 배열ok는 신호 미조작(N/A)이다. Normal WM_CLOSE20:46:39 부근, serverexit0/ports0.

사용자 승인 분기 B 적용: `SignalRecoveryAdapter.connect`가 base connect 후 같은 world의 map을 미리 확보하도록 최소 수정. 새 회귀 및 실제 연결경로 오프라인 gatePASS 뒤에만 남은 fresh session을 시작했다. 첫 결과는 FAIL 그대로 보존한다.

## 4. Actual2 — m3signal-20260929-road15-rgb-02

PID8144, server start20:47:38.028341 KST. 동일 Windowsclient/canonicallauncher/Low1280×720/nosound/DX11요청/-dx11. 초기Town10HD_Opt → Town02 explicit load1, baseline async/null/rendered/actor0. RHI startup은 UNVERIFIED/RECORD_ONLY. Camera1280×720/FOV90/mount(1.5,0,2)/lens_k0/lens_kcube0/default postprocessing 그대로, no-follow/no-catch-up dt.05, stationary brake. Controller/Behavior/Localization/HSV/Phase schedule 변경 없음.

| 경계 | 실제 관측 |
|---|---|
| 20:48:35.492802 | runner 시작 |
| before freeze | runtime9점 full route PASS; 모든 s residual0/position error0, offline동일. 입력 JSON을 재생성하지 않음 |
| static target | road15/lane1/actor34/group[34,35,36] exact geometry PASS |
| signal setup | 전체24 state/timing/frozen 저장 후 global freeze, RED command |
| base prepare | settling20/20, frame12750–12769, follow skipped |
| full prepare | ego135/collision136/GNSS137/IMU138/RGB139, parent135/alive/listening true/listen1 |
| acquisition | 4ticks12770–12773, simulation29.77722953259945–29.927229534834623s |
| first RGB | frame12770/time29.77722953259945s, callbackmonotonic46103.718s |
| color phase | RED offsets0/1의 2ticks12774–12775까지 return |
| last returned tick | frame12775/time30.02722953632474s, request/return monotonic46103.906s |
| next tick | PhaseA RED offset2의 world.tick(10) timeout. 반환 frame 없음. 12776은 예상 다음 frame이며 관측값이 아니다 |
| finally | actor destroyfalse, view/settings복원timeout, independent postserver_version30s timeout |
| 20:49:41.594311 | result.json FAIL저장, runnerexit1 |

GNSS/IMU same-frame pair 6/6(12 callbacks), missing/duplicate/out_of_order/callback_error0, unconsumed0. RGB callbacks5, frame12770–12773의 4개만 원 frame/time과 연결했다. pending12774는 finish_camera에서 frame ID만 기록했으므로 평가 image 수에 포함하지 않는다. 첫 frame은 localization INITIALIZING으로 ROI 없음. 나머지 3frame은 sensor-derived READY pose로 ROI[694,333,702,363](8×30)를 계산했다. GT는 각 source frame의 평가 RED label로만 사용했다.

성공 tick26회(settling20+runtime6), request interval min/mean/max62/62.52/63ms, <50ms0. 실패 tick은 성공 timing 배열에 없으므로 해당 duration은 추정하지 않는다.

### 수집 / ROI / 분류의 별도 판정

- **Actual RGB reception observed = YES**: 유효 payload 길이와 원 frame/time을 확인한 4frame.
- **Sustained RGB / color collection = FAIL / INCOMPLETE**: PhaseA 이미지 RED/YELLOW/GREEN=0/0/0.
- **ROI = in-bounds projection3frame, full-frame visual alignment NOT_VERIFIED**. Classifier 성공을 뜻하지 않는다.
- calibration/holdout 각각0. HSV calibration/classification NOT_RUN. RED stop/GREEN restart NOT_RUN.
- **Raw full-frame PNG / overlay = NOT_SAVED**: 기존 writer는 PhaseA offsets15/35/55에만 PNG를 저장하며 그 시점에 도달하지 못했다. 받은 payload는 메모리에서 처리했으며 `frames.jsonl`에는 3frame의 실제 ROI RGB값과 pose가 남았다. Full image는 복원할 수 없다. 이 증거 저장 한계를 명시한다.
- `-checks/recorded-roi-pixels-12773.svg`는 저장된 240개 RGB pixel을 12배 표시한 파생 그림이다. 원본 full-frame/overlay가 아니다. 3frame은 ACQUISITION/excluded이므로 calibration 자료로 바꾸지 않는다.
- inventory 빈 배열, final_capture_file_count0, final_capture_bytes0. 빈 inventory를 evidence 성공으로 판정하지 않는다.

### Server / cleanup 중간 관측

20:50 당시 새 crash artifact 없이 PID8144가 살아 있으나 RPC는 응답하지 않았다. 정상 WM_CLOSE만 요청했다. stdout 마지막 줄은 `g.TimeoutForBlockOnRenderFence = 300000`이다. 이 줄만으로 RenderThread crash나 원인을 확정하지 않는다. 최종 관측은 아래에 별도로 기록한다.

Collision은 마지막 cached 기록0이며 timeout 이후 상태는 미확인이다. destroy135–139 모두false, cleanupFAIL. signal_restore_errors가 비어 있어도 비동기 setter 요청만으로 복원이 검증됐다고 볼 수 없다. 전체24 signal / settings / weather / spectator / owned actor absence / post actor0는 **NOT_VERIFIED**다.

## 5. 해석과 다음 설계 판단

Canonical s 생성 수정은 offline/server 양쪽에서 확인됐지만 renderer 해결책은 아니다. Road15에서 실제 RGB를 받았지만 몇 frame 후 RPC가 끊겼으므로 **운용 복구 PASS가 아니다**. 두 번째 세션을 Python harness 수정 재검증에 사용했으므로 historical empty-road positive control은 이번에 NOT_RUN이다. 세 번째 서버를 시작하지 않는다.

잔존 서버의 종료가 먼저다. 종료가 확인된 뒤의 기술 후보는 **B2B 등 과거 성공 empty-road Front RGB 경로를 현재 환경에서 재사용하는 stationary positive control1회**다. 같은 signal road15 반복, 임의 target 변경, no-listen 세분화, HSV 조정, driver 설치를 진행하지 않는다. 다음 수집에서는 첫 유효 RGB도 exclusive 저장하여 초기 실패 시 원본 이미지 부족을 피할 필요가 있다. 이번 actual 후 source에는 그 변경을 추가하지 않았다. 후속 실행은 별도 승인 대상이다.

## 6. 보존과 변경 범위

HEAD/main `ef35b7533a1157d5beb89fada2f5000e8d6258eb`, staged0, commit/push/Notion 없음. Source manifest172개 actual 전후 SHA256 일치, 과거 signal evidence329개 SHA256 일치. M2/lead 이력과 unrelated 파일을 삭제·변경하지 않았다. 최종 modified tracked8, untracked75.

이번 코드 변경은 새 `m3_signal_route.py`, `check_m3_signal_route.py`, recovery adapter의 generator/prepare 전 map 초기화/전체 gate, runner의 UTF8 loader/동결 입력 route 유지/freeze 전 검사, 관련 tests다. Shared route validator, M1/M2, camera 설정, TickPacer, Controller는 이번에 수정하지 않았다. 이미 미커밋이던 launcher/다른 adapter/문서를 함께 stage하지 않았다.

근거 경로는 `results/m3/m3signal-20260929-road15-rgb-01{,-checks,-server}`와 `...-02{,-checks,-server}`다. 각 원본 result/stdout/tick/frame/canonical 진단/source 및 config hash/offline gate/test log를 보존한다. 과거 next-action은 현재 승인이 아니다.

## 7. 최종 종료 관측 — 2026-09-29 20:55:07 KST

**두 번째 서버 PID8144는 정상 WM_CLOSE 요청에도 아직 종료되지 않았다.** `HasExited=false`; ports2000/2001/2002 모두8144소유. Server exit코드는 **NOT_OBSERVED**, port release **FAIL / NOT_COMPLETED**. Windows `Responding=true`는 window/process 상태이며 CARLA RPC 정상이라는 뜻이 아니다. RPC timeout과 별도로 적는다. 새 CrashContext/minidump directory는 없어 이번 실패를 과거 RenderThread Assert/access violation과 동일 signature로 분류할 근거가 없다. Exact render/source trigger **NOT_CONFIRMED**.

Actual1 serverexit0은 확인됐고 Actual2는 잔존한다. 이번 승인에는 강제 프로세스 종료가 제외되어 있어 force kill은 하지 않았다. 정상 종료 요청을 숨기거나 종료PASS로 채우지 않는다. PID8144 종료/port release가 확인되기 전 어떠한 새 서버도 시작하면 안 된다.

**현재 가장 가까운 행동 하나: 잔존한 이 전용 PID8144의 종료 방식(제한적 강제 종료 포함 여부)을 사용자가 결정한다.** 종료가 확인된 이후의 기술 후보만 historical-success empty-road Front RGB positive control이며, 이번 승인으로 자동 진행하지 않는다. Actual예산2/2소진. Full Signal Shadow / HSV / RED-GREEN control은 실행하지 않았다.

최종 재확인 2026-09-29 20:57:56 KST: PID8144 생존, ports2000/2001/2002 점유, server exit observation 파일 없음. 정상 종료/port release는 여전히 미완료다.
