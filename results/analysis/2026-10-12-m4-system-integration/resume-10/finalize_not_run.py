"""Record this preparation failure; never create a CARLA runtime result."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name, data):
    with (OUT / name).open('x', encoding='utf-8') as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2)

before = load(OUT / 'before.json')
readback = load(OUT / 'post-cancel-readback.json')
closed = load(OUT / 'execution-closed.json')
assert readback['Status'] == 'UNCHANGED_PASS'
assert closed['Failure'] == 'DIAGNOSTICS_APPLY_FAILED'
assert closed['SessionExit'] is None and closed['RestoreExit'] is None
assert not any(row['Present'] for row in readback['RuntimeArtifacts'])
source_manifest = load(OUT / 'preflight-sources.json')
assert all(sha(ROOT / p) == h for p, h in source_manifest.items())

save('preparation-assessment.json', {
    'run_id': 'm4sr-20261013-town02-brake-only-10',
    'overall': 'NOT_RUN', 'preparation': 'FAIL_UAC_OR_LAUNCH_FAILED',
    'reported_os_error': '사용자가 작업을 취소했습니다.',
    'uac_apply_requests': 1, 'server_starts': 0, 'client_rpc_calls': 0,
    'normal_follow_attempts': 0, 'positive_throttle_applications': 0,
    'inference_calls': 0, 'automatic_retries': 0,
    'initial_town02': 'NOT_RUN', 'world_ids_A_to_E': None,
    'same_world': 'NOT_RUN', 'actor_preparation': 'NOT_RUN',
    'sensor_readiness': 'NOT_RUN', 'actor_cleanup': 'NOT_RUN',
    'world_restoration': 'NOT_RUN', 'server_exit': 'NOT_RUN',
    'server_exit_code': None, 'map_api_calls': 0,
    'map_api_count_note': 'Runtime was never entered; not evidence of same-World behavior.',
    'actor_residue': None, 'settings_weather_view_comparison': 'NOT_RUN',
    'windows_settings_unchanged': 'PASS',
    'windows_restoration': 'NOT_RUN_NO_CHANGES_APPLIED',
    'post_related_processes': 0, 'post_related_ports': 0,
    'offline_tests': {'pass': 5, 'fail': 0, 'error': 0, 'exit': 0},
    'orchestration_exit': 1, 'carla_crash_root_cause': 'OPEN',
    'follow_readiness': 'NOT_READY_PENDING_SAME_WORLD_ACTUAL_DIAGNOSIS',
    'next_execution': 'NEW_USER_INSTRUCTION_REQUIRED_NO_AUTOMATIC_UAC_RETRY',
    'scope': 'Preparation assessment, not a synthetic CARLA result.json',
})

title = '## 2026-10-13 — M4 재개10: UAC 취소로 실제 진단 NOT_RUN'
short = '''**실제 초기 Town02·동일 World·센서 준비·정리·설정 복원·서버 종료는 이번에 확인하지 못했다.** Windows 권한 요청이 `사용자가 작업을 취소했습니다`로 종료되어 설정 적용 전 차단됐다. 새 계획 Run `m4sr-20261013-town02-brake-only-10`, UAC Apply 요청1회, 상위 실행 exit1/`DIAGNOSTICS_APPLY_FAILED`; 서버·Client/RPC·Actor·센서·추론·정상주행·양의 throttle·자동 재시도 모두0. 서버 exit은 없음(NOT_RUN).

사후 독립 readback PASS: 방화벽 두 규칙의 PersistentStore/ActiveStore 모두 원래 Any·DeferToUser와 일치, CARLA WER 키·이번 덤프폴더 없음, 관련 프로세스·TCP/UDP 포트0. 설정을 적용하지 않았으므로 원복 호출도 NOT_RUN이며, 이를 실제 원복시험 PASS로 부르지 않는다.

실행 전 최소 보완: A~E의 서버 World.id·지도·frame·simulation time 기록과 동일성 검사, 공급한 SR/프로젝트 Client의 지도 변경 API 시도 기록·호출 전 차단, 재개10 저장 RGB 워밍업 생략, 새 승인·Run ID·서버1회 예산 분리. 관련 Python5PASS/exit0 및 PowerShell 구문·승인 분기 PASS. 코어·ActorPreparation·BRAKE_ONLY 최종 경계·센서 기준·Launcher 기본값 불변. 실제 적용효과는 미검증이다.

다음 하나: **새 재개 지시가 있을 때 정식 UAC부터 같은 무가속 M4Town02 진단을 새 기록으로 수행**. 현재 권한창 반복 요청·서버 실행0, 정상 FOLLOW 준비완료 판정 불가. 재개06/08 NOT_PASSED·World복원 NOT_VERIFIED, Unreal 원인 OPEN, M4미완료 유지. V1·과거V2·실제 원본·기존 미커밋 보존, commit/push/Notion0. 근거: `results/analysis/2026-10-12-m4-system-integration/resume-10/`의 `preparation-assessment.json`, `admin-apply-result.json`, `execution-closed.json`, `post-cancel-readback.json`, `boundary-tests.log`, `preservation-check.json`.
'''
report = '''**실제 초기 Town02에서 동일 World 유지·무가속 센서 준비·Actor 정리·설정 복원·서버 종료까지 확인하지 못했다. 전체 actual NOT_RUN이며, 준비 단계 UAC 취소로 중단했다.**

### 실행 경과와 판정

새 계획 Run ID는 `m4sr-20261013-town02-brake-only-10`이다. 재개10 현재 승인문을 별도 보존했고 이전 승인·예산·영수증은 재사용하지 않았다. 2026-10-13 20:32:30 KST(11:32:30Z) 정식 UAC Apply 요청을 했지만 20:34:32 KST에 OS가 `사용자가 작업을 취소했습니다`를 반환했다. 관리자 프로세스 PID/exitcode는 없으며 helper와 상위 orchestration은 exit1이다. CARLA 서버 종료코드와 혼동하지 않는다. 자동 승인 심사 거절이 아니라 Windows UAC/프로세스 시작 오류다. 재요청·우회·서버 시작 없이 종료했다.

| 요구 항목 | 이번 결과 |
|---|---|
| 실제 초기 Town02 / World ID | NOT_RUN / 값 없음 |
| A 최초RPC, B SR초기화, C Actor생성, D 정리, E 복원 ID | 전부 NOT_RUN |
| 지도 load/reload API | 실행0, Runtime 미진입; 동일 World 증거가 아님 |
| ActorPreparation / GNSS·IMU·RGB·Radar / live RF-DETR | 전부 NOT_RUN |
| 정상 FOLLOW / 양의 throttle | 시도0 / 적용0; BRAKE_ONLY actual 검증 아님 |
| 중간 잔존 경고 / 최종 Actor 수 | NOT_RUN / 미측정(0으로 대체하지 않음) |
| 초기 settings/weather/view 복원·비교 | NOT_RUN |
| CARLA 서버 시작 / 정상 종료 / 종료코드 | 0회 / NOT_RUN / 없음 |
| Windows 준비 설정 적용 | FAIL: UAC_OR_LAUNCH_FAILED |
| Windows 기존 상태 유지 | 독립 readback PASS |
| Windows 원복 호출 | NOT_RUN: 적용된 변경 없음 |
| 다음 정상 FOLLOW 준비 가능 여부 | NOT_READY: 실제 동일 World 진단 필요 |

20:37:02 KST 읽기 확인에서 방화벽 두 규칙이 PersistentStore와 ActiveStore 모두 사전 값과 일치했다(주소·포트 Any, EdgeTraversalPolicy DeferToUser 및 다른 필드 포함). WER app key·새 덤프폴더 없음, CARLA/CrashReport 프로세스와 관련 TCP/UDP 포트0. 준비 백업·설정 영수증·최종 approval·실행 예산 및 이번 runtime/checks/server 폴더가 생성되지 않았다. `approval-pending-diagnostics.json`은 diagnostics_ready=false인 계획으로 유지한다. Windows 설정 원복 성공이나 차량 정리 성공으로 승격하지 않는다. 기존 WSL은 주소 확인을 위해 기동했지만 CARLA Client나 서버를 실행하지 않았으며 다른 WSL 작업을 끄지 않았다.

### 실행 전 최소 보완과 핵심 검사

- `scenario_lifecycle.py`: `record_world_boundary`가 실제 서버 World.id, 지도, frame, simulation timestamp를 A~E에 기록·검사한다. `SameWorldClient`가 전달된 공식 SR/프로젝트 Client의 load_world/reload_world/generate_opendrive_world 시도를 저장하고 API 전달 전에 차단한다. 엔진 내부 호출 전체를 감청한다는 뜻은 아니며 실제 경계 ID를 함께 확인해야 한다. `restore_world`는 D/E 비교가 있어야 성공한다.
- `scenario_runtime.py`: 새 `m4-resume10` 승인·명시 M4Town02·BRAKE_ONLY만 허용. A 최초조회 후 Town02/ID gate를 통과해야 워커·시나리오로 진행. 공식 SR 초기화·Ego/lead 생성 후 B/C 기록. 이번 승인에서 금지된 저장 RGB 워밍업은 생략하고 실제 센서 경로는 그대로 둔다.
- `invoke_m4_scenario_session.ps1`: 새 Run/승인과 서버1회 예산을 별도 연결. Legacy 자동 전환·정상 FOLLOW·추가 재시도 없음.
- `tests/test_scenario_resume10.py`: 새4검사 + 기존 최종 BRAKE_ONLY 경계1검사 **5PASS, FAIL0/ERROR0, exit0**. 전체 회귀는 반복하지 않았다. PowerShell 구문과 실제 승인 분기 추출 검사도 PASS. 재개09의 Python17/PS13+26은 기존 근거로 재사용했으며 이번 새 실행 수에 합산하지 않는다.

실제 오프라인 명령: `D:/CARLA/client-check/Scripts/python.exe -X utf8 -B -m unittest -v test_scenario_resume10 test_scenario_resume08.BrakeOnlyTests.test_final_boundary_forces_brake_and_rejects_ready_or_other_writer` (`PYTHONPATH=src;tests`, 임시 경로는 이번 evidence/temp). 실제 준비 명령은 `resume-10/run-once.ps1` → `invoke-admin.ps1 -Action Apply`; UAC 취소 후 supervisor를 호출하지 않았다. 사후 `check-unchanged.ps1`은 읽기 전용이며 exit0. 작은 준비 스크립트는 이번 evidence에 저장했다. 실행 조건/코어/PI/센서/안정화/평가기준은 변경하지 않았다.

### 보존과 다음 경계

이 결과는 새 CARLA 충돌이나 Radar/센서 성능 실패가 아니다. 초기 Town02 적용·World 동일성·충돌 회피 효과는 여전히 NOT_VERIFIED, 재개06/08의 NOT_PASSED와 Unreal 근본원인 OPEN은 그대로다. 정상 FOLLOW NOT_RUN/M4 미완료, DDS 기존 PASS, 속도제어 PAUSED/C1~C3 FAIL/C4 actual 미검증, 환경B CLEAR/EXECUTE NOT_READY 유지.

V1 519340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94` 보존. V2·보고서·상태 문서는 기존 바이트를 뒤에 그대로 두고 최신 구간만 추가, 개발일지·결정은 누적. Git HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce` 및 기존 미커밋/actual·crash 원본 보존(대조는 preservation-check.json). commit/push/Notion/추가실행0.

권한창 취소 이후 자동 재요청하지 않는다. 다음 사용자 재개 지시가 있을 때 새 Run ID/영수증/예산과 정식 UAC로 같은 무가속 진단을 수행하고 A~E·최종Actor0·설정복원·서버종료를 확인해야 한다. 이번 미실행 결과로 정상 FOLLOW를 허용하지 않는다.

근거 폴더: `results/analysis/2026-10-12-m4-system-integration/resume-10/`. `admin-apply-result.json`과 `run-once.log`는 OS 오류 원문, `execution-closed.json`은 ApplyExit1/SessionExit null, `post-cancel-readback.json`은 독립 상태 확인, `preparation-assessment.json`은 이 근거의 파생 판정이다. 존재하지 않는 runtime result.json을 만들지 않았다.
'''
for name, text in {
    'CHATGPT_HANDOFF_V2.md': short,
    'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md': report,
    'STATUS.md': short,
    'NEXT_ACTIONS.md': '다음 작업은 새 사용자 재개 지시 후 **정식 UAC → 새 M4Town02 무가속 단일진단 → 동일 World A~E/Actor/설정/서버/Windows 독립 판정**이다. 이번 UAC는 OS 취소로 종료됐으며 반복 호출하지 않았다. 서버 예산 미소비0이어도 자동 재실행하지 않는다. 정상 FOLLOW 준비는 실제 진단 성공 전 NOT_READY다.\n\n' + short,
}.items():
    path = ROOT / name
    old = path.read_bytes()
    assert title.encode() not in old
    path.write_bytes((title + '\n\n' + text + '\n---\n\n').encode('utf-8') + old)
for name, text in {
    'docs/DEVELOPMENT_LOG.md': short,
    'docs/DECISIONS.md': '재개10 요구에 맞춰 초기/공식 SR/Actor 생성/정리/설정 복원의 A~E World.id를 기록하고, 공급된 Client의 지도 전환 API는 시도 근거를 남긴 뒤 호출 전에 차단한다. 잘못된 초기 지도에서 Legacy fallback 없음. 이번 요청에서 금지한 저장 RGB 워밍업만 명시적으로 생략하며 기존 live 경로·기준은 유지한다. 이는 5개 오프라인 검사까지 통과했으나 UAC 취소로 실제 적용은 NOT_RUN이다. 권한 취소 후 미소비 서버 예산을 근거로 UAC 반복 요청하거나 실제 결과를 가정하지 않는다.\n',
}.items():
    with (ROOT / name).open('ab') as stream:
        stream.write(('\n\n' + title + '\n\n' + text).encode('utf-8'))

changed = []
missing = []
for p, h in before['files'].items():
    path = ROOT / p
    if not path.exists(): missing.append(p)
    elif sha(path) != h: changed.append(p)
raw_changed = [p for p, h in before['raw'].items() if not (ROOT / p).exists() or sha(ROOT / p) != h]
allowed = {'src/autonomy/adapters/scenario_runtime.py', 'src/autonomy/adapters/scenario_lifecycle.py',
           'scripts/invoke_m4_scenario_session.ps1', 'CHATGPT_HANDOFF_V2.md', 'STATUS.md', 'NEXT_ACTIONS.md',
           'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md', 'docs/DEVELOPMENT_LOG.md', 'docs/DECISIONS.md'}
unexpected = sorted(set(changed) - allowed)
docs_preserved = {}
for path in (OUT / 'before-files').rglob('*.md'):
    relative = path.relative_to(OUT / 'before-files')
    current = (ROOT / relative).read_bytes()
    original = path.read_bytes()
    docs_preserved[str(relative)] = original in current
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
git_status = subprocess.check_output(['git', 'status', '--short'], cwd=ROOT, text=True, encoding='utf-8')
check = {'head': head, 'head_unchanged': head == before['head'],
         'files_compared': len(before['files']), 'changed': sorted(changed),
         'missing': missing, 'unexpected_changes': unexpected,
         'prior_raw_compared': len(before['raw']), 'prior_raw_changed_or_missing': raw_changed,
         'past_document_bytes_preserved': docs_preserved,
         'v1_bytes': (ROOT / 'CHATGPT_HANDOFF.md').stat().st_size,
         'v1_sha256': sha(ROOT / 'CHATGPT_HANDOFF.md'),
         'git_status_after': git_status, 'new_test': 'tests/test_scenario_resume10.py',
         'new_preparation_evidence': str(OUT.relative_to(ROOT)),
         'commit_push_notion': 'NOT_RUN'}
assert check['head_unchanged'] and not missing and not unexpected and not raw_changed
assert all(docs_preserved.values())
assert check['v1_sha256'] == 'fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94'
save('preservation-check.json', check)
print(json.dumps({k: v for k, v in check.items() if k != 'git_status_after'}, ensure_ascii=False, indent=2))
