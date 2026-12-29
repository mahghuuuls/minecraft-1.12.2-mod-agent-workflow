[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('run', 'probe')]
    [string]$Action = 'run',

    [string]$Command,
    [string]$WorkingDirectory,
    [ValidateRange(1, 86400)]
    [int]$TimeoutSeconds = 1800,
    [ValidateSet('wmi', 'task')]
    [string]$Launcher = 'wmi',
    [string[]]$Set = @(),
    [string]$Label = 'run',
    [ValidateRange(0, 100000)]
    [int]$TailLines = 0,
    [switch]$Quiet,
    # Further NAME=value words after -Set, as in `-Set "A=1" "B=2"`. Through host-run.cmd (powershell.exe -File) a
    # repeated -Set is refused by the parameter binder (ParameterAlreadyBound) and an array literal arrives as one
    # string, so several assignments follow a single -Set. Each word is checked like a -Set value.
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$MoreSet = @()
)

# host-run starts one command outside the agent's own process tree and waits for it.
#
# Why this exists: inside some agent hosts, every child process inherits a restriction that breaks
# loopback networking for newer Java runtimes ("Unable to establish loopback connection" from Gradle,
# "Invalid argument: connect" from java.nio.channels.Pipe). A process started by the Windows Task
# Scheduler or by WMI is not a child of the agent host, so it does not inherit the restriction.
#
# The tool writes a small command file into its own run folder, asks Windows to start that file,
# waits for the exit-code file, prints the captured output, and exits with the command's exit code.
# It never edits a repository, never runs Git, and keeps every run in its own folder, so several
# agents on the same computer can use it at the same time.

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'
$Set = @($Set) + @($MoreSet)

Import-Module Microsoft.PowerShell.Utility -ErrorAction Stop
Import-Module Microsoft.PowerShell.Management -ErrorAction Stop

$ExitTimeout = 124
$ExitLost = 125
$ExitUsage = 2
$Ascii = New-Object Text.ASCIIEncoding
$script:ResultCode = $ExitUsage

function Invoke-Native {
    # Native tools such as schtasks write warnings to stderr; under 'Stop' those would become terminating errors.
    param([string]$Executable, [string[]]$Arguments)
    $previous = $ErrorActionPreference
    $ErrorActionPreference = 'Continue'
    try {
        $lines = @(& $Executable @Arguments 2>&1 | ForEach-Object { [string]$_ })
        return [pscustomobject]@{ ExitCode = $LASTEXITCODE; Lines = $lines }
    } finally {
        $ErrorActionPreference = $previous
    }
}

function Write-Note {
    param([string]$Text)
    if (-not $Quiet) { Write-Output ('host-run: ' + $Text) }
}

function Get-StoreRoot {
    $configured = $env:MINECRAFT_MOD_AGENT_HOST_RUN_ROOT
    if (-not [string]::IsNullOrWhiteSpace($configured)) { return [IO.Path]::GetFullPath($configured) }
    return Join-Path ([IO.Path]::GetTempPath()) 'minecraft-1.12.2-mod-agent-host-run'
}

# Quiet time: an agent of any checkout can ask for the computer alone for a timed measurement. A run leaves a mark
# while it works and waits while such a request is there. The files are those of tools/quiet-time (README.md, Files);
# this copy of the reading side keeps host-run free of Python.
$InsideName = 'MINECRAFT_MOD_AGENT_QUIET_TIME'
$Checkout = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))

function Get-QuietRoot {
    $configured = $env:MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT
    if (-not [string]::IsNullOrWhiteSpace($configured)) { return [IO.Path]::GetFullPath($configured) }
    return Join-Path ([Environment]::GetFolderPath('UserProfile')) '.minecraft-1.12.2-mod-agent\quiet-time'
}

function Get-Epoch { return [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds() / 1000.0 }

function Get-ProcessBirth {
    # The creation time, 0 when the process is gone, -1 when Windows does not tell.
    param([int]$ProcessId)
    try { $process = Get-Process -Id $ProcessId -ErrorAction Stop } catch { return [long]0 }
    try { return [long]$process.StartTime.ToFileTimeUtc() } catch { return [long]-1 }
}

function Get-QuietRequest {
    param([string]$Root)
    $path = Join-Path $Root 'request.json'
    foreach ($attempt in 1..20) {
        if (-not [IO.File]::Exists($path)) { return $null }
        try { $text = [IO.File]::ReadAllText($path); break }
        # Windows gives both while another process replaces or deletes the file.
        catch [IO.IOException], [UnauthorizedAccessException] { Start-Sleep -Milliseconds 50; $text = '' }
    }
    # A damaged request, or one whose process ended or whose time is over, holds nobody back.
    try {
        $entry = $text | ConvertFrom-Json
        if ((Get-Epoch) -ge [double]$entry.until) { return $null }
        $birth = Get-ProcessBirth -ProcessId ([int]$entry.pid)
        if ($birth -eq 0 -or ($birth -ne -1 -and $birth -ne [long]$entry.born)) { return $null }
        [void]$entry.latest; [void]$entry.started; [void]$entry.checkout; [void]$entry.reason
        return $entry
    } catch { return $null }
}

function Test-OwnJob {
    # Does another job of this checkout run now?
    param([string]$Root, [string]$Besides)
    foreach ($path in @([IO.Directory]::GetFiles((Join-Path $Root 'jobs'), '*.json'))) {
        if ($path -eq $Besides) { continue }
        try {
            $entry = [IO.File]::ReadAllText($path) | ConvertFrom-Json
            $birth = Get-ProcessBirth -ProcessId ([int]$entry.pid)
            if ($entry.checkout -eq $Checkout -and $birth -ne 0 -and ($birth -eq -1 -or $birth -eq [long]$entry.born)) { return $true }
        } catch { continue }
    }
    return $false
}

function Get-Blocker {
    # The request this run must wait for. A development client or server passes beside another open job of its own
    # checkout while the measurement only waits: a server ends after its client, so client and measurement would wait
    # for each other.
    param([string]$Root, [string]$What, [string]$Mark)
    $wanted = Get-QuietRequest -Root $Root
    if ($null -ne $wanted -and -not $wanted.started -and $What -match '\brun(Client|Server)\b' -and (Test-OwnJob -Root $Root -Besides $Mark)) { return $null }
    return $wanted
}

function New-JobMark {
    param([string]$Root, [int]$ProcessId, [string]$What, [string]$Kind = 'jobs', [double]$Since = (Get-Epoch))
    $birth = Get-ProcessBirth -ProcessId $ProcessId
    if ($birth -eq 0) { throw "Process $ProcessId has ended." }
    $folder = Join-Path $Root $Kind
    [void][IO.Directory]::CreateDirectory($folder)
    $path = Join-Path $folder ("$ProcessId-" + [Guid]::NewGuid().ToString('N').Substring(0, 8) + '.json')
    $entry = [ordered]@{
        pid = $ProcessId; born = $birth; what = $What; since = $Since
        checkout = $Checkout
    }
    [IO.File]::WriteAllText("$path.part", ($entry | ConvertTo-Json), (New-Object Text.UTF8Encoding($false)))
    [IO.File]::Move("$path.part", $path)
    return $path
}

function Remove-JobMark {
    param([string]$Path)
    if (-not $Path) { return }
    foreach ($attempt in 1..20) {
        try { [IO.File]::Delete($Path); return } catch { Start-Sleep -Milliseconds 50 }
    }
}

function Write-QuietLog {
    # One line in the log that all projects share. Opened for this run alone, so two writers never mix their lines.
    param([string]$Root, [string]$Text)
    $time = [DateTime]::Now.ToString('yyyy-MM-dd HH:mm:ss', [Globalization.CultureInfo]::InvariantCulture)
    $bytes = [Text.Encoding]::UTF8.GetBytes($time + '  ' + $Checkout + '  ' + ($Text -replace '\s+', ' ') + "`n")
    foreach ($attempt in 1..20) {
        try {
            $file = [IO.File]::Open((Join-Path $Root 'log.txt'), [IO.FileMode]::Append, [IO.FileAccess]::Write, [IO.FileShare]::None)
            try { $file.Write($bytes, 0, $bytes.Length) } finally { $file.Dispose() }
            return
        } catch { Start-Sleep -Milliseconds 50 }
    }
}

function Enter-Job {
    # Waits for a quiet time to pass and returns the mark of this run. The order (mark, then the last look at the
    # request) makes sure that a run and a measurement that start together see each other.
    param([string]$Root, [string]$What)
    [void][IO.Directory]::CreateDirectory((Join-Path $Root 'jobs'))
    $told = $null
    $note = ''
    $since = Get-Epoch
    try { while ($true) {
        while ($null -ne ($wanted = Get-Blocker -Root $Root -What $What -Mark '')) {
            if ($told -ne $wanted.latest) {
                $told = $wanted.latest
                $time = [DateTimeOffset]::FromUnixTimeSeconds([long]$wanted.latest).LocalDateTime.ToString('HH:mm:ss')
                Write-Host ('host-run: waiting, not broken: ' + $wanted.checkout + ' needs the computer alone (' + $wanted.reason + '), until ' + $time + ' at the latest')
            }
            # Only for the eyes of others, so a failure here must not start the command.
            if (-not $note) { try { $note = New-JobMark -Root $Root -ProcessId $PID -What $What -Kind 'waiting' -Since $since } catch { $note = '' } }
            Start-Sleep -Seconds 1
        }
        $mark = New-JobMark -Root $Root -ProcessId $PID -What $What
        if ($null -eq (Get-Blocker -Root $Root -What $What -Mark $mark)) {
            if ($null -ne $told) {
                Write-Host 'host-run: the quiet time is over, starting'
                Write-QuietLog -Root $Root -Text ('waited ' + [int]((Get-Epoch) - $since) + ' s, then started: ' + $What)
            }
            return $mark
        }
        Remove-JobMark -Path $mark
    } } finally { Remove-JobMark -Path $note }
}

function New-RunFolder {
    param([string]$RunLabel)
    $safeLabel = ($RunLabel -replace '[^A-Za-z0-9_-]', '-')
    if ([string]::IsNullOrWhiteSpace($safeLabel)) { $safeLabel = 'run' }
    $root = Get-StoreRoot
    if (-not (Test-Path -LiteralPath $root)) { New-Item -ItemType Directory -Path $root -Force | Out-Null }
    while ($true) {
        $id = (Get-Date -Format 'yyyyMMdd-HHmmss') + '-' + $safeLabel + '-' + ([Guid]::NewGuid().ToString('N').Substring(0, 6))
        $folder = Join-Path $root $id
        if (-not (Test-Path -LiteralPath $folder)) {
            New-Item -ItemType Directory -Path $folder | Out-Null
            return $folder
        }
    }
}

function Write-CommandFile {
    param([string]$Folder, [string]$Directory, [string]$CommandLine, [string[]]$Assignments)
    $outputPath = Join-Path $Folder 'output.txt'
    $exitPath = Join-Path $Folder 'exit.txt'
    $lines = New-Object 'System.Collections.Generic.List[string]'
    $lines.Add('@echo off')
    $lines.Add('cd /d "' + $Directory + '"')
    $lines.Add('if errorlevel 1 (')
    $lines.Add('  >"' + $outputPath + '" echo host-run: cannot enter the working directory ' + $Directory)
    $lines.Add('  >"' + $exitPath + '.tmp" echo ' + $ExitUsage)
    $lines.Add('  move /y "' + $exitPath + '.tmp" "' + $exitPath + '" >nul')
    $lines.Add('  exit /b ' + $ExitUsage)
    $lines.Add(')')
    # The command does not inherit this environment. Without the value, a tool below it would wait for its own parent.
    $inside = [Environment]::GetEnvironmentVariable($InsideName)
    if ([string]::IsNullOrEmpty($inside)) { $inside = 'job' }
    $lines.Add('set "' + $InsideName + '=' + $inside + '"')
    if ($env:MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT) { $lines.Add('set "MINECRAFT_MOD_AGENT_QUIET_TIME_ROOT=' + (Get-QuietRoot) + '"') }
    foreach ($assignment in $Assignments) {
        if ($assignment -notmatch '^[A-Za-z_][A-Za-z0-9_]*=') {
            throw "Each -Set value must look like NAME=value. Rejected: $assignment"
        }
        $lines.Add('set "' + $assignment + '"')
    }
    $lines.Add('call ' + $CommandLine + ' >"' + $outputPath + '" 2>&1')
    $lines.Add('set "HOST_RUN_EXIT=%ERRORLEVEL%"')
    $lines.Add('>"' + $exitPath + '.tmp" echo %HOST_RUN_EXIT%')
    $lines.Add('move /y "' + $exitPath + '.tmp" "' + $exitPath + '" >nul')
    $lines.Add('exit /b %HOST_RUN_EXIT%')
    $commandPath = Join-Path $Folder 'command.cmd'
    [IO.File]::WriteAllText($commandPath, (($lines -join "`r`n") + "`r`n"), $Ascii)
    return $commandPath
}

function Start-DetachedCommand {
    param([string]$CommandPath, [string]$Directory, [string]$Method, [string]$TaskName)
    $commandLine = 'cmd.exe /d /c "' + $CommandPath + '"'
    if ($Method -eq 'wmi') {
        # Win32_Process.Create starts the process from the WMI service, not from this process tree.
        # Keep background command windows hidden so they do not interrupt the owner's active app.
        $startup = ([wmiclass]'Win32_ProcessStartup').CreateInstance()
        $startup.ShowWindow = [uint16]0
        $processClass = [wmiclass]'Win32_Process'
        $result = $processClass.Create($commandLine, $Directory, $startup)
        if ($result.ReturnValue -ne 0) {
            throw "Win32_Process.Create failed with return value $($result.ReturnValue). Try -Launcher task."
        }
        return [int]$result.ProcessId
    }
    # The Task Scheduler starts the process from its own service. The task is created once, run once, and removed.
    # The inner quotes need a backslash, or a run folder with a space in its path is cut there.
    $created = Invoke-Native 'schtasks.exe' @('/create', '/tn', $TaskName, '/tr', $commandLine.Replace('"', '\"'), '/sc', 'once', '/st', '00:00', '/f')
    if ($created.ExitCode -ne 0) { throw "schtasks /create failed: $($created.Lines -join ' ')" }
    $started = Invoke-Native 'schtasks.exe' @('/run', '/tn', $TaskName)
    if ($started.ExitCode -ne 0) {
        Invoke-Native 'schtasks.exe' @('/delete', '/tn', $TaskName, '/f') | Out-Null
        throw "schtasks /run failed: $($started.Lines -join ' ')"
    }
    return 0
}

function Find-CommandProcessId {
    param([string]$CommandPath)
    # The launched cmd.exe carries the command file path on its command line, which identifies it without a stored pid.
    $escaped = $CommandPath.Replace('\', '\\').Replace("'", "''")
    $processes = @(Get-WmiObject -Class Win32_Process -Filter "Name = 'cmd.exe' AND CommandLine LIKE '%$escaped%'")
    foreach ($process in $processes) { return [int]$process.ProcessId }
    return 0
}

function Test-ProcessAlive {
    param([int]$ProcessId)
    if ($ProcessId -le 0) { return $true }
    try {
        Get-Process -Id $ProcessId -ErrorAction Stop | Out-Null
        return $true
    } catch {
        return $false
    }
}

function Stop-CommandTree {
    param([int]$ProcessId, [string]$TaskName)
    if ($TaskName) { Invoke-Native 'schtasks.exe' @('/end', '/tn', $TaskName) | Out-Null }
    if ($ProcessId -gt 0) { Invoke-Native 'taskkill.exe' @('/T', '/F', '/PID', "$ProcessId") | Out-Null }
}

function Read-Output {
    param([string]$Path, [int]$Tail)
    if (-not (Test-Path -LiteralPath $Path)) { return @() }
    # The command wrote through the console code page, so the file is read the same way.
    $lines = @(Get-Content -LiteralPath $Path -Encoding Default)
    if ($Tail -gt 0 -and $lines.Count -gt $Tail) { return @($lines[($lines.Count - $Tail)..($lines.Count - 1)]) }
    return $lines
}

function Invoke-HostRun {
    param([string]$CommandLine, [string]$Directory, [int]$Timeout, [string]$Method, [string[]]$Assignments, [string]$RunLabel, [int]$Tail, [switch]$Job)
    if ([string]::IsNullOrWhiteSpace($CommandLine)) { throw 'Give the command to run with -Command.' }
    if ([string]::IsNullOrWhiteSpace($Directory)) { $Directory = (Get-Location).Path }
    if (-not (Test-Path -LiteralPath $Directory -PathType Container)) { throw "Working directory not found: $Directory" }
    $Directory = (Resolve-Path -LiteralPath $Directory).Path

    $folder = New-RunFolder -RunLabel $RunLabel
    $commandPath = Write-CommandFile -Folder $folder -Directory $Directory -CommandLine $CommandLine -Assignments $Assignments
    $outputPath = Join-Path $folder 'output.txt'
    $exitPath = Join-Path $folder 'exit.txt'
    $taskName = ''
    if ($Method -eq 'task') { $taskName = 'minecraft-1.12.2-mod-agent-host-run-' + (Split-Path -Leaf $folder) }

    Write-Note ('command   ' + $CommandLine)
    Write-Note ('directory ' + $Directory)
    Write-Note ('run folder ' + $folder)
    $mark = ''
    $what = 'host-run ' + $CommandLine
    $quietRoot = Get-QuietRoot
    if ($Job) {
        try {
            # Work below a job or a measurement never waits: it would wait for its own parent.
            if ([Environment]::GetEnvironmentVariable($InsideName)) { $mark = New-JobMark -Root $quietRoot -ProcessId $PID -What $what }
            else { $mark = Enter-Job -Root $quietRoot -What $what }
        }
        catch { Write-Note ('quiet time is not available, starting without it: ' + $_.Exception.Message) }
    }
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $processId = Start-DetachedCommand -CommandPath $commandPath -Directory $Directory -Method $Method -TaskName $taskName
    $pidNote = ''
    if ($processId -gt 0) { $pidNote = ' (pid ' + $processId + ')' }
    Write-Note ('launcher  ' + $Method + $pidNote)

    $exitCode = $null
    $lostSince = $null
    $markedId = 0
    $nextLook = 5
    $toldWay = ''
    while ($true) {
        if ($mark -and $watch.Elapsed.TotalSeconds -ge $nextLook -and -not [Environment]::GetEnvironmentVariable($InsideName)) {
            $nextLook = $watch.Elapsed.TotalSeconds + 5
            # Only a message, so no failure here may end the watch over the command.
            try { $wanted = Get-QuietRequest -Root $quietRoot } catch { $wanted = $null }
            if ($null -ne $wanted -and -not $wanted.started -and $toldWay -ne "$($wanted.pid) $($wanted.born)") {
                $toldWay = "$($wanted.pid) $($wanted.born)"
                Write-Host ('host-run: this job is in the way: ' + $wanted.checkout + ' waits for its end to measure (' + $wanted.reason + '). Close a game or server that nobody uses')
            }
        }
        if ($mark -and $processId -gt 0 -and $markedId -eq 0) {
            # From here the mark names the command itself, so it stays right when this waiting script is stopped.
            $markedId = $processId
            try { $own = $mark; $mark = New-JobMark -Root $quietRoot -ProcessId $processId -What $what; Remove-JobMark -Path $own } catch { $mark = $own }
        }
        if (Test-Path -LiteralPath $exitPath) {
            $text = ([IO.File]::ReadAllText($exitPath)).Trim()
            if ($text -match '^-?\d+$') { $exitCode = [int]$text; break }
        }
        if ($watch.Elapsed.TotalSeconds -ge $Timeout) {
            if ($processId -le 0) { $processId = Find-CommandProcessId -CommandPath $commandPath }
            Stop-CommandTree -ProcessId $processId -TaskName $taskName
            $exitCode = $ExitTimeout
            Write-Note ('timeout after ' + $Timeout + ' s; the command tree was stopped')
            break
        }
        if ($processId -le 0 -and $watch.Elapsed.TotalSeconds -ge 5) { $processId = Find-CommandProcessId -CommandPath $commandPath }
        if ($processId -gt 0 -and -not (Test-ProcessAlive -ProcessId $processId)) {
            # Give the exit file a moment to appear after the process ends.
            if ($null -eq $lostSince) { $lostSince = $watch.Elapsed }
            elseif (($watch.Elapsed - $lostSince).TotalSeconds -ge 3) {
                $exitCode = $ExitLost
                Write-Note 'the launched process ended without writing an exit code'
                break
            }
        }
        Start-Sleep -Milliseconds 500
    }
    $watch.Stop()
    Remove-JobMark -Path $mark
    if ($taskName) { Invoke-Native 'schtasks.exe' @('/delete', '/tn', $taskName, '/f') | Out-Null }

    $output = @(Read-Output -Path $outputPath -Tail $Tail)
    if (-not $Quiet) {
        if ($Tail -gt 0) { Write-Note ('last ' + $output.Count + ' output lines') }
        foreach ($line in $output) { Write-Output $line }
    }
    Write-Output ('host-run: exit ' + $exitCode + ' after ' + [int][Math]::Ceiling($watch.Elapsed.TotalSeconds) + ' s; output ' + $outputPath)
    # The result travels through a script variable so that the printed lines above stay in the output stream.
    $script:ResultCode = [int]$exitCode
}

switch ($Action) {
    'probe' {
        $probeDirectory = $WorkingDirectory
        if ([string]::IsNullOrWhiteSpace($probeDirectory)) { $probeDirectory = (Get-Location).Path }
        Invoke-HostRun -CommandLine 'cmd.exe /d /c echo host-run probe ok' -Directory $probeDirectory -Timeout ([Math]::Min($TimeoutSeconds, 120)) -Method $Launcher -Assignments @() -RunLabel 'probe' -Tail 0
        if ($script:ResultCode -eq 0) { Write-Output ('host-run: probe OK, launcher ' + $Launcher + ' starts commands outside this process tree') }
        else { Write-Output ('host-run: probe FAILED with exit ' + $script:ResultCode + ' for launcher ' + $Launcher) }
        exit $script:ResultCode
    }
    default {
        Invoke-HostRun -CommandLine $Command -Directory $WorkingDirectory -Timeout $TimeoutSeconds -Method $Launcher -Assignments $Set -RunLabel $Label -Tail $TailLines -Job
        exit $script:ResultCode
    }
}
