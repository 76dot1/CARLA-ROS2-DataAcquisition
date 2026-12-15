# Pure plan/validation functions. Dot-sourcing never runs WSL or starts a process.
Set-StrictMode -Version Latest
function ConvertTo-DdsWslPath([string]$Path){
 if([string]::IsNullOrWhiteSpace($Path) -or $Path -match '[\r\n]'){throw 'ENTRY_PATH_MISSING_OR_INVALID'}
 $full=[IO.Path]::GetFullPath($Path)
 if($full -notmatch '^([A-Za-z]):\\(.*)$'){throw 'ENTRY_LOCAL_DRIVE_PATH_REQUIRED'}
 return '/mnt/'+$Matches[1].ToLowerInvariant()+'/'+$Matches[2].Replace('\','/')
}
function Assert-DdsFile([string]$Path){
 if([string]::IsNullOrWhiteSpace($Path) -or -not (Test-Path -LiteralPath $Path -PathType Leaf)){throw 'ENTRY_REGULAR_FILE_REQUIRED'}
 $item=Get-Item -LiteralPath $Path
 if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'ENTRY_REPARSE_POINT_NOT_ALLOWED'}
 return $item.FullName
}
function New-DdsEntryPlan([string]$ProjectRoot,[string]$ApprovalPath,[string]$OutputDirectory,[string]$EntrySession,
                          [string]$WslExecutable,[string]$ScriptPath){
 $root=(Resolve-Path -LiteralPath $ProjectRoot -ErrorAction Stop).Path.TrimEnd('\')
 if(-not (Test-Path -LiteralPath $root -PathType Container)){throw 'ENTRY_ROOT_DIRECTORY_REQUIRED'}
 if($EntrySession -notmatch '^m4dds-entry-[a-zA-Z0-9-]+$'){throw 'ENTRY_SESSION_INVALID'}
 $expected=[IO.Path]::GetFullPath((Join-Path $root 'scripts/run_m4_scenario_dds_environment.py'))
 $script=Assert-DdsFile $ScriptPath
 if($script -cne $expected -or $script -ceq $root){throw 'ENTRY_SCRIPT_NOT_EXPECTED_FILE'}
 $bootstrap=Assert-DdsFile (Join-Path $root 'scripts/m4_scenario_dds_bootstrap.bash')
 $wsl=Assert-DdsFile $WslExecutable
 $approvalFile=Assert-DdsFile $ApprovalPath
 $output=[IO.Path]::GetFullPath($OutputDirectory)
 if(-not $output.StartsWith($root+'\results\',[StringComparison]::OrdinalIgnoreCase)){throw 'ENTRY_OUTPUT_OUTSIDE_RESULTS'}
 if($approvalFile -cne (Join-Path $output 'approval.json')){throw 'ENTRY_APPROVAL_OUTPUT_MISMATCH'}
 if((Test-Path -LiteralPath ($approvalFile+'.used.json')) -or (Test-Path -LiteralPath (Join-Path $output 'phase2-windows-entered.json'))){throw 'ENTRY_APPROVAL_USED_NO_RETRY'}
 $approval=Get-Content -LiteralPath $approvalFile -Raw -Encoding utf8|ConvertFrom-Json
 $phaseC7=($approval.PSObject.Properties.Name -contains 'test_profile') -and $approval.test_profile -ceq 'phase_brake_only_c7_v1'
 $phaseReplay=($approval.PSObject.Properties.Name -contains 'test_profile') -and $approval.test_profile -ceq 'phase163_original_test_v1'
 $phaseTest=($approval.PSObject.Properties.Name -contains 'test_profile') -and $approval.test_profile -cin @('phase_dds_test5_v1','phase163_original_test_v1','phase_brake_only_c7_v1')
 if($approval.PSObject.Properties.Name -contains 'time_contract' -and $approval.time_contract -cne 'legacy' -and -not $phaseTest){throw 'ACTUAL_PHASE_PROTOCOL_DISABLED'}
 if($approval.approved -ne $true -or $approval.phase1_status -cne 'PASS' -or
    $approval.entry_session_id -cne $EntrySession -or [string]::IsNullOrWhiteSpace($approval.approval_id) -or
    [string]::IsNullOrWhiteSpace($approval.user_confirmation)){throw 'ENTRY_FRESH_APPROVAL_REQUIRED'}
 $limits=@{wsl_new_start_max=1;ros_children=2;sessions=1;samples_max=10;case_seconds=40;retries=0;carla=0;uac=0;install=0;system_changes=0}
 $profile=if($approval.PSObject.Properties.Name -contains 'test_profile'){$approval.test_profile}else{'smoke10'}
 if($phaseTest){
  $pc=$approval.phase_test_contract
  $pcVersion=if($phaseC7){'resume53-phase-c7-v1'}elseif($phaseReplay){'resume50-phase163-v1'}else{'resume49-phase-test-v1'}
  $pcCases=if($phaseC7){'C01,C05,C09-PREPARE,C09-REQUEST,C10,C11,C12'}elseif($phaseReplay){'PHASE163'}else{'NORMAL3,PARK_MISSING,BEGIN_DELAY,END_MISSING,ACK_AFTER_ABORT'}
  $pcFields=if($phaseReplay){14}else{7}
  if($approval.time_contract -cne 'sr_step_bound_v1' -or $pc.version -cne $pcVersion -or
     $pc.time_contract -cne 'sr_step_bound_v1' -or $pc.world_kind -cne 'TEST_DOUBLE' -or $pc.actuation_kind -cne 'TEST_DOUBLE' -or
     $pc.carla_enabled -isnot [bool] -or $pc.carla_enabled -ne $false -or @($pc.PSObject.Properties).Count -ne $pcFields -or
     ($pc.cases -join ',') -cne $pcCases){throw 'PHASE_TEST_PROFILE_OR_BUDGET'}
  $pl=@{startup_seconds=8;case_seconds=40;cleanup_seconds=7;batch_seconds=600;holder_seconds=1200;control_request_publish_max=3;control_reply_publish_max=3;phase_request_publish_max=9;phase_ack_publish_max=9;hello_max=1;ready_max=1;negative_drain_seconds=2;cleanup_messages_max=1}
  if($phaseReplay){
   $pl.batch_seconds=40;$pl.holder_seconds=300;$pl.control_request_publish_max=163;$pl.control_reply_publish_max=163
   $pl.phase_request_publish_max=489;$pl.phase_ack_publish_max=489;$pl.negative_drain_seconds=0
   if($pc.timing_sha256 -cne '1f0ae6967f0043915bedd9a7866cea9ea9fb5f1f39abe3aa5754c51dd49b76b4' -or
      $pc.mapping -cne 'saved_input_provided_after_park_ack' -or $pc.intervals -ne 162 -or $pc.fidelity_tolerance_s -ne .010 -or $pc.arithmetic_epsilon_s -ne 1e-9 -or
      $pc.no_catchup -cne 'max_fixed_target_previous_actual_plus_original_gap' -or
      $pc.fidelity_failure -cne 'latch_and_continue_only_while_safe'){throw 'PHASE163_TIMING_CONTRACT'}
  }
  if(@($pc.limits.PSObject.Properties).Count -ne $pl.Count){throw 'PHASE_TEST_PROFILE_OR_BUDGET'}
  foreach($k in $pl.Keys){if($pc.limits.$k -ne $pl[$k]){throw 'PHASE_TEST_PROFILE_OR_BUDGET'}}
  if($phaseReplay){$limits.samples_max=163}else{
   $limits.ros_children=if($phaseC7){14}else{10};$limits.sessions=if($phaseC7){7}else{5};$limits.samples_max=3;$limits.concurrency=1;$limits.holder_seconds=1200;$limits.request_publish_max=3
  }
 }
 if($profile -ceq 'c_fault'){
  $c=@{version='resume42-c01-v1';case_id='C01';normal_prefix=2;fault_request='request-3';fault_layer='reply_publish_boundary';fault='drop_one_reply';sessions=1;retries=0}
  if($approval.PSObject.Properties.Name -cnotcontains 'case_id' -or $approval.case_id -cne 'C01' -or
     $approval.PSObject.Properties.Name -cnotcontains 'c_contract' -or @($approval.c_contract.PSObject.Properties).Count -ne $c.Count){throw 'ENTRY_C01_CONTRACT_NOT_VERIFIED'}
  foreach($k in $c.Keys){if($approval.c_contract.PSObject.Properties.Name -cnotcontains $k -or $approval.c_contract.$k -cne $c[$k]){throw 'ENTRY_C01_CONTRACT_NOT_VERIFIED'}}
  $limits.samples_max=3
 }
 if($profile -ceq 'c_batch'){
  $bc=$approval.batch_contract
  $remaining=$bc.version -ceq 'resume44-remaining-v1'
  $cases=if($remaining){@('C11','C12','C13')}else{@(2..13|ForEach-Object { 'C{0:00}' -f $_ })}
  $sessionLimit=if($remaining){3}else{12};$childLimit=2*$sessionLimit
  if($bc.version -cnotin @('resume43-batch-v1','resume44-remaining-v1') -or ($bc.cases -join ',') -cne ($cases -join ',') -or
     $bc.normal_prefix -ne 2 -or $bc.sessions_max -ne $sessionLimit -or $bc.ros_children_per_session -ne 2 -or
     $bc.request_publish_max -ne 10 -or $bc.automatic_retry -ne 0 -or @($bc.PSObject.Properties).Count -ne 7){throw 'ENTRY_C_BATCH_CONTRACT'}
  $limits.ros_children=$childLimit;$limits.sessions=$sessionLimit;$limits.concurrency=1;$limits.holder_seconds=1200;$limits.request_publish_max=10
 }
 if($profile -cnotin @('smoke10','a163','b163_original','c_fault','c_batch','phase_dds_test5_v1','phase163_original_test_v1','phase_brake_only_c7_v1')){throw 'ENTRY_TEST_PROFILE'}
 if($profile -cin @('a163','b163_original')){$limits.samples_max=163}
 if($profile -ceq 'b163_original'){
  $limits.intervals_max=162
  $b=@{version='resume39-b-v1';timing_sha256='1f0ae6967f0043915bedd9a7866cea9ea9fb5f1f39abe3aa5754c51dd49b76b4';intervals_max=162;fidelity_tolerance_s=0.010;core_active_seconds=25;schedule='first_publish_plus_original_offsets';no_catchup='previous_publish_plus_original_gap'}
  if($approval.PSObject.Properties.Name -cnotcontains 'b_contract' -or @($approval.b_contract.PSObject.Properties).Count -ne $b.Count){throw 'ENTRY_B_CONTRACT'}
  foreach($k in $b.Keys){if($approval.b_contract.$k -cne $b[$k]){throw 'ENTRY_B_CONTRACT'}}
  $timing=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-37/original-timing-schedule.json'
  if(-not (Test-Path -LiteralPath $timing -PathType Leaf) -or (Get-FileHash -LiteralPath $timing -Algorithm SHA256).Hash.ToLowerInvariant() -cne $b.timing_sha256){throw 'ENTRY_B_TIMING_HASH'}
 }
 if(@($approval.scope.PSObject.Properties).Count -ne $limits.Count){throw 'ENTRY_SCOPE'}
 foreach($k in $limits.Keys){if($approval.scope.$k -ne $limits[$k]){throw 'ENTRY_SCOPE'}}
 foreach($n in @('scripts/m4_dds_entry.ps1','scripts/m4_scenario_dds_bootstrap.bash','scripts/run_m4_scenario_dds_environment.py','scripts/invoke_m4_scenario_dds.ps1')){
  $actual=(Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $root $n)).Hash.ToLowerInvariant()
  if($approval.entry_sha256.$n -cne $actual){throw 'ENTRY_SOURCE_CHANGED'}
 }
 # Full Scenario manifest equality is also checked by the unchanged Python supervisor.
 if(@($approval.source_manifest.PSObject.Properties).Count -lt 1){throw 'ENTRY_CORE_MANIFEST_MISSING'}
 foreach($prop in $approval.source_manifest.PSObject.Properties){
  $actual=(Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $root $prop.Name)).Hash.ToLowerInvariant()
  if($prop.Value -cne $actual){throw 'ENTRY_CORE_SOURCE_CHANGED'}
 }
 $wroot=ConvertTo-DdsWslPath $root;$wscript=ConvertTo-DdsWslPath $script
 $arguments=@('-d','Ubuntu-22.04','--exec','/bin/bash','--noprofile','--norc',
  (ConvertTo-DdsWslPath $bootstrap),'--python','/usr/bin/python3','--script',$wscript,
  '--project-root',$wroot,'--output',(ConvertTo-DdsWslPath $output),
  '--approval',(ConvertTo-DdsWslPath $approvalFile),'--entry-session',$EntrySession,
  '--setup','/opt/ros/humble/setup.bash','--mode','approved-smoke')
 return [pscustomobject]@{Executable=$wsl;Arguments=$arguments;WorkingDirectory=$root;
  Script=$script;WslScript=$wscript;Output=$output;Approval=$approvalFile;EntrySession=$EntrySession;ApprovalId=$approval.approval_id}
}
function Assert-DdsEntryArguments($Plan){
 $a=@($Plan.Arguments)
 if($a.Count -ne 23 -or $a[0] -cne '-d' -or $a[1] -cne 'Ubuntu-22.04' -or $a[2] -cne '--exec' -or
    $a[3] -cne '/bin/bash' -or $a[4] -cne '--noprofile' -or $a[5] -cne '--norc' -or
    $a[7] -cne '--python' -or $a[8] -cne '/usr/bin/python3' -or $a[9] -cne '--script' -or
    $a[10] -cne $Plan.WslScript -or $a[11] -cne '--project-root' -or
    $a[12] -cne (ConvertTo-DdsWslPath $Plan.WorkingDirectory) -or $a[13] -cne '--output' -or
    $a[14] -cne (ConvertTo-DdsWslPath $Plan.Output) -or $a[15] -cne '--approval' -or
    $a[16] -cne (ConvertTo-DdsWslPath $Plan.Approval) -or $a[17] -cne '--entry-session' -or
    $a[18] -cne $Plan.EntrySession -or $a[19] -cne '--setup' -or
    $a[20] -cne '/opt/ros/humble/setup.bash' -or $a[21] -cne '--mode' -or $a[22] -cne 'approved-smoke'){
  throw 'ENTRY_ARGUMENT_ORDER_OR_VALUE'
 }
 if($a[6] -cne (ConvertTo-DdsWslPath (Join-Path $Plan.WorkingDirectory 'scripts/m4_scenario_dds_bootstrap.bash'))){throw 'ENTRY_BOOTSTRAP_CHANGED'}
 $null=Assert-DdsFile $Plan.Executable;$null=Assert-DdsFile $Plan.Script
 if($Plan.WslScript -cne (ConvertTo-DdsWslPath $Plan.Script)){throw 'ENTRY_PATH_MAPPING_CHANGED'}
}
function New-DdsEntryProcess($Plan){
 Assert-DdsEntryArguments $Plan
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName=$Plan.Executable;$info.UseShellExecute=$false;$info.CreateNoWindow=$true
 $info.WorkingDirectory=$Plan.WorkingDirectory
 $info.RedirectStandardInput=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($arg in $Plan.Arguments){$info.ArgumentList.Add($arg)}
 $p=[Diagnostics.Process]::new();$p.StartInfo=$info
 return $p # Caller owns Start and bounded cleanup; this function never starts.
}
