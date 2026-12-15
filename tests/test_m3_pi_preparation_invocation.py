"""Actual PowerShell caller integration, saved OS fixtures only; never CARLA/OS queries."""
from pathlib import Path
import copy
import hashlib
import json
import os
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
OUT=Path(os.environ['M3_INVOCATION_TEST_OUTPUT'])
PWSH=Path('C:/Users/thk0631/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/powershell/pwsh.exe')
CHECKS=ROOT/'results/m3/m3pi-20261011-straight-baseline-01-checks'
SERVER=ROOT/'results/m3/m3pi-20261011-straight-baseline-01-server'
CALLER=ROOT/'scripts/invoke_m3_pi_preparation.ps1'
OBSERVER=ROOT/'scripts/observe_m3_pi_preparation.ps1'
ACTUAL=ROOT/'results/m3/m3pi-20261011-straight-baseline-02-checks/preparation-actual-invocation.json'
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,ensure_ascii=False,indent=2)
def quote(v):return "'"+str(v).replace("'","''")+"'"

class InvocationTests(unittest.TestCase):
    def setUp(self):
        self.folder=OUT/self._testMethodName;self.folder.mkdir(parents=True)
        self.snapshot=read(CHECKS/'os-startup-12.json')

    def script_copy(self,mutation=None,live=False):
        scripts=self.folder/'공백 path with space'/'scripts';scripts.mkdir(parents=True)
        (scripts/CALLER.name).write_bytes(CALLER.read_bytes())
        text=OBSERVER.read_text('utf-8-sig')
        if live:
            fixture=self.folder/'live-fixture.json';write(fixture,self.snapshot)
            start=text.index('function Get-M3LiveSnapshot(')
            end=text.index('\nif ($MyInvocation.InvocationName',start)
            text=text[:start]+('function Get-M3LiveSnapshot([string]$ServerDirectory) {\n'
                ' return Get-Content -LiteralPath '+quote(fixture)+' -Raw | ConvertFrom-Json -DateKind String\n}\n')+text[end:]
            text=text.replace('$clock={[DateTimeOffset]::UtcNow}',"$clock={[DateTimeOffset]::Parse('2026-10-11T10:56:09.6899224+00:00')}")
            # No live OS provider survives in this isolated test artifact.
            self.assertNotIn('Get-CimInstance',text)
            self.assertNotIn('$ports=@(Get-NetTCPConnection',text)
        if mutation:text=mutation(text)
        (scripts/OBSERVER.name).write_text(text,encoding='utf-8')
        write(self.folder/'test-copy.json',dict(scope='OFFLINE_FAULT_OR_LIVE_FIXTURE_COPY',live_os_replaced=live,
            production_observer_sha256=hashlib.sha256(OBSERVER.read_bytes()).hexdigest(),test_observer_sha256=hashlib.sha256(text.encode()).hexdigest()))
        return scripts/CALLER.name

    def run_case(self,*,caller=CALLER,rows=None,upper=False,live=False,authorize=True,extras=(),cwd=ROOT,missing=None,output=None):
        timeline=CHECKS/'os-timeline.jsonl'
        if rows is not None:
            timeline=self.folder/'input.jsonl';timeline.write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
        output=output or self.folder/'result with space'
        args=['-PowerShellExecutable',str(PWSH),'-Mode','Live' if live else 'Replay',
            '-ReceiptPath',str(SERVER/'server-started.json'),'-SupervisorReceiptPath',str(CHECKS/'supervisor-start.json'),
            '-BeforePath',str(CHECKS/'os-before-launch.json'),'-OutputDirectory',str(output)]
        if live:
            if authorize:args+=['-ActualAuthorized']
        else:args+=['-TimelinePath',str(timeline)]
        if missing:args[args.index(missing)+1]=str(self.folder/'missing.json')
        args+=list(extras)
        if upper:
            actual=read(ACTUAL)['command']
            # Preserve the saved upper's error preference, redirection and exit propagation.
            actual=actual.replace("$checks=Join-Path $taskRoot 'results/m3/m3pi-20261011-straight-baseline-02-checks'",'$checks='+quote(self.folder))
            lines=actual.splitlines()
            lines=[('& '+quote(caller)+' '+' '.join(a if a.startswith('-') else quote(a) for a in args)+" 1> (Join-Path $checks 'preparation.stdout.log') 2> (Join-Path $checks 'preparation.stderr.log')") if l.startswith('& ./scripts/observe_m3_pi_preparation.ps1') else l for l in lines]
            command='\n'.join(lines)
            argv=[str(PWSH),'-Command',command] # Original exec shell profile behavior retained.
        else:argv=[str(PWSH),'-NoProfile','-File',str(caller),*args]
        write(self.folder/'invocation.json',dict(argv=argv,cwd=str(cwd),scope='OFFLINE_SAVED_OS_OR_INJECTED_FAULT',actual=0))
        with (self.folder/'stdout.log').open('wb') as stdout,(self.folder/'stderr.log').open('wb') as stderr:
            proc=subprocess.Popen(argv,cwd=cwd,stdout=stdout,stderr=stderr);code=proc.wait(timeout=45)
        gate=read(output/'gate.json') if (output/'gate.json').is_file() else None
        write(self.folder/'execution.json',dict(pid=proc.pid,exit_code=code,gate=gate,actual=0))
        if gate:self.assertEqual(code,gate['ExitCode'])
        return code,gate,output

    def passed(self,result):
        code,gate,out=result;self.assertEqual(code,0);self.assertTrue(gate['AllowRpcProbe'])
        self.assertEqual(gate['RpcStatus'],'NOT_VERIFIED');self.assertEqual(gate['Status'],'PREPARATION_GATE_PASS')
        self.assertEqual(read(out/'observer-exit.json')['ExitCode'],0)
        self.assertAlmostEqual(gate['Last']['AgeSeconds'],244.2390523,places=6)
        invocation=read(out/'invocation.json')
        self.assertEqual(invocation['Arguments'][:2],['-NoProfile','-File'])
        self.assertEqual(invocation['Arguments'][2],str(Path(invocation['CallerScript']).with_name(OBSERVER.name)))
        self.assertEqual(invocation['Arguments'][invocation['Arguments'].index('-OutputDirectory')+1],str(out/'preparation'))
        # Model the subsequent RPC stage with a marker only. No connection implementation here.
        write(self.folder/'followup-test-double.json',dict(allowed=gate['AllowRpcProbe'],actual_rpc=0))

    def blocked(self,result):
        code,gate,out=result;self.assertNotEqual(code,0)
        if gate:self.assertFalse(gate['AllowRpcProbe']);self.assertEqual(gate['Status'],'BLOCKED_PRECHECK')
        self.assertFalse((self.folder/'followup-test-double.json').exists())

    def test_standalone_real_caller_numeric_replay(self):self.passed(self.run_case())
    def test_actual_upper_real_caller_numeric_replay(self):self.passed(self.run_case(upper=True))
    def test_actual_upper_live_branch_fixture(self):self.passed(self.run_case(caller=self.script_copy(live=True),upper=True,live=True))
    def test_standalone_live_branch_fixture(self):self.passed(self.run_case(caller=self.script_copy(live=True),live=True))
    def test_different_working_directory(self):self.passed(self.run_case(upper=True,cwd=self.folder))
    def test_script_and_arguments_with_spaces_and_korean(self):self.passed(self.run_case(caller=self.script_copy(),upper=True))
    def test_listen_string(self):
        for p in self.snapshot['Ports']:p['State']='Listen'
        self.passed(self.run_case(rows=[self.snapshot]))
    def test_wrong_tcp_state(self):
        for p in self.snapshot['Ports']:p['State']='Established'
        self.blocked(self.run_case(rows=[self.snapshot]))
    def test_foreign_port_owner(self):
        self.snapshot['Ports'][0]['OwningProcess']=99;self.blocked(self.run_case(rows=[self.snapshot],upper=True))
    def test_reused_pid_wrong_creation(self):
        self.snapshot['Processes'][0]['CreatedUTC']='2026-10-11T09:00:00Z';self.blocked(self.run_case(rows=[self.snapshot]))
    def test_port_not_open(self):
        self.snapshot['Ports']=[];self.blocked(self.run_case(rows=[self.snapshot]))
    def test_observations_missing(self):self.blocked(self.run_case(rows=[]))
    def test_deadline_300(self):
        self.snapshot['UTC']='2026-10-11T10:57:05.4508701Z';self.blocked(self.run_case(rows=[self.snapshot]))
    def test_observation_field_missing(self):
        del self.snapshot['Processes'];self.blocked(self.run_case(rows=[self.snapshot]))
    def test_wrong_observer_path(self):
        folder=self.folder/'scripts';folder.mkdir();caller=folder/CALLER.name;caller.write_bytes(CALLER.read_bytes())
        self.blocked(self.run_case(caller=caller))
    def test_required_dependency_missing(self):self.blocked(self.run_case(missing='-BeforePath'))
    def test_timeline_missing(self):self.blocked(self.run_case(missing='-TimelinePath'))
    def test_wrong_parameter(self):self.blocked(self.run_case(extras=['-NonexistentOption','bad']))
    def test_output_directory_storage_failure(self):
        parent=self.folder/'blocked';parent.write_text('file, not directory');self.blocked(self.run_case(output=parent/'child'))
    def test_function_definition_missing(self):
        caller=self.script_copy(lambda s:s.replace('function Write-M3NewJson(','function Missing-M3Writer('))
        result=self.run_case(caller=caller);self.blocked(result)
        err=(result[2]/'observer.stderr.log').read_text('utf-8-sig');self.assertIn('Write-M3NewJson',err);self.assertIn('PREPARATION_PRIMARY_ERROR',err)
    def test_primary_and_recording_double_error(self):
        def mutate(s):
            s=s.replace("$envelope=& $ReadSnapshot","throw 'INJECTED_PRIMARY_OS_ERROR'\n   $envelope=& $ReadSnapshot")
            return s.replace('function Write-M3NewJson([string]$Path,$Value) {',"function Write-M3NewJson([string]$Path,$Value) {\n throw 'INJECTED_RECORDING_ERROR'")
        result=self.run_case(caller=self.script_copy(mutate));self.blocked(result)
        err=(result[2]/'observer.stderr.log').read_text('utf-8-sig')
        self.assertIn('INJECTED_PRIMARY_OS_ERROR',err);self.assertIn('INJECTED_RECORDING_ERROR',err)
        self.assertLess(err.index('PREPARATION_PRIMARY_ERROR'),err.index('PREPARATION_RECORDING_ERROR'))
    def test_json_serialization_failure(self):
        result=self.run_case(caller=self.script_copy(lambda s:s.replace('$Value|ConvertTo-Json -Depth 25','$Value|ConvertTo-Json -Depth 101')))
        self.blocked(result);self.assertIn('PREPARATION_PRIMARY_ERROR',(result[2]/'observer.stderr.log').read_text('utf-8-sig'))
    def test_failure_receipt_preserves_primary(self):
        self.snapshot['Ports'][0]['OwningProcess']=99
        result=self.run_case(rows=[self.snapshot]);self.blocked(result)
        failure=read(result[2]/'preparation/startup-failure.json')
        self.assertEqual(failure['Reason'],'FOREIGN_LISTENER');self.assertEqual(failure['PrimaryError']['Message'],'FOREIGN_LISTENER')
    def test_external_process_abnormal_exit_propagated(self):
        result=self.run_case(caller=self.script_copy(lambda s:'exit 37\n'),upper=True)
        self.blocked(result);self.assertEqual(result[0],37);self.assertEqual(result[1]['ObserverExitCode'],37)
    def test_exit_zero_without_json_blocked(self):self.blocked(self.run_case(caller=self.script_copy(lambda s:'exit 0\n')))
    def test_damaged_result_json(self):
        self.blocked(self.run_case(caller=self.script_copy(lambda s:s.replace("$result|ConvertTo-Json -Depth 25","Set-Content -LiteralPath (Join-Path $OutputDirectory 'passive-ready.json') -Value '{broken'\n  $result|ConvertTo-Json -Depth 25"))))
    def test_missing_result_field(self):
        self.blocked(self.run_case(caller=self.script_copy(lambda s:s.replace("RpcStatus='NOT_VERIFIED';Last=$r","WrongField='NOT_VERIFIED';Last=$r"))))
    def test_mismatched_json_exit_code(self):
        self.blocked(self.run_case(caller=self.script_copy(lambda s:s.replace("Scope=$Scope;ExitCode=0;RpcStatus","Scope=$Scope;ExitCode=9;RpcStatus").replace('exit $result.ExitCode','exit 0'))))
    def test_wrong_success_scope(self):
        self.blocked(self.run_case(caller=self.script_copy(lambda s:s.replace("$scope='OFFLINE_SAVED_OS_REPLAY'","$scope='ACTUAL_FAKE'"))))
    def test_gate_storage_failure_never_returns_zero(self):
        caller=self.script_copy();text=caller.read_text('utf-8')
        text=text.replace("if($invocationDirectory){$gate|", "if($invocationDirectory){throw 'INJECTED_GATE_STORAGE_FAILURE';$gate|")
        caller.write_text(text,encoding='utf-8');self.blocked(self.run_case(caller=caller))
    def test_live_without_authorization_blocked(self):
        self.blocked(self.run_case(live=True,authorize=False))
    def test_no_actual_api_or_launcher_in_caller(self):
        text=CALLER.read_text('utf-8')
        for forbidden in ('Start-M1','carla.Client','world.tick','run_m3_pi_straight','Stop-Process','Invoke-Expression'):
            self.assertNotIn(forbidden,text)
        self.assertIn("Join-Path $PSScriptRoot 'observe_m3_pi_preparation.ps1'",text)
        self.assertIn('$info.ArgumentList.Add($argument)',text)

if __name__=='__main__':unittest.main()
