[CmdletBinding()]
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [ValidateSet('capture', 'verify', 'inspect')]
    [string]$Action,

    [string]$Spec,

    [string]$Manifest,
    [string]$RequiredIssue
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

# Windows PowerShell does not always autoload standard modules when the tool
# is launched through the batch wrapper. Load both dependencies explicitly.
# Utility provides JSON and hashing commands; Management provides filesystem,
# location, and object-construction commands used throughout the tool.
Import-Module ([IO.Path]::Combine($PSHOME, 'Modules/Microsoft.PowerShell.Utility/Microsoft.PowerShell.Utility.psd1')) -ErrorAction Stop
Import-Module ([IO.Path]::Combine($PSHOME, 'Modules/Microsoft.PowerShell.Management/Microsoft.PowerShell.Management.psd1')) -ErrorAction Stop
$Utf8NoBom = New-Object Text.UTF8Encoding($false)

function Get-OptionalProperty {
    param($Object, [string]$Name, $DefaultValue)

    if ($null -eq $Object) { return $DefaultValue }
    $property = $Object.PSObject.Properties[$Name]
    if ($null -eq $property -or $null -eq $property.Value) { return $DefaultValue }
    return $property.Value
}

function Get-OptionalBoolean {
    param($Object, [string]$Name, [bool]$DefaultValue)

    $value = Get-OptionalProperty $Object $Name $DefaultValue
    if ($value -isnot [bool]) { throw "Specification property '$Name' must be true or false." }
    return [bool]$value
}

function Resolve-ConfiguredPath {
    param([string]$BaseDirectory, [string]$ConfiguredPath)

    if ([string]::IsNullOrWhiteSpace($ConfiguredPath)) {
        throw 'A configured path is empty.'
    }

    if ([IO.Path]::IsPathRooted($ConfiguredPath)) {
        return [IO.Path]::GetFullPath($ConfiguredPath)
    }
    return [IO.Path]::GetFullPath((Join-Path $BaseDirectory $ConfiguredPath))
}

function Convert-ToPortablePath {
    param([string]$Path)
    return $Path.Replace('\', '/')
}

function Assert-SafeRelativePath {
    param([string]$Path, [string]$Label)

    if ([string]::IsNullOrWhiteSpace($Path) -or [IO.Path]::IsPathRooted($Path)) {
        throw "$Label must be a non-empty relative path."
    }

    $segments = $Path.Replace('\', '/').Split('/')
    foreach ($segment in $segments) {
        if ([string]::IsNullOrWhiteSpace($segment) -or $segment -eq '.' -or $segment -eq '..') {
            throw "$Label contains an unsafe path segment: '$Path'."
        }
        if ($segment.IndexOfAny([IO.Path]::GetInvalidFileNameChars()) -ge 0) {
            throw "$Label contains an invalid filename segment: '$Path'."
        }
    }
}

function Assert-SafeIdentifier {
    param([string]$Value, [string]$Label)
    if ([string]::IsNullOrWhiteSpace($Value) -or $Value -notmatch '^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$') {
        throw "$Label must use 1..128 letters, digits, periods, underscores, or hyphens and must start with a letter or digit."
    }
}

function Test-PathInside {
    param([string]$Candidate, [string]$Parent)
    $parentPrefix = [IO.Path]::GetFullPath($Parent).TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    $candidateFull = [IO.Path]::GetFullPath($Candidate).TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
    return $candidateFull.StartsWith($parentPrefix, [StringComparison]::OrdinalIgnoreCase)
}

function Invoke-Git {
    param([string]$Repository, [string[]]$Arguments)

    Push-Location $Repository
    try {
        $previousErrorActionPreference = $ErrorActionPreference
        try {
            $ErrorActionPreference = 'Continue'
            $output = @(& git @Arguments 2>$null)
            $exitCode = $LASTEXITCODE
        }
        finally {
            $ErrorActionPreference = $previousErrorActionPreference
        }
        if ($exitCode -ne 0) {
            throw "Git command failed in ${Repository}: git $($Arguments -join ' ')"
        }
        return @($output | ForEach-Object { [string]$_ })
    }
    finally {
        Pop-Location
    }
}

function Assert-GitObjectId {
    param([string]$Value, [string]$Label)

    if ([string]::IsNullOrWhiteSpace($Value) -or $Value -notmatch '^(?:[0-9A-Fa-f]{40}|[0-9A-Fa-f]{64})$') {
        throw "$Label must be one complete 40- or 64-character hexadecimal Git object ID."
    }
}

function Get-GitObjectId {
    param([string]$Repository, [string[]]$Arguments, [string]$Label)

    $lines = @(Invoke-Git $Repository $Arguments)
    if ($lines.Count -ne 1) {
        throw "$Label must resolve to exactly one Git object ID, but Git returned $($lines.Count) lines."
    }
    $value = $lines[0].Trim()
    Assert-GitObjectId $value $Label
    return $value.ToLowerInvariant()
}

function Get-FileIdentity {
    param([string]$Path)

    # Direct .NET calls: Get-Item and Get-FileHash cost several times more for a small file.
    $item = New-Object IO.FileInfo $Path
    $stream = [IO.File]::OpenRead($Path)
    try {
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-', '') } finally { $sha.Dispose() }
    }
    finally { $stream.Dispose() }
    return [ordered]@{
        bytes = [int64]$item.Length
        sha256 = $hash
        modifiedUtc = $item.LastWriteTimeUtc.ToString('o')
    }
}

function Get-JUnitAttribute {
    param($Node, [string]$Name)
    if ($null -eq $Node.Attributes[$Name]) { return [int64]0 }
    $value = [int64]0
    if (-not [int64]::TryParse($Node.Attributes[$Name].Value, [ref]$value)) {
        throw "JUnit attribute '$Name' is not an integer in $($Node.OwnerDocument.BaseURI)."
    }
    return $value
}

function Get-JUnitTotals {
    param([string[]]$Paths)

    [int64]$suiteCount = 0
    [int64]$testCount = 0
    [int64]$failureCount = 0
    [int64]$errorCount = 0
    [int64]$skippedCount = 0

    foreach ($path in $Paths) {
        [xml]$document = [IO.File]::ReadAllText($path)
        $root = $document.DocumentElement
        if ($null -eq $root -or ($root.LocalName -ne 'testsuite' -and $root.LocalName -ne 'testsuites')) {
            throw "JUnit report does not have a testsuite or testsuites root: $path"
        }

        $suiteNodes = @($document.SelectNodes('//testsuite'))
        $suiteCount += $suiteNodes.Count

        if ($root.LocalName -eq 'testsuites' -and $null -ne $root.Attributes['tests']) {
            $testCount += Get-JUnitAttribute $root 'tests'
            $failureCount += Get-JUnitAttribute $root 'failures'
            $errorCount += Get-JUnitAttribute $root 'errors'
            $skippedCount += Get-JUnitAttribute $root 'skipped'
        }
        elseif ($root.LocalName -eq 'testsuite') {
            $testCount += Get-JUnitAttribute $root 'tests'
            $failureCount += Get-JUnitAttribute $root 'failures'
            $errorCount += Get-JUnitAttribute $root 'errors'
            $skippedCount += Get-JUnitAttribute $root 'skipped'
        }
        else {
            foreach ($suite in $suiteNodes) {
                $testCount += Get-JUnitAttribute $suite 'tests'
                $failureCount += Get-JUnitAttribute $suite 'failures'
                $errorCount += Get-JUnitAttribute $suite 'errors'
                $skippedCount += Get-JUnitAttribute $suite 'skipped'
            }
        }
    }

    return [ordered]@{
        suites = $suiteCount
        tests = $testCount
        failures = $failureCount
        errors = $errorCount
        skipped = $skippedCount
    }
}

function Get-JarInspection {
    param([string]$Path, [string[]]$ForbiddenPrefixes)

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [IO.Compression.ZipFile]::OpenRead($Path)
    try {
        $entryNames = @($archive.Entries | ForEach-Object { $_.FullName.Replace('\', '/') })
        $fileEntryNames = @($entryNames | Where-Object { -not $_.EndsWith('/', [StringComparison]::Ordinal) })
        $classNames = @($fileEntryNames | Where-Object { $_.EndsWith('.class', [StringComparison]::OrdinalIgnoreCase) })
        $normalizedPrefixes = @($ForbiddenPrefixes | ForEach-Object { $_.Replace('\', '/').TrimStart('/').TrimEnd('/') + '/' })
        $forbiddenMatches = [System.Collections.Generic.List[string]]::new()
        foreach ($entryName in $entryNames) {
            foreach ($prefix in $normalizedPrefixes) {
                if ($entryName.StartsWith($prefix, [StringComparison]::Ordinal)) {
                    $forbiddenMatches.Add($entryName)
                    break
                }
            }
        }

        return [ordered]@{
            entries = $entryNames.Count
            classes = $classNames.Count
            resources = $fileEntryNames.Count - $classNames.Count
            forbiddenPrefixes = @($normalizedPrefixes)
            forbiddenMatches = @($forbiddenMatches | Sort-Object)
        }
    }
    finally {
        $archive.Dispose()
    }
}

function Add-RetainedFile {
    param(
        [string]$SourcePath,
        [string]$SourceDisplay,
        [string]$Destination,
        [string]$Role,
        [string]$TemporaryDirectory,
        [System.Collections.Generic.HashSet[string]]$Destinations,
        [System.Collections.Generic.List[object]]$ManifestFiles
    )

    Assert-SafeRelativePath $Destination 'Retained destination'
    $portableDestination = Convert-ToPortablePath $Destination
    if (-not $Destinations.Add($portableDestination)) {
        throw "More than one retained file uses destination '$portableDestination'."
    }
    if (-not [IO.File]::Exists($SourcePath)) {
        throw "Source file not found: $SourcePath"
    }

    $retainedPath = Join-Path $TemporaryDirectory $Destination
    $parent = [IO.Path]::GetDirectoryName($retainedPath)
    if (-not [IO.Directory]::Exists($parent)) {
        [IO.Directory]::CreateDirectory($parent) | Out-Null
    }
    [IO.File]::Copy($SourcePath, $retainedPath, $false)

    $identity = Get-FileIdentity $retainedPath
    $ManifestFiles.Add([ordered]@{
        sourcePath = Convert-ToPortablePath $SourceDisplay
        retainedPath = $portableDestination
        role = $Role
        bytes = $identity.bytes
        sha256 = $identity.sha256
        modifiedUtc = $identity.modifiedUtc
    })
    return $retainedPath
}

function Add-GeneratedFileRecord {
    param(
        [string]$Path,
        [string]$Destination,
        [string]$Role,
        [System.Collections.Generic.HashSet[string]]$Destinations,
        [System.Collections.Generic.List[object]]$ManifestFiles
    )

    $portableDestination = Convert-ToPortablePath $Destination
    if (-not $Destinations.Add($portableDestination)) {
        throw "More than one retained file uses destination '$portableDestination'."
    }
    $identity = Get-FileIdentity $Path
    $ManifestFiles.Add([ordered]@{
        sourcePath = '(generated)'
        retainedPath = $portableDestination
        role = $Role
        bytes = $identity.bytes
        sha256 = $identity.sha256
        modifiedUtc = $identity.modifiedUtc
    })
}

function Write-Utf8File {
    param([string]$Path, [string]$Content)
    [IO.File]::WriteAllText($Path, $Content, $Utf8NoBom)
}

function New-SummaryText {
    param($Checkpoint, $CapturedAt, $Source, $Tests, $Files, $Jars, $Runtimes)

    $lines = [System.Collections.Generic.List[string]]::new()
    $lines.Add("# Evidence Pack: $Checkpoint")
    $lines.Add('')
    $lines.Add("- Captured UTC: $CapturedAt")
    $lines.Add("- Source commit: $($Source.commit)")
    $lines.Add("- Source tree: $($Source.tree)")
    $lines.Add("- Branch: $($Source.branch)")
    $lines.Add("- Worktree clean: $($Source.worktreeClean)")
    if ($Runtimes.Count -gt 0) {
        $lines.Add("- Declared runtime sources: $($Runtimes.Count), listed below")
    } else {
        $lines.Add('- Declared runtime sources: none; every retained runtime output is declared to come from the source commit and tree above')
    }
    $lines.Add("- JUnit suites/tests: $($Tests.suites) / $($Tests.tests)")
    $lines.Add("- JUnit failures/errors/skipped: $($Tests.failures) / $($Tests.errors) / $($Tests.skipped)")
    $lines.Add("- Captured input files: $($Files.Count)")
    $lines.Add('')
    $lines.Add('## Retained Inputs')
    $lines.Add('')
    $lines.Add('| Role | Retained Path | Bytes | SHA-256 |')
    $lines.Add('| --- | --- | ---: | --- |')
    foreach ($file in $Files) {
        $lines.Add("| $($file.role) | ``$($file.retainedPath)`` | $($file.bytes) | ``$($file.sha256)`` |")
    }

    if ($Runtimes.Count -gt 0) {
        $lines.Add('')
        $lines.Add('## Declared Runtime Sources')
        $lines.Add('')
        $lines.Add('Declared by the specification and recorded as declared; the tool does not verify which tree a runtime output came from.')
        $lines.Add('')
        $lines.Add('| Label | Commit | Tree clean | Same as capture | Note |')
        $lines.Add('| --- | --- | --- | --- | --- |')
        foreach ($runtime in $Runtimes) {
            $note = ([string]$runtime.note).Replace('|', '\|')
            $lines.Add("| $($runtime.label) | ``$($runtime.commit)`` | $($runtime.worktreeClean) | $($runtime.sameAsCapture) | $note |")
        }
    }

    if ($Jars.Count -gt 0) {
        $lines.Add('')
        $lines.Add('## JAR Inspection')
        $lines.Add('')
        $lines.Add('| Retained Path | Entries | Classes | Resources | Forbidden Matches |')
        $lines.Add('| --- | ---: | ---: | ---: | ---: |')
        foreach ($jar in $Jars) {
            $lines.Add("| ``$($jar.retainedPath)`` | $($jar.entries) | $($jar.classes) | $($jar.resources) | $($jar.forbiddenMatches.Count) |")
        }
    }

    $lines.Add('')
    $lines.Add('This summary records mechanical identities only. It does not assign evidence labels or decide requirement satisfaction.')
    return ($lines -join "`r`n") + "`r`n"
}

function Remove-TemporaryPack {
    param([string]$TemporaryDirectory, [string]$ExpectedParent)

    if (-not [IO.Directory]::Exists($TemporaryDirectory)) { return }
    $resolvedTemporary = [IO.Path]::GetFullPath($TemporaryDirectory)
    $resolvedParent = [IO.Path]::GetFullPath($ExpectedParent)
    if ([IO.Path]::GetDirectoryName($resolvedTemporary) -ne $resolvedParent -or [IO.Path]::GetFileName($resolvedTemporary) -notmatch '\.tmp-[0-9a-f]{32}$') {
        throw "Refusing to remove unexpected temporary directory: $resolvedTemporary"
    }
    [IO.Directory]::Delete($resolvedTemporary, $true)
}

function Get-RuntimeRecords {
    param([string]$BaseDirectory, [string]$Name)

    # Check every directory before descending. A junction must never expand the selection.
    $root = $BaseDirectory
    foreach ($part in @('workspace', 'runtime', $Name)) {
        $root = Join-Path $root $part
        $item = Get-Item -LiteralPath $root -Force
        if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Expected a plain runtime directory: $root"
        }
    }
    foreach ($marker in @('active.lock', 'preparing.json')) {
        if (Test-Path -LiteralPath (Join-Path $root $marker)) { throw "Runtime '$Name' has $marker." }
    }
    foreach ($record in @('runtime.json', 'profile.json', 'evidence')) {
        $item = Get-Item -LiteralPath (Join-Path $root $record) -Force
        if ($item.PSIsContainer -ne ($record -eq 'evidence') -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw "Invalid or linked runtime record: $($item.FullName)"
        }
    }
    $metadata = [IO.File]::ReadAllText((Join-Path $root 'runtime.json')) | ConvertFrom-Json
    if ($metadata.schema -ne 1 -or $metadata.minecraft -ne '1.12.2' -or
        -not [IO.Path]::IsPathRooted($metadata.root) -or [IO.Path]::GetFullPath($metadata.root) -ne $root) {
        throw "Runtime identity mismatch for '$Name'."
    }
    $paths = [System.Collections.Generic.List[string]]::new()
    $paths.Add('runtime.json')
    $paths.Add('profile.json')
    $pending = [System.Collections.Generic.Stack[string]]::new()
    $pending.Push((Join-Path $root 'evidence'))
    while ($pending.Count) {
        foreach ($entry in Get-ChildItem -LiteralPath ($pending.Pop()) -Force) {
            if ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "Linked runtime evidence: $($entry.FullName)"
            }
            if ($entry.PSIsContainer) { $pending.Push($entry.FullName) }
            else { $paths.Add((Convert-ToPortablePath $entry.FullName.Substring($root.Length + 1))) }
        }
    }
    if ($paths.Count -eq 2) { throw "No session evidence for '$Name'." }
    foreach ($relative in ($paths | Sort-Object)) {
        [pscustomobject]@{
            path = "workspace/runtime/$Name/$relative"
            destination = "runtime/$Name/$relative"
            role = 'runtime-record'
        }
    }
}

function Invoke-Capture {
    param([string]$SpecPath)

    if ([string]::IsNullOrWhiteSpace($SpecPath)) { throw 'capture requires -Spec <path>.' }
    $resolvedSpec = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($SpecPath))
    if (-not [IO.File]::Exists($resolvedSpec)) { throw "Specification not found: $resolvedSpec" }

    $specification = [IO.File]::ReadAllText($resolvedSpec) | ConvertFrom-Json
    if ((Get-OptionalProperty $specification 'schemaVersion' 0) -ne 1) { throw 'Evidence-pack specification schemaVersion must be 1.' }
    $checkpoint = [string](Get-OptionalProperty $specification 'checkpoint' '')
    Assert-SafeIdentifier $checkpoint 'checkpoint'

    $specDirectory = [IO.Path]::GetDirectoryName($resolvedSpec)
    $configuredBase = [string](Get-OptionalProperty $specification 'baseDirectory' '.')
    $baseDirectory = Resolve-ConfiguredPath $specDirectory $configuredBase
    $sourceRepositoryValue = [string](Get-OptionalProperty $specification 'sourceRepository' '')
    $outputDirectoryValue = [string](Get-OptionalProperty $specification 'outputDirectory' '')
    $sourceRepository = Resolve-ConfiguredPath $baseDirectory $sourceRepositoryValue
    $outputDirectory = Resolve-ConfiguredPath $baseDirectory $outputDirectoryValue

    $gitMarker = Join-Path $sourceRepository '.git'
    if (-not [IO.Directory]::Exists($gitMarker) -and -not [IO.File]::Exists($gitMarker)) { throw "Source repository is not a Git worktree: $sourceRepository" }
    if (Test-PathInside $outputDirectory $sourceRepository) { throw 'Evidence-pack outputDirectory must be outside the source repository.' }
    if ([IO.Directory]::Exists($outputDirectory) -or [IO.File]::Exists($outputDirectory)) { throw "Evidence-pack output already exists and will not be overwritten: $outputDirectory" }

    $commit = Get-GitObjectId $sourceRepository @('rev-parse', 'HEAD') 'Source commit'
    $tree = Get-GitObjectId $sourceRepository @('rev-parse', 'HEAD^{tree}') 'Source tree'
    $branchLines = @(Invoke-Git $sourceRepository @('branch', '--show-current'))
    $branch = if ($branchLines.Count -gt 0) { $branchLines[0] } else { '(detached)' }
    $statusLines = @(Invoke-Git $sourceRepository @('status', '--porcelain=v1', '--untracked-files=all'))
    $worktreeClean = $statusLines.Count -eq 0
    $requireClean = Get-OptionalBoolean $specification 'requireClean' $true
    if ($requireClean -and -not $worktreeClean) {
        throw "Evidence checkpoint '$checkpoint' requires a clean source worktree, but Git reported $($statusLines.Count) changed path(s)."
    }

    $runtimeSources = [System.Collections.Generic.List[object]]::new()
    foreach ($runtime in @(Get-OptionalProperty $specification 'runtimeSources' @())) {
        $runtimeLabel = [string](Get-OptionalProperty $runtime 'label' '')
        Assert-SafeIdentifier $runtimeLabel 'runtime source label'
        $runtimeCommit = ([string](Get-OptionalProperty $runtime 'commit' '')).Trim()
        Assert-GitObjectId $runtimeCommit "Runtime source '$runtimeLabel' commit"
        $runtimeCommit = $runtimeCommit.ToLowerInvariant()
        $runtimeClean = Get-OptionalBoolean $runtime 'worktreeClean' $true
        $runtimeNote = [string](Get-OptionalProperty $runtime 'note' '')
        if (-not $runtimeClean -and [string]::IsNullOrWhiteSpace($runtimeNote)) {
            throw "Runtime source '$runtimeLabel' declares a dirty tree, so its 'note' must say what differed from commit $runtimeCommit."
        }
        $runtimeSources.Add([ordered]@{
            label = $runtimeLabel
            commit = $runtimeCommit
            worktreeClean = $runtimeClean
            note = $runtimeNote
            sameAsCapture = (($runtimeCommit -eq $commit) -and $runtimeClean)
        })
    }

    $installations = $specification.PSObject.Properties['runtimeInstallations']
    $records = @()
    if ($null -ne $installations) {
        if ($installations.Value -isnot [array] -or $installations.Value.Count -eq 0) {
            throw 'runtimeInstallations must be a nonempty array of installation names.'
        }
        if (Test-PathInside $outputDirectory (Join-Path $baseDirectory 'workspace/runtime')) {
            throw 'Keep the pack outside workspace/runtime.'
        }
        $selected = [System.Collections.Generic.HashSet[string]]::new()
        $records = @(foreach ($name in $installations.Value) {
            if ($name -isnot [string] -or $name -cnotmatch '\A[a-z0-9][a-z0-9-]{0,47}\z' -or -not $selected.Add($name)) {
                throw "Invalid or repeated runtime installation name: '$name'."
            }
            Get-RuntimeRecords $baseDirectory $name
        })
    }

    $outputParent = [IO.Path]::GetDirectoryName($outputDirectory)
    if (-not [IO.Directory]::Exists($outputParent)) { [IO.Directory]::CreateDirectory($outputParent) | Out-Null }
    $temporaryDirectory = "$outputDirectory.tmp-$([Guid]::NewGuid().ToString('N'))"
    [IO.Directory]::CreateDirectory($temporaryDirectory) | Out-Null

    $destinations = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    $manifestFiles = [System.Collections.Generic.List[object]]::new()
    $junitGroups = [System.Collections.Generic.List[object]]::new()
    $jarInspections = [System.Collections.Generic.List[object]]::new()
    [int64]$totalSuites = 0
    [int64]$totalTests = 0
    [int64]$totalFailures = 0
    [int64]$totalErrors = 0
    [int64]$totalSkipped = 0

    try {
        foreach ($group in @(Get-OptionalProperty $specification 'junit' @())) {
            $groupName = [string](Get-OptionalProperty $group 'name' '')
            Assert-SafeIdentifier $groupName 'JUnit group name'
            $sourceDirectoryValue = [string](Get-OptionalProperty $group 'sourceDirectory' '')
            $sourceDirectory = Resolve-ConfiguredPath $baseDirectory $sourceDirectoryValue
            if (-not [IO.Directory]::Exists($sourceDirectory)) { throw "JUnit source directory not found: $sourceDirectory" }
            $pattern = [string](Get-OptionalProperty $group 'pattern' '*.xml')
            if ($pattern.IndexOfAny([char[]]@('/', '\')) -ge 0) { throw "JUnit pattern must be a filename pattern, not a path: $pattern" }
            $reports = @(Get-ChildItem -LiteralPath $sourceDirectory -File -Filter $pattern | Sort-Object Name)
            if ($reports.Count -eq 0) { throw "JUnit group '$groupName' found no reports in $sourceDirectory matching $pattern." }

            $retainedReports = [System.Collections.Generic.List[string]]::new()
            $retainedReportPaths = [System.Collections.Generic.List[string]]::new()
            foreach ($report in $reports) {
                $destination = "test-results/$groupName/$($report.Name)"
                $retained = Add-RetainedFile $report.FullName "$sourceDirectoryValue/$($report.Name)" $destination "junit:$groupName" $temporaryDirectory $destinations $manifestFiles
                $retainedReports.Add((Convert-ToPortablePath $destination))
                $retainedReportPaths.Add($retained)
            }
            $groupTotals = Get-JUnitTotals ([string[]]$retainedReportPaths.ToArray())
            $totalSuites += $groupTotals.suites
            $totalTests += $groupTotals.tests
            $totalFailures += $groupTotals.failures
            $totalErrors += $groupTotals.errors
            $totalSkipped += $groupTotals.skipped
            $junitGroups.Add([ordered]@{
                name = $groupName
                reports = @($retainedReports)
                suites = $groupTotals.suites
                tests = $groupTotals.tests
                failures = $groupTotals.failures
                errors = $groupTotals.errors
                skipped = $groupTotals.skipped
            })
        }

        foreach ($file in ($records + @(Get-OptionalProperty $specification 'files' @()))) {
            $sourceValue = [string](Get-OptionalProperty $file 'path' '')
            $destination = [string](Get-OptionalProperty $file 'destination' '')
            $role = [string](Get-OptionalProperty $file 'role' 'retained-file')
            $sourcePath = Resolve-ConfiguredPath $baseDirectory $sourceValue
            $retainedPath = Add-RetainedFile $sourcePath $sourceValue $destination $role $temporaryDirectory $destinations $manifestFiles

            $inspectJar = (Get-OptionalBoolean $file 'inspectJar' $false) -or $destination.EndsWith('.jar', [StringComparison]::OrdinalIgnoreCase)
            if ($inspectJar) {
                $forbiddenPrefixes = @((Get-OptionalProperty $file 'forbiddenPrefixes' @()) | ForEach-Object { [string]$_ })
                $inspection = Get-JarInspection $retainedPath ([string[]]$forbiddenPrefixes)
                $jarInspections.Add([ordered]@{
                    retainedPath = Convert-ToPortablePath $destination
                    entries = $inspection.entries
                    classes = $inspection.classes
                    resources = $inspection.resources
                    forbiddenPrefixes = @($inspection.forbiddenPrefixes)
                    forbiddenMatches = @($inspection.forbiddenMatches)
                })
            }
        }

        $capturedAt = [DateTime]::UtcNow.ToString('o')
        $source = [ordered]@{
            repository = Convert-ToPortablePath $sourceRepositoryValue
            commit = $commit
            tree = $tree
            branch = $branch
            worktreeClean = $worktreeClean
            status = @($statusLines)
        }
        $tests = [ordered]@{
            suites = $totalSuites
            tests = $totalTests
            failures = $totalFailures
            errors = $totalErrors
            skipped = $totalSkipped
            groups = @($junitGroups)
        }

        $summaryPath = Join-Path $temporaryDirectory 'summary.md'
        Write-Utf8File $summaryPath (New-SummaryText $checkpoint $capturedAt $source $tests $manifestFiles $jarInspections $runtimeSources)
        Add-GeneratedFileRecord $summaryPath 'summary.md' 'generated-summary' $destinations $manifestFiles

        $manifestObject = [ordered]@{
            schemaVersion = 1
            toolVersion = '1.3.0'
            checkpoint = $checkpoint
            capturedAtUtc = $capturedAt
            source = $source
            runtimeSources = @($runtimeSources)
            tests = $tests
            files = @($manifestFiles)
            jars = @($jarInspections)
        }
        $manifestPath = Join-Path $temporaryDirectory 'manifest.json'
        Write-Utf8File $manifestPath (($manifestObject | ConvertTo-Json -Depth 12) + "`r`n")
        $manifestHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash.ToUpperInvariant()
        Write-Utf8File (Join-Path $temporaryDirectory 'manifest.sha256') "$manifestHash  manifest.json`r`n"

        if ($records.Count) {
            # Recheck the live inventory against the verified copy before publishing the pack.
            Invoke-Verify $manifestPath | Out-Null
            $expected = @{}
            foreach ($entry in $manifestFiles) { $expected[$entry.retainedPath] = $entry.sha256 }
            $current = @(foreach ($name in $installations.Value) { Get-RuntimeRecords $baseDirectory $name })
            if ($current.Count -ne $records.Count) { throw 'Runtime evidence changed during capture.' }
            for ($i = 0; $i -lt $records.Count; $i++) {
                $record = $current[$i]
                if ($record.path -cne $records[$i].path -or
                    (Get-FileIdentity (Join-Path $baseDirectory $record.path)).sha256 -ne $expected[$record.destination]) {
                    throw "Runtime evidence changed during capture: $($record.path)"
                }
            }
        }

        # The move into place has failed once on the first attempt with an access-denied exception (another
        # process still had a handle on a just-written file); retry briefly before giving up.
        $moveAttempt = 0
        while ($true) {
            try {
                [IO.Directory]::Move($temporaryDirectory, $outputDirectory)
                break
            }
            catch [System.IO.IOException], [System.UnauthorizedAccessException] {
                $moveAttempt++
                if ($moveAttempt -ge 5 -or (Test-Path -LiteralPath $outputDirectory)) { throw }
                Start-Sleep -Milliseconds 500
            }
        }
        Write-Output "Created evidence pack $outputDirectory"
        Write-Output "Manifest SHA-256 $manifestHash"
        Write-Output "Source $commit (tree $tree, clean=$worktreeClean)"
        Write-Output "Declared runtime sources: $($runtimeSources.Count)"
        Write-Output "JUnit $totalTests tests across $totalSuites suites; failures=$totalFailures errors=$totalErrors skipped=$totalSkipped"
    }
    catch {
        Remove-TemporaryPack $temporaryDirectory $outputParent
        throw
    }
}

function Read-ManifestWithIntegrity {
    param([string]$ManifestPath)

    $resolvedManifest = [IO.Path]::GetFullPath($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($ManifestPath))
    if (-not [IO.File]::Exists($resolvedManifest)) { throw "Manifest not found: $resolvedManifest" }
    $packRoot = [IO.Path]::GetDirectoryName($resolvedManifest)
    $hashPath = Join-Path $packRoot 'manifest.sha256'
    if (-not [IO.File]::Exists($hashPath)) { throw "Manifest hash file not found: $hashPath" }
    $hashLine = [IO.File]::ReadAllText($hashPath).Trim()
    if ($hashLine -notmatch '^(?<hash>[0-9A-Fa-f]{64})\s+manifest\.json$') { throw 'manifest.sha256 has an invalid format.' }
    $actualHash = (Get-FileHash -LiteralPath $resolvedManifest -Algorithm SHA256).Hash.ToUpperInvariant()
    if ($actualHash -ne $Matches.hash.ToUpperInvariant()) { throw "Manifest SHA-256 mismatch: expected $($Matches.hash), got $actualHash." }
    $manifestObject = [IO.File]::ReadAllText($resolvedManifest) | ConvertFrom-Json
    if ((Get-OptionalProperty $manifestObject 'schemaVersion' 0) -ne 1) { throw 'Manifest schemaVersion must be 1.' }
    Assert-GitObjectId ([string]$manifestObject.source.commit) 'Manifest source commit'
    Assert-GitObjectId ([string]$manifestObject.source.tree) 'Manifest source tree'
    foreach ($runtime in @(Get-OptionalProperty $manifestObject 'runtimeSources' @())) {
        Assert-GitObjectId ([string](Get-OptionalProperty $runtime 'commit' '')) "Manifest runtime source '$(Get-OptionalProperty $runtime 'label' '')' commit"
    }
    return [pscustomobject]@{ Path = $resolvedManifest; Root = $packRoot; Hash = $actualHash; Data = $manifestObject }
}

function Get-RetainedFullPath {
    param([string]$PackRoot, [string]$RetainedPath)
    Assert-SafeRelativePath $RetainedPath 'Manifest retainedPath'
    $fullPath = [IO.Path]::GetFullPath((Join-Path $PackRoot $RetainedPath))
    if (-not (Test-PathInside $fullPath $PackRoot)) { throw "Retained path escapes the evidence pack: $RetainedPath" }
    return $fullPath
}

function Invoke-Verify {
    param([string]$ManifestPath)

    if ([string]::IsNullOrWhiteSpace($ManifestPath)) { throw 'verify requires -Manifest <path>.' }
    $loaded = Read-ManifestWithIntegrity $ManifestPath
    if ($RequiredIssue -or $loaded.Data.PSObject.Properties['compact'] -or (Split-Path $loaded.Root -Leaf) -like 'compact-*') {
        $python = if ($env:WORKFLOW_PYTHON) { $env:WORKFLOW_PYTHON } else { 'python' }
        $options = @('-I', '-B', (Join-Path $PSScriptRoot 'compact.py'), 'check', $ManifestPath)
        if ($RequiredIssue) { $options += @('--issue', $RequiredIssue) }
        & $python @options
        if ($LASTEXITCODE -ne 0) { throw 'Compact pack coverage or lineage check failed.' }
    }
    $expectedPaths = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    $expectedPaths.Add('manifest.json') | Out-Null
    $expectedPaths.Add('manifest.sha256') | Out-Null

    foreach ($file in @($loaded.Data.files)) {
        $retainedPath = [string]$file.retainedPath
        $fullPath = Get-RetainedFullPath $loaded.Root $retainedPath
        if (-not [IO.File]::Exists($fullPath)) { throw "Retained file is missing: $retainedPath" }
        $identity = Get-FileIdentity $fullPath
        if ([int64]$file.bytes -ne $identity.bytes) { throw "Byte-size mismatch for ${retainedPath}: expected $($file.bytes), got $($identity.bytes)." }
        if ([string]$file.sha256 -ne $identity.sha256) { throw "SHA-256 mismatch for ${retainedPath}: expected $($file.sha256), got $($identity.sha256)." }
        if (-not $expectedPaths.Add((Convert-ToPortablePath $retainedPath))) { throw "Manifest repeats retained path '$retainedPath'." }
    }

    $actualPaths = @(Get-ChildItem -LiteralPath $loaded.Root -Recurse -File -Force | ForEach-Object {
        $prefix = $loaded.Root.TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar) + [IO.Path]::DirectorySeparatorChar
        Convert-ToPortablePath $_.FullName.Substring($prefix.Length)
    })
    # Sets on both sides: a pack can hold hundreds of thousands of files.
    $actualSet = New-Object 'System.Collections.Generic.HashSet[string]' ([StringComparer]::OrdinalIgnoreCase)
    foreach ($actualPath in $actualPaths) {
        $actualSet.Add($actualPath) | Out-Null
        if (-not $expectedPaths.Contains($actualPath)) { throw "Unexpected file in immutable evidence pack: $actualPath" }
    }
    foreach ($expectedPath in $expectedPaths) {
        if (-not $actualSet.Contains($expectedPath)) { throw "Expected evidence-pack file is missing: $expectedPath" }
    }

    [int64]$totalSuites = 0
    [int64]$totalTests = 0
    [int64]$totalFailures = 0
    [int64]$totalErrors = 0
    [int64]$totalSkipped = 0
    foreach ($group in @($loaded.Data.tests.groups)) {
        $reportPaths = @($group.reports | ForEach-Object { Get-RetainedFullPath $loaded.Root ([string]$_) })
        $totals = Get-JUnitTotals ([string[]]$reportPaths)
        foreach ($field in @('suites', 'tests', 'failures', 'errors', 'skipped')) {
            if ([int64]$group.$field -ne [int64]$totals[$field]) { throw "JUnit group '$($group.name)' $field mismatch." }
        }
        $totalSuites += $totals.suites
        $totalTests += $totals.tests
        $totalFailures += $totals.failures
        $totalErrors += $totals.errors
        $totalSkipped += $totals.skipped
    }
    foreach ($field in @('suites', 'tests', 'failures', 'errors', 'skipped')) {
        $actual = Get-Variable -Name ("total" + $field.Substring(0,1).ToUpperInvariant() + $field.Substring(1)) -ValueOnly
        if ([int64]$loaded.Data.tests.$field -ne [int64]$actual) { throw "Overall JUnit $field mismatch." }
    }

    foreach ($jar in @($loaded.Data.jars)) {
        $fullPath = Get-RetainedFullPath $loaded.Root ([string]$jar.retainedPath)
        $inspection = Get-JarInspection $fullPath ([string[]]@($jar.forbiddenPrefixes))
        foreach ($field in @('entries', 'classes', 'resources')) {
            if ([int64]$jar.$field -ne [int64]$inspection[$field]) { throw "JAR $($jar.retainedPath) $field mismatch." }
        }
        $expectedMatches = @($jar.forbiddenMatches | Sort-Object) -join "`n"
        $actualMatches = @($inspection.forbiddenMatches | Sort-Object) -join "`n"
        if ($expectedMatches -ne $actualMatches) { throw "JAR $($jar.retainedPath) forbidden-prefix result mismatch." }
    }

    Write-Output "Evidence pack verified: $($loaded.Data.checkpoint)"
    Write-Output "Manifest SHA-256 $($loaded.Hash)"
    Write-Output "Retained files $($loaded.Data.files.Count); JUnit $totalTests tests across $totalSuites suites"
}

function Invoke-Inspect {
    param([string]$ManifestPath)

    if ([string]::IsNullOrWhiteSpace($ManifestPath)) { throw 'inspect requires -Manifest <path>.' }
    $loaded = Read-ManifestWithIntegrity $ManifestPath
    Write-Output "Checkpoint: $($loaded.Data.checkpoint)"
    Write-Output "Captured UTC: $($loaded.Data.capturedAtUtc)"
    Write-Output "Source commit: $($loaded.Data.source.commit)"
    Write-Output "Source tree: $($loaded.Data.source.tree)"
    Write-Output "Branch: $($loaded.Data.source.branch)"
    Write-Output "Worktree clean: $($loaded.Data.source.worktreeClean)"
    $declaredRuntimes = @(Get-OptionalProperty $loaded.Data 'runtimeSources' @())
    if ($declaredRuntimes.Count -eq 0) {
        Write-Output 'Declared runtime sources: none (every retained runtime output declared to come from the source commit)'
    } else {
        foreach ($runtime in $declaredRuntimes) {
            Write-Output "Declared runtime source: $($runtime.label) commit $($runtime.commit) clean=$($runtime.worktreeClean) sameAsCapture=$($runtime.sameAsCapture) $($runtime.note)"
        }
    }
    Write-Output "JUnit: $($loaded.Data.tests.tests) tests / $($loaded.Data.tests.suites) suites / $($loaded.Data.tests.failures) failures / $($loaded.Data.tests.errors) errors / $($loaded.Data.tests.skipped) skipped"
    Write-Output "Retained files: $($loaded.Data.files.Count)"
    Write-Output "Manifest SHA-256: $($loaded.Hash)"
}

switch ($Action.ToLowerInvariant()) {
    'capture' {
        if (-not [string]::IsNullOrWhiteSpace($Manifest)) { throw 'capture accepts -Spec, not -Manifest.' }
        Invoke-Capture $Spec
    }
    'verify' {
        if (-not [string]::IsNullOrWhiteSpace($Spec)) { throw 'verify accepts -Manifest, not -Spec.' }
        Invoke-Verify $Manifest
    }
    'inspect' {
        if (-not [string]::IsNullOrWhiteSpace($Spec)) { throw 'inspect accepts -Manifest, not -Spec.' }
        Invoke-Inspect $Manifest
    }
}
