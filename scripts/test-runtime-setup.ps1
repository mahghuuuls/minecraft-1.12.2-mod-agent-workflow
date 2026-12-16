# Run against templates and temporary legacy settings. No cache, pack or game required.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$resolver = Join-Path $PSScriptRoot 'resolve-test-runtime.ps1'
function Assert-RuntimeSetting($Condition, $Message) {
    if (!$Condition) { throw $Message }
}
foreach ($file in 'setup/template-defaults.properties','setup/project.properties.example') {
    $path = Join-Path $root $file
    $choice = & $resolver -Properties $path
    Assert-RuntimeSetting ($choice.Route -eq 'isolated' -and !$choice.UnusedInstanceFields -and
        $choice.Manager -eq 'off' -and !$choice.CacheRoot -and $choice.Acquisition -eq 'offline') $file
    $lines = Get-Content -LiteralPath $path -Encoding UTF8
    foreach ($line in 'test_runtime_route=isolated','test_instance_template=','test_instance_path=',
                     'dependency_manager=off','dependency_cache_root=','dependency_acquisition=offline') {
        Assert-RuntimeSetting ($line -cin $lines) "$file missing $line"
    }
    Write-Output "Fresh isolated settings passed in $file"
}
$temp = [System.IO.Path]::GetTempFileName()
try {
    function Resolve-Fixture([string[]]$Lines,[string]$Route) {
        Set-Content -LiteralPath $temp -Value $Lines -Encoding UTF8
        $before = [Convert]::ToBase64String([IO.File]::ReadAllBytes($temp))
        $options = @{}
        if ($Route) { $options.ApprovedRoute = $Route }
        try { & $resolver -Properties $temp @options }
        finally {
            $after = [Convert]::ToBase64String([IO.File]::ReadAllBytes($temp))
            Assert-RuntimeSetting ($after -ceq $before) 'Input changed'
        }
    }
    $instance = Join-Path $root 'absent launcher'
    $cache = Join-Path (Split-Path -Parent $root) 'uncreated public store'
    $legacy = @("test_instance_path=$instance",'test_instance_template=selected-pack')
    $existing = Resolve-Fixture $legacy 'shared-launcher'
    Assert-RuntimeSetting ($existing.InstancePath -eq $instance -and $existing.InstanceTemplate -eq 'selected-pack' -and
        $existing.Manager -eq 'off' -and $existing.Route -eq 'shared-launcher') 'Lost legacy selection'
    $sharedLauncher = Resolve-Fixture ($legacy + 'test_runtime_route=shared-launcher')
    Assert-RuntimeSetting ($sharedLauncher.InstancePath -eq $instance -and
        $sharedLauncher.InstanceTemplate -eq 'selected-pack') 'Explicit launcher selection changed'
    $direct = Resolve-Fixture $legacy 'isolated'
    Assert-RuntimeSetting ($direct.UnusedInstanceFields -and !$direct.InstancePath -and
        !$direct.InstanceTemplate -and $direct.Manager -eq 'off') 'An unused instance leaked into direct preparation'
    $waived = Resolve-Fixture @('test_runtime_route=waived')
    Assert-RuntimeSetting ($waived.Route -eq 'waived' -and !$waived.InstancePath) 'Lost waiver'
    $local = Resolve-Fixture @('test_runtime_route=isolated','dependency_manager=local')
    Assert-RuntimeSetting ($local.Manager -eq 'local' -and !$local.CacheRoot -and
        $local.Acquisition -eq 'offline') 'Opt-out did not stay private'
    $shared = @('test_runtime_route=isolated','dependency_manager=shared',"dependency_cache_root=$cache")
    $choice = Resolve-Fixture $shared
    Assert-RuntimeSetting ($choice.Manager -eq 'shared' -and $choice.CacheRoot -eq $cache -and
        $choice.Acquisition -eq 'offline') 'Sharing changed download policy'
    $online = Resolve-Fixture ($shared + 'dependency_acquisition=approved-public')
    Assert-RuntimeSetting ($online.Acquisition -eq 'approved-public') 'Lost scoped acquisition preference'
    $absolute = 'Shared mode needs an explicit absolute local cache directory'
    $isolated = 'Manager requires an isolated profile'
    foreach ($bad in @(
        @{Lines=$legacy; Error='Resolve the existing route from Project Setup before use'},
        @{Lines=($legacy + 'test_runtime_route=isolated'); Route='shared-launcher'; Error='Route conflicts with approved setup'},
        @{Lines=@('test_runtime_route=shared-launcher'); Error='Confirm the selected launcher path in Project Setup'},
        @{Lines=@('test_runtime_route=isolated','dependency_manager=shared'); Error=$absolute},
        @{Lines=@('test_runtime_route=isolated','dependency_cache_root=unapproved'); Error='Unexpected cache root outside shared mode'},
        @{Lines=@('test_runtime_route=isolated','dependency_manager=shared','dependency_cache_root=../bad'); Error=$absolute},
        @{Lines=@('test_runtime_route=waived','dependency_manager=local'); Error=$isolated},
        @{Lines=($legacy + 'test_runtime_route=shared-launcher' + 'dependency_manager=local'); Error=$isolated},
        @{Lines=@('test_runtime_route=isolated','dependency_acquisition=approved-public'); Error='Online policy needs managed preparation'},
        @{Lines=@('test_runtime_route=isolated','dependency_manager=unknown'); Error='Unknown dependency manager choice'},
        @{Lines=@('test_runtime_route=isolated','test_runtime_route=waived'); Error='Expected one key=value entry for test_runtime_route'}
    )) {
        $caught = $null
        try { Resolve-Fixture -Lines $bad.Lines -Route $bad.Route | Out-Null }
        catch { $caught = $_.Exception.Message }
        Assert-RuntimeSetting ($caught -ceq $bad.Error) "Expected '$($bad.Error)' but got '$caught' for $($bad.Lines)"
    }
    Write-Output 'Legacy route, waiver, local, shared, acquisition and conflict checks passed'
} finally {
    Remove-Item -LiteralPath $temp -Force
}
