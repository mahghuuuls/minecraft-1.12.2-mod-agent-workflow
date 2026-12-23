# Reserve the checkout for one synchronous game session, including its shutdown.
[CmdletBinding()]
param([Parameter(Mandatory)][scriptblock]$Session)

$ErrorActionPreference = 'Stop'
$workspace = (Get-Item -LiteralPath (Join-Path $PSScriptRoot '../workspace')).FullName
$path = Join-Path $workspace '.game-session.lock'
try {
    # The open handle owns the reservation. Never unlink it between contenders.
    $reservation = [IO.File]::Open($path, 'OpenOrCreate', 'ReadWrite', 'None')
} catch [IO.IOException] {
    throw "Cannot reserve this project's game session. Check the running queue and retry after shutdown. $($_.Exception.Message)"
}
try {
    $runtime = Join-Path $workspace 'runtime'
    if (Test-Path -LiteralPath $runtime) {
        foreach ($profile in Get-ChildItem -LiteralPath $runtime -Directory -Force) {
            $lock = Join-Path $profile.FullName 'active.lock'
            if (Test-Path -LiteralPath $lock) {
                throw "Inspect the runtime owner and shutdown evidence before retrying: $lock"
            }
        }
    }

    # Cleanroom may expose only @<absolute runtime path>/client-session.args.
    # Match this workspace's runtime paths, never a Java name or args basename alone.
    $prefix = $runtime.Replace('\', '/') + '/'
    $java = Get-CimInstance Win32_Process -Filter "Name='java.exe' OR Name='javaw.exe'" -ErrorAction Stop
    foreach ($process in $java) {
        $line = ([string]$process.CommandLine).Replace('\', '/')
        if ($line.IndexOf($prefix, [StringComparison]::OrdinalIgnoreCase) -ge 0) {
            throw "Java PID $($process.ProcessId) references this project's runtime. Verify shutdown before retrying."
        }
    }
    & $Session
} finally {
    $reservation.Dispose()
}
