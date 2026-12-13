# Navigation and important paths

Copy only applicable blocks to the named workspace destinations. Replace placeholders with confirmed facts or explicit unknown/pending state. In paths.md retain rows for actual locations, remove inapplicable optional rows and repair links to match the adopted layout. A row is not a request to create its destination. These are templates, not authorization to execute commands.

## README.md

```markdown
# {{HOSTNAME}} administration knowledgebase

Start with [operating rules](AGENTS.md) and [host overview](system/overview.md).

- [Installation instructions](installation.md): Keep current as a bullet-led recipe, with dated results/work narratives in references/history; ask the user if unsure whether or how to update it.
- [Configuration](config/README.md), [important paths](paths.md), [system](system/README.md), [software](software/README.md), [automation](automation/README.md).
- [History](history/README.md), [active work](tasks/README.md), [artifact conventions](local/README.md).

installation.md is {{REGULAR_FILE_OR_ABSOLUTE_SYMLINK_AND_AVAILABILITY}}. An external symlink is a local entry point: Git stores only its target path, GitHub cannot serve its contents, and cloning requires separate restoration of the external document. Follow the actual destination instructions/permissions. Generic procedures live upstream; retain essential machine-specific context in the installation document.
```

## Optional README.md addition: Toolkit actions

When Toolkit is available and the workspace actions are generated, add this navigation paragraph to README.md. Omit it otherwise.

```markdown
Toolkit workflows: [workspace action definitions](.codex/toolkit_perform_actions/actions.json) provide `list-tasks`, `reboot-checks`, `spring-clean`, `software-updates` and `wrap-up`. See [usage, modes and boundaries](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md#computer-workspace-actions); task reporting, transition verification, cleanup planning and closeout have different scopes. Read the selected prompt and preserve applicable approval rules.
```

## paths.md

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
