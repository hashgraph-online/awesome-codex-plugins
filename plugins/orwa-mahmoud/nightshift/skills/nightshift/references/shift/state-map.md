# State files

What each file under `.nightshift/` holds, who writes it, and where it goes. `ns path <key>` prints where
one is, and `ns path --list` names every key.

- `shifts/<shift>/contract.md` and `shifts/<shift>/items/` → the punch list: owner-approved work active in this shift.
- `staging/drafts/<slug>-<id>.md` → one draft or idea: known work for a later shift.
- `staging/drafting-table.md` → the table of the drafts and ideas still open.
- `shifts/<shift>/inbox/parking-lot.md` → unresolved owner decisions, as a table of the decision files, plus the default chosen so work continues.
- `staging/work-orders.md` → timed catalog work composed only through Hunt.

Known later work is a draft, never an order for Hunt or a parked decision, and the drafts are the
owner's: the agent writes one only when the owner asks. A bug found on a shift is fixed
on that shift and recorded in the snag log, never staged for later; only a fix that would change
behaviour users rely on becomes a decision file, with the default chosen and applied.
`park-and-draft.md` beside this page says where each goes and how it is ranked. Each
file keeps its own lifecycle; never reclassify one as another.

## One folder, from planning to archive

A plan gets its folder at its first planning session, `plans/<key>/`. Start moves that folder whole to
`shifts/<shift>/`. Pausing, stopping and resuming leave it there. Archive moves it whole to
`archive/<name>/`. Its name comes from the plan's title, unless `shifts.layout` or `archive.layout` says
otherwise. Inside a shift's folder:

- `README.md`, the shift's home page, which links everything below in order;
- `contract.md` and `items/`, the punch list: what binds the shift, and one file for each item;
- what the plan brought: `plan-record.md`, `discussion.md`, `decisions/`, `.plan-id`;
- `receipts/` — what it delivered; `inbox/` — what waits for the owner;
- `agents/<role>-<item>/` — the record and output of each Builder, Reviewer and Judge;
- `runtime/` — the runtime's own files: markers, lease, policy snapshot, usage, ledger, shift log;
- `rules.json` — rules that hold for this shift alone, when it has any.

A file of one shift is found through `NIGHTSHIFT_SHIFT`, or is that of the only shift there is. What the
shifts share stays at the top: `rules.json`, `state-version`, the index of decisions, `inbox/`, `staging/`,
`plans/`, `product/`, `catalogs/`, `schedules/`, `archive/`, and `runtime/` for what belongs to no shift.

This is `state-version` `5`. An older workspace keeps its files elsewhere (contract and items together in
one `punch-list.md` at `4`, `runs/` and `run/` at `3`, the top of `.nightshift/` before that). Start refuses one with the migration command: `ns migrate-state`
previews the move, and `--apply` makes it on the owner's yes. When a newer version has changes to make
within layout `5`, Start names the same command in one line and starts the shift.

## Every file, and who writes it

The agent is the model working a shift or a skill; the runtime is `ns`, its hooks and the watchman. A page
marked "rebuilt" is written again by `ns pages`; every other file is a record to keep. While a shift is
armed, the guard refuses edits of the rules, deleting the punch list, and deleting or forging the stop-work
order, the deadline, the policy and the other markers below.

### Work and decisions

| File | Written by | What to know |
|---|---|---|
| `shifts/<shift>/contract.md` | The owner; the agent through Plan, Start, Hunt or Quality | The contract, the shift's settings in words and the gates. While armed, it changes only when the owner asks |
| `shifts/<shift>/items/<NN>-<title>-<id>.md` | The same, and the agent to tick | One item: its title, its box, and all it says. The number is its place; the runtime adds the id, which never changes. `ns pages` puts names and links in order after an edit by hand |
| `shifts/<shift>/README.md` | Rebuilt, from the files beside it | Home: the contract, then every item in order with its state and its receipt. A waiting plan has the same page |
| `plans/<key>/` | The planning conversation, each item on the owner's yes; `ns plan-new` makes it | `discussion.md` is the plan's notebook and `decisions/<thread>.md` one open question each. A topic closes with ` · captured: contract.md` or ` · dropped: <why>` |
| `plans/<key>/plan-record.md` | `ns plan-record` and `ns start-shift` only | One line per action: who, when, and the revision it names |
| `staging/plan-record.md`, `staging/records/`, `staging/decisions/` | An earlier layout | Planning records outside a plan's folder. Read, never written for a new plan; Archive and `ns repair archive` file those that are proven to be a shift's |
| `staging/drafts/<slug>-<id>.md` | The owner, in the file, in the app or with `ns draft`; Archive, for the unfinished items of a shift filed for good | A planned or dropped draft keeps its file and its `status` |
| `archive/<shift>/drafts/<slug>-<id>.md` | `ns draft already-done` and `ns draft not-needed` | A draft made of the archived shift's unfinished item and closed on it, no longer one of the project's drafts |
| `staging/drafting-table.md` | Rebuilt, from the drafts | A bullet typed below its line becomes a draft |
| `staging/work-orders.md` | Hunt; `ns scaffold work-orders` creates it | Start cuts an order out of it |
| `shifts/<shift>/inbox/decisions/<slug>-<id>.md` | The agent, or the runtime from a bullet in the parking lot | Header `kind`, `shift`, `item`, `status` (`open`, `approved`, `rejected`, `answered`, `ignored`, `follow-up`), `created`, `by`, `computer` when the person named theirs, `answered`. A `kind: notice` is information, not a question |
| `shifts/<shift>/inbox/parking-lot.md` | Rebuilt, from the decision files | A bullet below its `---` line becomes a decision |
| `shifts/<shift>/inbox/snag-log.md` | Any agent of the shift, by appending | One `- ` bullet each: `finding · evidence · disposition · date` |
| `shifts/<shift>/inbox/messages.md` | The owner's messages and the Coordinator's replies | Private, never shared through Git |
| `.nightshift/inbox/decisions/`, `.nightshift/inbox/snag-log.md` | Archive | What filed shifts left open. `ns decide` and `ns snag` answer them there |
| `.nightshift/decisions.md` | Rebuilt | Every decision of the project, live and filed |
| `shifts/<shift>/runtime/shift-log.md` | The runtime and the agents | The journal, one line per cycle and control event |
| `product/opportunity-map.md` | The agent; `ns scaffold product` creates it | The product-evolution notebook. Archive files its `shipped` and `rejected` entries |
| `product/product-research.md` | The agent; `ns scaffold product` creates it | Its sources and conclusions; Archive files completed entries between shifts |

### Receipts

| File | Written by | What to know |
|---|---|---|
| `shifts/<shift>/receipts/<NN>-<slug>-<id>.md` | The agent writes the prose; the runtime its Tokens, Time and Sessions sections | One per item, found by its id and renamed between shifts to follow the item |
| `shifts/<shift>/receipts/<NN>-<slug>-<id>/` | The agent; reviews and competitions, by their commands | The item's evidence, `reviews/review-<n>.md`, and the owner's comments |
| `shifts/<shift>/receipts/<NN>-<slug>-<id>/commands.md` | The runtime, while `receipts.evidence.commands` is on | What ran for the item; the receipt links it |
| `shifts/<shift>/receipts/README.md` | Rebuilt | The index, with `timeline.svg` |
| `shifts/<shift>/receipts/architecture.md` | The agent, while `receipts.evidence.architecture` is on | One diagram of what the shift touched, with the agent's own `architecture.svg` beside it when it drew one |
| `shifts/<shift>/receipts/database.svg`, and one in an item's folder | Rebuilt from each item's `database.md` | The database changes; `database-picture.svg` beside it is the agent's own and is never written over |
| `shifts/<shift>/receipts/shift-map.md` | Rebuilt at each tick, while `receipts.evidence.fileMap` is on | The files the shift changed |
| `shifts/<shift>/receipts/morning-<date>-<shiftId>.md` | The clock-out gate, unless the agent wrote the owner's own page first | One per ending |

### Configuration

| File | Written by | What to know |
|---|---|---|
| `rules.json` | Setup from the template, then the owner | While a shift is armed, only `ns set-rule` at the owner's word. A shift's own values are in `shifts/<shift>/rules.json` |
| `catalogs/<catalog>/` | The owner | The project's own entries. Purge removes them; Reset and Archive leave them |
| `state-version` | The scaffold, then `ns migrate-state` | Never edited by hand |
| `runtime/work-target`, `runtime/work-mode` | Setup, with `ns work-target` | The repository, the folder, or the chosen repositories |
| `shifts/<shift>/runtime/shift-policy.json` | Composition, or Start's snapshot | Frozen while armed, except by `ns extend` and `ns set-rule` |
| `shifts/<shift>/runtime/deadline` | Start, from the composed hours; `ns extend` | UNIX epoch seconds |
| `.gitignore`, `.git/` | Setup | What Git shares, and the records' own repository when they have one: a private backup with no remote, never pushed, or with a remote the one the team shares, which the owner pushes |

### Where work happens

| File | Written by | What to know |
|---|---|---|
| `shifts/<shift>/runtime/shift-worktree`, `runtime/repository-worktrees/` | Start's worktree phase | Each worktree's path, branch and base. It goes when the worktree is released; the branch stays |
| `shifts/<shift>/keep/<role>-<item>/`, `keep/coordinator/` | The agent of that worktree | What must outlast its worktree and is no code, such as the result of an experiment. Worktrees are deleted whole once merged; this folder is filed with the shift. Git does not share it |
| `shifts/<shift>/agents/<role>-<item>/runtime/` | `ns start-agent` | `agent` (whose agent it is), `worker-output.log` and `worker-result` (its output, exit and times), `reading` (what a Reviewer or a Judge reads), and what it was asked later. Its receipt, snags, decisions and log lines go into the shift's own records |
| `shifts/<shift>/runtime/resources/` | The worktree phase | What `shift.prepare` made for each worktree, for `shift.teardown` |
| `shifts/<shift>/runtime/filed-copies` | Archive, on a shift that still works | What it copied, each with its digest, so the final filing puts the later record in its place |
| `shifts/<shift>/runtime/characters/` | Start, or an agent's first need | The shift's private copy of each character and skill it uses |
| `shifts/<shift>/runtime/evidence/findings.jsonl` | The agent, through `ns evidence` | The ledger, appended only |
| `shifts/<shift>/runtime/usage/`, `events/`, `budget.tsv` | The runtime | Measured time and tokens, and what happened when. Never written or estimated by an agent |
| `shifts/<shift>/runtime/computer-use/` | The runtime | What the shift used of the computer, in small samples. Read it with `ns computer-use` |
| `shifts/<shift>/runtime/watchman.log` | The watchman | Why it did not arm, each try to revive the session, and any error after |
| `runtime/scheduled.log` | Scheduled starts | The output of each |
| `runtime/capabilities.json` | The agent, after a tooling commit | A cache; the manifests decide |
| `runtime/conversations` | The runtime, while the records are shared | The conversation behind each short label a shared record names. `ns conversation <label>` prints how to open it |
| `runtime/project-disk/` | The runtime, when someone asks for the project's figures | The disk its records and worktrees take, as last measured, with the parts worktrees, build output, logs and records. Read it with `ns computer-use --project-total` |
| `archive/` | Archive | Filed shifts, `history-index.md`, and `history/` from History cleanup. Only `ns retain-history --apply` removes from it |

### Markers the runtime keeps

None is edited by hand, and those of a filed shift go with the filing.

| File | Means |
|---|---|
| `shifts/<shift>/runtime/.shift-armed` | The shift is armed: the gate and the guard apply. Start creates it; the clock-out removes it |
| `shifts/<shift>/runtime/.shift-session`, `.shift-lease` | The conversation that works the shift, and its claim |
| `shifts/<shift>/STOP` | A stop-work order, with its reason. Stop writes it; Start clears it |
| `shifts/<shift>/runtime/.ended` | When the shift ended, and the archive folder claimed for it |
| `shifts/<shift>/runtime/.pending-filing` | `archive.automatic` is on and this finished shift waits to be filed |
| `runtime/plan-room` | The open plan rooms, three lines for each planning conversation. Only the owner closes one |
| Other names beginning with a dot in `runtime/` | Locks, counters and notices the runtime clears itself |
