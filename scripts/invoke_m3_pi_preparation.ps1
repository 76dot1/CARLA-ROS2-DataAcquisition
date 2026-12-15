# Single pilot preparation boundary. No server start, RPC, runner or retry here.
[CmdletBinding()]
param(
 [Parameter(Mandatory)][string]$PowerShellExecutable,
 [ValidateSet('Replay','Live')][string]$Mode='Replay',
 [Parameter(Mandatory)][string]$ReceiptPath,
 [Parameter(Mandatory)][string]$SupervisorReceiptPath,
 [Parameter(Mandatory)][string]$BeforePath,
 [Parameter(Mandatory)][string]$OutputDirectory,
 [string]$TimelinePath,
 [string]$RpcReadinessRunId,
 [switch]$ActualAuthorized
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$exitCode=1;$gate=$null;$childExit=$null;$invocationDirectory=$null
try {
 if($Mode -eq 'Live' -and -not $ActualAuthorized){throw 'LIVE_OBSERVATION_NOT_AUTHORIZED'}
 $root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
 $observer=Join-Path $PSScriptRoot 'observe_m3_pi_preparation.ps1'
 # Resolve caller paths before selecting the child's fixed working directory.
 $output=[IO.Path]::GetFullPath($OutputDirectory)
 if(Test-Path -LiteralPath $output){throw 'OUTPUT_ALREADY_EXISTS'}
 foreach($path in @($PowerShellExecutable,$observer,$ReceiptPath,$SupervisorReceiptPath,$BeforePath)) {
  if(-not (Test-Path -LiteralPath $path -PathType Leaf)){throw ('REQUIRED_FILE_MISSING: '+$path)}
 }
 $shell=(Resolve-Path -LiteralPath $PowerShellExecutable).Path
 if([IO.Path]::GetFileName($shell) -ine 'pwsh.exe'){throw 'EXPECTED_PWSH_EXECUTABLE'}
 $receipt=(Resolve-Path -LiteralPath $ReceiptPath).Path
 $supervisor=(Resolve-Path -LiteralPath $SupervisorReceiptPath).Path
 $before=(Resolve-Path -LiteralPath $BeforePath).Path
 if($RpcReadinessRunId){
  if($Mode -cne 'Live' -or -not $ActualAuthorized){throw 'RPC_REQUIRES_AUTHORIZED_LIVE_CALLER'}
  . $observer
  . (Join-Path $PSScriptRoot 'm4_rpc_preparation.ps1')
  New-Item -ItemType Directory -Path $output -ErrorAction Stop | Out-Null
  $owned=Read-M3Json $receipt;$parent=Read-M3Json $supervisor;$initial=Read-M3Json $before
  $serverFolder=Split-Path -Parent $receipt
  $read={Get-M3LiveSnapshot $serverFolder}.GetNewClosure()
  $save={param($name,$value) Write-M3NewJson (Join-Path $output $name) $value}.GetNewClosure()
  $probe={Invoke-M4ReadOnlyRpcChild $RpcReadinessRunId $root}.GetNewClosure()
  $result=Invoke-M4RpcPreparation $owned $parent $initial (Get-M3TcpStateType) $RpcReadinessRunId $read {[DateTimeOffset]::UtcNow} {Start-Sleep -Seconds 2} $save $probe
  $result|ConvertTo-Json -Depth 25
  exit $result.ExitCode
 }
 $arguments=@('-NoProfile','-File',$observer,'-Mode',$Mode,'-ReceiptPath',$receipt,
  '-SupervisorReceiptPath',$supervisor,'-BeforePath',$before,'-OutputDirectory',(Join-Path $output 'preparation'))
 if($Mode -eq 'Replay') {
  if(-not $TimelinePath -or -not (Test-Path -LiteralPath $TimelinePath -PathType Leaf)){throw 'REPLAY_TIMELINE_REQUIRED'}
  $arguments+=@('-TimelinePath',(Resolve-Path -LiteralPath $TimelinePath).Path)
 }
 if($ActualAuthorized){$arguments+='-ActualAuthorized'}
 New-Item -ItemType Directory -Path $output -ErrorAction Stop | Out-Null
 $invocationDirectory=$output
 $info=[Diagnostics.ProcessStartInfo]::new()
 $info.FileName=$shell;$info.WorkingDirectory=$root;$info.UseShellExecute=$false;$info.CreateNoWindow=$true
 $info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($argument in $arguments){$info.ArgumentList.Add($argument)}
 $record=[ordered]@{Executable=$shell;Arguments=$arguments;WorkingDirectory=$root;CallerWorkingDirectory=$PWD.Path;
  CallerPid=$PID;CallerPowerShellVersion=$PSVersionTable.PSVersion.ToString();CallerScript=$PSCommandPath;
  CallerSha256=(Get-FileHash -LiteralPath $PSCommandPath -Algorithm SHA256).Hash.ToLower();
  ObserverSha256=(Get-FileHash -LiteralPath $observer -Algorithm SHA256).Hash.ToLower();
  Stdout=(Join-Path $output 'observer.stdout.log');Stderr=(Join-Path $output 'observer.stderr.log');
  ResultPath=(Join-Path $output 'preparation/passive-ready.json');Mode=$Mode;AutomaticRetries=0}
 # Output directory is exclusively new; these files cannot replace older evidence.
 $record|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $output 'invocation.json') -Encoding utf8
 $process=[Diagnostics.Process]::new();$process.StartInfo=$info
 if(-not $process.Start()){throw 'POWERSHELL_START_FAILED'}
 $stdout=$process.StandardOutput.ReadToEndAsync();$stderr=$process.StandardError.ReadToEndAsync()
 $process.WaitForExit();$childExit=$process.ExitCode
 [IO.File]::WriteAllText($record.Stdout,$stdout.GetAwaiter().GetResult(),[Text.UTF8Encoding]::new($false))
 [IO.File]::WriteAllText($record.Stderr,$stderr.GetAwaiter().GetResult(),[Text.UTF8Encoding]::new($false))
 @{Pid=$process.Id;ExitCode=$childExit;Exited=$process.HasExited}|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $output 'observer-exit.json') -Encoding utf8
 $process.Dispose()
 if($childExit -ne 0){$exitCode=$childExit;throw "OBSERVER_EXIT_$childExit"}
 if(-not (Test-Path -LiteralPath $record.ResultPath -PathType Leaf)){throw 'PREPARATION_RESULT_MISSING'}
 $result=Get-Content -LiteralPath $record.ResultPath -Raw|ConvertFrom-Json -DateKind String
 $expectedScope=if($Mode -eq 'Replay'){'OFFLINE_SAVED_OS_REPLAY'}else{'LIVE_OS_OBSERVATION_ONLY'}
 $owned=Get-Content -LiteralPath $receipt -Raw|ConvertFrom-Json -DateKind String
 if($result.ExitCode -isnot [long] -or $result.ExitCode -ne 0 -or
    $result.Status -cne 'SERVER_PROCESS_READY_FOR_RPC_PROBE' -or $result.Scope -cne $expectedScope -or
    $result.RpcStatus -cne 'NOT_VERIFIED' -or $result.Last.ReadyForRpcProbe -isnot [bool] -or
    -not $result.Last.ReadyForRpcProbe -or $result.Last.PortStatus -cne 'PORT_LISTEN_CONFIRMED' -or
    $result.Last.TargetPort -ne 2000 -or $result.Last.ApprovedServerPid -ne $owned.ServerPid -or
    $result.Last.ExpectedExecutable -ne $owned.Plan.Executable -or $result.Last.ExpectedCreatedUTC -ne $owned.CreatedAt -or
    $result.Last.AgeSeconds -isnot [ValueType] -or -not [double]::IsFinite([double]$result.Last.AgeSeconds) -or
    $result.Last.AgeSeconds -lt 240 -or $result.Last.AgeSeconds -ge 300){throw 'PREPARATION_RESULT_INVALID'}
 $gate=[ordered]@{Status='PREPARATION_GATE_PASS';AllowRpcProbe=$true;RpcStatus='NOT_VERIFIED';Scope=$expectedScope;
  ObserverExitCode=$childExit;ExitCode=0;ResultPath=$record.ResultPath;Last=$result.Last}
 $exitCode=0
} catch {
 $gate=[ordered]@{Status='BLOCKED_PRECHECK';AllowRpcProbe=$false;RpcStatus='NOT_VERIFIED';Scope='PREPARATION_CALLER';
  ObserverExitCode=$childExit;ExitCode=$exitCode;Error=$_.Exception.Message;ErrorStack=$_.ScriptStackTrace}
 [Console]::Error.WriteLine('PREPARATION_CALLER_ERROR: '+$_.Exception.Message)
}
try {
 if($invocationDirectory){$gate|ConvertTo-Json -Depth 25|Set-Content -LiteralPath (Join-Path $invocationDirectory 'gate.json') -Encoding utf8}
 $gate|ConvertTo-Json -Depth 25
} catch {
 [Console]::Error.WriteLine('PREPARATION_GATE_STORAGE_ERROR: '+$_.Exception.Message)
 exit 1
}
exit $exitCode
