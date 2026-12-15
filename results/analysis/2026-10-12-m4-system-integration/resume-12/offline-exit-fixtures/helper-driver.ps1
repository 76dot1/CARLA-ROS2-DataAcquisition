param([string]$Helper,[string]$Action,[int]$FakeExit,[switch]$Deny)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
function Start-Process {
 [CmdletBinding()]param($FilePath,$ArgumentList,$Verb,$WindowStyle,[switch]$PassThru)
 if($Verb -cne 'RunAs'){throw 'EXPECTED_FORMAL_RUNAS'}
 if($Deny){throw 'SYNTHETIC_UAC_DENIAL'}
 $p=[pscustomobject]@{ExitCode=$FakeExit}
 $p|Add-Member -MemberType ScriptMethod -Name WaitForExit -Value {}
 return $p
}
& $Helper -Action $Action
exit $LASTEXITCODE
