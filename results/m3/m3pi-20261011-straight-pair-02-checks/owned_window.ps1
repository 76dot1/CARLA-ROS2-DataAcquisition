param([ValidateSet('baseline','candidate')][string]$Policy,[ValidateSet('Show','Inspect','Close')][string]$Action='Inspect')
$ErrorActionPreference='Stop'
$endpointRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$receipt=Get-Content -LiteralPath (Join-Path $endpointRoot "results/m3/m3pi-20261011-straight-$Policy-02-server/server-started.json") -Raw | ConvertFrom-Json
$checks=Join-Path $endpointRoot "results/m3/m3pi-20261011-straight-$Policy-02-checks"
$file=Join-Path $checks ('server-window-'+$Action.ToLower()+'.json')
if(Test-Path -LiteralPath $file) { throw 'Window action already recorded; no repeat' }
$owned=Get-CimInstance Win32_Process -Filter "ProcessId=$($receipt.ServerPid)"
if (-not $owned -or $owned.ExecutablePath -ne $receipt.Plan.Executable -or [Math]::Abs(($owned.CreationDate.ToUniversalTime()-[datetime]$receipt.CreatedAt).TotalSeconds) -gt 0.01) { throw 'New server identity mismatch; no window action performed' }
$ports=@(Get-NetTCPConnection -ErrorAction Stop | Where-Object { $_.LocalPort -in 2000,2001,2002 } | Select-Object LocalAddress,LocalPort,State,OwningProcess)
if (@($ports | Where-Object { $_.State -eq 'Listen' -and $_.OwningProcess -ne $owned.ProcessId }).Count -gt 0) { throw 'Port owner mismatch' }
if ($Action -ne 'Close' -and @($ports | Where-Object { $_.LocalPort -eq 2000 -and $_.State -eq 'Listen' -and $_.OwningProcess -eq $owned.ProcessId }).Count -ne 1) { throw 'Owned RPC listener missing' }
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
$data=@{Action=$Action;ObservedAt=[DateTimeOffset]::Now.ToString('o');ServerPid=$owned.ProcessId;Executable=$owned.ExecutablePath;CreatedAt=$owned.CreationDate.ToUniversalTime().ToString('o');Windows=$windows;Ports=$ports}

if(Test-Path -LiteralPath $file) { throw 'Window receipt already exists' }
$data | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $file -Encoding utf8
$data | ConvertTo-Json -Depth 8
if($windows.Count -ne 1) { throw 'Expected one owned Unreal window' }
