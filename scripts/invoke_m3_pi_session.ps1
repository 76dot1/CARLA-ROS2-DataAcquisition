# Staged wiring for one approved PI session. No controller logic or automatic retry.
[CmdletBinding()]
param([Parameter(Mandatory)][ValidateSet('Prepare','Supervise','Show','Run','Close')][string]$Action,
      [Parameter(Mandatory)][string]$SessionPath)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest

function Read-PIContext([string]$Path) {
 $s=Get-Content -LiteralPath $Path -Raw | ConvertFrom-Json -DateKind String
 $root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
 $lane=$s.Scope -ceq 'AUTHORIZED_LANE_RADAR_STATIC'
 $identityOk=if($lane){$s.RunId -cmatch '^m3lane-[a-z0-9-]+$' -and $s.Policy -ceq 'lane_radar_static'}else{
  $s.RunId -cmatch '^m3pi-[a-z0-9-]+$' -and $s.Policy -in @('baseline','candidate','candidate2','candidate3','candidate4')}
 if($s.Scope -cnotin @('AUTHORIZED_PI_PILOT','AUTHORIZED_LANE_RADAR_STATIC') -or $s.Root -ne $root -or
    $s.UserReady -isnot [bool] -or -not $s.UserReady -or -not $identityOk){throw 'SESSION_SCOPE'}
 foreach($pair in @(@('Checks','-checks'),@('Server','-server'),@('Raw',''))) {
  $expected=Join-Path $root ('results/m3/'+$s.RunId+$pair[1])
  if([IO.Path]::GetFullPath($s.($pair[0])) -ne [IO.Path]::GetFullPath($expected)){throw 'SESSION_PATH_MISMATCH'}
 }
 if((Split-Path $s.SourceManifest) -ne (Split-Path ([IO.Path]::GetFullPath($Path)))){throw 'MANIFEST_DIRECTORY'}
 return $s
}

function Write-PINew([string]$Path,$Value) {
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($Value|ConvertTo-Json -Depth 40))
 $f=[IO.File]::Open($Path,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
 try{$f.Write($bytes,0,$bytes.Length);$f.Flush($true)}finally{$f.Dispose()}
}

function Assert-PISources($s) {
 $manifest=Get-Content $s.SourceManifest -Raw|ConvertFrom-Json -AsHashtable
 foreach($p in $manifest.Keys){if((Get-FileHash -LiteralPath (Join-Path $s.Root $p)).Hash.ToLowerInvariant() -cne $manifest[$p]){throw ('SOURCE_CHANGED '+$p)}}
 if($s.Policy -in @('candidate','candidate2','candidate3','candidate4')){
  $g=Get-Content -LiteralPath $s.BaselineGate -Raw|ConvertFrom-Json -AsHashtable
  if($g.status -cne 'BASELINE_VALID_FOR_COMPARISON'){throw 'BASELINE_GATE_FAILED'}
  if($g.SourceManifest.Count -ne $manifest.Count){throw 'BASELINE_SOURCE_COUNT'}
  foreach($p in $manifest.Keys){if($g.SourceManifest[$p] -cne $manifest[$p]){throw 'BASELINE_SOURCE_CHANGED'}}
 }
}

function Get-PIOS($s) {
 # Only the pre/post OS snapshot function is reused here; the preparation observer
 # itself is always invoked by its verified independent -File caller below.
 . (Join-Path $s.Root 'scripts/observe_m3_pi_preparation.ps1')
 return Get-M3LiveSnapshot $s.Server
}

function Invoke-PIProcess($s,[string]$Name,[string]$Executable,[string[]]$Arguments) {
 $stdout=Join-Path $s.Checks ($Name+'.stdout.log');$stderr=Join-Path $s.Checks ($Name+'.stderr.log')
 foreach($p in @($stdout,$stderr)){if(Test-Path $p){throw 'PROCESS_LOG_EXISTS'}}
 Write-PINew (Join-Path $s.Checks ($Name+'-invocation.json')) @{Executable=$Executable;Arguments=$Arguments;WorkingDirectory=$s.Root;RunId=$s.RunId}
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=$Executable;$info.WorkingDirectory=$s.Root
 $info.UseShellExecute=$false;$info.CreateNoWindow=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($a in $Arguments){$info.ArgumentList.Add($a)}
 $p=[Diagnostics.Process]::new();$p.StartInfo=$info
 if(-not $p.Start()){throw 'CHILD_START_FAILED'}
 $out=$p.StandardOutput.ReadToEndAsync();$err=$p.StandardError.ReadToEndAsync();$p.WaitForExit();$code=$p.ExitCode
 [IO.File]::WriteAllText($stdout,$out.GetAwaiter().GetResult(),[Text.UTF8Encoding]::new($false))
 [IO.File]::WriteAllText($stderr,$err.GetAwaiter().GetResult(),[Text.UTF8Encoding]::new($false))
 Write-PINew (Join-Path $s.Checks ($Name+'-exit.json')) @{RunId=$s.RunId;Pid=$p.Id;ExitCode=$code;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
 $p.Dispose();return $code
}

function Get-PIPreparationArguments($s) {
 return @('-NoProfile','-File',(Join-Path $s.Root 'scripts/invoke_m3_pi_preparation.ps1'),
  '-PowerShellExecutable',$s.PowerShell,'-Mode','Live','-ActualAuthorized',
  '-ReceiptPath',(Join-Path $s.Server 'server-started.json'),
  '-SupervisorReceiptPath',(Join-Path $s.Checks 'supervisor-start.json'),
  '-BeforePath',(Join-Path $s.Checks 'os-before-launch.json'),
  '-OutputDirectory',(Join-Path $s.Checks 'preparation-invocation'))
}

function Start-PISupervisor($s,[string]$Path) {
 if($Path.Contains('"') -or $s.PowerShell.Contains('"')){throw 'INVALID_EXECUTION_PATH'}
 $childArgs=@('-NoProfile','-File',('"'+$PSCommandPath+'"'),'-Action','Supervise','-SessionPath',('"'+$Path+'"'))
 $p=Start-Process -FilePath $s.PowerShell -ArgumentList $childArgs -WorkingDirectory $s.Root -WindowStyle Hidden -PassThru -ErrorAction Stop `
  -RedirectStandardOutput (Join-Path $s.Checks 'supervisor.stdout.log') -RedirectStandardError (Join-Path $s.Checks 'supervisor.stderr.log')
 Write-PINew (Join-Path $s.Checks 'supervisor-dispatch.json') @{Pid=$p.Id;CreatedAt=$p.StartTime.ToUniversalTime().ToString('o');Arguments=$childArgs;Executable=$s.PowerShell}
 return $p
}

function Invoke-PIPrepare($s,[string]$Path) {
 Assert-PISources $s
 foreach($p in @($s.Server,$s.Raw,(Join-Path $s.Checks 'os-before-launch.json'))){if(Test-Path $p){throw 'ATTEMPT_OUTPUT_EXISTS'}}
 $before=Get-PIOS $s;Write-PINew (Join-Path $s.Checks 'os-before-launch.json') $before
 if(@($before.Processes).Count -or @($before.Ports).Count){throw 'EXISTING_PROCESS_OR_PORT'}
 $budget=Split-Path $s.SourceManifest
 $n=@(Get-ChildItem -LiteralPath $budget -Filter 'server-attempt-*.json').Count
 $limit=if($s.Scope -ceq 'AUTHORIZED_LANE_RADAR_STATIC'){1}else{4}
 if($n -ge $limit){throw 'SERVER_BUDGET_EXHAUSTED'}
 Write-PINew (Join-Path $budget ('server-attempt-'+($n+1)+'.json')) @{RunId=$s.RunId;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
 $p=Start-PISupervisor $s $Path
 $deadline=[DateTimeOffset]::UtcNow.AddSeconds(30)
 while(-not(Test-Path (Join-Path $s.Server 'server-started.json'))){
  if($p.HasExited -or [DateTimeOffset]::UtcNow -ge $deadline){throw 'SERVER_RECEIPT_NOT_CREATED'}
  Start-Sleep -Milliseconds 200
 }
 $code=Invoke-PIProcess $s 'preparation' $s.PowerShell (Get-PIPreparationArguments $s)
 if($code -ne 0){throw ('PREPARATION_EXIT_'+$code)}
 $gate=Get-Content (Join-Path $s.Checks 'preparation-invocation/gate.json') -Raw|ConvertFrom-Json
 if($gate.Status -cne 'PREPARATION_GATE_PASS' -or $gate.AllowRpcProbe -ne $true){throw 'PREPARATION_GATE_FAILED'}
 Write-Host ('PREPARATION_GATE_PASS '+$s.RunId+'; RPC remains NOT_VERIFIED')
}

function Invoke-PISupervise($s) {
 $code=1;$failure=$null
 try {
  Write-PINew (Join-Path $s.Checks 'supervisor-start.json') @{RunId=$s.RunId;Pid=$PID;CreatedAt=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o');Executable=(Get-Process -Id $PID).Path}
  $value=& (Join-Path $s.Root 'scripts/start_m1_town02.ps1') -Mode Start -InstallRoot 'D:/CARLA/0.9.16' -OutputDirectory $s.Server -Renderer Default -CaptureLogs
  $value|Out-File (Join-Path $s.Checks 'launcher-return.log') -Encoding utf8
  $record=Get-Content (Join-Path $s.Server 'server-observation.json') -Raw|ConvertFrom-Json
  if($record.State -eq 'EXIT_OBSERVED' -and $record.ExitCode -eq 0){$code=0}
 } catch {$failure=$_.Exception.Message;[Console]::Error.WriteLine($_.ToString())}
 finally {Write-PINew (Join-Path $s.Checks 'supervisor-exit.json') @{RunId=$s.RunId;SupervisorPid=$PID;SupervisorExitCode=$code;Error=$failure;UTC=[DateTimeOffset]::UtcNow.ToString('o')}}
 return $code
}

function Invoke-PIWindow($s,[string]$Operation) {
 $childArgs=@('-NoProfile','-File',(Join-Path $s.Root 'scripts/m3_pi_window.ps1'),'-ReceiptPath',(Join-Path $s.Server 'server-started.json'),'-OutputDirectory',$s.Checks,'-Action',$Operation)
 $code=Invoke-PIProcess $s ('window-'+$Operation.ToLower()) $s.PowerShell $childArgs
 if($code -ne 0){throw ('WINDOW_'+$Operation+'_FAILED')}
}

function Invoke-PIClose($s) {
 Invoke-PIWindow $s 'Close'
 $deadline=[DateTimeOffset]::UtcNow.AddSeconds(60)
 while(-not(Test-Path (Join-Path $s.Checks 'supervisor-exit.json'))){
  if([DateTimeOffset]::UtcNow -ge $deadline){throw 'SUPERVISOR_EXIT_TIMEOUT'}
  Start-Sleep -Milliseconds 500
 }
 $server=Get-Content (Join-Path $s.Server 'server-observation.json') -Raw|ConvertFrom-Json
 $sup=Get-Content (Join-Path $s.Checks 'supervisor-exit.json') -Raw|ConvertFrom-Json
 $start=Get-Content (Join-Path $s.Checks 'supervisor-start.json') -Raw|ConvertFrom-Json
 # Allow receipt writer to return and the native process to exit; never terminate it.
 while(Get-Process -Id $start.Pid -ErrorAction SilentlyContinue){
  if([DateTimeOffset]::UtcNow -ge $deadline){throw 'SUPERVISOR_STILL_ALIVE'}
  Start-Sleep -Milliseconds 200
 }
 $os=Get-PIOS $s;Write-PINew (Join-Path $s.Checks 'os-after-close.json') $os
 $ok=($server.State -eq 'EXIT_OBSERVED' -and $server.ExitCode -eq 0 -and $sup.SupervisorExitCode -eq 0 -and
  $sup.SupervisorPid -eq $start.Pid -and $sup.RunId -eq $s.RunId -and -not @($os.Processes).Count -and -not @($os.Ports).Count)
 Write-PINew (Join-Path $s.Checks 'lifecycle.json') @{RunId=$s.RunId;Status=if($ok){'SERVER_EXIT_PASS'}else{'SERVER_EXIT_FAILURE'};ServerExitCode=$server.ExitCode;SupervisorExitCode=$sup.SupervisorExitCode;OS=$os}
 if(-not $ok){throw 'LIFECYCLE_FAILED'}
 Write-Host ('SERVER_EXIT_PASS '+$s.RunId)
}

function Invoke-PIRun($s,[string]$Path) {
 try{$Host.UI.RawUI.WindowTitle='CARLA PI '+$s.Policy}catch{[Console]::Error.WriteLine('DISPLAY_TITLE_UNAVAILABLE')}
 Write-Host ('ONE authorized '+$s.Policy+' run; '+$s.RunId)
 # Display strings must not join the function's numeric exit-code return value.
 & $s.Python -u -B -X utf8 (Join-Path $s.Root 'scripts/m3_pi_session.py') run --session $Path 2>&1 | Tee-Object -FilePath (Join-Path $s.Checks 'runtime.log') | Out-Host
 $code=$LASTEXITCODE
 Write-PINew (Join-Path $s.Checks 'console-exit.json') @{RunId=$s.RunId;ExitCode=$code;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
 return $code
}

if($MyInvocation.InvocationName -ne '.') {
 try {
  $SessionPath=[IO.Path]::GetFullPath($SessionPath);$s=Read-PIContext $SessionPath;Set-Location -LiteralPath $s.Root
  switch($Action){
   'Prepare' {Invoke-PIPrepare $s $SessionPath}
   'Supervise' {exit (Invoke-PISupervise $s)}
   'Show' {Invoke-PIWindow $s 'Show'}
   'Run' {exit (Invoke-PIRun $s $SessionPath)}
   'Close' {Invoke-PIClose $s}
  }
 } catch {[Console]::Error.WriteLine(('PI_SESSION_PRIMARY_ERROR: '+($_|Out-String)));exit 1}
}
