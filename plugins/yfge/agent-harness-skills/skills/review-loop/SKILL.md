---
name: review-loop
description: Use when comparing competing implementations in a blind review, challenging a design or change with adversarial reviewers, or when a complex change needs independent acceptance, a bounded review and repair cycle, or repeated reviews keep surfacing regressions without converging.
license: MIT
---

# Review Loop

## Overview

Resolve demonstrated defects against fixed acceptance criteria. Stop when the evidence supports delivery or further work needs a different decision.

For competing solutions or an adversarial review, use `references/panel.md` and `scripts/panel.py`. Isolate candidates, keep judges independent and require a reproducible counterexample for each confirmed defect. Run the bounded acceptance loop on the final snapshot even after a clear selection.

## When To Use

- A user asks to review, fix and recheck a change, or a complex delivery requires independent verification.
- A read-only request ends with findings. Do not start repairs, create files in the reviewed tree, or treat this process as permission to publish.

## Inputs Needed

- Scope, authorized actions, immutable base and candidate identifiers per repository, including the relevant uncommitted diff.
- Required observable outcomes, original tests and expected outputs, evidence locations, environment, independent reviewer and limits.

## Execution Order

- First: Record the baseline and freeze the plan outside the implementer's edit scope. Use the existing task record or see `references/build-when-missing.md`.
- Then: For final acceptance, review one candidate at a time. Reproduce each blocker, make only authorized fixes and recheck the resulting snapshot.
- Finally: Verify evidence against the final candidate, then report the stop reason and unresolved work.

## Step-by-Step Process

1. Separate baseline failures from new failures under matching conditions. Preserve original assertions and expected results. New tests may extend coverage. Criteria changes require an explicit decision and a new baseline.
2. When delegation is available and permitted, ask an uninvolved read-only reviewer to inspect the original request, baseline, candidate and verification entrypoints without the author's verdict. Otherwise label self-review and leave independence unverified.
3. Record each blocker with a stable ID, trigger, location, impact and reproducer. Keep optional cleanup advisory. Do not count reworded findings as progress.
4. If authorized, fix a reproduced defect within scope, run its counterexample and affected checks, and obtain a fresh review of the new snapshot. Preserve unrelated edits. A new regression stays open even when an earlier defect disappears.
5. Use `scripts/gate.py` as described in the reference for structured runs. For conversational runs apply the same rules. Stop on two consecutive rounds with the same unresolved set, or after five reviews by default. Stop sooner at the agreed deadline, on scope expansion, missing authorization or unavailable evidence. Continue unrelated authorized checks. Never restart the budget by relabeling the task.

## Checks

- A pass needs an independent final review, direct evidence for each required outcome on the final snapshot and no unresolved blockers. Confirm that cited results actually support the claims. A checker cannot authenticate authors or prove that evidence is genuine.
- A missing check, skipped dependency, stale result or unverified environment remains open. No implicit approval to merge, deploy, or change access.

## Output Format

```markdown
## Detected Mapping
- Scope, base, snapshot, reviewer, budget used
- Criterion | baseline | observed result | evidence | status
- Blocker ID | reproduction | change | retest
- Stop reason, optional improvements, remaining decisions
```

## Common Mistakes

- Approving regenerated expectations, reducing coverage, or calling a retry a successful fix.
- Treating a clean reviewer summary as a substitute for acceptance evidence.

## Example Prompts

- Review this change against the original brief, repair confirmed regressions, and stop if the same failures repeat.
- Inspect the final diff without editing and identify which acceptance claims still lack evidence.
