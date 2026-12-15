param([Parameter(Mandatory)][string]$FixtureDirectory,[Parameter(Mandatory)][string]$Evidence)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'));$out=$FixtureDirectory
$tokens=$null;$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile((Join-Path $root 'scripts/invoke_m4_live3_preparation.ps1'),[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'PARSER_FAILURE'}
$f=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq 'Assert-Live3Delivery'},$true))
if($f.Count -ne 1){throw 'DELIVERY_FUNCTION_NOT_UNIQUE'}
. ([scriptblock]::Create($f[0].Extent.Text))
$rows=[Collections.Generic.List[object]]::new()
function Record($name,$value){$script:lastRecord=@{Name=$name;Value=$value}}
function Check($name,[scriptblock]$body){& $body;$rows.Add(@{name=$name;status='PASS'})}
$call=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -ceq 'Record' -and $n.Extent.Text.Contains("'delivery-pre-wsl.json'")},$true))
Check 'production_pre_wsl_call_before_first_state_query' {
 $firstState=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -ceq 'State' -and $n.Extent.Text.Contains("'before'")},$true))
 if($call.Count -ne 1 -or $firstState.Count -ne 1 -or $call[0].Extent.StartOffset -ge $firstState[0].Extent.StartOffset){throw 'GATE_ORDER'}
}
Check 'production_recheck_before_import_and_uac' {
 $calls=@($ast.FindAll({param($n)$n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -ceq 'Assert-Live3Delivery'},$true))
 if($calls.Count -ne 3){throw 'MISSING_RECHECK'}
}
$target=Join-Path $out 'import-only.bash';$original=[IO.File]::ReadAllBytes($target)
Check 'actual_function_rejects_final_crlf_before_resource_port' {
 try{
  [IO.File]::WriteAllBytes($target,[Text.Encoding]::UTF8.GetBytes([Text.Encoding]::UTF8.GetString($original).Replace("`n","`r`n")))
  $resourceCalls=0;$rejected=$false
  try{& ([scriptblock]::Create($call[0].Extent.Text));$resourceCalls++}catch{$rejected=$true}
  if(-not $rejected -or $resourceCalls -ne 0 -or (Test-Path (Join-Path $out 'delivery-claimed.json'))){throw 'BAD_HELPER_NOT_BLOCKED'}
 }finally{[IO.File]::WriteAllBytes($target,$original)}
}
Check 'actual_function_accepts_unicode_path_and_records_claim_once' {
 & ([scriptblock]::Create($call[0].Extent.Text))
 if($lastRecord.Name -cne 'delivery-pre-wsl.json' -or $lastRecord.Value.status -cne 'PASS'){throw 'DELIVERY_PASS_MISSING'}
 $rejected=$false;try{Assert-Live3Delivery -Claim|Out-Null}catch{$rejected=$true}
 if(-not $rejected){throw 'CLAIM_REUSED'}
}
@{scope='OFFLINE_PRODUCTION_FUNCTIONS_ONLY';cases=@($rows);count=$rows.Count;WSL=0;UAC=0;CARLA=0}|ConvertTo-Json -Depth 8|Set-Content -LiteralPath $Evidence -Encoding utf8
Write-Output ($rows.Count.ToString()+' PASS')
