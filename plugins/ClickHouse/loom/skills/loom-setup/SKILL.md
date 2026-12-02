---
name: loom-setup
description: >
  Use only when the user asks to set Loom up in this repository, or to add,
  update or remove Loom's instruction block. In Claude Code the user runs it
  as /loom:loom-setup; a line saying the block is missing is not a request.
  Writes the short block that says how Loom's code index reaches a session
  into the repository's instruction file. NOT for a Loom that is quiet for
  another reason (loom-status).
disable-model-invocation: true
---

# loom-setup — write Loom's instruction block

Setup writes one short block, between two markers: when `loom_code_search`
is worth a call, by whether a prompt gets Loom's pointers. It calls no
server.

Run it from the repository; add `--remove` when the user asked to take the
block out:

```bash
LR="${CLAUDE_PLUGIN_ROOT:-$(ls -d ~/.codex/plugins/cache/loom/loom/*/ 2>/dev/null | sort -V | tail -1)}"; sh "${LR%/}/bin/loom-node" "${LR%/}/bin/loom-setup.mjs"
```

It prints one line. Relay it, then tell the user what applies:

- **Written or updated:** which file changed, and that committing it is
  their call: teammates get the block only from a committed file. Do not
  commit it unasked. The block applies from the next session.
- **A CLAUDE.md deleted or added:** AGENTS.md holds the block. The deleted
  file held only the block and kept AGENTS.md unread. The added one imports
  AGENTS.md, which the user's own CLAUDE.md above the checkout, or
  CLAUDE.local.md, kept unread. Both changes are theirs to commit.
- **Nothing written:** the install runs in memory mode, or no index holds
  this checkout. Once the repository is indexed, run it again.
- **A marker without its pair:** setup left the file alone. The user deletes
  the stray marker line; do not edit their file unasked.

The file is CLAUDE.md (at the root or under `.claude/`), or AGENTS.md under
Codex, where CLAUDE.md imports it (`@AGENTS.md`) and where the repository
has no CLAUDE.md. A block one of those files already holds stays there.
