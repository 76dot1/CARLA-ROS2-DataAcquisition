param([Parameter(Mandatory)][string]$Out,[Parameter(Mandatory)][string]$Python)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot
. (Join-Path $root 'scripts/m4_dds_entry.ps1')
$fixture=Join-Path $Out 'OFFLINE 한글 remaining';$null=New-Item -ItemType Directory -Path (Join-Path $fixture 'scripts')
$output=Join-Path $fixture 'results/offline';$null=New-Item -ItemType Directory -Path $output
$hashes=@{}
foreach($name in @('scripts/m4_dds_entry.ps1','scripts/invoke_m4_scenario_dds.ps1','scripts/run_m4_scenario_dds_environment.py','scripts/m4_scenario_dds_bootstrap.bash')){
 Copy-Item -LiteralPath (Join-Path $root $name) -Destination (Join-Path $fixture $name)
 $hashes[$name]=(Get-FileHash (Join-Path $fixture $name)).Hash.ToLowerInvariant()
}
$a=@{approved=$true;phase1_status='PASS';approval_id='OFFLINE44_NOT_AUTHORIZATION';user_confirmation='TEST DOUBLE ONLY';
 entry_session_id='m4dds-entry-offline44';test_profile='c_batch';entry_sha256=$hashes;source_manifest=$hashes;
 scope=@{wsl_new_start_max=1;ros_children=6;sessions=3;samples_max=10;case_seconds=40;retries=0;carla=0;uac=0;install=0;system_changes=0;concurrency=1;holder_seconds=1200;request_publish_max=10};
 batch_contract=@{version='resume44-remaining-v1';cases=@('C11','C12','C13');normal_prefix=2;sessions_max=3;ros_children_per_session=2;request_publish_max=10;automatic_retry=0}}
$approval=Join-Path $output 'approval.json'
$argsPlan=@{ProjectRoot=$fixture;ApprovalPath=$approval;OutputDirectory=$output;EntrySession='m4dds-entry-offline44';WslExecutable=$Python;ScriptPath=(Join-Path $fixture 'scripts/run_m4_scenario_dds_environment.py')}
$rows=@()
foreach($case in @('valid','C10','reorder','old-version','sessions4','children7','request11','retry1','changed-source','used')){
 $copy=$a|ConvertTo-Json -Depth 12|ConvertFrom-Json
 switch($case){
  'C10' {$copy.batch_contract.cases[0]='C10'}
  'reorder' {$copy.batch_contract.cases[0]='C12';$copy.batch_contract.cases[1]='C11'}
  'old-version' {$copy.batch_contract.version='resume43-batch-v1'}
  'sessions4' {$copy.scope.sessions=4}
  'children7' {$copy.scope.ros_children=7}
  'request11' {$copy.scope.request_publish_max=11}
  'retry1' {$copy.scope.retries=1}
  'changed-source' {$copy.entry_sha256.'scripts/m4_dds_entry.ps1'='wrong'}
  'used' {[IO.File]::WriteAllText($approval+'.used.json','OFFLINE_ONLY')}
 }
 [IO.File]::WriteAllText($approval,($copy|ConvertTo-Json -Depth 12),[Text.UTF8Encoding]::new($false))
 $failure=$null
 try{$plan=New-DdsEntryPlan @argsPlan;Assert-DdsEntryArguments $plan}catch{$failure=$_.Exception.Message}
 $ok=if($case -ceq 'valid'){$null -eq $failure}else{$null -ne $failure}
 $rows+=@{case=$case;status=if($ok){'PASS'}else{'FAIL'};reason=$failure}
}
$result=@{tests=$rows.Count;failures=@($rows|Where-Object status -ne 'PASS').Count;results=$rows;WSL=0;ROS=0;process_start=0}
[IO.File]::WriteAllText((Join-Path $Out 'result.json'),($result|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
$result|ConvertTo-Json -Depth 8
if($result.failures){exit 1};exit 0
