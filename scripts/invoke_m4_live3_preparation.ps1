# Existing resume59 holder/network/admin choreography, with a mandatory pre-WSL gate.
# Per-run holder/admin/readback/run-once artifacts remain fresh and separately reviewed.
[CmdletBinding()]
param([string]$RecordDirectory,[switch]$Execute)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
if(-not $Execute){@{Execution='DISABLED';WSLStarts=0;UAC=0;ServerStarts=0}|ConvertTo-Json;exit 0}
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
if(-not $RecordDirectory -or -not(Test-Path -LiteralPath $RecordDirectory -PathType Container)){throw 'NEW_RUN_RECORD_DIRECTORY_REQUIRED'}
$out=(Resolve-Path -LiteralPath $RecordDirectory).Path
if(-not $out.StartsWith($root+[IO.Path]::DirectorySeparatorChar,[StringComparison]::OrdinalIgnoreCase)){throw 'PROJECT_RECORD_DIRECTORY_REQUIRED'}
$shell=(Get-Process -Id $PID).Path
function Record($name,$value){
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($value|ConvertTo-Json -Depth 30))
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
 Record ('state-'+$stage+'.json') @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Command='wsl.exe --list --verbose';ExitCode=$code;Text=$value;State=$state}
 if($code -ne 0 -or $state -eq 'UNKNOWN'){throw 'DISTRIBUTION_STATE_NOT_VERIFIED'}
 return $state
}
function Firewall {
 $names=@('TCP Query User{168C81A7-7FE9-41E5-8C01-78F831656C62}D:\carla\0.9.16\carlaue4\binaries\win64\carlaue4-win64-shipping.exe',
 'UDP Query User{E6216C22-3922-4B70-80C0-2B8255CE17A0}D:\carla\0.9.16\carlaue4\binaries\win64\carlaue4-win64-shipping.exe')
 foreach($store in @('PersistentStore','ActiveStore')){foreach($name in $names){
  $r=Get-NetFirewallRule -PolicyStore $store -Name $name;$a=$r|Get-NetFirewallAddressFilter;$p=$r|Get-NetFirewallPortFilter;$app=$r|Get-NetFirewallApplicationFilter
  [ordered]@{Store=$store;Name=$name;Enabled=[string]$r.Enabled;Direction=[string]$r.Direction;Action=[string]$r.Action;
   Profile=[string]$r.Profile;EdgeTraversalPolicy=[string]$r.EdgeTraversalPolicy;Program=$app.Program;Protocol=[string]$p.Protocol;
   LocalAddress=@($a.LocalAddress);RemoteAddress=@($a.RemoteAddress);LocalPort=@($p.LocalPort);RemotePort=@($p.RemotePort)}
 }}
}
function NetworkPrefix($address,[int]$prefix){
 $bytes=[Net.IPAddress]::Parse($address).GetAddressBytes();$values=@()
 for($i=0;$i -lt 4;$i++){
  $bits=[Math]::Max(0,[Math]::Min(8,$prefix-8*$i));$mask=256-[Math]::Pow(2,8-$bits)
  $values+=([int]$bytes[$i] -band [int]$mask)
 }
 return ($values -join '.')+'/'+$prefix
}
function Require-Live($stage){
 if($holder.HasExited){throw ('HOLDER_EXITED_'+$stage)}
 if((State $stage) -cne 'Running'){throw ('WSL_NOT_RUNNING_'+$stage)}
}
function Invoke-Live3PreparationGate {
 $pending=Join-Path $out 'approval-pending-diagnostics.json'
 if(-not(Test-Path -LiteralPath $pending -PathType Leaf)){throw 'PENDING_APPROVAL_REQUIRED'}
 if(Test-Path -LiteralPath (Join-Path $out 'launcher-preflight.json')){throw 'PREFLIGHT_ALREADY_ATTEMPTED_NO_RETRY'}
 $text=& $shell -NoProfile -File (Join-Path $root 'scripts/invoke_m4_scenario_session.ps1') -LauncherPreflightOnly -ApprovalPath $pending
 $entryExit=$LASTEXITCODE
 try{$proof=($text|Out-String)|ConvertFrom-Json -ErrorAction Stop}catch{throw 'LAUNCHER_PREFLIGHT_OUTPUT_INVALID'}
 Record 'launcher-preflight.json' @{ExitCode=$entryExit;Result=$proof;UTC=[DateTimeOffset]::UtcNow.ToString('o');Actual='NOT_RUN'}
 if($entryExit -ne 0 -or $proof.CanStart -isnot [bool] -or -not $proof.CanStart){throw $proof.Code}
 $approved=Get-Content -LiteralPath $pending -Raw|ConvertFrom-Json -DateKind String
 if($proof.RunId -cne $approved.run_id -or $proof.ApprovalId -cne $approved.approval_id){throw 'PREFLIGHT_APPROVAL_BINDING'}
 return $approved
}
function Assert-Live3Delivery([switch]$Claim) {
 $deliveryPython='D:\CARLA\client-check\Scripts\python.exe'
 $deliveryArgs=@('-X','utf8','-B',(Join-Path $root 'scripts/m4_live3_delivery.py'),'--record-directory',$out)
 if($Claim){$deliveryArgs+='--claim'}
 $proof=& $deliveryPython @deliveryArgs
 if($LASTEXITCODE -ne 0){throw 'LIVE3_DELIVERY_GATE_FAILED'}
 return ($proof|Out-String|ConvertFrom-Json)
}
function Read-Live3UacNotification([string]$Folder,$Approval,[switch]$RequireReady) {
 $folderPath=[IO.Path]::GetFullPath($Folder)
 $path=Join-Path $folderPath 'uac-notification-delivered.json'
 if(-not(Test-Path -LiteralPath $path -PathType Leaf) -or
    ((Get-Item -LiteralPath $path).Attributes -band [IO.FileAttributes]::ReparsePoint)) {throw 'NOTIFICATION_REGULAR_FILE_REQUIRED'}
 $bytes=[IO.File]::ReadAllBytes($path)
 if($bytes.Length -ge 3 -and $bytes[0] -eq 239 -and $bytes[1] -eq 187 -and $bytes[2] -eq 191){throw 'NOTIFICATION_UTF8_NO_BOM_REQUIRED'}
 $message=[Text.UTF8Encoding]::new($false,$true).GetString($bytes)|ConvertFrom-Json -DateKind String -ErrorAction Stop
 $fields=@('schema','run_id','approval_id','approval_sha256','source_manifest_sha256','delivery_manifest_sha256','record_directory','utc','notice')
 if(@($message.PSObject.Properties).Count -ne $fields.Count){throw 'NOTIFICATION_FIELDS_REQUIRED'}
 foreach($key in $fields){
  if($message.PSObject.Properties.Name -cnotcontains $key -or $message.$key -isnot [string] -or
     [string]::IsNullOrWhiteSpace($message.$key)){throw ('NOTIFICATION_FIELD_'+$key)}
 }
 if($message.schema -cne 'm4.live3.uac-notification.v1' -or $message.run_id -cne $Approval.run_id -or
    $message.approval_id -cne $Approval.approval_id){throw 'NOTIFICATION_RUN_APPROVAL_MISMATCH'}
 if([IO.Path]::GetFullPath($message.record_directory) -ine $folderPath){throw 'NOTIFICATION_DIRECTORY_MISMATCH'}
 $null=[DateTimeOffset]::Parse($message.utc,[Globalization.CultureInfo]::InvariantCulture)
 foreach($pair in @(@('approval_sha256','approval-pending-diagnostics.json'),@('source_manifest_sha256','preflight-sources.json'),@('delivery_manifest_sha256','delivery-manifest.json'))){
  if($message.($pair[0]) -cnotmatch '^[0-9a-f]{64}$' -or
     (Get-FileHash -LiteralPath (Join-Path $folderPath $pair[1]) -Algorithm SHA256).Hash.ToLowerInvariant() -cne $message.($pair[0])){throw ('NOTIFICATION_HASH_'+$pair[0])}
 }
 if($message.delivery_manifest_sha256 -cne $Approval.delivery_manifest_sha256){throw 'NOTIFICATION_DELIVERY_APPROVAL_MISMATCH'}
 if($RequireReady){
  $ready=Get-Content -LiteralPath (Join-Path $folderPath 'ready-for-uac.json') -Raw|ConvertFrom-Json
  if($ready.Status -cne 'ALL_PREFLIGHT_GATES_PASS' -or $ready.HolderPid -isnot [ValueType] -or $ready.HolderPid -le 0){throw 'NOTIFICATION_ENVIRONMENT_NOT_READY'}
 }
 return [pscustomobject]@{Status='PASS';RunId=$message.run_id;ApprovalId=$message.approval_id;Path=$path;
  SHA256=(Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash.ToLowerInvariant();EnvironmentRequired=[bool]$RequireReady}
}
$fresh=Invoke-Live3PreparationGate
$notification=Read-Live3UacNotification $out $fresh
Record 'notification-pre-wsl.json' $notification
Record 'delivery-pre-wsl.json' (Assert-Live3Delivery -Claim)
$holder=$null;$plan=$null;$status='NETWORK_NOT_VERIFIED';$errorText=$null;$startCount=0;$planCount=0
$planExit=$null;$holderExit=$null;$rulesBefore=$null;$actualExit=$null
try {
 if(Test-Path -LiteralPath (Join-Path $out 'holder-start-attempt.json')){throw 'NO_AUTOMATIC_RETRY'}
 $initial=State 'before'
 $rulesBefore=@(Firewall);Record 'firewall-before.json' $rulesBefore
 Record 'wer-before.json' @{AppKeyPresent=(Test-Path -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\CarlaUE4-Win64-Shipping.exe')}
 $startCount=if($initial -ceq 'Stopped'){1}else{0}
 $arguments=@('-d','Ubuntu-22.04','--','python3','-u','-B',(Wsl-Path (Join-Path $out 'hold_session.py')),(Wsl-Path $out),'1800')
 Record 'holder-start-attempt.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Executable='wsl.exe';Arguments=$arguments;InitialState=$initial;DistributionStarts=$startCount;HolderInvocations=1;MaxLifetimeSeconds=1800}
 $info=[Diagnostics.ProcessStartInfo]::new();$info.FileName='wsl.exe';$info.UseShellExecute=$false;$info.CreateNoWindow=$true
 $info.RedirectStandardInput=$true;$info.RedirectStandardOutput=$true;$info.RedirectStandardError=$true
 foreach($arg in $arguments){$info.ArgumentList.Add($arg)}
 $holder=[Diagnostics.Process]::new();$holder.StartInfo=$info
 if(-not $holder.Start()){throw 'WSL_HOLDER_START_FAILED'}
 $holderOut=$holder.StandardOutput.ReadToEndAsync();$holderErr=$holder.StandardError.ReadToEndAsync()
 Record 'holder-start.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');WindowsPid=$holder.Id;StartUTC=$holder.StartTime.ToUniversalTime().ToString('o');MaxLifetimeSeconds=1800}
 $deadline=[DateTimeOffset]::UtcNow.AddSeconds(45)
 while(-not (Test-Path -LiteralPath (Join-Path $out 'linux-network.json'))){
  if($holder.HasExited){throw 'HOLDER_EXITED_BEFORE_COLLECTION'}
  if([DateTimeOffset]::UtcNow -ge $deadline){throw 'COLLECTION_TIMEOUT'}
  Start-Sleep -Milliseconds 100
 }
 $linux=Get-Content -LiteralPath (Join-Path $out 'linux-network.json') -Raw|ConvertFrom-Json
 if($linux.status -cne 'COLLECTED_HOLDING'){throw 'LINUX_NETWORK_NOT_VERIFIED'}
 Require-Live 'linux-collected'
 $ips=@(Get-NetIPAddress -AddressFamily IPv4|Where-Object InterfaceAlias -like '*WSL*');$indices=@($ips.InterfaceIndex)
 $adapters=@(Get-NetAdapter -IncludeHidden|Where-Object ifIndex -in $indices|Select-Object Name,ifIndex,Status,InterfaceDescription)
 $routes=@(Get-NetRoute -AddressFamily IPv4|Where-Object InterfaceIndex -in $indices|Select-Object InterfaceAlias,InterfaceIndex,DestinationPrefix,NextHop,RouteMetric,State)
 $win=[ordered]@{UTC=[DateTimeOffset]::UtcNow.ToString('o');IPv4=@($ips|Select-Object InterfaceAlias,InterfaceIndex,IPAddress,PrefixLength,AddressState);Adapters=$adapters;Routes=$routes}
 Record 'windows-network.json' $win
 $default=@($linux.routes|Where-Object dst -ceq 'default')
 if($default.Count -ne 1){throw 'DEFAULT_ROUTE_NOT_VERIFIED'}
 $nic=@($linux.addresses|Where-Object ifname -ceq $default[0].dev)
 if($nic.Count -ne 1 -or $nic[0].operstate -cne 'UP'){throw 'LINUX_INTERFACE_NOT_UP'}
 $peer=@($nic[0].addr_info|Where-Object {$_.family -ceq 'inet' -and $_.scope -ceq 'global'})
 $hostIPs=@($ips|Where-Object IPAddress -ceq $default[0].gateway)
 if($peer.Count -ne 1 -or $hostIPs.Count -ne 1){throw 'INDEPENDENT_HOST_PEER_NOT_VERIFIED'}
 $hostIP=$hostIPs[0];$peerIP=$peer[0]
 $sameSubnet=(NetworkPrefix $hostIP.IPAddress $hostIP.PrefixLength) -ceq (NetworkPrefix $peerIP.local $peerIP.prefixlen)
 $hostRoute=@($linux.host_route)
 $routeMatch=$hostRoute.Count -eq 1 -and $hostRoute[0].dev -ceq $nic[0].ifname -and $hostRoute[0].prefsrc -ceq $peerIP.local
 $windowsUp=@($adapters|Where-Object {$_.ifIndex -eq $hostIP.InterfaceIndex -and $_.Status -ceq 'Up'}).Count -eq 1
 $connected=(NetworkPrefix $hostIP.IPAddress $hostIP.PrefixLength)
 $connectedMatch=@($routes|Where-Object {$_.DestinationPrefix -ceq $connected -and $_.NextHop -ceq '0.0.0.0'}).Count -eq 1
 $expectedMatch=$hostIP.IPAddress -ceq '172.29.80.1' -and $hostIP.PrefixLength -eq 20 -and $peerIP.local -ceq '172.29.86.81' -and $peerIP.prefixlen -eq 20
 $comparison=[ordered]@{WindowsAddress=$hostIP.IPAddress;WindowsPrefix=$hostIP.PrefixLength;UbuntuAddress=$peerIP.local;UbuntuPrefix=$peerIP.prefixlen;
  LinuxDefaultGateway=$default[0].gateway;LinuxDevice=$nic[0].ifname;LinuxHostRoute=$hostRoute;SameSubnet=$sameSubnet;HostRouteMatches=$routeMatch;
  WindowsUp=$windowsUp;WindowsConnectedRoute=$connected;ConnectedRouteMatches=$connectedMatch;HistoricalAddressesMatch=$expectedMatch;Mode=$linux.networking_mode}
 Record 'address-comparison.json' $comparison
 if(-not $expectedMatch){$status='NETWORK_ADDRESS_MISMATCH';throw 'NETWORK_ADDRESS_MISMATCH'}
 if(-not ($sameSubnet -and $routeMatch -and $windowsUp -and $connectedMatch) -or $linux.networking_mode -cne 'nat'){throw 'NETWORK_CONTRACT_NOT_VERIFIED'}

 # Prior STOP LF procedure reused unchanged; no extra probe or participant.
 Require-Live 'before-plan'
 $planArgs=@('-NoProfile','-File',(Join-Path $root 'scripts/prepare_m4_diagnostics.ps1'),'-Action','Plan',
 '-RecordDirectory',(Join-Path $out 'plan-only-not-applied'),'-RunId',$fresh.run_id)
 $planCount=1
 Record 'plan-invocation.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Executable=$shell;Arguments=$planArgs;Mode='READ_ONLY_PLAN_EXISTING_PLANNED_ID_NOT_AN_APPROVAL'}
 $pi=[Diagnostics.ProcessStartInfo]::new();$pi.FileName=$shell;$pi.UseShellExecute=$false;$pi.CreateNoWindow=$true
 $pi.RedirectStandardOutput=$true;$pi.RedirectStandardError=$true
 foreach($arg in $planArgs){$pi.ArgumentList.Add($arg)}
 $plan=[Diagnostics.Process]::new();$plan.StartInfo=$pi
 if(-not $plan.Start()){throw 'PLAN_START_FAILED'}
 $po=$plan.StandardOutput.ReadToEndAsync();$pe=$plan.StandardError.ReadToEndAsync()
 if(-not $plan.WaitForExit(60000)){throw 'PLAN_TIMEOUT'}
 $planExit=$plan.ExitCode
 [IO.File]::WriteAllText((Join-Path $out 'plan.stdout.json'),$po.GetAwaiter().GetResult())
 [IO.File]::WriteAllText((Join-Path $out 'plan.stderr.log'),$pe.GetAwaiter().GetResult())
 Record 'plan-exit.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Pid=$plan.Id;ExitCode=$planExit;Attempts=1}
 Require-Live 'after-plan'
 if($planExit -ne 0){throw 'PLAN_FAILED_SEE_STDERR'}
 $status='NETWORK_PREFLIGHT_PASS'

 Require-Live 'before-imports'
 foreach($role in @('peer','core')){
  Record ('delivery-before-import-'+$role+'.json') (Assert-Live3Delivery)
  $probeArgs=@('-d','Ubuntu-22.04','--exec','/bin/bash','--noprofile','--norc',(Wsl-Path (Join-Path $out 'import-only.bash')),(Wsl-Path $root),(Wsl-Path (Join-Path $out 'import-only.py')),$role)
  Record ('import-'+$role+'-invocation.json') @{Arguments=$probeArgs;Contexts=0;Participants=0;Attempt=1}
  $ei=[Diagnostics.ProcessStartInfo]::new();$ei.FileName='wsl.exe';$ei.UseShellExecute=$false;$ei.CreateNoWindow=$true
  $ei.RedirectStandardOutput=$true;$ei.RedirectStandardError=$true
  foreach($arg in $probeArgs){$ei.ArgumentList.Add($arg)}
  $ep=[Diagnostics.Process]::new();$ep.StartInfo=$ei
  if(-not $ep.Start()){throw 'ENVIRONMENT_PROBE_START_FAILED'}
  $eo=$ep.StandardOutput.ReadToEndAsync();$ee=$ep.StandardError.ReadToEndAsync()
  if(-not $ep.WaitForExit(60000)){throw 'ENVIRONMENT_PROBE_TIMEOUT_NO_RETRY'}
  [IO.File]::WriteAllText((Join-Path $out ('import-'+$role+'.stdout.json')),$eo.GetAwaiter().GetResult())
  [IO.File]::WriteAllText((Join-Path $out ('import-'+$role+'.stderr.log')),$ee.GetAwaiter().GetResult())
  Record ('import-'+$role+'-exit.json') @{Pid=$ep.Id;ExitCode=$ep.ExitCode;HasExited=$ep.HasExited;Contexts=0}
  if($ep.ExitCode -ne 0){$status='LIVE3_ENVIRONMENT_BLOCKED';throw ('IMPORT_ONLY_FAILED_'+$role)}
 }
 Require-Live 'after-imports'
 Record 'preflight-assessment.json' @{status='PASS';RunId=$fresh.run_id;Network='PASS';WSL_STOP_PROTOCOL='PRIOR_VERIFIED_PROCEDURE_REUSED_FINAL_STOP_PENDING';Imports='PASS';PlanExit=0;Source='Current session observations';Actual='NOT_RUN'}
 Record 'ready-for-uac.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');Status='ALL_PREFLIGHT_GATES_PASS';HolderPid=$holder.Id}
 $currentNotification=Read-Live3UacNotification $out $fresh -RequireReady
 if($currentNotification.SHA256 -cne $notification.SHA256){throw 'NOTIFICATION_CHANGED_AFTER_PREFLIGHT'}
 Record 'notification-before-uac.json' $currentNotification
 Require-Live 'before-actual'
 Record 'delivery-before-uac.json' (Assert-Live3Delivery)
 Record 'actual-wrapper-invocation.json' @{Executable=$shell;Script=(Join-Path $out 'run-once.ps1');UTC=[DateTimeOffset]::UtcNow.ToString('o');Attempts=1}
 & $shell -NoProfile -File (Join-Path $out 'run-once.ps1') *> (Join-Path $out 'run-once.log')
 $actualExit=$LASTEXITCODE
 Record 'actual-wrapper-exit.json' @{ExitCode=$actualExit;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
 if($actualExit -ne 0){$status='ACTUAL_OR_ADMIN_BLOCKED';throw ('ACTUAL_WRAPPER_EXIT_'+$actualExit)}
 $status='ACTUAL_WRAPPER_COMPLETED_PENDING_ASSESSMENT'

} catch {$errorText=$_.Exception.Message}
finally {
 if($null -ne $plan -and -not $plan.HasExited){
  # Only this read-only Plan process; no retry and no WSL distribution shutdown.
  $plan.Kill();$plan.WaitForExit();Record 'plan-timeout-stop.json' @{Pid=$plan.Id;ExitCode=$plan.ExitCode;Reason='OWNED_PLAN_TIMEOUT'}
 }
 if($null -ne $holder){
  if(-not $holder.HasExited){$holder.StandardInput.Write("STOP`n");$holder.StandardInput.Flush();$holder.StandardInput.Close()}
  if(-not $holder.WaitForExit(20000)){
   $status='NETWORK_NOT_VERIFIED';$errorText='HOLDER_STOP_TIMEOUT_BOUNDED_BY_LINUX_1800S_ALARM'
  }else{
   $holderExit=$holder.ExitCode
   [IO.File]::WriteAllText((Join-Path $out 'holder.stdout.log'),$holderOut.GetAwaiter().GetResult())
   [IO.File]::WriteAllText((Join-Path $out 'holder.stderr.log'),$holderErr.GetAwaiter().GetResult())
   Record 'holder-exit.json' @{UTC=[DateTimeOffset]::UtcNow.ToString('o');WindowsPid=$holder.Id;ExitCode=$holderExit;HasExited=$holder.HasExited}
   if($holderExit -ne 0){$status='NETWORK_NOT_VERIFIED';$errorText='HOLDER_NONZERO_EXIT'}
  }
 }
 $endState=State 'after-owner-stop'
 $rulesAfter=@(Firewall);Record 'firewall-after.json' $rulesAfter
 $unchanged=($rulesBefore|ConvertTo-Json -Depth 8 -Compress) -ceq ($rulesAfter|ConvertTo-Json -Depth 8 -Compress)
 $werPresent=Test-Path -LiteralPath 'HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\CarlaUE4-Win64-Shipping.exe'
 $carla=@(Get-CimInstance Win32_Process|Where-Object {$_.Name -like '*Carla*' -or $_.Name -like 'CrashReport*'}|Select-Object Name,ProcessId)
 $tcp=@(Get-NetTCPConnection|Where-Object {$_.LocalPort -in 2000,2001,2002 -or $_.RemotePort -in 2000,2001,2002}|Select-Object LocalPort,RemotePort,OwningProcess,State)
 if(-not $unchanged -or $werPresent){$status='NETWORK_NOT_VERIFIED';$errorText='SYSTEM_STATE_READBACK_CHANGED'}
 $final=[ordered]@{UTC=[DateTimeOffset]::UtcNow.ToString('o');Status=$status;Error=$errorText;DistributionStarts=$startCount;HolderInvocations=1;
  HolderExitCode=$holderExit;HolderHasExited=($null -ne $holder -and $holder.HasExited);FinalDistroState=$endState;
  PlanAttempts=$planCount;PlanExitCode=$planExit;FirewallUnchanged=$unchanged;WerAppKeyPresent=$werPresent;
  CarlaProcesses=$carla;CarlaConnections=$tcp;ActualWrapperExitCode=$actualExit;CountsSource='execution-closed.json and execution-budget; no inferred zero for CARLA/UAC'}
 Record 'network-result.json' $final
 $final|ConvertTo-Json -Depth 8
}
if($status -cne 'ACTUAL_WRAPPER_COMPLETED_PENDING_ASSESSMENT'){exit 1}
exit 0
