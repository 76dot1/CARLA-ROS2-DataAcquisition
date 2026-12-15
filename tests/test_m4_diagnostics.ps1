# Focused explicit policy doubles. No registry, firewall, UAC, CARLA or RPC calls.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$tokens=$null;$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile((Join-Path $root 'scripts/prepare_m4_diagnostics.ps1'),[ref]$tokens,[ref]$errors)
if($errors.Count){throw 'SOURCE_SYNTAX_ERROR'}
$functions=$ast.FindAll({param($n)$n -is [System.Management.Automation.Language.FunctionDefinitionAst]},$false)
foreach($f in $functions){. ([scriptblock]::Create($f.Extent.Text))}
# Run the production Apply branch, replacing only its process exit with return.
$applyNode=$ast.EndBlock.Statements|Where-Object {$_ -is [System.Management.Automation.Language.IfStatementAst] -and $_.Clauses[0].Item1.Extent.Text -ceq "$"+"Action -eq 'Apply'"}
if(@($applyNode).Count -ne 1){throw 'EXACT_APPLY_BRANCH_REQUIRED'}
$applyBody=$applyNode.Clauses[0].Item2.Extent.Text
$applyBody=[scriptblock]::Create($applyBody.Substring(1,$applyBody.Length-2).Replace('exit 0','return'))
$serverExecutable='TEST-EXE';$hostAddress='172.29.80.1';$peerAddress='172.29.86.81'
$ruleNames=@('TCP TEST','UDP TEST');$appKey='SYNTHETIC-WER';$taskId='m4sr-offline';$ApprovalId='EXPLICIT_DOUBLE';$Action='Apply'
New-Item -ItemType Directory -Path $OutputDirectory -ErrorAction Stop|Out-Null
$script:case=0;$script:trace=[Collections.Generic.List[string]]::new()
function Assert-NoCarla {} # The test never queries the OS.
function Get-Plan {return $script:backup}
function Get-NetFirewallRule {param($PolicyStore,$Name) return $script:rules[$Name]}
function Get-NetFirewallAddressFilter {param([Parameter(ValueFromPipeline)]$InputObject) process{return $InputObject}}
function Get-NetFirewallPortFilter {param([Parameter(ValueFromPipeline)]$InputObject) process{return $InputObject}}
function Get-NetFirewallApplicationFilter {param([Parameter(ValueFromPipeline)]$InputObject) process{return $InputObject}}
function Set-NetFirewallRule {param([Parameter(ValueFromPipeline)]$InputObject,$EdgeTraversalPolicy) process{
 if($EdgeTraversalPolicy -eq 'DeferToUser' -and ((@($InputObject.LocalAddress)-join ',') -ne 'Any' -or (@($InputObject.RemoteAddress)-join ',') -ne 'Any' -or (@($InputObject.LocalPort)-join ',') -ne 'Any')){throw 'DEFER_BEFORE_FILTER_RESTORE'}
 $script:trace.Add($InputObject.Name+':edge:'+ $EdgeTraversalPolicy);$InputObject.EdgeTraversalPolicy=$EdgeTraversalPolicy
}}
function Set-NetFirewallAddressFilter {param([Parameter(ValueFromPipeline)]$InputObject,$LocalAddress,$RemoteAddress) process{
 if($LocalAddress -ne 'Any' -and $InputObject.EdgeTraversalPolicy -ne 'Block'){throw 'SCOPE_BEFORE_BLOCK'}
 if($script:failSecond -and $InputObject.Name -eq 'UDP TEST' -and $LocalAddress -ne 'Any'){$script:failSecond=$false;throw 'INJECTED_SECOND_RULE_FAILURE'}
 $script:trace.Add($InputObject.Name+':address:'+ $LocalAddress);$InputObject.LocalAddress=@($LocalAddress);$InputObject.RemoteAddress=@($RemoteAddress)
}}
function Set-NetFirewallPortFilter {param([Parameter(ValueFromPipeline)]$InputObject,$LocalPort) process{
 if($LocalPort -ne 'Any' -and $InputObject.EdgeTraversalPolicy -ne 'Block'){throw 'PORT_BEFORE_BLOCK'}
 $script:trace.Add($InputObject.Name+':port:'+ $LocalPort);$InputObject.LocalPort=@($LocalPort)
}}
function Test-Path {param($LiteralPath,$Path) if($LiteralPath -eq $appKey){return $script:werExists};if($LiteralPath){return Microsoft.PowerShell.Management\Test-Path -LiteralPath $LiteralPath};return Microsoft.PowerShell.Management\Test-Path -Path $Path}
function New-Item {param($ItemType,$Path,$ErrorAction) if($Path -eq $appKey){$script:werExists=$true;return};Microsoft.PowerShell.Management\New-Item -ItemType $ItemType -Path $Path -ErrorAction Stop}
function New-ItemProperty {param($LiteralPath,$Name,$Value,$PropertyType,$ErrorAction)
 if($LiteralPath -ne $appKey){throw 'UNEXPECTED_REGISTRY_PATH'}
 if($script:failWer -and $Name -eq 'DumpType'){$script:failWer=$false;throw 'INJECTED_PARTIAL_WER_FAILURE'}
 $script:werValues[$Name]=$Value;$script:werKinds[$Name]=$PropertyType
}
function Get-Item {param($LiteralPath)
 if($LiteralPath -ne $appKey){throw 'UNEXPECTED_GET_ITEM'}
 $key=[pscustomobject]@{SubKeyCount=0}
 $key|Add-Member ScriptMethod GetValueNames {return @($script:werValues.Keys)}
 $key|Add-Member ScriptMethod GetValue {param($n)return $script:werValues[$n]}
 $key|Add-Member ScriptMethod GetValueKind {param($n)return $script:werKinds[$n]}
 return $key
}
function Get-ItemProperty {param($LiteralPath)return [pscustomobject]$script:werValues}
function Get-Acl {param($LiteralPath)return [pscustomobject]@{AccessToString='EXPLICIT_TEST_DOUBLE'}}
function Remove-Item {param($LiteralPath,$ErrorAction) if($LiteralPath -ne $appKey){throw 'UNEXPECTED_REMOVE'};$script:werExists=$false;$script:trace.Add('WER:removed')}
function Reset-Case {
 $script:case++;$script:recordPath=Join-Path $OutputDirectory ('records-'+$script:case);$script:dumpFolder=Join-Path $OutputDirectory ('dump-'+$script:case)
 $script:failSecond=$false;$script:failWer=$false;$script:werExists=$false;$script:werValues=@{};$script:werKinds=@{};$script:trace.Clear();$script:rules=@{}
 foreach($name in $ruleNames){$script:rules[$name]=[pscustomobject]@{Name=$name;Enabled='True';Direction='Inbound';Action='Allow';Profile='Public';Program=$serverExecutable;EdgeTraversalPolicy='DeferToUser';Protocol=$name.Split(' ')[0];LocalAddress=@('Any');RemoteAddress=@('Any');LocalPort=@('Any');RemotePort=@('Any')}}
 $script:backup=[pscustomobject]@{TaskId=$taskId;AppKey=$appKey;AppKeyWasPresent=$false;DumpFolder=$dumpFolder;RulesBefore=@(foreach($name in $ruleNames){Get-RuleRecord $name})}
}
function Assert-Restored {
 foreach($name in $ruleNames){Assert-OriginalRule (Get-ConsistentRule $name)}
 if($script:werExists){throw 'WER_STILL_PRESENT'}
}
$passed=[Collections.Generic.List[string]]::new()
Reset-Case
& $applyBody
if(-not $werExists -or -not (Test-Path -LiteralPath (Join-Path $recordPath 'applied.json'))){throw 'NORMAL_APPLY_MISSING'}
$null=Restore-SavedSettings $backup;Assert-Restored
$passed.Add('normal Block -> filters -> WER / filters -> DeferToUser -> WER removal')
Reset-Case;$script:failSecond=$true;$caught=$false
try{& $applyBody}catch{if($_.Exception.Message -ne 'INJECTED_SECOND_RULE_FAILURE'){throw};$caught=$true}
if(-not $caught -or -not(Test-Path -LiteralPath (Join-Path $recordPath 'apply-rollback.json'))){throw 'FINALLY_ROLLBACK_NOT_RUN'}
Assert-Restored;$passed.Add('first rule changed / second rule fails / production finally rollback')
Reset-Case;$script:werExists=$true;$script:werValues=@{DumpFolder=$dumpFolder};$script:werKinds=@{DumpFolder='ExpandString'}
$null=Restore-SavedSettings $backup;Assert-Restored;$passed.Add('WER-only partial apply recovery')
Reset-Case;$script:failWer=$true;$caught=$false
try{& $applyBody}catch{if($_.Exception.Message -ne 'INJECTED_PARTIAL_WER_FAILURE'){throw};$caught=$true}
if(-not $caught){throw 'PARTIAL_WER_NOT_INJECTED'}
Assert-Restored;$passed.Add('both scoped rules + partial WER failure / production finally rollback')
Reset-Case;$rules['TCP TEST'].LocalAddress=@('10.1.2.3');$caught=$false
try{$null=Restore-SavedSettings $backup}catch{if($_.Exception.Message -ne 'CONCURRENT_FIREWALL_CHANGE_RESTORE_REFUSED'){throw};$caught=$true}
if(-not $caught -or $rules['TCP TEST'].LocalAddress[0] -ne '10.1.2.3' -or $trace.Count){throw 'CONCURRENT_CHANGE_OVERWRITTEN'}
$passed.Add('unrelated concurrent scope change refused before writes')
@{Status='PASS';Cases=$passed.Count;Checks=@($passed);Evidence='EXPLICIT_POLICY_DOUBLES_NOT_WINDOWS_APPLY';CarlaCalls=0}|ConvertTo-Json -Depth 6
