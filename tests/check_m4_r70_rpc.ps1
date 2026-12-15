param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot -Parent
$out=[IO.Path]::GetFullPath($OutputDirectory)
. "$root/scripts/observe_m3_pi_preparation.ps1"
. "$root/scripts/m4_rpc_preparation.ps1"
$enum=Get-M3TcpStateType
$base="$root/results/m4/m4sr-live3-2fed114eee4741c3ac2338e038b15b4d"
$receipt=Read-M3Json "$base-server/server-started.json"
$supervisor=Read-M3Json "$base-checks/supervisor-start.json"
$before=Read-M3Json "$base-checks/os-before-launch.json"
$run=$supervisor.RunId
New-Item -ItemType Directory $out -ErrorAction Stop|Out-Null
function Snapshot {
 $s=(Read-M3Json "$base-checks/preparation-invocation/preparation/raw-observation-1.json").Snapshot
 $s.UTC=([DateTimeOffset]::Parse($receipt.CreatedAt).AddSeconds(240)).ToString('o')
 $s.Ports=@([pscustomobject]@{LocalAddress='0.0.0.0';LocalPort=2000;State=$null;OwningProcess=$receipt.ServerPid},
 [pscustomobject]@{LocalAddress='0.0.0.0';LocalPort=2001;State=[Enum]::ToObject($enum,6);OwningProcess=$receipt.ServerPid},
 [pscustomobject]@{LocalAddress='0.0.0.0';LocalPort=2002;State=[byte]0;OwningProcess=$receipt.ServerPid})
 return $s
}
function Reply {return (@{status='PASS';run_id=$run;host='172.29.80.1';port=2000;client_version='0.9.16';server_version='0.9.16';world_id=123;map_raw='/Game/Carla/Maps/Town02';mutation_calls=@()}|ConvertTo-Json|ConvertFrom-Json)}
function Assert($v){if(-not $v){throw 'ASSERTION_FAILED'}}
function Exercise($s,$reply=(Reply),$exit=0,$post=$null,$elapsed=0) {
 $state=@{time=[DateTimeOffset]::Parse($s.UTC);reads=0;probes=0;saved=@{}}
 $read={ $state.reads++;if($state.reads -gt 1 -and $post){$value=$post}else{$value=$s};$value.UTC=$state.time.ToString('o');return $value }.GetNewClosure()
 $probe={$state.probes++;$state.time=$state.time.AddSeconds($elapsed);return [pscustomobject]@{ExitCode=$exit;Reply=$reply}}.GetNewClosure()
 $clock={$state.time}.GetNewClosure();$wait={$state.time=$state.time.AddSeconds(20)}.GetNewClosure()
 $save={param($n,$v)$state.saved[$n]=$v}.GetNewClosure()
 $result=Invoke-M4RpcPreparation $receipt $supervisor $before $enum $run $read $clock $wait $save $probe
 return @{result=$result;state=$state}
}
$results=@()
function Check($id,[scriptblock]$f){
 try{& $f|Out-Null;$r=@{id=$id;status='PASS'}}catch{$r=@{id=$id;status='FAIL';error=($_|Out-String)}}
 $script:results+=,$r;$r|ConvertTo-Json -Compress|Add-Content "$out/checks.jsonl" -Encoding utf8
}
Check 'saved_null_cim0_not_listen_rpc_pass' {$s=Snapshot;$r=Exercise $s;Assert ($r.result.ExitCode -eq 0 -and $r.state.probes -eq 1);Assert ($r.result.OsObservation.PortStatus -ne 'PORT_LISTEN_CONFIRMED');Write-M3NewJson "$out/saved-values-probe-double.json" $r}
Check 'legacy_null_still_waits' {$s=Snapshot;$s.Ports[2].State=$null;Assert ((Get-M3PreparationAssessment $s $receipt $supervisor $before $enum $true).Status -eq 'WAITING_FOR_COMPLETE_OBSERVATION')}
Check 'foreign_owner_block_before_rpc' {$s=Snapshot;$s.Ports[1].OwningProcess=9999;$r=Exercise $s;Assert ($r.state.probes -eq 0 -and $r.result.ExitCode -eq 1)}
Check 'missing_owner_not_permission' {$s=Snapshot;$s.Ports[0].OwningProcess=$null;$r=Exercise $s;Assert ($r.state.probes -eq 0 -and $r.result.ExitCode -eq 1)}
Check 'wrong_endpoint_no_rpc' {$s=Snapshot;$s.Ports[0].LocalAddress='10.0.0.1';Assert ((Exercise $s).state.probes -eq 0)}
Check 'wrong_process_no_rpc' {$s=Snapshot;$s.Processes[0].Executable='D:/wrong.exe';Assert ((Exercise $s).state.probes -eq 0)}
Check 'server_exit_no_rpc' {$s=Snapshot;$s.Processes=@();Assert ((Exercise $s).state.probes -eq 0)}
Check 'post_rpc_owner_change_rejected' {$s=Snapshot;$post=Snapshot;$post.Processes[0].Pid=9999;Assert ((Exercise $s (Reply) 0 $post).result.ExitCode -eq 1)}
Check 'version_mismatch_rejected' {$v=Reply;$v.server_version='0.9.15';Assert ((Exercise (Snapshot) $v).result.ExitCode -eq 1)}
Check 'map_mismatch_rejected' {$v=Reply;$v.map_raw='Town01';Assert ((Exercise (Snapshot) $v).result.ExitCode -eq 1)}
Check 'run_mismatch_rejected' {$v=Reply;$v.run_id='other';Assert ((Exercise (Snapshot) $v).result.ExitCode -eq 1)}
Check 'rpc_timeout_no_pass' {$v=Reply;$v.status='NOT_VERIFIED';$v|Add-Member error 'RuntimeError:timeout';$r=Exercise (Snapshot) $v 1;Assert ($r.result.ExitCode -eq 1 -and $r.result.Error -eq 'PREPARATION_DEADLINE_300')}
Check 'native_timeout_no_retry' {$r=Exercise (Snapshot) (Reply) 124;Assert ($r.result.ExitCode -eq 1 -and $r.state.probes -eq 1)}
Check 'late_reply_no_pass' {$r=Exercise (Snapshot) (Reply) 0 $null 61;Assert ($r.result.ExitCode -eq 1)}
Check '240_boundary' {$s=Snapshot;$s.UTC=([DateTimeOffset]::Parse($receipt.CreatedAt).AddSeconds(239)).ToString('o');$a=Get-M3PreparationAssessment $s $receipt $supervisor $before $enum $true 'test' -RpcOwnershipCheck;Assert (-not $a.ReadyForRpcProbe)}
Check 'normal_listen_and_finwait' {$s=Snapshot;$s.Ports[0].State=2;$s.Ports[2].State=6;Assert ((Exercise $s).result.ExitCode -eq 0)}
Check 'unknown_state_not_0_rejected' {$s=Snapshot;$s.Ports[0].State=999;Assert ((Exercise $s).state.probes -eq 0)}
Check 'official_live3_dispatch_and_parse' {
 foreach($name in @('invoke_m4_scenario_session','invoke_m3_pi_preparation','observe_m3_pi_preparation','m4_rpc_preparation')){
  $tokens=$null;$errors=$null;[void][Management.Automation.Language.Parser]::ParseFile("$root/scripts/$name.ps1",[ref]$tokens,[ref]$errors);Assert (-not $errors.Count)
 }
 $text=Get-Content "$root/scripts/invoke_m4_scenario_session.ps1" -Raw
 Assert ($text.Contains("if(`$live3){`$prepArgs+=@('-RpcReadinessRunId',`$a.run_id)}"))
 Assert ($text.Contains('rpc_preparation_world_id'))
 Assert ((Get-Content "$root/scripts/invoke_m3_pi_preparation.ps1" -Raw).Contains('Invoke-M4RpcPreparation'))
}
Write-M3NewJson "$out/summary.json" @{scope='OFFLINE_ACTUAL_FUNCTIONS_PROBE_DOUBLE';tests=$results;count=$results.Count;failed=@($results|Where-Object status -ne 'PASS').Count;actual_rpc=0;wsl=0}
if(@($results|Where-Object status -ne 'PASS').Count){exit 1};exit 0
