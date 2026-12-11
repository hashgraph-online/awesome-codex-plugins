---
name: stop
description: Issue a stop-work order and stand down recovery while keeping unfinished items open.
license: MIT
metadata:
  internal: true
---

Record a stop-work order for the selected run so the owner can review and resume it later.

Resolve the installed plugin root to an absolute `$NIGHTSHIFT_PLUGIN_ROOT` — `${CLAUDE_PLUGIN_ROOT}`
on Claude Code, `$PLUGIN_ROOT` on Codex when set, otherwise the absolute path this skill was
attached from (`skills/stop/SKILL.md`). Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"` — native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"`
in the PowerShell tool, same verbs — which resolves the host and the workspace; `ns help` lists the
verbs, and `ns bind` prints the six resolved facts (`TASK_ROOT`, `NIGHTSHIFT_WORKSPACE`, `NS`,
`NIGHTSHIFT_PLUGIN_ROOT`, `HOST`, `SOURCE`); `$NS` below is that `NS`. Never a bare relative path: the working
directory persists between calls. Each `$NS/...` path below is where the current layout keeps that file;
`ns path <key>` prints where this workspace keeps it, and `ns path --list` names every key.

Run the trusted helper. Do not write the stop-work order (`ns path stop`) by hand, do not delete the
armed marker (`ns path armed`), and do not kill the watchman (`ns path watchman`) yourself — the
helper selects the run and performs the safe teardown:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" stop-shift
```

The helper writes the selected run's stop-work order with a reason and UTC timestamp, appends
that reason to its shift log (`stopped by owner` when none was given), and kills only a verified
live Nightshift watchman. It does not
remove a shift's armed marker. It drops the run's session claim so the same conversation is not a second
agent on the next Start. Open boxes stay open as the record. Hardhat stays until clock-out writes the
run's `.ended` marker. Reset is the manual escape. The deadline, punch list, rules, parking lot, work
orders, receipts, archives, research, opportunities, and shift history stay on disk. Do not wait for
a later Stop event to write the marker — the helper writes it now.

When the workspace holds several runs, Stop acts on one run: the owner's named run with
`--run <name>` (native Windows: `-Run`), or the run this conversation works on. With several runs and
none named it stops nothing and lists them, and an unknown name is refused the same way: ask which
run the owner means only when the request did not name one, then run Stop for that run. Stopping one
run leaves every other run working. Stopping a shift also stops each of its helpers: the helper gets
its own stop-work order, its worker is ended, and what it left in its worktree stays on disk; the
stop helper prints one `helper <name> <item> <state>` line for each. Stopping the helper's own
run, with `--run`, ends the worker that run records and waits until the process is gone, then
closes the run, because that worker will not clock out. The shift stays armed.

Report the helper's `open-items` count and that the deadline was preserved. A second Stop is safe.

Resume later with Start (`/nightshift:start` on Claude Code, or ask Nightshift to start on Codex).
Start clears the pause markers and begins a new ownership lease. A future preserved deadline
remains the deadline. An expired preserved deadline is not silently renewed: write a new UNIX epoch
to the deadline file (`ns path deadline`), or run Reset then Start.

This works from the bound conversation, from a helper conversation, and when a failed clock-out left a recovery nonce that still fences the recorded conversation.

**Panic form (does not disarm immediately):** from any POSIX terminal,
`touch "$("$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" path stop)"`. In native Windows PowerShell, run
`New-Item -ItemType File -Force (& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" path stop)`. With
several runs, set `NIGHTSHIFT_RUN` to the run first (native Windows: `$env:NIGHTSHIFT_RUN`). That
marker is honored at the next Stop event or watchman wake. Prefer the helper when the model is
stuck — it does not wait for that event.
