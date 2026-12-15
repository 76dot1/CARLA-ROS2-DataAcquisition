param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=Split-Path $PSScriptRoot -Parent
$out=[IO.Path]::GetFullPath($OutputDirectory)
New-Item -ItemType Directory $out -ErrorAction Stop|Out-Null
. "$root/scripts/observe_m3_pi_preparation.ps1"
. "$root/scripts/m4_rpc_preparation.ps1"
function Read($p){Get-Content -LiteralPath $p -Raw|ConvertFrom-Json -DateKind String}
function Clone($v){$v|ConvertTo-Json -Depth 50|ConvertFrom-Json -DateKind String}
function FunctionText($path,$name){
 $tokens=$null;$errors=$null;$ast=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
 if($errors.Count){throw 'PARSE_ERROR'}
 return $ast.Find({param($n)$n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -ceq $name},$true).Extent.Text
}
. ([scriptblock]::Create((FunctionText "$root/scripts/m3_pi_window.ps1" 'Assert-M4WindowRpcEvidence')))
$baseline="$root/results/analysis/2026-10-12-m4-system-integration/resume-73/post-execution-before/scripts"
. ([scriptblock]::Create((FunctionText "$baseline/m4_rpc_preparation.ps1" 'Invoke-M4RpcPreparation').Replace('function Invoke-M4RpcPreparation(', 'function Invoke-OldRpcPreparation(')))
. ([scriptblock]::Create((FunctionText "$baseline/m3_pi_window.ps1" 'Assert-M4WindowRpcEvidence').Replace('function Assert-M4WindowRpcEvidence(', 'function Assert-OldWindowRpcEvidence(')))
$run='m4sr-live3-459060134e8440b1b9df1ec3a20f19f8'
$base="$root/results/m4/$run"
$receipt=Read "$base-server/server-started.json";$supervisor=Read "$base-checks/supervisor-start.json"
$before=Read "$base-checks/os-before-launch.json";$enum=Get-M3TcpStateType
$raw=Read "$base-checks/preparation-invocation/rpc-child-108.json"
$snap=Read "$base-checks/preparation-invocation/rpc-os-108.json"
$post=Read "$base-checks/preparation-invocation/rpc-os-after-108.json"
function Exercise($reply=$raw.Reply,[string]$entry='Invoke-M4RpcPreparation') {
 $state=@{reads=0;probes=0;saved=@{};now=[DateTimeOffset]::Parse($snap.UTC)}
 $read={ $state.reads++;if($state.reads -eq 1){return $snap};$state.now=[DateTimeOffset]::Parse($post.UTC);return $post }.GetNewClosure()
 $probe={$state.probes++;$c=Clone $raw;$c.Reply=$reply;return $c}.GetNewClosure()
 $clock={$state.now}.GetNewClosure();$wait={throw 'UNEXPECTED_READINESS_RETRY'}
 $save={param($n,$v)$state.saved[$n]=$v}.GetNewClosure()
 $r=& $entry $receipt $supervisor $before $enum $run $read $clock $wait $save $probe
 return @{result=$r;state=$state}
}
function Assert($v){if(-not $v){throw 'ASSERTION_FAILED'}}
function Reject([scriptblock]$f,[string]$error){try{& $f;throw 'DID_NOT_REJECT'}catch{if($_.Exception.Message -notlike ('*'+$error+'*')){throw}}}
$results=@()
function Check($id,[scriptblock]$f){try{& $f|Out-Null;$r=@{id=$id;status='PASS'}}catch{$r=@{id=$id;status='FAIL';error=($_|Out-String)}};$script:results+=,$r;$r|ConvertTo-Json -Compress|Add-Content "$out/checks.jsonl" -Encoding utf8}
Check 'saved_actual_uint64_and_original_failure' {
 Assert ($raw.Reply.world_id -is [System.Numerics.BigInteger])
 Assert ($raw.Reply.world_id.ToString() -ceq '17857865849068118606')
 $r=Exercise $raw.Reply 'Invoke-OldRpcPreparation'
 Assert ($r.result.Error -ceq 'RPC_RESPONSE_BINDING_INVALID' -and $r.state.probes -eq 1)
 $r|ConvertTo-Json -Depth 50|Set-Content "$out/before-reproduction.json" -Encoding utf8
}
Check 'same_actual_response_fixed_rpc_and_window' {
 $r=Exercise;Assert ($r.result.Status -ceq 'RPC_PREPARATION_GATE_PASS' -and $r.state.probes -eq 1)
 $g=Clone $r.result
 Assert ($g.Rpc.world_id.ToString() -ceq '17857865849068118606')
 Assert-M4WindowRpcEvidence $g $receipt $post.Ports $run ([DateTimeOffset]::Parse($post.UTC))
 Reject {Assert-OldWindowRpcEvidence $g $receipt $post.Ports $run ([DateTimeOffset]::Parse($post.UTC))} 'WINDOW_RPC_RESPONSE_INVALID'
 $g|ConvertTo-Json -Depth 50|Set-Content "$out/after-offline-gate.json" -Encoding utf8
}
foreach($number in @('0','123','9223372036854775807','9223372036854775808','18446744073709551615')){
 Check "json_integer_$number" {
  $v=Clone $raw.Reply;$v.world_id=(('{"id":'+$number+'}')|ConvertFrom-Json).id
  $r=Exercise $v;Assert ($r.result.ExitCode -eq 0)
  Assert-M4WindowRpcEvidence (Clone $r.result) $receipt $post.Ports $run ([DateTimeOffset]::Parse($post.UTC))
  Assert ((Clone $r.result).Rpc.world_id.ToString() -ceq $number)
 }
}
foreach($literal in @('null','true','"17857865849068118606"','1.5','1.0','-1','18446744073709551616')){
 Check "invalid_json_$literal" {
  $v=Clone $raw.Reply;$v.world_id=(('{"id":'+$literal+'}')|ConvertFrom-Json).id
  $r=Exercise $v;Assert ($r.result.Error -ceq 'RPC_RESPONSE_BINDING_INVALID')
  $g=(Exercise).result;$g.Rpc=$v
  Reject {Assert-M4WindowRpcEvidence $g $receipt $post.Ports $run ([DateTimeOffset]::Parse($post.UTC))} 'WINDOW_RPC_RESPONSE_INVALID'
 }
}
Check 'uint64_typed_exact_no_float' {
 $v=Clone $raw.Reply;$v.world_id=[uint64]::MaxValue
 Assert ((Exercise $v).result.ExitCode -eq 0)
 Assert (-not(Test-M4RpcWorldId ([double]$v.world_id)))
}
Check 'missing_world_property_rejected' {
 $v=Clone $raw.Reply;$v.PSObject.Properties.Remove('world_id');Assert ((Exercise $v).result.ExitCode -eq 1)
}
Check 'binding_and_mutation_checks_retained' {
 foreach($field in @('run_id','host','server_version','map_raw')){
  $v=Clone $raw.Reply;$v.$field='wrong';Assert ((Exercise $v).result.ExitCode -eq 1)
 }
 $v=Clone $raw.Reply;$v.mutation_calls=@('tick');Assert ((Exercise $v).result.ExitCode -eq 1)
}
Check 'dispatch_python_integer_json_preserved' {
 $v=(Exercise).result.Rpc
 @{rpc_preparation_world_id=$v.world_id}|ConvertTo-Json|Set-Content "$out/dispatch-number.json" -Encoding utf8
 $text=Get-Content "$root/scripts/invoke_m4_scenario_session.ps1" -Raw
 Assert ($text.Contains('rpc_preparation_world_id=$(if($live3){$gate.Rpc.world_id}else{$null})'))
 $py=Get-Content "$root/src/autonomy/adapters/scenario_runtime.py" -Raw
 Assert ($py.Contains("type(proof.get('rpc_preparation_world_id')) is not int"))
}
@{scope='OFFLINE_ACTUAL_FUNCTIONS_SAVED_R73_RPC_NO_NATIVE_CALLS';count=$results.Count;tests=$results;failed=@($results|Where-Object status -ne 'PASS').Count;actual_rpc=0;wsl=0;window_native_calls=0}|ConvertTo-Json -Depth 20|Set-Content "$out/summary.json" -Encoding utf8
if(@($results|Where-Object status -ne 'PASS').Count){exit 1};exit 0
