# State files

What each file under `.nightshift/` holds. One copy; every skill that stages, promotes or files
work points here.

- `runs/<run>/punch-list.md` → owner-approved work active in this shift.
- `runs/<run>/README.md` → what the run is, when its folder is opened.
- `staging/drafts/<slug>-<id>.md` → one draft or idea: known work for a later shift.
- `staging/drafting-table.md` → the table of the drafts and ideas still open.
- `runs/<run>/inbox/parking-lot.md` → unresolved owner decisions, as a table of the decision files, plus the default chosen so work continues.
- `runs/<run>/inbox/decisions/<slug>-<id>.md` → one parked decision, so answering one does not rewrite another.
- `.nightshift/decisions.md` → every decision of the project, live and filed. A decision carried forward is listed with the shift `live`.
- `.nightshift/inbox/decisions/` → unanswered decisions carried forward from a finished run. `ns decide` answers them there.
- `.nightshift/inbox/snag-log.md` → open snags carried forward from a finished run.
- `staging/work-orders.md` → timed catalog work composed only through Hunt.
- `staging/plan-record.md` → the plan room's notebook: how each plan was reached.
- `staging/plans/<key>.md` → one plan each: a complete punch list waiting its turn.
- `staging/decisions/` → on a site that shares its decisions, one planning question and its answers per file.

Known later work is a draft, never an order for Hunt or a parked decision, and the drafts are the
owner's: the agent writes one only when the owner asks. A bug found on a shift is fixed
on that shift and recorded in the snag log, never staged for later; only a fix that would change
behaviour users rely on becomes a decision file, with the default chosen and applied.
`park-and-draft.md` beside this page says where each goes and how it is ranked. Each
file keeps its own lifecycle; never reclassify one as another.

## Layout

`state-version` `3` keeps each shift in its own folder, `runs/<run>/`, and what every shift shares
at the top of `.nightshift/`: `rules.json`, `state-version`, the receipts repository's `.gitignore`
and `.git/`, and `support/` after an export. A run folder is named by `runs.layout`, the same
choices as `archive.layout`; Setup creates the first one. Each folder names what it is for:

- `runs/<run>/` — one shift: its `README.md` (what the run is), `punch-list.md`, `STOP` while a
  stop-work order stands, `receipts/` (what it delivered), `inbox/` (what waits for the owner's
  verdict: the parking lot, one file per parked decision, and the snag log) and `run/` (the runtime's
  files for that shift: markers, the lease and session, the policy snapshot, usage accounting, the
  ledger and the shift log). A finished run — ended, with no open item and no stopped item —
  leaves nothing behind: what is left is filed at the same paths under `archive/`, lease and lock
  files are dropped, and the empty folder is removed. A page that is only the shipped template
  does not keep the folder; a paragraph a person wrote stays and is named. The shift's worktree,
  and each helper's and reviewer's, is removed once that branch is merged into the owner's
  checkout; the branch is kept. An unmerged branch, or a worktree with uncommitted changes, stays
  and is named. A folder or branch already gone is not an error. What still needs the owner is
  carried forward instead of being filed with the run: open items to a plan (`plan-new
  --from-run`), unanswered decisions to `.nightshift/inbox/decisions/`, open snags to
  `.nightshift/inbox/snag-log.md`. The owner is asked once; unattended filing (`.pending-filing`)
  carries them forward on its own, since nobody is there to answer. A decline leaves open items on the run, and files the remaining
  decisions and snags only when nothing is open or stopped. A stopped item stays on the list and
  keeps the folder. A plan that already has the key is kept, and that run's list is left as it is.
- `staging/` — work waiting for a later shift: the drafts, the work orders, the plans and
  the plan record.
- `product/` — the product-evolution notebook: the opportunity map and the research notes.
- `archive/` — filed shifts.
- `run/` — what the runtime keeps for the whole workspace: the work target and mode, the plan room,
  the lock, the tooling cache and the scheduled-run log.

A file of one run resolves inside the run its session or command names (`NIGHTSHIFT_RUN`), or inside
the only run when there is one. A workspace at state-version `2` keeps the shift's files beside the
shared ones, and one at `1`, or with no marker, keeps every file at the top of `.nightshift/`; the
runtime reads and guards each where it is. `ns migrate-state` previews the move into the current
layout and makes it with `--apply`; Doctor and Setup describe it.
`lib/state-layout.tsv` is the one table the core reads, with every path each file has had, and
`ns path <key>` prints where a file sits in this workspace.

## Every file, and who writes it

**Written by** names who may change the file: the owner, the agent (the model working the shift or
running a skill), or the runtime (hooks, helpers and watchmen). **Rebuilt** says whether the
runtime can regenerate it from other records; a file that is not rebuilt is a record to keep.
While a shift is armed, hardhat refuses writes to `rules.json`, refuses deleting the punch list,
and refuses deleting or forging the control files: `STOP`, and in `run/` `.shift-armed`, `.ended`,
`.shift-session`, `.shift-worker`, `.shift-lease`, `.mutex-scope`, `work-target`, `work-mode`,
`shift-policy.json` and `deadline`, plus `shift-defaults.json`.

### Work and decisions

| File | Written by | Rebuilt | Changes | Leaves live storage | Governed by |
|---|---|---|---|---|---|
| `runs/<run>/punch-list.md` | Owner, and the agent through Start, Hunt or Quality. The agent ticks boxes. The runtime adds each item's `<!-- id: … -->` comment when the shift policy is written, before arming. | No | Composed before arming; while armed only boxes tick | Once the shift has ended, `archive-receipts` files the contract and the ticked items into the shift's folder at the same path. While an item is open or stopped, the contract and those items stay live. When the run is carried forward, open items leave this list for a plan first. When nothing is open or stopped, the contract is filed with the items, the live list is removed, and what is left in the run folder moves to the same paths under the shift's archive folder; the empty folder is removed. A page that is only the shipped template does not keep the folder; a paragraph a person wrote stays and is named. Lease and lock files are dropped, not filed | The contract above `## Items`; its digests in `run/shift-policy.json` |
| `staging/drafts/<slug>-<id>.md` | The owner, in the file, in the app or with `ns draft`; the agent only when the owner asks, as Quality's "draft for later" and Import issues do | No | When a draft is written, ranked, planned or dropped | Never: a planned or dropped draft keeps its file and its `status` | `kind`, `status`, `priority`, `tags`, `after`, `from`, `created`, then `plan` or `closed`; the title, then the lines its item would have |
| `staging/drafting-table.md` | The runtime, from the draft files. A box or a bullet typed below its line becomes a file; any other line there stays as written | Yes | When `ns pages` or `ns draft` runs | Never archived | — |
| `staging/work-orders.md` | Hunt; `ns scaffold work-orders` creates it the first time Hunt stages an order | No | Hunt composes; Start cuts | Archive files an order ticked in place and drops an empty heading | — |
| `staging/plan-record.md` | The planning conversation, freely: the plan room's own notebook. `ns plan-enter` creates it on first entry | No | Throughout the plan room: decisions, rejected options, open questions, where the discussion stands | Archive files captured and dropped entries into the shift's folder at the same path, then keeps open plans live, with a `Filed:` pointer | One `- ` bullet per plan; ` · captured: <the plan's file>` or ` · dropped: <why>` closes it |
| `staging/plans/<key>.md` | The planning conversation, each item on the owner's yes. `ns plan-new` creates it from the shipped contract and an empty gates block, or with `--from-run` from a run that is not armed: that run's contract, gates and open items | No | Throughout the plan room, while that plan is being worked out | Start moves it over `punch-list.md` when the owner picks it; the punch list is then archived with its shift | A complete punch list titled `# Punch List — <name>`, with a `## Plan` notes section above `## Items` |
| `staging/records/<key>.md` | `ns plan-record` and `start-run` only: one attributed line per action on a plan | No | When a plan is proposed, approved, started or reviewed | Start moves it into the run when the plan leaves staging; a plan the team shares keeps it here | `- <action> · <name> · <role> · <time> · revision <contract>.<gates>.<items>`, appended, never rewritten |
| `runs/<run>/plan-record.md` | `start-run` only: the plan's record, moved out of staging when the run took the plan, with the `started` line | No | When the run starts | Archive files it with the finished run | `- <action> · <name> · <role> · <time> · revision <contract>.<gates>.<items>`, appended, never rewritten |
| `staging/decisions/<thread>.md` | The planning conversation, on a site whose `.gitignore` shares its decisions: one file per independent question | No | The moment a question is raised or answered, so teammates read it before the plan is approved | Never filed: each thread is the team's record in Git | One entry in the plan record's shape under its header; ` · captured:` or ` · dropped:` closes it |
| `runs/<run>/inbox/parking-lot.md` | The runtime, from the decision files, when `ns pages` runs. A bullet below the `---` line becomes a decision file; any other text stays. A permission gap is a decision. A watchman revival, or a stop at a usage limit, is a notice and is listed under Information. | Yes | When a decision is parked or answered, or a notice is written | When the run has ended and nothing is open or stopped, the page goes with the run folder. A page that still has bullets files those and keeps the open ones, with a `Filed:` pointer | A table of the run's decisions, then an Information table when the run has notices, then a `---` line |
| `runs/<run>/inbox/decisions/<slug>-<id>.md` | The agent, or the runtime when a decision is parked or a bullet below the parking lot's rule is copied into its own file. The id is the last part of the file name | No | When a decision is parked or answered, or a notice is written | Archive moves a file whose status is not `open` into the shift folder. An open file stays. A helper writes it in the parent's folder. When a finished run is carried forward, an open decision moves unchanged to `.nightshift/inbox/decisions/`. A notice is not carried: it stays with the run and is filed there. Otherwise, when the run has ended and nothing is open or stopped, the remaining files go with the run folder | A decision header is `kind: decision`, `run`, `item` (the item's number and title, when the shift has one), `status` and `created`. `by` and `answered` are written once it is answered. An older file may still carry `id`, and an empty `by` or `answered`. A notice is `kind: notice`, `run`, `during` and `created`, with no status. Then a `#` title and the rest of the entry, including any `Default:` and `Rollback:` line. `status` is `open`, `approved`, `rejected`, `answered`, `ignored` or `follow-up`. `priority` and `tags` hold the keys of the catalogs of those names, set when it is parked or with `ns decide <id> label` |
| `.nightshift/decisions.md` | The runtime, from every decision file, live and filed | Yes | When `ns pages` runs | Never filed on its own: it is a view | A table of every decision of the project. A decision carried forward is listed with the shift `live` |
| `runs/<run>/inbox/snag-log.md` | The agent, for every bug it finds: fixed on the shift, with the fix as the disposition. The runtime adds a broken archive-pointer entry. An ordinary session or another agent may add one for the owner to review. | No | As findings are made and dispositioned | Archive files handled entries into the shift's folder at `inbox/snag-log.md` and keeps open entries live, with a `Filed:` pointer. When a finished run is carried forward, each open entry moves to `.nightshift/inbox/snag-log.md`. Otherwise, when the run has ended and nothing is open or stopped, the remaining entries are filed too and the live file goes | One `- ` bullet: `finding · evidence · disposition · date` |
| `.nightshift/inbox/decisions/<slug>-<id>.md` | Archive, when a finished run is carried forward | No | When the owner says yes, or when clock-out left `.pending-filing` | Stays at the top of `.nightshift/` until it is answered. `ns decide` answers it there. It is not filed with the run | The same decision file, bytes unchanged |
| `.nightshift/inbox/snag-log.md` | Archive, when a finished run is carried forward | No | When the owner says yes, or when clock-out left `.pending-filing` | Stays at the top of `.nightshift/` until a disposition is written. A later pass reads it with the run's own log | The open `- ` bullets from the run |
| `runs/<run>/run/shift-log.md` | The runtime (gates, watchman, Stop and Reset) and the agent | No | Every cycle and control event | Archive moves it whole into the shift's folder at `run/shift-log.md`; past about 500 KB Start moves it into the last ended shift's folder the same way | — |
| `product/product-research.md` | The agent; `ns scaffold product` creates it when a product-evolution item is cut | No | Product-evolution cycles | Between shifts Archive appends its entries to the archive copy and restores the template | — |
| `product/opportunity-map.md` | The agent; `ns scaffold product` creates it when a product-evolution item is cut | No | Product-evolution cycles | Archive files `shipped` and `rejected` entries | Statuses in the template |
| `run/capabilities.json` | The agent, after a tooling commit lands | No; the agent reads the manifests again | After a tooling commit | Never | — |

A file in `staging/` or `product/` that is not there yet holds nothing: Status, Doctor and Start
read it as empty.

### Configuration

| File | Written by | Rebuilt | Changes | Leaves live storage | Governed by |
|---|---|---|---|---|---|
| `rules.json` | Setup, from the template; then the owner | Setup copies the template only when the file is missing; Start names a new template key and never adds it | Between shifts | Never | `nightshift-rules.schema.json` |
| `catalogs/<catalog>/` | The owner | No | When the owner adds or edits an entry of a catalog (`shifts`, `evidence`, `gates`, `edge-cases`) for this project | Purge removes it with `.nightshift/`. Reset and Archive leave it. The user folder outside the project is never purged | `docs/knobs.md#catalogs`; `catalogs.<catalog>.paths` names further folders. `evidence/kinds/`, `gates/stacks/` and `edge-cases/packs/`, which an earlier version used, are still read |
| `runs/<run>/run/shift-policy.json` | The runtime: composition (`ns shift-policy`), or the snapshot Start takes | No | Before arming; frozen while armed | The clock-out gate files it into the shift's folder at `run/shift-policy.json`, or Archive when no gate did; Reset drops it | `schemas/v1/shift-policy.json` |
| `shift-defaults.json` | Older workspaces only | — | Never written now | `shift-policy migrate` moves its choices into the `shift` block of `rules.json` and keeps `run/shift-defaults.json.bak` | `schemas/v1/shift-defaults.json` |
| `state-version` | The scaffold, into a `.nightshift/` it creates; `migrate-state`, last | No | On a state migration | Never | Current version `3` |
| `run/work-target`, `run/work-mode` | Setup | Setup writes them again | When the owner re-points the workspace | Never | — |
| `run/hook-copies` | Each host's guard, once a minute per plugin copy, while a shift or the plan room is open | No | Appended; cut back to its last day | Never filed | `epoch`, `host`, `session`, `plugin root`, `version`, tab-separated; Start's bind phase refuses and Doctor warns when one session shows two copies |
| `runs/<run>/run/shift-worktree` | Start's worktree phase, for a shift with `shift.isolation` set to `worktree` | Start writes it again for the next such shift | When Start adds the shift's worktree | Archive removes the record with the worktree once the branch is merged into the owner's checkout, and never deletes the branch. An unmerged branch, or a worktree with uncommitted changes, stays and is named. A folder or branch already gone is not an error: the record is cleared. Never filed | `path=`, `branch=`, `base=`, `checkout=`, `shift=` lines |
| `runs/<parent>/helpers/<role>-<item>/run/helper` | `ns start-helper`, before the helper's worker starts | No | Once, when the coordinator hands the item out | The helper's records are its parent's and are filed with the parent. A finished run removes this folder's worktree, recorded at `run/shift-worktree` inside it, once that branch is merged, and keeps the branch. An unmerged branch, or a worktree with uncommitted changes, stays and is named. A folder or branch already gone is not an error. A reviewer folder (`review-<item>`) is removed the same way. A helper folder already at `runs/<parent>-<role>-<item>/` is still read there, and Archive moves it inside the shift before the worktrees go | `parent=` and `item=` lines; the run is named `<parent>-<role>-<item>`. It reads its punch list, deadline and policy from the parent's folder and writes its receipt, evidence, snags, parked decisions and shift-log lines into the parent's |
| `runs/<run>/run/worker-output.log` | The background worker that `ns start-run --background` or `ns start-helper` started, and a Cursor revival | No | Appended while the worker runs | Moves with a finished run's folder; otherwise never filed on its own | The host CLI's own output |
| `runs/<run>/run/worker-result` | `ns start-run --background` and `ns start-helper` when they start a worker, then the worker's wrapper when it ends | Written again for the next worker | At the start and the end of each background worker | Moves with a finished run's folder; otherwise never filed on its own | `host=`, `session=` when the host lets one be named, `output=`, `started=`; then `exit=`, `signal=` when one ended it, `ended=` |
| `runs/<run>/run/deadline` | Start, from the composed hours | No | When a shift with hours is cut | Start drops it once it has passed; Reset drops it | UNIX epoch seconds |
| `.gitignore` | Setup, with the receipts repository; `migrate-state` adds `/run/` | Setup adds `STOP` and `/run/` when missing; Setup and Archive rewrite a bare `run/` as `/run/` | At Setup | Never | — |
| `.git/` | Setup, only when the owner asks for a receipts repository | No | Commits by the clock-out gate and Archive when `receiptsAutoCommit` is true, else by the owner | Never; never pushed | — |

### Records the runtime writes

| File | Written by | Rebuilt | Changes | Leaves live storage | Governed by |
|---|---|---|---|---|---|
| `runs/<run>/receipts/<NN>-<slug>-<id>.md` | The agent writes the prose. The runtime keeps its `<!-- item: … -->` comment and a `Renamed from` line current, keeps one section under the heading — the Tokens and Time totals, a Sessions row per span naming its host and model, and the handoffs between hosts — redrawn in place as each span on the item closes. The file name is the item's number, title and id; the runtime finds it by the id and, between shifts, renames it to follow a renumbered or retitled item. | No | From the first substantive work until the tick | `archive-receipts` copies it into the shift's folder at the same path, and retires it from live storage once the shift has ended and its item is ticked; an open item's is copied and stays | `references/receipts/` shapes; `receipts.*` settings |
| `runs/<run>/receipts/README.md` | The runtime | Yes, from the punch list and receipts | Every tick, arming, clock-out, and archive | The index opens with `timeline.svg` (one row per item, a legend of each model's working time and tokens) and the summary line under the table. Archive rebuilds the archived index and removes the live index and the live chart; a finished run's folder takes the receipts directory with it | — |
| `runs/<run>/README.md` | The runtime | Yes, from the run's punch list, receipts, parking lot, snag log and plan record | When the receipts index is rewritten, and when Archive files the run | Archive moves it with the finished run's folder | — |
| `runs/<run>/receipts/<NN>-<slug>-<id>/` | The agent: an item's evidence files, linked from its receipt's Evidence section. When `receipts.evidence.check` is report or block, the runtime writes an evidence-check block on the item receipt: each missing name, `present`, or that nothing mechanical applies | No | While the item is worked | Filed beside its receipt and retired with it. Any other folder beside the receipt that the receipt links into is filed and retired the same way. A folder named after a receipt that is still live stays until that receipt is filed. A renamed receipt takes its own folder along | `Evidence:` lines, `receipts.evidence.default`, `receipts.evidence.check`, `receipts.evidence.review`, `receipts.evidence.unavailable` |
| `runs/<run>/receipts/architecture.md` | The agent, while `receipts.evidence.architecture` is on: one Mermaid diagram, with a short legend, of the components the shift touched | No | By the item that changes the structure, after its commit and before its tick | Archive copies it; it leaves live storage only when named. Each changed version is also copied into its item's evidence folder at the tick | `receipts.evidence.architecture` |
| `runs/<run>/receipts/shift-map.md` | The runtime, at each tick, from git (artifact mode: the outputs ticked receipts declare) | Yes | Every tick while `receipts.evidence.fileMap` is on | Archive copies it; it leaves live storage only when named | `receipts.evidence.fileMap` |
| `runs/<run>/receipts/morning-<date>-<shiftId>.md` | The clock-out gate, unless the agent already wrote the page the owner's template asks for | Yes, while its records are live | Once, at clock-out | Archive copies it into the shift folder and retires it when it is named with `--retire` | `handoff.*` settings |
| `runs/<run>/receipts/previous-report.md` | `migrate-state`, from the single page an older layout kept beside the punch list | No | Once | Archive copies it; it leaves live storage only when named | — |
| `run/usage/` (`segments.tsv`, `marks.tsv`, `turns.tsv`, `cursor-turn`, `pauses.tsv`, `active`, `window`, `previous-pulse`, `previous-ticked`, `.ticked-now`) | The runtime | No | Every pulse, tick, switch of item, and pause | Archive files it into the ended shift's folder at `run/usage/`; a Start before that renames it `run/usage-<shiftId>/`, and Archive files that into the folder of the shift it belongs to | — |
| `runs/<run>/run/file-map` | Start records the commit the shift starts on; each tick records HEAD | No | At Start and at each tick while `receipts.evidence.fileMap` is on | Moves with a finished run's folder; otherwise stays with the run state | `receipts.evidence.fileMap` |
| `runs/<run>/run/architecture` | The runtime, at each tick: the shift and the receipt whose folder holds the diagram's last copy | No | At each tick that copies the diagram | Moves with a finished run's folder; otherwise stays with the run state | `receipts.evidence.architecture` |
| `runs/<run>/run/budget.tsv` | The runtime | No | When the item being worked spends its soft or hard budget; the line goes when the item closes | Moves with a finished run's folder; otherwise stays with the run state | `Budget:` lines, `shift.itemBudget` |
| `run/plan-room` | `ns plan-enter`; the probe binds it | No — no conversation may touch it | When the plan room opens and when its conversation is bound | Removed when the owner leaves the plan room (`plan-exit`, or the owner's exit command through the prompt hooks), or by the probe when the conversation asking for it is working the shift; never filed | Plan room |
| `runs/<run>/run/evidence/findings.jsonl` | The agent, through the ledger helper, which validates each record | No | Append-only during the shift | The clock-out gate appends it to the shift's folder at `run/evidence/findings.jsonl` and empties the live ledger | `schemas/v1/finding.json` |
| `archive/` | The clock-out gate, `archive-receipts`, the Archive skill | No | Each clock-out and each Archive | Only `retain-history --apply` of approved candidates, when the owner set `retention.archiveDays` or a `retention.policies` limit; `retention-log.md` records each | `archive.root`, `archive.layout` |
| `archive/history-index.md` | The Archive skill | No | One entry per filed folder, including a stopped stretch (`ending: stopped` and its open items); a later stretch of the same run adds an entry whose `earlier:` line links to the ones before it, and filing the same folder again updates only that entry. The History cleanup skill writes its `## Condensed history` section at each history review. Each subject's `Removed:` line, under its `Covers:` line, records the date, each deleted path and where its facts now live. The page opens with a table of one row per filed shift, newest first | Never | The Archive skill's `## Index`, the History cleanup skill |
| `archive/history/<subject>.md` | The History cleanup skill | No | At each history review | Never automatically | The History cleanup skill |
| `run/scheduled.log` | Scheduled runs | No | Each scheduled run | Only `retain-history --apply` of approved candidates, when the owner set `retention.runtimeLogDays` or a `runtimeLogs` policy | — |
| `runs/<run>/run/watchman.log` | `start-watchman`, from the watchman's own output: why it refused to arm, and any error after | No | Each watchman launch | Never; it holds only the watchman's own messages, not its revival sessions | — |
| `support/` | `export-support`, on request | Yes | On each export | Never automatically; the owner removes it | — |
| `run/provision-transaction.json`, `run/provision-baseline/`, `run/provision-surface` | `provision` | No | Around a provisioning step | Removed when the step commits or rolls back | — |

### Markers the runtime keeps

All of them are generated, and none is archived as its own record. Every one but `STOP` lives in
`run/`, which the receipts repository's `.gitignore` leaves out whole as `/run/`; archived `run/`
records stay in. When a finished run's folder is removed, the markers inside it are dropped, not
filed. `STOP` sits beside the punch list and moves with that folder.

| File | Written by | Means | Removed |
|---|---|---|---|
| `runs/<run>/run/.shift-armed` | Start | The site is on shift: the clock-out gate and hardhat apply | The clock-out gate, when the shift ends; Start clears a stale one before arming; Reset |
| `run/.shift-session`, `run/.shift-lease` | Hardhat, on the binding probe; the watchman advances the lease | The bound conversation, and the generation that may work | Stop drops the session; the clock-out gate releases the lease; Start and Reset clear both |
| `runs/<run>/run/.shift-worker` | The Cursor watchman | The CLI worker a revival resumes | Start; Reset |
| `runs/<run>/run/.ended` | The clock-out gate | The shift ended, with `shiftId=`, `archiveRoot=`, `archiveLayout=`, `shiftName=`, the `archiveFolder=` clock-out claimed for it, and `endedAt=` for the moment it ended | Start; Reset |
| `runs/<run>/STOP` | Stop, or the owner's terminal command; the gate writes `deadline` or `stalled` | A stop-work order and its reason | Start; Reset |
| `runs/<run>/run/.pending-filing` | The clock-out gate, when `archive.automatic` is true | Filing is due for that shift | Archive, once filing is done |
| `.stall`, `.notified`, `.clock-out-reminder`, `.context-reset`, `.receipt-due`, `.report-due` in `run/` | The clock-out gate, the pulse, and the session-start hook | Stall count, whistle sent, the reminder to repeat, a compaction to answer, a progress update due | By the step that consumes each; Start and Reset clear `.stall` and `.notified` |
| `.shift-pulse`, `.session-end`, `.watchman`, `.watchman-tick`, `.watch-reason`, `.mint-failed`, `.idle-watch` in `run/` | The pulse, the session-end hook and the watchman | Liveness, a clean close, the watchman's pid, its last wake and reason, a failed worker mint, how long the worker has been idle | The watchman removes its pid file when it exits; Start and Reset clear `.shift-pulse`, `.session-end`, `.watchman-tick`, `.mint-failed` and `.idle-watch`; Reset drops `.watch-reason` |
| `.list-seen` in `run/` | Start's snapshot, then the clock-out gate | The punch list as the gate last read it, so each change to the contract or an item is named once in the shift log | Start and Reset clear it; Start's snapshot records the list again |
| `.ask-owner-seen` in `run/` | The pulse | When each decision marked `waiting for owner` was first seen, and whether its no-reply notice was given | The pulse drops a line once the marker is gone |
| `.lock.d/`, `.lease-lock.d/`, `.mutex-scope` in `run/`, and `*.tmp.*` beside a file | The runtime | Locks and atomic-write staging; `.mutex-scope` scopes native Windows mutexes | When the operation finishes; Start and Reset clear a stale lock |
