from pathlib import Path

root=Path.cwd()
title='## 2026-10-13 — M4 재개15: 확인된 마찰 Actor 소유권·단일 정리 오프라인 보완'
summary=f'''{title}

**공식 ChangeRoadFriction이 현재 세션에서 생성한 반환 핸들만 별도 등록하고 manager 정리 시도 이후 한 번 정리하도록 수정했다. 기존 소유권 및 최종 전체 신규Actor 검사는 유지했다. 오프라인25 PASS/exit0, 실제 CARLA 적용은 NOT_RUN이다.** 재개14 actual 전체NOT_PASSED를 소급 변경하지 않는다.

- 변경은 `src/autonomy/adapters/scenario_runtime.py`와 신규 `tests/test_scenario_resume15.py`. `bind_friction_owner`는 고정 공식클래스/소스경로·세션/World·초기Actor목록을 묶는다. `spawn_actor`는 실제 caller code와 인스턴스 클래스가 공식 update와 일치하고 현재세션/World/Actor World 및 Provider 미등록을 확인한 뒤 실제핸들을 `_owned_friction`에 저장한다. ID116/type만으로 소유권을 추정하지 않는다.
- `cleanup_manager_once`는 정리 직전 Provider ID를 보존하고 공식 manager cleanup의 `finally`에서 `cleanup_friction_once`를 호출한다. 정상·일반예외 모두 단일정리를 시도하며 manager timeout이면 추가 Actor RPC를 차단하고 실패를 남긴다. cleanup시 세션/World를 재확인하고 Provider 소유권이 겹치거나 불명확하면 삭제하지 않는다.
- 기존 manager guard + 별도 friction cleanup guard로 재호출/오류 후 재삭제0. 이미 제거된 핸들은 ALREADY_REMOVED, destroy false/예외/소유권불명은 실패. destroy 반환 true도 최종World readback까지 성공으로 세지 않는다. `scenario_lifecycle.py`와 전체신규Actor잔존 gate는 원문불변이다. 새tick/sleep/광범위삭제/공식SR수정0.
- 최종 신규18+관련7=25PASS. 공식 update 메서드만 실제 소스에서 추출해 비활성 대역에 연결했으며 CARLA/SR 전체실행이 아니다. 정상/예외/timeout정리, 초기·타소유Actor보존, 세션/World불일치, API성공후잔존FAIL, 중복destroy방지 및 Runner의 실제 연결 경계를 검사했다. 최초 대역좌표누락·검사선택명오류는 수정하고 실패로그도 보존했다.

다음 하나는 **새 사용자 실행 승인 후 M4Town02 동일World·BRAKE_ONLY 단일 실제진단에서 등록→manager정리→해당핸들destroy 1회→최종전체신규Actor0을 실측**하는 것이다. 새Run/승인·정식Windows준비/원복·기존사전검사 필요. 이번에는 실행승인분기를 추가하지 않았고 서버/Client/RPC/시나리오/추론/UAC/주행0, 정상FOLLOWNOT_RUN/M4미완료다. 첫RGB2초·warmup0·worker종료·ActorPreparation·PI/코어/센서/안전 불변. 재개12timeout과 재개06/08UE원인OPEN, 과거실패원본/V1/과거V2/미커밋보존, commit/push/Notion0.

근거: [M4 보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), `results/analysis/2026-10-12-m4-system-integration/resume-15/`의 tests-final.log/runtime-change.diff/preservation-check.json.

---

'''
report=f'''{title}

**예. 공식 ChangeRoadFriction이 현재 시나리오에서 생성한 것으로 확인된 마찰 Actor만 등록하고, 단일 정리 시도를 수행하도록 프로젝트 경계를 수정했다. 기존 차량·센서 소유권과 최종 전체Actor 잔존 검사는 유지했다.** 단, 이번 결론은 **오프라인 대역25 PASS**이고 실제 CARLA 정리 성공은 NOT_RUN이다. 실제 재개14 NOT_PASSED를 유지한다.

### 1. 근거와 수정 파일

재개14 원본 `m4sr-20261013-town02-brake-only-14/lifecycle-stages.jsonl`: 공식 `ChangeRoadFriction.update()`→spawn 반환 Actor116/type static.trigger.friction, World343718626765867280; 생성직후·정리직전 pool112/113; 최종 신규잔존116. `result.json`의 전체Actor정리FAIL과 공식 v0.9.16 commit94ff3b8af752bad2b9d464ad5105868906aa34c0 소스를 대조했다. 과거 재개12 Actor116의 정체는 여전히 UNKNOWN이다.

| 실제 수정 파일/함수 | 변경 |
|---|---|
| `src/autonomy/adapters/scenario_runtime.py`: `PacedWorld.bind_friction_owner` | 검증된 공식 Action 클래스·소스경로, run_id, World ID, 초기Actor ID목록과 현재 세션확인 함수를 결합 |
| 같은 파일: `PacedWorld.spawn_actor`, `_register_friction` | 직접 caller의 code object와 인스턴스 클래스를 공식 update와 대조. spawn 반환 핸들의 ID/type/World와 현재세션/World, 초기Actor 여부, Provider 소유 중복을 검사한 후 별도 보관 |
| 같은 파일: `cleanup_friction_once`, `_friction_record` | 등록핸들만 한 번 처리, 재식별·ALREADY_REMOVED·destroy START/RETURN/FAIL 기록. 로그오류가 핸들 유실이나 정리 중단을 만들지 않으며 전체 오류는 유지 |
| 같은 파일: `runner_type`/`_load_and_wait_for_world`, `cleanup_manager_once`, `execute` | 실제 공식클래스 전달·World 연결에서 owner bind, manager 정리 직전 pool capture 및 정리 시도 후 finally 연결 |
| `tests/test_scenario_resume15.py` | 신규18개 집중검사. CARLA/ML imports·RPC 없이 공식 메서드와 비활성 대역 사용 |

`scenario_lifecycle.py`, 공식 ScenarioRunner, XOSC, Launcher, 센서/모델/Controller/기존 테스트는 수정하지 않았다. CARLA 객체는 Adapter 내부에서만 보관한다. 새 실행승인 ID나 서버 실행 경로는 추가하지 않았다.

### 2. 소유권·정리 순서

1. 기존 실행 진입점의 공식SR commit/dirty 검사, 승인/시나리오/output 연결을 유지한다. 실제 `_load_and_wait_for_world`가 만든 PacedWorld에 공식 Action 타입과 현재 runner 세션/World를 바인딩한다.
2. 이름 문자열만으로 인정하지 않는다. 직접 caller의 `f_code is ChangeRoadFriction.update.__code__`, 실제 인스턴스 클래스 동일성, 클래스모듈/공식소스경로를 확인한다. 현재 runner의 run_id/World와 Actor.get_world().id가 일치해야 한다.
3. 초기부터 존재했던 ID, 기존 등록핸들, Provider pool 소유 ID는 별도 소유로 등록하지 않는다. 다른 경로의 friction은 REGISTRATION_BLOCKED와 진단오류를 남긴다. 정상 Ego/lead/sensor는 대상 자체가 아니다.
4. manager 정리 직전 pool을 기록한다. 공식 manager의 기본 차량·시나리오 정리 **시도가 종료된 후**, `finally`에서 별도 등록핸들을 처리한다. manager가 일반 예외를 내도 기존 실패를 유지하면서 소유핸들 정리를 시도한다. 서버 timeout이면 추가 Actor RPC 없이 실패로 보존한다.
5. 세션/World 일치와 중복소유 여부를 다시 확인한다. `is_alive=false`는 ALREADY_REMOVED로 기록하고 destroy하지 않는다. 나머지는 destroy START→RETURN 또는 FAIL을 기록한다. 모든 처리 시작 전에 한 번만 수행한다는 guard를 설정해 재호출이나 API 실패 후에도 자동으로 destroy를 반복하지 않는다.
6. destroy가 true를 반환해도 최종제거는 `PENDING_WORLD_READBACK`이다. 기존 `restore_world`의 전체 신규Actor 목록 검사와 `finalize_result`를 그대로 사용한다. 신규Actor가 하나라도 남거나 destroy/소유권/기록 오류가 있으면 전체 성공 불가다. World 변경·소유권 불명확한 경우 무리하게 삭제하지 않는다.

정상 SR 경로에서 manager가 먼저 cleanup을 호출하거나, 예외 종료에서 프로젝트 `_cleanup`이 호출하더라도 manager guard와 friction guard가 중복작업을 막는다. 기존 프로젝트센서/워커→SR차량·시나리오→최종World복원 책임은 유지한다. ID116 하드코딩, 모든static삭제, 전체World삭제, 추가tick/sleep, 잔존검사 완화는 없다.

### 3. 변경 전후와 검증

| 사례 | 이전 | 이번 오프라인 확인 |
|---|---|---|
| 공식 직접생성 마찰 Actor | 관측로그만 기록, 별도 owner 없음 | 확인된 실제 반환핸들 등록·정확히1회 destroy |
| 미생성/None/생성예외 | 등록 없음 | 등록·불필요destroy 없음 |
| 동일 cleanup 재호출 | manager 단일호출 | manager/마찰핸들 모두 단일처리 |
| 기존/다른소유/불명Actor | 임의삭제 금지 | 계속 금지, 신규불명객체 잔존 시 FAIL |
| destroy false/예외 | 별도마찰destroy 없음 | 실패 기록·자동재시도 없음·전체PASS 차단 |
| destroy true이나 World잔존 | 전체잔존검사 FAIL | 그대로 FAIL |
| 이미 제거됨 | 명시처리 없음 | ALREADY_REMOVED, destroy0; 최종목록 별도확인 |
| 세션/World/경로 불일치 | 자동소유 없음 | 자동등록/삭제 차단·근거기록 |
| manager 일반예외/timeout | 기존오류 유지 | 일반예외시 finally정리, timeout시 추가RPC차단 |

**최종25 PASS / FAIL0 / ERROR0 / SKIP0 / exit0 = 신규18 + 직접관련7.** Runner load→binding→공식메서드spawn→manager hook→단일destroy까지 대역으로 연결했다. 기존 미확인Actor잔존 판정, World별초기ID비교, 기록실패시핸들보존, worker-before-manager, manager단일정리/timeout 후RPC차단, 기존코어전달 경계도 통과했다. 기존 전체 프로젝트 회귀는 실행하지 않았다.

검사 실행: Windows 기존 `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest -v`에 신규 모듈과 관련7개 메서드를 지정했다. PYTHONPATH=src;tests, TEMP/TMP는 이번프로세스의 프로젝트내 resume-15/tmp만 사용했다. 전역환경 변경0.

최초 `tests-first.log`:34개 중 ERROR15(대역 Location의 x/y/z 누락); RuntimeTests 클래스를 직접 import해 기존17개도 수집된 것을 모듈참조로 바꿨다. 대역수정 후 신규17PASS(`tests-second.log`). 연결검사 추가시 `tests-related.log`25개/ERROR4(대역API의 __file__ 누락1, 선택 검사명 오류3)를 수정했다. 기존 기준이나 실제 구현을 완화하지 않고 최종25PASS(`tests-final.log`). 최초 실패로그 모두 보존한다.

### 4. 미검증과 다음 단일 실제 진단 조건

실제 CARLA 서버/Client/RPC/시나리오/추론/UAC/주행은 **모두0/NOT_RUN**이다. 실제 destroy의 반환시간·실제Actor소멸·World잔존0·성공후서버/Windows복원은 이번 코드로 확인하지 못했다. 대역의 제거를 actual PASS로 표현하지 않는다.

새 사용자 실행지시·새Run/승인/예산, 기존 Windows 준비/원복 및 실제사전검사 통과 후 **M4Town02 같은World BRAKE_ONLY 1회**를 검토한다. warmup0/추론2초/기존ActorPreparation·센서·안전조건 그대로, REGISTERED(정확한새ID/type/World)→공식manager cleanup→해당핸들destroy 단1회→독립최종신규Actor0을 확인한다. 미등록/식별불일치/destroy실패/잔존이면 실패를 유지하고 임의 재시도·기준완화하지 않는다. settings/weather/view와 Actor복원·서버exit·Windows원복도 각각 확인해야 한다. 이번에는 승인분기 추가나 실제 실행하지 않았다.

재개14 NOT_PASSED, 정상FOLLOW NOT_RUN/M4미완료, 재개12timeout 및 재개06/08 Unreal근본원인OPEN 유지. V1 원문·V2/보고서 과거바이트·기존미커밋·actual/충돌덤프 보존. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-15/`의 before/runtime-change.diff/검사로그/preservation-check.json. Git commit/push·Notion0.

---

'''
def prepend(name,text):
    path=root/name;old=path.read_bytes();assert not old.startswith(title.encode())
    path.write_bytes(text.encode('utf8')+old);assert path.read_bytes().endswith(old)
prepend('CHATGPT_HANDOFF_V2.md',summary)
prepend('docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',report)
prepend('STATUS.md',f'''{title}

確認된 공식마찰Actor 반환핸들의 세션/World/호출경로 기반등록 및 manager정리시도 후 단일destroy 보완. 신규18+관련7=25오프라인PASS/exit0, actual NOT_RUN. 기존unknown차단/전체신규Actor잔존FAIL/코어·센서·PI·2초·warmup0 불변. 재개14 NOT_PASSED·FOLLOWNOT_RUN/M4미완료·재개12timeout/UE원인OPEN 유지. 다음은 별도승인후 동일World BRAKE_ONLY에서 단일제거·전체신규잔존0 실측. [V2](CHATGPT_HANDOFF_V2.md), [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

'''.replace('確認된','확인된'))
prepend('NEXT_ACTIONS.md',f'''## 2026-10-13 — 재개15 이후 다음 하나

별도 사용자 실행지시 후 새Run/승인/정식Windows준비 및 기존사전검사를 거쳐 **M4Town02 동일World BRAKE_ONLY 단일진단**을 검토한다. 공식마찰Action의 이번반환핸들 등록→manager정리→destroy단1회→최종전체신규Actor0을 확인한다. 기존2초/warmup0/ActorPreparation/가속차단 유지, 실패시재시도0. 현재25오프라인PASS지만 actual 정리효과는 NOT_RUN, 재개14NOT_PASSED/FOLLOWNOT_RUN/M4미완료 유지. 실제 실행승인분기 추가0. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [V2](CHATGPT_HANDOFF_V2.md).

---

''')
with (root/'docs/DEVELOPMENT_LOG.md').open('ab') as f:f.write(('\n\n'+summary).encode('utf8'))
with (root/'docs/DECISIONS.md').open('ab') as f:
    f.write(f'''\n\n{title}

재개14 실제spawn/미등록/잔존 근거에 따라 공식SR을 변경하지 않고 프로젝트PacedWorld가 확인된 ChangeRoadFriction 반환핸들만 별도소유한다. 공식type·code identity/파일경로·현재session/World/초기ID/Provider미중복 확인이 전제다. manager정리시도 후 finally에서 한 번처리하며 timeout/소유권불명은 추가RPC·삭제차단, 실패재시도0. destroy응답과 독립최종전체Actor잔존판정은 분리한다. 오프라인25PASS, actual NOT_RUN/후속별도승인. 과거실패·코어/센서/제어조건 불변.
'''.encode('utf8'))
print('Saved V2/report/status/next, appended development log and decision. V1 untouched.')
