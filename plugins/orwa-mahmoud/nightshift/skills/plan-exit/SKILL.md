---
name: plan-exit
description: Leave the plan room and name the next step toward building what was planned.
disable-model-invocation: true
license: MIT
metadata:
  internal: true
---

The owner typed this command to leave the plan room. Typing it is what closes the room: the host's
prompt hook closes this conversation's room before this skill runs. This skill removes nothing. It reports
whether the room is closed and what comes next.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/plan-exit/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. `$SHIFT` below is the folder of the shift in hand,
`$NS/shifts/<name>/`. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which shift it means (native
Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is (`ns path --list` names
every key). The working directory persists between calls, so never use a bare relative path.

## 1. Check the room

The message that starts `nightshift: the owner left the plan room` came with this command when the hook
closed the room: tell the owner in one line that the plan room is closed and this conversation can build
again. Without that message, look:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" status
```

Each planning conversation has a `Plan room:` line of its own; one bound to another conversation is no
business of this one.

- **No line for this conversation** — it is in no room. Say so in one line.
- **A line bound to this conversation, or one waiting for its conversation** — the command did not reach the host's prompt hook, so the room is
  still open. On Codex the hook runs only after it has been reviewed and trusted. Tell the owner the
  room is still open and give them the terminal exit to run themselves:
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" plan-exit` (native Windows:
  `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" plan-exit`), with the plugin root written out in
  full. Never run it yourself: the hooks refuse it, and the exit is the owner's.

## 2. Name the next step

- The plan has items: the next step is Start with its name — `/nightshift:start <plan>` on Claude Code
  and Cursor, `$nightshift:start <plan>` on Codex. It becomes a shift of its own, beside any other.
- The plan has no items yet: say so. Its discussion is kept in the plan's folder, and entering the plan
  room again goes on from there.

Begin no work in this skill. Building starts when the owner asks for it or starts a shift.
