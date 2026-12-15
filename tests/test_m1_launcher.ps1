# Offline tests: no CARLA/WSL/process creation. No Pester dependency.
$ErrorActionPreference = 'Stop'
$launcher = Join-Path $PSScriptRoot '..\scripts\start_m1_town02.ps1'
$tokens=$null; $parseErrors=$null
[System.Management.Automation.Language.Parser]::ParseFile($launcher,[ref]$tokens,[ref]$parseErrors) | Out-Null
if ($parseErrors.Count) { throw ($parseErrors | Out-String) }
. $launcher
$script:checks=0
function Assert-M1($Condition, $Message) {
    if (-not $Condition) { throw $Message }
    $script:checks++
}
$script:fakeRoot = Join-Path ([IO.Path]::GetTempPath()) ('m1 launcher 한글 ' + [guid]::NewGuid())
# These functions shadow production calls. Any accidental process/filesystem mutation fails.
function Test-Path { param($LiteralPath,$PathType) return -not $script:missingMap }
function Get-M1Environment { return $script:environment }
function Start-M1Process { throw 'Forbidden process creation in offline test' }
function New-Item { throw 'Forbidden directory creation in offline test' }
$script:environment=@{ProcessCount=0;PortCount=0;CFree=30GB;DFree=40GB}
$script:missingMap=$false
$plan=Invoke-M1Launcher -Root $script:fakeRoot
Assert-M1 $plan.CanStart 'Clean plan blocked'
Assert-M1 ($plan.Arguments[0] -eq '/Game/Carla/Maps/Town02') 'Map argument not first'
Assert-M1 ($plan.Executable.StartsWith($script:fakeRoot)) 'Space/Unicode path damaged'
Assert-M1 ($plan.Arguments -contains '-ResX=1280') 'Rendering size changed'
$dx=Get-M1LaunchPlan -Root $script:fakeRoot -Environment $script:environment -SelectedRenderer DX11
Assert-M1 ($dx.Arguments -contains '-dx11') 'DX11 not requested'
Assert-M1 ($dx.Arguments -notcontains '-dx12') 'Conflicting renderer flags'
Assert-M1 ($plan.Arguments -notcontains '-dx11') 'Default renderer changed'
foreach ($case in @('ProcessCount','PortCount','CFree','DFree')) {
    $script:environment=@{ProcessCount=0;PortCount=0;CFree=30GB;DFree=40GB}
    $script:environment[$case]=if($case -like '*Free'){0}else{1}
    $p=Invoke-M1Launcher -Root $script:fakeRoot
    Assert-M1 (-not $p.CanStart) "Missing guard: $case"
    $caught=$false
    try { Invoke-M1Launcher -Action Start -Root $script:fakeRoot -Output 'unused' | Out-Null }
    catch { $caught=$true; Assert-M1 ($_.Exception.Message -notmatch 'Forbidden') "Side effect before guard: $case" }
    Assert-M1 $caught "Start was not blocked: $case"
}
$script:environment=@{ProcessCount=0;PortCount=0;CFree=30GB;DFree=40GB}
$script:missingMap=$true
Assert-M1 (-not (Invoke-M1Launcher -Root $script:fakeRoot).CanStart) 'Missing map accepted'
$script:missingMap=$false
$caught=$false
try { Invoke-M1Launcher -Action Start -Root $script:fakeRoot -Output 'existing' | Out-Null }
catch { $caught=$true; Assert-M1 ($_.Exception.Message -eq 'Output already exists') 'Existing output guard missing' }
Assert-M1 $caught 'Existing output accepted'
# Successful lifecycle is also a pure fake: no directory/file/process is created.
function Test-Path { param($LiteralPath,$PathType) return $LiteralPath -notlike '*offline-output*' }
function New-Item { param($ItemType,$Path,$ErrorAction) $script:created++ }
function Write-M1Record { param($Path,$Record) $script:states += $Record.State }
function Start-M1Process {
    param($Plan)
    $script:started++
    $fake=[pscustomobject]@{Id=123;StartTime=[datetime]'2026-09-14T18:00:00';ExitCode=3}
    $fake | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value { $script:waited++ }
    return $fake
}
$script:created=0; $script:started=0; $script:waited=0; $script:states=@()
$receipt=Invoke-M1Launcher -Action Start -Root $script:fakeRoot -Output (Join-Path $script:fakeRoot 'offline-output')
Assert-M1 ($script:started -eq 1 -and $script:waited -eq 1) 'Supervisor lifecycle missing'
Assert-M1 ($receipt.ExitCode -eq 3) 'Crash exit code hidden'
Assert-M1 ($receipt.ServerPid -eq 123) 'Wrong owned process'
Assert-M1 (($script:states -join ',') -eq 'PLANNED,STARTED_MAP_NOT_VERIFIED,EXIT_OBSERVED') 'Lifecycle records incorrect'
Write-Output "PASS: $script:checks offline launcher assertions; no process started"
