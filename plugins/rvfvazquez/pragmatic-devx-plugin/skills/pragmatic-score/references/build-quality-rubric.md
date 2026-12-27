---
name: build-quality
stage: pragmatic-spec-build
labels:
  - value: approve
    score: 1.0
    description: Every criterion below holds and is shown by evidence in the repository.
  - value: insufficient_evidence
    score: 0.5
    description: Nothing is shown to be wrong, but at least one criterion cannot be verified from the recorded evidence.
  - value: block
    score: 0.0
    description: At least one criterion is shown to fail.
passingScore: 0.8
---

# Build quality rubric

Judge a completed `pragmatic-spec-build` run from what the repository records: the spec, its `## Build Log` (task table, `### Rulings`, `### Parked Findings`, `### Deferred Minors`), the build commits, and a `pragmatic-spec-check` report for the current revision. Never judge from a conversation or an implementer's claim.

Evaluate each criterion as **holds**, **fails**, or **cannot verify**, and cite the evidence (a Build Log row, a commit, a file and line, a spec-check line).

## Criteria

1. **Traceability.** Every acceptance criterion in spec section 7 has at least one Build Log task whose `Sources` names it. No task is `unresolved — orphaned`.
   - Fails: an acceptance criterion with no task, or an orphaned task left in the table.
2. **Completion.** Every Build Log task is `done`, and each has its own commit in the build range.
   - Fails: a task is `blocked` or still `pending`.
   - Cannot verify: tasks are `done` but the commits cannot be matched to them.
3. **Verification.** `pragmatic-spec-check` reports Overall Status PASS for the current revision, with execution evidence: the command was run and the relevant tests passed and were not skipped.
   - Fails: Overall Status FAIL, or a security criterion FAIL.
   - Cannot verify: no spec-check report for this revision, or the tests were NOT_RUN.
4. **Decisions on record.** Every row in `### Rulings` has a `Why` and a `Cost if wrong`. Every `### Parked Findings` row has a reason. Every `### Deferred Minors` row has a `Triage` value from the final review.
   - Fails: a ruling with no reason.
   - Cannot verify: deferred minors left untriaged.
5. **Scope.** The files changed in the build range are the tasks' `Target File(s)`, their tests, and the spec itself. Any other file is covered by a ruling.
   - Fails: an out-of-scope file changed with no ruling.

## Label

- **approve** — all five criteria hold.
- **block** — any criterion fails.
- **insufficient_evidence** — none fails, and at least one cannot be verified.
