# Offline tests: all Windows process queries and WSL execution are replaced.
$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot '../scripts/run_m1_windows_session.ps1')
function Get-Process { throw 'Forbidden real process query' }
function Get-NetTCPConnection { throw 'Forbidden real port query' }
$script:checks=0
function Assert-Test($Condition,[string]$Message) {
    if (-not $Condition) { throw $Message }; $script:checks++
}
function Assert-Throws([scriptblock]$Action) {
    $caught=$false; try { & $Action | Out-Null } catch { $caught=$true }
    Assert-Test $caught 'Expected rejection'
}
$script:receipt=[pscustomobject]@{State='STARTED_MAP_NOT_VERIFIED';ServerPid=123;
    CreatedAt='2026-09-14T12:02:07.5380494Z';
    Plan=[pscustomobject]@{CanStart=$true;Arguments=@('/Game/Carla/Maps/Town02');Executable='D:\Carla.exe'}}
$script:current=[pscustomobject]@{Pid=123;CreatedAt='2026-09-14T21:02:07.5380494+09:00';Path='d:\carla.exe';Owners=@(123,123)}
Assert-M1Identity $script:receipt $script:current
Assert-Test ((ConvertTo-M1Ticks $script:receipt.CreatedAt) -eq (ConvertTo-M1Ticks $script:current.CreatedAt)) 'UTC precision'
foreach ($property in @('Pid','CreatedAt','Path','Owners')) {
    $copy=$script:current | ConvertTo-Json | ConvertFrom-Json
    switch ($property) {
        Pid {$copy.Pid=124}
        CreatedAt {$copy.CreatedAt='2026-09-14T12:02:07.5380495Z'}
        Path {$copy.Path='D:\Other.exe'}
        Owners {$copy.Owners=@(123,124)}
    }
    Assert-Throws { Assert-M1Identity $script:receipt $copy }
}
foreach ($value in @('bad','2026-09-14T12:02:07','2026-09-14T12:02:07.12345678Z')) {
    Assert-Throws { ConvertTo-M1Ticks $value }
}
# Test production receipt reading with a fake live query, then replace the whole query boundary.
function Get-M1CurrentServer([int]$ServerPid) { return $script:current }
$script:tempRoot=Join-Path ([IO.Path]::GetTempPath()) ('m1 windows '+[guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $script:tempRoot | Out-Null
try {
    $receiptPath=Join-Path $script:tempRoot 'receipt.json'
    $script:receipt | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $receiptPath -Encoding utf8
    $evidence=Get-M1ServerEvidence $receiptPath
    Assert-Test ($evidence.process.Pid -eq 123) 'BOM receipt'
    function Get-M1CodeHashes([string]$Root) { return @{'src/test.py'='abc'} }
    function Get-M1ServerEvidence([string]$Path) {
        $script:queries++
        if (($script:scenario -eq 'before' -and $script:queries -eq 1) -or
            ($script:scenario -eq 'after' -and $script:queries -eq 2)) { throw 'Fake query denied' }
        return [pscustomobject]@{receipt_sha256='receipt';process=$script:current;observed_at='fake'}
    }
    function Invoke-M1Worker([string[]]$Arguments,[string]$Output) {
        $script:calls++
        Assert-Test ($Arguments[0] -eq '-d' -and $Arguments[1] -eq 'Ubuntu-22.04') 'Distribution'
        Assert-Test ($Arguments -contains '/home/taeho/.venvs/carla-project/bin/python') 'Python'
        if ($script:scenario -eq 'throw') { throw 'Fake launch failure' }
        if ($script:scenario -eq 'missing') { return 0 }
        $before=Read-M1Json (Join-Path $Output 'windows-before.json')
        $worker=Join-Path $Output 'worker'
        New-Item -ItemType Directory -Path (Join-Path $worker 'run') | Out-Null
        Write-M1NewJson (Join-Path $worker 'run/result.json') @{fixture='offline'}
        $value=[pscustomobject]@{scope='WSL_WORKER';status='PASS';overall_status='PENDING_WINDOWS_POSTCHECK';
            run_id=$before.run_id;precheck_sha256=(Get-M1Sha (Join-Path $Output 'windows-before.json'));
            worker_output=$before.worker_output;host=$before.host;kind='normal';speed_kmh=20;offset_m=0;
            drive_attempts=1;run_status='PASS';errors=@();restoration=@{ok=$true};capture=$true;image_bytes=1;
            server_before=$before.server;hashes_before=$before.hashes;hashes_after=$before.hashes;
            run_result_sha256=(Get-M1Sha (Join-Path $worker 'run/result.json'))}
        switch ($script:scenario) {
            id {$value.run_id='old'}
            binding {$value.precheck_sha256='old'}
            status {$value.status='FAIL'}
            twice {$value.drive_attempts=2}
            hashes {$value.hashes_after=[pscustomobject]@{'src/test.py'='changed'}}
            result {$value.run_result_sha256='changed'}
            output {$value.worker_output='/mnt/c/other'}
            conditions {$value.speed_kmh=10}
        }
        if ($script:scenario -eq 'corrupt') { [IO.File]::WriteAllText((Join-Path $worker 'session-result.json'),'{') }
        else { Write-M1NewJson (Join-Path $worker 'session-result.json') $value }
        if ($script:scenario -eq 'exit') { return 1 }
        return 0
    }
    foreach ($scenario in @('pass','before','after','throw','missing','corrupt','id','binding','status','twice','hashes','result','output','conditions','exit')) {
        $script:scenario=$scenario; $script:queries=0; $script:calls=0
        $output=Join-Path $script:tempRoot $scenario
        $r=Invoke-M1WindowsSession $receiptPath $output '172.20.0.1'
        $expected=if($scenario -eq 'pass'){'PASS'}elseif($scenario -eq 'before'){'BLOCKED'}else{'FAIL'}
        Assert-Test ($r.status -eq $expected) ($scenario+': '+($r | ConvertTo-Json -Depth 8 -Compress))
        Assert-Test ($script:calls -eq $(if($scenario -eq 'before'){0}else{1})) 'No retry'
        Assert-Test ($script:queries -eq $(if($scenario -eq 'before'){1}else{2})) 'Postcheck after failure'
        Assert-Test ((Read-M1Json (Join-Path $output 'windows-session-result.json')).status -eq $expected) 'Saved verdict'
        Assert-Throws { Invoke-M1WindowsSession $receiptPath $output '172.20.0.1' }
    }
    Assert-Throws { Invoke-M1WindowsSession $receiptPath (Join-Path $script:tempRoot 'offset') '172.20.0.1' 'offset' }
    $unicode='C:\project '+[char]0xD55C+[char]0xAE00+'\out'
    Assert-Test ((ConvertTo-M1WslPath $unicode) -ceq ('/mnt/c/'+$unicode.Substring(3).Replace('\','/'))) 'Unicode space path'
    $path=Join-Path $script:tempRoot 'immutable.json'
    Write-M1NewJson $path @{value=1}
    Assert-Throws { Write-M1NewJson $path @{value=2} }
    Assert-Test ((Read-M1Json $path).value -eq 1) 'Existing evidence preserved'
    $originalWriter=${function:Write-M1NewJson}
    function Write-M1NewJson([string]$Path,$Value) {
        if ($Path.EndsWith('windows-session-result.json')) { throw 'Fake disk full' }
        & $originalWriter $Path $Value
    }
    $script:scenario='pass';$script:queries=0;$script:calls=0
    $failedSave=Join-Path $script:tempRoot 'save-failed'
    Assert-Throws { Invoke-M1WindowsSession $receiptPath $failedSave '172.20.0.1' }
    Assert-Test (-not (Test-Path -LiteralPath (Join-Path $failedSave 'windows-session-result.json'))) 'No false PASS on save failure'
    Write-Output "PASS: $script:checks offline Windows-session assertions; no real WSL/process/CARLA calls"
} finally {
    $resolved=[IO.Path]::GetFullPath($script:tempRoot)
    $parent=[IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')+'\'
    if (-not $resolved.StartsWith($parent,[StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($resolved) -notmatch '^m1 windows [0-9a-f]{32}$') { throw 'Unsafe test cleanup path' }
    Remove-Item -LiteralPath $resolved -Recurse -Force
}
