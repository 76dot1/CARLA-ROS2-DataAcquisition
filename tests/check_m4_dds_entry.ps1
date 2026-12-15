param([Parameter(Mandatory)][string]$Out,[Parameter(Mandatory)][string]$Python)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot
. (Join-Path $root 'scripts/m4_dds_entry.ps1')
$null=New-Item -ItemType Directory -Path $Out
$fixture=Join-Path $Out '한글 공백 프로젝트'
$null=New-Item -ItemType Directory -Path (Join-Path $fixture 'scripts')
$output=Join-Path $fixture 'results/offline-only';$null=New-Item -ItemType Directory -Path $output
$entryFiles=@('scripts/m4_dds_entry.ps1','scripts/m4_scenario_dds_bootstrap.bash','scripts/run_m4_scenario_dds_environment.py','scripts/invoke_m4_scenario_dds.ps1')
foreach($n in ($entryFiles+@('scripts/check_m4_scenario_dds.py'))){Copy-Item -LiteralPath (Join-Path $root $n) -Destination (Join-Path $fixture $n)}
$scope=@{wsl_new_start_max=1;ros_children=2;sessions=1;samples_max=10;case_seconds=40;retries=0;carla=0;uac=0;install=0;system_changes=0}
$hashes=@{};foreach($n in $entryFiles){$hashes[$n]=(Get-FileHash -LiteralPath (Join-Path $fixture $n)).Hash.ToLowerInvariant()}
$source=@{'scripts/check_m4_scenario_dds.py'=(Get-FileHash -LiteralPath (Join-Path $fixture 'scripts/check_m4_scenario_dds.py')).Hash.ToLowerInvariant()}
$a=@{approved=$true;phase1_status='PASS';approval_id='OFFLINE_FIXTURE_NOT_AUTHORIZATION';user_confirmation='TEST DOUBLE ONLY';scope=$scope;entry_session_id='m4dds-entry-offline';entry_sha256=$hashes;source_manifest=$source}
$approval=Join-Path $output 'approval.json'
[IO.File]::WriteAllText($approval,($a|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
$argsPlan=@{ProjectRoot=$fixture;ApprovalPath=$approval;OutputDirectory=$output;EntrySession='m4dds-entry-offline';WslExecutable=$Python;ScriptPath=(Join-Path $fixture 'scripts/run_m4_scenario_dds_environment.py')}
$results=[Collections.Generic.List[object]]::new()
function Check($name,[scriptblock]$test){
 try{& $test;$results.Add(@{name=$name;status='PASS'})}catch{$results.Add(@{name=$name;status='FAIL';error=$_.Exception.Message})}
}
function Expect-Reject([scriptblock]$test){$rejected=$false;try{& $test|Out-Null}catch{$rejected=$true};if(-not $rejected){throw 'EXPECTED_FAIL_CLOSED'}}
Check 'normal_plan_Hangul_spaces_file_paths' {
 $p=New-DdsEntryPlan @argsPlan;Assert-DdsEntryArguments $p
 if($p.Arguments.Count -ne 23 -or $p.Arguments[2] -cne '--exec' -or $p.Arguments -contains '-c'){throw 'WRONG_EXEC_STRUCTURE'}
 if($p.WslScript -notmatch '한글 공백 프로젝트/scripts/run_m4_scenario_dds_environment.py$'){throw 'PATH_CHANGED'}
}
Check 'missing_script_blocks_before_process_start' { $bad=$argsPlan.Clone();$bad.ScriptPath='';Expect-Reject {New-DdsEntryPlan @bad} }
Check 'directory_instead_of_script' {$bad=$argsPlan.Clone();$bad.ScriptPath=$fixture;Expect-Reject {New-DdsEntryPlan @bad}}
Check 'nonexistent_executable' {$bad=$argsPlan.Clone();$bad.WslExecutable=Join-Path $Out 'missing.exe';Expect-Reject {New-DdsEntryPlan @bad}}
Check 'wrong_script_file' {$bad=$argsPlan.Clone();$bad.ScriptPath=Join-Path $fixture 'scripts/check_m4_scenario_dds.py';Expect-Reject {New-DdsEntryPlan @bad}}
Check 'wrong_named_position_order' {$p=New-DdsEntryPlan @argsPlan;$p.Arguments[7]='--script';Expect-Reject {New-DdsEntryProcess $p}}
Check 'extra_position' {$p=New-DdsEntryPlan @argsPlan;$p.Arguments+=@('extra');Expect-Reject {New-DdsEntryProcess $p}}
Check 'wrong_python_option_position' {$p=New-DdsEntryPlan @argsPlan;$p.Arguments[8]='-B';Expect-Reject {New-DdsEntryProcess $p}}
Check 'path_mapping_mismatch' {$p=New-DdsEntryPlan @argsPlan;$p.WslScript='/mnt/c/wrong.py';Expect-Reject {New-DdsEntryProcess $p}}
Check 'session_mismatch' {$bad=$argsPlan.Clone();$bad.EntrySession='m4dds-entry-foreign';Expect-Reject {New-DdsEntryPlan @bad}}
Check 'budget_mismatch' {
 $backup=[IO.File]::ReadAllBytes($approval)
 try{$a.scope.sessions=15;[IO.File]::WriteAllText($approval,($a|ConvertTo-Json -Depth 8));Expect-Reject {New-DdsEntryPlan @argsPlan}}
 finally{$a.scope.sessions=1;[IO.File]::WriteAllBytes($approval,$backup)}
}
Check 'actual_dotnet_native_argv_recording_no_WSL' {
 $p=New-DdsEntryProcess (New-DdsEntryPlan @argsPlan)
 $p.StartInfo.Environment['PYTHONIOENCODING']='utf-8'
 $capture=Join-Path $Out 'capture_native.py'
 @'
import ctypes,json,sys
ctypes.windll.kernel32.GetCommandLineW.restype=ctypes.c_wchar_p
print(json.dumps(dict(argv=sys.argv[1:],raw=ctypes.windll.kernel32.GetCommandLineW()),ensure_ascii=False))
'@ | Set-Content -LiteralPath $capture -Encoding utf8
 $p.StartInfo.ArgumentList.Insert(0,$capture);$p.StartInfo.ArgumentList.Insert(0,'-B')
 if(-not $p.Start()){throw 'LOCAL_RECORDER_START'}
 $stdout=$p.StandardOutput.ReadToEndAsync();$stderr=$p.StandardError.ReadToEndAsync();$p.StandardInput.Close()
 if(-not $p.WaitForExit(10000) -or $p.ExitCode -ne 0){throw 'LOCAL_RECORDER_EXIT'}
 $value=$stdout.Result|ConvertFrom-Json
 [IO.File]::WriteAllText((Join-Path $Out 'native-fixed-argv.json'),$stdout.Result,[Text.UTF8Encoding]::new($false))
 $expected=(New-DdsEntryPlan @argsPlan).Arguments
 if(($value.argv|ConvertTo-Json -Compress) -cne ($expected|ConvertTo-Json -Compress)){throw 'NATIVE_ARGV_CHANGED'}
 [IO.File]::WriteAllText((Join-Path $Out 'native-fixed-argv.json'),$stdout.Result,[Text.UTF8Encoding]::new($false))
 # Preserve the raw .NET command line corresponding to the historical ArgumentList.
 $old=Get-Content -LiteralPath (Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-33/phase2-invocation.json') -Raw|ConvertFrom-Json
 $q=[Diagnostics.Process]::new();$q.StartInfo=$p.StartInfo;$q.StartInfo.ArgumentList.Clear()
 foreach($arg in @('-B',$capture)+$old.Arguments){$q.StartInfo.ArgumentList.Add($arg)}
 if(-not $q.Start()){throw 'LOCAL_RECORDER_START'}
 $s=$q.StandardOutput.ReadToEndAsync();$e=$q.StandardError.ReadToEndAsync();$q.StandardInput.Close()
 if(-not $q.WaitForExit(10000) -or $q.ExitCode -ne 0){throw 'LOCAL_RECORDER_EXIT'}
 [IO.File]::WriteAllText((Join-Path $Out 'native-legacy-argv.json'),$s.Result,[Text.UTF8Encoding]::new($false))
}
Check 'first_error_then_no_retry_and_owned_STOP_only' {
 # Execute the actual launcher's finally AST with explicit in-memory process doubles.
 $scriptFile=Join-Path $root 'scripts/invoke_m4_scenario_dds.ps1';$t=$null;$errs=$null
 $ast=[Management.Automation.Language.Parser]::ParseFile($scriptFile,[ref]$t,[ref]$errs)
 if($errs.Count){throw 'LAUNCHER_PARSE'}
 $try=$ast.EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.TryStatementAst]}|Select-Object -Last 1
 $final=$try.Finally.Extent.Text;$final=$final.Substring(1,$final.Length-2)
 $plan=New-DdsEntryPlan @argsPlan;$out=$output;$EntrySession=$plan.EntrySession
 function Record($name,$value){$s=[IO.File]::Open((Join-Path $out $name),[IO.FileMode]::CreateNew);try{$b=[Text.UTF8Encoding]::new($false).GetBytes(($value|ConvertTo-Json -Depth 10));$s.Write($b,0,$b.Length)}finally{$s.Dispose()}}
 Record 'phase2-windows-entered.json' @{offline=$true}
 $memory=[IO.MemoryStream]::new();$stdin=[pscustomobject]@{BaseStream=$memory};$stdin|Add-Member ScriptMethod Close {}
 $holder=[pscustomobject]@{Id=123;HasExited=$false;ExitCode=0;StandardInput=$stdin}
 $holder|Add-Member ScriptMethod WaitForExit {param($ms);$this.HasExited=$true;return $true}
 $holderOut=[Threading.Tasks.Task]::FromResult('');$holderErr=[Threading.Tasks.Task]::FromResult('')
 $runner=[pscustomobject]@{HasExited=$true};$runnerOut=[Threading.Tasks.Task]::FromResult('');$runnerExit=7
 $foreign=[pscustomobject]@{HasExited=$false;Stops=0}
 $exitCode=7;$errorText='EXPLICIT_TEST_RUNNER_ERROR';$startCount=0;$smokeInvocations=0;$holderExit=$null
 & ([scriptblock]::Create($final))
 if(($memory.ToArray() -join ',') -cne '83,84,79,80,10'){throw 'STOP_PROTOCOL_CHANGED'}
 if($foreign.HasExited -or $foreign.Stops -ne 0){throw 'FOREIGN_TOUCHED'}
 Expect-Reject {New-DdsEntryPlan @argsPlan}
 if(-not (Test-Path -LiteralPath ($approval+'.used.json'))){throw 'FAILED_ATTEMPT_NOT_CLOSED'}
}
Check 'duplicate_execution_request_rejected' {Expect-Reject {New-DdsEntryPlan @argsPlan}}
$failed=@($results|Where-Object status -ne 'PASS')
$summary=@{tests=$results.Count;failures=$failed.Count;results=@($results);actual_WSL=0;actual_DDS=0;scope='Windows plan + native Python recorder + explicit cleanup doubles'}
[IO.File]::WriteAllText((Join-Path $Out 'powershell-tests.json'),($summary|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
$summary|ConvertTo-Json -Depth 8
if($failed.Count){exit 1};exit 0
