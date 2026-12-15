param([ValidateSet('Apply','Restore')][string]$Action)
$ErrorActionPreference='Stop'
$root=(Get-Location).Path
$script=Join-Path $root 'scripts/prepare_m4_diagnostics.ps1'
$record=Join-Path $PSScriptRoot 'diagnostics-settings'
$log=Join-Path $PSScriptRoot ('admin-'+$Action.ToLowerInvariant()+'.log')
$inner="`$ErrorActionPreference='Stop'; try { & '"+$script.Replace("'","''")+"' -Action $Action -RecordDirectory '"+$record.Replace("'","''")+"' -RunId m4sr-20261013-town02-brake-only-14 -ApprovalId resume14-user-town02-brake-only -UserApproved *> '"+$log.Replace("'","''")+"'; exit `$LASTEXITCODE } catch { `$_ | Out-String | Add-Content -LiteralPath '"+$log.Replace("'","''")+"'; exit 1 }"
$encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($inner))
$r=[ordered]@{Action=$Action;StartedUTC=[DateTimeOffset]::UtcNow.ToString('o');Status='NOT_STARTED';ExitCode=$null;Error=$null;ScriptSHA256=(Get-FileHash $script).Hash}
try{
 $p=Start-Process -FilePath (Get-Process -Id $PID).Path -ArgumentList @('-NoProfile','-EncodedCommand',$encoded) -Verb RunAs -WindowStyle Hidden -PassThru -ErrorAction Stop
 $p.WaitForExit();$r.ExitCode=$p.ExitCode;$r.Status='EXIT_OBSERVED'
}catch{$r.Status='UAC_OR_LAUNCH_FAILED';$r.Error=$_.Exception.Message}
$r.EndedUTC=[DateTimeOffset]::UtcNow.ToString('o')
$path=Join-Path $PSScriptRoot ('admin-'+$Action.ToLowerInvariant()+'-result.json')
$f=[IO.File]::Open($path,[IO.FileMode]::CreateNew)
try{$bytes=[Text.UTF8Encoding]::new($false).GetBytes(($r|ConvertTo-Json));$f.Write($bytes,0,$bytes.Length)}finally{$f.Dispose()}
$r|ConvertTo-Json
if($r.Status -ne 'EXIT_OBSERVED' -or $null -eq $r.ExitCode){exit 1}
if($r.ExitCode -ne 0){exit ([int]$r.ExitCode)}
exit 0

