param([ValidateSet('baseline','candidate')][string]$Policy)
$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$checks=Join-Path $root "results/m3/m3pi-20261011-straight-$Policy-02-checks"
$server=Join-Path $root "results/m3/m3pi-20261011-straight-$Policy-02-server"
$code=0
try {& (Join-Path $root 'scripts/start_m1_town02.ps1') -Mode Start -InstallRoot 'D:/CARLA/0.9.16' -OutputDirectory $server -Renderer Default -CaptureLogs | Out-File (Join-Path $checks 'launcher-return.json') -Encoding utf8}
catch {$code=1;$_|Out-String|Out-File (Join-Path $checks 'supervisor-exception.txt') -Encoding utf8}
finally {@{UTC=[DateTimeOffset]::UtcNow.ToString('o');SupervisorPid=$PID;SupervisorExitCode=$code}|ConvertTo-Json|Set-Content (Join-Path $checks 'supervisor-exit.json') -Encoding utf8}
exit $code
