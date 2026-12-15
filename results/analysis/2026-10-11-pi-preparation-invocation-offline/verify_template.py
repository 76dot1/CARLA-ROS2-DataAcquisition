from pathlib import Path
import json,subprocess
root=Path.cwd();out=root/'results/analysis/2026-10-11-pi-preparation-invocation-offline'
plan=json.loads((out/'next-actual-invocation-verified.json').read_text('utf-8'))
case=out/'template-verification';case.mkdir()
checks=root/'results/m3/m3pi-20261011-straight-baseline-01-checks'
server=root/'results/m3/m3pi-20261011-straight-baseline-01-server'
quote=lambda s:"'"+str(s).replace("'","''")+"'"
command=plan['command'];argv=plan['argv']
for key,value in {'-Mode':'Replay','-ReceiptPath':server/'server-started.json','-SupervisorReceiptPath':checks/'supervisor-start.json','-BeforePath':checks/'os-before-launch.json','-OutputDirectory':case/'invocation'}.items():
    original=argv[argv.index(key)+1]
    command=command.replace(quote(key)+','+quote(original),quote(key)+','+quote(value))
command=command.replace(quote(case/'invocation')+')',quote(case/'invocation')+",'-TimelinePath',"+quote(checks/'os-timeline.jsonl')+')')
assert "'-Mode','Replay'" in command and "'-TimelinePath'" in command
(case/'exact-offline-command.ps1.txt').write_text(command,encoding='utf-8')
with (case/'stdout.log').open('wb') as stdout,(case/'stderr.log').open('wb') as stderr:
    p=subprocess.Popen([plan['executable'],'-Command',command],cwd=root,stdout=stdout,stderr=stderr);code=p.wait(timeout=45)
gate=json.loads((case/'invocation/gate.json').read_text('utf-8-sig'))
assert code==gate['ExitCode']==gate['ObserverExitCode']==0
assert gate['Status']=='PREPARATION_GATE_PASS' and gate['AllowRpcProbe'] is True
assert gate['RpcStatus']=='NOT_VERIFIED' and gate['Scope']=='OFFLINE_SAVED_OS_REPLAY'
r=dict(id='m3_pi_invocation.exact_frozen_template_offline',status='PASS',exit_code=code,scope='OFFLINE_TEMPLATE_REPLAY',pid=p.pid,actual=0,gate=gate)
with (case/'result.json').open('x',encoding='utf-8') as f:json.dump(r,f,ensure_ascii=False,indent=2)
print('Exact frozen outer command -> caller -> child -> JSON gate: PASS, exit 0.')
