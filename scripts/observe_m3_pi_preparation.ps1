# Observe an already owned server. This script never launches CARLA or calls RPC.
# Production caller: invoke_m3_pi_preparation.ps1 launches this file with pwsh -File.
[CmdletBinding()]
param(
 [ValidateSet('Replay','Live')][string]$Mode='Replay',
 [string]$ReceiptPath, [string]$SupervisorReceiptPath, [string]$BeforePath,
 [string]$OutputDirectory, [string]$TimelinePath, [switch]$ActualAuthorized
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest

function Get-M3TcpStateType {
 # Command metadata only: no Get-NetTCPConnection invocation/network query.
 $type=(Get-Command Get-NetTCPConnection -ErrorAction Stop).Parameters['State'].ParameterType.GetElementType()
 if (-not $type.IsEnum -or $type.FullName -ne 'Microsoft.PowerShell.Cmdletization.GeneratedTypes.NetTCPConnection.State') {
  throw 'TCP_STATE_ENUM_UNVERIFIED'
 }
 return $type
}

function ConvertTo-M3Integer($Value, [long]$Minimum, [long]$Maximum) {
 if ($null -eq $Value -or $Value -is [bool] -or
     ($Value -isnot [string] -and $Value.GetType().Name -notin @('Byte','UInt16','UInt32','UInt64','Int16','Int32','Int64'))) { throw 'INVALID_INTEGER_TYPE' }
 if ([string]$Value -notmatch '^[0-9]+$') { throw 'INVALID_INTEGER_TEXT' }
 $number=[long]::Parse([string]$Value,[Globalization.CultureInfo]::InvariantCulture)
 if ($number -lt $Minimum -or $number -gt $Maximum) { throw 'INTEGER_OUT_OF_RANGE' }
 return $number
}

function ConvertTo-M3TcpState($Value, [type]$EnumType) {
 $record=[ordered]@{RawState=$Value;RawType=if($null -eq $Value){'null'}else{$Value.GetType().FullName};NormalizedState=$null;Recognized=$false}
 if ($null -eq $Value -or $Value -is [bool]) { return [pscustomobject]$record }
 # Explicitly support the verified enum, integer JSON, enum name (case insensitive),
 # and unsigned decimal integer text. Other JSON types and undefined values fail closed.
 if ($Value.GetType() -eq $EnumType) { $text=$Value.ToString() }
 elseif ($Value -is [string]) { $text=$Value }
 elseif ($Value.GetType().Name -in @('Byte','UInt16','UInt32','UInt64','Int16','Int32','Int64')) { $text=[string]$Value }
 else { return [pscustomobject]$record }
 try {
  if ($text -match '^[0-9]+$') {
   $parsed=[Enum]::Parse($EnumType,$text,$true)
  } elseif ($text -iin [Enum]::GetNames($EnumType)) {
   $parsed=[Enum]::Parse($EnumType,$text,$true)
  } else { return [pscustomobject]$record }
  if (-not [Enum]::IsDefined($EnumType,$parsed)) { return [pscustomobject]$record }
  $record.NormalizedState=$parsed.ToString();$record.Recognized=$true
 } catch { return [pscustomobject]$record }
 return [pscustomobject]$record
}

function Read-M3Json([string]$Path) {
 # Preserve saved timestamp strings, including their original offset and precision.
 return Get-Content -LiteralPath $Path -Raw -ErrorAction Stop | ConvertFrom-Json -DateKind String -ErrorAction Stop
}

function Write-M3NewJson([string]$Path,$Value) {
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($Value|ConvertTo-Json -Depth 25))
 $stream=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
 try {$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)} finally {$stream.Dispose()}
}

function Get-M3PreparationAssessment($Snapshot,$Receipt,$Supervisor,$Before,[type]$EnumType,
 $OsCommandSucceeded=$false,[string]$Scope='OFFLINE_SAVED_OS_REPLAY',[switch]$RpcOwnershipCheck) {
 $r=[ordered]@{Status='BLOCKED_PRECHECK';PortStatus='NOT_CONFIRMED';ReadyForRpcProbe=$false;
  RpcStatus='NOT_VERIFIED';Scope=$Scope;OsCommandSucceeded=$OsCommandSucceeded;
  TargetPort=2000;ApprovedServerPid=$null;ExpectedExecutable=$null;ExpectedCreatedUTC=$null;
  ObservedUTC=$null;AgeSeconds=$null;Ports=@();Reasons=@();ObservationIssues=@()}
 try {
  if ($OsCommandSucceeded -isnot [bool] -or -not $OsCommandSucceeded) { throw 'OS_COMMAND_FAILED' }
  $serverPid=ConvertTo-M3Integer $Receipt.ServerPid 1 2147483647
  $supervisorPid=ConvertTo-M3Integer $Supervisor.Pid 1 2147483647
  $r.ApprovedServerPid=$serverPid;$r.ExpectedExecutable=$Receipt.Plan.Executable;$r.ExpectedCreatedUTC=$Receipt.CreatedAt
  if ($r.ExpectedExecutable -isnot [string] -or [string]::IsNullOrWhiteSpace($r.ExpectedExecutable)) { throw 'EXECUTABLE_MISSING' }
  $created=[DateTimeOffset]::Parse($Receipt.CreatedAt);$observed=[DateTimeOffset]::Parse($Snapshot.UTC)
  $r.ObservedUTC=$Snapshot.UTC;$r.AgeSeconds=($observed-$created).TotalSeconds
  foreach($name in @('Processes','Crashes','FatalLogMatches')) {
   if ($Snapshot.PSObject.Properties.Name -notcontains $name -or $null -eq $Snapshot.$name) { throw "SNAPSHOT_FIELD_MISSING_$name" }
  }
  $processes=@($Snapshot.Processes)
  $own=@($processes | Where-Object {(ConvertTo-M3Integer $_.Pid 1 2147483647) -eq $serverPid})
  if ($own.Count -ne 1 -or $own[0].Executable -ne $r.ExpectedExecutable -or
      [Math]::Abs(([DateTimeOffset]::Parse($own[0].CreatedUTC)-$created).TotalSeconds) -gt .01 -or
      (ConvertTo-M3Integer $own[0].ParentPid 1 2147483647) -ne $supervisorPid) { throw 'SERVER_IDENTITY_MISMATCH' }
  if ($processes.Count -ne 1) { throw 'UNEXPECTED_RELATED_PROCESS' }
  # Identity/crash failures must not be hidden by an incomplete socket snapshot.
  if (@($Snapshot.FatalLogMatches).Count) { throw 'FATAL_STARTUP_ERROR' }
  $prior=@($Before.Crashes | ForEach-Object {$_.Path+'|'+$_.LastWriteUTC+'|'+$_.Length})
  if (@($Snapshot.Crashes | Where-Object {($_.Path+'|'+$_.LastWriteUTC+'|'+$_.Length) -notin $prior}).Count) { throw 'NEW_OR_CHANGED_CRASH_EVIDENCE' }
  if ($r.AgeSeconds -lt 0) { throw 'OBSERVATION_BEFORE_CREATION' }
  if ($r.AgeSeconds -ge 300) { throw 'PREPARATION_DEADLINE_300' }
  $rows=@()
  if ($Snapshot.PSObject.Properties.Name -notcontains 'Ports' -or $null -eq $Snapshot.Ports) {
   $r.ObservationIssues+= 'PORTS_NOT_OBSERVED'
  } else { $rows=@($Snapshot.Ports) }
  $ports=@(foreach($p in $rows) {
   $local=$null;$owner=$null;$rawState=$null
   if ($null -ne $p) {
    if ($p.PSObject.Properties.Name -contains 'LocalPort' -and $null -ne $p.LocalPort) { $local=ConvertTo-M3Integer $p.LocalPort 1 65535 }
    if ($p.PSObject.Properties.Name -contains 'OwningProcess' -and $null -ne $p.OwningProcess) { $owner=ConvertTo-M3Integer $p.OwningProcess 0 2147483647 }
    if ($p.PSObject.Properties.Name -contains 'State') { $rawState=$p.State }
   }
   $state=ConvertTo-M3TcpState $rawState $EnumType
   $incomplete=$null -eq $local -or $null -eq $owner -or $owner -eq 0 -or $null -eq $rawState
   [pscustomobject]@{LocalPort=$local;OwningProcess=$owner;RawState=$state.RawState;RawType=$state.RawType;
    NormalizedState=$state.NormalizedState;Recognized=$state.Recognized;Incomplete=$incomplete}
  })
  $r.Ports=$ports
  # Only local server ports indicate occupancy. Remote client ports alone do not.
  $listeners=@($ports | Where-Object {$_.NormalizedState -ceq 'Listen' -and $_.LocalPort -in @(2000,2001,2002)})
  if (@($listeners | Where-Object {$_.OwningProcess -gt 0 -and $_.OwningProcess -ne $serverPid}).Count) { throw 'FOREIGN_LISTENER' }
  if (@($ports | Where-Object {$_.LocalPort -in @(2000,2001,2002) -and $_.OwningProcess -gt 0 -and $_.OwningProcess -ne $serverPid}).Count) { throw 'FOREIGN_PORT_OWNER' }
  if (@($ports | Where-Object {$null -ne $_.RawState -and -not $_.Recognized -and
      (-not $RpcOwnershipCheck -or [string]$_.RawState -ne '0')}).Count) { throw 'UNKNOWN_TCP_STATE' }
  if (@($ports | Where-Object {$_.Incomplete}).Count) { $r.ObservationIssues+= 'INCOMPLETE_PORT_OBSERVATION' }
  $target=@($listeners | Where-Object {$_.LocalPort -eq 2000})
  if ($target.Count -gt 1) { throw 'AMBIGUOUS_TARGET_LISTENER' }
  if ($target.Count -eq 1) {$r.PortStatus='PORT_LISTEN_CONFIRMED'}
  if ($RpcOwnershipCheck) {
   # This is permission to attempt read-only RPC, NOT a Listen/ready assertion.
   # Every reserved endpoint must still have positive, verified ownership.
   if (-not $rows.Count -or @($ports | Where-Object {$null -eq $_.LocalPort -or $null -eq $_.OwningProcess -or $_.OwningProcess -eq 0}).Count) {
    $r.Status='WAITING_FOR_ENDPOINT_OWNERSHIP';return [pscustomobject]$r
   }
   $endpoint=@($rows | Where-Object {$_.LocalPort -eq 2000 -and $_.OwningProcess -eq $serverPid -and
       $_.PSObject.Properties.Name -contains 'LocalAddress' -and $_.LocalAddress -in @('0.0.0.0','172.29.80.1')})
   $r.Status='WAITING_FOR_RPC_OWNERSHIP_WINDOW'
   if($endpoint.Count -gt 0 -and $r.AgeSeconds -ge 240){$r.Status='OWNERSHIP_VERIFIED_RPC_NOT_YET_VERIFIED';$r.ReadyForRpcProbe=$true}
   return [pscustomobject]$r
  }
  # RPC2000 alone is the passive RPC-probe gate. Streaming readiness is checked
  # later by actual sensors; secondary2002 is not a substitute for RPC Listen.
  # Missing data never becomes Listen or PASS, even if another row is listening.
  if ($r.ObservationIssues.Count) { $r.Status='WAITING_FOR_COMPLETE_OBSERVATION';return [pscustomobject]$r }
  $r.Status=if($target.Count -eq 1){'PORT_LISTEN_CONFIRMED'}else{'WAITING_FOR_PORT'}
  if ($target.Count -eq 1 -and $r.AgeSeconds -ge 240) {
   $r.Status='SERVER_PROCESS_READY_FOR_RPC_PROBE';$r.ReadyForRpcProbe=$true
  }
 } catch {$r.Status='BLOCKED_PRECHECK';$r.Reasons=@($_.Exception.Message)}
 return [pscustomobject]$r
}

function Invoke-M3PreparationObservation($Receipt,$Supervisor,$Before,[type]$EnumType,
 [scriptblock]$ReadSnapshot,[scriptblock]$Clock,[scriptblock]$Wait,[scriptblock]$Save,
 [string]$Scope='OFFLINE_SAVED_OS_REPLAY') {
 $history=[Collections.Generic.List[object]]::new();$previous=$null
 try {
  while($true) {
   $age=((& $Clock)-[DateTimeOffset]::Parse($Receipt.CreatedAt)).TotalSeconds
   if ($age -ge 300) {throw 'PREPARATION_DEADLINE_300'}
   $envelope=& $ReadSnapshot
   if ($null -eq $envelope) {throw 'OBSERVATIONS_EXHAUSTED'}
   & $Save ('raw-observation-'+$history.Count+'.json') $envelope
   $stamp=[DateTimeOffset]::Parse($envelope.Snapshot.UTC)
   if ($null -ne $previous -and $stamp -le $previous) {throw 'NONINCREASING_OBSERVATION_TIME'}
   $previous=$stamp
   $r=Get-M3PreparationAssessment $envelope.Snapshot $Receipt $Supervisor $Before $EnumType $envelope.OsCommandSucceeded $Scope
   $history.Add($r)
   & $Save ('observation-'+($history.Count-1)+'.json') $r
   if ($r.Status -eq 'BLOCKED_PRECHECK') {throw ($r.Reasons -join '; ')}
   # A slow OS query must not allow a late transition beyond the original deadline.
   if (((& $Clock)-[DateTimeOffset]::Parse($Receipt.CreatedAt)).TotalSeconds -ge 300) {throw 'PREPARATION_DEADLINE_300'}
   if ($r.ReadyForRpcProbe) {
    $result=[pscustomobject]@{Status=$r.Status;Scope=$Scope;ExitCode=0;RpcStatus='NOT_VERIFIED';Last=$r;ObservationCount=$history.Count}
    & $Save 'passive-ready.json' $result
    return $result
   }
   & $Wait
  }
 } catch {
  $primary=$_
  $result=[pscustomobject]@{Status='BLOCKED_PRECHECK';Scope=$Scope;ExitCode=1;RpcStatus='NOT_VERIFIED';Reason=$primary.Exception.Message;ObservationCount=$history.Count;
   PrimaryError=[pscustomobject]@{Message=$primary.Exception.Message;ErrorId=$primary.FullyQualifiedErrorId;Stack=$primary.ScriptStackTrace}}
  # Emit the original error before attempting storage, so a second failure cannot hide it.
  [Console]::Error.WriteLine('PREPARATION_PRIMARY_ERROR: '+($result.PrimaryError|ConvertTo-Json -Compress))
  try { & $Save 'startup-failure.json' $result }
  catch {
   [Console]::Error.WriteLine('PREPARATION_RECORDING_ERROR: '+$_.Exception.Message)
   throw "PREPARATION_DOUBLE_FAILURE; primary=$($primary.Exception.Message); recording=$($_.Exception.Message)"
  }
  return $result
 }
}

function ConvertTo-M3ProcessRecord($Process) {
 # Diagnostic fields only. A parent relationship never grants execution ownership.
 # Restrict command-line capture to CARLA; unrelated Python arguments are not collected.
 $capture=$Process.Name -like '*Carla*'
 $command=if($capture){$Process.CommandLine}else{$null}
 return @{Pid=$Process.ProcessId;ParentPid=$Process.ParentProcessId;Name=$Process.Name;
  Executable=$Process.ExecutablePath;CreatedUTC=$Process.CreationDate.ToUniversalTime().ToString('o');
  ExecutableStatus=if([string]::IsNullOrEmpty($Process.ExecutablePath)){'NOT_RETURNED_BY_CIM'}else{'RECORDED'};
  CommandLine=$command;CommandLineStatus=if(-not $capture){'NOT_CAPTURED_OUTSIDE_CARLA'}elseif([string]::IsNullOrEmpty($command)){'NOT_RETURNED_BY_CIM'}else{'RECORDED'}}
}

function Get-M3LiveSnapshot([string]$ServerDirectory) {
 # Same read-only OS commands/error policy/fatal patterns as the historical helper.
 $processes=@(Get-CimInstance Win32_Process -Filter "Name LIKE '%Carla%' OR Name LIKE 'python%' OR Name LIKE 'CrashReport%'" -ErrorAction Stop | ForEach-Object {
  ConvertTo-M3ProcessRecord $_
 })
 $ports=@(Get-NetTCPConnection -ErrorAction Stop | Where-Object {$_.LocalPort -in @(2000,2001,2002) -or $_.RemotePort -in @(2000,2001,2002)} | Select-Object LocalAddress,LocalPort,RemoteAddress,RemotePort,State,OwningProcess)
 $crashes=@(foreach($dir in @((Join-Path $env:LOCALAPPDATA 'CarlaUE4/Saved/Crashes'),'D:/CARLA/0.9.16/CarlaUE4/Saved/Crashes')) {
  if(Test-Path -LiteralPath $dir){Get-ChildItem -LiteralPath $dir -Recurse -File -ErrorAction Stop | ForEach-Object {@{Path=$_.FullName;Length=$_.Length;LastWriteUTC=$_.LastWriteTimeUtc.ToString('o')}}}
 })
 $errors=@();foreach($name in @('stdout.log','stderr.log','Unreal.log')) {
  $path=Join-Path $ServerDirectory $name
  if(Test-Path -LiteralPath $path){$errors+=@(Select-String -LiteralPath $path -ErrorAction Stop -Pattern 'Fatal error:|LowLevelFatalError|GPU crashed|D3D device being lost|DXGI_ERROR_DEVICE_REMOVED|Unhandled Exception|LogWindows: Error:' | ForEach-Object {$_.Line})}
 }
 return [pscustomobject]@{UTC=[DateTimeOffset]::UtcNow.ToString('o');Processes=$processes;Ports=$ports;Crashes=$crashes;FatalLogMatches=$errors}
}

if ($MyInvocation.InvocationName -ne '.') {
 try {
  if ($Mode -eq 'Live' -and -not $ActualAuthorized) {throw 'LIVE_OBSERVATION_NOT_AUTHORIZED'}
  foreach($value in @($ReceiptPath,$SupervisorReceiptPath,$BeforePath,$OutputDirectory)) {if([string]::IsNullOrWhiteSpace($value)){throw 'MISSING_REQUIRED_PATH'}}
  if(Test-Path -LiteralPath $OutputDirectory){throw 'OUTPUT_ALREADY_EXISTS'}
  $receipt=Read-M3Json $ReceiptPath;$supervisor=Read-M3Json $SupervisorReceiptPath;$before=Read-M3Json $BeforePath
  $enum=Get-M3TcpStateType
  New-Item -ItemType Directory -Path $OutputDirectory -ErrorAction Stop | Out-Null
  $save={param($name,$value) Write-M3NewJson (Join-Path $OutputDirectory $name) $value}.GetNewClosure()
  if ($Mode -eq 'Replay') {
   if ([string]::IsNullOrWhiteSpace($TimelinePath)) {throw 'REPLAY_TIMELINE_REQUIRED'}
   $saved=@(Get-Content -LiteralPath $TimelinePath -ErrorAction Stop | ForEach-Object {$_|ConvertFrom-Json -DateKind String -ErrorAction Stop})
   # Preserve full lifecycle input separately; preparation loop starts after receipt.
   $queue=[Collections.Generic.Queue[object]]::new()
   foreach($s in $saved){if($s.Phase -match '^startup-[0-9]+$'){$queue.Enqueue($s)}}
   $state=@{Clock=[DateTimeOffset]::Parse($receipt.CreatedAt)}
   $read={
    if(-not $queue.Count){return $null};$s=$queue.Dequeue();$state.Clock=[DateTimeOffset]::Parse($s.UTC)
    # Legacy records were emitted only after all ErrorAction Stop OS reads succeeded.
    # Honor an explicit success/failure field when a newer producer supplies one.
    $ok=if($s.PSObject.Properties.Name -contains 'OsCommandSucceeded'){$s.OsCommandSucceeded}else{$true}
    [pscustomobject]@{Snapshot=$s;OsCommandSucceeded=$ok}
   }.GetNewClosure()
   $clock={return $state.Clock}.GetNewClosure();$wait={};$scope='OFFLINE_SAVED_OS_REPLAY'
  } else {
   $serverDirectory=Split-Path -Parent $ReceiptPath
   $read={$s=Get-M3LiveSnapshot $serverDirectory;[pscustomobject]@{Snapshot=$s;OsCommandSucceeded=$true}}.GetNewClosure()
   $clock={[DateTimeOffset]::UtcNow};$wait={Start-Sleep -Seconds 20};$scope='LIVE_OS_OBSERVATION_ONLY'
  }
  $result=Invoke-M3PreparationObservation $receipt $supervisor $before $enum $read $clock $wait $save $scope
  $result|ConvertTo-Json -Depth 25
  exit $result.ExitCode
 } catch {Write-Error -ErrorAction Continue $_;exit 1}
}
