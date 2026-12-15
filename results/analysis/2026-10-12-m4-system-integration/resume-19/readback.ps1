param([ValidateSet('Applied','Restored')][string]$Mode)
$ErrorActionPreference='Stop'
$ast=[System.Management.Automation.Language.Parser]::ParseFile((Resolve-Path scripts/prepare_m4_diagnostics.ps1),[ref]$null,[ref]$null)
$fn=$ast.Find({param($n)$n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq 'Get-RuleRecord'},$true)
. ([scriptblock]::Create($fn.Extent.Text))
$before=Get-Content (Join-Path $PSScriptRoot 'diagnostics-settings/before.json') -Raw|ConvertFrom-Json -DateKind String
$rows=@()
foreach($original in $before.RulesBefore){
 $expected=$original|ConvertTo-Json|ConvertFrom-Json
 if($Mode -eq 'Applied'){
  $expected.EdgeTraversalPolicy='Block';$expected.LocalAddress=@('172.29.80.1');$expected.RemoteAddress=@('172.29.86.81');$expected.LocalPort=@('2000-2002')
 }
 foreach($store in @('PersistentStore','ActiveStore')){
  $got=Get-RuleRecord $original.Name $store
  if(($got|ConvertTo-Json -Compress) -cne ($expected|ConvertTo-Json -Compress)){throw ('RULE_READBACK_MISMATCH '+$store)}
  $rows+=@{Store=$store;Rule=$got;Matches=$true}
 }
}
$key=$before.AppKey
if($Mode -eq 'Applied'){
 $item=Get-Item $key;$values=Get-ItemProperty $key
 if($values.DumpFolder -cne $before.DumpFolder -or $values.DumpType -ne 1 -or $values.DumpCount -ne 2 -or
    $item.GetValueKind('DumpFolder').ToString() -cne 'ExpandString' -or $item.GetValueKind('DumpType').ToString() -cne 'DWord' -or $item.GetValueKind('DumpCount').ToString() -cne 'DWord'){throw 'WER_READBACK_MISMATCH'}
}else{if(Test-Path $key){throw 'WER_KEY_REMAINS'}}
$record=@{Status=($Mode.ToUpperInvariant()+'_READBACK_PASS');UTC=[DateTimeOffset]::UtcNow.ToString('o');Rules=$rows;WERPresent=(Test-Path $key)}
$record|ConvertTo-Json -Depth 12|Set-Content (Join-Path $PSScriptRoot ($Mode.ToLowerInvariant()+'-readback.json')) -Encoding utf8
$record.Status
