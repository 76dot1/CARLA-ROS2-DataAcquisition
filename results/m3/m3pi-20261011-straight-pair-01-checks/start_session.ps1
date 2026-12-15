param([ValidateSet('baseline','candidate')][string]$Policy)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$checks=Join-Path $root "results/m3/m3pi-20261011-straight-$Policy-01-checks"
$server=Join-Path $root "results/m3/m3pi-20261011-straight-$Policy-01-server"
function Save-New($name,$data){$path=Join-Path $checks $name;$s=[IO.File]::Open($path,[IO.FileMode]::CreateNew);try{$b=[Text.UTF8Encoding]::new($false).GetBytes(($data|ConvertTo-Json -Depth 15));$s.Write($b,0,$b.Length)}finally{$s.Dispose()}}
if(-not (Test-Path (Join-Path $PSScriptRoot 'user-ready-before-server.json'))){throw 'User readiness missing'}
if($Policy -eq 'candidate'){$gate=Get-Content (Join-Path $PSScriptRoot 'baseline-gate.json') -Raw|ConvertFrom-Json;if($gate.status -ne 'BASELINE_VALID_FOR_COMPARISON'){throw 'Baseline gate not passed'}}
if(Test-Path -LiteralPath $server){throw 'Server path exists; no retry'}
& (Join-Path $PSScriptRoot 'os_check.ps1') -Policy $Policy -Phase before-launch | Out-Null
$pre=Get-Content (Join-Path $checks 'os-before-launch.json') -Raw|ConvertFrom-Json
if(@($pre.Processes).Count -or @($pre.Ports).Count){throw 'Existing process/port'}
Save-New 'server-start-intent.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Policy=$Policy;MaximumAttempts=1;ExecutionContext='require_escalated Windows host';Renderer='Default';CaptureLogs=$true}
$shell=(Get-Command pwsh -ErrorAction Stop).Source
$sup=Start-Process -FilePath $shell -ArgumentList @('-NoProfile','-File',('"'+(Join-Path $PSScriptRoot 'supervisor.ps1')+'"'),'-Policy',$Policy) -WorkingDirectory $root -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $checks 'supervisor.stdout.log') -RedirectStandardError (Join-Path $checks 'supervisor.stderr.log')
Save-New 'supervisor-start.json' @{Pid=$sup.Id;CreatedUTC=$sup.StartTime.ToUniversalTime().ToString('o');Executable=$shell}
try {
 $deadline=[DateTimeOffset]::UtcNow.AddSeconds(30)
 while(-not (Test-Path (Join-Path $server 'server-started.json'))){if($sup.HasExited -or [DateTimeOffset]::UtcNow -gt $deadline){throw 'Server creation receipt unavailable'};Start-Sleep -Seconds 1}
 $receipt=Get-Content (Join-Path $server 'server-started.json') -Raw|ConvertFrom-Json
 Write-Host "Owned server PID=$($receipt.ServerPid); passive observation, no RPC."
 $index=0;$priorCrashes=@($pre.Crashes|ForEach-Object {$_.Path+'|'+$_.LastWriteUTC+'|'+$_.Length})
 while($true){
  $age=([DateTimeOffset]::UtcNow-[DateTimeOffset]$receipt.CreatedAt).TotalSeconds
  if($age -ge 300){throw 'Preparation limit 300 seconds; no RPC'}
  $phase='startup-'+$index;$index++
  & (Join-Path $PSScriptRoot 'os_check.ps1') -Policy $Policy -Phase $phase | Out-Null
  $snap=Get-Content (Join-Path $checks "os-$phase.json") -Raw|ConvertFrom-Json
  $own=@($snap.Processes|Where-Object {$_.Pid -eq $receipt.ServerPid})
  if($own.Count -ne 1 -or $own[0].Executable -ne $receipt.Plan.Executable -or [Math]::Abs(([DateTimeOffset]$own[0].CreatedUTC-[DateTimeOffset]$receipt.CreatedAt).TotalSeconds) -gt .01 -or $own[0].ParentPid -ne $sup.Id){throw 'Server identity mismatch'}
  if(@($snap.Processes|Where-Object {$_.Pid -ne $receipt.ServerPid}).Count){throw 'Unexpected related process'}
  if(@($snap.FatalLogMatches).Count){throw 'Fatal startup error'}
  if(@($snap.Crashes|Where-Object {($_.Path+'|'+$_.LastWriteUTC+'|'+$_.Length) -notin $priorCrashes}).Count){throw 'New/changed crash evidence'}
  $listeners=@($snap.Ports|Where-Object {$_.State -eq 'Listen' -and $_.LocalPort -in @(2000,2001,2002)})
  if(@($listeners|Where-Object {$_.OwningProcess -ne $receipt.ServerPid}).Count){throw 'Foreign listener'}
  $ready=@($listeners|Where-Object {$_.LocalPort -eq 2000}).Count -eq 1
  Write-Host "Passive startup age=$([math]::Round($age,1))s listener=$ready fatal=0"
  if($age -ge 240 -and $ready){Save-New 'passive-ready.json' @{Status='PASS_PASSIVE_ONLY';UTC=[DateTimeOffset]::UtcNow.ToString('o');ServerPid=$receipt.ServerPid;CreatedAt=$receipt.CreatedAt;AgeSeconds=$age;LastSnapshot=$phase;RPC=0};break}
  Start-Sleep -Seconds 20
 }
} catch {Save-New 'startup-failure.json' @{Status='BLOCKED_PRECHECK';Detail=($_|Out-String);ForceTermination=0;AutomaticRetry=0};throw}
