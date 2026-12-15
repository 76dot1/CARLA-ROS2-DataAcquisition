# Local verification of actual Render-OfflineText; no native execution.
# REVIEW_REFERENCE was not supplied locally; this is a project test, not that reference.
param([Parameter(Mandatory)][string]$OriginalPath,[Parameter(Mandatory)][string]$CandidatePath,
 [Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$out=[IO.Path]::GetFullPath($OutputDirectory)
if(Test-Path $out){throw 'EXCLUSIVE_OUTPUT_REQUIRED'}
New-Item -ItemType Directory $out|Out-Null
$root=Split-Path $PSScriptRoot -Parent
$ports=@{};$sourceEdits=[Collections.Generic.List[object]]::new()
function Import-Renderer($path){
 $e=$null;$t=$null;$a=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$t,[ref]$e)
 if($e.Count){throw 'HARNESS_PARSE_ERROR'}
 foreach($name in @('Get-R74FileContextText','Render-OfflineText')){
  $fn=$a.Find({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true)
  if($null -ne $fn){. ([scriptblock]::Create($fn.Extent.Text.Replace(('function '+$name),('function script:'+$name))))}
 }
}
function Invoke-OfflineShell {return [pscustomobject]@{argv=@($args)}}
function Start-Process {throw 'NATIVE_FORBIDDEN'}
function wsl.exe {throw 'WSL_FORBIDDEN'}
$rows=[Collections.Generic.List[object]]::new()
function Save($name,$v){[IO.File]::WriteAllText((Join-Path $out $name),($v|ConvertTo-Json -Depth 15),[Text.UTF8Encoding]::new($false))}
function Check($name,[scriptblock]$body){
 try{& $body;$rows.Add(@{case=$name;status='PASS'})}
 catch{$rows.Add(@{case=$name;status='FAIL';error=($_|Out-String);stack=$_.ScriptStackTrace})}
}
$helper=Join-Path $root 'results/analysis/2026-10-12-m4-system-integration/resume-73/execution/prepare-attempt-01/run-once.ps1'
foreach($version in @('original','candidate')){
 $path=if($version -eq 'original'){$OriginalPath}else{$CandidatePath}
 Import-Renderer $path
 $rendered=Render-OfflineText $helper
 [IO.File]::WriteAllText((Join-Path $out ($version+'-run-once-rendered.ps1')),$rendered,[Text.UTF8Encoding]::new($false))
 $e=$null;$t=$null;$a=[Management.Automation.Language.Parser]::ParseInput($rendered,[ref]$t,[ref]$e)
 if($e.Count){throw 'RENDER_PARSE_ERROR'}
 $call=$a.Find({param($n)$n -is [Management.Automation.Language.CommandAst] -and
   $n.GetCommandName() -ceq 'Invoke-OfflineShell' -and $n.Extent.Text.Contains('invoke-admin.ps1')},$true)
 try{$value=& ([scriptblock]::Create($call.Extent.Text));$observation=@{status='RETURN';value=$value;call=$call.Extent.Text}}
 catch{$observation=@{status='FAIL';error=($_|Out-String);stack=$_.ScriptStackTrace;call=$call.Extent.Text}}
 Save ($version+'-call-result.json') $observation
 if($version -eq 'candidate'){
  Check 'actual_run_once_child_path_preserved' {
   if($observation.status -cne 'RETURN' -or $value.argv[2] -cne (Join-Path (Split-Path $helper -Parent) 'invoke-admin.ps1')){throw 'CHILD_PATH_MISMATCH'}
  }
 }
}
foreach($folder in @('plain','한글 space',"한글 space 'quote'")){
 Check ('path_context_'+$folder) {
  $dir=Join-Path $out $folder;New-Item -ItemType Directory $dir|Out-Null
  $file=Join-Path $dir "source's.ps1"
  $text=@'
& $shell -NoProfile -File (Join-Path $PSScriptRoot 'invoke-admin.ps1') -Action Apply
& $shell -NoProfile -File $PSCommandPath
$literal = '$PSScriptRoot/$PSCommandPath'
$expanded = "$PSScriptRoot|$PSCommandPath"
@{literal=$literal;expanded=$expanded}
'@
  [IO.File]::WriteAllText($file,$text,[Text.UTF8Encoding]::new($false))
  $transformed=Render-OfflineText $file
  [IO.File]::WriteAllText((Join-Path $dir 'transformed.ps1'),$transformed,[Text.UTF8Encoding]::new($false))
  $r=@(& ([scriptblock]::Create($transformed)))
  if($r.Count -ne 3 -or $r[0].argv[2] -cne (Join-Path $dir 'invoke-admin.ps1') -or $r[1].argv[2] -cne $file -or
     $r[2].literal -cne '$PSScriptRoot/$PSCommandPath' -or $r[2].expanded -cne ($dir+'|'+$file)){throw 'FILE_CONTEXT_OR_LITERAL_CHANGED'}
 }
}
Save 'summary.json' @{tests=$rows.ToArray();pass=@($rows|Where-Object status -eq 'PASS').Count;fail=@($rows|Where-Object status -eq 'FAIL').Count;
 command=@((Get-Process -Id $PID).Path,'-NoProfile','-File',$PSCommandPath,'-OriginalPath',$OriginalPath,'-CandidatePath',$CandidatePath,'-OutputDirectory',$out);
 version=$PSVersionTable;original_sha256=(Get-FileHash $OriginalPath).Hash;candidate_sha256=(Get-FileHash $CandidatePath).Hash;
 actual_resources=0;reference_verifier='NOT_PROVIDED_LOCAL_TEST_USED'}
$rows|ConvertTo-Json -Depth 10
if(@($rows|Where-Object status -eq 'FAIL').Count){exit 1};exit 0
