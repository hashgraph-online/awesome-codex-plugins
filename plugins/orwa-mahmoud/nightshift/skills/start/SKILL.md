---
name: start
description: Begin the shift from the punch list with no prompts, so scheduled and headless runs behave like interactive ones.
license: MIT
metadata:
  internal: true
---

Start a Nightshift run in the host-opened project.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path.
On Claude Code that is `${CLAUDE_PLUGIN_ROOT}`, on Cursor `${CURSOR_PLUGIN_ROOT}`, and on
Codex `$PLUGIN_ROOT` when set. A skill loaded from a copy another host installed is the
wrong runtime — use the copy under this host's plugins directory. When none of those is
set, use the absolute path this skill was attached from (`skills/start/SKILL.md`). Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"` — native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"`
in the PowerShell tool, same verbs — which resolves the host and the workspace; `ns help` lists the
verbs, and `ns bind` prints the six resolved facts (`TASK_ROOT`, `NIGHTSHIFT_WORKSPACE`, `NS`,
`NIGHTSHIFT_PLUGIN_ROOT`, `HOST`, `SOURCE`); `$NS` below is that `NS`. Never a bare relative path: the working
directory persists between calls. Each `$NS/...` path below is where the current layout keeps that file;
`ns path <key>` prints where this workspace keeps it, and `ns path --list` names every key.

When a verdict names your host — permission modes, resume commands, the sandbox and identity
rules that belong to it — open
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/hosts/<host>.md` for the host you are on,
and no other. Not before a verdict names it.

## 1. Preflight — one helper, one verdict per line

**With work in the selected punch list, this command asks nothing.** It reads the list, arms
the site and works. A scheduled start or revival already selects its run. When no run is
selected and one run has open work, preflight resumes that run, the only one it could mean: it
prints one `ok run` line naming it, and every later verdict in that preflight is for that run. Set
`NIGHTSHIFT_RUN` to that name for every command after it (native Windows: `$env:NIGHTSHIFT_RUN`).
When several runs have open work, preflight lists only those. Finished runs are never listed.
When there is no open work, Start looks at waiting plans, staged drafts and pending Hunt orders
and asks which to promote.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --host claude
```

Pass the host you are actually running on (`claude`, `codex`, or `cursor`). Every line it prints is
one verdict, and it explains itself:

- **`ok <topic> <detail>`** — a resolved fact. Report it if the owner asked; otherwise continue.
- **`warn <topic> <detail>`** — say it once in plain English, then arm anyway. The choice stays the
  owner's.
- **`refuse <topic> <detail>`** — do not arm. Print the `explain` and `repair` lines that follow it
  verbatim and stop.

Exit status 0 means the shift may arm; non-zero is a refusal; 2 is a usage error in the call you
just made. An `explain` line says what the verdict means and a `repair` line is the exact action —
relay them, do not restate them, and never invent an explanation the helper did not print.

On `refuse run-selection`, show each `ok run` line and ask once which of those runs to resume.
If every listed run is armed, report that and stop. Once the owner names a run, rerun preflight
and all subsequent commands with `NIGHTSHIFT_RUN=<name>` set. On native Windows, set
`$env:NIGHTSHIFT_RUN` to the name. The usual preflight checks decide whether that run can arm.
A run the caller already named stays the run this Start checks.

Before relying on an approval the punch list or its plan carries, run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" verify`. Relay each `enforced` line verbatim and do not arm
while the command exits 3: an action the rules' `signing.require` names does not verify. Report
`unknown`, `invalid`, `revoked`, `disputed` and `stale` lines once in plain English and arm
anyway; an `unsigned` line is ordinary unless the rules require that action signed. Never read a
verified line as proof that the clone holds every approval or revocation.

Two rules are policy rather than mechanics, so they are yours to hold whatever a verdict says:
never kill a live watchman and never start a second shift beside one; and never clear `STOP` or
invent a time budget for a paused shift whose deadline has passed.

## 2. The punch list is the shift

**Inspect capabilities in the skill.** Read manifests, lockfiles, and `## Gates` in the work
target. `$NS/run/capabilities.json` is a cache the model may update after a successful tooling commit
only; no detector is required.

**Permission gaps are parked, never asked.** Run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" preflight-needs` against every item now in
`## Items`. For each item with a gap, run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" park-needs` to record the missing category as a decision,
then append one `$NS/run/shift-log.md` line listing
every gapped item. Work everything else.

If `$NS/punch-list.md` has at least one open `- [ ]` under `## Items`, that is the work — start it.
Do not promote, cut, or add anything: parked orders and drafts stay exactly where the owner left
them. An empty `## Items` section still keeps the Shift contract and Gates; they bind whatever Hunt
or Start cuts next.

**Resume the active product cycle before rediscovery.** When the open item is product evolution,
inspect `$NS/product/opportunity-map.md` for its single `Status: building` entry before doing new research
or selecting work. Its `Next` action and `Verify remaining` are the continuation point. More than
one building entry is inconsistent state: keep the earliest one active, mark the others
`candidate`, record the repair in `$NS/run/shift-log.md`, and continue.

**Only when the punch list is empty, offer what is staged.** The `ok staged` verdict already counts
the plans in `$NS/staging/plans/`, the orders in `$NS/staging/work-orders.md` and the drafts
`ns draft list` prints, most urgent first. Read them (a file that is not there holds nothing), show
what they hold in one short list, plans first by name with their open items, and ask which to work
now. An idea is not worked out yet: offer it to the plan room, never to a shift.

**A plan is cut whole.** A plan file is a complete punch list: its contract, gates, plan notes and
items. The plan's title line, `# Punch List — <name>`, names the shift, and Archive files it under
that name.

When the workspace keeps runs (`ns path punch-list` names a file under `runs/`), a plan becomes a run
of its own. Run `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-run --plan "<name>" --host <host>`: it
claims the run's folder, writes the plan into that run's punch list, gives the run its own git
worktree, and prints `ok run <run>`; relay its `warn` and `refuse` lines as the preflight's. Then
continue this Start for that run, prefixing every `ns` command with `NIGHTSHIFT_RUN=<run>` (native
Windows: set `$env:NIGHTSHIFT_RUN` first) and working in the worktree its `ok worktree` line names.

When Git shares the site's plans, `start-run` leaves the plan where it is as the team's record and
prints that the run works from its own copy; teammates keep reading and editing the plan while the
run works. A teammate's run of the same plan, pulled through Git, is never taken over: each runner's
run has its own folder.

When the plan came from teammates, show the runner what the run will execute before starting it,
and wait for their yes: the plan's gate commands, the effective `shift.prepare` and verification profile
(`ns shift-policy resolve --table`), and whether `baselineGates` runs the gates before arming.

The branch is the runner's to name. When the owner has not said, ask which branch the run works on:
the current one, an existing work branch, or a new one, and pass it with `--branch <name>`. A new
branch starts from the remote's default branch. Without `--branch` the run gets a branch of its own.
Git refuses a branch another worktree already holds; relay its message.

When the owner names their own settings for the run ("with my settings", "use bob's settings"),
add `--settings <name>`: the run reads `settings/<name>.json` over the team's rules for that run
alone. A file that is missing or cannot be read is refused with the reason; relay those lines and
stop.

When the owner asks for the plan to run **in the background** ("start it in the background", "run it
on its own"), add `--background` and stop after relaying its lines: it arms the run, starts a
headless worker on it and the run's watchman, so this conversation stays free. Running `start-run`
again for the same plan finishes a run that stopped part way, and never starts a second worker while
one is alive.

In a workspace that keeps one shift, the plan replaces `$NS/punch-list.md` and is removed from
`$NS/staging/plans/`: move the file over the punch list, never copy it. If the punch list still
holds ticked items that Archive has not filed, run Archive first so they are filed with their
shift; nothing in the old list is dropped.

For drafts, on the owner's choice, put them into a plan and start that plan:
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" draft plan <id>,<id> --plan "<name>"`. It carries every line of each
draft, marks it planned and links the two, so nothing waits in two places. In a workspace that keeps
one shift, `--punch-list` puts them under `## Items` instead. An imported draft (`Status: proposed`
and a canonical `Source:` GitHub URL) goes the same way. A flagged import stays refused unless the
owner overrides after seeing the flags. An order is **cut — moved, never copied**: the item goes
under `## Items` and leaves the file it came from. From a work order, remove the whole `## Work order` section
(heading, hours, and item), not just the checkbox, then write `$NS/run/deadline` as a UNIX epoch from
the recorded hours (`now + hours*3600`; compute now with `date +%s` on POSIX, or
`[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()` on native Windows); an order marked finite with no hours writes no
deadline. A product-evolution item gets its notebook first: `ns scaffold product` creates
`$NS/product/opportunity-map.md` and `$NS/product/product-research.md` and keeps any already there.

If the punch list is empty and nothing is staged, stop and say so: Setup if the project is new,
Hunt to compose a shift, or write an item by hand. Give host-native invocation when needed: slash
commands on Claude Code, or ask Nightshift for the named skill on Codex.

The working tree should be clean enough to commit per item; warn if it is not.

## 3. Deadline — read, never asked

The deadline value is decided when the work is composed (Hunt's cut, the owner's own edit, or
Start's own start-defaults), never asked here. **The deadline is cleared only if it has already passed** — the preflight does that, because a shift that reached the whistle
would otherwise clock tonight out at zero items. A deadline still in the future is tonight's plan and is kept.

Act on the deadline verdict:

- `ok deadline <epoch> (policy …)` — the shift policy is the authority. Write that epoch to
  `$NS/run/deadline`.
- `ok deadline <epoch> (file …)` — keep the file as it is and record that epoch as the policy's
  `deadlineEpoch`, logging the adoption in `$NS/run/shift-log.md`. Never delete the marker.
- `ok deadline none (finite list …)` — correct. Their natural end is the last tick, and a stuck run
  is red-flagged in the shift log and held for review.
- `refuse deadline` — an `Ending: open-ended` marker with no clock. Refuse to start, say so in one
  line, and point at Hunt, which asks for hours; never invent a number.

One deadline governs the whole shift: finite items first, the walkthrough soaks up the rest.

## 4. Arm the gate

Every check has passed and the work is known, so the shift begins here. First record tonight's
snapshot, the contract and items the shift starts with, now that any cut item is in the list; the
gate records every later change to them:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --phase snapshot
```

Relay a `warn` line once and arm anyway; a composed shift keeps the policy it already has, and a
stopped shift started again keeps the one it ran with, which the preflight brought back. Then give
a shift with `shift.isolation` set to `worktree` its own worktree:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --phase worktree
```

`ok worktree <path> branch <branch>` names where this shift works: do every item there, with
commands run inside that path and files edited under it, never in the owner's checkout. `ok worktree
none`, `host` or `not-applicable` means the shift works in the work target as usual. A `refuse` whose
detail says `prepare exited` left the worktree and its branch in place: read that output, fix the
failure in the worktree, and run this phase again. Any other `refuse` arms nothing: relay its lines
and stop. Then create the marker:

```bash
touch "$("$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" path armed)"
```

Native Windows:

```powershell
New-Item -ItemType File -Force (& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" path armed) | Out-Null
```

**This, and nothing else, is what puts a session on shift.** Until it exists the punch list is an
ordinary to-do file: the clock-out gate holds nobody and hardhat's guards apply to no one, so a
session that writes items while planning still stops freely. Write it only after the preflight
returned zero. A marker left behind by a preflight that stopped early would put the next session on
a shift it never started.

### Bind this session — before any other tool

Immediately after writing `$NS/run/.shift-armed`, make this the next tool call on either host:

```bash
: nightshift-binding-probe
```

On native Windows, the immediate PowerShell probe is:

```powershell
$null = 'nightshift-binding-probe'
```

This harmless host-shell probe makes the hardhat record this conversation in `$NS/run/.shift-session`
and claim generation 1 in `$NS/run/.shift-lease` before item work or the watchman begins. Its
distinctive marker also makes a concurrent second Start fail explicitly if another session won the
atomic session-file claim. Do not read files, search, call MCP, or yield between the marker and the
probe: only the probe makes the first session claim, and until it runs no conversation is on shift.
Never create or edit the lease directly.

The probe must execute cleanly with no hook denial or hook error. On native Windows this is also
the live check that the filesystem can make an atomic private session claim and lease. If it fails,
remove `$NS/run/.shift-armed`, run Stop, and follow the stale-lease reset the preflight prints as a
repair; do not begin item work or arm a watchman on an assumed claim.

### Record the project

After the probe has claimed the session, record this workspace on the person's project list.
Running it again changes nothing.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" projects add
```

Native Windows:

```powershell
& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" projects add
```

### Plugin copies and Codex identity — before the watchman

This runs after the probe and before the watchman, on every host:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --phase bind
```

A refused bind takes this start back itself: it removes `$NS/run/.shift-armed` and the new
`$NS/run/.shift-session`, resets the lease in the same process, logs the refusal in
`$NS/run/shift-log.md`, and prints `ok disarmed`. Stop before the watchman or item work.

The probe ran every installed Nightshift copy's guard, so the phase first checks that only one copy
answers this session. `refuse copies` names each copy and its version: tell the owner to disable the
extra copy in that host's plugin settings, leave copies installed by another host enabled, and start
a new conversation.

Codex exposes the current task identity through hook payloads, not as a shell environment variable,
so the phase classifies the identity the probe recorded in `$NS/run/.shift-session`.

- `ok codex-identity resumable`, or `not-applicable` on another host — continue.
- `warn codex-identity missing` — continue with the fresh-session fallback and say plainly that
  same-thread recovery is unavailable until an identity is recorded.
- `refuse codex-identity` — stop the unattended start. Never pass the value to Codex, print it, or
  guess a replacement.

This capture-and-check is part of Start, not an owner instruction to remember. An attended session
that does not request an unattended shift remains unaffected.

## 5. Heads-up

Surface any open decisions on the parking lot and in the project inbox at
`.nightshift/inbox/decisions/` (read-only) so the owner sees what the last shift parked and what
a finished run carried forward — printed, never waited on. Append a `shift started` line to `$NS/run/shift-log.md`.
The preflight rotates that journal itself when it grows past ~500 KB, into the last ended shift's
archive folder at `run/shift-log.md`, beside anything Archive already filed there, or into a folder
claimed for today (`date +%Y-%m-%d` on POSIX, `Get-Date -Format yyyy-MM-dd` on native Windows)
when no shift is on record. Only the
mechanical journal auto-rotates — `snag-log.md` and `parking-lot.md`
are the owner's review material, and Archive files those on the owner's order.

When the preflight printed an `ask-owner` verdict, tell the owner what it means in one line.
`ok ask-owner on`: significant owner decisions are sent to their phone, and the default is applied
after the stated minutes without a reply. `warn ask-owner`: this host cannot carry a reply back, so
decisions are parked as usual. `warn ask-owner-phone`: say in one line what is not in place, that
`/remote-control` connects this session now, and that Customize sets up the rest. Start writes
neither setting and asks nothing about it.

## 6. Arm the night watchman

Each host has its own watchman; all of them read their cadence from the rules file, and each
stands down on a shift another host owns. Unless the `ok watch-minutes 0 (watchman disarmed)`
verdict says otherwise, launch it with the host you are on:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-watchman --host claude
```

Native Windows:

```powershell
& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" start-watchman --host claude
```

It hands the watchman the workspace explicitly, keeps the watchman's own output in
`$NS/run/watchman.log`, and returns only once the watchman holds its pid file and the shift log
shows it armed: `watchman started (pid N)`, or `watchman already watching (pid N)` when one is
already running. Any other result means nothing is watching this shift. Do not begin item work:
relay its output verbatim — it quotes why the watchman did not arm — and stop until the owner has
fixed the cause and Start has been run again.

It revives a session that DIES mid-shift — an API outage, a crash, a killed terminal — by spawning
a fresh session that resumes from the punch list. Every host stands down on done, a stop-work
order, or quitting time; per-host revival detail is in `hosts/<host>.md`. `STOP` remains the
stop-work order on every host, and the only stop a headless run can receive.

## 7. Work

Read `$NS/punch-list.md` in full, then begin item 1 and follow the nightshift skill, which owns the loop, the gates, the receipts and cited
research: one item at a time, tick only after the item is complete, park don't
ask, leave pushing to the owner unless the punch list says otherwise. From here the clock-out gate
owns the session — it will not let you stop while any box is open. When `$NS/run/shift-log.md`
records `morning receipt render failed`, write the morning page by hand from
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/receipts/morning.md`, which names the file
to write and the fields to fill. Every shift leaves a receipt.
