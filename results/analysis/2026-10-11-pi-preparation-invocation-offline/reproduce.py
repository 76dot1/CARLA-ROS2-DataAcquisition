"""Offline subprocess replay. Never run original LIVE OS collection."""
from pathlib import Path
import json, subprocess, hashlib, shutil, os
ROOT=Path.cwd();OUT=ROOT/'results/analysis/2026-10-11-pi-preparation-invocation-offline'
PWSH='C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe'
CHECKS=ROOT/'results/m3/m3pi-20261011-straight-baseline-01-checks'
SERVER=ROOT/'results/m3/m3pi-20261011-straight-baseline-01-server'
ACTUAL=json.loads((ROOT/'results/m3/m3pi-20261011-straight-baseline-02-checks/preparation-actual-invocation.json').read_text('utf-8-sig'))['command']
SCRIPT=ROOT/'scripts/observe_m3_pi_preparation.ps1'
def q(s):return "'"+str(s).replace("'","''")+"'"
def save(p,obj):
    with p.open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2)
def run(name,script=SCRIPT,mode='Replay',nested=False):
    case=OUT/name;case.mkdir()
    for n in ('supervisor-start.json','os-before-launch.json'):shutil.copyfile(CHECKS/n,case/n)
    args=['-Mode',mode,'-ActualAuthorized','-ReceiptPath',str(SERVER/'server-started.json'),'-SupervisorReceiptPath',str(case/'supervisor-start.json'),'-BeforePath',str(case/'os-before-launch.json'),'-OutputDirectory',str(case/'preparation')]
    if mode=='Replay':args+=['-TimelinePath',str(CHECKS/'os-timeline.jsonl')]
    if nested:
        # Exact saved upper-command skeleton, adapting only safe input/output paths and mode.
        command=ACTUAL.replace("$checks=Join-Path $taskRoot 'results/m3/m3pi-20261011-straight-baseline-02-checks'",'$checks='+q(case))
        command=command.replace("$server=Join-Path $taskRoot 'results/m3/m3pi-20261011-straight-baseline-02-server'",'$server='+q(SERVER))
        command=command.replace('& ./scripts/observe_m3_pi_preparation.ps1','& '+q(script))
        command=command.replace('-Mode Live','-Mode '+mode)
        if mode=='Replay':command=command.replace(' 1>',' -TimelinePath '+q(CHECKS/'os-timeline.jsonl')+' 1>')
        argv=[PWSH,'-Command',command] # Same current exec shell form; no added -NoProfile.
    else:argv=[PWSH,'-NoProfile','-File',str(script),*args]
    env={k:os.environ.get(k) for k in ('PSModulePath','PSExecutionPolicyPreference')}
    save(case/'invocation.json',dict(argv=argv,cwd=str(ROOT),mode=mode,scope='OFFLINE_SAVED_FIXTURE',separate_process=True,environment=env,script_sha256=hashlib.sha256(script.read_bytes()).hexdigest()))
    with (case/'stdout.log').open('wb') as stdout,(case/'stderr.log').open('wb') as stderr:
        proc=subprocess.Popen(argv,cwd=ROOT,stdout=stdout,stderr=stderr);code=proc.wait(timeout=45)
    result=dict(exit_code=code,pid=proc.pid,json_files=[str(p.relative_to(case)) for p in case.rglob('*.json')],actual_server=0,actual_rpc=0)
    save(case/'execution.json',result);print(name,code)
    return result
run('before-file-replay')
run('before-actual-upper-replay',nested=True)
# Diagnostic copies only. All LIVE OS reads and wall clock are replaced with saved fixture.
source=SCRIPT.read_text('utf-8-sig')
left=source.index('function Get-M3LiveSnapshot(');right=source.index("\nif ($MyInvocation.InvocationName",left)
fake=source[:left]+'''function Get-M3LiveSnapshot([string]$ServerDirectory) {
 [Console]::Error.WriteLine('OFFLINE_FIXTURE_READER_ENTERED')
 return Get-Content -LiteralPath '''+q(CHECKS/'os-startup-12.json')+''' -Raw | ConvertFrom-Json -DateKind String
}
'''+source[right:]
fake=fake.replace('$clock={[DateTimeOffset]::UtcNow}',"$clock={[DateTimeOffset]::Parse('2026-10-11T10:56:09.6899224+00:00')}")
fake=fake.replace(" } catch {\n  $result=[pscustomobject]", " } catch {\n  [Console]::Error.WriteLine('DIAGNOSTIC_PRIMARY: '+$_.Exception.Message+' STACK: '+$_.ScriptStackTrace)\n  $result=[pscustomobject]")
fake=fake.replace("  $save={param", "  [Console]::Error.WriteLine(('DIAGNOSTIC_CONTEXT: '+(@{Pid=$PID;Version=$PSVersionTable.PSVersion.ToString();Executable=(Get-Process -Id $PID).Path;PWD=$PWD.Path;PSScriptRoot=$PSScriptRoot;WriterDefined=[bool](Get-Command Write-M3NewJson);ReaderDefined=[bool](Get-Command Get-M3LiveSnapshot);ErrorAction=[string]$ErrorActionPreference}|ConvertTo-Json -Compress)))\n  $save={param")
path=OUT/'original-live-fixture-diagnostic.ps1';path.write_text(fake,encoding='utf-8')
run('before-file-live-fixture',script=path,mode='Live')
run('before-actual-upper-live-fixture',script=path,mode='Live',nested=True)
save(OUT/'reproduction-scope.json',dict(original_actual_primary='PRIMARY_ERROR_NOT_RECOVERABLE',original_actual_final='Write-M3NewJson CommandNotFound',live_replacement='Get-M3LiveSnapshot body and clock only; diagnostic stderr added',original_source_unchanged=SCRIPT.read_bytes()==(OUT/'backup/scripts/observe_m3_pi_preparation.ps1').read_bytes()))
