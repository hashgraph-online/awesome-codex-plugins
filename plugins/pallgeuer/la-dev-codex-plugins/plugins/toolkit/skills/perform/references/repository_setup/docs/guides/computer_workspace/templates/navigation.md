# Workspace navigation

Use the [template conventions](README.md#template-conventions). Copy only the blocks that apply. Use the existing layout and relevant records to resolve destination links.

## README.md

Retain rows for records that exist. If the external installation document is unavailable, use the pending installation row below. Add the optional note and navigation rows only when applicable.

```markdown
# {{HOSTNAME}} administration knowledgebase

Use [AGENTS.md](AGENTS.md) for workspace rules. See the [human overview](overview.md) for an introduction.

| Find | Reference |
| --- | --- |
| Machine installation instructions | [Installation](installation.md) |
| Important locations, management, and sync or backup coverage | [Paths](paths/README.md) |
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
| Machine installation instructions (external handoff pending) | [Location and handoff](paths/workspace.md#pending-installation-document) |
```

## Optional README.md note: Available external installation document

Add this note after the navigation table if the installation entry is an available external symlink.

```markdown
In the local workspace, the installation entry opens an external document. See [workspace paths](paths/workspace.md) for its location, management, and restoration. Use a portable reference there when reading from another device, if one is available.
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
