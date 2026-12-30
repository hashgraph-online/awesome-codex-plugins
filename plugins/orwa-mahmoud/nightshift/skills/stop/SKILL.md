---
name: stop
description: Issue a stop-work order that pauses a shift and stands down recovery; its folder and unfinished items stay, and Start resumes it.
license: MIT
metadata:
  internal: true
---

Record a stop-work order for a shift, so the owner can review it and resume it later.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/stop/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace; `ns bind` prints them, and `ns stop-shift --help` explains the command.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" stop-shift --shift <name> --reason "<the owner's reason, when they gave one>"
```

The shift is the one the owner names, or the one this conversation works on. Without `--shift` the command
stops the only shift there is; with several it stops nothing and lists them. Ask which one only when the
request did not say. Other shifts go on working.

Do not write the stop-work order (`ns path stop`) by hand, delete the armed marker (`ns path armed`) or
kill the watchman yourself: the command writes the order with its reason and time, stops the shift's agents
(one `agent <name> <item> <state>` line each) and its watchman, and lets this conversation go. What an
agent left in its worktree stays on disk. The guard holds until the session clocks out.

**A stop is gentle.** A running command finishes, the guard refuses anything new but the wrap-up, and then
the agent ends. Relay each `stopping` line: who still works, on which command and for how long. The shift is
paused once they have left; do not wait for them. When this conversation works the shift, commit the work in
hand as a `wip:` commit, then end your turn. When the owner wants no waiting, say which commands would be cut
off and may be left half done, and only on their yes run the same command with `--now`. That ends the agents
Nightshift started. A conversation a person opened is only theirs to interrupt, with Stop in it.

`clocked out no conversation was at work on it` means nobody was left to do that, so the shift is off
already. `watchman left to the stop-work order` means that your host's sandbox hides the watchman: it
stands down by itself.

**A stop is a pause.** A shift with items left keeps its whole folder, worktrees, branch, deadline and
receipts, and nothing is filed. Report the `open-items` count, and that Start goes on with it in place
(`/nightshift:start` on Claude Code and Cursor, `$nightshift:start` on Codex). A deadline still ahead
holds; one that passes meanwhile is dropped at Start, which takes a new length only from the owner. A
second Stop is safe and changes nothing.

To end one agent and leave the shift working, pass its name as `ns status` prints it:
`ns stop-shift --shift <agent> --reason "stuck: <what you saw>"`. One stuck in a command needs `--now`.

**From a terminal, without an agent:** the same `stop-shift` command, or, when nothing else answers,
`touch "$(NIGHTSHIFT_SHIFT=<name> "$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" path stop)"`. In native Windows
PowerShell, set `$env:NIGHTSHIFT_SHIFT`, then run
`New-Item -ItemType File -Force (& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" path stop)`. That file
alone is honoured at the next stop event or watchman wake; the command does not wait for either.
