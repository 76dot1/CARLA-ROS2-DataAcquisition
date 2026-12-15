# Extract production functions through the official parser; NEVER dispatch it.
param([Parameter(Mandatory)][string]$Fixture,[Parameter(Mandatory)][string]$Evidence)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$path=Join-Path $root 'scripts/invoke_m4_scenario_session.ps1'
$tokens=$null;$parseErrors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$parseErrors)
if($parseErrors.Count){throw ($parseErrors|Out-String)}
foreach($name in @('New-Record','Wsl-Path','Assert-Live3Approval','Grant-Live3Lease','Read-Approval')){
 $fn=$ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst]},$true)|Where-Object Name -CEQ $name
 if(@($fn).Count -ne 1){throw 'PRODUCTION_FUNCTION_NOT_UNIQUE'}
 . ([scriptblock]::Create($fn.Extent.Text))
}
$rows=[Collections.Generic.List[object]]::new()
function Check($name,[scriptblock]$body){& $body;$rows.Add(@{name=$name;status='PASS'})}
function Reject([scriptblock]$body){$rejected=$false;try{& $body|Out-Null}catch{$rejected=$true};if(-not $rejected){throw 'EXPECTED_REJECTION'}}
$a=Get-Content -LiteralPath $Fixture -Raw|ConvertFrom-Json
$ApprovalPath=$Fixture;$hostAddress='172.29.80.1'
Check 'official_parser_and_exact_live3_scope' {$null=Read-Approval}
Check 'source_mismatch' {$b=$a|ConvertTo-Json -Depth 30|ConvertFrom-Json;$k=@($b.source_manifest.PSObject.Properties.Name)[0];$b.source_manifest.$k='0'*64;Reject {Assert-Live3Approval $b}}
Check 'c7_permission_rejected' {$b=$a|ConvertTo-Json -Depth 30|ConvertFrom-Json;$b.phase_brake_profile='phase_brake_only_c7_v1';Reject {Assert-Live3Approval $b}}
Check 'wrong_lifetime_rejected' {$b=$a|ConvertTo-Json -Depth 30|ConvertFrom-Json;$b.live3_lifetime.runtime_wall_s=601;Reject {Assert-Live3Approval $b}}
Check 'wrong_session_rejected' {$b=$a|ConvertTo-Json -Depth 30|ConvertFrom-Json;$b.session_id='other';Reject {Assert-Live3Approval $b}}
Check 'unicode_space_path' {$got=Wsl-Path 'C:\테스트 폴더\프로젝트\scripts\run_m4_scenario.py';if($got -cne '/mnt/c/테스트 폴더/프로젝트/scripts/run_m4_scenario.py'){throw 'PATH_CHANGED'}}
Check 'production_dispatch_argv_with_recording_process_port' {
 $python='/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python';$raw=Join-Path $root ('results/m4/'+$a.run_id)
 function Start-Owned([string]$Name,[string]$Executable,[string[]]$Arguments){return @{Name=$Name;Executable=$Executable;Arguments=$Arguments}}
 $call=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.CommandAst] -and
  $n.GetCommandName() -ceq 'Start-Owned' -and $n.Extent.Text.Contains('approved-live3')},$true))
 if($call.Count -ne 1){throw 'LIVE3_DISPATCH_NOT_UNIQUE'}
 $record=& ([scriptblock]::Create($call[0].Extent.Text));$v=$record.Arguments
 if($record.Executable -cne 'wsl.exe' -or $v.Count -ne 23 -or
    ($v[0..5]-join '|') -cne '-d|Ubuntu-22.04|--exec|/bin/bash|--noprofile|--norc' -or
    $v[6] -cne (Wsl-Path (Join-Path $root 'scripts/m4_scenario_dds_bootstrap.bash')) -or
    ($v[7,9,11,13,15,17,19,21]-join '|') -cne '--python|--script|--project-root|--output|--approval|--entry-session|--setup|--mode' -or
    $v[8] -cne $python -or $v[10] -cne (Wsl-Path (Join-Path $root 'scripts/run_m4_scenario.py')) -or
    $v[12] -cne (Wsl-Path $root) -or $v[14] -cne (Wsl-Path $raw) -or $v[16] -cne (Wsl-Path $Fixture) -or
    $v[18] -cne $a.run_id -or $v[20] -cne '/opt/ros/humble/setup.bash' -or $v[22] -cne 'approved-live3'){throw 'LIVE3_ARGV_MISMATCH'}
}
$lease=Join-Path (Split-Path $Evidence) 'lease-fixture';$null=New-Item -ItemType Directory -Path $lease
$digest='a'*64;$nonce='b'*32
New-Record (Join-Path $lease 'live3-lease-request.json') @{run_id=$a.run_id;approval_sha256=$digest;nonce=$nonce}
Check 'remaining_budget_once_no_renew' {
 Grant-Live3Lease $lease $a $digest ([pscustomobject]@{Elapsed=[TimeSpan]::FromSeconds(12)})
 $p=Join-Path $lease 'live3-lease-response.json';$before=Get-Content $p -Raw;$v=$before|ConvertFrom-Json
 if($v.normal_remaining_s -ne 568 -or $v.cleanup_remaining_s -ne 588){throw 'BUDGET_RENEWED'}
 Grant-Live3Lease $lease $a $digest ([pscustomobject]@{Elapsed=[TimeSpan]::FromSeconds(20)})
 if((Get-Content $p -Raw) -cne $before){throw 'LEASE_CHANGED'}
 Reject {New-Record $p @{replacement='forbidden'}}
}
Check 'expired_parent_no_lease' {
 $late=Join-Path (Split-Path $Evidence) 'late-fixture';$null=New-Item -ItemType Directory -Path $late
 New-Record (Join-Path $late 'live3-lease-request.json') @{run_id=$a.run_id;approval_sha256=$digest;nonce=$nonce}
 Reject {Grant-Live3Lease $late $a $digest ([pscustomobject]@{Elapsed=[TimeSpan]::FromSeconds(581)})}
}
@{scope='OFFLINE_FUNCTION_CALLS_ONLY';actual='NOT_RUN';cases=@($rows);count=$rows.Count}|ConvertTo-Json -Depth 10|Set-Content -LiteralPath $Evidence -Encoding utf8
Write-Output ($rows.Count.ToString()+' PowerShell checks PASS; no entry dispatch')
exit 0
