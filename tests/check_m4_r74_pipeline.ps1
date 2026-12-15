# Offline only: execute the production session body; substitute documented OS ports.
# All writes and synthetic authority receipts are confined to an isolated fixture root.
param([Parameter(Mandatory)][string]$FixtureRoot,[Parameter(Mandatory)][string]$SavedRun)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$realRoot=Split-Path $PSScriptRoot -Parent
$fixture=[IO.Path]::GetFullPath($FixtureRoot)
if(-not $fixture.StartsWith((Join-Path $realRoot 'results/analysis/2026-10-12-m4-system-integration/resume-74/'),[StringComparison]::OrdinalIgnoreCase)){throw 'FIXTURE_ONLY'}
$fixtureNotice=Get-Content "$fixture/OFFLINE_ONLY.json" -Raw|ConvertFrom-Json
if($fixtureNotice.actual_authorization -ne $false){throw 'NOT_AN_OFFLINE_FIXTURE'}
$recordDir=Join-Path $fixture 'prepare-attempt-01'
$trace=[Collections.Generic.List[object]]::new();$sourceEdits=[Collections.Generic.List[object]]::new()
$runtimeArguments=$null;$script:serverClosed=$false
$savedBase=Join-Path $realRoot ('results/m4/'+$SavedRun)
function Read($p){Get-Content -LiteralPath $p -Raw|ConvertFrom-Json -DateKind String}
function Clone($v){$v|ConvertTo-Json -Depth 50|ConvertFrom-Json -DateKind String}
function Event($stage,$detail){$trace.Add(@{stage=$stage;detail=$detail})}
class R74Exit : System.Exception { [int]$Code; R74Exit([int]$code):base('OFFLINE_SCRIPT_EXIT'){$this.Code=$code} }
$null=(Get-Command Get-NetTCPConnection).Parameters['State'].ParameterType
# These native window methods are a local double, with no user32 calls.
Add-Type @'
using System;using System.Text;
public class EndpointOwnedWindow {
 public struct Rect {public int Left,Top,Right,Bottom;}
 public static long[] Owned(uint p){return new long[]{1};}
 public static int GetClassName(IntPtr h,StringBuilder s,int n){s.Append("UnrealWindow");return 1;}
 public static bool ShowWindowAsync(IntPtr h,int c){return true;}
 public static bool SetForegroundWindow(IntPtr h){return true;}
 public static IntPtr GetForegroundWindow(){return new IntPtr(1);}
 public static bool IsWindowVisible(IntPtr h){return true;}
 public static bool IsIconic(IntPtr h){return false;}
 public static bool GetWindowRect(IntPtr h,ref Rect r){return true;}
 public static bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l){return true;}
}
'@
function Get-Process {param($Id,$Name,$ErrorAction)
 if($Id -eq 74001){if(-not $script:serverClosed){return [pscustomobject]@{Id=74001}};return}
 Microsoft.PowerShell.Management\Get-Process -Id $PID
}
function Get-CimInstance {param($ClassName,$Filter)
 if($ClassName -cne 'Win32_Process'){throw 'UNEXPECTED_CIM'}
 return [pscustomobject]@{ExecutablePath=$script:r74Receipt.Plan.Executable;ProcessId=74001;CreationDate=[DateTimeOffset]::Parse($script:r74Receipt.CreatedAt).UtcDateTime}
}
function Get-NetTCPConnection {param([Microsoft.PowerShell.Cmdletization.GeneratedTypes.NetTCPConnection.State[]]$State,$ErrorAction) return $script:r74Snapshot.Ports}
function Start-Process {
 param($FilePath,$ArgumentList,$WorkingDirectory,$Verb,$WindowStyle,[switch]$PassThru,$ErrorAction)
 # The real invoke-admin helper runs; only its OS elevation/process port is replaced.
 if($Verb -cne 'RunAs' -or $WindowStyle -cne 'Hidden'){throw 'UNEXPECTED_NATIVE_START'}
 $i=[Array]::IndexOf($ArgumentList,'-Action');$action=$ArgumentList[$i+1]
 if($action -notin @('Apply','Restore')){throw 'UNEXPECTED_ADMIN_ACTION'}
 Event ('UAC_PROCESS_PORT_DOUBLE_'+$action) $ArgumentList
 if($action -ceq 'Apply'){
  $dir=Join-Path $recordDir 'diagnostics-settings';New-Item -ItemType Directory $dir|Out-Null
  $backup=Read "$realRoot/results/analysis/2026-10-12-m4-system-integration/resume-73/execution/prepare-attempt-01/diagnostics-settings/before.json"
  $backup.TaskId=$pending.run_id
  $backup|ConvertTo-Json -Depth 40|Set-Content "$dir/before.json" -Encoding utf8
 }
 $p=[pscustomobject]@{Id=74004;StartTime=[DateTime]::Now;ExitCode=0}
 $p|Add-Member ScriptMethod WaitForExit {}
 return $p
}
function Invoke-OfflineReadback {param($Mode) Event ('INDEPENDENT_OS_READBACK_PORT_DOUBLE_'+$Mode) 'NOT_ACTUAL';$global:LASTEXITCODE=0}
function Invoke-OfflineShell {
 $v=@($args);$i=[Array]::IndexOf($v,'-File');if($i -lt 0){throw 'EXPECTED_CHILD_FILE_ARGUMENT'}
 $path=$v[$i+1];$p=@{}
 for($j=$i+2;$j -lt $v.Count;$j++){
  $key=$v[$j].TrimStart('-')
  if($key -in @('Execute','LauncherPreflightOnly')){$p[$key]=$true}else{$j++;$p[$key]=$v[$j]}
 }
 if((Split-Path $path -Leaf) -notin @('invoke-admin.ps1','invoke_m4_scenario_session.ps1')){throw 'UNEXPECTED_SHELL_CHILD'}
 Invoke-FixtureScript $path $p
}
function wsl.exe {throw 'FORBIDDEN_WSL'}
function Start-Sleep {param($Milliseconds,$Seconds)
 if($Milliseconds -eq 500 -and $null -eq $Seconds){Event 'WINDOW_DELAY_PORT_DOUBLE' 500;return}
 throw 'UNEXPECTED_WAIT_IN_OFFLINE_PATH'
}

# Only external resource boundaries are replaced. Parsers, guards, record writers,
# call order and dispatch-argument expressions remain the production source bytes.
$ports=@{
 'Get-M1Environment'={return @{ProcessCount=0;PortCount=0;CFree=100GB;DFree=100GB}}
 'Assert-Diagnostics'={param($a) Event 'WINDOWS_NETWORK_UAC_READBACK_PORT_DOUBLE' $a.run_id;return @{Scope='OS_DOUBLE_NOT_ACTUAL'}}
 'Get-M3LiveSnapshot'={param($OutputDirectory)
  if(-not $script:r74Receipt -or $script:serverClosed){return (Clone (Read "$savedBase-checks/os-before-launch.json"))}
  return $script:r74Snapshot
 }
 'Save-StopDiagnostics'={param($StartUTC) Event 'DIAGNOSTIC_COLLECTION_PORT_DOUBLE' $null}
 'Finish-Owned'={param($child) return $child.ExitCode}
 'Start-Owned'={param([string]$Name,[string]$Executable,[string[]]$Arguments)
  Event ('PROCESS_PORT_'+$Name) @{Executable=$Executable;Arguments=$Arguments}
  if($Name -ceq 'supervisor'){
   $script:r74Receipt=Clone (Read "$savedBase-server/server-started.json")
   $script:r74Receipt.ServerPid=74001;$script:r74Receipt.CreatedAt=[DateTimeOffset]::UtcNow.AddSeconds(-245).ToString('o')
   New-Item -ItemType Directory $server|Out-Null
   New-Record (Join-Path $server 'server-started.json') $script:r74Receipt
   New-Record (Join-Path $server 'server-observation.json') @{State='EXIT_OBSERVED';ExitCode=0;Evidence='PROCESS_DOUBLE'}
   New-Record (Join-Path $checks 'supervisor-start.json') @{RunId=$a.run_id;Pid=74002;CreatedAt=$script:r74Receipt.CreatedAt}
   $savedAfter=Get-ChildItem "$savedBase-checks/preparation-invocation/rpc-os-after-*.json"|Select-Object -Last 1
   $script:r74Snapshot=Clone (Read $savedAfter.FullName)
   $script:r74Snapshot.UTC=[DateTimeOffset]::UtcNow.ToString('o')
   $script:r74Snapshot.Processes[0].Pid=74001;$script:r74Snapshot.Processes[0].ParentPid=74002
   $script:r74Snapshot.Processes[0].CreatedUTC=$script:r74Receipt.CreatedAt
   foreach($port in $script:r74Snapshot.Ports){$port.OwningProcess=74001}
  }elseif($Name -ceq 'preparation'){
   $index=[Array]::IndexOf($Arguments,'-RpcReadinessRunId')
   if($index -lt 0 -or $Arguments[$index+1] -cne $a.run_id){throw 'RPC_DISPATCH_ARGUMENT_LOST'}
   Import-Functions (Join-Path $fixture 'scripts/m4_rpc_preparation.ps1')
   $child=Read ((Get-ChildItem "$savedBase-checks/preparation-invocation/rpc-child-*.json"|Select-Object -Last 1).FullName)
   $child.Reply.run_id=$a.run_id
   $parent=Read (Join-Path $checks 'supervisor-start.json')
   $destination=Join-Path $checks 'preparation-invocation';New-Item -ItemType Directory $destination|Out-Null
   $read={$script:r74Snapshot};$clock={[DateTimeOffset]::UtcNow};$wait={throw 'UNEXPECTED_RPC_RETRY'}
   $save={param($n,$v) New-Record (Join-Path $destination $n) $v}.GetNewClosure()
   $probe={$child}.GetNewClosure()
   $g=Invoke-M4RpcPreparation $script:r74Receipt $parent $before (Get-M3TcpStateType) $a.run_id $read $clock $wait $save $probe
   if($g.ExitCode -ne 0){throw ('RPC_REHEARSAL_GATE:'+ $g.Error)}
   Event 'ACTUAL_RPC_CONSUMER_SAVED_RESPONSE' @{World=$g.Rpc.world_id;Type=$g.Rpc.world_id.GetType().FullName}
  }elseif($Name -ceq 'window-show' -or $Name -ceq 'window-close'){
   $named=@{};for($i=3;$i -lt $Arguments.Count;$i+=2){$named[$Arguments[$i].TrimStart('-')]=$Arguments[$i+1]}
   Invoke-FixtureScript (Join-Path $fixture 'scripts/m3_pi_window.ps1') $named|Out-Null
   if($Name -ceq 'window-close'){$script:serverClosed=$true}
  }elseif($Name -ceq 'runtime'){
   $script:runtimeArguments=@{Executable=$Executable;Arguments=$Arguments;WorkingDirectory=$root;Evidence='CAPTURED_BEFORE_ANY_WSL_OR_RUNTIME_PROCESS'}
   $script:runtimeArguments|ConvertTo-Json -Depth 12|Set-Content "$fixture/runtime-argv.json" -Encoding utf8
   throw 'REHEARSAL_STOP_BEFORE_RUNTIME_PROCESS'
  }else{throw ('UNEXPECTED_PROCESS_PORT:'+ $Name)}
  $process=[pscustomobject]@{Id=74002;HasExited=$true;ExitCode=0}
  $process|Add-Member ScriptMethod WaitForExit {param($timeout)return $true}
  return @{Process=$process;Name=$Name;ExitCode=0}
 }
}
$script:r74Receipt=$null;$script:r74Snapshot=$null
function Get-R74FileContextText($node,[string]$path){
 $text=$node.Extent.Text;$offset=$node.Extent.StartOffset
 $variables=@($node.FindAll({param($v)$v -is [Management.Automation.Language.VariableExpressionAst] -and
  $v.VariablePath.UserPath -in @('PSScriptRoot','PSCommandPath')},$true))
 foreach($v in ($variables|Sort-Object {$_.Extent.StartOffset} -Descending)){
  $value=if($v.VariablePath.UserPath -eq 'PSScriptRoot'){Split-Path $path -Parent}else{$path}
  $literal="'"+$value.Replace("'","''")+"'"
  # Only variable tokens are replaced; quoted literal text stays byte-for-byte.
  # Inside an expandable string use an expression, not literal quote characters.
  $parent=$v.Parent;$insideString=$false
  while($null -ne $parent){
   if($parent -is [Management.Automation.Language.SubExpressionAst]){break}
   if($parent -is [Management.Automation.Language.ExpandableStringExpressionAst]){$insideString=$true;break}
   $parent=$parent.Parent
  }
  $replacement=if($insideString){'$('+ $literal +')'}else{$literal}
  $start=$v.Extent.StartOffset-$offset;$end=$v.Extent.EndOffset-$offset
  $text=$text.Substring(0,$start)+$replacement+$text.Substring($end)
 }
 return $text
}
function Render-OfflineText($path){
 $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
 if($errors.Count){throw 'SOURCE_PARSE_FAILED'}
 $text=[IO.File]::ReadAllText($path);$edits=[Collections.Generic.List[object]]::new()
 foreach($n in $ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst]},$true)){
  if($ports.ContainsKey($n.Name)){$edits.Add(@{Start=$n.Extent.StartOffset;End=$n.Extent.EndOffset;Text=('function '+$n.Name+' {'+$ports[$n.Name].ToString()+'}');Kind='OS_PORT_'+$n.Name})}
 }
 foreach($n in $ast.FindAll({param($n)$n -is [Management.Automation.Language.ExitStatementAst] -or $n -is [Management.Automation.Language.VariableExpressionAst] -or $n -is [Management.Automation.Language.CommandAst]},$true)){
  if(@($edits|Where-Object {$n.Extent.StartOffset -ge $_.Start -and $n.Extent.EndOffset -le $_.End}).Count){continue}
  $replacement=$null;$kind=$null
  if($n -is [Management.Automation.Language.ExitStatementAst]){$replacement='throw [R74Exit]::new([int]('+ $n.Pipeline.Extent.Text+'))';$kind='OFFLINE_EXIT_CAPTURE'}
  elseif($n -is [Management.Automation.Language.VariableExpressionAst] -and $n.VariablePath.UserPath -in @('PSScriptRoot','PSCommandPath')){
   $replacement=Get-R74FileContextText $n $path;$kind='SCRIPT_PATH_CONTEXT'
  }elseif($n -is [Management.Automation.Language.CommandAst] -and $n.InvocationOperator -eq 'Ampersand' -and $n.CommandElements[0].Extent.Text -ceq '$shell'){
   $replacement='Invoke-OfflineShell '+(($n.CommandElements|Select-Object -Skip 1|ForEach-Object {Get-R74FileContextText $_ $path}) -join ' ');$kind='OWNED_POWERSHELL_PROCESS_PORT'
  }elseif($n -is [Management.Automation.Language.CommandAst] -and $n.InvocationOperator -eq 'Ampersand' -and $n.CommandElements[0].Extent.Text -match "'readback.ps1'"){
   $replacement='Invoke-OfflineReadback '+(($n.CommandElements|Select-Object -Skip 1|ForEach-Object {Get-R74FileContextText $_ $path}) -join ' ');$kind='INDEPENDENT_OS_READBACK_PORT'
  }elseif($n -is [Management.Automation.Language.CommandAst] -and $n.InvocationOperator -eq 'Dot'){
   $replacement='Import-Functions '+(Get-R74FileContextText $n.CommandElements[0] $path);$kind='DOT_SOURCE_FUNCTIONS_ONLY'
  }
  if($null -ne $replacement){$edits.Add(@{Start=$n.Extent.StartOffset;End=$n.Extent.EndOffset;Text=$replacement;Kind=$kind})}
 }
 foreach($e in ($edits|Sort-Object Start -Descending)){$text=$text.Substring(0,$e.Start)+$e.Text+$text.Substring($e.End);$sourceEdits.Add(@{File=$path;Kind=$e.Kind;Start=$e.Start;End=$e.End})}
 return $text
}
function Import-Functions($path){
 $text=Render-OfflineText $path;$tokens=$null;$errors=$null
 $ast=[Management.Automation.Language.Parser]::ParseInput($text,[ref]$tokens,[ref]$errors)
 if($errors.Count){throw ($errors|Out-String)}
 foreach($n in $ast.EndBlock.Statements|Where-Object {$_ -is [Management.Automation.Language.FunctionDefinitionAst]}){
  # Script scope keeps the original function calls resolvable across producer/consumer stages.
  . ([scriptblock]::Create($n.Extent.Text.Replace(('function '+$n.Name),('function script:'+$n.Name))))
 }
}
function Invoke-FixtureScript($path,$parameters){
 $text=Render-OfflineText $path
 try{& ([scriptblock]::Create($text)) @parameters;$global:LASTEXITCODE=0}
 catch [R74Exit] {$global:LASTEXITCODE=$_.Exception.Code}
}
# Preparation producers have already written the final fixture with the real Python writer.
$root=$fixture;$out=$recordDir;$ApprovalPath=Join-Path $out 'approval-pending-diagnostics.json'
$hostAddress='172.29.80.1';$peer='172.29.86.81'
Import-Functions "$fixture/scripts/invoke_m4_scenario_session.ps1"
Import-Functions "$fixture/scripts/start_m1_town02.ps1"
$pending=Read-Approval -BeforeDiagnostics
$plan=Invoke-Live3LauncherPreflight
if(-not $plan.CanStart){throw 'LAUNCHER_PLAN_FAILED'}
Event 'AUTHORITY_SOURCE_PROFILE_AND_DISK_PRE_WSL' $plan.Code
Import-Functions "$fixture/scripts/invoke_m4_live3_preparation.ps1"
$proof=Read-Live3UacNotification $out $pending
Event 'NOTIFICATION_PRE_WSL_ACTUAL_CONSUMER' $proof
Record 'delivery-pre-wsl.json' (Assert-Live3Delivery -Claim)
Event 'OFFICIAL_DELIVERY_CLAIM_FIXTURE_ONLY' (Read "$out/delivery-claimed.json")
$prepAst=[Management.Automation.Language.Parser]::ParseFile("$fixture/scripts/invoke_m4_live3_preparation.ps1",[ref]$null,[ref]$null)
foreach($name in @('arguments','probeArgs')){
 $assign=@($prepAst.FindAll({param($n)$n -is [Management.Automation.Language.AssignmentStatementAst] -and $n.Left.Extent.Text -ceq ('$'+$name)},$true))
 if($assign.Count -ne 1){throw 'PREPARATION_ARGV_WRITER_NOT_UNIQUE'}
 $role='peer';. ([scriptblock]::Create($assign[0].Extent.Text))
 $value=Get-Variable -Name $name -ValueOnly
 Event ('OFFICIAL_PREPARATION_ARGV_'+$name) $value
}
# Windows cannot prove Linux imports/network in this rehearsal. They are an explicit external port.
Event 'WSL_NETWORK_IMPORT_UAC_PORTS_NOT_EXECUTED' @{actual=$false;readyFixtureOnly=$true}
@{Status='ALL_PREFLIGHT_GATES_PASS';HolderPid=74003}|ConvertTo-Json|Set-Content "$out/ready-for-uac.json" -Encoding utf8
$second=Read-Live3UacNotification $out $pending -RequireReady
if($second.SHA256 -cne $proof.SHA256){throw 'NOTIFICATION_CHANGED'}
# The production Record call writes the supplied environment-success port result.
$record=$prepAst.FindAll({param($n)$n -is [Management.Automation.Language.CommandAst] -and $n.Extent.Text.StartsWith("Record 'preflight-assessment.json'")},$true)
if(@($record).Count -ne 1){throw 'PREFLIGHT_WRITER_NOT_UNIQUE'}
$fresh=$pending;. ([scriptblock]::Create($record.Extent.Text))
Push-Location $fixture
try{Invoke-FixtureScript "$out/run-once.ps1" @{}}
finally{Pop-Location}
@{trace=@($trace);source_substitutions=@($sourceEdits);version=$PSVersionTable;
 errors=@($Error|ForEach-Object {@{message=$_.Exception.Message;stack=$_.ScriptStackTrace;position=$_.InvocationInfo.PositionMessage}})}|
 ConvertTo-Json -Depth 20|Set-Content "$fixture/harness-diagnostics.json" -Encoding utf8
if($null -eq $script:runtimeArguments){throw 'CONNECTED_REHEARSAL_DID_NOT_REACH_RUNTIME_BOUNDARY'}
$closed=Read "$out/execution-closed.json"
if($closed.ApplyExit -ne 0 -or $closed.RestoreExit -ne 0 -or $closed.SessionExit -ne 1){throw 'HELPER_EXIT_PROPAGATION'}
Event 'REAL_RUN_ONCE_ADMIN_HELPERS_AND_SESSION_FINALLY' $closed
@{status='OFFLINE_CONNECTED_PATH_REACHED_PYTHON_BOUNDARY';saved_run=$SavedRun;trace=@($trace);source_substitutions=@($sourceEdits);actual_wsl=0;actual_uac=0;actual_server=0;actual_ros=0;actual_cycles=0}|ConvertTo-Json -Depth 20|Set-Content "$fixture/powershell-summary.json" -Encoding utf8
