# Signal RGB recovery — RHI record-only, 2026-09-28

**RGB 복구 미달성. 이번 요청의 fresh session 2회 모두 사용했고 추가 실행하지 않았다.**

`rgb-recovery-02 = FAIL — server RenderThread Assert / Pure virtual function`.
`rgb-recovery-03 = FAIL — route-map canonical s preflight`.

과거 `rgb-recovery-01 = BLOCKED / RHI UNVERIFIED`는 별도 승인·별도 시도이며 그대로 보존한다. M2 COMPLETE 및 앞차 LIMITED FIRST INTEGRATION COMPLETE 유지. Signal RGB/HSV/RED stop/GREEN restart 성공을 주장하지 않는다.

## 정책 변경과 최소 수정

사용자의 새 지시에 따라 RHI 미확인 hard gate를 **RECORD_ONLY**로 바꿨다. `scripts/run_m3_signal_recovery.py`의 `ACTUAL_RHI_UNVERIFIED` 예외를 제거하고 requested/observed/verification을 원본 그대로 result와 scenario에 기록한다. Launcher/호출 경로에 같은 hard gate가 남아 있지 않음을 검색 확인했다. 서버 연결/초기화 오류, actor/port 소유권, output exclusive creation, route validation은 유지한다.

신호 대상은 새 session의 inspect 결과와 정적 metadata 전체를 비교한다. Session-local `signal_id`만 정적 비교에서 제외하고 실제 선택된 ID를 새 `selected-target.json`에 저장한다. Road/lane/좌표/s/lamp geometry/기타 static field는 exact comparison, container normalization만 적용한다. 수치 tolerance를 바꾸지 않았다.

기존 recovery adapter/queue16/history64/최대40 acquisition ticks/RED60-YELLOW60-GREEN60/transition5/calibration5–31/holdout32–59를 재사용했다. Camera spawn/listen ON, GNSS/IMU 유지, no-follow/no-catch-up/.05s/stationary brake. RGB default/config/mount/lens, Controller/Behavior/Localization/route gate 수정 없음. GT는 scenario/evaluator만 허용. New framework, 설치, 추가 detector 없음.

이전 테스트 source115 SHA256 모두 일치 확인 후 변경했다. 신호 관련 **64/64 PASS, exit0** (기존60 + 신규4): UNKNOWN이어도 main/prepare/collection/writer 정상, UNKNOWN을 VERIFIED로 바꾸지 않음, UNKNOWN에서 접속/prepare 실패 보존, session ID와 정적 geometry 분리. 기존 실제 writer·실패 finally·동일frame·exclusive output·method/property·RGB default regression 포함. 전체 Windows/WSL 반복 없음.

HEAD `ef35b7533a1157d5beb89fada2f5000e8d6258eb` / main. 각 run의 `-checks/source-before.json`에 source115 hash, approved-config 및 실제 프로세스 명령행을 보존했다. 두 actual 사이 코드 변경 없음. Commit/push/staging/Notion 없음.

## 공통 실행 구성

Windows Python3.12.14/CARLA0.9.16, canonical Shipping executable. 실제 PID 명령행에 `-dx11`, 상충 `-dx12` 없음. Windowed1280×720/Low/nosound/Hidden launch 및 stdout/stderr/log 인자 유지. Actual RHI startup declaration은 두 실행 모두 미확인. DLL 로드로 확정하지 않는다.

각 fresh server는 처음 Town10HD_Opt였고 기존 observer로 Town02 explicit load **각1회**, 그 뒤 async/null/rendered/actor0를 확인했다. Runtime 전 대상 참조를 새로 확보했다. 최초 성공/실패 RGB 설정 전체 비교는 직전 [보고서](M3_SIGNAL_RGB_RECOVERY_2026-09-28.md)의 결과를 재사용하며 다시 튜닝하지 않았다.

## Attempt 1 — `m3signal-20260928-rgb-recovery-02`

### 시간순 evidence (KST)

| 시각/경계 | 실제 결과 |
|---|---|
| 12:51:43.677672 | Fresh PID14632 시작, process/port0 확인 후 canonical launch |
| 12:52:39.734031 | Runner 시작. Static target road5/lane-1/actor28 일치 |
| Signal setup | group [28,29,30]. 전체24 traffic lights의 state/timing/frozen baseline 저장, global freeze 요청 |
| Base prepare | settling20/20, frames11630–11649, follow OFF |
| Full prepare | ego135/collision136/GNSS137/IMU138/RGB139. RGB parent135/aliveTrue/listeningTrue, listen1 |
| Runtime1 | frame11650, sim25.11438362672925s, GNSS+IMU pair 수신, RGB0 |
| Runtime2 | frame11651, sim25.164383627474308s, GNSS+IMU pair 수신, RGB0 |
| Runtime3 | world.tick(10) timeout. RGB max40 window 중 2tick만 완료; FIRST_RGB_NOT_RECEIVED40tick 만료와 구분 |
| 12:53:45.585708 | Runner FAIL result 정상 저장, exit1. Cleanup/post도 실패 기록 |
| 12:54:10.225487 | 소유 UnrealWindow에 정상 WM_CLOSE 전송. 강제 종료 없음 |
| 오류 창 | `Pure virtual function being called while application was running (GIsRunning == 1).` 기록 |
| 12:54:50.091685 | 증거 저장 후 오류 dialog에 정상 WM_CLOSE |
| 12:54:50.293286 | 새 CrashContext 생성. XML+minidump는 읽기 전용 |
| 12:56:50.539322 | Supervisor가 server **exit3** 관측 |
| 12:57:46.048631 | CARLA process0, ports2000–2002 해제 확인 |

RGB callback0 / image0 / valid payload0 / first RGB frame,time 없음. RED/YELLOW/GREEN 자료0/0/0, selected 이미지와 ROI overlay 없음. GNSS/IMU missing/duplicate/out-of-order/callback_error0, raw4 measurements=2pairs. Color phase 진입 전 failure다.

### 실패 계층과 renderer evidence

새 artifact: `UE4CC-Windows-853DDDFA4D4FA1D96060D49B6DC1B161_0000`.

- CrashType **Assert**, ErrorMessage **LowLevelFatalError Line475 / Pure virtual function being called**.
- Crashed thread **RenderThread 1**, thread ID8712.
- PCallStack 첫 executable offsets `+0x2e63aac`, `+0x2e62c5d`, `+0x1bcb3a6`; source-level 함수 추정하지 않음.
- **GameData `RHI.RHIName = D3D11`**가 crash 후 확보됐다. Startup `UNVERIFIED` 기록을 덮어쓰지 않고 `renderer-postcrash.json`에 확인 시점과 근거를 별도 기록한다. 단순 `-dx11`/DLL 기반 주장이 아니다.
- 과거 null EXECUTE/READ access violation과 이번 **pure-virtual Assert**를 같은 exception으로 합치지 않는다. 일부 module offset이 겹쳐도 exact root cause=NOT_CONFIRMED.
- Startup/material log에는 `M_BuildingMaterial`의 non-external Texture2D sampler 경고가 있다. 이것을 crash 원인으로 확정하지 않는다.

이 시도는 Python serializer/ownership/RHI gate 실패가 아니다. RGB spawn/listen 이후 서버 RenderThread failure로 acquisition이 중단됐다. Color classifier는 아직 실행되지 않았다.

### Cleanup 한계

Destroy139/138/137/136/135 모두 false, cleanup tick/restore_view/restore_settings RPC timeout. Post independent server_version RPC도30초 timeout. 따라서 owned absence/global signal/settings/weather/spectator restoration은 **미확인/실패**다. `signal_restore_errors=[]`는 async 요청에서 즉시 예외가 없었다는 의미일 뿐 global restore PASS 증거로 사용하지 않는다. 강제 종료 없이 서버 자체 crash exit3 후 process/ports0만 확인했다.

## Attempt 2 — `m3signal-20260928-rgb-recovery-03`

첫 시도의 실제 server/render failure와 종료·포트 해제 후 승인된 **scene-only bypass**를 선택했다. 저장 candidate15개 중 road5 제외, 기존 B4F 실제 RGB 시작점까지 거리로 비교했다. 가장 가까운 후보 actor34/road15/lane1은67.731580m, 차순위 actor35는87.233077m, actor30은90.981613m.

사전 config `-03-checks/selected-static-target.json`:

- start CARLA xyz `(189.70018005371094,147.37142944335938,0)`.
- Internal yaw `-1.572154805266946 rad`, width4m, 9 route points.
- stop `(189.6815948486328,169.3745880126953,0)`.
- lamp world geometry8vertices를 파일에 고정. 같은22m approach 생성 방식, stationary brake.
- 동일 client/camera/DX11 요청/no-follow/수집 코드. Session-local target34, group [34,35,36].

| 시각/경계 | 결과 |
|---|---|
| 12:58:17.540938 | Fresh PID9200 시작 |
| 12:59:11.873869 | Runner 시작, static whole-geometry match PASS, 전체24 signals 저장/freeze |
| Base prepare preflight | `Route map mismatch: point 0: canonical lane/s/junction/width` |
| 결과 | Ego/sensor spawn0, settling0, runtime0, RGB listen/callback0. Renderer RGB boundary NOT_EXERCISED |
| 12:59:18.290539 | FAIL 저장, runner exit1. Cleanup/restoration PASS |
| 12:59:58.551949 | 정상 WM_CLOSE |
| 13:00:00.087728 | Server **exit0** 관측 |
| 13:00:19.220783 | Process0/ports released |

전체24 signal baseline/post 값 일치, settings/weather/spectator 복원 및 독립 post Town02/async/null/rendered/actor0 PASS. 새 crash artifact0. Actual RHI는 이 session에서 **UNVERIFIED** 유지; 첫 서버의 D3D11 값을 두 번째로 전이하지 않는다.

### 서버 종료 후 offline 진단

설치 `Town02.xodr`로 local `carla.Map`을 만들었다. **Client/RPC/서버 실행 없이** 기존 gate를 그대로 호출해 같은 failure를 재현했다. XODR hash `953c05f17def231239ffcadba3307628a82d0d335b67b4e29c3098f7aed1dd7d`.

Point0 stored s `33.71586351993748m`, canonical returned s `33.71586227416992m`, 차이 `-1.2457675566679427e-6m` = **-1.245768µm**. 기존 S_TOLERANCE_M=`1e-6m`를 넘는다. Returned road15/lane1/nonjunction/width4는 일치한다. Point1도 같은 차이, 나머지7개는 약0.661581µm다. 상세 `offline-canonical-diagnosis.json`.

따라서 현재 evidence에서 특정 geometry/identity 이탈보다 canonical s 숫자 왕복 경계가 직접 rejection을 설명한다. Runtime의 실제 rejected target 세부값은 로그에 없으므로 이 수치는 **동일 설치 지도 기반 offline 재현값**으로 구분한다. 이번에 tolerance/route/position을 고치지 않았다.

대체 후보는 stop/topology 조건과 static geometry 일치로 골랐지만 **full canonical route gate를 server 시작 전에 통과시키지 못한 준비 부족**이 있었다. 그 결과 두 번째 예산은 RGB boundary에 도달하지 못했다. 두 번째 실패 후 추가 세션으로 보충하지 않았다.

## 독립 최종 판정

| 항목 | Attempt1 / recovery02 | Attempt2 / recovery03 |
|---|---|---|
| 서버 기동 | PASS | PASS |
| 서버 runtime | RenderThread Assert / FAIL | route preflight 종료, RGB 운영 NOT_RUN |
| RHI requested | dx11 | dx11 |
| RHI observed | 초기UNVERIFIED → crash artifact D3D11 | UNVERIFIED |
| RGB acquisition | FAIL, callback0 | NOT_REACHED |
| RGB frame/time 정합 | NOT_EVALUATED | NOT_EVALUATED |
| ROI / color data / HSV | NOT_RUN / 0·0·0 / NOT_RUN | NOT_RUN / 0·0·0 / NOT_RUN |
| Cleanup / restoration | FAIL / UNVERIFIED | PASS |
| Server exit / ports | exit3 / released | exit0 / released |

대표 원본 이미지/ROI overlay 경로는 **없다**. Calibration/holdout를 GT label이나 합성 이미지로 대체하지 않았다. Empty rows에서 원본 `evaluator_label_matches=true`가 나오더라도 실제 정합 PASS로 해석하지 않는다. 별도 assessments에 NOT_EVALUATED로 명시했다.

**현재 바로 신호 개발을 이어갈 수 있는 실제 RGB 운용 구성은 아직 확보하지 못했다.** DX11 요청만으로 이 scene의 crash가 해소되지 않았으며, 다른 scene의 RGB 동작은 아직 미검증이다. 원래 road5 결함 해결/렌더 root cause 확정/Full Signal PASS를 주장하지 않는다.

## 보존 및 다음 행동 하나

각 run 원본 result/metadata/raw-sensors/empty image inventory/tick log/source manifest/commandline을 보존했다. `.dmp`는 원본 위치에서 읽기 전용, Git 제외. 과거 recovery01 및 모든 이전 signal FAIL/PASS도 그대로다. 이번 실제2회 이후 추가 실행/수정후 재실행 없음. No commit/push/Notion, staged0, unrelated 보존.

다음 행동 하나: **road15 대체 접근로의 canonical s 직렬화 왕복 경계를 offline에서 최소 보완하고, 전체 route preflight를 실행 전 통과시키는 것**. 아직 수정하지 않았으며 실제 재수집에는 새 승인이 필요하다. RHI 확인만을 위한 새 서버나 driver/engine 설치를 제안하지 않는다.

검산 완료: 과거 evidence250개 hash 불변, 이번 source115개 실행 전후 불변. `-02-checks/integrity.json` 참조.
