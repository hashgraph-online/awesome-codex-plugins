---
name: schedule
description: Print the launchd, cron or Task Scheduler config that starts a shift at a fixed time; registers nothing.
license: MIT
metadata:
  internal: true
---

Get a shift of the host-opened project ready to start on a clock, then hand the owner the config. Work
through these in order; each one is a check the owner would otherwise discover at 4am.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/schedule/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which
shift it means (native Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is. The
working directory persists between calls, so never use a bare relative path.

No `$NS/` — stop and point at Setup (`/nightshift:setup` on Claude Code and Cursor, `$nightshift:setup` on
Codex).

## 1. Which shift, and is its work queued?

A scheduled start works one shift's punch list and **promotes nothing**: plans, orders and drafts stay
exactly where they are. `ns status` lists the shifts with their open items.

- **A shift with open work** — that is the one. When several have some, ask which.
- **A waiting plan** — make its shift now, without starting it:
  `ns start-shift --plan "<name>" --host <host> --for-later` moves it into `shifts/` and prepares its
  worktree. Stop before Start's "Create the marker", and schedule that shift.
- **Nothing** — say so plainly and offer the ways to fix it: compose a shift with Hunt (answer **later**,
  not **now**), or put drafts into a plan (`ns draft plan <id> --plan "<name>"`). Never schedule an empty
  list without saying it will do nothing.

Use `NIGHTSHIFT_SHIFT=<name>` on every command below. The printed entry carries that name, so the start at
4am finds the same shift.

When the shift is already armed, stop here: it is working or its state is stale. Report that and point the
owner to Status. Scheduling never arms anything; the scheduled start does.

## 2. Check, then print

Ask for the time if the owner has not given one — 24-hour `HH:MM`, local:

```bash
NIGHTSHIFT_SHIFT=<name> "$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" schedule --preflight
NIGHTSHIFT_SHIFT=<name> "$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" schedule --at <HH:MM>
# Codex projects add: --agent '<the Codex launch command from references/hosts/codex.md>'
# Linux user timers:  --target systemd
```

The preflight checks the agent's program, its permissions, the workspace, the rules, the queued work and
the entry's syntax. Relay each `FAIL` and `WARN`, and print no entry over a `FAIL`.

**Will the permissions hold?** A scheduled start is headless and cannot answer a prompt. On Claude Code pass
on the preflight's warning once when no frictionless grant is found; the owner sets permissions in the host.
On Codex the grant travels in the command itself: pass the owner's Codex launch command, as
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/hosts/codex.md` spells it, through `--agent`.

Show the output as it comes. On native Windows it is a Task Scheduler task. `--list` shows what
is already registered for this project; `--remove` prints the command that unregisters it. The
generator refuses to hand over a second entry where one exists.

**Install nothing.** The owner runs the command it prints, or does not.

## 3. Close

Say where the output of each start will land, as the command printed it, and mention once that
`ns schedule` runs from a terminal with no session and spends no model tokens. An entry printed by an
earlier version may call a command that is gone: Doctor names it, with what to write instead.

For a cadence kept as a record of its own, `ns schedule add --plan "<name>"` (or `--prompt`, `--clean`) with
its `--help`; `ns schedule list` shows them and their past runs.

**Run one now.** There is no command for it: do what the schedule does, and record the run. `ns schedule show
<id>` says what that is, and `ns schedule list --schedule <id>` whether its last run is still going; ask before
starting a second one beside it. For a plan, start the plan with Start, then
`ns schedule add --schedule <id> --shift <shift>`. For a prompt, `ns schedule add --schedule <id>` first, do
the prompt in the schedule's project, then `ns schedule change --start <run> --outcome done --ended <UTC time>`,
or `failed`. For a cleanup, run `ns clean` with the schedule's own `--preview` or `--apply` and record it with
`--outcome done`. A schedule of the owner's own, in no project, needs `--scope person` on each. The schedule
keeps its next time.
