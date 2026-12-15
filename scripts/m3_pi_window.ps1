# Reused owned-window protocol; new receipt/output parameters replace historical paths.
param([Parameter(Mandatory)][string]$ReceiptPath,[Parameter(Mandatory)][string]$OutputDirectory,
      [ValidateSet('Show','Inspect','Close')][string]$Action='Inspect',
      [string]$RpcPreparationGatePath,[string]$ExpectedRunId)
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'm4_rpc_preparation.ps1')
function Assert-M4WindowRpcEvidence($gate,$receipt,$ports,[string]$run,[DateTimeOffset]$now) {
 # Consume the official read-only RPC proof, never reinterpret null/FinWait1 as Listen.
 if($run -cnotmatch '^m4sr-live3-[a-f0-9]{32}$' -or $gate.RunId -cne $run -or
    $gate.Status -cne 'RPC_PREPARATION_GATE_PASS' -or $gate.RpcStatus -cne 'PASS' -or
    $gate.AllowRpcProbe -ne $true -or $gate.Scope -cne 'READ_ONLY_RPC_AND_OWNED_OS' -or
    $gate.Last.ReadyForRpcProbe -ne $true -or $gate.Last.ApprovedServerPid -ne $receipt.ServerPid -or
    $gate.Last.ExpectedExecutable -cne $receipt.Plan.Executable -or
    [DateTimeOffset]::Parse($gate.Last.ExpectedCreatedUTC) -ne [DateTimeOffset]::Parse($receipt.CreatedAt)) {
  throw 'WINDOW_RPC_PROOF_BINDING_INVALID'
 }
 $rpc=$gate.Rpc
 if($rpc.status -cne 'PASS' -or $rpc.run_id -cne $run -or $rpc.host -cne '172.29.80.1' -or $rpc.port -ne 2000 -or
    $rpc.client_version -cne '0.9.16' -or $rpc.server_version -cne '0.9.16' -or
    ($rpc.map_raw -split '/')[-1] -cne 'Town02' -or -not (Test-M4RpcWorldId $rpc.world_id) -or
    $null -eq $rpc.mutation_calls -or @($rpc.mutation_calls).Count -ne 0) {
  throw 'WINDOW_RPC_RESPONSE_INVALID'
 }
 $created=[DateTimeOffset]::Parse($receipt.CreatedAt);$observed=[DateTimeOffset]::Parse($gate.Last.ObservedUTC)
 if($observed -lt $created -or $observed -gt $now -or ($now-$created).TotalSeconds -ge 300) {
  throw 'WINDOW_RPC_PREPARATION_WINDOW_EXPIRED'
 }
 # Current OS observation still binds reserved endpoints to this live PID.
 if(@($ports|Where-Object {$_.OwningProcess -ne $receipt.ServerPid}).Count -or
    @($ports|Where-Object {$_.LocalPort -eq 2000 -and $_.LocalAddress -in @('0.0.0.0','172.29.80.1')}).Count -lt 1) {
  throw 'WINDOW_RPC_CURRENT_PORT_OWNER_MISMATCH'
 }
}
$receipt=Get-Content -LiteralPath $ReceiptPath -Raw | ConvertFrom-Json -DateKind String
$checks=[IO.Path]::GetFullPath($OutputDirectory)
$file=Join-Path $checks ('server-window-'+$Action.ToLower()+'.json')
if(Test-Path -LiteralPath $file) { throw 'Window action already recorded; no repeat' }
$owned=Get-CimInstance Win32_Process -Filter "ProcessId=$($receipt.ServerPid)"
if (-not $owned -or $owned.ExecutablePath -ne $receipt.Plan.Executable -or [Math]::Abs(($owned.CreationDate.ToUniversalTime()-[DateTimeOffset]::Parse($receipt.CreatedAt).UtcDateTime).TotalSeconds) -gt 0.01) { throw 'New server identity mismatch; no window action performed' }
$ports=@(Get-NetTCPConnection -ErrorAction Stop | Where-Object { $_.LocalPort -in 2000,2001,2002 } | Select-Object LocalAddress,LocalPort,State,OwningProcess)
if (@($ports | Where-Object { $_.State -eq 'Listen' -and $_.OwningProcess -ne $owned.ProcessId }).Count -gt 0) { throw 'Port owner mismatch' }
$readinessBasis='LEGACY_OS_LISTENER'
if($RpcPreparationGatePath -or $ExpectedRunId) {
 if($Action -cne 'Show' -or -not $RpcPreparationGatePath -or -not $ExpectedRunId){throw 'WINDOW_RPC_ARGUMENT_CONTRACT'}
 $gate=Get-Content -LiteralPath $RpcPreparationGatePath -Raw|ConvertFrom-Json -DateKind String
 Assert-M4WindowRpcEvidence $gate $receipt $ports $ExpectedRunId ([DateTimeOffset]::UtcNow)
 $readinessBasis='OFFICIAL_RPC_PROOF_AND_CURRENT_PID_ENDPOINT'
} elseif ($Action -ne 'Close' -and @($ports | Where-Object { $_.LocalPort -eq 2000 -and $_.State -eq 'Listen' -and $_.OwningProcess -eq $owned.ProcessId }).Count -ne 1) { throw 'Owned RPC listener missing' }
if (-not ('EndpointOwnedWindow' -as [type])) { Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Text;
public class EndpointOwnedWindow {
 public delegate bool Callback(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] public static extern bool EnumWindows(Callback c, IntPtr l);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
 [DllImport("user32.dll")] public static extern bool ShowWindowAsync(IntPtr h, int c);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern int GetClassName(IntPtr h, StringBuilder b, int n);
 [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
 [StructLayout(LayoutKind.Sequential)] public struct Rect { public int Left,Top,Right,Bottom; }
 [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out Rect r);
 public static long[] Owned(uint p) { var found=new List<long>(); EnumWindows((h,l)=>{uint actual;GetWindowThreadProcessId(h,out actual);if(actual==p)found.Add(h.ToInt64());return true;},IntPtr.Zero);return found.ToArray(); }
}
'@
}
$windows=@()
$unrealHandles=@([EndpointOwnedWindow]::Owned($receipt.ServerPid) | Where-Object {
 $n=[Text.StringBuilder]::new(256);[void][EndpointOwnedWindow]::GetClassName([IntPtr]$_,$n,256);$n.ToString() -eq 'UnrealWindow'
})
if($unrealHandles.Count -ne 1) { throw 'Expected exactly one owned UnrealWindow before action' }
foreach($handle in $unrealHandles) {
 $h=[IntPtr]$handle;$name=[Text.StringBuilder]::new(256);[void][EndpointOwnedWindow]::GetClassName($h,$name,256)
 if($name.ToString() -ne 'UnrealWindow') { continue }
 $applied=$null
 if($Action -eq 'Show') { $applied=[EndpointOwnedWindow]::ShowWindowAsync($h,9);[void][EndpointOwnedWindow]::SetForegroundWindow($h);Start-Sleep -Milliseconds 500 }
 if($Action -eq 'Close') { $applied=[EndpointOwnedWindow]::PostMessage($h,0x0010,[IntPtr]::Zero,[IntPtr]::Zero) }
 $rect=[EndpointOwnedWindow+Rect]::new();[void][EndpointOwnedWindow]::GetWindowRect($h,[ref]$rect)
 $windows+=@{Handle=$handle;Class=$name.ToString();Visible=[EndpointOwnedWindow]::IsWindowVisible($h);Minimized=[EndpointOwnedWindow]::IsIconic($h);Rect=$rect;ActionResult=$applied;Foreground=([EndpointOwnedWindow]::GetForegroundWindow().ToInt64() -eq $handle)}
}
$data=@{Action=$Action;ObservedAt=[DateTimeOffset]::Now.ToString('o');ServerPid=$owned.ProcessId;Executable=$owned.ExecutablePath;CreatedAt=$owned.CreationDate.ToUniversalTime().ToString('o');Windows=$windows;Ports=$ports;ReadinessBasis=$readinessBasis;RpcProofRunId=$ExpectedRunId}

if(Test-Path -LiteralPath $file) { throw 'Window receipt already exists' }
$data | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $file -Encoding utf8
$data | ConvertTo-Json -Depth 8
if($windows.Count -ne 1) { throw 'Expected one owned Unreal window' }
