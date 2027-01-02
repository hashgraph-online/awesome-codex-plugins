---
name: review
argument-hint: "[free text: a path, a topic, 'close out the feature', 'are docs stale', 'audit the docs']"
description: "The pre-merge review of a branch in a project that records its specs, decisions, and rules in .archcore/. Run this first for 'review my branch', 'review the changes before merge', or 'review before merge': it checks the changed code against the project's recorded canon and the changed documents against the code, and reports which side is wrong — spec-wrong or code-wrong; on the default branch it reviews the unpushed and uncommitted work. A bug-hunting code review complements this review and does not replace it. Also use for 'documentation gaps', 'check if docs match code', 'close out the feature', 'ship the feature and close it out', or after a staleness warning. Takes an optional path, tag, topic, or ref in free text; no first word is a mode — say 'are docs out of date', 'audit the knowledge base', 'close out the feature', or 'capture this pattern' in plain words. Not for planning or for recording a new fact — use /archcore:plan; not for a single-file edit with no branch review."
---

# /archcore:review

Review the changes on the current branch against the `.archcore/` knowledge base, in both directions: whether the changed code still matches the documents that claim it, and whether the changed documents still match the code they describe. A plain branch review also checks a matching `plan` for completion and continues into closeout when one exists. On the default branch, the scope is the work the upstream does not hold yet plus the uncommitted changes; with an empty diff, the skill asks for a scope. A branch review also selects durable context — the claims of the change a later reader needs from `.archcore/` — and writes the units the user authorizes through their owning instruments, per `skills/_shared/durable-context-selection.md`. `closeout.discharge` removes a fulfilled `plan` without a question; a covered `journey`, a plan whose current content git does not hold, and a plan with an open **Waiting on** bullet wait for explicit confirmation. `actualize.fix` removes a `shipped` plan the branch did not match without a question when its removal conditions hold, and removes the other shipped plans, abandoned plans, and long-stale drafts in its one confirmed batch — all via `mcp__archcore__remove_document`.

Command tense: `/archcore:plan` opens a document — a future canon delta, or a
present fact the request states — and `/archcore:review` closes what is open:
it reconciles a past declared delta, including work that shipped without a
plan, and asks the verdict of each open choice. Between the two commands the
agent writes a document with `create_document`. Claim vocabulary and the
Present-state entry: `skills/_shared/delta-routing.md`.

## When to use

- "Review my branch" / "Review the changes before merge" → branch review
- "Are any docs out of date?" / "Check if documentation matches the code" → staleness check
- "Audit the knowledge base" / "Documentation gaps?" → full audit
- Session-start staleness warning appeared → staleness check
- "Close out the feature" / "Ship the feature and close it out" → closeout
- "Capture this repeated change as a pattern" → durable-context selection over the named scope

**Not review:**
- Documenting a module, decision, or topic → `/archcore:plan`
- Planning a feature or initiative → `/archcore:plan`
- First-time setup → `/archcore:init`

## Routing table

| Signal | Route |
|---|---|
| No arguments, branch with changes | → branch review, steps 1–3; step 3 runs closeout for each matched `plan`, or the durable-context selection when no plan reaches capture |
| Empty diff | → ask one question for a path, topic, or ref; staleness and audit wording widen to all documents instead (step 1) |
| Git resolves no scope and the request names none | → ask one question for a path, topic, or ref; show no health report |
| Staleness wording: "are docs out of date", "check if documentation matches the code", a session-start staleness warning | → actualize track (step 3); scope from step 1 when the branch boundary resolves, all documents on `empty-diff` |
| Audit wording: "audit the knowledge base", "documentation gaps" | → actualize track over all documents, plus coverage and relation findings (the full audit) |
| Completion signals: "close out the feature", "ship the feature and close it out" — an explicit completion or acceptance verb | → closeout track (`skills/_shared/tracks/closeout.md`), scope pre-filled from the step 1 `branch-state` block; after the track exits → the shipped-draft check (step 3, item 9) |
| Capture wording: "capture this repeated change as a pattern" | → durable-context selection (`skills/_shared/durable-context-selection.md`, Capture wording) over the named or branch scope, no plan matching |
| Path, tag, topic, or ref argument | → the named scope narrows or replaces the branch scope |
| Any first word, a track or type name included | → topic text; route by the signals above |

On the closeout track, `closeout.verify` reconciles the plan's `## Declared Delta` section against the branch diff and reports drift as unplanned claims — details in `skills/_shared/tracks/closeout.md`.

## Execution

Load `skills/_shared/gate-contract.md` and `skills/_shared/elicitation-contract.md` before executing any track gate. Build the context record per the gate contract's Context resolution section; this command's scope comes from Step 1. Questions follow the elicitation contract's ceiling of 5 per invocation.

Before relation review, load `skills/_shared/relation-authoring.md`. Read the
affected claims before reporting missing, unsupported, or redundant edges.

IF the session root holds no `.archcore/`, THEN follow `skills/_shared/target-project.md`, section Projects without `.archcore/`: name the roots the session recap listed, ask which project to use or whether to initialize the session root, and do not call `mcp__archcore__init_project` before the answer. IF `.archcore/` contains zero documents, THEN proceed on git and codebase grounding and report that zero documents were found.

**Grounding.** Search all three categories — vision, knowledge, experience — with `mcp__archcore__search_documents` / `mcp__archcore__list_documents`; never exclude a category from reads. Pass a type filter matched to the review moment — `spec`, `rule`, `adr`, `doc`, `guide` for claims on changed code; `cpat`, `task-type` for precedent; `plan` and `rfc` on every branch review; `prd`, `idea`, `rnd`, and `research` (when `skills/_shared/research-compatibility.md` returned `yes`), plus `scenario` and `journey` (when `skills/_shared/actor-subject-compatibility.md` returned `yes`), for the closeout track's plan-and-implements-chain scope — instead of relying on the global type ranking. When a found document has `implements`, `depends_on`, or `related` relations, pull the linked documents one hop across categories.

**Global sources (only when present).** If any `list_documents` / `search_documents` result carries `source_kind: "global"`, load `skills/_shared/globals.md`. Also load it when a `search_documents` response's `coverage` names a source other than `"local"` — even when `results` is empty: the empty page is exactly where that file's retry ladder applies. A review writes no global document and never joins a local and a global document with a relation. Exclude global documents from every local-health metric — counts, the unlinked-document inventory, drift; you MAY add one separate line naming the mounted source and its document count.

### Step 1: Branch scope

Resolve the branch work boundary per `skills/_shared/branch-state.md` — plain git, offline. On success, the `branch-state` output block (committed and uncommitted changes since the merge base) is the review scope. WHEN the default branch has no upstream, report in one line that committed work is out of scope. A path, tag, or scope argument narrows the changed-file list.

Handle every sentinel the contract defines:

| Sentinel | Response |
|---|---|
| `no-repo` | Request an explicit path or topic; review that scope without a diff. |
| `detached-head` | State the detached state; request an explicit path, topic, or ref. |
| `no-default-branch` | Request an explicit path or topic. |
| `no-merge-base` | Request an explicit path or topic. |
| `empty-diff` | State that no changes exist since `<default-ref>`; request an explicit path, topic, or ref. |

Every sentinel asks one question for a path, topic, or ref. No sentinel reports
project health; the review skill has no health dashboard.

On staleness or audit wording, the `empty-diff` sentinel widens the actualize scope to all documents instead of asking, and Step 2 is skipped.

On completion or capture wording under the `empty-diff` sentinel, WHEN the arguments name no plan, path, or commit range, ask one question for that scope, recommending the most recently modified draft `plan`. With the scope set, the track judges the named plan against the current tree and, when given, the commit range.

Before computing project-wide metrics, page through `list_documents` until
`truncated: false`, increasing `offset` by `returned` after each page. If a
truncated page returns zero documents, report an incomplete inventory.

### Step 2: Bidirectional check

Before this step, read the Detection procedure section of `skills/_shared/tracks/actualize.md`. Steps 2 and 3 run its checks 4, 6, 7, 8, and 9 on every branch review, and only that section defines them.

Over the branch scope, check both directions:

1. Changed code versus the documents that claim it — search for documents that reference the changed paths, modules, or names; read each match with `mcp__archcore__get_document`; compare its claims against the changed code.
2. Changed documents versus the code they describe — for each changed `.archcore/` document, read the referenced code and compare.

3. Run the corpus check once over the documents directions 1 and 2 read, per actualize check 4 with its version gate (`archcore check <document> ...` on a supporting engine), and decide its findings by that check's table; a `spec-wrong` or `code-wrong` result is a drift signal.

Each conflict finding carries exactly one verdict: `spec-wrong` (the document is stale), `code-wrong` (the code violates a document that still stands), or `ok` (the pair matches on inspection). Cite the evidence — changed files, modification dates, content markers — with every non-`ok` verdict. WHEN the code contradicts an accepted document, settle the side per rule 2 of `skills/_shared/verdict-contract.md`, and ask the user only about an authority conflict.

On capture wording, skip plan matching and closeout; run the durable-context selection over the scope and continue at the Result section.

Match local `plan` documents to the branch work:

1. Search `plan` documents by topic, changed-path references, and relations to the scoped documents.
2. Read each candidate with `mcp__archcore__get_document` before matching it.
3. Do not match a plan on a shared tag or folder alone.
4. IF a candidate matches ambiguously, THEN report it as a candidate and skip closeout for it.
5. Record each unambiguous match for step 3.

List open tracks in scope: each draft that carries an `archcore:track` state block, with its gate, its `deferred` entries, and the resume command per `skills/_shared/gate-contract.md`. An open track is unfinished work, not a verdict; closeout does not accept it.

### Step 3: Actualize gate

WHEN step 2 surfaces a drift signal — any `spec-wrong` or `code-wrong` finding — or a migration candidate per actualize check 8 in scope, or the request carries staleness or audit wording, route into the actualize track (`skills/_shared/tracks/actualize.md`) and run its gates: `actualize.scope` (pre-filled with the step 1 `branch-state` block), `actualize.verdict`, `actualize.fix`. On audit wording, widen the scope to all documents and run the track's deep checks within their stated budget — claim sampling, cross-document conflicts, type fitness, and relation candidates — alongside the drift verdicts, then report coverage gaps per its Coverage check. An unlinked document or a high draft count alone is not an issue. Verdict vocabulary lives in `skills/_shared/verdict-contract.md`.

On a plain branch review, after step 2 and any actualize fixes:

1. IF step 2 matched no `plan`, THEN skip closeout and run the durable-context selection.
2. For each matched `plan`, run the closeout track (`skills/_shared/tracks/closeout.md`) with the step 1 branch boundary and that plan's scope pre-filled.
3. Run `closeout.verify` even when the request contains no completion wording.
4. IF a matched plan holds a `[ ] T<n>` or `[x] T<n>` task, THEN judge each checked task per "Proof verification" in `skills/_shared/plan-contract.md`; a checked task without `proof: <check> @ <sha>` is unfulfilled.
5. Never infer completion from branch readiness alone. The track's plain-review entry rule decides which gates run after `closeout.verify`.
6. IF matched plans exist but none reached `closeout.capture`, THEN run the durable-context selection over the branch scope, including the delivered units of each unfinished plan; the unfinished plan stays, and no removal is offered for it.
7. Run `closeout.discharge` once for each covered `journey` that no earlier `closeout.discharge` run in this invocation offered or declined, including each journey of a matched plan whose discharge was skipped, with the step 1 branch boundary; the unfinished plan stays, and a declined journey stays declined.
8. Run the hung-plan check (actualize check 7) over every `plan` step 2 did not match and remove or offer each per the actualize fix forms — on every branch review, with or without a drift signal, so a finished plan leaves the corpus without the user asking for staleness. No hung plan → one line: "No hung plans."
9. Run the shipped-draft check (actualize check 6) over every `draft` step 2 read because it names changed code — on every branch review, with or without a drift signal. WHEN the request named a closeout, run this item after the closeout track exits; first run directions 1 and 3 of step 2 over the closeout scope, which that route skipped. IF the corpus check of step 2 gave a draft a `spec-wrong` finding, THEN report that finding, sample no claim of the draft, and do not offer it. Offer the ready drafts per the actualize fix forms, in the same batch as the hung plans: one line per document with the claims that verified, recommended answer "accept". Do not offer again a draft an earlier step of this invocation offered. No ready draft → one line: "No drafts ready for acceptance."
10. Run the open-choice check (actualize check 9) over every `draft` `rfc` and every `draft` `rnd` with a recorded Recommendation — on every branch review, with or without a drift signal. Offer each per the actualize fix forms, in the same batch as the hung plans and the ready drafts. Route an accepted or rejected `rfc` verdict to `decision.resolve` (`skills/_shared/tracks/decision.md`). No open choice → no line.

The durable-context selection follows `skills/_shared/durable-context-selection.md`. It treats an ambiguously matched plan as no match, and it never selects a `journey`.

## Fixes

- The review skill applies each correction and each unasked `shipped` plan removal of the `actualize.fix` gate without a question, confirms the remaining fix batch with the user once, and applies each confirmed line via `mcp__archcore__update_document`, `mcp__archcore__remove_document`, or `mcp__archcore__add_relation`, per the `actualize.fix` gate. The review skill MUST NOT edit code on this path — it reports a `code-wrong` finding without fixing it.

## Result

- Branch review: findings grouped by verdict — `spec-wrong` / `code-wrong` / `ok` — with evidence, applied fixes, added relations, and declined lines.
- Ambiguous plan candidates: each candidate named, with closeout skipped.
- Open tracks: each draft from step 2's open-track list, with its gate, its unresolved choices, and its resume command.
- Durable context: units grouped created, updated, omitted, deferred, and declined — each with its claim, evidence, and owner, and a reason for every omitted or declined unit.
- Closeout: per-task verdicts, applied and declined document updates, status transitions grouped applied / declined / skipped, units written at capture with the instrument that took each, removed plans, and retained plans with the remaining work or blocking reason.
- Hung plans: each plan removed with its `shipped` or `abandoned` label and the commit that still carries it, each struck plan, or "No hung plans."
- Open choices: each `rfc` with its verdict and the `adr` that resolved it, each `rnd` accepted or rejected, and each one kept open.
- Shipped drafts: each draft the batch accepted, each struck draft, each draft not offered with the finding that blocks it, or "No drafts ready for acceptance."
- Produced documents grouped by category — experience: a `cpat` draft under capture wording or a named type, a `task-type` draft only under a named type; knowledge: a `spec`, `doc`, `guide`, `scenario`, `evidence`, `rule`, `rfc`, or an `adr` plus its standard cascade (`rule`, `guide`), from the durable-context selection or a resolved `rfc`; knowledge / vision: documents updated by a drift fix or a closeout merge.
- Captured: one `captured:` line per invocation, merged across every selection run.
- Removed documents: each completed `plan` closeout removed, and each long-stale draft a drift fix removed on the user's confirmation — each named with a verified recovery commit when available. For closeout, state explicitly when git history does not preserve the removed plan's current content.
- Next actions — one line per finding kind present, naming only v2 commands:
  - a `code-wrong` finding: fix the code against the governing document, or, when the document should change instead, `/archcore:plan <capability>` to amend it;
  - code that no longer follows an `adr`: `/archcore:plan <the superseding decision>` to record it;
  - a coverage gap: `/archcore:plan <subject>`;
  - an open track: its resume command;
  - drafts the branch created with no matched `plan`: `/archcore:review close out <scope>` to offer their acceptance;
  - an `rfc` the batch left open: `/archcore:plan resolve the <rfc title> RFC`, or the next review.
- Name tracks and steps in plain words; do not print a gate address of the form `<track>.<stage>`.
