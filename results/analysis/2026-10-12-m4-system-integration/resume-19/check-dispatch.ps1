$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=(Get-Location).Path
$source=Get-Content -LiteralPath scripts/invoke_m4_scenario_session.ps1 -Raw
$start=$source.IndexOf('$initialMapProfile=')
$end=$source.IndexOf(". (Join-Path `$root 'scripts/observe_m3_pi_preparation.ps1')",$start)
$gate=[scriptblock]::Create('param($a)'+[Environment]::NewLine+$source.Substring($start,$end-$start)+[Environment]::NewLine+'[pscustomobject]@{Budget=$budget;Profile=$initialMapProfile;Brake=$brakeOnly}')
$ApprovalPath=Join-Path $PSScriptRoot 'approval-pending-diagnostics.json'
$a=Get-Content $ApprovalPath -Raw|ConvertFrom-Json
$value=& $gate $a
if($value.Brake -or $value.Profile -cne 'M4Town02' -or $value.Budget -notlike '*resume-19*'){throw 'NEW_DISPATCH_FAILED'}
$rejected=0
foreach($change in @(@('run_id','m4sr-20261013-town02-follow-17'),@('scope','BRAKE_ONLY'),@('initial_map_profile','Legacy'),@('max_server_starts',2),@('max_driving_attempts',2),@('saved_rgb_warmup_iterations',10),@('normal_driving_authorized',$false),@('requested_speed_kmh',20))){
 $bad=$a|ConvertTo-Json -Depth 12|ConvertFrom-Json
 $bad.($change[0])=$change[1]
 try{$null=& $gate $bad}catch{$rejected++;continue}
 throw ('UNSAFE_DISPATCH_ACCEPTED:'+ $change[0])
}
# Execute the actual budget guard with a consumed budget; no server or filesystem mutation.
$budgetLine=($source -split "`n"|Where-Object {$_ -match '^if\(\(\$readOnlyDiagnostic -or \$brakeOnly -or \$resume19\)'})
if(@($budgetLine).Count -ne 1){throw 'SINGLE_START_GUARD_MISSING'}
$attempts=1;$resume19=$true;$brakeOnly=$false;$readOnlyDiagnostic=$false;$blocked=$false
try{& ([scriptblock]::Create($budgetLine))}catch{if($_.Exception.Message -eq 'DIAGNOSTIC_SINGLE_SERVER_START_CONSUMED'){$blocked=$true}else{throw}}
if(-not $blocked){throw 'SECOND_START_NOT_BLOCKED'}
foreach($p in @('scripts/invoke_m4_scenario_session.ps1',(Join-Path $PSScriptRoot 'run-once.ps1'),(Join-Path $PSScriptRoot 'invoke-admin.ps1'),(Join-Path $PSScriptRoot 'readback.ps1'))){
 $errors=$null;$tokens=$null;$null=[Management.Automation.Language.Parser]::ParseFile((Resolve-Path $p),[ref]$tokens,[ref]$errors)
 if($errors.Count){throw 'PARSE_FAILED'}
}
. (Join-Path $root 'scripts/m4_initial_map.ps1')
$ini=Get-M4Town02EngineConfig -Root 'D:/CARLA/0.9.16'
if($ini.ExpectedMap -cne 'Town02' -or $ini.ChangedKeys.Count -ne 2 -or
   $ini.Content -notmatch 'GameDefaultMap=/Game/Carla/Maps/Town02.Town02' -or
   $ini.Content -notmatch 'ServerDefaultMap=/Game/Carla/Maps/Town02.Town02'){throw 'INI_SELECTION_FAILED'}
"PASS FOLLOW/profile/fresh budget; rejected $rejected prohibited dispatches; second start blocked; PowerShell parse and INI generation PASS. No UAC/server."
