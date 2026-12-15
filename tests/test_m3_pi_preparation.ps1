# Offline tests with unique IDs; no Pester, CARLA, OS query or wall-clock waiting.
param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot -Parent
$scriptPath=Join-Path $root 'scripts/observe_m3_pi_preparation.ps1'
$testOutput=$OutputDirectory
. $scriptPath
$OutputDirectory=$testOutput
if(Test-Path -LiteralPath $OutputDirectory){throw 'Test output exists'}
New-Item -ItemType Directory -Path $OutputDirectory | Out-Null
$OutputDirectory=[IO.Path]::GetFullPath($OutputDirectory)
$old=Join-Path $root 'results/m3/m3pi-20261011-straight-pair-01-checks'
$checks=Join-Path $root 'results/m3/m3pi-20261011-straight-baseline-01-checks'
$server=Join-Path $root 'results/m3/m3pi-20261011-straight-baseline-01-server'
$receipt=Read-M3Json (Join-Path $server 'server-started.json')
$supervisor=Read-M3Json (Join-Path $checks 'supervisor-start.json')
$before=Read-M3Json (Join-Path $checks 'os-before-launch.json')
$enum=Get-M3TcpStateType
$shell=(Get-Command pwsh).Source
$results=[Collections.Generic.List[object]]::new()
function Assert($condition,[string]$message='assertion failed') {if(-not $condition){throw "ASSERT: $message"}}
function Test([string]$name,[scriptblock]$body) {
 $id='m3_pi_preparation.'+$name
 if(@($results | Where-Object Id -eq $id).Count){throw 'Duplicate test ID'}
 try {& $body;$entry=@{Id=$id;Status='PASS';Detail=$null}}
 catch {$entry=@{Id=$id;Status=if($_.Exception.Message.StartsWith('ASSERT:')){'FAIL'}else{'ERROR'};Detail=($_|Out-String)}}
 $results.Add([pscustomobject]$entry)
 $entry|ConvertTo-Json -Compress|Add-Content -LiteralPath (Join-Path $OutputDirectory 'tests.jsonl') -Encoding utf8
}
function Fixture {return Read-M3Json (Join-Path $checks 'os-startup-12.json')}
function Assess($s,$ok=$true) {return Get-M3PreparationAssessment $s $receipt $supervisor $before $enum $ok}
function Blocked($s) {$r=Assess $s;Assert (-not $r.ReadyForRpcProbe);Assert ($r.Status -eq 'BLOCKED_PRECHECK');return $r}
function At-Age($s,$age) {$s.UTC=([DateTimeOffset]::Parse($receipt.CreatedAt).AddSeconds($age)).ToString('o');return $s}
function Loop($rows,[switch]$ReadFailure,[string]$FailSave='', [switch]$SlowRead,[switch]$WaitFailure) {
 $q=[Collections.Generic.Queue[object]]::new();foreach($row in $rows){$q.Enqueue($row)}
 $state=@{Clock=[DateTimeOffset]::Parse($receipt.CreatedAt);Reads=0;Waits=0;Saved=@{}}
 $read={
  $state.Reads++
  if($ReadFailure){throw 'SYNTHETIC_OS_QUERY_FAILURE'}
  if(-not $q.Count){return $null}
  $s=$q.Dequeue();$state.Clock=[DateTimeOffset]::Parse($s.UTC)
  if($SlowRead){$state.Clock=[DateTimeOffset]::Parse($receipt.CreatedAt).AddSeconds(300)}
  [pscustomobject]@{Snapshot=$s;OsCommandSucceeded=$true}
 }.GetNewClosure()
 $clock={return $state.Clock}.GetNewClosure()
 $wait={$state.Waits++;if($WaitFailure){throw 'SYNTHETIC_WAIT_FAILURE'}}.GetNewClosure()
 $save={param($name,$value) if($name -eq $FailSave -or $FailSave -eq '*'){throw 'SYNTHETIC_SAVE_FAILURE'};$state.Saved[$name]=$value}.GetNewClosure()
 $r=Invoke-M3PreparationObservation $receipt $supervisor $before $enum $read $clock $wait $save
 return @{Result=$r;State=$state}
}

Test 'enum_correspondence_and_serialization' {
 $v=[Enum]::Parse($enum,'Listen');$n=$v|ConvertTo-Json -Compress
 Assert ($enum.FullName -eq 'Microsoft.PowerShell.Cmdletization.GeneratedTypes.NetTCPConnection.State')
 $actual=Read-M3Json (Join-Path $checks 'os-startup-1.json')
 Assert (([long]$n) -eq $actual.Ports[0].State)
 Assert ($v.ToString() -eq 'Listen');Assert ($actual.Ports[0].State.ToString() -ne 'Listen')
}
Test 'original_actual_expressions_false_new_true' {
 $lines=Get-Content (Join-Path $old 'start_session.ps1')
 $expression=($lines|Where-Object {$_.Trim().StartsWith('$listeners=@(')}).Trim()
 $readyExpression=($lines|Where-Object {$_.Trim().StartsWith('$ready=@(')}).Trim()
 $snap=Fixture
 . ([scriptblock]::Create($expression));. ([scriptblock]::Create($readyExpression))
 Assert (-not $ready);Assert (@($listeners).Count -eq 0)
 $r=Assess $snap;Assert $r.ReadyForRpcProbe
 Assert ($r.RpcStatus -eq 'NOT_VERIFIED')
}
$variantIndex=0
foreach($variant in @('Listen','LISTEN','2',2,[Enum]::Parse($enum,'Listen'))) {
 $name=if($variant -is [Enum]){'enum'}else{$variant.GetType().Name+'_'+[string]$variant}
 Test ('state_'+$variantIndex+'_'+$name) {$s=Fixture;foreach($p in $s.Ports){$p.State=$variant};$r=Assess $s;Assert $r.ReadyForRpcProbe;Assert ($r.Ports[0].NormalizedState -ceq 'Listen')}
 $variantIndex++
}
foreach($variant in @('Closed','Established','TimeWait','FinWait1')) {
 Test ('not_listen_'+$variant) {$s=Fixture;foreach($p in $s.Ports){$p.State=$variant};$r=Assess $s;Assert (-not $r.ReadyForRpcProbe);Assert ($r.PortStatus -ne 'PORT_LISTEN_CONFIRMED')}
}
$badStates=@('','unknown',999,'999',-1,$true,2.0,@(2),[pscustomobject]@{State=2})
for($i=0;$i -lt $badStates.Count;$i++) {
 Test ('reject_bad_state_'+$i) {$s=Fixture;$s.Ports[2].State=$badStates[$i];$r=Blocked $s;Assert ($r.Reasons -contains 'UNKNOWN_TCP_STATE')}
}
Test 'all_other_defined_enum_states_not_ready' {
 foreach($name in [Enum]::GetNames($enum)) {
  if($name -eq 'Listen'){continue};$s=Fixture;foreach($p in $s.Ports){$p.State=[Enum]::Parse($enum,$name)}
  Assert (-not (Assess $s).ReadyForRpcProbe) $name
 }
}
Test 'foreign_target_owner' {$s=Fixture;$s.Ports[2].OwningProcess=123;Assert ((Blocked $s).Reasons -contains 'FOREIGN_LISTENER')}
Test 'foreign_auxiliary_owner' {$s=Fixture;$s.Ports[0].OwningProcess=123;Assert ((Blocked $s).Reasons -contains 'FOREIGN_LISTENER')}
Test 'wrong_port_same_owner' {$s=Fixture;$s.Ports=@($s.Ports|Where-Object LocalPort -eq 2000);$s.Ports[0].LocalPort=2003;Assert (-not (Assess $s).ReadyForRpcProbe)}
Test 'process_exited' {$s=Fixture;$s.Processes=@();$null=Blocked $s}
Test 'wrong_executable' {$s=Fixture;$s.Processes[0].Executable='D:/Other.exe';$null=Blocked $s}
Test 'wrong_created_time' {$s=Fixture;$s.Processes[0].CreatedUTC='2026-10-11T10:52:06Z';$null=Blocked $s}
Test 'wrong_parent_pid' {$s=Fixture;$s.Processes[0].ParentPid=123;$null=Blocked $s}
Test 'extra_related_process' {$s=Fixture;$s.Processes+= $s.Processes[0];$null=Blocked $s}
Test 'process_identity_missing' {$s=Fixture;$s.Processes[0].PSObject.Properties.Remove('Executable');$null=Blocked $s}
Test 'port_field_missing' {$s=Fixture;$s.Ports[2].PSObject.Properties.Remove('State');$r=Assess $s;Assert ($r.Status -eq 'WAITING_FOR_COMPLETE_OBSERVATION' -and -not $r.ReadyForRpcProbe)}
Test 'snapshot_field_missing' {$s=Fixture;$s.PSObject.Properties.Remove('Ports');$r=Assess $s;Assert ($r.Status -eq 'WAITING_FOR_COMPLETE_OBSERVATION' -and -not $r.ReadyForRpcProbe)}
Test 'bad_port_json_types' {foreach($value in @($true,2000.0,@(2000),[pscustomobject]@{})){$s=Fixture;$s.Ports[2].LocalPort=$value;$null=Blocked $s}}
Test 'single_port_and_process_object' {$s=Fixture;$s.Ports=$s.Ports[2];$s.Processes=$s.Processes[0];Assert (Assess $s).ReadyForRpcProbe}
Test 'array_port_and_process' {Assert (Assess (Fixture)).ReadyForRpcProbe}
Test 'empty_port_array' {$s=Fixture;$s.Ports=@();$r=Assess $s;Assert (-not $r.ReadyForRpcProbe);Assert ($r.Status -eq 'WAITING_FOR_PORT')}
Test 'null_ports_wait_not_ready' {$s=Fixture;$s.Ports=$null;$r=Assess $s;Assert ($r.Status -eq 'WAITING_FOR_COMPLETE_OBSERVATION' -and -not $r.ReadyForRpcProbe)}
Test 'mixed_numeric_text_port_and_pid' {$s=Fixture;foreach($p in $s.Ports){$p.LocalPort=[string]$p.LocalPort;$p.OwningProcess=[string]$p.OwningProcess};$s.Processes[0].Pid=[string]$s.Processes[0].Pid;Assert (Assess $s).ReadyForRpcProbe}
Test 'duplicate_target_ambiguous' {$s=Fixture;$s.Ports+=$s.Ports[2];Assert ((Blocked $s).Reasons -contains 'AMBIGUOUS_TARGET_LISTENER')}
Test 'os_command_false' {Assert ((Assess (Fixture) $false).Status -eq 'BLOCKED_PRECHECK')}
Test 'os_command_string_false' {Assert ((Assess (Fixture) 'false').Status -eq 'BLOCKED_PRECHECK')}
Test 'fatal_log_rejected' {$s=Fixture;$s.FatalLogMatches=@('Fatal error: synthetic');$null=Blocked $s}
Test 'new_crash_rejected' {$s=Fixture;$s.Crashes+= [pscustomobject]@{Path='synthetic';Length=1;LastWriteUTC=$s.UTC};$null=Blocked $s}
Test 'time_239_port_only' {$r=Assess (At-Age (Fixture) 239);Assert ($r.PortStatus -eq 'PORT_LISTEN_CONFIRMED');Assert (-not $r.ReadyForRpcProbe)}
Test 'time_240_ready' {Assert (Assess (At-Age (Fixture) 240)).ReadyForRpcProbe}
Test 'time_299_ready' {Assert (Assess (At-Age (Fixture) 299)).ReadyForRpcProbe}
Test 'time_300_blocked' {Assert ((Blocked (At-Age (Fixture) 300)).Reasons -contains 'PREPARATION_DEADLINE_300')}

Test 'entire_saved_lifecycle_replay' {
 $timeline=@(Get-Content (Join-Path $checks 'os-timeline.jsonl')|ForEach-Object {$_|ConvertFrom-Json -DateKind String})
 $assessments=@(foreach($s in $timeline){Assess $s})
 $first=@($assessments|Where-Object PortStatus -eq 'PORT_LISTEN_CONFIRMED')[0]
 Assert ([Math]::Abs($first.AgeSeconds-20.9641708) -lt .000001)
 Assert ($assessments[0].PortStatus -ne 'PORT_LISTEN_CONFIRMED')
 Assert ($assessments[-1].PortStatus -ne 'PORT_LISTEN_CONFIRMED')
 Assert ($timeline[-1].Phase -eq 'after-close' -and @($timeline[-1].Ports).Count -eq 0)
 $valid=@($timeline|Where-Object {$_.Phase -match '^startup-([1-9]|1[0-4])$'})
 Assert ($valid.Count -eq 14)
 foreach($s in $valid){Assert ((Assess $s).PortStatus -eq 'PORT_LISTEN_CONFIRMED')}
 Write-M3NewJson (Join-Path $OutputDirectory 'lifecycle-replay.json') $assessments
}
Test 'real_loop_saved_startup_transition' {
 $rows=@(Get-Content (Join-Path $checks 'os-timeline.jsonl')|ForEach-Object {$_|ConvertFrom-Json -DateKind String}|Where-Object Phase -match '^startup-')
 $v=Loop $rows
 Assert ($v.Result.ExitCode -eq 0 -and $v.Result.Status -eq 'SERVER_PROCESS_READY_FOR_RPC_PROBE')
 Assert ($v.State.Reads -eq 13 -and $v.State.Waits -eq 12)
 Assert ($v.Result.Last.ObservedUTC -eq '2026-10-11T10:56:09.6899224+00:00')
 Assert ($v.Result.RpcStatus -eq 'NOT_VERIFIED')
}
Test 'loop_foreign_owner_blocked' {$s=Fixture;$s.Ports[2].OwningProcess=99;$v=Loop @($s);Assert ($v.Result.ExitCode -eq 1);Assert ($v.State.Reads -eq 1)}
Test 'loop_os_exception_preserved' {$v=Loop @() -ReadFailure;Assert ($v.Result.ExitCode -eq 1 -and $v.Result.Reason -eq 'SYNTHETIC_OS_QUERY_FAILURE')}
Test 'loop_deadline_preserved' {$s=At-Age (Fixture) 300;$v=Loop @($s);Assert ($v.Result.ExitCode -eq 1 -and $v.Result.Reason -eq 'PREPARATION_DEADLINE_300')}
Test 'loop_slow_read_cannot_cross_deadline' {$v=Loop @((Fixture)) -SlowRead;Assert ($v.Result.ExitCode -eq 1);Assert (-not $v.State.Saved.ContainsKey('passive-ready.json'))}
Test 'loop_wait_exception_preserved' {$v=Loop @((At-Age (Fixture) 20)) -WaitFailure;Assert ($v.Result.ExitCode -eq 1 -and $v.Result.Reason -eq 'SYNTHETIC_WAIT_FAILURE')}
Test 'loop_exhausted_records_not_success' {$v=Loop @((At-Age (Fixture) 20));Assert ($v.Result.ExitCode -eq 1 -and $v.Result.Reason -eq 'OBSERVATIONS_EXHAUSTED')}
Test 'loop_reversed_timestamp' {$v=Loop @((At-Age (Fixture) 20),(At-Age (Fixture) 19));Assert ($v.Result.ExitCode -eq 1 -and $v.Result.Reason -eq 'NONINCREASING_OBSERVATION_TIME')}
Test 'loop_ready_save_failure_not_success' {$v=Loop @((Fixture)) -FailSave 'passive-ready.json';Assert ($v.Result.ExitCode -eq 1 -and $v.Result.Reason -eq 'SYNTHETIC_SAVE_FAILURE')}
Test 'loop_raw_observation_preserved' {
 $s=Fixture;$v=Loop @($s)
 Assert ($v.State.Saved['raw-observation-0.json'].Snapshot.UTC -ceq $s.UTC)
 Assert ($v.State.Saved['raw-observation-0.json'].Snapshot.Processes[0].Executable -ceq $s.Processes[0].Executable)
}
Test 'loop_all_storage_failure_propagates' {$caught=$false;try{$null=Loop @((Fixture)) -FailSave '*'}catch{$caught=$true};Assert $caught}

function Run-Cli($name,$timeline,[switch]$ExpectFail) {
 $folder=Join-Path $OutputDirectory $name
 $args=@('-NoProfile','-File',$scriptPath,'-Mode','Replay','-ReceiptPath',(Join-Path $server 'server-started.json'),
  '-SupervisorReceiptPath',(Join-Path $checks 'supervisor-start.json'),'-BeforePath',(Join-Path $checks 'os-before-launch.json'),
  '-TimelinePath',$timeline,'-OutputDirectory',$folder)
 & $shell @args 1> (Join-Path $OutputDirectory ($name+'.stdout.log')) 2> (Join-Path $OutputDirectory ($name+'.stderr.log'))
 $code=$LASTEXITCODE
 Write-M3NewJson (Join-Path $OutputDirectory ($name+'.invocation.json')) @{Arguments=$args;ExitCode=$code;Scope='OFFLINE_CLI_REPLAY'}
 if($ExpectFail){Assert ($code -eq 1);$r=Read-M3Json (Join-Path $folder 'startup-failure.json');Assert ($r.ExitCode -eq 1 -and $r.Status -eq 'BLOCKED_PRECHECK')}
 else{Assert ($code -eq 0);$r=Read-M3Json (Join-Path $folder 'passive-ready.json');Assert ($r.ExitCode -eq 0 -and $r.Status -eq 'SERVER_PROCESS_READY_FOR_RPC_PROBE')}
}
Test 'cli_actual_entry_saved_loop_success' {Run-Cli 'cli-success' (Join-Path $checks 'os-timeline.jsonl')}
Test 'cli_actual_entry_failure_exit_and_json_agree' {
 $s=Fixture;$s.Phase='startup-0';$s.Ports[2].OwningProcess=99
 $path=Join-Path $OutputDirectory 'foreign.jsonl';$s|ConvertTo-Json -Depth 20 -Compress|Set-Content -LiteralPath $path -Encoding utf8
 Run-Cli 'cli-failure' $path -ExpectFail
}
Test 'cli_os_failure_record_blocks' {
 $s=Fixture;$s.Phase='startup-0';$s|Add-Member -NotePropertyName OsCommandSucceeded -NotePropertyValue $false
 $path=Join-Path $OutputDirectory 'os-failure.jsonl';$s|ConvertTo-Json -Depth 20 -Compress|Set-Content -LiteralPath $path -Encoding utf8
 Run-Cli 'cli-os-failure' $path -ExpectFail
}
Test 'cli_live_requires_new_authorization' {
 & $shell -NoProfile -File $scriptPath -Mode Live 1> (Join-Path $OutputDirectory 'live-denied.stdout.log') 2> (Join-Path $OutputDirectory 'live-denied.stderr.log')
 Assert ($LASTEXITCODE -eq 1)
 Assert ((Get-Content (Join-Path $OutputDirectory 'live-denied.stderr.log') -Raw) -match 'LIVE_OBSERVATION_NOT_AUTHORIZED')
}
Test 'cli_existing_output_preserved' {
 $folder=Join-Path $OutputDirectory 'cli-success';$hash=(Get-FileHash (Join-Path $folder 'passive-ready.json')).Hash
 & $shell -NoProfile -File $scriptPath -Mode Replay -ReceiptPath ignored -SupervisorReceiptPath ignored -BeforePath ignored -OutputDirectory $folder 1> (Join-Path $OutputDirectory 'existing.stdout.log') 2> (Join-Path $OutputDirectory 'existing.stderr.log')
 Assert ($LASTEXITCODE -eq 1);Assert ((Get-FileHash (Join-Path $folder 'passive-ready.json')).Hash -eq $hash)
}
Test 'entry_live_replay_share_loop_no_server_launch_or_rpc' {
 $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($scriptPath,[ref]$tokens,[ref]$errors)
 Assert ($errors.Count -eq 0)
 $calls=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.CommandAst]},$true)|ForEach-Object {$_.GetCommandName()})
 Assert (@($calls|Where-Object {$_ -eq 'Invoke-M3PreparationObservation'}).Count -eq 1)
 Assert (@($calls|Where-Object {$_ -in @('Start-Process','Stop-Process','Invoke-Expression','python','carla')}).Count -eq 0)
}

Test 'process_diagnostics_preserve_null_and_do_not_invent_child_path' {
 $p=[pscustomobject]@{ProcessId=12804;ParentProcessId=12884;Name='CarlaUE4-Win64-Shipping.exe';ExecutablePath=$null;CommandLine=$null;CreationDate=[datetime]::Parse('2026-10-12T07:51:41Z').ToUniversalTime()}
 $r=ConvertTo-M3ProcessRecord $p
 Assert ($r.Pid -eq 12804 -and $r.ParentPid -eq 12884)
 Assert ($null -eq $r.Executable -and $null -eq $r.CommandLine)
 Assert ($r.ExecutableStatus -eq 'NOT_RETURNED_BY_CIM' -and $r.CommandLineStatus -eq 'NOT_RETURNED_BY_CIM')
 $p.ExecutablePath='D:/fixture/Carla.exe';$p.CommandLine='fixture -windowed'
 $r=ConvertTo-M3ProcessRecord $p
 Assert ($r.CommandLine -ceq 'fixture -windowed' -and $r.CommandLineStatus -eq 'RECORDED')
 $p.Name='python.exe';$r=ConvertTo-M3ProcessRecord $p
 Assert ($null -eq $r.CommandLine -and $r.CommandLineStatus -eq 'NOT_CAPTURED_OUTSIDE_CARLA')
}
Test 'saved_lane_failure_stays_blocked_no_child_whitelist' {
 $base=Join-Path $root 'results/m3/m3lane-20261012-radar-static-01'
 $rec=Read-M3Json ($base+'-server/server-started.json')
 $sup=Read-M3Json ($base+'-checks/supervisor-start.json')
 $pre=Read-M3Json ($base+'-checks/os-before-launch.json')
 for($i=0;$i -le 5;$i++) {
  $env=Read-M3Json ($base+'-checks/preparation-invocation/preparation/raw-observation-'+$i+'.json')
  $oldResult=Read-M3Json ($base+'-checks/preparation-invocation/preparation/observation-'+$i+'.json')
  $r=Get-M3PreparationAssessment $env.Snapshot $rec $sup $pre $enum $true
  Assert ($r.Status -eq $oldResult.Status)
  Assert (-not $r.ReadyForRpcProbe)
  if($i -eq 5){Assert ($r.Reasons -contains 'UNEXPECTED_RELATED_PROCESS')}
 }
}

$summary=[ordered]@{Total=$results.Count;Passed=@($results|Where-Object Status -eq 'PASS').Count;
 Failures=@($results|Where-Object Status -eq 'FAIL').Count;Errors=@($results|Where-Object Status -eq 'ERROR').Count;Skipped=0;
 UniqueIds=@($results.Id|Sort-Object -Unique).Count;Results=$results.ToArray();ActualServer=0;ActualClient=0;ActualRpc=0;ActualDrive=0}
$summary.ExitCode=if($summary.Failures -or $summary.Errors){1}else{0}
Write-M3NewJson (Join-Path $OutputDirectory 'result.json') $summary
[pscustomobject]$summary|Select-Object Total,Passed,Failures,Errors,Skipped,UniqueIds,ExitCode|ConvertTo-Json
exit $summary.ExitCode
