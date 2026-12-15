from pathlib import Path
import hashlib,json

root=Path.cwd();out=Path(__file__).resolve().parent
section='''## 2026-10-13 재개07 — 초기 안정화 경계 수정 / 지형 렌더링 충돌 함수 확인, 유발 원인 OPEN

**오프라인 조사·최소 수정만 수행했다. 서버·Client/RPC·tick·Actor·실제 추론/주행·UAC·시스템 변경 0.** 재개06 `NOT_PASSED`, 정상 FOLLOW `NOT_RUN`, Actor 전체 정리·World 복원 `NOT_CONFIRMED`는 그대로다. 아래는 10월12일 실제 원본을 10월13일까지 분석한 결과이며 새로운 actual 결과가 아니다.

### 먼저 답할 두 질문

1. **안착 전 정상 선행차 검사가 시작되는 연결 문제는 확인됐다.** 공식 `ChangeActorControl.__init__ → ActorControl → ScenarioController.__init__ → claim_session → ProposalLoop.__init__`에서 actuator를 arm하고 바로 센서를 생성한다. 이후 `ScenarioManager._tick_scenario → scenario_tree.tick_once → UpdateAllActorControls.update → ActorControl.run_step → ScenarioController.run_step → ProposalLoop.step`의 최초 `WAITING_FOR_FIRST_TICK → record → ScenarioActuation.step → _collect → _supervise`가 센서 READY 이전에도 lead 3차원 속도를 검사했다. frame54625의 수직속도 −1.47m/s가 기존 0.2m/s 경계를 넘어 중단됐다. 별도의 물리 안정화 확인이 없었던 것이 직접 연결 원인이다.
2. **서버 충돌의 발생 함수·스레드는 특정했지만 최초 유발 원인은 미확정이다.** 덤프와 일치하는 로컬 PDB로 `FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76`을 확인했다. Actor 제거·World 로딩 함수가 직접 faulting 함수라는 증거는 없다. 특정 cleanup 호출, 지도 전환, 객체 수명/경합, GPU/메모리 문제 중 무엇이 이 잘못된 참조를 만들었는지는 OPEN이다. 이 부분을 해결 완료로 기록하지 않는다.

### 저장 원본에서 복원한 사건 순서

| Windows UTC / KST | simulation frame·시각 | 호출·소유권·반환 근거 |
|---|---|---|
| 10/12 14:23:54.125Z / 23:23:54.125 | 해당 없음 | Launcher가 서버 PID15136 생성. 이후 프로세스 하나의 생명주기 |
| 14:28:25.659Z / 23:28:25.659 | frame54521 / 265.373546168s | WSL runtime PID385의 초기 snapshot: Town10HD_Opt, World1907679408203587711, 빈 Actor. Windows wsl.exe PID23424와 구분 |
| 14:28:29.741Z / 23:28:29.741 | frame54612 / 3.786713067s | 공식 지도 로딩 뒤 Town02, World6738867297824399007, 빈 Actor; client/server0.9.16 PASS. 지도 변경 전후 simulation time은 이어 붙이지 않음 |
| 정확한 wall 시각 미기록; 위 로딩 뒤 | 공식 tick 반환54621,54622,54624,54625 | Ego135 생성 뒤 공식 request_new_actor tick, ego준비 tick. lead136 batch의 do_tick 단계는 pacer 파일 밖(54623), 이어 provider tick54624/basic scenario tick54625. 개별 spawn RPC 응답시각은 없음 |
| 정확한 wall 시각·Linux thread ID 미기록 | frame54625 / 4.202518675476313s | arm→full brake, collision137/138 및 GNSS139/IMU140/RGB141/Radar142 생성. 처음부터 sensor lease와 동일 frame이라 WAITING_FOR_FIRST_TICK. lead속도 [0,0,−1.4700001478], ego [0,0,−2.4500002861], gap9.9972709269m. 감독차단, brake API반환 총4회/양의throttle0 |
| 정확한 wall 시각 미기록; 로그·제어흐름 순서만 확정 | 다음 정상 제어 frame 없음 | ProposalLoop 예외제동→close, 프로젝트 센서정리 오류0, worker PID402 exit0. manager/provider 정리 뒤 Runner의 Ego135 destroy가 다시 호출될 수 있는 경로 및 `actor not found` 확인. 완료 Actor 목록 없음 |
| 14:28:39.115~.335Z / 23:28:39 | Unreal crash시 simulation frame 미기록 | PID15136, native thread16828, TaskGraphThreadNP 4. CrashContext/덤프 생성. 서버 로그의 [634]를 CARLA frame으로 취급하지 않음 |
| 14:28:47.896Z / 23:28:47.896 | 미기록 | runtime stderr: 10000ms Client TimeoutException, native exit134. 요청을 시작한 정확한 시각·API는 없음 |
| 14:28:49.295Z / 23:28:49.295 | 해당 없음 | 소유 서버 창 Close 반환true. 당시 PID/리스너가 남아 있었으므로 ‘서버 프로세스가 이미 종료됨’이라고 표현하지 않음 |
| 14:29:39.842Z / 23:29:39.842 | 해당 없음 | 서버 exit3, 이후 supervisor exit1/프로세스·포트0. World 복원 성공 근거 아님 |
| 14:30:40Z 이후 / 23:30:40 이후 | 해당 없음 | 재개06 Windows 원복 및 독립 readback PASS. 이번 작업에서는 재실행하지 않음 |

원본 `observed_at`·UTC·동일 PID로 Windows 시각을 대조했다. pacer의 Linux monotonic ns는 Windows clock과 직접 동기화한 자료가 없어 절대 wall 시각으로 변환하지 않았다. 센서/cleanup 파일 내용에 없는 thread/시각은 임의 보충하지 않았다. native crash 기록이 Client native 종료보다 먼저라는 점은 확인되지만, timeout 요청 시작과 충돌의 인과는 확정할 수 없다. `world-after`/`world-restoration`/runtime result 부재로 실제 복원 호출 진입 여부조차 확정되지 않는다.

### Actor 높이·물리·준비 순서

XOSC는 `CARLA:` 설명에 의해 CARLA 좌표계를 사용한다. Ego (136.501373291,105.449432373,0.5), lead (121.611724854,105.439300537,0.5), yaw −3.140912482rad. 공식 단일 spawn와 batch spawn 모두 비보행 차량 z에 **+0.2m**, 따라서 요청 높이는 **0.7m**다. `physics=off` 없음, 초기 속도0, 새 Ego에는 waitForEgo 분기의 transform/target_velocity/기본control 초기화가 실행되지 않는다. lead는 공식 NpcVehicleControl의 목표0 경로이며 프로젝트가 lead actuator를 소유하지 않는다. Ego의 첫 명시적 제어는 arm의 full brake이고 hand_brake는 지정하지 않았지만, 브레이크가 중력 낙하를 없애지는 않는다.

공식 source와 ticks의 대응으로 Ego 생성 후 동기 step5개(약0.25s), lead batch 생성 후3개(약0.15s)를 재구성할 수 있다. 이는 관측 낙하속도2.45/1.47m/s와도 일치하나 **실제 spawn 시각을 직접 측정한 영수증은 아니다.** t_sim4.20s 전체를 Actor 안착시간으로 보지 않는다. 첫 표본의 Ego/lead z0.381500/0.582400m, 차체 아래 꼭짓점 z0.385207/0.586106m는 저장된 road12 평면 z0 위에 있었다. 정확한 wheel 접촉·충돌 mesh 높이는 이번 raw에 없으므로 접지 완료를 주장하지 않는다.

동일 XY/yaw의 과거 M3 `m3d2-20260927-stopped-lead-04`, frame5455에서는 두 차량 z0.214756429m와 lead속도0이 기록됐다. `m1_adapter.prepare`는 Ego full brake 후20tick, 기존 M3 front startup은 lead 생성 후30개 정적 tick을 거쳤다. M4는 이 대기 구조를 재사용하지 않고 공식 생성 직후 바로 감독했다. **정상 안착 중이었을 가능성은 강하지만, 좌표 오류/지면 오류 또는 물리 엔진 결함을 덤프 없이 수직속도만으로 확정하지 않는다.** 좌표·물리·시나리오는 수정하지 않았다.

### 미니덤프 분석 — 함수명은 추측이 아님

`resume-06/unreal-crash/inventory.json`의 크기/SHA256를 재검증했다. dump595343bytes, CrashContext75102bytes, ini112bytes 모두 그대로다. 덤프 SHA256 `c223fa46d998e8fe1c98591e0cd2546be2acf678aaa1c7c599ea309b21b04697`. CrashContext의 UTF16 원본을 디코딩만 했고 수정하지 않았다.

PATH/일반 SDK 위치에서 cdb/WinDbg/dumpchk/lldb 실행파일은 확인하지 못했다. 대신 이미 설치된 `C:/Windows/System32/dbghelp.dll`과 CARLA 옆 **838332416byte PDB**를 사용했다. 새 설치·symbol download·서버 실행·live attach·외부 업로드 없음. 덤프 CodeView와 PDB stream1의 GUID `4d1d5fa3-51de-469f-99b3-cddee0ccb5dd`, Age1을 독립적으로 일치 확인했다. 심볼 경로는 그 로컬 폴더만 명시하고 exact-symbol 옵션으로 조회했다.

- exception **0xC0000005**, 읽기 대상 **0x00000001000002e0**.
- exception instruction **0x00007ff7ab281d26**, exe base **0x00007ff7a8f50000**, offset **0x2331d26**.
- crash thread **16828 / TaskGraphThreadNP 4**, PID15136, seconds since start275.
- Unreal가 저장한 PCallStack: `FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76 → TGraphTask<…>::ExecuteTask+0x1cc → FTaskThreadAnyThread::ProcessTasks → ProcessTasksUntilQuit → FTaskThreadBase::Run → FRunnableThreadWin::Run/GuardedRun`.
- 같은 CrashContext의 RenderThread1 주소는 `FLandscapeRenderSystem::BeginRenderView`, `FLandscapePersistentViewUniformBufferExtension::BeginRenderView`, `FDeferredShadingSceneRenderer::RenderPrePass/Render_CARLA`로 해석됐다. GameThread는 `GameThreadWaitForTask/FEngineLoop::Tick` 대기 경로다.

이는 **저장된 Unreal 스택을 심볼화한 결과**이며 전체 메모리를 새로 unwind하거나 포인터의 생성·해제 이력을 복원한 결과가 아니다. 지형 렌더링 작업에서 잘못된 읽기가 발생한 사실까지 확정한다. 현재 자료로 Actor 제거, 지도 복원 또는 센서 callback 종료를 최초 유발 원인으로 지정할 수 없다. 메모리 통계만으로 OOM/드라이버 오류를 확정하지 않는다. 이전 환경B `0xC0000409/ucrtbase.dll` 사건과 별개다.

분석 코드·전체 주소/함수 대응은 `resume-07/inspect_dump.py`, `dump-analysis.json`에 보존. 형식/API 근거: [Microsoft MINIDUMP_EXCEPTION_STREAM](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_exception_stream), [MINIDUMP_MODULE](https://learn.microsoft.com/en-us/windows/win32/api/minidumpapiset/ns-minidumpapiset-minidump_module), [SymFromAddr](https://learn.microsoft.com/en-us/windows/win32/api/dbghelp/nf-dbghelp-symfromaddr). 사용자 덤프 내용은 웹으로 전송하지 않았다.

### 실제 수정 범위

| 파일·함수 | 변경과 불변 경계 |
|---|---|
| `src/autonomy/adapters/scenario_preparation.py:ActorPreparation.observe` | 새 작은 M4 준비 guard. ACTOR_CREATED→PHYSICS_SETTLING→PRE_DRIVE_READY. 기존 정지기준 **두 차량 3D속도≤0.2m/s 연속1s**(dt0.05에서21표본), 기존 준비예산 **2s**를 제한으로 사용. 안정 표본이 끊기면 유지시간 재시작. 위치 연속성≤0.2m는 v_stop×hold이며 수평이동 예산은 기존 초기배치±0.5m를 각 차량에 적용. 수평속도>0.2, 비유한값, road12/lane−1 차체 이탈, 저장된 지면0~공식 spawn0.7m 범위 이탈은 준비실패. 이 높이 범위는 접지 센서/실제 안전 검증이 아님 |
| `scenario_actuation.py:step/_supervise/_collect/_record` | live 준비 guard가 있는 동안만 3D lead정지 검사를 별도 준비검사로 대체. 충돌·차체·최소gap·불필요 traffic 검사는 계속 활성. 준비 완료 후 기존 STATIONARY_LEAD_MOVED 그대로 적용. ready 제안으로 준비단계를 우회하면 중단. full brake/기존 normal core 불변. UTC/monotonic/PID/thread/원본 pose·속도와 준비상태 기록 |
| `scenario_session.py:ProposalLoop.__init__/step/_start_sensors/close` | 안정화 중 센서생성·센서 read를 미뤄 다음 SR tick을 기다리는 교착 방지. 매 호출 fullbrake 후 반환, 추가tick/sleep0. 안정화 완료 시 센서를 생성하고 그 시각으로 **기존 ReadinessGate를 그대로** 시작. 이어 SENSOR READY→기존 lead 준비→정상 core. 준비중 중단은 센서 NOT_CREATED로 구분. 준비 정지는 정상 FOLLOW 성공 표본0 |
| `scenario_runtime.py:runner_type/_cleanup/execute` | 실제 Runner가 준비 guard를 반드시 주입(실제 승인 JSON으로 끄는 옵션 없음). manager/provider cleanup을 정상/예외 경로에서1회만 수행. Provider가 Ego/lead 삭제의 단일 소유자이며 Runner의 2차 Ego삭제 목록 제거. fresh Actor조회에 Ego가 남거나 응답이 없으면 미확인 오류 기록, 재삭제/지도변경 성공 추정 금지. 반환없음에 대해 cleanup 무한재시도 없음 |
| `scenario_lifecycle.py:LifecycleJournal/restore_world` | 정리/복원 STARTED·RETURNED·FAILED를 UTC/monotonic/PID/thread와 함께 flush/fsync. 최종 map/settings/weather/view 복원 소유자는 project runtime 하나. SR의 async 전환은 기존 cleanup 역할, Supervisor는 World RPC 없음. 지도 로딩 후 World 재취득, 초기값은 값 객체만 보관, 잔여Actor가 있으면 load 금지, 기존 compare_snapshots 재조회 성공만 RESTORE_VERIFIED. 이전 cleanup timeout이면 추가 RPC 없음. timeout은 RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE |
| `scripts/invoke_m4_scenario_session.ps1` | future native abort로 result가 없으면 consumed receipt를 보고 INCOMPLETE_NO_RESULT. 별도 external 복원판정 생성; 프로세스·포트0을 복원PASS로 간주하지 않음. raw result를 만들지 않음 |
| `tests/test_scenario_resume07.py`, `tests/test_scenario_runtime.py` | 준비·정리 두 경계 집중 대역검사 및 actual Runner의 준비정책 주입 assertion 추가 |

공식 ScenarioRunner source/commit은 그대로다. borrowed Ego·lead를 프로젝트 actuator/sensor lease가 직접 destroy하지 않는다. callback close flag→stop→owned sensor destroy를 유지하며 기존 late callback 검사도 통과했다. 다만 원본은 callback in-flight 전부의 종료나 wheel 접지를 증명하는 자료가 아니고, 이번 대역검사도 이를 actual PASS로 대체하지 않는다. 모든 소유 센서·worker 정리는 차량정리/지도복원보다 앞선다. manager의 terminate→ScenarioController.reset→ProposalLoop.close는 idempotent이며 ScenarioSession.close는 등록만 해제한다. 복원 후 남아 있는 예전 World 참조에 새 API를 호출하지 않고 pacing 파일만 닫는다. Client는 같은 runtime 소유이며 새 Client/재접속 경로를 추가하지 않았다. native abort 시 Python finally 자체가 실행되지 않을 수 있으므로 상위 프로세스의 미확인 판정이 필요하다.

### 검증·보존·한계

최종 Python **17 PASS / exit0**(신규 경계11 + 선택한 기존회귀6), PowerShell 구문 및 외부 복원판정 **3/3 PASS / exit0**. 낙하중제동, 연속안정/재이동차단, timeout·위치·비유한 실패, sensor 생성 지연/기존 readiness→core 연결, 중복/예외정리, 응답소실과 새World 재취득, cleanup 미확인 성공금지를 확인했다. 원본 76개 전체는 반복하지 않았다. 모두 명시적 테스트 대역이며 실제 복원·주행 실증이 아니다. 작은 첫 오류들은 `tests-first/second/third.log`에 그대로 보존했다: 테스트 EgoEstimate 생성자 순서/인수와 불변 tuple 직접수정 오류, 첫 실행의 import된 unittest class11개 중복수집을 바로잡았다. 제품 계약이나 판정기준을 바꿔 통과시킨 것이 아니다. 최종명령/전체결과 `tests-final-17.log`, 상위검사 `check-supervisor.ps1`/`supervisor-tests.log`.

새 실제 실행0. 지형 렌더링 crash 유발 원인 OPEN, 수정효과 실제검증 NOT_RUN. 18s 시나리오 종료·2s lead준비·freshness·최소/최종gap·평가기준 그대로이며 물리준비는 그18s 안의 별도 선행 단계다. 이를 더 긴 정상 주행 평가창으로 변경하지 않았다. GT는 준비와 독립감독에만 사용한다. Baseline/Behavior/FOLLOW·ROS2·PI·환경B·시나리오/센서설정은 변경하지 않았다. V1/기존 V2 원문·과거actual/덤프 보존은 `preservation-after.json`과 `document-preservation.json`으로 대조한다. HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce 유지; commit/push/Notion0.

### 다음 실제 실행 전 조건과 다음 작업 하나

**현재 바로 정상 FOLLOW 시험을 재개할 준비가 됐다고 판정하지 않는다.** 새 실행은 별도 지시가 필요하다. 다음 작업 하나로 **양의throttle을 닫은 Actor 안정화→센서준비→정리·World 복원 단일 진단의 범위 검토**를 권한다. 확인된 준비순서 수정과 새 단계영수증으로 어느 단계가 반환됐는지 확인하는 목적이며 crash가 해결됐다는 가정에 따른 재시도가 아니다. 이번 작업에서는 그 진단 실행부 추가나 실제 실행도 하지 않았다.

그 전에 기존 소유권/프로세스/포트/버전·지도·새승인 게이트, 정확한 소스manifest, 기존 장애수집·원복 준비가 충족돼야 한다. 실행 시 두 Actor 연속안정·위치와 새센서 frame/time·최초READY를 먼저 확인하고, 센서/worker→SR Provider 단일삭제→Actor목록→지도 복원 START/RETURN→새World 재조회 비교를 전부 남겨야 한다. 비정상 서버종료/복원 미확인은 즉시중단·원본보존이며 성능시험으로 넘어가지 않는다. 지도/렌더링 설정 임의 변경이나 새 crash 반복 수집을 자동 수행하지 않는다.

---

'''
handoff='''## 2026-10-13 최신 — M4 재개07 오프라인 수정 / 지형 렌더링 충돌 유발 원인 OPEN

**새 서버/Client·RPC/tick/센서·주행/UAC/시스템변경0. 재개06 NOT_PASSED, 정상 FOLLOW NOT_RUN, Actor전체정리·World복원 NOT_CONFIRMED 유지.**

확인된 준비문제: 공식 z0.5+0.2 spawn 후 `ProposalLoop.step(WAITING_FOR_FIRST_TICK)→record→ScenarioActuation.step/_supervise`가 안착확인 없이 lead3D속도1.47m/s를 정지위반으로 차단했다. t_sim4.20s는 Actor나이가 아니다. M4 actual Runner에 ActorPreparation을 필수연결: fullbrake 중 두차량3D≤0.2m/s 연속1s/제한2s, 기존배치·도로범위/수평이동·유한값 검사, 이후 센서생성→기존ReadinessGate→lead준비→core. SR tick 단일소유/추가tick0, GT는 준비감독만. 정상 STATIONARY_LEAD_MOVED·FOLLOW/Baseline/센서·평가기준 불변.

새 덤프분석: 로컬 PDB GUID/Age가 덤프와 일치. 0xC0000005 read0x1000002e0, exe+0x2331d26 = **FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76**, thread16828 TaskGraphThreadNP4/PID15136. 저장된 RenderThread도 지형 렌더링 경로. 발생함수는 확정, 최초 잘못된 참조를 만든 원인은 OPEN. cleanup/World전환 인과·OOM/GPU오류 미확정, 이전0xC0000409와 별개. 새설치/심볼다운로드/덤프외부전송 없음.

정리수정: SR manager/provider1회, Provider가두차량삭제 단일소유, cached Ego2차삭제 차단 및 Actor재조회. 프로젝트는 센서/워커만 정리. World최종복원 runtime단일소유/지도로드뒤World재취득/기존비교필수. 각호출 UTC·monotonic·PID·thread START/RETURN/FAIL 기록. 서버응답소실은 RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE, native abort result부재는 INCOMPLETE_NO_RESULT로 별도 기록(과거raw수정0). 프로세스/포트0≠World복원PASS.

최종 **Python17PASS + PowerShell복원판정3/3PASS·구문PASS**, 명시적 대역/새actual검증아님. 최초fixture오류도 보존, 전체76반복0. 수정: scenario_preparation/lifecycle 신규, scenario_actuation/session/runtime, invoke_m4_scenario_session, 관련tests. 보고서 [M4_SYSTEM_INTEGRATION_2026-10-12.md](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md) 상단. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-07/`의 dump-analysis.json/inspect_dump.py/tests-final-17.log/supervisor-tests.log/보존대조. 실제원본은 resume06/동일Run의-checks/-server 및 unreal-crash 그대로.

다음 하나: **새 승인 전 무가속 Actor안정화→센서준비→정리·World복원 단일진단 범위 검토**. crash해결/정상FOLLOW재개가능으로 선언하지 않음. 이번지시로추가실행금지. V1 SHA256 fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94/519340bytes, 과거V2·기존미커밋·raw/FAIL 보존, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce/commit·push·Notion0. DDS기존PASS·실제경로미경유/M4미완료·속도제어PAUSED/C1–C3FAIL/C4actual미검증/환경B CLEAR·EXECUTE NOT_READY 유지.

---

'''
status='''## 2026-10-13 최신 — M4 재개07 오프라인 경계 수정

Actor안착 전 정지lead검사를 시작한 연결문제 확인·M4준비단계 분리. 두Actor 3D≤0.2m/s 연속1s/제한2s→센서생성·기존readiness. 정리Provider단일소유/World복원단계 영수증·서버불능 미확인 판정 추가. Python17PASS/상위복원3사례PASS(모두대역). 로컬일치PDB로 서버충돌 지점 FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76 확인, 유발원인OPEN. 이번서버/RPC/주행0; 재개06 NOT_PASSED/FOLLOW NOT_RUN/World복원미확인 유지. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 과거FAIL·미커밋·V1/원본 보존, commit/push/Notion0.

---

'''
next_action='''## 2026-10-13 최신 — 다음 하나는 무가속 준비·복원 단일진단 범위 검토

재개07 오프라인 준비/정리경계 수정 및 관련17PASS/상위3사례PASS. 새 actual 승인 없음. 지형렌더링 함수 내 ACCESS_VIOLATION까지 확인했지만 유발원인은 OPEN이며 정상 FOLLOW 재개준비 완료로 판정하지 않는다. 다음은 양의throttle차단 Actor안정화→센서준비→정리/초기World복원을 한 세션에서 확인할 진단의 승인범위 검토다. 새설정/실행부 추가·서버시작은 현재지시 밖이다. 실행시에는 각 START/RETURN, Actor재조회, World재조회비교가 필요하며 crash/복원미확인에서 중단한다. 기존 보호·센서/PI/평가기준을 바꾸지 않는다. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

'''
records={}
def update(name,text,prepend=True):
    p=root/name;before=p.read_bytes();new=text.encode('utf8')
    p.write_bytes(new+before if prepend else before+b'\n'+new)
    after=p.read_bytes();assert after.endswith(before) if prepend else after.startswith(before)
    records[name]={'old_bytes':len(before),'old_sha256':hashlib.sha256(before).hexdigest(),'preserved_exactly':True,'mode':'prepend' if prepend else 'append'}
update('docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',section)
update('CHATGPT_HANDOFF_V2.md',handoff)
update('STATUS.md',status);update('NEXT_ACTIONS.md',next_action)
update('docs/DEVELOPMENT_LOG.md','''\n## 2026-10-13 — M4 재개07 오프라인 안정화·복원 경계

재개06 최초낙하 감독문제 확인 후 물리준비→센서준비 분리, SR Provider 단일Actor정리, 단계별복원영수증/서버불능 미확인 처리. 로컬덤프와PDB일치로 지형렌더링 AnyThreadTask+0x76/thread16828 확인; 최초유발원인은OPEN. 최종Python17PASS/PowerShell3사례·구문PASS, 최초fixture오류도보존. CARLA/RPC/관리자/시스템변경0. 실제FOLLOW NOT_RUN·재개06NOT_PASSED·World복원미확인 유지. [분석/수정/타임라인](M4_SYSTEM_INTEGRATION_2026-10-12.md), 근거 resume-07. V1·과거실험/덤프·미커밋보존, commit/push/Notion0.
''',False)
update('docs/DECISIONS.md','''\n## 2026-10-13 — M4 Actor 물리준비와 정상 센서제어의 검사시점 분리

재개06은 공식spawn+0.2m 이후 최초tick에서 수직낙하를 정상정지lead위반으로 판정했다. actual Runner에는 두Actor≤0.2m/s 연속1s/준비제한2s 및 기존배치·차체범위 guard를 필수주입하고, 안정화 확인후 센서lease와 기존ReadinessGate를 시작한다. 준비 중 추가tick/수면/GT정상제어입력/기준완화0. 센서유효성·정상정지판정은 그대로다.

공식Provider가 두차량을삭제하므로 Runner의 중복Ego삭제를 막고 미제거는오류로기록한다. map/settings/weather/view 최종복원은 runtime단일소유, 단계영수증과현재World재취득·기존비교로만성공을판정한다. 서버응답소실/원본부재를PASS로승격하지 않는다. 지형렌더링 충돌함수만확정했으므로 랜더러설정/좌표/물리/안전기준은추측변경하지않는다. [재개07 근거](M4_SYSTEM_INTEGRATION_2026-10-12.md).
''',False)
(out/'document-preservation.json').write_text(json.dumps(records,indent=2),encoding='utf8')
print('Saved existing report, active V2, STATUS/NEXT; appended DEVELOPMENT_LOG/DECISIONS. Old bytes preserved.')
