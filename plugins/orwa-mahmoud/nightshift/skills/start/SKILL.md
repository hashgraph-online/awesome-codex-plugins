---
name: start
description: Begin or resume a shift from its punch list, asking nothing but a big conversation's offer of a fresh session, so scheduled and headless starts behave like interactive ones.
license: MIT
metadata:
  internal: true
---

Start a Nightshift shift in the host-opened project, or go on with a paused one.

Resolve `$NIGHTSHIFT_PLUGIN_ROOT` to the copy this host installed, as an absolute path:
`${CLAUDE_PLUGIN_ROOT}` on Claude Code, `${CURSOR_PLUGIN_ROOT}` on Cursor, `$PLUGIN_ROOT` on Codex when
set, otherwise the plugin folder this skill was loaded from, which holds `skills/start/SKILL.md`. A copy
another host installed is the wrong runtime. Run every command below through
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns"`; on native Windows that is
`& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1"` in the PowerShell tool, with the same verbs. It finds the
host and the workspace. `ns help` lists the verbs, `ns <verb> --help` explains one, and `ns bind` prints
the workspace and `$NS`, its `.nightshift/` folder. `$SHIFT` below is the folder of the shift in hand,
`$NS/shifts/<name>/`. Set `NIGHTSHIFT_SHIFT=<name>` on a command to say which shift it means (native
Windows: `$env:NIGHTSHIFT_SHIFT`), and `ns path <key>` prints where a file is (`ns path --list` names
every key). The working directory persists between calls, so never use a bare relative path.

When a verdict names your host — permission modes, resume commands, the sandbox and identity
rules that belong to it — open
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/hosts/<host>.md` for the host you are on,
and no other. Not before a verdict names it.

## 1. Preflight — one command, one verdict per line

**With work waiting, this asks nothing but a big conversation's offer.** When the owner names a waiting plan,
go straight to "Start a plan" below, whatever other shifts are doing: each shift has its own folder and worktree.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --host claude
```

Pass the host you are actually running on (`claude`, `codex`, or `cursor`). Every line it prints is
one verdict, and it explains itself:

- **`ok <topic> <detail>`** — a resolved fact. Report it if the owner asked; otherwise continue.
- **`warn <topic> <detail>`** — say it once in plain English, as an update while you go on, then arm
  anyway: a warning never ends this Start. The choice stays the owner's.
- **`refuse <topic> <detail>`** — do not arm. Print the `explain` and `repair` lines that follow it
  verbatim and stop.

Exit status 0 means the shift may arm; non-zero is a refusal; 2 is a usage error in the call you
just made. An `explain` line says what the verdict means and a `repair` line is the exact action —
relay them, do not restate them, and never invent an explanation the command did not print.

**Name the shift from here on.** A scheduled start or a revival already has `NIGHTSHIFT_SHIFT` set. When
one shift alone has open work, the preflight goes on with it and an `ok shift` line names it. Set
`NIGHTSHIFT_SHIFT=<name>` on every later command, the ones in this skill included: with two shifts in the
project, a command without it may mean none or the wrong one. On `refuse shift-selection`, show each
`ok shift` line and ask once which of those shifts to resume, then run the preflight again for it. If
every listed shift is armed, report that and stop.

**A big conversation is offered a fresh session.** Every call of a shift worked here reads this whole
conversation again. The `ok conversation-size` line says how many tokens it holds. When it says
`before anything else`, ask what Start asks anyway first, which shift,
then make the offer before anything else, in one message, as the line words it:

- the conversation's size;
- the one place the line offers, which begins with none of this conversation:
  - `offer to start the shift in a fresh session in the background`: there, on the model and effort, or the
    plan's `Main:` agent or the one that worked the shift, as the line names them;
  - `offer to start the shift in a new chat instead of the background`, or for a Main agent on another host
    `a new chat on that host instead of the background`, naming that agent: a chat the owner opens and starts
    the shift in. Give the reason as the line prints it: why the background cannot, or may not, work the
    shift. Do not offer the background then;
- that the owner can stay here, unless the line offers no stay.

When the line says to `ask the owner for` the model or the effort, ask before the launch, with the offer.
The line `… works on another host than this conversation's and cannot be started there: … - …`
is no offer: relay the reason and the repair as printed, ask nothing, and stop. `nothing is open to start here`
is no offer either: ask which work to do, and the offer comes with that choice. For a Main agent on another
host, `… and start the shift in a fresh session in the background` is no offer either: say so, ask nothing,
and start it as "In the background" under "Start a plan" says.

The owner answers once. A new chat ends this Start: run no `start-shift` for that work here, since
`--no-offer` would start it in this conversation. Say that the shift has not started, and give the owner the
line to type in the new chat: `/nightshift:start <name>` on Claude Code and Cursor, `$nightshift:start <name>`
on Codex, then what else they asked of this start (a branch, a length, settings, an agent), since that chat
holds none of this one.

With any other answer, every `start-shift` this Start then runs for that work takes it: the answer
goes in as `--background` or `--no-offer`, for a staged plan the owner picks and for a paused shift's
`--shift <name> --hours <N>` alike. For the fresh session in the background, start it as "In the background"
under "Start a plan" says; to stay, go on here.

**A paused shift goes on in place:** the same folder, worktree, branch, receipts and history. One the owner
wants on another host starts in the background, as "Who works" says. A deadline that passed while it was
paused is named and dropped. Only when the owner gives a new length, run
`ns start-shift --shift <name> --host <host> --hours <N>` (or `--until <time>`), which also goes on with
it, then continue at "Create the marker" in step 4. For the background it takes `--host`, `--model` and
`--effort` only as "In the background" under "Start a plan" says.

Before relying on an approval the punch list or its plan carries, run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" verify`. Relay each `enforced` line verbatim and do not arm
while the command exits 3: an action the rules' `signing.require` names does not verify. Report
`unknown`, `invalid`, `revoked`, `disputed` and `stale` lines once in plain English and arm
anyway; an `unsigned` line is ordinary unless the rules require that action signed. Never read a
verified line as proof that the clone holds every approval or revocation.

Two rules are policy rather than mechanics, so they are yours to hold whatever a verdict says:
never kill a live watchman and never start a second agent on a shift that has one; and never clear `STOP`
yourself or invent a time budget the owner did not give.

## 2. The punch list is the shift

**Inspect capabilities in the skill.** Read manifests, lockfiles, and `## Gates` in the work
target. `$NS/runtime/capabilities.json` is a cache the model may update after a successful tooling commit
only; no detector is required.

**Permission gaps are parked, never asked.** Run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" preflight-needs` against every item of the
punch list. When it shows a gap, run
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" park-needs` to record each missing category as a decision,
then append one `$SHIFT/runtime/shift-log.md` line listing
every gapped item. Work everything else.

If the shift's punch list has at least one open item, that is the work — go to step 3.
Do not promote, cut, or add anything: waiting plans, orders and drafts stay exactly where the owner left
them.

**Resume the active product cycle before rediscovery.** When the open item is product evolution,
inspect `$NS/product/opportunity-map.md` for its single `Status: building` entry before doing new research
or selecting work. Its `Next` action and `Verify remaining` are the continuation point. More than
one building entry is inconsistent state: keep the earliest one active, mark the others
`candidate`, record the repair in `$SHIFT/runtime/shift-log.md`, and continue.

**Only when no shift has open work, offer what is staged.** The `ok staged` verdict counts
the plans waiting under `$NS/plans/`, the orders in `$NS/staging/work-orders.md` and the drafts
`ns draft list` prints, most urgent first. Read them (a file that is not there holds nothing), show
what they hold in one short list, plans first by name with their open items, and ask which to work
now. When the owner named one already, start it without asking. An idea is not worked out yet: offer it
to the plan room, never to a shift. With nothing staged, stop and say so: Setup if the project is new,
Hunt to compose a shift, or Plan to design one.

### Start a plan

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-shift --plan "<name>" --host <host>
```

It runs the preflight on the plan first, writing nothing. Then it moves the plan's whole folder into
`$NS/shifts/`, gives the shift a git worktree of its own (one in each repository, in a workspace of
several), records its snapshot, and prints `ok shift <name>`. Relay its `warn` and `refuse` lines as the
preflight's. Set `NIGHTSHIFT_SHIFT` to that name and continue at "Create the
marker" in step 4. Running it again for the same plan finishes a start that stopped part way and never
makes a second shift.

In a big conversation it may stop first, before anything moves, with exit 3, which is no refusal: its
`ok conversation-size` line is the offer, made as step 1 says, and its `ok next` line says what to add to this
same command for each answer; run it again with the owner's, unless that is a new chat, which ends this Start
as step 1 says. A `warn plan …` or `warn worker …` line may come before the offer.
Where it would have asked, it may refuse instead, with exit 1, for a start that no answer would carry on:
an agent of another host that cannot be started there, or open-ended work whose end has passed or that has none,
with a `warn passed-deadline` line first for a paused shift whose end passed. Relay each `warn`, `explain`,
`refuse` and `repair` line of that refusal as printed, and ask nothing for them, then stop.

- **A finished shift is not started again.** The same plan written anew starts as another shift.
- **Who works.** Pass your own host, unless the plan has a `- Main:` line: then leave `--host` out, since it
  would win over the plan's choice. What the owner names wins over that line: pass the host, model and effort
  they gave, with your own host beside a model given without one. Without another host, what that line
  already names adds nothing. When the shift's agent is then on another host than yours, say so and start it
  in the background.
- **The branch.** Pass the name the owner gives as `--branch <name>`, used as written; it may be the current
  branch, an existing work branch or a new one, which starts from the remote's default branch. Pass how they
  want it named as `--branch-instruction "<their words>"`. With neither, do not ask: you name it yourself, as
  the `ok branch-name` line below says. Git refuses a branch another worktree holds; relay its message.
- **A member's settings** ("with my settings", "use bob's settings"): add `--settings <name>`, which lays
  `settings/<name>.json` over the team's rules for that shift alone.
- **In the background** ("start it in the background", "run it on its own"), or the fresh session in the
  background the owner chose: one shell call, `ns verify` first when the plan carries an approval, then the
  start with `--background`. Asked for up front, it needs no offer.

For the background, that one call is:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" verify && "$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-shift --plan "<name>" --background
```

On native Windows, in the PowerShell tool, it is:

```powershell
& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" verify; if ($LASTEXITCODE -eq 0) { & "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" start-shift --plan "<name>" --background }
```

Leave out the `verify` part when the plan carries no approval: `verify &&` in bash, and in PowerShell all but
the start inside the braces. For a shift with open items, pass `--shift <name>`, its folder's name, in place
of `--plan "<name>"`.
Asked for up front, with no offer first, add what "Who works" says, but for a paused shift leave `--host` out
unless the owner names a host or a model, so that it goes on with the agent of its last background worker.
When that start says `--host is required`, run it again with the host the owner named, or your own, and the
model and effort they gave.
After the owner's yes to the offer, with no `ok next` line, add `--host <host> --model <model> --effort <effort>`
unless the size line says to `pass start-shift no --host, --model or --effort`: your host, and the model and
effort the offer named or the owner gave, leaving out what neither named. After an `ok next` line, the start
in that call is the `start-shift` command that printed it, with what the line names added, and nothing more.
When the owner named another host, model or effort than the offer, theirs wins over either line: pass it in
place of the line's, with `--host <host>` beside a model. On another host than the offer's, pass only the
model and effort they gave with it.
That call arms the shift, starts a headless Coordinator and its watchman, and says how each went. All that is
left here is to relay its lines and stop, without looking at the watchman log again. This conversation stays free.

An `ok may-do` line, from this command or the preflight, says which profile is in use, what the shift may
do of sudo, containers, global packages, daemons and external services, and who says so. Tell the owner in
one or two plain lines and go on: it asks nothing.

An `ok pulled` line names the rules and plans others changed since the owner's last start: relay it and go
on, with nothing to accept. A project on an earlier layout is refused with the migration command; relay it
and stop. `warn migration` says that records on the current layout have changes waiting: relay it and arm.
Never run the migration from Start.

A shift a teammate started and Git brought goes on like the owner's own: the same commands, and the same
question when several shifts have open work. `ok record` says who it goes on after. Finished items stay
finished; begin with the first open one, from its receipt and the code on the branch. A `warn worktree` line
says which of their commits did not come: relay it, and go on.

### Start drafts or an order

Put the drafts the owner picks into a plan and start that plan:
`"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" draft plan <id>,<id> --plan "<name>"`. It carries every line of each
draft, marks it planned and links the two. An imported draft (`Status: proposed`
and a canonical `Source:` GitHub URL) goes the same way; one with review flags only when the
owner overrides after seeing them.

An order is **cut — moved, never copied**. It goes into the shift Hunt made for it, or the project's empty
one; with neither, make one: `NIGHTSHIFT_SHIFT=<short-name> "$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" scaffold`,
and end its list's title line with that name. Where Git shares the records (`ns share` prints
`category plans shared`), end the folder's name in six random hex digits, `<short-name>-3f9a1c`, so it
never meets a teammate's. Paste the
item into a file of its own in that shift's `items/`, run `ns pages`, and remove the whole `## Work order`
section (heading, hours, and item) from `$NS/staging/work-orders.md`. An order with hours gets a deadline: write
`now + hours*3600` as a UNIX epoch (`date +%s` on POSIX,
`[DateTimeOffset]::UtcNow.ToUnixTimeSeconds()` on native Windows) to the file `ns path deadline` prints;
one marked finite with no hours gets none. A product-evolution item gets its notebook first:
`ns scaffold product` creates `$NS/product/opportunity-map.md` and `$NS/product/product-research.md` and
keeps any already there. Then run the preflight again for that shift.

## 3. Deadline — read, never asked

The deadline is decided when the work is composed (Hunt's cut, the plan's length, the owner's own edit),
never asked here. Act on its verdict:

- `ok deadline <epoch> (policy …)` — the shift policy is the authority. Write that epoch to
  `$SHIFT/runtime/deadline`.
- `ok deadline <epoch> (file …)` — keep the file as it is and record that epoch as the policy's
  `deadlineEpoch`, logging the adoption in `$SHIFT/runtime/shift-log.md`. Never delete the marker.
- `ok deadline none (finite list …)` — correct. The natural end is the last tick.
- `refuse deadline` — an `Ending: open-ended` marker with no clock. Refuse to start, say so in one
  line, and point at Hunt, which asks for hours; never invent a number.

One deadline governs the whole shift: finite items first, the walkthrough soaks up the rest.

## 4. Arm the gate

Every check has passed and the work is known, so the shift begins here. First record the snapshot, the
contract and items the shift starts with; the gate records every later change to them:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --phase snapshot
```

Relay a `warn` line once and arm anyway. A composed or paused shift keeps its policy. Prepare its worktree:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --phase worktree
```

Four lines of these phases, printed by `start-shift` too, are yours to act on:

- `ok worktree <path> branch <branch>` names where the shift works: do every item there, with
  commands run inside that path and files edited under it, never in the owner's checkout. `none`, `host`
  or `not-applicable` means the shift works in the work target as usual.
- `ok keep` names the folder for what must outlast that worktree, deleted whole later.
- `ok branch-name` leaves the branch's name to you. Once the session is bound, and before the first commit or
  the first agent, choose a short one from what the plan builds, what the owner said about it, and the way
  this repository names its branches (`git branch -a`, the contributor guide), and run the command the line
  gives. If it is refused twice, go on with the name the branch has.
- `ok character` means the plan gives you, the Coordinator, a character or skills: run the command it
  names and work as it says.

A `refuse` whose detail says `prepare exited` left the worktree and its branch in place: read that output,
fix the failure in the worktree, and run the phase again. Any other `refuse` arms nothing: relay its lines
and stop.

### Create the marker

```bash
touch "$(NIGHTSHIFT_SHIFT=<name> "$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" path armed)"
```

Native Windows:

```powershell
$env:NIGHTSHIFT_SHIFT = '<name>'
New-Item -ItemType File -Force (& "$NIGHTSHIFT_PLUGIN_ROOT\runtime\windows\ns.ps1" path armed) | Out-Null
```

**This, and nothing else, is what puts a session on shift.** Until it exists the punch list is an
ordinary to-do file: the clock-out gate holds nobody and hardhat's guards apply to no one. Write it only
after the steps above returned zero. A marker left behind by a start that stopped early would put the next
session on a shift it never started.

### Bind this session — before any other tool

Immediately after the marker, make this the next tool call on every host:

```bash
: nightshift-binding-probe
```

On native Windows, the immediate PowerShell probe is:

```powershell
$null = 'nightshift-binding-probe'
```

This harmless probe makes the guard record this conversation as the shift's session and claim its lease,
before item work or the watchman begins. It also makes a concurrent second Start fail when another session
won the claim. Do not read files, search, call MCP, or yield between the marker and the
probe: until it runs no conversation is on shift. Never create or edit the lease directly.

The probe must run cleanly with no hook denial or hook error. If it fails,
remove the marker you created, run Stop, and follow the stale-lease reset the preflight prints as a
repair; do not begin item work or arm a watchman on an assumed claim.

### Record the project, then check the plugin copies

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" projects add
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-preflight --phase bind
```

The first records this workspace on the person's project list. The second
checks that only one Nightshift copy answers this session and that the recorded identity can be resumed. A
refused bind takes this start back itself and prints `ok disarmed`: stop there. One that passes writes
`shift started` into the shift log.

- `refuse copies` names each copy and its version: tell the owner to disable the
  extra copy in that host's plugin settings, leave copies installed by another host enabled, and start
  a new conversation.
- `warn session` — no hook claimed the shift. Say so to the owner in one line with what it says to do, and
  go on: the watchman still watches.
- `warn codex-identity missing` — continue with the fresh-session fallback and say plainly that
  same-thread recovery is unavailable until an identity is recorded.
- `refuse codex-identity` — stop the unattended start. Never pass the value to Codex, print it, or
  guess a replacement.

## 5. Heads-up

Print, and never wait on, the open decisions in `$SHIFT/inbox/decisions/` and in `$NS/inbox/decisions/`,
where filed shifts left theirs.

When the preflight printed an `ask-owner` verdict, tell the owner what it means in one line.
`ok ask-owner on`: significant owner decisions are sent to their phone, and the default is applied
after the stated minutes without a reply. `warn ask-owner`: this host cannot carry a reply back, so
decisions are parked as usual. `warn ask-owner-phone`: say in one line what is not in place, that
`/remote-control` connects this session now, and that Customize sets up the rest. Start writes
neither setting and asks nothing about it.

## 6. Arm the night watchman

Unless the `ok watch-minutes 0 (watchman disarmed)` verdict says otherwise, launch the watchman of the
host you are on:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-watchman --host claude
```

It returns only once the watchman watches: `watchman started (pid N)`, or
`watchman already watching (pid N)` when one is already running. `watchman already recorded` means that
your host's sandbox hides whether it runs, and says when it last woke: relay it and go on. After a
`warn recovery` line, the hook of the same call may say that the watchman runs outside the sandbox now:
tell the owner that. Otherwise tell them what the warning says. Any other result means nothing is
watching this shift. Do not begin item work: relay its output verbatim — it quotes why the watchman did
not arm — and stop until the owner has fixed the cause and Start has been run again.

It revives a session that DIES mid-shift — an API outage, a crash, a killed terminal — and wakes a
Coordinator whose agents have ended. Every host stands down on done, a stop-work
order, or quitting time. `STOP` remains the stop-work order on every host, and the only stop a headless
shift can receive.

## 7. Work

Read the contract, the file `ns path punch-list` prints, in full, then begin item 1 and follow the nightshift skill, which owns the
loop, the gates, the receipts and cited research. From here the clock-out gate
owns the session — it will not let you stop while an item is open for you to work. When
`$SHIFT/runtime/shift-log.md` records `morning receipt render failed`, write the morning page by hand from
`$NIGHTSHIFT_PLUGIN_ROOT/skills/nightshift/references/receipts/morning.md`, which names the file
to write and the fields to fill. Every shift leaves a receipt.
