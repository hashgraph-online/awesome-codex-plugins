---
name: customize
description: Show every setting, template and catalog entry on one screen, and change only what the owner names.
license: MIT
metadata:
  internal: true
---

Show the owner everything they can customise in the host-opened project, on one screen, and change
only what they name. This skill is a convenience, never a gate: editing `$NS/rules.json` or a
template by hand, or asking for a change in plain words in an ordinary conversation, works exactly
the same. Say so once, at the top of the screen.

Resolve the installed plugin root to an absolute `$NIGHTSHIFT_PLUGIN_ROOT` — `${CLAUDE_PLUGIN_ROOT}`
on Claude Code, `$PLUGIN_ROOT` on Codex when set, otherwise the absolute path this skill was
attached from (`skills/customize/SKILL.md`). Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"` — native Windows: `& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"`
in the PowerShell tool, same verbs — which resolves the host and the workspace; `ns help` lists the
verbs, and `ns bind` prints the six resolved facts (`TASK_ROOT`, `NIGHTSHIFT_WORKSPACE`, `NS`,
`NIGHTSHIFT_PLUGIN_ROOT`, `HOST`, `SOURCE`); `$NS` below is that `NS`. Never a bare relative path: the working
directory persists between calls. Each `$NS/...` path below is where the current layout keeps that file;
`ns path <key>` prints where this workspace keeps it, and `ns path --list` names every key.

If `$NS/` does not exist yet, run the Setup skill first, then come back.

## 1. Read what is in force

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" shift-policy resolve --table
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog shifts
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog evidence
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog gates
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog edge-cases
```

The resolved table gives every setting with its value and where it came from (`built-in`,
`rules`, or tonight's policy). The shipped value of each is in
`$NIGHTSHIFT_PLUGIN_ROOT/config/nightshift-rules-template.json`, and the
schema beside it (`nightshift-rules.schema.json`) says what each one means. The four catalog
listings name each entry's source; an entry whose source is not `plugin` is the owner's.

## 2. Show one screen

One grouped list. Each line carries the current value, the shipped value when it differs, and one
line of meaning. Nothing is asked line by line.

- **Guards** — `forbiddenCommands`, `protectedDirs`, `neverCommitPatterns`, `expectedEmail`,
  `toolDeny`, and the five `elevation` categories (all allowed when shipped).
- **Recovery and watching** — `recovery.launchScope`, `recovery.cursorFlags`, `watchMinutes`,
  `idleWindowMinutes`, `stallMax`, `notifyCommand`.
- **Asking by phone** — `askOwner.enabled`, `askOwner.waitMinutes`.
- **Asking live in the app** — `askOwner.mode` (`default`, `ask`), `askOwner.onTimeout` (`default`,
  `defer`, `wait`); `ns ask-owner` shows and sets them, for the project or with `--run` for one run.
- **Shift defaults** — the `shift` block: verification profile, typical hours, execution, tooling
  policy, worktree isolation, prepare command, copy-in files, item budget, and `baselineGates`
  (run the gates once before arming).
- **Workers** — `workers.coordinator`, `workers.helper` and `workers.reviewer`: the host, model,
  effort and ordered fallback recorded for that role. Empty means a launch that reads the role
  passes no model or effort. `workers.coordinator.waitMinutes` (default 20) is how long a usage
  limit is waited out before the coordinator moves to the next fallback host; the run's own rules
  file overrides the shared one. `start-helper` reads `workers.helper`; `start-helper --review`
  reads `workers.reviewer`. An explicit `--model` or `--effort` wins, and a member settings file
  overrides the team file.
- **Evidence** — `receipts.evidence`: default, file map, architecture, check, unavailable, review.
- **Receipts, handoff and archive** — the `receipts`, `handoff` and `archive` blocks, including
  each `templatePath`: the owner's own receipt, morning-page and archive templates, and
  `archive.historyTemplatePath`: the owner's keep and drop rules for History cleanup.
- **Retention** — `retention.runtimeLogDays`, `retention.archiveDays`, `retention.policies`, `retention.exclude`, `retention.pin`.
- **Sharing** — what the project shares through Git and what stays in the person's room, as
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" share` shows it: each category and path, its Git state,
  links others cannot follow, sensitive paths, and pulled changes waiting for acceptance; and the
  room as `ns room` names it. A change goes through `ns share --set <category|path>=shared|personal`,
  previewed to the owner first and applied with `--apply` only on their word; Nightshift never
  stages, commits or pushes.
- **Template status** — each owner template a setting names (every `*templatePath` and each
  `catalogs.<catalog>.template` in `ns shift-policy resolve`), and whether the plugin file it was
  copied from has changed since. A copy opens with the marker
  `<!-- nightshift-template: <path under the plugin root> <plugin version> <sha256> -->`, the digest
  being the plugin file's when it was copied. Compare it with the plugin file's digest now
  (`shasum -a 256`, or `Get-FileHash` on Windows) and report each as current, behind (the plugin
  file changed), gone (the plugin no longer ships it), unmarked or missing. For a behind template,
  offer to show the plugin's current file beside the owner's; what to take from it is the owner's
  call, and the owner's file is changed only on their word.
- **Catalogs** — for each of shifts, evidence entries, gate stacks, edge-case packs, priorities and
  tags: the owner's entries and what each replaces, `catalogs.<catalog>.paths`, and the template in force
  (`ns catalog-index --catalog <catalog> --template`).
- **Hosts and models** — `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" hosts`: every supported host,
  whether its CLI is installed, its version, whether it is signed in where the CLI can say so,
  and the models it offers. A host with no model list shows `default` only. Show the table as
  printed. It is not a setting.
- **Profiles** — the shipped examples in
  `$NIGHTSHIFT_PLUGIN_ROOT/config/profiles/`, any one of which can fill in
  or replace the shift defaults.

The owner names what to change ("deny sudo, 6 hours, my own receipt template") or asks what a line
does. Answer a question from the schema description; never invent a meaning.

## 3. Change only what the owner named

**Refuse while a shift is armed** (`$NS/run/.shift-armed` exists, as `ns path armed` prints): the
night is held to the settings it started with. Say so, and name what to change once it ends.

Write through the existing helpers, and nothing else:

- **Shift defaults** — `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" shift-policy defaults-set` with only
  the fields the owner named.
- **A profile** — read the shipped profile in `$NIGHTSHIFT_PLUGIN_ROOT/config/profiles/<name>.json`. Its
  `rules` keys go into `$NS/rules.json` (fill mode: only keys the owner has not set; replace mode:
  every key it names), its `shiftDefaults` fields through
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" shift-policy defaults-set`, and its `gates.itemGate`
  commands into the punch list's `## Gates` block (an empty list writes the template's placeholder);
  a `null` part leaves that file alone. Show the owner the resulting changes first, write them only
  after a yes and never while a shift is armed, keep a copy of the rules file and every other value
  byte for byte, and confirm `ns shift-policy resolve` still reads it.
- **A new catalog entry or template** — `ns catalog new --catalog <catalog> --key <key>` starts
  the entry from the template in force in the project's folder (`ns path catalog-<catalog>`), and
  with `--for me` in the user folder for every project. The key is the entry's path below that
  folder, each name lowercase words joined by hyphens: put the entry in the folder of its group
  (`ns catalog-index --catalog <catalog> --groups` lists them) to replace or join the shipped ones
  there. An existing file is never overwritten. To change a shipped entry, `ns catalog copy --key
  <key>` copies the one in force; to stop one being offered, `ns catalog hide --key <key>` hides it
  for the team, or with `--for me` for the owner alone, and `ns catalog show` brings it back. Show the
  file, fill it with the owner, and check it with
  `ns catalog-index --catalog <catalog> --check-draft <file>`. An owner
  template is a file the owner keeps anywhere in the workspace; set its path in
  `catalogs.<catalog>.template`, `receipts.templatePath`, `handoff.templatePath`,
  `archive.templatePath` or `archive.historyTemplatePath`. For the last, start the owner's file from
  `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/history/keep-drop.md`. A template copied
  from a plugin file opens with the marker described under Template status, so a later check can
  tell when the plugin's file has changed.
- **Any other setting** — keep a copy of `$NS/rules.json`, then edit it in the skill, changing
  only the keys the owner named and keeping every other value byte for byte.
- **Phone questions on Claude Code** — when the host is Claude Code and the change turns
  `askOwner.enabled` on or off, or the owner asks to set up phone questions or their phone, or
  Start printed `warn ask-owner-phone`, follow "Phone questions" in
  `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/hosts/claude.md`. That page names the only
  two Claude Code settings Nightshift may write.

Show each change as it stands afterwards, from `ns shift-policy resolve --table`. That command is
also the check: exit 5 means the runtime cannot load the edited file, and its message says why.
Put the copy back, tell the owner what failed, and never leave a half-applied file. Ask nothing
twice: one round of changes, then the result.
