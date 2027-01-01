param()

$ErrorActionPreference = 'Stop'
$validator = Join-Path $PSScriptRoot 'validate-workspace.ps1'
$testRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("workflow-workspace-validator-" + [guid]::NewGuid().ToString('N'))
$documentationRoot = Join-Path $testRoot 'documentation'
$issuesRoot = Join-Path $documentationRoot 'issues'
$projectRoot = Join-Path $testRoot 'project/example'

function Write-Utf8([string]$path, [string]$content) {
    Set-Content -LiteralPath $path -Value $content -Encoding UTF8
}

function Invoke-Validator {
    $output = & powershell -NoProfile -ExecutionPolicy Bypass -File $validator -WorkspaceRoot $testRoot 2>&1
    return [pscustomobject]@{ ExitCode = $LASTEXITCODE; Output = ($output -join [Environment]::NewLine) }
}

function Assert-ExitCode([string]$name, [int]$expected, [object]$result) {
    if ($result.ExitCode -ne $expected) {
        throw "$name expected exit code $expected but received $($result.ExitCode). Output: $($result.Output)"
    }
}

function Assert-CleanupWarning([string]$name, [string]$ledger, [bool]$expected) {
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $ledger
    $result = Invoke-Validator
    Assert-ExitCode $name 0 $result
    if (($result.Output -like '*Closed workflow has no recognized validation cleanup disposition*') -ne $expected) {
        throw "$name expected cleanup warning=$expected. Output: $($result.Output)"
    }
}

try {
    New-Item -ItemType Directory -Path $issuesRoot -Force | Out-Null
    New-Item -ItemType Directory -Path $projectRoot -Force | Out-Null

    $status = @'
# Project Status

## Active Workflow

- Workflow: Initial Development
- Status: **In Progress**
- Artifact root: `workspace/documentation/`
- Active repository: `workspace/project/example/`

## Stage Routing

| Stage | Disposition | Status | Approved Artifact |
| --- | --- | --- | --- |
| Implementation | Required | **In Progress** | Pending |

## Implementation

- IMP-001 is **Ready**.
'@
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $status

    $state = @'
# Project State

## Resume Context

- Active repository: `workspace/project/example/`
- Active workflow: Initial Development
- Artifact root: `workspace/documentation/`
- Current implementation issue: IMP-001
'@
    Write-Utf8 (Join-Path $documentationRoot 'project-state.md') $state

    $issueReady = @'
# IMP-001: Fixture

**Status:** Ready
'@
    $issuePath = Join-Path $issuesRoot 'IMP-001-fixture.md'
    Write-Utf8 $issuePath $issueReady

    $planReady = @'
# Implementation Plan

## Issue Summary

| Issue | Title | Status | Dependencies |
| --- | --- | --- | --- |
| IMP-001 | Fixture | Ready | None |
'@
    $planPath = Join-Path $documentationRoot 'implementation-plan.md'
    Write-Utf8 $planPath $planReady

    Assert-ExitCode 'valid workspace' 0 (Invoke-Validator)

    $closedInitial = $status.Replace('- Status: **In Progress**', '- Status: **Approved**')
    Assert-CleanupWarning 'closed initial workflow missing cleanup' $closedInitial $true
    Assert-CleanupWarning 'active workflow with an approved stage' ($status.Replace('| **In Progress** |', '| **Approved** |')) $false
    Assert-CleanupWarning 'nested checkpoint approval is not workflow approval' ($status.Replace('- Status: **In Progress**', "### Setup`n`n- Status: **Approved**")) $false
    Assert-CleanupWarning 'assessment outside closure procedure' ($closedInitial.Replace('Initial Development', 'Existing Mod Assessment')) $false
    $olderFields = $closedInitial.Replace('- Workflow:', '- Active workflow:').Replace('- Status:', '- Workflow status:')
    Assert-CleanupWarning 'legacy header with missing cleanup' $olderFields $true
    Assert-CleanupWarning 'legacy explicit disposition' ($olderFields + "`nClosure cleanup completed with explicit owner approval.") $false
    foreach ($outcome in @('No candidates', 'Awaiting decision', 'Declined', 'Deferred', 'Approved pending application', 'Partially applied', 'Applied')) {
        Assert-CleanupWarning "closed workflow disposition $outcome" ($closedInitial.Replace('## Stage Routing', "- Validation cleanup: $outcome`n`n## Stage Routing")) $false
    }
    Assert-CleanupWarning 'unfinished placeholder' ($closedInitial.Replace('## Stage Routing', "- Validation cleanup: TBD`n`n## Stage Routing")) $true

    Write-Utf8 (Join-Path $documentationRoot 'project-state.md') ($state.Replace('Initial Development', 'None. Latest cycle approved.'))
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $closedInitial
    $closedSnapshot = Invoke-Validator
    Assert-ExitCode 'closed workflow with no active work' 0 $closedSnapshot
    if ($closedSnapshot.Output -like '*Resume snapshot may be stale*') { throw 'Closed workflow flagged as active' }
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $status
    $activeSnapshot = Invoke-Validator
    if ($activeSnapshot.Output -notlike '*Resume snapshot may be stale*') { throw 'Missed active workflow mismatch' }
    Write-Utf8 (Join-Path $documentationRoot 'project-state.md') $state

    # Stage-status cells: an exact status may lead a date and a note; Not Applicable needs none;
    # only the active stage table fails on another word, earlier record tables warn.
    $statusWithCycle = @'
# Project Status

## Active Workflow

- Workflow: Initial Development
- Status: **Approved**
- Artifact root: `workspace/documentation/`
- Active repository: `workspace/project/example/`

| Stage | Disposition | Status |
| --- | --- | --- |
| Implementation | Required | All issues Done. Approved 2026-08-07 |

## Active Cycle

### Stage Dispositions, CYCLE-002

| Stage | Disposition | Status |
| --- | --- | --- |
| Implementation Plan | **Revisit** | **Approved 2026-11-03** ("approve plan"). Six issues |
| Project Initialization | Not Applicable | Never rerun |
| Implementation | **Revisit** | In Progress. Campaign A closed |
| Release Presentation | **Revisit** | Not Started |

## CYCLE-001 Record

| Stage | Disposition | Status |
| --- | --- | --- |
| Implementation | **Revisit** | Complete 2026-10-01 |
| Release Presentation | **Revisit** | In Progress, left over |

## Implementation

- IMP-001 is **Ready**.
'@
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $statusWithCycle
    $cycleStatusResult = Invoke-Validator
    Assert-ExitCode 'stage statuses with notes, Not Applicable, and earlier record tables' 0 $cycleStatusResult
    if ($cycleStatusResult.Output -like '*Closed workflow has no recognized validation cleanup disposition*') {
        throw 'Earlier Initial Development approval was mistaken for closure of the active cycle.'
    }
    if ($cycleStatusResult.Output -notlike "*Stage record 'Implementation' in an earlier stage table*") {
        throw "Validator did not warn about the earlier record table. Output: $($cycleStatusResult.Output)"
    }
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($statusWithCycle.Replace('| Not Started |', '| Complete 2026-11-03 |'))
    Assert-ExitCode 'unsupported word in the active stage table' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($statusWithCycle.Replace('| Not Started |', '| Approvedish |'))
    Assert-ExitCode 'a word that only starts like a status' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($statusWithCycle.Replace('| Not Started |', '| In Progress |'))
    Assert-ExitCode 'two In Progress stages in the active table' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $status

    $planNoStatus = @'
# Implementation Plan

## Issue Summary

| Issue | Title | Type | Dependencies |
| --- | --- | --- | --- |
| IMP-001 | Fixture | Vertical Slice | None |
'@
    Write-Utf8 $planPath $planNoStatus
    $noStatusResult = Invoke-Validator
    Assert-ExitCode 'plan without a status column' 0 $noStatusResult
    if ($noStatusResult.Output -notlike '*IMP-001 Ready*') {
        throw "Validator did not print the issue status roll-up. Output: $($noStatusResult.Output)"
    }
    Write-Utf8 $planPath $planReady

    $plainRow = '| IMP-001 | Fixture | Vertical Slice | None |'
    $linkedRow = '| [IMP-001: Fixture](issues/IMP-001-fixture.md) | Fixture | Vertical Slice | None |'
    $linkedPlan = $planNoStatus.Replace($plainRow, $linkedRow)
    Write-Utf8 $planPath $linkedPlan
    Assert-ExitCode 'linked issue in a status-free summary' 0 (Invoke-Validator)
    Write-Utf8 $planPath ($linkedPlan.Replace('issues/IMP-001-fixture.md', 'issues/missing.md'))
    Assert-ExitCode 'stale link even though the ID exists' 1 (Invoke-Validator)
    foreach ($examplePlan in @($planNoStatus, $linkedPlan)) {
        Write-Utf8 $planPath ($examplePlan.Replace('IMP-001', 'IMP-999'))
        Assert-ExitCode 'missing file in a status-free summary' 1 (Invoke-Validator)
    }
    Write-Utf8 $planPath ($planNoStatus.Replace('| Fixture |', '| Done |'))
    Assert-ExitCode 'title is not a legacy status column' 0 (Invoke-Validator)
    Write-Utf8 $planPath $planReady

    $duplicatePath = Join-Path $issuesRoot 'IMP-001-duplicate.md'
    Write-Utf8 $duplicatePath $issueReady
    Write-Utf8 $planPath $linkedPlan
    Assert-ExitCode 'duplicate issue ID within one scope' 1 (Invoke-Validator)
    Remove-Item -LiteralPath $duplicatePath
    Write-Utf8 $planPath $planReady

    $cycleRoot = Join-Path $documentationRoot 'cycles/CYCLE-001-fixture'
    $cycleIssuesRoot = Join-Path $cycleRoot 'issues'
    New-Item -ItemType Directory -Path $cycleIssuesRoot -Force | Out-Null
    Write-Utf8 (Join-Path $cycleIssuesRoot 'IMP-001-cycle-fixture.md') @'
# IMP-001: Cycle Fixture

**Status:** Done
'@
    Write-Utf8 (Join-Path $cycleRoot 'implementation-plan.md') @'
# Implementation Plan

## Issue Summary

| Issue | Title | Status | Dependencies |
| --- | --- | --- | --- |
| IMP-001 | Cycle Fixture | Done | None |
'@
    Assert-ExitCode 'same issue identifier in a separate artifact root' 0 (Invoke-Validator)

    $cycleOnlyPath = Join-Path $cycleIssuesRoot 'IMP-998-other-cycle.md'
    Write-Utf8 $cycleOnlyPath $issueReady
    Write-Utf8 $planPath ($planNoStatus.Replace('IMP-001', 'IMP-998'))
    Assert-ExitCode 'plain ID exists only in another cycle' 1 (Invoke-Validator)
    Remove-Item -LiteralPath $cycleOnlyPath
    Write-Utf8 $planPath ($linkedPlan.Replace('issues/IMP-001-fixture.md', 'cycles/CYCLE-001-fixture/issues/IMP-001-cycle-fixture.md'))
    Assert-ExitCode 'link to the same ID in another cycle' 1 (Invoke-Validator)
    Write-Utf8 $planPath $planReady

    $closedCycleRoot = Join-Path $documentationRoot 'cycles/CYCLE-000-closed-fixture'
    New-Item -ItemType Directory -Path $closedCycleRoot -Force | Out-Null
    $closedPlanPath = Join-Path $closedCycleRoot 'implementation-plan.md'
    Write-Utf8 $closedPlanPath @'
# Implementation Plan

## Issue Summary

| Issue | Title | Status | Dependencies |
| --- | --- | --- | --- |
| CYC0-001 | Described in the plan only | Done | None |
'@
    Assert-ExitCode 'a plan without issue files and without a cycle summary' 1 (Invoke-Validator)
    $closedSummaryPath = Join-Path $closedCycleRoot 'cycle-summary.md'
    Write-Utf8 $closedSummaryPath "# Cycle Summary`n`n- CYC0-001 done.`n"
    $closedCycle = Invoke-Validator
    Assert-ExitCode 'a completed cycle whose issues were never separate files' 0 $closedCycle
    if ($closedCycle.Output -notlike '*Completed cycle''s plan references CYC0-001, but its artifact root has no issue files*') {
        throw "Validator did not warn about the completed cycle without issue files. Output: $($closedCycle.Output)"
    }
    $closedIssuesRoot = Join-Path $closedCycleRoot 'issues'
    New-Item -ItemType Directory -Path $closedIssuesRoot -Force | Out-Null
    Write-Utf8 (Join-Path $closedIssuesRoot 'CYC0-002-other.md') "# CYC0-002: Other`n`n**Status:** Done`n"
    Assert-ExitCode 'a completed cycle with issue files that lacks one' 1 (Invoke-Validator)
    Remove-Item -LiteralPath $closedCycleRoot -Recurse -Force

    $activeCycleStatus = @'
# Project Status

## Completed Workflow Record

- Workflow: Initial Development
- Status: **Approved**
- Artifact root: `workspace/documentation/`
- IMP-001 is **Ready**.

### Historical Issues

- IMP-999 is **Done**.

## Workflow

- Workflow: Change Cycle
- Status: **In Progress**
- Artifact root: `workspace/documentation/cycles/CYCLE-001-fixture/`
- Active repository: `workspace/project/example/`

## Active Cycle

| Stage | Disposition | Status |
| --- | --- | --- |
| Implementation | Revisit | **In Progress** |

- IMP-001 is **Done**.

## CYCLE-000 Record

- IMP-998 is **Done**.

## Implementation

- IMP-001 is **Done**.
'@
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $activeCycleStatus
    Write-Utf8 (Join-Path $documentationRoot 'project-state.md') ($state.Replace('Initial Development', 'Change Cycle').Replace('workspace/documentation/', 'workspace/documentation/cycles/CYCLE-001-fixture/'))
    $historicalResult = Invoke-Validator
    Assert-ExitCode 'historical issues and roots do not belong to the active cycle' 0 $historicalResult
    if ($historicalResult.Output -like '*Resume snapshot may be stale*') {
        throw "Historical fields affected the resume comparison. Output: $($historicalResult.Output)"
    }
    # A ledger that keeps the closed Initial Development fields first, with their original labels,
    # is compared through the Active Cycle's own fields.
    $closedFieldsFirst = @'
# Project Status

## Initial Development

- Workflow: Initial Development
- Status: **Approved**
- Validation cleanup: No candidates
- Artifact root: `workspace/documentation/`
- Active repository: `workspace/project/example/`

## Active Cycle

- Workflow: Change Cycle
- Status: **In Progress**
- Artifact root: `workspace/documentation/cycles/CYCLE-001-fixture/`

| Stage | Disposition | Status |
| --- | --- | --- |
| Implementation | Revisit | **In Progress** |

- IMP-001 is **Done**.
'@
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $closedFieldsFirst
    $closedFirstResult = Invoke-Validator
    Assert-ExitCode 'closed workflow fields before the active cycle' 0 $closedFirstResult
    if ($closedFirstResult.Output -like '*Resume snapshot may be stale*') {
        throw "The closed workflow's fields were compared with the snapshot. Output: $($closedFirstResult.Output)"
    }
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($closedFieldsFirst.Replace('IMP-001 is **Done**', 'IMP-001 is **Ready**'))
    Assert-ExitCode 'the active cycle artifact root is used for ledger issue checks' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $activeCycleStatus
    $closedCycle = $activeCycleStatus.Replace('## Active Cycle', '## Completed Cycle').Replace('**In Progress**', '**Approved**')
    Assert-CleanupWarning 'previous cleanup cannot satisfy current cycle' ($closedCycle.Replace('### Historical Issues', "- Validation cleanup: Applied`n`n### Historical Issues")) $true
    Assert-CleanupWarning 'latest completed cycle with its own disposition' ($closedCycle.Replace('## Completed Cycle', "## Completed Cycle`n`n- Validation cleanup: Deferred")) $false
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($activeCycleStatus.Replace('IMP-001 is **Done**', 'IMP-001 is **Ready**'))
    Assert-ExitCode 'active cycle disagreement remains an error' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($activeCycleStatus + "`n- IMP-997 is **Ready**.`n")
    Assert-ExitCode 'current issues after historical sections remain checked' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $status
    Write-Utf8 (Join-Path $documentationRoot 'project-state.md') $state

    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($status.Replace('IMP-001 is **Ready**', 'IMP-001 is **Done**'))
    Assert-ExitCode 'ledger and issue disagreement' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $status

    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') ($status.Replace('| Pending |', '| `workspace/documentation/missing.md` |'))
    Assert-ExitCode 'missing approved stage artifact' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $documentationRoot 'project-status.md') $status

    Write-Utf8 $issuePath ($issueReady.Replace('Ready', 'Unknown'))
    Assert-ExitCode 'invalid issue status' 1 (Invoke-Validator)

    Write-Utf8 $issuePath $issueReady
    Write-Utf8 $planPath ($planReady.Replace('| Ready |', '| Done |'))
    Assert-ExitCode 'plan and issue disagreement' 1 (Invoke-Validator)

    Write-Utf8 $issuePath ($issueReady.Replace('Ready', 'In Progress'))
    $secondIssue = @'
# IMP-002: Second Fixture

**Status:** In Progress
'@
    Write-Utf8 (Join-Path $issuesRoot 'IMP-002-second-fixture.md') $secondIssue
    $twoActivePlan = @'
# Implementation Plan

## Issue Summary

| Issue | Title | Status | Dependencies |
| --- | --- | --- | --- |
| IMP-001 | Fixture | In Progress | None |
| IMP-002 | Second Fixture | In Progress | None |
'@
    Write-Utf8 $planPath $twoActivePlan
    Assert-ExitCode 'multiple active issues' 1 (Invoke-Validator)

    # Evidence packs of Done issues: the named folder must exist and its manifest must match the recorded hash.
    Write-Utf8 $issuePath $issueReady
    Write-Utf8 $planPath @'
# Implementation Plan

## Issue Summary

| Issue | Title | Status | Dependencies |
| --- | --- | --- | --- |
| IMP-001 | Fixture | Ready | None |
| IMP-002 | Second Fixture | Done | None |
'@
    $packIssue = @'
# IMP-002: Second Fixture

**Status:** Done

## Evidence Pack

- Applies: Yes.

## Verification

- Planned pack: `workspace/<pack-base>-<commit>/`.

## Completion Evidence

- [Evidence pack manifest](<link-base>/<pack-base>-abc1234/manifest.json), verified.
'@
    # A legacy manifest and matching sidecar cannot stand in for a compact replacement.
    $compactBase = 'validation/implementation/IMP-002/compact-final'
    $compactRoot = Join-Path $testRoot "$compactBase-abc1234"
    New-Item -ItemType Directory -Path $compactRoot -Force | Out-Null
    Write-Utf8 (Join-Path $issuesRoot 'IMP-002-second-fixture.md') ($packIssue.Replace('<link-base>', 'workspace').Replace('<pack-base>', $compactBase))
    $stub = Join-Path $compactRoot 'manifest.json'
    Write-Utf8 $stub '{ "checkpoint": "final" }'
    Write-Utf8 (Join-Path $compactRoot 'manifest.sha256') "$((Get-FileHash -LiteralPath $stub -Algorithm SHA256).Hash)  manifest.json"
    Assert-ExitCode 'compact replacement without coverage' 1 (Invoke-Validator)

    foreach ($packBase in @('validation/campaigns/campaign-x', 'validation/implementation/IMP-002/final', 'validation/implementation/CYCLE-003-IMP-002/final', 'validation/CYCLE-004-example/IMP-002/final')) {
        $linkBase = 'workspace'
        if (-not $packBase.StartsWith('validation/campaigns/')) { $linkBase = '../..' }
        Write-Utf8 (Join-Path $issuesRoot 'IMP-002-second-fixture.md') ($packIssue.Replace('<link-base>', $linkBase).Replace('<pack-base>', $packBase))
        Assert-ExitCode "missing evidence pack at $packBase" 1 (Invoke-Validator)

        $packRoot = Join-Path $testRoot "$packBase-abc1234"
        New-Item -ItemType Directory -Path $packRoot -Force | Out-Null
        $manifestPath = Join-Path $packRoot 'manifest.json'
        Write-Utf8 $manifestPath '{ "checkpoint": "final" }'
        $manifestHash = (Get-FileHash -LiteralPath $manifestPath -Algorithm SHA256).Hash
        Write-Utf8 (Join-Path $packRoot 'manifest.sha256') "$manifestHash  manifest.json"
        $verifiedPack = Invoke-Validator
        Assert-ExitCode "verified evidence pack at $packBase" 0 $verifiedPack
        if ($verifiedPack.Output -like '*IMP-002*names no pack folder*') {
            throw "Validator skipped the evidence pack at $packBase"
        }

        # A change-boundary patch and a non-pack folder beside the pack are not read as broken packs.
        $workRoot = Join-Path $testRoot 'validation/implementation/IMP-002'
        New-Item -ItemType Directory -Path (Join-Path $workRoot 'save-after-a') -Force | Out-Null
        Write-Utf8 (Join-Path $workRoot 'imp-002.patch') 'diff'
        $withWork = ($packIssue.Replace('<link-base>', $linkBase).Replace('<pack-base>', $packBase)) + "`n- Review patch: ``workspace/validation/implementation/IMP-002/imp-002.patch``; saved world ``workspace/validation/implementation/IMP-002/save-after-a``.`n"
        Write-Utf8 (Join-Path $issuesRoot 'IMP-002-second-fixture.md') $withWork
        Assert-ExitCode "pack beside a patch file and a non-pack folder at $packBase" 0 (Invoke-Validator)
        Write-Utf8 (Join-Path $issuesRoot 'IMP-002-second-fixture.md') ($packIssue.Replace('<link-base>', $linkBase).Replace('<pack-base>', $packBase))
        Remove-Item -LiteralPath (Join-Path $workRoot 'save-after-a') -Recurse -Force
        Remove-Item -LiteralPath (Join-Path $workRoot 'imp-002.patch') -Force

        Write-Utf8 (Join-Path $packRoot 'manifest.sha256') "bad-$manifestHash  manifest.json"
        Assert-ExitCode "malformed hash at $packBase" 1 (Invoke-Validator)
        Write-Utf8 (Join-Path $packRoot 'manifest.sha256') "$manifestHash  manifest.json"
        Write-Utf8 $manifestPath '{ "checkpoint": "final", "changed": true }'
        Assert-ExitCode "changed manifest at $packBase" 1 (Invoke-Validator)
        Remove-Item -LiteralPath $manifestPath
        Assert-ExitCode "missing manifest at $packBase" 1 (Invoke-Validator)
    }

    # A real cycle issue links four levels up to workspace. Test the unsuffixed reviewed folder.
    Write-Utf8 $manifestPath '{ "checkpoint": "final" }'
    $cycleIssues = Join-Path $documentationRoot 'cycles/CYCLE-004-example/issues'
    New-Item -ItemType Directory -Path $cycleIssues -Force | Out-Null
    $cycleIssue = Join-Path $cycleIssues 'IMP-044-example.md'
    $cyclePack = 'validation/CYCLE-004-example/IMP-044/reviewed'
    $cycleFolder = Join-Path $testRoot $cyclePack
    New-Item -ItemType Directory -Path $cycleFolder -Force | Out-Null
    $cycleManifest = Join-Path $cycleFolder 'manifest.json'
    Write-Utf8 $cycleManifest '{}'
    $cycleHash = (Get-FileHash -LiteralPath $cycleManifest -Algorithm SHA256).Hash
    Write-Utf8 (Join-Path $cycleFolder 'manifest.sha256') "$cycleHash  manifest.json"
    $cycleText = $packIssue.Replace('IMP-002', 'IMP-044').Replace('<link-base>', '../../../..').Replace('<pack-base>-abc1234', $cyclePack)
    Write-Utf8 $cycleIssue $cycleText
    $cycleResult = Invoke-Validator
    Assert-ExitCode 'cycle reviewed relative manifest' 0 $cycleResult
    if ($cycleResult.Output -like '*IMP-044*names no pack folder*') { throw 'Skipped reviewed cycle pack' }
    Write-Utf8 $cycleIssue ($cycleText.Replace('../../../../validation', '../../../validation'))
    Assert-ExitCode 'cycle link outside workspace validation' 1 (Invoke-Validator)
    Write-Utf8 $cycleIssue ($cycleText.Replace('../../../../validation', 'D:/other/workspace/validation'))
    $foreign = Invoke-Validator
    Assert-ExitCode 'other workspace cycle manifest' 0 $foreign
    if ($foreign.Output -notlike '*IMP-044*names no pack folder*') { throw 'Accepted another workspace as local evidence' }
    foreach ($other in @('validation/CYCLE-004-example/IMP-043/reviewed', 'validation/CYCLE-005-example/IMP-044/reviewed')) {
        Write-Utf8 $cycleIssue ($cycleText.Replace($cyclePack, $other))
        $unrelated = Invoke-Validator
        Assert-ExitCode "unrelated evidence $other" 0 $unrelated
        if ($unrelated.Output -notlike '*IMP-044*names no pack folder*') { throw "Accepted unrelated pack $other" }
    }
    Remove-Item -LiteralPath $cycleIssue

    Write-Utf8 (Join-Path $issuesRoot 'IMP-002-second-fixture.md') @'
# IMP-002: Second Fixture

**Status:** Done

## Evidence Pack

- Applies: Yes (Campaign X).
'@
    $noPackResult = Invoke-Validator
    Assert-ExitCode 'done issue with an applicable pack but no path' 0 $noPackResult
    if ($noPackResult.Output -notlike '*names no pack folder*') {
        throw "Validator did not warn about the missing pack path. Output: $($noPackResult.Output)"
    }

    $campaignRoot = Join-Path $testRoot 'validation/work/campaign-x'
    New-Item -ItemType Directory -Path $campaignRoot -Force | Out-Null
    Write-Utf8 (Join-Path $campaignRoot 'campaign-x-session-map.md') @'
# Campaign X Session Map

1. First card.
2. Second card.
2b. Repeat of the second card.
'@
    $noTable = Invoke-Validator
    Assert-ExitCode 'a session map without a criterion table before its campaign' 1 $noTable
    if ($noTable.Output -notlike '*campaign-x-session-map.md: no criterion-to-card table*') {
        throw "Validator did not name the missing criterion table. Output: $($noTable.Output)"
    }
    Write-Utf8 (Join-Path $campaignRoot 'campaign-x-session-map.md') @'
# Campaign X Session Map

1. First card.
2. Second card.
2b. Repeat of the second card.

| Criterion | Card |
| --- | --- |
| IMP-001 criterion 1 | 1 |
| IMP-001 criterion 2 | 2, 2b |
'@
    Assert-ExitCode 'a session map with a criterion table before its campaign' 0 (Invoke-Validator)
    Write-Utf8 (Join-Path $campaignRoot 'campaign-x-results.md') @'
# Campaign X Results

1. Passed.
2. Passed.
'@
    $lostCardResult = Invoke-Validator
    Assert-ExitCode 'session-map card with no results line' 1 $lostCardResult
    if ($lostCardResult.Output -notlike '*card 2b of campaign-x-session-map.md has no line*') {
        throw "Validator did not name the lost card. Output: $($lostCardResult.Output)"
    }
    Write-Utf8 (Join-Path $campaignRoot 'campaign-x-results.md') @'
# Campaign X Results

1. Passed.
2. Passed.
2b. Not run: deferred by the owner, reason recorded.
'@
    Assert-ExitCode 'every session-map card recorded' 0 (Invoke-Validator)

    # A change cycle's issues carry another prefix and a status line with a note; the older bold form is read too.
    $cycleTwoRoot = Join-Path $documentationRoot 'cycles/CYCLE-002-fixture'
    New-Item -ItemType Directory -Path (Join-Path $cycleTwoRoot 'issues') -Force | Out-Null
    Write-Utf8 (Join-Path $cycleTwoRoot 'issues/CYC2-001-fixture.md') @'
# CYC2-001: Fixture

**Status:** Done, 2026-11-04. The campaign passed; committed in the release candidate.
'@
    Write-Utf8 (Join-Path $cycleTwoRoot 'issues/CYC2-002-older-form.md') @'
# CYC2-002: Older Form

**Status: Done** 2026-08-10. Committed.
'@
    $cycleIssuesResult = Invoke-Validator
    Assert-ExitCode 'change-cycle issues with notes and the older bold status' 0 $cycleIssuesResult
    if ($cycleIssuesResult.Output -notlike '*CYC2-001 Done, CYC2-002 Done*') {
        throw "Validator did not read the change-cycle issues. Output: $($cycleIssuesResult.Output)"
    }
    Write-Utf8 (Join-Path $cycleTwoRoot 'issues/CYC2-002-older-form.md') "# CYC2-002: Older Form`n`n**Status:** Finished, 2026-08-10."
    Assert-ExitCode 'a change-cycle issue with an unsupported status' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $cycleTwoRoot 'issues/CYC2-002-older-form.md') "# CYC2-002: Older Form`n`n**Status: Done** 2026-08-10."

    # A session map under the documentation names its results file; cards are matched by their bold identifier.
    $stagingRoot = Join-Path $testRoot 'validation/staging/cyc2-final'
    New-Item -ItemType Directory -Path $stagingRoot -Force | Out-Null
    Write-Utf8 (Join-Path $cycleTwoRoot 'final-session-map.md') @'
# Final Campaign Session Map

Results file: `workspace/validation/staging/cyc2-final/running-notes.md`

1. **G1 Create.** The world opens.
2. **G2 Quit.** The game closes.
3. **X1 Extra.** Added after the review.
'@
    Assert-ExitCode 'a linked session map without a criterion table before its results file exists' 1 (Invoke-Validator)
    Write-Utf8 (Join-Path $stagingRoot 'running-notes.md') @'
# Results

- **G1 Create.** Passed (observed).
- **X1 Extra.** Passed (observed).
'@
    $lostCycleCard = Invoke-Validator
    Assert-ExitCode 'a change-cycle session-map card with no results line' 1 $lostCycleCard
    if ($lostCycleCard.Output -notlike '*card G2 has no line*') {
        throw "Validator did not name the lost change-cycle card. Output: $($lostCycleCard.Output)"
    }
    Write-Utf8 (Join-Path $stagingRoot 'running-notes.md') "# Results`n`n- **G1 Create.** Passed.`n- **G2 Quit.** Passed.`n- **X1 Extra.** Passed.`n"
    $coveredCycle = Invoke-Validator
    Assert-ExitCode 'every change-cycle card recorded' 0 $coveredCycle
    if ($coveredCycle.Output -notlike '*every card of 2 session map(s)*') {
        throw "Validator did not count the checked session maps. Output: $($coveredCycle.Output)"
    }
    Write-Utf8 (Join-Path $cycleTwoRoot 'older-session-map.md') "# Older Map`n`n1. A card without an identifier.`n"
    $unlinked = Invoke-Validator
    Assert-ExitCode 'a session map without a results file' 0 $unlinked
    if ($unlinked.Output -notlike "*1 session map(s) under the documentation name no 'Results file:'*") {
        throw "Validator did not warn about the unlinked session map. Output: $($unlinked.Output)"
    }
    if ($unlinked.Output -like '*change-boundary patch*') {
        throw "Validator warned about a patch although no issue names one. Output: $($unlinked.Output)"
    }

    # Cards written as headings are found too; a linked map in which no card is found is reported, not counted as checked.
    $headingMapPath = Join-Path $cycleTwoRoot 'heading-session-map.md'
    $headingResultsPath = Join-Path $stagingRoot 'heading-results.md'
    Write-Utf8 $headingResultsPath "# Results`n`n- **H1 Open.** Passed.`n"
    Write-Utf8 $headingMapPath "# Heading Map`n`nResults file: ``workspace/validation/staging/cyc2-final/heading-results.md```n`n#### H1 Open the world`n`n#### H2 Close the game`n"
    $lostHeadingCard = Invoke-Validator
    Assert-ExitCode 'a heading-form card with no results line' 1 $lostHeadingCard
    if ($lostHeadingCard.Output -notlike '*card H2 has no line*') {
        throw "Validator did not find the heading-form card. Output: $($lostHeadingCard.Output)"
    }
    Write-Utf8 $headingMapPath "# Heading Map`n`nResults file: ``workspace/validation/staging/cyc2-final/heading-results.md```n`n- Cards written in a form the validator does not read.`n"
    $noCards = Invoke-Validator
    Assert-ExitCode 'a linked session map with no card found' 0 $noCards
    if ($noCards.Output -notlike '*heading-session-map.md names a results file, but no card was found*' -or $noCards.Output -notlike '*every card of 2 session map(s)*') {
        throw "Validator did not report the map with no card found, or counted it as checked. Output: $($noCards.Output)"
    }
    Remove-Item -LiteralPath $headingMapPath, $headingResultsPath

    # A passing documentation map must not mask a missing result in a nested staging map.
    $nested = Join-Path $stagingRoot 'editor'
    New-Item -ItemType Directory -Path $nested | Out-Null
    $editorMap = Join-Path $nested 'session-map.md'
    $editorResults = Join-Path $nested 'results.md'
    Write-Utf8 $editorMap @'
Results file: workspace/validation/staging/cyc2-final/editor/results.md

1. **U-12 Appearance.** Check the editor.
#### D17A Uncached
#### D17B Cached
'@
    Write-Utf8 $editorResults "U-120 passed. D17A passed."
    $missing = Invoke-Validator
    Assert-ExitCode 'missing hyphenated and suffixed staging cards' 1 $missing
    if ($missing.Output -notlike '*card U-12 has no line*' -or $missing.Output -notlike '*card D17B has no line*') {
        throw "Validator missed distinct staging cards. Output: $($missing.Output)"
    }
    Write-Utf8 $editorResults "U-12 passed. D17A passed. D17B deferred."
    $covered = Invoke-Validator
    Assert-ExitCode 'linked staging results' 0 $covered
    if (-not $covered.Output.Contains($editorMap) -or -not $covered.Output.Contains($editorResults) -or $covered.Output -notlike '*every card of 3 session map(s)*') {
        throw "Validator did not identify the staged map and results. Output: $($covered.Output)"
    }
    Remove-Item -LiteralPath $editorMap, $editorResults

    # A change-boundary patch named by an Awaiting Validation or Done issue: a missing file warns, a present one does not.
    $patchIssuePath = Join-Path $cycleTwoRoot 'issues/CYC2-001-fixture.md'
    $patchIssue = @'
# CYC2-001: Fixture

**Status:** <status>

Change boundary: `workspace/validation/implementation/CYC2-001/final.patch`, SHA-256 `00` (read-only).
Template form, not a file: `workspace/validation/implementation/<issue>/<name>.patch`.
'@
    foreach ($patchStatus in @('Awaiting Validation', 'Done')) {
        Write-Utf8 $patchIssuePath ($patchIssue.Replace('<status>', $patchStatus))
        $missingPatch = Invoke-Validator
        Assert-ExitCode "a missing change-boundary patch of a $patchStatus issue is a warning" 0 $missingPatch
        if ($missingPatch.Output -notlike "*$patchStatus issue CYC2-001 names a change-boundary patch that does not exist: workspace/validation/implementation/CYC2-001/final.patch*") {
            throw "Validator did not warn about the missing patch. Output: $($missingPatch.Output)"
        }
    }
    $patchRoot = Join-Path $testRoot 'validation/implementation/CYC2-001'
    New-Item -ItemType Directory -Path $patchRoot -Force | Out-Null
    Write-Utf8 (Join-Path $patchRoot 'final.patch') 'diff --git a/a.txt b/a.txt'
    $presentPatch = Invoke-Validator
    Assert-ExitCode 'a present change-boundary patch' 0 $presentPatch
    if ($presentPatch.Output -like '*change-boundary patch*') {
        throw "Validator warned about a patch that exists. Output: $($presentPatch.Output)"
    }
    # A rooted path that only contains workspace/validation/ belongs to another workspace and is not checked;
    # a path written with backslashes is this workspace's path.
    $otherPatchIssue = @'
# CYC2-001: Fixture

**Status:** Done

Change boundary: `<path>`, SHA-256 `00` (read-only).
'@
    foreach ($rootedPath in @('D:\other\workspace\validation\implementation\CYC2-001\rooted.patch', '/srv/other/workspace/validation/implementation/CYC2-001/rooted.patch')) {
        Write-Utf8 $patchIssuePath ($otherPatchIssue.Replace('<path>', $rootedPath))
        $rootedPatch = Invoke-Validator
        Assert-ExitCode 'a rooted patch path of another workspace' 0 $rootedPatch
        if ($rootedPatch.Output -like '*change-boundary patch*') {
            throw "Validator read a rooted patch path as this workspace's path. Output: $($rootedPatch.Output)"
        }
    }
    Write-Utf8 $patchIssuePath ($otherPatchIssue.Replace('<path>', 'workspace\validation\implementation\CYC2-001\backslash.patch'))
    $backslashPatch = Invoke-Validator
    Assert-ExitCode 'a missing patch named with backslashes' 0 $backslashPatch
    if ($backslashPatch.Output -notlike '*Done issue CYC2-001 names a change-boundary patch that does not exist: workspace/validation/implementation/CYC2-001/backslash.patch*') {
        throw "Validator did not warn about the missing patch named with backslashes. Output: $($backslashPatch.Output)"
    }
    Write-Utf8 $patchIssuePath ($patchIssue.Replace('<status>', 'In Progress'))
    Remove-Item -LiteralPath (Join-Path $patchRoot 'final.patch')
    $earlyPatch = Invoke-Validator
    Assert-ExitCode 'a patch named by an issue that is still In Progress' 0 $earlyPatch
    if ($earlyPatch.Output -like '*change-boundary patch*') {
        throw "Validator warned about the patch of an In Progress issue. Output: $($earlyPatch.Output)"
    }

    Write-Host 'Workspace validator tests passed: valid state, stage statuses with a date and a note, Not Applicable stages and earlier record tables accepted (the active table checked strictly), plain and linked issue summaries with or without a status column (missing, duplicate, stale and cross-cycle targets rejected), cycle-scoped identifiers accepted, the fields of the Active Cycle compared with the snapshot when closed workflow fields come first, and a completed cycle whose issues were never separate files warned rather than rejected; evidence packs of Done issues checked (a change-boundary patch and a non-pack folder beside a pack not read as packs); a session map without a criterion-to-card table rejected before its campaign and accepted with one, a session-map card without a results line rejected and a recorded one accepted, for a work-folder campaign and for a change-cycle map that names its results file (cards by identifier, maps counted, an unlinked map warned); change-cycle issues with a status note or the older bold form read; a missing change-boundary patch of an Awaiting Validation or Done issue warned (also when named with backslashes) and a present or unnamed one, or a rooted path of another workspace, not; invalid status, missing stage artifacts, ledger or plan disagreement, and multiple active issues rejected.' -ForegroundColor Green
} finally {
    $resolvedTestRoot = [System.IO.Path]::GetFullPath($testRoot)
    $resolvedTempRoot = [System.IO.Path]::GetFullPath([System.IO.Path]::GetTempPath())
    if ($resolvedTestRoot.StartsWith($resolvedTempRoot, [System.StringComparison]::OrdinalIgnoreCase) -and (Test-Path -LiteralPath $resolvedTestRoot)) {
        Remove-Item -LiteralPath $resolvedTestRoot -Recurse -Force
    }
}
