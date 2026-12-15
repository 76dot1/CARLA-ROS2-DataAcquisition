[CmdletBinding()]
param(
    [ValidateSet('PlanOnly', 'Start')][string]$Mode = 'PlanOnly',
    [string]$InstallRoot = 'D:\CARLA\0.9.16',
    [string]$OutputDirectory,
    [ValidateSet('Default','DX11')][string]$Renderer = 'Default',
    [switch]$CaptureLogs,
    [ValidateSet('Legacy','M4Town02')][string]$InitialMapProfile = 'Legacy'
)

Set-StrictMode -Version Latest

function Get-M1Environment {
    $processes = @(Get-Process -Name '*Carla*' -ErrorAction SilentlyContinue)
    $ports = @([System.Net.NetworkInformation.IPGlobalProperties]::GetIPGlobalProperties().GetActiveTcpListeners() |
        Where-Object { $_.Port -in @(2000,2001,2002) })
    $cDrive = Get-PSDrive C -ErrorAction Stop
    $dDrive = Get-PSDrive D -ErrorAction Stop
    return @{ ProcessCount=$processes.Count; PortCount=$ports.Count; CFree=$cDrive.Free; DFree=$dDrive.Free }
}

function Get-M1LaunchPlan {
    param([string]$Root, [hashtable]$Environment, [ValidateSet('Default','DX11')][string]$SelectedRenderer='Default',
        [ValidateSet('Legacy','M4Town02')][string]$MapProfile='Legacy')
    $exe = Join-Path $Root 'CarlaUE4\Binaries\Win64\CarlaUE4-Win64-Shipping.exe'
    $mapFile = Join-Path $Root 'CarlaUE4\Content\Carla\Maps\Town02.umap'
    $blocks = @()
    if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { $blocks += 'Executable missing' }
    if (-not (Test-Path -LiteralPath $mapFile -PathType Leaf)) { $blocks += 'Town02 map file missing' }
    if ($Environment.ProcessCount -gt 0) { $blocks += 'Existing CARLA process' }
    if ($Environment.PortCount -gt 0) { $blocks += 'CARLA port range occupied' }
    if ($Environment.CFree -lt 22GB -or $Environment.DFree -lt 25GB) { $blocks += 'Disk reserve not met' }
    $arguments=@('/Game/Carla/Maps/Town02','-windowed','-ResX=1280','-ResY=720','-quality-level=Low','-nosound','-carla-rpc-port=2000','-NoSplash')
    if ($SelectedRenderer -eq 'DX11') { $arguments += '-dx11' }
    $engineConfig=$null
    if($MapProfile -eq 'M4Town02'){
        . (Join-Path $PSScriptRoot 'm4_initial_map.ps1')
        $engineConfig=Get-M4Town02EngineConfig -Root $Root
    }
    return [pscustomobject]@{
        Executable=$exe; WorkingDirectory=$Root; MapEvidence=$mapFile
        Arguments=$arguments; RequestedRenderer=$SelectedRenderer
        Stdout=$null; Stderr=$null
        Blockers=$blocks; CanStart=($blocks.Count -eq 0)
        EngineLogCandidate=(Join-Path $env:LOCALAPPDATA 'CarlaUE4\Saved\Logs')
        DirectMapStart='NOT_RUN'; Environment=$Environment
        InitialMapProfile=$MapProfile; EngineConfig=$engineConfig
    }
}

function Write-M1Record {
    param([string]$Path, $Record)
    $temporary = $Path + '.tmp'
    $Record | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath $temporary -Encoding utf8 -ErrorAction Stop
    Move-Item -LiteralPath $temporary -Destination $Path -ErrorAction Stop
}

function Start-M1Process {
    param($Plan)
    $options=@{FilePath=$Plan.Executable;ArgumentList=$Plan.Arguments;WorkingDirectory=$Plan.WorkingDirectory;PassThru=$true;ErrorAction='Stop';WindowStyle='Hidden'}
    if ($Plan.Stdout) { $options.RedirectStandardOutput=$Plan.Stdout; $options.RedirectStandardError=$Plan.Stderr }
    Start-Process @options
}

function Invoke-M1Launcher {
    param([string]$Action='PlanOnly', [string]$Root, [string]$Output, [ValidateSet('Default','DX11')][string]$SelectedRenderer='Default', [switch]$LogCapture,
        [ValidateSet('Legacy','M4Town02')][string]$MapProfile='Legacy')
    $plan = Get-M1LaunchPlan -Root $Root -Environment (Get-M1Environment) -SelectedRenderer $SelectedRenderer -MapProfile $MapProfile
    if ($Action -eq 'PlanOnly') { return $plan }
    if ($Action -ne 'Start') { throw 'Invalid action' }
    if (-not $plan.CanStart) { throw ($plan.Blockers -join '; ') }
    if (-not $Output) { throw 'Start requires a new output directory' }
    $full = [IO.Path]::GetFullPath($Output)
    if (Test-Path -LiteralPath $full) { throw 'Output already exists' }
    # No automatic stop/restart, including if recording fails after process creation.
    New-Item -ItemType Directory -Path $full -ErrorAction Stop | Out-Null
    if($MapProfile -eq 'M4Town02'){
        $ini=Join-Path $full 'M4-Engine.ini'
        # Fresh run-local output; installation DefaultEngine.ini is read-only.
        $bytes=[Text.UTF8Encoding]::new($false).GetBytes($plan.EngineConfig.Content)
        $stream=[IO.File]::Open($ini,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
        try{$stream.Write($bytes,0,$bytes.Length);$stream.Flush($true)}finally{$stream.Dispose()}
        $plan.Arguments += ('-EngineIni="'+$ini+'"')
        $plan.EngineConfig | Add-Member NoteProperty GeneratedPath $ini
        $plan.EngineConfig | Add-Member NoteProperty GeneratedSha256 (Get-FileHash -LiteralPath $ini -Algorithm SHA256).Hash
    }
    if ($LogCapture) {
        $plan.Stdout=Join-Path $full 'stdout.log'; $plan.Stderr=Join-Path $full 'stderr.log'
        $plan.Arguments += @('-log','-stdout','-FullStdOutLogOutput','-FORCELOGFLUSH',('-abslog="'+(Join-Path $full 'Unreal.log')+'"'))
    }
    $record = [ordered]@{ State='PLANNED'; Plan=$plan; ObservedAt=[DateTimeOffset]::Now.ToString('o'); ExitCode=$null }
    Write-M1Record -Path (Join-Path $full 'server-plan.json') -Record $record
    $proc = $null
    try {
        $proc = Start-M1Process -Plan $plan
        $record.State='STARTED_MAP_NOT_VERIFIED'
        $record.ServerPid=$proc.Id
        $record.CreatedAt=$proc.StartTime.ToUniversalTime().ToString('o')
        Write-M1Record -Path (Join-Path $full 'server-started.json') -Record $record
        Write-Host "M1 server PID $($proc.Id); supervisor waits until this server exits. Map still requires API verification."
        $proc.WaitForExit()
        $record.ExitCode=$proc.ExitCode
        $record.State='EXIT_OBSERVED'
    } catch {
        $record.State='SUPERVISION_FAILED'
        $record.Error=$_.Exception.Message
        if ($null -ne $proc) { Write-Warning "Server may remain running: PID $($proc.Id). No automatic termination." }
        throw
    } finally {
        $record.ObservedAt=[DateTimeOffset]::Now.ToString('o')
        Write-M1Record -Path (Join-Path $full 'server-observation.json') -Record $record
    }
    return $record
}

if ($MyInvocation.InvocationName -ne '.') {
    Invoke-M1Launcher -Action $Mode -Root $InstallRoot -Output $OutputDirectory -SelectedRenderer $Renderer -LogCapture:$CaptureLogs -MapProfile $InitialMapProfile | ConvertTo-Json -Depth 10
}
