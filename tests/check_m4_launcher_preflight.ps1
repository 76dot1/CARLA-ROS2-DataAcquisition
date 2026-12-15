# Production PowerShell functions with only environment/process ports replaced.
param([Parameter(Mandatory)][string]$EvidenceDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$out=[IO.Path]::GetFullPath($EvidenceDirectory)
$null=New-Item -ItemType Directory -Path $out -ErrorAction Stop
function Parse([string]$path){
 $tok=$null;$err=$null;$a=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tok,[ref]$err)
 if($err.Count){throw ($err|Out-String)};return $a
}
$entry=Parse (Join-Path $root 'scripts/invoke_m4_scenario_session.ps1')
$owner=Parse (Join-Path $root 'scripts/invoke_m4_live3_preparation.ps1')
. (Join-Path $root 'scripts/start_m1_town02.ps1')
foreach($name in @('Assert-Live3Approval','Read-Approval','Get-M4LauncherPreflight','Invoke-Live3LauncherPreflight','Get-SupervisorFailureCode','Assert-ServerReceiptWait')){
 $fn=@($entry.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true))
 if($fn.Count -ne 1){throw 'PRODUCTION_FUNCTION_NOT_UNIQUE'}
 . ([scriptblock]::Create($fn[0].Extent.Text))
}
$fn=$owner.Find({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'Invoke-Live3PreparationGate'},$true)
. ([scriptblock]::Create($fn.Extent.Text))
$hostAddress='172.29.80.1'
$a=Get-Content (Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-59/approval-pending-diagnostics.json') -Raw|ConvertFrom-Json
$a.approval_id='m4-live3-'+('61'*16);$a.run_id='m4sr-live3-'+('61'*16);$a.session_id=$a.run_id
$a.authorization='SYNTHETIC OFFLINE FIXTURE ONLY; no actual execution authorization'
$paths=@(Get-ChildItem (Join-Path $root 'src/autonomy') -Filter '*.py' -Recurse -File)+
 @(Get-ChildItem (Join-Path $root 'scripts') -File|Where-Object Extension -in @('.py','.ps1','.bash'))+
 @(Get-ChildItem (Join-Path $root 'config') -Recurse -File|Where-Object Extension -in @('.json','.xosc'))
$manifest=@{};foreach($p in $paths){$manifest[[IO.Path]::GetRelativePath($root,$p.FullName).Replace('\','/')]=(Get-FileHash $p.FullName).Hash.ToLowerInvariant()}
$a.source_manifest=[pscustomobject]$manifest
$baseJson=$a|ConvertTo-Json -Depth 40
$ApprovalPath=Join-Path $out 'approval-pending-diagnostics.json'
function Save-Fixture($value){$value|ConvertTo-Json -Depth 40|Set-Content $ApprovalPath -Encoding utf8}
function Get-M1Environment {
 $script:queries++
 if($script:queryError){throw 'SYNTHETIC_DISK_QUERY_ERROR'}
 return $script:environment
}
# No real process, admin, WSL, RPC, or final actuation is reachable from these ports.
function Start-M1Process { $script:server++;throw 'UNEXPECTED_ACTUAL_SERVER_PORT' }
function Start-Process { $script:other++;throw 'UNEXPECTED_PROCESS_PORT' }
function wsl.exe { $script:wsl++;throw 'UNEXPECTED_WSL_PORT' }
function Record($name,$value){$script:records.Add(@{Name=$name;Value=$value})}
function Offline-Shell {
 param([switch]$NoProfile,[string]$File,[switch]$LauncherPreflightOnly,[string]$ApprovalPath)
 if(-not $LauncherPreflightOnly -or $File -cne (Join-Path $root 'scripts/invoke_m4_scenario_session.ps1')){throw 'UNEXPECTED_ENTRY_PORT'}
 try{$p=Invoke-Live3LauncherPreflight;$global:LASTEXITCODE=if($p.CanStart){0}else{1}}
 catch{$p=[pscustomobject]@{Code=$_.Exception.Message;CanStart=$false};$global:LASTEXITCODE=1}
 $p|ConvertTo-Json -Depth 20
}
$shell='Offline-Shell'
$rows=[Collections.Generic.List[object]]::new()
function Assert($value,$message){if(-not $value){throw $message}}
function Reject([scriptblock]$body,[string]$reason){
 $got=$null;try{& $body|Out-Null}catch{$got=$_.Exception.Message}
 Assert ($null -ne $got -and $got.Contains($reason)) ('EXPECTED '+$reason+' GOT '+$got)
}
function Check([string]$name,[scriptblock]$body){
 $script:queries=0;$script:server=0;$script:wsl=0;$script:other=0;$script:queryError=$false
 $script:environment=@{CFree=[long]22GB;DFree=[long]25GB;ProcessCount=0;PortCount=0}
 $script:records=[Collections.Generic.List[object]]::new()
 Save-Fixture ($baseJson|ConvertFrom-Json)
 try{& $body;$status='PASS';$errorText=$null}catch{$status='FAIL';$errorText=$_.Exception.Message}
 $row=@{name=$name;status=$status;error=$errorText;environment_queries=$script:queries;server_starts=$script:server;wsl_starts=$script:wsl;other_process_or_uac=$script:other;records=@($script:records)}
 $rows.Add($row);$row|ConvertTo-Json -Depth 25|Set-Content (Join-Path $out ($name+'.json')) -Encoding utf8
 Write-Output ($name+': '+$status+$(if($errorText){' '+$errorText}))
}
Check 'c_below_blocks_outer_before_system' {
 $script:environment.CFree=[long]22GB-1
 Reject {Invoke-Live3PreparationGate} 'DISK_RESERVE_NOT_MET'
 Assert ($script:server+$script:wsl+$script:other -eq 0) 'SIDE_EFFECT'
 Assert ($script:records.Count -eq 1 -and $script:records[0].Name -ceq 'launcher-preflight.json') 'RECEIPT_OR_RESTORE_CREATED'
}
Check 'd_below_blocks_outer_before_system' {
 $script:environment.DFree=[long]25GB-1
 Reject {Invoke-Live3PreparationGate} 'DISK_RESERVE_NOT_MET'
 Assert ($script:server+$script:wsl+$script:other -eq 0) 'SIDE_EFFECT'
}
Check 'exact_threshold_passes_outer_gate' {
 $got=Invoke-Live3PreparationGate
 Assert ($got.run_id -ceq $a.run_id -and $script:queries -eq 1) 'NEXT_STAGE_NOT_REACHED'
 Assert ($script:records[0].Value.Result.Code -ceq 'PASS') 'CODE'
}
Check 'query_exception_fail_closed' {$script:queryError=$true;Reject {Invoke-Live3PreparationGate} 'LAUNCHER_PREFLIGHT_QUERY_FAILED'}
Check 'missing_query_value_fail_closed' {$script:environment.CFree=$null;Reject {Invoke-Live3PreparationGate} 'LAUNCHER_PREFLIGHT_QUERY_FAILED'}
Check 'nonfinite_query_fail_closed' {$script:environment.DFree=[double]::NaN;Reject {Invoke-Live3PreparationGate} 'LAUNCHER_PREFLIGHT_QUERY_FAILED'}
Check 'negative_query_fail_closed' {$script:environment.CFree=-1;Reject {Invoke-Live3PreparationGate} 'LAUNCHER_PREFLIGHT_QUERY_FAILED'}
Check 'space_drops_before_final_launcher' {
 $null=Invoke-Live3PreparationGate
 $script:environment.CFree=[long]22GB-1
 Reject {Invoke-M1Launcher -Action Start -Root 'D:/CARLA/0.9.16' -Output (Join-Path $out 'must-not-create-server') -MapProfile M4Town02} 'Disk reserve not met'
 Assert ($script:server -eq 0 -and -not(Test-Path (Join-Path $out 'must-not-create-server'))) 'SERVER_CREATED'
}
Check 'bad_manifest_precedes_disk_query' {
 $b=$baseJson|ConvertFrom-Json;$key=@($b.source_manifest.PSObject.Properties.Name)[0];$b.source_manifest.$key='0'*64;Save-Fixture $b
 Reject {Invoke-Live3PreparationGate} 'LIVE3_SOURCE_CHANGED';Assert ($script:queries -eq 0) 'AUTHORITY_BYPASSED'
}
Check 'bad_profile_precedes_disk_query' {
 $b=$baseJson|ConvertFrom-Json;$b.phase_brake_profile='phase_brake_only_c7_v1';Save-Fixture $b
 Reject {Invoke-Live3PreparationGate} 'LIVE3_PENDING_DIAGNOSTICS_REQUIRED';Assert ($script:queries -eq 0) 'C7_AUTHORITY_REUSED'
}
Check 'bad_session_precedes_disk_query' {
 $b=$baseJson|ConvertFrom-Json;$b.session_id='wrong';Save-Fixture $b
 Reject {Invoke-Live3PreparationGate} 'LIVE3_RUN_SESSION_BINDING';Assert ($script:queries -eq 0) 'BINDING_BYPASSED'
}
Check 'execution_permission_required' {
 $b=$baseJson|ConvertFrom-Json;$b.execution_authorized=$false;Save-Fixture $b
 Reject {Invoke-Live3PreparationGate} 'APPROVAL_REQUIRED_execution_authorized';Assert ($script:queries -eq 0) 'APPROVAL_BYPASSED'
}
Check 'used_authority_blocks_preflight' {
 # Test only the used-path filesystem port, not an actual production receipt.
 function Test-Path {param([string]$LiteralPath,[string]$PathType) if($LiteralPath -like '*.used.json'){return $true};Microsoft.PowerShell.Management\Test-Path -LiteralPath $LiteralPath}
 Reject {Invoke-Live3LauncherPreflight} 'LIVE3_FRESH_PREFLIGHT_REQUIRED';Assert ($script:queries -eq 0) 'USED_APPROVAL_REUSED'
}
Check 'actual_entry_still_requires_diagnostics' {Reject {Read-Approval} 'APPROVAL_REQUIRED_diagnostics_ready'}
Check 'actual_live_approval_remains_valid' {$b=$baseJson|ConvertFrom-Json;$b.diagnostics_ready=$true;Save-Fixture $b;$null=Read-Approval}
Check 'existing_follow_approval_unchanged' {
 $b=Get-Content (Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-28/approval-pending-diagnostics.json') -Raw|ConvertFrom-Json
 $b.diagnostics_ready=$true;Save-Fixture $b;$got=Read-Approval;Assert ($got.scope -ceq 'FOLLOW') 'DIRECT_FOLLOW_CHANGED'
}
Check 'legacy_launcher_plan_unchanged' {
 $plan=Invoke-M1Launcher -Action PlanOnly -Root 'D:/CARLA/0.9.16' -MapProfile Legacy
 Assert ($plan.CanStart -and $plan.InitialMapProfile -ceq 'Legacy' -and $null -eq $plan.EngineConfig) 'LEGACY_CHANGED'
}
Check 'disk_failure_code_preserves_other_causes' {
 Assert ((Get-SupervisorFailureCode 'Disk reserve not met') -ceq 'DISK_RESERVE_NOT_MET') 'DISK_CODE'
 Assert ((Get-SupervisorFailureCode 'Executable missing') -ceq 'SERVER_SUPERVISOR_EXIT_BEFORE_RECEIPT') 'FALSE_DISK_CODE'
}
Check 'early_server_disk_exit_not_timeout' {
 $folder=Join-Path $out 'exit-disk';$null=New-Item -ItemType Directory $folder
 @{RunId='test';SupervisorPid=61;FailureCode='DISK_RESERVE_NOT_MET';Error='Disk reserve not met';ExitCode=1}|ConvertTo-Json|Set-Content (Join-Path $folder 'supervisor-exit.json')
 Reject {Assert-ServerReceiptWait ([pscustomobject]@{HasExited=$true;Id=61}) ([DateTimeOffset]::UtcNow.AddSeconds(30)) $folder 'test'} 'DISK_RESERVE_NOT_MET'
}
Check 'live_child_receipt_timeout_not_disk' {
 Reject {Assert-ServerReceiptWait ([pscustomobject]@{HasExited=$false;Id=61}) ([DateTimeOffset]::UtcNow.AddSeconds(-1)) $out 'test'} 'SERVER_RECEIPT_TIMEOUT'
}
Check 'foreign_supervisor_receipt_rejected' {
 $folder=Join-Path $out 'exit-foreign';$null=New-Item -ItemType Directory $folder
 @{RunId='foreign';SupervisorPid=61;FailureCode='DISK_RESERVE_NOT_MET'}|ConvertTo-Json|Set-Content (Join-Path $folder 'supervisor-exit.json')
 Reject {Assert-ServerReceiptWait ([pscustomobject]@{HasExited=$true;Id=61}) ([DateTimeOffset]::UtcNow.AddSeconds(30)) $folder 'test'} 'SUPERVISOR_EXIT_IDENTITY_MISMATCH'
}
Check 'other_child_exit_not_timeout_or_disk' {
 Reject {Assert-ServerReceiptWait ([pscustomobject]@{HasExited=$true;Id=61}) ([DateTimeOffset]::UtcNow.AddSeconds(30)) $out 'test'} 'SERVER_SUPERVISOR_EXIT_BEFORE_RECEIPT'
}
Check 'operational_call_order_and_default_disabled' {
 $s=$owner.Extent.Text
 Assert ($s.IndexOf('$fresh=Invoke-Live3PreparationGate') -lt $s.IndexOf("`$initial=State 'before'")) 'GATE_AFTER_WSL'
 Assert ($s.IndexOf('$fresh=Invoke-Live3PreparationGate') -lt $s.IndexOf('$holder.Start()')) 'GATE_AFTER_HOLDER'
 Assert ($s.IndexOf('$fresh=Invoke-Live3PreparationGate') -lt $s.IndexOf("'run-once.ps1'")) 'GATE_AFTER_UAC'
 Assert ($s.IndexOf('if(-not $Execute)') -lt $s.IndexOf('$fresh=Invoke-Live3PreparationGate')) 'DEFAULT_NOT_DISABLED'
 $s=$entry.Extent.Text
 Assert ($s.IndexOf('if($LauncherPreflightOnly)') -lt $s.IndexOf('if(-not $Execute)')) 'MODE_NOT_CONNECTED'
 Assert ($s.Contains('Assert-ServerReceiptWait $supervisorProcess.Process $deadline $checks $a.run_id')) 'WAIT_HELPER_UNUSED'
 Assert ($s.Contains('Get-SupervisorFailureCode $errorText')) 'FAILURE_CODE_UNUSED'
}
$failed=@($rows|Where-Object status -eq 'FAIL').Count
@{scope='OFFLINE_PRODUCTION_FUNCTIONS_AND_ENTRY_CALLS';unique=$rows.Count;pass=($rows.Count-$failed);fail=$failed;cases=@($rows);actual='NOT_RUN'}|ConvertTo-Json -Depth 30|Set-Content (Join-Path $out 'summary.json') -Encoding utf8
if($failed){exit 1};exit 0
