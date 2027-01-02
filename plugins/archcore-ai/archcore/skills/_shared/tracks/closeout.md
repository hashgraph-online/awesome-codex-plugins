# Closeout Track — Verify the Plan, Merge the Canon, Accept the Statuses

Plugin runtime asset. Loaded by the `review` skill — this track's primary
executor — when `/archcore:review` routes closeout-shaped wording ("close out
the feature", "ship the feature") here, or when a plain branch review matches
a `plan` covering its diff. Gate
record shape, state rules, and execution rules:
`skills/_shared/gate-contract.md`. Interview mechanics and question budget:
`skills/_shared/elicitation-contract.md`. Branch scope:
`skills/_shared/branch-state.md`.

## Track notes

- Gate order: `closeout.verify` → `closeout.merge` → `closeout.accept` →
  `closeout.capture` → `closeout.discharge`.
- Capture and disposal are separate gates on purpose: a declined capture
  leaves a fulfilled plan removable, and a removable plan never forces a
  capture. `closeout.capture` owns no document type of its own — every
  document it creates comes from the instrument it routes to, under that
  instrument's own Produces rules.
- Boundary against the actualize track
  (`skills/_shared/tracks/actualize.md`): actualize detects drift at any
  time; closeout is the completion step for one finished piece of work —
  verify the plan was fulfilled, merge the result into the documents, then
  transition statuses. Drift-shaped wording without a completion signal
  and without a matched `plan` routes to actualize.
- Plain-review entry: the `review` skill enters this track from a plain
  branch review with no completion wording. On that entry, run
  `closeout.verify` first. IF any task or acceptance criterion of the plan
  is not `fulfilled`, THEN skip `closeout.merge`, `closeout.accept`, and
  `closeout.discharge` for that plan, run `closeout.capture` on its delivered
  units only, retain the plan, offer no removal, and report the remaining
  work or the missing check.
- Partially delivered plan: a delivered unit of an unfinished plan — a public
  endpoint, a schema, an invariant other code already relies on — is captured
  at `closeout.capture` the same way as on a finished plan. The plan stays
  open; no gate offers its removal.
- Several matched plans: run the full gate sequence once per plan, with
  that plan's chain as the scope. Do not ask again about a document
  already confirmed for an earlier plan in the same invocation.
- Scope: the `plan` document covering the branch work (matched by topic or
  path references), its `implements` and `depends_on` chain one hop (`prd`, `idea`,
  `rnd`, `research`, `spec`), plus every document the branch diff references. The `review`
  skill pre-fills the branch boundary per `skills/_shared/branch-state.md`.
- Before judging completion, inspect the current working tree, including
  staged, unstaged, and untracked files in scope. Use the branch diff and
  available verification reports as evidence; a commit is not a prerequisite.
- The executing skill MUST NOT stage files on this track.
- The executing skill MUST NOT create commits on this track.
- Status rule: this track transitions draft → accepted only, on one
  confirmation over a list that names every draft; a struck line leaves that
  status unchanged.
  Rejection is not this track's verdict — an `rfc` resolves through
  `decision.resolve` (`skills/_shared/tracks/decision.md`), any other
  rejection stays a direct user edit. A draft that carries an `archcore:track`
  state block is unfinished work: the accept gate skips it without an offer.
  A completed `plan` takes no terminal
  status: `closeout.discharge` removes the document instead, because no
  status value in the kernel means "completed and absorbed".
- The executing skill MUST NOT edit a code file on this track.
- The executing skill MUST NOT execute a feature file or an example on this track.
  The one exception is the revert probe of `skills/_shared/plan-contract.md`.
  Readiness rests on a test-run report in the branch, a scenario body that
  records the confirmation, or the user's confirmation at the gate; the runtime
  infers none. Scope adds `scenario` and `journey` documents only when
  `skills/_shared/actor-subject-compatibility.md` returned `yes`.
- Each `budget` knob caps its gate inside the 5-question per-invocation
  ceiling of `skills/_shared/elicitation-contract.md`.
  The `closeout.merge` and `closeout.accept` lists are confirmations, not
  budget questions [assumption]. WHEN both a merge conflict and a status
  transition apply to one document, the executing skill SHOULD put both in one
  exchange and leave that document out of the `closeout.accept` list. Writes proposed at
  `closeout.capture` take one batched preview question for the whole set,
  counted against the ceiling (`skills/_shared/durable-context-selection.md`).
- Spend the remaining ceiling on `closeout.discharge` removal
  confirmations before the capture preview.
  IF the ceiling leaves no question for a removal confirmation, THEN retain
  that plan and name the question ceiling as the reason.

## Track state

[assumption] This track produces no draft artifact, so no `archcore:track`
state block persists between invocations. An interrupted run restarts at
`closeout.verify`; the executing skill MUST NOT re-ask a question or
confirmation already answered earlier in the same invocation. Accepted
answers and confirmations persist only in the running report; the
draft-artifact write-back in `skills/_shared/elicitation-contract.md` does
not apply on this track.

### gate: closeout.verify

- Purpose: Establish that the branch work fulfills the plan — judge every
  plan task and acceptance criterion against the current working tree,
  branch diff, and available verification reports. WHEN the
  scoped plan carries a `## Declared Delta` section, read it as the claim
  ledger and judge each claim against the branch diff too. A legacy section
  or state block in the `route:` and `delta:` form is read as a claim ledger:
  `creates` as `create`, `modifies` as `amend`, `retires` as `retire`,
  `decision` as an `adr` need; the route name and the size label carry no
  verdict. A document-versus-code direction takes
  its label vocabulary from `skills/_shared/verdict-contract.md`. WHEN the
  scoped plan is proof-tracked per `skills/_shared/plan-contract.md`, judge
  each checked task by its proof per "Proof verification" in that contract;
  a legacy plan keeps the judgement above.
- Entry conditions:
  - skip_when: the branch scope matches no `plan` document — the merge and
    accept gates run over the diff-matched documents alone.
  - The branch work boundary resolves per `skills/_shared/branch-state.md`.
- Elicitation knobs:
  - trigger: a plan task or acceptance criterion cannot be judged fulfilled
    or unfulfilled from the diff and the codebase.
  - taxonomy: Completion Signals, Functional Scope & Behavior from
    `skills/_shared/coverage-taxonomy.md`.
  - budget: 2
- Produces: none — the per-task verdicts land in the running report.
- Exit checks:
  - blocking: every plan task and acceptance criterion in scope carries one
    verdict — fulfilled, unfulfilled, or not judgeable from the diff; a
    not-judgeable verdict cites the specific check attempted.
  - blocking: every unfulfilled verdict cites its evidence — the missing
    change, the failing check, or the absent file.
  - blocking: WHEN the scoped plan is proof-tracked, a checked task that fails
    "Proof verification" in `skills/_shared/plan-contract.md` is unfulfilled.
  - blocking: WHEN the scoped plan is proof-tracked, a phase that holds only a
    `Covers:` line is one unfulfilled task.
  - advisory: each open **Waiting on** bullet carries no verdict; `closeout.discharge` moves it before removal.
  - blocking: WHEN the scoped plan carries a `## Declared Delta` section,
    every claim carries one verdict — confirmed by the diff, or missing with
    its evidence; an undeclared change found at this gate is appended to the
    report as an unplanned claim.
  - advisory: readiness — every example of each scoped `scenario` carries one result: run, confirmed, or unconfirmed; a user confirmation is recorded in the running report.
  - advisory: coverage — every Normative Behavior clause of each scoped `spec` with no example in its Conformance block, in a `scenario` that `depends_on` it, or in a feature file it cites is listed by clause number; a cited feature file absent from the branch, and a feature file on the branch that no scoped `spec` cites, are listed by path.
  - advisory: a scoped `scenario` whose `Anchors:` paths changed in the diff carries a verdict per `skills/_shared/verdict-contract.md`.
  - advisory: the report ends with a one-line count summary per verdict.
- Next: `closeout.merge`.

### gate: closeout.merge

- Purpose: Bring the scoped documents up to the implemented reality — merge
  the branch result into the documents that describe it.
- Entry conditions:
  - skip_when: no scoped document's claims diverge from the branch result.
  - The scope — the branch-state boundary plus matched documents — is
    recorded in the running report.
- Elicitation knobs:
  - trigger: a divergence is an authority conflict per rule 2 of
    `skills/_shared/verdict-contract.md`; no other divergence is asked about.
  - taxonomy: Terminology & Consistency, Misc / Placeholders from
    `skills/_shared/coverage-taxonomy.md`. [assumption]
  - budget: 1 — one list of every authority conflict in scope [assumption].
- Produces: none — the gate updates existing documents via
  `update_document`; it creates no document.
- Exit checks:
  - blocking: every `update_document` call corrected a statement that the plan,
    a lookup, or the user's decision made stale.
  - blocking: the executing skill modified no code file.
  - advisory: the final report names each corrected document and each open
    conflict with its evidence.
- Next: `closeout.accept`.

### gate: closeout.accept

- Purpose: Transition the confirmed documents of the completed work from
  draft to accepted.
- Entry conditions:
  - skip_when: no scoped document carries `status: draft`.
  - `closeout.verify` recorded its verdicts, or was skipped with the
    diff-matched scope recorded.
- Elicitation knobs:
  - trigger: at least one draft document awaits its status confirmation.
  - taxonomy: Completion Signals from `skills/_shared/coverage-taxonomy.md`.
  - budget: 1 — one list for every draft document in scope, one strikable line
    per document: filename, title, verify verdict, recommended answer "accept";
    a `scenario` line also names that scenario's readiness result from
    `closeout.verify`. A draft the exit checks below exclude gets no line,
    and neither does a covered `journey`: `closeout.discharge` offers its removal.
- Produces: none — the gate updates the status field via `update_document`;
  it creates no document.
- Exit checks:
  - blocking: every status transition followed the list confirmation and
    applies a line the user did not strike; a struck line is not asked again.
  - blocking: no status transition targets a document whose recorded verify
    verdict is unfulfilled.
  - blocking: no status transition targets a document that carries an
    `archcore:track` state block; the report names its gate, its `deferred`
    entries, and the resume command per `skills/_shared/gate-contract.md`.
  - blocking: no status transition targets an `rfc`; the open-choice check of
    the `review` skill asks its verdict.
  - blocking: the executing skill modified no code file.
  - advisory: the final report groups documents by transition applied,
    declined, and skipped.
  - advisory: the final report lists each discharge candidate per the
    Discharge report section in this file, or states that no candidate
    exists.
- Next: `closeout.capture`.

### gate: closeout.capture

- Purpose: Select the durable context of the delivered work — the plan's
  claims no other document holds, plus the unplanned claims; on an unfinished
  plan, its delivered units only — and route each unit
  the user authorizes to the instrument that owns its type, before the plan
  leaves the corpus. The selection follows
  `skills/_shared/durable-context-selection.md`.
- Entry conditions:
  - skip_when: the branch scope matches no `plan` document — the `review`
    skill runs the same selection from its own step 3 instead.
  - `closeout.accept` completed its transitions, or was skipped — on an
    unfinished plan the plain-review entry skips it.
- Elicitation knobs:
  - trigger: the selection proposes at least one write; the batched preview
    is this gate's one question.
  - taxonomy: Completion Signals, Constraints & Tradeoffs from
    `skills/_shared/coverage-taxonomy.md`.
  - budget: 1
- Produces:
  - type: `spec`, `doc`, `guide`, or `scenario` through `skills/_shared/tracks/describe.md`; `rule`, `rfc`, or `adr` and its standard cascade, through `skills/_shared/tracks/decision.md`; `evidence` through `skills/_shared/tracks/research.md`; `cpat`, `task-type`, or `guide` per the Write routing of `skills/_shared/durable-context-selection.md`
  - status: draft
  - relations: per the Produces field of the instrument that ran.
- Exit checks:
  - blocking: every selected unit is recorded as created, updated, omitted,
    deferred, or declined; a decline names its reason and blocks nothing
    downstream.
  - blocking: every write but a correction was authorized at the preview before the call.
  - blocking: no `plan` was created at this gate — the decision instrument's
    architecture cascade is out of scope here.
  - blocking: no document created at this gate was offered for acceptance in
    this invocation.
  - blocking: the executing skill modified no code file.
- Next: `closeout.discharge`.

### gate: closeout.discharge

- Purpose: Remove the completed `plan` from the corpus, and each covered
  `journey`: a scoped `journey` with a covering `spec` and a `scenario` that
  `implements` it.
- Entry conditions:
  - skip_when: the branch scope matches no `plan` and no covered `journey`. The gate names the unmet condition in the report and exits.
  - A matched plan stays when a task or acceptance criterion of that plan carries a verdict other than fulfilled. The gate still offers each covered `journey`.
  - A staged, unstaged, or untracked plan follows the same completion checks
    as a committed plan, and its removal needs a confirmation.
  - `closeout.verify` recorded a verdict for every plan task and acceptance
    criterion in scope, or no plan is in scope.
  - `closeout.capture` recorded an outcome for every selected unit, or was
    skipped.
- Elicitation knobs:
  - trigger: a covered `journey`, a plan whose current content git does not hold, or a plan with an open **Waiting on** bullet awaits its removal confirmation. Every other fulfilled plan is removed without a question. Before requesting confirmation, state for each document whether git history preserves its current content. If the content is not preserved, explain that removal loses that version and that git cannot restore it.
  - WHEN a removable plan has an open **Waiting on** bullet, list each bullet in the same confirmation with its successor: a surviving `plan` that continues the work, or the document that owns its subject. One confirmation covers the moves and the removal; a struck move keeps the plan.
  - taxonomy: Completion Signals from `skills/_shared/coverage-taxonomy.md`.
  - budget: 1
- Produces: none — the gate moves open **Waiting on** bullets via `update_document` and removes a document via `remove_document`; it creates none.
- Exit checks:
  - blocking: every `remove_document` call that the trigger names was preceded
    by the user's confirmation naming that specific plan or `journey`.
  - blocking: before `remove_document`, `update_document` wrote each open **Waiting on** bullet of that plan, with its owner, into its confirmed successor.
  - blocking: the confirmation request for a covered `journey` named its covering `spec`, its `scenario`, and the recovery notice of the trigger.
  - blocking: `remove_document` targeted only `plan` documents and covered `journey` documents.
  - blocking: the executing skill modified no code file.
  - advisory: the report names each removed plan and `journey`, the units written at
    `closeout.capture` or their absence, and any verified recovery commit.
    If no commit preserves the removed version, state that explicitly.
  - blocking: the report names one outcome per scoped plan — removable,
    removed, unfinished, not verifiable, open draft, accepted-canon conflict,
    removal declined, or removal failed — and, for each retained plan, the
    exact task or criterion, the evidence checked, the missing work or proof,
    and the next action.
  - blocking: no removal was offered for a plan with a task or criterion
    other than fulfilled.
- Next: exit — after all matched plans finish closeout, the `review` skill
  reports the capture line once, merged across every selection run.

## Discharge report

Report only, `plan` and a covered `journey` excepted. WHEN `closeout.accept` completes its status
transitions, the executing skill MUST list the discharge candidates in the
final report — the scoped documents whose unique information is absorbed
elsewhere — per these type defaults:

- `spec` and `adr` stay canon; neither is ever a discharge candidate.
- A completed `plan` is never a report candidate: `closeout.capture` routes
  its durable units to the owning instruments and `closeout.discharge` removes the
  document, both in the same invocation.
- A `prd` holds until its success metrics verify.
- An `idea` becomes a candidate after `closeout.accept` transitions every
  document that implements it.
- A spike `rnd` keeps only its Findings section.
- A vision draft in scope — `idea`, `prd`, `rnd`, `research`, `mrd`, `brd`,
  or `urd` — whose exit condition holds per the vision exits of
  `skills/_shared/tracks/sdd.md` or `skills/_shared/tracks/research.md`, or a
  legacy `mrd`, `brd`, or `urd` whose consuming `prd` is accepted, is flagged
  as closable, with the condition that holds.

Only `plan` and a covered `journey` leave the corpus on this track; the
`spec` and its `scenario` hold a covered journey's path. A completed plan's
statements belong to the `spec` it implements, to the branch commits, and to
whatever `closeout.capture` wrote — nothing unique survives the work.
Every other type keeps its residual value. The `archived` status value does not exist in the kernel;
WHILE that value is absent, the executing skill MUST NOT apply a discharge
transition to a `prd`, an `idea`, an `rnd`, or a `research`, and the report leaves each such
candidate's status unchanged for the user's later action.
