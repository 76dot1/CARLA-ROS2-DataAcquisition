from pathlib import Path
import json, hashlib, subprocess
from datetime import datetime,timezone

root=Path.cwd();folder=root/'results/analysis/2026-10-12-m4-system-integration/resume-05'
run='m4sr-20261012-session-diagnostic-05'
raw=root/'results/m4'/run
identity=json.loads((raw/'identity.json').read_text())
assert (identity['client_version'],identity['server_version'],identity['map_raw'])==('0.9.16','0.9.16','Carla/Maps/Town10HD_Opt')
def new_json(name,value):
    with (folder/name).open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
def prepend(path,text):
    p=root/path;original=p.read_bytes()
    p.write_bytes(text.encode('utf8')+b'\n\n---\n\n'+original)
    return dict(original_bytes=len(original),original_sha256=hashlib.sha256(original).hexdigest(),
                original_suffix_preserved=p.read_bytes().endswith(original))

new_json('diagnosis.json',dict(run_id=run,observed_classification='MAP_MISMATCH',
    cause_classification='VALIDATION_ORDER_OR_FORMAT_ISSUE',
    cause='Town02 requirement checked before official OpenScenarioConfiguration map loading',
    client_version=identity['client_version'],server_version=identity['server_version'],map_raw=identity['map_raw'],
    expected_map='Town02',version_mismatch=False,format_only_difference=False,
    resume04_original_values='NOT_RECOVERABLE; do not backfill with resume05',
    launcher_initial_map_selection_cause='UNKNOWN; arguments unchanged; no launcher modification',
    before_phase='BEFORE_SCENARIO_MAP_LOADING',after_phase_actual='NOT_RUN',
    map_load_calls=0,world_write_calls=0,actor_create_calls=0,tick_calls=0,control_calls=0,model_calls=0,
    offline_final_tests=10,offline_final_exit=0,server_starts=1,driving_attempts=0,
    world_restoration_resume04='NOT_CONFIRMED',world_restoration_resume05='NOT_REQUIRED_BY_READ_ONLY_CLIENT; not a restoration test'))
report='''## 2026-10-12 재개05 — 초기 Town10HD_Opt를 Town02 로딩 전에 검사한 순서 문제 확인

**이번 동일 경로 진단에서 MAP_MISMATCH를 재현했고, 원인은 공식 지도 로딩보다 앞선 Town02 검사였다. 버전 문제나 지도 이름의 단순 표기 차이가 아니다.** 원인에 직접 해당하는 검사 시점과 기록만 수정했다. 실제 지도 로딩·수정 후 주행은 NOT_RUN이다. 재개04 원값은 유실되어 복구할 수 없으므로 이번 원값으로 과거 파일을 채우지 않았다.

### 실제 반환값과 비교

Run `m4sr-20261012-session-diagnostic-05`, 23:06:05 KST 조회. `client.get_client_version()` = **`0.9.16`**, `get_server_version()` = **`0.9.16`**. `world.get_map().name` = **`Carla/Maps/Town10HD_Opt`**; 공식 SR와 같은 마지막 경로 요소는 `Town10HD_Opt`. 설정은 버전 `0.9.16`, 지도 `Town02`.

Python `/home/taeho/.venvs/m4-scenario-runner-0916/bin/python`, 실제 모듈 `/home/taeho/.venvs/m4-scenario-runner-0916/lib/python3.10/site-packages/carla/__init__.py`. 수집 오류 없음. 검사 시점 `BEFORE_SCENARIO_MAP_LOADING`. 실제 원본은 `results/m4/m4sr-20261012-session-diagnostic-05/identity.json`, 단계별 `identity-00..04.json`, `world-before-validation.json`, `original-guard-error.json`에 보존했다.

기존 비교 `('0.9.16','0.9.16',observed_map)==('0.9.16','0.9.16','Town02')`에서 지도만 불일치. `observer.snapshot → validate_snapshot → runner.run` 순서였다. 공식 고정 커밋 `94ff3b8af752bad2b9d464ad5105868906aa34c0`의 `ScenarioRunner._run_openscenario → OpenScenarioConfiguration._set_carla_town`은 현재 지도가 다를 때 `load_world(self.town)`을 호출한다. 그 후 `_load_and_run_scenario → _load_and_wait_for_world → _prepare_ego_vehicles`로 이어진다. 원인 분류는 **VALIDATION_ORDER_OR_FORMAT_ISSUE(검사 순서)**이며 관측 불일치 분류 MAP_MISMATCH와 구분한다.

Launcher의 기존 Town02 실행 인자는 그대로였으나 초기 World는 Town10HD_Opt였다. 실행 인자가 초기 지도를 선택하지 못한 엔진 내부 이유는 미확정이며 Launcher를 추측으로 바꾸지 않았다. Town10HD_Opt를 Town02로 정규화하거나 모든 지도를 최종 통과시키지 않는다.

### 최소 수정

- `src/autonomy/adapters/session_identity.py`: API 원문·인터프리터·모듈·기대값·phase·Run/session·시각·부분 오류를 판정 전에 단계별 저장. 버전/지도/동시/자료불완전 구분. 읽기 전용 진단은 고정 새 승인과 Windows 준비 영수증을 요구하고 실제 제어 승인은 false.
- `scripts/run_m4_scenario.py`, `scripts/invoke_m4_scenario_session.ps1`: 기존 Launcher/안정화/소유권/창/정리를 재사용하는 읽기 전용 분기만 추가. 별도 1회 서버 예산과 소비 영수증, 기본 실행 비활성. ScenarioRunner·모델 워커·Actor·차량명령 진입 없음.
- `src/autonomy/adapters/scenario_runtime.py`: `record_session_phase`로 initial 원값 저장·검사 후 초기 World/설정/날씨/시점을 복원 기준으로 보존. 초기 지도는 관측값을 기준으로 검사하되 버전·빈 Actor·비동기/렌더링 조건은 기존 그대로. 공식 지도 로딩 후 `IntegratedRunner._load_and_wait_for_world` 입구에서 Town02·버전·Actor·설정을 **base의 설정/tick 및 시나리오 Actor 생성 전에** 엄격히 재검사한다. 기존 World 복원 경로는 초기 지도로 돌아가 비교하도록 그대로 유지. 기본 `validate_snapshot` 수정0, PI/센서/평가기준 변경0.

### 실행·검사·원복

서버1회 PID10396, 23:01:53 KST 시작. 기존 준비 게이트 PASS; 읽기 Client만 실행하고 원래 guard의 MAP_MISMATCH를 저장했다. 진단·서버·부모 supervisor 모두 exit0, 강제종료0, 남은 관련 프로세스/포트0. 지도 로딩0, World 설정 쓰기0, Actor·센서0, 명시 tick0, 추론0, 제어·주행0. 서버 자체의 비동기 시간 진행과 클라이언트 World 변경은 구분한다. **재개04 World 복원 미확인 상태 유지.** 이번 읽기 진단을 World 복원 실증 PASS로 세지 않는다.

Apply/Restore 각각 정식 UAC1회·exit0. 두 규칙 Active/Persistent 원본 주소·포트·DeferToUser와 앱WER키 제거를 독립 readback 확인. 미복원 설정 없음. 덤프 폴더/원본 보존, 덤프0·해당 Windows 오류이벤트0. 관찰 여부 NOT_CONFIRMED. 관리자 준비 스크립트 수정0.

직접 관련 최종 **10 PASS/exit0**: 원문·부분 오류 보존, 분류, 진단 승인 경계, 초기 지도와 최종 지도 분리, 버전/Actor/설정 차단 유지, 공식 mutation 전에 차단, 기존 세션 연결·cleanup·준비 영수증 회귀. 실행 전 소규모5 PASS와 진단 승인 PowerShell 분기 검사도 보존하며 합산해 부풀리지 않는다. 최초 post-fix 검사는 9 PASS/1 FAIL: 버전과 지도 모두 다른 대역에 버전 단독 오류를 기대한 fixture 오류. 버전 단독 사례의 지도를 Town02로 바꿨고 생산 기준 완화0. 별도 초기 Plan 호출에서 `.py` 직접 실행이 Windows 접근거부였으며 지정 Python으로 Plan 실행 exit0, Client0. 로그 원본 모두 보존.

근거: `results/analysis/2026-10-12-m4-system-integration/resume-05/`의 `diagnosis.json`, `diagnostic-source-manifest.json`, `offline-01/02/03.log`, `admin-apply-result.json`, `admin-restore-result.json`, `applied-readback.json`, `restored-readback.json`, `os-after-restore.json`; 실제 생명주기는 같은 run의 `-checks/lifecycle.json`, `supervisor-result.json`, `-server/server-observation.json`. 진단 당시 소스와 이후 검사순서 수정 소스는 별도 manifest로 구분한다.

### 다음 단일 actual의 조건

새 사용자 승인 이후 기존 같은 Town02 정지lead 시험만 검토한다. 새 Run ID/원복 가능 준비/소유권·포트·정상 버전/초기 빈 World의 복원 snapshot 확보 → 공식 XOSC Town02 로딩 → Town02 최종 검사 → 기존 센서·인지·안전 게이트 → 승인된 단일주행 → Actor정리/초기지도·설정복원 검증/서버exit0/Windows원복 순서다. 이번에는 파서·지도 로딩·센서·주행·World 복원을 실증하지 않았다. M4 실제 통합은 계속 NOT_RUN, DDS 미경유. 추가 서버0·commit/push/Notion0; 속도제어PAUSED/C1–C3 FAIL/C4 actual미검증/환경B CLEAR·EXECUTE NOT_READY 유지.''' 
handoff='''## 2026-10-12 최신 — M4 재개05: 지도 로딩 전 Town02 검사 오류 재현·최소 수정

새 승인 읽기진단1회 `m4sr-20261012-session-diagnostic-05`: 실제 client/server 모두 `0.9.16`, raw map `Carla/Maps/Town10HD_Opt`, 기대 Town02. **MAP_MISMATCH 재현; 공식 XOSC의 지도 로딩 전 Town02를 검사한 순서 문제 확인.** 버전 불일치/표기만의 차이 아님. 재개04 자체 원값은 유실 상태로 유지하며 이번 값으로 소급 채우지 않는다. Launcher의 Town02 인자가 초기 지도를 선택하지 못한 내부 원인은 미확정/Launcher 변경0.

원값·모듈·인터프리터·기대값·phase·Run/session·시각·수집오류를 검사 전 저장. 초기 World는 기존 버전/빈Actor/설정 검사를 유지하며 복원 기준으로 보존하고, 공식 XOSC 지도 로딩 후 Actor·base settings/tick 전에 Town02를 엄격히 검사하도록 M4 경계만 수정했다. 공통 validate_snapshot/PI/센서/평가기준 불변. 최종 관련10 PASS/exit0; 최초 fixture 예상 오류1건·수정내용 보존. 수정후 실제 지도 로딩/주행/복원 NOT_RUN.

서버1회 PID10396·diagnostic/runtime/server/supervisor exit0, 강제종료0·프로세스/포트0. 실제 Client/RPC 조회만 수행; load_world/World쓰기/tick/Actor·센서/추론/명령/주행0. Apply/Restore 각UAC1회·exit0, 두 규칙 양쪽저장소/주소·포트·DeferToUser 및 WER제거 독립확인 PASS. 미복원0, 덤프/해당Windows오류0. 사용자관찰 NOT_CONFIRMED. **재개04 World복원 미확인은 그대로 유지**하며 이번 읽기진단을 복원PASS로 바꾸지 않는다.

다음 작업 하나: 새 승인 후 초기 World 복원근거→공식 Town02 로딩→최종 지도/버전 검사→기존 정지lead 단일시험→Actor/World/서버/Windows 원복 실검증. 자동 추가실행 없음. [상세](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), raw `results/m4/m4sr-20261012-session-diagnostic-05/`, `-checks/`·`-server/`, 분석 `results/analysis/2026-10-12-m4-system-integration/resume-05/`. V1·기존미커밋·actual/FAIL 보존, HEAD1a41596742b8e3f911b3768eb3d0894581fc3fce, commit/push/Notion0. M4 실제통합 NOT_RUN/DDS미경유/전체미완료.''' 
status='''## 2026-10-12 최신 — M4 재개05 지도 검사 시점 최소 수정

읽기진단 서버1회: client/server `0.9.16`, 초기 `Carla/Maps/Town10HD_Opt`로 MAP_MISMATCH 재현. 공식 Town02 로딩 전의 검사 순서가 원인. 초기 복원상태 검증과 로딩후 Town02 엄격검사 분리, 관련10 PASS. 실제 지도 로딩·센서·주행0, M4 actual NOT_RUN. 서버/진단exit0·프로세스/포트0·Windows 원복 독립PASS. 재개04 World복원 미확인 유지. [보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md). 추가실행/commit/push/Notion0, 기존FAIL·보류상태 유지.'''
next_action='''## 2026-10-12 최신 — 다음은 새 승인 후 동일 Town02 단일시험

재개05 원인 확인 완료: 버전0.9.16 일치, 초기지도 Town10HD_Opt를 공식 Town02 로딩 전에 검사했던 순서 문제. 관련10 PASS이나 수정후 actual 지도 로딩/World복원/주행 NOT_RUN. 다음 새 승인 범위에서 초기 World snapshot 보존→공식 XOSC 지도 로딩→Town02/버전/빈Actor 엄격검사→기존 센서·안전 게이트→같은 정지lead 단일시험→전체정리·초기World복원·서버종료·Windows원복을 검증한다. 자동 후속실행 없음, 준비·관찰 재질문은 최신 사용자 지침을 따른다. 재개04 World복원 미확인과 모든 과거 FAIL 유지. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).'''
preserved={}
for path,text in [('docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',report),('CHATGPT_HANDOFF_V2.md',handoff),('STATUS.md',status),('NEXT_ACTIONS.md',next_action)]:
    preserved[path]=prepend(path,text)
for path,text in [('docs/DEVELOPMENT_LOG.md','''\n\n## 2026-10-12 M4 재개05 — 읽기진단 및 지도 검사 시점 수정

서버1회에서 client/server0.9.16·초기Carla/Maps/Town10HD_Opt 확인. Town02 로딩 전 guard의 MAP_MISMATCH 재현. 원문/부분실패 사전기록과 초기복원/최종지도 검사 분리. 관련10PASS, 최초9PASS/1FAIL은 버전단독 대역에 지도불일치도 넣은 fixture 오류로 입력수정·로그보존. Windows Apply/Restore exit0·독립readbackPASS, 서버/진단/감독exit0·프로세스/포트0. World쓰기/Actor/tick/추론/주행0, 새실행0. 재개04 World복원 NOT_CONFIRMED와 actual NOT_RUN 유지. 상세 docs/M4_SYSTEM_INTEGRATION_2026-10-12.md 상단 및 resume-05 원본. V1·미커밋·과거증거 보존, commit/push/Notion0.
'''),('docs/DECISIONS.md','''\n\n## 2026-10-12 M4 지도 검증의 단계 분리

실제 읽기진단에서 버전은 양쪽0.9.16, 초기지도는Town10HD_Opt였고 공식 SR XOSC 로딩 전 Town02 guard가 차단했다. 초기 World는 정확한 버전·빈Actor·비동기/렌더링 조건으로 복원근거를 확보하고, 승인된 실제시험에서 공식 SR가 Town02를 로딩한 후 Actor 생성/base설정/tick 전에 Town02를 엄격히 확인한다. 기존 공통검사·정규화·Launcher/시나리오·평가기준은 완화하지 않는다. 이번 실제 load_world는0이며 수정후 실증은 별도 승인 대상. 이전 World복원 미확인을 소급변경하지 않는다.
''')]:
    p=root/path;old=p.read_bytes();p.write_bytes(old+text.encode('utf8'))
    preserved[path]=dict(original_bytes=len(old),original_prefix_preserved=p.read_bytes().startswith(old))
new_json('document-preservation.json',preserved)
new_json('execution-closed.json',dict(run_id=run,execution_authorized=False,budget_consumed=1,
    additional_server_start_allowed=False,actual_driving='NOT_RUN',settings_restore='READBACK_PASS',
    observation_status='NOT_CONFIRMED',utc=datetime.now(timezone.utc).isoformat()))
print('Saved report, V2, status, next actions and append-only log/decision; original document bytes preserved.')
