. ./scripts/run_m1_windows_session.ps1
$folder='results/m3/m3urban-20261003-ego-only-video-01-checks'
$record=Read-M1Json 'results/m3/m3urban-20261003-ego-only-video-01-server/server-started.json'
$current=Get-M1CurrentServer $record.ServerPid
Assert-M1Identity $record $current
Add-Type @"
using System;using System.Text;using System.Runtime.InteropServices;
public class UrbanWindow {
 public delegate bool EnumProc(IntPtr h,IntPtr l);
 [DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc p,IntPtr l);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h,out uint p);
 [DllImport("user32.dll")] public static extern int GetClassName(IntPtr h,StringBuilder s,int n);
 [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h,int n);
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
}
"@
$owned=New-Object System.Collections.Generic.List[System.IntPtr]
[UrbanWindow]::EnumWindows({param($h,$l) [uint32]$owner=0;[void][UrbanWindow]::GetWindowThreadProcessId($h,[ref]$owner);$s=New-Object System.Text.StringBuilder 256;[void][UrbanWindow]::GetClassName($h,$s,256);if($owner -eq $record.ServerPid -and $s.ToString() -eq 'UnrealWindow'){$owned.Add($h)};return $true},[IntPtr]::Zero) | Out-Null
if($owned.Count -ne 1){throw 'Expected exactly one new owned UnrealWindow'}
Assert-M1Identity $record (Get-M1CurrentServer $record.ServerPid)
[void][UrbanWindow]::ShowWindow($owned[0],9)
$foreground=[UrbanWindow]::SetForegroundWindow($owned[0])
$visible=[UrbanWindow]::IsWindowVisible($owned[0])
Write-M1NewJson "$folder/window-visible.json" @{pid=$record.ServerPid;handle=$owned[0].ToInt64();identity=$current;visible=$visible;foreground_request=$foreground;time=[DateTimeOffset]::Now.ToString('o');ports=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue|Where-Object LocalPort -in 2000,2001,2002|Select-Object LocalPort,OwningProcess)}
if(-not $visible){throw 'Window not visible; runner forbidden'}
"VERIFIED visible PID $($record.ServerPid)"
