from pathlib import Path
import hashlib,json,subprocess,shutil
ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
OLD=OUT.parent/'resume-10'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(name,data):
    with (OUT/name).open('x',encoding='utf8') as f:json.dump(data,f,ensure_ascii=False,indent=2)
files=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
write('before.json',{'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
 'git_status':subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True,encoding='utf8'),
 'files':{p:sha(ROOT/p) for p in files if p and (ROOT/p).is_file()},
 'prior_raw_reference':'resume-10/before.json raw; existing baseline retained'})
for p in ['src/autonomy/adapters/scenario_runtime.py','scripts/invoke_m4_scenario_session.ps1',
          'CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/M4_SYSTEM_INTEGRATION_2026-10-12.md','docs/DEVELOPMENT_LOG.md']:
    target=OUT/'before-files'/p;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,target)

# Only bind the newly authorized Run to the already tested same-World path.
p=ROOT/'src/autonomy/adapters/scenario_runtime.py';s=p.read_text(encoding='utf8')
s=s.replace("('m4-resume08','m4-resume10')","('m4-resume08','m4-resume10','m4-resume11')")
s=s.replace("if data.get('approval_id')=='m4-resume10':", "if data.get('approval_id') in ('m4-resume10','m4-resume11'):\n        expected_run={'m4-resume10':'m4sr-20261013-town02-brake-only-10',\n                      'm4-resume11':'m4sr-20261013-town02-brake-only-11'}[data['approval_id']]")
s=s.replace("data.get('run_id')!='m4sr-20261013-town02-brake-only-10'", "data.get('run_id')!=expected_run")
s=s.replace("self.approval.get('approval_id')=='m4-resume10'", "self.approval.get('approval_id') in ('m4-resume10','m4-resume11')")
s=s.replace("same_world_diagnostic=approval.get('approval_id')=='m4-resume10'", "same_world_diagnostic=approval.get('approval_id') in ('m4-resume10','m4-resume11')")
s=s.replace("'reason':'RESUME10_REUSE_PRIOR_EVIDENCE'", "'reason':'SAME_WORLD_DIAGNOSTIC_REUSE_PRIOR_EVIDENCE'")
p.write_text(s,encoding='utf8',newline='\r\n')
p=ROOT/'scripts/invoke_m4_scenario_session.ps1';s=p.read_text(encoding='utf8')
anchor="$resume10=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume10'"
s=s.replace(anchor,anchor+"\n$resume11=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume11'\nif($resume11 -and (-not $brakeOnly -or $initialMapProfile -cne 'M4Town02' -or\n    $a.run_id -cne 'm4sr-20261013-town02-brake-only-11')){throw 'RESUME11_EXACT_SCOPE_REQUIRED'}")
s=s.replace("$brakeRun=if($resume10)","$brakeRun=if($resume11){'m4sr-20261013-town02-brake-only-11'}elseif($resume10)")
s=s.replace("@('m4-resume08','m4-resume10')","@('m4-resume08','m4-resume10','m4-resume11')")
anchor="elseif($resume10){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-10/execution-budget'}"
s=s.replace(anchor,"elseif($resume11){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-11/execution-budget'}\n"+anchor)
p.write_text(s,encoding='utf8',newline='\r\n')

# Reuse helper implementation, not old approvals, receipts, PIDs or budgets.
for name in ['run-once.ps1','invoke-admin.ps1','readback.ps1','check-unchanged.ps1']:
    content=(OLD/name).read_text(encoding='utf8').replace('m4sr-20261013-town02-brake-only-10','m4sr-20261013-town02-brake-only-11').replace('resume10-user-town02-brake-only','resume11-user-town02-brake-only')
    with (OUT/name).open('x',encoding='utf8',newline='\r\n') as f:f.write(content)
authorization='''# Current user authorization scope record — M4 재개11 (summary, not a verbatim attachment)
The current chat instruction newly authorizes one formal Windows UAC Apply request, necessary Restore, and at most one M4Town02 BRAKE_ONLY server session after successful diagnostics preparation/readback. No readiness question. No use of resume10 approvals/receipts/PIDs/budgets. Positive throttle0, normal FOLLOW0, automatic retries0. Same previously approved two firewall rules (Block, Windows172.29.80.1, WSL172.29.86.81, ports2000-2002), app-only WER, restore originals. A-E actual World ID, no map reload/fallback, unchanged ActorPreparation and sensors, final Actor0, same-World settings/weather/view readback before server close. Preserve originals and stop on failure. No saved RGB warmup or broad regression, tuning, commit/push/Notion. If UAC canceled/denied do not retry; supply exact existing preparation command for manual interactive administrator PowerShell. OS cancellation does not establish who canceled or whether UI appeared; remote-session/UAC compatibility remains unverified if relevant.
UAC preannouncement required: 지금 CARLA 진단에 필요한 Windows 관리자 권한 확인창을 요청합니다. 화면에 표시되면 '예'를 눌러 주세요. 승인 이후에는 무가속 진단이 자동 진행됩니다.
'''
with (OUT/'current-authorization-scope.md').open('x',encoding='utf8') as f:f.write(authorization)
run='m4sr-20261013-town02-brake-only-11'
write('approval-pending-diagnostics.json',dict(approval_id='m4-resume11',run_id=run,scope='BRAKE_ONLY',
 scenario='m4_town02_stationary_lead',initial_map_profile='M4Town02',execution_authorized=True,
 observation_ready=False,observation_status='NOT_CONFIRMED',
 observation_confirmation_waiver=dict(authorized=True,run_id=run,instruction_sha256=sha(OUT/'current-authorization-scope.md')),
 criteria_confirmed=True,diagnostics_ready=False,host='172.29.80.1',port=2000,dt_s=.05,observation_s=18,
 requested_speed_kmh=10.,lead_ready_timeout_s=2.,max_server_starts=1,max_positive_throttle_applications=0,
 normal_driving_authorized=False,criteria=dict(approved=True,initial_gap_min_m=9.5,initial_gap_max_m=10.5,
 approach_m=1.,minimum_safe_gap_m=2.,final_gap_min_m=2.5,final_gap_max_m=4.5),
 authorization='Fresh resume11 direct user instruction, scope summary stored/hash identified; BRAKE_ONLY, no saved RGB warmup; FOLLOW fields only unchanged schema compatibility.'))
prior=json.loads((OLD/'preflight-sources.json').read_text())
write('preflight-sources.json',{p:sha(ROOT/p) for p in prior})
print('Fresh records prepared; only runtime/supervisor approval dispatch extended; no actual launch.')
