param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot -Parent;$out=[IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory $out -ErrorAction Stop|Out-Null
$target="$root/scripts/m3_pi_window.ps1"
. "$root/scripts/m4_rpc_preparation.ps1"
$tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($target,[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'PARSE_ERROR'}
$fn=$ast.Find({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'Assert-M4WindowRpcEvidence'},$true)
. ([scriptblock]::Create($fn.Extent.Text))
$base="$root/results/m4/m4sr-live3-12455ac5c84b4f479c706096dad93bb5"
function Read($path){Get-Content -LiteralPath $path -Raw|ConvertFrom-Json -DateKind String}
$receipt=Read "$base-server/server-started.json";$gate=Read "$base-checks/preparation-invocation/gate.json"
$post=Get-ChildItem "$base-checks/preparation-invocation/rpc-os-after-*.json"|Select-Object -Last 1
$ports=(Read $post.FullName).Ports
$run=$gate.RunId;$now=[DateTimeOffset]::Parse($gate.Last.ObservedUTC).AddSeconds(1)
function Clone($v){$v|ConvertTo-Json -Depth 30|ConvertFrom-Json -DateKind String}
function Assert($v){if(-not $v){throw 'ASSERTION_FAILED'}}
function Reject([scriptblock]$f,[string]$message){try{& $f;throw 'DID_NOT_REJECT'}catch{if($_.Exception.Message -notlike ('*'+$message+'*')){throw}}}
$results=@()
function Check($id,[scriptblock]$f){try{& $f|Out-Null;$r=@{id=$id;status='PASS'}}catch{$r=@{id=$id;status='FAIL';error=($_|Out-String)}};$script:results+=,$r;$r|ConvertTo-Json -Compress|Add-Content "$out/checks.jsonl" -Encoding utf8}
Check 'saved_actual_rpc_proof_with_null_finwait' {Assert-M4WindowRpcEvidence $gate $receipt $ports $run $now}
Check 'same_saved_ports_fail_legacy_listener' {Assert (@($ports|Where-Object {$_.LocalPort -eq 2000 -and $_.State -eq 'Listen'}).Count -eq 0)}
Check 'wrong_run_rejected' {Reject {Assert-M4WindowRpcEvidence $gate $receipt $ports 'wrong' $now} 'PROOF_BINDING'}
Check 'wrong_pid_rejected' {$g=Clone $gate;$g.Last.ApprovedServerPid=1;Reject {Assert-M4WindowRpcEvidence $g $receipt $ports $run $now} 'PROOF_BINDING'}
Check 'wrong_executable_rejected' {$g=Clone $gate;$g.Last.ExpectedExecutable='wrong';Reject {Assert-M4WindowRpcEvidence $g $receipt $ports $run $now} 'PROOF_BINDING'}
Check 'failed_rpc_rejected' {$g=Clone $gate;$g.Rpc.status='FAIL';Reject {Assert-M4WindowRpcEvidence $g $receipt $ports $run $now} 'RESPONSE_INVALID'}
Check 'wrong_map_rejected' {$g=Clone $gate;$g.Rpc.map_raw='Town01';Reject {Assert-M4WindowRpcEvidence $g $receipt $ports $run $now} 'RESPONSE_INVALID'}
Check 'expired300_rejected' {Reject {Assert-M4WindowRpcEvidence $gate $receipt $ports $run ([DateTimeOffset]::Parse($receipt.CreatedAt).AddSeconds(300))} 'WINDOW_EXPIRED'}
Check 'foreign_port_owner_rejected' {$p=Clone $ports;$p[0].OwningProcess=1;Reject {Assert-M4WindowRpcEvidence $gate $receipt $p $run $now} 'PORT_OWNER_MISMATCH'}
Check 'missing_endpoint_rejected' {$p=@($ports|Where-Object LocalPort -ne 2000);Reject {Assert-M4WindowRpcEvidence $gate $receipt $p $run $now} 'PORT_OWNER_MISMATCH'}
Check 'null_no_rpc_proof_rejected' {Reject {Assert-M4WindowRpcEvidence $null $receipt $ports $run $now} 'RunId'}
Check 'actual_script_show_close_with_native_double' {
 Add-Type -TypeDefinition @'
using System;using System.Text;
public class EndpointOwnedWindow {
 public struct Rect { public int Left,Top,Right,Bottom; }
 public static long[] Owned(uint p){return new long[]{123};}
 public static int GetClassName(IntPtr h,StringBuilder s,int n){s.Append("UnrealWindow");return 1;}
 public static bool ShowWindowAsync(IntPtr h,int c){return true;}
 public static bool SetForegroundWindow(IntPtr h){return true;}
 public static IntPtr GetForegroundWindow(){return new IntPtr(123);}
 public static bool IsWindowVisible(IntPtr h){return true;}
 public static bool IsIconic(IntPtr h){return false;}
 public static bool GetWindowRect(IntPtr h,ref Rect r){return true;}
 public static bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l){return true;}
}
'@
 $r=Clone $receipt;$g=Clone $gate;$r.CreatedAt=[DateTimeOffset]::UtcNow.AddSeconds(-245).ToString('o')
 $g.Last.ExpectedCreatedUTC=$r.CreatedAt;$g.Last.ObservedUTC=[DateTimeOffset]::UtcNow.AddSeconds(-1).ToString('o')
 $r|ConvertTo-Json -Depth 30|Set-Content "$out/receipt.json" -Encoding utf8
 $g|ConvertTo-Json -Depth 30|Set-Content "$out/gate.json" -Encoding utf8
 function Get-CimInstance {return [pscustomobject]@{ExecutablePath=$r.Plan.Executable;ProcessId=$r.ServerPid;CreationDate=[DateTimeOffset]::Parse($r.CreatedAt).UtcDateTime}}
 function Get-NetTCPConnection {return $ports}
 & $target -ReceiptPath "$out/receipt.json" -OutputDirectory $out -Action Show -RpcPreparationGatePath "$out/gate.json" -ExpectedRunId $run
 Assert ((Read "$out/server-window-show.json").ReadinessBasis -ceq 'OFFICIAL_RPC_PROOF_AND_CURRENT_PID_ENDPOINT')
 & $target -ReceiptPath "$out/receipt.json" -OutputDirectory $out -Action Close
 Assert ((Read "$out/server-window-close.json").Action -ceq 'Close')
}
Check 'official_live3_only_caller_parse' {
 $t=Get-Content "$root/scripts/invoke_m4_scenario_session.ps1" -Raw
 Assert ($t.Contains("if(`$live3){`$showArgs+=@('-RpcPreparationGatePath'"))
 $err=$null;$tok=$null;[void][Management.Automation.Language.Parser]::ParseInput($t,[ref]$tok,[ref]$err);Assert (-not $err.Count)
}
@{scope='OFFLINE_SAVED_RPC_AND_NATIVE_WINDOW_DOUBLE';count=$results.Count;tests=$results;failed=@($results|Where-Object status -ne 'PASS').Count;actual_rpc=0;native_window_actions=0}|ConvertTo-Json -Depth 20|Set-Content "$out/summary.json" -Encoding utf8
if(@($results|Where-Object status -ne 'PASS').Count){exit 1};exit 0
