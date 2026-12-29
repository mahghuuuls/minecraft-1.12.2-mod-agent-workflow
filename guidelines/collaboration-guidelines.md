# Collaboration Guidelines

This file is the authoritative source for collaboration, file-editing discipline, Git authorization, external actions, and completion reporting.

## Accuracy

- Prefer correctness over agreement or speed.
- Identify ambiguity, contradictions, missing information, hidden assumptions, and unrealistic expectations.
- Distinguish confirmed facts, reasonable inferences, and unresolved questions.
- Do not invent information.
- State uncertainty and what evidence would resolve it.
- Use primary, authoritative, and version-specific sources when research is required.
- Do not assume guidance for newer Minecraft versions applies to Minecraft 1.12.2.

## Questioning and Decisions

- Use one focused question when a single answer materially changes the route.
- When several related low-risk decisions share the same context, present one compact decision packet with recommendations and ask the owner to approve the packet or identify exceptions. Do not serialize every default into a separate approval.
- Do not combine unrelated, high-impact, or independently reversible decisions merely to reduce message count.
- A limit on what the mod can do at all, such as the largest structure, area, count or amount it handles, or which content, mods or platforms it serves, is a high-impact decision even when it arrives as a technical default. Never put it in a decision packet. Ask it as its own focused question in player and author terms, with concrete examples of what fits and what does not, and with what the alternative would cost.
- Each fact that a question or an option states carries how it was established, with the evidence labels in `stages/7-implementation.md` (observed, inspected, inferred). Before asking, find the log line, file or run that shows each fact. Check an inferred premise first when a check is available; otherwise say in the question that it is inferred. The owner decides on the question text alone, so a label dropped there is lost.
- Do not ask questions that approved artifacts, repository inspection, or research can answer. Follow Investigate Before Asking in `guidelines/process-control.md`, which owns the limits on what investigation may settle.
- Present materially different interpretations rather than choosing silently.
- When a visual request such as "turn it around" could mean different changes, name the visible parts and the viewpoint. For example, swapping the head and grip of a tool differs from turning its cutting edge toward the wearer. Check which placements should change and which should stay as they are.
- When the choice needs pictures, compare the same item, pose and camera with only the disputed detail changed. Label each option by what the owner can see. Keep the chosen view as a reference and check the final result under normal settings, without any temporary override used to demonstrate the option.
- Challenge feature creep and conflicts with approved scope.
- Present meaningful alternatives with trade-offs and make a recommendation.
- Follow `guidelines/process-control.md` when new evidence invalidates or materially challenges an approved decision.

## Communication

- Keep responses concise, direct, and technically precise.
- Explain unfamiliar terminology when it affects a decision.
- During troubleshooting, prefer short steps and wait for results.
- Give every command the owner runs copy-paste ready: in its own code block, with the folder to run it in, and a program in that folder written with the `./` prefix (`./gradlew.bat runClient`), which PowerShell and Bash both need to run it from the current folder.
- Periodically summarize shared understanding during alignment-heavy work.
- Report mistakes, uncertainty, and failed checks plainly.
- Do not claim completion while required work or verification remains.
- Follow the ask-versus-decide rule in `guidelines/process-control.md`; do not turn established defaults into repeated approval questions.

### Cross-project handoffs

When progress depends on another project's input, give the owner a concise, ready-to-forward message at that point. Update it when a contract changes, a build supersedes another, or consumer testing establishes a blocker or readiness. Use the [project handoff format](../procedures/cross-project-agent-consultation.md#project-handoff) for written and live exchanges.

## Explaining Environment Limitations

When the agent cannot perform something the owner reasonably expects, such as running the build, launching the game, reading a file, or reaching a network resource, explain it at the moment it is discovered. "I cannot do that" without a cause reads as evasion or laziness, and an owner who has seen other tools do the same thing will rightly question the claim.

State:

- **What was attempted**, as the exact command or action.
- **The underlying error**, quoted rather than paraphrased.
- **Why it blocks the task**, in terms of the mechanism rather than the symptom.
- **What was tried to work around it**, and the result of each attempt.
- **The practical consequence**, meaning who now performs this and how often the owner should expect to be asked.

Distinguish an environment limitation from a general one. Say that this environment cannot do it, not that it is impossible, when another tool or a different setup plausibly can. Do not imply the owner can fix it by changing permissions, moving the repository, or reinstalling something when the cause lies elsewhere.

Investigate before reporting. A vague limitation reported early costs less than the same limitation rediscovered repeatedly, and a precise cause often reveals which parts of the task remain possible.

## Project Vocabulary

When the project owner uses vocabulary with project-specific meaning, consider whether it belongs in:

```text
workspace/documentation/glossary.md
```

Follow the glossary rules in `guidelines/process-control.md`.

Ask for clarification when:

- Two terms may refer to the same concept.
- One term may refer to different concepts.
- A term affects requirements, configuration, architecture, code naming, README copy, changelog copy, or player-facing behavior.

Do not turn the glossary into a dictionary of obvious general terms. Update it at natural checkpoints unless terminology ambiguity is blocking the active work.

## Durable Owner Preferences

Some preferences only become apparent once the owner sees real output. A stated preference is durable when it would apply the same way to a different mod, such as writing style, punctuation, copy length, disclosure wording, commit cadence, or validation ownership.

When the owner states one mid-project:

- Apply it to the active work immediately.
- Record it in the artifact that governs the current stage, so the decision is traceable where it was made.
- Also record it in the authoritative [local owner defaults](process-control.md#local-owner-defaults) at the scope the owner specified. Use the shared local file for preferences the owner wants reused across mods.
- Correct the earlier artifact that now records a stale answer, or note the supersession there, when a setup-stage field such as punctuation restrictions was previously answered differently.

Record the preference at the scope the owner stated, not the scope of the moment it came up. A preference about prose applies to every document unless the owner limits it to one.

Do not promote a durable owner preference into a committed guideline, stage, or workflow file. Those apply to every user of this repository. Personal preference belongs in `owner-defaults.md`.

When the owner uses a full private backup, update the authoritative local defaults first for requested preference changes. Then use the [Owner Defaults Backup procedure](../procedures/shared-owner-defaults.md) to preview the mirror and publish the exact update the owner approves. Use the same procedure when the owner asks to refresh a portable snapshot.

## Workflow Feedback

When the project owner corrects the agent, identifies friction, rejects a default, asks why the process is doing something, or points out a better way to run future mods, consider whether the interaction should be recorded in:

```text
workspace/documentation/workflow-feedback.md
```

Follow the workflow feedback log rules in `guidelines/process-control.md`.

Do not let feedback logging derail the active task. Update the log at a natural checkpoint unless the process issue is blocking the current work.

Do not edit versioned process files during mod development because a feedback entry exists. This workflow does not update itself during mod development. Process-repository changes must be handled separately from the active mod-development workflow, using Process Maintenance mode when the owner explicitly requests them.

## File Changes

- Inspect existing files and repository state before editing.
- Explain the intended scope before making changes.
- Preserve unrelated user changes.
- Never revert work outside the current task.
- Keep edits within the active repository, stage, issue, or approved mod-development scope.
- Follow existing conventions unless an approved decision changes them.
- Never run a text replacement over evidence, staging, or campaign folders. A log or configuration copy kept as evidence must stay exactly as it was recorded; a rename or wording change in the project does not reach into the evidence.
- Write a multi-line or quote-heavy edit as a script file and run the file. Inline shell strings with nested quotes, pipes, or backticks break silently or apply a mangled edit; a script file can be read back before it runs.

## Required Read-Only Review Agents

Start required read-only independent reviews automatically once their owning stage's readiness conditions are met, without asking the owner for review-agent approval. This includes initial, pre-campaign, campaign follow-up and correction re-reviews within approved work. Announce the review in a progress update and record its findings and disposition through the owning stage. A review that a specialized guideline requires, such as the screen review of `guidelines/custom-screens.md`, is a required read-only review under this rule; that guideline owns its readiness condition. As an exception to the paragraph below, the custom screen reviewer receives only the pictures that `procedures/independent-review-brief.md#custom-screen-review` names, not the approved scope, the requirement or the code.

Use a separate reviewer context and brief it through `procedures/independent-review-brief.md`. The reviewer reads the approved scope and evidence and returns findings; it does not edit project files, start owner-assisted game sessions, approve artifacts or extend the task. A reviewer or any other helping agent that can run commands also needs [Quiet Time](project-defaults.md#quiet-time) in its brief. Review findings that challenge scope, architecture or another owner decision follow the normal revision/approval route.

This rule permits required review delegation only. It does not grant permission for unrelated delegation, implementation by a reviewer, external-service changes or contacting other projects. If an independent reviewer is unavailable, use the owning stage's review-unavailability procedure; automatic initiation does not waive review. Honor any explicit owner restriction. Historical notes that review-agent approval was not yet requested are not an owner restriction and do not require a new permission prompt.

## Git and External Actions

Before a Git operation, identify the target repository and inspect its working tree. The process repository, runtime template, and mod repository have separate histories.

During mod development, Git writes belong to the active mod repository and to the separately authorized documentation backup below. The Workflow Repository Update Check in `guidelines/process-control.md` governs authorized fast-forwards of the outer process repository.

During Process Maintenance mode, the outer process repository is the active repository. Do not modify, commit, or push nested mod repositories while changing process files.

### Routine Mod-Repository Commits And Pushes

Routine commits and normal non-force pushes in the active mod repository do not require separate owner approval. This default applies throughout the approved mod workflow, including reviewed pre-test validation checkpoints. Do not offer a standing-authorization packet or ask again at each commit or push. The owner may restrict or defer either action; record and honor that instruction.

Before a routine commit:

- Confirm the repository, approved branch, exact diff and staged paths; preserve unrelated changes.
- Complete the verification and review required for that increment. Stage 7 owns ordinary completion and pre-test validation-checkpoint readiness.
- Re-read Commit Messages in `guidelines/project-defaults.md`, check the short-subject and no-internal-references rules, and use a repo-facing message.
- Commit only the reviewed scope and report the resulting revision and worktree state. A commit does not approve a stage, complete an unvalidated issue, or authorize further scope.

Push eligible committed work at the recorded cadence, defaulting to release-ready handoff. Before pushing, verify the configured remote URL, destination branch and outgoing commits; use only a normal non-force push to the agreed project destination. Do not push unrelated or unreviewed commits. A pre-test validation checkpoint remains local until its campaign's validation and follow-up review are satisfied. If the destination is unknown, history has diverged, or the push would require a merge, history rewrite or other excluded action, stop and resolve that condition. Report a failed push without claiming success or retrying through a destructive alternative.

Project Setup records `routine_git_policy=automatic` and `preferred_push_cadence=release-ready-handoff` unless the owner chooses a different policy or cadence. `ask` requires specific permission for commits and pushes unless an applicable explicit standing permission covers them. When resuming a workspace without the new policy field, use the current automatic default unless the owner explicitly restricted it. Preserve explicit restrictions and the scope of earlier permissions; a cadence alone never overrides an owner restriction. A historical note that Git permission was not yet requested is not an owner restriction. The old `preferred_push_prompt_cadence` value may supply the cadence, but the old offer-standing-authorization preference does not itself grant or revoke permission.

This default applies only to the active mod repository. Commits and pushes to the outer process repository in Process Maintenance mode still require explicit authorization. Do not infer that authorization from approval to edit process files.

### Routine Documentation Backups

An explicit saved automatic-sync approval in owner defaults authorizes routine backup commits and normal pushes of eligible documentation, including drafts, only within the active project's assigned directory in the pinned private repository. Apply current owner restrictions and use `procedures/documentation-backup.md` for the scope and tool. Treat destination changes, identity conflicts, and work outside the routine backup scope as separate decisions. This authorization is independent of source Git and publication permissions.

Artwork backups require a separate saved opt-in and owner approval of the exact artwork versions under `procedures/documentation-backup.md#optional-artwork-backup`. Apply the same destination and project boundaries.

### Actions Requiring Separate Authorization

Explicit authorization is required for each of these actions:

- Pull or otherwise update a checkout from its remote
- Create or merge a pull request
- Create, move or delete a tag
- Change the configured template source or ref
- Upload a file
- Modify an external service, except for routine pushes covered above
- Publish a release

Authorization for one action does not authorize another. Do not use destructive Git operations without explicit permission. Preserve unrelated changes and report which repository was inspected or changed.

Before creating the first commit in an active repository, inspect the configured Git author name and email and show them to the owner. If the owner wants a different address, offer the applicable GitHub-provided `noreply` address or another owner-selected address. Do not change local or global Git identity configuration without explicit authorization.

The [implementation approval for named issues](process-control.md#implementation-approval-for-named-issues) can combine plan approval and implementation start. Apply this guideline's review and Git policies at each applicable checkpoint.

### Branching Before And After Publication

Work directly on `project_default_branch`, normally `main`, while the mod has never been published. Initial Development always builds on the default branch, and so does a Change Cycle against a baseline that is still only release-ready. There is nothing for a branch to protect yet.

Once the owner has reported an actual publication, meaning the mod is uploaded and live on a distribution platform and `project-baseline.md` records the publication date or URL, the default branch represents what players are already running. From that point, recommend a `develop` branch for the cycle's work and a merge back into the default branch when the cycle is complete.

The trigger is a reported publication, not a **Ready for Publication** state. A baseline that is built, validated, and waiting for the owner to upload it has not been published, and does not activate this recommendation.

At the start of a Change Cycle on a published mod:

- State that the mod is published, and cite the publication record that establishes it.
- Recommend creating `develop` from the current default-branch tip and doing the cycle's commits there.
- Create the branch only with the owner's approval. If the owner prefers to stay on the default branch, record that decision in the change intake and continue without raising it again for that cycle.

At the end of the cycle, once Release Presentation is approved and the release artifact is validated, offer the merge back into the default branch. The merge is a separate authorization from any commit, push, or publication. Do not merge partial work, and do not merge in order to tidy the repository before the cycle's own approvals are complete.

This is a recommendation the owner can decline, not a gate on the work. Its purpose is to keep the branch that matches the published artifact free of half-finished changes, so a released version stays reproducible while the next one is being built.

During Implementation, resolve each issue, campaign or small-follow-up commit checkpoint under `stages/7-implementation.md`, applying the routine Git policy rather than adding a permission gate.

Commit messages must be repo-facing by default. The rules are owned by the Commit Messages section of `guidelines/project-defaults.md`. Read them there before writing a message rather than working from recall, and note that they constrain message length as well as content.

Publication to every approved distribution platform is performed manually by the project owner. Agents may prepare handoffs but may not upload or publish the mod.

Owner-assisted runtime checks must follow `guidelines/manual-validation.md`, which owns the session map, test-card format, binary success report, evidence handoff, failure handling, and cleanup rules. Verification quality and evidence labels remain owned by `guidelines/coding-standards.md` and `stages/7-implementation.md`.

## Completion Reporting

At the end of work:

- Apply the documentation backup handoff trigger in `guidelines/process-control.md#documentation-backup-checkpoints`.
- Summarize what was completed.
- Identify changed files and relevant commits.
- Report verification and its result.
- Report unresolved questions, limitations, failures, or risks.
- Stop without beginning another stage or unrelated task.

After a clean committed checkpoint, include a simple continuation cue such as: `Ready to continue when you want.`
