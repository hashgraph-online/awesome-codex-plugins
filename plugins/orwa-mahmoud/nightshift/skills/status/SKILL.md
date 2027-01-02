---
name: status
description: Read-only shift status covering items, parked decisions, snags, the deadline and STOP or stall state; starts no work.
license: MIT
metadata:
  internal: true
---

Report the shift status for the host-opened project **without starting or changing anything** —
this is read-only. Modify no file, begin no work.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/status/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. `$SHIFT` below is the folder of the shift in hand,
`$NS/shifts/<name>/`. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which shift it means (native
Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is (`ns path --list` names
every key). The working directory persists between calls, so never use a bare relative path.

## 1. Run the two read-only inspectors

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" status
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" doctor
```

`ns status` prints a `shift <name>` line per shift (its state, open item and deadline), then every fact of
one: its items, parked decisions, snags, deadline, whether a watchman watches it, its branch and worktree,
what a shift at work uses of the computer, and a line for each agent with its role, its item, how far it is,
what still waits to be merged, and why a worktree stays. `ns computer-use --shift <name>` adds the highest
figures, of a finished shift too, and `--project-total` in place of `--shift <name>` gives the whole project
and each of its shifts. With several shifts and none named it stops after the list: run
`ns status --shift <name>` for the one the owner means, or for each that is at work. `ns doctor` adds the
checks Status cannot make safely on its own, and every Warning about a path that is not a usable file.

## 2. Render, never re-derive

Every number and every name above is already computed. Do not count boxes, subtract a deadline from
the clock, read a marker, or work out what a state means: the fact lines carry their own meaning
where there is one to carry.

Do not reimplement liveness, do not read the runtime-owned lease file directly, and never re-derive
policy precedence. The inspectors validate through the shared library, classify the recorded pid
and the watchman pid themselves, and never print a session id, a session scope, or an ownership
capability.

Write a compact, glanceable summary in plain language. Lead with what matters tonight — that is
your judgement, and the only judgement this skill asks for. What the facts say is not. Name agents by role
and item ("the Reviewer of item 3"). A paused shift is whole, and Start goes on with it in place.

**Relay every Warning either inspector prints.** Each one is a real finding: a planted symlink
where a marker should be is not an empty night, a malformed work mode is not a working site, and a
failed clock-out is not a finished shift. Say what it means for the owner and name the confirm
action the inspector offers. Never soften a warning into silence.

Do not print a project tool's raw output, credentials, raw evidence, a session id, or a transcript
path. The inspectors do not emit them; do not go looking.

**Messages.** To ask or answer a shift at work, pipe the text to `ns send-message --shift <name>`; it
prints the shift's messages file. The Coordinator replies there under `## Agent · <time>` after its next
tool call; read and relay the reply on the owner's next turn.

**Reviewing work.** When the owner comments on a finished item, accepts it or sends it back, record it in
their name with `ns review` (`ns review --help` has the forms), never by editing the receipt. Sent back, it
becomes an item of the next shift, of a plan, or of the shift at work.

The project inventory (Doctor describes it) is a separate report the owner asks for by name.
Status never prints it unasked — a table of packages is not a glance.

End the report with this line, once (`$nightshift:open` on Codex):

The same records open in the app: `/nightshift:open`.
