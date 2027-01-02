# Release Presentation

## Purpose

Prepare and approve repository-facing and player-facing release materials for the implemented mod, then prepare the validated release artifact handoff when release validation is agent-managed.

Prepare the owner's manual publication handoff under [Publication Packet](#publication-packet). Never upload or publish the mod.

## Main Question

> Do the public materials accurately explain the mod, and is the release handoff ready for owner-managed publication?

For a [copy-only Change Cycle](../workflows/change-cycle.md#public-copy-corrections), follow [Copy-only corrections](#copy-only-corrections). That section defines the inputs, steps and completion criteria for that route. The full release sequence applies when producing a release.

## Required Input

- `workspace/documentation/project-setup.md`, including the release ownership matrix and public documentation style
- `workspace/documentation/concept-and-scope.md`
- `workspace/documentation/requirements.md`
- `workspace/documentation/glossary.md`, when present
- `<artifact-root>/implementation-plan.md`
- Completed issues under `<artifact-root>/issues/`
- The completed project under `workspace/project/<project_directory_name>/`
- Approved implementation evidence and known limitations
- Existing approved branding and release materials, when present
- `guidelines/agent-diagnostics-toolkit.md` when Project Setup selected the toolkit
- `guidelines/agent-structure-toolkit.md` when the mod creates or changes structures
- `workspace/documentation/agent-diagnostics-toolkit-feedback.md` when the toolkit was used
- `workspace/documentation/agent-structure-toolkit-feedback.md` when the Agent Structure Toolkit was used
- `procedures/release-build-and-discovery.md` when release validation is agent-managed

For a release, Implementation must be approved before this stage begins. A copy-only correction uses the existing approved release implementation and handoff.

## Objectives

Establish:

- A concise repository-facing README when agent-managed
- A separate concise player/download-facing public description suitable for a mod page when agent-managed
- A short AI usage disclaimer near the top of player/download-facing copy by default, linking to this exact agent workflow unless the owner asks to remove or rewrite it
- A repository `CHANGELOG.md` with useful release history
- A separate concise distribution-platform release changelog, delivered in chat as paste-ready player-facing text
- The approved release version, defaulting to `1.0.0` for a first public release unless the owner chooses otherwise
- A clear feature summary based only on implemented behavior
- A high-level configuration summary when the mod has user-facing configuration
- Player-facing multiplayer, client/server, dependency, or compatibility notes when normal players need them
- The [icon decision](#icon-decision) for this release and the screenshot decision under [Optional Publication Assets](#optional-publication-assets)
- Public wording that uses approved glossary terms consistently when the glossary applies
- An internal presentation record that separates public copy from technical evidence and unresolved limitations
- A release handoff record when release JAR generation or validation is agent-managed
- A platform listing packet: the few facts the distribution platform's project form asks for that are not in the mod page or the changelog

## In Scope

- Create or update `README.md` as repository-facing project documentation
- Create or update separate player/download-facing copy, such as `MOD-PAGE.md` or an owner-approved equivalent
- Create or update `CHANGELOG.md` as repository release history
- Draft the separate distribution-platform release changelog, retain its exact approved copy in `release-presentation.md`, and provide it directly in chat for the owner's publication form
- Prepare a CurseForge-style project description or summary text when public copy is agent-managed
- Prepare the platform listing packet: a short one-sentence summary for the platform's summary field (keep it compact for listing cards, targeting roughly 60-110 characters and one brief clause rather than a multi-clause description), the main category and up to three additional categories from the platform's current list with one line of reasoning each, the source repository URL, the issue tracker URL, and the license name. Record each field's exact text every release, also when it is carried forward unchanged; "unchanged" alone loses the text after a few releases. When no record holds a field's text, read the live field, or ask the owner at the stage checkpoint, and record the answer
- Include the default AI usage disclaimer in `MOD-PAGE.md` or equivalent player/download-facing copy unless the owner opts out
- Summarize implemented features in player language
- Summarize configuration at a high level when applicable
- Include player-facing multiplayer or client/server notes when they affect installation or use
- Use approved glossary terms consistently in public copy
- Record known limitations in public materials only when normal players must know them before installing or using the mod
- Record icon and screenshot ownership, deferral, or agent-managed work
- Apply the [icon decision](#icon-decision) and the applicable screenshot workflow
- Propose a screenshot shot list, and stage the configuration or world state a suggested shot needs, unless screenshots are deferred
- Produce `<artifact-root>/release-presentation.md`
- Confirm the approved release version before packaging or handoff
- Build, inspect, checksum, and record the release artifact when release JAR generation/validation is agent-managed by Project Setup or explicit owner instruction
- Compare the manifest produced by the approved clean build with the discovery attributes the project requires. For a Forge JAR that ships both a core plugin and an `@Mod`, verify the `FMLCorePlugin` class, `FMLCorePluginContainsFMLMod: true`, and any additional flag its packaging requires (for example, `ForceLoadAsMod: true`). Check that each named class or resource exists in the JAR, including every file listed in `MixinConfigs`.
- Confirm packaged mod discovery on the target test instance and the displayed name, version, and logo or approved no-logo state before finalizing the handoff. Follow [Release Build And Discovery](../procedures/release-build-and-discovery.md) for a fresh launch or eligible evidence from packaged gameplay.
- When the Agent Diagnostics Toolkit was used, verify that its classes, JAR, metadata relation, and development-only test assets are absent from the shipping artifact and player dependency instructions
- When the mod places structures, complete the check without the Agent Structure Toolkit in its [Evidence](../guidelines/agent-structure-toolkit.md#evidence) section
- Verify that every shipped mod dependency relation follows the canonical minimum-only policy and remains distinct from exact build-artifact pinning
- Produce `<artifact-root>/release-handoff.md` when a release artifact is built or identified
- Summarize unresolved Agent Diagnostics Toolkit feedback internally without turning it into player-facing mod limitations unless it affected release evidence

## Out of Scope

Do not:

- Add or change mod behavior
- Perform unrelated refactoring
- Perform dedicated-server or multiplayer runtime testing, or test-instance testing beyond the release discovery launch above, unless assigned by the ownership matrix or explicitly requested by the owner
- Include build evidence, bytecode details, validation logs, QA-style usage steps, or internal test reports in public documentation
- Include redundant platform requirements that the distribution platform already displays unless players need the information to decide whether to install
- Research platform-submission mechanics, live project fields, page setup, or final platform field choices unless explicitly assigned by the owner
- Replace an owner's chosen icon without their direction, or capture, select, crop, or caption screenshots when screenshot work is owner-managed. Proposing a shot list and staging its scenario remain in scope unless screenshots are deferred. When screenshots are agent-captured, capturing, selecting and captioning them is in scope.
- Block README, changelog, or packaging approval because an owner-managed icon or screenshot is not ready
- Include Cleanroom caveats unless they affect normal player installation, compatibility expectations, or usage decisions
- Send assets or files to a distribution platform
- Publish a release
- Keep the workflow open only to wait for manual publication

Correct inaccurate wording in Release Presentation when approved evidence settles the claim. An implementation defect returns to Implementation; one that does not block the release first gets the owner's choice under [Defects Found During The Work](7-implementation.md#defects-found-during-the-work). A conflict with an approved behavior or decision returns to the stage that owns it. A terminology conflict returns to the glossary-owning stage that introduced or approved the term.

When Release Presentation returns to Implementation while release materials are drafted but not yet committed in the mod repository, copy each drafted file to `workspace/release-drafts/` and record its path. Then delete the new files and revert the edited tracked files to the last commit, before any build, launch, or commit for the returned work. Every campaign runtime, checkpoint, and evidence pack then comes from a clean tree that holds only implementation changes, and the release-preparation commit stays its own approved step. When Release Presentation resumes, compare each saved draft with the file now in the repository, merge them, update them for the new behavior, and present the changed materials again (process steps 18 to 20).

## Desired AI Behavior

Act as a release documentation editor.

- Apply [Handling Discoveries](7-implementation.md#handling-discoveries) to findings received during release review, including reports against a candidate. If a change is included, identify affected approvals and follow [Pre-publication revisions](#pre-publication-revisions) and [Coordinated releases](#coordinated-releases) as applicable.
- Use concise, plain player-facing language.
- Apply the approved public-copy preferences from Project Setup, including brevity, punctuation restrictions, disclosure wording, and placement of validation notes.
- Read and use approved glossary terms when present.
- Preserve preferred public terminology from the glossary.
- Ask before changing an approved term in public copy.
- Record new or changed public-facing terms in the glossary when they affect how players, modpack authors, config users, or later documents should refer to a feature.
- Keep repository README and mod-page copy separate by default unless the owner explicitly chooses a combined document.
- Describe only implemented and approved behavior.
- In the platform summary and full mod page, lead with what the mod adds or changes. Describe each feature through its observable behavior. For example, use `Adds floating health bars and damage numbers` for a summary and `The amber trail shows how much health the mob just lost` for a feature. Keep the platform summary short enough to scan on a listing card (one brief sentence, typically under 110 characters), leaving secondary rules and edge cases to the mod page rather than reusing a long description verbatim. Use the approved public-copy voice for both the summary and the page. A feature can explain its controls descriptively, for example, “Crouch-right-click opens the editor.” Use direct instructions where the reader needs a procedure. Do not sell it: no evocative fragments, no counts of content, no superlatives, unless the owner asks for that voice.
- Keep configuration and multiplayer notes high-level unless a player must follow a specific rule.
- Keep internal engineering evidence out of public files.
- Keep technical evidence, unresolved validation gaps, and ownership decisions in `release-presentation.md`.
- Keep the authoritative current artifact identity, checksum, source revision, repository state, and handoff evidence in `release-handoff.md`. Reference that record elsewhere instead of copying the checksum.
- Treat mod-page copy as an iterative public-copy artifact; review it for audience fit, repetition, useful links, owner-provided wording, roadmap-risk wording, concise scope, and plain install-side statements.
- Describe dependency compatibility using the verified minimum and tested baseline. Do not present permissive minimum-only metadata as proof that every future dependency version is compatible.
- Match modpack and integration claims to the verification evidence. Describe whether the other mod coexists, participates in a feature, or receives dedicated integration behavior. State versions or configuration limits when they affect play. Keep internal reference paths and test inventories in the presentation record.
- Treat the AI usage disclaimer as a default transparency note, not as internal workflow history. Keep it short, generic, and removable by owner request.
- Follow the release ownership matrix strictly.
- For agent-managed validation, validate the artifact from the exact clean committed revision recorded in the handoff. Do not treat a build from uncommitted release changes as final release evidence.
- Continue independent release work while the owner considers the artwork.
- Use a focused question for a branching public claim or ownership decision; group related low-risk copy decisions into a compact review packet.
- Never submit files to distribution platforms or publish releases.

## Copy-only corrections

Start from the approved cycle intake, released version and handoff, current public wording and approved evidence for the claim. Scope the presentation record to the text under review.

1. Check the actual diff and build inputs. A correction that explains an existing rule, such as which addons already qualify, can use this route. A broader compatibility promise, behavior change, packaged README, metadata edit or in-mod asset returns to Change Cycle impact analysis before proceeding.
2. Edit only the affected public copy. Check its claims against the released behavior, [review affected screenshots](#review-existing-screenshots), verify affected links and apply the destination's formatting checks. Apply [Independent Mod Page Review](#independent-mod-page-review) with its existing materiality and audience criteria. Record the evidence and review result in the cycle's `release-presentation.md`.
3. Show the exact wording or diff to the owner and obtain materials approval. Recheck the final file scope and commit the approved documentation under the recorded Git policy. Deliver the copy and its documentation revision. The owner handles any edit on the live listing.
4. Complete this stage when the scoped copy review and materials approval are recorded and the documentation commit is identified. Link the existing release handoff. Keep its release version, source revision, JAR, checksum and publication state. This route requires no new release build, discovery launch, changelog for a new version, or upload packet. Return to the invoking cycle for closure.

## Pre-publication revisions

Use this shortcut for presentation changes to an approved candidate that has **not been uploaded or distributed**. Check the owner's report, handoff, current revision and build inputs. If upload status is unclear, resolve it before replacing a file under the same version. A file awaiting platform review already counts as uploaded. For uploaded or distributed builds, use ordinary change impact analysis and the applicable version policy.

While Release Presentation is open, revise the affected materials in place. After closure, use the [compact intake](../workflows/change-cycle.md#unpublished-release-candidates). Carry forward unchanged decisions and evidence. Show the changed materials in context for approval. Combine the applicable checks for a mixed request.

| Changed material | Work to repeat |
| --- | --- |
| Description or guide outside the package | Check changed claims, instructions, links and rendering. Apply [Independent Mod Page Review](#independent-mod-page-review) at the scope the change warrants. |
| Gallery or external avatar only | Inspect the changed images at full and listing sizes. Check captions, order, featured choice and affected links. Confirm the images are outside the package. |
| Packaged icon only | Check the selected image and metadata path. After packaging approval, commit the approved change under the Git policy and run [Release Build And Discovery](../procedures/release-build-and-discovery.md). Compare every archive entry with the previous candidate, verify the packaged icon and inspect the Mods screen with the replacement JAR. Investigate any other differences before accepting the build. |
| Gameplay, new support promises or other packaged changes | Return to ordinary impact analysis at the earliest affected stage. |

For external-only changes, keep the verified JAR, release revision and checksum. Record any separate documentation commit. For an icon rebuild, preserve the earlier candidate as evidence, identify the superseded build and replace the upload path, revision and checksum in the handoff and proposed baseline. Refresh the preview and publication packet with the approved choices. Use the [publication packet](#publication-packet) timing for the revised candidate.

## Public Documentation Guidance

The defaults for public documentation are owned by the Public Documentation section of `guidelines/project-defaults.md`, including which document is repository-facing, which is player-facing, the AI usage disclaimer, and what internal material must stay out of public copy. Read that section first. What follows is the stage-specific detail built on top of it, not a replacement for it.

Use approved glossary terms for feature names, configuration concepts, compatibility notes, and player-facing behavior. Do not introduce synonyms merely for variety when consistency matters.

### Repository README Guidance

`README.md` is repository-facing by default.

Assume readers have basic source repository and Gradle/modding literacy. Focus on project-specific information, such as:

1. Mod name and short project purpose
2. Links to player-facing release copy, changelog, license, and third-party notices when present
3. Mod identity, install-side expectations, and configuration keys when useful
4. Scope boundaries that matter to maintainers or pack authors
5. License and attribution

Avoid obvious or generic README content, including:

- Statements that merely say the repository contains the source code
- Basic build commands unless the project has unusual build steps
- Workflow history
- QA test procedures
- Internal validation gaps
- Platform-page copy duplicated at length

### Mod Page Copy Guidance

Player/download-facing copy should live in a separate file by default, such as `MOD-PAGE.md` or another owner-approved distribution-page document.

Use [related project findings](../procedures/mod-catalog.md#public-author-profiles) to suggest a companion mod or cross-reference only when it helps readers use a shipped feature. Verify the public project link and describe the supported interaction from release evidence. Distinguish optional companions from required dependencies. Omit unrelated promotion and unverified compatibility claims.

Start with the shipped features. Read the approved release scope and implementation evidence and group related behavior by what it does in play. For each group that would affect a player's or pack author's decision to install, enable or configure the mod, explain the behavior on the page. Include a representative choice, default or optional integration when it changes that behavior. For example, "customizable health bars" alone leaves out what happens when a mob takes a hit and which bars appear when the player aims at one. A link can carry the full settings reference once the page explains the feature.

Before drafting, turn the important choices into a short list of reader questions. Include what changes on a repeat attempt and how a penalty wears off when these affect play. For optional abilities, say whether they are available by default and how to grant them through built-in settings, scripts or another mod, as applicable. Check shipped integrations and conflicts by name against the implementation evidence. Distinguish intentional support from coexistence tests, unsafe combinations, deferred work and tests with unpublished builds. Keep the list internal. Explain ordinary integration behavior on the page and put exceptions beside the affected feature. Link out for detail that would substantially lengthen the page.

Draft the summary and opening around the most useful change from ordinary play. For example, if a mod introduces a handheld editor for vanilla name tags, “Adds an editor for writing name tags without an anvil” identifies the new interaction. Vanilla creature naming needs mention only if its behavior changes or continuity matters to the reader. A secondary benefit such as zero XP cost can go beside the feature it qualifies.

Let the breadth of the release determine the length. A single-purpose mod may need only a paragraph. A mod with several distinct systems may need a short section for each. For a feature that is hard to picture, follow one example from input to visible result and place the relevant illustration beside that passage. Cut repeated wording after checking feature coverage. For a narrow mod, a useful shape is:

1. One short opening paragraph stating what the mod does. Plain declarative sentences; no evocative fragments, content counts, or superlatives unless the owner asks for them.
2. The approved AI usage disclaimer.
3. A few feature bullets only when the opening does not already communicate the behavior.
4. One compact configuration example when configuration is central.
5. One plain installation-side statement.
6. Only limitations that materially affect normal installation or use.
7. A useful source or companion-project link when applicable.

For each player-facing bullet, identify what players will see, do, or need to know to decide, install, configure, or play. Put implementation and API contracts in technical documentation. Include details already apparent in the game only when they affect how players use the mod.

Apply the carry-forward rule in [Independent Mod Page Review](#independent-mod-page-review). Use the distribution-platform release changelog for release-specific changes players are likely to notice.

For a content mod with several integrations (content per supported mod), the default shape after the disclaimer is one section per integration, one line per item it adds, and no totals anywhere, so a later release adds a section without rewriting the page. Hyperlink every other mod named, on its first mention or in its section heading, to its page on the selected distribution platform after checking that the page exists.

For a mod that adds stats or attributes which other mods or pack files use, the first draft already defines each stat with a worked example. The section for each integration that uses these stats says who uses it (player or pack maker), gives the names to use, and shows one checked example from the repository documentation with its result.

Before expanding that first draft, remove facts already supplied by the distribution page's title and metadata. Normally do not repeat the mod name as a heading or in the opening sentence, restate the game or Minecraft version, list loader/runtime test results, or announce that there are no dependencies. State a dependency only when one exists or its absence resolves a real installation ambiguity. Keep required-side installation to one plain sentence unless the topology is unusual. Translate lifecycle terminology into player language, for example `Changes require a restart.` rather than `server or integrated-server restart.`

Do not turn the mod page into a condensed requirements document. Avoid enumerating every numeric validation rule, parser edge case, excluded source, compatibility qualification, or internal evidence result. Keep those details in generated config comments, the repository README, changelog, or internal presentation record according to their audience. Prefer combining a short explanation with its example over creating a separate section for every topic.

Include the generic AI usage disclaimer from the Public Documentation section of `guidelines/project-defaults.md` near the top of player/download-facing copy by default, after the opening description and before feature details. Preserve its exact workflow link, `https://github.com/mahghuuuls/minecraft-1.12.2-mod-agent-workflow`. Use its inline form when the target accepts color styling; do not replace it with a block-level HTML wrapper around Markdown.

The owner may ask to remove, revise, or expand the disclaimer. Do not add project-specific testing claims, pack-size claims, Cleanroom claims, or compatibility claims to the generic disclaimer unless the owner explicitly approves that wording for the project. If the selected publication platform strips inline styling, keep the disclaimer text unless the owner asks to remove it.

Do not publish a list of tests that were not performed merely because internal validation records contain waivers. Keep those facts in the implementation evidence and release records. Put an unperformed check in public copy only when its absence materially changes an ordinary player's installation or use decision, or when the owner explicitly wants it disclosed there.

Include only sections that help normal players or modpack authors decide whether and how to use the mod, such as:

1. Short owner-approved introduction
2. AI usage disclaimer, unless removed or rewritten by owner request
3. Why use it
4. Main features
5. High-level configuration summary, when applicable
6. Important player-facing multiplayer, client/server, dependency, or compatibility notes
7. Known limitations only when they affect installation or use
8. Useful project or companion-mod links

When the repository URL is known, include a GitHub/source link by default unless the owner explicitly omits it or the selected platform already provides a sufficiently visible source link.

Review mod-page copy for:

- Audience fit: player/download-page readers, not source repository readers
- Tone: plain statements of what the mod does, not promotional copy; preserve owner-provided introductory wording when supplied
- Repetition: avoid repeating the mod name or the same compatibility point unnecessarily
- Link usefulness: include relevant external links when they help players
- Platform redundancy: remove or justify Minecraft version, loader, dependency, and other metadata when the distribution platform already displays it and the prose does not need it
- Negative-information redundancy: omit `no dependencies`, `no API required`, and similar absence statements unless players could reasonably infer a dependency or the platform metadata is insufficient
- Evidence leakage: omit tested runtime versions, test matrices, and validation qualifications unless the result materially changes an ordinary installation decision
- Plain language: replace internal qualifiers such as "best-effort", "runtime evidence", "validation", or "implementation limitation" with user-facing wording, or omit them when the caveat does not affect installation or practical use
- Roadmap risk: avoid phrases such as `first release` unless future support promises are intentional
- Scope clarity: keep limitations concise without over-explaining implementation details
- Installation clarity: state required install sides plainly

Avoid player-facing sections that are primarily internal or redundant, including:

- Build verification
- Bytecode or artifact evidence
- QA test procedures
- Internal validation gaps
- Implementation details
- Workflow history
- Installation tutorials that duplicate platform conventions
- Redundant requirements already shown by the distribution platform
- Cleanroom or loader caveats that do not affect normal player decisions

If the owner explicitly selects a combined documentation style, keep repository-oriented and player-facing content clearly separated.

### Introductory setup examples

When configuration or a custom build is central to first use, walk through the draft as a newcomer. Starting with the shipped defaults, follow the published steps to the first visible result without relying on implementation knowledge. Identify what to change, where to change it, when it takes effect and how the reader can tell it worked. Check the example against the shipped format and approved evidence. Distinguish a documentation walkthrough from an in-game test.

Keep a short, complete example on the mod page when practical. If an edit changes the heading or tone, preserve the working example and its visible result. For a longer setup, link directly to the first actionable step and explain what the reader will achieve. Where readers need to identify a location, orientation, UI control or file layout, consider a labeled diagram, screenshot or worked example at that step. Use [Inline feature illustrations](#inline-feature-illustrations) for image placement and check that labels agree with the instructions. Record any gap and its resolution in the existing presentation review.

When the mod page or a linked guide teaches setup, start with an example that demonstrates the main feature using only the mod and its required dependencies whenever possible. A compatibility test may use a larger pack than a newcomer needs. If integration with another mod is the main feature, name that mod up front and show the simplest setup that demonstrates the integration.

When an optional integration adds substantial setup steps, put its walkthrough in a separate guide. Link to it from the relevant feature description or documentation and label the extra requirements as optional.

### Inline feature illustrations

When a visual explains a feature more clearly than prose alone, place an authentic gameplay capture or shipped icon beside the relevant passage. Give it descriptive alt text and a short caption or legend explaining what to notice. Center standalone pictures where the platform supports it and keep small symbols beside their definitions. Follow the project's screenshot ownership. Use stable public image URLs so the description can be pasted in one pass. Check the links after the assets are published and include image placement and legibility in the platform preview.

Decide which passages need illustrations before assigning the remaining images to the gallery. An image already chosen for the gallery can move inline when it answers a question there. Compare the gallery selection with the inline illustrations, including crops of the same scene, and omit duplicates. A different view of the same feature belongs in the gallery when it demonstrates something the inline illustration does not.

### Existing listing summary

For an existing listing, carry forward the published summary verbatim. Check the live field against the last publication record and any later owner correction. A previous draft or preview alone cannot establish what was published. When the field is unavailable, use the last confirmed wording and flag the gap. If no confirmed wording exists, resolve it at materials review.

Unless the owner requests a rewrite, propose a replacement only when the existing summary is inaccurate, misleading or materially incomplete. Show the current and proposed text together and explain the specific misunderstanding the change would prevent. A new version, optional integration or style preference alone does not warrant a rewrite. Apply the length and voice guidance to new wording. Preserve the owner's final choice in the listing packet and record any later publication correction for the next cycle.

### Independent Mod Page Review

Review new or materially revised agent-managed player-facing copy, including the player-facing portion of an approved combined document. A revision is material when it changes what readers can reasonably conclude or do, such as understanding the mod's purpose, defaults, setup, compatibility, integration, or route to essential documentation. Carry forward unchanged approved pages, including pages approved before this review was introduced, after confirming and recording why their claims are still accurate and useful in the current reader-visible context. For nonmaterial edits to approved copy, apply the normal copy checks and record why the edits are nonmaterial. For owner-managed or deferred copy, provide only the review help the owner explicitly assigns.

Complete this review, address its findings, and verify corrections before first sharing or linking the draft for owner feedback or platform preview. If a factual question or review limitation needs an owner decision, ask about that specific issue. Use the existing materials approval checkpoint to present the reviewed page. Once the internal draft, public-claim checks, and applicable source-format checks are ready, run one independent round under `guidelines/collaboration-guidelines.md#required-read-only-review-agents`. Use the mod-page handoff in [Independent Review Brief](../procedures/independent-review-brief.md#mod-page-review). Assign each applicable role to a separate read-only reviewer and use the same draft and reader-visible context for every role.

- **Player.** Check what the mod does, why a player would use it, what happens after installation under the defaults, and whether mod-specific requirements and unusual setup are clear. Account for mods that provide a framework or require configuration before players see an effect.
- **Modpack Author.** Check fit with an existing pack, defaults, configuration options and the route to their documentation, and documented compatibility, dependency, client, server, or multiplayer requirements. Trace the [introductory setup example](#introductory-setup-examples), when present, from installation to the first visible result. Flag any step that makes a newcomer install an unnecessary mod or leaves a prerequisite unstated.
- **Mod Developer.** Use when the mod offers a public API or developer integration surface. Check what others can integrate, the boundaries of support, and how to find documentation and available examples. Distinguish developer APIs from configuration and scripting. Record why the role is skipped when it does not apply.
- **Editorial Critic.** Read the summary, opening and headings together. Check that they describe the mod's features in plain language. Flag a heading that presents one possible configuration as the feature or implies a role the mod never defines. Keep instructions for the worked example under the feature heading. Check clarity, concision, specificity, and natural phrasing. Flag padding, repetition, vague claims, or structure that gets in the reader's way. Apply the approved terminology, disclosure, and public-copy preferences, and explain the reader impact of each suggestion. During re-review, consult the owner's wording and image-placement decisions before proposing that omitted material be restored. If an omission would make a claim misleading, identify that specific claim.

Review the summary alongside the page. The Editorial Critic checks both for narrative openings and promises about the reader's experience, and flags a platform summary that is too long for a listing card or packs in secondary clauses that belong on the mod page. Each applicable reviewer asks whether a picture would make a specific passage easier for their audience to understand. Identify the passage, the proposed image and the detail it would explain, or report that the text suffices. For existing images, check whether the label or caption makes that detail recognizable and flag duplication across page and gallery.

Assume basic Minecraft modding literacy. Use the approved project setup and the metadata readers can actually see to judge version, loader, and runtime context. Apply Runtime Compatibility in `guidelines/project-defaults.md` when checking the distinction between a Forge artifact and the supported runtime. Ask for additions only when they answer a concrete reader question or prevent a likely misunderstanding. Keep detailed configuration and API reference material in linked documentation when relevant.

After recording first impressions, the Player and Modpack Author each derive questions from the release evidence independently of the author's list. Cover each major feature relevant to the role. The Modpack Author checks named integrations and conflicts individually, even when the page groups them together. For each question, point to the evidence and the passage that answers it, or identify the gap. For example, “Does the timer get shorter?” can pass while “How much time is left on the next attempt, and what restores it?” remains unanswered.

The author compares the lists after both reviewers report. Keep a brief record of the combined questions, evidence, answers and reasons for deliberate omissions in the presentation record. A feature name or a working link alone cannot establish that readers can answer a question. Raise an Important finding when the omission hides a meaningful reason to install the mod or a choice that changes ordinary play. Give the reader's unanswered question and the smallest addition that answers it. When configuration is central, the Modpack Author also checks whether the on-page example works with the shipped format and explains how to get a representative result from the defaults. For a focused re-review, apply this check to the affected feature groups.

Classify each finding as a factual error, missing essential information, clarity problem, or editorial suggestion. Assign severity by reader impact, independent of the category or number of reviewers who raised it.

- **Blocking.** Likely to cause failed use or materially false expectations.
- **Important.** Leaves a meaningful question about using or integrating the mod unanswered.
- **Optional.** Improves wording or presentation with little effect on understanding.

In `<artifact-root>/release-presentation.md`, identify the release and reviewed draft, record the roles and their verdicts, and link or retain their findings. Consolidate duplicates while retaining their original IDs. Resolve valid Blocking findings and correct or decline Important findings with evidence. Record a brief reason for declining other findings. Treat unverified concerns as questions, and escalate factual conflicts the available evidence cannot resolve to the owner. Substantiate, narrow, or remove unsupported material claims. Record mod-change suggestions separately and use the existing return route for confirmed implementation defects.

After corrections, have a separate reviewer verify the affected passages and check for regressions, including any relevant links and formatting. Apply the review trigger again after a later material change, including owner feedback or a return from Implementation. If the page was independently reviewed for this release, recheck the affected passages and include any newly applicable role. During focused review, compare the previous and revised versions against the requested change. Identify any useful answer, example or illustration that disappeared and check whether its removal was intended. Report browser and link checks separately from this comparison. Run a fresh round only if the intended audience or scope changes enough to invalidate the original reviews. When a valid blocker remains, record the issue and the evidence or owner decision needed to resolve it, and hold materials approval. Record when review covered only source text or when a link or preview could not be verified. Apply the existing owner-preview rules for the target platform.

If an applicable reviewer is temporarily busy, use another eligible separate context or wait. If an independent review or focused verification is genuinely unavailable, complete the available reviews and targeted substitute checks. The owner may then explicitly accept a limitation for the exact low-risk copy affected. Eligible copy is reversible, supported by approved evidence, and carries little risk of misleading readers about use, installation, compatibility, or integration. Record the missing role or check, availability checks, affected revision and scope, substitute checks, residual risk, and the owner's explicit acceptance in `release-presentation.md`. Record this outcome as an accepted review limitation and reassess it if the affected scope changes materially. Without acceptance, hold materials approval until independent review is available. Valid blockers and unsupported material claims still prevent materials approval.

### CurseForge Markdown Compatibility

When CurseForge is a selected distribution platform and the mod-page source is agent-managed, prepare the copy for CurseForge's Markdown editor rather than assuming a repository preview is equivalent.

- Prefer basic Markdown paragraphs, headings, bold text, lists, links, inline code, fenced code, and horizontal rules.
- Do not put Markdown emphasis or link notation inside block-level HTML. For the default colored disclaimer, use the single inline `<span>` form from `guidelines/project-defaults.md` around the complete disclaimer, including its label, prose, and workflow link. When placing it below an opening paragraph, put `<br>` immediately after that paragraph followed by a blank line before the `<span>`, because CurseForge otherwise merges the inline `<span>` into the preceding paragraph.
- Prefer bold bullet definitions over pipe tables unless the owner confirms the actual CurseForge preview renders the table correctly.
- Keep every list tight: no blank line between items, and no paragraph after a nested list inside an item. One blank line inside a list makes the whole list loose, and CurseForge then draws every bullet of that list alone on a line above its text. Write extra text as sentences inside the item.
- Do not rely on blockquotes as the only visual separation for an important notice. A bold label and horizontal rule are safer when the distinction matters. Use `***` rather than `---` for horizontal rules below a paragraph, because CurseForge parses text followed by `---` as a Setext heading.
- Check whether the platform already displays the project title and other metadata before repeating them at the top of the description.
- Give the owner a short preview checklist: bold labels render without literal `**`, links are clickable rather than displayed as `[label](URL)`, colored inline spans retain their color and sit on their own paragraph below the opening text, code blocks remain readable, each bullet sits on the same line as its text, and no table or notice syntax is printed literally.

The owner performs the external preview and publication. A rendered-page discrepancy is evidence to revise the source, but owner-managed publication must not be turned into an agent publication action or an indefinite workflow blocker.

Platform rendering constraints are universal process guidance; punctuation and prose-style preferences are not. Record an owner's durable preferences, such as avoiding a punctuation mark, in `workspace/documentation/owner-defaults.md` under `guidelines/collaboration-guidelines.md` rather than imposing them on every project.

## Changelog Guidance

Treat the repository changelog and the distribution-platform release changelog as separate public artifacts for different audiences.

For integrations, use one bullet per affected mod in the same order in both changelogs. Lead with the bold linked mod name, then a space, an ASCII hyphen and a space. Explain what players or pack authors can now do. For an existing integration name the specific extension. Keep API identifiers and technical setup notes separate in the repository changelog. Check the rendered bullet and the copyable source against this pattern.

```markdown
- **[Mod name](verified-project-url)** - Describe the new behavior in one or two sentences.
```

### Repository CHANGELOG.md

`CHANGELOG.md` preserves useful release history for players, pack authors, and maintainers. It should lead with player-visible changes, but it may include concise technical maintenance, API, configuration, dependency, or packaging notes when they help someone understand the release or repository history.

Use concise categories such as:

- Added
- Changed
- Fixed
- Compatibility
- Known Issues

Use approved glossary terms for feature names and player-visible behavior. Exclude internal refactors, implementation history, and workflow details unless they affect users.

### Distribution-Platform Release Changelog

The distribution-platform release changelog is the short text pasted into the release-specific changelog field on CurseForge or another selected platform. It is not a copy of the mod-page description and must not duplicate the full repository changelog.

- Include only changes an ordinary player is likely to notice: new content or behavior, balance changes, user-visible fixes, meaningful compatibility changes, and known issues that affect play.
- Omit internal refactors, architecture, tests, build changes, dependency-coordinate maintenance, metadata corrections, evidence, workflow history, and developer-only tooling unless they change installation or play for users.
- Prefer one short sentence or a compact bullet list. Do not add categories merely to mirror `CHANGELOG.md`.
- For the first public release, use exactly `Initial release` by default. Do not summarize the entire initial feature set again unless the owner requests expanded text.
- For later releases, derive the short copy from the approved implementation and repository changelog, then edit it independently for the player audience.
- Record the exact approved text in `release-presentation.md`. Show it for approval with the materials, and give it again inside a clearly labeled paste-ready block in the [publication packet](#publication-packet). Do not make the owner extract it from a file.

## Optional Publication Assets

Use the approved release ownership matrix. Owner-managed or deferred artwork can be recorded while the rest of release preparation continues.

### Icon decision

At entry, check artwork ownership, existing files and prior decisions. If a new icon choice is needed, finish independent review and obtain owner approval of the documentation and gallery plan first. Include any available gallery images or the recorded deferral. Carry forward unchanged approvals, including for an icon-only revision. Record this review in `release-presentation.md`.

Make icon selection the last creative decision before packaging. Once the owner selects the image, show it in the complete materials preview at step 18. Keep the earlier documentation approval unless the artwork changes a claim, illustration or instruction. In that case, recheck only the affected material.

- **New mod in Initial Development.** Show at least one actual icon image and a thumbnail in chat. Carry forward an explicit selection. The [mod icon guide](../guidelines/mod-icon-creation.md) gives the first choice to a representative asset the mod already creates. If the owner supplied a finished icon, preview that exact file. Follow an explicit request to skip proposals, handle all artwork personally, or defer. An owner who reserves final selection still gets the preview.
- **Existing mod or subsequent Change Cycle.** Carry forward the approved icon, or the recorded no-logo state, without a new preview or design question. Reopen artwork only when the owner requests it or the approved cycle includes it. If a referenced file is missing, flag the packaging discrepancy and recover the approved file when possible.
- **When the owner wants a change.** Use the [review and revision loop](../guidelines/mod-icon-creation.md#show-the-image-and-revise-it). A rejected preview starts a conversation about concrete alternatives. Record a deferral only when the owner chooses it.

Record the preview or carry-forward path and the owner's decision in `release-presentation.md`. Settle any change to `logoFile` in `mcmod.info` before the release-preparation commit. An approved icon ships in that build. For an approved deferral without an existing logo, leave the metadata logo path empty. When the mod registers a creative tab, check that it displays the item carrying the approved icon or the icon image itself during packaged-client inspection.

### Screenshot paths

Use the assignment approved in [Project Setup](0-project-setup.md#release-ownership-matrix). For an older setup, use its recorded ownership even when the property is missing. If both are absent or the chosen path is no longer feasible, resolve that decision once against the current preferences and launch permissions, then record it.

- **Agent Captures Screenshots:** the agent stages each shot, launches the game, captures, reads and selects the pictures itself, and delivers them with their platform captions (see [Agent-Captured Screenshots](#agent-captured-screenshots)).
- **Owner Provides Screenshots:** the owner captures and selects them. The agent may still propose a shot list and stage scenarios, as described below.
- **Agent Helps Prepare Screenshots:** the agent additionally selects, orders, crops, or captions the owner's captures.
- **Screenshots Deferred:** screenshot work is postponed. Do not propose a shot list until the owner reopens it.

Screenshots must show actual implemented behavior under every path, and must never block README, changelog, release artifact validation, or handoff approval.

### Review existing screenshots

Before planning shots for an update, compare the previous release with the approved changes, fixed defects, regression examples and current defaults. Inventory the featured image, gallery, inline page illustrations and README screenshots, including images outside the proposed diff. Use the public listing where available and the last approved files and captions. Distinguish what is live from what was staged. For a first release start with any existing assets. For a [copy-only correction](#copy-only-corrections) check just the images affected by the changed claim. Respect [screenshot ownership and deferral](#screenshot-paths).

Open each available image at full size and check it at listing size. Inspect the whole frame, including background HUD elements, old controls, cropped edges and small text. Compare the actual pixels and caption with the current behavior and any known reproduction. A screenshot of a style can still show the bug fixed in an unrelated level indicator. Check each variant in a series. A prior approval or an unchanged filename alone cannot establish accuracy.

Record one short decision per image in `release-presentation.md`. Identical copies can share a decision if every placement and caption is accounted for.

| Decision | Use when |
| --- | --- |
| Keep | The view remains accurate and useful. Correct a stale caption separately if the image still works. |
| Replace | The picture shows a fixed defect, misleading default, obsolete controls or an unreadable detail that still matters. Identify the replacement shot. |
| Remove | The feature is gone, the picture is redundant or no accurate replacement is available for a misleading image. |
| Add | A new or previously missing view would explain a player-visible change. Name what the reader should see. |
| Unverified | The image or its live placement could not be checked. Identify the missing check and any local evidence. |

Review the proposed set together. Retain accurate shots unless a coherent comparison needs the same setup throughout. Recheck every affected placement after a replacement, including the featured choice, image links, captions and preview. When a live page still points to a mutable repository URL, avoid putting a new image under an old, incompatible caption during the push.

Show changes and unresolved checks at the existing materials review. When [independent review](#independent-mod-page-review) applies, include the proposed set in the reader-visible materials and identify the defects to check during verification after the first read. For a later gallery refresh, update the same presentation record and [gallery handoff](#publication-packet) without changing the release identity for a gallery-only edit.

### Screenshot Suggestions

For **Owner Provides Screenshots** and **Agent Helps Prepare Screenshots**, the owner supplies the captures. Stage a suggested scene only within the permissions for that instance.

Propose a shot list even when capture is owner-managed. The agent knows which behavior was implemented, which of it is visible, and which is invisible without setup. The owner knows what the game actually looks like. Offer the list once as a compact packet and do not chase it if the owner declines or defers.

For each suggested shot, state:

- What it demonstrates, in player terms
- The implemented behavior or requirement it evidences
- Where to be and what to open, in concrete in-game terms
- Any configuration, world state, or inventory needed first
- Why it reads at the size a distribution platform displays it

Prefer shots that show what the description cannot say as well, and prefer one clear shot to several near-duplicates. A mod whose effect is invisible in a single frame usually needs a before-and-after pair, or a screen where the changed values appear as text. When the page shows a recipe, show it as a picture of the filled crafting table, not as text; the toolkit's screen clicks can place the items.

#### Staging A Scenario

The agent may edit configuration, example files, or test-world state so that a suggested scenario is actually visible. Making a difference large enough to see is legitimate presentation work, not manipulation.

It is not licence to misrepresent the mod:

- Staged values are demonstration values. Do not ship them as defaults, commit them as the example configuration, or leave them in the release artifact.
- Revert staged state after capture, and confirm the working tree is clean before release packaging.
- When a shot needs values a normal user would not choose, say so in the suggested caption rather than implying it is typical.
- Never stage a scenario showing behavior the mod does not have.

Record the suggested shots, any staged configuration, its reversion and the applicable [scenario references](#reusable-screenshot-scenarios) in `release-presentation.md`.

#### Reusable screenshot scenarios

For each staged scene worth repeating, keep a project-local recipe using `setup/artifact-templates/screenshot-scenario.md`. Store it under `workspace/artwork/scenarios/<scene-id>/<revision>/` outside the upload folder. Give the scene a stable descriptive ID independent of image numbers. One recipe can cover a comparison series. For a simple menu view, a short navigation path in the presentation record is enough. Record only known details for owner-supplied images.

1. Look up the last approved scene through the previous presentation record. Reuse its setup where still accurate. Preserve the old revision and write a new one when the setup changes. Link each use to the actual build, capture and any deviations in the current presentation record.
2. Save enough to reconstruct the scene from a fresh disposable world. Keep the actual ordered setup commands or reviewed Toolkit bundle, any scene-specific settings and a capture checklist. Use relative references to retained inputs, exact versions and existing verified identities for dependencies. Preserve unique inputs before [retiring an installation](../procedures/cleanup-validation-workspace.md#retiring-completed-runtimes). Avoid relying on a disposable path, a prior world's state or a developer's personal instance. Keep private files, credentials and third-party binaries out of the recipe and public repository.
3. Before replay, check the current setup, permissions, [runtime preparation](../procedures/isolated-cleanroom-validation.md#preparation), dependencies and Toolkit capabilities. A saved recipe grants no permission to access a source, download, launch or edit an instance. Use the current target build. Review commands, item IDs, configuration keys and GUI targets before executing them. Prefer observable readiness conditions to guessed delays. If an input is unavailable, record the gap and use an accurate alternative or defer the shot.
4. Follow the applicable [capture path](#screenshot-paths). Compare the result to the intended visible details and current behavior. For comparisons keep the camera, scale, time, equipment and values fixed except for the stated variable. Record what actually changed. Verify the saved references still resolve outside the disposable installation. Record whether the recipe was replayed successfully, used once or remains untested. A second launch solely to prove repeatability is unnecessary.

#### Agent-Captured Screenshots

When screenshots are agent-captured, the agent follows the shot list itself:

- Stage each scene in a disposable world, with the released jar or the validated release candidate. Use as many launches as the shots need; announce each graphical launch as Project Setup requires.
- Capture with the means the runtime offers (with the Agent Test Toolkit: screenshots that leave out the chat and toasts, menu pictures, and from `1.14.0` an animation as one sheet of pictures or a GIF, also from the player's side). Keep a real mouse pointer and other windows out of the frame, and set the window size the platform displays well.
- When a scene needs time to pass near the camera (leaves decaying, crops growing, snow, fire), wait with the camera player in creative or survival mode. In Minecraft 1.12.2 a chunk with only spectators near it gets no random ticks (`PlayerChunkMap`), so a wait in spectator mode shows the world as if no time passed. Switch to spectator only to take the pictures.
- Open and read every picture before selecting it. Discard a picture with debug text, test markers, half-drawn screens, or anything that shows behaviour the mod does not have; retake it.
- Select gallery pictures that show what the mod does in play. A Mods list entry is discovery evidence for the handoff, not a gallery picture, unless the owner asks for one.
- Revert staged state after capture, as for any staged scenario.
- Follow [Preparing the gallery](#preparing-the-gallery) for the selected pictures.

Screenshots stay optional: a failed or skipped capture never blocks release approval.

#### Preparing the gallery

For **Agent Captures Screenshots** and **Agent Helps Prepare Screenshots**, copy only the images selected for gallery upload into one dedicated release folder under `workspace/artwork/screenshots/`. Preserve the originals and sealed evidence. Keep inline-only illustrations, icons, alternate takes, previews and caption files outside the upload folder.

Number the files consecutively in upload order, starting at `01`. Use a consistent width and descriptive names such as `01-featured-bridge.png` and `02-underwater-air.png`. The owner may replace or drop any image. After changes, update numbering, captions and preview links. Before handoff, verify that selecting everything in the folder uploads exactly the intended gallery and that the sorted filenames match the [publication packet](#publication-packet) in order.

### Interactive publication preview

For a release with agent-prepared public materials, build a private [interactive preview](../tools/publication-preview/README.md) under `workspace/artwork/reviews/<version>/`. The agent prepares the inputs from the actual listing fields, page source, local image mappings, gallery and platform changelog. Use the agreed labels and text verbatim. Respect owner-managed and deferred sections. Keep category reasoning, internal findings and other non-publishable context outside copyable fields.

- **Materials review.** Use `review` before showing the draft. Omit the icon field while selection is pending. Link the HTML at each applicable materials review after independent review. Include the checks for the platform editor. Keep the player file pending. Regenerate from the current files when the icon, copy, screenshots, captions or order change.
- **Linked guides.** When the page links to project guides awaiting publication, use [local guide previews](../tools/publication-preview/README.md#local-guide-previews) for the reviewed Markdown files. Check that each opens beside the draft and returns to the same page. Keep the public URLs in the copyable source and verify them separately after the push.
- **Verified handoff.** At [publication readiness](#publication-readiness), generate a fresh `handoff` snapshot from the approved materials and authoritative handoff. For an agent-validated file, supply its canonical path and recorded digest. Resolve any mismatch under [release revalidation](../procedures/revalidate-release.md). Respect the recorded packaging boundary for an owner-managed build.
- **Check the result.** Verify that the sections match the assignment, local images resolve, the title, summary, Markdown, gallery fields and changelog match their sources, and the file status is appropriate. Check navigation and copying where browser access is available. Record any gaps. Local rendering cannot establish how the platform will format the page.
- **Delivery.** Link the current snapshot in the [publication packet](#publication-packet) alongside the required chat fields and files. Refresh the link and snapshot after a later gallery change. Keep the HTML and its input files out of the upload folder, JAR and public repository.

Use the existing approval checkpoints. If the owner declines a preview or local rendering is unavailable, record the limitation and provide the materials directly with the platform checklist. A missing renderer cannot waive review of the copy, screenshots or release file.

## Internal Presentation Record

`release-presentation.md` may include technical notes that should not appear in public README or mod-page copy.

Use it to record:

- Source implementation evidence supporting public claims
- Ownership decisions for README, mod-page copy, repository `CHANGELOG.md`, distribution-platform release changelog, icon, screenshots, platform submission, publication, and validation
- The [icon decision](#icon-decision), approved artwork paths, and the screenshot disposition
- Known limitations and whether they are public-facing or internal
- Deferred owner-managed assets or publication actions
- Public terminology decisions and glossary updates
- Questions that release handoff or a later `procedures/revalidate-release.md` run must consider
- A reference to the authoritative release handoff, plus inspection notes that do not duplicate its current checksum

`release-handoff.md` and the approved `project-baseline.md` are the authoritative records for the current release artifact checksum. Issue files and earlier evidence may retain hashes as historical evidence, but they must be labeled with the revision or point in time they describe. Do not update multiple historical files to make them appear to contain the current release hash.

Do not use the internal record as public copy.

## Process

When the icon decision carries forward, keep two planned owner prompts after stage entry, one for packaging (step 18) and one for the verified release and workflow closure together (step 24). A new icon choice adds the [documentation and artwork review](#icon-decision) at step 17. Use the scoped instructions for [pre-publication revisions](#pre-publication-revisions) or [copy-only corrections](#copy-only-corrections) when applicable. Ask sooner when an unresolved choice blocks the work or a proposed change requires returning to an earlier stage.

1. Confirm that Implementation is approved.
2. Read the release ownership matrix and public documentation style from Project Setup. Check whether the [icon decision](#icon-decision) carries forward.
3. Read `workspace/documentation/glossary.md`, when present.
4. Review completed issues, approved behavior, and known limitations. List every requirement whose text or acceptance criteria name the README, the mod page, the changelog or other public documentation. When the public copy will name tested versions of other mods, read the newest public file and its changelog for each of those mods once, before drafting, and record the date and the result. A newer file alone adds no tests ([Gameplay Dependency Versions](../guidelines/project-defaults.md#gameplay-dependency-versions)). When it fixes or breaks something the copy or the tested combination relies on, tell the owner and recommend testing it in the release run or correcting the claim.
5. Identify which public materials are agent-managed.
6. Draft or update repository-facing README content when agent-managed.
7. Review agent-managed player/download-facing mod-page copy under [Mod Page Copy Guidance](#mod-page-copy-guidance). Draft, update, or carry it forward as appropriate, including the default AI usage disclaimer unless the owner opts out.
8. Draft or update repository `CHANGELOG.md` when agent-managed, then draft the separate distribution-platform release changelog for its narrower player audience. For a first public release, default the platform text to `Initial release`.
9. Apply [Existing listing summary](#existing-listing-summary) before drafting a summary. Prepare reusable public copy for new listings.
10. Add high-level configuration and player-facing multiplayer/client/server notes when applicable.
11. Check the route from the mod page to setup instructions and apply [Introductory setup examples](#introductory-setup-examples) where relevant.
12. Record the applicable [screenshot path](#screenshot-paths) and [review existing screenshots](#review-existing-screenshots) before proposing changes.
13. Offer a screenshot shot list unless screenshots are deferred, stage any scenario the owner accepts, and revert staged state after capture. When screenshots are agent-captured, capture and select them under [Agent-Captured Screenshots](#agent-captured-screenshots) before the publication packet.
14. When CurseForge is selected, perform the CurseForge Markdown compatibility review and prepare the rendered-preview checklist for delivery with the reviewed page.
15. Check each draft against the requirements listed in step 4. Check every public claim against approved implementation evidence and approved glossary terminology. Compare intended dependency claims with the approved minimum and gameplay coverage. Before the materials approval in step 18, read the last campaign's criteria table and its "not shown" list: every other mod the public copy names is either shown by evidence at the claimed strength, or the owner decides first (show it now, soften the claim, or drop the name).
16. Update `workspace/documentation/glossary.md` when release copy approves, refines, or deprecates public-facing project terminology.
17. Keep technical evidence and internal limitations in `release-presentation.md` rather than public README or mod-page copy. Apply [Independent Mod Page Review](#independent-mod-page-review) and record its outcome before showing the owner the first draft. Prepare the [interactive publication preview](#interactive-publication-preview) and follow the [icon decision](#icon-decision) sequence.
18. Inspect the mod repository, then present the complete public materials, release version, intended release-file scope, and proposed commit message before final artifact validation. Open with the [upload notice](#upload-notice). Include the selected icon or its recorded disposition. Ask once whether to approve the final materials for packaging. If the owner requests edits, keep that review open, make the edits, and show the updated preview. Invite a decision when the owner indicates the draft is ready, or accept explicit approval with their reply. Copy edits and internal re-review do not require a new packaging question after each revision. The routine Git policy is owned by `guidelines/collaboration-guidelines.md`.
19. Check that Git policy and any owner restrictions. Materials approval remains a required content decision; do not add a separate commit permission gate unless the applicable policy requires it.
20. Once the materials are approved and the applicable Git conditions are met, commit only the approved release/version/public-material changes and verify the repository is clean at the resulting revision.
21. If release validation is agent-managed, run the approved clean build from that clean committed revision, identify exactly one normal distributable JAR under `<mod-repository>/build/libs/`, inspect it, read its manifest and confirm every attribute resolves to content in the jar, confirm the in-mod logo the metadata names is in the jar (or that no logo is named and the record says the icon was deferred), calculate its checksum, leave it there as the canonical upload source, and record that path and identity in the handoff. Compare the final processed dependency metadata with the approved minima and public claims under [Mod Dependency Version Constraints](../guidelines/project-defaults.md#mod-dependency-version-constraints). Remove no auxiliary build output merely because it is not uploadable, but reject stale normal distributable JARs from older versions. Follow [Release Build And Discovery](../procedures/release-build-and-discovery.md) for the build sequence and the discovery evidence.
22. If release packaging is owner-managed, record the approved source revision, expected command/artifact pattern, and owner-managed boundary instead of building.
23. When the toolkit was used, review its feedback artifact and record which entries remain Candidate, Confirmed, or Reported; do not modify or report to the external toolkit project without separate authorization.
24. After local verification, prepare the [closure briefing](../procedures/workflow-closure.md#prepare-the-closure-briefing) under the heading **Final Release Review**. Open it with the [upload notice](#upload-notice). Show validation results, limitations, proposed baseline, presentation record, artifact identity or packaging boundary, and the current private `review` preview when applicable. Confirm listing fields and category reasons against the platform's current category list this session. Identify pending repository actions and dependent links. Reserve upload instructions and the final preview for the [publication packet](#publication-packet).
    - In one prompt, label approval of Release Presentation and approval to close on the proposed baseline separately. Distinguish requested Git permissions by action and target under [Git and External Actions](../guidelines/collaboration-guidelines.md#git-and-external-actions). Record each grant independently. Neither approval implies permission to merge, tag or push.
25. If the owner requests changes, revise the affected materials or handoff. If they approve only one of the final decisions, carry that approval forward and seek the remaining decision. For material mod-page changes, reapply [Independent Mod Page Review](#independent-mod-page-review) before seeking approval of the revised materials; for a page already reviewed this release, that is the review's focused recheck of the affected passages, not a new four-role round. If a revision changes the committed release source, commit the approved correction under the applicable Git policy and repeat artifact validation before final approval.
26. Complete [Workflow Closure](../procedures/workflow-closure.md#record-the-decision-and-deliver-the-handoff), including [publication readiness](#publication-readiness) where applicable.
27. Handle owner-reported publication and tracking under [Change Cycle](../workflows/change-cycle.md#publication-follow-up) or [Initial Development](../workflows/initial-development.md#sequence). A project or file may remain invisible during platform review.

## Output Artifacts

### Final Project Repository

Prepare only applicable repository/public files and agent-managed assets:

- `README.md`
- `MOD-PAGE.md` or an owner-approved equivalent when player/download-facing copy is agent-managed
- `CHANGELOG.md`
- Approved in-mod icon when the release metadata names one
- Approved screenshots or description images, only when agent-managed or explicitly assigned

### Presentation Record

Produce:

```text
<artifact-root>/release-presentation.md
```

Start from `setup/artifact-templates/release-presentation.md`. The template is the authoritative presentation-record structure; omit nonapplicable sections and use this stage's completion criteria to judge content quality.

When a release artifact is built, inspected, identified, or handed off, also produce:

```text
<artifact-root>/release-handoff.md
```

### Coordinated releases

For coordinated builds, carry the [project handoff](../procedures/cross-project-agent-consultation.md#project-handoff) into the [coordinated release section](../setup/artifact-templates/release-handoff.md#coordinated-release) before final review. Compare each tested file's SHA-256 with its approved candidate. Inspect authorized evidence for the partner's manifest, setup, cases, results and limitations. Distinguish a partner's report from evidence checked locally. Reuse matching results only for the criteria they demonstrate. Verify uncovered or affected cases when files, settings or relevant runtime conditions differ. Keep this project's own packaging and discovery checks.

A project can complete its local review while a partner is still testing. Record who owns outstanding validation, approval and timing decisions. Before issuing a joint publication packet, confirm the agreed conditions for the exact pair and record each project's decision separately. If a condition remains open, identify its owner and the next check. An independent release needs no partner sign-off.

### Upload Notice

The owner must never have to guess whether the time to upload has come. Two fixed opening lines say it, in the owner's language when it is not English:

- **Do not upload yet. I will tell you when.** Open every message about the release with this line, from the first [materials review](#process) (step 18) until the publication packet. This includes the Final Release Review, a report that the build passed, and a message that the packet is withheld. Do not call the release "ready" in these messages, and do not link the JAR or give its path there. Its name, version and check results are enough. The path stays in the handoff record.
- **Upload now.** Open the [publication packet](#publication-packet) with this line, and no other message.

If the owner uploads before the packet:

1. Say first whether it is a problem, and what the owner must do.
2. Ask for the name of the uploaded file and compare it with the handoff. Compare the file itself, by checksum or size, once the platform shows it. Until then, report the content as unconfirmed. A `-dev`, `-sources` or older file, or a build that changed later, must be replaced.
3. Finish the missing approvals, repository actions and links. An upload approves none of them.
4. Deliver the packet with every field, and mark which steps the owner has already done. Its opening line says what is still to do, in place of **Upload now.**
5. If a change to the packaged file is still wanted, treat the version as uploaded under [Pre-publication revisions](#pre-publication-revisions).

### Publication Readiness

After presentation and closure approval, check the current candidate against the approved release plan. Track publication separately from workflow approval. Reassess revised unpublished candidates even when the JAR is unchanged. For linked launches check the [coordinated release record](#coordinated-releases).

1. Confirm required repository actions, including owner-managed ones. Verify applicable remote branches contain the approved release and documentation revisions and any required remote tag resolves to the intended commit (peel annotated tags). Do not impose a remote, tag or push on a release that needs none.
2. Check public destinations used by the listing and copy, including source and issue tracker where applicable. Verify linked guides and assets actually serve the approved content for this release. A successful HTTP response can still show the previous version. For a mod that already has a public page, run the [public relations check](#public-relations-check).
3. Recheck each agent-validated upload file against its canonical path and checksum in the handoff, confirm gallery and icon selections, and check the final [interactive preview](#interactive-publication-preview) when applicable. For owner-managed packaging, identify the agreed build steps and evidence boundary. Never claim verification of an unseen file. An assigned owner step may remain in the packet when the owner can proceed independently.
4. If a prerequisite is missing, record and report the specific blocker, who can resolve it and the next check. Record publication as pending for this candidate, replacing any stale readiness claim. Withhold the packet and open the report with the [upload notice](#upload-notice). Resume with the affected checks once resolved, retaining unaffected approvals. For changed candidates follow [Pre-publication revisions](#pre-publication-revisions) and [release revalidation](../procedures/revalidate-release.md) as applicable.
5. Once actionable, record **Ready for Publication** in the baseline and applicable cycle summary and deliver the [publication packet](#publication-packet) immediately. Record delivery in the ledger. This state does not establish upload or public visibility.

### Public Relations Check

A platform app installs what the listing names, so a required mod that the listing omits is not installed and the game does not start.

- **Before the packet:** compare the required projects on the newest public file with the required dependencies in the metadata of the release JAR. Leave out the loader and Minecraft, which the listing states in their own fields.
- **In the packet:** name every required project and its relation type, including those that stay the same. Mark each one that the public page lacks. Never write only that the relations are unchanged.
- **After upload:** follow [Public file verification](#public-file-verification). A relation can be added by editing the file, without a new upload.

### Public file verification

When the owner reports an upload or requests verification, check the official project file list and the individual file page. Use an owner-supplied file ID or link immediately, even if the list or a metadata feed still shows an older version. Confirm the file belongs to the intended project. A verified direct public file can precede a listing refresh.

1. If results look stale, check a fresh listing view such as another page size. Retry automatically during the current follow-up, once after about 30 seconds and again after about two minutes if still needed. Honor platform backoff. Use the intervals for independent cleanup or other authorized work. Stop early on confirmation. If still inconclusive, record the time, links, observed status and next check. Report visibility as unconfirmed and ask for a file ID if useful. Do not infer rejection, request another upload or promise background monitoring.
2. Check public access without author privileges. Compare the exact filename, version, game, loader, release type, size, changelog and required relations with the packet. Use the official download for that file to compare byte count and SHA-256 against the approved handoff without running or replacing anything. A rounded display size or a matching name cannot prove identity. When no trusted digest exists or access is unavailable, report the listing and the unverified bytes separately.
3. Record the owner report, public URL and file ID, time, download result, hash comparison and any differences in the [handoff](../setup/artifact-templates/release-handoff.md#public-file-verification). Update the baseline and cycle summary when applicable. A hash mismatch blocks claims that the tested binary is public. Explain how to correct each difference and recheck the affected fields. For an uploaded binary that needs changing, use ordinary change impact analysis under [Pre-publication revisions](#pre-publication-revisions). Run [selective cleanup](../procedures/cleanup-validation-workspace.md#release-cleanup) once submission is confirmed, even during platform review.
4. Once the public file matches, follow the [project handoff](../procedures/cross-project-agent-consultation.md#project-handoff) for any agreed notification. A public download establishes availability only. Each project retains its own release decision.

### Publication Packet

Use the heading **Publication packet** only after [publication readiness](#publication-readiness) passes, and open the message with **Upload now.** from the [upload notice](#upload-notice). Deliver one self-contained message per approved candidate without another approval request. Include the final [interactive publication preview](#interactive-publication-preview) when applicable. A replacement packet must clearly supersede the earlier one and repeat all applicable fields.

In submission order, give the platform listing fields and verified links, approved icon and page copy when applicable, [prepared gallery](#preparing-the-gallery), exact upload files and their roles (or agreed owner packaging steps), release type, game version, loader, each [required project and its relation type](#public-relations-check), exact paste-ready distribution-platform changelog and remaining owner steps, including any message to relay. Link canonical files directly from the handoff. Keep technical verification details in the record. Use plain headings without decorative icons or emoji.

For the project icon field, link the approved full-size animated GIF first when available and recommend trying it first if the destination permits an attempt. Link the matching PNG beside it for rejection or lost animation. If the destination requires a static file, lead with the PNG and explain why. State the [verified format guidance and playback status](../guidelines/mod-icon-creation.md#export-and-verify). Keep description placement separate.

For an existing gallery, translate the [image decisions](#review-existing-screenshots) into a short instruction for the publication owner. State whether to keep the gallery, replace it in full or update specific images. For a partial update, match old titles or thumbnails to numbered replacements, identify removals and caption-only edits, and say what stays featured. Include only new uploads in the folder. Flag any unverified live placement without assuming the owner changed it.

When there are gallery uploads, link the folder once. For every image in upload order, use a plain numbered heading matching the filename prefix, mark the featured choice in words when applicable, and link the staged file. Give the player-facing title and description directly in chat in **two separate fenced text blocks**. Keep labels, numbering, links and featured status outside the blocks so copying either field gives only its exact value. On CurseForge, limit titles to 128 characters and descriptions to 256. A link to a caption sheet alone is insufficient.

Example gallery entry (link the filename to the actual staged image when delivering it):

````markdown
### 01 - Featured image

01-featured-bridge.png

**Title**
```text
Crossing the bridge
```

**Description**
```text
The health and hunger bars sit directly above the hotbar.
```
````

Keep publication under owner control. Omit unrelated workflow offers from this message.

### Release Handoff Record

Create `release-handoff.md` from `setup/artifact-templates/release-handoff.md`. The template is the authoritative handoff structure; omit artifact-validation fields only when packaging is owner-managed and record that boundary explicitly.

## Completion Criteria

This stage is complete when:

- Repository README copy is concise, repository-facing, and approved when agent-managed.
- Mod-page or distribution-page copy is concise, player/download-facing, and approved when agent-managed.
- The [Independent Mod Page Review](#independent-mod-page-review) outcome is recorded when applicable, including any carry-forward basis or accepted review limitation, with all valid Blocking findings resolved.
- Mod-page or distribution-page copy has passed the platform-redundancy check: it does not needlessly repeat the displayed project name, game/version/loader metadata, absence of dependencies, test matrix, expanded install scenarios, or implementation-specific restart terminology.
- Mod-page or distribution-page copy includes the default AI usage disclaimer near the top unless the owner approved removing or rewriting it.
- Repository `CHANGELOG.md` is useful release history and is approved.
- The distribution-platform release changelog contains only player-noticeable changes, is retained exactly in `release-presentation.md`, and is ready to be given in chat as paste-ready text in the publication packet.
- A first public release uses `Initial release` as its default distribution-platform release changelog unless the owner approved different wording.
- Feature, configuration, and multiplayer/client/server notes match implemented behavior.
- Shipped dependency metadata uses inclusive verified minimums with no upper bounds, while public copy does not overclaim untested future compatibility.
- Public wording uses approved glossary terms consistently when the glossary applies.
- Public-facing glossary updates introduced by release copy are recorded.
- The presentation record documents the applicable [icon decision](#icon-decision), including the new mod's visible preview and owner response or explicit override, the screenshot paths, [image decisions](#review-existing-screenshots) and any [reusable scenarios](#reusable-screenshot-scenarios).
- A screenshot shot list was offered unless screenshots are deferred, and any configuration or world state staged for a shot has been reverted and recorded.
- Owner-managed or deferred icon and screenshot work does not block README, changelog, or packaging.
- Agent-managed icon or screenshot work, if any, is approved or explicitly deferred by the owner.
- Owner-managed platform submission and publication responsibilities are respected.
- Public materials do not include build evidence, bytecode details, QA-style usage steps, internal validation findings, redundant platform requirements, platform-submission mechanics, or irrelevant Cleanroom caveats.
- CurseForge-targeted Markdown has received the compatibility review, and the owner has been given the actual-preview checklist.
- Technical notes are kept in `release-presentation.md`, not public README or mod-page copy.
- Unperformed validation is kept out of public copy unless it materially affects normal installation or use or the owner explicitly requests disclosure.
- Every public claim is supported by approved implementation evidence.
- `<artifact-root>/release-presentation.md` is generated and approved.
- `<artifact-root>/release-handoff.md` is generated and approved when a release artifact is built, identified, or handed off.
- The approved release version is recorded; first public releases default to `1.0.0` unless the owner chose otherwise.
- The platform listing packet (summary sentence, main and additional categories with reasons, source and issue tracker URLs, license) is recorded in `release-presentation.md` with each field's exact text, also for a field carried forward, and was shown for confirmation at the stage checkpoint.
- Agent-managed release artifacts are built, inspected, and checksummed from the clean committed source revision recorded in the handoff.
- Agent-managed release handoffs record the packaged discovery and Mods list evidence required by [Release Build And Discovery](../procedures/release-build-and-discovery.md).
- The validated upload-ready JAR remains at its canonical `<mod-repository>/build/libs/` path, exactly one normal distributable JAR is identified there, and no stale normal distributable JAR from an older version remains.
- Any retained artifact elsewhere is treated as an evidence copy rather than the owner-upload source.
- The current artifact checksum is authoritative in `release-handoff.md` and the approved project baseline rather than duplicated as current state across issue or presentation files.
- No uncommitted release/version/public-material change remains when an agent-managed artifact handoff is finalized.
- Owner-managed publication remains clearly outside the agent workflow.

Completion ends agent-managed release work for the stage. The owner handles manual publication. Step 26 routes any later publication tracking.
