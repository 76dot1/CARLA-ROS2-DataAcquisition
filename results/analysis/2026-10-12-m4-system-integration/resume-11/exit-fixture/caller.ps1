param([string]$Helper,[string]$Expected)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
try{& $Helper;$code=$LASTEXITCODE;if($code -ne 0){throw 'NONZERO'};$actual='SUCCESS'}
catch{if($_.Exception.Message -notlike '*LASTEXITCODE*'){throw};$actual='LASTEXITCODE_UNSET'}
if($actual -cne $Expected){throw ('UNEXPECTED:'+ $actual)}
"PASS $actual"
