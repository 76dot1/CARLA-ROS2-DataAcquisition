# Pure config/dispatch tests. Start-M1Process is always a double; no CARLA/RPC.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '../scripts/start_m1_town02.ps1')
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$out=Join-Path $root ('results/analysis/2026-10-12-m4-system-integration/resume-09/temp/initial-map-'+[guid]::NewGuid())
[IO.Directory]::CreateDirectory((Join-Path $out 'install/CarlaUE4/Config'))|Out-Null
[IO.Directory]::CreateDirectory((Join-Path $out 'install/CarlaUE4/Content/Carla/Maps'))|Out-Null
[IO.Directory]::CreateDirectory((Join-Path $out 'install/CarlaUE4/Binaries/Win64'))|Out-Null
$install=Join-Path $out 'install'
$source=Join-Path $install 'CarlaUE4/Config/DefaultEngine.ini'
$text="[/Script/EngineSettings.GameMapsSettings]`r`nGameDefaultMap=/Game/Carla/Maps/Town10HD_Opt.Town10HD_Opt`r`nServerDefaultMap=/Game/Carla/Maps/Town10HD_Opt.Town10HD_Opt`r`nTransitionMap=UNCHANGED`r`n[/Script/Engine.RendererSettings]`r`nr.SomeValue=1`r`n"
[IO.File]::WriteAllText($source,$text)
[IO.File]::WriteAllText((Join-Path $install 'CarlaUE4/Content/Carla/Maps/Town02.umap'),'double')
[IO.File]::WriteAllText((Join-Path $install 'CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe'),'not executable')
$script:checks=0;$script:started=0
function Assert-Map($value,$message){if(-not $value){throw $message};$script:checks++}
function Get-M1Environment {return @{ProcessCount=0;PortCount=0;CFree=30GB;DFree=40GB}}
function Start-M1Process($Plan){
 $script:started++;$script:actualPlan=$Plan
 $p=[pscustomobject]@{Id=123;StartTime=[datetime]'2026-10-13';ExitCode=0}
 $p|Add-Member ScriptMethod WaitForExit {};return $p
}
$before=(Get-FileHash $source).Hash
$legacy=Invoke-M1Launcher -Root $install
Assert-Map ($legacy.InitialMapProfile -eq 'Legacy' -and $null -eq $legacy.EngineConfig) 'Legacy default changed'
Assert-Map (($legacy.Arguments -join ' ') -eq '/Game/Carla/Maps/Town02 -windowed -ResX=1280 -ResY=720 -quality-level=Low -nosound -carla-rpc-port=2000 -NoSplash') 'Legacy arguments changed'
$plan=Invoke-M1Launcher -Root $install -MapProfile M4Town02
$expected=$text.Replace('GameDefaultMap=/Game/Carla/Maps/Town10HD_Opt.Town10HD_Opt','GameDefaultMap=/Game/Carla/Maps/Town02.Town02').Replace('ServerDefaultMap=/Game/Carla/Maps/Town10HD_Opt.Town10HD_Opt','ServerDefaultMap=/Game/Carla/Maps/Town02.Town02')
Assert-Map ($plan.EngineConfig.Content -ceq $expected) 'Only two map keys may change'
Assert-Map ($script:started -eq 0) 'Plan started a process'
$output=Join-Path $out 'new run 한글'
$record=Invoke-M1Launcher -Action Start -Root $install -Output $output -MapProfile M4Town02
Assert-Map ($script:started -eq 1) 'Expected exactly one fake process'
Assert-Map ($actualPlan.Arguments -contains ('-EngineIni="'+(Join-Path $output 'M4-Engine.ini')+'"')) 'Path quoting/INI dispatch lost'
Assert-Map (([IO.File]::ReadAllText((Join-Path $output 'M4-Engine.ini'))) -ceq $expected) 'Wrong generated INI'
Assert-Map ((Get-FileHash $source).Hash -ceq $before) 'Installed config modified'
$caught=$false
try{Invoke-M1Launcher -Action Start -Root $install -Output $output -MapProfile M4Town02}catch{$caught=$true}
Assert-Map ($caught -and $script:started -eq 1) 'Existing evidence overwritten or retried'
Assert-Map ($record.Plan.DirectMapStart -eq 'NOT_RUN') 'Offline plan claims actual map success'
foreach($scriptPath in @('scripts/start_m1_town02.ps1','scripts/m4_initial_map.ps1','scripts/invoke_m4_scenario_session.ps1')){
 $t=$null;$e=$null
 [Management.Automation.Language.Parser]::ParseFile((Join-Path $root $scriptPath),[ref]$t,[ref]$e)|Out-Null
 Assert-Map ($e.Count -eq 0) ('Parse error: '+$scriptPath)
}
Write-Output "PASS: $script:checks initial-map assertions; fake process only; CARLA NOT_RUN"
