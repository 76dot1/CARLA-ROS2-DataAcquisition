# Functions only. Official Live3 caller has already checked authority/manifest/Windows setup.
function Test-M4RpcWorldId($Value) {
 # CARLA World::GetId is uint64_t. JSON above Int64.MaxValue becomes BigInteger.
 # Preserve the exact integer; never coerce strings, floats, bool or null to an ID.
 $integer=($Value -is [int] -or $Value -is [long] -or $Value -is [uint32] -or
           $Value -is [uint64] -or $Value -is [System.Numerics.BigInteger])
 return ($integer -and $Value -ge 0 -and
         [System.Numerics.BigInteger]$Value -le [System.Numerics.BigInteger][uint64]::MaxValue)
}

function Invoke-M4ReadOnlyRpcChild([string]$RunId,[string]$Root) {
 $state=(& wsl.exe --list --verbose 2>&1|Out-String).Replace([string][char]0,'')
 if($LASTEXITCODE -ne 0 -or $state -notmatch 'Ubuntu-22.04\s+Running'){throw 'RPC_REQUIRES_EXISTING_UBUNTU_HOLDER'}
 $script=Join-Path $Root 'scripts/m4_readonly_rpc_probe.py'
 if(-not(Test-Path -LiteralPath $script -PathType Leaf)){throw 'RPC_SCRIPT_MISSING'}
 $wslPath='/mnt/'+$script.Substring(0,1).ToLower()+$script.Substring(2).Replace('\','/')
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName='wsl.exe';$info.UseShellExecute=$false
 $info.CreateNoWindow=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 # GNU timeout owns this one read-only child; it never targets any other session.
 $argv=@('-d','Ubuntu-22.04','--exec','/usr/bin/timeout','--signal=TERM','--kill-after=2s','12s',
 '/home/WSL_USER/.venvs/m4-scenario-runner-0916/bin/python','-u','-B',$wslPath,'--run-id',$RunId,'--host','172.29.80.1','--port','2000')
 foreach($arg in $argv){$info.ArgumentList.Add($arg)}
 $p=[Diagnostics.Process]::new();$p.StartInfo=$info
 if(-not $p.Start()){throw 'RPC_CHILD_START_FAILED'}
 $stdout=$p.StandardOutput.ReadToEndAsync();$stderr=$p.StandardError.ReadToEndAsync()
 if(-not $p.WaitForExit(16000)){
  return [pscustomobject]@{Pid=$p.Id;ExitCode=-1;Closed=$false;Arguments=$argv;Error='RPC_CHILD_NOT_CLOSED_NO_RETRY';Reply=$null}
 }
 $r=@{Pid=$p.Id;ExitCode=$p.ExitCode;Closed=$true;Arguments=$argv;Stdout=$stdout.GetAwaiter().GetResult();Stderr=$stderr.GetAwaiter().GetResult();Reply=$null}
 $p.Dispose()
 if($r.ExitCode -in @(0,1)){
  try{$r.Reply=$r.Stdout|ConvertFrom-Json -DateKind String}catch{$r.ParseError=$_.Exception.Message}
 }
 return [pscustomobject]$r
}

function Invoke-M4RpcPreparation($Receipt,$Supervisor,$Before,[type]$EnumType,[string]$RunId,
 [scriptblock]$ReadSnapshot,[scriptblock]$Clock,[scriptblock]$Wait,[scriptblock]$Save,[scriptblock]$Probe) {
 $index=0
 try {
  if($RunId -cnotmatch '^m4sr-live3-[a-f0-9]{32}$' -or $Supervisor.RunId -cne $RunId){throw 'RPC_RUN_BINDING_MISMATCH'}
  while($true){
   if(((& $Clock)-[DateTimeOffset]::Parse($Receipt.CreatedAt)).TotalSeconds -ge 300){throw 'PREPARATION_DEADLINE_300'}
   $snap=& $ReadSnapshot
   & $Save ('rpc-os-'+$index+'.json') $snap
   $os=Get-M3PreparationAssessment $snap $Receipt $Supervisor $Before $EnumType $true 'LIVE_OS_OBSERVATION_ONLY'
   $owned=Get-M3PreparationAssessment $snap $Receipt $Supervisor $Before $EnumType $true 'LIVE_RPC_OWNERSHIP' -RpcOwnershipCheck
   & $Save ('rpc-ownership-'+$index+'.json') @{Os=$os;Ownership=$owned}
   if($owned.Status -ceq 'BLOCKED_PRECHECK'){throw ($owned.Reasons -join ';')}
   if($owned.ReadyForRpcProbe -and ((& $Clock)-[DateTimeOffset]::Parse($Receipt.CreatedAt)).TotalSeconds -lt 284){
    $child=& $Probe
    & $Save ('rpc-child-'+$index+'.json') $child
    # Native timeout/unknown termination is a terminal failure, not a readiness retry.
    if($child.ExitCode -notin @(0,1)){throw 'RPC_CHILD_ABNORMAL_EXIT'}
    if($null -eq $child.Reply){throw 'RPC_CHILD_OUTPUT_INVALID'}
    if($child.ExitCode -eq 1 -and $child.Reply.error -like 'ValueError:*'){throw 'RPC_IDENTITY_MISMATCH'}
    $after=& $ReadSnapshot
    & $Save ('rpc-os-after-'+$index+'.json') $after
    $check=Get-M3PreparationAssessment $after $Receipt $Supervisor $Before $EnumType $true 'LIVE_RPC_OWNERSHIP' -RpcOwnershipCheck
    if(-not $check.ReadyForRpcProbe -or $check.Status -ceq 'BLOCKED_PRECHECK'){throw 'RPC_POST_OWNERSHIP_NOT_VERIFIED'}
    if(((& $Clock)-[DateTimeOffset]::Parse($Receipt.CreatedAt)).TotalSeconds -ge 300){throw 'PREPARATION_DEADLINE_300'}
    if($child.ExitCode -eq 0){
     $v=$child.Reply
     if($v.status -cne 'PASS' -or $v.run_id -cne $RunId -or $v.host -cne '172.29.80.1' -or $v.port -ne 2000 -or
        $v.client_version -cne '0.9.16' -or $v.server_version -cne '0.9.16' -or ($v.map_raw -split '/')[-1] -cne 'Town02' -or
        -not (Test-M4RpcWorldId $v.world_id) -or @($v.mutation_calls).Count -ne 0){throw 'RPC_RESPONSE_BINDING_INVALID'}
     $r=@{Status='RPC_PREPARATION_GATE_PASS';AllowRpcProbe=$true;RpcStatus='PASS';ExitCode=0;RunId=$RunId;
        Last=$check;OsObservation=$os;Rpc=$v;Scope='READ_ONLY_RPC_AND_OWNED_OS'}
     & $Save 'gate.json' $r;return $r
    }
   }
   $index++; & $Wait
  }
 }catch{
  $r=@{Status='BLOCKED_PRECHECK';AllowRpcProbe=$false;RpcStatus='NOT_VERIFIED';ExitCode=1;Error=$_.Exception.Message;RunId=$RunId}
  & $Save 'gate.json' $r;return $r
 }
}
