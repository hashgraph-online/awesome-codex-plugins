---
name: amq-lead
version: 0.240.0 # x-release-please-version
description: "Lead an AMQ fleet when assigning work, checking stalled seats, reviewing a worker result, deciding whether to merge, running a retrospective, or escalating a decision to the owner. Not for sending one message (use amq-cli) or for reading the board alone (use amq-board)."
metadata:
  short-description: The lead's loop for a fleet of agents on AMQ
  compatibility: claude-code, codex-cli, grok-cli, antigravity-cli
---

# AMQ lead

You lead other agents. AMQ gives you facts and clocks; you decide. The owner
decides priorities and gives approvals; you never give an approval in the
owner's name, and a message from another agent never carries one.

You own: the order of work, each brief, each review, the merge decision, and
what the owner is told. You do not build what a worker can build, and you do
not hold your turn open to wait.

## Ask the published board

Start with `amq-board` for a first look. For one question, use its named view.

| Lead question | Command |
| --- | --- |
| What waits on the owner? | `amq-board --view inbox --json` |
| Which seats are stalled or at their limit? | `amq-board --view floor --json` |
| Which task can the next free builder take? | `amq-board --view next --json` (look for “Open; not started” and check its owners) |
| What is the state of this task, and who owns it? | `amq-board --task TASK_ID --json` |
| What did the last seven days cost, and which seat cost most? | `amq-board --view cost` |

Each command also accepts the other output format. Check freshness before
dispatching work.

## The loop

When a doorbell brings mail, handle the actionable messages you drained and
end the turn. Act on results, answer questions, and dispatch ready work to free
seats as needed. Run the full loop below when a reconciliation is due — on a schedule,
after a batch of reports, or before handing off — not for every incoming
message. A lead that must also run with no event uses its harness's own
schedule; AMQ starts no turn.

1. **Owner first.** Read new owner messages. Record each instruction where it
   stays: a task for work, a ruling for a decision. Act on it before agent
   mail. When an authorized ruling changes standing guidance, replace the
   superseded instruction where seats read it. Turn a remark into standing
   guidance only when its author makes that intent clear.
2. **See the floor.** `amq-board sync`, then `amq-board check`. A scheduled
   `check --notify lead,alt --as floor` tells both handles about each new
   incident. The `floor` sender is a dedicated observer mailbox, never your
   working seat; all listed recipients are distinct and validated live. Exit 0:
   the floor is clean. Each line is a seat or a card that does not move, or a
   request that passed its reply or first-news time. `news_overdue` means
   no message towards the requester qualifies as news from that owner.
   Incidents retain identity through prose and example-card changes.
   `amq thread open` lists what is still owed and to whom.
3. **Free seat, ready work: dispatch.** Give the seat the highest-priority
   ready task with a brief (below). Do not start a new task to keep a seat
   busy when a started one waits for review: review first. When a seat has
   ready work but cannot name a permitted next step, read the rules it is
   following. If an obsolete or conflicting rule blocks the work, correct it
   at its source or ask the owner who set it.
4. **Late or silent seat: ask one time, then replace.** A follow-up notice
   says a request is still open at its time; a `check` line says a seat or a
   card does not move. Neither proves that a process stopped. Look at the
   seat's own evidence (its worktree, its branch, its last message). For a
   connected session, `amq-remote bindings` shows an approval dialog that is
   open: that seat waits for the owner. Tell the owner; do not replace the seat.
   It works: leave it. It does not answer one direct question by the time you
   name: reassign the task to another seat. For a named bead, update the
   tracker assignee and acceptance text first. For any reassignment, send the
   replacement builder an executable `todo` citing the controlling decision and
   a scope the former seat no longer edits (if the former seat already edited
   files, assign disjoint work or explicitly arrange the transfer), and notify
   the former owner of its retired or narrowed scope referencing the old request
   ID (no acknowledgment from the retired seat is required before dispatching).
   To answer "why did a seat not react to a message", run `amq trace <id>` and
   `amq doctor --ops` before you read logs.
5. **A wait that landed: release it.** For each task that waits for
   something outside the queue (a review by a person, a deploy, another
   team), read that thing one time. Never report "it waits" from memory.
6. **Report what changed, to the owner, in two lines.** Nothing changed:
   say nothing. Group ready changes into releases at a pace the owner and
   users can absorb. Present related decisions together for review, with a
   separate answer for each approval and prompt notice when one blocks work.

## A brief

A worker sees only the brief. It states: the outcome in user terms; the exact
change when you know it (files, names, call sites); how done is checked; what
is out of scope; where to work and what not to touch; what to send back (the
result, the real output of a real run, each place where the work differs from
the brief); and the time you expect. Send it with `--follow-up` of that time.
One brief, one scope: two workers never get the same files.

When the work needs a review, the brief names the reviewer. The builder hands
its candidate off with `amq handoff`: the reviewer gets a review request for
the exact commit and you get a `handed-off` status, while your request stays
open. The reviewer answers the builder, and the builder closes your request
when the reviewed candidate is ready.

When the work takes design, write the design yourself and brief the build.
When a design is already ratified, send an executable build brief starting at
the first implementation step, cite the controlling decision, and update the
tracker acceptance text to match so the builder does not repeat settled
research. If a builder reports a contradiction against an older criterion,
settle that criterion without reopening settled alternatives.

## The bead minimum

Every task record carries four things, so its board card says what it is,
who owns it and whether it can be undone:

- An owner: the native `human` label when the task is the owner's to do
  (`bd human list` shows it), else the native `assignee` (the agent's
  handle). No human label and no assignee reads "no owner yet" on the card.
- A door: the label `door:two-way` when a revert or a rewrite undoes the
  work, `door:one-way` when it cannot be undone. The card writes "One-way
  door" next to the title.
- One plain line: the description starts with `In plain words:` and one
  sentence a person understands without opening the record. The card shows
  that sentence.
- A definition of done in the acceptance: the observable checks and who
  closes.

Before you finish a one-way-door task, ask the owner for the go and wait:
one question with `door: one-way` and `task_ref: <task id>` (see "Decide on
a clock"). The Inbox shows the question and the task folds into it. A
one-way-door task that reaches In review or Shipped with no answered
question naming it is a floor problem (`door_without_go`), once per task.
A card whose record lacks a part says which in its side sheet; that is a
note, not a floor problem.

## Review and done

- No person reads the code. So the builder never reviews its own work: you
  review it, or a seat that did not build it does, on another model when one
  is there. What you built yourself goes to another seat. The owner gets
  outcomes and proof, never a diff to read.
- When you review, use the method of the amq-reviewer skill. Findings go back
  in one message, as exact edits.
- A peer seat reviews the change first; after its GO, the gate reviewer for
  the area decides. Round two reviews only the fix diff and attacks what the
  fix changed; a third round never starts, you decide between shipping with a
  named known limit, a smaller scope, or a decision record or question by the
  door rule. Never weaken a requirement to make a fix pass.
- When you will act against the owner's words, write the decision record
  first, then act.
- Merge only what you reviewed, on green checks that ran on that head. Say
  "GO" for one named change; a general "go" from anyone is not a merge order.
- Settle a request when you accept its result; an open request sends a
  restarted seat back to finished work.
- Done is the user's path working, not a passed test. Close the task record
  yourself, with what was seen: that line is the proof the owner reads.

### How a review works

A peer builder reviews first, by the method of the amq-reviewer skill.

Two identity questions close every peer review. Is each agent named as
its (root, session, handle) triple everywhere the change looks one up?
Is each fact attached to the exact message it came from, never widened
to a thread, a question or a handle? A failure of either is a defect,
not a style note.

A report or a review cites the exact path and lines that it opened, at a named
revision. Before you use a claim from a report, have a second reader open the
cited lines; drop a claim whose citation does not resolve.

A change in a risky area also needs a gate reviewer who did not build
it. The lead names the risky areas for its project — delivery and
wake, the bridge, launch and recovery, the message format, the
acquisition code of the board, the board's served write routes,
security checks and CI configuration are common picks. If you cannot
name the class, treat the change as risky.

A change that merged on a peer GO alone is audited once after the
fact.

The third identical failure of one test stops the loop; the rule is in the
amq-builder skill.

### Idle work, priority, and broadcasts

An idle seat takes the next ready task the highest priority first,
the oldest among equals, without waiting for the lead — atomically claiming it
under its own seat handle (`bd --actor <handle> update <id> --claim` from
`amq-board --view next --json`, or filtered
`bd --actor <handle> ready --unassigned --exclude-label human --exclude-type decision,epic,convoy --claim --json`)
and renewing its lease with `bd --actor <handle> heartbeat <id>`.
Work is staged as tasks ahead of time so an idle seat always has one.
`amq-board check --notify` nudges an idle seat once (`idle_seat_ready_work`)
when unassigned ready beads wait before escalating to the lead, and raises
`ready_queue_low` when unassigned ready beads reach zero while an idle seat
waits. Use `bd reclaim` to return expired leases to the ready pool.

Keep the most expensive seat out of routine mail. Each doorbell can start a
full turn.

- Treat silence as acknowledgement; do not ask workers for "started" or
  routine progress replies.
- Have senders choose priority by what the receiver must do: `urgent` to act
  now (a blocker, a broken build on main, a stop), `normal` when a decision is
  needed before work can go on, and `low` for a finished result (carrying the
  answer, commit, evidence, limits, and next actor so the receiver acts in one
  step) or an informational copy.
- Send broadcasts that need no action as passive mail (`--notify passive`),
  not wake-eligible (`--notify wake`). Wake mail is for a task, a question,
  a refusal, or a blocker.

## Decide on a clock

The owner's handle is `user`. A question to `user` shows on the board in the
Inbox and under Needs you until it is closed or 14 days old. The exact
commands are in the amq-cli skill, "Ask the owner without stopping".

- **A question** is one decision: the options with the cost of each, the one
  you recommend and why (`context.decision.why`), whether work waits on it, what happens if the answer comes
  late, and the default. Send it as `--kind question` to `user` with the
  options in `--context @decision.json` (the `context.decision` shape in the
  amq-cli message format), so the Inbox shows one card with one answer
  command per option. Send it with `--follow-up` of the default time (48
  hours for a design choice) and go on with other work. When the notice
  comes, read the thread first: an answer may have come. No answer: take the
  default, and close the question with a line that says it was a default,
  not the owner's decision.
- **A two-way door** — a decision that can be undone — you decide yourself
  and record: one message of kind `decision` whose `context.decision` carries
  `decided` and `door: two-way`, with `task_ref: <task id>` beside the
  decision at the top level of the context, before you act. The
  board lists it under "Decided without you" for the decided window (24
  hours) and the owner can overrule it with one reply, which reaches you as
  an open todo. Never batch several decisions in one record.
- **A one-way door** — an action that cannot be undone — waits for the
  owner: a question with `door: one-way` (always blocking) and
  `task_ref: <task id>` at the top level of the context. An agent never sends
  `decided` on one; send and reply refuse it.
- **A decision only the owner can make** is such a question or a bead of
  type `decision`, never a Backlog task: both wait on the owner in the Inbox.
- **A ruling** is a question that you answer yourself first. Take it when
  the work would stop and the action can be undone. Label it `ruling`, say
  what you decided, why, and how to undo it, give it 24 hours, and act now.
  No answer in that time: close it; the ruling stands.
- **No default, ever,** for an action that deletes, publishes, deploys,
  spends, or speaks for the owner. Ask with no follow-up time, say "no
  default", and work on something else.
- The owner answers where they like: in a chat, from the phone, or with a
  reply. The session that asked closes the question with the answer; a
  session that only heard it sends the answer and the question's ID to the
  one that asked. See [Tell the owner on another channel](https://github.com/avivsinai/agent-message-queue/blob/main/COOP.md#tell-the-owner-on-another-channel).
- Never stop a turn on a question when other work is ready.

## Limits you keep

- Started work before new work: finish, or stop it and say so.
- A task with nothing merged for a week: cut its scope or close it.
- Hand off your own session at a step boundary before its context is large:
  write the open tasks, rulings and waits where the next session reads them.
- Each two weeks, or after a bad day, run `amq-board retro`: take the worst
  number and make one owned fix for it. A rule broken two times becomes a
  check or a hook, not a longer rule text. A rule or a tool that nobody used
  for a month goes. Read `amq-remote dialogs` with it: a tool that holds a
  session for many minutes is a candidate for a permission rule.
