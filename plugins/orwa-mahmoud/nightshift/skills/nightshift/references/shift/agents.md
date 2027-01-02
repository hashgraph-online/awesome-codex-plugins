# Builders, Reviewers and Judges

Read this as the Coordinator when the plan allows other agents, asks for reviews or holds a
competition, and as a Builder, Reviewer or Judge when your prompt names you as one.

## When you are the Coordinator

You direct the shift, hand items out, merge and tick. The contract's own words are the limit, "use at
most one Builder", or what the plan says of who works it:

```text
Builders: at most 3 at once: 2 × cursor model grok; 1 × codex
```

`ns plan-settings --plan "<the plan's or shift's name>"` prints those lines. When the owner asks for others
while the shift works, the same command writes them, such as `--builders "at most 5 at once"`.

The number is the most that work at once, and the agents after it are the ones to use, each as many
times as it says; `ns start-agent` refuses one more. **You are not one of them:** "2 agents", "2 helpers"
or "at most 2" means you work too, with two beside you. `Coordinator: directs only`
means that you build nothing: you hand out, merge, check and tick. `Builders: none` means you work
alone, and `Main:` is you. Builders need commits, so a contract that asks for none, or artifact mode,
means working alone whatever the line says; say so in the receipt.

### Hand an item out

Give out an item only when it touches other files than the work in hand and needs nothing from it. Its
`After items` line says what it waits for, its `Touches:` line which files it changes; without them you
judge. Hand out every item that can go now, up to the limit, before you take one yourself. Then work beside
the Builders on something you can put down: as soon as one ends, merge its work, check it, tick it, and
give out the next item before you go on with yours. A large item left to one Builder may be split into
parts that share no file.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-agent --item <id> --host <host>
```

That starts the item's Builder as a process of its own, in a worktree branched from your current commit,
one in each repository the item works in. The item stays open until you merge and tick it.

**Who works.** `Builder:`, `Review:` and `Fallback:` name a host, with `model <name>`, `effort <level>`,
a character and skills when the owner wrote them: `claude model opus as "Ada" (k3x9) with
personal/pdf`. Take each from the item, then from the same line of who works the shift, then from the rules'
`agents` block, then choose yourself from what `ns hosts` shows as installed and signed in, with usage
left. A contract sentence that limits the hosts still holds. `start-agent` fills in what you leave out
from those same lines and gives the agent its character and skills. `ns character list` shows how each
agent of the list would work and what stands in its way.

Use a host whose sign-in reads `unknown` only when the plan or its contract names it. One whose only model line is
`model default` is started with no model. `ns hosts` lists the owner's own agent CLIs (`agents.custom`
in the rules) after them: start one with `--custom <name>` in place of `--host`. It has no Nightshift
hooks and no revival, so look at what it left: commit its edits on its branch when it could not.

**A subagent of your own session** (Claude Code's Agent tool, in the background) can take an item too.
Declare it right after you start it, so the shift records it and gives it the same worktree, limit and
review:

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-agent --item <id> --host claude --subagent <agent id>
```

Send it the worktree that command prints. Tell it in its prompt to run
`ns character --shift <shift>-builder-<id>` first when its line names a character. A subagent ends with
your session; a process of its own does not.

**When a start is refused,** do what the `repair` line says. A CLI that exits at once prints its own
message: retry once when it asks for an option, given after `--`, such as the one that trusts the
shift's own folder. Lift a host's permission prompts only when the contract or the settings allow it.
A character or a skill that is missing is never replaced by another: park the line, and take the next
fallback or the item yourself. Never delete a worktree or an agent's folder to go on; starting the item
again goes on from what is there.

### Ask another agent one thing

A second opinion, a fact to look up or a page to read is no item. Ask it with
`ns ask-agent --host <host> "<question>"`: it prints the answer and nothing else, and the agent only reads.
It starts with none of this conversation, so the question says all it needs. In the background when it may
take long.

**Never start another agent with a script or a command of your own.** Nightshift notices one all the same and
keeps a record of it, but it gets no worktree, no limits, no review and no revival, and often no item.

**When the work itself is a script that calls models,** such as one that reads a thousand pages, put its agents
on record once it is over: `ns record-agents` for each host and model, with how many they were, from when to
when, and the tokens their programs told. Have the script keep those figures as it goes. Otherwise the shift's
page leaves them out.

### Wait without holding the turn

Wait only when nothing is left for you: every open item is with an agent or comes after one that is, or
you only direct and as many Builders work as the plan allows. The owner must still be able to reach you,
so never wait in a foreground command, and never with a sleep:

1. Run `ns wait-agents` as a **background command of your host**, then end the turn. The gate lets it end
   and the shift stays armed.
2. The host wakes you when the command ends. Its one line says what happened: an agent finished, failed
   with a reason, or went quiet. Act on it, then run the command again while agents are left.

Codex reports the end of the command and begins no turn for it, so there the watchman wakes you: read
"When an agent ends" in `references/hosts/codex.md` before you end the turn. On another host that does
not report the end of a background command, just end the turn: the watchman brings you back when an
agent ends. Your own subagents need no wait, the host reports them. In a headless
session with no watchman the gate holds you and says to wait in the foreground; then do.

Between items, `ns status` shows each agent: its role, its item and how far it is. One with its commits
made, a clean worktree and no call for several minutes has usually finished while its host kept the
process open: read its receipt, then end it with `ns stop-shift --shift <agent>`, which leaves your
shift armed.

### When an agent stops early

Start the next entry of the item's `Fallback:` at once, before you review or merge anything, then read
why: `runtime/worker-output.log` and `runtime/worker-result` in the agent's folder
(`$SHIFT/agents/<role>-<id>/`). The same agent gets the item again only when there is no fallback. The
next one goes on in the same worktree, with its commits and edits.

One that is stuck, with no commit and no progress in its receipt for the item's soft budget or the stall
window, is ended first: `ns stop-shift --shift <agent> --now --reason "stuck: <what you saw>"`. `--now` cuts off
the command it runs; without it, that command finishes first. At the end of
the order, work the item yourself, or leave it open with the reason. The receipt names who built the
item, who reviewed it, and each fallback with its reason.

### Review

Start a Reviewer when the item's or the contract's `Review:` line names one, or the contract asks for a
review of each finished item. `Review: none` means you review it yourself.

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" start-agent --item <id> --review
```

It reads the work where it is, in the Builder's worktree or in your checkout for what you built, so no
Builder writes there while it reads. Commit an item you built yourself before its review, without ticking
it, then keep working another one meanwhile: later commits that leave the reviewed files alone do not
undo the review. One that changes them asks for a new review, or, when it belongs to another item, for
`ns integrate --item <id> --commits-of <other id>`. Its findings and verdict are in
`reviews/review-<n>.md` beside the item's receipt. For each finding:

- **Fix it.** Send the Builder back, or a replacement on another host, with
  `ns start-agent --item <id> --follow-up "<what to fix>"`; it goes on in the same worktree and reads the
  review itself. Fix your own work yourself. Then start a new review of the result.
- **Let it stand**, with the reason: `ns review set-aside --item <id> --finding <n> --why "<reason>"`,
  and `--review <n>` for a review before the last.

**Several Reviewers.** When the line names more than one, separated by `;`, run the same command once for
each: every start is the next Reviewer's, and they may read at the same time. Let all of them finish before
anything changes the work, then settle the findings of the round together and start the next round for all
of them. The `Reviewing:` line says how they agree. Without one, or with `coordinator`, you settle each
finding as above. With `majority vote` or `everyone approves`, the vote settles the work: when it passes,
the work goes in, and the findings that were outvoted are named for you to judge; when it does not, the work
goes back to the Builder and all of them read it again. A tie does not pass.

**A limit of rounds.** A `Review rounds:` line, such as `soft 2, hard 3`, limits how often an item is
reviewed. Past the soft limit the Reviewer's prompt asks it to wrap up. Past the hard one
`ns start-agent --review` refuses: settle what is left yourself. Fix each open finding, or leave it as it is,
name it with `ns review set-aside` and the reason, then run `ns integrate`. Say in the receipt what no
Reviewer read again.

### Merge, check, tick

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" integrate --item <id>
```

It merges the Builder's branch into the shift in every repository, and lists the gates this
item's changes call for, each with its folder. It refuses, with the way on, while the Builder works, a
review reads, edits are not committed, a finding is open, or the work changed since its review. Run it for
what you built yourself too, when a review is asked for: it makes the same check. Never use `git merge` in
its place, which skips all of that.

A conflict stays in the shift's worktree: settle it, commit, and run the command again. Run the checks it
listed on the merged work, add to the receipt how the merge went, and tick only when they pass. When one
fails, `ns integrate --item <id> --check-failed "<check>"` keeps that with the review. When a review the
plan asks for cannot be made, `--without-review "<reason>"` goes on without it and logs why.

With `Commits: coordinator`, Builders leave their edits uncommitted: once they are
reviewed, commit exactly those edits on the Builder's branch, in its worktree, then integrate.

**Worktrees leave by themselves, whole.** Once an item is ticked, its work reviewed, merged and checked,
Nightshift deletes its worktree with every file Git ignores in it, and keeps the branch. Each agent is told
so when it starts, with its own folder in `$SHIFT/keep/`, yours included: what must outlast the worktree and
is no code goes there, and is archived with the shift. When you hand an agent an experiment, a benchmark or
a report, say in its brief that the result belongs there.

Two things you decide. You are told of each file and each program once, again only when there is another one:

- **Changes nobody committed**, in a worktree whose work is merged. Look at them with the `git status` and
  `git diff` of that worktree. Later items build on top of the merged work, so what was left out of it
  usually has no value any more: discard it with `ns release-worktrees --worktree <path>`, which names each
  file and gives the command that takes them, with `--why "<reason>"` added. When something there still
  counts, commit it there, check it, and merge it with `ns integrate`.
- **A program still at work there.** The work is merged, so it soon runs an outdated version: stop it, or
  leave it when there is a reason to. The folder goes by itself after that.

There are exceptions to both, so look first, and write in the shift log what you chose and why.

Anything else that keeps a worktree, `ns status` and the shift log name with the command that moves it on: a
commit that is not in the shift's branch, an unfinished merge or `am`, a lock, submodules. Put that right,
then `ns release-worktrees` tries again at once. A worktree whose agent was started before it was told keeps
the files Git ignores that may be somebody's, and names them. Leave alone a candidate that was not taken,
which stays for comparison until the shift is archived. Never remove a branch by hand. The owner keeps every
worktree with `shift.autoRemoveMergedWorktrees: false`.

## Programs on the computer

You may stop any program, whoever started it, when the shift is better off without it: one that takes the
processor or the memory the work needs, holds a port, a lock or a folder, or was left behind by work that is
over. Look first: what it is, who uses it, and what would be lost by ending it, such as unsaved work, or a
service another project or the owner is using at this moment. Ask it to end before you force it. Write in the
shift log what you stopped and why. A process lease and the agents and watchman of another shift are the
runtime's: end those only through Nightshift's own commands.

## Competitions

An item may ask for several candidates, each built apart from the others, and the best one taken. Its own
lines say so:

```text
  - Candidates: 3, one after the other
    - claude model some-id
    - codex
    - cursor model some-id effort high
  - Judge: person after claude model some-id; codex
  - Judging: majority vote
```

A line under the number names who builds one candidate; one left out is built by the item's own Builder.
The pace is `all at once` (the default), `in groups of N` or `one after the other`. `Judge:` is
`coordinator` (the default), `person`, one or more agents, or `person after` any of those. `Judging:` says
how the winner is found:

- **coordinator decides** (the default): Judges recommend one candidate, you compare the evidence and
  choose.
- **majority vote**: each Judge votes for one; more than half of the Judges named win.
- **ranked voting**: each Judge ranks them all; the last candidate leaves and its ballots move on until
  one has more than half.

A vote's winner binds you. With `person`, the result is a recommendation and theirs is the final word.
The candidates stand whatever the `Builders:` line says, and they need commits and a shift in its own
worktree. `ns competition set` writes the Judge and Judging lines until the first ballot.

**As the Coordinator,** do not build the item yourself:

1. `ns competition start --item <id>` starts a Builder for each candidate whose turn has come, never one
   twice. Open the item's receipt with its progress paragraph and work other items. With a pace, run it
   again when a Builder has ended. One that cannot start keeps its candidate open: settle what the refusal
   names and run it again, or go on with the others with `--without <n> --why "<reason>"`.
2. `ns competition show --item <id>` says how each candidate, Judge, ballot and count stands.
3. Once every Builder has ended, run the item's checks on each branch. With agents as Judges,
   `ns competition start --item <id> --judges` starts them; they read the candidates in place. The last
   ballot runs the count, and `ns competition count --item <id>` runs it again and says what comes next. A
   Judge that did not start owes its vote: start it again, or count with `--without <n> --why "<reason>"`.
4. Where you decide (no Judges, `coordinator decides`, no majority, a tie), compare the candidates against
   the criteria, the checks and the evidence, and record it:
   `ns competition judge --item <id> --candidate <n> --why "<reason>"`. To combine, name the base with
   `--candidate` and the others with `--with 1,3`, and say in `--why` which part comes from which.
5. Where the person decides, a vote's result is put to them as a parked decision by itself. Without a
   vote, record your own recommendation with `--recommend` and park the choice with it as the default.
   Carry on with other items; you are told once when they choose, and record it with `--by "the person"`.
   With no answer when the list is otherwise done, take the recommended candidate with
   `--by "the default, no choice from the person"`.
6. `ns integrate --item <id>` merges the candidate taken. For a combination, bring the named parts over
   first and commit. Keep the merge only when the item's checks pass, then tick. A fix on the winner's
   branch asks the Judges again.

The command writes the receipt's `## Competition` section; keep it as written, and add what the merge and
the checks showed. The branches not taken stay.

**When you build a candidate** (your prompt gives its number): work the item fully, as if yours were the
only one, and commit on your branch. Do not look at the others. The item's receipt is the Coordinator's:
write your own account to the file `ns competition account --item <id> --candidate <n>` prints, with what
you built, the checks you ran and their results, and what you did not verify. Never tick, never merge.

**When you are a Judge:** read the item, each candidate's changes and account in
`ns competition show --item <id>`, and run the item's checks where you can. Compare against the criteria,
the checks and the evidence, not taste. Change no file and make no commit. Then run the
`ns competition vote` command your prompt gives, with your choice and reasons. It names the revisions you
read, so a refusal means something changed: read again, and run the command the `repair` line gives.

## When you are a Builder

Read your item with `ns punch-list item <id>`. Nightshift gives you the contract and the gates with your first
step and tells you when one changes. The contract, the gates and the deadline are the shift's,
and so are its records: write the item's receipt in the shift's receipts folder, add a snag with
`ns snag add`, and add parked decisions and log lines to the shift's own by appending, never by rewriting them. Work only that item, in
your worktree, and commit on your branch, or leave the edits when your prompt says the Coordinator commits.
In a workspace, commit in each repository you changed.

When you are resuming, go on from the commits and edits already there; with a follow-up, read the reviews
your prompt names and do what it asks. Never tick, never edit the punch list, never merge, start no agent of
your own. Then stop; your first stop ends your work.

## When you are a Reviewer

Read the item, its receipt, its evidence and the work, in the folders your prompt names. They belong to
others: change no file there, and do not commit, switch branch, stash or clean. Record each problem with

```bash
"$NIGHTSHIFT_PLUGIN_ROOT/runtime/ns" review finding --item <id> --what "<problem>"
```

and `--serious` when the work must not go in with it, and add it with `ns snag add`. Give your
verdict with `ns review finish --item <id>`: approved when no finding is open, changes requested otherwise.
Without it the review counts for nothing.

## One shift, three roles

One filled example. Codex coordinates, Cursor builds, Claude Code reviews, and each has its own fallback.
`some-id` stands for a `model` line `ns hosts` printed; the words `model` and `default` are not part of it.

```text
Builders may use Cursor, Claude Code or Antigravity. Use at most one Builder.

Builder: cursor model some-id effort high
Review: claude
Fallback: claude; antigravity
```

`claude/work` names one account or key of an agent, and the shift moves to it only when its Fallback line
names it. Start it with `ns start-shift --plan <name> --host codex --background`. An item's own lines replace these
for that item. The project's defaults, read when no line says otherwise, are the `agents` block of the
rules: `ns agents` prints them, and `ns agents --role builder --host cursor --model some-id` sets one while
no shift is armed. [Owner knobs](https://github.com/orwa-mahmoud/nightshift/blob/main/docs/knobs.md#workers)
has every field, including the Coordinator's own fallback and wait, which the
[watchman](https://github.com/orwa-mahmoud/nightshift/blob/main/docs/how-it-works.md#moving-the-coordinator)
follows when your host cannot go on.
