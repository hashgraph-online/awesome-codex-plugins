# System references

Copy only applicable blocks to the named workspace destinations. Replace placeholders with confirmed facts or explicit unknown/pending state. These are templates, not authorization to execute commands.

## system/README.md

```markdown
# System

- [Host overview](overview.md)
- [Workspace and provenance](workspace.md)

Add storage/network references and navigation when inspected; do not invent an inventory.
```

## system/overview.md

Record confirmed device holds and link to the storage notes that describe their scope and any separately approved operations. Keep device identifiers and permissions specific to this computer.

```markdown
# Host overview

- Host/account/home: {{HOSTNAME_ACCOUNT_HOME}}.
- OS/architecture: {{OBSERVED_OS_ARCH_DATE_SOURCE}}.
- Administration workspace: {{WORKSPACE_PATH}}; see [workspace](workspace.md).
- Protected storage and operational constraints: {{CONFIRMED_BOUNDARIES_OR_PENDING}}.

Before a direct operation on a physical disk, identify it by model and serial number and check applicable holds. Confirm that explicit approval covers the device and operation, and obtain it if missing. Ordinary file access and read-only device inventory follow the existing task scope and applicable holds.

Use [paths](../paths/README.md) and relevant topics on demand; recheck changeable state before changes.
```

## system/workspace.md

```markdown
# Workspace and source provenance

- Independent Git root/branch/local identity: {{VERIFIED_GIT_STATE_OR_PENDING}}.
- Remote URL/provider/visibility/tracking: {{VERIFIED_REMOTE_STATE_OR_NOT_CONFIGURED}}.
- Authentication manager/configuration reference, without credentials: {{AUTH_REFERENCE_OR_PENDING}}.
- Installation document location, management, and any pending handoff: [workspace paths](../paths/workspace.md).

## Source provenance

- Current guidance: [workspace recipe](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/guides/computer_workspace/computer_workspace_recipe.md) and [templates](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/guides/computer_workspace/templates/README.md).
- Latest verified adoption: <<Record the pinned source revision, adoption date, applied scope and local deviations. If the exact revision is unavailable, record the retrieval limitation. Link the dated adoption history and preserve earlier decisions there.>>
- Editable checkout: <<Record its verified location and observed revision if applicable.>>
- Installed plugins and managed checkout: <<Link to observed versions and locations if applicable.>>

Remote backup covers successful approved pushes only; ignored artifacts, uncommitted changes and external installation contents are separate. No automatic future commits/pushes or synchronization enrollment is implied. No template license file or notice is required; preserve source provenance for operational traceability.
```
