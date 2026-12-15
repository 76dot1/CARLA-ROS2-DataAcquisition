$ErrorActionPreference='Stop'
$result=[ordered]@{started_at=(Get-Date -Format o);msi_exit=$null;feature_exit=$null;restart_required=$false;error=$null}
try {
 $msi='D:\WSL\downloads\wsl.2.7.13.0.x64.msi'
 if((Get-FileHash -LiteralPath $msi -Algorithm SHA256).Hash -ne 'a3505a50f4cc585551d11d9de824ba4375448d7a68f2e71d3fb315fa986fc754'){throw 'MSI hash mismatch'}
 $sig=Get-AuthenticodeSignature -FilePath $msi
 if($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'O=Microsoft Corporation'){throw 'MSI signature invalid'}
 $proc=Start-Process -FilePath "$env:SystemRoot\System32\msiexec.exe" -ArgumentList '/i D:\WSL\downloads\wsl.2.7.13.0.x64.msi /qn /norestart REBOOT=ReallySuppress /L*v D:\WSL\downloads\1b-msi.log' -WindowStyle Hidden -Wait -PassThru
 $result.msi_exit=$proc.ExitCode
 if($proc.ExitCode -notin @(0,3010)){throw "MSI exit $($proc.ExitCode)"}
 $result.restart_required=($proc.ExitCode -eq 3010)
 & "$env:SystemRoot\System32\dism.exe" /Online /Enable-Feature /FeatureName:VirtualMachinePlatform /All /NoRestart /English *> 'D:\WSL\downloads\1b-feature.log'
 $result.feature_exit=$LASTEXITCODE
 if($LASTEXITCODE -notin @(0,3010)){throw "DISM exit $LASTEXITCODE"}
 if($LASTEXITCODE -eq 3010){$result.restart_required=$true}
 $result.feature_state=(Get-WindowsOptionalFeature -Online -FeatureName VirtualMachinePlatform).State.ToString()
 if($result.feature_state -eq 'EnablePending'){$result.restart_required=$true}
} catch {$result.error=$_.Exception.Message}
$result.finished_at=Get-Date -Format o
$result | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath 'D:\WSL\downloads\1b-admin-result.json' -Encoding UTF8