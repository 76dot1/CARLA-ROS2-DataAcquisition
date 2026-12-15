param([ValidateSet('baseline','candidate')][string]$Policy)
$ErrorActionPreference='Stop'
$piRoot=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$piChecks=Join-Path $piRoot "results/m3/m3pi-20261010-straight-$Policy-01-checks"
Set-Location -LiteralPath $piRoot
$Host.UI.RawUI.WindowTitle="CARLA Straight PI $Policy - ONE authorized run"
Add-Type -TypeDefinition @'
using System;using System.Runtime.InteropServices;
public class PilotConsole {
 [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
}
'@
$piHandle=[PilotConsole]::GetConsoleWindow()
@{Pid=$PID;CreatedAt=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o');Handle=$piHandle.ToInt64();Visible=[PilotConsole]::IsWindowVisible($piHandle);Minimized=[PilotConsole]::IsIconic($piHandle)} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $piChecks 'console-ready.json') -Encoding utf8
Write-Host 'Waiting for verified CARLA screen and observation readiness. No drive yet.'
$piDeadline=[DateTimeOffset]::UtcNow.AddMinutes(10)
while(-not (Test-Path -LiteralPath (Join-Path $piChecks 'start-run.flag'))) {
 if([DateTimeOffset]::UtcNow -gt $piDeadline){throw 'Screen gate timeout: NOT_RUN'}
 Start-Sleep -Milliseconds 500
}
& 'D:/CARLA/client-check/Scripts/python.exe' -u -B -X utf8 (Join-Path $PSScriptRoot 'invoke_once.py') $Policy 2>&1 | Tee-Object -FilePath (Join-Path $piChecks 'runtime.log')
$piExit=$LASTEXITCODE
@{ExitCode=$piExit;FinishedAt=[DateTimeOffset]::Now.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $piChecks 'console-exit.json') -Encoding utf8
Write-Host "Runner finished, exit $piExit. No retry."
exit $piExit
