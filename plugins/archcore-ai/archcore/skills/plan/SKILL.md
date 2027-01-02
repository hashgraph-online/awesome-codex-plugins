---
name: plan
argument-hint: "[topic]"
description: "Open a document: plan future work, investigate before building, compare the alternatives for a choice, or record a present fact given to this command. Takes optional free text and creates only the documents a later reader needs — none by default. Use for 'plan the X redesign', 'create a roadmap', 'plan a new feature', 'plan the onboarding journey', 'investigate X before we plan', 'compare the alternatives for Y', 'I need market research before we plan', 'we are regulated — trace the requirements'. Also the entry for 'we decided', 'record this decision', 'document why we chose X', 'make it our standard', 'draft an RFC', 'resolve the RFC', 'document the auth module', 'capture how the payment system works', reference material, or a finished report or one external material in hand. A type named in the text — journey, prd, idea, cpat — gives exactly that type. With no arguments it resumes an open draft or offers what to plan next. Checking docs against code or closing finished work → /archcore:review."
---

# /archcore:plan

Plan future work from the project context. Context resolution
(`skills/_shared/gate-contract.md`, section Context resolution) records the
claims, unknowns, hazards, and authority; the conductor
(`skills/_shared/delta-routing.md`) selects the documents a later reader needs;
instruments produce them. A request that states a present fact — a decision, existing code, a supplied
report or material, or a user path — enters its track or the path instrument through the
Present-state entry of the same file. A user path that no `spec` covers, and that
this run designs no single `spec` for, is a `journey`, even when the team agreed on it: agreement sets the status, not the type. A
`journey` or `prd` is `accepted` only when the user's words say the team agreed;
"we will change", "new path", or "the goal is" with no such words is a `draft`. Reads cover all three categories: vision supplies intent and
resumption targets, knowledge supplies constraints, experience supplies
precedent.

## When to use

- "Plan a new feature for CSV export" → typically one `spec` and one `plan`
- "Upgrade the HTTP client across three services with a coordinated rollout" → a `plan` alone
- "Plan the notifications platform" → a `prd`, one `spec` per capability, one `plan`
- A request whose claims pass no document-need test → no document; implement directly
- "The team agreed on a new path for the user; no spec covers it" → `journey` with status `accepted`, not a `spec`
- "I need market research before we plan" → `research`
- "We must trace these requirements for the auditor" → the `prd` Constraints and Compliance section, and a `spec` per capability
- Former wording `sources <topic>` or `iso <topic>` → `sdd.require` (`skills/_shared/tracks/sdd.md`): `sources` fills the `prd` sections Stakeholders and Operational Concept; `iso` fills Constraints and Compliance and adds a `spec` per capability. One report line names the `prd` sections that received the requirements.
- "Investigate X before we plan" → `research`; "Compare the alternatives for Y" → `rnd`
- "REST or a queue for SAP? Two teams disagree", with the facts of both options recorded → `rfc`
- `research <topic>` as the first word → the type `research`
- "We decided to use PostgreSQL", "from now on every handler returns typed errors" → one `rule`; with a rejected alternative ("pnpm, not npm, because…"), one `adr`
- "Make it our standard", when only an `adr` records the choice — one `rule` that `implements` it
- "From now on Kafka", when an `adr` records RabbitMQ — one `adr` that `supersedes` it; a replaced `rule` gets the same edge
- "adr: we use PostgreSQL" — one `adr`, even beside a `rule` with the same choice; with no alternative named, it says so and invents none
- "Draft an RFC for switching from REST to gRPC" → `rfc`; "We accepted the proposal — resolve the RFC" → the `adr` that extends it
- "Document the auth module", "Create reference docs for the config system", "Write a guide for the release process" → `spec`, `doc`, or `guide`, or no document when the code says it
- "File this benchmark report", "File this vendor PDF as evidence" → `rnd` or `research`; one external material → `evidence`

**Not plan:**

- Checking documents against code, reviewing branch changes, or closing finished work → `/archcore:review`
- First-time setup → `/archcore:init`

A fact said in plain words outside a command needs no command: the agent
writes the document with `create_document`, by the type list of that tool.

## Entry

Apply in this order:

| Signal | Action |
|---|---|
| No arguments, one draft with a state block this command resumes | Resume it at its earliest incomplete gate |
| No arguments, several such drafts | Resume rule 10 in `skills/_shared/gate-contract.md` |
| No arguments, no such draft, and one draft proof-tracked plan per `skills/_shared/plan-contract.md` that is not fully proven | Report its frontier tasks, proven and open, and its **Waiting on** bullets; IF every frontier task is proven, THEN expand the next phase per "The frontier" in that contract; then go to Step 6 |
| No arguments, a clear request in the session or one unfinished plan | Offer a start menu of at most four items, each with the evidence that names it, the recommended item first |
| No arguments and no reliable signal | Ask one question — what outcome to plan; a dirty branch alone is not a target |
| The first word is a type slug, or the subject writes a slug in backticks | Named type of `skills/_shared/delta-routing.md`, per `explicit-type-request-wins.adr`; a leading `research` requests the type `research`; `plan` is also a verb, so only `plan:` or `plan` in backticks names that type |
| The request states a present fact: a settled or proposed decision, a verdict on an `rfc`, existing code to describe, a supplied report or material, a user path to record with no request to plan or build it | Context resolution, then the Present-state entry of `skills/_shared/delta-routing.md` |
| Any other request | Context resolution, then Selection per `skills/_shared/delta-routing.md` |
| A decision surfaces at a gate | Record it through the decision instrument (`skills/_shared/tracks/decision.md`), then return to the open gate |

Research boundary: market discovery is `research`; its findings feed a
`prd`. A request naming a pending decision or a set of
candidates to choose between produces `rnd` only when the evidence to choose
is missing; any other investigation produces `research`. WHEN the deciding facts
are already recorded and the open part is whose weights win — two owners
disagree, or the owner has not chosen — the decision instrument records an
`rfc`, and no `rnd` is created. A standalone external material enters the
research track at gather, as an `evidence`. A request proposing a specific target for team review
("let's adopt Y", "draft an RFC for Y") goes to the decision instrument as an
`rfc`; a lone "should we switch to Y" with the evidence to choose
missing is an `rnd`. The Choice chain of `skills/_shared/delta-routing.md`
holds the whole rule.

## Execution

### 1. Ground

Complete this step before asking the user any question. The research
vocabulary probe (`skills/_shared/research-compatibility.md`) runs only under
its own condition 1 — a request or type naming `research` or `evidence`, a
selection engaging the research instrument, or a grounding result of either type.
Add `research` and `evidence` to the planning-moment filter below only when
the probe returns `yes`; a topic search without a type filter finds documents
of both types on every engine. If this session has no shell tool, read the `type`
values of `mcp__archcore__create_document` instead: a listed type counts as `yes`.

The actor-subject probe (`skills/_shared/actor-subject-compatibility.md`) runs
under its own condition 1 — a request naming `scenario` or `journey`, a selection
engaging the path or illustrate instrument, or a grounding result of either type — and
adds both types to the filter below only when it returns `yes`. The same
no-shell rule applies.

1. Search `.archcore/` with `mcp__archcore__search_documents` and `mcp__archcore__list_documents` across all three categories. Pass a planning-moment type filter — for example `types=["idea", "prd", "plan", "spec", "rnd", "rfc", "adr", "rule", "doc", "guide", "task-type", "cpat"]` — and add `"scenario"`, `"journey"` when the actor-subject probe returned `yes` — instead of relying on the global type ranking. Do not exclude a category from reads. Then search the topic once more with no type filter: that search returns a recorded `journey` or `scenario` on every engine, and such a result starts the actor-subject probe. WHEN this run writes the `spec` for the path of a recorded `journey`, link them with `spec` `implements` `journey`, not `related`.
2. WHEN a found document carries `implements`, `depends_on`, or `related` relations, pull the linked documents one hop via `mcp__archcore__list_relations` and `mcp__archcore__get_document`.
3. WHEN a found draft on the topic carries an `archcore:track` state block, resume it per the resume rules in `skills/_shared/gate-contract.md` and `skills/_shared/delta-routing.md` instead of opening a new track.
4. Read git state — current branch, recent commits, working tree — and the code areas the topic names. Record the concrete files and modules for Step 5, and note owner documents whose referenced paths changed after them — the staleness input to Selection.
5. IF `.archcore/` exists but contains no documents, THEN proceed on outer-context grounding (git state and the codebase) and report that zero documents were found.
6. IF the session root holds no `.archcore/`, THEN follow `skills/_shared/target-project.md`, section Projects without `.archcore/`: name the roots the session recap listed, ask which project to use or whether to initialize the session root, and do not call `mcp__archcore__init_project` before the answer.

**Global sources.** If a `list_documents` / `search_documents` result has `source_kind: "global"`, load
`skills/_shared/globals.md`. Also load it when a `search_documents` response's
`coverage` names a source other than `"local"` — even when `results` is empty:
the empty page is exactly where that file's retry ladder applies. Edit a global
document only through its source project, per that file's write convention, and
never join a local and a global document with `add_relation`. Absent any global
match, proceed as usual.

### 2. Select

Build the context record per `skills/_shared/gate-contract.md`, section Context
resolution. IF the request names a type or states a present fact, THEN apply
Named type or the Present-state entry of `skills/_shared/delta-routing.md`, and
run the track it names. Otherwise run Selection per that file and report
its selection line. Never ask the user to choose an instrument.

### 3. Budget

Interview mechanics, question form, and the ceiling of 5 questions per
invocation: `skills/_shared/elicitation-contract.md`.

### 4. Execute the selection

Invoke each selected instrument, in conductor order, per the instrument
registry and sequencing rules in `skills/_shared/delta-routing.md`. Run each
instrument's gates per `skills/_shared/gate-contract.md`: evaluate `skip_when`
first at every gate, keep track state only in the `archcore:track` block
inside the draft artifact (with the `claims:` field this command adds), persist each gate close in one `mcp__archcore__update_document` call,
and follow the resume rules on re-entry. Gate bodies, per-gate questions, and
relation wiring live in the track files — do not restate them.

WHEN an instrument creates a `plan`, write every task of its Tasks section in
this form; `skills/_shared/plan-contract.md` holds the full rules:

```markdown
### Phase 1: <name>

1. [ ] T1 <one imperative action, at most 17 words>

   - files: @<path> for each file the task changes or creates
   - covers: <spec slug>#<n> for each covered clause, or none
   - done when: <one test name or command> <expected result>
   - proof: —
```

Only the first unproven phase holds tasks. A later phase holds one line:
`Covers: <clause references>; expand when Phase <n-1> is proven.` A condition
outside the repository goes to `## Waiting on`, one bullet with `(owner: <who>)`.

### 5. Map tasks to files

WHEN the selection produced a `plan` document:

1. Annotate each task in the plan's Tasks section with the concrete files or modules that grounding surfaced for it, using `@path/to/file` notation, in one `mcp__archcore__update_document` call. In a proof-tracked plan, put them in the task's `files` line.
2. WHEN grounding surfaced no file or module for a task, state that no target was found for that task. Do not guess a path.
3. Confirm the plan carries its `## Declared Delta` section per sequencing rule 9 of `skills/_shared/delta-routing.md`.

WHEN the selection produced no `plan` document, skip to Result — the exit gate
or the selection line names the follow-ups.

### 6. Implement fork

WHEN a blocking exit check stopped the selection, skip this step and go to Result.
Otherwise, offer exactly two exits and let the user choose:

- **Implement now** — start on the mapped task list, first phase first, against the files mapped in Step 5. For a proof-tracked plan, take the first unchecked frontier task; check each task per "Checking a task" in `skills/_shared/plan-contract.md`. After the last task, close the plan per "Closing the plan" in the same file.
- **Stop here** — the draft documents and relations stay in `.archcore/`; a later `/archcore:plan` invocation resumes any draft that still carries a state block.

## Result

Report:

- The selection line, and the inferred scope when no argument set it.
- Produced documents grouped by category — vision, knowledge, experience — with each document's path and status. WHEN the request named more than one target project, list each document beside its project root per `skills/_shared/target-project.md`.
- Relations created, plus candidate `mcp__archcore__add_relation` targets among existing documents, or a statement that none match.
- `retire` claims reported for closeout discharge, when any exist.
- Next actions, naming only v2 commands: `/archcore:plan` to continue the selection, `/archcore:plan <subject>` to record a decision or document code touched during implementation, `/archcore:review` to check the implementation against the recorded plan and reconcile its Declared Delta, and to write the `scenario` of user-facing behavior that runs and has none.
- WHEN a track stopped on a blocking exit check, the next action is the resume command for that draft. An open `rfc` resolves at `/archcore:review`, or through `/archcore:plan resolve the <rfc title> RFC`.
- WHEN contract drafting remains open on a material user-owned choice, name the draft `spec`, the unanswered choice, and the behavior it changes. Do not offer implementation until that check passes. Name the three ways to continue — answer the choice, delegate it ("you decide"), or proceed anyway — and the resume command `/archcore:plan <spec title>`.
- Name instruments and stages in plain words; do not print a gate address of the form `<track>.<stage>`.
