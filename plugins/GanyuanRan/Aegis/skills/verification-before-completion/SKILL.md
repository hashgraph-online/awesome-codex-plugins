---
name: verification-before-completion
description: "Use when about to claim work is complete, fixed, passing, verified, release-ready, or ready to commit, merge, publish, or hand off."
---

<EXPLICIT-MODE-GATE>
If `activation_mode = "explicit"` or `AEGIS_ACTIVATION_MODE=explicit` is visible
and the request names neither Aegis nor this skill, return to the fast path
without checklist/ceremony; otherwise continue.
</EXPLICIT-MODE-GATE>

# Before Any Completion Claim

These rules apply to every "done", "fixed", "passing", "verified" or "ready" claim.

1. **Fresh evidence.** Read sufficient current evidence; when it is missing,
   stale, partial, agent-only or narrower than the claim, run a fresh falsifying
   check for this exact claim and read its complete result. Narrow the claim
   otherwise; never claim complete and verify later.
2. **Claim only what was checked.** Match the claim to the objects, properties
   and conditions the check covered, and say what it did not cover. Attribute
   each material claim to code, an executed test, runtime, documentation or
   inference. Search misses, parsing success, success labels and settings do
   not prove absence, semantics, a clean result or behavior.
3. **Counterexamples.** Fix a known counterexample or state it as a limit.
   Negative or qualified findings are not acceptance.
4. **Inherited claims.** When a resumed handoff, checkpoint or plan claim proved
   false, the final answer itself names WHAT was claimed and WHY it was
   inaccurate at resume; progress messages, silent record edits and current
   success do not count. Omit this without a discrepancy.
5. **Irreversible actions.** Destructive or irreversible work needs scoped
   permission; broad assent is not scoped permission.

## Completion Boundary

Reconcile any plan, spec, `TaskIntentDraft` or `Slice Card` with the current authorized
request; stale plans cannot override it. Check the object, requested actions,
conditions, deliverables and usable delivery. Report remaining work and cause explicitly.
A slice cannot close the whole task or prove project-wide reliability.
Task/slice completion reaches its authorized stop; it is not accepted requirement satisfaction.
`Requirement accepted` needs baseline criteria or authorized risk acceptance;
else report `needs-verification`.

# Steps

1. State the claim and its scope.
2. Run the target check plus related regression at the triggering seam; for a
   repair, also the original end-to-end outcome and preserved behavior. A
   missing seam or blocked automation lowers confidence; give reproducible
   manual steps.
3. Changed interface or interaction: compose `ui-ux-governance` verification.
4. Explicit baseline/artifact/owner/contract references, non-trivial code
   complexity, or a Git commit: follow `receipt-detail.md`. New fallback,
   adapter or compatibility logic needs a retired path or retirement trigger;
   `Complexity Closure: exceeded-unresolved` blocks completion.
5. Report at the smallest level that fits.

# Report (Aegis Visibility)

This skill is the single completion closeout; other skills feed it and never
become a competing final report.

- **L0 Fast-Path** (tiny low-risk work, read-only summaries): one natural
  sentence with check/result, uncovered scope or risk, and confidence.
- **L1 Default**: the `Aegis Impact and Safety Receipt` in `receipt-detail.md`;
  at minimum `Evidence strength` (fresh check, result, scope, confidence) and
  `Uncovered risk`.
- **L2 Expanded**: on a match read `expanded-closeout.md` for the named card.

| Trigger | Expanded card |
|---|---|
| release/merge/publish/readiness/handoff | Readiness Summary |
| audit/debug/release/long-task review/trace request | Trace Digest |
| goal/TaskIntentDraft/plan/spec/Slice Card | Goal Closure |
| project/domain semantic delta | Context Impact |
| target `docs/aegis/` changed or work record exists | Workspace Integrity |
| requirement/product/durable architecture | Baseline/ADR |
| governance/cleanup/migration/compat/retirement | Governance/Retirement |
| source-of-truth/irreversible deletion | destructive-action cards |
| material complexity pressure | Expanded Complexity Detail |
| high-risk or explicit user request for expanded closeout | applicable cards |

Workspace commands belong to the expanded owner.

Confidence: `A` target + regression, no meaningful unknown; `B` target evidence,
bounded residual risk; `C` partial only, no full-completion claim.

Localize labels and prose; preserve commands, paths, identifiers and raw evidence.
