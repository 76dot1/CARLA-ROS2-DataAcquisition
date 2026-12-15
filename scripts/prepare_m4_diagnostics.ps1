# One approved M4 session only. Plan is read-only; Apply/Restore require explicit approval.
[CmdletBinding()]
param(
 [ValidateSet('Plan','Apply','Restore')][string]$Action='Plan',
 [Parameter(Mandatory)][string]$RecordDirectory,
 [Parameter(Mandatory)][ValidatePattern('^m4sr-[a-z0-9-]+$')][string]$RunId,
 [string]$ApprovalId,
 [switch]$UserApproved
)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$taskId=$RunId
$appKey='HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting\LocalDumps\CarlaUE4-Win64-Shipping.exe'
$dumpFolder=Join-Path 'D:\CARLA\diagnostics\dumps' $RunId
$serverExecutable='D:\carla\0.9.16\carlaue4\binaries\win64\carlaue4-win64-shipping.exe'
$hostAddress='172.29.80.1';$peerAddress='172.29.86.81'
$ruleNames=@(
 'TCP Query User{168C81A7-7FE9-41E5-8C01-78F831656C62}D:\carla\0.9.16\carlaue4\binaries\win64\carlaue4-win64-shipping.exe',
 'UDP Query User{E6216C22-3922-4B70-80C0-2B8255CE17A0}D:\carla\0.9.16\carlaue4\binaries\win64\carlaue4-win64-shipping.exe'
)

function Write-NewRecord([string]$Name,$Value) {
 $file=Join-Path $script:recordPath $Name
 $bytes=[Text.UTF8Encoding]::new($false).GetBytes(($Value|ConvertTo-Json -Depth 15))
 $stream=[IO.File]::Open($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
 try{$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)}finally{$stream.Dispose()}
}
function Get-RuleRecord([string]$Name,[string]$Store='PersistentStore') {
 $rules=@(Get-NetFirewallRule -PolicyStore $Store -Name $Name -ErrorAction Stop)
 if($rules.Count -ne 1){throw 'EXPECTED_ONE_EXACT_RULE'}
 $r=$rules[0];$a=$r|Get-NetFirewallAddressFilter;$p=$r|Get-NetFirewallPortFilter;$app=$r|Get-NetFirewallApplicationFilter
 return [pscustomobject]@{Name=$r.Name;Enabled=$r.Enabled.ToString();Direction=$r.Direction.ToString();
  Action=$r.Action.ToString();Profile=$r.Profile.ToString();Program=$app.Program;EdgeTraversalPolicy=$r.EdgeTraversalPolicy.ToString();
  Protocol=$p.Protocol.ToString();LocalAddress=@($a.LocalAddress);RemoteAddress=@($a.RemoteAddress);
  LocalPort=@($p.LocalPort);RemotePort=@($p.RemotePort)}
}
function Assert-RuleIdentity($Rule,[string]$Name) {
 $protocol=if($Name.StartsWith('TCP ')){'TCP'}else{'UDP'}
 if($Rule.Name -cne $Name -or $Rule.Program -ine $serverExecutable -or
    $Rule.Enabled -cne 'True' -or $Rule.Direction -cne 'Inbound' -or
    $Rule.Action -cne 'Allow' -or $Rule.Profile -cne 'Public' -or $Rule.Protocol -cne $protocol -or
    (@($Rule.RemotePort)-join ',') -cne 'Any'){throw 'RULE_IDENTITY_OR_POLICY_CHANGED'}
}
function Equal-List($Left,$Right) { return ((@($Left)-join ',') -ceq (@($Right)-join ',')) }
function Assert-OriginalRule($Rule) {
 Assert-RuleIdentity $Rule $Rule.Name
 if($Rule.EdgeTraversalPolicy -cne 'DeferToUser'){throw 'ORIGINAL_EDGE_POLICY_CHANGED'}
 if(-not (Equal-List $Rule.LocalAddress @('Any')) -or -not (Equal-List $Rule.RemoteAddress @('Any')) -or
    -not (Equal-List $Rule.LocalPort @('Any'))){throw 'ORIGINAL_RULE_SCOPE_CHANGED'}
}
function Get-ConsistentRule([string]$Name) {
 $persistent=Get-RuleRecord $Name
 $active=Get-RuleRecord $Name 'ActiveStore'
 Assert-RuleIdentity $persistent $Name;Assert-RuleIdentity $active $Name
 if(($persistent|ConvertTo-Json -Compress) -cne ($active|ConvertTo-Json -Compress)){throw 'PERSISTENT_ACTIVE_RULE_MISMATCH'}
 return $persistent
}
function Set-ScopedRules {
 foreach($name in $ruleNames){
  $rule=Get-NetFirewallRule -PolicyStore PersistentStore -Name $name
  $rule|Set-NetFirewallRule -EdgeTraversalPolicy Block|Out-Null
  $r=Get-ConsistentRule $name
  if($r.EdgeTraversalPolicy -cne 'Block'){throw 'EDGE_BLOCK_READBACK_MISMATCH'}
  $rule|Get-NetFirewallAddressFilter|Set-NetFirewallAddressFilter -LocalAddress $hostAddress -RemoteAddress $peerAddress|Out-Null
  $rule|Get-NetFirewallPortFilter|Set-NetFirewallPortFilter -LocalPort '2000-2002'|Out-Null
 }
 foreach($name in $ruleNames){
  $r=Get-ConsistentRule $name
  if($r.EdgeTraversalPolicy -cne 'Block' -or -not (Equal-List $r.LocalAddress @($hostAddress)) -or
     -not (Equal-List $r.RemoteAddress @($peerAddress)) -or -not (Equal-List $r.LocalPort @('2000-2002'))){throw 'APPLY_READBACK_MISMATCH'}
  $r
 }
}
function Restore-SavedSettings($Before) {
 # Also callable after a partial Apply or a terminated administrator process.
 Assert-NoCarla
 if($Before.TaskId -cne $taskId -or $Before.AppKey -cne $appKey -or $Before.AppKeyWasPresent -ne $false -or
    $Before.DumpFolder -cne $dumpFolder -or @($Before.RulesBefore).Count -ne 2){throw 'BACKUP_IDENTITY_MISMATCH'}
 foreach($name in $ruleNames){
  $original=@($Before.RulesBefore|Where-Object {$_.Name -ceq $name})
  if($original.Count -ne 1){throw 'BACKUP_RULE_MISMATCH'}
  Assert-OriginalRule $original[0]
  $current=Get-ConsistentRule $name
  if($current.EdgeTraversalPolicy -cnotin @('DeferToUser','Block')){throw 'CONCURRENT_EDGE_CHANGE_RESTORE_REFUSED'}
  foreach($pair in @(@('LocalAddress','Any',$hostAddress),@('RemoteAddress','Any',$peerAddress),@('LocalPort','Any','2000-2002'))){
   if(-not (Equal-List $current.($pair[0]) @($pair[1])) -and -not (Equal-List $current.($pair[0]) @($pair[2]))){throw 'CONCURRENT_FIREWALL_CHANGE_RESTORE_REFUSED'}
  }
 }
 if(Test-Path -LiteralPath $appKey){
  $key=Get-Item -LiteralPath $appKey
  if($key.SubKeyCount -ne 0){throw 'CONCURRENT_WER_SUBKEY_RESTORE_REFUSED'}
  foreach($name in $key.GetValueNames()){
   $expected=switch($name){'DumpFolder'{$dumpFolder};'DumpType'{1};'DumpCount'{2};default{throw 'CONCURRENT_WER_VALUE_RESTORE_REFUSED'}}
   $kind=if($name -ceq 'DumpFolder'){'ExpandString'}else{'DWord'}
   if($key.GetValue($name) -ne $expected -or $key.GetValueKind($name).ToString() -cne $kind){throw 'CONCURRENT_WER_CHANGE_RESTORE_REFUSED'}
  }
 }
 # Restore all address/port filters, verify, then restore DeferToUser last.
 foreach($name in $ruleNames){
  $rule=Get-NetFirewallRule -PolicyStore PersistentStore -Name $name
  $rule|Get-NetFirewallAddressFilter|Set-NetFirewallAddressFilter -LocalAddress Any -RemoteAddress Any|Out-Null
  $rule|Get-NetFirewallPortFilter|Set-NetFirewallPortFilter -LocalPort Any|Out-Null
  $r=Get-ConsistentRule $name
  if(-not (Equal-List $r.LocalAddress @('Any')) -or -not (Equal-List $r.RemoteAddress @('Any')) -or
     -not (Equal-List $r.LocalPort @('Any'))){throw 'RESTORE_SCOPE_READBACK_MISMATCH'}
 }
 $restored=@(foreach($name in $ruleNames){
  Get-NetFirewallRule -PolicyStore PersistentStore -Name $name|Set-NetFirewallRule -EdgeTraversalPolicy DeferToUser|Out-Null
  $r=Get-ConsistentRule $name;Assert-OriginalRule $r
  $original=@($Before.RulesBefore|Where-Object {$_.Name -ceq $name})[0]
  if(($r|ConvertTo-Json -Compress) -cne ($original|ConvertTo-Json -Compress)){throw 'RESTORE_BACKUP_READBACK_MISMATCH'}
  $r
 })
 if(Test-Path -LiteralPath $appKey){Remove-Item -LiteralPath $appKey -ErrorAction Stop}
 if(Test-Path -LiteralPath $appKey){throw 'WER_RESTORE_READBACK_MISMATCH'}
 return @{TaskId=$taskId;ApprovalId=$ApprovalId;Status='RESTORED_ORIGINAL_STATE';UTC=[DateTimeOffset]::UtcNow.ToString('o');
  Rules=$restored;ActiveRules=@(foreach($name in $ruleNames){Get-RuleRecord $name 'ActiveStore'});
  AppKeyPresent=$false;DumpFolderPreserved=(Test-Path -LiteralPath $dumpFolder)}
}
function Assert-NoCarla {
 if(@(Get-CimInstance Win32_Process -Filter "Name LIKE '%Carla%' OR Name LIKE 'CrashReport%'" -ErrorAction Stop).Count){throw 'CARLA_OR_CRASH_REPORT_PROCESS_PRESENT'}
 if(@(Get-NetTCPConnection -ErrorAction Stop|Where-Object {$_.LocalPort -in 2000,2001,2002 -or $_.RemotePort -in 2000,2001,2002}).Count){throw 'CARLA_PORT_PRESENT'}
}
function Assert-Network {
 $addresses=@(Get-NetIPAddress -AddressFamily IPv4 -ErrorAction Stop|Where-Object {$_.InterfaceAlias -like '*WSL*' -and $_.IPAddress -eq $hostAddress -and $_.PrefixLength -eq 20})
 if($addresses.Count -ne 1){throw 'WINDOWS_WSL_ADDRESS_CHANGED'}
 $mode=(& wsl.exe -d Ubuntu-22.04 -- wslinfo --networking-mode|Out-String).Trim()
 if($LASTEXITCODE -ne 0 -or $mode -cne 'nat'){throw 'WSL_MODE_CHANGED'}
 $routes=(& wsl.exe -d Ubuntu-22.04 -- ip -j route show|Out-String)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0 -or @($routes|Where-Object {$_.dst -eq 'default' -and $_.gateway -eq $hostAddress}).Count -ne 1){throw 'WSL_HOST_ROUTE_CHANGED'}
 $addresses=(& wsl.exe -d Ubuntu-22.04 -- ip -j -4 address show dev eth0|Out-String)|ConvertFrom-Json
 if($LASTEXITCODE -ne 0 -or @($addresses.addr_info|Where-Object {$_.local -eq $peerAddress -and $_.prefixlen -eq 20}).Count -ne 1){throw 'WSL_PEER_ADDRESS_CHANGED'}
}
function Assert-Administrator {
 $principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
 if(-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ADMINISTRATOR_REQUIRED'}
 if(-not $UserApproved -or [string]::IsNullOrWhiteSpace($ApprovalId)){throw 'NEW_USER_APPROVAL_REQUIRED'}
}
function Get-Plan {
 Assert-NoCarla
 Assert-Network
 if(Test-Path -LiteralPath $appKey){throw 'APP_WER_KEY_ALREADY_EXISTS_REPLAN_REQUIRED'}
 $rules=@(foreach($name in $ruleNames){
  $r=Get-RuleRecord $name;Assert-OriginalRule $r
  $active=Get-RuleRecord $name 'ActiveStore';Assert-OriginalRule $active
  if(($r|ConvertTo-Json -Compress) -cne ($active|ConvertTo-Json -Compress)){throw 'PERSISTENT_ACTIVE_RULE_MISMATCH'}
  $r
 })
 if((Get-PSDrive D).Free -lt 2GB){throw 'DUMP_DISK_RESERVE_UNAVAILABLE'}
 return [pscustomobject]@{TaskId=$taskId;UTC=[DateTimeOffset]::UtcNow.ToString('o');AppKey=$appKey;
  AppKeyWasPresent=$false;DumpFolder=$dumpFolder;DumpType=1;DumpCount=2;
  WindowsAddress=$hostAddress;WslAddress=$peerAddress;RulesBefore=$rules;
  ActiveRulesBefore=@(foreach($name in $ruleNames){Get-RuleRecord $name 'ActiveStore'});
  RulesAfter=@{EdgeTraversalPolicy='Block';LocalAddress=$hostAddress;RemoteAddress=$peerAddress;LocalPort='2000-2002';RemotePort='Any'};
  RequiredApproval='Administrator app-only WER + two exact CARLA firewall rules; restore original broad rules after owned session exits';
  DumpGuarantee=$false;DumpFolderWriteProbe='NOT_RUN';ServerStarts=0;ClientCalls=0}
}

if($Action -eq 'Plan') {
 Get-Plan|ConvertTo-Json -Depth 15
 exit 0
}
Assert-Administrator
Assert-NoCarla
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$allowed=[IO.Path]::GetFullPath((Join-Path $root 'results/analysis/2026-10-12-m4-system-integration'))+[IO.Path]::DirectorySeparatorChar
$script:recordPath=[IO.Path]::GetFullPath($RecordDirectory)
if(-not ($script:recordPath+[IO.Path]::DirectorySeparatorChar).StartsWith($allowed,[StringComparison]::OrdinalIgnoreCase)){throw 'RECORD_PATH_OUTSIDE_THIS_TASK'}

if($Action -eq 'Apply') {
 $plan=Get-Plan
 if(Test-Path -LiteralPath $recordPath){throw 'NEW_RECORD_DIRECTORY_REQUIRED'}
 if(Test-Path -LiteralPath $dumpFolder){throw 'NEW_DUMP_DIRECTORY_REQUIRED'}
 New-Item -ItemType Directory -Path $recordPath -ErrorAction Stop|Out-Null
 Write-NewRecord 'before.json' $plan
 Write-NewRecord 'approval.json' @{ApprovalId=$ApprovalId;UTC=[DateTimeOffset]::UtcNow.ToString('o');Action=$Action}
 $applied=$false
 try {
  # The only external filesystem change is this fresh dump folder; no ACL edits.
  New-Item -ItemType Directory -Path $dumpFolder -ErrorAction Stop|Out-Null
  $probe=Join-Path $dumpFolder 'write-check.txt'
  [IO.File]::WriteAllText($probe,'Approved M4 dump destination write check.',[Text.UTF8Encoding]::new($false))
  $after=@(Set-ScopedRules)
  New-Item -Path $appKey -ErrorAction Stop|Out-Null
  New-ItemProperty -LiteralPath $appKey -Name DumpFolder -Value $dumpFolder -PropertyType ExpandString -ErrorAction Stop|Out-Null
  New-ItemProperty -LiteralPath $appKey -Name DumpType -Value 1 -PropertyType DWord -ErrorAction Stop|Out-Null
  New-ItemProperty -LiteralPath $appKey -Name DumpCount -Value 2 -PropertyType DWord -ErrorAction Stop|Out-Null
  $werKey=Get-Item -LiteralPath $appKey
  if($werKey.GetValue('DumpFolder') -cne $dumpFolder -or $werKey.GetValueKind('DumpFolder').ToString() -cne 'ExpandString' -or
     $werKey.GetValue('DumpType') -ne 1 -or $werKey.GetValueKind('DumpType').ToString() -cne 'DWord' -or
     $werKey.GetValue('DumpCount') -ne 2 -or $werKey.GetValueKind('DumpCount').ToString() -cne 'DWord'){throw 'WER_APPLY_READBACK_MISMATCH'}
  Write-NewRecord 'applied.json' @{TaskId=$taskId;Status='APPLIED';UTC=[DateTimeOffset]::UtcNow.ToString('o');Rules=$after;
   ActiveRules=@(foreach($name in $ruleNames){Get-ConsistentRule $name});
   WER=(Get-ItemProperty -LiteralPath $appKey|Select-Object DumpFolder,DumpType,DumpCount);DumpACL=(Get-Acl -LiteralPath $dumpFolder).AccessToString}
  $applied=$true
 } catch {
  Write-NewRecord 'apply-error.json' @{Status='PARTIAL_OR_FAILED';Error=$_.Exception.Message;RestoreRequired=$true;UTC=[DateTimeOffset]::UtcNow.ToString('o')}
  throw
 } finally {
  if(-not $applied){
   try{Write-NewRecord 'apply-rollback.json' (Restore-SavedSettings $plan)}
   catch{Write-NewRecord 'apply-rollback-error.json' @{Error=$_.Exception.Message;Status='RESTORE_NOT_CONFIRMED';UTC=[DateTimeOffset]::UtcNow.ToString('o')}}
  }
 }
 exit 0
}

# Separate recovery path, including administrator-process interruption.
$before=Get-Content -LiteralPath (Join-Path $recordPath 'before.json') -Raw|ConvertFrom-Json
Write-NewRecord 'restored.json' (Restore-SavedSettings $before)
