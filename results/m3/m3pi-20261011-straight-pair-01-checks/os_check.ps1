param([ValidateSet('baseline','candidate')][string]$Policy='baseline',[string]$Phase='preflight')
$ErrorActionPreference='Stop';Set-StrictMode -Version Latest
$root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '../../..'))
$checks=Join-Path $root "results/m3/m3pi-20261011-straight-$Policy-01-checks"
$server=Join-Path $root "results/m3/m3pi-20261011-straight-$Policy-01-server"
function Save-New($name,$data) {
 $json=$data|ConvertTo-Json -Depth 15
 $s=[IO.File]::Open((Join-Path $checks $name),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read)
 try{$bytes=[Text.UTF8Encoding]::new($false).GetBytes($json);$s.Write($bytes,0,$bytes.Length);$s.Flush($true)}finally{$s.Dispose()}
}
$procs=@(Get-CimInstance Win32_Process -Filter "Name LIKE '%Carla%' OR Name LIKE 'python%' OR Name LIKE 'CrashReport%'" -ErrorAction Stop | ForEach-Object {
 @{Pid=$_.ProcessId;ParentPid=$_.ParentProcessId;Name=$_.Name;Executable=$_.ExecutablePath;CreatedUTC=$_.CreationDate.ToUniversalTime().ToString('o');CommandLine=$_.CommandLine;SessionId=$_.SessionId}
})
$ports=@(Get-NetTCPConnection -ErrorAction Stop | Where-Object {$_.LocalPort -in @(2000,2001,2002) -or $_.RemotePort -in @(2000,2001,2002)} | Select-Object LocalAddress,LocalPort,RemoteAddress,RemotePort,State,OwningProcess)
$crashes=@(foreach($dir in @((Join-Path $env:LOCALAPPDATA 'CarlaUE4/Saved/Crashes'),'D:/CARLA/0.9.16/CarlaUE4/Saved/Crashes')) {if(Test-Path -LiteralPath $dir){Get-ChildItem -LiteralPath $dir -Recurse -File -ErrorAction Stop | ForEach-Object {@{Path=$_.FullName;Length=$_.Length;LastWriteUTC=$_.LastWriteTimeUtc.ToString('o')}}}})
$errors=@();foreach($name in @('stdout.log','stderr.log','Unreal.log')){$p=Join-Path $server $name;if(Test-Path -LiteralPath $p){$errors+=@(Select-String -LiteralPath $p -Pattern 'Fatal error:|LowLevelFatalError|GPU crashed|D3D device being lost|DXGI_ERROR_DEVICE_REMOVED|Unhandled Exception|LogWindows: Error:' | ForEach-Object {$_.Line})}}
$data=@{UTC=[DateTimeOffset]::UtcNow.ToString('o');Phase=$Phase;Processes=$procs;Ports=$ports;Crashes=$crashes;FatalLogMatches=$errors;CFree=(Get-PSDrive C).Free;DFree=(Get-PSDrive D).Free}
if($Phase -eq 'preflight') {
 if(Test-Path -LiteralPath $server){throw 'Server output exists'}
 $plan=(& (Join-Path $root 'scripts/start_m1_town02.ps1') -Mode PlanOnly -Renderer Default | Out-String | ConvertFrom-Json)
 Save-New 'launcher-preflight.json' $plan
 $data.Status=if($procs.Count -eq 0 -and $ports.Count -eq 0 -and $plan.CanStart){'PASS_OS_NO_SERVER'}else{'BLOCKED_PRECHECK'}
}
Save-New ("os-$Phase.json") $data
$data|ConvertTo-Json -Depth 15 -Compress|Add-Content -LiteralPath (Join-Path $checks 'os-timeline.jsonl') -Encoding utf8
$data|ConvertTo-Json -Depth 15
if($Phase -eq 'preflight' -and $data.Status -ne 'PASS_OS_NO_SERVER'){exit 1}
