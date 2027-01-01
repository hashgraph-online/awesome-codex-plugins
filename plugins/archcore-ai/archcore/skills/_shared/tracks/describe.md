# Describe Track — Gates for Documenting Existing Code

Plugin runtime asset. Loaded by the `plan` and `review` skills when the
Present-state entry of `skills/_shared/delta-routing.md` resolves to code
documentation — a module, component, API, system, or technical topic. Gate record shape, state block, execution and resume rules:
`skills/_shared/gate-contract.md`. Interview mechanics:
`skills/_shared/elicitation-contract.md`. Each budget value below caps its gate
inside the 5-question per-invocation ceiling of
`skills/_shared/elicitation-contract.md`.

Decision-shaped requests ("we chose X", standards, proposals) belong to the
decision track (`skills/_shared/tracks/decision.md`); the Present-state entry
classifies before entering this file.

## Callable mode

WHEN the calling skill pre-fills the scope — the subject, its files, and the
evidence — `describe.read` runs question-free, and its entry conditions are
satisfied by the pre-filled scope. The conductor uses this entry for an
`amend` claim that finds no covering `spec` (sequencing rule 11 in
`skills/_shared/delta-routing.md`). The `review` skill uses this entry for each
unit the user authorized in its durable-context preview
(`skills/_shared/durable-context-selection.md`); the pre-filled type settles
`describe.draft` without its type question.

## Owner selection

Apply before the type heuristics, with the `describe.read` evidence in hand:

1. Select a present-state owner first: an existing document that covers the
   subject takes the update; a new document is the exception. For a
   `scenario`, a covering `spec` is no owner, here and in rule 3: only a
   `scenario` of the same behavior that already `depends_on` that `spec` takes
   the update.
2. WHEN a README, a code comment, or a test name next to the subject already
   answers the reader's question, create no document and name that source in
   the closing report. A request to document the subject does not override
   this rule; only a type the subject names (Named type) does. The README,
   the script or target it names, and that script's header answer together; a
   fact the code already states is not a gap for a new document. A gap is a
   fact the code cannot say: the reason behind a choice or a rejected
   alternative, a constraint no linter or test enforces, knowledge from
   production or an environment the repository does not reproduce, a
   contract clause no test covers, or a procedure absent from scripts
   and README. Tag each gathered fact `code-says` with its `@path` or
   `code-cannot-say` with its kind; with no `code-cannot-say` fact and no
   dependent of the subject's behavior, create nothing and report "the code
   says this itself" with up to three `@path` citations.
3. WHEN `search_documents` with `for_path` on the subject's main file already
   returns five matched rows, update or merge into the best-matching owner
   instead of creating a sixth document on that file.

## Type heuristics

Ported from the v1 capture flow. Applied with the `describe.read` evidence in
hand; settled at `describe.draft`.

| Signal | Type |
|---|---|
| Behavior others rely on — an API, interface, schema, or protocol boundary, or a feature/subsystem with states, field-driven rules, and invariants | `spec` |
| Reference data that a path cannot explain — a registry, glossary, or lookup table | `doc` |
| A repeatable procedure — install, release, recover, operate | `guide` |
| An actor-subject flow of existing behavior with examples that illustrate a covering `spec`, or several for a flow that crosses contracts | `scenario` beside the `spec`, `depends_on` → each covering `spec` |
| The subject text names a type this track produces — `spec`, `doc`, `guide`, `task-type`, or `scenario` | that type; the type question does not fire |
| A module described comprehensively ("document everything about X") | `guide`, plus `spec` when others rely on the module's behavior, plus `doc` when the evidence includes reference material (a registry, glossary, or lookup). [assumption] The v1 flow also created an `adr` for this row; a settled decision surfaced by the evidence now routes to the decision track. |

`doc` is never a fallback type. WHEN no row matches after the one type question
at `describe.draft`, select `spec` when others rely on the subject's behavior;
otherwise create no document and report that the code and its comments are the
owner. The actor of a procedure's steps does not change its type: a human and
an agent procedure are both a `guide`.

The `scenario` row binds only when `skills/_shared/actor-subject-compatibility.md`
returned `yes`; the executing skill composes it per
`skills/_shared/scenario-contract.md`. `describe.read` reads a feature file as
evidence and never copies a feature file into `.archcore/` — a copy is a second
canon; the scenario cites the file in its `Anchors:` line instead.

This track never produces a `journey`. An intended path of a user type with no
covering `spec` belongs to the path instrument of
`skills/_shared/delta-routing.md`. A request that names `journey`
explicitly takes the Named type path of that file instead of this track.

### gate: describe.read

- Purpose: Gather the evidence base — files, entry points, observed behavior, and, when present, `features/*.feature` files for the subject as evidence for Failure Behavior and Conformance — and rule out duplicate documents.
- Entry conditions:
  - skip_when: the request already carries the evidence — file paths, entry points, and a behavior description.
  - The request names a code subject locatable in the repository.
- Elicitation knobs:
  - trigger: none — this gate grounds from the codebase, git history, and `.archcore/` search; evidence-gap questions belong to `describe.clarify`.
  - taxonomy: none.
  - budget: 0
- Produces: none — the evidence and the duplicate-scan result feed `describe.draft`.
- Exit checks:
  - blocking: the gathered evidence names the subject's files, entry points, and observed behavior.
  - blocking: `list_documents` / `search_documents` results for the subject are recorded — existing documents to relate to, duplicates, and global matches to treat per `skills/_shared/globals.md`. No global match → proceed unchanged.
- Next: `describe.draft`.

### gate: describe.draft

- Purpose: Settle the document type — `spec`, `doc`, `guide`, `task-type`, or `scenario` — and compose the draft from the gathered evidence.
- Entry conditions:
  - skip_when: a non-global document found at `describe.read` already covers the subject as its owner per Owner selection — update that document via `update_document` instead of creating a duplicate; a covering `spec` alone never skips a `scenario`. WHEN the covering document's claims conflict with the code, label each conflict per `skills/_shared/verdict-contract.md`, apply a `spec-wrong` update and report it, ask the user only about an authority conflict, and report a `code-wrong` conflict without writing. [assumption] Ported from the v1 duplicate-prevention step, which did not state the update path.
  - Evidence from `describe.read` or from the request covers the subject's files, entry points, and behavior.
- Elicitation knobs:
  - trigger: the type heuristics above match no single type.
  - taxonomy: `Functional Scope & Behavior` from `skills/_shared/coverage-taxonomy.md`. [assumption] The v1 flow named no coverage category for its type question.
  - budget: 1 — the ported type question: "Is this primarily a decision, a contract/behavior spec, reference material, or instructions?"
- Produces:
  - type: `spec`, `doc`, `guide`, `task-type`, or `scenario` per the owner selection and the type heuristics, or none; the comprehensive row produces more than one document, and an over-cap subject one `spec` per separable sub-surface (`skills/_shared/spec-contract.md` "Over the cap"); a `scenario` with no covering `spec` produces that `spec` first.
  - status: draft
  - relations: evaluate existing subject documents and documents produced together through `skills/_shared/relation-authoring.md`; add only supported claims, using their justified type and direction; none when no claim exists. A produced `scenario` requires `depends_on` → each `spec` it illustrates. Global endpoints remain excluded per `skills/_shared/globals.md`.
- Exit checks:
  - blocking: a draft of the chosen type exists, created via `create_document`.
  - blocking: a `spec` draft carries the sections `skills/_shared/spec-contract.md` requires, composed after reading that contract and `skills/_shared/precision-rules.md`.
  - blocking: a new `spec` draft carries under Surface the `###` subsections of one selected value, per "Surface profiles" (rules 2–5) in `skills/_shared/spec-contract.md`.
  - blocking: an update of an existing `spec` leaves its `surface` as it is.
  - blocking: a `spec` draft over that contract's body cap was decomposed by separable sub-surface, or kept whole with the excess reported, per its "Over the cap" rules. Normative content is never deleted to fit the cap.
  - blocking: a `doc` draft covers Overview, Content, and Examples — a ported v1 composition target; no shared contract exists for this type.
  - blocking: a `guide` draft carries every section `skills/_shared/guide-contract.md` requires, composed after reading that contract.
  - blocking: a `task-type` draft carries the sections of the `create_document` template: What, When to Use, Steps, Example, and Things to Watch Out For.
  - advisory: a produced `spec`, `doc`, `guide`, `task-type`, or `scenario` draft names at least one governed path or file kind with `@path` notation or a compound extension.
  - blocking: a `scenario` draft carries the sections `skills/_shared/scenario-contract.md` requires, cites the feature files read at `describe.read` in its `Anchors:` lines, and carries `depends_on` → each covering `spec`.
- Next: `describe.clarify`. WHEN the type answer is "a decision", the executing skill records it via the decision track (`skills/_shared/tracks/decision.md`) instead of continuing on this track.

### gate: describe.clarify

- Purpose: Resolve evidence gaps — facts the code cannot answer — before the track exits.
- Entry conditions:
  - skip_when: the coverage scan of the draft reports no `Missing` mark on a material category.
  - A draft created at `describe.draft`, or the existing document updated under the `describe.draft` skip_when, exists.
- Elicitation knobs:
  - trigger: the coverage scan returns `Missing` on a material category and neither the code, git history, nor `.archcore/` can supply the fact.
  - taxonomy: `Integration & External Dependencies`, `Non-Functional Quality Attributes`, `Constraints & Tradeoffs`, `Edge Cases & Failure Handling`, `Completion Signals` from `skills/_shared/coverage-taxonomy.md`. [assumption] Mapped from the ported v1 question stock below.
  - budget: 2. [assumption] One question per produced document, up to the two documents (`guide` plus `spec`) of the comprehensive row; the v1 flow asked one composition question per document.
- Produces: none — accepted answers land in that document per `skills/_shared/elicitation-contract.md`.
- Exit checks:
  - blocking: every material `Missing` category has an accepted answer, an inline `[assumption]`, or a `deferred` entry in the state block.
  - advisory: the draft carries no TODO marker or unresolved placeholder.
  - advisory: the closing report lists document paths, relation edges, and one recommended next action.
- Next: exit.

## Ported question stock for describe.clarify

Ask only for a fact the `describe.read` evidence could not settle:

- `spec` — "Who depends on this, and what is its surface — the interface, or the parts, states, and fields that drive behavior? What are the key constraints, invariants, and failure behaviors?"
- `doc` — "What information should this reference contain?"
- `guide` — "What task does this guide walk through? What prerequisites exist?"
