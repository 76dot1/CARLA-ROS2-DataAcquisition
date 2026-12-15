param([Parameter(Mandatory)][string]$RecordDirectory,[Parameter(Mandatory)][string]$EvidenceDirectory)
$ErrorActionPreference='Stop'
Set-StrictMode -Version Latest
$root=(Get-Location).Path
$out=(Resolve-Path -LiteralPath $RecordDirectory).Path
$evidence=[IO.Path]::GetFullPath($EvidenceDirectory)
New-Item -ItemType Directory -Path $evidence -ErrorAction Stop|Out-Null
$target=Join-Path $root 'scripts/invoke_m4_live3_preparation.ps1'
$errors=$null;$tokens=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($target,[ref]$tokens,[ref]$errors)
if($errors){throw 'PRODUCTION_PARSE_ERROR'}
foreach($name in @('Read-Live3UacNotification','Assert-Live3Delivery')){
 $fn=$ast.Find({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true)
 if($null -eq $fn){throw 'PRODUCTION_FUNCTION_MISSING'}
 . ([scriptblock]::Create($fn.Extent.Text))
}
$approval=Get-Content -LiteralPath (Join-Path $out 'approval-pending-diagnostics.json') -Raw|ConvertFrom-Json
$valid=Get-Content -LiteralPath (Join-Path $out 'uac-notification-delivered.json') -Raw|ConvertFrom-Json
$initialHash=(Get-FileHash -LiteralPath (Join-Path $out 'uac-notification-delivered.json')).Hash
$rows=[Collections.Generic.List[object]]::new()
function Check([string]$Name,[scriptblock]$Body){
 try{& $Body;$rows.Add(@{Case=$Name;Status='PASS'})}
 catch{$rows.Add(@{Case=$Name;Status='FAIL';Error=$_.Exception.Message})}
}
function Reject([scriptblock]$Body){
 $failed=$false;try{& $Body|Out-Null}catch{$failed=$true}
 if(-not $failed){throw 'EXPECTED_REJECTION_MISSING'}
}
Check 'official_delivery_final_helpers_and_metadata' { $p=Assert-Live3Delivery;if($p.status -cne 'PASS' -or $p.files -ne 6){throw 'DELIVERY_NOT_VERIFIED'} }
Check 'official_consumer_reads_final_writer_file_strictmode' {
 $p=Read-Live3UacNotification $out $approval
 if($p.Status -cne 'PASS' -or $p.RunId -cne $approval.run_id){throw 'NOTIFICATION_NOT_BOUND'}
 $p|ConvertTo-Json|Set-Content (Join-Path $evidence 'final-consumer-proof.json') -Encoding utf8
}
Check 'actual_readiness_cannot_be_forged_by_pre_wsl_notice' {Reject {Read-Live3UacNotification $out $approval -RequireReady}}
$variants=@('RunId','missing_notice','numeric_run','wrong_run','wrong_approval','wrong_manifest','wrong_delivery','wrong_directory','old_R72_original')
foreach($variant in $variants){
 Check ('reject_'+$variant) {
  $dir=Join-Path $evidence $variant;New-Item -ItemType Directory -Path $dir|Out-Null
  foreach($n in @('approval-pending-diagnostics.json','preflight-sources.json','delivery-manifest.json')){
   Copy-Item -LiteralPath (Join-Path $out $n) -Destination (Join-Path $dir $n)
  }
  $m=$valid|ConvertTo-Json|ConvertFrom-Json;$m.record_directory=$dir.Replace('\','/')
  switch($variant){
   'RunId' {$v=$m.run_id;$m.PSObject.Properties.Remove('run_id');$m|Add-Member NoteProperty RunId $v}
   'missing_notice' {$m.PSObject.Properties.Remove('notice')}
   'numeric_run' {$m.run_id=1}
   'wrong_run' {$m.run_id='m4sr-live3-00000000000000000000000000000000'}
   'wrong_approval' {$m.approval_id='other'}
   'wrong_manifest' {$m.source_manifest_sha256='0'*64}
   'wrong_delivery' {$m.delivery_manifest_sha256='0'*64}
   'wrong_directory' {$m.record_directory=$out}
   'old_R72_original' {$m=Get-Content 'results/analysis/2026-10-12-m4-system-integration/resume-72/prepare-attempt-01/uac-notification-delivered.json' -Raw|ConvertFrom-Json}
  }
  [IO.File]::WriteAllText((Join-Path $dir 'uac-notification-delivered.json'),($m|ConvertTo-Json -Depth 10),[Text.UTF8Encoding]::new($false))
  Reject {Read-Live3UacNotification $dir $approval}
 }
}
Check 'same_consumer_before_wsl_and_before_uac' {
 $s=Get-Content -LiteralPath $target -Raw
 if(-not $s.Contains('$notification=Read-Live3UacNotification $out $fresh') -or
    -not $s.Contains('$currentNotification=Read-Live3UacNotification $out $fresh -RequireReady') -or
    $s.IndexOf('$notification=Read-Live3UacNotification $out $fresh') -gt $s.IndexOf('$initial=State')){throw 'CONSUMER_CALL_ORDER'}
 if(-not $s.Contains('NOTIFICATION_CHANGED_AFTER_PREFLIGHT')){throw 'NOTICE_FREEZE_NOT_CHECKED'}
}
if((Get-FileHash -LiteralPath (Join-Path $out 'uac-notification-delivered.json')).Hash -cne $initialHash){throw 'FINAL_FILE_CHANGED_BY_TEST'}
@{Scope='ACTUAL_WRITER_FINAL_PATH_TO_PRODUCTION_CONSUMER_OFFLINE';Tests=$rows.ToArray();Count=$rows.Count;WSL=0;UAC=0;CARLA=0;FinalFileUnchanged=$true}|ConvertTo-Json -Depth 15|Set-Content (Join-Path $evidence 'summary.json') -Encoding utf8
if(@($rows|Where-Object Status -ne 'PASS').Count){exit 1};exit 0
