[CmdletBinding()]
param(
    [switch]$Run,
    [string]$ServerRecord,
    [string]$OutputDirectory,
    [string]$CarlaHost,
    [ValidateSet('normal')][string]$Kind = 'normal'
)
Set-StrictMode -Version Latest

# Importing this file only defines functions. No server start/stop operation exists here.
function Read-M1Json([string]$Path) {
    $options=@{ErrorAction='Stop'}
    # PowerShell 7.5 otherwise converts timestamp strings to DateTime automatically.
    if ((Get-Command ConvertFrom-Json).Parameters.ContainsKey('DateKind')) { $options.DateKind='String' }
    return ([IO.File]::ReadAllText($Path) | ConvertFrom-Json @options)
}
function Get-M1Sha([string]$Path) {
    $algorithm=[Security.Cryptography.SHA256]::Create()
    $stream=[IO.File]::OpenRead($Path)
    try { return [BitConverter]::ToString($algorithm.ComputeHash($stream)).Replace('-','').ToLowerInvariant() }
    finally { $stream.Dispose(); $algorithm.Dispose() }
}
function Write-M1NewJson([string]$Path, $Value) {
    # Both destination and temporary file must be new. A failed write cannot replace old evidence.
    if ([IO.File]::Exists($Path)) { throw 'Evidence already exists' }
    $bytes = [Text.UTF8Encoding]::new($false).GetBytes(($Value | ConvertTo-Json -Depth 40))
    $stream = [IO.File]::Open($Path+'.tmp', [IO.FileMode]::CreateNew, [IO.FileAccess]::Write)
    try { $stream.Write($bytes,0,$bytes.Length); $stream.Flush() } finally { $stream.Dispose() }
    [IO.File]::Move($Path+'.tmp',$Path)
}
function ConvertTo-M1WslPath([string]$Path) {
    $full = [IO.Path]::GetFullPath($Path)
    if ($full -notmatch '^[cCdD]:\\' -or $full -match '["\r\n]') { throw 'Expected local C/D path' }
    return '/mnt/'+$full.Substring(0,1).ToLowerInvariant()+'/'+$full.Substring(3).Replace('\','/')
}
function Get-M1CodeHashes([string]$Root) {
    $values = @{}
    foreach ($folder in @('src','config','scripts','tests')) {
        foreach ($file in Get-ChildItem -LiteralPath (Join-Path $Root $folder) -Recurse -File) {
            if ($file.Extension -in @('.py','.json','.ps1')) {
                $key=$file.FullName.Substring($Root.Length+1).Replace('\','/')
                $values[$key]=Get-M1Sha $file.FullName
            }
        }
    }
    return $values
}
function ConvertTo-M1Ticks($Value) {
    if ($Value -isnot [string] -or $Value -cnotmatch '^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,7})?(?:Z|[+-]\d{2}:\d{2})$') {
        throw 'Invalid creation timestamp'
    }
    return [DateTimeOffset]::Parse($Value,[Globalization.CultureInfo]::InvariantCulture).UtcTicks
}
function Get-M1CurrentServer([int]$ServerPid) {
    $process = Get-Process -Id $ServerPid -ErrorAction Stop
    $ports = @(Get-NetTCPConnection -LocalPort 2000 -State Listen -ErrorAction Stop)
    return [pscustomobject]@{Pid=$process.Id; CreatedAt=$process.StartTime.ToUniversalTime().ToString('o');
        Path=$process.Path; Owners=@($ports | Select-Object -ExpandProperty OwningProcess)}
}
function Assert-M1Identity($Receipt,$Current) {
    if (($Receipt.ServerPid -isnot [int] -and $Receipt.ServerPid -isnot [long]) -or
        $Receipt.ServerPid -le 0 -or $Receipt.State -cne 'STARTED_MAP_NOT_VERIFIED' -or
        $Receipt.Plan.CanStart -isnot [bool] -or -not $Receipt.Plan.CanStart -or
        @($Receipt.Plan.Arguments).Count -eq 0 -or $Receipt.Plan.Arguments[0] -cne '/Game/Carla/Maps/Town02') {
        throw 'Invalid dedicated server receipt'
    }
    $owners=@($Current.Owners | Select-Object -Unique)
    if ($Current.Pid -ne $Receipt.ServerPid -or $owners.Count -ne 1 -or $owners[0] -ne $Receipt.ServerPid -or
        -not [string]::Equals($Current.Path,$Receipt.Plan.Executable,[StringComparison]::OrdinalIgnoreCase) -or
        (ConvertTo-M1Ticks $Current.CreatedAt) -ne (ConvertTo-M1Ticks $Receipt.CreatedAt)) {
        throw 'Server PID/path/creation-time/port mismatch'
    }
}
function Get-M1ServerEvidence([string]$Path) {
    $sha=Get-M1Sha $Path
    $receipt=Read-M1Json $Path
    # Validate receipt fields before any Windows query.
    Assert-M1Identity $receipt ([pscustomobject]@{Pid=$receipt.ServerPid;CreatedAt=$receipt.CreatedAt;
        Path=$receipt.Plan.Executable;Owners=@($receipt.ServerPid)})
    $current=Get-M1CurrentServer $receipt.ServerPid
    Assert-M1Identity $receipt $current
    if ((Get-M1Sha $Path) -cne $sha) { throw 'Receipt changed during query' }
    return [pscustomobject]@{receipt_sha256=$sha;process=$current;observed_at=[DateTimeOffset]::UtcNow.ToString('o')}
}
function Get-M1WorkerArguments($Before,[string]$Root,[string]$Receipt,[string]$BeforePath) {
    return @('-d','Ubuntu-22.04','-u','taeho','--cd',(ConvertTo-M1WslPath $Root),
        '--exec','/home/taeho/.venvs/carla-project/bin/python','-B','-X','utf8',
        (ConvertTo-M1WslPath (Join-Path $Root 'scripts/run_m1_session.py')),
        '--host',$Before.host,'--output',$Before.worker_output,'--kind','normal',
        '--server-record',(ConvertTo-M1WslPath $Receipt),
        '--windows-before',(ConvertTo-M1WslPath $BeforePath),'--run-id',$Before.run_id)
}
function Invoke-M1Worker([string[]]$Arguments,[string]$Output) {
    # Foreground, argument array, no shell command construction. Manual-interrupt trials are not supported.
    & "$env:SystemRoot\System32\wsl.exe" @Arguments 1> (Join-Path $Output 'worker-stdout.log') 2> (Join-Path $Output 'worker-stderr.log')
    return $LASTEXITCODE
}
function Assert-M1Hashes($Expected,$Actual) {
    $left=@($Expected.PSObject.Properties | Where-Object MemberType -eq 'NoteProperty')
    $right=@($Actual.PSObject.Properties | Where-Object MemberType -eq 'NoteProperty')
    if ($left.Count -eq 0 -or $left.Count -ne $right.Count) { throw 'Code hash set mismatch' }
    foreach ($entry in $left) {
        if ($null -eq $Actual.PSObject.Properties[$entry.Name] -or $Actual.($entry.Name) -cne $entry.Value) {
            throw 'Code hash mismatch'
        }
    }
}
function Assert-M1WorkerResult($Worker,$Before,[string]$BeforeSha,[int]$ExitCode,[string]$WorkerDirectory) {
    if ($ExitCode -ne 0 -or $Worker.scope -cne 'WSL_WORKER' -or $Worker.status -cne 'PASS' -or
        $Worker.overall_status -cne 'PENDING_WINDOWS_POSTCHECK' -or $Worker.run_id -cne $Before.run_id -or
        $Worker.precheck_sha256 -cne $BeforeSha -or $Worker.worker_output -cne $Before.worker_output -or
        $Worker.host -cne $Before.host -or $Worker.kind -cne 'normal' -or $Worker.speed_kmh -ne 20 -or
        $Worker.offset_m -ne 0 -or $Worker.drive_attempts -ne 1 -or $Worker.run_status -cne 'PASS' -or
        @($Worker.errors).Count -ne 0 -or $Worker.restoration.ok -ne $true -or
        $Worker.capture -ne $true -or $Worker.image_bytes -le 0 -or $Worker.image_bytes -gt 200MB -or
        $Worker.server_before.receipt_sha256 -cne $Before.server.receipt_sha256) { throw 'Worker result rejected' }
    Assert-M1Hashes $Before.hashes $Worker.hashes_before
    Assert-M1Hashes $Worker.hashes_before $Worker.hashes_after
    if ((Get-M1Sha (Join-Path $WorkerDirectory 'run/result.json')) -cne $Worker.run_result_sha256) {
        throw 'Run result changed after worker validation'
    }
}
function Invoke-M1WindowsSession([string]$ReceiptPath,[string]$Output,[string]$Address,[string]$TrialKind='normal') {
    if ($TrialKind -cne 'normal' -or [string]::IsNullOrWhiteSpace($Address) -or $Address -match '[\s"\x00]') {
        throw 'Only normal trial with an explicit host is supported'
    }
    if (-not $Output -or -not $ReceiptPath) { throw 'Receipt and new output required' }
    $root=[IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..')).TrimEnd('\')
    $full=[IO.Path]::GetFullPath($Output)
    $receipt=[IO.Path]::GetFullPath($ReceiptPath)
    $worker=Join-Path $full 'worker'
    $wslOutput=ConvertTo-M1WslPath $worker
    if ($wslOutput -cnotlike '/mnt/c/*') { throw 'Output must be on C' }
    if (Test-Path -LiteralPath $full) { throw 'Output already exists' }
    New-Item -ItemType Directory -Path $full -ErrorAction Stop | Out-Null
    $record=[ordered]@{schema_version=1;scope='WINDOWS_SESSION';status='BLOCKED';run_id=[guid]::NewGuid().ToString('N');
        worker_invocations=0;drive_attempts=$null;errors=@();started_at=[DateTimeOffset]::UtcNow.ToString('o')}
    $stage='windows_before'
    try {
        $before=[pscustomobject]@{schema_version=1;status='PASS';run_id=$record.run_id;kind='normal';
            host=$Address;speed_kmh=20;offset_m=0;worker_output=$wslOutput;
            server=(Get-M1ServerEvidence $receipt);hashes=(Get-M1CodeHashes $root)}
        $beforePath=Join-Path $full 'windows-before.json'
        Write-M1NewJson $beforePath $before
        $before=Read-M1Json $beforePath
        $beforeSha=Get-M1Sha $beforePath
        $record.status='FAIL'
        $stage='worker'
        $record.worker_invocations=1
        try {
            $arguments=Get-M1WorkerArguments $before $root $receipt $beforePath
            $record.worker_exit_code=Invoke-M1Worker $arguments $full
        } finally {
            # Read-only observation also runs after a failed worker, without hiding its error.
            try {
                $after=Get-M1ServerEvidence $receipt
                Write-M1NewJson (Join-Path $full 'windows-after.json') $after
                if ($after.receipt_sha256 -cne $before.server.receipt_sha256) { throw 'Receipt changed during worker' }
                $record.server_after='PASS'
            } catch {
                $record.server_after='FAIL'
                $record.errors+=@{stage='windows_after';message=$_.Exception.Message}
            }
        }
        $stage='worker_result'
        $workerPath=Join-Path $worker 'session-result.json'
        $result=Read-M1Json $workerPath
        $record.worker_result_sha256=Get-M1Sha $workerPath
        $record.drive_attempts=$result.drive_attempts
        Assert-M1WorkerResult $result $before $beforeSha $record.worker_exit_code $worker
        if ((Get-M1Sha $beforePath) -cne $beforeSha) { throw 'Precheck changed during worker' }
        $currentHashes=Get-M1CodeHashes $root
        Assert-M1Hashes $before.hashes ([pscustomobject]$currentHashes)
        if ($record.server_after -cne 'PASS' -or $record.errors.Count) { throw 'Windows postcheck failed' }
        $record.status='PASS'
    } catch {
        $record.errors+=@{stage=$stage;message=$_.Exception.Message}
    } finally {
        $record.finished_at=[DateTimeOffset]::UtcNow.ToString('o')
        # If this write fails, there is no final PASS file and the command must fail.
        Write-M1NewJson (Join-Path $full 'windows-session-result.json') $record
    }
    return [pscustomobject]$record
}
if ($MyInvocation.InvocationName -ne '.') {
    if (-not $Run) { throw 'Explicit -Run required; no action performed' }
    $result=Invoke-M1WindowsSession $ServerRecord $OutputDirectory $CarlaHost $Kind
    $result | ConvertTo-Json -Depth 40
    if ($result.status -ne 'PASS') { exit 1 }
    exit 0
}
