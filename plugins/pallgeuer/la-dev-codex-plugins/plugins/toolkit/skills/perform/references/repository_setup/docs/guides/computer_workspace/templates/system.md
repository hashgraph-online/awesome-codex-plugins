# System references

Use the [template conventions](README.md#template-conventions). Create the system index, host overview and workspace repository record. Add topic notes and artifact guides when the workspace has material for them.

## system/README.md

Keep the maintenance rules at the top. Link to populated topic groups and give each entry a short phrase about the records it owns.

```markdown
# System

Use this directory for current host records and the constraints that affect administration, including hardware, storage, access and system-wide settings. Read the topic relevant to the task. Keep this guide and its navigation current.

## Maintain system records

- **Layout.** Keep the host overview and workspace provenance at stable top-level paths. Group topic notes by purpose in lowercase, hyphenated subdirectories. Give each populated group a `README.md` that states its scope and links to each maintained record with a brief description. Place maintained bundles under their owning group.
- **Format.** Use a single H1 title and nest sentence-case headings one level at a time. Keep shared maintenance guidance in this index. Put file-specific guidance near the top of a record when it is needed. Open topic notes with the current operating decision or investigation status, including verification limits and any reopening conditions. Use descriptive headings for details, bullets for decisions and checks, tables for comparable records, and code spans for literal paths and settings. Link within the workspace using relative paths.
- **Current state.** Give each fact one owner. Distinguish intended settings, observed results, historical findings and pending checks. Date observations, name their sources and record limits or uncertainty. Recheck changeable facts before relying on them.
- **Record boundaries.** Use the installation document for setup and recovery, [history](../history/README.md) for dated work and decisions, and [tasks](../tasks/README.md) for pending actions. Keep applicable operating constraints in the relevant topic. Link to the owning software, automation and configuration notes. Follow the [local evidence rules](../local/README.md) for raw captures and task evidence.
- **Maintained artifacts.** For a directory that owns maintained artifacts, keep the file list, provenance, source and generated file roles, offline verification and retention current in its guide. Identify the authority for live state and link to activation, recovery and approval guidance.
- **Upkeep.** Consolidate repeated material once its owning record preserves the useful facts. Before retiring a note or section, preserve unique findings, decisions and limits, and repair incoming links in the workspace and external documents. Handle retention and disposal through the [evidence completion review](../local/README.md#retention-and-completion-review).

## Find a record

- [Host overview](overview.md) - Host facts and standing operating constraints.
- [Workspace and provenance](workspace.md) - Repository boundaries and adopted guidance.
<<List populated group guides as linked bullets with one short description each.>>
```

## system/overview.md

Fill the host facts for the selected computer. Add links only to existing records and use pending wording for unverified facts or constraints.

For a physical-disk hold, identify the affected device unambiguously and link to its model and serial number in the owning storage note. In that note, record the scope and conditions of any still-applicable approval for the specific device and operation.

For paths with backticks, use a code-span delimiter longer than any run of backticks in the path. Pad both ends inside the delimiter with a space as needed to preserve literal edge backticks or whitespace. Show paths containing a carriage return or newline as JSON strings inside code spans and label them as JSON strings.

```markdown
# Host overview

> This overview is read every time prior to planning or making system changes. Keep it concise. Record the host and workspace facts and standing constraints that matter across system changes. Use one bullet per constraint and mark unknowns explicitly. Link to the owning notes for details needed only on particular tasks.

## Host and workspace

- Host: {{HOSTNAME}}. Administration account: {{ADMIN_ACCOUNT}}. Home: `{{ACCOUNT_HOME}}`.
- Operating system: {{OS_RELEASE}}. Architecture: {{ARCHITECTURE}}.
- Administration workspace: `{{WORKSPACE_PATH}}`.
- Host facts: <<Record the verification date and sources, and identify any facts still unverified.>>

## Operating constraints

<<Add any local constraints that belong in this overview as bullets. State their scope and link to the owning notes.>>
- Before making a system change, recheck the changeable facts that affect the task.
- Before a direct operation on a physical disk, identify it by model and serial number and check applicable holds. Confirm that explicit approval covers the device and operation, and obtain it if missing. Ordinary file access and read-only device inventory follow the existing task scope and applicable holds.

## Where to look next

- [System topics](README.md)
- [Workspace and provenance](workspace.md)
- [Important paths](../paths/README.md)
```

## system/workspace.md

Use the fixed sections below. Add a `Related records` section where it helps readers find additional authoritative records.

```markdown
# Workspace and source provenance

> Maintain this record with verified repository facts and the latest verified adoption. Mark unknowns explicitly. Keep the editable checkout, managed marketplace revision and installed plugin versions distinct. Briefly explain what changed, what was verified, or what was decided so each entry makes sense on its own. Link earlier adoptions and decisions to dated history.

## Workspace repository

- Independent Git root, branch and local author: {{VERIFIED_GIT_STATE_OR_PENDING}}.
- Remote URL, provider, visibility and tracking: {{VERIFIED_REMOTE_STATE_OR_NOT_CONFIGURED}}.
- Authentication manager or configuration reference, without credentials: {{AUTH_REFERENCE_OR_PENDING}}.
- Git publication covers committed changes included in successful approved pushes. Account separately for uncommitted changes, ignored material and the contents of any external installation document. Later commits, pushes and sync enrollment require approval. See the [workspace paths inventory](../paths/workspace.md) for the installation entry and any pending handoff, important ignored locations when applicable, and sync and backup coverage.

## Source provenance

- Current upstream guidance: [workspace recipe](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/guides/computer_workspace/computer_workspace_recipe.md) and [templates](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/guides/computer_workspace/templates/README.md).
- Latest verified adoption: <<Record the pinned source revision, adoption date, applied scope and local deviations. If the exact revision is unavailable, state the retrieval limitation. Link the dated adoption history and preserve earlier decisions there.>>
- Editable checkout: <<Record its verified location and observed revision if applicable.>>
- Installed plugins and managed checkout: <<Link to observed versions and locations if applicable.>>
```

## Optional system topic

Use this for a note in its owning `system/<group>/` directory. Follow the generated system index for shared rules. Use the suggested headings where they fit and add descriptive headings for the subject.

```markdown
# <<Name the system topic>>

## Current state

<<Summarize selected operation, the latest observed state and any constraint that affects use.>>

## Verification

<<Record when and how the relevant state was verified, what remains unverified, and where the evidence or dated results are recorded.>>

## Related records

<<Link to the owning procedures, deployments and pending tasks that apply to this topic.>>
```

## Optional topic directory guide

Use this for `system/<group>/README.md` when a topic directory groups related notes.

```markdown
# <<Name the topic directory>>

<<Summarize what the group owns in one short sentence.>>

<<List the maintained notes and bundles as linked bullets. Give each a short phrase that states what it covers. Add headings only when the group needs them.>>
```

## Optional maintained system artifact guide

Use this for `system/<group>/<bundle>/README.md` when a system topic owns maintained definitions or reproducible outputs. Keep the bundle with its owning group and link to it from the group guide. If the directory also groups related notes, use one README with its purpose, navigation and the artifact sections below. When updating an existing guide, retain its navigation and preserve or repair incoming section links.

For files owned by `automation/` or `config/`, link from the topic to the specific owning record in that directory. Use the [local evidence conventions](artifacts.md#localreadmemd) for raw captures and temporary trials. Include only reviewed material suitable for the repository's visibility and record the actual file roles.

```markdown
# <<Name the artifact bundle>>

<<State its purpose, owning system topic and the authority for live state.>>

## Payload and provenance

<<List the retained files with their role, source and verification date or revision. Identify any generated output and its source files.>>

## Reproduce and verify

<<Describe how to reconstruct and check the output without activating it. Link to the applicable approval, deployment and rollback guidance.>>

## Retention

<<Record what the repository keeps for reproduction or rollback and where any retained private evidence is managed.>>
```
