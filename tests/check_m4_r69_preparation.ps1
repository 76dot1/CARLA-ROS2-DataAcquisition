# Saved R68 observations + real Windows enum metadata. No live OS/socket/RPC query.
param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot -Parent
$out=[IO.Path]::GetFullPath($OutputDirectory)
if(Test-Path $out){throw 'EXCLUSIVE_OUTPUT_REQUIRED'}
New-Item -ItemType Directory $out | Out-Null
$r69=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-69'
$checks=Join-Path $root 'results/m4/m4sr-live3-83261e2b1c4049008a8518c152c37362-checks'
$server=Join-Path $root 'results/m4/m4sr-live3-83261e2b1c4049008a8518c152c37362-server'
$old=Join-Path $r69 'before/scripts/observe_m3_pi_preparation.ps1'
. $old
$enum=Get-M3TcpStateType
$receipt=Read-M3Json "$server/server-started.json"
$supervisor=Read-M3Json "$checks/supervisor-start.json"
$before=Read-M3Json "$checks/os-before-launch.json"
function Saved {
 $s=(Read-M3Json "$checks/preparation-invocation/preparation/raw-observation-1.json").Snapshot
 # JSON loses enum identity. Restore only recorded non-null enum values;
 # source observation-1.json preserves exact original RawType.
 foreach($p in $s.Ports){if($null -ne $p.State){$p.State=[Enum]::ToObject($enum,[int]$p.State)}}
 return $s
}
$prior=Get-M3PreparationAssessment (Saved) $receipt $supervisor $before $enum $true
$priorEnum=ConvertTo-M3TcpState ([Enum]::ToObject($enum,6)) $enum
Write-M3NewJson "$out/before-reproduction.json" @{Assessment=$prior;Enum6=$priorEnum;Scope='SAVED_VALUES_REHYDRATED_TO_RECORDED_ENUM_TYPE'}
. (Join-Path $root 'scripts/observe_m3_pi_preparation.ps1')
function Assert($v,$m='assertion failed'){if(-not $v){throw $m}}
function At($s,$age){$s.UTC=([DateTimeOffset]::Parse($receipt.CreatedAt).AddSeconds($age)).ToString('o');return $s}
function Port($local,$state,$owner=$receipt.ServerPid){return [pscustomobject]@{LocalPort=$local;State=$state;OwningProcess=$owner}}
function Ready { $s=At (Saved) 240;$s.Ports=@((Port 2000 ([Enum]::Parse($enum,'Listen'))));return $s }
function Assess($s){return Get-M3PreparationAssessment $s $receipt $supervisor $before $enum $true}
function Waiting($s){$r=Assess $s;Assert ($r.Status -eq 'WAITING_FOR_COMPLETE_OBSERVATION' -and -not $r.ReadyForRpcProbe);return $r}
function Block($s,$reason){$r=Assess $s;Assert ($r.Status -eq 'BLOCKED_PRECHECK' -and $r.Reasons -contains $reason);return $r}
$results=[Collections.Generic.List[object]]::new()
function Check($id,[scriptblock]$body){
 try {& $body | Out-Null;$r=@{id=$id;status='PASS'}}catch{$r=@{id=$id;status='FAIL';error=($_|Out-String)}}
 $results.Add($r);$r|ConvertTo-Json -Compress|Add-Content "$out/checks.jsonl" -Encoding utf8
}
function Loop($rows){
 $q=[Collections.Generic.Queue[object]]::new();foreach($s in $rows){$q.Enqueue($s)}
 $state=@{clock=[DateTimeOffset]::Parse($receipt.CreatedAt);saved=@{};reads=0;waits=0}
 $read={if(-not $q.Count){return $null};$s=$q.Dequeue();$state.clock=[DateTimeOffset]::Parse($s.UTC);$state.reads++;return [pscustomobject]@{Snapshot=$s;OsCommandSucceeded=$true}}.GetNewClosure()
 $clock={return $state.clock}.GetNewClosure();$wait={$state.waits++}.GetNewClosure()
 $save={param($n,$v)$state.saved[$n]=$v}.GetNewClosure()
 $r=Invoke-M3PreparationObservation $receipt $supervisor $before $enum $read $clock $wait $save
 return @{result=$r;state=$state}
}
Check 'before_failure_preserved_after_waits' {
 Assert ($prior.Reasons -contains 'UNKNOWN_TCP_STATE');Assert (-not $priorEnum.Recognized)
 $r=Waiting (Saved);Assert ($r.Ports[2].NormalizedState -eq 'FinWait1')
 Write-M3NewJson "$out/after-reproduction.json" $r
}
Check 'all_defined_states_equivalent_formats' {
 foreach($name in [Enum]::GetNames($enum)){
  $e=[Enum]::Parse($enum,$name);foreach($value in @($e,[int]$e,([string][int]$e),$name,$name.ToLowerInvariant())){
   $r=ConvertTo-M3TcpState $value $enum;Assert ($r.Recognized -and $r.NormalizedState -ceq $name) "$name form failed"
  }
 }
}
Check 'null_never_listen' {Assert (-not (ConvertTo-M3TcpState $null $enum).Recognized);$s=Ready;$s.Ports[0].State=$null;Waiting $s}
Check 'undefined_and_composite_rejected' {foreach($x in @('Listen,FinWait1',999,-1,$true,2.0,'',@{})){Assert (-not (ConvertTo-M3TcpState $x $enum).Recognized)}}
Check 'listen_plus_finwait_same_port_ready' {$s=Ready;$s.Ports+=Port 2000 ([Enum]::Parse($enum,'FinWait1'));Assert (Assess $s).ReadyForRpcProbe}
Check 'finwait_only_waits' {$s=Ready;$s.Ports[0].State=[Enum]::Parse($enum,'FinWait1');Assert ((Assess $s).Status -eq 'WAITING_FOR_PORT')}
Check 'auxiliary_states_need_not_match_rpc' {$s=Ready;$s.Ports+=Port 2001 ([Enum]::Parse($enum,'Established'));$s.Ports+=Port 2002 ([Enum]::Parse($enum,'Listen'));Assert (Assess $s).ReadyForRpcProbe}
Check 'secondary_listen_not_rpc_ready' {$s=Ready;$s.Ports=@((Port 2002 2));Assert (-not (Assess $s).ReadyForRpcProbe)}
Check 'auxiliary_null_blocks_readiness_not_loop' {$s=Ready;$s.Ports+=Port 2001 $null;Waiting $s}
Check 'missing_state_waits' {$s=Ready;$s.Ports[0].PSObject.Properties.Remove('State');Waiting $s}
Check 'missing_local_port_waits' {$s=Ready;$s.Ports[0].PSObject.Properties.Remove('LocalPort');Waiting $s}
Check 'missing_owner_waits' {$s=Ready;$s.Ports[0].PSObject.Properties.Remove('OwningProcess');Waiting $s}
Check 'owner_zero_not_confirmed' {$s=Ready;$s.Ports[0].OwningProcess=0;Waiting $s}
Check 'missing_ports_waits' {$s=Ready;$s.PSObject.Properties.Remove('Ports');Waiting $s}
Check 'null_ports_waits' {$s=Ready;$s.Ports=$null;Waiting $s}
Check 'foreign_listener_immediate' {$s=Ready;$s.Ports+=Port 2001 2 9876;Block $s 'FOREIGN_LISTENER'}
Check 'foreign_local_finwait_immediate' {$s=Ready;$s.Ports+=Port 2001 6 9876;Block $s 'FOREIGN_PORT_OWNER'}
Check 'foreign_local_null_immediate' {$s=Ready;$s.Ports+=Port 2001 $null 9876;Block $s 'FOREIGN_PORT_OWNER'}
Check 'remote_client_ephemeral_not_local_collision' {$s=Ready;$s.Ports+=Port 45678 5 9876;Assert (Assess $s).ReadyForRpcProbe}
Check 'wrong_server_pid_with_null_immediate' {$s=Saved;$s.Processes[0].Pid=9876;Block $s 'SERVER_IDENTITY_MISMATCH'}
Check 'wrong_executable_with_null_immediate' {$s=Saved;$s.Processes[0].Executable='D:/wrong.exe';Block $s 'SERVER_IDENTITY_MISMATCH'}
Check 'server_exited_with_null_immediate' {$s=Saved;$s.Processes=@();Block $s 'SERVER_IDENTITY_MISMATCH'}
Check 'fatal_with_null_immediate' {$s=Saved;$s.FatalLogMatches=@('Fatal error: fixture');Block $s 'FATAL_STARTUP_ERROR'}
Check 'null_then_ready_by240' {$v=Loop @((Saved),(Ready));Assert ($v.result.ExitCode -eq 0 -and $v.state.reads -eq 2 -and $v.state.waits -eq 1)}
Check 'persistent_null_deadline' {$v=Loop @((Saved),(At (Saved) 299),(At (Saved) 300));Assert ($v.result.ExitCode -eq 1 -and $v.result.Reason -eq 'PREPARATION_DEADLINE_300')}
Check 'persistent_finwait_deadline' {$s=Ready;$s.Ports[0].State=6;$v=Loop @((At $s 300));Assert ($v.result.ExitCode -eq 1 -and $v.result.Reason -eq 'PREPARATION_DEADLINE_300')}
Check '240_300_boundary_unchanged' {Assert (-not (Assess (At (Ready) 239.999)).ReadyForRpcProbe);Assert (Assess (At (Ready) 240)).ReadyForRpcProbe;Block (At (Ready) 300) 'PREPARATION_DEADLINE_300'}
Check 'risk_not_reobserved' {$s=Saved;$s.Ports[0].OwningProcess=9876;$v=Loop @($s,(Ready));Assert ($v.result.ExitCode -eq 1 -and $v.state.reads -eq 1 -and $v.state.waits -eq 0)}
Check 'official_caller_replay_pass_and_hash' {
 $timeline=Join-Path $out 'synthetic-recovery.jsonl';$i=0
 foreach($s in @((Saved),(Ready))){$s|Add-Member -NotePropertyName Phase -NotePropertyValue ('startup-'+$i);$s|ConvertTo-Json -Depth 30 -Compress|Add-Content $timeline -Encoding utf8;$i++}
 $shell=(Get-Process -Id $PID).Path
 & $shell -NoProfile -File (Join-Path $root 'scripts/invoke_m3_pi_preparation.ps1') -PowerShellExecutable $shell -Mode Replay -ReceiptPath "$server/server-started.json" -SupervisorReceiptPath "$checks/supervisor-start.json" -BeforePath "$checks/os-before-launch.json" -OutputDirectory "$out/caller" -TimelinePath $timeline 1> "$out/caller.stdout.log" 2> "$out/caller.stderr.log"
 Assert ($LASTEXITCODE -eq 0);$gate=Read-M3Json "$out/caller/gate.json";Assert $gate.AllowRpcProbe
 $inv=Read-M3Json "$out/caller/invocation.json"
 Assert ($inv.ObserverSha256 -ceq (Get-FileHash (Join-Path $root 'scripts/observe_m3_pi_preparation.ps1')).Hash.ToLowerInvariant())
 Assert ((Get-Content (Join-Path $root 'scripts/invoke_m4_scenario_session.ps1') -Raw).Contains("'scripts/invoke_m3_pi_preparation.ps1'"))
}
$summary=@{unique=$results.Count;pass=@($results|Where-Object status -eq 'PASS').Count;fail=@($results|Where-Object status -ne 'PASS').Count;checks=$results.ToArray();actual=0}
Write-M3NewJson "$out/summary.json" $summary
$summary|Select-Object unique,pass,fail,actual|ConvertTo-Json
if($summary.fail){exit 1};exit 0
