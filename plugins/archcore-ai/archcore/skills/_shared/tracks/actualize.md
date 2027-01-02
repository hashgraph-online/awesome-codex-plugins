# Actualize Track — Diff-Scoped Drift Detection and Confirmed Fixes

Plugin runtime asset. Loaded by the `review` skill — this track's primary
executor — when a branch review, a staleness signal, or drift-shaped wording ("are any
docs out of date?", "check if documentation matches the code", "audit all docs") routes here.
Gate record shape, state rules, and execution rules:
`skills/_shared/gate-contract.md`. Interview mechanics and question budget:
`skills/_shared/elicitation-contract.md`. Verdict vocabulary:
`skills/_shared/verdict-contract.md`. Each `budget` knob caps its gate inside the
5-question per-invocation ceiling of `skills/_shared/elicitation-contract.md`.

## Track state

[assumption] This track produces no draft artifact, so no `archcore:track`
state block persists between invocations. An interrupted run restarts at
`actualize.scope`; the executing skill MUST NOT re-ask a question or
confirmation already answered earlier in the same invocation. Accepted
answers and confirmations persist only in the running report; the
draft-artifact write-back in `skills/_shared/elicitation-contract.md` does
not apply — the executing skill MUST NOT create a draft artifact to hold
clarifications on this track.

## Callable mode

WHEN the calling skill pre-fills the scope — a zone's documents and paths —
the executing skill runs `actualize.scope` question-free under its
skip_when. The conductor (`skills/_shared/delta-routing.md`) uses this mode
as the staleness precondition on a claim's owner.

## Detection procedure

The `actualize.verdict` gate runs these checks over every document in scope.

Gather once, in parallel: `list_documents` (scope filter applied),
`list_relations`, and the scoped diff from `actualize.scope`. If git is
unavailable, skip the code-drift check and run cascade and temporal only.

1. **Code drift.** IF the scoped diff is empty, THEN skip this check. For
   each scoped document: read it with `get_document`;
   extract file and directory references from the content (paths such as
   `src/`, `lib/`, function names, module names); flag the document when a
   referenced path appears in the scoped diff's changed files. Cite the
   specific changed files. [assumption] The source compared changes since
   the document's last modification (diff from the last doc commit, plus
   `git log --oneline -20` for recent activity); this track substitutes the
   branch-scoped diff from `actualize.scope`, so a document already updated
   after the code change within the branch may be flagged and resolves to
   `ok` on inspection.
2. **Cascade.** From the relation graph, find source documents that name a
   scoped document as the target of `implements`, `depends_on`, or
   `extends`. Compare `git log -1 --format=%aI -- .archcore/<source>`
   against the same command for the target. Flag the source when the target
   was modified after it.
3. **Temporal.** Flag: `draft` documents whose last git modification is more
   than 30 days old; `accepted` documents containing TODO, FIXME, or TBD
   markers; plans whose phase descriptions reference past dates; `rejected`
   documents still targeted by active `implements` or `depends_on` relations.
4. **Mechanical facts.** Settle the claims a lookup can settle, once per review and independent of
   the diff, over the scope's documents (no argument: every document):

   1. IF the executor has a shell, THEN run
      `"${CLAUDE_SKILL_DIR:-<absolute dir of the executing SKILL.md>}/../../bin/cli-gte" 0.15.7`.
      Do not compare versions in prose.
   2. IF the result is `yes`, THEN run `archcore check [<scope document or directory> ...]`.
      Exit 1 with a JSON object on stdout is a verdict, not a failed command:
      the report on stdout is complete.
   3. IF the result is `no` or `__NO_CLI__`, THEN run
      `"${CLAUDE_SKILL_DIR:-<absolute dir of the executing SKILL.md>}/../../bin/check-references" "<project root>" [<scope path> ...]`,
      read its `unresolved` and `line-anchor` lines as `unresolved_path` and
      `line_anchor`, and report once: "The full corpus check requires Archcore
      CLI 0.15.7; checked paths and line anchors only."
   4. IF the executor has no shell, THEN use the output the calling skill
      supplied; IF there is none, THEN report the check as not run.
   5. Decide each finding by the table below, in the order the check gives — a `new` finding before
      an inherited one, a live claim before history, an `accepted` document before a draft, a
      `normative` line before prose — from the finding's `line`. The check already searched every
      scanned file: do not search the code again for a `missing_identifier`, `missing_string`, or
      `unresolved_path`, and open the document only when `line` alone does not settle the claim.
      Do not read every document to find more findings.

   | Kind | Verdict |
   |---|---|
   | `unresolved_path` | `ok` for a `plan`, `rfc`, `idea`, or `prd` naming a file to create, a line that says it is historical, or another repository's path; a moved path (`moved to`) is `spec-wrong` with the new path; `glob-matches-nothing` is `spec-wrong` with a glob that matches; otherwise `spec-wrong` |
   | `missing_identifier`, `missing_string` | `spec-wrong` when the line claims this project has, calls, or shows the thing; an authority conflict per rule 2 of `skills/_shared/verdict-contract.md` when an accepted clause obliges the project to call it and a search finds no renamed successor; `ok` when it names a rejected alternative, sample data, or an API the line only compares against. With `historical: true` the line narrates a removal: a cut candidate, not drift |
   | `draft_cited_by_code` | a shipped-draft candidate; check 6 judges these documents first |
   | `duplicate_text` | read both lines: values that disagree are a cross-document conflict, `spec-wrong` on the side the code contradicts; the same statement twice is a cut candidate in the document that does not own it. When the finding supplies `owner`, read that document and its counterpart before proposing which copy to cut. |
   | `restated_code` | a cut candidate |
   | `dangling_code_citation`, `line_anchor` | observations |
   | `machine_path` | `spec-wrong` with a project-relative path or a visible placeholder; `ok` for a route or a path that is the same on every machine |
   | `oversize` | a split candidate: the body passes its type's write size cap; propose moving a sub-surface or closed items into a document of their own, never cutting a live clause to fit |
   | `journal` | a cut candidate per check 5: dated revision paragraphs are history; the Journal fix form batches them |
   | `finished_plan` | `shipped` per check 7: every task carries its proof and the plan is still in the corpus, `draft` or `accepted`; the closeout track removes the plan |

   6. Report every finding on an `accepted` document that is not
      `historical`, and every `draft_cited_by_code` document by name: one line
      with its kind, document, subject, and verdict, an `ok` included. Group
      the other findings by kind with counts.
   7. Name each kind under `skipped` as not checked. Report each `omitted`
      count — the findings past the cap of 40 per kind — as it is; never
      extrapolate.
5. **Cut test.** A cut candidate leaves the document when its every fact is
   `code-says` in the sense of `skills/_shared/tracks/describe.md` (describe
   rule 2): a file list, a prop or field list, a signature, a step-by-step walk
   through code, a changelog line, a removal narrative. It stays when it
   carries a `code-cannot-say` fact: a reason, a rejected alternative, a
   constraint no test or linter enforces, production knowledge, a contract
   clause no test covers, or a graded obligation a `rule` or `spec` states.
   Cut only the code-says part, never the whole document for one line.
6. **Shipped draft.** For each `draft` `adr`, `spec`, `rule`, `doc`, or `guide` in scope that the current branch did not create or change, verify its sampled claims (Deep check 1 selection). Judge every `draft_cited_by_code` document first, and put its promotion line first in the batch; the code citation ranks it but verifies no claim.
   Flag it `spec-wrong` when at least one claim verified, none failed, no other check flagged the document, and nothing supersedes it — no `supersedes` edge targets it and its body does not say it is superseded, even in part. A `plan` belongs to the closeout track; an `idea`, `prd`, or `rfc` records intent, not shipped state.
   A draft the branch created or changed is not a finding: the closeout track offers its acceptance, and the `review` skill names `/archcore:review close out <feature>` when no `plan` matched. Age alone never flags it. A draft that carries an `archcore:track` state block is unfinished work, never a shipped draft.
7. **Hung plans.** A `plan` is a work order, not canon, and the closeout
   track removes only a plan the branch matched. For every other `plan` in
   scope, read it, take its last change from `git log -1 --format=%aI`, and
   compare its tasks and `## Declared Delta` paths against the default branch
   resolved per `skills/_shared/branch-state.md`. Flag it:
   - `shipped` — every task is present on the default branch and nothing
     remains open; cite the commits or paths that fulfil it. A phase that
     holds only a `Covers:` line is open.
   - `abandoned` — last changed more than 60 days ago [assumption] and no path
     it names changed on the default branch since; cite the date and the
     paths checked.
   A plan with open tasks and recent activity on its paths, or one carrying
   an `archcore:track` state block, is `ok`. `git log` on the plan file only
   — never read every document to find plans.
8. **Migration candidates.** List the documents in scope that the migration fix forms cover: a `spec` without `surface` when the version gate in `skills/_shared/spec-contract.md` returns `yes`, a document of a legacy type (`mrd`, `brd`, `urd`, `brs`, `strs`, `syrs`, `srs`), and an `idea` with no relation whose last change (`git log -1 --format=%aI`) is more than 60 days ago [assumption]. Each candidate is a migration line, not a drift finding; it carries no verdict. A migration line alone opens `actualize.fix`.
9. **Open choices.** List every `draft` `rfc`, and every `draft` `rnd` whose Recommendation states proceed, refine, defer, or stop. For an `rfc`, cite the code on the branch or the default branch that implements or contradicts the proposal, when such code exists. Each is a verdict line, not a drift finding. A verdict line alone opens `actualize.fix`.

**Deep checks.** WHEN the request asks for a full documentation audit ("audit
all docs", "full audit", "deep review"), also run these, within one budget:
at most 20 documents and at most 3 claims per document. Choose `accepted`
`rule`, `cpat`, and `spec` documents first, since they bind the code; fill the
rest in proportion to the document count of each type.

1. **Claim sampling.** The corpus check already settled paths, names, and
   quoted strings; sample what it cannot settle. In each chosen document,
   take up to 3 checkable claims, in this order of preference: a prohibition
   or an exclusive ownership ("MUST NOT", "only X may"), which one search for
   the forbidden call or the other writer can refute; a literal value such as
   a version, a limit, a TTL, a key list, or a route; then a stated behavior.
   A claim is one sentence or one table row that states one fact the code can
   confirm. Verify each against the code. A claim the document pins to a revision is checked at
   that revision. A claim about another repository, a past event, or a
   result that needs a tool re-run is unverifiable, not failed. Each failed claim is a drift finding. Report held, failed, and
   unverifiable counts per type with the sample size; the share describes the
   sample, not the corpus.
2. **Cross-document conflict.** For each of these subjects — runtime and
   framework versions, the presence of a dependency or tool, timeouts and
   TTLs, cookie lifetimes, size and count limits, ports — search the scope for the documents that state a value
   (`search_documents` or `Grep`), and compare the values with each other and
   with the code. Label each document whose value disagrees with the code
   `spec-wrong`; IF the code matches none of them, THEN label all of them
   `spec-wrong`. A value that one document alone states and the code
   contradicts counts too. An `evidence` takes no label: its Extract records
   what the material says. Add any conflict met while reading the sampled
   documents. For each conflicting pair, read its edges from the gathered graph;
   IF that graph is truncated, THEN call `list_relations` with one of the two
   documents as `path`. IF the pair has no `contradicts` or `supersedes` edge in
   either direction, THEN record a relation candidate per the Opposing value
   signal in `skills/_shared/relation-authoring.md`.
3. **Type fitness.** Note content that another type owns, per the shared
   content-kind ownership rule: graded obligations, in any language, inside a
   `doc`, `adr`, or `plan`; a decision with rejected alternatives inside a
   `doc` or `spec`; a numbered runbook inside a `rule`; a requirement only
   inside an HTML comment (`skills/_shared/precision-rules.md` Rule 12). Each
   is an observation.
4. **Relation candidates.** Apply the body signals and the dense-`related`
   shape from `skills/_shared/relation-authoring.md`. Each candidate is an
   observation with its outcome.
5. **Instruction-file drift.** Read the agent instruction files at the project root (`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`, `.github/copilot-instructions.md`, `.cursor/rules/`), each counted as one document of the budget. Skip the text between the `archcore:start` and `archcore:end` markers. Compare each remaining instruction with the `accepted` `rule`, `adr`, and `spec` documents on its subject.
   Report each instruction that contradicts one, or restates one, with the file, the line, and the document. Each is an observation, report-only: the review never edits an instruction file, because only `import.retire` edits one (`skills/_shared/tracks/import.md`).
6. **Coverage.** Report each of these gaps as an observation: an `accepted` `prd` that no `spec` or `plan` `implements`; an `accepted` `journey` that no `spec` `implements` and no `scenario` with a `depends_on` edge to a `spec` `implements`; a code area the scoped diff or the audit scope names that no document references; a settled choice the code shows — a pinned dependency, a framework, a layering rule — that no `rule` or `adr` records. An unlinked document alone is not a gap.

WHEN the budget or the agent's turn limit stops a check, report how much of
the scope it covered and stop; never extrapolate the rest.

Label every drift finding — checks 1 to 4 and 6, a failed claim from Deep
check 1, and Deep check 2 — with
exactly one verdict, `spec-wrong`, `code-wrong`, or `ok`, per the
definitions in `skills/_shared/verdict-contract.md`. Track mapping: cascade
and temporal findings that need a document change land on `spec-wrong`.
[assumption] The source protocol scored severity (critical / cascade / temporal), not direction; the direction split is this track's mapping.
Observations — line anchors, dangling code citations, the sampled claim
counts, type fitness, relation candidates, and instruction-file drift — carry no verdict and do not
enter the fix budget. A cut candidate that passes the cut test is a `cut`
line in the fix batch. A relation candidate with the outcome `add` is an `add`
line in the fix batch, whatever the verdict of its finding. Two conditions
hold a candidate back; report its pair without a line:

- `supports`, `contradicts`, `supersedes`: apply
  `skills/_shared/research-compatibility.md` first. IF its probe does not return
  `yes`, THEN the candidate takes no line; otherwise state its
  shared-repository notice in the batch.
- `contradicts`: IF a line of the batch makes the two values agree or removes
  one of the documents, THEN the candidate takes no line, even when the user
  strikes that other line.

## Fix forms

Apply every **correction** first, without a question, per Consumer duties item 2 of `skills/_shared/verdict-contract.md`. A cut, a removal, a relation, a status change, and a migration are never corrections. An accepted clause that the code does not meet is an authority conflict, whatever verdict a check table gives, unless rule 2 of that contract settles it.
Offer every fix in one batch, corrections excepted: one line per document with each proposed change
(the verdict, the edit or the cut, the evidence), one line per `add`, and one
confirmation for the list, recommended answer "apply all"; the user strikes the
lines to decline. No line changes the Extract of an `evidence`. A status change
to `accepted` names the document in its own line, so striking it keeps the
draft. The forms per finding:

- Code drift, `spec-wrong`: read the current code; propose the document
  update that matches it. For an `adr` whose decision the code no longer
  follows, propose a new decision through `/archcore:plan <decision>`
  that supersedes it; correct a path or a name in place.
- Cascade, `spec-wrong`: read the source and its updated target; identify
  discrepancies; propose the reconciling update.
- Temporal, `spec-wrong`: propose a status change or TODO-marker removal via
  `update_document`; for an `rfc`, use the verdict line of check 9
  instead of a status change; offer the removal of a long-stale
  draft as a line of the batch, and call `remove_document` after the batch
  confirmation.
  [assumption] Removal derives from the source report's "consider accepting or removing" guidance for long-stale drafts; the source fix flow itself used only `update_document`.
- Mechanical facts, `spec-wrong`: propose the new path or name when the check
  or one search finds it; otherwise propose rewriting the claim against the
  code that replaced it, or removing it.
- Cut: remove the code-says part and keep the rest; replace a removed list
  with one `@path` when the reader needs the location.
- Journal, cut candidate: run `"${CLAUDE_SKILL_DIR:-<absolute dir of the executing SKILL.md>}/../../bin/cli-gte" 0.16.1` once. IF it returns `no` or `__NO_CLI__`, THEN offer no journal line. IF it returns `yes`, THEN offer one strikable line per `journal` finding in the same batch: the document, `line`, the paragraph's first words, recommended answer "cut".
  Before the line, read every dated paragraph the finding counts. IF a paragraph still states a current decision, requirement, or status provenance, THEN keep it or rewrite it as current prose without the date, and name that rewrite in the line. Cut only the paragraphs that hold obsolete history. IF no obsolete paragraph remains, THEN offer no cut line for that finding. Before asking, name the commit that still carries each document, or name an uncommitted document as unrecoverable.
- Shipped draft, `spec-wrong`: one strikable line per draft in the same batch
  (filename, title, the claims that verified), recommended answer "accept";
  set `accepted` only on a line the user did not strike.
- Hung plans, `spec-wrong`: remove a `shipped` plan without a question WHEN its acceptance criteria hold, git holds its current content, no **Waiting on** bullet is open, and it carries no residue.
  Every other hung plan is one line per plan in the same batch (filename, `shipped` or `abandoned`, the evidence), recommended answer "remove". Call
  `remove_document` per remaining plan and report each with the commit that
  still carries the file; name an uncommitted plan as unrecoverable before
  asking. Residue a `shipped` plan still carries — an open decision, a
  repeated procedure — goes in its line as a note; the batch creates no
  document.
- Spec without `surface` in scope: one line per spec in the same batch with the value that "Surface profiles" in `skills/_shared/spec-contract.md` selects, recommended answer "apply"; call `update_document` with `surface` only when its version gate returns `yes`.
- Legacy-type document of check 8 in scope: one line per document in the same batch that proposes moving its content into a `prd` section or a `spec`, recommended answer "keep". `idea` of check 8 in scope: one line per idea in the same batch with three choices — "develop into a `prd` through `/archcore:plan <idea title>`", "reject" (status `rejected`), or "keep" — recommended answer "keep".
- Open choice of check 9: one line per `rfc` in the same batch with three choices — "accepted", "rejected", or "still open" — recommended answer "accepted" when the cited code implements the proposal, otherwise "still open". Route an accepted or rejected answer to `decision.resolve` (`skills/_shared/tracks/decision.md`) with the verdict pre-filled. One line per `rnd` of check 9 with three choices — "accept" (status `accepted`), "reject" (status `rejected`), or "keep" — recommended answer "accept"; the report names the `adr`, `rule`, or `rfc` the recommendation leads to per the Choice chain of `skills/_shared/delta-routing.md`.
- Cross-document conflict and failed claim, `spec-wrong`: propose the edit
  that matches the code.
- `add` line: call `add_relation` for each `add` line the user keeps.
- Observations: list them after the verdicts. Offer their fix only when the
  user asks — for a line anchor, remove the number and keep the path, naming a
  symbol only when the document's own text names it; for type fitness,
  propose moving the content to a document of the owning type.
- Any `code-wrong`: report the violating code and the governing document.
  The executing skill MUST NOT edit code on this track.

## Gates

### gate: actualize.scope

- Purpose: Fix the diff to check — the document-versus-code pairs the track judges.
- Entry conditions:
  - skip_when: the `review` skill pre-filled the scope with a `branch-state` output block per `skills/_shared/branch-state.md`, or the request names an explicit path or topic.
  - The branch work boundary resolves per `skills/_shared/branch-state.md`.
- Elicitation knobs:
  - trigger: the branch-state procedure yields a sentinel whose caller response requests an explicit path or topic.
  - taxonomy: Functional Scope & Behavior from `skills/_shared/coverage-taxonomy.md`. [assumption]
  - budget: 1 [assumption] — the source flow scoped from arguments without questions; one question covers the sentinel fallback.
- Produces: none — the scope (diff plus matched documents) is stated in the running report.
- Exit checks:
  - blocking: the recorded scope names either a `branch-state` output block or an explicit path or topic.
  - advisory: at least one `.archcore/` document references a path inside the scoped diff.
- Next: `actualize.verdict`.

### gate: actualize.verdict

- Purpose: Run the detection procedure and label every finding `spec-wrong`, `code-wrong`, or `ok`.
- Entry conditions:
  - skip_when: zero documents fall in scope — report "no documents in scope; no drift detected" and exit the track.
  - `actualize.scope` passed its blocking exit check.
- Elicitation knobs:
  - trigger: the evidence for a finding supports both `spec-wrong` and `code-wrong`.
  - taxonomy: Functional Scope & Behavior, Misc / Placeholders from `skills/_shared/coverage-taxonomy.md`. [assumption]
  - budget: 2 [assumption] — derived from the source's per-finding confirmation flow.
- Produces: none — findings live in the report presented to the user.
- Exit checks:
  - blocking: every drift finding carries exactly one verdict: `spec-wrong`, `code-wrong`, or `ok`; observations carry none.
  - blocking: every `spec-wrong` and `code-wrong` finding cites its evidence — changed files, modification dates, or content markers.
  - advisory: the report groups findings by verdict and ends with a one-line count summary.
- Next: `actualize.fix` when at least one finding is `spec-wrong` or `code-wrong`, or the fix batch holds a `cut`, `add`, migration line (check 8), or verdict line (check 9); otherwise exit with "All documents appear current. No staleness detected."

### gate: actualize.fix

- Purpose: Apply the corrections and the unasked `shipped` plan removals, then the user-confirmed fix batch — `spec-wrong` fixes, cuts, `add` lines, hung-plan removals, migration lines, verdict lines; report `code-wrong` findings without touching code.
- Entry conditions:
  - skip_when: no finding is labeled `spec-wrong`, no cut passed the cut test, no relation candidate became an `add` line, check 8 listed no migration line, and check 9 listed no verdict line — report the `code-wrong` and `ok` findings and exit the track.
  - `actualize.verdict` passed its blocking exit checks.
- Elicitation knobs:
  - trigger: a `spec-wrong` finding that is no correction, a cut, an `add` line, a migration line, or a verdict line awaits the batch confirmation.
  - taxonomy: Terminology & Consistency, Misc / Placeholders from `skills/_shared/coverage-taxonomy.md`. [assumption]
  - budget: 1 — the whole fix batch, hung plans, cuts, `add` lines, migration lines, and verdict lines included, is one confirmation; a fix the user strikes is declined, not asked again.
- Produces: none — the gate updates existing documents via `update_document` and adds relations via `add_relation`; it creates no document.
- Exit checks:
  - blocking: every `update_document`, `remove_document`, and `add_relation` call followed the batch confirmation and applies a line the user did not strike, or is a correction or an unasked `shipped` plan removal that the report names.
  - blocking: the executing skill modified no code file.
  - advisory: every `code-wrong` finding appears in the final report with its evidence.
- Next: exit — report corrections, applied fixes, added relations, verdict answers, declined lines, and `code-wrong` findings.
