from pathlib import Path
import json,hashlib,subprocess,difflib
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,data):
    with (OUT/n).open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
apply=read(OUT/'admin-apply-result.json');restore=read(OUT/'admin-restore-result.json')
rb=read(OUT/'restored-readback.json');os=read(OUT/'os-after-restore.json')
assert apply['Status']==restore['Status']=='EXIT_OBSERVED'
assert apply['ExitCode']==restore['ExitCode']==0
assert rb['Status']=='RESTORED_READBACK_PASS'
assert not os['Processes'] and not os['TCP'] and not os['UDP']
assert not any(p['Present'] for p in os['RunPaths'])
assert not (OUT/'approval.json').exists() and not (OUT/'execution-budget').exists()
manifest=read(OUT/'preflight-sources.json')
assert all(sha(ROOT/p)==h for p,h in manifest.items())
save('preparation-assessment.json',{
 'run_id':'m4sr-20261013-town02-brake-only-11','actual_diagnostic':'NOT_RUN',
 'preparation':'FAILED_PARENT_EXIT_CODE_HANDOFF',
 'uac_apply':{'requests':1,'status':'PASS','child_exit_code':0},
 'uac_restore':{'requests':1,'status':'PASS','child_exit_code':0},
 'applied_settings_internal_readback':'PASS','applied_independent_readback':'NOT_RUN',
 'restored_independent_readback':'PASS','orchestration_exit_code':1,
 'parent_apply_restore_exit_fields':None,
 'error':"StrictMode access to undefined LASTEXITCODE after helper returned normally without explicit exit 0.",
 'server_starts':0,'client_rpc_calls':0,'normal_driving_attempts':0,
 'positive_throttle_applications':0,'map_api_calls':0,'inference_calls':0,'automatic_retries':0,
 'initial_map':None,'A_to_E_world_ids':None,'same_world':'NOT_RUN',
 'actor_preparation':'NOT_RUN','sensor_readiness':'NOT_RUN','actor_cleanup':'NOT_RUN',
 'actor_residue_final':None,'world_settings_weather_view_restoration':'NOT_RUN',
 'server_shutdown':'NOT_RUN','server_exit_code':None,
 'related_processes_after':0,'related_ports_after':0,
 'carla_root_cause':'OPEN','normal_follow_readiness':'NOT_READY',
 'offline':'Fresh approval dispatch checked only; prior five tests reused; exit-return original/fix isolated reproduction PASS.',
 'next':'Apply the proven explicit-success-return fix to the next execution helper, then a newly authorized one-session diagnosis; no retry in this task.',
 'scope':'Derived preparation assessment; no fabricated CARLA runtime result.'})

title='## 2026-10-13 — M4 재개11: UAC Apply·Restore PASS / 실행 보조 종료코드 전달 오류 / CARLA NOT_RUN'
brief='''**이번에는 UAC를 통과했지만 실제 초기 Town02·동일 World 유지·Actor 정리·World 설정복원·서버 정상종료는 확인하지 못했다(NOT_RUN).** 새 `m4sr-20261013-town02-brake-only-11`의 Apply 관리자 프로세스 exit0/설정 적용·내부 readback PASS 후, 상위 스크립트가 미정의 `$LASTEXITCODE`를 읽다가 중단했다. 관리자 작업 실패가 아니라 성공 반환 전달 오류다. 정식 Restore도1회/exit0으로 완료하고 별도 독립 readback PASS를 확인했다. 서버·Client/RPC·Actor·센서·추론·양의throttle·정상FOLLOW·자동재시도0.

새 승인ID/Run/예산 연결만 runtime·supervisor에 추가; 재개10의 World/센서/안정화/제동 로직 및 Launcher 기본값 그대로. 새 승인 분기와 금지 범위 검사 PASS, 기존5PASS는 재실행 없이 재사용. 성공 helper의 명시적 `exit 0` 누락→StrictMode 오류를 작은 별도 PowerShell 대역으로 재현하고 `exit 0` 추가 시 반환 성공을 확인했다. 실제 호출 원본은 보존했으며 수정 대역으로 UAC/서버를 다시 호출하지 않았다.

방화벽 두 규칙은 양 저장소에서 원래 Any·DeferToUser 등 모든 필드 복원, 앱별 WER 키 제거, 관련 프로세스·포트0 독립확인. 새 덤프폴더의 쓰기 확인 파일은 보존. 상위 `execution-closed.json`의 ApplyExit/RestoreExit null은 전달 오류이며 실제 관리자 자식 exit0과 구분한다. 준비 완료 approval·서버 예산·runtime 원본은 생성되지 않았다.

다음 하나: **다음 실행 보조 스크립트에 성공반환 `exit 0`을 적용한 뒤 새 승인·새 기록으로 동일 무가속 진단**. 이번에는 추가 UAC/서버 재시도 없이 종료. 재개06/08 NOT_PASSED·Unreal 원인 OPEN·정상FOLLOW NOT_RUN/M4미완료 유지. V1·과거V2·raw/덤프·미커밋 보존, commit/push/Notion0. 재개10의 OS 취소 메시지는 직접 취소자나 창 표시 여부의 증거가 아니며, 사용자가 창을 놓쳤을 가능성도 미확정이다. 이번 UAC 통과를 모든 원격접속 방식의 호환성 증명으로 해석하지 않는다. 근거 `results/analysis/2026-10-12-m4-system-integration/resume-11/`, 상세 보고서 상단.
'''
report='''**UAC Apply 승인은 통과했다. 그러나 실제 초기 Town02에서 동일 World 유지·Actor 정리·설정 복원·서버 정상 종료까지 확인하지 못했다. CARLA 진단 전체 NOT_RUN이다.**

### 1. 이번 실행과 독립 판정

새 Run `m4sr-20261013-town02-brake-only-11`, 새 승인 `m4-resume11`. 현재 사용자 지시의 범위 요약을 별도 기록하고, 기존 helper 구현만 재사용했다. 과거 승인 파일·영수증·PID·예산은 사용하지 않았다. 사용자 요청 문구를 알린 직후 정식 RunAs/UAC를1회 호출했고 추가 채팅 준비 답변을 요구하지 않았다.

| 항목 | 실제 근거 / 판정 |
|---|---|
| UAC Apply | 20:50:54 KST 요청 → 20:51:14 완료, EXIT_OBSERVED/exit0, PASS |
| 준비 설정 | 기존2규칙 Block·승인주소/포트, 앱별WER 적용 및 내부 readback PASS; 상위 독립 적용검사 진입 전 오류 |
| 상위 실행 | exit1, `$LASTEXITCODE` 미정의 StrictMode 오류 |
| 서버 시작 / Client·RPC | 0회 / 0회 |
| 초기 실제 지도 / A~E World ID | NOT_RUN / 모두 미측정 |
| load_world/reload_world | 호출0: Runtime 미진입이며 동일 World 검증이 아님 |
| ActorPreparation / 실제 GNSS·IMU·RGB·Radar / RF-DETR | 모두 NOT_RUN |
| 양의 throttle / 정상 FOLLOW | 0회 / NOT_RUN |
| 중간 Actor 경고 / 최종 Actor 수 | NOT_RUN / 미측정 |
| World settings/weather/view 복원 비교 | NOT_RUN |
| 서버 정상 종료 / exit code / 이번 충돌 | NOT_RUN / 없음 / 서버 미실행 |
| UAC Restore | 20:51:14 요청 → 20:51:30 완료, EXIT_OBSERVED/exit0, PASS |
| Windows 독립 원복 확인 | 20:52:20 KST PASS, 방화벽 양 저장소·WER 확인 |
| 사후 CARLA 프로세스·관련TCP/UDP 포트 | 모두0; World 복원 성공 근거로 사용하지 않음 |
| 다음 정상 FOLLOW 준비 | NOT_READY: 동일 World 무가속 actual 진단 필요 |

시간은 2026-10-13 KST이며 원본에는 UTC가 있다. Apply1/Restore1 외 UAC 재요청0, 서버 자동재시도0. `diagnostics-settings/applied.json`과 관리자 `admin-apply-result.json`에 실제 적용 성공이 있고, `restored.json`/`admin-restore-result.json` 및 별도 `restored-readback.json`이 원복 성공을 입증한다. 새 실행 폴더·최종 approval·서버 예산 파일 없음. 이번 새 덤프폴더 `D:/CARLA/diagnostics/dumps/m4sr-20261013-town02-brake-only-11`의 쓰기확인 파일은 유지한다.

### 2. 실제 오류 원인과 최소 조치

원인 확인: 재사용한 `invoke-admin.ps1`은 관리자 자식의 `ExitCode=0`을 JSON에 저장했지만 성공 경로에서 명시적으로 `exit 0` 하지 않고 반환한다. `run-once.ps1`은 StrictMode 상태에서 이를 호출한 직후 `$applyExit=$LASTEXITCODE`를 수행한다. `Start-Process` 자식의 종료코드는 `$p.ExitCode`에 있으며 부모 PowerShell의 `$LASTEXITCODE`를 자동 설정하지 않는다. 새 프로세스에서 그 변수가 없으므로 서버 진입 전에 예외가 발생했다. finally에서 실제 Restore는 성공했지만 같은 읽기 오류가 반복되어 상위 RestoreExit도 null로 남았다. 이는 원복 실패가 아니며 원본 null 값은 수정하지 않았다.

작은 별도 PowerShell 성공 반환 대역으로 **원본 오류 재현 PASS / 명시적 exit0 추가 시 성공 전달 PASS**를 확인했다. UAC·서버·시스템 변경 없는 격리 검사이며 새 CARLA 검증이 아니다. 원본 실행 helper와 run-once는 그대로 보존했다. 다음 실행 helper의 마지막 성공 경로에 `exit 0` 한 줄을 추가하는 것이 최소 수정안이다. 이번 실제 예산을 재개하거나 Apply를 재요청하지 않았다. `reproduce_exit_contract.ps1`, `exit-fixture/`, `exit-contract-reproduction.log` 참조.

이번 source 변경은 새 승인 식별값 연결뿐이다: `scenario_runtime.py`의 validate_approval 및 기존 same-world 경로에 `m4-resume11`/새 Run을 연결했고, `invoke_m4_scenario_session.ps1`에 새 정확한 scope/Run 검사 및 resume-11 독립 예산을 연결했다. 지도변경 차단·World 기록·BRAKE_ONLY·ActorPreparation·센서·Baseline/PI·Launcher 기본값·수치/판정은 불변이다. 변경한 승인 분기만 Python 및 PowerShell로 검사하고(준비미완료/이전Run/Legacy/FOLLOW/예산증대/양의throttle 거부), 구문 검사 PASS. 재개10의 관련5PASS와 재개09 검사 근거를 재사용했으며 전체 회귀와 저장RGB 워밍업0.

실제 orchestration은 `resume-11/run-once.ps1` 1회/exit1, UAC child는 기존 `scripts/prepare_m4_diagnostics.ps1 -Action Apply` 및 `-Action Restore`(새 RecordDirectory/Run/ApprovalId, `-UserApproved`) 각각1회/exit0. 사후 독립 명령은 `resume-11/readback.ps1 -Mode Restored`와 OS 읽기 조회이며 exit0. 새 실제 실행 호출은 하지 않았다.

### 3. 보존·현재 상태·다음 작업

재개10에서 사용자가 직접 취소했거나 권한창이 표시되지 않았다고 단정하지 않는다. OS 오류 문구만 확인됐으며 사용자가 창을 놓쳤을 가능성도 미확정이다. 이번에는 실제 관리자 작업이 수행됐으므로 UAC 통과가 확인됐지만 모든 원격접속/UAC 방식의 호환성을 확인한 것은 아니다.

기존 재개06/08 NOT_PASSED·World복원 NOT_VERIFIED, Unreal 유발원인 OPEN 유지. 정상 FOLLOW NOT_RUN, M4전체 미완료, 기존 DDS PASS·속도제어 PAUSED·C1~C3 FAIL/C4actual미검증·환경B 실행차단 유지. 새 서버 충돌·Radar 기능 실패로 해석하지 않는다.

V1 519340bytes/SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94`, Git HEAD `1a41596742b8e3f911b3768eb3d0894581fc3fce` 및 기존 미커밋·과거 실제 원본/덤프를 보존한다. V2/상태/보고서 상단 추가, 개발일지 누적. commit/push/Notion0. 다음 하나는 **검증한 성공 반환 수정을 다음 helper에 적용하고, 새 승인·기록으로 같은 무가속 M4Town02 진단**이다. 이번에는 추가 실행 없이 종료한다.

근거 `results/analysis/2026-10-12-m4-system-integration/resume-11/`: `run-once.log`, `execution-closed.json`, `admin-apply-result.json`, `admin-restore-result.json`, `diagnostics-settings/`, `restored-readback.json`, `os-after-restore.json`, `preparation-assessment.json`, 승인분기 검사·exit 대역 재현 로그, `preservation-check.json`. assessment는 파생 판정이며 존재하지 않는 CARLA result.json을 만들지 않았다.
'''
for name,text in {'CHATGPT_HANDOFF_V2.md':brief,'STATUS.md':brief,
                  'NEXT_ACTIONS.md':'다음 하나: 성공 helper의 명시적 `exit 0` 반환을 적용한 후, 새 승인·Run으로 같은 무가속 진단. 이번 자동 재시도 없음.\n\n'+brief,
                  'docs/M4_SYSTEM_INTEGRATION_2026-10-12.md':report}.items():
    p=ROOT/name;b=p.read_bytes();assert title.encode() not in b
    p.write_bytes((title+'\n\n'+text+'\n---\n\n').encode()+b)
with (ROOT/'docs/DEVELOPMENT_LOG.md').open('ab') as f:f.write(('\n\n'+title+'\n\n'+brief).encode())
before=read(OUT/'before.json')
changed=[p for p,h in before['files'].items() if (ROOT/p).exists() and sha(ROOT/p)!=h]
missing=[p for p in before['files'] if not (ROOT/p).exists()]
allowed={'src/autonomy/adapters/scenario_runtime.py','scripts/invoke_m4_scenario_session.ps1','CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/M4_SYSTEM_INTEGRATION_2026-10-12.md','docs/DEVELOPMENT_LOG.md'}
unexpected=sorted(set(changed)-allowed)
raw=read(OUT.parent/'resume-10/before.json')['raw']
raw_changed=[p for p,h in raw.items() if not (ROOT/p).exists() or sha(ROOT/p)!=h]
preserved={str(p.relative_to(OUT/'before-files')):p.read_bytes() in (ROOT/p.relative_to(OUT/'before-files')).read_bytes() for p in (OUT/'before-files').rglob('*.md')}
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert not missing and not unexpected and not raw_changed and all(preserved.values()) and head==before['head']
assert sha(ROOT/'CHATGPT_HANDOFF.md')=='fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94'
for p in ['src/autonomy/adapters/scenario_runtime.py','scripts/invoke_m4_scenario_session.ps1']:
    diff=''.join(difflib.unified_diff((OUT/'before-files'/p).read_text().splitlines(True),(ROOT/p).read_text().splitlines(True),fromfile=p+' before',tofile=p+' after'))
    with (OUT/(Path(p).name+'.diff')).open('x',encoding='utf8') as f:f.write(diff)
save('preservation-check.json',{'head':head,'files_compared':len(before['files']),'changed':changed,'missing':missing,
 'unexpected_changes':unexpected,'prior_raw_compared':len(raw),'prior_raw_changes':raw_changed,
 'past_document_bytes_preserved':preserved,'v1_bytes':(ROOT/'CHATGPT_HANDOFF.md').stat().st_size,
 'v1_sha256':sha(ROOT/'CHATGPT_HANDOFF.md'),'preflight_sources_unchanged_during_execution':True,
 'git_status_after':subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True,encoding='utf8'),
 'commit_push_notion':'NOT_RUN'})
print('Saved actual preparation/restore outcome; CARLA NOT_RUN. Preservation PASS; changed:',changed)
