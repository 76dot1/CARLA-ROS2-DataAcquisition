# Actual helper bytes with a process-launch double, then actual parent bytes with
# inert child scripts. No UAC, CARLA, network or system settings are exercised.
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$shell=(Get-Process -Id $PID).Path
$testRoot=Join-Path $PSScriptRoot 'offline-exit-fixtures'
New-Item -ItemType Directory -Path $testRoot -ErrorAction Stop|Out-Null
$project=(Get-Location).Path;$results=@()
$driver=Join-Path $testRoot 'helper-driver.ps1'
@'
param([string]$Helper,[string]$Action,[int]$FakeExit,[switch]$Deny)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
function Start-Process {
 [CmdletBinding()]param($FilePath,$ArgumentList,$Verb,$WindowStyle,[switch]$PassThru)
 if($Verb -cne 'RunAs'){throw 'EXPECTED_FORMAL_RUNAS'}
 if($Deny){throw 'SYNTHETIC_UAC_DENIAL'}
 $p=[pscustomobject]@{ExitCode=$FakeExit}
 $p|Add-Member -MemberType ScriptMethod -Name WaitForExit -Value {}
 return $p
}
& $Helper -Action $Action
exit $LASTEXITCODE
'@|Set-Content $driver -Encoding utf8
foreach($c in @(@('apply-ok','Apply',0,$false,0),@('restore-ok','Restore',0,$false,0),@('apply-fail','Apply',7,$false,7),@('restore-fail','Restore',9,$false,9),@('denied','Apply',0,$true,1))){
 $dir=Join-Path $testRoot $c[0];New-Item -ItemType Directory $dir|Out-Null
 $helper=Join-Path $dir 'invoke-admin.ps1';Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'invoke-admin.ps1') -Destination $helper
 if((Get-FileHash $helper).Hash -cne (Get-FileHash (Join-Path $PSScriptRoot 'invoke-admin.ps1')).Hash){throw 'HELPER_COPY_NOT_EXACT'}
 if($c[3]){& $shell -NoProfile -File $driver -Helper $helper -Action $c[1] -FakeExit $c[2] -Deny > (Join-Path $dir 'stdout.log')}
 else{& $shell -NoProfile -File $driver -Helper $helper -Action $c[1] -FakeExit $c[2] > (Join-Path $dir 'stdout.log')}
 $code=$LASTEXITCODE
 if($code -ne $c[4]){throw ('HELPER_EXIT_MISMATCH:'+ $c[0]+':'+$code)}
 $r=Get-Content (Join-Path $dir ('admin-'+$c[1].ToLowerInvariant()+'-result.json')) -Raw|ConvertFrom-Json
 if($r.Action -cne $c[1]){throw 'ACTION_RESULT_MIXED'}
 $results+=@{Case=$c[0];ParentExit=$code;ChildExit=$r.ExitCode;Status=$r.Status;Pass=$true}
}
foreach($c in @(@('parent-ok',0,0,$true,0),@('parent-apply-fail',7,0,$false,1),@('parent-restore-fail',0,9,$true,1))){
 $dir=Join-Path $testRoot $c[0];New-Item -ItemType Directory (Join-Path $dir 'scripts')|Out-Null
 $parent=Join-Path $dir 'run-once.ps1';Copy-Item -LiteralPath (Join-Path $PSScriptRoot 'run-once.ps1') -Destination $parent
 '{}'|Set-Content (Join-Path $dir 'preflight-sources.json');'{"diagnostics_ready":false}'|Set-Content (Join-Path $dir 'approval-pending-diagnostics.json')
 'param($Mode); "OFFLINE_READBACK_$Mode"'|Set-Content (Join-Path $dir 'readback.ps1')
 'param([switch]$Execute,$ApprovalPath); "SYNTHETIC_SERVER_DISPATCH"|Set-Content (Join-Path $PSScriptRoot "server-marker.txt"); exit 0'|Set-Content (Join-Path $dir 'scripts/invoke_m4_scenario_session.ps1')
 $stub='param($Action); if($Action -eq "Apply"){New-Item -ItemType Directory (Join-Path $PSScriptRoot "diagnostics-settings")|Out-Null; "{}"|Set-Content (Join-Path $PSScriptRoot "diagnostics-settings/before.json"); exit '+$c[1]+'}; exit '+$c[2]
 $stub|Set-Content (Join-Path $dir 'invoke-admin.ps1')
 Push-Location $dir
 try{& $shell -NoProfile -File $parent *> (Join-Path $dir 'stdout.log');$code=$LASTEXITCODE}finally{Pop-Location}
 $r=Get-Content (Join-Path $dir 'execution-closed.json') -Raw|ConvertFrom-Json
 $dispatched=Test-Path (Join-Path $dir 'scripts/server-marker.txt')
 if($code -ne $c[4] -or $dispatched -ne $c[3] -or $r.ApplyExit -ne $c[1] -or $r.RestoreExit -ne $c[2]){throw ('PARENT_CONTRACT_MISMATCH:'+ $c[0])}
 if((Get-Content (Join-Path $dir 'stdout.log') -Raw) -like '*cannot be retrieved*'){throw 'UNDEFINED_EXIT_VARIABLE'}
 $results+=@{Case=$c[0];ParentExit=$code;ApplyExit=$r.ApplyExit;RestoreExit=$r.RestoreExit;SyntheticDispatch=$dispatched;Pass=$true}
}
$results|ConvertTo-Json -Depth 8|Set-Content (Join-Path $PSScriptRoot 'exit-contract-tests.json') -Encoding utf8
"PASS $($results.Count) actual-helper/actual-parent offline cases; no UAC/server/settings operations."
