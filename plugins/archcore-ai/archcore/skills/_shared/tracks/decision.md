# Decision Track — Classify, Record as Rule, ADR, or RFC, Offer a Cascade

Plugin runtime asset. Loaded by the `document` skill (primary executor) and by
the `plan` and `review` skills when their routing resolves to this track. Gate
records and track state follow `skills/_shared/gate-contract.md`; interview
mechanics follow `skills/_shared/elicitation-contract.md`.

## Track notes

- Stages: `decision.classify` → `decision.rule` | `decision.adr` | `decision.rfc`;
  `decision.adr` continues to `decision.cascade`.
- Resolution entry: `decision.resolve` is a second entry point on an existing
  `rfc` draft ("resolve the RFC", "we accepted the proposal"), outside the
  classify chain; its accepted verdict rejoins the chain at `decision.cascade`.
- Ported from the pre-cutover `decide` skill (`skills/decide/SKILL.md` and
  `skills/decide/references/continuations.md`), removed at cutover; "the source"
  in this file names those files.
- Track question maximum: 4 on the classify chain. The per-gate split
  (classify 1, rule 1, adr 2, rfc 2, cascade 1) follows the weight of the source
  questions [assumption]; the resolution entry adds `decision.resolve` with
  budget 1 outside that chain. Each `budget` knob caps its gate inside the
  5-question per-invocation ceiling of `skills/_shared/elicitation-contract.md`.
- Settled statement. A request that binds future work ("from now on", "make it
  our standard", "never") or states the chosen option ("we decided", "we chose")
  creates one document, and no exit question fires. WHEN the request or the
  evidence names a rejected alternative, that document is an `adr`; a local `adr`
  the request replaces is such an alternative. Otherwise it is a `rule` with its
  reason inside, and no `adr` is created beside it.
- Open choice. A request that lists options without a choice, or asks "should
  we", is an open choice; the user picks its exit at `decision.classify`. A
  pending choice is never recorded as an `adr` with an invented verdict. The
  exits of an open choice:
  1. Record now — once the user names the chosen option, a settled statement; an
     option the user turned down is its rejected alternative.
  2. Propose first — an `rfc` for review; a later "we accepted the proposal"
     turns it into an `adr` that extends the `rfc`, through `decision.resolve`.
  3. Investigate first — under `/archcore:document`, write nothing and name
     `/archcore:plan <topic>`; under `/archcore:plan`, a bounded `rnd`.
- Recommended exit. A named reviewer, a disagreement between people or teams,
  or proposal wording ("proposal", "RFC", "for review") recommends exit 2. No
  recorded facts and no named reviewer recommends exit 3. WHEN the user gives
  no answer or answers "you decide", the recommended exit runs.
- Global matches: when the duplicate check in `decision.classify` matches a
  global document (`source_kind: "global"`), the executing skill loads
  `skills/_shared/globals.md`, records the decision as a local document that
  refines or overrides the global. WHEN the user asks to record the decision in
  the source itself, the track writes it there per that file's write
  convention. A relation never joins a local and a global document; this
  constraint binds every relation in this track.
  Absent any global match, the track proceeds as usual.
- Cascade question: the source offered the cpat opt-in as a separate question;
  this track merges that offer into the `decision.cascade` gate's single
  cascade-choice question to hold that gate's budget at 1 [assumption].

### gate: decision.classify

- Purpose: Select the branch — settled without a rejected alternative (`decision.rule`), settled over one (`decision.adr`), or open proposal (`decision.rfc`).
- Entry conditions:
  - skip_when: never. A subject that names `rule`, `adr`, or `rfc` settles the branch, so no exit question fires; the check below still runs.
  - The request describes one technical decision, proposal, or standing constraint.
  - `list_documents(types=["rule", "adr", "rfc"])` is checked for local documents on this topic (global matches: see Track notes): none → proceed; a local `adr` or `rule` the request would replace ("switch to", "replace", "we moved to") → record it as the replaced document; a local `rule` that already states the constraint, or a local `adr` that already records the same choice → report it and exit without a write, except that a request that binds future work ("make it our standard") goes to `decision.rule` when only the `adr` exists, and a request that names a type goes to its gate when no document of that type exists; an open `rfc` draft → `decision.resolve` when a verdict is stated, otherwise the trigger below fires.
- Elicitation knobs:
  - trigger: an open `rfc` draft on the topic exists and no verdict is stated — ask whether to resolve that `rfc` or record a separate decision; or the request names no chosen option, or open-choice wording ("thinking about", "should we", "proposing", "design proposal") appears — ask one question that offers the three exits of an open choice in the Track notes, the recommended exit first.
  - taxonomy: Constraints & Tradeoffs, Completion Signals from `skills/_shared/coverage-taxonomy.md`.
  - budget: 1
- Produces: none — the next gate produces the document.
- Exit checks:
  - blocking: the recorded outcome names `decision.rule`, `decision.adr`, `decision.rfc`, `decision.resolve`, or the existing document that already records the choice or constraint.
- Next: `decision.resolve` when an open `rfc` draft on the topic exists and a verdict is stated or chosen; exit when the entry check found the choice or constraint already recorded, or on exit 3 (under `/archcore:plan`, to the conductor with a bounded `rnd` need); the gate of the type the subject names; `decision.rule` when the request binds future work and only an `adr` records the same choice, or the statement is settled and no rejected alternative is named; `decision.adr` when one is named; `decision.rfc` on exit 2.

### gate: decision.rule

- Purpose: Compose and create one `rule` for a settled constraint or choice per `skills/_shared/rule-contract.md` and `skills/_shared/precision-rules.md`.
- Entry conditions:
  - skip_when: `decision.classify` selected `decision.adr` or `decision.rfc`.
  - The request states what future work must or must not do, or the chosen option.
- Elicitation knobs:
  - trigger: neither the request nor the code shows what would violate the constraint. WHEN only the reason is missing, write in Rationale that the user gave none, and ask no question.
  - taxonomy: Constraints & Tradeoffs from `skills/_shared/coverage-taxonomy.md`.
  - budget: 1
- Produces:
  - type: rule
  - status: accepted or draft
  - relations: rule `implements` the local `adr` it carries out, when one exists; `supersedes` → the local document that `decision.classify` recorded as replaced.
- Exit checks:
  - blocking: the rule carries every section that `skills/_shared/rule-contract.md` requires, and no `adr` was created beside it.
- Next: exit.

### gate: decision.adr

- Purpose: Compose and create the ADR for a settled decision per `skills/_shared/adr-contract.md` and `skills/_shared/precision-rules.md`.
- Entry conditions:
  - skip_when: `decision.classify` selected `decision.rule` or `decision.rfc`.
  - The request, recorded clarifications, or an `rnd` or `research` covering the topic state the specific choice (version or name), the considered alternatives with rejection reasons (none needed when the subject names `adr`), and the conditions that would invalidate the decision.
- Elicitation knobs:
  - trigger: the coverage scan returns `Missing` on a named category — the decision lacks a specific choice, or names no alternative with a rejection reason. WHEN only the invalidation conditions are missing, derive them from the stated reason, mark them `[assumption]`, and ask no question. WHEN the subject names `adr` and no alternative is known, write that none was named, and ask no question.
  - taxonomy: Constraints & Tradeoffs, Completion Signals from `skills/_shared/coverage-taxonomy.md` [assumption].
  - budget: 2
- Produces:
  - type: adr
  - status: accepted or draft
  - relations: evaluate the decision's inputs and consumers through `skills/_shared/relation-authoring.md`; use `depends_on` for an investigation the decision relies on, and `related` for a justified joint reading task; `supersedes` → the local document that `decision.classify` recorded as replaced. A shared topic alone creates no edge.
- Exit checks:
  - blocking: the draft carries every section that `skills/_shared/adr-contract.md` requires.
  - advisory: the draft names at least one governed path or file kind with `@path` notation or a compound extension.
- Next: `decision.cascade`.

### gate: decision.rfc

- Purpose: Compose and create the RFC for an open proposal, for team review before a decision is made.
- Entry conditions:
  - skip_when: `decision.classify` selected `decision.rule` or `decision.adr`.
  - The request states the proposed change and the problem it solves.
- Elicitation knobs:
  - trigger: the request does not state the proposed change or the problem it solves.
  - taxonomy: Functional Scope & Behavior, Constraints & Tradeoffs from `skills/_shared/coverage-taxonomy.md` [assumption].
  - budget: 2
- Produces:
  - type: rfc
  - status: draft
  - relations: rfc `extends` the past ADR it revises, when one exists; rfc `related` the idea that inspired it, when one exists.
- Exit checks:
  - blocking: the draft covers Summary, Motivation, Detailed Design, Drawbacks, and Alternatives.
- Next: `decision.cascade` — that gate's skip_when ends the track on this branch.

### gate: decision.resolve

- Purpose: Resolve an open `rfc` — record the verdict and route acceptance into the ADR path.
- Entry conditions:
  - skip_when: no `rfc` draft covers the topic — a fresh decision request belongs to `decision.classify`.
  - The request names a resolution intent for an existing proposal — "resolve the RFC", "we accepted the proposal", "reject the RFC".
- Elicitation knobs:
  - trigger: the request does not state the verdict — accepted, rejected, or still open.
  - taxonomy: Completion Signals, Constraints & Tradeoffs from `skills/_shared/coverage-taxonomy.md`.
  - budget: 1
- Produces:
  - type: adr — on the accepted verdict only; the rejected and still-open verdicts produce no document. Composed per `skills/_shared/adr-contract.md` and `skills/_shared/precision-rules.md`, mapping the rfc's Motivation → Context, Detailed Design → Decision, Alternatives → Alternatives Considered, and Drawbacks → Consequences. WHEN the rfc names no alternative, the rejected one is the current state its Motivation describes.
  - status: accepted
  - relations: adr `extends` the resolved `rfc`.
- Exit checks:
  - blocking: the recorded verdict names accepted, rejected, or still open.
  - blocking: WHEN the verdict is accepted, the adr exists with `extends` → the rfc, carries every section `skills/_shared/adr-contract.md` requires, and the rfc status is `accepted`.
  - blocking: WHEN the verdict is rejected, the rfc status is `rejected` and no adr was created.
  - blocking: WHEN the verdict is still open, no document was modified.
- Next: `decision.cascade` on the accepted verdict; exit otherwise.

### gate: decision.cascade

- Purpose: Offer the continuation cascade that matches the ADR — standard (rule + guide) or architecture (spec + plan) — and create the documents the user confirms, per `skills/_shared/precision-rules.md`, `skills/_shared/rule-contract.md` (rule), `skills/_shared/spec-contract.md` (spec), and `skills/_shared/guide-contract.md` (guide).
- Entry conditions:
  - skip_when: the track produced an `rfc`, or the ADR content matches neither signal set below — the ADR alone is a valid endpoint.
  - An ADR produced by `decision.adr` or `decision.resolve` exists.
  - Standard-cascade signals — the decision describes enforceable behavior: "we should always", "developers must", "the team should", "going forward all X must Y".
  - Architecture-cascade signals — the decision establishes or changes a boundary contract (API, interface, schema, protocol) or a feature or subsystem with states, field-driven rules, and invariants: "the X system will provide", "the contract is", "the interface exposes", "the API will be", "the feature must behave", "the states are".
- Elicitation knobs:
  - trigger: no recorded user confirmation of a cascade exists — request wording or a recorded clarification that names the cascade counts as the confirmation; when confirmation is absent, one question offers the matching cascade; when both signal sets match, that question asks which cascade fits (standard, architecture, or neither for now); when the decision describes a before/after code-pattern shift, the question's option list includes "standard + cpat" alongside "standard", "architecture", and "neither for now".
  - taxonomy: Constraints & Tradeoffs, Integration & External Dependencies, Completion Signals from `skills/_shared/coverage-taxonomy.md` [assumption].
  - budget: 1
- Produces:
  - type: rule and guide (standard cascade), or spec and plan (architecture cascade); when the decision describes a before/after code-pattern shift, the executing skill MAY create a cpat before the rule.
  - status: accepted or draft for a rule or cpat; draft for a guide, spec, or plan
  - relations: rule `implements` adr; guide `related` rule; spec `implements` adr; plan `implements` spec; cpat `implements` adr; rule `related` cpat.
- Exit checks:
  - blocking: every cascade document was created after a recorded user confirmation (request wording that names the cascade counts), never before.
  - blocking: every created cascade document carries its relation from the Produces list.
  - blocking: each created rule carries every section that `skills/_shared/rule-contract.md` requires; each created spec carries every section that `skills/_shared/spec-contract.md` requires.
  - blocking: each created guide carries every section `skills/_shared/guide-contract.md` requires; each created plan covers Goal, Tasks, Acceptance Criteria, Dependencies, and its Tasks follow `skills/_shared/plan-contract.md`; each created cpat covers What Changed, Why, Before, After, Scope.
  - blocking: WHEN the architecture cascade creates a spec, the spec passes the user-owned choice check of `sdd.design` (`skills/_shared/tracks/sdd.md`) before the plan is created; a failed check keeps the spec's state block and creates no plan.
  - advisory: WHEN grounding surfaced a concrete file or module for a plan task, the created plan annotates that task with `@path` notation — parity with the plan skill's task-mapping step.
  - advisory: the closing report lists document paths, relation edges, and one recommended next action.
- Next: exit.
