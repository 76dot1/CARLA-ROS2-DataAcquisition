param([Parameter(Mandatory)][string]$Out,[Parameter(Mandatory)][string]$Python)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot
. (Join-Path $root 'scripts/m4_dds_entry.ps1')
$null=New-Item -ItemType Directory -Path $Out
$fixture=Join-Path $Out '한글 공백 프로젝트';$null=New-Item -ItemType Directory -Path (Join-Path $fixture 'scripts')
$names=@('scripts/m4_dds_entry.ps1','scripts/m4_scenario_dds_bootstrap.bash','scripts/run_m4_scenario_dds_environment.py','scripts/invoke_m4_scenario_dds.ps1')
$hashes=@{};foreach($n in ($names+@('scripts/check_m4_scenario_dds.py'))){Copy-Item -LiteralPath (Join-Path $root $n) -Destination (Join-Path $fixture $n);$hashes[$n]=(Get-FileHash -LiteralPath (Join-Path $fixture $n)).Hash.ToLowerInvariant()}
$cases=@(@{name='A_explicit_163';profile='a163';count=163;pass=$true},@{name='default_10';profile=$null;count=10;pass=$true},
 @{name='default_cannot_expand';profile=$null;count=163;pass=$false},@{name='A_cannot_claim_partial';profile='a163';count=10;pass=$false},
 @{name='unknown_profile';profile='B';count=163;pass=$false},@{name='consumed_A';profile='a163';count=163;pass=$false})
$results=@()
foreach($case in $cases){
 $output=Join-Path $fixture ('results/'+$case.name);$null=New-Item -ItemType Directory -Path $output
 $scope=@{wsl_new_start_max=1;ros_children=2;sessions=1;samples_max=$case.count;case_seconds=40;retries=0;carla=0;uac=0;install=0;system_changes=0}
 $a=@{approved=$true;phase1_status='PASS';approval_id='OFFLINE_FIXTURE_NOT_AUTHORIZATION';user_confirmation='TEST ONLY';entry_session_id='m4dds-entry-offline36';scope=$scope;entry_sha256=$hashes;source_manifest=@{'scripts/check_m4_scenario_dds.py'=$hashes['scripts/check_m4_scenario_dds.py']}}
 if($case.profile){$a.test_profile=$case.profile}
 $approval=Join-Path $output 'approval.json';[IO.File]::WriteAllText($approval,($a|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
 if($case.name -eq 'consumed_A'){[IO.File]::WriteAllText(($approval+'.used.json'),'OFFLINE USED')}
 $accepted=$false;$errorText=$null
 try{
  $p=New-DdsEntryPlan -ProjectRoot $fixture -ApprovalPath $approval -OutputDirectory $output -EntrySession $a.entry_session_id -WslExecutable $Python -ScriptPath (Join-Path $fixture 'scripts/run_m4_scenario_dds_environment.py')
  $child=New-DdsEntryProcess $p # No Start, no WSL call.
  if($child.StartInfo.ArgumentList.Count -ne 23 -or $child.StartInfo.ArgumentList[2] -cne '--exec'){throw 'BOOTSTRAP_CONTRACT_CHANGED'}
  $accepted=$true
 }catch{$errorText=$_.Exception.Message}
 $results+=@{name=$case.name;status=if($accepted -eq $case.pass){'PASS'}else{'FAIL'};accepted=$accepted;error=$errorText}
}
$v=@{tests=$results.Count;failures=@($results|Where-Object status -ne 'PASS').Count;results=$results;actual_wsl=0;actual_dds=0}
[IO.File]::WriteAllText((Join-Path $Out 'powershell-tests.json'),($v|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false));$v|ConvertTo-Json -Depth 8
if($v.failures){exit 1};exit 0
