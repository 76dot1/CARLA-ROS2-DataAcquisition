# Only file receipt logic with an explicit process double; starts no process.
param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$tokens=$null;$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile((Join-Path $PSScriptRoot '../scripts/invoke_m4_scenario_session.ps1'),[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'PARSE_ERROR'}
foreach($name in @('New-Record','Finish-Owned')){
 $f=$ast.Find({param($n)$n -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name},$true)
 . ([scriptblock]::Create($f.Extent.Text))
}
New-Item -ItemType Directory -Path $OutputDirectory|Out-Null
$checks=$OutputDirectory
$existing=Join-Path $checks 'supervisor-exit.json'
[IO.File]::WriteAllText($existing,'{"scope":"worker-receipt-preserve","ExitCode":0}')
$hash=(Get-FileHash -LiteralPath $existing).Hash
$process=[pscustomobject]@{Id=123;ExitCode=0}
$process|Add-Member ScriptMethod WaitForExit {}
$completion=[Threading.Tasks.TaskCompletionSource[string]]::new();$completion.SetResult('EXPLICIT_TEST_DOUBLE')
$child=@{Process=$process;Out=$completion.Task;Err=$completion.Task;Name='supervisor'}
if((Finish-Owned $child) -ne 0){throw 'EXIT_NOT_RETURNED'}
if((Get-FileHash -LiteralPath $existing).Hash -cne $hash){throw 'WORKER_RECEIPT_CHANGED'}
$parent=Get-Content -LiteralPath (Join-Path $checks 'supervisor-process-exit.json') -Raw|ConvertFrom-Json
if($parent.Pid -ne 123 -or $parent.ExitCode -ne 0){throw 'PARENT_PROCESS_RECEIPT_MISMATCH'}
@{Status='PASS';Cases=1;Evidence='EXPLICIT_PROCESS_DOUBLE';OriginalReceiptPreserved=$true}|ConvertTo-Json
