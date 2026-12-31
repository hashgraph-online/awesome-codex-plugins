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

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/customize/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. `$SHIFT` below is the folder of the shift in hand,
`$NS/shifts/<name>/`. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which shift it means (native
Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is (`ns path --list` names
every key). The working directory persists between calls, so never use a bare relative path.

If `$NS/` does not exist yet, run the Setup skill first, then come back.

## 1. Read what is in force

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" shift-policy resolve --table
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog shifts
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog evidence
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog gates
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog edge-cases
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog receipts
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog plan-items
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog plan-contracts
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog morning-reports
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog profiles
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog priorities
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" catalog-index --catalog tags
```

The resolved table gives every setting with its value and where it came from (`built-in`,
`rules`, or tonight's policy). The shipped value of each is in
`$NIGHTSHIFT_PLUGIN_ROOT/config/nightshift-rules-template.json`, and the
schema beside it (`nightshift-rules.schema.json`) says what each one means. The catalog
listings name each entry's source; an entry whose source is not `plugin` is the owner's.

## 2. Show one screen

One grouped list. Each line carries the current value, the shipped value when it differs, and one
line of meaning. Nothing is asked line by line.

- **Guards** — `forbiddenCommands`, `protectedDirs`, `neverCommitPatterns`, `expectedEmail`,
  `toolDeny`, and the five `elevation` categories (all allowed when shipped).
- **Recovery and watching** — `recovery.launchScope`, `recovery.cursorFlags`, `recovery.tellAfterDeaths`, `watchMinutes`,
  `idleWindowMinutes`, `stallMax`, `notifyCommand`.
- **Asking by phone** — `askOwner.enabled`, `askOwner.waitMinutes`.
- **Asking live in the app** — `askOwner.mode` (`default`, `ask`), `askOwner.onTimeout` (`default`,
  `defer`, `wait`); `ns ask-owner` shows and sets them, for the project or with `--shift` for one shift.
- **Shift defaults** — the `shift` block: verification profile, typical hours, execution, tooling
  policy, worktree isolation, `autoRemoveMergedWorktrees` (a merged worktree is deleted whole by
  itself; its branch and commits stay), `recordComputerUse` (the memory, processor, disk and agents of a shift,
  recorded while it works and shown on its page and by `ns computer-use`), the `prepare`,
  `prepareBuilder` and `teardown` commands, copy-in files, item budget, `baselineGates` (run the gates once
  before arming), and `freshSessionAboveTokens` (how big the conversation Start runs in may grow before
  Start offers a fresh session).
- **Plan warnings** — `planWarnings.noGates` and `planWarnings.noEvidence` (`person`, `on`, `off`): whether a
  plan's page and its start warn that it has no gates, or that an item has no evidence. `person`, as shipped,
  leaves it to each person's own choice in the app, off unless they turned it on.
- **Agents** — `agents.coordinator`, `agents.builder` and `agents.reviewer`: the host, model, effort and
  ordered fallback of that role, used when a plan's lines do not say. Empty leaves the choice to the launch.
  `agents.coordinator.waitMinutes` (default 20) is how long a usage limit is waited out before the
  Coordinator moves to the next fallback host. `agents.custom` holds the owner's own agent CLIs.
  `agents.toolSelection` names the tools a background worker starts with, on Claude Code and Codex. A shift's
  own rules file overrides a member settings file, which overrides the team file. A shift that copied its
  settings at start keeps that copy; a project edit reaches it only as a new ban.
- **The owner's name** — `ns person`: the name their records carry, the name they give the computer, and
  the Git name used while none is set. It is theirs for every project and in no project file.
- **Evidence** — `receipts.evidence`: default, file map, architecture, check, unavailable, review.
- **Receipts, handoff and archive** — the `receipts`, `handoff` and `archive` blocks, including
  each `templatePath`: the owner's own receipt, morning-page and archive templates, and
  `archive.historyTemplatePath`: the owner's keep and drop rules for History cleanup. Show the rules in
  use with `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" history-rules`, which prints them in full with where
  they come from, and the project's extra rules on top of them. The extra rules are a file of their
  own, not a setting.
- **Storage location** — the folder the project keeps its records in and what chose it, as `ns records-folder`
  prints it. Change it as `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/setup/records-folder.md` says.
- **Retention** — `retention.runtimeLogDays`, `retention.archiveDays`, `retention.policies`, `retention.exclude`, `retention.pin`.
- **Storage** — `disk.warnAt` and `disk.alertAt`, in megabytes: when the project's Health page turns the Nightshift folder's size yellow and red. Shipped 500 and 2000. `0` turns that one off; both `0` turns the warning off. `disk.madeAgain` lists ignored files and folders a command makes again, by path from the repository's top: they keep no merged worktree. `disk.keepNotTaken: true` keeps the worktrees of candidates a competition did not take after Archive too.
- **Sharing** — what the project shares through Git and what stays in the person's room, as
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" share` shows it: each category and path, its Git state,
  links others cannot follow, the pages Nightshift draws, the person's own files the team gets,
  sensitive paths, records that name this computer, shared files that seem to hold a password, key
  or token (kind and line, never the value), and pulled changes waiting for acceptance; and the
  room as `ns room` names it. A change goes through `ns share --set <category|path>=shared|personal`,
  previewed to the owner first and applied with `--apply` only on their word; Nightshift never
  stages, commits or pushes. Older files that seem to hold a secret are cleaned only with
  `ns share --clean`, previewed first, and only the files the owner names. `takeOutSecrets` (on by
  default) takes passwords and keys out of a running shift's shared records; `useOwnSecretList`,
  `alsoTakeOutSecrets` and `neverTakeOutSecrets` say which list and patterns that uses. Nightshift
  looks for common passwords and keys and can miss some, and it can also take out harmless text
  that looks like one.
- **Template status** — `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" templates`: each owner template a setting
  names, and whether the plugin file it was made from has changed since: `current`, `changed`, `gone`
  (the plugin no longer ships it), `unmarked` (it does not say what it was made from, so it cannot be
  compared by version) or `missing`, with the lines only one of the two has. Show them as printed. What
  to take from the plugin's file is the owner's call, and the owner's file is changed only on their
  word. Once they have compared the two, `ns templates --seen --setting <name>` writes that down in the
  copy's first line and changes nothing else.
- **Catalogs** — for each of shifts, evidence entries, gate stacks, edge-case packs, receipt
  templates, plan items, plan contracts, morning reports, priorities and tags: the owner's entries and what
  each replaces, the folders and the template set for every project, the project's own
  `catalogs.<catalog>.paths` and `catalogs.<catalog>.template` where it names any, and the template in force
  (`ns catalog-index --catalog <catalog> --template`).
- **Hosts and models** — `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" hosts`: every supported host,
  whether its CLI is installed, its version, whether it is signed in where the CLI can say so,
  and the models it offers. A host with no model list shows `default` only. Show the table as
  printed. It is not a setting.
- **Profiles** — the profiles catalog (`ns catalog-index --catalog profiles`): each entry's
  title, the sections it sets, and which project or plan uses it.

The owner names what to change ("deny sudo, 6 hours, my own receipt template") or asks what a line
does. Answer a question from the schema description; never invent a meaning.

## 3. Change only what the owner named

**While a shift is armed** (`ns status` lists it as armed), one rule at a time changes through one command,
at the owner's own word: `ns set-rule <rule> <value> --scope shift` for that shift alone, or
`--scope project` for every shift from now on, with `--shift <name>` when the project has several. The
deadline moves later with `ns extend`. Run it as "When the owner changes the shift" in
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/shift/owner-live.md` says: the message that asks for
exactly that change is the proof, and otherwise the refusal gives one question to put to the owner word for
word. This works from any conversation of the project. Files are not edited then, so a profile, the shift
defaults and the `agents` block wait until the shift has ended: say so, and name what to change.

With no shift armed, write through the existing commands, and nothing else:

- **Shift defaults** — `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" shift-policy defaults-set` with only
  the fields the owner named.
- **The profile a project uses** — an entry of the profiles catalog. Every line is optional: plan
  item, plan contract, receipt, morning report, permissions (`allow`, `deny`, or `project`), when the
  checks run, the checks (a gates catalog key), skills (`with SOURCE/KEY`), the plan room's
  brainstorming, evidence and review, and what is kept from the agent (commands it may not
  run, text it may not commit, folders Git never touches). A line it leaves out stays as the project
  has it. A plan's profile answers first, then the project's profile, then the project's own rules. A
  plan's or a shift's own setting answers over every profile. The three lines on what is kept from the
  agent add to what the project keeps already; a profile never takes away something the project keeps.
  `Checks:` names the checks to run: a plan whose gates name none takes the entry's item gate
  when it is made or takes the profile, as commands, or as a line naming the entry when its words
  depend on the project. A plan that names its own checks keeps them. Choose one for the project with
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" set-rule plan.profile <key> --scope project`, or `--unset` to
  go back to the project's own rules; a waiting plan takes its own with `ns plan-settings --plan
  <name> --profile <key>`. The plan keeps a copy of that profile: a change to the catalog entry
  reaches new plans, and plans and shifts already made keep their copy until the owner applies it.
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" profile-review --profile <key>` shows what would change;
  `--apply plan:<key>` or `--apply shift:<name>` writes it there. What was changed by hand stays.
  Make or change one as any catalog entry, below; in the app the owner does it in Settings, under
  Profiles.
- **A new catalog entry or template** — one set of catalogs serves every project, so ask once whom the
  change is for: all the owner's projects (`--for me`), or this one only (`--for team`), which alone keeps a
  copy in the project. `ns catalog new --catalog <catalog> --key <key>` with the answer starts the entry
  from the template in force, in the user folder or in the project's (`ns path catalog-<catalog>`). A
  project gives its own entry back with `ns catalog delete`, and uses the common one again. The key is the entry's path below that
  folder, each name lowercase words joined by hyphens: put the entry in the folder of its group
  (`ns catalog-index --catalog <catalog> --groups` lists them) to replace or join the shipped ones
  there. An existing file is never overwritten. To change a shipped entry,
  `ns catalog copy --catalog <catalog> --key <key>` copies the one in force; to stop one being offered,
  `ns catalog hide --catalog <catalog> --key <key>` hides it in this project for the team, or with `--for me` for the
  owner in every project, and `ns catalog show` with the same two brings it back. Without `--catalog` the command
  means the shifts catalog. Show the file, fill it with the owner, and check it with
  `ns catalog-index --catalog <catalog> --check-draft <file>`. An owner
  template is a file the owner keeps. For new entries, `ns catalog template --catalog <catalog> --from <file>`
  sets one for every project, and `ns catalog add-folder` or `drop-folder` with `--from <folder>` adds or
  takes off a folder of entries every project reads; `catalogs.<catalog>.template` and
  `catalogs.<catalog>.paths` do the same for this project alone. The others are set by their path in `receipts.templatePath`, `handoff.templatePath`,
  `archive.templatePath` or `archive.historyTemplatePath`. A template copied from a plugin file opens
  with the marker line `ns templates --help` describes, so a later check can tell when the plugin's
  file has changed.
- **A rule on top of the keep and drop rules** — for "also keep the prices", add an extra rule: the
  built-in rules then go on changing with each version. `ns history-rules save-extra --from <file>` takes
  all the extra rules: start the file from the `extra.text` that `ns history-rules --json` prints, change
  what the owner named, and show them the result before saving. An extra rule wins where it disagrees with
  the rules in use. `ns history-rules remove-extra` takes them all away; ask first.
- **The keep and drop rules themselves** — `ns history-rules save --from <file>` takes the rules in
  full: start the file from the `text` that `ns history-rules --json` prints, change what the owner named,
  and show them the result before saving. The first save makes the project's own copy, and a later one
  changes the copy in use. `ns history-rules reset` goes back to the built-in rules; ask first, since it
  removes the copy a save made. The extra rules stay.
- **Who works by default** — `ns agents --role coordinator|builder|reviewer` with `--host`, `--model` and
  `--effort`; a fallback list is a rule, such as `agents.builder.fallback`, set as any other below. The
  host is one `ns hosts` lists. A Builder or a Reviewer can also be one of the owner's own agents, which
  takes no model or effort.
- **Their name** — `ns person --name "<name>"`, `--computer "<name>"` for the computer, and an empty value to
  take either off. In the app it is in Settings, under The app.
- **Any other setting** — one rule with `ns set-rule <rule> <value> --scope project`, checked against the
  schema, or for one plan that waits with `--scope plan --plan <name>`. A name that does not exist is
  answered with the closest ones, and a setting nothing would read in that place with where it belongs:
  set it there when the owner agrees. For several at once, keep a copy of `$NS/rules.json`, then edit it,
  changing only the keys the owner named and keeping every other value byte for byte.
- **Phone questions on Claude Code** — when the host is Claude Code and the change turns
  `askOwner.enabled` on or off, or the owner asks to set up phone questions or their phone, or
  Start printed `warn ask-owner-phone`, follow "Phone questions" in
  `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/hosts/claude.md`. That page names the only
  two Claude Code settings Nightshift may write.

Show each change as it stands afterwards, from `ns shift-policy resolve --table`. That command is
also the check: exit 5 means the runtime cannot load the edited file, and its message says why.
Put the copy back, tell the owner what failed, and never leave a half-applied file. Ask nothing
twice: one round of changes, then the result.
