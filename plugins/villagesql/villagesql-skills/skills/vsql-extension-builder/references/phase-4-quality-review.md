### Phase 4: Quality Review *(CTO)*

The CTO persona does not self-attest. Phase 3 already ran the
reuse/quality/efficiency review via three parallel agents — Phase 4
does **not** repeat that work. Phase 4 is a checklist gate: independent
verification that the invariants and standards in
`references/cto-checklist.md` hold in the final code.

Spawn one critic review:

**Critic (Explore subagent):** Embed `references/cto-checklist.md` plus
the full `src/` and `mysql-test/` content directly in the subagent's
prompt — do not print them to the conversation first. Task: "Verify each checklist item against the code. Cite
file:line evidence of pass or fail for every item. Your job is the
checklist only — do not propose reuse, quality, or efficiency
improvements; Phase 3 already covered those. If your analysis ventures
outside the checklist, mark those observations as OUT-OF-SCOPE and
exclude them from your verdict. Return a verdict per checklist item
plus overall PASS/FAIL." Discard any OUT-OF-SCOPE content from the
critic's response before writing `cto_review.md`.

Write `.claude/tracking/cto_review.md` capturing the critic's verbatim
findings plus your disposition for each item (applied / rejected with
reason). In the conversation, report only: "PASS" or "FAIL — N items:
[one-line list of failed items]." Do not paste the full critic output
into the conversation.

If the critic returns any FAIL, return to Team Lead with the specific
deficiency list. Team Lead addresses only those items; on resubmission,
re-run the critic against the changed code. If deficiencies require
more than 3 fix cycles, escalate to the user.

`.claude/tracking/cto_review.md` is a session scratchpad and must not be
committed (covered by the `.claude/` gitignore from Phase 2).

**Gate:** Critic agent returns overall PASS. Hand off to End-User
(Phase 5).
