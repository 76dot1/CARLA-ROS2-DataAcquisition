param([Parameter(Mandatory)][string]$Out,[Parameter(Mandatory)][string]$Python)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot
. (Join-Path $root 'scripts/m4_dds_entry.ps1')
$fixture=Join-Path $Out 'OFFLINE 한글 공백 프로젝트';$null=New-Item -ItemType Directory -Path (Join-Path $fixture 'scripts')
$hashes=@{}
foreach($n in @('scripts/m4_dds_entry.ps1','scripts/m4_scenario_dds_bootstrap.bash','scripts/run_m4_scenario_dds_environment.py','scripts/invoke_m4_scenario_dds.ps1','scripts/check_m4_scenario_dds.py')){
 Copy-Item -LiteralPath (Join-Path $root $n) -Destination (Join-Path $fixture $n)
 $hashes[$n]=(Get-FileHash -LiteralPath (Join-Path $fixture $n)).Hash.ToLowerInvariant()
}
$timingRelative='results/analysis/2026-10-12-m4-system-integration/resume-37/original-timing-schedule.json'
$timingCopy=Join-Path $fixture $timingRelative
$null=New-Item -ItemType Directory -Path (Split-Path $timingCopy) -Force
Copy-Item -LiteralPath (Join-Path $root $timingRelative) -Destination $timingCopy
$contract=@{version='resume39-b-v1';timing_sha256='1f0ae6967f0043915bedd9a7866cea9ea9fb5f1f39abe3aa5754c51dd49b76b4';intervals_max=162;fidelity_tolerance_s=0.010;core_active_seconds=25;schedule='first_publish_plus_original_offsets';no_catchup='previous_publish_plus_original_gap'}
$cases=@(@{name='B_no_contract';profile='b163_original';count=163;reason='ENTRY_B_CONTRACT'},
 @{name='B_explicit';profile='b163_original';count=163;reason=$null},
 @{name='B_bad_contract';profile='b163_original';count=163;reason='ENTRY_B_CONTRACT'},
 @{name='B_missing_interval_budget';profile='b163_original';count=163;reason='ENTRY_SCOPE'},
 @{name='B_used';profile='b163_original';count=163;reason='ENTRY_APPROVAL_USED_NO_RETRY'},
 @{name='B_without_explicit_profile';profile=$null;count=163;reason='ENTRY_SCOPE'},
 @{name='unknown_B';profile='B';count=163;reason='ENTRY_TEST_PROFILE'},
 @{name='A_unchanged';profile='a163';count=163;reason=$null},
 @{name='default_unchanged';profile=$null;count=10;reason=$null},
 @{name='A_used';profile='a163';count=163;reason='ENTRY_APPROVAL_USED_NO_RETRY'},
 @{name='A_changed_source_hash';profile='a163';count=163;reason='ENTRY_SOURCE_CHANGED'})
$results=@()
foreach($c in $cases){
 $output=Join-Path $fixture ('results/'+$c.name);$null=New-Item -ItemType Directory -Path $output
 $a=@{approved=$true;phase1_status='PASS';approval_id='OFFLINE_TEST_NOT_ACTUAL_APPROVAL';user_confirmation='TEST ONLY';entry_session_id='m4dds-entry-offline37';
 scope=@{wsl_new_start_max=1;ros_children=2;sessions=1;samples_max=$c.count;case_seconds=40;retries=0;carla=0;uac=0;install=0;system_changes=0};
 entry_sha256=$hashes.Clone();source_manifest=@{'scripts/check_m4_scenario_dds.py'=$hashes['scripts/check_m4_scenario_dds.py']}}
 if($c.profile){$a.test_profile=$c.profile}
 if($c.profile -ceq 'b163_original'){
  if($c.name -cne 'B_no_contract'){$a.b_contract=$contract.Clone()}
  if($c.name -cne 'B_missing_interval_budget'){$a.scope.intervals_max=162}
  if($c.name -ceq 'B_bad_contract'){$a.b_contract.fidelity_tolerance_s=1.0}
 }
 if($c.name -eq 'A_changed_source_hash'){$a.entry_sha256['scripts/m4_dds_entry.ps1']='not-a-hash'}
 $approval=Join-Path $output 'approval.json';[IO.File]::WriteAllText($approval,($a|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
 if($c.name -in @('B_used','A_used')){[IO.File]::WriteAllText(($approval+'.used.json'),'OFFLINE USED TEST')}
 $reason=$null
 try{
  $p=New-DdsEntryPlan -ProjectRoot $fixture -ApprovalPath $approval -OutputDirectory $output -EntrySession $a.entry_session_id -WslExecutable $Python -ScriptPath (Join-Path $fixture 'scripts/run_m4_scenario_dds_environment.py')
  Assert-DdsEntryArguments $p
 }catch{$reason=$_.Exception.Message}
 $results+=@{name=$c.name;status=$(if($reason -ceq $c.reason){'PASS'}else{'FAIL'});reason=$reason;expected=$c.reason}
}
$value=@{tests=$results.Count;failures=@($results|Where-Object status -ne 'PASS').Count;results=$results;WSLCalls=0;ProcessStarts=0;ActualApprovalCreated=$false}
[IO.File]::WriteAllText((Join-Path $Out 'result.json'),($value|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
$value|ConvertTo-Json -Depth 8
if($value.failures){exit 1};exit 0
