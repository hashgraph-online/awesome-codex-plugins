---
name: reset
description: Drop a shift's runtime markers and deadline after damaged or confusing runtime state, without deleting the owner's work or evidence.
license: MIT
metadata:
  internal: true
---

Reset the runtime mechanics of a shift in the host-opened project, after damaged or confusing runtime
state. It does not delete the punch list, rules, history, or `.nightshift/` itself.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/reset/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace; `ns bind` prints them, and `ns reset-shift --help` explains the command.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" reset-shift --shift <name>
```

`ns status` lists the shifts; with one alone, `--shift` can be left out. Do not delete runtime files by
hand.

It first performs Stop, then removes the deadline, the leftover stop-work order, and the temporary session,
recovery, watchman, lease and lock markers. The punch list with its unfinished items, the rules, receipts,
decisions, snags, shift log, worktrees and everything filed stay. A second Reset is safe.

Report that the deadline was removed and that the records remain. Start goes on with the shift in place and
without a deadline, unless the owner gives a new length.
