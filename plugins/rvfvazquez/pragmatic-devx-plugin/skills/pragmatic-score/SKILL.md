---
name: pragmatic-score
description: This skill should be used when the user asks to "score this build", "grade the build of docs/specs/X.md", "how good was this implementation run?", "rate the build against our rubric", "evaluate the build quality", "did this build meet our bar?", or wants a finished pragmatic-spec-build run judged by an LLM rubric from the evidence recorded in the repository, with the grade recorded in the spec's Build Log and improvement proposals when it falls short.
---

# pragmatic-score

Grade a completed `pragmatic-spec-build` run against a rubric, from the evidence the repository records: the spec, its `## Build Log`, the build commits, and a `pragmatic-spec-check` report. Record the grade in the Build Log, and when it falls below the passing score, propose improvements without applying any.

## Lifecycle Position

```
pragmatic-spec-build → pragmatic-spec-check → [pragmatic-score]
```

`pragmatic-spec-check` answers "does the code meet the spec?". This skill answers "was the build done to the project's standard, and is that shown by evidence?". It reads the check's result; it does not replace it.

## When This Skill Applies

Use when a spec has a `## Build Log` and the user wants that build graded.

**Do not use when:**
- The spec has no `## Build Log` → nothing was built with `pragmatic-spec-build`; there is nothing to grade.
- The user wants to know whether the code satisfies the spec → use `pragmatic-spec-check`.
- The user wants a pull request reviewed → use `pragmatic-pr-review`.

---

## How to Score a Build

### Step 1 — Locate the build and the rubric

1. Read the spec in full, including `## Build Log` and its subsections.
2. Find the build commit range: the first commit that touches a Build Log task, back to its parent, through `HEAD`. Use `git log` on the spec and on the tasks' target files. If the range cannot be established, say so; the Completion and Scope criteria then become **cannot verify**.
3. Choose the rubric:
   - If `docs/ai-sdlc-factory.yaml` has a `scorers` entry whose `stage` is `pragmatic-spec-build`, use its `rubric` file, `labels`, and `passingScore`.
   - Otherwise, use `references/build-quality-rubric.md`.

   A rubric must have at least two labels, at least one with `score >= passingScore` and at least one below it. Otherwise, stop and report the problem.

### Step 2 — Obtain the spec-check result for this revision

The rubric needs a `pragmatic-spec-check` report for the current `HEAD`. Reuse one from this session only if it names the same revision. Otherwise, dispatch `pragmatic-spec-check` on the spec and use its report. If the check cannot run (missing dependencies, no permission to execute tests), continue with its report as it stands. A NOT_RUN result makes the Verification criterion **cannot verify**; it does not make it pass.

### Step 3 — Grade

**If the `Agent` tool is available:** dispatch the `scorer` agent. Give it, self-contained: the spec path, the rubric (criteria text, labels, `passingScore`), the build commit range, and the full spec-check report. Do not grade in parallel yourself, and do not edit its result. If its report is missing a criterion or a citation, send it back once with the specific gap.

**Otherwise:** grade yourself with the same rubric and report format as `agents/scorer.md`. Note in the record that the grade came from the same session, which is a weaker check than an independent judge.

### Step 4 — Record the grade

Append one row to a `### Scores` table under `## Build Log`, creating the table the first time:

`| Date | Rubric | Label | Score | Passing | Revision | Judge | Evidence |`

- `Revision` is the short `HEAD` hash graded. `Judge` is `scorer agent` or `same session`. `Evidence` is a short summary of the criteria that did not hold, or `all criteria hold`.
- Never edit or delete earlier rows. A new grade of a later revision is a new row, so the table shows the trend.
- On a `Delivered` spec this append is the one write allowed (`../pragmatic-spec-create/references/delivered-specs.md`, No writes).
- Change nothing else in the spec. The Build Log task table, `### Rulings`, and every other section stay as they are.

### Step 5 — Propose improvements when below passing

If the score is below `passingScore`, turn each failing or unverifiable criterion into one proposal, tagged with where the fix belongs:

| Tag | When |
|---|---|
| `[code]` | The build left work undone or out of scope. Next: resume with `pragmatic-spec-build`; if the spec is `Delivered`, a change spec (`pragmatic-spec-create`, `- **Changes**: <slug>`), or a person sets `Status` back to `Approved` by hand while the branch is unmerged. |
| `[pragmatic-spec-update]` | The spec was ambiguous or missing what the build needed. If the spec is `Delivered`, tag it `[pragmatic-spec-create]` instead: a change spec, since a delivered spec is not edited. |
| `[pragmatic-project-constitution-update]` | A project rule was missing, so the build had to decide it (visible as a ruling). |
| `[rubric]` | The criterion did not fit this project. Change it with `pragmatic-factory-create`. |
| `[plugin skill]` | A skill's instructions led to the gap. Draft the issue text: the skill, the step, the evidence, the expected behavior. |

Present the proposals. Apply none of them. Each goes through its own skill, with that skill's own checks.

### Step 6 — Output Summary

1. The label, score, and passing score, with the judge.
2. The per-criterion table from the grade.
3. The `### Scores` row you added.
4. The proposals, if any, or "none — the build meets the rubric".

## Guard

Never change code, tests, the spec's content, or any Build Log row other than appending to `### Scores`. Never raise a grade on a claim without recorded evidence. Never apply an improvement proposal.
