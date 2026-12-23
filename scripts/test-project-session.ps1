$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) ('session-test-' + [guid]::NewGuid().ToString('N'))
$worker = [PowerShell]::Create()
$ready = [Threading.ManualResetEventSlim]::new()
$release = [Threading.ManualResetEventSlim]::new()
try {
    foreach ($name in 'one', 'two') {
        $project = Join-Path $root $name
        [void][IO.Directory]::CreateDirectory("$project/workspace/runtime/profile")
        [void][IO.Directory]::CreateDirectory("$project/scripts")
        Copy-Item -LiteralPath "$PSScriptRoot/invoke-project-session.ps1" -Destination "$project/scripts"
    }
    $first = "$root/one/scripts/invoke-project-session.ps1"
    $second = "$root/two/scripts/invoke-project-session.ps1"
    $runtime = (Get-Item "$root/one/workspace/runtime/profile").FullName
    $command = ''
    function Get-CimInstance { [pscustomobject]@{ CommandLine = $command; ProcessId = 123 } }
    function Assert-SessionBlocked($reason) {
        try { & $first -Session { throw 'Unexpected launch' } }
        catch {
            if ($_.Exception.Message -notlike "*$reason*") { throw }
            return
        }
        throw 'Missing refusal'
    }
    [void]$worker.AddScript({
        param($guard, $started, $finish)
        function Get-CimInstance {}
        & $guard -Session { $started.Set(); [void]$finish.Wait(15000) }
    }).AddArgument($first).AddArgument($ready).AddArgument($release)
    $job = $worker.BeginInvoke()
    if (!$ready.Wait(5000)) { throw 'First session never acquired the reservation' }
    Assert-SessionBlocked 'Cannot reserve'
    if ((& $second -Session { 'ok' }) -ne 'ok') { throw 'Other project was blocked' }
    $release.Set()
    [void]$worker.EndInvoke($job)
    if ($worker.HadErrors) { throw $worker.Streams.Error[0] }
    foreach ($argsName in 'client.args','server.args','client-session.args','launch.args') {
        $command = "javaw.exe @`"$runtime/$argsName`""
        Assert-SessionBlocked 'Java PID 123'
        if ((& $second -Session { 'ok' }) -ne 'ok') { throw 'Foreign Java blocked this project' }
    }
    $command = ''
    try { & $first -Session { throw 'Simulated failure' } }
    catch { if ($_.Exception.Message -ne 'Simulated failure') { throw } }
    if ((& $first -Session { 'ok' }) -ne 'ok') { throw 'Reservation leaked' }
    [IO.File]::WriteAllText("$runtime/active.lock", 'existing owner')
    Assert-SessionBlocked 'runtime owner'
    if ((Get-Content "$runtime/active.lock") -ne 'existing owner') { throw 'Existing lock changed' }
    'Project session checks passed'
} finally {
    $release.Set()
    $worker.Dispose()
    $ready.Dispose()
    $release.Dispose()
    if ((Test-Path -LiteralPath $root) -and
        (Get-Item -LiteralPath $root).FullName -eq [IO.Path]::GetFullPath($root) -and
        (Split-Path $root -Leaf) -match '^session-test-[0-9a-f]{32}$') {
        Remove-Item -LiteralPath $root -Recurse -Force
    }
}
