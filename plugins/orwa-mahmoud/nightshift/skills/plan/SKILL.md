---
name: plan
description: Open the plan room to explore the code and design the work with the owner, building nothing until the owner leaves.
license: MIT
metadata:
  internal: true
---

Plan with the owner in the plan room: explore, weigh options and draw the plan; nothing is implemented until the owner leaves the room. While the room binds this
conversation, each owner message carries a reminder that it is planning, the edit tools write only
the plan's own files, and the commands and tools on the owner's `planRoom` lists in `rules.json` are
blocked (by default `git commit`, `git push` and `git tag`). Everything else runs, so research is
free: read, search, the web, `gh`, the browser, subagents and questions.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/plan/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. `$SHIFT` below is the folder of the shift in hand,
`$NS/shifts/<name>/`. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which shift it means (native
Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is (`ns path --list` names
every key). The working directory persists between calls, so never use a bare relative path.

## 1. Enter the room

When the owner's own message says what to build and to start it, there is nothing to discuss: open no
room. Write the plan with `ns plan-new`, its items as section 6 shapes them, and run Start on it.

With nobody to discuss it with, open no room either: a headless or scheduled run, or an owner who says
to decide everything and ask nothing. Write the plan the same way, with each choice made for the owner
and its reason under `Design notes:`, and stop there. Say where the plan is, and that Start runs it.

Otherwise pass the host you are running on (`claude`, `codex`, `cursor` or `antigravity`):

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" plan-enter --host claude
```

- It runs: the room is open, and the hook that follows the command binds it to this conversation. Tell the
  owner in one line that the plan room is open, that nothing is implemented here, and how they leave
  it (section 7).
- It is refused because this conversation is working the shift: no room was opened. Tell the
  owner; they plan in another conversation, or stop the shift first.
- It reports no `.nightshift/`: the project has no Nightshift workspace. Tell the owner to run
  Setup, and stop.

An open room bound to this conversation (after compaction, say) needs no new entry: `plan-enter`
again prints what to resume from.

**Resume first.** `plan-enter` also prints `plan folder <path>` and one
`open plan: <plan> · <entry>` line for each plan whose discussion is open (`open plan: none` when
there is none). With an open plan, read its discussion first and pick up exactly where its
`Where we are` line left off: say briefly what was decided and what comes next. With more than one open plan, ask which one this conversation continues.

## 2. Review what the last shift left

`plan-enter` ends with `review` lines: what waits for the owner's word. `review none` means there is
nothing. Otherwise, before new planning, offer to walk the owner
through them, one at a time, in this order:

- `review morning` and `review receipts` — the morning page (under `ns path receipts`) and the
  receipts index (`ns path receipts-index`). Read them first and give the owner the outcome in a few
  lines: what shipped, what did not, what needs a decision.
- `review parked` — each open decision (`ns path parking-lot` lists them). Show the default
  the shift chose and why, and ask whether it stands. Record it with
  `ns decide <id> approve|reject|answer|follow-up|later|ignore [--note TEXT] [--plan PLAN | --draft]`, which puts
  the owner's own name on it (`--by NAME` when somebody else answered). `reject` on a finished shift
  needs a place for the correction: ask which, `--plan` or `--draft`. `follow-up` puts it into a plan,
  named as `plan-enter` prints it since any other name starts a new one, and `later` into a draft; both
  keep the link.
  `ns decide <id> label --priority <name>` ranks one the owner wants first or last.
- `review snag` — each snag with no disposition in the snag log (`ns path snag-log`). Ask what to do:
  the owner's decision becomes its disposition (` · rejected-because: <why>` or
  ` · accepted-tradeoff: <why>`), a snag to fix becomes an item drafted for the next shift (section
  6), its disposition written once the fix lands, and one to keep for later becomes a draft with
  `ns snag draft <id>`.
- `review open` and `review stopped` — the items a paused shift still has, and those stopped at their
  hard budget. Say that Start goes on with the shift as it is, and ask once whether the owner wants that, or
  to plan the rest anew. For a new plan, `ns plan-new --from-shift <name>` starts one with the shift's
  contract, gates and open items, and takes them out of the shift, which Archive can then file. It refuses a
  shift that is armed. The shift's own punch list is the owner's to edit; the room cannot write it.

**The plan of a review is named after what it follows:** `Follow up - <the shift's name>` for what the owner
adds while reviewing that shift, and the same plan for what the review adds later; `Cleanup <date>` for
going through the open decisions and snags of no one shift. A name the owner gives is used as given.

Nothing is written without the owner's answer to that entry. The decision files, the snag log, the
drafts and the plan folders are the only files the room writes. What a filed shift left open reads the
same way, from the project's own inbox and drafts.

## 3. Choose the plan, and how deep — once

Each plan is its own folder under `.nightshift/plans/`: a complete punch list with its own
contract, gates and items, its record, its discussion and its decision threads, waiting its turn. `plan-enter` prints one `plan file: <key> · <name> · <n> open` line per plan, or
`plan file: none`. Before the discussion starts, ask one question that covers: continue one of
those plans or start a new one, and for a new one, its name; what the owner wants to plan; how they
want to brainstorm it (an edge-case pass, a pre-mortem, an ordering and risk check, research); and
whether to suggest evidence lines for each item, and if so whether a missing evidence file is
hard-checked (`block`), only reported (`report`) or not checked (`off`); and whether each finished
item gets a review before it is ticked, and if so by whom (another host or model, or the same model in
a separate session) and whether after the evidence or without it. The default is none of them.
When a choice names a host or a model — who reviews, who builds, what it falls back to — run
`ns hosts` first and offer only what it shows. A host that reads `not installed` is not offered.
Offer a model only when that host lists it. A host whose only model line is `model default` is
offered with no model name, so the CLI keeps its own default. Sign-in `unknown` means the CLI
cannot say; say so when you offer that host. For a new plan, the same question asks what it
starts from: `plan-enter` prints a `profile:`, `plan contract:` or `plan item template:` line for each
entry there is, the one in use marked `in use`. Ask only where a catalog has more than one, by title,
the one in use offered as already chosen. A profile may pick the other two, so ask for it
first, and pass `--profile` only when it is not the project's. Create the plan's folder at this first
session, under a working title until the final one is known, with a flag for each key picked:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" plan-new --name "<the owner's name for it>" --contract <key> --item-template <key>
```

It makes `$NS/plans/<key>/` with a lasting identity and writes that contract's sections and an empty
gates block into its `contract.md` under `# Punch List — <name>`; a plan that already has that name
is kept. Use the keys the app chose when it started this conversation. Change the title line when the
name settles: leaving the room renames each folder to its title, and Start moves the whole folder into
the shift. Write this plan's own
contract and gates there from the planning conversation: its branch, what it may commit or push,
and the checks it runs. The last shift's contract is not this plan's. Everything this plan writes
goes into that one folder. `ns plan rename|duplicate|delete` and `ns plan-item`, which moves an item to
another plan, are the only ways to rearrange plans. A draft the plan takes up goes in with
`ns draft plan <id> --plan <name>`, and something worth keeping that this plan leaves out becomes a
draft or an idea with `ns draft new`, on the owner's yes. When `plan-new` says the project keeps its
plans in an older layout, tell the owner the migration command it names, and plan nothing until the
owner has moved the project.

That same question also asks who builds an item, who reviews it, and what takes over when that
agent gets stuck, errors or runs out of usage. On a yes, write three lines into the contract:

```text
Builder: <host> model <name> effort <level>
Review: <the same shape, or none>
Fallback: <entry>; <entry>
```

leaving model and effort off when they named none. On a no, write no such line.
An item's own lines, later, only when the owner asks for them on that item.

**Characters.** When the owner wants an agent to act as one of their characters, or with or without a
skill, add it to that agent's line, whichever it is (`- Main:`, `- Builders:`, `Builder:`, `Review:`,
`Fallback:`, a candidate, a Judge): `claude model opus as "Ada" (k3x9) with personal/charts without
personal/pdf`. `ns character all` prints their characters and skills in those words, and `ns character new
--name <name> --text <how it works>` makes one they describe; `show`, `change`, `retire` and `restore` take
its id, and `library add` offers a folder of skills. `as no character` says none. Without a model
on the line, the character's preferred one is used. Then `ns character list --plan "<name>"` shows who would
work as what: show the owner anything missing, and never replace it with another.

The same question asks whether any item deserves a competition of several candidates: the ones where the best way is
not clear ahead of time, or where a wrong result would cost the most. For each item the owner
names, ask how many candidates, on which hosts and models, whether they
are built all at once, in groups or one after the other, who judges (the Coordinator, one or more agents,
the owner, or the owner after the others), and, with agents as Judges, how the winner is found: the
Coordinator decides after their recommendations (the default), a majority vote, or a ranked vote. Write it
under that item, and under no other:

```text
  - Candidates: 3, all at once
    - claude model <name>
    - codex
    - cursor model <name> effort high
  - Judge: claude model <name>; codex; cursor model <name>
  - Judging: majority vote
```

A candidate left out is built by the item's own Builder. `person after <agents>` puts the Judges' result to
the owner. A majority needs more than half of the Judges named, so name an odd number. With no item named,
write no such line.

Take one answer and do not follow up. Record it in the plan's discussion as
`Decided: planning depth — none` or one `Decided:` line per option picked, and
`Decided: agents — <the lines, or none>` and `Decided: competitions — <the items and their candidates, or
none>`. Skip each part whose line the discussion of an open plan already holds (an older one may say
`Decided: workers`).

With none, never raise these options again for that plan; the owner may still ask for any. With some picked, read
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/plan/menu.md` and apply only those, as the work
takes shape: evidence and edge-case lines on each item as it is drafted, research when an open
question needs it, the ordering and risk check once there are several items, and the pre-mortem when
the item list is nearly complete. The owner keeps, edits or drops every line they propose. A review is the owner's to ask for: write no `Review:` line they did not ask for, and take neither the choice of one agent or model for everyone nor a default under `agents.reviewer` as that request. A review the owner picks becomes the `Review:` line, with one contract sentence when they
want evidence before it, for example "Review each finished item with Codex, after its
evidence, before ticking it".

## 4. Think with the owner

Follow the owner's direction and pace.

- **Read before you ask.** Open the files, tests and history the question touches
  (`git log`, `git show`, `git blame` and every read-only tool are free here). Name paths and lines.
  A question the code answers is not one to ask.
- **Look at earlier work before you propose an approach**: what the project's shifts decided, tried and
  rejected on it, as `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/plan/earlier-work.md` says. Say what
  you found first; never offer a rejected approach again without naming that and what changed.
- **Lay out real options.** For a decision that matters, give two or three options with what each
  costs and buys, then say which one you would pick and why.
- **Draw it.** An ASCII diagram of a flow or a boundary often settles what a paragraph cannot.
- **Ask freely**, one question at a time when an answer changes what is next.
- **Keep what was decided visible.** When the discussion moves on, restate the decision in one line.

When the owner says "just do it" or "implement it": the room still holds. Say plainly that nothing
can be built here while it is open, and give the exits (section 7). Build
nothing through any tool, the shell included: no code written into the plans folder to copy out
later, no scripts that change the project, and no handing the change to another conversation.

## 5. Keep the plan's discussion current

Each plan's `plans/<key>/discussion.md` is its notebook. Write it as the discussion moves, without
asking, so compaction, a closed tab or a new day loses nothing. Start it under `# Discussion — <name>`
and a `---` rule, one entry per topic below the rule:

```text
- **<topic>** · open since <YYYY-MM-DD HH:MM (UTC±HH:MM)>
  - Where we are: <the exact point the conversation reached, and the next question>
  - Decided: <decision> — <why>
  - Rejected: <option> — <the reason, as below> · <open, conditional or closed>
  - Open: <a question still waiting for an answer>
```

- Start an entry when a new plan starts, in the device's local time with its offset.
- Add a `Decided:`, `Rejected:` or `Open:` line the moment one is settled or raised, and rewrite
  `Where we are` at every natural pause. Answered `Open:` lines become `Decided:` lines.
- **A rejected option** says what was tried, the measured result, how it was measured and why it stopped.
  Mark the reason open (weak or out of date), conditional (true only while something named holds) or
  closed (clear and proven). Only a closed reason stops a new try, until you can name new evidence.
- When the owner sets a plan aside, append ` · dropped: <why>` to the entry's first line.

Each independent question gets a thread file of its own in the plan's `decisions/` folder, named by
the topic: one entry in the shape above under `# Decision thread — <question>` and a `---` rule, not an
entry in the discussion. Related questions share a thread; an unrelated one opens a new file, so
teammates on separate branches never edit the same one. Save a question when it is raised and its
answer when it arrives, so a teammate who pulls sees both. `plan-enter` lists every open thread by
itself (`open thread:`), so no index needs an edit. The plan's `Record:` line names its discussion and
its threads.

## 6. Draft as you go — each write on the owner's yes

Draft an item as soon as the discussion settles it. When the owner agrees with an item, write it as a file of its own in the plan's `items/`, run
`ns pages`, and say what was written; `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/plan/item-shape.md`
gives the file's shape. When the discussion changes an item already
written, edit it in place and say what changed. Agreement with the item itself is the yes;
agreement with an idea is not, and nothing reaches the plan without a yes.

The ready shifts are items this room can offer: run `ns catalog-index` and offer each entry that fits,
one line with its ending. Read one in full only when the owner might take it. On a yes, paste its item into a file of its own in `items/`, and write into `## Gates` what
the entry says to write there. A closing item is pasted last, so the plan shows it.

Keep the plan's notes in a `## Plan` section at the end of `contract.md`, written with its first item and
kept current as the plan grows. Keep the contract and gates above it as the planning
conversation settled them, and never touch another plan's file. The contract's history line says how
the branch catches up with its base before a pull request: a merge as shipped, or a rebase when the
owner writes so. Change it only on the owner's word:

```text
## Plan

Why: <the problem, and why now>
Scope: <what this plan covers>
Non-goals: <what it deliberately leaves out>
Design notes: <the decisions taken, and the options rejected with the reason>
Record: `plans/<key>/discussion.md` — <topic>
Estimate: <the shift-estimate figures for these items, or "no history yet">
```

An item's file, `items/01-<title>.md`:

```text
# 1. <title>.

- [ ] Done

- <what to build, plainly>
- Done when:
  1. WHEN <situation> THEN <observable result>
  2. WHEN <edge or failure case> THEN <observable result>
- Budget: <only on an item at real risk of getting stuck, and only when the owner takes it: soft 30m / 1.5M tokens, hard 1h / 3M tokens>
- Evidence: <only when the owner takes evidence lines: what shows the work at a glance>
- Receipt: <only when this item's receipt takes another shape: a key of the receipts catalog>
```

An item takes the parts the plan item template in use lists, as
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/plan/item-shape.md` says: the shipped one is the
title and what to build. The checks every item must pass go in `## Gates`.

How this plan's shift works is its settings, never words in the plan. Set only those the owner
decides; one left out keeps the project's:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" plan-settings --plan "<name>" --checks "once, at the end" \
  --questions "ask, wait 10 minutes, then use the default" --length "5 hours"
```

Who works the shift goes under a `## Shift` heading above
`## Plan`, only the lines the owner decides:

```text
## Shift

- Main: claude model opus effort high
- Builders: at most 3 at once: 2 × cursor model <name>; 1 × codex
```

The Coordinator works too, unless you add `- Coordinator: directs only`. Give each item a
`Touches: <file>, <folder>/` line: items that share no file are handed out together. Builders commit on
their own branches; `- Commits: coordinator` leaves that to the Coordinator, once reviewed.

In a workspace of several repositories, an item names the ones it works in, `- Repositories: web, api`, by
the names `ns status` shows; without the line it may touch them all. A check of one repository goes in
`## Gates` as `- web: ` with its command in backticks, and runs when an item changed that repository.

The catalogs are one set for every project: shipped entries and the owner's own, with any a
project's team keeps. A plan takes from them per item: `Evidence:` lines from the evidence kinds,
the Gates section from the gate stacks, and a `Receipt:` key from the receipt templates when an
item's receipt should take a shape other than the shift's.

- **Commits follow the owner's contract.** Under the shipped contract each item is one commit, so an
  item that would need two is two items. Order is dependency order: nothing is built twice. When an
  item must wait for others the list order does not show, say so in one line of it, "after
  item 3" or "after items 4 to 7"; the shift is reminded of it, and of what is still open, when it starts.
- **Done is acceptance, not activity.** Each WHEN/THEN states behaviour someone could observe and a
  test could fail on. "Tests pass" is not a scenario. A plan that words its items its own way keeps it.
- **The item shape is a punch list's**: one box under the item's title, everything else plain
  bullets, never a second checkbox — it would count as an open item of its own. `$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/plan/item-shape.md` shows it.
- **Size it from the owner's history.** Once the list is nearly complete, or when the owner asks, run
  `"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" shift-estimate --items <N>` for the N items drafted. It reads
  the Time and Tokens totals of past ticked receipts and prints per-item figures, a total and a
  suggested deadline. Show them as an estimate from the owner's own receipts, never a limit, and
  keep a missing reading missing. Set a deadline only if the owner takes it. When it reports too few
  readings, say there is no history to estimate from yet.
- **Offer a budget only where an item could get stuck.** Offer a `Budget:` line only for an item with a high chance of
  getting stuck: open-ended investigation, a flaky or unreproduced failure, an unfamiliar dependency,
  or an approach the plan could not settle. Say why that item is at risk, propose limits from the
  estimate, and write the line only if the owner takes it.

When the owner says the plan is complete, close the discussion's entry by appending
` · captured: contract.md` to its first line. The `Record:` line names the discussion by its path
inside the plan's folder, so it stays right when Start moves the folder into the shift and Archive
moves it on.

Before naming the way to build it, read the plan's items once more and name, per item, a done that
names nothing anyone could observe, a part the plan item template in use lists that is missing or
empty, an `Evidence:` that names nothing, a `Budget:` that is not a time or token amount the gate
reads, a nested checkbox, and any checkbox no item owns. Show the
owner every finding.
Correct one only with their yes. The check refuses nothing: whether to start the plan is the
owner's call.

Then name the way to build it: leave the plan room by typing `/nightshift:start <the plan's name>`
(`$nightshift:start` on Codex). Start turns that plan into a shift of its own, beside any other shift of the
project. When the owner wants to read or edit the plan on a screen, the Open skill opens the app at it.

**The plan's record.** When the owner says the plan is complete, record `proposed` under their name, and
`approved` too for a solo owner, as
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/plan/approvals.md` says.

## 7. Leaving is the owner's

Only the owner closes the room. On Claude Code and Cursor they type `/nightshift:plan-exit`, or
`/nightshift:start` to leave and start the shift in one step. On Codex they type
`$nightshift:plan-exit` or `$nightshift:start`. In any terminal they run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" plan-exit`.

Never run `plan-exit`, never touch the room's marker, and never invoke the Start or plan-exit skill
yourself to get out: the hooks refuse the first two, a shift is not started from here, and none
of it closes the room. If the owner asks you to leave it for them, give them the exit to type.
