# Durable Context Selection — Which Claims of a Change Get a Document Owner

Plugin runtime asset. Loaded by the `review` skill on a branch review: inside
`closeout.capture` when a `plan` matched (`skills/_shared/tracks/closeout.md`),
in step 3 of `skills/review/SKILL.md` when no plan matched, and over the named
scope on capture wording. One procedure serves all three paths. Interview mechanics and the question ceiling:
`skills/_shared/elicitation-contract.md`.

The procedure decides which claims of a reviewed change a later reader needs
from `.archcore/`, which document owns each claim, and which claims stay in code.
The origin of the code — a plan, another agent, a branch with no documents —
changes neither the evidence rules nor the selection rules.

## Terms

- **Unit**: one claim, or one related claim group, that answers a named future
  reader task. A changed file or a diff hunk is not a unit.
- **Signal**: complexity, implicitness, or uncertainty in the change. A signal
  marks where to inspect. A signal alone never selects or drops a unit.
- **Owner**: the existing document, or the document type, that holds exactly
  that kind of claim per its content contract.

## Inputs

- The branch boundary and scoped diff from `skills/_shared/branch-state.md`.
- The working tree, the relevant code and tests, and available git history.
- The scoped `.archcore/` documents and the bidirectional-check findings.
- With a matched plan: the `closeout.verify` report, including unplanned claims,
  and the `closeout.merge` report.
- With a matched plan that is not fully delivered: the delivered units only —
  the tasks `closeout.verify` judged fulfilled and the code they shipped.
- MR description or discussion only when the user supplied it. Local git
  establishes neither MR intent nor a test result.

## Procedure

1. Inspect the relevant code, tests, scoped documents, and history before naming any candidate.
2. With a matched plan, list the plan's claims that no other document holds yet.
3. With a plan covering part of the change, treat the rest as planless without attributing it.
4. With an unfinished plan, select from its delivered units: a delivered public endpoint, schema, or invariant other code relies on gets its owner now; the plan stays and keeps its open tasks.
5. For each changed subject with a relied-on contract, inspect its surface, invariants, and failure behavior beyond the changed lines.
6. Name candidates by claim and reader task, using the signal table below.
7. Apply the four tests below to each candidate.
8. Drop each candidate that fails test 1 or test 2; record it as omitted with the reason.
9. For each remaining candidate, prefer a focused update of the existing owner over a new document.
10. WHEN `search_documents` with `for_path` on the unit's main file already returns five matched rows, update or merge into the best-matching owner instead of creating a new document. For a `scenario`, Owner selection in `skills/_shared/tracks/describe.md` decides which document is an owner.
11. Split new documents only by independent surfaces, per `skills/_shared/spec-contract.md` "Over the cap".
12. Show the preview, then write only the units the user authorizes.

Zero units is a valid result. No count is a target or a limit.

## Signal → owner

| Signal in the change | What a later reader misses | Owner |
|---|---|---|
| External interface, state, rule priority, or failure behavior | A contract condition invisible on one success path | The covering `spec`; a new independent surface gets its own `spec` |
| A choice between named options, with directly evidenced reasons the other option lost | Why the alternative lost and when the choice expires | `adr` |
| A repeatable operation, where order matters | Prerequisites, the hazardous step, verification, recovery | `guide`; after the transfer test below |
| A deliberately changed code practice with an evidenced reason, whose scope binds future code — no rejected alternative named | The constraint, its scope, its reason | `rule` |
| A user-facing behavior the change implemented under a covering `spec` — the illustrate condition of `skills/_shared/delta-routing.md` — with a test or a run that confirms its examples | Branches and the result for the actor | `scenario` beside the covering `spec`, when no `scenario` of that behavior `depends_on` it yet |
| A decision the change leaves to the owner: two options stand in the code, the comments, or the supplied material | The options and what each costs | `rfc`, never a draft `adr` |
| A claim of a scoped document that rests on one external material, when the claim falls if the material is wrong | What the material says and where it is | `evidence` that `supports` the claim's owner |
| A registry or reference data looked up on its own | Where the list lives and how to read it | `doc`, when an `@path` alone does not answer the task |
| One unexpected failure or limit | The condition under which the old picture was wrong | The owning Failure Behavior clause, `adr` consequence, or procedure Pitfalls |
| A local implementation that code and tests explain | Nothing durable | No document |

A simple public contract with no owner can warrant a `spec`. A complex internal
implementation that code and tests explain warrants none. A new response, field,
limit, or failure case on a surface that an accepted `spec` covers is an update of
that `spec`, even when a test covers the new behavior: the consumer reads the
`spec`, not the test. Do not omit it as explained by code and tests.

## Four tests

1. **Reader task.** Name the later task that needs this claim from a durable owner.
2. **Evidence.** Cite code, tests, history, supplied MR material, or the user's answer that confirms it.
3. **Durability.** Check that the claim survives an ordinary refactor; a claim that does not usually belongs in code or a test.
4. **Owner.** Name the existing document or the type that owns exactly this claim.

## Evidence limits

| Source | Establishes | Does not establish alone |
|---|---|---|
| Code and diff | The implemented path, interface, state, error handling | Intent, agreement, or verification in use |
| Tests and a run report | The checked examples and that run's result | Full contract coverage or the product goal |
| Plan and `Declared Delta` | The original intent and promised scope | Completion, or that undeclared code is wrong |
| Supplied MR material, commits | The stated motivation, when recorded | The truth of an unverified statement |
| Accepted documents | The current contract and constraints | That the changed code still satisfies them |
| The user's answer | Intent, status, and removal decisions | A test result that never ran |

- IF the evidence states a choice and its reason but no rejected alternative, THEN propose a `rule`, not an `adr`.
- IF the evidence does not record the reason of a choice, THEN propose no document; report the rationale as an open gap.
- The practice that a change replaces is not a rejected alternative. A before/after practice shift with its reason takes a `rule` when its scope binds future code, and no `adr` beside it.
- IF the evidence does not record why a code practice changed, THEN propose no document; report the reason as an open gap.
- IF a new flow has no run report and no user confirmation, THEN label its examples unconfirmed.
- IF evidence conflicts with an accepted document, THEN report the conflict with its `skills/_shared/verdict-contract.md` label; do not treat the code as canon.
- IF no existing type owns a unit, THEN report the ownership gap; do not force a document of another type.
- The selection MUST NOT propose a `cpat` or a `task-type`. A `cpat` is written only under Capture wording below or when the request names the type; a `task-type` only when the request names it.
- IF an experience candidate lacks a reusable trigger, mechanism, evidence, or limit per the transfer test below, THEN omit it with the missing part as the reason. Two similar edits alone do not prove transfer.
- An incident-specific failure belongs in the owning `spec`'s Failure Behavior or a procedure's Pitfalls, not in a new experience document. Prefer a focused update to an existing `cpat`, `task-type`, or `guide` that owns the lesson.
- IF code extends an accepted document without contradicting it, THEN update that owner: a correction per `skills/_shared/verdict-contract.md` needs no preview, and any other update is a unit of the preview; only a contradiction is an authority conflict per `skills/_shared/verdict-contract.md`.
- Never select a `journey`. A discovered product goal is reported as an open question for `/archcore:plan`.

## Transfer test

An experience candidate — a procedural `guide`, a `cpat` under Capture wording or a named type, or a named `task-type` — passes only when the evidence names four parts:

1. a reusable trigger — the general condition that recurs;
2. a mechanism — why the practice works;
3. evidence — paths, commits, or a measurement;
4. a limit — where the practice does not apply.

Case paths and commits stay as evidence references; the body states the reusable condition, action, and boundary. A pattern missing one part is omitted with that part as the reason.

## Capture wording

WHEN the request asks to capture a repeated change or a practice as a pattern, the review skill runs this procedure over the named scope, or the branch scope when none is named, without plan matching. Under this wording a `cpat` is a candidate for the same edit shape in two or more files, and a `guide` for a repeated procedure. The preview is the capture offer; a decline writes nothing.

## Preview and authorization

1. Show every proposed write in one preview: per unit, the target path or type, the claims, the evidence, and the status `draft`. Experience candidates that pass the transfer test appear in this preview beside the other units.
2. Ask one question for the whole preview: write all, write a named subset, or write none. Recommend the evidenced set.
3. Count that question against the per-invocation ceiling.
4. IF the ceiling is exhausted before the preview, THEN report the selection unwritten and name the ceiling as the reason.
5. IF the user declines a unit, THEN record it as declined; a declined unit blocks no plan removal.
6. WHEN the user declines a unit or an offer, record the declined unit and its reason under `## Clarifications` of the retained plan, or of a draft this invocation created; with neither, keep it in the report only.

## Write routing

Each authorized unit runs through the instrument that owns its type, in callable
mode with the unit's scope and type pre-filled:

- `spec`, `doc`, `guide` for a module, `scenario` → `skills/_shared/tracks/describe.md`; the pre-filled type settles `describe.draft` without its type question.
- `rule`, `adr`, `rfc` → `skills/_shared/tracks/decision.md` with the subject naming the type and, for an `adr`, the evidenced alternatives.
- `evidence` → `skills/_shared/tracks/research.md` at `research.gather`, as standalone evidence.
- `cpat`, `task-type`, a procedural `guide` → `create_document` with the type pre-filled; the preview authorization is the offer for that unit. The body follows the type's `create_document` template; a `guide` follows `skills/_shared/guide-contract.md`. Each names at least one governed path or file kind with `@path` notation or a compound extension.
- An update of an existing owner → `update_document` on that document; the preview authorization is its confirmation.

A created document starts at `draft`, because the agent inferred it from the
branch. The same invocation does not offer its
acceptance; the next review's accept gate does. Never copy source bodies,
generated schemas, or file inventories where an `@path` reference answers the
reader task.

## Report

Group the units as created, updated, omitted, deferred, and declined. Name the
claim and reason for each omitted and declined unit, and the missing check for
each deferred one. The review skill prints one capture line per invocation,
merged across every selection run: `captured: <types>` for the created and
updated units, or `captured: none — <reason>`. The reason names the first of:
no candidate, an existing owner holds or took the claim, an ownership gap, the
first failed test of the best candidate, the question ceiling, or the user's
decline.
