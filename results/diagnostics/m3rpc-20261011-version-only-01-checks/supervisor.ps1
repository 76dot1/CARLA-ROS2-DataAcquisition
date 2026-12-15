$ErrorActionPreference='Stop'
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$server=Join-Path (Split-Path $PSScriptRoot) 'm3rpc-20261011-version-only-01-server'
$code=0
try {
  & (Join-Path $root 'scripts/start_m1_town02.ps1') -Mode Start -InstallRoot 'D:/CARLA/0.9.16' -OutputDirectory $server -Renderer Default -CaptureLogs | Out-File (Join-Path $PSScriptRoot 'launcher-return.json') -Encoding utf8
} catch {
  $code=1
  $_ | Out-String | Out-File (Join-Path $PSScriptRoot 'supervisor-exception.txt') -Encoding utf8
} finally {
  @{UTC=[DateTimeOffset]::UtcNow.ToString('o');SupervisorPid=$PID;SupervisorExitCode=$code} | ConvertTo-Json | Set-Content (Join-Path $PSScriptRoot 'supervisor-exit.json') -Encoding utf8
}
exit $code
