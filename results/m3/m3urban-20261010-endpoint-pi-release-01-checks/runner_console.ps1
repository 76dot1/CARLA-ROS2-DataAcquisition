$ErrorActionPreference = 'Stop'
$endpointChecks = $PSScriptRoot
$endpointRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
Set-Location -LiteralPath $endpointRoot
$Host.UI.RawUI.WindowTitle = 'CARLA PI Candidate 1 - ONE authorized run'
Write-Host 'Endpoint verification: waiting for preflight and screen gate.'
@{Pid=$PID;CreatedAt=(Get-Process -Id $PID).StartTime.ToUniversalTime().ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $endpointChecks 'console-ready.json') -Encoding utf8
$endpointDeadline = [DateTimeOffset]::UtcNow.AddMinutes(10)
while (-not (Test-Path -LiteralPath (Join-Path $endpointChecks 'start-run.flag'))) {
    if ([DateTimeOffset]::UtcNow -gt $endpointDeadline) { throw 'Screen gate timeout: actual NOT_RUN' }
    Start-Sleep -Milliseconds 500
}
& 'D:/CARLA/client-check/Scripts/python.exe' -u -B -X utf8 (Join-Path $endpointChecks 'invoke_once.py') 2>&1 | Tee-Object -FilePath (Join-Path $endpointChecks 'runtime.log')
$endpointExit = $LASTEXITCODE
@{ExitCode=$endpointExit;FinishedAt=[DateTimeOffset]::Now.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $endpointChecks 'console-exit.json') -Encoding utf8
Write-Host "Runner finished, exit $endpointExit. No retry will run."
exit $endpointExit
