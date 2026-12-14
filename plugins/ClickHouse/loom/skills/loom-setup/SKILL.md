---
name: loom-setup
description: >
  Use only when the user asks to set Loom up in this repository, or to add,
  update or remove Loom's instruction block. In Claude Code:
  /clickhouse-loom:loom-setup. A line saying the block is missing is not a request.
  Writes the short block that says when to search Loom's code index into
  the repository's instruction file. NOT for a Loom that is quiet for
  another reason (loom-status).
disable-model-invocation: true
---

# loom-setup — write Loom's instruction block

Setup writes one short block, between two markers: when `loom_code_search`
is worth a call.

Run it from the repository (`--remove` takes the block out):

```bash
LR="${CLAUDE_PLUGIN_ROOT:-$(ls -d ~/.codex/plugins/cache/loom/loom/*/ 2>/dev/null | sort -V | tail -1)}"; sh "${LR%/}/bin/loom-node" "${LR%/}/bin/loom-setup.mjs"
```

Relay its output, then say what applies:

- **Written, updated, removed or deleted:** which file; committing it is
  their call, never yours (teammates get only a committed file). It applies
  next session.
- **A CLAUDE.md deleted or added, the block in AGENTS.md:** the deleted
  file held only the block and kept AGENTS.md unread. The added one imports
  AGENTS.md, which the file named in setup's line kept unread.
- **Nothing written:** memory mode, an unindexed checkout (rerun once
  indexed), or an invalid `server_url` (`/clickhouse-loom:loom-status`).
- **`prompt_pack` named:** search pointers say when to search; setup wrote
  none and removed any.
- **A marker without its pair:** setup left the file alone. The user
  deletes the stray marker; do not edit their file unasked.
- **Repository documents off:** relay the `loom:` line about repository
  documents as it is; the user runs its command in their terminal. Never
  run it or call `code.repo.set_documents`.

The file is CLAUDE.md (at the root or in `.claude/`), or AGENTS.md under
Codex, where CLAUDE.md imports it (`@AGENTS.md`) or none exists. A block
already in one stays there.
