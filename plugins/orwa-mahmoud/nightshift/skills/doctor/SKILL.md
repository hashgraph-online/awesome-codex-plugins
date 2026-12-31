---
name: doctor
description: Read-only diagnosis of the workspace, rules, markers, lease, watchman and deadline, with classified next actions; never repairs anything.
license: MIT
metadata:
  internal: true
---

Diagnose the host-opened project **without changing anything**. Doctor is deeper than status: it
explains what Nightshift resolved and which failures that implies. It does not arm, stop, revive,
rewrite, or delete.

The four state files and what each holds are in
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/shift/state-map.md`. Report these as different categories; do not merge or move them.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/doctor/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. `$SHIFT` below is the folder of the shift in hand,
`$NS/shifts/<name>/`. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which shift it means (native
Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is (`ns path --list` names
every key). The working directory persists between calls, so never use a bare relative path.

## 1. Run the inspector

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" doctor
```

Print its report verbatim. Do not summarise away Facts, Warnings, or Actions, and do not re-derive
anything it already resolved: it reads the project the way the hooks do.

The report answers, in its own words: where the workspace is; the schema version; work mode, work target
and, in a workspace of several repositories, the chosen ones; the punch-list and staged-work counts;
markers, session, process lease, whether the shift is watched, and the command that brings a watchman back;
the deadline; work an agent did that cannot be read; a filing that stopped part way and older planning
records; each template of the owner's own, and when the built-in file it was made from has changed, the
lines that differ (the template is theirs, and Doctor never changes it); an interrupted provisioning
transaction; every rule it needs; a `resolved policy` block naming
every effective setting with its source (`built-in`, `rules`, `defaults`, `one-shift` or
`exact-plan`) and expiry (`shift`, `permanent` or `-`); and a `preflight` fact naming which items
need an elevation category the resolved policy does not grant. With several shifts, set
`NIGHTSHIFT_SHIFT` to the one the owner means.

Staged work is reported, never offered, while the punch list has open items. Doctor suggests
promoting a draft or a parked Hunt order only when no item of the punch list is open and no shift
is armed — the same precedence Start applies. With open work, say what is staged and say plainly
that Start works the current list; do not read a count as an invitation to widen the approved
scope, and never promote anything from this read-only skill.

The `work mode` fact is `repository`, `workspace` (a folder that holds several repositories) or
`artifact`. A mode that is missing or unreadable, a target that cannot be resolved, and a folder of several
repositories recorded as artifact are Setup's to settle: say so, and leave the owner's choice as it is.

**Every Warning is a real finding — relay it, do not soften it.** A path that is not a usable file
is a planted symlink where a marker should be, not an empty night; a malformed work mode is not a
working site; a failed clock-out is not a finished shift. Say what each one means for the owner
and, when the report offers a `[confirm]` action for it, name that action.

Doctor never writes the policy file, never runs the project's own tooling, and never prints
credentials, raw evidence, rule values, or the output of a command it did not run.

## 2. Classify actions — do not execute them

The report tags every suggestion:

- `[safe]` — mechanical leftover with no live session (for example a stale watchman pid file whose
  process is already gone). Still do **not** apply it because Doctor was invoked; offer it.
- `[confirm]` — owner decision (broken link, missing setup, leftover STOP while they still want
  the night). During an **unattended active shift** (`$SHIFT/runtime/.shift-armed` and open boxes), report that
  the recommendation should be parked with the default "leave in place until morning", but do not
  write the parking lot or ask — the Doctor invocation remains byte-identical.
- `[blocked]` — Nightshift cannot fix this here (non-resumable Codex id, malformed process lease,
  missing host binary, unverified wedge). Say so. Never guess a session id or print/edit a lease
  capability. For a stuck conversation or a fenced recorded session, name
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" stop-shift --shift <name>` — a running command finishes first;
  `--now` cuts it off, which may leave it half done. Do not run it from Doctor.

When the report says a terminal clock-out failed without releasing the shift, say whether the
recorded conversation can operate or whether a recovery session still holds the lease; never tell
the owner to reopen a conversation that would stay blocked.

Invoking Doctor alone must leave the tree byte-identical. Never perform a repair merely because
Doctor was invoked.

When cross-host continuity is relevant, summarize stand-down and revival from `$SHIFT/runtime/shift-log.md`
(no secrets), and run `ns continuity-handoff fence-check` only when a duplicate session or unfenced
prior owner is suspected.

## 3. After the report

Offer the classified repairs after the report. If the owner explicitly asks to apply a `[safe]`
leftover while no shift is armed, they are no longer in Doctor — follow stop/start/setup as those
skills specify. Until that explicit ask, change nothing. During an unattended shift, the offer is
informational only: continue the active work; ask nothing and write no state.

The move the report names is a separate owner action, never Doctor's own:

- The move into the current layout. On a workspace at an older state-version, or one holding a
  state file at an earlier path, the `[confirm]` action names each file with its old and new path
  and says that nothing is deleted; it is `[blocked]` while a shift is armed, a watchman is alive
  or a lock is held. Relay it as printed. The owner previews it with
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" migrate-state` and makes it by running that again with
  `--apply`. A future version is `[blocked]`: never downgrade a marker. The same command gives each
  decision that a filed shift's parking lot holds as an entry a file of its own; on a workspace at the
  current layout Doctor offers that alone, once nothing stands in its way.

Some repairs are commands of their own, most of them `ns repair`, and the report names the one that
fits. Doctor itself never runs one because it was invoked. Run one when the owner asks, or when
the task you were given covers it, and then run Doctor again and read the record the repair
touched, so what the owner sees is checked rather than assumed:

- `ns repair archive --shift <name>` finishes a filing the owner asked for that was cut short, settles a
  folder a filed shift left behind, and files an older planning record that is proven to be a filed
  shift's. `--check` shows what is left and changes nothing. Exit 4 means something is still live, exit 3
  that a record may be of several shifts. Follow
  `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/history/interrupted-archive.md`.
- A line that points to the old-records guide names a record a migration could not place. Once the owner asks
  for the repair, follow `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/history/old-records.md`: you
  read where each belongs and move it there, and ask only about what the records do not say.
- `ns repair record --file <path>` is for a record that cannot be read, or is gone. It first keeps
  the bytes that are there beside the file, then puts the record back only from a surviving copy
  that leaves no doubt. Copies that disagree are written beside the file and the choice is the
  owner's; say which candidates exist and keep working on what does not depend on them. Never
  fill a gap from memory: a missing decision, test result, tick or permission stays missing.
- `ns repair hooks --host <host>` installs or updates that host's copy of the plugin so its hooks
  load.

A derived page that is missing or wrong (a receipts index, the decisions pages, the history table)
is rebuilt from the records with `ns pages`, which never changes a record. When one file cannot be
read, say which records, shifts and projects are unaffected and still usable; one damaged file is
never a reason to stop reading the rest.

`ns doctor --json` prints the same diagnosis as findings a program reads: each is `works`,
`attention` or `broken`, with what to do and, where one command makes the fix, that command. The
app's Health page shows exactly these.

When the owner wants to change how they use Nightshift, `ns experience` prints the choice on
record and `ns experience app|plugin|later` changes it.

A senior may ask for a project inventory after the report: read the work target's manifests and
lockfiles and show one table per workspace package — package manager and lockfile, the scripts
declared for test, lint, typecheck, build and format, the config files present, and each named
tool as `declared`, `runnable` or `absent`. Those three words are the whole verdict; the inventory
never calls a project misconfigured, and writes nothing. Offer it, the way every other action here
is offered.

If the owner then explicitly asks to **Export support bundle**, they are no longer in Doctor.
Run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" export-support`.
Print its path, included sections, and omitted categories. Do not upload, attach, transmit, or open
the file. Invoking Doctor alone must not create `$NS/support/`.
