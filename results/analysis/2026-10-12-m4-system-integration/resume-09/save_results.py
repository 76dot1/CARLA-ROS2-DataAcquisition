"""Append/prepend this offline result once; preserve previous document bytes."""
from pathlib import Path
import hashlib,json
out=Path(__file__).resolve().parent;root=out.parents[3]
heading='## 2026-10-13 — M4 재개09: Town02 초기 실행 구조 준비 / native 충돌 원인 OPEN'
report=heading+'''

**권고는 A안: 실제 초기 Town02 → 같은 World에서 공식 ScenarioRunner → Actor·센서 정리 → 지도 재로딩 없이 초기 설정·날씨·시점 복원이다.** 복원 요구를 유지하면서 두 번의 지도 전환을 제거하는 구조다. M4 명시 선택 설정과 엄격한 초기 지도/World ID 검사까지 구현했다. 초기 Town02 적용과 crash 회피 효과는 **NOT_RUN / NOT_VERIFIED**, Unreal 근본 원인은 **OPEN**이다. 이번 서버·Client/RPC·World/Actor·추론·tick·UAC·시스템변경·실주행 0. 새로운 실제 실행 승인이나 영수증을 생성하지 않았다.

### 1. 두 충돌의 공통점·차이

| 원본 | 재개06 | 재개08 |
|---|---|---|
| Run | m4sr-20261012-stopped-lead-06 | m4sr-20261013-brake-only-08 |
| CrashGUID suffix | 8102DD4F46C03CE35B9E64981CEA4468_0000 | 27A4880443DC2E1100E73EB5D366F448_0000 |
| PID / TID | 15136 / 16828 | 22756 / 24304 |
| 예외 / 읽기 주소 | 0xC0000005 / 0x1000002e0 | 0xC0000005 / 0xffffffffffffffff |
| dump header UTC(초 해상도) | 2026-10-12 14:28:39 | 2026-10-13 10:39:17 |
| Client / 서버 종료 | 134 / 3; timeout 원문 있음 | 139 / 3; timeout 원문 없음 |
| 최종 Actor / 복원 단계 | 최종 readback·단계 journal 없음 | 최종 vehicle/walker/sensor 0; LOAD_INITIAL_MAP START 뒤 RETURN/FAIL 없음 |

공통 PDB GUID `4d1d5fa3-51de-469f-99b3-cddee0ccb5dd`, Age1, 모듈 offset `0x2331d26`, 기존 일치 PDB 해석 `FLandscapeRenderSystem::FGetSectionLODBiasesTask::AnyThreadTask+0x76`. Unreal 보고 PCallStack의 exe 오프셋 7개도 동일: `2331d26 → 233c69c → 1071353 → 1072028 → 107501c → 120e07b → 120bce1`. 예외 스레드는 양쪽 `TaskGraphThreadNP 4`. RenderThread1에 Landscape BeginRenderView, PersistentView UniformBuffer, RenderPrePass/Render_CARLA 경로가 공통이다. 이미 해석된 주소만 재사용했고 새 심볼/도구 설치·전체 덤프 재분석은 하지 않았다.

동일 충돌 위치는 확인됐지만 **동일 근본 원인이나 Python load_world의 직접 메모리 손상은 입증되지 않았다.** 재개06에는 정확한 실패 호출 journal이 없으므로 재개08과 동일 호출에서 충돌했다고 소급 확정하지 않는다. 렌더 작업과 지도 전환 중 참조 수명 경합은 가설이며 GPU/메모리 부족·Actor 정리의 직접 원인설 역시 미확정이다. 파생 비교: `results/analysis/2026-10-12-m4-system-integration/resume-09/crash-comparison.json`.

### 2. 실제 코드와 지도·tick 소유권

현재 원본의 순서는 Launcher positional Town02 요청(실제 초기 Town10HD_Opt) → runtime 초기 상태 저장 → 공식 `OpenScenarioConfiguration._set_carla_town`의 Town02 로딩 → `ScenarioRunner._load_and_wait_for_world(reloadWorld=False)` → 시나리오 → 정리 → runtime `restore_world`의 초기 Town10HD_Opt 로딩이다. 재개08 마지막 로딩 호출은 시작만 남았다.

공식 ScenarioRunner v0.9.16 commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`에서 `_set_carla_town`은 실제 map basename이 Town02이면 load_world를 호출하지 않는다. `_load_and_wait_for_world`의 무조건 로딩은 reloadWorld=True일 때만이며 이 프로젝트는 False다. 동일 지도 분기의 공식 메서드를 AST로 그대로 추출해 대역에서 호출하여 load/tick 없는 분기도 검사했다. 공식 소스 수정 0. [공식 OSC 코드](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/srunner/scenarioconfigs/openscenario_configuration.py), [공식 Runner](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/scenario_runner.py).

ScenarioRunner가 시나리오 tick/차량을 소유하고 프로젝트가 센서·워커를 소유한다. runtime은 별도로 초기 World 값 저장과 최종 복원을 소유한다. Windows 상위 도구는 서버/OS 설정 정리를 소유한다. 새 tick·sleep·destroy·복원 소유자를 추가하지 않았다. CARLA `LoadEpisode`는 새 episode ID 수신을 기다리고 동기 모드에서 내부 tick cue도 사용할 수 있으나, 이를 렌더 TaskGraph 완전 종료 보장으로 해석할 수 없다. 외부 tick은 추가하지 않는다. [CARLA0.9.16 구현](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/detail/Simulator.cpp#L79).

### 3. A/B/C 비교와 채택 범위

| 안 | 판단 | 위험·계약 |
|---|---|---|
| A: 처음부터 Town02 | **다음 단일 진단 구조로 채택·오프라인 준비** | 실제 초기 지도·동일 episode 확인이 선행. 설정이 무시되면 시나리오 차단. crash 해결 미확정 |
| B: 두 번 지도 전환 유지 | Legacy 경로 보존, 우선 시험안으로 비권고 | Provider 단일 정리·fresh World 재취득은 유지/강화. Python에서 신뢰할 render fence를 찾지 못했으며 sleep/tick 증가는 근거 없음 |
| C: 소유 서버 종료로 대체 | **제안만, 구현하지 않음** | 일회성 서버에는 단순하지만 초기 World RPC 복원 평가를 충족하지 못함. 계약 변경과 별도 사용자 승인 필요 |

A 설정: M4 승인 파일의 `initial_map_profile="M4Town02"`를 상위 도구→Launcher에 전달한다. 기존 기본값 `Legacy`와 기존 인자는 유지한다. 설치 `DefaultEngine.ini`를 읽고 **실행별 신규** `-server/M4-Engine.ini` 사본에서 GameDefaultMap/ServerDefaultMap 두 항목만 `/Game/Carla/Maps/Town02.Town02`로 변경하여 `-EngineIni="<절대경로>"`로 전달한다. 설치 파일·레지스트리·렌더링 플래그는 변경하지 않는다. source/생성 INI hash와 실제 invocation은 Launcher 영수증에 남는다. EditorStartupMap/TransitionMap 및 나머지 설정 텍스트는 보존한다.

근거는 [Epic UE4 공식 INI 파일 대체 인자](https://dev.epicgames.com/documentation/en-us/unreal-engine/command-line-arguments?application_version=4.27)와 [CARLA0.9.16 기본 지도 설정](https://github.com/carla-simulator/carla/blob/0.9.16/Unreal/CarlaUE4/Config/DefaultEngine.ini)이다. 이 배포본은 CrashContext상 UE4.26.2이며 Shipping 파일의 `%sINI=` 파서 문자열도 오프라인 읽기로 확인했다. **공식 방법이라는 것과 이 배포본에서 지도 선택이 실제 적용됐다는 것은 다르다.** 문자열 존재는 성공 증거가 아니며 config 계층/생성 캐시가 값을 덮어쓸 가능성도 다음 실제 초기 지도 readback으로 판별한다. 근거가 부족한 `-ini:Engine:...` 단일 속성 문법이나 새 CARLA 전용 map 스위치는 사용하지 않는다. 기존 positional 인자가 무시된 내부 원인은 여전히 미확정이다.

### 4. Actor 경고와 최소 코드 수정

재개08 UTC 순서: manager/provider cleanup 10:39:08.743974 START → 10:39:10.491702 RETURN → 첫 목록 10:39:10.514981 RETURN / Ego135 경고 10:39:10.518657 → 공식 Runner async 설정 정리 RETURN 10:39:10.543440 → 최종 목록 10:39:10.570832 RETURN(vehicle/walker/sensor0) → 초기지도 로딩 10:39:10.590787 START, 반환 없음. 첫 목록과 최종 목록 사이 약55.9ms. 개별 destroy 요청/응답, 각 조회 frame·Town02 World ID·handle is_alive는 당시 저장되지 않아 **NOT_RECORDED**다. 초기 Town10HD_Opt World ID와 마지막 센서 frame을 조회 시점 값으로 대신 쓰지 않는다.

공식 Provider는 apply_batch_sync(DestroyActor 배열)를 한 번 호출하고 풀을 비운다. 반환 응답을 별도 검사하지 않으며 일부 timeout은 삼킨다. World.get_actors는 episode 상태를 사용하는 경로이므로 batch 반환과 목록 변화의 동시성을 보장하는 원문 근거가 없다. 중간에 공식 Runner가 async로 되돌리므로 지연 반영 가능성은 있지만 해당 실행의 정확한 원인은 **미확정**이다. 첫 경고를 오탐으로 지우거나 영구 누수로 확정하지 않는다. [공식 Provider](https://github.com/carla-simulator/scenario_runner/blob/94ff3b8af752bad2b9d464ad5105868906aa34c0/srunner/scenariomanager/carla_data_provider.py), [CARLA World](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/World.cpp#L106), [episode 연결](https://github.com/carla-simulator/carla/blob/0.9.16/LibCarla/source/carla/client/detail/Simulator.h#L318).

- `scripts/m4_initial_map.ps1`: `Get-M4Town02EngineConfig` 신규. 위 두 map key의 유일성 확인·사본 구성.
- `scripts/start_m1_town02.ps1`: `Get-M1LaunchPlan`/`Invoke-M1Launcher`의 M4 선택 분기와 새 INI 경로·hash 기록. Legacy 기본 보존.
- `scripts/invoke_m4_scenario_session.ps1`: 승인 파일의 명시적 profile 전달·source manifest에 helper 포함. 새 실행 승인/예산은 만들지 않음.
- `scenario_runtime.py`: 승인/준비 영수증 profile 일치, 실제 초기 Town02 gate, reloadWorld 금지 및 초기/시나리오 World ID 일치 확인. `_cleanup`의 즉시 잔존은 `PENDING_FINAL_READBACK`으로 따로 보존. 추가 Ego destroy 없음.
- `scenario_lifecycle.py`: `actor_removal_readback`은 World ID/raw map/조회 전후 frame·simtime/목록/is_alive를 구분 기록(비원자적 조회임을 명시). `restore_world`가 같은 World에서 최종 잔존 판정. 남으면 복원 차단, 응답 소실이면 NOT_VERIFIED. 같은 지도는 재로딩0, Legacy 다른 지도는 원래 복원 호출1회 뒤 World 재취득·새 ID/정확한 map 검사 후 설정 적용. M4Town02는 종료 때 episode가 바뀌어도 차단. 기존 최종 snapshot 비교 유지.

### 5. 최소 오프라인 결과와 보존

최종 Python **17 PASS / exit0**(신규9 + 기존 lifecycle6 + 기존 지도경계2), PowerShell 신규 **13 assertions PASS / exit0**, 기존 Launcher **26 assertions PASS / exit0**. 실제 설치 파일로 만든 설정 preview도 두 map key만 대상으로 읽었으며 서버는 시작하지 않았다. 전체76/17/20 테스트 묶음 반복 없음. 처음 Python은16PASS/1ERROR: 기존 지도검사 대역이 manager 속성을 누락한 것을 manager=None으로 보완했다. 기존 lifecycle 대역에 실제 readback에 필요한 map/frame/ID를 추가하고 중간 상태 기대값을 변경했으며 최종 잔존 차단 검사를 유지했다. 별도 원본 XML 분석 첫 오류는 UTF-16 바이트와 XML 선언 불일치였고 올바르게 디코딩하여 해결; raw 수정 없음. 최초 오류 로그 모두 보존.

검사 원문·before/after·diff는 `results/analysis/2026-10-12-m4-system-integration/resume-09/`. V1 bytes519340/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 유지, 기존 V2/보고서 내용은 접두 추가 뒤 원바이트 보존. 과거 raw/dump 248개와 시작 전 Git 파일을 끝에서 대조. HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce`, commit/push/Notion0. 코어·ActorPreparation·센서/안전/PI·XOSC 및 기존 M3 작업 불변. 재개06/08 NOT_PASSED와 World복원 미확인은 그대로다.

### 6. 다음 별도 승인 단일시험의 조건

1. 새 Run/승인/실행예산·진단 준비/원복 영수증을 생성한다. 이번 작업은 실행 승인이 아니며 기존 resume08 전용 BRAKE_ONLY 예산/승인 ID를 재사용하지 않는다. 다음 승인에 맞는 상위 scope 갱신은 그때 수행한다.
2. M4Town02 INI 실제 인자·원본/사본 hash 보존. **첫 RPC raw map이 Town02인 경우에만** 공식 시나리오 진행. 다르면 차단하고 설정 미적용으로 기록하며 같은 실행에서 Town02로 fallback load하거나 재시작하지 않는다.
3. reloadWorld=False, 초기/공식 parser 후/종료 World ID 동일, lifecycle map_load_calls=0을 확인한다. 공식 설정·시나리오 외 추가 tick 없음. 재개08과 같은 무가속 ActorPreparation·센서 준비·throttle양수0 범위가 우선이다. 정상 FOLLOW는 별도 승인.
4. 프로젝트 센서/worker→SR Provider 차량→Runner async→runtime 최종목록0→초기 settings/weather/view readback 모두 확인한다. 중간 경고와 최종 상태를 함께 보존하고 snapshot 비교 원기준을 충족해야 복원 PASS다.
5. World복원 PASS와 서버 정상종료/프로세스·포트0/Windows 독립원복을 각각 판정한다. 응답 소실·충돌이면 NOT_VERIFIED/FAIL을 유지하고 원본 보존 후 추가 시작 없이 종료한다. 한 번 정상 종료해도 Unreal 근본 원인 해결로 선언하지 않는다.

M4 전체 미완료·정상 FOLLOW NOT_RUN 유지. 기존 DDS PASS(이 실제 경로 미경유), 속도제어 PAUSED/C1–C3 FAIL/C4 actual 미검증, 환경B CLEAR/EXECUTE NOT_READY 유지.

---

'''
short=heading+'''

**A안 준비: 실제 초기 Town02 → 공식 SR 같은 World → Actor·센서 정리 → 지도 재로딩 없이 초기 settings/weather/view 복원. 적용/crash회피 NOT_RUN, 근본원인 OPEN.** 기존 Legacy 기본값과 복원 판정 유지. 새 M4Town02 명시 profile은 run별 Engine INI 사본의 두 기본 map key만 변경하여 UE4 EngineIni 인자로 전달하고, 첫 실제 지도 Town02 및 초기/시나리오/종료 World ID를 엄격히 확인한다. 다르면 시나리오 차단·fallback load 없음. 설치 파일/렌더/코어/PI/센서 기준 수정0.

재개06/08 동일PDB·offset0x2331d26·지형렌더링함수/PCallStack, 접근주소는 다름. 복원 START 뒤 RETURN없음은08 직접근거이고06 실패API는 미확정. Ego135 즉시경고와 약55.9ms뒤 최종목록0 모두 보존. 개별destroy/조회frame/is_alive는 과거NOT_RECORDED. 새 코드는 중간PENDING와 최종잔존을 분리하고 map/WorldID/조회 전후frame/is_alive 기록; 최종잔존·서버소실은 계속 차단/NOT_VERIFIED. 추가tick/sleep/destroy0.

최종 scoped Python17PASS(신규9+기존8), PS신규13/Legacy26 assertions PASS, exit0. 최초기존대역 manager누락·XML UTF16 분석오류와 수정 로그 보존. 실제CARLA/RPC/추론/UAC/시스템변경0. V1 SHA256 fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94/519340bytes·과거V2·raw/덤프·미커밋 보존. HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce, commit/push/Notion0.

다음 하나: **새 승인 후 M4Town02 초기 지도 적용·무가속 정리/설정복원 단일진단**. 초기map불일치면중단, 기존08승인/예산재사용금지. B기존두전환은Legacy유지/비권고, C서버종료대체는계약변경이므로미구현·별도승인필요. 재개06/08 NOT_PASSED/World복원NOT_VERIFIED·정상FOLLOW NOT_RUN/M4미완료 유지. DDS기존PASS·속도제어PAUSED/C1–C3FAIL/C4actual미검증·환경B CLEAR/EXECUTE NOT_READY 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md) 상단, 근거 `results/analysis/2026-10-12-m4-system-integration/resume-09/`.

---

'''
status=heading+'''

A안 M4Town02 초기설정 사본·엄격한 실제map/WorldID gate 준비. 동일지도 무로딩 복원/다른지도 Legacy 복원 유지, Actor 중간PENDING와 최종잔존 분리. Python17PASS·PS13+26 assertions PASS/exit0(오프라인). 실제지도적용·충돌회피 NOT_RUN/원인OPEN, 서버·RPC·UAC0. 재개06/08 NOT_PASSED/FOLLOW NOT_RUN/M4미완료 유지. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md). V1/과거기록/미커밋·raw보존, commit/push/Notion0.

---

'''
next_text=heading+'''

다음 하나는 **별도 새 승인 후 M4Town02 초기지도→무가속 Actor·센서준비→정리·동일World 설정복원 단일진단**. 첫 실제map이Town02여야 진행하고 다르면중단/자동mapfallback금지. 초기/시나리오/종료WorldID동일·추가지도로딩0, 최종Actor0·snapshot복원·서버정상종료·Windows원복을 각각 확인. 기존08승인ID/예산은재사용하지않고 다음지시에맞게갱신. C종료대체미채택, 정상FOLLOW재개승인아님. 이번오프라인완료후추가실행0. [계획·근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

'''
changes={
 'CHATGPT_HANDOFF_V2.md':('prepend',short),
 'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md':('prepend',report),
 'STATUS.md':('prepend',status),'NEXT_ACTIONS.md':('prepend',next_text),
 'docs/DEVELOPMENT_LOG.md':('append','\n\n'+status.replace('\n---\n','')),
 'docs/DECISIONS.md':('append','\n\n'+heading+'\n\nA안(M4 전용 초기Town02/동일World복원)을 다음 진단 구조로 선택한다. UE4 EngineIni 사본은 설치파일을 변경하지 않고 두 default map key만 바꾸며, 실제 초기map 확인 전 적용성공을 주장하지 않는다. Legacy기본·전체World복원계약 유지. Actor즉시잔존은PENDING, 같은World최종잔존은복원차단으로 구분한다. B추가sleep/tick은근거없어배제, C소유서버종료대체는복원계약변경이라미구현. Unreal유발원인OPEN/actual미실행. 상세는 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 재개09.\n')}
proof={}
for name,(mode,text) in changes.items():
    p=root/name;old=p.read_bytes();assert heading.encode() not in old
    added=text.replace('\n','\r\n').encode('utf8')
    p.write_bytes(added+old if mode=='prepend' else old+added)
    new=p.read_bytes();assert (new.endswith(old) if mode=='prepend' else new.startswith(old))
    proof[name]={'mode':mode,'previous_bytes':len(old),'previous_sha256':hashlib.sha256(old).hexdigest(),
                 'old_bytes_preserved':True,'new_bytes':len(new)}
(out/'document-preservation.json').write_text(json.dumps(proof,indent=2),encoding='utf8')
print(json.dumps(proof,indent=2))
