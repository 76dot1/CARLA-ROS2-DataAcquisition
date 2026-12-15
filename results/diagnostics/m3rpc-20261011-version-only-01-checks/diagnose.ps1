$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$server=Join-Path (Split-Path $PSScriptRoot) 'm3rpc-20261011-version-only-01-server'
$python='D:/CARLA/client-check/Scripts/python.exe'
$shell=(Get-Command pwsh -ErrorAction Stop).Source
$expectedExe='D:\CARLA\0.9.16\CarlaUE4\Binaries\Win64\CarlaUE4-Win64-Shipping.exe'
$crashRoots=@((Join-Path $env:LOCALAPPDATA 'CarlaUE4/Saved/Crashes'),'D:/CARLA/0.9.16/CarlaUE4/Saved/Crashes')
function Save-New($name,$data) {
  $path=Join-Path $PSScriptRoot $name
  $json=$data | ConvertTo-Json -Depth 16
  $stream=[IO.File]::Open($path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
  try { $bytes=[Text.UTF8Encoding]::new($false).GetBytes($json);$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true) } finally {$stream.Dispose()}
}
function Snapshot($phase) {
  $procs=@(Get-CimInstance Win32_Process -Filter "Name LIKE '%Carla%' OR Name LIKE 'python%' OR Name LIKE 'CrashReport%'" -ErrorAction Stop | ForEach-Object {
    $owner=Invoke-CimMethod -InputObject $_ -MethodName GetOwner -ErrorAction Stop
    @{Pid=$_.ProcessId;ParentPid=$_.ParentProcessId;Name=$_.Name;Executable=$_.ExecutablePath;CreatedUTC=$_.CreationDate.ToUniversalTime().ToString('o');CommandLine=$_.CommandLine;Owner=($owner.Domain+'\'+$owner.User);OwnerQueryReturn=$owner.ReturnValue;SessionId=$_.SessionId}
  })
  $ports=@(Get-NetTCPConnection -ErrorAction Stop | Where-Object {$_.LocalPort -in @(2000,2001,2002) -or $_.RemotePort -in @(2000,2001,2002)} | Select-Object LocalAddress,LocalPort,RemoteAddress,RemotePort,State,OwningProcess)
  $crashes=@(foreach($dir in $crashRoots) { if(Test-Path -LiteralPath $dir) {Get-ChildItem -LiteralPath $dir -Recurse -File -ErrorAction Stop | ForEach-Object { @{Path=$_.FullName;Length=$_.Length;LastWriteUTC=$_.LastWriteTimeUtc.ToString('o')} }}})
  $errors=@()
  foreach($name in @('stdout.log','stderr.log','Unreal.log')) {
    $path=Join-Path $server $name
    if(Test-Path -LiteralPath $path) {$errors+=@(Select-String -LiteralPath $path -Pattern 'Fatal error:|LowLevelFatalError|GPU crashed|D3D device being lost|DXGI_ERROR_DEVICE_REMOVED|Unhandled Exception|LogWindows: Error:' | ForEach-Object {$_.Line})}
  }
  $data=@{UTC=[DateTimeOffset]::UtcNow.ToString('o');Phase=$phase;Processes=$procs;Ports=$ports;Crashes=$crashes;FatalLogMatches=$errors}
  $data | ConvertTo-Json -Depth 10 -Compress | Add-Content (Join-Path $PSScriptRoot 'os-timeline.jsonl') -Encoding utf8
  return $data
}
function Owned($snap,$receipt,$supervisorPid) {
  $items=@($snap.Processes | Where-Object {$_.Pid -eq $receipt.ServerPid})
  if($items.Count -ne 1) {throw 'Owned server absent'}
  $item=$items[0]
  if($item.Executable -ne $expectedExe -or [Math]::Abs(([DateTimeOffset]$item.CreatedUTC-[DateTimeOffset]$receipt.CreatedAt).TotalSeconds) -gt 0.01 -or $item.ParentPid -ne $supervisorPid -or $item.Owner -ne [Security.Principal.WindowsIdentity]::GetCurrent().Name) {throw 'Server identity/launcher/owner mismatch'}
  if(@($snap.Ports | Where-Object {$_.LocalPort -in @(2000,2001,2002) -and $_.State -eq 'Listen' -and $_.OwningProcess -ne $receipt.ServerPid}).Count) {throw 'Foreign listener'}
  return $item
}
$sup=$null;$clientProc=$null;$receipt=$null;$serverAttempts=0;$shown=$false;$rpcLaunched=$false;$closeAttempts=0
$diagnosis='BLOCKED_PRECHECK';$lifecycle='NOT_STARTED';$failure=$null;$rpcExit=$null;$supExit=$null
try {
  Save-New 'diagnostic-attempt.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Pid=$PID;User=[Security.Principal.WindowsIdentity]::GetCurrent().Name;ExecutionContext='require_escalated Windows host';ServerMax=1;ClientMax=1;RPCMax=1;Host='127.0.0.1';Port=2000;Timeout=30;Wait=240;Deadline=300;CaptureLogs=$true}
  if(Test-Path -LiteralPath $server) {throw 'Server output already exists'}
  $pre=Snapshot 'before-server';Save-New 'os-precheck.json' $pre
  if($pre.Processes.Count -or $pre.Ports.Count) {throw 'Existing CARLA/Python/CrashReport process or related port'}
  $plan=(& (Join-Path $root 'scripts/start_m1_town02.ps1') -Mode PlanOnly -Renderer Default | Out-String | ConvertFrom-Json)
  Save-New 'launcher-preflight.json' $plan
  if(-not $plan.CanStart) {throw 'Canonical launcher preflight blocked'}
  & $python -B -X utf8 (Join-Path $PSScriptRoot 'rpc_once.py') preflight 1> (Join-Path $PSScriptRoot 'python-preflight.stdout.log') 2> (Join-Path $PSScriptRoot 'python-preflight.stderr.log')
  if($LASTEXITCODE -ne 0) {throw 'Local Python/CARLA environment blocked'}
  $baselineCrashes=@($pre.Crashes | ForEach-Object {$_.Path+'|'+$_.LastWriteUTC+'|'+$_.Length})
  Save-New 'server-start-intent.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Launcher='scripts/start_m1_town02.ps1';Supervisor='supervisor.ps1';ServerOutput=$server;MaximumAttempts=1}
  $serverAttempts=1
  $sup=Start-Process -FilePath $shell -ArgumentList @('-NoProfile','-File',('"'+(Join-Path $PSScriptRoot 'supervisor.ps1')+'"')) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $PSScriptRoot 'supervisor.stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'supervisor.stderr.log')
  Save-New 'supervisor-start.json' @{Pid=$sup.Id;CreatedUTC=$sup.StartTime.ToUniversalTime().ToString('o');Executable=$shell;Script=(Join-Path $PSScriptRoot 'supervisor.ps1');User=[Security.Principal.WindowsIdentity]::GetCurrent().Name}
  $receiptDeadline=[DateTimeOffset]::UtcNow.AddSeconds(30)
  while(-not (Test-Path (Join-Path $server 'server-started.json'))) {if($sup.HasExited -or [DateTimeOffset]::UtcNow -gt $receiptDeadline){throw 'Server creation receipt unavailable'};Start-Sleep -Seconds 1}
  $receipt=Get-Content (Join-Path $server 'server-started.json') -Raw | ConvertFrom-Json
  $lifecycle='RUNNING';$lastProgress=-30
  Write-Host "Owned server started PID=$($receipt.ServerPid); observing without RPC."
  while($true) {
    $age=([DateTimeOffset]::UtcNow-[DateTimeOffset]$receipt.CreatedAt).TotalSeconds
    if($age -ge 300) {throw 'Preparation deadline 300 seconds reached; RPC skipped'}
    $snap=Snapshot 'startup'
    $item=Owned $snap $receipt $sup.Id
    if($snap.FatalLogMatches.Count) {throw 'Fatal or rendering error in startup logs'}
    $newCrashes=@($snap.Crashes | Where-Object {($_.Path+'|'+$_.LastWriteUTC+'|'+$_.Length) -notin $baselineCrashes})
    if($newCrashes.Count) {throw 'New or changed CrashContext evidence'}
    $listeners=@($snap.Ports | Where-Object {$_.LocalPort -eq 2000 -and $_.State -eq 'Listen' -and $_.OwningProcess -eq $receipt.ServerPid})
    if($listeners.Count -eq 1 -and $age -ge 20 -and -not $shown) {
      & (Join-Path $PSScriptRoot 'owned_window.ps1') -Action Show | Out-Null
      $window=Get-Content (Join-Path $PSScriptRoot 'server-window-show.json') -Raw | ConvertFrom-Json
      if(-not $window.Windows[0].Visible -or $window.Windows[0].Minimized) {throw 'Owned window not visible'}
      $shown=$true
    }
    if($age-$lastProgress -ge 30) {Write-Host "Passive observation: age=$([Math]::Round($age,1))s owned2000=$($listeners.Count) fatal=$($snap.FatalLogMatches.Count)";$lastProgress=$age}
    if($age -ge 240 -and $listeners.Count -eq 1 -and $shown) {Save-New 'os-before-rpc.json' $snap;break}
    Start-Sleep -Seconds 5
  }
  $rpcLaunched=$true
  $clientProc=Start-Process -FilePath $python -ArgumentList @('-B','-X','utf8',('"'+(Join-Path $PSScriptRoot 'rpc_once.py')+'"'),'request-once') -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $PSScriptRoot 'rpc.stdout.log') -RedirectStandardError (Join-Path $PSScriptRoot 'rpc.stderr.log')
  Save-New 'client-process-start.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Pid=$clientProc.Id;CreatedUTC=$clientProc.StartTime.ToUniversalTime().ToString('o');Executable=$python;Arguments=@('-B','-X','utf8','rpc_once.py','request-once')}
  if($clientProc.WaitForExit(45000)) {$clientProc.WaitForExit();$rpcExit=$clientProc.ExitCode} else {$diagnosis='RPC_EXCEPTION_OR_INDETERMINATE';$failure='Client supervisor deadline 45 seconds; no forced termination'}
  Save-New 'client-process-observation.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Pid=$clientProc.Id;HasExited=$clientProc.HasExited;ExitCode=$rpcExit}
  if(Test-Path (Join-Path $PSScriptRoot 'rpc-result.json')) {$rpc=Get-Content (Join-Path $PSScriptRoot 'rpc-result.json') -Raw | ConvertFrom-Json;$diagnosis=$rpc.status} else {$diagnosis='RPC_EXCEPTION_OR_INDETERMINATE'}
  Save-New 'os-after-rpc.json' (Snapshot 'after-rpc')
  Write-Host "Single request observation=$diagnosis; proceeding to owned normal shutdown."
} catch {
  $failure=$_ | Out-String
  Save-New 'diagnostic-exception.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Detail=$failure;RPCProcessLaunched=$rpcLaunched}
  if($rpcLaunched) {$diagnosis='RPC_EXCEPTION_OR_INDETERMINATE'}
  Write-Host "Diagnostic stopped: $($_.Exception.Message)"
} finally {
  if($null -ne $sup) {
    try {
      if($null -eq $receipt -and (Test-Path (Join-Path $server 'server-started.json'))) {$receipt=Get-Content (Join-Path $server 'server-started.json') -Raw | ConvertFrom-Json}
      if($null -eq $receipt) {throw 'Cannot establish server ownership for shutdown'}
      $closing=Snapshot 'before-close';Save-New 'os-before-close.json' $closing
      $present=@($closing.Processes | Where-Object {$_.Pid -eq $receipt.ServerPid})
      if($present.Count) {
        $null=Owned $closing $receipt $sup.Id
        $closeAttempts=1
        & (Join-Path $PSScriptRoot 'owned_window.ps1') -Action Close | Out-Null
      }
      $deadline=[DateTimeOffset]::UtcNow.AddSeconds(60)
      do {$sup.Refresh();if($sup.HasExited){break};Start-Sleep -Seconds 2} while([DateTimeOffset]::UtcNow -lt $deadline)
      if($sup.HasExited){$sup.WaitForExit();$supExit=$sup.ExitCode}
      $after=Snapshot 'after-close';Save-New 'os-after-close.json' $after
      $observationPath=Join-Path $server 'server-observation.json'
      if(-not (Test-Path $observationPath)) {throw 'Server supervisor observation missing'}
      $observation=Get-Content $observationPath -Raw | ConvertFrom-Json
      $superReceipt=Get-Content (Join-Path $PSScriptRoot 'supervisor-exit.json') -Raw | ConvertFrom-Json
      if($observation.State -ne 'EXIT_OBSERVED' -or $null -eq $observation.ExitCode -or $observation.ExitCode -ne 0 -or -not $sup.HasExited -or $superReceipt.SupervisorExitCode -ne 0 -or $after.Processes.Count -or $after.Ports.Count) {throw 'Server exit/remaining process/port verification failed'}
      $lifecycle='SERVER_EXIT_PASS'
    } catch {
      $lifecycle='SERVER_EXIT_FAILURE'
      Save-New 'shutdown-exception.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Detail=($_ | Out-String)}
    }
  }
  Save-New 'diagnostic-result.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');RPCDiagnosis=$diagnosis;Lifecycle=$lifecycle;ServerStartAttempts=$serverAttempts;RPCProcessLaunched=$rpcLaunched;ClientProcessExitCode=$rpcExit;SupervisorProcessExitCode=$supExit;WM_CLOSEAttempts=$closeAttempts;Failure=$failure;Spawn=0;Tick=0;Actual=0;AutomaticRetry=0}
  Write-Host "FINAL RPC=$diagnosis lifecycle=$lifecycle serverAttempts=$serverAttempts WM_CLOSE=$closeAttempts"
}
