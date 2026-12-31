---
name: pragmatic-spec-build
description: This skill should be used when the user asks to "implement the spec", "build this feature from the spec", "start implementing docs/specs/X.md", "build based on the spec", "implement the acceptance criteria", "code this feature", "build it following the spec", "fix this small bug with a light build", "quick fix without a full spec", or wants to translate an approved specification document into a working implementation — or to build a small change that adds no new contract through its Light Path, with a short spec instead of a full one — guided by spec decisions, architecture constraints, and project rules.
argument-hint: "[--lean | --full] [spec path]"
---

# pragmatic-spec-build

Translate an approved technical specification into a working implementation — guided by the spec, architecture documents, and project rules already established in the codebase.

## Purpose

Orchestrate the implementation of a feature so that all decisions, constraints, and acceptance criteria defined in the spec are honored from the first line of code — not discovered retroactively. Synthesize `docs/specs/`, `docs/arch/`, and `.claude/rules/` into a build context before writing any code, then implement each acceptance criterion as a tracked task.

The definition of done is explicit: the implementation is complete when `pragmatic-spec-check` returns PASS.

## Lifecycle Position

```
pragmatic-spec-create → pragmatic-spec-validate → [pragmatic-spec-build] → pragmatic-spec-check
```

Use this skill after a spec has been validated and approved. Do not use it as a shortcut to skip `pragmatic-spec-create` or `pragmatic-spec-validate`.

## When This Skill Applies

Use this skill when a spec **exists and is not in Draft status** and the user wants to implement the feature it describes — or, through the **Light Path** below, when no spec exists and the change is small and adds no new contract.

**Do not use when:**
- No spec exists yet and the change adds a contract (public interface, data schema, integration, dependency), spans modules, or needs more than three criteria → use `pragmatic-spec-create`
- The spec is in Draft status or has open TODOs → resolve with `pragmatic-spec-validate` + `pragmatic-spec-update` first
- The user only wants to verify existing code → use `pragmatic-spec-check`
- The user wants to update the spec document → use `pragmatic-spec-update`

---

<HARD-GATE>
Do NOT write any implementation code, create any files, or scaffold any structure until the spec Status is confirmed as Review or Approved AND has no open [TODO: ...] items in technology decisions or acceptance criteria.

This applies even if:
- The user says they know the spec is ready
- The spec is "almost done" or "good enough to start"
- This is a prototype or proof of concept

If the spec is in Draft status or has unresolved TODOs: STOP. Run `pragmatic-spec-validate` and `pragmatic-spec-update` first. Then return to this skill.

A light spec written by the Light Path meets this gate only after its eligibility check passed and a person confirmed its acceptance criteria in the session. Asking for the light path does not make an ineligible change eligible.
</HARD-GATE>

---

## How to Build from a Spec

### Pre-condition — Verify Spec Readiness

Before reading anything else, locate the spec and check its `Status` field. If no spec exists for the change, go to the **Light Path** below; it either writes a light spec and returns to Step 0, or stops and hands off to `pragmatic-spec-create`.

The invocation flags only state a preference: `--lean` asks for the Light Path, and the L1 facts still decide; `--full` skips it, so a change with no spec goes to `pragmatic-spec-create`. With a spec present, both are ignored.

- If `Status: Delivered` → **STOP**. Assert: "This spec is **Delivered**: it records a change that was already built and verified (`../pragmatic-spec-create/references/delivered-specs.md`). There is nothing to build from it. To change this feature, use `pragmatic-spec-create` for a change spec with `- **Changes**: <feature-slug>`."
- If `Status: Draft` → **STOP**. Assert: "This spec is in **Draft** status. Running `pragmatic-spec-build` on an incomplete spec will produce an implementation that does not match the final decisions. Run `pragmatic-spec-validate` and resolve FAIL items first, then use `pragmatic-spec-update` to set the status to Review or Approved."
- If the spec has open `[TODO: ...]` items in technology decisions or acceptance criteria → **STOP**. Assert: "This spec has **N unresolved TODO item(s)** in critical sections. Implement from an incomplete spec and the result will not conform to `pragmatic-spec-check`. Resolve them with `pragmatic-spec-update` first."
- If `Status: Review` or `Status: Approved` → proceed.

---

### Light Path — A Small Change with No Spec

For a small change, such as a bug fix, that has no spec and adds no new contract. It replaces the full spec with a light spec (`references/light-spec-template.md`) and keeps everything else in this skill: test-first work, the Step 6 checkpoint, the independent review, and the `pragmatic-spec-check` HARD-GATE.

**L1 — Check eligibility from facts, without asking.** Read the request, any `pragmatic-debug` report, `docs/constitution.md`, `docs/ai-sdlc-factory.yaml` if it exists, and the code the change touches. The change is eligible only if every fact holds:

1. It stays inside one module and needs at most three acceptance criteria.
2. It changes no public interface: no function signature other modules call, no endpoint, event, CLI flag, or config key. Anything the constitution calls a contract counts as public.
3. It changes no data schema, migration, or stored format.
4. It adds or changes no external integration or dependency.
5. No gate in `docs/ai-sdlc-factory.yaml` whose `before` is `pragmatic-spec-build` applies to it, other than the built-in `draft-block`.

If any fact fails, or the code cannot settle it, **STOP** before writing anything. Name the fact and its evidence, and hand off to `pragmatic-spec-create` with `premise-check=skip` in its args (its Lean mode fits most of these changes), passing the problem and the draft criteria so nothing is asked twice.

**L2 — Draft the light spec.** Fill `references/light-spec-template.md`: the problem with its evidence, the Scope Boundary with the evidence for each L1 fact, and one to three acceptance criteria. For a bug, AC-1 is the regression criterion: it states the expected behavior, so its test fails on the current code. Derive the slug from the title. If `docs/specs/<slug>.md` already exists, ask whether the change belongs in that spec instead.

**L3 — Confirm.** Show the draft and ask one `AskUserQuestion`: "Confirm these criteria" / "Adjust them" / "Use a full spec instead". ➡️ Confirm, since L1 holds and the criteria come from the stated problem. With no person in the session to answer, stop here: a light spec is approved only by a person confirming its criteria.

**L4 — Write and build.** After confirmation, write `docs/specs/<slug>.md` with `Status: Approved`, `Mode: Light` and the `Approved` line (it becomes `Delivered` on the check PASS like any spec), then continue from Step 0 with these adjustments:

- **Step 0.5:** do not ask; use the `➡️` answers for this harness.
- **Steps 1–4:** the light spec has sections 1, 2, 3 and 7 only. Treat its Scope Boundary as a constraint: the build touches only the files it names. Read arch specs and rules only for the module it touches.
- **Step 6 onward:** unchanged. The Build Log goes at the end of the light spec, and the checkpoint still stops for confirmation.

If the work turns out to need something L1 excluded, such as a signature change or a new dependency, **STOP**: set the task to `blocked`, report the fact, and hand off to `pragmatic-spec-create` with `premise-check=skip` in its args and the light spec as its starting input. Never widen a light spec's Scope Boundary to fit the code.

---

### Step 0 — Language Detection

Infer the working language from the spec:
1. If the spec contains a `Language:` metadata field, use it
2. Otherwise, infer from the majority language of prose content in sections 2, 3, and 4 — if ≥80% of prose words are in one language, use that language
3. If ambiguous, use `AskUserQuestion` to ask

Use the inferred language for all output in this skill: task descriptions, comments in generated stubs, and summary messages.

---

### Step 0.5 — Confirm Implementation Preferences

Before reading any files, confirm two execution preferences with a single `AskUserQuestion` call. **Both questions carry a recommended answer (`➡️`)**, based on whether this harness supports subagent dispatch (the `Agent` tool):

**Test strategy:**
- Interleaved: write one failing test then implement it, per acceptance criterion
  ➡️ Recommended if the `Agent` tool is available — the only strategy that dispatches the `tdd-implementer` subagent, giving each criterion its own isolated red-green-refactor cycle
- After each AC: implement the criterion then write its test
- Stubs first: write all test stubs upfront, then implement all behavior
  ➡️ Recommended if the `Agent` tool is not available — matches the manual 7a-7d flow this skill falls back to

**Scaffold preference:**
- Interface/type stubs first, then implement behavior
  ➡️ Recommended if no subagent dispatch — matches the manual flow's own step order (7a scaffold, 7b types, 7c/7d behavior)
- End-to-end per AC: type + logic + test together for each criterion
  ➡️ Recommended if the `Agent` tool is available — pairs with Interleaved, since the `tdd-implementer` subagent already produces type + test + implementation together per criterion

These preferences affect execution order in Step 7 only — all acceptance criteria and tests are required regardless of choice. Answer what you know, or just confirm the ➡️ recommendation for this harness.

If **Interleaved** is chosen and the harness supports dispatching subagents (the `Agent` tool is available), Step 7 dispatches the `tdd-implementer` agent per acceptance criterion instead of writing tests and code inline — see 7c/7d below — followed by an independent `task-reviewer` agent before the task counts as done (7e), and a final whole-build review (7g), and independent tasks may run in parallel (Step 7, waves). If the harness has no subagent dispatch, fall back to the manual flow in 7c/7d and apply red-green-refactor discipline yourself: write the test, run it, confirm it fails for the right reason, then implement — tasks run one at a time and 7e becomes a self-review checklist.

---

### Step 1 — Read the Spec in Full

Read the entire spec document. Extract and record:

- **Feature name and slug** — used to locate related arch docs and implementation paths
- **Technology decisions** (section 5) — the definitive tech stack for this feature; do not re-ask or override
- **Interfaces, types, and endpoint definitions** (sections 6.1 and 6.2) — the contracts to implement
- **Invariants** (section 6.2) — each invariant and the criterion that verifies it. The invariant is part of that criterion's task: its test must assert the rule holds, not only the criterion's happy path
- **Behavior and logic** (section 6.3) — including any Mermaid diagrams; these define the execution model
- **Acceptance criteria** (section 7) — each criterion is a discrete implementation task and its own test case. Tag which criteria are **security criteria** (negative assertions — non-owner blocked, unauthorized role blocked, malformed input rejected); these are implemented test-first with the negative assertion, never as an afterthought.
- **Security item** (section 8) — each non-`N/A` entry (authentication, authorization, untrusted-input validation, sensitive-data handling, abuse-case mitigation) is a **build constraint that every relevant code path must satisfy**, not just documentation. An ownership check the Security item requires is mandatory even if no acceptance criterion names it.
- **Dependencies** (section 8) — external integrations and services that must be wired up
- **Open questions** (section 9) — any items not yet decided; note them but do not block on them unless they affect the acceptance criteria directly

---

### Step 2 — Scan Architecture Documents

Search `docs/arch/` for architecture specs that cover the same domain, module, or layer as this feature.

For each relevant arch spec found:
1. Read it fully
2. Extract all binding rules:
   - **Dependency direction** — which layers may import which
   - **Component boundaries** — where this feature's code must live
   - **Naming conventions** — file, type, and function naming patterns
   - **Forbidden dependencies** — what must not be imported directly
   - **Communication style** — sync vs async, direct call vs event, which mechanism to use
   - **Error propagation** — how errors must cross component boundaries
3. Note any **explicit deviations** the spec itself documents — if the spec's technology decisions intentionally diverge from the arch spec, capture that deviation; do not silently ignore it

If no arch docs are found, note this and continue — implementation will rely solely on spec decisions and project rules.

---

### Step 3 — Read Project Rules

Check `.claude/rules/` for any rule files that apply to this feature's domain or module (e.g., `*-arch.md` files generated by `pragmatic-arch-spec-validate`).

Read each matching rule file and extract:
- Forbidden import rules
- Naming convention rules
- Component boundary rules
- **Security Baseline constraints** — from `00-project-constitution.md` if present (authentication provider, authorization model, "verify ownership before returning a user-owned resource", "no secret in source", "no PII in logs"). These bind every code path in this build.

For the domain language, call the Skill tool with `pragmatic-domain-language` (once per session — without a Skill tool, read `../pragmatic-domain-language/SKILL.md`) and apply **§1 Locate the Context** (the arch spec read in Step 2 helps match the context). An ambiguous context is asked before building — names chosen from the wrong context are expensive to undo. Its terms feed constraint brief item 9.

Merge these with the arch spec rules gathered in Step 2. If a rule file contradicts an arch spec, flag the conflict explicitly and ask the user to resolve it before proceeding.

---

### Step 4 — Build Constraint Brief

Before writing any code, consolidate everything gathered into a constraint brief. This is not written to disk — it is the agent's internal working context for all subsequent steps.

The brief must answer:
1. **Where does this code live?** — directory path derived from component boundaries and codebase layout
2. **What may this code import?** — allowed dependency directions; what is explicitly forbidden
3. **What naming patterns must be followed?** — types, functions, files
4. **What is the communication model?** — sync/async, events, direct calls
5. **What external dependencies must be wired?** — from spec section 8
6. **What are the acceptance criteria, in order?** — implementation priority; which of them are security criteria
7. **What security controls must every code path honor?** — from the spec section 8 Security item and the constitution Security Baseline: the authentication check, the per-resource authorization/ownership check and where it runs, input validation at the boundary, secrets from injected env only, no protected data category in logs
8. **Where do tests observe behavior?** — the **Test seam** row of spec section 5: the public boundary every acceptance-criterion test goes through, and which dependencies (if any) are replaced by a fake adapter. Every other dependency runs for real in the test. If the row is missing (a spec written before the template had it), derive the seam from where the existing tests in this codebase already hit and state it as an assumption in the Step 6 confirmation — do not let each task choose its own
9. **What are the domain names?** — from the glossary read in Step 3: each domain term this feature touches, with the identifier the code uses for it (the term's `_In code_`, or the term itself when there is none), and the words listed under `_Avoid_`. Apply **§5 Names in Code** of `pragmatic-domain-language`: types, functions, test names, and events use these identifiers, and a concept the glossary doesn't define is checked against existing terms first and, only if none fits, recorded as a **glossary gap** for the Step 8 summary. If no glossary exists, this item is empty and naming follows items 3 and the codebase

If any of these questions cannot be answered from spec + arch + rules, use `AskUserQuestion` to ask — but only for genuinely missing information, not for decisions already captured.

---

### Step 6 — Decompose into Tracked Tasks

Use `TodoWrite` to create one task per acceptance criterion from section 7 of the spec. Each task description must:
- State the criterion clearly (rephrase in imperative form: "Implement: Given X, When Y, Then Z")
- Reference the criterion index (e.g., "AC-1", "AC-2") so tasks can be traced back to the spec

Also create tasks for:
- Setting up any external dependency integrations listed in spec section 8 that are not already present in the codebase
- Scaffolding the component structure (directory, entry files) if it does not already exist
- A **prefactoring task**, only when the codebase scan shows that a behavior-preserving restructuring of existing code would make one or more criteria much easier to implement ("make the change easy, then make the easy change"). Its Sources cite the criterion(s) it eases, it lists no new behavior, existing tests must stay green, and the criteria it eases list it under Depends On. If the spec's own change is a wide mechanical refactor (one change that breaks many call sites at once), do not make it a single task: sequence it as expand (add the new form beside the old) → migrate in batches by package or directory → contract (remove the old form), each its own task with Depends On

**Record task provenance in both directions before implementation.** Give every task **Sources**: document path + section/criterion/invariant identifier, not just a generic "spec" label. AC tasks retain the AC column; scaffold/integration tasks may use `—` for AC but must cite the component/interface or dependency requiring them. Never invent a requirement to justify a task.

Inventory the obligations applicable to this feature from the constraint brief: every AC, invariant, security control, operational requirement and architecture/constitution constraint. Present a compact **Obligation Coverage** table (`Source | Task(s) or existing evidence | Disposition`). Each obligation needs a task or concrete existing implementation/test evidence; a constraint enforced across several tasks may cite all of them rather than creating redundant work. An obligation with no coverage is a **gap**; add the missing work or ask for the genuinely unresolved decision. Existing implementation is not automatically sufficient: cite the relevant file/line or current test evidence.

Review the reverse direction too: a task without a valid source is **orphaned**, even if it was in an older Build Log. Keep its identity/history, flag it and leave it unscheduled until the user resolves its source or removal; do not silently delete it or relabel it as a requirement. Do not invent dependencies on an orphaned task. Do not advance to Step 7 with unresolved gaps or orphaned work in the proposed execution plan.

**Infer dependencies between tasks.** For each AC, check whether its Given/When/Then text or its implementation (section 6.1/6.2 interfaces) relies on something another AC's task creates — a resource, token, record, or function signature that doesn't exist yet at the start of the build. Record the earliest AC(s) it depends on as that task's **Depends On**. A task with no such reliance has no dependency, even if it is listed later in section 7. This is inference grounded in the spec text, not a guess — leave it blank when no reliance is evident rather than forcing one.

**Order tasks by dependency, not by section 7's order.** Topologically sort the task list so every task comes after everything in its Depends On — section 7's order is only the tie-breaker among tasks with no dependency relation to each other. Section 7 is written for readability (happy path first, then edge cases), not for build order; do not assume the two coincide.

Mark all tasks as pending, in this dependency order. Mark each task complete immediately after its implementation passes its tests and its independent review (7e), not at the end of the whole feature.

**Persist the same breakdown to the spec.** Append a `## Build Log` section to the end of `docs/specs/<feature-slug>.md` (after section 9) — this is generated by this skill, not part of `references/template.md`, so `pragmatic-spec-validate` does not check it:

| Task | AC | Sources | Depends On | Target File(s) | Status |
|---|---|---|---|---|---|
| 1 | AC-1 | Spec §7 AC-1 | — | best estimate from constraint brief item 1 and spec sections 6.1/6.2 | pending |
| 2 | AC-2 | Spec §7 AC-2 | Task 1 | ... | pending |

Two more sections live under `## Build Log`, created the first time they have a row, so a resumed build (or a controller that lost its context) still sees every decision taken on the user's behalf:
- `### Rulings` — `| Task | Ruling | Why | Cost if wrong |`. One row for every decision you make that neither the spec nor the user settled: a pre-flight conflict, a reviewer finding you reject, a "cannot verify" item you resolve, a parked finding. The spec is the binding authority; your judgment settles only what it leaves open. Never decide silently.
- `### Deferred Minors` — `| Task | Finding | Triage |`. Every Minor finding (including `possible <Smell>` notes) from 7e, with `Triage` empty until the final review fills it.

Rows are listed in the dependency order established above, not in AC-index order. If a `## Build Log` already exists from a prior build session on this spec (e.g. resuming after a `pragmatic-spec-check` FAIL), add rows only for tasks not already listed — never reset, reorder, or duplicate existing rows. For a legacy table without Sources, add the column without changing task IDs, existing cell values, row order or completion history. Populate Sources only from verifiable document references; use `unresolved — orphaned` when none exists. Present any dependency/status corrections separately for confirmation rather than silently rewriting legacy cells. Preserve existing Sources on resume; flag stale/contradictory references for resolution.

**Group tasks into waves.** Only when the Step 0.5 strategy is Interleaved and the `Agent` tool is available: a **wave** is a set of tasks that can run at the same time. A task joins the earliest wave in which (a) every task in its Depends On is in an earlier wave, and (b) its Target File(s) do not overlap with any other task already in that wave — two tasks that would edit the same file, test file, or shared module are treated as dependent on each other, in the order the topological sort already gave them. Cap a wave at 3 tasks; spill the rest into the next wave. Otherwise (a different strategy, or no subagent dispatch), every wave is a single task and execution is strictly sequential. Waves are derived from Depends On and Target File(s), so they are not persisted separately — recompute them when resuming from the Build Log.

**Pre-flight the plan before presenting it.** Waves only catch tasks that touch the same file; they do not catch tasks that disagree. Write a table with one row for every pair of tasks that share a file or an interface (`Task A | Task B | A produces / B consumes | Agrees?`), and one row for every task whose own text contradicts itself or the constraint brief (a test that asserts something its own implementation cannot satisfy, a target file it later says it does not touch). "The plan is clean" without those rows is not a pre-flight. Rule on each conflict now, with the spec as the binding authority, and record it as a row in `### Rulings` (below); a conflict only the user can settle goes into the checkpoint question instead. The review in 7e remains the net for conflicts that only emerge from the code.

**STOP. Do not proceed to Step 7 until the user confirms this task breakdown, its source references and Obligation Coverage (with gaps/orphans resolved), its dependencies, its waves, and file targets, with the pre-flight table and any rulings.** This is the one checkpoint between an approved spec and code being written — catching a wrong file target, a missing task, a wrong dependency, or two tasks wrongly marked parallel here is far cheaper than after implementation has started. Present the table with each task's wave, and ask: "Does this task breakdown look right — the file plan, the dependencies between tasks (any task that looks independent, or any dependency that looks wrong), and which tasks would run in parallel (any pair that actually touches the same code)?"

---

### Step 7 — Implement Each Task

Work through the waves from Step 6 in order — a task never starts before every task in its Depends On is `done`. Step 0.5's preferences govern how each individual task is executed (scaffold-first vs. end-to-end, manual vs. subagent dispatch), not the order between tasks.

**A wave of more than one task** (Interleaved + `Agent` tool only): first do 7a for the whole wave yourself — create any missing shared directory or entry file once, before dispatching, so parallel agents never race to create it. Then dispatch every task's `tdd-implementer` in a **single message** (parallel tool calls), each self-contained per 7c/7d. The `tdd-implementer` agents do not commit, so they never collide on the git index. When all of them have reported, run 7e and 7f **per task, one at a time**, in the order of the Build Log — then run the project's full test suite once before starting the next wave, because tasks in a wave were verified in isolation: a failure there that no single task's own test explains is a finding against the later task in Build Log order, and goes through the same 7e escalation. A task that is `blocked` (see 7e) does not stop other tasks in its wave from completing, but every task that lists it in Depends On stays pending.

#### 7a — Scaffold the component structure (if needed)

If the target directory or entry file does not exist, create it following:
- Component boundary rules from the constraint brief
- Naming conventions from arch spec and rules
- The project's existing directory layout (inferred from scanning the codebase)

Do not create new abstraction layers or directories not called for by the spec or arch constraints.

#### 7b — Implement interfaces and types (sections 6.1 and 6.2)

Translate each type definition and interface from the spec into the project's actual programming language (inferred from the codebase, confirmed in spec technology decisions). Generate:
- Type definitions / structs / interfaces as named in the spec
- Function signatures with parameter and return types as specified
- Leave function bodies empty or with a single `TODO: implement` comment

Follow naming conventions from the constraint brief exactly, including the domain names from item 9 — a type for a glossary term uses that term's code identifier, never a word listed under its `_Avoid_`.

#### 7c/7d — Test and implement the behavior

**If the Step 0.5 test strategy is Interleaved and the `Agent` tool is available:** dispatch the `tdd-implementer` subagent for this task instead of doing 7c/7d manually. Pass it, self-contained (it has no access to this conversation):
- The acceptance criterion's full Given/When/Then text and its index (e.g. `AC-3`)
- Whether this is a **security criterion** (a negative assertion) — if so, the red test must assert the negative outcome (the blocked status code, no protected data in the response body), not the happy path
- The constraint brief items relevant to this criterion: target file/directory, allowed and forbidden imports, naming conventions, communication model, the technology decisions from spec section 5, and the **security controls from brief item 7** that apply to this code path (ownership check, input validation, secret handling)
- The test framework and file-naming convention detected from the codebase scan
- The **test seam** from constraint brief item 8 — the boundary the test must go through and which dependencies it may replace with a fake adapter
- The **domain names** from constraint brief item 9 that this criterion touches — term, code identifier, and avoided words
- Any **invariant** from spec section 6.2 that names this criterion as its verifier — the test must assert the invariant holds

The subagent writes a real (non-stub) failing test, runs it, confirms it fails for the right reason, implements the minimal code to pass, and reruns to confirm green. Its report includes the file paths touched and verbatim red/green run output — treat that output as the evidence the criterion is implemented. Do not mark the task complete without it.

**Otherwise** (a different test strategy was chosen, or no subagent dispatch is available in this harness), do 7c and 7d directly:

**7c — Generate test stubs from acceptance criteria**

For each acceptance criterion in Given/When/Then format, generate a test function stub using:
- The project's existing test framework and file naming conventions (detected from codebase scan)
- The test seam from constraint brief item 8 — the stub calls through that boundary, not an internal function
- A descriptive test name derived from the criterion (e.g., `test_ShouldReturnUnauthorized_WhenTokenIsExpired`)
- The full criterion text as structured comments inside the stub:

```
// Given: [context from criterion]
// When:  [action from criterion]
// Then:  [expected result from criterion]
```

Leave the test body empty after the comments — the developer completes the assertion. Do not implement test logic that cannot be derived directly from the criterion text. **For a security criterion, the stub's asserted outcome is the negative one** (the blocked status, the absence of protected data), and it is written before any happy-path code for the same handler exists.

**7d — Implement the behavior**

Implement the logic described in spec section 6.3, following:
- The communication model (sync/async, events) from the constraint brief
- The dependency direction rules — never import across forbidden boundaries
- The error propagation model from the arch spec
- The technology decisions from spec section 5 (do not substitute or improvise)
- **The security controls from constraint brief item 7** — apply the authentication check, the per-resource ownership/authorization check, and boundary input validation on every relevant path. These are mandatory even where no acceptance criterion names them; a handler that returns a user-owned resource without checking ownership is not a valid implementation of this spec.

If a behavior requires an integration with an external dependency listed in spec section 8, wire the dependency according to the arch spec's communication style. Do not create ad-hoc integrations that bypass documented boundaries. Read secrets from the injected environment only — never hardcode a credential, even temporarily.

#### 7e — Independent review before the task counts as done

The implementer's report is a claim, not a verdict — nothing about a task being green proves the code matches the criterion and the constraint brief. Before 7f, have the task reviewed by something that did not write it.

**If the `Agent` tool is available:** dispatch the `task-reviewer` agent for this task. Pass it, self-contained (it has no access to this conversation): the acceptance criterion's full Given/When/Then text and index, whether it is a security criterion, the constraint brief items relevant to this task (including the security controls from item 7, the test seam from item 8, and the domain names from item 9), the files this task touched and how to see their diff, and the implementer's report — labeled as claims to verify. It reads the diff, re-runs the test itself, and returns `APPROVED` or `CHANGES_REQUIRED` with findings classified Critical/Important/Minor and load-bearing/non-load-bearing, each with a `file:line`, plus a **Cannot verify from diff** list.

**Resolve every "cannot verify" item yourself before 7f.** These are requirements that live in code the task did not change, or span tasks; you hold the plan and cross-task context the reviewer lacks. Read the code, then either confirm the item is satisfied (add a `### Rulings` row saying what you checked) or, if it is a real gap, treat it as an Important finding and send it through the fix rounds below with the reviewer's own.

**Record Minor findings, don't drop them.** On any verdict, add each Minor to `### Deferred Minors`. Minors never enter the fix rounds and never block approval; the final review (7g) triages them.

**Otherwise** (no subagent dispatch, or Interleaved was not chosen): do the review yourself as a checklist against the actual diff, not your memory of writing it — for each part of the Given/When/Then, name the line of code and the assertion that covers it; check nothing outside this task's scope was touched; check the brief's forbidden imports, naming, and security controls on this path; check the test goes through the brief's test seam and replaces only the dependencies the seam allows; check types, functions, and test names for domain concepts use item 9's identifiers; check the test would fail if the implementation were removed; scan the diff for the smell baseline in `agents/task-reviewer.md`, reporting any as `possible <Smell>` Minor notes. This is a weaker check than an independent reviewer, since the same context wrote the code — say so in the Build Log row's note if any item could not be confirmed.

**On `APPROVED`:** go to 7f.

**On `CHANGES_REQUIRED`:** loop, at most 3 fix rounds:
- *Rounds 1–2:* re-dispatch `tdd-implementer` with the original brief plus the reviewer's findings quoted verbatim, instructed to fix only those findings and report fresh red/green output. Then dispatch `task-reviewer` in **re-review mode**: pass it the open findings, the head the previous review saw, and the diff of the fix round only. It returns `ADDRESSED` or `NOT ADDRESSED` for each finding and flags new Critical/Important breakage only if the fix itself introduced it. What it notices outside the fix diff comes back as **Out of scope**: add those to `### Deferred Minors`; they never extend the loop.
- *Round 3:* dispatch a **fresh** `tdd-implementer` — not a continuation of the stuck one — with the same brief and findings, and on the most capable model the harness lets you select for the dispatch. A stuck implementer repeating the same approach is the failure this round exists to break out of. Then re-review in the same mode.
- *Still `CHANGES_REQUIRED` after round 3 — adjudicate each remaining finding:* if **any** is load-bearing, **STOP**: set the task's **Status** to `blocked` in the `## Build Log`, do not mark the `TodoWrite` task complete, do not start any task that lists it in Depends On, and report to the user the unresolved findings (with `file:line`), what each round tried, and what you need decided. If **all** remaining findings are non-load-bearing, **park** them: add one row each to a `### Parked Findings` table under `## Build Log` (`| Task | Finding | Why parked |`) and a matching row to `### Rulings`, then go to 7f. Never silently drop a finding.

#### 7f — Mark the task complete and commit

Mark the corresponding `TodoWrite` task complete immediately after the task is approved in 7e. Do not batch task completion.

Update the same task's row in the spec's `## Build Log`: set **Status** to `done`, and correct **Target File(s)** if the files actually touched differ from the Step 6 estimate.

Commit the task's changes before moving to the next task: stage exactly the files this task touched (scaffold, types, test, implementation — never a broad `git add -A`) and commit. Use the target repo's existing commit message convention if `git log` shows one; otherwise use Conventional Commits style: `git commit -m "<type>: AC-N — <short imperative summary>"` (e.g. `git commit -m "feat: AC-3 — reject expired tokens with 401"`). One commit per task, never batched across tasks.

#### 7g — Final review of the whole build

Each task was reviewed alone, so nothing yet has looked at the tasks together. Once every task is `done` and **the build had two or more tasks** (a single-task build was already fully reviewed in 7e), review the whole branch before running the check.

**If the `Agent` tool is available:** dispatch `task-reviewer` in **final review mode** on the most capable model the harness lets you select. Pass it, self-contained: the spec path, the `## Build Log` with its `### Rulings`, `### Parked Findings` and `### Deferred Minors`, and how to see the full branch diff (from the commit before Task 1 to HEAD). It looks only for what a single-task review cannot see — interface drift between tasks, cross-task duplication and shotgun surgery, dead or half-wired code, rulings that contradict each other — and triages every deferred minor and parked finding as `fix before merge` or `fine to ship`. It does not re-audit acceptance criteria; that is `pragmatic-spec-check`'s job.

**Otherwise:** do the same pass yourself against the full branch diff, not your memory of building it, and say in the Output Summary that this review was not independent.

**One fix wave, not one per finding.** If the review returns findings or `fix before merge` triage, dispatch a single fix pass carrying the complete list (a `tdd-implementer` per affected criterion, or one pass inline if there is no subagent dispatch), then one scoped re-review in re-review mode over the fix diff. Residual load-bearing findings after that wave are not looped again: set the affected rows to `blocked` and report them to the user. Non-load-bearing residuals go to `### Parked Findings` with a `### Rulings` row. Fill the `Triage` column of `### Deferred Minors` from the review.

---

<HARD-GATE>
Do NOT declare the implementation complete, say "done", or express satisfaction until you have run `pragmatic-spec-check` against this spec and its output shows PASS for all acceptance criteria.

Run the check. Show the output. Only then claim completion.

| Rationalization | Reality |
|---|---|
| "I believe all criteria are implemented" | Belief ≠ evidence. Run the check. |
| "All TodoWrite tasks are marked complete" | Task completion ≠ spec conformance. |
| "The code compiles and tests pass locally" | Local tests ≠ spec criteria coverage. |
| "The user said they're satisfied" | The spec is the contract, not the conversation. |
| "spec-check is overkill for this" | No exceptions — one FAIL missed is a bug shipped. |
| "This is a prototype / proof of concept" | The spec defines done. Run the check. |

If `pragmatic-spec-check` returns FAIL or WARN: run the Convergence Loop below, which re-runs the check until PASS. Then close.

**On PASS, mark the spec Delivered.** When the check run by this skill returns PASS, whether right here or as the Convergence Loop's converged exit, set `- **Status**: Delivered` in the spec and commit it together with any pending Build Log change, or alone if there is none (`../pragmatic-spec-create/references/delivered-specs.md`, Who writes it). This applies to Light Path specs too. From then on the spec is a record; a later change to the feature is a change spec. Never write `Delivered` while the check is not passed, including after the Convergence Loop stops at round 3; if a later round the user asks for passes, mark it then.
</HARD-GATE>

---

### Convergence Loop — Closing `pragmatic-spec-check` Findings

Entered whenever the check above returns FAIL or WARN. Each pass is a **round**, numbered from 1 for the first check after Step 7. This skill never edits the check's report; it turns the report's findings into tracked work.

1. **Turn findings into Build Log rows.** For each Recommended Action tagged `[code]`, append a row to the `## Build Log` (never reset, reorder or rewrite an existing row — a task already `done` stays `done`; the new row records that the check disproved it). **Sources** is `spec-check round <N> C-<n> (<gap type>)` plus the spec element the finding is about (e.g. `Spec §7 AC-2`). Apply Step 6's dependency and wave rules to the new rows, and extend the Obligation Coverage table if a finding exposes an obligation that had no coverage.
2. **Do not turn these into tasks.** A `[pragmatic-spec-update]` action, or an `unrequested` finding whose resolution could go either way (remove the code, or formalize it in the spec), goes to the user as a decision: remove it as a `[code]` task, or use `pragmatic-spec-update`. A `[verification]` action is resolved by running or repairing the test environment, not by writing code.
3. **Confirm, then execute.** Present only the new rows with the same checkpoint as Step 6 (file targets, dependencies, waves), and stop until the user confirms. Run the confirmed rows through Step 7 (7a–7f; the 7g final review ran once before the first check and is not repeated per round), then re-run `pragmatic-spec-check`.
4. **Terminate.** Converged means the check returns PASS: mark the spec `Delivered` as the HARD-GATE above says, then close with Step 8. After round 3 without PASS, **stop**: set unresolved rows to `blocked`, and report each remaining finding with its gap type, `file:line`, what each round tried, and the decision needed. Do not start a round 4 on the user's behalf.

---

### Step 8 — Output Summary

After all tasks are marked complete:

1. List all files created or modified
2. State which acceptance criteria are implemented (by index: AC-1, AC-2, ...)
3. List any constraint deviations encountered and how they were resolved
4. List any open items that require human follow-up (unresolved architecture conflicts, missing external dependencies, gaps not covered by the spec, and every row in the Build Log's `### Parked Findings`)
5. List every **glossary gap** recorded under constraint brief item 9 (from your own work and from implementer reports): the concept, the name used in code, and where. These are candidate terms — the user adds them through `pragmatic-domain-language`, which edits the glossary directly (not `pragmatic-spec-update`: the spec is `Delivered` by now); this skill never edits it
6. Under **Rulings I made**, list every row of `### Rulings`, in the order you made them, each with what it costs if wrong. The list is exhaustive: this is the only place the decisions taken on the user's behalf reach them. Under **Deferred Minors**, list those the final review triaged `fix before merge` that are still open
7. Point to the spec's `## Build Log` as the persisted record of this build — every row should now be `done`, each with its own commit; `TodoWrite` itself is cleared when the session ends.
8. **Draft the pull request description** — only once `pragmatic-spec-check` has returned PASS (the HARD-GATE above), since the draft cites its result. Assemble it from the spec, the Build Log, and the spec-check report following `references/pr-description.md`: problem, what changes, acceptance criteria with their covering tests, evidence, decisions worth knowing, security, open items, and merge risk (one-way/two-way door and blast radius). If the target repo has its own PR template, fill that instead. Present the draft in chat, ready to paste; write it to a file only if the user asks. Do not open, push, or create the pull request — that stays with the user. If spec-check has not passed yet, skip this item and say the draft comes after PASS.

Close with an explicit next step:

> **Next step:** `pragmatic-spec-check` returned PASS and `docs/specs/<feature-slug>.md` is now **Delivered**. Open the pull request with the drafted description. Any later change to this feature goes in a change spec (`pragmatic-spec-create`, `- **Changes**: <feature-slug>`), not in this spec.

If the check has not returned PASS, the build is not complete: say so, and give the Convergence Loop's stop report instead of this next step.

---

## Output Location

Code files are placed in the locations derived from the constraint brief (component boundaries + codebase layout). Code files go to source and test directories. In `docs/`, this skill writes only the spec's `## Build Log` and, on PASS, its `Status: Delivered`.

---

## Constraint Priority

When rules from different sources conflict, apply this priority order:

1. **Spec section 5 (Technology Decisions)** — explicit decisions override defaults
2. **Architecture spec rules** (`docs/arch/*.arch.md`) — structural constraints
3. **Claude project rules** (`.claude/rules/`) — naming and boundary enforcement
4. **Codebase conventions** — inferred from existing code

If a conflict cannot be resolved by priority (e.g., the spec makes a technology decision that violates an arch spec boundary), **stop and ask** — do not silently pick one.
