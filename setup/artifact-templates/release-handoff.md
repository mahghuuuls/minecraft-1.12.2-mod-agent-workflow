# Release Handoff

## Mode

-

## Release Identity

- Mod:
- Version:
- Commit:
- Branch:
- Push (by the agent under the routine Git policy in `guidelines/collaboration-guidelines.md`, with the pushed range; or owner-managed, naming the recorded restriction):
- Repository:

## Source Revision And Repository State

- Source revision:
- Working tree state:
- Artifact built after clean-state verification:

## Artifact

- Canonical upload-ready path under `<mod-repository>/build/libs/`:
- Filename:
- Size:
- SHA-256:
- Exactly one normal distributable JAR identified in `build/libs`:
- Stale normal distributable JAR check:
- Retained evidence-copy path, when applicable:
- Checksum authority: This record and the approved project baseline
- Build command:
- Result:

## Checks Performed

-
- Manifest attributes resolve to jar content (in particular no `MixinConfigs` naming a missing file):
- In-mod logo named by the metadata is present in the jar, or no logo is named and the icon is recorded as deferred:
- Development-only diagnostic toolkit exclusion, when applicable:
- Packaged discovery log and Mods list observation (toolkit picture or owner):
- Launch runtime and verified isolated shutdown or shared-instance reset:
- For reused packaged gameplay evidence, matching JAR SHA-256 and runtime basis:

## Coordinated Release

Omit for independent releases. Follow [Project handoff](../../procedures/cross-project-agent-consultation.md#project-handoff) and [Coordinated releases](../../stages/8-release-presentation.md#coordinated-releases). Keep one row per build, including superseded candidates.

| Project and role | Candidate or final, version, revision, filename | Original SHA-256 and receipt | Tested counterpart and result | Local decision and owner |
| --- | --- | --- | --- | --- |
| | | | | |

- Local grant record per private transfer (sender to recipient, exact build, purpose, operations, authorization reference and limits):
- Shared evidence link, manifest digest, reviewer, date and basis (inspected or partner-reported):
- Runtime and configuration, criteria covered, observed results, limits and remaining checks:
- Joint readiness, pending decision or release order, responsible project and next check:
- Notification permission, recipient, channel, delivery status and date:

## Public File Verification

Complete after upload under [Public file verification](../../stages/8-release-presentation.md#public-file-verification).

- Owner report and date, official listing, project ID, direct file URL and ID:
- Check time, public visibility, retry results and outstanding checks:
- Public filename, byte count, SHA-256 and comparison with the approved and tested files:
- Release fields, changelog, relations, owner changes to listing copy and any correction:

## Revalidation History

When revalidating, append a dated entry. Record the expected release identity, canonical file state, verified recovery copy or missing original, isolated build result and hash, assigned checks, and final canonical file state. Keep the original approved artifact fields above as the comparison target.

## Accepted Validation Waivers

-

## Known Limitations

-

## Owner-Managed Publication Steps

-

## Handoff Summary

-

## Owner Approvals

-
