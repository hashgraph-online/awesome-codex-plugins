# Delta Routing — Conductor Contract for Claim-Level Selection

Plugin runtime asset. Loaded by the `plan` skill (`/archcore:plan`) at its Select
step, and by the `review` skill (`/archcore:review`) when a finding of the branch
needs a document owner. The context record it reads is defined in `skills/_shared/gate-contract.md`,
section Context resolution. Gate execution, state block, and resume rules:
`skills/_shared/gate-contract.md`. Interview mechanics and the ceiling:
`skills/_shared/elicitation-contract.md`. Capability sizing:
`skills/_shared/capability-granularity.md`. The conductor selects the documents
a change needs and owns every cross-instrument sequence; instruments produce the
documents.

## Vocabulary

One term per concept. Do not introduce synonyms.

- **canon** — the accepted document graph in `.archcore/`, local and global.
- **capability** — one behavior an external consumer relies on, recordable as
  one `spec`; sizing rules in `skills/_shared/capability-granularity.md`.
- **claim** — one unit of intended or observed change: subject and consumer,
  baseline owner, proposed claim, evidence, verification, and one action —
  `create`, `amend`, `retire`, or `none`.
- **claim ledger** — the list of claims of one invocation; the plan records it
  under `## Declared Delta`, and closeout reconciles it.
- **unknown** — one material open question with its kind (`fact`, `choice`,
  `feasibility`, `acceptance`), evidence state (`supported`, `missing`,
  `conflicted`), candidate sources, and next action.
- **hazard** — one evidenced risk: trigger → consequence → required check →
  owner of the check.
- **document need** — a future reader task that no existing document serves.
- **operational procedure** — a sequence the change introduces for a human or an
  agent to perform: install, migrate, operate, or verify steps.

The retired route names (`null`, `decision`, `amendment`, `capability`,
`umbrella`), the size labels `S`–`XL`, and the Δ, Π, M, and R fields are not
computed, printed, or asked.

## Selection

Run after context resolution, before any question and any document creation:

1. Read the claim ledger, unknowns, hazards, authority, and conflicts from the
   context record.
2. IF a claim's owner carries a staleness flag, THEN resolve it through the
   actualize instrument in callable mode (`skills/_shared/tracks/actualize.md`,
   entry `actualize.scope`, pre-filled scope), or mark each dependent claim
   `[assumption]` and continue.
3. IF accepted canon contradicts a claim, THEN settle the side per rule 2 of
   `skills/_shared/verdict-contract.md` before any write, and ask the user only
   about an authority conflict. An extension that contradicts no accepted clause
   is an `amend` claim on its owner, not a conflict.
4. Run the document-need test on each claim with an action other than `none`:
   name the future reader task, the missing content kind, the owning type or
   existing owner, the evidence, and why no existing document holds it. A
   need without a named reader, consumer, or observable use in the request,
   code, or graph fails the test. WHEN no need passes, the conductor creates no
   document and reports one line.
5. Merge claims that share one owner and one verification.
6. Map each passing need to an owner per the owner table, then to its
   instrument per the instrument registry.
7. Map each unknown to its next action per the unknown table. A `task-type` or
   `cpat` precedent resolves only the technical unknowns its recorded behavior
   and relevant constraints cover; cite that match. It does not settle a new
   user-owned `choice` without target-specific evidence from the request or
   accepted canon.
8. Map each hazard to its required check; engage a document only when that
   check needs a durable owner.
9. Report the selection line, then execute the instruments in conductor order.

## Owner table

| Observed need | Owner |
|---|---|
| Unsettled concept with a distinct value question | `idea` or a bounded `rnd` |
| Product outcome, beneficiary, or measurable goal beyond one contract | `prd` |
| Depended-on behavior, interface, invariant, or failure response | `spec` — amend the covering `spec` when one exists |
| User path that no `spec` covers, wanted or agreed | `journey` per the Path chain and its exception, with or without a `prd` |
| Flows and examples of behavior a user sees, under a covering `spec`, with or without code | `scenario` |
| Settled choice, with a rejected alternative named in the request or evidence | `adr` |
| Settled choice or constraint, with no rejected alternative named | `rule` |
| Open choice: the options stand and the owner has not chosen | `rfc`, never a draft `adr` |
| A choice that waits for a fact no source holds yet | a bounded `rnd` |
| One external material a claim rests on, when the claim falls if the material is wrong | `evidence` |
| Two or more dependent tasks, a coordination need, or a handoff | `plan` |
| A market fact about the outside world | `research` through the research instrument |
| A business or user source question beyond one contract | `prd` — its Stakeholders and Operational Concept sections |
| A formal traceability or compliance obligation named in the request or accepted canon | `prd` Constraints and Compliance section; system and software requirements in `spec` with its `surface` profile |
| A repeatable operation the work introduces | `guide` |

Selection rules:

1. A `plan` needs no `spec` or `prd`: a non-capability migration with a fixed
   task order receives a `plan` alone.
2. A `prd` is created only for an outcome beyond one contract; a need that fits
   one capability's purpose records in that capability's `spec`.
3. The conductor MUST NOT create an `idea` beside a `prd` in one invocation.
4. A security hazard engages its required check. It engages requirement
   documents only under a named compliance obligation.
5. WHEN the request names a rejected alternative for a settled choice, the
   conductor MUST create an `adr` through the decision instrument.

## Balance table

One row per CLI type. `type-balance.bats` checks this table against
`ValidTypes` in `@cli/templates/templates.go`.

| Type | Instrument | Trigger | Consumer | Exit |
|---|---|---|---|---|
| `idea` | concept | unsettled concept with a distinct value question | `sdd.require` | becomes a `prd`; with no relation, the review batch offers "develop into a `prd`" or "reject" |
| `prd` | intent | product outcome beyond one contract | `sdd.design` | closeout flags it closable when its success metrics verify |
| `spec` | contract, describe | depended-on behavior, interface, invariant, or failure response | code, `scenario`, review verdicts | `closeout.accept` sets `accepted`; later changes amend it in place |
| `scenario` | illustrate, describe | a capability that meets the illustrate condition | `closeout.verify` readiness | `accepted` after a reader confirms its examples |
| `journey` | path, present-state entry | user path that no `spec` covers, wanted or agreed | `sdd.design`, `sdd.illustrate` | `closeout.discharge` removes it when a covering `spec` and its `scenario` exist |
| `plan` | decompose | two or more dependent tasks, a coordination need, or a handoff | the executing agent, `closeout.verify` | `closeout.discharge` removes it; review removes a hung plan |
| `guide` | runbook, describe | a repeatable operation | the operator | actualize amends it on drift |
| `adr` | decision | settled choice over a named alternative | review verdicts, code citations | a newer `adr` `supersedes` it |
| `rfc` | decision | open choice the owner has not made | decision resolution | the review batch asks its verdict; the resolving `adr` `extends` it |
| `rule` | decision | constraint on future work | pre-write injection, review verdicts | a newer `rule` `supersedes` it, or status `rejected` |
| `doc` | describe | reference material | readers, search | actualize amends or cuts it on drift |
| `task-type` | describe, explicit type request | a procedure repeated across tasks, when the user names the type | agents running that task | actualize amends it, or the review batch removes it |
| `cpat` | explicit type request, capture wording | a code pattern change, when the user names the type or asks to capture a pattern | pre-write injection | the review batch removes it when the pattern is gone |
| `research` | research | coverage of a territory, a fact about the outside world | `prd`, `rnd`, and `spec` authors | `accepted` while the synthesis is current; closeout flags it closable |
| `rnd` | research, spike | a choice that waits for a fact no source holds | the decision instrument | its recommendation sets `accepted` or `rejected` |
| `evidence` | research gather, present-state entry | one external material a claim falls without | `research`, `rnd`, the claim's owner | stays with the document it `supports` or `contradicts` |
| `mrd` | none (legacy) | explicit type request | existing readers, `sdd.require` grounding | review migration batch |
| `brd` | none (legacy) | explicit type request | existing readers, `sdd.require` grounding | review migration batch |
| `urd` | none (legacy) | explicit type request | existing readers, `sdd.require` grounding | review migration batch |
| `brs` | none (legacy) | explicit type request | existing readers | review migration batch |
| `strs` | none (legacy) | explicit type request | existing readers | review migration batch |
| `syrs` | none (legacy) | explicit type request | existing readers | review migration batch |
| `srs` | none (legacy) | explicit type request | existing readers, `sdd.require` grounding | review migration batch |

## Unknown table

| Unknown | Next action |
|---|---|
| `fact` answerable from the repository, canon, or git | read it; cite the artifact; no question |
| `fact` about the outside world | research instrument |
| `choice` the user owns | interview within the ceiling of `skills/_shared/elicitation-contract.md` |
| `choice` with competing options and missing evidence | decision instrument, or a bounded `rnd` |
| `feasibility` | spike |
| `acceptance` | interview; record the answer under `## Clarifications` |

WHEN two or more unknowns need research, a spike, or a decision, compose one
instrument per kind, ordered cheapest first: conversation, then research, then
spike, then a formal document.

## Instrument registry

| Instrument | Produces | Entry |
|---|---|---|
| concept | `idea` | `skills/_shared/tracks/sdd.md`, gate `sdd.frame` |
| intent | `prd` | `skills/_shared/tracks/sdd.md`, gate `sdd.require` |
| path | `journey` | steps 3 to 8 of Named type below, per `skills/_shared/journey-contract.md` — no `prd` is required |
| contract | `spec` | `skills/_shared/tracks/sdd.md`, gate `sdd.design` — once per capability |
| illustrate | `scenario` | `skills/_shared/tracks/sdd.md`, gate `sdd.illustrate` — once per capability, after that capability's `sdd.design` |
| decompose | `plan` | `skills/_shared/tracks/sdd.md`, gate `sdd.decompose` |
| runbook | `guide` | `skills/_shared/tracks/sdd.md`, gate `sdd.runbook` |
| decision | `rule`, `adr`, `rfc` | `skills/_shared/tracks/decision.md`, gate `decision.classify` |
| research | `research`, `rnd`; optional `evidence` | `skills/_shared/tracks/research.md`, gate `research.frame` |
| spike | timeboxed `rnd` | `skills/_shared/tracks/research.md`, gate `research.spike` |
| describe | `spec`, `doc`, `guide`, `task-type`, `scenario` | `skills/_shared/tracks/describe.md`, gate `describe.read` |

The research instrument fixes its product by the closing test: a named pending
decision or candidate set to choose between closes on a recommendation (`rnd`);
any other investigation closes on scope coverage (`research`). A request that
leads with the slug `research` asks for the type `research`. Its gather gate may
also produce evidence; one external material supplied with the request
enters gather directly. This is an exception to single-type production. Apply
`skills/_shared/research-compatibility.md` before using new vocabulary.

The decision instrument's `decision.cascade` gate additionally creates its
cascade documents (`rule`, `guide`, `spec`, `plan`, `cpat`) inside the
instrument per its own gate record — a recorded exception to single-type
production, not a `Next:` chain.

**Illustrate condition.** A capability meets it when its claim names a
user-facing surface — a UI, a conversational skill, an operator-facing flow — or
when grounding finds `features/*.feature` or a BDD runner in the test-runner slot
of `skills/_shared/grounding/detect-stack.md`. The conductor reads the claim and
grounding only; it never asks the user whether to illustrate. IF grounding cannot
decide the condition, THEN record it as a `choice` unknown. A `scenario`
needs a covering `spec` and no code. The condition binds
only when `skills/_shared/actor-subject-compatibility.md` returned `yes`;
otherwise the conductor drops the instrument and reports the required version once.

Sequencing rules:

1. The conductor names each next instrument; a gate's `Next: exit` returns
   control to the conductor.
2. Invoke the concept instrument only for an unsettled concept, never as a
   default first step.
3. No instrument produces `mrd`, `brd`, `urd`, `brs`, `strs`, `syrs`, or
   `srs`; a request that names one of these legacy types takes the Named type
   path below.
4. WHEN a spike resolves its question, re-run Selection with the revised claims.
5. WHEN decomposition surfaces a claim outside the ledger, add it, re-report
   the selection line, and continue.
6. WHEN a produced draft fails a blocking exit check, stop at that instrument
   and report per `skills/_shared/gate-contract.md`.
7. WHEN the user declines an offered instrument, record the decline under
   `## Clarifications` of the newest draft and continue the remaining sequence.
8. WHEN a settled decision surfaces inside any instrument, route it through
   the decision instrument before that instrument exits.
9. WHEN the selection produces a `plan`, record the claim ledger in that `plan`
   under a `## Declared Delta` section, one claim per line with its action.
10. WHEN the selection includes a `guide`, state the reader and the step actor
    in the draft.
11. IF an `amend` claim names a capability no `spec` covers, THEN engage the
    describe instrument in callable mode to create the covering `spec` first.
12. IF an instrument's upstream product is missing and its entry condition
    requires it, THEN invoke the producing instrument first.
13. WHEN a capability meets the illustrate condition, sequence `sdd.illustrate`
    directly after that capability's `sdd.design` and before `sdd.decompose`.
14. WHEN a `journey` on the topic exists and no `spec` covers the interaction,
    produce no `scenario`; the routing test between the pair is the covering
    `spec`, not the presence of any `spec`.
15. WHILE the selection has instruments left, keep the `archcore:track` state
    block, with `claims:` and the next instrument's gate, on the newest draft;
    move it at each gate close and remove it when the last instrument closes.
    A blocked gate keeps the block where the selection stopped.
16. WHEN a claim changes a user path that no `spec` covers, invoke the path
    instrument before that capability's `sdd.design`, with or without a `prd`.
    IF this invocation also designs one `spec` that covers the whole path, THEN
    skip the path instrument: the `spec` and its `scenario` own that path.

## Present-state entry

The common entry into the decision, describe, and research tracks and the path instrument.
`/archcore:plan` passes the request to this table. `/archcore:review` passes a
finding of the branch. Outside a command, the agent writes the document with
`create_document` by the owner table above. Check the rows in order.

| Signal | Route |
|---|---|
| Resolution signals: "resolve the RFC", "we accepted the proposal", "reject the RFC" — an `rfc` draft exists on the topic | decision track — `skills/_shared/tracks/decision.md`, entry at `decision.resolve` |
| Path signals, with no request to plan or build the path: how a user will move through the product, wanted or agreed ("the team agreed on a new path", "customers will get the invoice by email"), and no `spec` covers that path | path instrument, status per the Path chain |
| Decision signals: "we decided", "record this decision", "document why we chose X", "from now on", "make it our standard", "draft an RFC", a "should we switch to Y" question | decision track — `skills/_shared/tracks/decision.md`, entry at `decision.classify`, which selects `rule`, `adr`, or `rfc` |
| Code-doc signals: "document the auth module", "capture how the payment system works", reference material (registry, glossary, lookup), how-to instructions, a repeated agent procedure, a user flow with examples over an existing `spec` | describe track — `skills/_shared/tracks/describe.md`, entry at `describe.read` |
| Research-material signals: a supplied investigation report, benchmark, transcript, or vendor document to file as is | research track — `skills/_shared/tracks/research.md`, entry at `research.frame` |
| An unanswered question with neither a report nor a material | Selection above — the unknown table names the instrument |
| Unclear | inspect git state and the working tree, then ask one classifying question with the recommendation drawn from that evidence |

Entry rules:

1. A supplied report satisfies the `research.frame` inputs without an
   interview; the closing test selects `rnd` or `research`.
2. One external material with no investigation enters `research.gather` as
   standalone evidence, records the request in the evidence draft's
   Clarifications, and exits after gather.
3. A `scenario` with no covering `spec` routes to the earliest gate that
   produces the `spec` per `skills/_shared/gate-contract.md`.
4. IF accepted canon conflicts with the code the request describes, THEN settle
   the side per rule 2 of `skills/_shared/verdict-contract.md` before any write,
   and ask the user only about an authority conflict.
5. WHEN the subject text names a type that the selected track produces, the
   selecting gate treats that type as settled and asks no type question.
   A leading type slug takes the Named type path.

### Named type

WHEN the first word of the subject is a kernel document type slug, or the subject writes a slug in
backticks, the named type wins over routing (`explicit-type-request-wins.adr`).
`plan` is also a verb, so only `plan:` or `plan` in backticks names that type.
A slug elsewhere in plain topic text names no type here; inside a track the gate
contract's naming rule still applies. When two slugs qualify, the
first one wins.

1. IF a track produces the named type as its own product, THEN enter that track with the type settled: `rule`, `adr`, `rfc` → decision; `spec`, `doc`, `guide`, `scenario` → describe; `research`, `rnd`, `evidence` → research.
2. IF no track produces it as its own product — `journey`, `prd`, `idea`, `plan`, `cpat`, `task-type`, `mrd`, `brd`, `urd`, `brs`, `strs`, `syrs`, `srs` — THEN compose it directly per the steps below. A legacy type is composed as named, and the closing report adds one line: the type is legacy, and `prd` (`syrs`, `srs`: `spec`) now holds that content.
3. Apply the compatibility file for the type before the first MCP call that names it.
4. Search `.archcore/` for a local document of that type on the topic; when one exists, offer to update it instead.
5. Load `skills/_shared/<type>-contract.md` when that file exists, and `skills/_shared/precision-rules.md`.
6. WHEN no contract file exists, compose the sections of the `create_document` template for that type.
7. Create the document through `create_document`, with the status of `skills/_shared/gate-contract.md`, Execution rules 3 and 3a.
8. Evaluate relations through `skills/_shared/relation-authoring.md`.
9. WHEN the type's routing condition fails, report it in one result line naming the better-fitting type; ask no question.

Examples of a failed routing condition: a `journey` where a covering `spec`
exists (`scenario` fits), or a `plan` composed without the conductor (it
carries no Declared Delta).

## Choice chain

One chain holds every unsettled choice. The state of the choice selects the type:

| State of the choice | Type | Leaves when |
|---|---|---|
| A fact the choice needs is in no source | `rnd` through the research or spike instrument | its recommendation is recorded |
| The facts are recorded, and the owner has not chosen | `rfc` at `decision.rfc` | the owner gives a verdict at `decision.resolve` |
| The owner chose, and a rejected alternative is named | `adr` at `decision.adr` | a newer `adr` `supersedes` it |
| The owner chose, and no rejected alternative is named | `rule` at `decision.rule` | a newer `rule` `supersedes` it |

1. A pending choice is never recorded as a draft `adr`.
2. An `rnd` recommendation the owner accepts continues at `decision.adr` or `decision.rule`; the produced document `depends_on` the `rnd`.
3. An `rnd` recommendation the owner has not accepted continues at `decision.rfc`.
4. `/archcore:review` asks the verdict of each open `rfc` in its scope and routes the answer to `decision.resolve`.

## Path chain

One chain holds a user path from the wish to the running behavior. The covering `spec` selects the type; agreement selects the status:

| State of the path | Document | Leaves when |
|---|---|---|
| Wanted, and nobody said the team agreed on it | `journey`, `draft` | the team agrees, or the interaction is abandoned |
| Agreed, and no `spec` covers it | `journey`, `accepted` | `sdd.design` writes the covering `spec`, which `implements` the `journey` |
| Covered by a `spec` | `scenario` that `implements` the `journey`; the `journey` keeps its intent only | `closeout.discharge` offers to remove the covered `journey` |

1. An agreed path is never recorded as an `accepted` `spec` in place of its `journey`: the agreement names what the user does, not what the components owe.
2. Exception: WHEN the invocation also designs one `spec` that covers the whole path, no new `journey` is written, agreed or not (sequencing rule 16).
3. An open question about the path stays under Open Questions of the `journey`; it does not block `accepted`, and `sdd.design` answers it.

## Selection line

Report one line before invoking any instrument, naming only what changes an
instrument, a check, or a write:

`selection: <instruments in order, or none> — owners: <type → existing or new owner>; checks: <hazard checks or none>; open: <unknowns sent to an instrument or the interview, or none>`

Never ask the user to choose an instrument. Never print a route name or a size
label. A zero-document selection names the next action instead: implement
directly, or the command that records the result later.

## State carrier

Track state stays in the `archcore:track` block per
`skills/_shared/gate-contract.md`, extended on this command with `claims:` after
`gate:`:

```markdown
<!-- archcore:track
track: sdd
gate: sdd.design
claims: create spec csv-export; amend spec export-api §4; none plan
taxonomy: Functional Scope & Behavior
asked: ...
budget: ...
deferred: ...
-->
```

Resume rules on this command:

1. WHEN a resumed block carries the legacy `route:` and `delta:` fields, read
   `delta:` as the claim ledger — `creates` as `create`, `modifies` as
   `amend`, `retires` as `retire`, `decision` as an `adr` need — and ignore
   `route:`; write `claims:` at the next gate close.
2. WHEN a resumed block lacks `claims:` and `delta:`, recompute the claims from
   the recorded gate, the draft, and `## Clarifications`.
3. WHEN the recomputed claims contradict the recorded ones, surface both and
   ask one confirmation question.
4. WHEN the question ceiling exhausts before `choice` unknowns resolve, record
   the remainder under `deferred` per `skills/_shared/elicitation-contract.md`.
