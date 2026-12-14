# Navigation and important paths

Use the [template conventions](README.md#template-conventions). Copy only the blocks that apply. Use the existing layout and relevant records to resolve destination links.

## README.md

Retain rows for records that exist. If the external installation document is unavailable, use the pending installation row below. Add the optional note and navigation rows only when applicable.

```markdown
# {{HOSTNAME}} administration knowledgebase

Use [AGENTS.md](AGENTS.md) for workspace rules. See the [human overview](overview.md) for an introduction.

| Find | Reference |
| --- | --- |
| Machine installation instructions | [Installation](installation.md) |
| Important locations, management, and sync or backup coverage | [Paths](paths.md) |
| Host facts, operational constraints, and workspace provenance | [System](system/README.md) |
| Settings stored in `config/` and how they take effect | [Configuration](config/README.md) |
| Applications and current preferences | [Software](software/README.md) |
| Helper sources and deployments | [Automation](automation/README.md) |
| Decisions and completed work | [History](history/README.md) |
| Outstanding work and recurring maintenance | [Tasks](tasks/README.md) |
| Evidence and retention guidance | [Local evidence](local/README.md) |
```

## Optional README.md installation row: Pending external document

Use this row in place of the installation row while the target is unavailable. Record any verified temporary note in the paths handoff.

```markdown
| Machine installation instructions (external handoff pending) | [Location and handoff](paths.md#pending-installation-document) |
```

## Optional README.md note: Available external installation document

Add this note after the navigation table if the installation entry is an available external symlink.

```markdown
The installation entry opens an external document. See [Paths](paths.md) for its location, management, and restoration.
```

## Optional README.md addition: Toolkit actions

Append this paragraph when Toolkit is available and the workspace actions are generated.

```markdown
See [Tasks](tasks/README.md) for task reporting and transition checks, and [workspace action definitions](.codex/toolkit_perform_actions/actions.json) for the available Toolkit workflows. See the [workspace action guide](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md#computer-workspace-actions) for their modes and approval boundaries.
```

## Optional README.md row: Maintainer extension

Add this row to the navigation table when the user has enabled the maintainer extension and its index exists.

```markdown
| Maintainer feedback and active upstream work | [Upstream backlog](upstream/README.md) |
```

## paths.md

This base block uses legacy brace placeholders for some drafted descriptions. Fill them from verified facts and approved choices, following the recorded ownership and availability. The workspace entry also covers `overview.md`. Use the pending handoff section below in place of the installation row while the external target is unavailable.

```markdown
# Important system paths

Location, purpose, ownership/activation and sync/backup boundaries. Current settings, validation history and reusable procedures belong in the linked authoritative notes. Native application stores and credentials remain with their existing owners.

Use a directory entry when its contents share management and lifecycle rules. Give a file its own entry when its ownership, activation or sync/backup boundary needs separate explanation. Ordinary READMEs and topic files belong in their directory's reading map, not separate rows here. Add only verified locations and keep this inventory current when their purpose or management changes.

AGENTS.md, README.md, paths.md and .gitignore are covered by the workspace entry. Topic/index files inherit their containing directory's policy unless a real exception warrants its own row. Git publication covers successful approved pushes only, not uncommitted changes or independent backup.

Retain only adopted locations that actually exist. Maintenance policy and checker are independent of Toolkit; Toolkit action configuration requires its available integration; source folders require real approved work; upstream/ requires explicit maintainer opt-in. Track maintained sources and definitions, not credentials or generated runtime state. Record actual live destinations separately when their ownership or activation differs from the source directory.

| Path | Purpose | Management, sync and backup | Reference |
| --- | --- | --- | --- |
| {{WORKSPACE_PATH}} | Independent administration knowledgebase, operating instructions and main navigation | {{GIT_REMOTE_BRANCH_AND_MANUAL_PUSH_STATE}} | [Workspace](system/workspace.md), [instructions](AGENTS.md), [navigation](README.md) |
| {{WORKSPACE_PATH}}/installation.md | Standard installation-instructions entry; {{REGULAR_FILE_OR_ABSOLUTE_TARGET}} | {{DOCUMENT_AVAILABILITY_MANAGEMENT_AND_BACKUP}}; an external target is restored and managed separately from the tracked symlink | [Local entry](installation.md) |
| {{WORKSPACE_PATH}}/system/ | Current host facts, operational constraints and workspace provenance | Tracked references; recheck changeable facts and distinguish adopted revision from source-checkout revision | [System](system/README.md), [host overview](system/overview.md), [workspace](system/workspace.md) |
| {{WORKSPACE_PATH}}/software/ | Current configuration/preferences for deliberately managed applications | Tracked references; native configuration, data and credentials stay with their existing owners | [Software](software/README.md) |
| {{WORKSPACE_PATH}}/automation/ | Grouped owned helper sources, conventions and actual deployment records | Tracked references; distinguish maintained sources, live links/copies and activation state | [Automation](automation/README.md) |
| {{WORKSPACE_PATH}}/config/ | Authoritative user-selected workspace/helper policy | Tracked defaults with explicit selection and one activation model per file; native application settings remain native | [Configuration](config/README.md) |
| {{WORKSPACE_PATH}}/history/ | Dated decisions, completed work and verification | Tracked records grouped into populated year folders; current state belongs in topic references | [History](history/README.md) |
| {{WORKSPACE_PATH}}/tasks/ | Active work, blockers and precise resumption conditions | Tracked records; close resolved tasks after preserving useful results | [Tasks](tasks/README.md) |
| {{WORKSPACE_PATH}}/local/ | Task evidence and rollback artifacts | Root README belongs in Git; all other contents ignored; Git exclusions provide no backup, so consult recorded policy; retain for concrete needs/checkpoints | [Conventions](local/README.md) |
| {{WORKSPACE_PATH}}/.codex/ | Repository-local configuration, accepted project command rules and computer-workspace Perform actions | Tracked project configuration/definitions; separate from user-level Codex authentication/runtime state; preserve unrelated settings and record only accepted integrations | [Configuration](.codex/config.toml), [workspace actions](.codex/toolkit_perform_actions/actions.json) |
| {{WORKSPACE_PATH}}/automation/scripts/ | Small owned helper sources | Tracked sources; live symlinks or reviewed deployed copies documented separately | [Source/deployment conventions](automation/README.md) |
| {{WORKSPACE_PATH}}/automation/launchers/ | Owned launcher sources | Tracked sources; platform-specific content only when needed; source edits do not imply deployment | [Source/deployment conventions](automation/README.md) |
| {{WORKSPACE_PATH}}/automation/services/ | Owned service/schedule definitions | Tracked sources; deployment, reload and activation separately controlled | [Source/deployment conventions](automation/README.md) |
| {{WORKSPACE_PATH}}/automation/tests/ | Meaningful isolated helper checks | Tracked tests; generated output excluded | [Helper conventions](automation/README.md) |
| {{WORKSPACE_PATH}}/upstream/ | Explicitly enabled maintainer proposals and their status | Tracked records; patch preparation, publication and adoption are separate scopes | [Maintainer guidance](upstream/README.md) |

Documentation root/instructions: {{ACTUAL_DOCUMENTATION_ROOT_AND_INSTRUCTIONS_OR_PENDING}}. Add relevant executable, configuration, data and backup locations only after verification; date changeable facts. Group locations with shared ownership/lifecycle when that makes their relationship clearer, while retaining distinct entries for meaningful exceptions. Do not copy another machine's path inventory or infer sync/backup coverage.

```

## Optional paths.md section: Pending installation document

Add this section while a confirmed external target is unavailable, including when `installation.md` is absent or dangling. If a verified temporary note exists, link it here. Follow the [recipe's verified handoff steps](../computer_workspace_recipe.md#4-connect-the-installation-document-early) to restore the normal installation links and keep any retained temporary note discoverable.

```markdown
## Pending installation document

- The intended absolute target is `{{INSTALLATION_TARGET}}`.
- <<State the verified resumption condition.>>
```
