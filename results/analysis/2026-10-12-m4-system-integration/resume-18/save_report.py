from pathlib import Path
import json

root=Path.cwd()
out=root/'results/analysis/2026-10-12-m4-system-integration/resume-18'
section='''## 2026-10-13 — M4 재개18: 정상 명령 readback·FOLLOW_ACTIVE 종료 경계 오프라인 보완

**두 경계를 구현하고 오프라인 검증했다. 정상 FOLLOW의 다음-frame 명령 확인/불일치 제동과 FOLLOW_ACTIVE 기준 최대18 simulation초 종료가 프로젝트 코드 및 공식 SR 대역 경로에서 PASS다. 실제 CARLA 보장은 아직 NOT_VERIFIED, 정상 FOLLOW actual은 NOT_RUN이다.** 이번 서버·Client/RPC·실제추론·UAC·시스템변경·주행·Git commit/push·Notion 변경 모두0. 재개16 BRAKE_ONLY actualPASS, 재개17 PREFLIGHT_BLOCKED와 과거 실패를 그대로 유지한다.

### 구현과 명령 확인

- `src/autonomy/adapters/scenario_actuation.py`: `_apply`가 요청frame/시각/명령을 pending으로 보관하고, `confirm_previous`가 **ScenarioRunner의 다음 기존 tick(n+1, +0.05s)**에서 `get_control`을 비교한다. 앞뒤 World snapshot이 동일해야 하며 session/World/Actor/writer를 재검사한다. 같은frame의 정상 가속 확인·중복정상명령, 누락frame, 조회예외, NaN/Inf, 값/flag 불일치는 차단한다. arm 직후 같은frame에는 준비제동만 허용한다.
- CARLA0.9.16 `Vehicle::GetControl`은 episode ActorSnapshot의 control을 반환한다. 즉 apply 직후 호출만으로 확인할 수 없다. [공식 Vehicle.cpp](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/Vehicle.cpp)와 [VehicleControl.h](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/rpc/VehicleControl.h)를 근거로 다음frame 검사를 선택했다. cache 일치는 제어값 확인이며 차량의 물리적 정지/가속 성공 자체가 아니다.
- throttle/brake/steer 비교는 CARLA 조향 부호 변환 이후 **절대오차1e-7, 상대오차0**(float32 직렬화 정밀도), hand_brake/reverse/manual_gear_shift는 정확히 false. 자동 변속 gear는 요청한 수동기어가 아니므로 값만 기록하며 임의로0과 같다고 요구하지 않는다. 실제 mismatch 로그는 expected/actual/flags와 실패frame을 남긴다.
- 직전 정상명령 확인 전 다음 양의 throttle은 허용하지 않는다. 평가 StopSample도 해당 명령의 다음frame 확인 후에만 누적한다. 불일치·센서실패는 즉시 기존 full brake 요청으로 대체하고, 다음 **기존 SR tick 하나**에서 이 제동을 확인한다. 제동 미확인·조회실패는 NOT_PASSED, 자동재시도/추가tick/sleep 없음. 기록 IO 실패도 제동 요청을 막지 않도록 finally로 보호했다.
- `normal_stop_candidate`는 기존 접근·moving·센서/GT≤0.2m/s 연속1초·최종gap 조건/오류없음과 명령확인을 모두 요구한다. `check_terminal_safety`는 마지막 제동확인 tick에서 기존 GT 안전검사를 다시 사용하고 늦게 도착한 충돌도 수거한다. 제동 readback 성공과 안전성공을 구분한다. 정상 BRAKE_ONLY 경로와 friction/Actor/World 소유권은 유지했다.

### FOLLOW_ACTIVE·단일 종료 책임

- `src/autonomy/adapters/scenario_session.py`: ActorPreparation→센서/인지 ReadinessGate→유효lead→기존 core/독립안전검사/명령요청 성공 후 **FOLLOW_ACTIVE**를 한 번 기록한다. `normal_start`와 새 `FollowTermination.start`는 동일 clock이다. 낮은 요청상한 때문에 Behavior enum이 CRUISE여도 유효lead와 lead_gap_limit를 유지한 정상 센서제어 진입이 원점이며, 정지 성공은 계속 FOLLOW를 요구한다.
- 새 `src/autonomy/adapters/scenario_termination.py`의 `FollowTermination`이 유일한 종료 판정 책임자다. `elapsed_follow=current_sim_time-start`이며 준비시간은 제외한다. 미진입이면 시계 없음/FOLLOW NOT_RUN; 기존 Actor2초·센서초기화·lead2초 제한은 유지한다. 중복 activate는 원점을 바꾸지 않는다.
- 정상정지 조건 충족→`NORMAL_STOP_CANDIDATE`; 시작+18초에 미충족→`TIME_WINDOW_EXPIRED/NOT_PASSED`; sensor INVALID/STALE·명령불일치→`SAFETY_ABORT/NOT_PASSED`. stop candidate는 아직 전체 PASS가 아니며 Actor/World/서버/Windows 복원 gate가 모두 필요하다. 정상 관측창 만료 tick에서 제동을 요청하고 **다음0.05초 tick은 제동확인 전용**으로 사용한다. 관측창을18.05초로 연장하거나 그때 정상명령을 생성하지 않는다.
- 제동 확인 뒤 `ScenarioManager.stop_scenario()`를 정확히 한 번 호출한다. 공식 manager run loop가 끝나 기존 manager.cleanup→시나리오 terminate/provider cleanup 및 프로젝트의 기존 소유권별 정리로 연결된다. 공식 GameTime reset/수정·추가tick 없음. 서버 또는 World 소실로 확인 불가능하면 FAIL/미확인으로 보존한다.

### 원본 XOSC와 공식 종료 코드 대조

- `scenario_runtime.prepare_xosc(..., follow_window=True)`는 정상 FOLLOW 실행의 **run-local 사본만** 수정한다. Act Stop18초·Storyboard Stop18초뿐 아니라 **Event Start18초→KeepLeadStopped Action완료→Story완료** 경로도 존재하므로 세 조건을 모두 처리했다. 원본 XOSC/공식SR 바이트 불변.
- 실행사본의 정수 ParameterDeclaration `projectExternalTerminationHold=0`과 `ParameterCondition ==1`로 세 레거시 조건을 false에 고정한다. 값을 바꾸는 ParameterAction은 금지하며 실제종료는 위 프로젝트 owner의 공식 manager.stop뿐이다. Act 시작조건0초/lead 초기정지/Actor배치/제어기/기타조건은 유지. BRAKE_ONLY 사본에는 이 변경을 적용하지 않는다. 30/60초 임의연장 없음.
- **공식0.9.16의 세부 의미:** Act Stop과 Maneuver 완료는 SUCCESS_ON_ONE로 경쟁한다. 일반 Storyboard Stop은 `_create_test_criteria`에서 `criteria_` 이름 조건만 채택하므로 이 시나리오의 `TimeoutNotSuccess`가 독립 종료조건으로 실행된다고 단정할 수 없다. 재개17의 ‘두 타이머’ 설명을 실행가능한 공식 트리 수준으로 좁혀 확인한 것이며, 과거 원문은 삭제하지 않는다. 실행사본은 세 선언 모두 일관되게 처리한다.
- `execute`의 정상경로가 새 사본과 종료callback을 사용하고 `finalize_result`가 정상명령 전부 확인·마지막제동확인·단일 정상종료 증거를 필수로 요구한다. 기존 평가/안전 임계값을 완화하지 않았다. launcher/실행허가/새 Run ID는 이번에 생성·변경하지 않았다.

### 검증과 실패 기록

- 신규24+직접관련60 = **84 PASS, FAIL0/ERROR0, exit0** (`test-final-02.log`). 정상값·각축불일치·flag·NaN·조회예외·cache frame·중복명령·BRAKE_ONLY·기존Actor준비/cleanup·센서fail-close·기존core 연결, 조기성공후보/시간초과/안전중단 및 제동미확인 PASS차단을 포함한다. 전체프로젝트회귀는 실행하지 않았다.
- 기존 WSL 격리환경의 실제 `xmlschema`, 고정 SR `94ff3b8af752bad2b9d464ad5105868906aa34c0`의 ParameterDeclaration 등록·공식 조건parser·Act/Event/Story 트리를 사용했다. 스키마 및 세 조건파싱 PASS; 18.05/19.4/20.0초에도 실행사본 공식트리는 RUNNING. 비교용 원본18초 atomic은 SUCCESS. 실제 전체 OpenScenarioConfiguration/물리 Init/Actor·RPC 실행은 NOT_RUN이다.
- 공식 `ScenarioManager.run_scenario/_tick_scenario/stop_scenario/cleanup`과 실제 프로젝트 ProposalLoop/Behavior/Baseline Controller를 **합성World/센서/차량**에 연결: FOLLOW1.4s/frame28, 18.05s 미종료,19.4s/frame388 만료→frame389 제동확인→공식stop/terminate/provider cleanup 각1회 PASS. 추가 프로젝트tick0, carla.Client 생성은 예외로 금지. `official-manager-03/result.json`, 합성 commands/actuation/termination/cleanup 원본 보존. 이는 actual 주행/실제RPC 검증이 아니다.
- 첫 실패 `test-01.log`(1FAIL/6ERROR): 새 대역이 원래 센서초기화0.2초를 넘겨 기다린 문제·기존 대역의 새callback 누락·arm frame변경 기대값을 수정했다. 기준을 완화하지 않았다. `test-final.log`의1FAIL: 마지막 충돌은 검출됐으나 반환 error가 이전 worker reason에 가려져 terminal reason을 별도로 반환하도록 보완했다. 두 최초로그 유지.
- 공식 manager 첫 검사 exit1은 **테스트의 부동소수점 완전동등 비교**(19.400000000000002 vs19.4) 때문. frame388은 그대로 요구하고 시각비교 절대1e-12로 수정했다. 실행타이머/합격기준 완화가 아니다. 첫 실패 설명·tool 출력·후속결과는 `resume-18/failure-notes.txt`, `official-final-execution.json`에 보존. 첫 WSL sandbox 접근거부 후 허용된 호스트 권한으로 기존 환경만 사용했으며 설치/UAC/시스템변경은 없다.

검증 명령 출처: `scripts/check_m4_follow_boundaries.py --case parser|manager --output <새 증거폴더>`는 기존 WSL Python `/home/taeho/.venvs/m4-scenario-runner-0916/bin/python -B` 사용. Windows 핵심검사는 `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest test_scenario_resume18.Resume18Tests test_scenario_actuation test_scenario_resume08.BrakeOnlyTests test_scenario_runtime test_scenario_resume07 test_scenario_hook -v`; PYTHONPATH=src;tests, TEMP/TMP=resume-18/tmp. 이 명령들은 오프라인검사이며 실제 실행명령이 아니다.

### 보존 및 다음 단일 작업

V1 519340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 유지. Git HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce` 유지, 원격상태 새검증/commit/push0. 시작시743파일 해시와 Git상태 저장 후 직접 변경분만 비교했다. 재개16 actual 원본127파일은 기존해시와 일치; 재개17 근거/이전 실패·덤프 보존. Behavior/Controller/PI/센서/ActorPreparation/lifecycle/공식SR/XOSC원본 불변. 상세 `results/analysis/2026-10-12-m4-system-integration/resume-18/result.json`, `preservation.json`.

**다음 하나:** 새 사용자 실제시험 승인 후, 새Run/새진단준비 및 기존 M4Town02 동일World·warmup0·단일tick·fullcleanup 경로를 새 **정상 FOLLOW 허가와 명시적으로 연결**하고 사전검사를 통과한 뒤 정지선행차1회를 검토한다. 현재 런타임 동일World 진단 선택에는 이전 BRAKE_ONLY 승인ID별 분기가 있으므로 새FOLLOW ID가 Legacy/warmup10 경로에 들어가지 않는지 반드시 확인해야 한다. 이 실행허가 확장은 이번 두경계 수정에 포함하지 않았다. 실제 cache가 n+1에서 확인되는지, 각정상명령·최종제동확인, FOLLOW원점/만료, 기존간격·접근·센서/GT정지 및Actor/World/서버/Windows복원을 같은실행 증거로 판정해야 한다. 예상과 다르면 가속차단/NOT_PASSED이며 즉석허용오차확대·재시도금지. 재개12 RGBtimeout·06/08 Unreal근본원인OPEN, 정상FOLLOW NOT_RUN/M4전체미완료 유지. 이번추가실행0.

---

'''
brief='''## 2026-10-13 — M4 재개18: FOLLOW 실행경계 오프라인 PASS / actual NOT_RUN

정상명령을 다음 기존 SR frame에서 readback(throttle/brake/steer·flag) 확인한 뒤에만 다음가속/평가를 허용하도록 보완했다. 불일치·예외·stale frame은 즉시제동, 다음tick 제동미확인은 PASS차단. FOLLOW_ACTIVE에서 한 번 시작하는18초 단일 종료owner와 조기정지후보/timeout/abort 분리, 실행XOSC사본의 레거시18초3경로 제거를 구현했다. 신규24+관련60=84PASS/exit0; 공식schema/parser/Act·Event·Story트리 및 manager종료/cleanup 대역PASS. 실제CARLA/Client/RPC/추론/UAC0.

재개16 BRAKE_ONLY actualPASS·재개17 PREFLIGHT_BLOCKED·V1/과거V2·실제원본 유지. 다음은 새승인 후 M4Town02/warmup0/동일World 경로를 새정상FOLLOW ID에 연결하는 사전검사와 단일actual 검토. 기존승인ID별분기 때문에 Legacy 경로로 자동진입하지 않도록 확인 필요. 정상FOLLOW NOT_RUN/M4미완료, RGBtimeout/Unreal근본원인OPEN. 상세 [M4보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-18/`.

---

'''
next_text='''## 2026-10-13 — 재개18 이후 다음 하나

**새 실제시험 승인 후 Town02 정지선행차 FOLLOW 단일시험 준비.** readback·FOLLOW_ACTIVE18초 경계는84오프라인PASS/공식parser·manager대역PASS이나 actual 미검증이다. 새Run/승인/진단영수증을 만들고 기존 M4Town02·동일World·warmup0 경로를 새정상FOLLOW허가에 명시적으로 연결해 사전검사한다(현재 이전BRAKE_ONLY ID별분기 존재; Legacy/warmup10 자동진입금지). 다음 실제tick readback·최종제동확인·정상접근/정지·정리/복원을 동일실행에서 평가한다. 이번 실제 실행0, 과거승인재사용금지. 재개16actualPASS/17BLOCKED·정상FOLLOW NOT_RUN/M4미완료 유지. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

'''
for name,text in [('docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',section),('CHATGPT_HANDOFF_V2.md',brief),('STATUS.md',brief),('NEXT_ACTIONS.md',next_text)]:
    path=root/name;old=path.read_bytes();path.write_bytes(text.encode('utf8')+old)
    assert path.read_bytes().endswith(old)
for name,text in [('docs/DEVELOPMENT_LOG.md',brief.replace('docs/M4_SYSTEM_INTEGRATION','M4_SYSTEM_INTEGRATION')),
                  ('docs/DECISIONS.md','''## 2026-10-13 — 재개18: 다음frame 제어확인과 단일 FOLLOW 종료owner

CARLA0.9.16 get_control은 ActorSnapshot cache이므로 정상제어의 n요청/n+1확인(추가tick0)을 선택한다. 확인 전 다음가속·StopSample 누적을 금지하고 terminal brake도확인한다. 기존StopDuration/안전수치는 유지한다. FOLLOW_ACTIVE에서18초를 단일계산하고 원본보존 실행XOSC사본의 ActStop·StoryboardStop·EventStart18초를 false ParameterCondition으로 치환한다. 실제종료는 공식manager.stop_scenario만 사용하며 manager가cleanup한다. 보통StoryboardStop은 공식0.9.16에서criteria_조건으로만 수집됨을 확인했다. 정상stop후보와 전체PASS는별개다. 오프라인84PASS+공식parser/트리/manager대역PASS, actual NOT_RUN. 새실행허가나Legacy지도전환 허용을 추가하지 않았다.

''')]:
    path=root/name;old=path.read_bytes();path.write_bytes(old+b'\n\n'+text.encode('utf8'))
    assert path.read_bytes().startswith(old)
print('Prepended report/V2/status/next; appended development/decisions; all old bytes retained.')
