---
name: loom-setup
description: >
  Use only when the user asks to set Loom up in this repository, or to add,
  update or remove Loom's instruction block. In Claude Code the user runs it
  as /loom:loom-setup; a line saying the block is missing is not a request.
  Writes the short block that says how Loom's code index reaches a session
  into CLAUDE.md (AGENTS.md under Codex). NOT for a Loom that is quiet for
  another reason (loom-status).
disable-model-invocation: true
---

# loom-setup — write Loom's instruction block

An agent follows its project's instruction file and rarely calls a tool on
the strength of a tool listing. Setup writes one short block, between two
markers: Loom's pointers arrive with a prompt, and `loom_code_search` is
for a task they miss. It changes nothing outside the markers, creates the
file when there is none and calls no server.

Run it from the repository; add `--remove` when the user asked to take the
block out:

```bash
LR="${CLAUDE_PLUGIN_ROOT:-$(ls -d ~/.codex/plugins/cache/loom/loom/*/ 2>/dev/null | sort -V | tail -1)}"; sh "${LR%/}/bin/loom-node" "${LR%/}/bin/loom-setup.mjs"
```

It prints one line. Relay it, then tell the user what applies:

- **Written or updated:** which file changed, and that committing it is
  their call: teammates get the block only from a committed file. Do not
  commit it unasked. The block applies from the next session; this one read
  the file at its start.
- **Nothing written:** the install runs in memory mode, whose hooks already
  bring Loom's memory into the session, or no index holds this checkout.
  Nothing to fix; once the repository is indexed, run it again.
- **A marker without its pair:** setup left the file alone. The user deletes
  the stray marker line; do not edit their file unasked.

The file is CLAUDE.md (at the root, or under `.claude/`), or AGENTS.md under
Codex and where CLAUDE.md imports it with a line `@AGENTS.md`. A block that
one of those files already holds stays there.
