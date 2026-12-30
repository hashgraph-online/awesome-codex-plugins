---
name: loom-setup
description: >
  Use only when the user asks to set Loom up in this repository, or to add,
  update or remove Loom's instruction block. In Claude Code:
  /clickhouse-loom:loom-setup. A line saying the block is missing is not a request.
  Prints the short block that says when to search Loom's code index and the
  file it belongs in; writes it only with --write. NOT for a Loom that is
  quiet for another reason (loom-status).
disable-model-invocation: true
---

# loom-setup — Loom's instruction block

One short block, between two markers: when `loom_code_search` is worth a
call. Setup changes no file unless run with `--write`.

Run it from the repository, with the flags the user gave (`--write`,
`--remove`):

```bash
LR="${CLAUDE_PLUGIN_ROOT:-$(ls -d ~/.codex/plugins/cache/loom/loom/*/ 2>/dev/null | sort -V | tail -1)}"; sh "${LR%/}/bin/loom-node" "${LR%/}/bin/loom-setup.mjs"
```

The file is CLAUDE.md, or AGENTS.md under Codex, where CLAUDE.md imports it
or no CLAUDE.md holds text.

Relay its `loom:` lines, and the block in a fenced code block, then:

- **No `--write`:** the user makes the change, or asks you to: then run
  setup with `--write`. Never add `--write` or edit the file unasked.
- **Written, updated or removed:** committing is their call, never yours. It
  applies next session.
- **Block moved out of a CLAUDE.md, or `@AGENTS.md` added:** it kept
  AGENTS.md unread.
- **A file left empty:** setup deletes no file; it is theirs to delete.
- **No block:** memory mode, an unindexed checkout (rerun once indexed),
  or an invalid `server_url` (`/clickhouse-loom:loom-status`).
- **`prompt_pack` named:** search pointers say when to search; setup
  adds no block and shows any to remove.
- **A marker without its pair:** setup changed nothing. The user deletes
  the stray marker.
- **Repository documents off:** relay that `loom:` line as it is; the user
  runs its command in their terminal. Never run it or call
  `code.repo.set_documents`.
