# Recommended — work to completion, and park what is the owner's

## When to use

Every shift that works while the owner is away. Its sections are the contract a plan carries
beside its items, and the agent keeps them for the whole shift. How the shift's questions, checks and
length go, and whether its work is committed and pushed, is not part of it: those are settings, sent
to the agent with each item.

## Never idle; the owner's decisions are parked

- A decision that is genuinely the owner's is a decision file, in plain language, with the most
  sensible production-grade default chosen so work continues. A fact only the owner knows, such as
  a price, a date or a policy, is one too: use a sensible value and park it. Whether the owner is
  asked about it, and how long the shift waits for an answer, is the Questions setting in force.
- A bug found while working is fixed on this shift and recorded as a snag file with the fix as its
  disposition — never staged for later, never left for the owner to decide. When the Bugs setting in
  force says so, one outside this shift's own work is only recorded, open. Only a fix that would
  change behaviour users rely on is the owner's: park it as a decision file, with the default
  chosen, apply that default, and keep working. The drafts are the owner's; write one only when
  the owner asks.
- There is always a next concrete edit. A walkthrough cycle that finds nothing new is success, not
  idleness.

## How the shift ends (and only these ways)

- **Done** — the box of every item in `items/` is `- [x]`, or `- [-]` for an item stopped at its hard
  budget, which is never ticked. The ticks are the truth; no magic phrase ends it.
- **Stop-work order** — `STOP` exists (the Nightshift Stop skill, or
  `touch "$SHIFT/STOP"` on POSIX, or
  `New-Item -ItemType File -Force "$SHIFT\STOP"` in native Windows
  PowerShell). Open boxes stay
  open as the record of where work stopped.
- **Quitting time** — past the end the Length setting in force names, the gate clocks the shift
  out. Start NOTHING new past the whistle, finish the unit in hand, then clock out.
- **Orderly clock-out** — if a shift must end with work in hand, commit it as a `wip:` commit
  (repository mode, when the Commit setting in force commits) or mark the item's receipt under `$SHIFT/receipts/` in progress (artifact mode),
  plus one handover line in `shift-log.md`, then stop.

## The standard — what "done" means

- Production-ready, best effort, every time. No stubs, no "future feature", no "documented for
  later", no trivial-only edits. If you can do it now, do it now.
- Effort is never a reason to defer. "This deserves a focused session" — this IS the focused
  session. Size, difficulty, or hours already spent never justify a stub, a narrowed scope, or
  splitting an item for later. Only correctness does.
- Run the checks, the commands of the `## Gates` block below, when the Checks setting in force
  says. A check that runs must be green.
- No suppression — fix root causes. No lint disables without a written reason next to them.
- In repository mode, commit as the Commit setting in force says: conventional commits, as many
  as the work calls for, or none, with every change left for the owner to review. One artifact
  receipt per item in artifact mode under `$SHIFT/receipts/`. Never fake a tick.
- Work alone, unless a line here names other agents.

## Site discipline

- **Deletion is not completion** — never remove an item or edit this contract to end the shift. If
  either is ever altered, restore it, then tick only after the item is complete.
- **History is append-only on shift** — no `reset --hard`, no `commit --amend`, no force
  operations. Catching up with the base branch is a merge. The night's receipts must survive to morning.
- **Pushing follows the Push setting in force** — without it, commits stay local and the owner
  reviews and pushes; push only where an item explicitly says to. Never push with force.

## Immutable

This file is the contract. It binds the agent for the shift — never modify, trim, or reword it. The
owner may edit the `## Gates` block anytime, so re-read it each item. Only the items change.
