# This current user-approved diagnosis only. No retry or changed-condition run.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$project=(Get-Location).Path
$shell=(Get-Process -Id $PID).Path
$run='m4sr-20261013-town02-follow-19'
function New-Evidence([string]$Name,$Record){
 $f=[IO.File]::Open((Join-Path $PSScriptRoot $Name),[IO.FileMode]::CreateNew)
 try{$b=[Text.UTF8Encoding]::new($false).GetBytes(($Record|ConvertTo-Json -Depth 25));$f.Write($b,0,$b.Length);$f.Flush($true)}finally{$f.Dispose()}
}
New-Evidence 'execution-entered.json' @{RunId=$run;UTC=[DateTimeOffset]::UtcNow.ToString('o');ServerBudget=1;DrivingBudget=1;PositiveThrottleScope='NORMAL_FOLLOW_WITH_READBACK_ONLY';RetryBudget=0}
$failure=$null;$sessionExit=$null;$restoreExit=$null;$applyExit=$null
try{
 if((Get-Content (Join-Path $PSScriptRoot 'preflight-assessment.json') -Raw|ConvertFrom-Json).status -cne 'PASS'){throw 'PREFLIGHT_NOT_PASSED'}
 $sources=Get-Content (Join-Path $PSScriptRoot 'preflight-sources.json') -Raw|ConvertFrom-Json
 foreach($p in $sources.PSObject.Properties){if((Get-FileHash -LiteralPath (Join-Path $project $p.Name)).Hash.ToLowerInvariant() -cne $p.Value){throw ('PREFLIGHT_SOURCE_CHANGED:'+ $p.Name)}}
 & $shell -NoProfile -File (Join-Path $PSScriptRoot 'invoke-admin.ps1') -Action Apply
 $applyExit=$LASTEXITCODE;if($applyExit -ne 0){throw 'DIAGNOSTICS_APPLY_FAILED'}
 & (Join-Path $PSScriptRoot 'readback.ps1') -Mode Applied
 $a=Get-Content (Join-Path $PSScriptRoot 'approval-pending-diagnostics.json') -Raw|ConvertFrom-Json -DateKind String
 $a.diagnostics_ready=$true
 New-Evidence 'approval.json' $a
 & (Join-Path $project 'scripts/invoke_m4_scenario_session.ps1') -Execute -ApprovalPath (Join-Path $PSScriptRoot 'approval.json')
 $sessionExit=$LASTEXITCODE
 if($sessionExit -ne 0){throw ('SESSION_EXIT_'+$sessionExit)}
}catch{$failure=$_.Exception.Message;[Console]::Error.WriteLine($failure)}
finally{
 # The established restore tool refuses restoration while CARLA ownership is unresolved.
 if(Test-Path -LiteralPath (Join-Path $PSScriptRoot 'diagnostics-settings/before.json')){
  try{
   & $shell -NoProfile -File (Join-Path $PSScriptRoot 'invoke-admin.ps1') -Action Restore
   $restoreExit=$LASTEXITCODE;if($restoreExit -ne 0){throw 'DIAGNOSTICS_RESTORE_FAILED'}
   & (Join-Path $PSScriptRoot 'readback.ps1') -Mode Restored
  }catch{[Console]::Error.WriteLine($_.Exception.Message);$failure=($failure+';RESTORE:'+ $_.Exception.Message)}
 }
 New-Evidence 'execution-closed.json' @{RunId=$run;UTC=[DateTimeOffset]::UtcNow.ToString('o');ApplyExit=$applyExit;SessionExit=$sessionExit;RestoreExit=$restoreExit;Failure=$failure;AdditionalExecution='FORBIDDEN'}
}
if($failure){exit 1}
exit 0
