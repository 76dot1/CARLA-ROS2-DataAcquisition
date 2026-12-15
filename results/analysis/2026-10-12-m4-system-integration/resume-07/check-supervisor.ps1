$ErrorActionPreference='Stop'
$scriptPath=(Resolve-Path scripts/invoke_m4_scenario_session.ps1).Path
$tokens=$null;$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile($scriptPath,[ref]$tokens,[ref]$errors)
if($errors.Count){throw ($errors|Out-String)}
$text=Get-Content -LiteralPath $scriptPath -Raw
$start=$text.IndexOf(" `$restoreStatus='RESTORE_NOT_VERIFIED'")
$end=$text.IndexOf(' $expectedStatus=',$start)
if($start -lt 0 -or $end -lt $start){throw 'Boundary extraction failed'}
$block=[scriptblock]::Create($text.Substring($start,$end-$start))
function New-Record($path,$data){$script:receipt=$data}
$root=(Resolve-Path results/analysis/2026-10-12-m4-system-integration/resume-07).Path
$raw=Join-Path $root 'supervisor-fixture';New-Item -ItemType Directory -Path $raw -Force|Out-Null
$checks=$root;$runtimeStatus='INCOMPLETE_NO_RESULT';$serverExit=3;$lifecycleErrors=@();$failure=$null
& $block
if($receipt.ok -or $receipt.status -cne 'RESTORE_NOT_VERIFIED_SERVER_UNAVAILABLE'){throw 'Native abort classified incorrectly'}
$serverExit=0
& $block
if($receipt.ok -or $receipt.status -cne 'RESTORE_NOT_VERIFIED'){throw 'Process exit implied restoration'}
@{ok=$true;status='RESTORE_VERIFIED'}|ConvertTo-Json|Set-Content (Join-Path $raw 'world-restoration.json')
& $block
if(-not $receipt.ok -or $receipt.status -cne 'RESTORE_VERIFIED'){throw 'Readback receipt not recognized'}
'PowerShell syntax PASS; external restoration boundary 3/3 PASS. No launcher/admin/server/RPC invoked.'
