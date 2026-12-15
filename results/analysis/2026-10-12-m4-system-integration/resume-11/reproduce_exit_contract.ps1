# Offline success-return reproduction only. No Start-Process/UAC/CARLA/system edits.
$ErrorActionPreference='Stop'
$shell=(Get-Process -Id $PID).Path
$fixture=Join-Path $PSScriptRoot 'exit-fixture'
New-Item -ItemType Directory -Path $fixture -ErrorAction Stop|Out-Null
$helper=Join-Path $fixture 'helper-success.ps1'
$fixed=Join-Path $fixture 'helper-explicit-success.ps1'
[IO.File]::WriteAllText($helper,"`$r=@{ExitCode=0;Status='EXIT_OBSERVED'};`$r|ConvertTo-Json; if(`$r.ExitCode -ne 0){exit 1}")
[IO.File]::WriteAllText($fixed,([IO.File]::ReadAllText($helper)+[Environment]::NewLine+'exit 0'))
$driver=Join-Path $fixture 'caller.ps1'
@'
param([string]$Helper,[string]$Expected)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
try{& $Helper;$code=$LASTEXITCODE;if($code -ne 0){throw 'NONZERO'};$actual='SUCCESS'}
catch{if($_.Exception.Message -notlike '*LASTEXITCODE*'){throw};$actual='LASTEXITCODE_UNSET'}
if($actual -cne $Expected){throw ('UNEXPECTED:'+ $actual)}
"PASS $actual"
'@|Set-Content -LiteralPath $driver -Encoding utf8
& $shell -NoProfile -File $driver -Helper $helper -Expected LASTEXITCODE_UNSET
if($LASTEXITCODE -ne 0){throw 'ORIGINAL_REPRO_FAILED'}
& $shell -NoProfile -File $driver -Helper $fixed -Expected SUCCESS
if($LASTEXITCODE -ne 0){throw 'FIXED_CONTRACT_FAILED'}
'PASS: original success-return defect reproduced; explicit exit 0 fixes the isolated return contract. Actual invocation artifacts unmodified; no new UAC/server.'
