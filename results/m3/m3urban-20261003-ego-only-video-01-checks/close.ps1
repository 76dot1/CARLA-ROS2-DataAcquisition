. ./scripts/run_m1_windows_session.ps1
$folder='results/m3/m3urban-20261003-ego-only-video-01-checks'
$record=Read-M1Json 'results/m3/m3urban-20261003-ego-only-video-01-server/server-started.json'
$current=Get-M1CurrentServer $record.ServerPid
Assert-M1Identity $record $current
Add-Type @"
using System;using System.Runtime.InteropServices;
public class DiagnosticClose {
 public delegate bool EnumProc(IntPtr h,IntPtr l);
 [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc p,IntPtr l);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
 [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h,uint m,IntPtr w,IntPtr l);
}
"@
$visible=Read-M1Json "$folder/window-visible.json"
$owned=New-Object System.Collections.Generic.List[System.IntPtr]
[DiagnosticClose]::EnumWindows({param($h,$l) [uint32]$owner=0;[void][DiagnosticClose]::GetWindowThreadProcessId($h,[ref]$owner);if($owner -eq $record.ServerPid -and $h.ToInt64() -eq $visible.handle){$owned.Add($h)};return $true},[IntPtr]::Zero) | Out-Null
if($owned.Count -ne 1){throw "Expected exactly one verified UnrealWindow"}
Assert-M1Identity $record (Get-M1CurrentServer $record.ServerPid)
$process=Get-Process -Id $record.ServerPid
$receipt=@{pid=$record.ServerPid;path=$current.Path;created_utc=$current.CreatedAt;identity_match=$true;forced_termination=$false;request_at=(Get-Date -Format o);close_messages=$owned.Count}
foreach($handle in $owned){[void][DiagnosticClose]::PostMessage($handle,0x0010,[IntPtr]::Zero,[IntPtr]::Zero)}
$receipt.exited=$process.WaitForExit(30000)
$receipt.exit_code=if($receipt.exited){$process.ExitCode}else{$null}
$receipt.ports=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue|Where-Object LocalPort -in 2000,2001,2002|Select-Object LocalPort,OwningProcess)
$receipt.finished_at=Get-Date -Format o
Write-M1NewJson "$folder/server-close.json" $receipt
$receipt|ConvertTo-Json -Depth 5
