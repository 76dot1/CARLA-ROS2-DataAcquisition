# No real dispatch, UAC, WSL or CARLA. Pure production branch selection and child doubles.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=(Get-Location).Path
$out=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-28'
$source=Get-Content scripts/invoke_m4_scenario_session.ps1 -Raw
$start=$source.IndexOf('$initialMapProfile=');$end=$source.IndexOf(". (Join-Path `$root 'scripts/observe_m3_pi_preparation.ps1')",$start)
$gate=[scriptblock]::Create('param($a)'+[Environment]::NewLine+$source.Substring($start,$end-$start)+[Environment]::NewLine+'[pscustomobject]@{Budget=$budget;Profile=$initialMapProfile;Brake=$brakeOnly;Fresh=$resume28}')
$ApprovalPath=Join-Path $out 'approval-pending-diagnostics.json'
$a=Get-Content $ApprovalPath -Raw|ConvertFrom-Json
$v=& $gate $a
if(-not $v.Fresh -or $v.Brake -or $v.Profile -cne 'M4Town02' -or $v.Budget -cne (Join-Path $out 'execution-budget')){throw 'FRESH_SELECTION_FAILED'}
$rejected=0
foreach($change in @(@('approval_id','unknown'),@('approval_id','m4-resume19'),@('approval_id','m4-resume26'),@('run_id','m4sr-old'),@('scope','BRAKE_ONLY'),@('initial_map_profile','Legacy'),@('saved_rgb_warmup_iterations',10),@('max_server_starts',2),@('max_driving_attempts',2),@('normal_driving_authorized',$false),@('weather_gate_required',$false),@('same_world_required',$false),@('max_map_reloads',1),@('max_automatic_retries',1))){
 $bad=$a|ConvertTo-Json -Depth 12|ConvertFrom-Json;$bad.($change[0])=$change[1]
 try{$null=& $gate $bad}catch{$rejected++;continue};throw ('UNSAFE_SELECTION_ACCEPTED:'+ $change[0])
}
$budget=$v.Budget;$attempts=1;$readOnlyDiagnostic=$false;$brakeOnly=$false;$resume19=$false;$resume28=$true
$line=@($source -split "`n"|Where-Object {$_ -match '^if\(\(\$readOnlyDiagnostic -or \$brakeOnly -or \$resume19'})
if($line.Count -ne 1){throw 'SINGLE_SERVER_GUARD_NOT_FOUND'}
$blocked=$false;try{& ([scriptblock]::Create($line[0]))}catch{if($_.Exception.Message -eq 'DIAGNOSTIC_SINGLE_SERVER_START_CONSUMED'){$blocked=$true}else{throw}}
if(-not $blocked){throw 'SECOND_SERVER_ALLOWED'}
# Run the exact existing runtime permit guard with Test-Path substituted by a pure double.
$line=@($source -split "`n"|Where-Object {$_ -match '^if\(Test-Path.*runtime-attempt.json'})
if($line.Count -ne 1){throw 'SINGLE_RUNTIME_GUARD_NOT_FOUND'}
$blocked=$false
try{& {param($code) function Test-Path{param($LiteralPath) $true}; & ([scriptblock]::Create($code))} $line[0]}catch{if($_.Exception.Message -eq 'SINGLE_RUNTIME_ATTEMPT_CONSUMED_NO_AUTOMATIC_RETRY'){$blocked=$true}else{throw}}
if(-not $blocked){throw 'SECOND_RUNTIME_ALLOWED'}
$parsed=0
foreach($file in @('scripts/invoke_m4_scenario_session.ps1',(Join-Path $out 'run-once.ps1'),(Join-Path $out 'run-with-held-wsl.ps1'),(Join-Path $out 'invoke-admin.ps1'),(Join-Path $out 'readback.ps1'))){
 $errors=$null;$tokens=$null;$ast=[Management.Automation.Language.Parser]::ParseFile((Resolve-Path $file),[ref]$tokens,[ref]$errors)
 if($errors.Count){throw ('PARSE_FAILED:'+ $file)};$parsed++
 if($file -like '*run-once.ps1'){
  $tr=$ast.Find({param($n)$n -is [Management.Automation.Language.TryStatementAst] -and $null -ne $n.Finally -and $n.Finally.Extent.Text -match 'Action Restore'},$true)
  if($tr.Finally.Extent.Text -notmatch 'Action Restore' -or $tr.Finally.Extent.Text -notmatch 'Mode Restored'){throw 'RESTORE_FINALLY_MISSING'}
  $s=Get-Content $file -Raw
  if($s.IndexOf("throw 'DIAGNOSTICS_APPLY_FAILED'") -gt $s.IndexOf('scripts/invoke_m4_scenario_session.ps1')){throw 'APPLY_FAILURE_NOT_BEFORE_SERVER'}
 }
}
$childResults=@()
$caseRoot=Join-Path $out ('tmp/admin-tests-'+[Guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $caseRoot
foreach($case in @(@('Apply',0),@('Restore',0),@('Apply',7),@('Restore',1))){
 $dir=Join-Path $caseRoot ('admin-'+$case[0]+'-'+$case[1]);$null=New-Item -ItemType Directory -Path $dir
 Copy-Item (Join-Path $out 'invoke-admin.ps1') (Join-Path $dir 'invoke-admin.ps1')
 Copy-Item (Join-Path $out 'before.json') (Join-Path $dir 'before.json')
 Copy-Item $ApprovalPath (Join-Path $dir 'approval-pending-diagnostics.json')
 $null=New-Item -ItemType Directory -Path (Join-Path $dir 'diagnostics-settings')
 @{TaskId=$a.run_id}|ConvertTo-Json|Set-Content (Join-Path $dir 'diagnostics-settings/before.json')
 $body=if($case[1] -eq 1){"throw 'SYNTHETIC_UAC_CANCEL_NO_ACTUAL_REQUEST'"}else{"`$v=[pscustomobject]@{Id=123;StartTime=[datetime]::Now;ExitCode="+$case[1]+"};`$v|Add-Member ScriptMethod WaitForExit {}; return `$v"}
 $code="function Start-Process { $body }`n& (Join-Path `$PSScriptRoot 'invoke-admin.ps1') -Action "+$case[0]+"`nexit `$LASTEXITCODE"
 $stub=Join-Path $dir 'stub.ps1';Set-Content $stub $code
 & (Get-Process -Id $PID).Path -NoProfile -File $stub *> (Join-Path $dir 'child.log')
 $exit=$LASTEXITCODE
 if($exit -ne $case[1]){throw 'CHILD_EXIT_NOT_PRESERVED'}
 $result=Get-Content (Join-Path $dir ('admin-'+$case[0].ToLowerInvariant()+'-result.json')) -Raw|ConvertFrom-Json
 if(@(Get-ChildItem $dir -Filter 'uac-*-consumed.json').Count -ne 1){throw 'REQUEST_COUNT_NOT_ONE'}
 $childResults+=@{Action=$case[0];ExpectedExit=$case[1];ActualExit=$exit;Status=$result.Status;ActualUAC=0}
}
@{Status='PASS';RejectedCases=$rejected;SingleServerGuard='PASS';SingleRuntimeGuard='PASS';Parsed=$parsed;RestoreFinally='PASS';AdminChildDoubles=$childResults;ActualCalls=0}|ConvertTo-Json -Depth 8|Set-Content (Join-Path $out 'offline-powershell-result.json')
'PASS: fresh dispatch, 14 rejections, both consumed-budget guards, 5 parsers, restore finally, 4 native child exit/UAC doubles. Actual calls 0.'
