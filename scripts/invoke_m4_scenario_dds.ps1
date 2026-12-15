# Validated file bootstrap. Default is offline Plan; actual execution needs new approval.
param([Parameter(Mandatory)][string]$ApprovalPath,
      [Parameter(Mandatory)][string]$OutputDirectory,
      [Parameter(Mandatory)][string]$EntrySession,
      [switch]$ExecuteApproved)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot
. (Join-Path $PSScriptRoot 'm4_dds_entry.ps1')
$plan=New-DdsEntryPlan -ProjectRoot $root -ApprovalPath $ApprovalPath -OutputDirectory $OutputDirectory -EntrySession $EntrySession -WslExecutable (Get-Command wsl.exe -ErrorAction Stop).Source -ScriptPath (Join-Path $PSScriptRoot 'run_m4_scenario_dds_environment.py')
Assert-DdsEntryArguments $plan
if(-not $ExecuteApproved){$plan|ConvertTo-Json -Depth 6;exit 0}
$out=$plan.Output
$holdOut=Join-Path $out 'wsl-01'
function Record($name,$value){
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($value|ConvertTo-Json -Depth 20))
 $s=[IO.File]::Open((Join-Path $out $name),[IO.FileMode]::CreateNew)
 try{$s.Write($bytes,0,$bytes.Length)}finally{$s.Dispose()}
}
function Wsl-Path($path){
 $p=[IO.Path]::GetFullPath($path)
 if($p -notmatch '^([A-Za-z]):\\(.*)$'){throw 'DRIVE_PATH_REQUIRED'}
 '/mnt/'+$Matches[1].ToLowerInvariant()+'/'+$Matches[2].Replace('\','/')
}
function State($stage){
 $r=& wsl.exe --list --verbose 2>&1;$code=$LASTEXITCODE
 $value=($r|Out-String).Replace([string][char]0,'')
 $match=[regex]::Match($value,'Ubuntu-22\.04\s+(Running|Stopped)\s+2')
 $state=if($match.Success){$match.Groups[1].Value}else{'UNKNOWN'}
 Record ('wsl-state-'+$stage+'.json') @{UTC=[DateTimeOffset]::UtcNow.ToString('o');ExitCode=$code;Text=$value;State=$state}
 if($code -ne 0 -or $state -eq 'UNKNOWN'){throw 'DISTRIBUTION_STATE_NOT_VERIFIED'}
 return $state
}
function Create-Owned($arguments){
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName='wsl.exe';$info.UseShellExecute=$false;$info.CreateNoWindow=$true
 $info.RedirectStandardInput=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($arg in $arguments){$info.ArgumentList.Add($arg)}
 $p=[Diagnostics.Process]::new();$p.StartInfo=$info
 return $p
}
$holder=$null;$runner=$null;$holderOut=$null;$holderErr=$null;$runnerOut=$null;$runnerErr=$null
$errorText=$null;$exitCode=1;$startCount=0;$smokeInvocations=0;$holderExit=$null;$runnerExit=$null
try{
 if(Test-Path -LiteralPath (Join-Path $out 'phase2-windows-entered.json')){throw 'NO_AUTOMATIC_RETRY'}
 $approval=Get-Content -LiteralPath ($plan.Approval) -Raw|ConvertFrom-Json
 $batch=($approval.PSObject.Properties.Name -contains 'test_profile') -and $approval.test_profile -cin @('c_batch','phase_dds_test5_v1','phase_brake_only_c7_v1')
 if($approval.approved -ne $true -or (-not $batch -and ($approval.scope.sessions -ne 1 -or $approval.scope.ros_children -ne 2))){throw 'APPROVAL_SCOPE'}
 $holderSeconds=if($batch){1200}else{300}
 $runnerMilliseconds=if($batch){900000}else{110000}
 Record 'phase2-windows-entered.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');WindowsOwnerPID=$PID;Approval=$approval.approval_id}
 if(Test-Path -LiteralPath $holdOut){throw 'HOLDER_OUTPUT_ALREADY_EXISTS'}
 $null=New-Item -ItemType Directory -Path $holdOut
 $initial=State 'before'
 $startCount=if($initial -ceq 'Stopped'){1}else{0}
 $holdScript=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-26/hold_session.py'
 $argsHold=@('-d','Ubuntu-22.04','--exec','/usr/bin/python3','-u','-B',(Wsl-Path $holdScript),(Wsl-Path $holdOut),[string]$holderSeconds)
 Record 'holder-start-attempt.json' @{Arguments=$argsHold;InitialState=$initial;NewBoots=$startCount;MaxLifetimeSeconds=$holderSeconds}
 $holder=Create-Owned $argsHold
 if(-not $holder.Start()){throw 'HOLDER_START_FAILED'}
 $holderOut=$holder.StandardOutput.ReadToEndAsync();$holderErr=$holder.StandardError.ReadToEndAsync()
 Record 'holder-start.json' @{PID=$holder.Id;StartUTC=$holder.StartTime.ToUniversalTime().ToString('o')}
 $deadline=[DateTimeOffset]::UtcNow.AddSeconds(35)
 while(-not (Test-Path -LiteralPath (Join-Path $holdOut 'linux-network.json'))){
  if($holder.HasExited){throw 'HOLDER_EXIT_BEFORE_READY'}
  if([DateTimeOffset]::UtcNow -gt $deadline){throw 'HOLDER_READY_TIMEOUT'}
  Start-Sleep -Milliseconds 50
 }
 $network=Get-Content -LiteralPath (Join-Path $holdOut 'linux-network.json') -Raw|ConvertFrom-Json
 if($network.status -cne 'COLLECTED_HOLDING' -or $holder.HasExited){throw 'HOLDER_NOT_READY'}
 if((State 'before-smoke') -cne 'Running'){throw 'HOLDER_LOST_NO_RESTART'}
 $argsRun=@($plan.Arguments)
 Record 'phase2-invocation.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Arguments=$argsRun;SmokeSessionLimit=$approval.scope.sessions;ROSChildLimit=$approval.scope.ros_children;Retry=0}
 if($holder.HasExited){throw 'HOLDER_LOST_NO_RESTART'}
 $runner=New-DdsEntryProcess $plan
 if(-not $runner.Start()){throw 'ENVIRONMENT_RUNNER_START_FAILED'}
 $smokeInvocations=1
 $runner.StandardInput.Close()
 $runnerOut=$runner.StandardOutput.ReadToEndAsync();$runnerErr=$runner.StandardError.ReadToEndAsync()
 Record 'phase2-process-start.json' @{PID=$runner.Id;StartUTC=$runner.StartTime.ToUniversalTime().ToString('o')}
 if(-not $runner.WaitForExit($runnerMilliseconds)){throw 'ENVIRONMENT_AND_SMOKE_RUNNER_TIMEOUT_NO_RETRY'}
 $runnerExit=$runner.ExitCode
 [IO.File]::WriteAllText((Join-Path $out 'phase2-stdout.txt'),$runnerOut.Result,[Text.UTF8Encoding]::new($false))
 [IO.File]::WriteAllText((Join-Path $out 'phase2-stderr.txt'),$runnerErr.Result,[Text.UTF8Encoding]::new($false))
 if($holder.HasExited){throw 'HOLDER_EXITED_DURING_SMOKE'}
 $null=State 'after-smoke'
 $exitCode=$runnerExit
}catch{
 $errorText=$_.Exception.Message
}finally{
 if($holder -and $holderOut){
  if(-not $holder.HasExited){
   try{
    $bytes=[Text.Encoding]::UTF8.GetBytes("STOP`n")
    $holder.StandardInput.BaseStream.Write($bytes,0,$bytes.Length);$holder.StandardInput.BaseStream.Flush();$holder.StandardInput.Close()
    Record 'holder-stop-sent.json' @{PID=$holder.Id;UTC=[DateTimeOffset]::UtcNow.ToString('o');Bytes=@($bytes)}
   }catch{Record 'holder-stop-error.json' @{Error=$_.Exception.Message}}
  }
  if($holder.WaitForExit(10000)){
   $holderExit=$holder.ExitCode
   [IO.File]::WriteAllText((Join-Path $out 'holder-stdout.txt'),$holderOut.Result,[Text.UTF8Encoding]::new($false))
   [IO.File]::WriteAllText((Join-Path $out 'holder-stderr.txt'),$holderErr.Result,[Text.UTF8Encoding]::new($false))
  }
 }
 $runnerResidual=($runner -and $runnerOut -and -not $runner.HasExited)
 $holderResidual=($holder -and $holderOut -and -not $holder.HasExited)
 if($holderExit -ne 0 -or $errorText -or $runnerResidual -or $holderResidual){$exitCode=1}
 if((Test-Path -LiteralPath (Join-Path $out 'phase2-windows-entered.json')) -and -not (Test-Path -LiteralPath ($plan.Approval+'.used.json'))){
  Record 'approval.json.used.json' @{Status='CLOSED_AFTER_SINGLE_ATTEMPT';EntrySession=$EntrySession;WSLNewBoots=$startCount;Reason=$errorText;ActualRunCreated=$false}
 }
 Record 'phase2-windows-exit.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');ExitCode=$exitCode;Error=$errorText;
  WSLNewBoots=$startCount;EnvironmentRunnerInvocations=$smokeInvocations;RunnerExit=$runnerExit;HolderExit=$holderExit;
  OwnedWindowsRunnerResidual=[bool]$runnerResidual;OwnedWindowsHolderResidual=[bool]$holderResidual;Retry=0;CARLA=0;UAC=0}
}
exit $exitCode
