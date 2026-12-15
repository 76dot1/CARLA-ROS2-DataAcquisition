Set-Location ([IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..')))
. ./scripts/run_m1_windows_session.ps1
$Host.UI.RawUI.WindowTitle='CARLA ego-only urban: live control panel'
$checks='results/m3/m3urban-20261003-ego-only-video-01-checks'
Write-M1NewJson "$checks/invocation.json" @{python='D:/CARLA/client-check/Scripts/python.exe';args=@('-u','-B','scripts/run_m3_urban_ego.py','results/m3/m3urban-20261003-ego-only-video-01','--config','config/m3_urban_ego_only.json');time=[DateTimeOffset]::Now.ToString('o')}
try {
 & D:/CARLA/client-check/Scripts/python.exe -u -B scripts/run_m3_urban_ego.py results/m3/m3urban-20261003-ego-only-video-01 --config config/m3_urban_ego_only.json 2>&1 | Tee-Object -FilePath "$checks/runtime.log"
 $code=$LASTEXITCODE
} finally {
 Write-M1NewJson "$checks/client-exit.json" @{exit_code=$code;time=[DateTimeOffset]::Now.ToString('o');retry=0}
}
Write-Host 'Trial finished. No retry. Leave CARLA closure to the owned-server procedure.'
