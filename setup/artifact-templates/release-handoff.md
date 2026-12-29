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

Omit for independent releases. Follow [Coordinated releases](../../stages/8-release-presentation.md#coordinated-releases).

| Project | Version, source revision and file | Tested and release SHA-256 | Local approval and owner |
| --- | --- | --- | --- |
| | | | |

- Shared evidence link, manifest digest, reviewer and date:
- Runtime and configuration, criteria covered, observed results, limits and remaining checks:
- Joint readiness, pending decision or release order, responsible project and next check:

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
