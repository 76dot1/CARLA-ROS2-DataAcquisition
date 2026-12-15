"""Actual session entry/child processes with OS/CARLA boundaries replaced by fixtures."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pi_session',ROOT/'scripts/m3_pi_session.py')
session=importlib.util.module_from_spec(spec);spec.loader.exec_module(session)
PWSH=Path('C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe')

def dump(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x),encoding='utf-8')


class WiringTests(unittest.TestCase):
    def setUp(self):
        parent=Path(os.environ['M3_SESSION_TEST_OUTPUT']);parent.mkdir(parents=True,exist_ok=True)
        self.root=Path(tempfile.mkdtemp(prefix='한글 space ',dir=parent)).resolve()
        (self.root/'scripts').mkdir();self.pair=self.root/'results/m3/pair';self.pair.mkdir(parents=True)
        self.s=dict(Scope='AUTHORIZED_PI_PILOT',Root=str(self.root),RunId='m3pi-test-baseline-04',Policy='baseline',
                    PowerShell=str(PWSH),Python=sys.executable,UserReady=True,SourceManifest=str(self.pair/'source.json'),BaselineGate=None)
        for k,suffix in [('Checks','-checks'),('Server','-server'),('Raw','')]:self.s[k]=str(self.root/'results/m3'/(self.s['RunId']+suffix))
        Path(self.s['Checks']).mkdir();dump(Path(self.s['SourceManifest']),{})
        self.file=self.pair/'session.json';dump(self.file,self.s)
        self.rootpatch=patch.object(session,'ROOT',self.root);self.rootpatch.start();self.addCleanup(self.rootpatch.stop)
        self.install_process_fixtures()

    def install_process_fixtures(self):
        code=(ROOT/'scripts/invoke_m3_pi_session.ps1').read_text('utf-8-sig')
        # Only OS/process-launch boundaries are replaced. Actual -File entry,
        # path validation, argument builder, subprocess capture and branching remain.
        overrides=r'''
function Get-PIOS($s){return @{Processes=@();Ports=@();Crashes=@();FatalLogMatches=@();UTC='2026-10-11T00:00:00Z'}}
function Start-PISupervisor($s,[string]$Path){
 New-Item -ItemType Directory -Path $s.Server | Out-Null
 Write-PINew (Join-Path $s.Checks 'supervisor-start.json') @{RunId=$s.RunId;Pid=91}
 Write-PINew (Join-Path $s.Server 'server-started.json') @{ServerPid=92;CreatedAt='2026-10-11T00:00:00Z';Plan=@{Executable='fixture-server';Stdout=(Join-Path $s.Server 'stdout.log')}}
 return [pscustomobject]@{HasExited=$false}
}
function Invoke-PIWindow($s,[string]$Operation){
 $receipt=Get-Content (Join-Path $s.Server 'server-started.json') -Raw|ConvertFrom-Json
 Write-PINew (Join-Path $s.Checks ('server-window-'+$Operation.ToLower()+'.json')) @{ServerPid=$receipt.ServerPid;Windows=@(@{Visible=$true;Minimized=$false})}
 if($Operation -eq 'Close'){
  Write-PINew (Join-Path $s.Server 'server-observation.json') @{State='EXIT_OBSERVED';ExitCode=0}
  Write-PINew (Join-Path $s.Checks 'supervisor-exit.json') @{RunId=$s.RunId;SupervisorPid=91;SupervisorExitCode=0}
 }
}
function Get-Process {param($Id,$ErrorAction) return $null}
'''
        marker="if($MyInvocation.InvocationName -ne '.') {"
        (self.root/'scripts/invoke_m3_pi_session.ps1').write_text(code.replace(marker,overrides+'\n'+marker),encoding='utf-8')
        (self.root/'scripts/observe_m3_pi_preparation.ps1').write_text('# OFFLINE FIXTURE',encoding='utf-8')
        caller=r'''
param($PowerShellExecutable,$Mode,[switch]$ActualAuthorized,$ReceiptPath,$SupervisorReceiptPath,$BeforePath,$OutputDirectory)
$ErrorActionPreference='Stop'
$s=Get-Content $ReceiptPath -Raw|ConvertFrom-Json -DateKind String
New-Item -ItemType Directory -Path (Join-Path $OutputDirectory 'preparation') -Force|Out-Null
$last=@{ApprovedServerPid=$s.ServerPid;ExpectedExecutable=$s.Plan.Executable;ExpectedCreatedUTC=$s.CreatedAt;ReadyForRpcProbe=$true;PortStatus='PORT_LISTEN_CONFIRMED';AgeSeconds=244}
$result=@{Status='SERVER_PROCESS_READY_FOR_RPC_PROBE';ExitCode=0;Scope='LIVE_OS_OBSERVATION_ONLY';Last=$last}
$result|ConvertTo-Json -Depth 12|Set-Content (Join-Path $OutputDirectory 'preparation/passive-ready.json')
@{ExitCode=0}|ConvertTo-Json|Set-Content (Join-Path $OutputDirectory 'observer-exit.json')
@{Status='PREPARATION_GATE_PASS';AllowRpcProbe=$true;ExitCode=0;ObserverExitCode=0;RpcStatus='NOT_VERIFIED';Scope='LIVE_OS_OBSERVATION_ONLY';Last=$last;ResultPath=(Join-Path $OutputDirectory 'preparation/passive-ready.json')}|ConvertTo-Json -Depth 12|Set-Content (Join-Path $OutputDirectory 'gate.json')
@{Arguments=@('-NoProfile','-File',(Join-Path $PSScriptRoot 'observe_m3_pi_preparation.ps1'),'-ReceiptPath',$ReceiptPath,'-SupervisorReceiptPath',$SupervisorReceiptPath,'-BeforePath',$BeforePath,'-OutputDirectory',(Join-Path $OutputDirectory 'preparation'));CallerSha256=(Get-FileHash $PSCommandPath).Hash.ToLowerInvariant()}|ConvertTo-Json -Depth 12|Set-Content (Join-Path $OutputDirectory 'invocation.json')
Write-Output 'OFFLINE_FIXTURE_CHILD_STDOUT';[Console]::Error.WriteLine('OFFLINE_FIXTURE_CHILD_STDERR');exit 0
'''
        (self.root/'scripts/invoke_m3_pi_preparation.ps1').write_text(caller,encoding='utf-8')

    def ps(self,action):
        args=[str(PWSH),'-NoProfile','-File',str(self.root/'scripts/invoke_m3_pi_session.ps1'),'-Action',action,'-SessionPath',str(self.file)]
        p=subprocess.run(args,cwd=self.root.parent,capture_output=True,timeout=25)
        dump(self.root/(action+'-process.json'),dict(argv=args,cwd=str(self.root.parent),exit=p.returncode,stdout=p.stdout.decode('utf-8','replace'),stderr=p.stderr.decode('utf-8','replace')))
        return p

    def prepare(self):
        p=self.ps('Prepare');self.assertEqual(p.returncode,0,p.stderr.decode('utf-8','replace'))

    def ready(self):
        self.prepare();dump(Path(self.s['Checks'])/'server-precheck.json',dict(RunId=self.s['RunId'],status='PASS_MAP_ACTORS_ONLY'))
        self.assertEqual(self.ps('Show').returncode,0)

    def test_real_entry_and_child_arguments_gate_then_normal_cleanup(self):
        self.ready();session.admit_run(self.s)
        inv=session.read(Path(self.s['Checks'])/'preparation-invocation.json')
        self.assertEqual(inv['Arguments'][:3],['-NoProfile','-File',str(self.root/'scripts/invoke_m3_pi_preparation.ps1')])
        self.assertEqual(inv['Arguments'][3:8],['-PowerShellExecutable',str(PWSH),'-Mode','Live','-ActualAuthorized'])
        self.assertIn('OFFLINE_FIXTURE_CHILD_STDOUT',(Path(self.s['Checks'])/'preparation.stdout.log').read_text())
        self.assertIn('OFFLINE_FIXTURE_CHILD_STDERR',(Path(self.s['Checks'])/'preparation.stderr.log').read_text())
        p=self.ps('Close');self.assertEqual(p.returncode,0,p.stderr.decode())
        self.assertEqual(session.read(Path(self.s['Checks'])/'lifecycle.json')['Status'],'SERVER_EXIT_PASS')

    def test_preparation_failure_blocks_no_gate(self):
        (self.root/'scripts/invoke_m3_pi_preparation.ps1').write_text('exit 37')
        p=self.ps('Prepare');self.assertNotEqual(p.returncode,0)
        self.assertEqual(session.read(Path(self.s['Checks'])/'preparation-exit.json')['ExitCode'],37)
        with self.assertRaises(ValueError):session.preparation_gate(self.s)
        self.assertFalse(Path(self.s['Raw']).exists())

    def test_old_pid_gate_rejected(self):
        self.prepare();p=Path(self.s['Server'])/'server-started.json';j=session.read(p);j['ServerPid']=93;dump(p,j)
        with self.assertRaisesRegex(ValueError,'IDENTITY'):session.preparation_gate(self.s)

    def test_old_result_path_rejected(self):
        self.prepare();p=Path(self.s['Checks'])/'preparation-invocation/gate.json';j=session.read(p);j['ResultPath']=str(self.root/'old/passive-ready.json');dump(p,j)
        with self.assertRaisesRegex(ValueError,'RESULT'):session.preparation_gate(self.s)

    def test_old_receipt_argument_rejected(self):
        self.prepare();p=Path(self.s['Checks'])/'preparation-invocation/invocation.json';j=session.read(p);j['Arguments'][4]=str(self.root/'old/server-started.json');dump(p,j)
        with self.assertRaisesRegex(ValueError,'ARGUMENT'):session.preparation_gate(self.s)

    def test_new_run_paths_and_user_gate_are_strict(self):
        self.assertEqual(session.load_session(self.file),self.s)
        bad=copy.deepcopy(self.s);bad['Server']=str(self.root/'results/m3/m3pi-old-server');dump(self.file,bad)
        with self.assertRaisesRegex(ValueError,'PATH'):session.load_session(self.file)
        self.assertNotEqual(self.ps('Prepare').returncode,0)
        self.assertFalse(Path(self.s['Server']).exists())

    def test_runner_failure_exit_and_receipt_preserved(self):
        self.ready()
        def fail(*a,**k):raise SystemExit(7)
        self.assertEqual(session.run_once(self.s,run=fail),7)
        r=session.read(Path(self.s['Checks'])/'runner-receipt.json');self.assertEqual(r['exit_code'],7)
        self.assertEqual(r['argv'][-6:],['--host','127.0.0.1','--port','2000','--connect-timeout','30'])
        self.assertEqual(len(list(self.pair.glob('runner-attempt-*.json'))),1)

    def test_candidate_rejected_before_server_on_failed_baseline(self):
        self.s['Policy']='candidate';self.s['BaselineGate']=str(self.pair/'baseline-gate.json');dump(self.file,self.s)
        dump(Path(self.s['BaselineGate']),dict(status='ATTEMPT_GATE_FAILED',SourceManifest={}))
        self.assertNotEqual(self.ps('Prepare').returncode,0)
        self.assertFalse(Path(self.s['Server']).exists())

    def test_candidate_success_uses_distinct_paths(self):
        self.s['Policy']='candidate';self.s['RunId']='m3pi-test-candidate-04'
        for k,suffix in [('Checks','-checks'),('Server','-server'),('Raw','')]:self.s[k]=str(self.root/'results/m3'/(self.s['RunId']+suffix))
        Path(self.s['Checks']).mkdir();self.s['BaselineGate']=str(self.pair/'baseline-gate.json')
        dump(Path(self.s['BaselineGate']),dict(status='BASELINE_VALID_FOR_COMPARISON',SourceManifest={}));dump(self.file,self.s)
        self.ready();session.admit_run(self.s)
        self.assertIn('candidate-04',session.runner_arguments(self.s)[4])

    def test_attempt_budget_and_existing_paths_block(self):
        for n in range(4):session.claim_budget(self.s,'runner')
        with self.assertRaisesRegex(ValueError,'BUDGET'):session.claim_budget(self.s,'runner')
        Path(self.s['Raw']).mkdir();self.assertNotEqual(self.ps('Prepare').returncode,0)

    def test_source_change_blocks_before_server(self):
        dump(Path(self.s['SourceManifest']),{'scripts/m3_pi_window.ps1':'bad'})
        self.assertNotEqual(self.ps('Prepare').returncode,0);self.assertFalse(Path(self.s['Server']).exists())

    def test_native_supervisor_file_dispatch_and_exit(self):
        code=(ROOT/'scripts/invoke_m3_pi_session.ps1').read_text('utf-8-sig')
        marker="if($MyInvocation.InvocationName -ne '.') {"
        os_fixture="function Get-PIOS($s){return @{Processes=@();Ports=@();Crashes=@();FatalLogMatches=@();UTC='2026-10-11T00:00:00Z'}}\n"
        (self.root/'scripts/invoke_m3_pi_session.ps1').write_text(code.replace(marker,os_fixture+marker),encoding='utf-8')
        launcher=r'''
param($Mode,$InstallRoot,$OutputDirectory,$Renderer,[switch]$CaptureLogs)
New-Item -ItemType Directory $OutputDirectory|Out-Null
@{ServerPid=92;CreatedAt='2026-10-11T00:00:00Z';Plan=@{Executable='fixture-server';Stdout=(Join-Path $OutputDirectory 'stdout.log')}}|ConvertTo-Json -Depth 8|Set-Content (Join-Path $OutputDirectory 'server-started.json')
@{State='EXIT_OBSERVED';ExitCode=0}|ConvertTo-Json|Set-Content (Join-Path $OutputDirectory 'server-observation.json')
'''
        (self.root/'scripts/start_m1_town02.ps1').write_text(launcher,encoding='utf-8')
        self.prepare()
        sup=session.read(Path(self.s['Checks'])/'supervisor-exit.json')
        self.assertEqual(sup['SupervisorExitCode'],0)
        dispatch=session.read(Path(self.s['Checks'])/'supervisor-dispatch.json')
        self.assertEqual(sup['SupervisorPid'],dispatch['Pid'])
        self.assertEqual(dispatch['Arguments'][:2],['-NoProfile','-File'])

    def test_real_console_python_dispatch_exit_and_logs(self):
        fake="""import json,sys,pathlib
s=json.loads(pathlib.Path(sys.argv[3]).read_text());out=pathlib.Path(s['Checks'])
(out/'fixture-python-argv.json').write_text(json.dumps(sys.argv))
print('FIXTURE_RUNTIME_PANEL',flush=True)
sys.exit(7)
"""
        (self.root/'scripts/m3_pi_session.py').write_text(fake,encoding='utf-8')
        p=self.ps('Run');self.assertEqual(p.returncode,7,p.stderr.decode())
        self.assertEqual(session.read(Path(self.s['Checks'])/'console-exit.json')['ExitCode'],7)
        self.assertIn('FIXTURE_RUNTIME_PANEL',(Path(self.s['Checks'])/'runtime.log').read_text('utf-8-sig'))
        self.assertEqual(session.read(Path(self.s['Checks'])/'fixture-python-argv.json')[1:],['run','--session',str(self.file)])

    def test_cleanup_failure_does_not_create_pass(self):
        self.ready()
        p=self.root/'scripts/invoke_m3_pi_session.ps1';code=p.read_text('utf-8')
        code=code.replace("@{State='EXIT_OBSERVED';ExitCode=0}","@{State='EXIT_OBSERVED';ExitCode=9}")
        p.write_text(code,encoding='utf-8')
        self.assertNotEqual(self.ps('Close').returncode,0)
        self.assertEqual(session.read(Path(self.s['Checks'])/'lifecycle.json')['Status'],'SERVER_EXIT_FAILURE')

    def test_window_rejects_wrong_owner_before_native_window_api(self):
        receipt=self.root/'receipt.json';dump(receipt,dict(ServerPid=92,CreatedAt='2026-10-11T00:00:00Z',Plan=dict(Executable='fixture-server')))
        script=self.root/'window-check.ps1'
        script.write_text("function Get-CimInstance {return [pscustomobject]@{ExecutablePath='WRONG';ProcessId=92;CreationDate=[datetime]'2026-10-11T00:00:00Z'}}\n"
            +"& '"+str(ROOT/'scripts/m3_pi_window.ps1')+"' -ReceiptPath '"+str(receipt)+"' -OutputDirectory '"+self.s['Checks']+"' -Action Close\n",encoding='utf-8')
        p=subprocess.run([str(PWSH),'-NoProfile','-File',str(script)],capture_output=True,timeout=15)
        self.assertNotEqual(p.returncode,0);self.assertIn(b'identity mismatch',p.stderr)
        self.assertFalse((Path(self.s['Checks'])/'server-window-close.json').exists())

    def test_window_utc_and_offset_strings_compare_same_instant(self):
        for stamp in ('2026-10-11T12:58:37.8832280Z','2026-10-11T21:58:37.8832280+09:00'):
            with self.subTest(stamp=stamp):
                receipt=self.root/'receipt.json';dump(receipt,dict(ServerPid=92,CreatedAt=stamp,Plan=dict(Executable='fixture-server')))
                script=self.root/'window-time-check.ps1'
                script.write_text("function Get-CimInstance {return [pscustomobject]@{ExecutablePath='fixture-server';ProcessId=92;CreationDate=[DateTimeOffset]::Parse('2026-10-11T12:58:37.8832280Z').UtcDateTime}}\n"
                    +"function Get-NetTCPConnection {throw 'OFFLINE_STOP_BEFORE_NATIVE_WINDOW_API'}\n"
                    +"& '"+str(ROOT/'scripts/m3_pi_window.ps1')+"' -ReceiptPath '"+str(receipt)+"' -OutputDirectory '"+self.s['Checks']+"' -Action Show\n",encoding='utf-8')
                p=subprocess.run([str(PWSH),'-NoProfile','-File',str(script)],capture_output=True,timeout=15)
                self.assertNotEqual(p.returncode,0);self.assertIn(b'OFFLINE_STOP_BEFORE_NATIVE_WINDOW_API',p.stderr)
                self.assertNotIn(b'identity mismatch',p.stderr)

    def test_settings_only_intended_difference_and_original_sources(self):
        b=session.read(ROOT/'config/m3_pi_straight_baseline.json');c=session.read(ROOT/'config/m3_pi_straight_candidate.json')
        self.assertEqual([k for k in b if b[k]!=c[k]],['controller_integral_policy'])
        original=session.read(ROOT/'results/analysis/2026-10-11-pi-session-repair/before.json')['source']
        self.assertEqual([p for p,h in original.items() if session.sha(ROOT/p)!=h],[])


class GateTests(unittest.TestCase):
    def test_baseline_performance_not_a_gate_but_failures_are(self):
        s=dict(RunId='new',Policy='baseline')
        metrics=dict(conditions='VALID',driving='PASS_PENDING_SERVER_EXIT',performance='FAIL',windows={'peak':25})
        result=dict(controller_initial=dict(integral=0,previous_target=None),initial_state={'sensor':1},command_attempts=10,command_returns=10,completed_cycles=10,
                    connection={p:dict(status='RETURNED') for p in ('pre','adapter','post')})
        runner=dict(exit_code=0,RunId='new',watchdog_fired=False);life=dict(Status='SERVER_EXIT_PASS',RunId='new')
        self.assertEqual(session.completion_gate(s,metrics,result,runner,life)['status'],'BASELINE_VALID_FOR_COMPARISON')
        for target,key,value in [('metrics','conditions','INVALID'),('metrics','driving','FAIL'),('runner','exit_code',1),('life','Status','SERVER_EXIT_FAILURE'),('life','RunId','old')]:
            with self.subTest(target=target,key=key):
                values=copy.deepcopy(dict(metrics=metrics,result=result,runner=runner,life=life));values[target][key]=value
                g=session.completion_gate(s,values['metrics'],values['result'],values['runner'],values['life'])
                self.assertEqual(g['status'],'ATTEMPT_GATE_FAILED')


if __name__=='__main__':unittest.main()
