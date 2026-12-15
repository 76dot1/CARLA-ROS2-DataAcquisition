# One M4 stopped-lead session. Default Plan never starts a process or calls RPC.
[CmdletBinding()]
param([string]$ApprovalPath,[switch]$Execute,[switch]$ServerWorker,[switch]$LauncherPreflightOnly)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$shell=(Get-Process -Id $PID).Path
$python='/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python'
$peer='172.29.86.81';$hostAddress='172.29.80.1'
function New-Record([string]$Path,$Value) {
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($Value|ConvertTo-Json -Depth 30))
 $f=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
 try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()}
}
function Wsl-Path([string]$Path) {
 $full=[IO.Path]::GetFullPath($Path)
 if($full -notmatch '^([A-Za-z]):\\(.*)$'){throw 'DRIVE_PATH_REQUIRED'}
 return '/mnt/'+$Matches[1].ToLowerInvariant()+'/'+$Matches[2].Replace('\','/')
}
function Assert-Live3Approval($a) {
 if($a.phase_brake_profile -cnotin @('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1')){throw 'LIVE3_EXACT_SCOPE_REQUIRED'}
 $fixed=@{scope='PHASE_BRAKE_ONLY';phase_brake_profile=$a.phase_brake_profile;initial_map_profile='M4Town02';
  max_server_starts=1;max_driving_attempts=0;max_positive_throttle_applications=0;normal_driving_authorized=$false;
  saved_rgb_warmup_iterations=0;same_world_required=$true;weather_gate_required=$true;max_map_loads=0;
  max_map_reloads=0;max_automatic_retries=0;tick_owner='SCENARIO_RUNNER';normal_cycles=3;ros_participants=2}
 if($a.phase_brake_profile -ceq 'remote_follow_limited_v1'){
  $fixed.scope='REMOTE_FOLLOW_LIMITED';$fixed.max_driving_attempts=1;$fixed.max_positive_throttle_applications=361
  $fixed.normal_driving_authorized=$true;$fixed.normal_cycles=361
 }
 if($a.phase_brake_profile -ceq 'conflict_stop_diagnostic_v1'){$fixed.scope='CONFLICT_STOP_DIAGNOSTIC';$fixed.normal_cycles=20}
 if($a.phase_brake_profile -ceq 'moving_crossing_stop_v1'){$fixed.scope='MOVING_CROSSING_STOP';$fixed.normal_cycles=40}
 foreach($k in $fixed.Keys){
  if($a.PSObject.Properties.Name -notcontains $k -or $null -eq $a.$k){throw 'LIVE3_EXACT_SCOPE_REQUIRED'}
  $v=$a.$k;$e=$fixed[$k];$type=if($e -is [int]){$v -is [int] -or $v -is [long]}else{$v.GetType() -eq $e.GetType()}
  if(-not $type -or $v -cne $e){throw 'LIVE3_EXACT_SCOPE_REQUIRED'}
 }
 if($a.approval_id -cnotmatch '^m4-live3-([0-9a-f]{32})$'){throw 'LIVE3_NEW_APPROVAL_REQUIRED'}
 $token=$Matches[1]
 if($a.run_id -cne ('m4sr-live3-'+$token) -or $a.session_id -cne $a.run_id -or
    $a.instruction_sha256 -cnotmatch '^[0-9a-f]{64}$' -or $a.requested_speed_kmh -ne 10){throw 'LIVE3_RUN_SESSION_BINDING'}
 $times=@{runtime_wall_s=600;cleanup_reserve_s=20;core_close_s=5;startup_s=8}
 if(@($a.live3_lifetime.PSObject.Properties).Count -ne 4){throw 'LIVE3_LIFETIME'}
 foreach($k in $times.Keys){if($a.live3_lifetime.$k -isnot [ValueType] -or $a.live3_lifetime.$k -is [bool] -or $a.live3_lifetime.$k -ne $times[$k]){throw 'LIVE3_LIFETIME'}}
 $criteria=@{approved=$true;initial_gap_min_m=9.5;initial_gap_max_m=10.5;approach_m=1.;minimum_safe_gap_m=2.;final_gap_min_m=2.5;final_gap_max_m=4.5}
 if(@($a.criteria.PSObject.Properties).Count -ne $criteria.Count){throw 'LIVE3_FIXED_CRITERIA_REQUIRED'}
 foreach($k in $criteria.Keys){if($a.criteria.$k -ne $criteria[$k]){throw 'LIVE3_FIXED_CRITERIA_REQUIRED'}}
 $paths=@(Get-ChildItem -LiteralPath (Join-Path $root 'src/autonomy') -Recurse -File -Filter '*.py')+
        @(Get-ChildItem -LiteralPath (Join-Path $root 'scripts') -File | Where-Object {$_.Extension -in @('.py','.ps1','.bash')})+
        @(Get-ChildItem -LiteralPath (Join-Path $root 'config') -Recurse -File | Where-Object {$_.Extension -in @('.json','.xosc')})
 if(@($a.source_manifest.PSObject.Properties).Count -ne $paths.Count){throw 'LIVE3_SOURCE_SET_MISMATCH'}
 foreach($p in $paths){
  $key=[IO.Path]::GetRelativePath($root,$p.FullName).Replace('\','/')
  if($a.source_manifest.PSObject.Properties.Name -cnotcontains $key -or
     (Get-FileHash -LiteralPath $p.FullName -Algorithm SHA256).Hash.ToLowerInvariant() -cne $a.source_manifest.$key){throw ('LIVE3_SOURCE_CHANGED:'+ $key)}
 }
}
function Grant-Live3Lease($Checks,$Approval,$ApprovalHash,$Timer) {
 $request=Join-Path $Checks 'live3-lease-request.json';$response=Join-Path $Checks 'live3-lease-response.json'
 if((Test-Path -LiteralPath $response) -or -not(Test-Path -LiteralPath $request)){return}
 $q=Get-Content -LiteralPath $request -Raw|ConvertFrom-Json
 if($q.run_id -cne $Approval.run_id -or $q.approval_sha256 -cne $ApprovalHash.ToLowerInvariant() -or
    $q.nonce -cnotmatch '^[0-9a-f]{32}$'){throw 'LIVE3_LEASE_REQUEST_BINDING'}
 $remaining=600.-$Timer.Elapsed.TotalSeconds
 if($remaining -le 20){throw 'LIVE3_RUNTIME_BUDGET_EXHAUSTED'}
 New-Record ($response+'.pending') @{run_id=$Approval.run_id;approval_sha256=$ApprovalHash.ToLowerInvariant();
  nonce=$q.nonce;normal_remaining_s=($remaining-20.);cleanup_remaining_s=$remaining}
 Move-Item -LiteralPath ($response+'.pending') -Destination $response -ErrorAction Stop
}
function Read-Approval {
 param([switch]$BeforeDiagnostics)
 if(-not $ApprovalPath){throw 'APPROVAL_PATH_REQUIRED'}
 $a=Get-Content -LiteralPath $ApprovalPath -Raw|ConvertFrom-Json -DateKind String
 $live=($a.PSObject.Properties.Name -contains 'phase_brake_profile' -and $a.phase_brake_profile -cin @('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1'))
 if($BeforeDiagnostics -and (-not $live -or $a.diagnostics_ready -isnot [bool] -or $a.diagnostics_ready)){
  throw 'LIVE3_PENDING_DIAGNOSTICS_REQUIRED'
 }
 if($live){Assert-Live3Approval $a}
 elseif(($a.PSObject.Properties.Name -contains 'scope' -and $a.scope -ceq 'PHASE_BRAKE_ONLY') -or
    ($a.PSObject.Properties.Name -contains 'mode' -and $a.mode -ceq 'PHASE_BRAKE_ONLY') -or
    $a.PSObject.Properties.Name -contains 'phase_brake_profile'){throw 'PHASE_BRAKE_ONLY_ACTUAL_DISABLED'}
 if($a.PSObject.Properties.Name -contains 'scope' -and $a.scope -ceq 'SESSION_IDENTITY_READ_ONLY'){
  if($a.execution_authorized -isnot [bool] -or $a.execution_authorized -or
     $a.read_only_diagnostic_authorized -isnot [bool] -or -not $a.read_only_diagnostic_authorized -or
     $a.diagnostics_ready -isnot [bool] -or -not $a.diagnostics_ready -or
     $a.max_server_starts -ne 1 -or $a.run_id -cne 'm4sr-20261012-session-diagnostic-05' -or
     $a.host -cne $hostAddress -or $a.port -ne 2000 -or $a.observation_status -cne 'NOT_CONFIRMED'){
   throw 'READ_ONLY_DIAGNOSTIC_APPROVAL_REQUIRED'
  }
  return $a
 }
 $approvalKeys=if($BeforeDiagnostics){@('execution_authorized','criteria_confirmed')}else{@('execution_authorized','criteria_confirmed','diagnostics_ready')}
 foreach($key in $approvalKeys){
  if($a.$key -isnot [bool] -or -not $a.$key){throw ('APPROVAL_REQUIRED_'+$key)}
 }
 # A scoped explicit waiver records authorization, not a claim of observation.
 $observed=$a.PSObject.Properties.Name -contains 'observation_ready' -and $a.observation_ready -is [bool] -and $a.observation_ready
 $waived=$false
 if($a.PSObject.Properties.Name -contains 'observation_confirmation_waiver' -and
    $a.PSObject.Properties.Name -contains 'observation_ready' -and $a.observation_ready -is [bool] -and -not $a.observation_ready -and
    $a.PSObject.Properties.Name -contains 'observation_status' -and $a.observation_status -ceq 'NOT_CONFIRMED'){
  $w=$a.observation_confirmation_waiver
  if($null -ne $w -and $w.PSObject.Properties.Name -contains 'authorized' -and
     $w.PSObject.Properties.Name -contains 'run_id' -and $w.PSObject.Properties.Name -contains 'instruction_sha256'){
   $waived=$w.authorized -is [bool] -and $w.authorized -and $w.run_id -ceq $a.run_id -and
       $w.instruction_sha256 -is [string] -and $w.instruction_sha256 -cmatch '^[0-9a-f]{64}$'
  }
 }
 if(-not $observed -and -not $waived){throw 'APPROVAL_REQUIRED_observation_ready_or_explicit_same_run_waiver'}
 if($a.run_id -cnotmatch '^m4sr-[a-z0-9-]+$' -or $a.scenario -cne 'm4_town02_stationary_lead' -or
    $a.host -cne $hostAddress -or $a.port -ne 2000 -or $a.dt_s -ne .05 -or $a.observation_s -ne 18){throw 'M4_APPROVAL_SCOPE'}
 foreach($key in @('port','dt_s','observation_s')){
  if($a.$key -is [bool] -or $a.$key -is [string] -or $a.$key -isnot [ValueType] -or
     -not [double]::IsFinite([double]$a.$key)){throw ('INVALID_NUMERIC_APPROVAL_'+$key)}
 }
 if($a.PSObject.Properties.Name -notcontains 'requested_speed_kmh' -or
    $a.PSObject.Properties.Name -notcontains 'lead_ready_timeout_s' -or
    $a.requested_speed_kmh -is [bool] -or $a.requested_speed_kmh -is [string] -or
    $a.requested_speed_kmh -le 0 -or $a.requested_speed_kmh -gt 20 -or
    -not [double]::IsFinite([double]$a.requested_speed_kmh) -or $a.lead_ready_timeout_s -ne 2){throw 'TRIAL_REQUEST_OR_PREPARATION_NOT_CONFIRMED'}
 $numeric=@('approach_m','final_gap_min_m','final_gap_max_m','minimum_safe_gap_m','initial_gap_min_m','initial_gap_max_m')
 if($a.PSObject.Properties.Name -notcontains 'criteria' -or $null -eq $a.criteria -or
    $a.criteria.PSObject.Properties.Name -notcontains 'approved' -or $a.criteria.approved -isnot [bool] -or
    -not $a.criteria.approved){throw 'EXPLICIT_APPROVED_TRIAL_CRITERIA_REQUIRED'}
 foreach($key in $numeric){
  if($a.criteria.PSObject.Properties.Name -notcontains $key){throw ('MISSING_TRIAL_CRITERION_'+$key)}
  $v=$a.criteria.$key
  if($null -eq $v -or $v -is [bool] -or $v -is [string] -or $v -isnot [ValueType] -or
     -not [double]::IsFinite([double]$v) -or [double]$v -le 0){throw ('INVALID_TRIAL_CRITERION_'+$key)}
 }
 if(@($a.criteria.PSObject.Properties.Name|Where-Object {$_ -notin ($numeric+@('approved'))}).Count){throw 'UNKNOWN_TRIAL_CRITERION'}
 if($a.criteria.minimum_safe_gap_m -gt $a.criteria.final_gap_min_m -or $a.criteria.final_gap_min_m -gt $a.criteria.final_gap_max_m -or
    $a.criteria.minimum_safe_gap_m -gt $a.criteria.initial_gap_min_m -or $a.criteria.initial_gap_min_m -gt $a.criteria.initial_gap_max_m){throw 'INCONSISTENT_GAP_CRITERIA'}
 return $a
}
function Get-M4LauncherPreflight([string]$MapProfile) {
 # Invoke-M1Launcher is loaded from the original launcher; no duplicated thresholds.
 try {
  $plan=Invoke-M1Launcher -Action PlanOnly -Root 'D:/CARLA/0.9.16' -SelectedRenderer Default -MapProfile $MapProfile
  foreach($key in @('CFree','DFree','ProcessCount','PortCount')){
   $v=$plan.Environment[$key]
   if($null -eq $v -or $v -is [bool] -or $v -is [string] -or $v -isnot [ValueType] -or
      -not [double]::IsFinite([double]$v) -or $v -lt 0){throw ('LAUNCHER_QUERY_INVALID_'+$key)}
  }
  if($plan.CanStart -isnot [bool] -or $plan.CanStart -ne (@($plan.Blockers).Count -eq 0)){throw 'LAUNCHER_PLAN_INVALID'}
  $code=if($plan.CanStart){'PASS'}elseif(@($plan.Blockers) -ccontains 'Disk reserve not met'){'DISK_RESERVE_NOT_MET'}else{'LAUNCHER_PREFLIGHT_BLOCKED'}
  return [pscustomobject]@{Code=$code;CanStart=$plan.CanStart;Plan=$plan;Error=$null;ObservedAt=[DateTimeOffset]::Now.ToString('o')}
 }catch{
  return [pscustomobject]@{Code='LAUNCHER_PREFLIGHT_QUERY_FAILED';CanStart=$false;Plan=$null;Error=$_.Exception.Message;ObservedAt=[DateTimeOffset]::Now.ToString('o')}
 }
}
function Invoke-Live3LauncherPreflight {
 $pending=Read-Approval -BeforeDiagnostics
 foreach($path in @(
  (Join-Path $root ('results/m4/live3-authorities/'+$pending.approval_id+'.used.json')),
  (Join-Path $root ('results/m4/live3-budgets/'+$pending.approval_id)),
  (Join-Path $root ('results/m4/'+$pending.run_id)),
  (Join-Path $root ('results/m4/'+$pending.run_id+'-checks')),
  (Join-Path $root ('results/m4/'+$pending.run_id+'-server')))){
  if(Test-Path -LiteralPath $path){throw 'LIVE3_FRESH_PREFLIGHT_REQUIRED'}
 }
 $result=Get-M4LauncherPreflight $pending.initial_map_profile
 $result|Add-Member NoteProperty RunId $pending.run_id
 $result|Add-Member NoteProperty ApprovalId $pending.approval_id
 return $result
}
function Get-SupervisorFailureCode($ErrorText) {
 if(($ErrorText -split '; ') -ccontains 'Disk reserve not met'){return 'DISK_RESERVE_NOT_MET'}
 return 'SERVER_SUPERVISOR_EXIT_BEFORE_RECEIPT'
}
function Assert-ServerReceiptWait($Process,[DateTimeOffset]$Deadline,[string]$Checks,[string]$RunId) {
 if($Process.HasExited){
  $path=Join-Path $Checks 'supervisor-exit.json'
  if(Test-Path -LiteralPath $path){
   $ended=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
   if($ended.RunId -cne $RunId -or $ended.SupervisorPid -ne $Process.Id){throw 'SUPERVISOR_EXIT_IDENTITY_MISMATCH'}
   if($ended.PSObject.Properties.Name -contains 'FailureCode' -and $ended.FailureCode -ceq 'DISK_RESERVE_NOT_MET'){
    throw 'DISK_RESERVE_NOT_MET'
   }
  }
  throw 'SERVER_SUPERVISOR_EXIT_BEFORE_RECEIPT'
 }
 if([DateTimeOffset]::UtcNow -ge $Deadline){throw 'SERVER_RECEIPT_TIMEOUT'}
}
function Save-StopDiagnostics([DateTimeOffset]$StartUTC) {
 # Evidence only: no setting changes, no dump creation, and no process attachment.
 $end=[DateTimeOffset]::UtcNow
 $eventRecord=[ordered]@{Status='NOT_VERIFIED';StartUTC=$StartUTC.ToString('o');EndUTC=$end.ToString('o');
  Filter=@{LogName='Application';Ids=@(1000,1001,1026);MessageRegex='CarlaUE4';Providers='Application Error / WER / .NET Runtime when present'};
  Events=@();Error=$null}
 try {
  $events=@()
  try{$events=@(Get-WinEvent -FilterHashtable @{LogName='Application';Id=@(1000,1001,1026);StartTime=$StartUTC.LocalDateTime;EndTime=$end.LocalDateTime} -ErrorAction Stop)}
  catch{if($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*'){throw}}
  $eventRecord.Events=@($events|Where-Object {$_.Message -match 'CarlaUE4'}|ForEach-Object {
   @{RecordId=$_.RecordId;Id=$_.Id;Provider=$_.ProviderName;TimeUTC=$_.TimeCreated.ToUniversalTime().ToString('o');Message=$_.Message;XML=$_.ToXml()}
  })
  $eventRecord.Status='READ_CONFIRMED'
 } catch {$eventRecord.Error=$_.Exception.Message}
 try{New-Record (Join-Path $checks 'windows-application-events.json') $eventRecord}
 catch{[Console]::Error.WriteLine('EVENT_EVIDENCE_STORAGE_NOT_VERIFIED: '+$_.Exception.Message)}
 $folder='D:\CARLA\diagnostics\dumps\'+$a.run_id
 $dumpRecord=[ordered]@{Status='NOT_VERIFIED';Folder=$folder;ObservedUTC=[DateTimeOffset]::UtcNow.ToString('o');
  Pattern='*.dmp';Recursive=$false;Files=@();Error=$null;Acquisition='WER_CONFIGURED_BUT_DUMP_NOT_GUARANTEED'}
 try {
  if(-not(Test-Path -LiteralPath $folder -PathType Container)){throw 'APPROVED_DUMP_FOLDER_MISSING'}
  $dumpRecord.Files=@(Get-ChildItem -LiteralPath $folder -Filter '*.dmp' -File -ErrorAction Stop|ForEach-Object {
   $row=[ordered]@{Path=$_.FullName;Bytes=$_.Length;CreatedUTC=$_.CreationTimeUtc.ToString('o');LastWriteUTC=$_.LastWriteTimeUtc.ToString('o');SHA256=$null;Status='NOT_VERIFIED';Error=$null}
   try{$row.SHA256=(Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256 -ErrorAction Stop).Hash.ToLowerInvariant();$row.Status='HASHED'}
   catch{$row.Error=$_.Exception.Message}
   $row
  })
  $dumpRecord.Status=if(@($dumpRecord.Files|Where-Object {$_.Status -ne 'HASHED'}).Count){'INVENTORY_PARTIAL_HASH_NOT_VERIFIED'}else{'INVENTORY_READ_CONFIRMED'}
 } catch {$dumpRecord.Error=$_.Exception.Message}
 try{New-Record (Join-Path $checks 'dump-inventory.json') $dumpRecord}
 catch{[Console]::Error.WriteLine('DUMP_EVIDENCE_STORAGE_NOT_VERIFIED: '+$_.Exception.Message)}
}
function Assert-Diagnostics($a) {
 $key='HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\CarlaUE4-Win64-Shipping.exe'
 $wer=Get-ItemProperty -LiteralPath $key -ErrorAction Stop
 $expected='D:\CARLA\diagnostics\dumps\'+$a.run_id
 if($wer.DumpFolder -ine $expected -or $wer.DumpType -ne 1 -or $wer.DumpCount -ne 2 -or
    -not (Test-Path -LiteralPath $expected -PathType Container)){throw 'WER_NOT_PREPARED'}
 if((Get-PSDrive D).Free -lt 2GB){throw 'DUMP_DISK_RESERVE'}
 if(@(Get-NetIPAddress -AddressFamily IPv4|Where-Object {$_.IPAddress -eq $hostAddress -and $_.InterfaceAlias -like '*WSL*'}).Count -ne 1){throw 'WSL_HOST_ADDRESS_CHANGED'}
 $mode=(& wsl.exe -d Ubuntu-22.04 -- wslinfo --networking-mode|Out-String).Trim()
 if($LASTEXITCODE -ne 0 -or $mode -cne 'nat'){throw 'WSL_NETWORK_MODE_CHANGED'}
 $ips=(& wsl.exe -d Ubuntu-22.04 -- ip -j -4 address show dev eth0|Out-String)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0 -or @($ips.addr_info|Where-Object {$_.local -eq $peer}).Count -ne 1){throw 'WSL_PEER_CHANGED'}
 $rules=@(Get-NetFirewallApplicationFilter -PolicyStore ActiveStore|Where-Object {$_.Program -ieq 'D:\carla\0.9.16\carlaue4\binaries\win64\carlaue4-win64-shipping.exe'}|Get-NetFirewallRule)
 if($rules.Count -ne 2){throw 'EXPECTED_TWO_CARLA_FIREWALL_RULES'}
 foreach($r in $rules){
  $address=$r|Get-NetFirewallAddressFilter;$port=$r|Get-NetFirewallPortFilter
  if($r.Enabled.ToString() -cne 'True' -or $r.Direction.ToString() -cne 'Inbound' -or $r.Action.ToString() -cne 'Allow' -or
     $r.Profile.ToString() -cne 'Public' -or $r.EdgeTraversalPolicy.ToString() -cne 'Block' -or (@($address.LocalAddress)-join ',') -cne $hostAddress -or
     (@($address.RemoteAddress)-join ',') -cne $peer -or (@($port.LocalPort)-join ',') -cne '2000-2002' -or
     $port.Protocol -notin @('TCP','UDP')){throw 'CARLA_LOCAL_ONLY_FIREWALL_NOT_PREPARED'}
 }
 # Execute only: the Launcher inherits this user's token; retain the tiny probe.
 $probe=Join-Path $expected ('server-token-write-'+$PID+'-'+[DateTimeOffset]::UtcNow.Ticks+'.json')
 New-Record $probe @{RunId=$a.run_id;Pid=$PID;Purpose='SAME_LAUNCHER_TOKEN_DUMP_DESTINATION_WRITE_CHECK';UTC=[DateTimeOffset]::UtcNow.ToString('o')}
 return @{WER=($wer|Select-Object DumpFolder,DumpType,DumpCount);WslPeer=$peer;WindowsHost=$hostAddress;DumpGuarantee=$false;WriteProbe=$probe}
}
function Start-Owned([string]$Name,[string]$Executable,[string[]]$Arguments) {
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=$Executable;$info.WorkingDirectory=$root
 $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($arg in $Arguments){$info.ArgumentList.Add($arg)}
 New-Record (Join-Path $checks ($Name+'-invocation.json')) @{Executable=$Executable;Arguments=$Arguments;WorkingDirectory=$root;RunId=$a.run_id}
 $p=[Diagnostics.Process]::new();$p.StartInfo=$info
 if(-not $p.Start()){throw 'OWNED_PROCESS_START_FAILED'}
 return @{Process=$p;Out=$p.StandardOutput.ReadToEndAsync();Err=$p.StandardError.ReadToEndAsync();Name=$Name}
}
function Finish-Owned($child) {
 $p=$child.Process;$p.WaitForExit()
 [IO.File]::WriteAllText((Join-Path $checks ($child.Name+'.stdout.log')),$child.Out.GetAwaiter().GetResult(),[Text.UTF8Encoding]::new($false))
 [IO.File]::WriteAllText((Join-Path $checks ($child.Name+'.stderr.log')),$child.Err.GetAwaiter().GetResult(),[Text.UTF8Encoding]::new($false))
 # The worker owns supervisor-exit.json; keep parent process evidence separate.
 $exitName=if($child.Name -ceq 'supervisor'){'supervisor-process-exit.json'}else{$child.Name+'-exit.json'}
 New-Record (Join-Path $checks $exitName) @{Pid=$p.Id;ExitCode=$p.ExitCode;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
 return $p.ExitCode
}
function Assert-OwnedSnapshot($snapshot,$receipt,$supervisor) {
 if(@($snapshot.Processes).Count -ne 1){throw 'UNEXPECTED_RELATED_PROCESS'}
 $p=$snapshot.Processes[0]
 if($p.Pid -ne $receipt.ServerPid -or $p.Executable -ine $receipt.Plan.Executable -or $p.ParentPid -ne $supervisor.Pid -or
    [Math]::Abs(([DateTimeOffset]::Parse($p.CreatedUTC)-[DateTimeOffset]::Parse($receipt.CreatedAt)).TotalSeconds) -gt .01){throw 'SERVER_IDENTITY_CHANGED'}
 foreach($port in @($snapshot.Ports)){
  if($port.OwningProcess -ne $receipt.ServerPid){throw 'FOREIGN_PORT_OWNER'}
  if($null -ne $port.State -and $port.State.ToString() -eq 'Established' -and ($port.LocalAddress -ne $hostAddress -or $port.RemoteAddress -ne $peer)){throw 'UNAPPROVED_REMOTE_CONNECTION'}
 }
 if(@($snapshot.FatalLogMatches).Count){throw 'SERVER_FATAL_LOG'}
}
function Signal-OwnedWsl {
 $identity=Join-Path $checks 'wsl-runner-identity.json'
 if(-not (Test-Path -LiteralPath $identity)){throw 'NO_OWNED_WSL_IDENTITY_FOR_INTERRUPT'}
 $code=@'
import json,os,signal,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text());p=Path('/proc')/str(r['pid'])
if not p.exists():raise SystemExit(0)
if p.joinpath('stat').read_text().split()[21]!=r['start_ticks']:raise RuntimeError('WSL_PID_REUSED')
cmd=p.joinpath('cmdline').read_bytes().split(b'\0')[:-1]
if [x.decode() for x in cmd]!=r['argv']:raise RuntimeError('WSL_COMMAND_IDENTITY_CHANGED')
os.kill(r['pid'],signal.SIGINT)
'@
 & wsl.exe -d Ubuntu-22.04 -- $python -B -c $code (Wsl-Path $identity)
 if($LASTEXITCODE -ne 0){throw 'OWNED_WSL_INTERRUPT_FAILED'}
}

if($LauncherPreflightOnly){
 if($Execute -or $ServerWorker){throw 'PREFLIGHT_EXCLUDES_EXECUTION'}
 # Dot sourcing defines the original PlanOnly functions; it does not launch.
 . (Join-Path $root 'scripts/start_m1_town02.ps1')
 try{$preflight=Invoke-Live3LauncherPreflight}
 catch{$preflight=[pscustomobject]@{Code=$_.Exception.Message;CanStart=$false;Plan=$null}}
 $preflight|ConvertTo-Json -Depth 15
 if(-not $preflight.CanStart){exit 1}
 exit 0
}
if(-not $Execute){
 @{Scope='M4_SINGLE_STATIONARY_LEAD';Execution='DISABLED';ServerStarts=0;ClientCalls=0;
  Requires='Fresh approval JSON, numeric criteria, observation readiness or explicit same-run waiver, approved diagnostics and local-only network setup';
  Launcher='start_m1_town02.ps1';Preparation='invoke_m3_pi_preparation.ps1';Runtime='run_m4_scenario.py';Cleanup='m3_pi_window.ps1 Close'}|ConvertTo-Json
 exit 0
}
$a=Read-Approval
$live3=$a.PSObject.Properties.Name -contains 'phase_brake_profile' -and $a.phase_brake_profile -cin @('phase_brake_only_live3_v1','phase_brake_only_live3_functional_v1','phase_brake_only_live3_functional_v2','remote_follow_limited_v1','conflict_stop_diagnostic_v1','moving_crossing_stop_v1')
if($live3 -and -not $ServerWorker){
 . (Join-Path $root 'scripts/start_m1_town02.ps1')
 $preflight=Get-M4LauncherPreflight $a.initial_map_profile
 if(-not $preflight.CanStart){throw $preflight.Code}
}
$initialMapProfile='Legacy'
$registered=@('m4-resume06','m4-resume08','m4-resume10','m4-resume11','m4-resume12','m4-resume14','m4-resume16','m4-resume19','m4-resume23','m4-resume26','m4-resume28')
$legacyReadOnly=$a.PSObject.Properties.Name -contains 'scope' -and $a.scope -ceq 'SESSION_IDENTITY_READ_ONLY' -and $a.run_id -ceq 'm4sr-20261012-session-diagnostic-05'
if(-not $live3 -and -not $legacyReadOnly -and ($a.PSObject.Properties.Name -notcontains 'approval_id' -or $a.approval_id -cnotin $registered)){throw 'UNREGISTERED_APPROVAL_ID'}
if($a.run_id -ceq 'm4sr-20261014-town02-clearnoon-follow-28' -and $a.approval_id -cne 'm4-resume28'){throw 'RESUME28_APPROVAL_RUN_MISMATCH'}
if($a.PSObject.Properties.Name -contains 'initial_map_profile'){
 if($a.initial_map_profile -cnotin @('Legacy','M4Town02')){throw 'INVALID_INITIAL_MAP_PROFILE'}
 $initialMapProfile=$a.initial_map_profile
}
$readOnlyDiagnostic=$a.PSObject.Properties.Name -contains 'scope' -and $a.scope -ceq 'SESSION_IDENTITY_READ_ONLY'
$brakeOnly=$a.PSObject.Properties.Name -contains 'scope' -and $a.scope -ceq 'BRAKE_ONLY'
$resume10=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume10'
$resume11=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume11'
$resume12=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume12'
$resume14=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume14'
$resume16=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume16'
$resume19=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume19'
$resume23=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume23'
$resume26=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume26'
$resume28=$a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume28'
if($resume28){
 $required=@{scope='FOLLOW';initial_map_profile='M4Town02';run_id='m4sr-20261014-town02-clearnoon-follow-28';
  max_server_starts=1;max_driving_attempts=1;normal_driving_authorized=$true;saved_rgb_warmup_iterations=0;
  same_world_required=$true;weather_gate_required=$true;max_map_loads=0;max_map_reloads=0;max_automatic_retries=0;tick_owner='SCENARIO_RUNNER'}
 foreach($key in $required.Keys){
  if($a.PSObject.Properties.Name -notcontains $key -or $null -eq $a.$key){throw 'RESUME28_EXACT_FOLLOW_SCOPE_REQUIRED'}
  $value=$a.$key;$expected=$required[$key]
  $validType=if($expected -is [int]){$value -is [int] -or $value -is [long]}else{$value.GetType() -eq $expected.GetType()}
  if(-not $validType -or $value -cne $expected){throw 'RESUME28_EXACT_FOLLOW_SCOPE_REQUIRED'}
 }
 if($a.requested_speed_kmh -ne 10){throw 'RESUME28_REQUEST_SPEED_REQUIRED'}
 $fixed=@{initial_gap_min_m=9.5;initial_gap_max_m=10.5;approach_m=1.;minimum_safe_gap_m=2.;final_gap_min_m=2.5;final_gap_max_m=4.5}
 foreach($k in $fixed.Keys){if($a.criteria.$k -ne $fixed[$k]){throw 'RESUME28_FIXED_CRITERIA_REQUIRED'}}
}
if($resume23 -or $resume26){
 # Prepared dispatch is not an approval receipt; Read-Approval/Assert-Diagnostics still gate execution.
 $required=@{scope='BRAKE_ONLY';initial_map_profile='M4Town02';
  run_id=$(if($resume26){'m4sr-20261014-town02-clearnoon-brake-only-26'}else{'m4sr-20261014-town02-clearnoon-brake-only-23'});max_server_starts=1;
  max_driving_attempts=0;max_positive_throttle_applications=0;
  normal_driving_authorized=$false;saved_rgb_warmup_iterations=0}
 foreach($key in $required.Keys){
  if($a.PSObject.Properties.Name -notcontains $key -or $null -eq $a.$key){throw 'RESUME23_EXACT_BRAKE_ONLY_SCOPE_REQUIRED'}
  $value=$a.$key;$expected=$required[$key]
  $validType=if($expected -is [int]){$value -is [int] -or $value -is [long]}else{$value.GetType() -eq $expected.GetType()}
  if(-not $validType -or $value -cne $expected){throw 'RESUME23_EXACT_BRAKE_ONLY_SCOPE_REQUIRED'}
 }
}
if($resume19){
 if($a.scope -cne 'FOLLOW' -or $initialMapProfile -cne 'M4Town02' -or
    $a.run_id -cne 'm4sr-20261013-town02-follow-19' -or
    $a.max_server_starts -ne 1 -or $a.max_driving_attempts -ne 1 -or
    $a.normal_driving_authorized -isnot [bool] -or -not $a.normal_driving_authorized -or
    $a.saved_rgb_warmup_iterations -ne 0 -or $a.requested_speed_kmh -ne 10){throw 'RESUME19_EXACT_FOLLOW_SCOPE_REQUIRED'}
 $fixed=@{initial_gap_min_m=9.5;initial_gap_max_m=10.5;approach_m=1.;minimum_safe_gap_m=2.;final_gap_min_m=2.5;final_gap_max_m=4.5}
 foreach($k in $fixed.Keys){if($a.criteria.$k -ne $fixed[$k]){throw 'RESUME19_FIXED_CRITERIA_REQUIRED'}}
}
if($resume16 -and (-not $brakeOnly -or $initialMapProfile -cne 'M4Town02' -or
    $a.run_id -cne 'm4sr-20261013-town02-brake-only-16')){throw 'RESUME16_EXACT_SCOPE_REQUIRED'}
if($resume14 -and (-not $brakeOnly -or $initialMapProfile -cne 'M4Town02' -or
    $a.run_id -cne 'm4sr-20261013-town02-brake-only-14')){throw 'RESUME14_EXACT_SCOPE_REQUIRED'}
if($resume12 -and (-not $brakeOnly -or $initialMapProfile -cne 'M4Town02' -or
    $a.run_id -cne 'm4sr-20261013-town02-brake-only-12')){throw 'RESUME12_EXACT_SCOPE_REQUIRED'}
if($resume11 -and (-not $brakeOnly -or $initialMapProfile -cne 'M4Town02' -or
    $a.run_id -cne 'm4sr-20261013-town02-brake-only-11')){throw 'RESUME11_EXACT_SCOPE_REQUIRED'}
if($resume10 -and (-not $brakeOnly -or $initialMapProfile -cne 'M4Town02' -or
    $a.run_id -cne 'm4sr-20261013-town02-brake-only-10')){throw 'RESUME10_EXACT_SCOPE_REQUIRED'}
$brakeRun=if($resume26){'m4sr-20261014-town02-clearnoon-brake-only-26'}elseif($resume23){'m4sr-20261014-town02-clearnoon-brake-only-23'}elseif($resume16){'m4sr-20261013-town02-brake-only-16'}elseif($resume14){'m4sr-20261013-town02-brake-only-14'}elseif($resume12){'m4sr-20261013-town02-brake-only-12'}elseif($resume11){'m4sr-20261013-town02-brake-only-11'}elseif($resume10){'m4sr-20261013-town02-brake-only-10'}else{'m4sr-20261013-brake-only-08'}
if($brakeOnly -and ($a.approval_id -cnotin @('m4-resume08','m4-resume10','m4-resume11','m4-resume12','m4-resume14','m4-resume16','m4-resume23','m4-resume26') -or $a.max_server_starts -ne 1 -or
    $a.max_positive_throttle_applications -ne 0 -or $a.normal_driving_authorized -ne $false -or
    $a.run_id -cne $brakeRun)){throw 'BRAKE_ONLY_APPROVAL_SCOPE'}
$ApprovalPath=[IO.Path]::GetFullPath($ApprovalPath)
$approvalSha=(Get-FileHash -LiteralPath $ApprovalPath -Algorithm SHA256).Hash
if(-not (Get-Command ConvertFrom-Json).Parameters.ContainsKey('DateKind')){throw 'VERIFIED_PWSH_DATEKIND_SUPPORT_REQUIRED'}
$checks=Join-Path $root ('results/m4/'+$a.run_id+'-checks')
$server=Join-Path $root ('results/m4/'+$a.run_id+'-server')
$raw=Join-Path $root ('results/m4/'+$a.run_id)
$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/execution-budget'
if($live3){$budget=Join-Path $root ('results/m4/live3-budgets/'+$a.approval_id)}
elseif($readOnlyDiagnostic){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-05/execution-budget'}
elseif($resume28){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-28/execution-budget'}
elseif($resume26){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-26/execution-budget'}
elseif($resume23){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-23/execution-budget'}
elseif($resume19){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-19/execution-budget'}
elseif($resume16){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-16/execution-budget'}
elseif($resume14){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-14/execution-budget'}
elseif($resume12){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-12/execution-budget'}
elseif($resume11){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-11/execution-budget'}
elseif($resume10){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-10/execution-budget'}
elseif($brakeOnly){$budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-08/execution-budget'}
elseif($a.PSObject.Properties.Name -contains 'approval_id' -and $a.approval_id -ceq 'm4-resume06'){
 if($a.run_id -cnotin @('m4sr-20261012-stopped-lead-06','m4sr-20261012-stopped-lead-06-recovery')){throw 'RESUME06_RUN_SCOPE'}
 $budget=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-06/execution-budget'
}
. (Join-Path $root 'scripts/observe_m3_pi_preparation.ps1')
if($ServerWorker){
 if(-not(Test-Path -LiteralPath (Join-Path $checks 'server-dispatch-authorized.json'))){throw 'NO_PARENT_DISPATCH_RECEIPT'}
 $dispatch=Get-Content (Join-Path $checks 'server-dispatch-authorized.json') -Raw|ConvertFrom-Json
 if($dispatch.RunId -cne $a.run_id -or $dispatch.ApprovalSha256 -cne $approvalSha){throw 'PARENT_APPROVAL_RECEIPT_MISMATCH'}
 $code=1;$errorText=$null
 try {
  New-Record (Join-Path $checks 'supervisor-start.json') @{RunId=$a.run_id;Pid=$PID;CreatedAt=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o');Executable=$shell}
  & (Join-Path $root 'scripts/start_m1_town02.ps1') -Mode Start -InstallRoot 'D:/CARLA/0.9.16' -OutputDirectory $server -Renderer Default -CaptureLogs -InitialMapProfile $initialMapProfile
  $r=Get-Content (Join-Path $server 'server-observation.json') -Raw|ConvertFrom-Json
  if($r.State -eq 'EXIT_OBSERVED' -and $r.ExitCode -eq 0){$code=0}
 } catch {$errorText=$_.Exception.Message}
 finally {New-Record (Join-Path $checks 'supervisor-exit.json') @{RunId=$a.run_id;SupervisorPid=$PID;ExitCode=$code;Error=$errorText;
  FailureCode=$(if($code -eq 0){$null}else{Get-SupervisorFailureCode $errorText});UTC=[DateTimeOffset]::UtcNow.ToString('o')}}
 exit $code
}

foreach($path in @($checks,$server,$raw)){if(Test-Path -LiteralPath $path){throw 'NEW_RUN_PATH_REQUIRED'}}
if($live3){
 if($env:BASH_ENV -or $env:WSLENV -match '(^|:)BASH_ENV(/[^:]*)?(:|$)'){throw 'LIVE3_EXTERNAL_SHELL_HOOK_NOT_ALLOWED'}
 $authorityFolder=Join-Path $root 'results/m4/live3-authorities'
 $usedApproval=Join-Path $authorityFolder ($a.approval_id+'.used.json')
 if(Test-Path -LiteralPath $usedApproval){throw 'LIVE3_APPROVAL_ALREADY_USED'}
}
$diagnostics=Assert-Diagnostics $a
$before=Get-M3LiveSnapshot $server
if(@($before.Processes).Count -or @($before.Ports).Count){throw 'EXISTING_PROCESS_OR_PORT'}
if(-not(Test-Path -LiteralPath $budget)){New-Item -ItemType Directory -Path $budget|Out-Null}
$attempts=@(Get-ChildItem -LiteralPath $budget -Filter 'server-attempt-*.json').Count
if(($live3 -or $readOnlyDiagnostic -or $brakeOnly -or $resume19 -or $resume28) -and $attempts -ge 1){throw 'DIAGNOSTIC_SINGLE_SERVER_START_CONSUMED'}
if($attempts -ge 2){throw 'MAXIMUM_TWO_SERVER_STARTS'}
if(Test-Path -LiteralPath (Join-Path $budget 'runtime-attempt.json')){throw 'SINGLE_RUNTIME_ATTEMPT_CONSUMED_NO_AUTOMATIC_RETRY'}
if($attempts -gt 0 -and ($a.PSObject.Properties.Name -notcontains 'recovery_confirmed' -or $a.recovery_confirmed -ne $true -or
   $a.PSObject.Properties.Name -notcontains 'recovery_reason' -or [string]::IsNullOrWhiteSpace($a.recovery_reason))){throw 'SECOND_START_REQUIRES_CONFIRMED_PREPARATION_RECOVERY'}
if($live3){
 New-Item -ItemType Directory -Force -Path $authorityFolder|Out-Null
 New-Record $usedApproval @{run_id=$a.run_id;approval_sha256=$approvalSha.ToLowerInvariant();parent_pid=$PID}
}
New-Item -ItemType Directory -Path $checks|Out-Null
New-Record (Join-Path $checks 'approval.json') $a
New-Record (Join-Path $checks 'os-before-launch.json') $before
New-Record (Join-Path $checks 'diagnostics-before.json') $diagnostics
$sourceHashes=@{};foreach($path in @('scripts/invoke_m4_scenario_session.ps1','scripts/start_m1_town02.ps1','scripts/m4_initial_map.ps1','scripts/invoke_m3_pi_preparation.ps1','scripts/observe_m3_pi_preparation.ps1','scripts/m4_rpc_preparation.ps1','scripts/m4_readonly_rpc_probe.py','scripts/m3_pi_window.ps1','scripts/run_m4_scenario.py')){
 $sourceHashes[$path]=(Get-FileHash -LiteralPath (Join-Path $root $path) -Algorithm SHA256).Hash
}
$sourceHashes['src/autonomy/adapters/session_identity.py']=(Get-FileHash -LiteralPath (Join-Path $root 'src/autonomy/adapters/session_identity.py') -Algorithm SHA256).Hash
New-Record (Join-Path $checks 'launcher-source-manifest.json') $sourceHashes
New-Record (Join-Path $checks 'server-dispatch-authorized.json') @{RunId=$a.run_id;ParentPid=$PID;ApprovalSha256=$approvalSha;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
New-Record (Join-Path $budget ('server-attempt-'+($attempts+1)+'.json')) @{RunId=$a.run_id;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
$supervisorProcess=$null;$runner=$null;$receipt=$null;$failure=$null;$runtimeExit=$null;$lifecycleErrors=@();$identityMatched=$false
$sessionStartUTC=[DateTimeOffset]::UtcNow
try {
 $supervisorProcess=Start-Owned 'supervisor' $shell @('-NoProfile','-File',$PSCommandPath,'-Execute','-ServerWorker','-ApprovalPath',$ApprovalPath)
 $deadline=[DateTimeOffset]::UtcNow.AddSeconds(30)
 while(-not(Test-Path -LiteralPath (Join-Path $server 'server-started.json'))){
  Assert-ServerReceiptWait $supervisorProcess.Process $deadline $checks $a.run_id
  Start-Sleep -Milliseconds 200
 }
 $receipt=Get-Content (Join-Path $server 'server-started.json') -Raw|ConvertFrom-Json -DateKind String
 $supervisor=Get-Content (Join-Path $checks 'supervisor-start.json') -Raw|ConvertFrom-Json -DateKind String
 $prepArgs=@('-NoProfile','-File',(Join-Path $root 'scripts/invoke_m3_pi_preparation.ps1'),
  '-PowerShellExecutable',$shell,'-Mode','Live','-ActualAuthorized','-ReceiptPath',(Join-Path $server 'server-started.json'),
  '-SupervisorReceiptPath',(Join-Path $checks 'supervisor-start.json'),'-BeforePath',(Join-Path $checks 'os-before-launch.json'),
  '-OutputDirectory',(Join-Path $checks 'preparation-invocation'))
 if($live3){$prepArgs+=@('-RpcReadinessRunId',$a.run_id)}
 $prep=Start-Owned 'preparation' $shell $prepArgs
 if((Finish-Owned $prep) -ne 0){throw 'PREPARATION_GATE_FAILED'}
 $gate=Get-Content (Join-Path $checks 'preparation-invocation/gate.json') -Raw|ConvertFrom-Json
 $expectedGate=if($live3){'RPC_PREPARATION_GATE_PASS'}else{'PREPARATION_GATE_PASS'}
 if($gate.Status -cne $expectedGate -or $gate.AllowRpcProbe -ne $true -or $gate.Last.ApprovedServerPid -ne $receipt.ServerPid){throw 'PREPARATION_RESULT_MISMATCH'}
 if($live3 -and ($gate.RpcStatus -cne 'PASS' -or $gate.RunId -cne $a.run_id)){throw 'RPC_GATE_BINDING_MISMATCH'}
 $showArgs=@('-NoProfile','-File',(Join-Path $root 'scripts/m3_pi_window.ps1'),'-ReceiptPath',(Join-Path $server 'server-started.json'),'-OutputDirectory',$checks,'-Action','Show')
 if($live3){$showArgs+=@('-RpcPreparationGatePath',(Join-Path $checks 'preparation-invocation/gate.json'),'-ExpectedRunId',$a.run_id)}
 $show=Start-Owned 'window-show' $shell $showArgs
 if((Finish-Owned $show) -ne 0){throw 'OWNED_WINDOW_SHOW_FAILED'}
 $window=Get-Content (Join-Path $checks 'server-window-show.json') -Raw|ConvertFrom-Json
 if(-not @($window.Windows|Where-Object {$_.Visible -and -not $_.Minimized}).Count){throw 'OBSERVABLE_WINDOW_REQUIRED'}
 $null=Assert-Diagnostics $a
 Assert-OwnedSnapshot (Get-M3LiveSnapshot $server) $receipt $supervisor
 $identityMatched=$true
 if($live3){Assert-Live3Approval $a}
 if((Get-FileHash -LiteralPath $ApprovalPath -Algorithm SHA256).Hash -cne $approvalSha){throw 'APPROVAL_CHANGED_DURING_PREPARATION'}
 foreach($path in $sourceHashes.Keys){if((Get-FileHash -LiteralPath (Join-Path $root $path) -Algorithm SHA256).Hash -cne $sourceHashes[$path]){throw 'EXECUTION_SOURCE_CHANGED'}}
 New-Record (Join-Path $checks 'runtime-dispatch.json') @{run_id=$a.run_id;approval_sha256=$approvalSha.ToLowerInvariant();
  server_pid=$receipt.ServerPid;server_created_utc=$receipt.CreatedAt;host=$hostAddress;port=2000;
  windows_wsl_interface=$hostAddress;wsl_peer=$peer;preparation_gate_pass=$true;window_visible=$true;diagnostics_verified=$true;
  rpc_preparation_world_id=$(if($live3){$gate.Rpc.world_id}else{$null})}
 New-Record (Join-Path $budget 'runtime-attempt.json') @{RunId=$a.run_id;UTC=[DateTimeOffset]::UtcNow.ToString('o');Note='Conservative one runtime entry; failures never automatically rerun'}
 $bootstrap=@'
import json,os,sys
from pathlib import Path
root,approval,output,identity,preparation=sys.argv[1:]
argv=[sys.executable,'-u','-B',str(Path(root)/'scripts/run_m4_scenario.py'),'--execute','--approval',approval,'--output',output,'--preparation-receipt',preparation]
scope=json.loads(Path(approval).read_text(encoding='utf-8-sig')).get('scope')
if scope=='SESSION_IDENTITY_READ_ONLY':argv[4]='--read-only-diagnostic'
record={'pid':os.getpid(),'start_ticks':Path('/proc/self/stat').read_text().split()[21],'argv':argv}
with Path(identity).open('x') as f:json.dump(record,f)
os.chdir(root);os.execv(sys.executable,argv)
'@
 $timer=[Diagnostics.Stopwatch]::StartNew()
 if($live3){
  $runner=Start-Owned 'runtime' 'wsl.exe' @('-d','Ubuntu-22.04','--exec','/bin/bash','--noprofile','--norc',
   (Wsl-Path (Join-Path $root 'scripts/m4_scenario_dds_bootstrap.bash')),
   '--python',$python,'--script',(Wsl-Path (Join-Path $root 'scripts/run_m4_scenario.py')),
   '--project-root',(Wsl-Path $root),'--output',(Wsl-Path $raw),'--approval',(Wsl-Path $ApprovalPath),
   '--entry-session',$a.run_id,'--setup','/opt/ros/humble/setup.bash','--mode','approved-live3')
 }else{
 $runner=Start-Owned 'runtime' 'wsl.exe' @('-d','Ubuntu-22.04','--',$python,'-u','-B','-c',$bootstrap,(Wsl-Path $root),(Wsl-Path $ApprovalPath),(Wsl-Path $raw),(Wsl-Path (Join-Path $checks 'wsl-runner-identity.json')),(Wsl-Path (Join-Path $checks 'runtime-dispatch.json')))
  $timer.Restart()
 }
 $sample=0;$nextSample=0.;$poll=if($live3){50}else{5000}
 while(-not $runner.Process.WaitForExit($poll)){
  if($live3){Grant-Live3Lease $checks $a $approvalSha $timer}
  if($timer.Elapsed.TotalSeconds -ge $nextSample){
   $snapshot=Get-M3LiveSnapshot $server;New-Record (Join-Path $checks ('runtime-os-'+$sample+'.json')) $snapshot;$sample++
   Assert-OwnedSnapshot $snapshot $receipt $supervisor;$nextSample=$timer.Elapsed.TotalSeconds+5.
  }
  if($timer.Elapsed.TotalSeconds -gt 600){throw 'RUNTIME_WALL_TIMEOUT_600'}
 }
 if($live3 -and $timer.Elapsed.TotalSeconds -gt 600){throw 'LIVE3_LATE_RUNTIME_EXIT'}
 $runtimeExit=Finish-Owned $runner
 if($runtimeExit -ne 0){throw ('RUNTIME_EXIT_'+$runtimeExit)}
} catch {$failure=$_.Exception.Message;[Console]::Error.WriteLine($failure)}
finally {
 if($runner -and -not $runner.Process.HasExited){
  try{Signal-OwnedWsl;if(-not $runner.Process.WaitForExit(20000)){throw 'OWNED_RUNNER_DID_NOT_EXIT_AFTER_SIGINT'};$runtimeExit=Finish-Owned $runner}
  catch{$lifecycleErrors+=('RUNNER:'+ $_.Exception.Message)}
 }
 # A late receipt after a preparation failure still belongs to this fresh output.
 if(-not $receipt -and (Test-Path -LiteralPath (Join-Path $server 'server-started.json'))){
  try{$receipt=Get-Content (Join-Path $server 'server-started.json') -Raw|ConvertFrom-Json -DateKind String}
  catch{$lifecycleErrors+=('LATE_RECEIPT:'+ $_.Exception.Message)}
 }
 if($receipt){
  try {
   if(Get-Process -Id $receipt.ServerPid -ErrorAction SilentlyContinue){
    $close=Start-Owned 'window-close' $shell @('-NoProfile','-File',(Join-Path $root 'scripts/m3_pi_window.ps1'),'-ReceiptPath',(Join-Path $server 'server-started.json'),'-OutputDirectory',$checks,'-Action','Close')
    if((Finish-Owned $close) -ne 0){throw 'OWNED_WINDOW_CLOSE_FAILED'}
   }
  } catch {$lifecycleErrors+=('SERVER_CLOSE:'+ $_.Exception.Message)}
 }
 $supervisorExit=$null
 if($supervisorProcess){
  try {if(-not $supervisorProcess.Process.WaitForExit(60000)){throw 'SERVER_SUPERVISOR_EXIT_TIMEOUT'};$supervisorExit=Finish-Owned $supervisorProcess}
  catch{$lifecycleErrors+=('SUPERVISOR:'+ $_.Exception.Message)}
 }
 $os=$null;$serverExit=$null
 try{$release=[Diagnostics.Stopwatch]::StartNew();$os=Get-M3LiveSnapshot $server
  while((@($os.Processes).Count -or @($os.Ports).Count) -and $release.Elapsed.TotalSeconds -lt 60){Start-Sleep -Seconds 2;$os=Get-M3LiveSnapshot $server}
  New-Record (Join-Path $checks 'os-after-close.json') $os
  if(@($os.Processes).Count -or @($os.Ports).Count){throw 'RELATED_PROCESS_OR_PORT_REMAINS'}
  if(Test-Path (Join-Path $server 'server-observation.json')){$serverExit=(Get-Content (Join-Path $server 'server-observation.json') -Raw|ConvertFrom-Json).ExitCode}
 }catch{$lifecycleErrors+=('POSTCHECK:'+ $_.Exception.Message)}
 if($serverExit -ne 0 -or $supervisorExit -ne 0){$lifecycleErrors+=@('SERVER_OR_SUPERVISOR_EXIT_NOT_ZERO')}
 # Diagnostic capture errors remain separate and never replace the primary cause.
 try{Save-StopDiagnostics $sessionStartUTC}
 catch{[Console]::Error.WriteLine('POSTRUN_DIAGNOSTICS_NOT_VERIFIED: '+$_.Exception.Message)}
 New-Record (Join-Path $checks 'lifecycle.json') @{RunId=$a.run_id;Failure=$failure;Errors=$lifecycleErrors;
  RuntimeExitCode=$runtimeExit;SupervisorExitCode=$supervisorExit;ServerExitCode=$serverExit;
  PortsReleased=($null -ne $os -and @($os.Ports).Count -eq 0);ProcessesReleased=($null -ne $os -and @($os.Processes).Count -eq 0);
  OwnedWslExited=($null -eq $runner -or $runner.Process.HasExited);ServerSuccess=($serverExit -eq 0 -and $supervisorExit -eq 0 -and $lifecycleErrors.Count -eq 0);
  FinalPerformanceVerdict='ROOT_MUST_MERGE_INDEPENDENT_EVALUATION';DiagnosticsRestore='SEPARATE_APPROVED_RESTORE_REQUIRED';UTC=[DateTimeOffset]::UtcNow.ToString('o')}
 $entered=$false;$runtimeStatus='NOT_RUN'
 if(Test-Path -LiteralPath (Join-Path $checks 'runtime-consumed.json')){$runtimeStatus='INCOMPLETE_NO_RESULT'}
 if(Test-Path -LiteralPath (Join-Path $raw 'result.json')){
  try{$runtimeResult=Get-Content (Join-Path $raw 'result.json') -Raw|ConvertFrom-Json
   $entered=$runtimeResult.actual_driving -eq 'EXERCISED';$runtimeStatus=$runtimeResult.status
  }catch{$lifecycleErrors+=('RUNTIME_RESULT:'+ $_.Exception.Message)}
 }
 $allErrors=@($lifecycleErrors);if($failure){$allErrors+=@($failure)}
 # Process/port release never proves World restoration. Native abort can bypass
 # Python's finally: preserve a separate external verdict, not a fake raw result.
 $restoreStatus='RESTORE_NOT_VERIFIED';$restoreOk=$false
 $restorePath=Join-Path $raw 'world-restoration.json'
 if(Test-Path -LiteralPath $restorePath){
  try{$restoreReceipt=Get-Content -LiteralPath $restorePath -Raw|ConvertFrom-Json
   if($restoreReceipt.ok -eq $true -and $restoreReceipt.status -ceq 'RESTORE_VERIFIED'){
    $restoreStatus='RESTORE_VERIFIED';$restoreOk=$true
   }
  }catch{$allErrors+=@('RESTORE_RECEIPT:'+ $_.Exception.Message)}
 }
 if(-not $restoreOk -and $null -ne $serverExit -and $serverExit -ne 0){$restoreStatus='RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE'}
 New-Record (Join-Path $checks 'world-restoration-external.json') @{status=$restoreStatus;ok=$restoreOk;
  source='Existing runtime readback receipt only; no supervisor RPC';runtime_status=$runtimeStatus;server_exit_code=$serverExit}
 $expectedStatus=if($readOnlyDiagnostic){'READ_ONLY_DIAGNOSTIC_COMPLETED'}else{'RUNTIME_COMPLETED_PENDING_EXTERNAL_CLEANUP'}
 if($runtimeExit -eq 0 -and $runtimeStatus -cne $expectedStatus){$allErrors+=@('RUNTIME_EXIT_STATUS_MISMATCH')}
 New-Record (Join-Path $checks 'supervisor-result.json') @{run_id=$a.run_id;runner_exit_code=$runtimeExit;server_exit_code=$serverExit;
  server_identity_matched=$identityMatched;forced_termination=$false;normal_run_entered=$entered;runtime_status=$runtimeStatus;
  after=if($null -ne $os){@{processes=@($os.Processes);ports=@($os.Ports)}}else{$null};errors=$allErrors;
  owned_wsl_exited=($null -eq $runner -or $runner.Process.HasExited);supervisor_exit_code=$supervisorExit;
  utc=[DateTimeOffset]::UtcNow.ToString('o')}
}
if($failure -or $allErrors.Count -or $runtimeExit -ne 0){exit 1}
exit 0
