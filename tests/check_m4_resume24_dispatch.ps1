# In-memory synthetic tests of production validation only. No actual dispatch.
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$path=Join-Path $root 'scripts/invoke_m4_scenario_session.ps1'
$source=Get-Content -LiteralPath $path -Raw
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'PARSE_FAILED'}
$definition=$ast.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'Read-Approval'},$true)
. ([scriptblock]::Create($definition.Extent.Text))
$start=$source.IndexOf('$initialMapProfile=')
$end=$source.IndexOf(". (Join-Path `$root 'scripts/observe_m3_pi_preparation.ps1')",$start)
if($start -lt 0 -or $end -le $start){throw 'VALIDATION_BOUNDARY_NOT_FOUND'}
$gate=[scriptblock]::Create('param($a)'+[Environment]::NewLine+$source.Substring($start,$end-$start)+
 [Environment]::NewLine+'[pscustomobject]@{Budget=$budget;Profile=$initialMapProfile;Brake=$brakeOnly}')
# Hash the test source, not an approval file. Read-Approval receives JSON only in memory.
$ApprovalPath=$PSCommandPath;$hostAddress='172.29.80.1'
$fixture=[pscustomobject]@{approval_id='m4-resume23';run_id='m4sr-20261014-town02-clearnoon-brake-only-23';
 scenario='m4_town02_stationary_lead';host=$hostAddress;port=2000;dt_s=.05;observation_s=18;
 execution_authorized=$true;criteria_confirmed=$true;diagnostics_ready=$true;observation_ready=$true;
 scope='BRAKE_ONLY';initial_map_profile='M4Town02';requested_speed_kmh=10.;lead_ready_timeout_s=2.;
 max_server_starts=1;max_driving_attempts=0;max_positive_throttle_applications=0;
 normal_driving_authorized=$false;saved_rgb_warmup_iterations=0;
 criteria=@{approved=$true;initial_gap_min_m=9.5;initial_gap_max_m=10.5;approach_m=1.;
 minimum_safe_gap_m=2.;final_gap_min_m=2.5;final_gap_max_m=4.5}}
function Read-Synthetic($value){
 $fixtureJson=$value|ConvertTo-Json -Depth 8
 function Get-Content {param($LiteralPath,[switch]$Raw) if($LiteralPath -cne $ApprovalPath){throw 'TEST_READ_OUTSIDE_BOUNDARY'};return $fixtureJson}
 Read-Approval
}
$value=& $gate (Read-Synthetic $fixture)
if(-not $value.Brake -or $value.Profile -cne 'M4Town02' -or $value.Budget -notlike '*resume-23*'){throw 'WRONG_PREPARED_SELECTION'}
$rejected=0
foreach($change in @(@('scope','FOLLOW'),@('initial_map_profile','Legacy'),
 @('run_id','m4sr-20261013-town02-brake-only-16'),@('max_server_starts',2),
 @('max_driving_attempts',1),@('max_positive_throttle_applications',1),
 @('normal_driving_authorized',$true),@('saved_rgb_warmup_iterations',10),
 @('max_server_starts',$true),@('max_driving_attempts',$false),
 @('saved_rgb_warmup_iterations','0'),@('normal_driving_authorized',0),
 @('execution_authorized',$false),@('criteria_confirmed',$false),
 @('diagnostics_ready',$false),@('observation_ready',$false))){
 $bad=$fixture|ConvertTo-Json -Depth 8|ConvertFrom-Json
 $bad.($change[0])=$change[1]
 try{$null=& $gate (Read-Synthetic $bad)}catch{$rejected++;continue}
 throw ('UNSAFE_VALIDATION_ACCEPTED:'+$change[0])
}
foreach($key in @('max_server_starts','max_driving_attempts','max_positive_throttle_applications',
 'normal_driving_authorized','saved_rgb_warmup_iterations','initial_map_profile')){
 $bad=$fixture|ConvertTo-Json -Depth 8|ConvertFrom-Json;$bad.PSObject.Properties.Remove($key)
 try{$null=& $gate (Read-Synthetic $bad)}catch{$rejected++;continue}
 throw ('MISSING_FIELD_ACCEPTED:'+$key)
}
$budgetLine=@($source -split "`n"|Where-Object {$_ -match '^if\(\(\$readOnlyDiagnostic -or \$brakeOnly -or \$resume19\)'})
if($budgetLine.Count -ne 1){throw 'BUDGET_GUARD_MISSING'}
$attempts=1;$readOnlyDiagnostic=$false;$brakeOnly=$true;$resume19=$false;$blocked=$false
try{& ([scriptblock]::Create($budgetLine[0]))}catch{
 if($_.Exception.Message -ceq 'DIAGNOSTIC_SINGLE_SERVER_START_CONSUMED'){$blocked=$true}else{throw}}
if(-not $blocked){throw 'SECOND_SERVER_START_NOT_BLOCKED'}
. (Join-Path $root 'scripts/m4_initial_map.ps1')
$ini=Get-M4Town02EngineConfig -Root 'D:/CARLA/0.9.16'
if($ini.ExpectedMap -cne 'Town02' -or $ini.ChangedKeys.Count -ne 2){throw 'WRONG_TOWN02_PROFILE'}
foreach($name in @('Read-Approval','Assert-Diagnostics')){
 if(-not $source.Contains($name)){throw 'EXISTING_GATE_REMOVED'}
}
[ordered]@{Status='PASS';Level='OFFLINE_SYNTHETIC_VALIDATION_ONLY';Rejected=$rejected;
 ExactSelection='PASS';ConsumedBudget='BLOCKED';M4Town02='PASS';ActualDispatch=0;
 UAC=0;Server=0;RPC=0;ApprovalFilesCreated=0}|ConvertTo-Json
