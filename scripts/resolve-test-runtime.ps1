# Inspect only the six simple settings documented in Stage 0. No probes or writes.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Properties,
    [ValidateSet('isolated','shared-launcher','waived')][string]$ApprovedRoute
)
$ErrorActionPreference = 'Stop'
$values = @{}
$keys = 'test_runtime_route','test_instance_template','test_instance_path',
        'dependency_manager','dependency_cache_root','dependency_acquisition'
foreach ($line in (Get-Content -LiteralPath $Properties -Encoding UTF8)) {
    if ($line -notmatch '^\s*([a-z_]+)\b(.*)$') { continue }
    $key, $tail = $Matches[1], $Matches[2]
    if ($key -notin $keys) { continue }
    if ($values.ContainsKey($key) -or $tail -notmatch '^\s*=(.*)$') {
        throw "Expected one key=value entry for $key"
    }
    $values[$key] = $Matches[1].Trim()
}
$route = $values.test_runtime_route
if ($ApprovedRoute) {
    if ($route -and $route -ne $ApprovedRoute) { throw 'Route conflicts with approved setup' }
    $route = $ApprovedRoute
}
if (!$route) { throw 'Resolve the existing route from Project Setup before use' }
if ($route -cnotin 'isolated','shared-launcher','waived') { throw 'Unknown runtime route' }

$mode = $values.dependency_manager
if (!$mode) { $mode = 'off' }
$acquisition = $values.dependency_acquisition
if (!$acquisition) { $acquisition = 'offline' }
if ($mode -cnotin 'off','local','shared') { throw 'Unknown dependency manager choice' }
if ($acquisition -cnotin 'offline','approved-public') { throw 'Unknown acquisition choice' }
if ($route -ne 'isolated' -and $mode -ne 'off') { throw 'Manager requires an isolated profile' }
if ($mode -eq 'off' -and $acquisition -ne 'offline') { throw 'Online policy needs managed preparation' }
$cache = $values.dependency_cache_root
if ($mode -eq 'shared') {
    if ($cache -notmatch '^[a-z]:[\\/][^\\/]' -or $cache -match '(^|[\\/])\.\.?([\\/]|$)') {
        throw 'Shared mode needs an explicit absolute local cache directory'
    }
} elseif ($cache) { throw 'Unexpected cache root outside shared mode' }
if ($route -eq 'shared-launcher' -and !$values.test_instance_path) {
    throw 'Confirm the selected launcher path in Project Setup'
}
# A template left over from an older example must never select or open an instance.
[pscustomobject]@{
    Route = $route
    Manager = $mode
    Acquisition = $acquisition
    CacheRoot = $cache
    InstancePath = $(if ($route -eq 'shared-launcher') { $values.test_instance_path })
    InstanceTemplate = $(if ($route -eq 'shared-launcher') { $values.test_instance_template })
    UnusedInstanceFields = ($route -ne 'shared-launcher' -and
        [bool]($values.test_instance_path -or $values.test_instance_template))
}
