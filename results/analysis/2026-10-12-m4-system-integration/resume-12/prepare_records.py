from pathlib import Path
import hashlib,json,subprocess,shutil
ROOT=Path(__file__).resolve().parents[4];OUT=Path(__file__).resolve().parent;OLD=OUT.parent/'resume-11'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,d):
    with (OUT/n).open('x',encoding='utf8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
files=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
save('before.json',{'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
 'git_status':subprocess.check_output(['git','status','--short'],cwd=ROOT,text=True,encoding='utf8'),
 'files':{p:sha(ROOT/p) for p in files if p and (ROOT/p).is_file()}})
for p in ['src/autonomy/adapters/scenario_runtime.py','scripts/invoke_m4_scenario_session.ps1','CHATGPT_HANDOFF_V2.md','STATUS.md','NEXT_ACTIONS.md','docs/M4_SYSTEM_INTEGRATION_2026-10-12.md','docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md']:
    dest=OUT/'before-files'/p;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/p,dest)
p=ROOT/'src/autonomy/adapters/scenario_runtime.py';s=p.read_text(encoding='utf8')
s=s.replace("('m4-resume08','m4-resume10','m4-resume11')","('m4-resume08','m4-resume10','m4-resume11','m4-resume12')")
s=s.replace("('m4-resume10','m4-resume11')","('m4-resume10','m4-resume11','m4-resume12')")
s=s.replace("'m4-resume11':'m4sr-20261013-town02-brake-only-11'}", "'m4-resume11':'m4sr-20261013-town02-brake-only-11',\n                      'm4-resume12':'m4sr-20261013-town02-brake-only-12'}")
p.write_text(s,encoding='utf8',newline='\r\n')
p=ROOT/'scripts/invoke_m4_scenario_session.ps1';s=p.read_text(encoding='utf8')
anchor="$resume11=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume11'"
s=s.replace(anchor,anchor+"\n$resume12=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume12'\nif($resume12 -and (-not $brakeOnly -or $initialMapProfile -cne 'M4Town02' -or\n    $a.run_id -cne 'm4sr-20261013-town02-brake-only-12')){throw 'RESUME12_EXACT_SCOPE_REQUIRED'}")
s=s.replace('$brakeRun=if($resume11)',"$brakeRun=if($resume12){'m4sr-20261013-town02-brake-only-12'}elseif($resume11)")
s=s.replace("@('m4-resume08','m4-resume10','m4-resume11')","@('m4-resume08','m4-resume10','m4-resume11','m4-resume12')")
anchor="elseif($resume11){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-11/execution-budget'}"
s=s.replace(anchor,"elseif($resume12){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-12/execution-budget'}\n"+anchor)
p.write_text(s,encoding='utf8',newline='\r\n')
for name in ['run-once.ps1','invoke-admin.ps1','readback.ps1']:
    s=(OLD/name).read_text(encoding='utf8').replace('m4sr-20261013-town02-brake-only-11','m4sr-20261013-town02-brake-only-12').replace('resume11-user-town02-brake-only','resume12-user-town02-brake-only')
    if name=='invoke-admin.ps1':
        old="if($r.ExitCode -ne 0 -or $r.Status -ne 'EXIT_OBSERVED'){exit 1}"
        assert old in s
        s=s.replace(old,"if($r.Status -ne 'EXIT_OBSERVED' -or $null -eq $r.ExitCode){exit 1}\nif($r.ExitCode -ne 0){exit ([int]$r.ExitCode)}\nexit 0")
    if name=='run-once.ps1':
        s=s.replace("$project=(Get-Location).Path", "$project=(Get-Location).Path\n$shell=(Get-Process -Id $PID).Path")
        s=s.replace("& (Join-Path $PSScriptRoot 'invoke-admin.ps1')", "& $shell -NoProfile -File (Join-Path $PSScriptRoot 'invoke-admin.ps1')")
    with (OUT/name).open('x',encoding='utf8',newline='\r\n') as f:f.write(s)
scope='''# Current user instruction scope — resume12 (summary)
New authorization: minimal actual helper success/failure exit-code fix and no-UAC return tests, then one formal UAC Apply, necessary formal Restore once, CARLA server maximum1 with new Run/approval/budget. No readiness question. M4Town02/BRAKE_ONLY, actual initial Town02 and A-E same World ID mandatory, no load/reload fallback, ActorPreparation unchanged (both3D<=0.2m/s continuously1s in2s), sensors existing freshness, project/SR/runtime ownership cleanup, finalActor0 and same-World settings/weather/view RPC readback before server stop. Positive throttle0, normalFOLLOW0, retry0. Existing app WER and only2 existing firewallrules temporarily Block/scoped172.29.80.1-172.29.86.81/ports2000-2002 with restoration/readback. Preserve previous raw/V1/uncommitted and UE root causeOPEN. No core/PI/sensor/model/renderer/ScenarioRunner/XOSC changes, no commit/push/Notion/newfeatures. Explicit child exit0 only for real success; failure/denial/exception must remain nonzero. Stop after this diagnosis.
'''
with (OUT/'current-authorization-scope.md').open('x',encoding='utf8') as f:f.write(scope)
run='m4sr-20261013-town02-brake-only-12'
save('approval-pending-diagnostics.json',dict(approval_id='m4-resume12',run_id=run,scope='BRAKE_ONLY',scenario='m4_town02_stationary_lead',initial_map_profile='M4Town02',execution_authorized=True,observation_ready=False,observation_status='NOT_CONFIRMED',observation_confirmation_waiver=dict(authorized=True,run_id=run,instruction_sha256=sha(OUT/'current-authorization-scope.md')),criteria_confirmed=True,diagnostics_ready=False,host='172.29.80.1',port=2000,dt_s=.05,observation_s=18,requested_speed_kmh=10.,lead_ready_timeout_s=2.,max_server_starts=1,max_positive_throttle_applications=0,normal_driving_authorized=False,criteria=dict(approved=True,initial_gap_min_m=9.5,initial_gap_max_m=10.5,approach_m=1.,minimum_safe_gap_m=2.,final_gap_min_m=2.5,final_gap_max_m=4.5),authorization='Fresh resume12 user instruction; summary hash, no prior approval reuse; normal FOLLOW schema criteria not exercised.'))
previous=json.loads((OLD/'preflight-sources.json').read_text())
paths=list(previous)+[str((OUT/p).relative_to(ROOT)).replace('\\','/') for p in ('invoke-admin.ps1','run-once.ps1','readback.ps1')]
save('preflight-sources.json',{p:sha(ROOT/p) for p in paths})
for name in ('check-dispatch.ps1','check_dispatch.py'):
    s=(OLD/name).read_text().replace('resume11','resume12').replace('resume-11','resume-12')
    with (OUT/name).open('x',encoding='utf8') as f:f.write(s)
print('Fresh resume12 records, actual helper explicit success/failure return, native-process parent call prepared.')
