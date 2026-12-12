---
name: hyper-cleanup
description: "Use this skill when asked to simplify working code or remove redundant tests while preserving behavior. Do not use for authoring new behavior, refactoring a public API, migrating dependencies, or formatting a whole repository."
compatibility: "Needs file read, search, edit, a shell, and the project's own test or check command. The bundled scripts need bash 3.2+, jq, and shasum for byte-identical mutation restore checks."
---

# Hyper Cleanup

- **Purpose**: Remove dead weight, AI slop, and redundant tests in a working codebase without changing observable behavior, backed by a pre-edit baseline lock and byte-restored mutation proofs.
- **Do not use when**: Authoring new features, changing public API signatures, upgrading dependencies, formatting an entire repo blindly, chasing performance targets, or committing/pushing.
- **Input**: Named target files/directories or the current working-tree diff (plus any existing `.hyper/cleanup/<slug>.md` lock/report on resume).
- **Output**: Behavior-preserving edits within the authorized scope and `.hyper/cleanup/<slug>.md` ending with one `Result:` terminal (`clean`, `no-change`, `awaiting_input`, or `blocked`).

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Cut unproven slop, dead code, and junk tests without changing observable behavior, proving every cut against a baseline lock and mutation check.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Cut unproven slop, dead code, and junk tests without changing observable behavior, proving every cut against a baseline lock and mutation check. |
| Trigger | Simplify working code or remove redundant tests while preserving behavior. |
| Scope | Edit only the files named by the user, or the current diff when none are named. Neighboring callers/tests read for proof are read-only context. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Captured baseline command output, repo-wide reference search, category proof per removed hunk, and SHA-256-verified mutation verdict per removed/consolidated test. |
| Tools | Capabilities only: file read, search, edit, shell, project check command, [scripts/scan-test-junk.sh](scripts/scan-test-junk.sh), and [scripts/mutation-proof.sh](scripts/mutation-proof.sh). |
| Loop | One baseline run -> authorized cuts + mutation proofs -> one final check run. Fix a failing gate at the offending hunk (max 2 attempts per hunk, then revert that hunk only and mark preserved). |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Report ends with `Result: clean`, `Result: no-change`, `Result: awaiting_input`, or `Result: blocked`. |
</instruction_contract>

<activation_examples>
Accept: simplify working code or remove redundant tests while preserving behavior.
Reject: Authoring new features, changing public API signatures, upgrading dependencies, formatting an entire repo blindly, chasing performance targets, or committing/pushing.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
Check these sections in the execution rules first: `terminals`
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
One baseline run -> authorized cuts + mutation proofs -> one final check run. Fix a failing gate at the offending hunk (max 2 attempts per hunk, then revert that hunk only and mark preserved).
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/categories.md](rules/categories.md)
- [rules/existence-ladder.md](rules/existence-ladder.md)
- [rules/behavior-lock.md](rules/behavior-lock.md)
- [rules/test-junk.md](rules/test-junk.md)
- [rules/correction-and-report.md](rules/correction-and-report.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 1. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 1 | Request + disk | Bound edits → `scope` | Authorized file list, read-only context list, and base git state are recorded | Editing without a locked scope risks clobbering unrelated changes or neighbor modules |
| 2 | `scope` | Run the baseline → `baseline` | Behavior lock records exact command, exit status, and any pre-existing failing tests | Without a pre-edit baseline, you cannot separate pre-existing reds from cleanup regressions |
| 3 | `baseline` | Classify cuts and keepers → `ladder` | Ladder table covers both candidate cuts and preserved keepers | Cutting before classifying deletes public exports, boundary guards, or live callers |
| 4 | `ladder` | Prove each cut and restore mutations → `proof` | Every removed hunk has a category proof and every cut test has a SHA-256-restored mutation verdict | Deleting tests without mutation proof silently drops real behavioral regression guards |
| 5 | `proof` | Repeat the baseline → `replay` | Final check matches baseline (apart from baseline reds) with zero whole-file git resets | Whole-file `git checkout`/`restore` destroys valid hunks or pre-existing user changes |
| 6 | `replay` | Audit the final diff → `diff` | Saved report has lock, ladder, removed hunks, test ledger, preserved code, and `Result:` | Unrecorded cuts cannot be audited or replayed by a reviewer |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Was the exact baseline command run and recorded before the very first edit, with pre-existing dirty files and baseline reds isolated? (Yes/No) | Step 2 |
| 2 | Does every removed hunk stay strictly inside the authorized file set and carry a category + repo-wide proof (with zero public-API changes)? (Yes/No) | Step 3 |
| 3 | Does every removed (`D`) or consolidated (`C`) test have a keeper/class proof plus a `mutation-proof.sh` verdict with verified byte-for-byte SHA-256 restore? (Yes/No) | Step 4 |
| 4 | Does the post-cleanup run of the exact baseline command pass (excluding recorded baseline reds) without weakening any assertion or red test? (Yes/No) | Step 5 |
| 5 | Was `.hyper/cleanup/<slug>.md` read back from disk ending with exactly one valid `Result:` terminal? (Yes/No) | Step 6 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Deleting a helper in `src/pricing/` after grepping only `src/pricing/` instead of the whole repository. -> Good: Search references across the entire repository and preserve any public export or cross-module caller.
- Bad: Deleting a test that was already failing on the unchanged base or widening `toEqual` so the cleanup passes. -> Good: Record baseline-red tests untouched in the lock and revert any cleanup hunk that changes asserted behavior.
- Bad: Running `git checkout -- src/foo.ts` to undo one broken cleanup hunk on a dirty file. -> Good: Revert only the offending hunk via targeted edit so other hunks and pre-existing user changes stay intact.
</forbidden>

<validation>
- [ ] Target and mode still match.
- [ ] Every applicable step has distinct proof.
- [ ] Required outputs exist and pass their own checks.
- [ ] State any unverified item and respect the mode terminal.
</validation>

## Sources

> Checked 2026-12-12.

`rules/execution.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.md` (LOCAL)
