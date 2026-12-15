$ErrorActionPreference='Stop'
$root=(Get-Location).Path
$source=Get-Content -LiteralPath scripts/invoke_m4_scenario_session.ps1 -Raw
$start=$source.IndexOf('$initialMapProfile=')
$end=$source.IndexOf(". (Join-Path `$root 'scripts/observe_m3_pi_preparation.ps1')",$start)
$gate=[scriptblock]::Create('param($a)'+[Environment]::NewLine+$source.Substring($start,$end-$start)+[Environment]::NewLine+'[pscustomobject]@{Budget=$budget;Profile=$initialMapProfile;Brake=$brakeOnly}')
$ApprovalPath=Join-Path $PSScriptRoot 'approval-pending-diagnostics.json'
$a=Get-Content $ApprovalPath -Raw|ConvertFrom-Json
$value=& $gate $a
if(-not $value.Brake -or $value.Profile -cne 'M4Town02' -or $value.Budget -notlike '*resume-12*'){throw 'NEW_DISPATCH_FAILED'}
$rejected=0
foreach($change in @(@('run_id','m4sr-20261013-town02-brake-only-10'),@('scope','FOLLOW'),@('initial_map_profile','Legacy'),@('max_server_starts',2),@('max_positive_throttle_applications',1))){
 $bad=$a|ConvertTo-Json -Depth 12|ConvertFrom-Json
 $bad.($change[0])=$change[1]
 try{$null=& $gate $bad}catch{$rejected++;continue}
 throw ('UNSAFE_DISPATCH_ACCEPTED:'+ $change[0])
}
foreach($p in @('scripts/invoke_m4_scenario_session.ps1',(Join-Path $PSScriptRoot 'run-once.ps1'),(Join-Path $PSScriptRoot 'invoke-admin.ps1'),(Join-Path $PSScriptRoot 'readback.ps1'))){
 $errors=$null;$tokens=$null;$null=[Management.Automation.Language.Parser]::ParseFile((Resolve-Path $p),[ref]$tokens,[ref]$errors)
 if($errors.Count){throw 'PARSE_FAILED'}
}
"PASS new Run/profile/budget; rejected $rejected prohibited dispatches; PowerShell parse PASS. No launch."
