param([Parameter(Mandatory)][string]$Out,[Parameter(Mandatory)][string]$Python)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot
. (Join-Path $root 'scripts/m4_dds_entry.ps1')
$null=New-Item -ItemType Directory -Path $Out
$fixture=Join-Path $Out 'OFFLINE 한글 C 프로젝트'
$null=New-Item -ItemType Directory -Path (Join-Path $fixture 'scripts')
$output=Join-Path $fixture 'results/offline';$null=New-Item -ItemType Directory -Path $output
$files=@('scripts/m4_dds_entry.ps1','scripts/invoke_m4_scenario_dds.ps1','scripts/run_m4_scenario_dds_environment.py','scripts/m4_scenario_dds_bootstrap.bash')
$hashes=@{}
foreach($f in $files){Copy-Item -LiteralPath (Join-Path $root $f) -Destination (Join-Path $fixture $f);$hashes[$f]=(Get-FileHash (Join-Path $fixture $f)).Hash.ToLowerInvariant()}
$approval=Join-Path $output 'approval.json'
$a=@{approved=$true;phase1_status='PASS';approval_id='OFFLINE40_NOT_AUTHORIZATION';user_confirmation='TEST DOUBLE ONLY';entry_session_id='m4dds-entry-offline40';test_profile='c_fault';case_id='C01';entry_sha256=$hashes}
$argsPlan=@{ProjectRoot=$fixture;ApprovalPath=$approval;OutputDirectory=$output;EntrySession='m4dds-entry-offline40';WslExecutable=$Python;ScriptPath=(Join-Path $fixture 'scripts/run_m4_scenario_dds_environment.py')}
$results=[Collections.Generic.List[object]]::new()
foreach($case in @('C01','C13','ALL')){
 $a.case_id=$case
 [IO.File]::WriteAllText($approval,($a|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
 $errorMessage=$null
 try{$null=New-DdsEntryPlan @argsPlan}catch{$errorMessage=$_.Exception.Message}
 $results.Add(@{case=$case;status=if($errorMessage -ceq 'ENTRY_C01_CONTRACT_NOT_VERIFIED'){'PASS'}else{'FAIL'};reason=$errorMessage})
}
$a.case_id='C01'
$a.c_contract=@{version='resume42-c01-v1';case_id='C01';normal_prefix=2;fault_request='request-3';fault_layer='reply_publish_boundary';fault='drop_one_reply';sessions=1;retries=0}
$a.scope=@{wsl_new_start_max=1;ros_children=2;sessions=1;samples_max=3;case_seconds=40;retries=0;carla=0;uac=0;install=0;system_changes=0}
$a.source_manifest=@{'scripts/m4_dds_entry.ps1'=$hashes['scripts/m4_dds_entry.ps1']}
foreach($case in @('valid-C01','other-case','old-contract','budget4','retry1','source-change','used')){
 $copy=$a|ConvertTo-Json -Depth 8|ConvertFrom-Json
 switch($case){
  'other-case' {$copy.case_id='C02'}
  'old-contract' {$copy.c_contract.version='resume40-c-v1'}
  'budget4' {$copy.scope.samples_max=4}
  'retry1' {$copy.scope.retries=1}
  'source-change' {$copy.source_manifest.'scripts/m4_dds_entry.ps1'='wrong'}
  'used' {[IO.File]::WriteAllText($approval+'.used.json','OFFLINE_ONLY',[Text.UTF8Encoding]::new($false))}
 }
 [IO.File]::WriteAllText($approval,($copy|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
 $failure=$null
 try{$plan=New-DdsEntryPlan @argsPlan;Assert-DdsEntryArguments $plan}catch{$failure=$_.Exception.Message}
 $ok=if($case -ceq 'valid-C01'){$null -eq $failure}else{$null -ne $failure}
 $results.Add(@{case=$case;status=if($ok){'PASS'}else{'FAIL'};reason=$failure})
}
$tokens=$null;$parseErrors=$null
$null=[Management.Automation.Language.Parser]::ParseFile((Join-Path $root 'scripts/m4_dds_entry.ps1'),[ref]$tokens,[ref]$parseErrors)
$results.Add(@{case='PowerShell_parse';status=if($parseErrors.Count -eq 0){'PASS'}else{'FAIL'}})
$summary=@{tests=$results.Count;failures=@($results|Where-Object status -ne 'PASS').Count;results=@($results);WSL=0;actual_DDS=0;process_start=0}
[IO.File]::WriteAllText((Join-Path $Out 'powershell-tests.json'),($summary|ConvertTo-Json -Depth 8),[Text.UTF8Encoding]::new($false))
$summary|ConvertTo-Json -Depth 8
if($summary.failures){exit 1};exit 0
