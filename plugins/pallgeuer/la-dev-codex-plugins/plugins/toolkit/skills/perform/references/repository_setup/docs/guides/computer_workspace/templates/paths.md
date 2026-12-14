# Paths inventory

Use the [template conventions](README.md#template-conventions). Create the index and a workspace topic. Add other topics only for locations the workspace actually records. Move an existing flat inventory by purpose, account for every old row, and repair incoming links, including links in external documents. Preserve verified ownership, activation, sync and backup boundaries.

## paths/README.md

```markdown
# Important paths

Use this inventory to find important locations, their purpose, and how they are managed or protected. Put reproducible procedures in the installation recipe and current settings or results in their owning notes.

## Find a location

- [Workspace and installation](workspace.md)
- <<Add links only to populated topics. Use storage.md for storage, diagnostics and backup, network.md for network and remote access, desktop.md for desktop and session, and software.md for applications and runtimes.>>

## Maintain the tables

- Group locations by purpose. Use a directory row when its contents share a lifecycle. Give a source, deployed copy, symlink, or target a separate row when ownership, activation, sync, or backup coverage differs. Ordinary workspace files inherit their containing directory's rules. Include important external paths and enough context to identify their owners.
- **Path.** Use a code span for each path, separated by a comma and space. Spaces stay inside the span. Use `./` relative to the workspace root, `~/` for the relevant account home, and `/` for an absolute path. End known directories with `/`. Show remote paths as `host:/path/`, or `host:~/path` when the account is clear. In rows spanning hosts, prefix every path with its host.
- **Patterns.** Use wildcard or brace notation for related paths with shared rules. Label patterns in the purpose column. If a location derives from configuration, use a named base such as `<manifest-directory>/.example-*.lock` and identify the base in the row or linked reference. Use longer runs of backticks to delimit inline code spans that contain backticks, and escape literal pipes as `\|` even inside a code span.
- **Purpose.** Identify what the location contains or does. Put labels and qualifications here instead of adding prose to the path cell.
- **Management, sync and backup.** Name the owner or manager, activation or deployment boundaries where relevant, and the verified coverage of Git, sync, and backup separately. Record unknown coverage explicitly. An ignored path or a synced copy does not establish an independent backup.
- **Reference.** Link to the authoritative notes for procedures, current settings or verification. Keep host paths in code spans and choose links that work in the destination collection.
- Within each table, order rows by the first displayed path, case-insensitively. Keep the paths within each row in their intended order. When available, use `la-dev-markdown-tables --check --sort-by 'Path=workspace-path'` with explicit topic files, or `--write` to apply the sort. Omit this index from the file list.
```

## paths/workspace.md

```markdown
# Workspace and installation

| Path | Purpose | Management, sync and backup | Reference |
| --- | --- | --- | --- |
| `./installation.md` | Installation document entry | <<State whether it is a regular file or a link. For a link, identify the absolute target and its separate management, restoration and backup boundaries.>> | [Local installation entry](../installation.md) |
| `{{WORKSPACE_PATH}}/` | Administration workspace | <<State Git publication and sync coverage.>> | [Workspace](../system/workspace.md) |
```

Group root files and ordinary topics under the workspace row unless a distinct rule warrants a separate entry. Add workspace-owned locations such as the scratchpad, ignored evidence, repository configuration or deployed helper destinations only when applicable. When installation.md links outside the repository, add a portable reference to the document if one is available and appropriate for the workspace's readers.

## Optional workspace section: Pending installation document

Use this section in place of the normal installation row while the confirmed external target is unavailable, including for a dangling link. Point the root README installation row here. Link a verified temporary note when available and follow the [handoff procedure](../computer_workspace_recipe.md#4-connect-the-installation-document-early) before restoring normal navigation.

```markdown
## Pending installation document

- Intended absolute target: `{{INSTALLATION_TARGET}}`.
- <<State the verified resumption condition and link any available temporary note.>>
```

## Additional topic inventories

Use the same four columns. Choose a small number of tables with descriptive headings when a topic has several distinct groups. Keep examples and inapplicable rows outside generated files.

```markdown
# <<Name the topic>>

| Path | Purpose | Management, sync and backup | Reference |
| --- | --- | --- | --- |
| <<Enter a path or path list using code spans.>> | <<Describe the purpose.>> | <<Record the management, sync and backup boundaries.>> | <<Link the authoritative reference.>> |
```
