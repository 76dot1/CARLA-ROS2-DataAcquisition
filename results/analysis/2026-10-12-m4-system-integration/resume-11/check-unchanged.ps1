$ErrorActionPreference='Stop'
$ast=[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path scripts/prepare_m4_diagnostics.ps1),[ref]$null,[ref]$null)
$fn=$ast.Find({param($n)$n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Get-RuleRecord'},$true)
. ([scriptblock]::Create($fn.Extent.Text))
$plan=Get-Content -LiteralPath (Join-Path $PSScriptRoot 'diagnostics-plan.json') -Raw|ConvertFrom-Json
$rows=@()
foreach($store in @('PersistentStore','ActiveStore')){
 $originals=if($store -eq 'PersistentStore'){$plan.RulesBefore}else{$plan.ActiveRulesBefore}
 foreach($original in $originals){
  $got=Get-RuleRecord $original.Name $store
  $matches=($got|ConvertTo-Json -Compress) -ceq ($original|ConvertTo-Json -Compress)
  $rows+=@{Store=$store;Rule=$got;Matches=$matches}
 }
}
$processes=@(Get-CimInstance Win32_Process -ErrorAction Stop|Where-Object {$_.Name -match '^(CarlaUE4.*|CrashReportClient.*)\.exe$'}|Select-Object ProcessId,Name,ExecutablePath,ParentProcessId,CreationDate)
$tcp=@(Get-NetTCPConnection -ErrorAction Stop|Where-Object {$_.LocalPort -in 2000,2001,2002 -or $_.RemotePort -in 2000,2001,2002}|Select-Object LocalAddress,LocalPort,RemoteAddress,RemotePort,OwningProcess,State)
$udp=@(Get-NetUDPEndpoint -ErrorAction Stop|Where-Object {$_.LocalPort -in 2000,2001,2002}|Select-Object LocalAddress,LocalPort,OwningProcess)
$wer=Test-Path -LiteralPath $plan.AppKey
$evidenceNames=@('diagnostics-settings','approval.json','execution-budget')
$evidence=@($evidenceNames|ForEach-Object {@{Name=$_;Present=(Test-Path -LiteralPath (Join-Path $PSScriptRoot $_))}})
$runtime=@(@('','-checks','-server')|ForEach-Object {$path=Join-Path 'results/m4' ('m4sr-20261013-town02-brake-only-11'+$_);@{Path=$path;Present=(Test-Path -LiteralPath $path)}})
$record=[ordered]@{UTC=[DateTimeOffset]::UtcNow.ToString('o');Status='READBACK_COMPLETE';Rules=$rows;WERPresent=$wer;WERSameAsBefore=($wer -eq $plan.AppKeyWasPresent);DumpFolderPresent=(Test-Path -LiteralPath $plan.DumpFolder);RelatedProcesses=$processes;TCP=$tcp;UDP=$udp;PreparationArtifacts=$evidence;RuntimeArtifacts=$runtime;Restoration='NOT_RUN_NO_CHANGES_APPLIED'}
$ok=(@($rows|Where-Object {-not $_.Matches}).Count -eq 0 -and $record.WERSameAsBefore -and -not $record.DumpFolderPresent -and $processes.Count -eq 0 -and $tcp.Count -eq 0 -and $udp.Count -eq 0 -and @($evidence+$runtime|Where-Object {$_.Present}).Count -eq 0)
$record.Status=if($ok){'UNCHANGED_PASS'}else{'UNEXPECTED_STATE'}
$out=Join-Path $PSScriptRoot 'post-cancel-readback.json'
if(Test-Path -LiteralPath $out){throw 'OUTPUT_ALREADY_EXISTS'}
$record|ConvertTo-Json -Depth 12|Set-Content -LiteralPath $out -Encoding utf8
$record|ConvertTo-Json -Depth 12
if(-not $ok){exit 1}
